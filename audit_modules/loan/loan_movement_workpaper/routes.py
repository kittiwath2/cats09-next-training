"""Web routes for module 09 and its four sub-menus."""
from flask import Blueprint, abort, current_app, redirect, request, send_file, session, url_for
from io import BytesIO
from decimal import Decimal, InvalidOperation
from datetime import datetime

from core.data_access import get_audit_context
from core.module_registry import render_module_template
from .audit_logic import SUBCHECKS, SUBCHECKS_BY_KEY, _CLOSING_STATUSES, available_loan_types, available_loans, run, run_contract_closing_report, run_movement_report, run_opening_balance_report, run_workpaper_report
from .workpaper_exports import build_pdf, build_xlsx
from .audit_logic import compare_opening_contracts
from .movement_exports import build_pdf as build_movement_pdf, build_xlsx as build_movement_xlsx
from .contract_closing_exports import build_pdf as build_closing_pdf, build_xlsx as build_closing_xlsx

blueprint = Blueprint("loan_movement_workpaper", __name__)
PAGE_SIZE = 50
OPENING_STATUS_OPTIONS = (
    "ถูกต้อง",
    "ไม่พบในงวดปัจจุบัน",
    "โผล่ในงวดปัจจุบัน",
    "ยอดไม่ตรง",
)

@blueprint.get("/movement/export/<table_name>/<format_name>")
def export_movement(table_name, format_name):
    if table_name not in {"detail", "loan", "contract"} or format_name not in {"xlsx", "pdf"}: abort(404)
    manager, dataset = _selected_dataset()
    if dataset is None: abort(400)
    report = run_movement_report(get_audit_context(manager, dataset.dataset_id), request.args.get("start_date", ""), request.args.get("end_date", ""), request.args.get("contract_id", ""), request.args.get("member_id", ""), request.args.get("loan_type", ""), request.args.get("search", ""))
    rows = {"detail": report.rows, "loan": report.loan_summaries, "contract": report.contract_summaries}[table_name]
    if not rows: return "ไม่มีข้อมูลสำหรับส่งออก", 400
    title = {"detail": "09.1 รายการเคลื่อนไหว", "loan": "09.1 สรุปตามเงินกู้", "contract": "09.1 สรุปรายสัญญา"}[table_name]
    content = build_movement_xlsx(title, rows) if format_name == "xlsx" else build_movement_pdf(title, rows)
    mimetype = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if format_name == "xlsx" else "application/pdf"
    return send_file(BytesIO(content), mimetype=mimetype, as_attachment=True, download_name=f"09_1_{table_name}.{format_name}", max_age=0)

def _money(value):
    try:
        return f"{Decimal(str(value if value is not None else 0)):,.2f}"
    except (InvalidOperation, ValueError):
        return "0.00"

def _page(items, raw_page):
    try:
        page = max(1, int(raw_page))
    except (TypeError, ValueError):
        page = 1
    total = len(items)
    pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
    page = min(page, pages)
    return items[(page - 1) * PAGE_SIZE:page * PAGE_SIZE], {"page": page, "pages": pages, "total": total}

def _selected_dataset():
    manager = current_app.extensions["cats_dataset_manager"]
    dataset_id = session.get("dataset_id")
    return manager, manager.get(dataset_id) if dataset_id else None

def _report_period():
    return session.get("loan_movement_workpaper_period", {})

def _period_date_display(value):
    if len(value) != 8 or not value.isdigit():
        return ""
    return f"{value[:2]}/{value[2:4]}/{value[4:]}"

def _period_date_from_input(name):
    value = request.form.get(name, "").strip()
    day, month, year = value.split("/")
    selected = datetime(int(year) - 543 if int(year) >= 2400 else int(year), int(month), int(day))
    return f"{selected.day:02d}{selected.month:02d}{int(year):04d}"

def _opening_status(value):
    return value if value in OPENING_STATUS_OPTIONS else ""

def _opening_export_rows(rows):
    return tuple({
        "เลขสัญญา": row["contract_id"],
        "รหัสสมาชิก": row["member_id"],
        "ยกไปปีก่อน-เงินต้น": row["previous"][0] if row["previous"] else "",
        "ยกไปปีก่อน-ดอกเบี้ย": row["previous"][1] if row["previous"] else "",
        "ยกไปปีก่อน-ค่าปรับ": row["previous"][2] if row["previous"] else "",
        "ยกมาปัจจุบัน-เงินต้น": row["current"][0] if row["current"] else "",
        "ยกมาปัจจุบัน-ดอกเบี้ย": row["current"][1] if row["current"] else "",
        "ยกมาปัจจุบัน-ค่าปรับ": row["current"][2] if row["current"] else "",
        "ส่วนต่าง-เงินต้น": row["diff"][0] if row["diff"] else "",
        "ส่วนต่าง-ดอกเบี้ย": row["diff"][1] if row["diff"] else "",
        "ส่วนต่าง-ค่าปรับ": row["diff"][2] if row["diff"] else "",
        "สถานะ": row["check_status"],
    } for row in rows)

