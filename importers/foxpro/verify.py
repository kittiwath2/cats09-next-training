"""Technical acceptance check for an imported FoxPro → SQLite dataset.

Run with ``python -m importers.foxpro.verify --dataset-id <id>``.

The check is read-only with respect to the dataset: SQLite is opened only
through the shared read-only ``AuditContext`` and the snapshot hash is computed
with the importer's own function before and after the SQL checks. The only file
written is ``verification.json`` (atomically) in the dataset folder.

``technical_status = passed`` means the structure and row counts are internally
consistent. It is NOT an accounting reconciliation and NOT an approval to use
the dataset for a real audit.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
from typing import Any

from core.data_access import AuditContext, MissingSchemaError
from core.dataset_manager import DatasetManager

from .importer import _sha256_file
from .validator import ImportValidationError, validate_dataset_id


VERIFIER_VERSION = "0.1.0"
VERIFICATION_SCHEMA_VERSION = "1"
VERIFICATION_FILE = "verification.json"
REQUIRED_FILES = ("audit.sqlite", "metadata.json", "import_log.json")
COUNT_KEYS = ("source_total", "active", "deleted", "imported", "skipped", "failed")
SCOPE_NOTE = (
    "Technical structure and row-count checks only. Not an accounting/control-total "
    "reconciliation and not an approval to use this dataset for audit work."
)

PASSED = "passed"
FAILED = "failed"
SKIPPED = "skipped"


class VerificationError(ValueError):
    """The verification could not be carried out at all (bad ID, no folder)."""


def _check(check_id: str, status: str, message: str, **details: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {"id": check_id, "status": status, "message": message}
    if details:
        entry["details"] = details
    return entry


def _read_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    """Return (object, error). Errors name the problem only, never content or paths."""
    if path.is_symlink():
        return None, "file is a symbolic link"
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None, "file is missing"
    except (OSError, UnicodeError):
        return None, "file cannot be read as UTF-8"
    except json.JSONDecodeError:
        return None, "file is not valid JSON"
    if not isinstance(value, dict):
        return None, "file is not a JSON object"
    return value, None


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _write_atomic(path: Path, value: dict[str, Any]) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=".verification.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def verify_dataset(
    dataset_id: str,
    output_root: str | Path = "local_data/datasets",
    write: bool = True,
) -> dict[str, Any]:
    """Verify one dataset and return the report; write verification.json when ``write``.

    Raises VerificationError only when the dataset ID is malformed or its folder
    does not exist/is a symlink. Every other problem becomes a failed check.
    """
    try:
        validate_dataset_id(dataset_id)
    except ImportValidationError as exc:
        raise VerificationError(str(exc)) from exc
    root = Path(output_root).resolve()
    folder = root / dataset_id
    if folder.is_symlink() or not folder.is_dir():
        raise VerificationError("dataset folder does not exist")

    checks: list[dict[str, Any]] = []

    # 1. Required files: present, regular files, not symlinks.
    missing = [name for name in REQUIRED_FILES if not (folder / name).is_file()]
    linked = [name for name in REQUIRED_FILES if (folder / name).is_symlink()]
    if missing or linked:
        checks.append(_check("required_files", FAILED, "required dataset files are missing or are links",
                             missing=missing, symlinks=linked))
    else:
        checks.append(_check("required_files", PASSED, "audit.sqlite, metadata.json and import_log.json exist"))

    # 2. metadata.json and the shared Dataset Manager's acceptance.
    metadata, metadata_error = _read_json(folder / "metadata.json")
    snapshot_id = metadata.get("snapshot_id") if metadata else None
    if not isinstance(snapshot_id, str) or not snapshot_id.strip():
        snapshot_id = None
    metadata_tables: dict[str, int] | None = None
    if metadata is None:
        checks.append(_check("metadata", FAILED, f"metadata.json: {metadata_error}"))
    else:
        problems = []
        if metadata.get("dataset_id") != dataset_id:
            problems.append("dataset_id does not match folder")
        if metadata.get("status") != "ready":
            problems.append("status is not ready")
        if snapshot_id is None:
            problems.append("snapshot_id is missing or blank")
        tables = metadata.get("tables")
        if isinstance(tables, dict) and all(isinstance(k, str) and k and _is_count(v) for k, v in tables.items()):
            metadata_tables = tables
        else:
            problems.append("tables is not a mapping of table name to non-negative count")
        if problems:
            checks.append(_check("metadata", FAILED, "metadata.json is inconsistent", problems=problems))
        else:
            checks.append(_check("metadata", PASSED, "dataset_id, status=ready and snapshot_id are valid"))

    dataset = DatasetManager(root).get(dataset_id)
    if dataset is None:
        checks.append(_check("dataset_manager", FAILED,
                             "the shared Dataset Manager does not accept this dataset as ready"))
    else:
        checks.append(_check("dataset_manager", PASSED, "the shared Dataset Manager accepts this dataset"))

    # 3. import_log.json and its consistency with metadata.
    import_log, log_error = _read_json(folder / "import_log.json")
    log_tables: dict[str, dict[str, Any]] | None = None
    if import_log is None:
        checks.append(_check("import_log", FAILED, f"import_log.json: {log_error}"))
    else:
        problems = []
        if import_log.get("dataset_id") != dataset_id:
            problems.append("dataset_id does not match folder")
        if import_log.get("status") != "completed":
            problems.append("status is not completed")
        if import_log.get("errors"):
            problems.append("errors list is not empty")
        if metadata is not None:
            for key in ("importer_version", "imported_at"):
                if import_log.get(key) != metadata.get(key):
                    problems.append(f"{key} differs from metadata.json")
        entries = import_log.get("tables")
        if isinstance(entries, list) and all(isinstance(e, dict) and isinstance(e.get("table"), str) for e in entries):
            names = [e["table"] for e in entries]
            if len(set(names)) != len(names):
                problems.append("a table appears more than once")
            log_tables = {e["table"]: e for e in entries}
        else:
            problems.append("tables is not a list of table entries")
        if problems:
            checks.append(_check("import_log", FAILED, "import_log.json is inconsistent", problems=problems))
        else:
            checks.append(_check("import_log", PASSED, "import_log.json is complete and matches metadata"))

    # 4. Reconciliation equations from the import log.
    if log_tables is None:
        checks.append(_check("reconciliation", SKIPPED, "import_log.json tables are unavailable"))
    else:
        bad: list[dict[str, Any]] = []
        for name, entry in log_tables.items():
            if not all(_is_count(entry.get(key)) for key in COUNT_KEYS):
                bad.append({"table": name, "problem": "a count is missing or negative"})
                continue
            if entry["source_total"] != entry["active"] + entry["deleted"]:
                bad.append({"table": name, "problem": "source_total != active + deleted"})
            if entry["active"] != entry["imported"] + entry["skipped"] + entry["failed"]:
                bad.append({"table": name, "problem": "active != imported + skipped + failed"})
            if entry["skipped"] or entry["failed"]:
                bad.append({"table": name, "problem": "skipped or failed records in a ready dataset"})
        if bad:
            checks.append(_check("reconciliation", FAILED, "reconciliation equations do not hold", tables=bad))
        else:
            checks.append(_check("reconciliation", PASSED,
                                 "source_total = active + deleted and active = imported + skipped + failed"))

    # 5. Snapshot hash before touching SQLite (same function as the importer).
    sqlite_file = folder / "audit.sqlite"
    hash_before: str | None = None
    if not sqlite_file.is_file() or sqlite_file.is_symlink():
        checks.append(_check("snapshot_hash", SKIPPED, "audit.sqlite is unavailable"))
    else:
        hash_before = _sha256_file(sqlite_file, dataset_id)
        if snapshot_id is not None and hash_before == snapshot_id:
            checks.append(_check("snapshot_hash", PASSED, "SQLite hash matches metadata snapshot_id"))
        else:
            checks.append(_check("snapshot_hash", FAILED, "SQLite hash does not match metadata snapshot_id",
                                 computed=hash_before))

    # 6–8. SQLite checks, only through the shared read-only AuditContext.
    sqlite_tables: dict[str, int] | None = None
    if dataset is None:
        for check_id in ("sqlite_integrity", "table_names", "row_counts"):
            checks.append(_check(check_id, SKIPPED, "dataset is not accepted by the Dataset Manager"))
    else:
        context = AuditContext(dataset)
        integrity_ok = False
        try:
            result = [row[0] for row in context.query("PRAGMA integrity_check", limit=100)]
            integrity_ok = result == ["ok"]
            if integrity_ok:
                checks.append(_check("sqlite_integrity", PASSED, "PRAGMA integrity_check returned ok"))
            else:
                checks.append(_check("sqlite_integrity", FAILED, "PRAGMA integrity_check reported problems",
                                     problem_count=len(result)))
        except sqlite3.Error as exc:
            checks.append(_check("sqlite_integrity", FAILED, f"SQLite cannot be read ({type(exc).__name__})"))
        count_error: str | None = None
        if integrity_ok:
            try:
                sqlite_tables = {}
                for name in context.table_names():
                    quoted = context.quote_table(name)
                    sqlite_tables[name] = context.query(f"SELECT COUNT(*) FROM {quoted}")[0][0]
            except (sqlite3.Error, MissingSchemaError) as exc:
                sqlite_tables = None
                count_error = f"SQLite tables cannot be counted ({type(exc).__name__})"

        if sqlite_tables is None:
            if count_error:
                checks.append(_check("table_names", FAILED, count_error))
                checks.append(_check("row_counts", FAILED, count_error))
            else:
                checks.append(_check("table_names", SKIPPED, "SQLite integrity check did not pass"))
                checks.append(_check("row_counts", SKIPPED, "SQLite integrity check did not pass"))
        else:
            sqlite_names = set(sqlite_tables)
            meta_names = set(metadata_tables or {})
            log_names = set(log_tables or {})
            name_problems = {}
            if metadata_tables is not None and sqlite_names != meta_names:
                name_problems["missing_in_sqlite_vs_metadata"] = sorted(meta_names - sqlite_names)
                name_problems["extra_in_sqlite_vs_metadata"] = sorted(sqlite_names - meta_names)
            if log_tables is not None and sqlite_names != log_names:
                name_problems["missing_in_sqlite_vs_import_log"] = sorted(log_names - sqlite_names)
                name_problems["extra_in_sqlite_vs_import_log"] = sorted(sqlite_names - log_names)
            if metadata_tables is None or log_tables is None:
                checks.append(_check("table_names", FAILED, "metadata or import log tables are unavailable",
                                     sqlite_tables=sorted(sqlite_names)))
            elif name_problems:
                checks.append(_check("table_names", FAILED, "table names differ", **name_problems))
            else:
                checks.append(_check("table_names", PASSED, "SQLite, metadata and import log list the same tables",
                                     tables=sorted(sqlite_names)))

            mismatches = []
            for name in sorted(sqlite_names | meta_names | log_names):
                actual = sqlite_tables.get(name)
                in_meta = (metadata_tables or {}).get(name)
                in_log = (log_tables or {}).get(name, {}).get("imported")
                if not (actual is not None and actual == in_meta == in_log):
                    mismatches.append({"table": name, "sqlite": actual, "metadata": in_meta, "import_log_imported": in_log})
            if metadata_tables is None or log_tables is None:
                checks.append(_check("row_counts", FAILED, "metadata or import log counts are unavailable"))
            elif mismatches:
                checks.append(_check("row_counts", FAILED, "row counts differ", tables=mismatches))
            else:
                checks.append(_check("row_counts", PASSED, "SQLite row counts equal metadata and import log",
                                     total_rows=sum(sqlite_tables.values())))

    # 9. The snapshot must not change while it is being verified.
    if hash_before is None:
        checks.append(_check("snapshot_unchanged", SKIPPED, "audit.sqlite is unavailable"))
    else:
        hash_after = _sha256_file(sqlite_file, dataset_id) if sqlite_file.is_file() else None
        if hash_after == hash_before:
            checks.append(_check("snapshot_unchanged", PASSED, "SQLite hash is unchanged after verification"))
        else:
            checks.append(_check("snapshot_unchanged", FAILED, "SQLite file changed during verification"))

    technical_status = PASSED if all(c["status"] == PASSED for c in checks) else FAILED
    report: dict[str, Any] = {
        "schema_version": VERIFICATION_SCHEMA_VERSION,
        "verifier_version": VERIFIER_VERSION,
        "dataset_id": dataset_id,
        "snapshot_id": snapshot_id,
        "computed_snapshot_hash": hash_before,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "technical_status": technical_status,
        "scope": SCOPE_NOTE,
        "accounting_reconciliation": "not_performed",
        "checks": checks,
    }
    if write:
        _write_atomic(folder / VERIFICATION_FILE, report)
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Technical check of an imported dataset (structure and row counts only; not an accounting approval)"
    )
    parser.add_argument("--dataset-id", required=True, help="dataset ID to verify")
    parser.add_argument("--output-root", default="local_data/datasets", help="dataset storage root used by the importer")
    parser.add_argument("--no-write", action="store_true", help="print the result without writing verification.json")
    args = parser.parse_args(argv)
    try:
        report = verify_dataset(args.dataset_id, args.output_root, write=not args.no_write)
    except VerificationError as exc:
        print(f"Verification could not run: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"Verification could not run ({type(exc).__name__}); no result was written", file=sys.stderr)
        return 2
    for check in report["checks"]:
        print(f"[{check['status']:>7}] {check['id']}: {check['message']}")
    print(f"technical_status={report['technical_status']} (structure/row counts only; accounting totals not verified)")
    if not args.no_write:
        print(f"Wrote {args.dataset_id}/{VERIFICATION_FILE}")
    return 0 if report["technical_status"] == PASSED else 1


if __name__ == "__main__":
    raise SystemExit(main())
