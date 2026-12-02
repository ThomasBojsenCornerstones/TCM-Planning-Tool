"""Port: where orders come from. The core depends on this, never on a file format or on M3 directly."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from app.domain.orders import ImportResult


@dataclass
class ImportContext:
    scope_id: str
    columns: list[Any]  # ImportColumn rows (mapping from seed)
    settings: dict[str, Any] = field(default_factory=dict)  # resolved setting values by key


class OrderSource(Protocol):
    name: str

    def read(self, payload: Any, context: ImportContext) -> ImportResult: ...
