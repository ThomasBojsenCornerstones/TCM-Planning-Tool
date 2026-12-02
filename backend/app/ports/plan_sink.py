"""Port: where a finished plan goes (upload file today, M3 API later)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class PlanLine:
    """One order as it is sent to M3: order fields plus what the planner scheduled."""

    order: dict[str, Any]
    schedule_no: str | None
    start_date: Any  # datetime.date | None
    start_time: str | None  # "HH:MM"


@dataclass
class ExportContext:
    scope_id: str
    columns: list[Any]  # ExportColumn rows
    factory_config: dict[str, Any]
    settings: dict[str, Any] = field(default_factory=dict)
    template_path: Any = None


@dataclass
class SinkResult:
    filename: str | None
    content: bytes | None
    rows_written: int
    content_type: str = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    detail: dict = field(default_factory=dict)


class PlanSink(Protocol):
    name: str

    def write(self, lines: list[PlanLine], context: ExportContext) -> SinkResult: ...
