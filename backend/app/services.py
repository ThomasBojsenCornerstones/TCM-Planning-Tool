"""Application services: glue between the database, the ports and the engine."""

from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.cms100_file import Cms100FileSource
from app.adapters.pms170mi_file import Pms170miFileSink
from app.config import PRIVATE_FIXTURES_DIR
from app.db.models import ExportColumn, ImportBatch, ImportColumn, PlanRun
from app.domain.orders import ImportResult
from app.domain.values import to_date
from app.engine.pipeline import EngineInput, ItemGroupRow, RuleRef, item_to_dict, run_pipeline
from app.ports.order_source import ImportContext, OrderSource
from app.ports.plan_sink import ExportContext, PlanLine, PlanSink, SinkResult
from app.rules.scope import (
    factory_config,
    resolve_gtc_codes,
    resolve_item_groups,
    resolve_rules,
    resolve_settings,
)
from app.seed.loader import EXPORT_MAPPING, IMPORT_MAPPING


def setting_values(session: Session, scope_id: str) -> dict[str, Any]:
    resolved = resolve_settings(session, scope_id)
    values: dict[str, Any] = {k: s.value for k, s in resolved.items()}
    for k, s in resolved.items():
        if "statuses" in s.extra:
            values[f"{k}.list"] = s.extra["statuses"]
    return values


def engine_input(session: Session, scope_id: str) -> EngineInput:
    rules = [
        RuleRef.build(r.rule.key, r.rule.type, r.rule.step, r.params, r.version.version, r.version.status)
        for r in resolve_rules(session, scope_id).values()
    ]
    item_groups = {
        k: ItemGroupRow(family=v.family, finish_first=v.finish_first)
        for k, v in resolve_item_groups(session, scope_id).items()
    }
    gtc = {k: v.description for k, v in resolve_gtc_codes(session, scope_id).items()}
    return EngineInput(rules=rules, settings=setting_values(session, scope_id), item_groups=item_groups, gtc_codes=gtc)


def import_context(session: Session, scope_id: str) -> ImportContext:
    columns = session.scalars(select(ImportColumn).where(ImportColumn.mapping == IMPORT_MAPPING)).all()
    settings = setting_values(session, scope_id)
    rules = resolve_rules(session, scope_id)
    for r in rules.values():
        if r.rule.type == "normalise":
            settings["_accepted_date_formats"] = r.params.get("accepted_date_formats")
    return ImportContext(scope_id=scope_id, columns=list(columns), settings=settings)


def read_orders(session: Session, scope_id: str, source: OrderSource, payload: Any, **kwargs) -> ImportResult:
    return source.read(payload, import_context(session, scope_id), **kwargs)


def store_import(
    session: Session, scope_id: str, result: ImportResult, source: str, filename: str | None
) -> ImportBatch:
    batch = ImportBatch(
        scope_id=scope_id,
        source=source,
        filename=filename,
        report=result.report.model_dump(mode="json"),
        orders=[o.model_dump(mode="json") for o in result.orders],
    )
    session.add(batch)
    session.commit()
    return batch


def import_file(session: Session, scope_id: str, data: bytes, filename: str) -> ImportBatch:
    result = read_orders(session, scope_id, Cms100FileSource(), data, filename=filename)
    return store_import(session, scope_id, result, Cms100FileSource.name, filename)


def run_plan(session: Session, batch: ImportBatch) -> PlanRun:
    inp = engine_input(session, batch.scope_id)
    result = run_pipeline(batch.orders, inp)
    items = [item_to_dict(it, inp.gtc_codes) for it in result.items]
    items.sort(key=lambda d: (d["position"] is None, d["position"] or 0))
    run = PlanRun(
        scope_id=batch.scope_id,
        import_batch_id=batch.id,
        rule_versions=result.rule_versions,
        settings={k: v for k, v in inp.settings.items() if not k.startswith("_")},
        summary=result.summary,
        items=items,
        schedule={},
    )
    session.add(run)
    session.commit()
    return run


def plan_lines(run: PlanRun) -> list[PlanLine]:
    """Orders in sequence with the schedule the planner set per block."""
    lines = []
    for item in run.items:
        if item["position"] is None:
            continue
        sched = run.schedule.get(str(item["block"]), {})
        start_date, _ = to_date(sched.get("start_date")) if sched.get("start_date") else (None, None)
        lines.append(
            PlanLine(
                order=item["values"],
                schedule_no=sched.get("schedule_no"),
                start_date=start_date,
                start_time=sched.get("start_time"),
            )
        )
    return lines


def export_context(session: Session, scope_id: str) -> ExportContext:
    columns = session.scalars(select(ExportColumn).where(ExportColumn.mapping == EXPORT_MAPPING)).all()
    template = PRIVATE_FIXTURES_DIR / "pms170mi_template.xlsx"
    return ExportContext(
        scope_id=scope_id,
        columns=list(columns),
        factory_config=factory_config(session, scope_id),
        settings=setting_values(session, scope_id),
        template_path=template if template.exists() else None,
    )


def export_plan(session: Session, run: PlanRun, sink: PlanSink | None = None) -> SinkResult:
    sink = sink or Pms170miFileSink()
    return sink.write(plan_lines(run), export_context(session, run.scope_id))
