"""Discover only complete, published local datasets."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DATASET_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
REQUIRED_METADATA = {
    "schema_version",
    "dataset_id",
    "display_name",
    "source_system",
    "importer_version",
    "imported_at",
    "status",
    "snapshot_id",
    "tables",
}


@dataclass(frozen=True)
class DatasetInfo:
    dataset_id: str
    display_name: str
    source_system: str
    imported_at: str
    snapshot_id: str
    tables: dict[str, int]
    metadata: dict[str, Any]
    sqlite_path: Path

    @property
    def table_count(self) -> int:
        return len(self.tables)

    @property
    def row_count(self) -> int:
        return sum(self.tables.values())


class DatasetManager:
    def __init__(self, root: Path):
        self.root = Path(root).resolve()

    def get(self, dataset_id: str) -> DatasetInfo | None:
        if not DATASET_ID_PATTERN.fullmatch(dataset_id):
            return None
        folder = self.root / dataset_id
        if not folder.is_dir() or folder.is_symlink():
            return None
        metadata_path = folder / "metadata.json"
        sqlite_path = folder / "audit.sqlite"
        if metadata_path.is_symlink() or sqlite_path.is_symlink():
            return None
        if not metadata_path.is_file() or not sqlite_path.is_file():
            return None
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            return None
        if not isinstance(metadata, dict) or not REQUIRED_METADATA.issubset(metadata):
            return None
        if metadata.get("dataset_id") != dataset_id or metadata.get("status") != "ready":
            return None
        for key in ("display_name", "source_system", "snapshot_id", "imported_at", "importer_version"):
            if not isinstance(metadata.get(key), str) or not metadata[key].strip():
                return None
        tables = metadata["tables"]
        if not isinstance(tables, dict) or not all(
            isinstance(name, str) and name and isinstance(count, int) and not isinstance(count, bool) and count >= 0
            for name, count in tables.items()
        ):
            return None
        return DatasetInfo(
            dataset_id=dataset_id,
            display_name=metadata["display_name"],
            source_system=metadata["source_system"],
            imported_at=metadata["imported_at"],
            snapshot_id=metadata["snapshot_id"],
            tables=tables,
            metadata=metadata,
            sqlite_path=sqlite_path,
        )

    def list_ready(self) -> list[DatasetInfo]:
        if not self.root.is_dir():
            return []
        result = []
        for folder in self.root.iterdir():
            if folder.is_dir() and not folder.is_symlink():
                info = self.get(folder.name)
                if info is not None:
                    result.append(info)
        return sorted(result, key=lambda item: item.dataset_id)
