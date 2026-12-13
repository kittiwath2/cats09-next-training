"""Validation and loss-aware conversion for FoxPro values."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
import math
import re


DATASET_ID = re.compile(r"^[a-z][a-z0-9_-]{1,63}$")
SQLITE_INT_MIN = -(2**63)
SQLITE_INT_MAX = 2**63 - 1


class ImportValidationError(ValueError):
    """Input cannot be imported without ambiguity or data loss."""


def validate_dataset_id(dataset_id: str) -> None:
    if not DATASET_ID.fullmatch(dataset_id):
        raise ImportValidationError(
            "dataset ID must start with a lowercase letter and contain 2–64 lowercase letters, digits, _ or -"
        )


def quote_identifier(name: str) -> str:
    """Quote a DBF name as a SQLite identifier without renaming it."""
    if not name or "\x00" in name or len(name) > 255:
        raise ImportValidationError("table or field name is empty, too long, or contains NUL")
    return '"' + name.replace('"', '""') + '"'


def validate_names(names: list[str]) -> None:
    seen: set[str] = set()
    for name in names:
        quote_identifier(name)
        folded = name.casefold()
        if folded in seen:
            raise ImportValidationError("table or field names collide case-insensitively")
        seen.add(folded)


def sqlite_type(field_type: str) -> str:
    """Choose storage that avoids SQLite binary-float coercion for decimal values."""
    if field_type in {"C", "V", "M", "D", "T", "@", "N", "F", "Y", "O"}:
        return "TEXT"
    if field_type in {"I", "+", "L"}:
        return "INTEGER"
    if field_type in {"0", "G", "P", "B"}:
        return "BLOB"
    raise ImportValidationError(f"unsupported DBF field type {field_type!r}")


def to_sqlite(value: object) -> object:
    """Preserve NULL and decimal values, and reject values that cannot be represented."""
    if value is None:
        return None
    if type(value).__name__ == "InvalidValue":
        raise ImportValidationError("DBF parser returned an invalid field value")
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ImportValidationError("non-finite decimal value")
        return format(value, "f")
    if isinstance(value, int):
        if not SQLITE_INT_MIN <= value <= SQLITE_INT_MAX:
            raise ImportValidationError("integer exceeds SQLite signed 64-bit range")
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ImportValidationError("non-finite binary float value")
        # A DBF B/O field is already binary floating point; repr round-trips it.
        return repr(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, str):
        return value
    if isinstance(value, bytes):
        return bytes(value)
    raise ImportValidationError(f"unsupported parsed value type {type(value).__name__}")


def reconcile(source_total: int, active: int, deleted: int, imported: int, skipped: int, failed: int) -> None:
    if any(x < 0 for x in (source_total, active, deleted, imported, skipped, failed)):
        raise ImportValidationError("negative reconciliation count")
    if source_total != active + deleted:
        raise ImportValidationError("DBF header count differs from active + deleted record counts")
    if active != imported + skipped + failed:
        raise ImportValidationError("active count differs from imported + skipped + failed counts")
    if skipped or failed:
        raise ImportValidationError("partial import cannot be published as ready")
