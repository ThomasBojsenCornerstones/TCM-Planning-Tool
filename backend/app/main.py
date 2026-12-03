"""HTTP API for the planner interface."""

from __future__ import annotations

from typing import Any

from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import services
from app.db.models import GtcCode, ImportBatch, ItemGroup, PlanRun, Scope
from app.db.session import get_session
from app.domain.orders import ImportRejected
from app.domain.values import ValueProblem, to_date, to_hhmm
from app.language.templates import sentence
from app.rules.scope import (
    UnknownScope,
    resolve_gtc_codes,
    resolve_item_groups,
    resolve_rules,
    resolve_settings,
    scope_chain,
)

app = FastAPI(title="Planlægning på linjen", version="0.1.0")


def _scope(session: Session, scope_id: str) -> Scope:
    try:
        return scope_chain(session, scope_id)[0]
    except UnknownScope as exc:
        raise HTTPException(404, f"Ukendt fabrik eller arbejdsstation: {scope_id}") from exc


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/scopes")
def list_scopes(session: Session = Depends(get_session)) -> list[dict[str, Any]]:
    scopes = session.scalars(select(Scope).order_by(Scope.id)).all()
    return [
        {"id": s.id, "parent_id": s.parent_id, "kind": s.kind, "name_da": s.name_da, "config": s.config or {}}
        for s in scopes
    ]


@app.get("/api/status")
def status(scope: str = Query(...), session: Session = Depends(get_session)) -> dict[str, Any]:
    sc = _scope(session, scope)
    rules = resolve_rules(session, scope)
    last = session.scalar(select(PlanRun).where(PlanRun.scope_id == scope).order_by(PlanRun.id.desc()).limit(1))
    return {
        "scope": {"id": sc.id, "name_da": sc.name_da},
        "rules": len(rules),
        "rules_approved": sum(r.version.status == "approved" for r in rules.values()),
        "rule_set_version": sum(r.version.version for r in rules.values()),
        "last_run": {"id": last.id, "at": last.created_at.isoformat()} if last else None,
    }


@app.get("/api/rules")
def list_rules(scope: str = Query(...), session: Session = Depends(get_session)) -> list[dict[str, Any]]:
    _scope(session, scope)
    settings = resolve_settings(session, scope)
    out = []
    for r in resolve_rules(session, scope).values():
        out.append(
            {
                "key": r.rule.key,
                "type": r.rule.type,
                "step": r.rule.step,
                "title_da": r.rule.title_da,
                "sentence_da": sentence(r.rule.type, r.params, settings),
                "description_en": r.rule.description_en,
                "source": r.rule.source,
                "scope_proposal": r.rule.scope_proposal,
                "scope_id": r.version.scope_id,
                "version": r.version.version,
                "status": r.version.status,
                "owner": r.version.owner,
                "approved_by": r.version.approved_by,
                "approved_at": r.version.approved_at.isoformat() if r.version.approved_at else None,
                "params": r.params,
                "assumptions": [{"text": a.text, "confirmed": a.confirmed} for a in r.rule.assumptions],
            }
        )
    return out


@app.get("/api/settings")
def list_settings(scope: str = Query(...), session: Session = Depends(get_session)) -> list[dict[str, Any]]:
    _scope(session, scope)
    return [
        {
            "key": s.key,
            "value": s.value,
            "scope_id": s.scope_id,
            "options": s.options,
            "question_da": s.question_da,
            "options_da": s.options_da,
        }
        for s in resolve_settings(session, scope).values()
    ]


@app.get("/api/reference/item-groups")
def item_groups(scope: str = Query(...), session: Session = Depends(get_session)) -> list[dict[str, Any]]:
    _scope(session, scope)
    rows: list[ItemGroup] = sorted(resolve_item_groups(session, scope).values(), key=lambda r: r.item_group)
    return [
        {
            "item_group": r.item_group,
            "family": r.family,
            "finish_first": r.finish_first,
            "business_name_da": r.business_name_da,
            "scope_id": r.scope_id,
        }
        for r in rows
    ]


@app.get("/api/reference/gtc-codes")
def gtc_codes(scope: str = Query(...), session: Session = Depends(get_session)) -> list[dict[str, Any]]:
    _scope(session, scope)
    rows: list[GtcCode] = sorted(resolve_gtc_codes(session, scope).values(), key=lambda r: r.gtc)
    return [{"gtc": r.gtc, "description": r.description, "scope_id": r.scope_id} for r in rows]


# -- import ----------------------------------------------------------------------------------------------------


@app.post("/api/imports")
async def create_import(
    scope: str = Query(...), file: UploadFile = File(...), session: Session = Depends(get_session)
) -> dict[str, Any]:
    _scope(session, scope)
    data = await file.read()
    try:
        batch = services.import_file(session, scope, data, file.filename or "")
    except ImportRejected as exc:
        raise HTTPException(422, {"message_da": exc.message_da}) from exc
    return {"id": batch.id, "report": batch.report, "orders": len(batch.orders)}


@app.get("/api/imports")
def list_imports(
    scope: str = Query(...), limit: int = Query(20, le=200), session: Session = Depends(get_session)
) -> list[dict[str, Any]]:
    _scope(session, scope)
    rows = session.scalars(
        select(ImportBatch).where(ImportBatch.scope_id == scope).order_by(ImportBatch.id.desc()).limit(limit)
    ).all()
    return [
        {
            "id": b.id,
            "filename": b.filename,
            "created_at": b.created_at.isoformat() if b.created_at else None,
            "report": b.report,
            "orders": len(b.orders),
        }
        for b in rows
    ]


