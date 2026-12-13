"""Read-only Data Explorer service built on the shared AuditContext.

Every identifier is checked against the live SQLite schema (``quote_table`` /
``quote_field``) before it is placed in SQL; every value is bound as a
parameter. Rows are fetched one page at a time with LIMIT/OFFSET, never the
whole table. There is no free-form SQL entry point.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from .data_access import AuditContext, MissingSchemaError
from .dataset_manager import DatasetInfo


VERIFICATION_FILE = "verification.json"
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 100
MAX_FILTER_LENGTH = 100
MAX_CELL_CHARS = 200
# A real column with one of these names shadows SQLite's internal row id in SQL.
ROWID_ALIASES = ("rowid", "_rowid_", "oid")

# Verification states shown to users.
VERIFIED_PASSED = "passed"
VERIFIED_FAILED = "failed"
NOT_VERIFIED = "not_verified"
VERIFICATION_STALE = "stale"
VERIFICATION_INVALID = "invalid"


class ExplorerInputError(ValueError):
    """User-supplied explorer parameters are malformed."""


@dataclass(frozen=True)
class VerificationStatus:
    state: str
    checked_at: str | None = None
    verified_snapshot_id: str | None = None
    failed_checks: tuple[str, ...] = ()

    @property
    def is_trusted(self) -> bool:
        return self.state == VERIFIED_PASSED


@dataclass(frozen=True)
class Column:
    name: str
    declared_type: str
    dbf_type: str | None = None
    length: int | None = None
    decimal_count: int | None = None


@dataclass(frozen=True)
class TableSummary:
    name: str
    row_count: int
    metadata_count: int | None

    @property
    def count_matches_metadata(self) -> bool:
        return self.metadata_count == self.row_count


@dataclass(frozen=True)
class MetadataComparison:
    """SQLite tables/counts versus metadata.json, from counts the page already computes (no hashing)."""

    missing_in_sqlite: tuple[str, ...] = ()
    not_in_metadata: tuple[str, ...] = ()
    count_mismatches: tuple[str, ...] = ()

    @property
    def names_match(self) -> bool:
        return not self.missing_in_sqlite and not self.not_in_metadata

    @property
    def consistent(self) -> bool:
        return self.names_match and not self.count_mismatches


def compare_with_metadata(dataset: DatasetInfo, summaries: list[TableSummary]) -> MetadataComparison:
    sqlite_names = {s.name for s in summaries}
    metadata_names = set(dataset.tables)
    return MetadataComparison(
        missing_in_sqlite=tuple(sorted(metadata_names - sqlite_names)),
        not_in_metadata=tuple(sorted(sqlite_names - metadata_names)),
        count_mismatches=tuple(sorted(
            s.name for s in summaries if s.metadata_count is not None and not s.count_matches_metadata
        )),
    )


@dataclass
class RowPage:
    table: str
    columns: list[str]
    rows: list[list[str | None]]
    row_ids: list[int | None]
    page: int
    page_size: int
    total_rows: int
    filter_field: str | None = None
    filter_value: str | None = None
    notes: list[str] = field(default_factory=list)
    row_id_alias: str | None = "rowid"   # None: rows of this table cannot be identified by rowid

    @property
    def page_count(self) -> int:
        return max(1, -(-self.total_rows // self.page_size))

    @property
    def first_row_number(self) -> int:
        return 0 if not self.rows else (self.page - 1) * self.page_size + 1

    @property
    def last_row_number(self) -> int:
        return (self.page - 1) * self.page_size + len(self.rows)


def load_verification_status(dataset: DatasetInfo) -> VerificationStatus:
    """Read verification.json beside the dataset; never raises for bad content."""
    path = dataset.sqlite_path.parent / VERIFICATION_FILE
    if path.is_symlink():
        return VerificationStatus(VERIFICATION_INVALID)
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return VerificationStatus(NOT_VERIFIED)
    except (OSError, UnicodeError, json.JSONDecodeError):
        return VerificationStatus(VERIFICATION_INVALID)
    if not isinstance(raw, dict) or raw.get("technical_status") not in {VERIFIED_PASSED, VERIFIED_FAILED}:
        return VerificationStatus(VERIFICATION_INVALID)
    checks = raw.get("checks")
    if raw.get("schema_version") != "1" or not isinstance(checks, list) or not checks or any(
        not isinstance(check, dict)
        or not isinstance(check.get("id"), str)
        or check.get("status") not in {VERIFIED_PASSED, VERIFIED_FAILED, "skipped"}
        for check in checks
    ):
        return VerificationStatus(VERIFICATION_INVALID)
    checked_at = raw.get("checked_at") if isinstance(raw.get("checked_at"), str) else None
    verified_snapshot = raw.get("snapshot_id") if isinstance(raw.get("snapshot_id"), str) else None
    failed = tuple(
        str(c.get("id")) for c in checks
        if c.get("status") != VERIFIED_PASSED
    )
    if raw.get("dataset_id") != dataset.dataset_id or verified_snapshot != dataset.snapshot_id:
        return VerificationStatus(VERIFICATION_STALE, checked_at, verified_snapshot, failed)
    if raw["technical_status"] == VERIFIED_PASSED and (
        raw.get("computed_snapshot_hash") != verified_snapshot
        or any(check["status"] != VERIFIED_PASSED for check in checks)
    ):
        return VerificationStatus(VERIFICATION_INVALID)
    return VerificationStatus(raw["technical_status"], checked_at, verified_snapshot, failed)


def parse_positive_int(raw: str | None, default: int, name: str) -> int:
    if raw is None or raw == "":
        return default
    if not raw.isascii() or not raw.isdigit() or len(raw) > 9:
        raise ExplorerInputError(f"{name} ต้องเป็นจำนวนเต็มบวก")
    value = int(raw)
    if value < 1:
        raise ExplorerInputError(f"{name} ต้องเป็นจำนวนเต็มบวก")
    return value


def format_cell(value: Any) -> str | None:
    """Make a value safe and compact for display (autoescape still applies)."""
    if value is None:
        return None
    if isinstance(value, (bytes, bytearray, memoryview)):
        return f"<BLOB {len(bytes(value))} bytes>"
    text = str(value)
    if len(text) > MAX_CELL_CHARS:
        return text[:MAX_CELL_CHARS] + "…"
    return text


class DataExplorer:
    def __init__(self, context: AuditContext):
        self.context = context
        self.dataset = context.dataset

    def _import_field_info(self) -> dict[str, dict[str, dict[str, Any]]]:
        """Optional DBF type info from import_log.json (schema only, no values)."""
        path = self.dataset.sqlite_path.parent / "import_log.json"
        if path.is_symlink():
            return {}
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            return {}
        result: dict[str, dict[str, dict[str, Any]]] = {}
        for entry in raw.get("tables", []) if isinstance(raw, dict) else []:
            if isinstance(entry, dict) and isinstance(entry.get("table"), str) and isinstance(entry.get("fields"), list):
                result[entry["table"]] = {
                    f["name"]: f for f in entry["fields"] if isinstance(f, dict) and isinstance(f.get("name"), str)
                }
        return result

    def tables(self) -> list[TableSummary]:
        summaries = []
        for name in self.context.table_names():
            quoted = self.context.quote_table(name)
            count = self.context.query(f"SELECT COUNT(*) FROM {quoted}")[0][0]
            summaries.append(TableSummary(name, count, self.dataset.tables.get(name)))
        return summaries

    def columns(self, table: str) -> list[Column]:
        quoted = self.context.quote_table(table)  # raises MissingSchemaError for unknown names
        info = self._import_field_info().get(table, {})
        with self.context.connection() as connection:
            rows = connection.execute(f"PRAGMA table_info({quoted})").fetchall()
        result = []
        for row in rows:
            extra = info.get(row[1], {})
            result.append(Column(
                name=row[1], declared_type=row[2] or "",
                dbf_type=extra.get("dbf_type") if isinstance(extra.get("dbf_type"), str) else None,
                length=extra.get("length") if isinstance(extra.get("length"), int) else None,
                decimal_count=extra.get("decimal_count") if isinstance(extra.get("decimal_count"), int) else None,
            ))
        return result

    def row_id_alias(self, table: str) -> str | None:
        """First of rowid/_rowid_/oid not shadowed by a column (case-insensitive); None if none works."""
        quoted = self.context.quote_table(table)
        taken = {name.casefold() for name in self.context.field_names(table)}
        for alias in ROWID_ALIASES:
            if alias in taken:
                continue
            try:
                self.context.query(f"SELECT {alias} FROM {quoted} LIMIT 1", limit=1)
            except sqlite3.OperationalError:
                return None   # WITHOUT ROWID table: no alias exists
            return alias
        return None

    def _fallback_order(self, table: str) -> str:
        """Order by primary key, else all columns; identical rows have no stable tie break."""
        quoted = self.context.quote_table(table)
        with self.context.connection() as connection:
            info = connection.execute(f"PRAGMA table_info({quoted})").fetchall()
        key = [row[1] for row in sorted((r for r in info if r[5]), key=lambda r: r[5])]
        return ", ".join(AuditContext._quote(name) for name in (key or [row[1] for row in info]))

    def page(
        self,
        table: str,
        page: int = 1,
        page_size: int = DEFAULT_PAGE_SIZE,
        filter_field: str | None = None,
        filter_value: str | None = None,
    ) -> RowPage:
        if page < 1:
            raise ExplorerInputError("page ต้องเป็นจำนวนเต็มบวก")
        page_size = max(1, min(int(page_size), MAX_PAGE_SIZE))
        quoted_table = self.context.quote_table(table)
        columns = [c.name for c in self.columns(table)]

        where = ""
        params: list[Any] = []
        filter_field = filter_field or None
        filter_value = filter_value if filter_value not in (None, "") else None
        if filter_field is not None or filter_value is not None:
            if filter_field is None or filter_value is None:
                raise ExplorerInputError("การกรองต้องระบุทั้งฟิลด์และคำค้น")
            if len(filter_value) > MAX_FILTER_LENGTH or "\x00" in filter_value:
                raise ExplorerInputError(f"คำค้นยาวได้ไม่เกิน {MAX_FILTER_LENGTH} ตัวอักษรและห้ามมีอักขระควบคุม")
            quoted_field = self.context.quote_field(table, filter_field)
            # instr() is a literal substring match: % and _ have no wildcard meaning.
            where = f" WHERE instr(CAST({quoted_field} AS TEXT), ?) > 0"
            params.append(filter_value)

        total = self.context.query(f"SELECT COUNT(*) FROM {quoted_table}{where}", params)[0][0]
        notes = []
        last_page = max(1, -(-total // page_size))
        if page > last_page:
            notes.append(f"หน้าที่ขอเกินจำนวนหน้า แสดงหน้าสุดท้าย ({last_page}) แทน")
            page = last_page
        offset = (page - 1) * page_size
        # Names come straight from PRAGMA table_info, i.e. they are already schema-validated.
        select_list = ", ".join(AuditContext._quote(name) for name in columns)
        alias = self.row_id_alias(table)
        if alias is None:
            id_expr, order = "NULL", self._fallback_order(table)
            notes.append(
                "ตารางนี้ระบุแถวด้วย rowid ไม่ได้ (ไม่มี rowid หรือมีคอลัมน์ชื่อ rowid/_rowid_/oid ครบทุกชื่อ) "
                "จึงเรียงตาม primary key หรือทุกคอลัมน์ และไม่แสดงตัวระบุแถว"
            )
        else:
            id_expr = order = alias
        sql = (
            f"SELECT {id_expr}, {select_list} FROM {quoted_table}{where} "
            f"ORDER BY {order} LIMIT ? OFFSET ?"
        )
        rows = self.context.query(sql, [*params, page_size, offset], limit=page_size)
        return RowPage(
            table=table,
            columns=columns,
            rows=[[format_cell(value) for value in tuple(row)[1:]] for row in rows],
            row_ids=[row[0] for row in rows],
            page=page,
            page_size=page_size,
            total_rows=total,
            filter_field=filter_field,
            filter_value=filter_value,
            notes=notes,
            row_id_alias=alias,
        )


__all__ = [
    "Column", "DataExplorer", "ExplorerInputError", "MetadataComparison", "MissingSchemaError", "RowPage",
    "TableSummary", "compare_with_metadata",
    "VerificationStatus", "load_verification_status", "parse_positive_int",
    "DEFAULT_PAGE_SIZE", "MAX_PAGE_SIZE",
]
