"""Web route for the technical demonstration module."""

from flask import Blueprint, current_app, render_template, request, session

from core.data_access import MissingSchemaError, get_audit_context
from core.export import ExportError, ExportLimits, build_export, download_response

from .audit_logic import TECHNICAL_LABEL, exception_items, run


blueprint = Blueprint("sample_completeness", __name__, template_folder="templates")
SUPPORTED_SOURCES = {"mem-loan-1.9", "synthetic-demo"}
EXPORT_FORMATS = {"csv", "xlsx"}


def _export_limits() -> ExportLimits:
    # Tests and deployments may lower the ceiling via app config; default is ExportLimits().
    max_rows = current_app.config.get("CATS_EXPORT_MAX_ROWS")
    return ExportLimits(max_rows=int(max_rows)) if max_rows else ExportLimits()


def _selected_dataset():
    manager = current_app.extensions["cats_dataset_manager"]
    dataset_id = session.get("dataset_id")
    return manager, (manager.get(dataset_id) if dataset_id else None)


@blueprint.get("/")
def index():
    manager, dataset = _selected_dataset()
    if dataset is None:
        return render_template("sample/index.html", dataset=None, tables=[], fields=[], result=None, error=None)
    if dataset.source_system not in SUPPORTED_SOURCES:
        return render_template(
            "sample/index.html", dataset=dataset, tables=[], fields=[], result=None,
            error=f"โมดูลนี้ไม่รองรับระบบต้นทาง {dataset.source_system}",
            selected_table="", selected_field="",
        )
    context = get_audit_context(manager, dataset.dataset_id)
    tables = context.table_names()
    selected_table = request.args.get("table", "")
    fields = context.field_names(selected_table) if selected_table in tables else []
    selected_field = request.args.get("field", "")
    result = None
    error = None
    if selected_table and selected_field:
        try:
            result = run(context, selected_table, selected_field)
        except MissingSchemaError as exc:
            error = str(exc)
    return render_template(
        "sample/index.html", dataset=dataset, tables=tables, fields=fields,
        selected_table=selected_table, selected_field=selected_field, result=result, error=error,
        export_max_rows=_export_limits().max_rows, technical_label=TECHNICAL_LABEL,
    )


@blueprint.get("/export")
def export():
    fmt = request.args.get("format", "")
    if fmt not in EXPORT_FORMATS:
        return "รูปแบบไฟล์ต้องเป็น csv หรือ xlsx", 400, {"Content-Type": "text/plain; charset=utf-8"}
    manager, dataset = _selected_dataset()
    if dataset is None:
        return "ยังไม่ได้เลือก Dataset ที่พร้อมใช้", 400, {"Content-Type": "text/plain; charset=utf-8"}
    if dataset.source_system not in SUPPORTED_SOURCES:
        return "โมดูลนี้ไม่รองรับระบบต้นทางของ Dataset", 400, {"Content-Type": "text/plain; charset=utf-8"}
    table = request.args.get("table", "")
    field = request.args.get("field", "")
    context = get_audit_context(manager, dataset.dataset_id)
    try:
        # run() and exception_items() both validate table/field against the SQLite schema.
        result = run(context, table, field)
        items = exception_items(context, table, field, result)
        exported = build_export(result, items, fmt, notice=TECHNICAL_LABEL, limits=_export_limits())
    except MissingSchemaError:
        return "ไม่พบตารางหรือฟิลด์นี้ใน Dataset", 400, {"Content-Type": "text/plain; charset=utf-8"}
    except ExportError as exc:
        # ExportError messages name fields and limits only, never data values.
        return f"ส่งออกผลไม่ได้: {exc}", 400, {"Content-Type": "text/plain; charset=utf-8"}
    return download_response(exported)
