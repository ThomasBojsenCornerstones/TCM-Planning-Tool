"""Canonical order: the one shape the core works with, whatever the source."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CanonicalOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_row: int = Field(description="Row number in the source file (1-based), for tracing back")
    order_no: str
    facility: str | None = None
    gtc: str | None = None
    user_field_2: str | None = None
    responsible: str | None = None
    acquisition_code: str | None = None
    schedule_no: str | None = None
    start_date: date | None = None
    start_time: str | None = None  # "HH:MM"
    quantity: Decimal | None = None
    unit: str | None = None
    status: str | None = None
    priority: str | None = None
    alternate_routing: str | None = None
    warehouse: str | None = None
    product_no: str | None = None
    item_name: str | None = None
    am: str | None = None
    template_item: str | None = None
    family_code_m3: str | None = None
    item_group: str | None = None
    target_value: str | None = None
    ref_order_no: str | None = None
    ref_order_line: str | None = None
    ref_order_category: str | None = None
    item_height_m: Decimal | None = None
    item_length_m: Decimal | None = None
    net_weight: Decimal | None = None
    schedule_no_alt1: str | None = None
    schedule_no_alt2: str | None = None


CANONICAL_FIELDS = tuple(f for f in CanonicalOrder.model_fields if f != "source_row")


class ReportIssue(BaseModel):
    code: str
    message_da: str
    rows: list[int] = Field(default_factory=list)
    count: int = 0
    detail: dict = Field(default_factory=dict)


class ValidationReport(BaseModel):
    """What the import saw. Nothing silent: every rejection and normalisation is counted."""

    source: str
    filename: str | None = None
    sheet: str | None = None
    header_row: int | None = None
    rows_read: int = 0
    rows_accepted: int = 0
    rejected: list[ReportIssue] = Field(default_factory=list)
    warnings: list[ReportIssue] = Field(default_factory=list)
    blocked: bool = False

    def reject(self, code: str, message_da: str, row: int) -> None:
        self._bump(self.rejected, code, message_da, row)

    def warn(self, code: str, message_da: str, row: int | None = None, **detail) -> None:
        self._bump(self.warnings, code, message_da, row, detail)

    @staticmethod
    def _bump(bucket: list[ReportIssue], code: str, message_da: str, row: int | None, detail=None) -> None:
        for issue in bucket:
            if issue.code == code:
                issue.count += 1
                if row is not None and len(issue.rows) < 200:
                    issue.rows.append(row)
                return
        bucket.append(
            ReportIssue(code=code, message_da=message_da, rows=[row] if row else [], count=1, detail=detail or {})
        )

    @property
    def rejected_count(self) -> int:
        return sum(i.count for i in self.rejected)


class ImportResult(BaseModel):
    orders: list[CanonicalOrder]
    report: ValidationReport


class ImportRejected(Exception):
    """The file cannot be read as an order list at all (wrong layout, malformed, truncated with stop)."""

    def __init__(self, message_da: str, report: ValidationReport | None = None):
        super().__init__(message_da)
        self.message_da = message_da
        self.report = report
