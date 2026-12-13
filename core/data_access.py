"""Read-only SQLite access for trusted audit modules."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Iterator, Mapping, Sequence

from .dataset_manager import DatasetInfo, DatasetManager


class DatasetUnavailableError(ValueError):
    pass


class MissingSchemaError(ValueError):
    pass


class AuditContext:
    def __init__(self, dataset: DatasetInfo):
        self.dataset = dataset

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        # The URI uses an already validated, internally constructed path.
        uri = self.dataset.sqlite_path.resolve().as_uri() + "?mode=ro"
        connection = sqlite3.connect(uri, uri=True)
        try:
            connection.execute("PRAGMA query_only = ON")
            connection.row_factory = sqlite3.Row
            yield connection
        finally:
            connection.close()

    def query(self, sql: str, params: Sequence | Mapping | None = None, limit: int = 1000) -> list[sqlite3.Row]:
        if limit < 1 or limit > 10000:
            raise ValueError("limit must be between 1 and 10000")
        with self.connection() as connection:
            cursor = connection.execute(sql, params or ())
            return cursor.fetchmany(limit)

    def table_names(self) -> list[str]:
        rows = self.query(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
        return [row["name"] for row in rows]

    def field_names(self, table_name: str) -> list[str]:
        quoted = self.quote_table(table_name)
        with self.connection() as connection:
            return [row[1] for row in connection.execute(f"PRAGMA table_info({quoted})")]

    def quote_table(self, table_name: str) -> str:
        if table_name not in self.table_names():
            raise MissingSchemaError(f"Unknown table: {table_name}")
        return self._quote(table_name)

    def quote_field(self, table_name: str, field_name: str) -> str:
        if field_name not in self.field_names(table_name):
            raise MissingSchemaError(f"Unknown field: {table_name}.{field_name}")
        return self._quote(field_name)

    def require_fields(self, required_schema: Mapping[str, Sequence[str]]) -> None:
        tables = set(self.table_names())
        for table, fields in required_schema.items():
            if table not in tables:
                raise MissingSchemaError(f"Missing table: {table}")
            available = set(self.field_names(table))
            missing = set(fields) - available
            if missing:
                raise MissingSchemaError(f"Missing fields in {table}: {', '.join(sorted(missing))}")

    @staticmethod
    def _quote(identifier: str) -> str:
        return '"' + identifier.replace('"', '""') + '"'


def get_audit_context(manager: DatasetManager, dataset_id: str) -> AuditContext:
    dataset = manager.get(dataset_id)
    if dataset is None:
        raise DatasetUnavailableError(f"Dataset is not ready: {dataset_id}")
    return AuditContext(dataset)
