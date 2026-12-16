"""Import a stable copy of FoxPro DBF/FPT files into a local SQLite dataset.

Run with ``python -m importers.foxpro.importer --help``. The published dataset
is atomic at directory level and is never ready after a partial import.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import sys
import tempfile
from typing import Any, Callable
from uuid import uuid4

from .validator import (
    ImportValidationError,
    quote_identifier,
    reconcile,
    sqlite_type,
    to_sqlite,
    validate_dataset_id,
    validate_names,
)

try:
    from dbfread import DBF, FieldParser
except ImportError:  # CLI can still display --help before dependencies are installed.
    DBF = None
    FieldParser = object


IMPORTER_VERSION = "0.1.0"
SCHEMA_VERSION = "1"
SOURCE_SUFFIXES = {".dbf", ".fpt", ".dbt", ".cdx", ".dbc"}


class ExactFieldParser(FieldParser):
    """Avoid dbfread's float conversion for text N/F fields."""

    def parseN(self, field: Any, data: bytes) -> Decimal | None:
        value = data.strip(b" \0")
        if not value:
            return None
        if b"*" in value:
            raise ImportValidationError("numeric field contains overflow marker")
        try:
            return Decimal(value.decode("ascii").replace(",", "."))
        except (UnicodeDecodeError, InvalidOperation) as exc:
            raise ImportValidationError("invalid numeric field") from exc

    def parseF(self, field: Any, data: bytes) -> Decimal | None:
        return self.parseN(field, data)

    def parseM(self, field: Any, data: bytes) -> object:
        pointer = self._parse_memo_index(data)
        value = super().parseM(field, data)
        if pointer and value is None:
            raise ImportValidationError("memo pointer did not resolve to a value")
        return value


# Visual FoxPro table versions: their B field is an 8-byte double, not a memo pointer.
VFP_DBF_VERSIONS = {0x30, 0x31, 0x32}


def requires_memo_file(field_types: set[str], dbversion: int) -> bool:
    """True when the table has a field whose values live in an FPT/DBT memo file.

    dbfread treats every B field as memo-like, but in Visual FoxPro tables B is a double stored in the
    record itself, so a VFP table whose only memo-like fields are B needs no memo file."""
    if field_types & {"M", "G", "P"}:
        return True
    return "B" in field_types and dbversion not in VFP_DBF_VERSIONS


def _dbf_table(path: Path, encoding: str | None) -> Any:
    if DBF is None:
        raise ImportValidationError("dbfread is not installed; install requirements.txt in the project .venv")
    table = DBF(
        str(path),
        encoding=encoding,
        parserclass=ExactFieldParser,
        char_decode_errors="strict",
        ignore_missing_memofile=True,
        load=False,
    )
    if table.memofilename is None and requires_memo_file({f.type for f in table.fields}, table.header.dbversion):
        raise ImportValidationError("missing memo file for a table with memo fields")
    return table


def _source_state(source: Path) -> dict[str, tuple[int, int]]:
    result: dict[str, tuple[int, int]] = {}
    for path in source.iterdir():
        if path.is_file() and path.suffix.lower() in SOURCE_SUFFIXES:
            stat = path.stat()
            result[path.name] = (stat.st_size, stat.st_mtime_ns)
    return result


def _source_files(source: Path) -> list[Path]:
    if not source.is_dir():
        raise ImportValidationError("source must be a directory containing a stable copy of DBF/FPT files")
    files = sorted((p for p in source.iterdir() if p.is_file() and p.suffix.lower() == ".dbf"), key=lambda p: p.name.casefold())
    if not files:
        raise ImportValidationError("no DBF files found in source directory")
    validate_names([p.stem for p in files])
    return files


def _sha256_file(path: Path, dataset_id: str) -> str:
    digest = hashlib.sha256(dataset_id.encode("utf-8"))
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _failure_log(output_root: Path, dataset_id: str, table: str | None, row_number: int | None, exc: Exception) -> None:
    """Keep a sanitized failure reason outside the ready dataset directory."""
    try:
        failure_dir = output_root / "import_failures"
        failure_dir.mkdir(exist_ok=True)
        _write_json(
            failure_dir / f"{dataset_id}-{uuid4().hex}.json",
            {
                "dataset_id": dataset_id,
                "failed_at": datetime.now(timezone.utc).isoformat(),
                "status": "failed",
                "table": table,
                "active_record_ordinal": row_number,
                "error_type": type(exc).__name__,
                "message": "Import failed; source values and paths are deliberately omitted.",
            },
        )
    except OSError:
        pass  # Original failure remains primary; no sensitive values go to stderr.


