"""Loan movement report (09.1) based on the confirmed contract movement schema."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from core.data_access import MissingSchemaError
from core.reporting import AuditResult

_MANIFEST = json.loads((Path(__file__).resolve().parent / "manifest.json").read_text(encoding="utf-8"))
MODULE_ID, MODULE_VERSION = _MANIFEST["id"], _MANIFEST["version"]
REPORT_ROW_LIMIT = 1000

@dataclass(frozen=True)
class SubCheck:
    key: str
    number: str
    title: str

@dataclass(frozen=True)
class MovementReport:
    result: AuditResult
    rows: tuple[dict[str, object], ...] = ()
    contract_summaries: tuple[dict[str, object], ...] = ()
    loan_summaries: tuple[dict[str, object], ...] = ()

@dataclass(frozen=True)
class WorkpaperReport:
    result: AuditResult
    rows: tuple[dict[str, object], ...] = ()

@dataclass(frozen=True)
class OpeningBalanceReport:
    result: AuditResult
    rows: tuple[dict[str, object], ...] = ()

@dataclass(frozen=True)
class ContractClosingReport:
    result: AuditResult
    rows: tuple[dict[str, object], ...] = ()

SUBCHECKS = (
    SubCheck("movement", "09.1", "รายงานรายการเคลื่อนไหวเงินกู้"),
    SubCheck("opening-balance", "09.2", "เปรียบเทียบยอดยกมา"),
    SubCheck("workpaper", "09.3", "สรุปกระดาษทำการเงินกู้"),
    SubCheck("contract-closing", "09.4", "ตรวจสอบการปิดสัญญากู้ใหม่"),
)
SUBCHECKS_BY_KEY = {item.key: item for item in SUBCHECKS}
REQUIRED = {
    "t_contract_d": ("CONTRACTID", "MEMBERID", "TRANDATE", "TRANTYPE", "REFERID", "DUEAMT", "BALANCEAMT", "INTDUE", "INTOVERDUE", "FEEDUE", "FEEOVERDUE", "ISSTATUS", "LINEID"),
    "t_contract": ("CONTRACTID", "MEMBERID", "LOANID"),
    "m_loan": ("LOANID", "LOANNAME", "LOANTYPE"),
    "member": ("MEMBC", "PRECODE", "MEMBN", "MEMBS"),
    "Prename": ("PRECODE", "MEMBP"),
    "T_recpay": ("RECPAYID", "NOTE"),
}

def _result(context, status, limitations, parameters, count=0):
    return AuditResult(MODULE_ID, MODULE_VERSION, context.dataset.dataset_id, context.dataset.snapshot_id,
        "09.1 รายงานรายการเคลื่อนไหวเงินกู้", "รายงานจาก T_CONTRACT_D ตามความสัมพันธ์ที่ผู้ใช้ยืนยัน",
        "รายการ T_CONTRACT_D สถานะ Y ในช่วง TRANDATE ที่ระบุ", status, count, count, 0, 0,
        parameters=parameters, limitations=tuple(limitations), source_identifiers=("t_contract_d.CONTRACTID", "t_contract_d.LINEID"))

def _date_key(value: str) -> str:
    if len(value) != 8 or not value.isascii() or not value.isdigit():
        raise ValueError("วันที่ต้องอยู่ในรูปแบบ DDMMYYYY")
    datetime.strptime(value[:4] + "2000", "%d%m%Y")
    return value[4:] + value[2:4] + value[:2]

def _quoted(context):
    context.require_fields({table: () for table in REQUIRED})
    result = {}
    for table, fields in REQUIRED.items():
        available = {name.casefold(): name for name in context.field_names(table)}
        missing = [field for field in fields if field.casefold() not in available]
        if missing:
            raise MissingSchemaError(f"Missing fields in {table}: {', '.join(missing)}")
        result[table] = {field: context.quote_field(table, available[field.casefold()]) for field in fields}
    return result, {table: context.quote_table(table) for table in REQUIRED}

def _sql(q, t):
    d, c, l, m, p, r = (q[name] for name in ("t_contract_d", "t_contract", "m_loan", "member", "Prename", "T_recpay"))
    date_key = f"(substr(d.{d['TRANDATE']}, 5, 4) || substr(d.{d['TRANDATE']}, 3, 2) || substr(d.{d['TRANDATE']}, 1, 2))"
    return f'''SELECT d.{d['CONTRACTID']} contract_id, d.{d['MEMBERID']} member_id,
      coalesce(p.{p['MEMBP']}, '') || coalesce(m.{m['MEMBN']}, '') || ' ' || coalesce(m.{m['MEMBS']}, '') member_name,
      l.{l['LOANNAME']} loan_name, l.{l['LOANTYPE']} loan_type, d.{d['TRANDATE']} trandate,
      d.{d['TRANTYPE']} trantype, d.{d['REFERID']} refer_id,
      coalesce(cast(d.{d['DUEAMT']} as numeric), 0) principal_amount,
      coalesce(cast(d.{d['INTDUE']} as numeric), 0) + coalesce(cast(d.{d['INTOVERDUE']} as numeric), 0) interest_amount,
      coalesce(cast(d.{d['FEEDUE']} as numeric), 0) + coalesce(cast(d.{d['FEEOVERDUE']} as numeric), 0) fee_amount,
      coalesce(cast(d.{d['BALANCEAMT']} as numeric), 0) balance_amount, r.{r['NOTE']} note, d.{d['LINEID']} line_id
    FROM {t['t_contract_d']} d
    INNER JOIN {t['t_contract']} c ON d.{d['CONTRACTID']} = c.{c['CONTRACTID']} AND d.{d['MEMBERID']} = c.{c['MEMBERID']}
    LEFT JOIN {t['m_loan']} l ON c.{c['LOANID']} = l.{l['LOANID']}
    LEFT JOIN {t['member']} m ON c.{c['MEMBERID']} = m.{m['MEMBC']}
    LEFT JOIN {t['Prename']} p ON m.{m['PRECODE']} = p.{p['PRECODE']}
    LEFT JOIN {t['T_recpay']} r ON d.{d['REFERID']} = r.{r['RECPAYID']} AND d.{d['TRANTYPE']} <> 'TRN'
    WHERE d.{d['ISSTATUS']} = 'Y' AND length(d.{d['TRANDATE']}) = 8
      AND d.{d['TRANDATE']} GLOB '[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]'
      AND {date_key} >= ? AND {date_key} <= ?
      AND (? = '' OR d.{d['CONTRACTID']} = ?) AND (? = '' OR d.{d['MEMBERID']} = ?)
      AND (? = '' OR l.{l['LOANTYPE']} = ?)
      AND (? = '' OR lower(coalesce(d.{d['CONTRACTID']}, '')) LIKE ? OR lower(coalesce(d.{d['MEMBERID']}, '')) LIKE ? OR lower(coalesce(d.{d['TRANDATE']}, '')) LIKE ? OR lower(coalesce(d.{d['TRANTYPE']}, '')) LIKE ? OR lower(coalesce(d.{d['REFERID']}, '')) LIKE ? OR lower(coalesce(l.{l['LOANID']}, '')) LIKE ? OR lower(coalesce(l.{l['LOANNAME']}, '')) LIKE ? OR lower(coalesce(l.{l['LOANTYPE']}, '')) LIKE ? OR lower(coalesce(m.{m['MEMBN']}, '')) LIKE ? OR lower(coalesce(m.{m['MEMBS']}, '')) LIKE ? OR lower(coalesce(p.{p['MEMBP']}, '')) LIKE ? OR lower(coalesce(r.{r['NOTE']}, '')) LIKE ? OR cast(d.{d['DUEAMT']} as text) LIKE ? OR cast(d.{d['INTDUE']} as text) LIKE ? OR cast(d.{d['INTOVERDUE']} as text) LIKE ? OR cast(d.{d['FEEDUE']} as text) LIKE ? OR cast(d.{d['FEEOVERDUE']} as text) LIKE ? OR cast(d.{d['BALANCEAMT']} as text) LIKE ?)
    ORDER BY d.{d['MEMBERID']}, d.{d['CONTRACTID']}, {date_key}, d.{d['LINEID']} LIMIT ?'''

def _detail_params(start_key, end_key, parameters):
    pattern = f"%{parameters['search'].lower()}%"
    return (start_key, end_key, parameters['contract_id'], parameters['contract_id'], parameters['member_id'], parameters['member_id'], parameters['loan_type'], parameters['loan_type'], parameters['search'], *([pattern] * 18), REPORT_ROW_LIMIT)

def _diagnostic_sql(q, t):
    d = q["t_contract_d"]
    date_key = f"(substr({d['TRANDATE']}, 5, 4) || substr({d['TRANDATE']}, 3, 2) || substr({d['TRANDATE']}, 1, 2))"
    return f'''SELECT
      count(*) total_in_period,
      sum(CASE WHEN {d['ISSTATUS']} = 'Y' THEN 1 ELSE 0 END) status_y_count,
      sum(CASE WHEN {d['ISSTATUS']} = 'Y' AND (? = '' OR {d['CONTRACTID']} = ?) AND (? = '' OR {d['MEMBERID']} = ?) THEN 1 ELSE 0 END) filter_match_count
    FROM {t['t_contract_d']}
    WHERE length({d['TRANDATE']}) = 8
      AND {d['TRANDATE']} GLOB '[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]'
      AND {date_key} >= ? AND {date_key} <= ?'''

def _summary_sql(q, t):
    d, c, l = q["t_contract_d"], q["t_contract"], q["m_loan"]
    date_key = f"(substr(d.{d['TRANDATE']}, 5, 4) || substr(d.{d['TRANDATE']}, 3, 2) || substr(d.{d['TRANDATE']}, 1, 2))"
    return f'''WITH scoped AS (
      SELECT d.{d['CONTRACTID']} contract_id, d.{d['MEMBERID']} member_id, {date_key} date_key,
        d.{d['LINEID']} line_id, d.{d['TRANTYPE']} trantype,
        coalesce(cast(d.{d['DUEAMT']} as numeric), 0) due_amount,
        coalesce(cast(d.{d['BALANCEAMT']} as numeric), 0) balance_amount
      FROM {t['t_contract_d']} d
      WHERE d.{d['ISSTATUS']} = 'Y' AND length(d.{d['TRANDATE']}) = 8
        AND d.{d['TRANDATE']} GLOB '[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]'
        AND {date_key} >= ? AND {date_key} <= ?
        AND (? = '' OR d.{d['CONTRACTID']} = ?) AND (? = '' OR d.{d['MEMBERID']} = ?)
    ), previous AS (
      SELECT d.{d['CONTRACTID']} contract_id, d.{d['MEMBERID']} member_id,
        coalesce(cast(d.{d['BALANCEAMT']} as numeric), 0) balance_amount,
        row_number() over (partition by d.{d['CONTRACTID']}, d.{d['MEMBERID']} order by {date_key} desc, d.{d['LINEID']} desc) rn
      FROM {t['t_contract_d']} d
      WHERE d.{d['ISSTATUS']} = 'Y' AND {date_key} < ?
    ), last_in_scope AS (
      SELECT *, row_number() over (partition by contract_id, member_id order by date_key desc, line_id desc) rn FROM scoped
    )
    SELECT s.contract_id, s.member_id, coalesce(l.{l['LOANID']}, '') loan_id, coalesce(l.{l['LOANNAME']}, '') loan_name, coalesce(l.{l['LOANTYPE']}, '') loan_type,
      coalesce(p.balance_amount, 0) opening_balance,
      sum(case when s.trantype = 'PAL' then s.due_amount else 0 end) increase_amount,
      sum(case when s.trantype = 'REL' then s.due_amount else 0 end) repayment_amount,
      max(case when z.rn = 1 then z.balance_amount end) closing_balance
    FROM scoped s
    INNER JOIN {t['t_contract']} c ON s.contract_id = c.{c['CONTRACTID']} AND s.member_id = c.{c['MEMBERID']}
    LEFT JOIN {t['m_loan']} l ON c.{c['LOANID']} = l.{l['LOANID']}
    LEFT JOIN previous p ON s.contract_id = p.contract_id AND s.member_id = p.member_id AND p.rn = 1
    LEFT JOIN last_in_scope z ON s.contract_id = z.contract_id AND s.member_id = z.member_id AND z.rn = 1
    WHERE (? = '' OR l.{l['LOANTYPE']} = ?)
    GROUP BY s.contract_id, s.member_id, l.{l['LOANID']}, l.{l['LOANNAME']}, l.{l['LOANTYPE']}, p.balance_amount
    ORDER BY loan_type, loan_id, s.member_id, s.contract_id LIMIT ?'''

def _decimal(value):
    try:
        return Decimal(str(value if value is not None else 0))
    except (InvalidOperation, ValueError):
        return Decimal(0)

def _loan_summaries(contract_summaries):
    totals = {}
    for row in contract_summaries:
        loan_id = row["loan_id"] or "ไม่ระบุรหัสเงินกู้"
        group = totals.setdefault(loan_id, {"loan_id": loan_id, "loan_name": row["loan_name"] or "ไม่ระบุชื่อเงินกู้", "loan_type": row["loan_type"] or "ไม่ระบุประเภทเงินกู้", "opening_balance": Decimal(0), "increase_amount": Decimal(0), "repayment_amount": Decimal(0), "closing_balance": Decimal(0), "contract_count": 0})
        group["opening_balance"] += _decimal(row["opening_balance"])
        group["increase_amount"] += _decimal(row["increase_amount"])
        group["repayment_amount"] += _decimal(row["repayment_amount"])
        group["closing_balance"] += _decimal(row["closing_balance"])
        group["contract_count"] += 1
    return tuple(totals[key] for key in sorted(totals))

def available_loan_types(context):
    try:
        q, t = _quoted(context)
    except MissingSchemaError:
        return ()
    l = q["m_loan"]
    rows = context.query(f"SELECT DISTINCT {l['LOANTYPE']} loan_type FROM {t['m_loan']} WHERE {l['LOANTYPE']} IS NOT NULL AND {l['LOANTYPE']} <> '' ORDER BY {l['LOANTYPE']}", limit=1000)
    return tuple(row["loan_type"] for row in rows)

def available_loans(context):
    try:
        q, t = _quoted(context)
    except MissingSchemaError:
        return ()
    l = q["m_loan"]
    rows = context.query(f"SELECT DISTINCT {l['LOANID']} loan_id, {l['LOANNAME']} loan_name FROM {t['m_loan']} WHERE {l['LOANID']} IS NOT NULL AND {l['LOANID']} <> '' ORDER BY {l['LOANNAME']}, {l['LOANID']}", limit=1000)
    return tuple(dict(row) for row in rows)

_OPENING_BALANCE_REQUIRED = {
    "t_contract_d": ("CONTRACTID", "TRANYMD", "LINEID", "YEARID", "BALANCEAMT", "ISSTATUS"),
    "t_contract": ("CONTRACTID", "LOANID"),
    "m_loan": ("LOANID", "LOANNAME"),
}

def _opening_balance_quoted(context):
    context.require_fields({table: () for table in _OPENING_BALANCE_REQUIRED})
    fields, tables = {}, {}
    for table, required in _OPENING_BALANCE_REQUIRED.items():
        available = {name.casefold(): name for name in context.field_names(table)}
        missing = [field for field in required if field.casefold() not in available]
        if missing:
            raise MissingSchemaError(f"Missing fields in {table}: {', '.join(missing)}")
        fields[table] = {field: context.quote_field(table, available[field.casefold()]) for field in required}
        tables[table] = context.quote_table(table)
    return fields, tables

def _opening_balance_sql(q, t):
    d, c, l = q["t_contract_d"], q["t_contract"], q["m_loan"]
    return f'''WITH latest_transaction AS (
      SELECT d.{d['CONTRACTID']} contract_id,
        coalesce(cast(d.{d['BALANCEAMT']} as numeric), 0) system_opening_amount,
        row_number() over (partition by d.{d['CONTRACTID']}
          order by d.{d['TRANYMD']} desc, d.{d['LINEID']} desc) rn
      FROM {t['t_contract_d']} d
      WHERE d.{d['ISSTATUS']} = 'Y' AND d.{d['YEARID']} <= ?
    )
    SELECT coalesce(l.{l['LOANID']}, '') loan_id, coalesce(l.{l['LOANNAME']}, '') loan_name,
      sum(x.system_opening_amount) system_opening_amount
    FROM latest_transaction x
    INNER JOIN {t['t_contract']} c ON c.{c['CONTRACTID']} = x.contract_id
    INNER JOIN {t['m_loan']} l ON l.{l['LOANID']} = c.{c['LOANID']}
    WHERE x.rn = 1 AND (? = '' OR l.{l['LOANID']} = ?)
    GROUP BY l.{l['LOANID']}, l.{l['LOANNAME']}
    ORDER BY loan_name, loan_id'''

def _opening_balance_result(context, status, limitations, parameters, count=0):
    return AuditResult(MODULE_ID, MODULE_VERSION, context.dataset.dataset_id, context.dataset.snapshot_id,
        "09.2 เปรียบเทียบยอดยกมา", "เปรียบเทียบยอดยกไปปีก่อนที่ผู้ใช้กรอกกับยอดล่าสุดของ T_CONTRACT_D แยกตาม M_LOAN",
        "ใช้ BALANCEAMT จากรายการ T_CONTRACT_D สถานะ Y และ YEARID ไม่เกินปีก่อนที่ผู้ใช้ระบุ; เลือก TRANYMD และ LINEID ล่าสุดต่อ CONTRACTID",
        status, count, count, 0, 0, parameters=parameters, limitations=tuple(limitations),
        source_identifiers=("t_contract_d.CONTRACTID", "t_contract_d.LINEID", "m_loan.LOANID"))

def run_opening_balance_report(context, prev_year_id: str, loan_id: str = "") -> OpeningBalanceReport:
    parameters = {"prev_year_id": prev_year_id.strip(), "loan_id": loan_id.strip()}
    if not parameters["prev_year_id"]:
        return OpeningBalanceReport(_opening_balance_result(context, "insufficient_data", ("ระบุปีบัญชีก่อนก่อนดึงยอดจากระบบ",), parameters))
    try:
        q, t = _opening_balance_quoted(context)
    except MissingSchemaError as error:
        return OpeningBalanceReport(_opening_balance_result(context, "insufficient_data", (str(error),), parameters))
    rows = tuple(dict(row) for row in context.query(_opening_balance_sql(q, t), (parameters["prev_year_id"], parameters["loan_id"], parameters["loan_id"]), limit=1000))
    if not rows:
        return OpeningBalanceReport(_opening_balance_result(context, "insufficient_data", ("ไม่พบรายการ T_CONTRACT_D สถานะ Y ในขอบเขตปีบัญชีและประเภทเงินกู้ที่เลือก",), parameters))
    return OpeningBalanceReport(_opening_balance_result(context, "completed_no_exception", (
        "ยอดยกไปปีก่อนเป็นข้อมูลที่ผู้ใช้กรอกในหน้าเว็บ และไม่ถูกเขียนกลับ Dataset หรือฐานข้อมูลต้นทาง",
        "การตีความ YEARID และ TRANYMD ยังรอยืนยันจากผู้สอบบัญชี",
    ), parameters, len(rows)), rows)

def run_movement_report(context, start_date: str, end_date: str, contract_id: str = "", member_id: str = "", loan_type: str = "", search: str = "") -> MovementReport:
    parameters = {"start_date": start_date, "end_date": end_date, "contract_id": contract_id.strip(), "member_id": member_id.strip(), "loan_type": loan_type.strip(), "search": search.strip()}
    try:
        start_key, end_key = _date_key(start_date), _date_key(end_date)
        if start_key > end_key:
            raise ValueError("วันเริ่มต้นต้องไม่หลังวันสิ้นสุด")
        q, t = _quoted(context)
    except (ValueError, MissingSchemaError) as error:
        return MovementReport(_result(context, "insufficient_data", (str(error),), parameters))
    rows = tuple(dict(row) for row in context.query(_sql(q, t), _detail_params(start_key, end_key, parameters), limit=REPORT_ROW_LIMIT))
    parameters["row_limit"] = REPORT_ROW_LIMIT
    if not rows:
        diagnostic = context.query(_diagnostic_sql(q, t), (parameters['contract_id'], parameters['contract_id'], parameters['member_id'], parameters['member_id'], start_key, end_key), limit=1)[0]
        parameters["diagnostics"] = dict(diagnostic)
        return MovementReport(_result(context, "insufficient_data", ("ไม่พบรายการ T_CONTRACT_D สถานะ Y ที่ผ่านเงื่อนไขช่วงงวด/สัญญา/สมาชิก",), parameters))
    contract_summaries = tuple(dict(row) for row in context.query(_summary_sql(q, t), (start_key, end_key, parameters['contract_id'], parameters['contract_id'], parameters['member_id'], parameters['member_id'], start_key, parameters['loan_type'], parameters['loan_type'], REPORT_ROW_LIMIT), limit=REPORT_ROW_LIMIT))
    return MovementReport(_result(context, "completed_no_exception", (
        "T_CONTRACT_D เป็นแหล่งรายการหลักตามที่ผู้ใช้ยืนยัน",
        "PAL และ REL ใช้คำนวณยอดกู้เพิ่มและยอดชำระตามรหัสที่ผู้ใช้ระบุ",
        "การเชื่อม REFERID กับ T_RECPAY และความหมายรหัสรายการอื่นยังรอยืนยันจากผู้สอบบัญชี",
    ), parameters, len(rows)), rows, contract_summaries, _loan_summaries(contract_summaries))

_WORKPAPER_REQUIRED = {
    "t_contract": ("CONTRACTID", "MEMBERID", "LOANID", "BALANCEAMT", "INTDUE", "INTOVERDUE", "FEEDUE", "FEEOVERDUE", "ISSTATUS"),
    "m_loan": ("LOANID", "LOANNAME", "LOANTYPE"),
    "t_contract_due": ("CONTRACTID", "DUEYMD", "DUEAMT", "BALANCEDUE", "INTDUE", "ISSTATUS"),
    "t_contract_d": ("CONTRACTID", "TRANYMD", "TRANTYPE", "DUEAMT", "ISSTATUS", "YEARID"),
}

def _workpaper_quoted(context):
    context.require_fields({table: () for table in _WORKPAPER_REQUIRED})
    fields, tables = {}, {}
    for table, required in _WORKPAPER_REQUIRED.items():
        available = {name.casefold(): name for name in context.field_names(table)}
        missing = [field for field in required if field.casefold() not in available]
        if missing:
            raise MissingSchemaError(f"Missing fields in {table}: {', '.join(missing)}")
        fields[table] = {field: context.quote_field(table, available[field.casefold()]) for field in required}
        tables[table] = context.quote_table(table)
    return fields, tables

def _next_year_key(as_of_key: str) -> str:
    try:
        return f"{datetime.strptime(as_of_key, '%Y%m%d').replace(year=int(as_of_key[:4]) + 1):%Y%m%d}"
    except ValueError:
        raise ValueError("วันสิ้นปีบัญชีไม่ถูกต้อง") from None

def _workpaper_sql(q, t):
    c, l, d, x = q["t_contract"], q["m_loan"], q["t_contract_due"], q["t_contract_d"]
    return f'''WITH contract_scope AS (
      SELECT c.{c['CONTRACTID']} contract_id, c.{c['MEMBERID']} member_id,
        coalesce(l.{l['LOANTYPE']}, '') loan_type, coalesce(l.{l['LOANNAME']}, '') loan_name,
        coalesce(cast(c.{c['BALANCEAMT']} as numeric), 0) balance_amt,
        coalesce(cast(c.{c['FEEDUE']} as numeric), 0) + coalesce(cast(c.{c['FEEOVERDUE']} as numeric), 0) fee_receivable
      FROM {t['t_contract']} c
      LEFT JOIN {t['m_loan']} l ON c.{c['LOANID']} = l.{l['LOANID']}
      WHERE c.{c['ISSTATUS']} = 'Y'
    ), due_by_contract AS (
      SELECT d.{d['CONTRACTID']} contract_id,
        sum(CASE WHEN d.{d['DUEYMD']} <= ? THEN coalesce(cast(d.{d['BALANCEDUE']} as numeric), 0) ELSE 0 END) overdue_principal,
        sum(CASE WHEN d.{d['DUEYMD']} > ? AND d.{d['DUEYMD']} <= ? THEN coalesce(cast(d.{d['BALANCEDUE']} as numeric), 0) ELSE 0 END) next_year_principal,
        sum(CASE WHEN d.{d['DUEYMD']} > ? THEN coalesce(cast(d.{d['BALANCEDUE']} as numeric), 0) ELSE 0 END) long_term_principal,
        sum(coalesce(cast(d.{d['BALANCEDUE']} as numeric), 0)) principal_total,
        sum(CASE WHEN d.{d['DUEYMD']} >= ? AND d.{d['DUEYMD']} <= ? THEN coalesce(cast(d.{d['DUEAMT']} as numeric), 0) ELSE 0 END) due_in_year,
        sum(CASE WHEN d.{d['DUEYMD']} >= ? AND d.{d['DUEYMD']} <= ? THEN coalesce(cast(d.{d['INTDUE']} as numeric), 0) ELSE 0 END) interest_under_five,
        sum(CASE WHEN d.{d['DUEYMD']} < ? THEN coalesce(cast(d.{d['INTDUE']} as numeric), 0) ELSE 0 END) interest_over_five
      FROM {t['t_contract_due']} d
      WHERE d.{d['ISSTATUS']} = 'Y'
      GROUP BY d.{d['CONTRACTID']}
    ), paid_by_contract AS (
      SELECT x.{x['CONTRACTID']} contract_id,
        sum(coalesce(cast(x.{x['DUEAMT']} as numeric), 0)) paid_amt
      FROM {t['t_contract_d']} x
      WHERE x.{x['ISSTATUS']} = 'Y' AND x.{x['YEARID']} = ? AND x.{x['TRANTYPE']} IN ('PAL', 'S2L')
      GROUP BY x.{x['CONTRACTID']}
    ), per_contract AS (
      SELECT s.*, coalesce(d.overdue_principal, 0) overdue_principal, coalesce(d.next_year_principal, 0) next_year_principal,
        coalesce(d.long_term_principal, 0) long_term_principal, coalesce(d.principal_total, 0) principal_total,
        coalesce(d.due_in_year, 0) due_in_year, coalesce(d.interest_under_five, 0) interest_under_five,
        coalesce(d.interest_over_five, 0) interest_over_five, coalesce(p.paid_amt, 0) paid_amt
      FROM contract_scope s
      LEFT JOIN due_by_contract d ON s.contract_id = d.contract_id
      LEFT JOIN paid_by_contract p ON s.contract_id = p.contract_id
    )
    SELECT loan_type, loan_name,
      count(DISTINCT CASE WHEN balance_amt > 0 THEN member_id END) debtor_member_count,
      count(DISTINCT CASE WHEN balance_amt > 0 THEN contract_id END) debtor_contract_count,
      sum(overdue_principal) overdue_principal, sum(next_year_principal) next_year_principal,
      sum(long_term_principal) long_term_principal, sum(principal_total) principal_total,
      sum(interest_under_five) interest_under_five, sum(interest_over_five) interest_over_five,
      sum(interest_under_five + interest_over_five) interest_total, sum(fee_receivable) fee_receivable,
      sum(due_in_year) due_in_year,
      sum(CASE WHEN paid_amt <= due_in_year THEN paid_amt ELSE due_in_year END) paid_on_schedule,
      sum(CASE WHEN paid_amt > due_in_year THEN paid_amt - due_in_year ELSE 0 END) paid_early
    FROM per_contract
    GROUP BY loan_type, loan_name
    ORDER BY loan_type, loan_name'''

def _workpaper_result(context, status, limitations, parameters, count=0):
    return AuditResult(MODULE_ID, MODULE_VERSION, context.dataset.dataset_id, context.dataset.snapshot_id,
        "09.3 สรุปเงินให้สมาชิกกู้ ณ วันสิ้นปีบัญชี", "สรุปตามประเภทและชื่อเงินกู้จากสัญญา งวดชำระ และรายการเคลื่อนไหวที่ผู้ใช้ระบุ",
        "สัญญา/งวด/รายการสถานะ Y ตามงวดและวันสิ้นปีที่กำหนด", status, count, count, 0, 0,
        parameters=parameters, limitations=tuple(limitations), source_identifiers=("t_contract.CONTRACTID", "t_contract_due.CONTRACTID", "t_contract_d.CONTRACTID"))

def run_workpaper_report(context, start_date: str, end_date: str, year_id: str) -> WorkpaperReport:
    parameters = {"start_date": start_date, "end_date": end_date, "year_id": year_id.strip()}
    try:
        start_key, as_of_key = _date_key(start_date), _date_key(end_date)
        if start_key > as_of_key or not parameters["year_id"]:
            raise ValueError("ระบุปีบัญชีและช่วงวันที่รายงานให้ถูกต้อง")
        next_year_key = _next_year_key(as_of_key)
        five_year_key = f"{int(as_of_key[:4]) - 5:04d}{as_of_key[4:]}"
        q, t = _workpaper_quoted(context)
    except (ValueError, MissingSchemaError) as error:
        return WorkpaperReport(_workpaper_result(context, "insufficient_data", (str(error),), parameters))
    parameters.update({"as_of_date": as_of_key, "next_year_date": next_year_key})
    rows = tuple(dict(row) for row in context.query(
        _workpaper_sql(q, t), (as_of_key, as_of_key, next_year_key, next_year_key, start_key, as_of_key, five_year_key, as_of_key, five_year_key, parameters["year_id"]), limit=1000
    ))
    if not rows:
        return WorkpaperReport(_workpaper_result(context, "insufficient_data", ("ไม่พบสัญญาสถานะ Y สำหรับสรุปรายงาน",), parameters))
    totals = {"loan_type": "", "loan_name": "รวมทั้งสิ้น"}
    numeric_keys = tuple(key for key in rows[0] if key not in ("loan_type", "loan_name"))
    for key in numeric_keys:
        totals[key] = sum((_decimal(row[key]) for row in rows), Decimal(0))
    # A member with multiple contracts (or loan types) is one debtor in the grand total.
    c = q["t_contract"]
    total_members = context.query(
        f'''SELECT count(DISTINCT {c['MEMBERID']}) debtor_member_count
            FROM {t['t_contract']}
            WHERE {c['ISSTATUS']} = 'Y' AND coalesce(cast({c['BALANCEAMT']} as numeric), 0) > 0''',
        limit=1,
    )
    totals["debtor_member_count"] = total_members[0]["debtor_member_count"] if total_members else 0
    return WorkpaperReport(_workpaper_result(context, "completed_no_exception", (
        "อายุดอกเบี้ยค้างรับคำนวณจาก DUEYMD ของ T_CONTRACT_DUE เทียบวันสิ้นปี; ไม่ใช้ INTDUE/INTOVERDUE เป็นอายุหนี้โดยตรง",
        "ชำระตามกำหนดและก่อนกำหนดคำนวณแบบยอดสะสมระดับสัญญา: paid_amt เทียบ due_in_year ตามกติกาที่ระบุ",
    ), parameters, len(rows)), rows + (totals,))

def compare_opening_contracts(context, previous_year, current_year):
    parameters = {"prev_year_id": previous_year, "year_id": current_year}
    required = {"t_contract_d": ("CONTRACTID", "MEMBERID", "TRANYMD", "LINEID", "YEARID", "ISSTATUS", "BALANCEAMT", "INTDUE", "INTOVERDUE", "FEEDUE", "FEEOVERDUE")}
    try:
        if not previous_year or not current_year or previous_year >= current_year:
            raise ValueError("กรุณาระบุปีก่อนและปีปัจจุบันให้ถูกต้อง")
        context.require_fields(required)
        table = context.quote_table("t_contract_d")
        fields = {name: context.quote_field("t_contract_d", name) for name in required["t_contract_d"]}
    except (ValueError, MissingSchemaError) as error:
        return OpeningBalanceReport(_opening_balance_result(context, "insufficient_data", (str(error),), parameters))
    f = fields
    sql = f'''WITH ranked AS (SELECT {f['CONTRACTID']} contract_id, {f['MEMBERID']} member_id, {f['YEARID']} year_id,
      {f['TRANYMD']} tran_date, {f['LINEID']} line_id, {f['BALANCEAMT']} principal,
      {f['INTDUE']} interest_due, {f['INTOVERDUE']} interest_overdue,
      {f['FEEDUE']} fee_due, {f['FEEOVERDUE']} fee_overdue,
      ROW_NUMBER() OVER (PARTITION BY trim({f['CONTRACTID']}), CASE WHEN {f['YEARID']} = ? THEN 1 ELSE 0 END
        ORDER BY CASE WHEN {f['YEARID']} = ? THEN {f['TRANYMD']} END ASC,
                 CASE WHEN {f['YEARID']} = ? THEN {f['LINEID']} END ASC,
                 {f['TRANYMD']} DESC, {f['LINEID']} DESC) rn
      FROM {table} WHERE trim({f['ISSTATUS']}) = ? AND ({f['YEARID']} <= ? OR {f['YEARID']} = ?)
    ) SELECT * FROM ranked WHERE rn = 1 ORDER BY trim(contract_id), year_id LIMIT ? OFFSET ?'''
    records = []
    offset = 0
    while True:
        page = context.query(sql, (current_year, current_year, current_year, "Y", previous_year, current_year, 10000, offset), limit=10000)
        records.extend(page)
        if len(page) < 10000:
            break
        offset += len(page)
    previous, current = {}, {}
    for raw in records:
        row = dict(raw); key = str(row["contract_id"] or "").strip()
        if not key: return OpeningBalanceReport(_opening_balance_result(context, "insufficient_data", ("พบเลขสัญญาว่าง",), parameters))
        year = str(row["year_id"] or "").strip()
        if year <= previous_year: previous[key] = row
        if year == current_year: current.setdefault(key, row)
    rows = []
    try:
        for key in sorted(previous.keys() | current.keys()):
            a, b = previous.get(key), current.get(key)
            def amounts(record):
                if record is None: return None
                values = [Decimal(str(record[name])) for name in ("principal", "interest_due", "interest_overdue", "fee_due", "fee_overdue")]
                if not all(value.is_finite() for value in values): raise ValueError("invalid amount")
                return (values[0], values[1] + values[2], values[3] + values[4])
            old, new = amounts(a), amounts(b)
            diff = tuple(new[i] - old[i] for i in range(3)) if old and new else None
            status = "ไม่พบในงวดปัจจุบัน" if not b else "โผล่ในงวดปัจจุบัน" if not a else "ถูกต้อง" if all(value == 0 for value in diff) else "ยอดไม่ตรง"
            rows.append({"contract_id": key, "member_id": (b or a)["member_id"], "previous": old, "current": new, "diff": diff, "check_status": status})
    except (InvalidOperation, ValueError, TypeError):
        return OpeningBalanceReport(_opening_balance_result(context, "insufficient_data", ("พบยอดเงินว่างหรือรูปแบบไม่ถูกต้อง",), parameters))
    if not rows: return OpeningBalanceReport(_opening_balance_result(context, "insufficient_data", ("ไม่พบรายการในงวดที่กำหนด",), parameters))
    errors = sum(row["check_status"] != "ถูกต้อง" for row in rows)
    result = _opening_balance_result(context, "completed_with_exception" if errors else "completed_no_exception", ("ยอดงวดปัจจุบันใช้รายการแรกของปี ซึ่งอาจรวมผลของรายการเคลื่อนไหวแล้ว",), parameters, len(rows))
    return OpeningBalanceReport(result, tuple(rows))

def run(context, check_key: str) -> AuditResult:
    if check_key not in SUBCHECKS_BY_KEY:
        raise KeyError(check_key)
    return _result(context, "insufficient_data", ("ระบุวันเริ่มต้นและวันสิ้นสุดก่อนสร้างรายงาน 09.1",), {})

_CLOSING_REQUIRED = {
    "t_contract": ("CONTRACTID", "MEMBERID", "LOANID", "ALLOWAMT", "BALANCEAMT", "LOANNET", "ISDEDUCT", "INTDUE", "INTOVERDUE", "FEEDUE", "FEEOVERDUE", "ISSTATUS"),
    "t_contract_d": ("CONTRACTID", "MEMBERID", "TRANYMD", "ISSTATUS", "LINEID"),
    "t_contract_due": ("CONTRACTID", "BALANCEDUE", "ISSTATUS"),
    "t_gua": ("CONTRACTID", "ISSTATUS"),
    "m_loan": ("LOANID", "LOANNAME", "LOANTYPE"),
    "member": ("MEMBC", "PRECODE", "MEMBN", "MEMBS"),
    "Prename": ("PRECODE", "MEMBP"),
}
_CLOSING_STATUSES = ("ปกติ (ปิด-เปิดวันเดียวกัน)", "เฝ้าระวัง: ปิด-เปิดข้ามวัน", "ผิดปกติ: สัญญาเก่ายังไม่ปิด/มียอดค้าง", "ตรวจสอบเพิ่ม: ไม่พบสัญญาเก่าในช่วงเวลา")

def _trim(value):
    return str(value or "").strip()

def _tranymd_date(value):
    value = _trim(value)
    if len(value) != 8 or not value.isascii() or not value.isdigit():
        return None
    year = int(value[:4])
    if year >= 2400:
        year -= 543
    try:
        return datetime.strptime(f"{year:04d}{value[4:]}", "%Y%m%d").date()
    except ValueError:
        return None

def _closing_result(context, status, limitations, parameters, count, exceptions=0, untestable=0):
    return AuditResult(MODULE_ID, MODULE_VERSION, context.dataset.dataset_id, context.dataset.snapshot_id,
        "09.4 ตรวจสอบการปิดสัญญากู้ใหม่ (เข้าข่ายแปลงหนี้)",
        "จับคู่สัญญาใหม่ ISDEDUCT='Y' กับสัญญาเดิมของสมาชิกเดียวกันจาก MIN/MAX(TRANYMD)",
        "สัญญาใหม่ที่เปิดในช่วงวันที่ที่ระบุ และสัญญาเก่าที่ปิดภายในระยะวันยอมรับ", status,
        count, count - untestable, exceptions, untestable, parameters=parameters,
        limitations=tuple(limitations), source_identifiers=("t_contract.CONTRACTID", "t_contract_d.LINEID"))

def run_contract_closing_report(context, start_date="", end_date="", window_days=7, loan_type="", conversion_status="", search="") -> ContractClosingReport:
    parameters = {"start_date": start_date, "end_date": end_date, "window_days": window_days, "loan_type": loan_type, "conversion_status": conversion_status, "search": search}
    try:
        start, end = _tranymd_date(_date_key(start_date)), _tranymd_date(_date_key(end_date))
        window_days = int(window_days)
        if not start or not end or start > end or not 0 <= window_days <= 366:
            raise ValueError("ระบุช่วงวันที่และระยะวันยอมรับ (0–366) ให้ถูกต้อง")
        context.require_fields(_CLOSING_REQUIRED)
        q = {table: {field: context.quote_field(table, field) for field in fields} for table, fields in _CLOSING_REQUIRED.items()}
        t = {table: context.quote_table(table) for table in _CLOSING_REQUIRED}
    except (MissingSchemaError, ValueError) as error:
        return ContractClosingReport(_closing_result(context, "insufficient_data", (str(error),), parameters, 0))
    c, d, due, g, l, m, p = (q[key] for key in ("t_contract", "t_contract_d", "t_contract_due", "t_gua", "m_loan", "member", "Prename"))
    normalized_date = f"CASE WHEN length(trim({d['TRANYMD']}))=8 AND trim({d['TRANYMD']}) GLOB '[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]' THEN printf('%04d', CASE WHEN cast(substr(trim({d['TRANYMD']}), 1, 4) as integer) >= 2400 THEN cast(substr(trim({d['TRANYMD']}), 1, 4) as integer)-543 ELSE cast(substr(trim({d['TRANYMD']}), 1, 4) as integer) END) || substr(trim({d['TRANYMD']}), 5, 4) END"
    sql = f'''WITH movement_dates AS (
      SELECT trim({d['CONTRACTID']}) contract_id, trim({d['MEMBERID']}) member_id,
        min({normalized_date}) first_ymd, max({normalized_date}) last_ymd
      FROM {t['t_contract_d']} WHERE trim({d['ISSTATUS']})='Y' GROUP BY trim({d['CONTRACTID']}), trim({d['MEMBERID']})
    ), due_balances AS (
      SELECT trim({due['CONTRACTID']}) contract_id, sum(coalesce(cast({due['BALANCEDUE']} as numeric), 0)) due_balance
      FROM {t['t_contract_due']} WHERE trim({due['ISSTATUS']})='Y' GROUP BY trim({due['CONTRACTID']})
    ), active_guarantees AS (
      SELECT DISTINCT trim({g['CONTRACTID']}) contract_id FROM {t['t_gua']} WHERE trim({g['ISSTATUS']})='Y'
    ) SELECT c.{c['CONTRACTID']} contract_id, c.{c['MEMBERID']} member_id, c.{c['LOANID']} loan_id,
      c.{c['ISDEDUCT']} is_deduct, c.{c['ISSTATUS']} contract_status, c.{c['ALLOWAMT']} allow_amount, c.{c['LOANNET']} loan_net,
      c.{c['BALANCEAMT']} balance_amount, c.{c['INTDUE']} int_due, c.{c['INTOVERDUE']} int_overdue, c.{c['FEEDUE']} fee_due, c.{c['FEEOVERDUE']} fee_overdue,
      d.first_ymd, d.last_ymd, coalesce(l.{l['LOANNAME']}, '') loan_name, coalesce(l.{l['LOANTYPE']}, '') loan_type,
      coalesce(p.{p['MEMBP']}, '') || coalesce(m.{m['MEMBN']}, '') || ' ' || coalesce(m.{m['MEMBS']}, '') member_name,
      coalesce(b.due_balance, 0) due_balance, CASE WHEN a.contract_id IS NULL THEN 0 ELSE 1 END has_active_guarantee
      FROM {t['t_contract']} c JOIN movement_dates d ON d.contract_id=trim(c.{c['CONTRACTID']}) AND d.member_id=trim(c.{c['MEMBERID']})
      LEFT JOIN {t['m_loan']} l ON l.{l['LOANID']}=c.{c['LOANID']}
      LEFT JOIN {t['member']} m ON m.{m['MEMBC']}=c.{c['MEMBERID']}
      LEFT JOIN {t['Prename']} p ON p.{p['PRECODE']}=m.{m['PRECODE']}
      LEFT JOIN due_balances b ON b.contract_id=trim(c.{c['CONTRACTID']}) LEFT JOIN active_guarantees a ON a.contract_id=trim(c.{c['CONTRACTID']})
      ORDER BY c.{c['MEMBERID']}, c.{c['CONTRACTID']} LIMIT {REPORT_ROW_LIMIT}'''
    try:
        raw_rows = tuple(dict(row) for row in context.query(sql, limit=REPORT_ROW_LIMIT))
    except Exception as error:
        return ContractClosingReport(_closing_result(context, "insufficient_data", (f"ไม่สามารถอ่านข้อมูลตรวจสอบ 09.4 ได้ ({type(error).__name__})",), parameters, 0))
    contracts = {}
    for row in raw_rows:
        key, first_date, last_date = (_trim(row["contract_id"]), _tranymd_date(row["first_ymd"]), _tranymd_date(row["last_ymd"]))
        if not key or not first_date or not last_date:
            continue
        contracts[key] = {**row, "first_date": first_date, "last_date": last_date}
    new_profiles = [row for row in contracts.values() if _trim(row["is_deduct"]) == "Y" and start <= row["first_date"] <= end and (not loan_type or _trim(row["loan_type"]) == loan_type)]
    if not new_profiles:
        return ContractClosingReport(_closing_result(context, "insufficient_data", ("ไม่พบสัญญาใหม่ ISDEDUCT='Y' ที่มี MIN(TRANYMD) ในช่วงวันที่เลือก",), parameters, 0))
    rows = []
    for new in new_profiles:
        candidates = [old for old in contracts.values() if _trim(old["member_id"]) == _trim(new["member_id"]) and _trim(old["contract_id"]) != _trim(new["contract_id"]) and _trim(old["is_deduct"]) != "Y" and old["first_date"] <= new["first_date"] and abs((old["last_date"] - new["first_date"]).days) <= window_days]
        for old in candidates or (None,):
            values = [old[key] for key in ("balance_amount", "int_due", "int_overdue", "fee_due", "fee_overdue", "due_balance")] if old else []
            amounts = [_decimal(value) for value in values]
            unsettled = bool(old) and (_trim(old["contract_status"]) != "C" or any(value > 0 for value in amounts))
            day_diff = (new["first_date"] - old["last_date"]).days if old else None
            status = _CLOSING_STATUSES[3] if not old else _CLOSING_STATUSES[2] if unsettled else _CLOSING_STATUSES[0] if day_diff == 0 else _CLOSING_STATUSES[1]
            row = {"member_id": _trim(new["member_id"]), "member_name": _trim(new["member_name"]), "old_contract_id": _trim(old["contract_id"]) if old else "", "old_close_date": old["last_date"].isoformat() if old else "", "old_status": _trim(old["contract_status"]) if old else "", "old_balance": amounts[0] if old else Decimal(0), "old_interest": (amounts[1] + amounts[2]) if old else Decimal(0), "old_fee": (amounts[3] + amounts[4]) if old else Decimal(0), "old_due_balance": amounts[5] if old else Decimal(0), "has_active_guarantee": bool(old and old["has_active_guarantee"]), "new_contract_id": _trim(new["contract_id"]), "new_open_date": new["first_date"].isoformat(), "allow_amount": _decimal(new["allow_amount"]), "loan_net": _decimal(new["loan_net"]), "loan_type": _trim(new["loan_type"]), "day_diff": day_diff, "conversion_status": status}
            haystack = " ".join(str(row[key]).lower() for key in ("member_id", "old_contract_id", "new_contract_id", "member_name"))
            if (not conversion_status or status == conversion_status) and (not search or search.lower() in haystack): rows.append(row)
    if not rows:
        return ContractClosingReport(_closing_result(context, "insufficient_data", ("ไม่พบคู่สัญญาตามตัวกรองที่เลือก",), parameters, 0))
    exceptions = sum(row["conversion_status"] in _CLOSING_STATUSES[1:] for row in rows)
    return ContractClosingReport(_closing_result(context, "completed_with_exception" if exceptions else "completed_no_exception", ("ใช้ MIN/MAX(TRANYMD) เท่านั้น; ไม่ใช้ CONTRACTDATE หรือ ISOLD", "สมาชิกอาจมีคู่สัญญาเก่ามากกว่าหนึ่งคู่ในช่วงเวลา จึงต้องให้ผู้สอบบัญชียืนยันความสัมพันธ์", "ข้อมูล TRANYMD ที่รูปแบบไม่ถูกต้องไม่นำมาจับคู่"), parameters, len(rows), exceptions), tuple(rows))
