"""Technical verification of imported datasets. Synthetic data only."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest

from importers.foxpro.verify import VerificationError, main, verify_dataset


def _edit_json(path: Path, change) -> None:
    value = json.loads(path.read_text(encoding="utf-8"))
    change(value)
    path.write_text(json.dumps(value), encoding="utf-8")


def _status(report: dict) -> dict[str, str]:
    return {check["id"]: check["status"] for check in report["checks"]}


def test_clean_import_passes_and_writes_verification(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    sqlite_hash = hashlib.sha256((folder / "audit.sqlite").read_bytes()).hexdigest()
    report = verify_dataset("verify_ok", root)
    assert report["technical_status"] == "passed", report["checks"]
    assert set(_status(report).values()) == {"passed"}
    assert report["accounting_reconciliation"] == "not_performed"
    written = json.loads((folder / "verification.json").read_text(encoding="utf-8"))
    for key in ("schema_version", "dataset_id", "snapshot_id", "checked_at", "technical_status", "checks"):
        assert key in written
    assert written["snapshot_id"] == json.loads((folder / "metadata.json").read_text())["snapshot_id"]
    # Source snapshot untouched, no temp files left behind.
    assert hashlib.sha256((folder / "audit.sqlite").read_bytes()).hexdigest() == sqlite_hash
    assert not list(folder.glob(".verification.*"))
    assert sorted(p.name for p in folder.iterdir()) == ["audit.sqlite", "import_log.json", "metadata.json", "verification.json"]


def test_report_contains_no_record_values_or_paths(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    verify_dataset("verify_ok", root)
    text = (folder / "verification.json").read_text(encoding="utf-8")
    assert imported_dataset.sensitive_value not in text
    assert "M001" not in text
    assert str(tmp_path) not in text


def test_empty_table_dataset_passes(imported_dataset, tmp_path: Path) -> None:
    root, _ = imported_dataset()
    report = verify_dataset("verify_ok", root, write=False)
    assert report["technical_status"] == "passed"
    counts = next(c for c in report["checks"] if c["id"] == "table_names")
    assert "EMPTYTAB" in counts["details"]["tables"]


def test_modified_sqlite_fails_hash_and_row_counts(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    with sqlite3.connect(folder / "audit.sqlite") as conn:
        conn.execute('INSERT INTO "MEMBERS" VALUES (?, ?)', ("M999", "tampered"))
    report = verify_dataset("verify_ok", root)
    status = _status(report)
    assert report["technical_status"] == "failed"
    assert status["snapshot_hash"] == "failed"
    assert status["row_counts"] == "failed"
    mismatch = next(c for c in report["checks"] if c["id"] == "row_counts")["details"]["tables"]
    assert mismatch == [{"table": "MEMBERS", "sqlite": 3, "metadata": 2, "import_log_imported": 2}]
    assert "tampered" not in (folder / "verification.json").read_text(encoding="utf-8")


def test_metadata_snapshot_mismatch_fails(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    _edit_json(folder / "metadata.json", lambda m: m.update(snapshot_id="0" * 64))
    report = verify_dataset("verify_ok", root, write=False)
    assert _status(report)["snapshot_hash"] == "failed"
    assert report["technical_status"] == "failed"


def test_metadata_row_count_mismatch_fails(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    _edit_json(folder / "metadata.json", lambda m: m["tables"].update(MEMBERS=5))
    report = verify_dataset("verify_ok", root, write=False)
    assert _status(report)["row_counts"] == "failed"
    assert _status(report)["snapshot_hash"] == "passed"


def test_table_name_mismatch_fails(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    _edit_json(folder / "metadata.json", lambda m: m["tables"].update(GHOST=0))
    report = verify_dataset("verify_ok", root, write=False)
    check = next(c for c in report["checks"] if c["id"] == "table_names")
    assert check["status"] == "failed"
    assert check["details"]["missing_in_sqlite_vs_metadata"] == ["GHOST"]


def test_broken_reconciliation_fails(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    _edit_json(folder / "import_log.json", lambda log: log["tables"][0].update(source_total=99))
    report = verify_dataset("verify_ok", root, write=False)
    check = next(c for c in report["checks"] if c["id"] == "reconciliation")
    assert check["status"] == "failed"
    assert "source_total != active + deleted" in json.dumps(check)


def test_skipped_records_in_ready_dataset_fail(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    _edit_json(folder / "import_log.json",
               lambda log: log["tables"][0].update(active=3, source_total=4, skipped=1))
    report = verify_dataset("verify_ok", root, write=False)
    assert _status(report)["reconciliation"] == "failed"


@pytest.mark.parametrize("missing", ["import_log.json", "audit.sqlite", "metadata.json"])
def test_missing_file_fails_and_still_writes_report(imported_dataset, tmp_path: Path, missing: str) -> None:
    root, folder = imported_dataset()
    (folder / missing).unlink()
    report = verify_dataset("verify_ok", root)
    assert report["technical_status"] == "failed"
    assert _status(report)["required_files"] == "failed"
    assert json.loads((folder / "verification.json").read_text())["technical_status"] == "failed"


def test_not_ready_status_fails_without_opening_sqlite(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    _edit_json(folder / "metadata.json", lambda m: m.update(status="failed"))
    report = verify_dataset("verify_ok", root, write=False)
    status = _status(report)
    assert status["metadata"] == "failed"
    assert status["dataset_manager"] == "failed"
    assert status["sqlite_integrity"] == "skipped"
    assert report["technical_status"] == "failed"


def test_corrupt_json_is_reported_without_content(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    (folder / "import_log.json").write_text("{not json " + imported_dataset.sensitive_value, encoding="utf-8")
    report = verify_dataset("verify_ok", root)
    assert _status(report)["import_log"] == "failed"
    assert imported_dataset.sensitive_value not in (folder / "verification.json").read_text(encoding="utf-8")


def test_symlinked_metadata_is_rejected_without_reading_target(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    outside = tmp_path / "outside.json"
    outside.write_text((folder / "metadata.json").read_text(encoding="utf-8"), encoding="utf-8")
    (folder / "metadata.json").unlink()
    (folder / "metadata.json").symlink_to(outside)
    report = verify_dataset("verify_ok", root, write=False)
    assert report["technical_status"] == "failed"
    assert _status(report)["required_files"] == "failed"
    assert _status(report)["metadata"] == "failed"
    metadata_check = next(c for c in report["checks"] if c["id"] == "metadata")
    assert "symbolic link" in metadata_check["message"]
    assert report["snapshot_id"] is None  # the target's snapshot_id was never read


@pytest.mark.parametrize("name", ["import_log.json", "audit.sqlite"])
def test_symlinked_dataset_files_fail(imported_dataset, tmp_path: Path, name: str) -> None:
    root, folder = imported_dataset()
    outside = tmp_path / f"outside_{name}"
    outside.write_bytes((folder / name).read_bytes())
    (folder / name).unlink()
    (folder / name).symlink_to(outside)
    report = verify_dataset("verify_ok", root, write=False)
    assert report["technical_status"] == "failed"
    assert _status(report)["required_files"] == "failed"
    assert next(c for c in report["checks"] if c["id"] == "required_files")["details"]["symlinks"] == [name]


def test_symlinked_dataset_folder_is_refused(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    (root / "linked_one").symlink_to(folder)
    with pytest.raises(VerificationError):
        verify_dataset("linked_one", root)
    assert not (folder / "verification.json").exists()


def test_symlinked_verification_file_is_replaced_not_followed(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    outside = tmp_path / "outside_verification.json"
    outside.write_text("untouched", encoding="utf-8")
    (folder / "verification.json").symlink_to(outside)
    verify_dataset("verify_ok", root)
    assert outside.read_text(encoding="utf-8") == "untouched"
    assert not (folder / "verification.json").is_symlink()


def _unique_ids(report: dict) -> None:
    ids = [c["id"] for c in report["checks"]]
    assert len(ids) == len(set(ids)), ids


def test_corrupt_sqlite_fails_with_one_entry_per_check(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    (folder / "audit.sqlite").write_bytes(b"not a SQLite database" * 100)
    report = verify_dataset("verify_ok", root, write=False)
    _unique_ids(report)
    status = _status(report)
    assert report["technical_status"] == "failed"
    assert status["sqlite_integrity"] == "failed"
    assert status["table_names"] == status["row_counts"] == "skipped"
    assert str(tmp_path) not in json.dumps(report)


def test_count_failure_after_integrity_ok_is_reported_once(imported_dataset, tmp_path: Path, monkeypatch) -> None:
    root, _ = imported_dataset()

    def broken(self):
        raise sqlite3.OperationalError("simulated")

    monkeypatch.setattr("importers.foxpro.verify.AuditContext.table_names", broken)
    report = verify_dataset("verify_ok", root, write=False)
    _unique_ids(report)
    status = _status(report)
    assert status["sqlite_integrity"] == "passed"
    assert status["table_names"] == status["row_counts"] == "failed"
    assert report["technical_status"] == "failed"


def test_invalid_or_missing_dataset_id_raises(imported_dataset, tmp_path: Path) -> None:
    root = tmp_path / "datasets"
    root.mkdir()
    with pytest.raises(VerificationError):
        verify_dataset("../outside", root)
    with pytest.raises(VerificationError):
        verify_dataset("absent_one", root)
    assert main(["--dataset-id", "../x", "--output-root", str(root)]) == 2


def test_cli_exit_codes_and_output_without_paths(imported_dataset, tmp_path: Path) -> None:
    root, folder = imported_dataset()
    command = [sys.executable, "-m", "importers.foxpro.verify", "--dataset-id", "verify_ok", "--output-root", str(root)]
    ok = subprocess.run(command, capture_output=True, text=True, check=False)
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "technical_status=passed" in ok.stdout
    assert str(tmp_path) not in ok.stdout + ok.stderr
    _edit_json(folder / "metadata.json", lambda m: m["tables"].update(MEMBERS=7))
    bad = subprocess.run(command, capture_output=True, text=True, check=False)
    assert bad.returncode == 1
    assert "technical_status=failed" in bad.stdout
    assert imported_dataset.sensitive_value not in bad.stdout + bad.stderr
