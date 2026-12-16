"""Synthetic DBF/FPT fixtures. No cooperative or personal records are stored here."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys

import pytest

from importers.foxpro.importer import ImportValidationError, import_dataset
from importers.foxpro.validator import reconcile, to_sqlite, validate_dataset_id


def _dbf_field(name: str, field_type: str, length: int, decimals: int = 0) -> bytes:
    return struct.pack(
        "<11scLBBHBBBB7sB",
        name.encode("ascii").ljust(11, b"\0"),
        field_type.encode("ascii"),
        0,
        length,
        decimals,
        0,
        0,
        0,
        0,
        0,
        b"\0" * 7,
        0,
    )


def write_synthetic_dbf(folder: Path, *, bad_numeric: bool = False, with_memo: bool = True) -> Path:
    """Write a tiny Visual FoxPro-shaped fixture directly from format bytes."""
    folder.mkdir(parents=True, exist_ok=True)
    fields = [
        ("CODE", "C", 8, 0),
        ("THAI_NAME", "C", 32, 0),
        ("AMOUNT", "N", 20, 4),
        ("CURRENCY", "Y", 8, 4),
        ("ASOF", "D", 8, 0),
        ("ACTIVE", "L", 1, 0),
    ]
    if with_memo:
        fields.append(("NOTE", "M", 4, 0))
    headerlen = 32 + 32 * len(fields) + 1
    recordlen = 1 + sum(field[2] for field in fields)
    header = struct.pack(
        "<BBBBLHHHBBLLLBBH", 0x30, 126, 12, 10, 3, headerlen, recordlen,
        0, 0, 0, 0, 0, 0, 0, 0, 0,
    )
    field_headers = b"".join(_dbf_field(*field) for field in fields) + b"\r"

    def row(deleted: bool, code: str, thai: str, amount: str, currency_units: int, asof: str, active: bytes, memo_block: int) -> bytes:
        data = (
            code.encode("ascii").ljust(8, b" ")
            + thai.encode("cp874").ljust(32, b" ")
            + amount.encode("ascii").rjust(20, b" ")
            + struct.pack("<q", currency_units)
            + asof.encode("ascii")
            + active
        )
        if with_memo:
            data += struct.pack("<L", memo_block)
        assert len(data) == recordlen - 1
        return (b"*" if deleted else b" ") + data

    records = [
        row(False, "A001", "ตัวอย่าง", "not-a-number" if bad_numeric else "1234567890123.4567", 123456789, "20261210", b"T", 1),
        row(True, "A002", "ลบแล้ว", "4.0000", 40000, "20261210", b"F", 0),
        row(False, "A003", "ทดสอบ", "", 0, "00000000", b"?", 0),
    ]
    path = folder / "SAMPLE.DBF"
    path.write_bytes(header + field_headers + b"".join(records) + b"\x1a")
    if with_memo:
        memo = "บันทึกสังเคราะห์".encode("cp874")
        fpt_header = struct.pack(">LHH504s", 2, 0, 512, b"\0" * 504)
        block = struct.pack(">LL", 1, len(memo)) + memo
        (folder / "SAMPLE.FPT").write_bytes(fpt_header + block.ljust(512, b"\0"))
    return path


def test_import_synthetic_dbf_fpt_preserves_values_and_reconciles(tmp_path: Path) -> None:
    source = tmp_path / "source"
    write_synthetic_dbf(source)
    output = tmp_path / "datasets"
    dataset = import_dataset(source, "demo_01", "Synthetic demonstration", output, source_system="synthetic-demo")
    metadata = json.loads((dataset / "metadata.json").read_text(encoding="utf-8"))
    log = json.loads((dataset / "import_log.json").read_text(encoding="utf-8"))
    assert metadata["status"] == "ready"
    assert metadata["source_system"] == "synthetic-demo"
    assert metadata["data_classification"] == "synthetic"
    assert metadata["tables"] == {"SAMPLE": 2}
    assert metadata["snapshot_id"]
    assert log["tables"][0]["source_total"] == 3
    assert log["tables"][0]["active"] == 2
    assert log["tables"][0]["deleted"] == 1
    assert log["tables"][0]["imported"] == 2
    assert log["tables"][0]["skipped"] == 0
    assert log["tables"][0]["failed"] == 0
    with sqlite3.connect(dataset / "audit.sqlite") as conn:
        rows = conn.execute('SELECT CODE, THAI_NAME, AMOUNT, CURRENCY, ASOF, ACTIVE, NOTE FROM "SAMPLE" ORDER BY CODE').fetchall()
        assert rows == [
            ("A001", "ตัวอย่าง", "1234567890123.4567", "12345.6789", "2026-12-10", 1, "บันทึกสังเคราะห์"),
            ("A003", "ทดสอบ", None, "0.0000", None, None, None),
        ]


def test_failed_numeric_import_is_never_ready_and_keeps_sanitized_log(tmp_path: Path) -> None:
    source = tmp_path / "source"
    write_synthetic_dbf(source, bad_numeric=True)
    output = tmp_path / "datasets"
    with pytest.raises(ImportValidationError):
        import_dataset(source, "demo_02", "Synthetic demonstration", output)
    assert not (output / "demo_02").exists()
    reports = list((output / "import_failures").glob("*.json"))
    assert len(reports) == 1
    report = reports[0].read_text(encoding="utf-8")
    assert "not-a-number" not in report
    assert '"status": "failed"' in report


def test_numeric_overflow_marker_is_not_silently_null(tmp_path: Path) -> None:
    source = tmp_path / "source"
    path = write_synthetic_dbf(source, with_memo=False)
    data = path.read_bytes()
    # The fixture's first AMOUNT field is a 20-byte text numeric slot.
    first_record = 32 + 32 * 6 + 1
    amount_start = first_record + 1 + 8 + 32
    path.write_bytes(data[:amount_start] + b"*" * 20 + data[amount_start + 20:])
    with pytest.raises(ImportValidationError):
        import_dataset(source, "demo_06", "Synthetic overflow", tmp_path / "datasets")
    assert not (tmp_path / "datasets" / "demo_06").exists()


def test_missing_fpt_is_never_ready(tmp_path: Path) -> None:
    source = tmp_path / "source"
    write_synthetic_dbf(source)
    (source / "SAMPLE.FPT").unlink()
    with pytest.raises(ImportValidationError):
        import_dataset(source, "demo_03", "Synthetic demonstration", tmp_path / "datasets")
    assert not (tmp_path / "datasets" / "demo_03").exists()


def test_unresolved_memo_pointer_is_never_ready(tmp_path: Path) -> None:
    source = tmp_path / "source"
    write_synthetic_dbf(source)
    (source / "SAMPLE.FPT").write_bytes((source / "SAMPLE.FPT").read_bytes()[:512])
    with pytest.raises(ImportValidationError):
        import_dataset(source, "demo_07", "Synthetic bad memo", tmp_path / "datasets")
    assert not (tmp_path / "datasets" / "demo_07").exists()


def test_second_import_does_not_overwrite_existing_snapshot(tmp_path: Path) -> None:
    source = tmp_path / "source"
    write_synthetic_dbf(source)
    output = tmp_path / "datasets"
    dataset = import_dataset(source, "demo_04", "Synthetic demonstration", output)
    first_hash = json.loads((dataset / "metadata.json").read_text(encoding="utf-8"))["snapshot_id"]
    with pytest.raises(ImportValidationError, match="already exists"):
        import_dataset(source, "demo_04", "Another name", output)
    assert json.loads((dataset / "metadata.json").read_text(encoding="utf-8"))["snapshot_id"] == first_hash


def test_reconciliation_and_identifier_validation() -> None:
    reconcile(3, 2, 1, 2, 0, 0)
    with pytest.raises(ImportValidationError):
        reconcile(4, 2, 1, 2, 0, 0)
    with pytest.raises(ImportValidationError):
        reconcile(3, 2, 1, 1, 1, 0)
    with pytest.raises(ImportValidationError):
        validate_dataset_id("../outside")


def test_output_root_cannot_be_inside_source_copy(tmp_path: Path) -> None:
    source = tmp_path / "source"
    write_synthetic_dbf(source)
    with pytest.raises(ImportValidationError, match="outside"):
        import_dataset(source, "demo_08", "Synthetic", source / "datasets")
    assert not (source / "datasets").exists()


def test_value_conversion_preserves_decimal_null_and_datetime() -> None:
    assert to_sqlite(Decimal("0.1000000000000000001")) == "0.1000000000000000001"
    assert to_sqlite(None) is None
    assert to_sqlite(datetime(2026, 12, 10, 12, 30)).startswith("2026-12-10T12:30")


def test_cli_publishes_dataset_only_after_success(tmp_path: Path) -> None:
    source = tmp_path / "source"
    write_synthetic_dbf(source)
    output = tmp_path / "datasets"
    command = [
        sys.executable, "-m", "importers.foxpro.importer",
        "--source", str(source), "--dataset-id", "demo_05",
        "--name", "Synthetic CLI test", "--output-root", str(output), "--synthetic",
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert (output / "demo_05" / "audit.sqlite").exists()
    assert (output / "demo_05" / "metadata.json").exists()
    assert json.loads((output / "demo_05" / "metadata.json").read_text(encoding="utf-8"))["source_system"] == "synthetic-demo"


def test_vfp_b_double_table_needs_no_memo_file_but_memo_fields_and_dbase_b_still_do(tmp_path: Path) -> None:
    from importers.foxpro.importer import requires_memo_file

    assert requires_memo_file({"C", "B"}, 0x30) is False          # VFP: B is an in-record double
    assert requires_memo_file({"C", "B", "M"}, 0x30) is True
    assert requires_memo_file({"C", "G"}, 0x31) is True
    assert requires_memo_file({"C", "B"}, 0x83) is True           # dBase: B is a memo pointer
    assert requires_memo_file({"C", "N"}, 0x03) is False

    source = tmp_path / "source"
    source.mkdir()
    fields = [("CODE", "C", 4, 0), ("RATE", "B", 8, 0)]
    headerlen = 32 + 32 * len(fields) + 1
    header = struct.pack("<BBBBLHHHBBLLLBBH", 0x30, 126, 12, 10, 1, headerlen, 13, 0, 0, 0, 0, 0, 0, 0, 0, 0)
    record = b" " + b"R001" + struct.pack("<d", 0.1)
    (source / "RATES.DBF").write_bytes(
        header + b"".join(_dbf_field(*f) for f in fields) + b"\r" + record + b"\x1a")
    published = import_dataset(source, "demo_vfp_b", "Synthetic VFP double", tmp_path / "datasets")
    with sqlite3.connect(published / "audit.sqlite") as conn:
        assert conn.execute('SELECT "RATE" FROM "RATES"').fetchone()[0] == "0.1"
