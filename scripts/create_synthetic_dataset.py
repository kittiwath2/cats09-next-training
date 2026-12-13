"""Create a fully synthetic Dataset that the local web app can open.

Every value is generated here from a fixed seed; nothing is read from DBF/FPT,
SQLite or any other source. Table and field names carry a ``SYN_`` prefix so they
cannot be mistaken for Mem + Loan 1.9 tables, and the Dataset is labelled
``source_system=synthetic-demo`` / ``data_classification=synthetic``.

The rows pass through the project importer (reconciliation, metadata, import log)
and the technical verifier, so Data Explorer, the sample module and export behave
as they would with an imported Dataset. Output goes under the configured
``local_data`` folder only, which Git ignores.

Usage (from the project root)::

    .venv\\Scripts\\python.exe -m scripts.create_synthetic_dataset          (Windows)
    .venv/bin/python -m scripts.create_synthetic_dataset                    (macOS/Linux)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import random
import sys
import tempfile

import config
from importers.foxpro.importer import import_dataset
from importers.foxpro.validator import ImportValidationError, validate_dataset_id
from importers.foxpro.verify import verify_dataset

GENERATOR = "scripts.create_synthetic_dataset"
GENERATOR_VERSION = "1"
DEFAULT_ID = "synthetic_demo"
DISPLAY_NAME = "ข้อมูลสังเคราะห์สำหรับอบรม (ไม่ใช่ข้อมูลจริง)"


@dataclass
class SynField:
    name: str
    type: str
    length: int
    decimal_count: int = 0


@dataclass
class SynHeader:
    numrecords: int
    headerlen: int = 0
    recordlen: int = 0


@dataclass
class SynTable:
    """In-memory table with the attributes the importer reads from a DBF reader."""

    fields: list[SynField]
    records: list[dict]
    deleted: list[dict] = field(default_factory=list)

    @property
    def header(self) -> SynHeader:
        return SynHeader(len(self.records) + len(self.deleted))


def _money(rng: random.Random, low: int, high: int) -> Decimal:
    return Decimal(rng.randrange(low * 100, high * 100)) / 100


def build_tables(members: int = 200, seed: int = 1) -> dict[str, SynTable]:
    """Generate three related synthetic tables; deterministic for a given seed."""
    if not 10 <= members <= 5000:
        raise ValueError("members must be between 10 and 5000")
    rng = random.Random(seed)
    start = date(2020, 1, 1)

    member_rows = []
    for n in range(1, members + 1):
        member_rows.append({
            "SYN_MEMID": f"SM{n:05d}",
            "SYN_NAME": f"สมาชิกสังเคราะห์ {n:05d}",
            "SYN_GROUP": "" if n % 9 == 0 else f"G{rng.randint(1, 6):02d}",   # some blanks for the sample module
            "SYN_JOINDT": start + timedelta(days=rng.randrange(0, 1800)),
            "SYN_NOTE": "" if n % 4 else "หมายเหตุสังเคราะห์",
        })

    loan_rows, payment_rows = [], []
    loan_no = payment_no = 0
    for member in member_rows:
        for _ in range(rng.choice((0, 1, 1, 2))):
            loan_no += 1
            loan_id = f"SL{loan_no:06d}"
            opened = member["SYN_JOINDT"] + timedelta(days=rng.randrange(30, 900))
            principal = _money(rng, 5_000, 300_000)
            loan_rows.append({
                "SYN_LOANID": loan_id,
                "SYN_MEMID": member["SYN_MEMID"],
                "SYN_AMOUNT": principal,
                "SYN_RATE": Decimal(rng.randrange(300, 900)) / 100,
                "SYN_OPENDT": opened,
                "SYN_STATUS": "" if loan_no % 15 == 0 else rng.choice(("A", "A", "A", "C")),
            })
            for k in range(rng.randrange(0, 13)):
                payment_no += 1
                payment_rows.append({
                    "SYN_PAYID": f"SP{payment_no:07d}",
                    "SYN_LOANID": loan_id,
                    "SYN_PAYDT": opened + timedelta(days=30 * (k + 1)),
                    "SYN_PAYAMT": _money(rng, 500, 8_000),
                })

    deleted_member = {**member_rows[0], "SYN_MEMID": "SM99999", "SYN_NAME": "รายการลบสังเคราะห์"}
    return {
        "SYN_MEMBER": SynTable(
            [SynField("SYN_MEMID", "C", 8), SynField("SYN_NAME", "C", 40), SynField("SYN_GROUP", "C", 4),
             SynField("SYN_JOINDT", "D", 8), SynField("SYN_NOTE", "C", 40)],
            member_rows, [deleted_member]),
        "SYN_LOAN": SynTable(
            [SynField("SYN_LOANID", "C", 10), SynField("SYN_MEMID", "C", 8), SynField("SYN_AMOUNT", "N", 12, 2),
             SynField("SYN_RATE", "N", 5, 2), SynField("SYN_OPENDT", "D", 8), SynField("SYN_STATUS", "C", 1)],
            loan_rows),
        "SYN_PAYMNT": SynTable(
            [SynField("SYN_PAYID", "C", 10), SynField("SYN_LOANID", "C", 10), SynField("SYN_PAYDT", "D", 8),
             SynField("SYN_PAYAMT", "N", 12, 2)],
            payment_rows),
    }


def _inside(path: Path, root: Path) -> bool:
    return path == root or path.is_relative_to(root)


class OutputOutsideDataRoot(ValueError):
    """The requested output folder is not inside the app's data root (local_data)."""


