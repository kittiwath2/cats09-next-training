"""CSV/Excel export of audit results. Synthetic data only."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import io
import json
import re
import sqlite3

from openpyxl import load_workbook
import pytest

from app import create_app
from audit_modules.sample import audit_logic
from audit_modules.sample.audit_logic import TECHNICAL_LABEL
from core.export import (
    ExportError, ExportLimits, ResultItems, build_export, neutralize_text, safe_filename,
)
from core.reporting import AuditResult


TRIGGERS = "=+-@|＝＋－＠"
NUMERIC = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$")
PAYLOADS = [
    "=HYPERLINK(\"http://example.invalid\",\"x\")", "+1+1", "-2+3", "@SUM(A1)", "|calc", "＝1+1",
    " =1+1", "\t=1+1", "\r=1+1", "\n=1+1", "\x00=1+1", "\x1f@x", " =1", "　+1", "﻿=1",
]
REQUIRED_KEYS = [
    "module_id", "module_version", "dataset_id", "snapshot_id", "run_at (UTC)", "exported_at (UTC)",
    "objective", "rule", "scope", "status", "in_scope_count", "tested_count", "exception_count",
    "untestable_count", "items_total", "items_exported", "items_truncated", "ประกาศ",
]
FIXED_TIME = datetime(2026, 12, 10, 1, 2, 3, tzinfo=timezone.utc)


def make_result(**overrides) -> AuditResult:
    values = dict(
        module_id="demo-module", module_version="0.1.0", dataset_id="demo_one", snapshot_id="snap-1",
        objective="ตรวจสอบตัวอย่าง", rule="กฎตัวอย่าง", scope="ตาราง A", status="completed_with_exception",
        in_scope_count=10, tested_count=10, exception_count=3, untestable_count=0,
        parameters={"table": "A", "field": "B"}, limitations=("ข้อจำกัดภาษาไทย",),
    )
    values.update(overrides)
    return AuditResult(**values)


def read_csv(content: bytes) -> tuple[dict[str, str], list[str], list[list[str]]]:
    assert content.startswith(b"\xef\xbb\xbf"), "CSV needs a UTF-8 BOM for Excel on Windows"
    text = content.decode("utf-8-sig")
    assert "\r\n" in text
    rows = list(csv.reader(io.StringIO(text)))
    split = rows.index(["[รายการผล]"])
    summary = {r[0]: r[1] for r in rows[1:split] if len(r) == 2}
    return summary, rows[split + 1], rows[split + 2:]


def read_xlsx(content: bytes):
    workbook = load_workbook(io.BytesIO(content))
    assert workbook.sheetnames == ["สรุปผล", "รายการผล"]
    summary = {row[0].value: row[1].value for row in workbook["สรุปผล"].iter_rows()}
    item_rows = [[c.value for c in row] for row in workbook["รายการผล"].iter_rows()]
    all_cells = [c for ws in workbook.worksheets for row in ws.iter_rows() for c in row]
    return summary, item_rows[0], item_rows[1:], all_cells


def is_inert(value) -> bool:
    if not isinstance(value, str) or not value or value.startswith("'") or NUMERIC.fullmatch(value):
        return True
    stripped = re.sub(r"^[\s\x00-\x1f\x7f ​-‏   　﻿�]+", "", value)
    return value[0] not in TRIGGERS + "\t\r" and not (stripped and stripped[0] in TRIGGERS)


# --- format and metadata ------------------------------------------------------

def test_csv_opens_with_complete_metadata_and_thai():
    result = make_result()
    items = ResultItems(["rowid", "ชื่อ"], [[1, "สมาชิกทดสอบ"], [2, ""], [3, None]], 3)
    exported = build_export(result, items, "csv", notice=TECHNICAL_LABEL, exported_at=FIXED_TIME)
    summary, header, rows = read_csv(exported.content)
    for key in REQUIRED_KEYS:
        assert key in summary, key
    assert summary["ประกาศ"] == TECHNICAL_LABEL
    assert summary["module_id"] == "demo-module" and summary["snapshot_id"] == "snap-1"
    assert summary["run_at (UTC)"] == result.run_at
    assert summary["parameter: table"] == "A" and summary["parameter: field"] == "B"
    assert summary["limitation 1"] == "ข้อจำกัดภาษาไทย"
    assert summary["items_exported"] == "3" and summary["items_truncated"] == "no"
    assert header == ["rowid", "ชื่อ"]
    assert rows == [["1", "สมาชิกทดสอบ"], ["2", ""], ["3", ""]]
    assert exported.mimetype == "text/csv; charset=utf-8"
    assert exported.filename == "cats_demo-module_demo_one_20261210T010203Z.csv"


def test_xlsx_opens_with_separate_summary_and_items_sheets():
    exported = build_export(make_result(), ResultItems(["rowid", "ชื่อ"], [[1, "ทดสอบ"]], 1), "xlsx",
                            notice=TECHNICAL_LABEL, exported_at=FIXED_TIME)
    summary, header, rows, cells = read_xlsx(exported.content)
    for key in REQUIRED_KEYS:
        assert key in summary, key
    assert summary["ประกาศ"] == TECHNICAL_LABEL and summary["status"] == "completed_with_exception"
    assert summary["exception_count"] == 3
    assert header == ["rowid", "ชื่อ"] and rows == [[1, "ทดสอบ"]]
    assert not any(c.data_type == "f" for c in cells)
    assert exported.filename.endswith(".xlsx")


def test_values_keep_precision_and_types():
    items = ResultItems(["v"], [[Decimal("12345678901234567890.1234")], [7], [b"\x00\x01"], [True],
                                [datetime(2026, 1, 2, 3, 4)], ["-5.00"]], 6)
    _, _, rows = read_csv(build_export(make_result(), items, "csv").content)
    assert [r[0] for r in rows] == ["12345678901234567890.1234", "7", "<BLOB 2 bytes>", "TRUE",
                                     "2026-01-02T03:04:00", "-5.00"]


# --- formula injection --------------------------------------------------------

@pytest.mark.parametrize("payload", PAYLOADS)
def test_neutralize_text_prefixes_every_payload(payload):
    assert neutralize_text(payload).startswith("'")


@pytest.mark.parametrize("safe", ["-5.00", "+12", "1e5", "ปกติ", "a=b", "", "0.5"])
def test_neutralize_text_keeps_plain_values(safe):
    assert neutralize_text(safe) == safe


@pytest.mark.parametrize("fmt", ["csv", "xlsx"])
def test_injection_in_items_and_metadata_is_neutralised(fmt):
    result = make_result(
        objective=PAYLOADS[0], rule="+rule", scope="@scope", module_version="-1+1",
        parameters={"table": "=cmd|' /C calc'!A0", "field": "\t=1"}, limitations=("@lim", " =x"),
        source_identifiers=("=1",),
    )
    items = ResultItems(["=col", "ok"], [[p, "x"] for p in PAYLOADS], len(PAYLOADS), description="=desc")
    exported = build_export(result, items, fmt, notice="=notice")
    if fmt == "csv":
        summary, header, rows = read_csv(exported.content)
        values = list(summary.keys()) + list(summary.values()) + header + [v for r in rows for v in r]
    else:
        summary, header, rows, cells = read_xlsx(exported.content)
        values = [c.value for c in cells]
        assert not any(c.data_type == "f" for c in cells)
    bad = [v for v in values if not is_inert(v)]
    assert bad == []
    assert summary["parameter: table"].startswith("'=")
    assert "\x00" not in "".join(str(v) for v in values)


# --- empty, insufficient data and limits --------------------------------------

@pytest.mark.parametrize("fmt", ["csv", "xlsx"])
def test_insufficient_data_with_no_items(fmt):
    result = make_result(status="insufficient_data", in_scope_count=0, tested_count=0, exception_count=0)
    exported = build_export(result, ResultItems(["rowid"], [], 0), fmt)
    summary = read_csv(exported.content)[0] if fmt == "csv" else read_xlsx(exported.content)[0]
    assert summary["status"] == "insufficient_data"
    assert "ห้ามตีความว่าไม่พบข้อผิดปกติ" in summary["status_note"]
    assert str(summary["items_total"]) == "0" and summary["items_truncated"] == "no"
    assert exported.exported_count == 0 and not exported.truncated


def test_row_limit_truncates_and_never_drains_the_generator():
    consumed = []

    def rows():
        for i in range(1_000_000):
            consumed.append(i)
            yield (i,)

    exported = build_export(make_result(exception_count=1_000_000), ResultItems(["rowid"], rows(), 1_000_000),
                            "csv", limits=ExportLimits(max_rows=3))
    summary, _, data = read_csv(exported.content)
    assert len(consumed) == 4  # max_rows + 1 to detect that more exist
    assert data == [["0"], ["1"], ["2"]]
    assert exported.truncated and exported.exported_count == 3 and exported.total_count == 1_000_000
    assert summary["items_truncated"] == "yes"
    assert "ส่งออก 3 จาก 1,000,000 รายการ" in summary["items_truncation_note"]


def test_total_char_budget_and_cell_cap():
    long = "ก" * 100
    exported = build_export(make_result(), ResultItems(["v"], [[long]] * 10, 10), "xlsx",
                            limits=ExportLimits(max_cell_chars=20, max_total_chars=50))
    summary, _, rows, _ = read_xlsx(exported.content)
    assert exported.truncated and exported.exported_count == 2
    assert "ขนาดข้อความรวม" in summary["items_truncation_note"]
    assert all(len(r[0]) == 20 and r[0].endswith("…") for r in rows)
    assert exported.cells_shortened >= 2 and "cells_shortened" in summary


def test_total_smaller_than_rows_is_corrected():
    exported = build_export(make_result(), ResultItems(["v"], [[1], [2]], 0), "csv")
    assert exported.total_count == 2 and not exported.truncated


# --- malformed input ----------------------------------------------------------

@pytest.mark.parametrize("kwargs", [
    {"fmt": "pdf"},
    {"items": ResultItems([], [], 0)},
    {"items": ResultItems(["a", ""], [], 0)},
    {"items": ResultItems(["a"] * 101, [], 0)},
    {"items": ResultItems(["a"], [], -1)},
    {"items": ResultItems(["a", "b"], [[1]], 1)},
    {"items": ResultItems(["a"], ["abc"], 1)},
])
def test_malformed_requests_raise_export_error(kwargs):
    args = {"result": make_result(), "items": ResultItems(["a"], [], 0), "fmt": "csv"}
    args.update(kwargs)
    with pytest.raises(ExportError):
        build_export(args["result"], args["items"], args["fmt"])


def test_non_audit_result_and_bad_limits_rejected():
    with pytest.raises(ExportError):
        build_export({"module_id": "x"}, ResultItems(["a"], [], 0), "csv")
    with pytest.raises(ExportError):
        ExportLimits(max_rows=0)
    with pytest.raises(ExportError):
        ExportLimits(max_cell_chars=40_000)


def test_filename_is_ascii_safe():
    name = safe_filename(make_result(module_id='../a"b;\r\nc', dataset_id="ดี"), "csv", FIXED_TIME)
    assert re.fullmatch(r"[A-Za-z0-9._-]+", name) and ".." not in name.replace(".csv", "")


# --- sample module over HTTP --------------------------------------------------

def _client(root, dataset_id="demo_one", **config):
    app = create_app({"TESTING": True, "DATASETS_ROOT": root, "SECRET_KEY": "test-only", **config})
    client = app.test_client()
    if dataset_id:
        client.post("/datasets/select", data={"dataset_id": dataset_id})
    return client


def _fingerprint(folder):
    return sorted(p.name for p in folder.iterdir()), hashlib.sha256((folder / "audit.sqlite").read_bytes()).hexdigest()


URL = "/audit/sample/completeness/export"


@pytest.mark.parametrize("fmt,ctype", [
    ("csv", "text/csv; charset=utf-8"),
    ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
])
def test_sample_download_headers_content_and_source_untouched(dataset_factory, fmt, ctype):
    root, create = dataset_factory
    folder = create(rows=[("M001", "สมชาย ทดสอบ"), ("M002", ""), ("M003", None), ("M004", "  ")])
    before = _fingerprint(folder)
    response = _client(root).get(URL, query_string={"table": "DEMO_MEMBERS", "field": "NAME", "format": fmt})
    assert response.status_code == 200
    assert response.headers["Content-Type"] == ctype
    disposition = response.headers["Content-Disposition"]
    assert re.fullmatch(r'attachment; filename="cats_sample-completeness_demo_one_\d{8}T\d{6}Z\.' + fmt + '"', disposition)
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["Cache-Control"] == "no-store"
    if fmt == "csv":
        summary, header, rows = read_csv(response.data)
    else:
        summary, header, rows, _ = read_xlsx(response.data)
    assert summary["ประกาศ"] == TECHNICAL_LABEL
    assert summary["snapshot_id"] == "snapshot-demo_one" and summary["status"] == "completed_with_exception"
    assert [str(r[0]) for r in rows] == ["2", "3", "4"]
    assert [r[3] for r in rows] == ["ข้อความว่าง", "NULL", "มีแต่ช่องว่าง/อักขระว่าง 2 ตัว"]
    assert "สมชาย" not in response.data.decode("utf-8", "ignore")  # non-matching rows are not exported
    assert _fingerprint(folder) == before


def test_sample_page_shows_label_buttons_and_truncation(dataset_factory):
    root, create = dataset_factory
    create(rows=[(f"M{i:03d}", "") for i in range(12)])
    client = _client(root, CATS_EXPORT_MAX_ROWS=5)
    page = client.get("/audit/sample/completeness/?table=DEMO_MEMBERS&field=NAME").get_data(as_text=True)
    assert TECHNICAL_LABEL in page
    assert "ดาวน์โหลด CSV" in page and "ดาวน์โหลด Excel" in page
    assert "format=xlsx" in page
    assert re.search(r"ส่งออกรายการได้ <strong>5</strong> จากทั้งหมด <strong>12</strong>", page)
    response = client.get(URL, query_string={"table": "DEMO_MEMBERS", "field": "NAME", "format": "csv"})
    summary, _, rows = read_csv(response.data)
    assert len(rows) == 5 and summary["items_total"] == "12" and summary["items_truncated"] == "yes"
    assert response.headers["X-CATS-Items-Exported"] == "5" and response.headers["X-CATS-Items-Total"] == "12"


def test_sample_export_streams_in_chunks(dataset_factory, monkeypatch):
    root, create = dataset_factory
    create(rows=[(f"M{i:03d}", "" if i % 2 else "x") for i in range(11)])
    monkeypatch.setattr(audit_logic, "EXPORT_CHUNK", 2)
    response = _client(root).get(URL, query_string={"table": "DEMO_MEMBERS", "field": "NAME", "format": "csv"})
    _, _, rows = read_csv(response.data)
    assert [r[0] for r in rows] == ["2", "4", "6", "8", "10"]


def test_sample_export_of_empty_table_is_insufficient_data(dataset_factory):
    root, create = dataset_factory
    create(rows=[])
    response = _client(root).get(URL, query_string={"table": "DEMO_MEMBERS", "field": "NAME", "format": "xlsx"})
    summary, _, rows, _ = read_xlsx(response.data)
    assert summary["status"] == "insufficient_data" and summary["items_total"] == 0
    assert rows == [["(ไม่มีรายการ)", None, None, None]] or rows == [["(ไม่มีรายการ)"]]


def test_sample_export_neutralises_schema_names(dataset_factory):
    root, create = dataset_factory
    folder = create()
    with sqlite3.connect(folder / "audit.sqlite") as conn:
        conn.execute('CREATE TABLE "@EVIL" ("=HYPERLINK(1)" TEXT)')
        conn.execute('INSERT INTO "@EVIL" VALUES (NULL)')
    response = _client(root).get(URL, query_string={"table": "@EVIL", "field": "=HYPERLINK(1)", "format": "xlsx"})
    assert response.status_code == 200
    summary, _, rows, cells = read_xlsx(response.data)
    assert summary["parameter: table"] == "'@EVIL" and summary["parameter: field"] == "'=HYPERLINK(1)"
    assert rows[0][1:3] == ["'@EVIL", "'=HYPERLINK(1)"]
    assert all(is_inert(c.value) for c in cells) and not any(c.data_type == "f" for c in cells)


@pytest.mark.parametrize("query", [
    {"table": "DEMO_MEMBERS", "field": "NAME", "format": "pdf"},
    {"table": "DEMO_MEMBERS", "field": "NAME"},
    {"table": "NOPE", "field": "NAME", "format": "csv"},
    {"table": "DEMO_MEMBERS", "field": 'NAME" FROM x; --', "format": "csv"},
    {"table": 'DEMO_MEMBERS"; DROP TABLE "DEMO_MEMBERS', "field": "NAME", "format": "xlsx"},
    {"table": "", "field": "", "format": "csv"},
])
def test_sample_export_rejects_bad_input(dataset_factory, query):
    root, create = dataset_factory
    folder = create()
    before = _fingerprint(folder)
    response = _client(root).get(URL, query_string=query)
    assert response.status_code == 400
    assert "attachment" not in response.headers.get("Content-Disposition", "")
    assert _fingerprint(folder) == before


def test_sample_export_requires_selected_supported_dataset(dataset_factory):
    root, create = dataset_factory
    folder = create()
    query = {"table": "DEMO_MEMBERS", "field": "NAME", "format": "csv"}
    assert _client(root, dataset_id=None).get(URL, query_string=query).status_code == 400
    metadata = json.loads((folder / "metadata.json").read_text())
    metadata["source_system"] = "another-system"
    (folder / "metadata.json").write_text(json.dumps(metadata))
    # Unsupported source is blocked centrally by the module registry (409) before export runs.
    response = _client(root).get(URL, query_string=query)
    assert response.status_code == 409
    assert "attachment" not in response.headers.get("Content-Disposition", "")


# --- review round 1: F1 long integers ----------------------------------------

BIG_INTS = [12345678901234567890, 10**15, -(10**15), 2**63 - 1, -(2**63), 9007199254740993]
SMALL_INTS = [999_999_999_999_999, -999_999_999_999_999, 0, 42]


@pytest.mark.parametrize("fmt", ["csv", "xlsx"])
def test_integers_keep_every_digit_after_read_back(fmt):
    values = BIG_INTS + SMALL_INTS
    exported = build_export(make_result(), ResultItems(["n"], [[v] for v in values], len(values)), fmt)
    rows = read_csv(exported.content)[2] if fmt == "csv" else read_xlsx(exported.content)[2]
    assert [str(r[0]) for r in rows] == [str(v) for v in values]
    if fmt == "xlsx":
        # Too long for Excel's 15 significant digits → text; shorter stay numeric.
        assert all(isinstance(r[0], str) for r in rows[: len(BIG_INTS)])
        assert all(isinstance(r[0], int) for r in rows[len(BIG_INTS):])


# --- review round 1: F2 metadata never cut silently -------------------------

@pytest.mark.parametrize("field,overrides", [
    ("objective", {"objective": "ก" * 33_000}),
    ("rule", {"rule": "x" * 32_001}),
    ("limitation 1", {"limitations": ("y" * 40_000,)}),
    ("parameter: table", {"parameters": {"table": "z" * 33_000}}),
])
@pytest.mark.parametrize("fmt", ["csv", "xlsx"])
def test_overlong_metadata_is_rejected_with_field_name(fmt, field, overrides):
    with pytest.raises(ExportError, match=re.escape(f"'{field}'")):
        build_export(make_result(**overrides), ResultItems(["a"], [], 0), fmt)


def test_overlong_notice_or_column_rejected_and_limit_value_kept_whole():
    with pytest.raises(ExportError, match="'ประกาศ'"):
        build_export(make_result(), ResultItems(["a"], [], 0), "csv", notice="n" * 32_001)
    with pytest.raises(ExportError, match="column name"):
        build_export(make_result(), ResultItems(["c" * 32_001], [], 0), "csv")
    exact = "ก" * 32_000
    summary = read_xlsx(build_export(make_result(objective=exact), ResultItems(["a"], [], 0), "xlsx").content)[0]
    assert summary["objective"] == exact
    assert "cells_shortened" not in summary


@pytest.mark.parametrize("fmt", ["csv", "xlsx"])
def test_many_source_identifiers_are_listed_partially_with_a_note(fmt):
    ids = tuple(str(10_000_000 + i) for i in range(10_000))   # ~90,000 characters joined
    exported = build_export(make_result(source_identifiers=ids), ResultItems(["a"], [], 0), fmt)
    summary = read_csv(exported.content)[0] if fmt == "csv" else read_xlsx(exported.content)[0]
    shown = summary["source_identifiers (ตัวอย่างจากผล)"].split(", ")
    assert 0 < len(shown) < len(ids) and shown == list(ids[: len(shown)])
    assert summary["source_identifiers_note"] == f"แสดง {len(shown):,} จาก 10,000 ตัวระบุ (จำกัดความยาวเซลล์)"


def test_route_reports_export_error_reason(dataset_factory, monkeypatch):
    root, create = dataset_factory
    create(rows=[("M001", "")])
    real_run = audit_logic.run

    def long_scope(context, table, field):
        from dataclasses import replace
        return replace(real_run(context, table, field), scope="s" * 33_000)

    monkeypatch.setattr("audit_modules.sample.routes.run", long_scope)
    response = _client(root).get(URL, query_string={"table": "DEMO_MEMBERS", "field": "NAME", "format": "csv"})
    assert response.status_code == 400
    assert "'scope'" in response.get_data(as_text=True)
    assert "attachment" not in response.headers.get("Content-Disposition", "")


# --- review round 1: F3 row identifiers not shadowed by columns --------------

def _table_dataset(dataset_factory, ddl, rows, insert):
    root, create = dataset_factory
    folder = create()
    with sqlite3.connect(folder / "audit.sqlite") as conn:
        conn.execute(ddl)
        conn.executemany(insert, rows)
    return root, folder


def _true_rowids(folder, table, where):
    with sqlite3.connect(folder / "audit.sqlite") as conn:
        conn.row_factory = None
        return [str(r[0]) for r in conn.execute(f'SELECT _rowid_ FROM "{table}" WHERE {where} ORDER BY _rowid_')]


@pytest.mark.parametrize("column", ["rowid", "ROWID", "RowId"])
def test_column_named_rowid_does_not_shadow_row_identifiers(dataset_factory, column):
    root, folder = _table_dataset(
        dataset_factory, f'CREATE TABLE "SHADOW" ("{column}" TEXT, "NAME" TEXT)',
        [("Z", None), ("A", ""), ("A", None), ("M", "ok")], 'INSERT INTO "SHADOW" VALUES (?, ?)',
    )
    expected = _true_rowids(folder, "SHADOW", '"NAME" IS NULL OR TRIM("NAME") = \'\'')
    assert expected == ["1", "2", "3"]
    client = _client(root)
    response = client.get(URL, query_string={"table": "SHADOW", "field": "NAME", "format": "csv"})
    summary, _, rows = read_csv(response.data)
    assert [r[0] for r in rows] == expected
    assert summary["items_exported"] == "3" and summary["items_truncated"] == "no"
    assert summary["source_identifiers (ตัวอย่างจากผล)"] == "1, 2, 3"


def test_all_rowid_aliases_shadowed_refuses_item_listing(dataset_factory):
    root, folder = _table_dataset(
        dataset_factory, 'CREATE TABLE "ALLSHADOW" ("rowid" TEXT, "_rowid_" TEXT, "oid" TEXT, "NAME" TEXT)',
        [("a", "b", "c", None), ("d", "e", "f", "")], 'INSERT INTO "ALLSHADOW" VALUES (?, ?, ?, ?)',
    )
    client = _client(root)
    page = client.get("/audit/sample/completeness/?table=ALLSHADOW&field=NAME").get_data(as_text=True)
    assert "ระบุแถวใน SQLite ไม่ได้อย่างถูกต้อง" in page
    response = client.get(URL, query_string={"table": "ALLSHADOW", "field": "NAME", "format": "xlsx"})
    summary, _, rows, _ = read_xlsx(response.data)
    assert summary["exception_count"] == 2
    assert summary["items_exported"] == 0 and summary["items_total"] == 2 and summary["items_truncated"] == "yes"
    assert "ไม่ส่งออกรายการ" in summary["items_description"]
    assert "source_identifiers (ตัวอย่างจากผล)" not in summary
    assert all(v not in {"a", "b", "c", "d", "e", "f"} for row in rows for v in row)


def test_without_rowid_table_refuses_item_listing(dataset_factory):
    root, _ = _table_dataset(
        dataset_factory, 'CREATE TABLE "NOROWID" ("K" TEXT PRIMARY KEY, "NAME" TEXT) WITHOUT ROWID',
        [("k1", None), ("k2", "x")], 'INSERT INTO "NOROWID" VALUES (?, ?)',
    )
    response = _client(root).get(URL, query_string={"table": "NOROWID", "field": "NAME", "format": "csv"})
    summary, _, rows = read_csv(response.data)
    assert summary["items_exported"] == "0" and summary["items_total"] == "1"
    assert rows == [["(ไม่มีรายการ)"]]


def test_integer_primary_key_rowid_alias_and_chunking(dataset_factory, monkeypatch):
    root, folder = _table_dataset(
        dataset_factory, 'CREATE TABLE "PK" ("ID" INTEGER PRIMARY KEY, "rowid" TEXT, "NAME" TEXT)',
        [(100, "x", None), (205, "y", "v"), (310, "z", ""), (999, "w", None)], 'INSERT INTO "PK" VALUES (?, ?, ?)',
    )
    monkeypatch.setattr(audit_logic, "EXPORT_CHUNK", 1)
    response = _client(root).get(URL, query_string={"table": "PK", "field": "NAME", "format": "csv"})
    assert [r[0] for r in read_csv(response.data)[2]] == ["100", "310", "999"]
