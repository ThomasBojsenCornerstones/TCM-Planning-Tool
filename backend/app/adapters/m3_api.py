"""Mock M3 API adapters. They prove the core only depends on the ports; a real M3 client replaces them later."""

from __future__ import annotations

from typing import Any

from app.domain.orders import CanonicalOrder, ImportResult, ValidationReport
from app.ports.order_source import ImportContext
from app.ports.plan_sink import ExportContext, PlanLine, SinkResult


class M3ApiMockSource:
    """Returns canonical orders handed to it (as dicts), like a future MI call would."""

    name = "m3_api"

    def __init__(self, records: list[dict[str, Any]] | None = None):
        self.records = records or []

    def read(self, payload: Any, context: ImportContext) -> ImportResult:
        records = payload if payload is not None else self.records
        report = ValidationReport(source=self.name)
        orders: list[CanonicalOrder] = []
        for i, rec in enumerate(records, start=1):
            report.rows_read += 1
            if not rec.get("order_no"):
                report.reject("missing_order_no", "Rækken har intet ordrenummer", i)
                continue
            orders.append(CanonicalOrder(source_row=i, **rec))
        report.rows_accepted = len(orders)
        return ImportResult(orders=orders, report=report)


class M3ApiMockSink:
    """Collects the transactions a PMS170MI Updat call would receive."""

    name = "m3_api"

    def __init__(self) -> None:
        self.transactions: list[dict[str, Any]] = []

    def write(self, lines: list[PlanLine], context: ExportContext) -> SinkResult:
        from app.adapters.pms170mi_file import build_records

        records = build_records(lines, context)
        self.transactions.extend(records)
        return SinkResult(
            filename=None,
            content=None,
            rows_written=len(records),
            content_type="application/json",
            detail={"transactions": len(records)},
        )
