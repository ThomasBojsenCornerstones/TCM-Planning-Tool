"""Adapter: plan -> PMS170MI Updat upload file (.xlsx).

Layout from `seed/pms170mi_export_mapping.csv`: field names in row 1, descriptions in row 2, one order per row
from row 3. If the planners' template is present (fixtures/private/pms170mi_template.xlsx), rows 1-2 are copied
from it so the file matches column for column. Constants come from factory config, never from code.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

from app.domain.values import date_to_m3, hhmm_to_m3
from app.ports.plan_sink import ExportContext, PlanLine, SinkResult

NUMERIC_FIELDS = {"STDT", "MSTI"}  # YYYYMMDD and HMM without leading zero


def _config_value(config: dict, dotted: str) -> Any:
    node: Any = config
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(f"Fabrikkens opsætning mangler '{dotted}'")
        node = node[part]
    return node


def _cell_value(col, line: PlanLine, context: ExportContext) -> Any:
    src, rule = col.source, col.value_or_rule
    if src == "empty":
        return None
    if src == "factory":
        return str(_config_value(context.factory_config, rule))
    if src == "factory_flag":
        flags = _config_value(context.factory_config, rule) or []
        return "1" if col.field in flags else None
    if src == "constant":
        return rule
    if src == "order":
        value = line.order.get(rule)
        return None if value is None else str(value)
    if src == "plan":
        if rule == "schedule_no":
            return line.schedule_no
        if rule == "start_date":
            return date_to_m3(line.start_date)
        if rule == "start_time":
            return hhmm_to_m3(line.start_time)
        raise KeyError(f"Ukendt planfelt '{rule}'")
    if src == "setting":
        mode = context.settings.get(rule, "empty")
        if mode == "empty":
            return None
        field = {"export_quantity": "quantity", "export_routing": "alternate_routing"}.get(rule)
        value = line.order.get(field) if field else None
        return None if value is None else str(value)
    raise KeyError(f"Ukendt kilde '{src}' for feltet {col.field}")


def build_records(lines: list[PlanLine], context: ExportContext) -> list[dict[str, Any]]:
    columns = sorted(context.columns, key=lambda c: c.position)
    return [{c.field: _cell_value(c, line, context) for c in columns} for line in lines]


class Pms170miFileSink:
    name = "pms170mi_file"

    def write(self, lines: list[PlanLine], context: ExportContext) -> SinkResult:
        columns = sorted(context.columns, key=lambda c: c.position)
        records = build_records(lines, context)
        template = Path(context.template_path) if context.template_path else None
        wb = Workbook()
        ws = wb.active
        ws.title = "PMS170MI"
        if template and template.exists():
            tws = load_workbook(template, read_only=True).worksheets[0]
            head = [list(r) for r in tws.iter_rows(min_row=1, max_row=2, values_only=True)]
            template_fields = [str(v).strip() if v is not None else "" for v in head[0]]
            ours = [c.field for c in columns]
            if template_fields[: len(ours)] != ours:
                raise ValueError("Skabelonens felter i række 1 matcher ikke opsætningen af PMS170MI-filen")
            ws.append(head[0][: len(ours)])
            ws.append(head[1][: len(ours)] if len(head) > 1 else [None] * len(ours))
        else:
            ws.append([c.field for c in columns])
            ws.append([c.description or c.field for c in columns])
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for rec in records:
            row = []
            for c in columns:
                value = rec[c.field]
                row.append(value)
            ws.append(row)
        for idx, c in enumerate(columns, start=1):
            if c.field in NUMERIC_FIELDS:
                continue
            for (cell,) in ws.iter_rows(min_row=3, min_col=idx, max_col=idx):
                cell.number_format = "@"
        buf = io.BytesIO()
        wb.save(buf)
        return SinkResult(filename="PMS170MI-Update.xlsx", content=buf.getvalue(), rows_written=len(records))
