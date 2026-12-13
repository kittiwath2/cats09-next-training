"""Schema-driven technical example with no assumptions about FoxPro fields."""

from __future__ import annotations

import sqlite3
from typing import Iterator

from core.data_access import AuditContext, MissingSchemaError
from core.export import ResultItems
from core.reporting import AuditResult


MODULE_ID = "sample-completeness"
MODULE_VERSION = "0.1.0"
TECHNICAL_LABEL = "ตัวอย่างทางเทคนิค ไม่ใช่เกณฑ์สอบบัญชีที่อนุมัติ"
EXPORT_CHUNK = 1000
ROWID_ALIASES = ("rowid", "_rowid_", "oid")


def row_id_expression(context: AuditContext, table_name: str) -> str | None:
    """Return an SQLite row-id alias that is not shadowed by a real column, or None.

    A column named rowid/_rowid_/oid replaces that alias in SQL, so the first
    alias not used as a column name is chosen. None means rows cannot be
    identified reliably (all aliases shadowed, or a WITHOUT ROWID table).
    """
    table = context.quote_table(table_name)
    taken = {name.casefold() for name in context.field_names(table_name)}
    for alias in ROWID_ALIASES:
        if alias in taken:
            continue
        try:
            context.query(f"SELECT {alias} FROM {table} LIMIT 1", limit=1)
        except sqlite3.OperationalError:
            return None  # WITHOUT ROWID: no alias works
        return alias
    return None


def run(context: AuditContext, table_name: str, field_name: str) -> AuditResult:
    table = context.quote_table(table_name)
    field = context.quote_field(table_name, field_name)
    predicate = f"({field} IS NULL OR TRIM(CAST({field} AS TEXT)) = '')"
    row = context.query(
        f"SELECT COUNT(*) AS total, SUM(CASE WHEN {predicate} THEN 1 ELSE 0 END) AS missing "
        f"FROM {table}",
        limit=1,
    )[0]
    total = int(row["total"])
    missing = int(row["missing"] or 0)
    limitations = [
        "ตัวอย่างทางเทคนิคเท่านั้น: การเลือกฟิลด์และความหมายของค่าว่างยังไม่ได้รับการยืนยันจากผู้สอบบัญชี",
        "ตรวจค่าว่างและข้อความที่มีแต่ช่องว่าง ไม่ตีความค่าศูนย์ว่าเป็นค่าว่าง",
        "SQLite rowid เป็นลำดับของแถวที่นำเข้า ไม่ใช่หมายเลข record ทางกายภาพใน DBF; ต้องยืนยันวิธีย้อนรอยก่อนใช้ตรวจสอบจริง",
    ]
    identifiers: tuple[str, ...] = ()
    if missing:
        row_id = row_id_expression(context, table_name)
        if row_id is None:
            limitations.append(
                "ระบุแถวใน SQLite ไม่ได้อย่างถูกต้อง (ตารางไม่มี rowid หรือมีคอลัมน์ชื่อ rowid/_rowid_/oid ครบทุกชื่อ); "
                "ไม่แสดงตัวระบุแถว"
            )
        else:
            ids = context.query(
                f"SELECT {row_id} AS source_rowid FROM {table} WHERE {predicate} ORDER BY {row_id} LIMIT 50", limit=50,
            )
            identifiers = tuple(str(item["source_rowid"]) for item in ids)
            if missing > 50:
                limitations.append("แสดง source rowid สูงสุด 50 รายการ")
    status = "insufficient_data" if total == 0 else (
        "completed_with_exception" if missing else "completed_no_exception"
    )
    return AuditResult(
        module_id=MODULE_ID,
        module_version=MODULE_VERSION,
        dataset_id=context.dataset.dataset_id,
        snapshot_id=context.dataset.snapshot_id,
        objective="สาธิตการตรวจค่าว่างในฟิลด์ที่ผู้ใช้เลือก",
        rule="ค่า NULL หรือข้อความที่ตัดช่องว่างแล้วเป็นค่าว่าง",
        scope=f"ตาราง {table_name}, ฟิลด์ {field_name}",
        status=status,
        in_scope_count=total,
        tested_count=total,
        exception_count=missing,
        untestable_count=0,
        parameters={"table": table_name, "field": field_name},
        limitations=tuple(limitations),
        source_identifiers=identifiers,
    )


def _describe(value: object) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, str):
        return "ข้อความว่าง" if value == "" else f"มีแต่ช่องว่าง/อักขระว่าง {len(value)} ตัว"
    return f"ค่าว่างชนิด {type(value).__name__}"


def exception_items(context: AuditContext, table_name: str, field_name: str, result: AuditResult) -> ResultItems:
    """Rows that met the sample rule, streamed in rowid order in chunks (never the whole table).

    Identifiers are re-validated against the schema; values are only described
    (NULL / blank) because the rule matches blank values by definition.
    """
    table = context.quote_table(table_name)
    field = context.quote_field(table_name, field_name)
    predicate = f"({field} IS NULL OR TRIM(CAST({field} AS TEXT)) = '')"
    columns = ("source_rowid (SQLite, ไม่ใช่ DBF record number)", "ตาราง", "ฟิลด์", "ลักษณะค่า")
    if result.status != "completed_with_exception":
        return ResultItems(columns, [], 0, "รายการที่เข้าเงื่อนไข")
    row_id = row_id_expression(context, table_name)
    if row_id is None:
        # Refuse to list rows rather than export wrong identifiers; the file states 0 of N exported.
        return ResultItems(
            columns, [], result.exception_count,
            "รายการที่เข้าเงื่อนไข — ไม่ส่งออกรายการ: ระบุแถวใน SQLite อย่างถูกต้องไม่ได้ "
            "(ตารางไม่มี rowid หรือมีคอลัมน์ชื่อ rowid/_rowid_/oid ครบทุกชื่อ)",
        )

    def rows() -> Iterator[tuple]:
        last = None
        while True:
            where = f"{predicate} AND {row_id} > ?" if last is not None else predicate
            params = (last, EXPORT_CHUNK) if last is not None else (EXPORT_CHUNK,)
            chunk = context.query(
                f"SELECT {row_id} AS source_rowid, {field} AS value FROM {table} WHERE {where} "
                f"ORDER BY {row_id} LIMIT ?",
                params, limit=EXPORT_CHUNK,
            )
            for row in chunk:
                yield (row["source_rowid"], table_name, field_name, _describe(row["value"]))
            if len(chunk) < EXPORT_CHUNK:
                return
            last = chunk[-1]["source_rowid"]

    return ResultItems(columns, rows(), result.exception_count, "รายการที่เข้าเงื่อนไข")
