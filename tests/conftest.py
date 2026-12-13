"""Synthetic SQLite snapshots only; no real cooperative records."""

from dataclasses import dataclass, field
import json
from pathlib import Path
import sqlite3

import pytest

from importers.foxpro.importer import import_dataset


@pytest.fixture
def dataset_factory(tmp_path):
    root = tmp_path / "datasets"
    root.mkdir()

    def create(dataset_id="demo_one", rows=None, status="ready"):
        folder = root / dataset_id
        folder.mkdir()
        rows = rows if rows is not None else [("M001", "Sample One"), ("M002", "")]
        with sqlite3.connect(folder / "audit.sqlite") as connection:
            connection.execute('CREATE TABLE "DEMO_MEMBERS" ("MEMBER_CODE" TEXT, "NAME" TEXT)')
            connection.executemany('INSERT INTO "DEMO_MEMBERS" VALUES (?, ?)', rows)
        metadata = {
            "schema_version": "1",
            "dataset_id": dataset_id,
            "display_name": f"Synthetic {dataset_id}",
            "source_system": "synthetic-demo",
            "importer_version": "test-fixture",
            "imported_at": "2026-12-10T00:00:00+00:00",
            "status": status,
            "snapshot_id": f"snapshot-{dataset_id}",
            "tables": {"DEMO_MEMBERS": len(rows)},
        }
        (folder / "metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
        return folder

    return root, create


# --- Datasets produced by the real importer from in-memory synthetic tables ---------------
# Shared through a fixture so test modules never import helpers from one another
# (works with both the default and --import-mode=importlib).

SENSITIVE_VALUE = "Synthetic Person Zeta"


@dataclass
class FakeField:
    name: str
    type: str
    length: int = 20
    decimal_count: int = 0


@dataclass
class FakeHeader:
    numrecords: int
    headerlen: int = 0
    recordlen: int = 0


@dataclass
class FakeTable:
    fields: list
    records: list
    deleted: list = field(default_factory=list)

    @property
    def header(self) -> FakeHeader:
        return FakeHeader(len(self.records) + len(self.deleted))


SYNTHETIC_TABLES = {
    "MEMBERS": FakeTable(
        [FakeField("CODE", "C"), FakeField("NAME", "C")],
        [{"CODE": "M001", "NAME": SENSITIVE_VALUE}, {"CODE": "M002", "NAME": "Synthetic Two"}],
        [{"CODE": "M003", "NAME": "deleted"}],
    ),
    "EMPTYTAB": FakeTable([FakeField("CODE", "C")], []),
}


@pytest.fixture
def imported_dataset(tmp_path):
    """Return ``create(dataset_id="verify_ok") -> (root, folder)`` using import_dataset()."""

    def create(dataset_id: str = "verify_ok", tables: dict | None = None):
        chosen = SYNTHETIC_TABLES if tables is None else tables
        source = tmp_path / f"source_{dataset_id}"
        source.mkdir()
        for name in chosen:
            (source / f"{name}.DBF").write_bytes(b"")
        root = tmp_path / "datasets"
        folder = import_dataset(
            source, dataset_id, "Synthetic verify", root,
            source_system="synthetic-demo", table_factory=lambda path, encoding: chosen[path.stem],
        )
        return root, folder

    create.sensitive_value = SENSITIVE_VALUE
    create.FakeTable = FakeTable
    create.FakeField = FakeField
    return create