def checked_output_root(output_root: Path | str) -> Path:
    """Resolve ``output_root`` (following symlinks) and require it inside ``config.DATA_ROOT``."""
    data_root = Path(config.DATA_ROOT).resolve()
    resolved = Path(output_root).resolve()
    if not _inside(resolved, data_root):
        raise OutputOutsideDataRoot("output must be inside the app data folder (local_data)")
    return resolved


def create_synthetic_dataset(output_root: Path, dataset_id: str = DEFAULT_ID, members: int = 200,
                             seed: int = 1) -> tuple[Path, dict]:
    """Import generated tables as a new Dataset and verify it. Returns (folder, verification report).

    Refuses (``OutputOutsideDataRoot``) any ``output_root`` outside ``config.DATA_ROOT`` before writing anything.
    """
    output_root = checked_output_root(output_root)
    validate_dataset_id(dataset_id)
    tables = build_tables(members, seed)
    with tempfile.TemporaryDirectory(prefix="cats-synthetic-") as tmp:
        source = Path(tmp)
        for name in tables:  # empty placeholders: the importer lists tables from file names only
            (source / f"{name}.DBF").write_bytes(b"")
        folder = import_dataset(
            source, dataset_id, DISPLAY_NAME, output_root,
            encoding="synthetic-in-memory",
            source_system="synthetic-demo",
            data_classification="synthetic",
            table_factory=lambda path, _encoding: tables[path.stem],
            metadata_extra={"synthetic_generator": GENERATOR, "generator_version": GENERATOR_VERSION,
                            "generator_seed": seed},
        )
    report = verify_dataset(dataset_id, output_root, write=True)
    return folder, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create a synthetic Dataset (no real data) under local_data/datasets")
    parser.add_argument("--dataset-id", default=DEFAULT_ID)
    parser.add_argument("--members", type=int, default=200, help="number of synthetic members (10–5000)")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--output-root", type=Path, default=None,
                        help="defaults to the app's datasets folder; must be inside the configured data root")
    args = parser.parse_args(argv)
    data_root = Path(config.DATA_ROOT).resolve()
    try:
        folder, report = create_synthetic_dataset(args.output_root or Path(config.DATASETS_ROOT),
                                                  args.dataset_id, args.members, args.seed)
    except OutputOutsideDataRoot:
        print("ปฏิเสธ: output ต้องอยู่ในโฟลเดอร์ข้อมูลของแอป (local_data)", file=sys.stderr)
        return 1
    except (ImportValidationError, ValueError) as exc:
        print(f"สร้างไม่สำเร็จ: {exc}", file=sys.stderr)
        return 1
    shown = folder.relative_to(data_root.parent) if _inside(folder, data_root.parent) else folder.name
    print(f"สร้าง Dataset สังเคราะห์ '{args.dataset_id}' ที่ {shown}")
    for name, table in build_tables(args.members, args.seed).items():
        print(f"  {name}: {len(table.records)} แถว")
    print(f"ผลตรวจทางเทคนิค: {report.get('technical_status')}")
    return 0 if report.get("technical_status") == "passed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