@blueprint.get("/")
def index():
    _, dataset = _selected_dataset()
    report_period = _report_period()
    return render_module_template("index.html", dataset=dataset, subchecks=SUBCHECKS, current=None, result=None, rows=(), parameters={}, report_period=report_period, period_dates={"start": _period_date_display(report_period.get("start_date", "")), "end": _period_date_display(report_period.get("end_date", ""))}, format_money=_money)

@blueprint.post("/period")
def set_report_period():
    year_id = request.form.get("year_id", "").strip()
    try:
        period = {"year_id": year_id, "start_date": _period_date_from_input("start_date"), "end_date": _period_date_from_input("end_date")}
    except (TypeError, ValueError):
        abort(400)
    if not period["year_id"] or not period["year_id"].isdigit() or period["start_date"] > period["end_date"]:
        abort(400)
    session["loan_movement_workpaper_period"] = period
    return redirect(url_for(".index"))

@blueprint.get("/workpaper/export/<format_name>")
def export_workpaper(format_name):
    if format_name not in {"xlsx", "pdf"}:
        abort(404)
    manager, dataset = _selected_dataset()
    period = _report_period()
    if dataset is None or not all(period.get(key) for key in ("year_id", "start_date", "end_date")):
        return "กรุณาเลือก Dataset และกำหนดงวดรายงานก่อนส่งออก", 400, {"Content-Type": "text/plain; charset=utf-8"}
    report = run_workpaper_report(get_audit_context(manager, dataset.dataset_id), period["start_date"], period["end_date"], period["year_id"])
    if report.result.status == "insufficient_data" and report.rows:
        return "ไม่สามารถสร้างรายงานจากข้อมูลที่มีได้", 400, {"Content-Type": "text/plain; charset=utf-8"}
    try:
        content = build_xlsx(report.rows, period["end_date"]) if format_name == "xlsx" else build_pdf(report.rows, period["end_date"])
    except Exception as error:
        current_app.logger.exception("Unable to render 09.3 %s export", format_name)
        return f"ไม่สามารถสร้างไฟล์รายงานได้ (รหัสข้อผิดพลาด: {type(error).__name__})", 400, {"Content-Type": "text/plain; charset=utf-8"}
    mimetype = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if format_name == "xlsx" else "application/pdf"
    response = send_file(BytesIO(content), mimetype=mimetype, as_attachment=True, download_name=f"workpaper_s4_2_2_1_2_4.{format_name}", max_age=0)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response

