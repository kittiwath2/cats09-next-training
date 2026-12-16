"""Discover only complete, published local datasets."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


DATASET_ID_PATTERN = re.compile(r"^[a-z][a-z0-9_-]{0,63}$")
PRIVATE_CLASSIFICATION = "agency_unmasked_local_only"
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
    storage_scope: str = "workspace_training"

    @property
    def table_count(self) -> int:
        return len(self.tables)

    @property
    def row_count(self) -> int:
        return sum(self.tables.values())


class DatasetManager:
    def __init__(
        self,
        root: Path,
        *,
        private_root: Path | None = None,
        allow_private: Callable[[], bool] | None = None,
    ):
        self.root = Path(root).resolve()
        resolved_private = Path(private_root).resolve() if private_root is not None else None
        self.private_root = resolved_private if resolved_private != self.root else None
        self._allow_private = allow_private

    def _private_allowed(self) -> bool:
        return True if self._allow_private is None else bool(self._allow_private())

    @staticmethod
    def is_private_dataset(info: DatasetInfo) -> bool:
        return (
            info.storage_scope == "private_outside_workspace"
            or info.metadata.get("data_classification") == PRIVATE_CLASSIFICATION
        )

    def _roots(self, *, include_private: bool = True) -> list[tuple[Path, str]]:
        roots: list[tuple[Path, str]] = [(self.root, "workspace_training")]
        if include_private and self.private_root is not None:
            roots.append((self.private_root, "private_outside_workspace"))
        return roots

    def exists_anywhere(self, dataset_id: str) -> bool:
        """Return True if any entry with dataset_id exists in either training or private roots."""
        if not DATASET_ID_PATTERN.fullmatch(dataset_id):
            return False
        for root, _ in self._roots(include_private=True):
            candidate = root / dataset_id
            if candidate.exists() or candidate.is_symlink():
                return True
        return False

    def _get_from_root(self, root: Path, storage_scope: str, dataset_id: str) -> DatasetInfo | None:
        folder = root / dataset_id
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
            storage_scope=storage_scope,
        )

    def get(self, dataset_id: str) -> DatasetInfo | None:
        if not DATASET_ID_PATTERN.fullmatch(dataset_id):
            return None
        allow_private = self._private_allowed()
        for root, scope in self._roots(include_private=allow_private):
            info = self._get_from_root(root, scope, dataset_id)
            if info is not None:
                if not allow_private and self.is_private_dataset(info):
                    return None
                return info
        return None

    def list_ready(self) -> list[DatasetInfo]:
        by_id: dict[str, DatasetInfo] = {}
        allow_private = self._private_allowed()
        for root, scope in self._roots(include_private=allow_private):
            if not root.is_dir():
                continue
            for folder in root.iterdir():
                if folder.is_dir() and not folder.is_symlink() and folder.name not in by_id:
                    info = self._get_from_root(root, scope, folder.name)
                    if info is not None and (allow_private or not self.is_private_dataset(info)):
                        by_id[info.dataset_id] = info
        return sorted(by_id.values(), key=lambda item: item.dataset_id)