def import_dataset(
    source: str | Path,
    dataset_id: str,
    display_name: str,
    output_root: str | Path = "local_data/datasets",
    encoding: str | None = "cp874",
    source_system: str = "mem-loan-1.9",
    table_factory: Callable[[Path, str | None], Any] = _dbf_table,
    value_transform: Callable[[str, str, object], object] | None = None,
    data_classification: str | None = None,
    table_validator: Callable[[str, list[Any]], None] | None = None,
    metadata_extra: dict[str, Any] | None = None,
    progress_callback: Callable[[dict[str, Any]], None] | None = None,
) -> Path:
    """Import one folder, raising ImportValidationError and publishing nothing on failure.

    ``table_factory`` exists to test the reconciliation/publish contract without
    committing any DBF records. Production uses dbfread's streaming DBF reader.
    """
    validate_dataset_id(dataset_id)
    if not display_name.strip():
        raise ImportValidationError("display name must not be blank")
    source_path = Path(source).resolve()
    files = _source_files(source_path)
    source_before = _source_state(source_path)
    output_path = Path(output_root).resolve()
    if output_path == source_path or output_path.is_relative_to(source_path):
        raise ImportValidationError("output root must be outside the source copy")
    output_path.mkdir(parents=True, exist_ok=True)
    destination = output_path / dataset_id
    if destination.exists():
        raise ImportValidationError("dataset ID already exists; choose a new ID to preserve the previous snapshot")

    # Exclusive lock prevents two cooperating imports from publishing the same ID.
    lock_path = output_path / f".{dataset_id}.lock"
    try:
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError as exc:
        raise ImportValidationError("another import of this dataset ID is in progress") from exc
    os.close(lock_fd)
    work_dir: Path | None = None
    current_table: str | None = None
    current_row: int | None = None
    try:
        if destination.exists():
            raise ImportValidationError("dataset ID already exists")
        work_dir = Path(tempfile.mkdtemp(prefix=f".{dataset_id}.", dir=output_path))
        db_path = work_dir / "audit.sqlite"
        table_counts: dict[str, int] = {}
        table_logs: list[dict[str, Any]] = []
        with sqlite3.connect(db_path) as conn:
            conn.execute("PRAGMA journal_mode=DELETE")
            total_tables = len(files)
            for table_index, file_path in enumerate(files, start=1):
                current_table = file_path.stem
                current_row = None
                if progress_callback is not None:
                    progress_callback(
                        {
                            "phase": "importing_table",
                            "table": current_table,
                            "table_index": table_index,
                            "table_total": total_tables,
                            "rows_imported": 0,
                        }
                    )
                table = table_factory(file_path, encoding)
                fields = list(table.fields)
                field_names = [field.name for field in fields]
                validate_names(field_names)
                if not fields:
                    raise ImportValidationError("DBF table has no fields")
                if table_validator is not None:
                    table_validator(current_table, fields)
                source_total = int(table.header.numrecords)
                active = len(table.records)
                deleted = len(table.deleted)
                # Header count and physical length must agree before reading.
                headerlen = int(table.header.headerlen)
                recordlen = int(table.header.recordlen)
                if file_path.stat().st_size < headerlen + source_total * recordlen:
                    raise ImportValidationError("DBF file is shorter than header record count")
                reconcile(source_total, active, deleted, active, 0, 0)
                field_info: list[dict[str, Any]] = []
                columns: list[str] = []
                for field in fields:
                    storage = sqlite_type(field.type)
                    columns.append(f"{quote_identifier(field.name)} {storage}")
                    field_info.append(
                        {
                            "name": field.name,
                            "dbf_type": field.type,
                            "length": int(field.length),
                            "decimal_count": int(field.decimal_count),
                            "sqlite_type": storage,
                        }
                    )
                conn.execute(f"CREATE TABLE {quote_identifier(current_table)} ({', '.join(columns)})")
                placeholders = ", ".join("?" for _ in fields)
                insert_sql = f"INSERT INTO {quote_identifier(current_table)} VALUES ({placeholders})"
                imported = 0
                for ordinal, record in enumerate(table.records, start=1):
                    current_row = ordinal
                    values = []
                    for field in fields:
                        value = record[field.name]
                        if value_transform is not None:
                            value = value_transform(current_table, field.name, value)
                        if field.type == "Y" and isinstance(value, Decimal):
                            value = value.quantize(Decimal("0.0001"))
                        values.append(to_sqlite(value))
                    conn.execute(insert_sql, values)
                    imported += 1
                reconcile(source_total, active, deleted, imported, 0, 0)
                actual = conn.execute(f"SELECT COUNT(*) FROM {quote_identifier(current_table)}").fetchone()[0]
                if actual != imported:
                    raise ImportValidationError("SQLite row count differs from imported count")
                table_counts[current_table] = imported
                if progress_callback is not None:
                    progress_callback(
                        {
                            "phase": "table_done",
                            "table": current_table,
                            "table_index": table_index,
                            "table_total": total_tables,
                            "rows_imported": imported,
                        }
                    )
                table_logs.append(
                    {
                        "table": current_table,
                        "source_file": file_path.name,
                        "source_total": source_total,
                        "active": active,
                        "deleted": deleted,
                        "imported": imported,
                        "skipped": 0,
                        "failed": 0,
                        "fields": field_info,
                    }
                )
            conn.commit()
            integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
            if integrity != "ok":
                raise ImportValidationError("SQLite integrity check failed")
        if _source_state(source_path) != source_before:
            raise ImportValidationError("source files changed during import; use a stable copy")
        imported_at = datetime.now(timezone.utc).isoformat()
        snapshot_id = _sha256_file(db_path, dataset_id)
        metadata = {
            "schema_version": SCHEMA_VERSION,
            "dataset_id": dataset_id,
            "display_name": display_name.strip(),
            "source_system": source_system,
            "data_classification": data_classification or ("synthetic" if source_system == "synthetic-demo" else "unverified"),
            "importer_version": IMPORTER_VERSION,
            "imported_at": imported_at,
            "status": "ready",
            "snapshot_id": snapshot_id,
            "tables": table_counts,
        }
        if metadata_extra:
            if any(key in metadata for key in metadata_extra):
                raise ImportValidationError("privacy metadata conflicts with importer metadata")
            metadata.update(metadata_extra)
        import_log = {
            "schema_version": SCHEMA_VERSION,
            "dataset_id": dataset_id,
            "importer_version": IMPORTER_VERSION,
            "imported_at": imported_at,
            "status": "completed",
            "encoding": encoding or "from DBF language driver",
            "deleted_policy": "exclude deleted records from SQLite; count separately",
            "numeric_policy": "N/F/Y stored as exact decimal TEXT; binary floats stored as round-trip TEXT",
            "tables": table_logs,
            "warnings": [
                "CDX/DBC semantics and business control totals are not validated automatically.",
                "Source rowid in SQLite is an imported active-row ordinal, not the physical DBF record number.",
            ],
            "errors": [],
        }
        _write_json(work_dir / "metadata.json", metadata)
        _write_json(work_dir / "import_log.json", import_log)
        if destination.exists():
            raise ImportValidationError("dataset ID appeared during import")
        work_dir.rename(destination)
        work_dir = None
        return destination
    except Exception as exc:
        _failure_log(output_path, dataset_id, current_table, current_row, exc)
        if isinstance(exc, ImportValidationError):
            raise
        raise ImportValidationError(
            f"import failed in table {current_table or '(initialization)'}"
            + (f" at active record {current_row}" if current_row else "")
            + f" ({type(exc).__name__}); see sanitized failure log"
        ) from exc
    finally:
        if work_dir is not None:
            shutil.rmtree(work_dir, ignore_errors=True)
        try:
            lock_path.unlink()
        except FileNotFoundError:
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Import a stable, authorized DBF/FPT copy into a local SQLite dataset")
    parser.add_argument("--source", required=True, help="directory containing a stable copy of DBF/FPT files")
    parser.add_argument("--dataset-id", required=True, help="new, unique lowercase dataset ID")
    parser.add_argument("--name", required=True, help="display name; do not include personal data")
    parser.add_argument("--output-root", default="local_data/datasets", help="dataset storage outside Git")
    parser.add_argument("--encoding", default="cp874", help="DBF text encoding; use auto to trust DBF language driver")
    parser.add_argument("--synthetic", action="store_true", help="label a synthetic fixture as synthetic-demo, not Mem + Loan 1.9")
    args = parser.parse_args(argv)
    try:
        destination = import_dataset(
            args.source,
            args.dataset_id,
            args.name,
            args.output_root,
            None if args.encoding.lower() == "auto" else args.encoding,
            "synthetic-demo" if args.synthetic else "mem-loan-1.9",
        )
    except (ImportValidationError, OSError) as exc:
        print(f"Import failed: {exc}", file=sys.stderr)
        return 1
    print(f"Ready dataset: {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
