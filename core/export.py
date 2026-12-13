"""Export an AuditResult plus structured result items as CSV or Excel (.xlsx).

Reusable by any audit module: the caller supplies an ``AuditResult`` and a
``ResultItems`` (column names + an iterable of rows). Nothing here knows about
table or field names. Files are built in memory and returned as bytes for an
HTTP download; nothing is written to disk or to the source SQLite.

Safety rules applied to every exported text value (metadata and items):
- spreadsheet formula injection is neutralised by prefixing ``'`` when the text
  starts with ``= + - @`` (or full-width variants, ``|``), or with whitespace /
  control characters followed by one of those, or with tab / CR; plain numeric
  literals such as ``-5.00`` are left unchanged because they cannot be formulas;
- control characters that Excel cannot store are replaced with U+FFFD;
- each cell is capped at ``max_cell_chars``; rows at ``max_rows``; total text at
  ``max_total_chars``. Truncation is recorded in the file.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal
import csv
import io
import json
import re
from typing import Any, Iterable, Iterator, Sequence

from .reporting import AuditResult


EXPORT_FORMAT_VERSION = "1"
FORMATS = {"csv", "xlsx"}
MIMETYPES = {
    "csv": "text/csv; charset=utf-8",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}
DEFAULT_NOTICE = "ผลตรวจสอบเป็นข้อสังเกตให้ผู้สอบบัญชีพิจารณา ไม่ใช่ข้อสรุปความผิดปกติหรือการทุจริต"
MAX_COLUMNS = 100
# Excel keeps 15 significant digits; integers at or beyond this are written as text so no digit is lost.
EXCEL_MAX_EXACT_INT = 10**15
# Metadata is never cut silently: a longer value is rejected (source identifiers are listed partially).
MAX_METADATA_CHARS = 32_000

_TRIGGERS = frozenset("=+-@|＝＋－＠")
_NUMERIC = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
# Characters Excel/openpyxl refuse (XML 1.0 illegal); \t \n \r are allowed.
_ILLEGAL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff￾￿]")
_LEADING_JUNK = re.compile(r"^[\s\x00-\x1f\x7f ​-‏   　﻿]+")
_FILENAME_UNSAFE = re.compile(r"[^A-Za-z0-9._-]+")


class ExportError(ValueError):
    """The export request or the supplied items are malformed."""


@dataclass(frozen=True)
class ResultItems:
    """Structured result rows supplied by a module.

    ``rows`` may be a generator; at most ``max_rows + 1`` rows are consumed.
    ``total`` is how many items the module found in total (e.g. the exception
    count), so a truncated export can say "N of total".
    """

    columns: Sequence[str]
    rows: Iterable[Sequence[Any]]
    total: int
    description: str = "รายการผล"


@dataclass(frozen=True)
class ExportLimits:
    max_rows: int = 10_000
    max_cell_chars: int = 32_000          # Excel's own cell limit is 32,767
    max_total_chars: int = 20_000_000     # bounds memory for the whole file

    def __post_init__(self) -> None:
        if not 1 <= self.max_rows <= 1_000_000:
            raise ExportError("max_rows must be between 1 and 1,000,000")
        if not 1 <= self.max_cell_chars <= 32_767:
            raise ExportError("max_cell_chars must be between 1 and 32,767")
        if self.max_total_chars < 1:
            raise ExportError("max_total_chars must be positive")


@dataclass(frozen=True)
class ExportFile:
    content: bytes
    filename: str
    mimetype: str
    exported_count: int
    total_count: int
    truncated: bool
    truncation_reason: str | None
    cells_shortened: int


def neutralize_text(text: str) -> str:
    """Make a text value inert in spreadsheet applications."""
    if not text:
        return text
    if _NUMERIC.fullmatch(text):
        return text
    # Decide on the ORIGINAL text, so a leading control character still triggers the prefix
    # after it is replaced below.
    stripped = _LEADING_JUNK.sub("", text)
    dangerous = text[0] in "\t\r" or text[0] in _TRIGGERS or (bool(stripped) and stripped[0] in _TRIGGERS)
    text = _ILLEGAL.sub("�", text)
    return "'" + text if dangerous else text


def _cell(value: Any, limits: ExportLimits, counter: list[int]) -> Any:
    """Convert one value to a safe CSV/XLSX cell value (str, int, float or None)."""
    if value is None:
        return None
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, int):
        return value if -EXCEL_MAX_EXACT_INT < value < EXCEL_MAX_EXACT_INT else str(value)
    if isinstance(value, float):
        return value if value == value and value not in (float("inf"), float("-inf")) else str(value)
    if isinstance(value, Decimal):
        text = format(value, "f")  # keep every digit; never binary float
    elif isinstance(value, (bytes, bytearray, memoryview)):
        text = f"<BLOB {len(bytes(value))} bytes>"
    elif isinstance(value, (datetime, date)):
        text = value.isoformat()
    else:
        text = str(value)
    if len(text) > limits.max_cell_chars:
        counter[0] += 1
        text = text[: limits.max_cell_chars - 1] + "…"
    return neutralize_text(text)


def safe_filename(result: AuditResult, fmt: str, exported_at: datetime) -> str:
    parts = [
        "cats",
        _FILENAME_UNSAFE.sub("_", result.module_id).strip("._-")[:40] or "module",
        _FILENAME_UNSAFE.sub("_", result.dataset_id).strip("._-")[:40] or "dataset",
        exported_at.strftime("%Y%m%dT%H%M%SZ"),
    ]
    return "_".join(parts) + "." + fmt


def _collect_rows(items: ResultItems, limits: ExportLimits, counter: list[int]) -> tuple[list[list[Any]], bool, str | None, int]:
    """Consume at most max_rows (+1 to detect more); never the whole iterable."""
    width = len(items.columns)
    rows: list[list[Any]] = []
    used_chars = 0
    truncated = False
    reason = None
    seen_more = False
    iterator: Iterator[Sequence[Any]] = iter(items.rows)
    for raw in iterator:
        if len(rows) >= limits.max_rows:
            seen_more = True
            truncated, reason = True, f"จำกัดสูงสุด {limits.max_rows:,} รายการต่อไฟล์"
            break
        if isinstance(raw, (str, bytes)) or len(raw) != width:
            raise ExportError("each result row must have one value per column")
        row = [_cell(value, limits, counter) for value in raw]
        row_chars = sum(len(v) if isinstance(v, str) else 12 for v in row)
        if used_chars + row_chars > limits.max_total_chars:
            seen_more = True
            truncated, reason = True, f"จำกัดขนาดข้อความรวมไม่เกิน {limits.max_total_chars:,} ตัวอักษรต่อไฟล์"
            break
        used_chars += row_chars
        rows.append(row)
    total = max(items.total, len(rows) + (1 if seen_more else 0))
    if not truncated and total > len(rows):
        truncated, reason = True, "โมดูลส่งรายการมาไม่ครบตามจำนวนทั้งหมด"
    return rows, truncated, reason, total


def _summary_rows(
    result: AuditResult, items: ResultItems, notice: str, exported_at: datetime,
    exported: int, total: int, truncated: bool, reason: str | None, shortened: int,
) -> list[tuple[str, Any]]:
    rows: list[tuple[str, Any]] = [
        ("ประกาศ", notice),
        ("export_format_version", EXPORT_FORMAT_VERSION),
        ("module_id", result.module_id),
        ("module_version", result.module_version),
        ("dataset_id", result.dataset_id),
        ("snapshot_id", result.snapshot_id),
        ("run_at (UTC)", result.run_at),
        ("exported_at (UTC)", exported_at.isoformat()),
        ("objective", result.objective),
        ("rule", result.rule),
        ("scope", result.scope),
        ("status", result.status),
        ("in_scope_count", result.in_scope_count),
        ("tested_count", result.tested_count),
        ("exception_count", result.exception_count),
        ("untestable_count", result.untestable_count),
    ]
    if result.parameters:
        for key in sorted(result.parameters):
            value = result.parameters[key]
            if not isinstance(value, (str, int, float, Decimal, type(None))):
                value = json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
            rows.append((f"parameter: {key}", value))
    else:
        rows.append(("parameters", "(ไม่มี)"))
    for index, limitation in enumerate(result.limitations, start=1):
        rows.append((f"limitation {index}", limitation))
    if result.source_identifiers:
        shown: list[str] = []
        used = 0
        for identifier in result.source_identifiers:
            if used + len(identifier) + 2 > MAX_METADATA_CHARS - 200:
                break
            shown.append(identifier)
            used += len(identifier) + 2
        rows.append(("source_identifiers (ตัวอย่างจากผล)", ", ".join(shown)))
        if len(shown) < len(result.source_identifiers):
            rows.append(("source_identifiers_note",
                         f"แสดง {len(shown):,} จาก {len(result.source_identifiers):,} ตัวระบุ (จำกัดความยาวเซลล์)"))
    rows += [
        ("items_description", items.description),
        ("items_total", total),
        ("items_exported", exported),
        ("items_truncated", "yes" if truncated else "no"),
    ]
    if truncated:
        rows.append(("items_truncation_note", f"ส่งออก {exported:,} จาก {total:,} รายการ: {reason}"))
    if shortened:
        rows.append(("cells_shortened", f"{shortened:,} เซลล์ถูกตัดให้ยาวไม่เกินเพดานต่อเซลล์"))
    if result.status == "insufficient_data":
        rows.append(("status_note", "ข้อมูลไม่พอ: ห้ามตีความว่าไม่พบข้อผิดปกติ"))
    return rows


def build_export(
    result: AuditResult,
    items: ResultItems,
    fmt: str,
    *,
    notice: str = DEFAULT_NOTICE,
    limits: ExportLimits | None = None,
    exported_at: datetime | None = None,
) -> ExportFile:
    if not isinstance(result, AuditResult):
        raise ExportError("result must be an AuditResult")
    if fmt not in FORMATS:
        raise ExportError("format must be csv or xlsx")
    columns = list(items.columns)
    if not columns or len(columns) > MAX_COLUMNS or not all(isinstance(c, str) and c for c in columns):
        raise ExportError(f"columns must be 1–{MAX_COLUMNS} non-empty strings")
    if not isinstance(items.total, int) or isinstance(items.total, bool) or items.total < 0:
        raise ExportError("items.total must be a non-negative integer")
    limits = limits or ExportLimits()
    exported_at = (exported_at or datetime.now(timezone.utc)).astimezone(timezone.utc)
    counter = [0]
    rows, truncated, reason, total = _collect_rows(items, limits, counter)
    # The per-cell cap is for item data only. Metadata and headers are never shortened:
    # anything longer than MAX_METADATA_CHARS is rejected so the file cannot misstate it.
    for name in columns:
        if len(name) > MAX_METADATA_CHARS:
            raise ExportError(f"a column name is longer than {MAX_METADATA_CHARS:,} characters")
    summary_values = _summary_rows(result, items, notice, exported_at, len(rows), total, truncated, reason, counter[0])
    for key, value in summary_values:
        if isinstance(value, str) and len(value) > MAX_METADATA_CHARS:
            raise ExportError(f"metadata '{key}' is longer than {MAX_METADATA_CHARS:,} characters; shorten it before export")
    meta_limits = ExportLimits(max_cell_chars=32_767)
    header = [_cell(c, meta_limits, counter) for c in columns]
    summary = [(_cell(k, meta_limits, counter), _cell(v, meta_limits, counter)) for k, v in summary_values]
    content = _to_csv(summary, header, rows) if fmt == "csv" else _to_xlsx(summary, header, rows)
    return ExportFile(
        content=content,
        filename=safe_filename(result, fmt, exported_at),
        mimetype=MIMETYPES[fmt],
        exported_count=len(rows),
        total_count=total,
        truncated=truncated,
        truncation_reason=reason,
        cells_shortened=counter[0],
    )


def _to_csv(summary: list[tuple[Any, Any]], header: list[Any], rows: list[list[Any]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerow(["[สรุปผล]", ""])
    writer.writerows(summary)
    writer.writerow([])
    writer.writerow(["[รายการผล]"])
    writer.writerow(header)
    writer.writerows(rows)
    if not rows:
        writer.writerow(["(ไม่มีรายการ)"])
    # UTF-8 with BOM so Excel for Windows detects Thai text correctly.
    return buffer.getvalue().encode("utf-8-sig")


def _to_xlsx(summary: list[tuple[Any, Any]], header: list[Any], rows: list[list[Any]]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.styles import Alignment, Font

    workbook = Workbook(write_only=True)
    bold = Font(bold=True)

    def text_cells(sheet, values, font=None):
        cells = []
        for value in values:
            cell = WriteOnlyCell(sheet, value=value)
            if isinstance(value, str):
                cell.data_type = "s"   # never let openpyxl infer a formula
            if font is not None:
                cell.font = font
            cells.append(cell)
        return cells

    sheet = workbook.create_sheet("สรุปผล")
    sheet.column_dimensions["A"].width = 32
    sheet.column_dimensions["B"].width = 90
    for key, value in summary:
        cells = text_cells(sheet, [key, value])
        cells[0].font = bold
        cells[1].alignment = Alignment(wrap_text=True, vertical="top")
        sheet.append(cells)

    items_sheet = workbook.create_sheet("รายการผล")
    items_sheet.freeze_panes = "A2"
    items_sheet.append(text_cells(items_sheet, header, bold))
    for row in rows:
        items_sheet.append(text_cells(items_sheet, row))
    if not rows:
        items_sheet.append(text_cells(items_sheet, ["(ไม่มีรายการ)"]))

    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


def download_response(export: ExportFile):
    """Flask response that downloads the file without storing it anywhere."""
    from flask import Response

    response = Response(export.content, mimetype=export.mimetype.split(";")[0])
    if export.mimetype.startswith("text/"):
        response.headers["Content-Type"] = export.mimetype
    response.headers["Content-Disposition"] = f'attachment; filename="{export.filename}"'
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-CATS-Items-Exported"] = str(export.exported_count)
    response.headers["X-CATS-Items-Total"] = str(export.total_count)
    return response
