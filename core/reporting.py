"""Shared result shape and status rules for deterministic checks."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


STATUSES = {
    "completed_no_exception",
    "completed_with_exception",
    "insufficient_data",
    "error",
}


@dataclass(frozen=True)
class AuditResult:
    module_id: str
    module_version: str
    dataset_id: str
    snapshot_id: str
    objective: str
    rule: str
    scope: str
    status: str
    in_scope_count: int
    tested_count: int
    exception_count: int
    untestable_count: int
    parameters: dict[str, Any] = field(default_factory=dict)
    limitations: tuple[str, ...] = ()
    source_identifiers: tuple[str, ...] = ()
    run_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError("Unknown audit status")
        for name in ("in_scope_count", "tested_count", "exception_count", "untestable_count"):
            if getattr(self, name) < 0:
                raise ValueError(f"{name} must be nonnegative")
        if self.status == "completed_no_exception" and self.exception_count:
            raise ValueError("No-exception status cannot have exceptions")