@blueprint.get("/opening-balance/export/<format_name>")
def export_opening_balance(format_name):
    if format_name != "xlsx":
        abort(404)
    manager, dataset = _selected_dataset()
    if dataset is None:
        abort(400)
    report_period = _report_period()
    current_year = request.args.get("year_id", report_period.get("year_id", "")).strip()
    previous_year = request.args.get("prev_year_id", "").strip()
    if not previous_year and current_year.isascii() and current_year.isdigit() and len(current_year) == 4:
        previous_year = str(int(current_year) - 1)
    report = compare_opening_contracts(get_audit_context(manager, dataset.dataset_id), previous_year, current_year)
    rows = report.rows
    selected_status = _opening_status(request.args.get("opening_status", ""))
    if selected_status:
        rows = tuple(row for row in rows if row["check_status"] == selected_status)
    if not rows:
        return "ไม่มีรายการสำหรับส่งออก", 400, {"Content-Type": "text/plain; charset=utf-8"}
    response = send_file(
        BytesIO(build_movement_xlsx("09.2 เปรียบเทียบยอดยกมา", _opening_export_rows(rows))),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="09_2_opening_balance.xlsx",
        max_age=0,
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    return response

@blueprint.get("/contract-closing/export/<format_name>")
def export_contract_closing(format_name):
    if format_name not in {"xlsx", "pdf"}:
        abort(404)
    manager, dataset = _selected_dataset()
    if dataset is None:
        abort(400)
    period = _report_period()
    report = run_contract_closing_report(
        get_audit_context(manager, dataset.dataset_id),
        request.args.get("start_date", period.get("start_date", "")), request.args.get("end_date", period.get("end_date", "")),
        request.args.get("window_days", 7), request.args.get("loan_type", ""), request.args.get("conversion_status", ""), request.args.get("search", ""),
    )
    if not report.rows:
        return "ไม่มีรายการสำหรับส่งออก", 400, {"Content-Type": "text/plain; charset=utf-8"}
    content = build_closing_xlsx(report.rows) if format_name == "xlsx" else build_closing_pdf(report.rows)
    mimetype = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if format_name == "xlsx" else "application/pdf"
    response = send_file(BytesIO(content), mimetype=mimetype, as_attachment=True, download_name=f"09_4_contract_closing.{format_name}", max_age=0)
    response.headers["X-Content-Type-Options"] = "nosniff"; response.headers["Cache-Control"] = "no-store"
    return response

@blueprint.route("/<check_key>", methods=["GET", "POST"])
def subcheck(check_key):
    check = SUBCHECKS_BY_KEY.get(check_key)
    if check is None:
        abort(404)
    manager, dataset = _selected_dataset()
    report_period = _report_period()
    parameters = {"start_date": request.values.get("start_date", report_period.get("start_date", "")), "end_date": request.values.get("end_date", report_period.get("end_date", "")), "year_id": request.values.get("year_id", report_period.get("year_id", "")), "prev_year_id": request.values.get("prev_year_id", ""), "loan_id": request.values.get("loan_id", ""), "contract_id": request.values.get("contract_id", ""), "member_id": request.values.get("member_id", ""), "loan_type": request.values.get("loan_type", ""), "search": request.values.get("search", ""), "opening_status": request.values.get("opening_status", ""), "window_days": request.values.get("window_days", "7"), "conversion_status": request.values.get("conversion_status", "")}
    parameters["opening_status"] = _opening_status(parameters["opening_status"])
    result, rows, contract_summaries, loan_summaries, opening_rows = None, (), (), (), ()
    opening_totals = {"total": 0, "correct": 0, "errors": 0}
    if dataset:
        context = get_audit_context(manager, dataset.dataset_id)
        loan_types = available_loan_types(context) if check_key in {"movement", "contract-closing"} else ()
        loan_options = ()
        period_is_selected = bool(report_period.get("year_id") and report_period.get("start_date") and report_period.get("end_date"))
        if check_key == "movement" and (request.method == "POST" or request.args.get("run") == "1" or period_is_selected):
            report = run_movement_report(
                context,
                start_date=parameters["start_date"],
                end_date=parameters["end_date"],
                contract_id=parameters["contract_id"],
                member_id=parameters["member_id"],
                loan_type=parameters["loan_type"],
                search=parameters["search"],
            )
            result, rows, contract_summaries, loan_summaries = report.result, report.rows, report.contract_summaries, report.loan_summaries
        elif check_key == "opening-balance" and (request.method == "POST" or request.args.get("run") == "1" or report_period.get("year_id")):
            current_year = parameters["year_id"]
            previous_year = parameters["prev_year_id"] or (str(int(current_year) - 1) if current_year.isascii() and current_year.isdigit() and len(current_year) == 4 else "")
            parameters["prev_year_id"] = previous_year
            report = compare_opening_contracts(context, previous_year, current_year)
            result, opening_rows = report.result, report.rows
            if parameters["opening_status"]:
                opening_rows = tuple(
                    row for row in opening_rows
                    if row["check_status"] == parameters["opening_status"]
                )
            opening_totals = {"total": len(opening_rows), "correct": sum(row["check_status"] == "ถูกต้อง" for row in opening_rows)}
            opening_totals["errors"] = opening_totals["total"] - opening_totals["correct"]
        elif check_key == "workpaper" and period_is_selected:
            report = run_workpaper_report(context, parameters["start_date"], parameters["end_date"], parameters["year_id"])
            result, rows = report.result, report.rows
        elif check_key == "contract-closing":
            try:
                report = run_contract_closing_report(context, parameters["start_date"], parameters["end_date"], parameters["window_days"], parameters["loan_type"], parameters["conversion_status"], parameters["search"])
                result, rows = report.result, report.rows
            except Exception:  # Never expose a dataset/schema inconsistency as an HTTP 500.
                current_app.logger.exception("Unable to run 09.4 contract-closing report")
                result = run(context, check_key)
                rows = ()
        elif check_key != "movement":
            result = run(context, check_key)
    opening_rows, opening_pagination = _page(opening_rows, request.values.get("opening_page", 1))
    if check_key == "workpaper":
        detail_pagination = {"page": 1, "pages": 1, "total": len(rows)}
    else:
        rows, detail_pagination = _page(rows, request.values.get("detail_page", 1))
    contract_summaries, contract_pagination = _page(contract_summaries, request.values.get("contract_page", 1))
    loan_summaries, loan_pagination = _page(loan_summaries, request.values.get("loan_page", 1))
    pagination = {"detail": detail_pagination, "contract": contract_pagination, "loan": loan_pagination}
    def page_url(table, page):
        query = dict(parameters)
        query.update({"run": "1", "detail_page": detail_pagination["page"], "contract_page": contract_pagination["page"], "loan_page": loan_pagination["page"]})
        query[f"{table}_page"] = page
        return url_for(".subcheck", check_key=check_key, **query)
    return render_module_template("index.html", dataset=dataset, subchecks=SUBCHECKS, current=check,
                                  result=result, rows=rows, opening_rows=opening_rows, opening_totals=opening_totals, opening_pagination=opening_pagination, contract_summaries=contract_summaries, loan_summaries=loan_summaries, parameters=parameters, report_period=report_period, opening_status_options=OPENING_STATUS_OPTIONS, conversion_status_options=_CLOSING_STATUSES, loan_types=locals().get("loan_types", ()), loan_options=locals().get("loan_options", ()), format_money=_money, pagination=pagination, page_url=page_url)
