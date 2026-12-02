"""The rule engine: five steps, seven rule types, and a trace entry per rule per order.

Steps: 1 klargør data · 2 find familie · 3 læs mål · 4 læg rækkefølge · 5 kontroller.
The engine is pure: it receives orders, resolved rules, settings and reference tables, and returns the plan.
Trace entries carry a message code and parameters; the interface turns them into Danish via da.json.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any

from app.engine.excel_sort import sort_rows
from app.rules.schemas import (
    ExtractDimensionsParams,
    InheritFromReferenceParams,
    LookupFamilyParams,
    NormaliseParams,
    PrimaryDimensionParams,
    SequenceParams,
    ValidateParams,
    validate_params,
)

STEPS: list[tuple[str, str]] = [
    ("1", "klargoer_data"),
    ("2", "find_familie"),
    ("3", "laes_maal"),
    ("4", "laeg_raekkefoelge"),
    ("5", "kontroller"),
]
EXECUTABLE_TYPES = {
    "normalise",
    "inherit_from_reference",
    "lookup_family",
    "extract_dimensions",
    "primary_dimension",
    "sequence",
    "validate",
}
OTHER = {"height": "width", "width": "height"}


@dataclass
class RuleRef:
    key: str
    type: str
    step: str
    version: int
    status: str
    params: Any  # validated params model

    @classmethod
    def build(
        cls, key: str, rule_type: str, step: str, params: dict, version: int = 1, status: str = "draft"
    ) -> RuleRef:
        return cls(key, rule_type, str(step), version, status, validate_params(rule_type, params))

    @property
    def order_within_step(self) -> int:
        p = self.params
        if self.type == "normalise":
            return 0
        if self.type == "inherit_from_reference":
            return 1
        if self.type == "extract_dimensions":
            return 2
        if self.type == "primary_dimension":
            return 4 if p.is_fallback else 3
        if self.type == "sequence":
            return 6 if p.is_ordering else 5
        return 1


@dataclass
class ItemGroupRow:
    family: str
    finish_first: str


@dataclass
class EngineInput:
    rules: list[RuleRef]
    settings: dict[str, Any]
    item_groups: dict[str, ItemGroupRow]
    gtc_codes: dict[str, str] = field(default_factory=dict)  # code -> description


@dataclass
class WorkItem:
    index: int
    values: dict[str, Any]
    excluded: bool = False
    has_rule: bool = False
    flags: list[str] = field(default_factory=list)
    needs_decision: list[str] = field(default_factory=list)
    position: int | None = None
    block: int | None = None
    trace: list[dict] = field(default_factory=list)

    def log(self, rule: RuleRef, code: str, inputs: dict | None = None, outcome: dict | None = None) -> None:
        self.trace.append(
            {
                "step": rule.step,
                "rule": rule.key,
                "version": rule.version,
                "status": rule.status,
                "code": code,
                "inputs": inputs or {},
                "outcome": outcome or {},
            }
        )


@dataclass
class PlanResult:
    items: list[WorkItem]
    summary: dict[str, Any]
    rule_versions: dict[str, int]


def _num(value: Any) -> Any:
    """JSON-friendly number for output."""
    if isinstance(value, Decimal):
        return int(value) if value == value.to_integral_value() else float(value)
    return value


# -- rule types ----------------------------------------------------------------------------------------------


def run_normalise(items: list[WorkItem], rule: RuleRef, inp: EngineInput) -> None:
    p: NormaliseParams = rule.params
    mode = inp.settings.get(p.statuses_in_scope_setting, "all")
    allowed = set(inp.settings.get(f"{p.statuses_in_scope_setting}.list") or [])
    for it in items:
        status = it.values.get("status")
        if mode == "all" or status in allowed:
            it.log(rule, "normalise.in_scope", {"status": status})
        else:
            it.excluded = True
            it.log(rule, "normalise.out_of_scope", {"status": status}, {"excluded": True})


def run_inherit(items: list[WorkItem], rule: RuleRef, inp: EngineInput) -> None:
    p: InheritFromReferenceParams = rule.params
    index = {it.values.get(p.match_field): it for it in items if it.values.get(p.match_field)}
    for it in items:
        if it.values.get("item_group") != p.trigger_item_group:
            it.log(rule, "inherit.not_applicable", {"item_group": it.values.get("item_group")})
            continue
        ref = it.values.get(p.reference_field)
        parent = index.get(ref) if ref else None
        if parent is None or parent is it:
            it.log(rule, "inherit.no_parent", {"ref": ref})
            continue
        before = {f: it.values.get(f) for f in p.copy_fields}
        for f in p.copy_fields:
            it.values[f] = parent.values.get(f)
        it.log(rule, "inherit.copied", {"ref": ref, "before": before}, {f: it.values.get(f) for f in p.copy_fields})


def run_lookup_family(items: list[WorkItem], rule: RuleRef, inp: EngineInput) -> None:
    p: LookupFamilyParams = rule.params
    source = inp.settings.get(p.family_source_setting, "item_group_table")
    for it in items:
        group = it.values.get("item_group")
        if source == "m3_field_f3":
            family = it.values.get("family_code_m3")
            it.values["family"] = family if family else ""
            it.log(rule, "family.from_m3" if family else "family.not_found", {"item_group": group}, {"family": family})
            continue
        row = inp.item_groups.get(group) if group else None
        # Legacy: VLOOKUP wrapped in IFERROR -> "" (text) when the group is not in the table
        it.values["family"] = row.family if row else ""
        it.log(
            rule,
            "family.found" if row else "family.not_found",
            {"item_group": group},
            {"family": row.family if row else None},
        )


def _parse_dimension(name: str | None, p: ExtractDimensionsParams, pattern: re.Pattern) -> Decimal | None:
    if not name:
        return None
    match = pattern.search(name)
    if not match:
        return None
    raw = match.group(p.group_index)
    if p.decimal_separator == ",":
        raw = raw.replace(".", "").replace(",", ".")
    try:
        return Decimal(raw)
    except InvalidOperation:
        return None


def run_extract_dimensions(items: list[WorkItem], rule: RuleRef, inp: EngineInput) -> None:
    p: ExtractDimensionsParams = rule.params
    pattern = re.compile(p.name_pattern)
    source = inp.settings.get(p.dimension_source_setting, "item_name")
    for it in items:
        name = it.values.get("item_name")
        value = None
        origin = "name"
        if source == "m3_item_fields_then_name" and p.dimension == "height" and it.values.get("item_length_m"):
            value = Decimal(str(it.values["item_length_m"])) * 1000
            origin = "m3_length"
        if value is None:
            value = _parse_dimension(name, p, pattern)
        # Legacy: formula gives "" (text) when the name has no dimensions
        it.values[p.dimension] = value if value is not None else ""
        it.log(
            rule,
            f"dimension.{origin}" if value is not None else "dimension.not_found",
            {"item_name": name, "dimension": p.dimension},
            {"value": _num(value)},
        )


def run_primary_dimension(items: list[WorkItem], rule: RuleRef, inp: EngineInput) -> None:
    p: PrimaryDimensionParams = rule.params
    if not p.is_fallback:
        for it in items:
            group = it.values.get("item_group")
            row = inp.item_groups.get(group) if group else None
            if row:
                it.has_rule = True
                it.values["primary_dimension"] = row.finish_first
                it.log(
                    rule, f"primary.{row.finish_first}", {"item_group": group}, {"primary_dimension": row.finish_first}
                )
            else:
                it.values["primary_dimension"] = None
                it.log(rule, "primary.no_rule", {"item_group": group})
        return
    behaviour = inp.settings.get(p.behaviour_setting, "legacy_height_and_flag")
    for it in items:
        if it.has_rule:
            it.log(rule, "fallback.not_needed", {"item_group": it.values.get("item_group")})
            continue
        if behaviour == "legacy_height_and_flag":
            it.values["primary_dimension"] = p.legacy_default_dimension
            if p.legacy_flag_text:
                it.values["flag"] = p.legacy_flag_text
                it.flags.append("missing_rule")
            it.log(
                rule,
                "fallback.legacy",
                {"item_group": it.values.get("item_group")},
                {"primary_dimension": p.legacy_default_dimension, "flag": p.legacy_flag_text},
            )
        else:
            it.needs_decision.append("missing_rule")
            it.log(
                rule, "fallback.needs_decision", {"item_group": it.values.get("item_group")}, {"needs_decision": True}
            )


def run_sequence_values(items: list[WorkItem], rule: RuleRef, inp: EngineInput) -> None:
    for it in items:
        dim = it.values.get("primary_dimension")
        if dim not in OTHER:
            it.values["primary_sort_value"] = None
            it.values["secondary_sort_value"] = None
            it.log(rule, "sortvalues.none", {"primary_dimension": dim})
            continue
        it.values["primary_sort_value"] = it.values.get(dim)
        it.values["secondary_sort_value"] = it.values.get(OTHER[dim])
        it.log(
            rule,
            "sortvalues.set",
            {"primary_dimension": dim},
            {"primary": _num(it.values["primary_sort_value"]), "secondary": _num(it.values["secondary_sort_value"])},
        )


def run_sequence_order(items: list[WorkItem], rule: RuleRef, inp: EngineInput) -> None:
    p: SequenceParams = rule.params
    keys = [(k.field, k.direction) for k in p.keys or []]
    eligible = [it for it in items if not it.excluded and not it.needs_decision]
    ordered = sort_rows(eligible, keys, lambda it, f: it.values.get(f), legacy=p.legacy_excel_semantics)
    previous = None
    block = 0
    for pos, it in enumerate(ordered, start=1):
        signature = tuple(str(it.values.get(f)) for f in p.block_break_fields)
        if signature != previous:
            block += 1
            previous = signature
        it.position, it.block = pos, block
        it.log(rule, "sequence.placed", {f: _num(it.values.get(f)) for f, _ in keys}, {"position": pos, "block": block})
    for it in items:
        if it.position is None:
            reason = "excluded" if it.excluded else "needs_decision"
            it.log(rule, f"sequence.{reason}", {}, {"position": None})


def run_validate(items: list[WorkItem], rule: RuleRef, inp: EngineInput) -> None:
    p: ValidateParams = rule.params
    source = inp.settings.get("schedule_number_source", "schedule_no")
    for it in items:
        v = it.values
        hits: list[str] = []
        if "missing_gtc" in p.checks and not v.get("gtc"):
            hits.append("missing_gtc")
        if "missing_rule" in p.checks and not it.has_rule:
            hits.append("missing_rule")
        if "missing_dimensions" in p.checks and not (
            isinstance(v.get("height"), Decimal) and isinstance(v.get("width"), Decimal)
        ):
            hits.append("missing_dimensions")
        if "schedule_no_mismatch" in p.checks:
            used = v.get(source)
            others = [v.get(f) for f in ("schedule_no", "schedule_no_alt1", "schedule_no_alt2") if f != source]
            if any((used or o) and o != used for o in others):
                hits.append("schedule_no_mismatch")
        for h in hits:
            if h not in it.flags:
                it.flags.append(h)
            if h in p.decision_checks and h not in it.needs_decision:
                it.needs_decision.append(h)
        it.log(rule, "validate.flags" if hits else "validate.ok", {}, {"flags": hits})


HANDLERS = {
    "normalise": run_normalise,
    "inherit_from_reference": run_inherit,
    "lookup_family": run_lookup_family,
    "extract_dimensions": run_extract_dimensions,
    "primary_dimension": run_primary_dimension,
    "validate": run_validate,
}


def _handler(rule: RuleRef):
    if rule.type == "sequence":
        return run_sequence_order if rule.params.is_ordering else run_sequence_values
    return HANDLERS[rule.type]


def run_pipeline(orders: list[dict[str, Any]], inp: EngineInput) -> PlanResult:
    items = [WorkItem(index=i, values=dict(o)) for i, o in enumerate(orders)]
    executable = [r for r in inp.rules if r.type in EXECUTABLE_TYPES]
    step_ids = [s for s, _ in STEPS]
    executable.sort(key=lambda r: (step_ids.index(r.step) if r.step in step_ids else 99, r.order_within_step, r.key))
    for rule in executable:
        _handler(rule)(items, rule, inp)

    # Decisions raised in step 5 take the order out of the sequence; renumber so positions stay gapless.
    placed = sorted(
        (it for it in items if it.position is not None and not it.needs_decision), key=lambda it: it.position
    )
    for it in items:
        if it.needs_decision:
            it.position = it.block = None
    for pos, it in enumerate(placed, start=1):
        it.position = pos

    summary = {
        "orders": len(items),
        "in_plan": len(placed),
        "excluded": sum(it.excluded for it in items),
        "needs_decision": sum(bool(it.needs_decision) for it in items),
        "blocks": len({it.block for it in placed}),
        "without_rule": sum(not it.has_rule for it in items),
        "without_gtc": sum("missing_gtc" in it.flags for it in items),
        "without_dimensions": sum("missing_dimensions" in it.flags for it in items),
        "schedule_no_mismatch": sum("schedule_no_mismatch" in it.flags for it in items),
    }
    return PlanResult(items=items, summary=summary, rule_versions={r.key: r.version for r in inp.rules})


def item_to_dict(it: WorkItem, gtc_codes: dict[str, str] | None = None) -> dict[str, Any]:
    """Plain JSON for storage and the API."""
    values = {k: _num(v) if not hasattr(v, "isoformat") else v.isoformat() for k, v in it.values.items()}
    for k in ("family", "height", "width", "primary_sort_value", "secondary_sort_value"):
        if values.get(k) == "":
            values[k] = None
    if gtc_codes is not None:
        values["gtc_description"] = gtc_codes.get(values.get("gtc") or "", None)
    return {
        "position": it.position,
        "block": it.block,
        "excluded": it.excluded,
        "has_rule": it.has_rule,
        "flags": it.flags,
        "needs_decision": it.needs_decision,
        "values": values,
        "trace": it.trace,
    }
