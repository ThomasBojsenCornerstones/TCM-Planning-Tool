"""Scope resolution: work centre, then factory, then global. The most specific scope wins.

Rule versions: at each scope (most specific first) the latest *approved* version wins.
If no scope has an approved version, the version loaded from `seed/` is used (still a draft:
the trace says so). A planner's draft never affects a run until it is approved.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import GtcCode, ItemGroup, Rule, RuleVersion, Scope, Setting

SEED_AUTHOR = "seed"


class UnknownScope(LookupError):
    pass


def scope_chain(session: Session, scope_id: str) -> list[Scope]:
    """[scope, parent, ..., global], most specific first."""
    chain: list[Scope] = []
    current = session.get(Scope, scope_id)
    if current is None:
        raise UnknownScope(scope_id)
    seen: set[str] = set()
    while current is not None and current.id not in seen:
        chain.append(current)
        seen.add(current.id)
        current = session.get(Scope, current.parent_id) if current.parent_id else None
    return chain


def factory_of(session: Session, scope_id: str) -> Scope | None:
    for scope in scope_chain(session, scope_id):
        if scope.kind == "factory":
            return scope
    return None


def factory_config(session: Session, scope_id: str) -> dict[str, Any]:
    """Config blocks merged up the chain; the most specific value wins per top-level block key."""
    merged: dict[str, Any] = {}
    for scope in reversed(scope_chain(session, scope_id)):
        for block, values in (scope.config or {}).items():
            if isinstance(values, dict):
                merged.setdefault(block, {}).update(values)
            else:
                merged[block] = values
    return merged


@dataclass
class ResolvedSetting:
    key: str
    value: Any
    scope_id: str
    options: list | None
    question_da: str
    options_da: dict | None
    extra: dict = field(default_factory=dict)


def resolve_settings(session: Session, scope_id: str) -> dict[str, ResolvedSetting]:
    chain = [s.id for s in scope_chain(session, scope_id)]
    rows = session.scalars(select(Setting).where(Setting.scope_id.in_(chain))).all()
    rank = {sid: i for i, sid in enumerate(chain)}
    out: dict[str, ResolvedSetting] = {}
    for row in sorted(rows, key=lambda r: rank[r.scope_id], reverse=True):
        out[row.key] = ResolvedSetting(
            row.key, row.value, row.scope_id, row.options, row.question_da, row.options_da, row.extra or {}
        )
    return out


@dataclass
class ResolvedRule:
    rule: Rule
    version: RuleVersion

    @property
    def key(self) -> str:
        return self.rule.key

    @property
    def params(self) -> dict:
        return self.version.params or {}


def effective_version(session: Session, rule: Rule, chain_ids: list[str]) -> RuleVersion | None:
    versions = session.scalars(
        select(RuleVersion).where(RuleVersion.rule_id == rule.id, RuleVersion.scope_id.in_(chain_ids))
    ).all()
    by_scope: dict[str, list[RuleVersion]] = {}
    for v in versions:
        by_scope.setdefault(v.scope_id, []).append(v)
    for sid in chain_ids:
        approved = [v for v in by_scope.get(sid, []) if v.status == "approved"]
        if approved:
            return max(approved, key=lambda v: v.version)
    for sid in chain_ids:
        seeded = [v for v in by_scope.get(sid, []) if v.created_by == SEED_AUTHOR]
        if seeded:
            return min(seeded, key=lambda v: v.version)
    return None


def resolve_rules(session: Session, scope_id: str) -> dict[str, ResolvedRule]:
    chain_ids = [s.id for s in scope_chain(session, scope_id)]
    out: dict[str, ResolvedRule] = {}
    for rule in session.scalars(select(Rule).order_by(Rule.key)).all():
        version = effective_version(session, rule, chain_ids)
        if version is not None:
            out[rule.key] = ResolvedRule(rule, version)
    return out


def _merge_rows(rows, chain_ids: list[str], key_attr: str):
    rank = {sid: i for i, sid in enumerate(chain_ids)}
    out = {}
    for row in sorted(rows, key=lambda r: rank[r.scope_id], reverse=True):
        out[getattr(row, key_attr)] = row
    return out


def resolve_item_groups(session: Session, scope_id: str) -> dict[str, ItemGroup]:
    chain_ids = [s.id for s in scope_chain(session, scope_id)]
    rows = session.scalars(select(ItemGroup).where(ItemGroup.scope_id.in_(chain_ids))).all()
    return _merge_rows(rows, chain_ids, "item_group")


def resolve_gtc_codes(session: Session, scope_id: str) -> dict[str, GtcCode]:
    chain_ids = [s.id for s in scope_chain(session, scope_id)]
    rows = session.scalars(select(GtcCode).where(GtcCode.scope_id.in_(chain_ids))).all()
    return _merge_rows(rows, chain_ids, "gtc")