@app.get("/api/imports/{batch_id}")
def get_import(batch_id: int, session: Session = Depends(get_session)) -> dict[str, Any]:
    batch = session.get(ImportBatch, batch_id)
    if batch is None:
        raise HTTPException(404, "Importen findes ikke")
    return {"id": batch.id, "scope_id": batch.scope_id, "filename": batch.filename, "report": batch.report}


# -- plans -------------------------------------------------------------------------------------------------------


class PlanRequest(BaseModel):
    import_id: int


def _plan_payload(run: PlanRun, with_trace: bool = False) -> dict[str, Any]:
    items = run.items if with_trace else [{k: v for k, v in i.items() if k != "trace"} for i in run.items]
    return {
        "id": run.id,
        "scope_id": run.scope_id,
        "import_id": run.import_batch_id,
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "summary": run.summary,
        "rule_versions": run.rule_versions,
        "schedule": run.schedule,
        "items": items,
    }


@app.post("/api/plans")
def create_plan(req: PlanRequest, session: Session = Depends(get_session)) -> dict[str, Any]:
    batch = session.get(ImportBatch, req.import_id)
    if batch is None:
        raise HTTPException(404, "Importen findes ikke")
    if batch.report.get("blocked"):
        raise HTTPException(409, {"message_da": "Importen er stoppet, fordi filen sandsynligvis er afkortet."})
    run = services.run_plan(session, batch)
    return _plan_payload(run)


def _run(session: Session, plan_id: int) -> PlanRun:
    run = session.get(PlanRun, plan_id)
    if run is None:
        raise HTTPException(404, "Planen findes ikke")
    return run


@app.get("/api/plans")
def list_plans(
    scope: str = Query(...), limit: int = Query(50, le=500), session: Session = Depends(get_session)
) -> list[dict[str, Any]]:
    _scope(session, scope)
    rows = session.execute(
        select(
            PlanRun.id,
            PlanRun.created_at,
            PlanRun.summary,
            PlanRun.rule_versions,
            PlanRun.schedule,
            ImportBatch.filename,
            ImportBatch.id,
        )
        .join(ImportBatch, ImportBatch.id == PlanRun.import_batch_id)
        .where(PlanRun.scope_id == scope)
        .order_by(PlanRun.id.desc())
        .limit(limit)
    ).all()
    return [
        {
            "id": r[0],
            "created_at": r[1].isoformat() if r[1] else None,
            "summary": r[2],
            "rule_versions": r[3],
            "scheduled_blocks": len(r[4] or {}),
            "filename": r[5],
            "import_id": r[6],
        }
        for r in rows
    ]


@app.get("/api/plans/{plan_id}")
def get_plan(plan_id: int, session: Session = Depends(get_session)) -> dict[str, Any]:
    return _plan_payload(_run(session, plan_id))


@app.get("/api/plans/{plan_id}/orders/{order_no}/trace")
def get_trace(plan_id: int, order_no: str, session: Session = Depends(get_session)) -> dict[str, Any]:
    run = _run(session, plan_id)
    for item in run.items:
        if item["values"].get("order_no") == order_no:
            return {"order_no": order_no, "position": item["position"], "trace": item["trace"]}
    raise HTTPException(404, "Ordren findes ikke i planen")


class ScheduleRequest(BaseModel):
    blocks: list[int] = Field(min_length=1)
    start_date: str | None = None
    start_time: str | None = None
    schedule_no: str | None = None


@app.put("/api/plans/{plan_id}/schedule")
def set_schedule(plan_id: int, req: ScheduleRequest, session: Session = Depends(get_session)) -> dict[str, Any]:
    run = _run(session, plan_id)
    try:
        start_date = to_date(req.start_date)[0] if req.start_date else None
        start_time = to_hhmm(req.start_time) if req.start_time else None
    except ValueProblem as exc:
        raise HTTPException(422, {"message_da": str(exc)}) from exc
    schedule = dict(run.schedule or {})
    for block in req.blocks:
        entry = dict(schedule.get(str(block), {}))
        if start_date:
            entry["start_date"] = start_date.isoformat()
        if start_time:
            entry["start_time"] = start_time
        if req.schedule_no is not None:
            entry["schedule_no"] = req.schedule_no
        schedule[str(block)] = entry
    run.schedule = schedule
    session.commit()
    return {"schedule": run.schedule}


@app.get("/api/plans/{plan_id}/export/preview")
def export_preview(
    plan_id: int, limit: int = Query(8, ge=1, le=100), session: Session = Depends(get_session)
) -> dict[str, Any]:
    from app.adapters.pms170mi_file import build_records

    run = _run(session, plan_id)
    ctx = services.export_context(session, run.scope_id)
    lines = services.plan_lines(run)
    columns = sorted(ctx.columns, key=lambda c: c.position)
    return {
        "fields": [c.field for c in columns],
        "descriptions": [c.description or c.field for c in columns],
        "rows": build_records(lines[:limit], ctx),
        "total_rows": len(lines),
    }


@app.get("/api/plans/{plan_id}/export")
def export_plan(plan_id: int, session: Session = Depends(get_session)) -> Response:
    run = _run(session, plan_id)
    result = services.export_plan(session, run)
    return Response(
        content=result.content,
        media_type=result.content_type,
        headers={"Content-Disposition": f'attachment; filename="{result.filename}"'},
    )
