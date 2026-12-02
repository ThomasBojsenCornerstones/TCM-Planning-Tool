from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from app.db.models import ItemGroup, Rule, RuleVersion, Setting
from app.rules.schemas import validate_params
from app.rules.scope import resolve_item_groups, resolve_rules, resolve_settings
from tests.conftest import FACTORY, WORK_CENTRE


def _rule(session, key):
    return session.scalar(select(Rule).where(Rule.key == key))


def _add_version(session, key, scope, version, params, status="approved"):
    rule = _rule(session, key)
    validate_params(rule.type, params)
    v = RuleVersion(
        rule_id=rule.id,
        scope_id=scope,
        version=version,
        params=params,
        status=status,
        created_by="test",
        approved_by="test" if status == "approved" else None,
        approved_at=datetime.now(UTC) if status == "approved" else None,
    )
    session.add(v)
    session.commit()
    return v


def test_global_rule_applies_everywhere(session):
    for scope in ("global", FACTORY, WORK_CENTRE):
        r = resolve_rules(session, scope)["R08"]
        assert r.version.scope_id == "global" and r.version.version == 1


def test_factory_override_wins_over_global(session):
    params = dict(resolve_rules(session, FACTORY)["R08"].params)
    params["keys"] = params["keys"][:3]
    _add_version(session, "R08", FACTORY, 2, params)
    assert resolve_rules(session, FACTORY)["R08"].version.scope_id == FACTORY
    assert resolve_rules(session, WORK_CENTRE)["R08"].version.scope_id == FACTORY
    assert resolve_rules(session, "global")["R08"].version.scope_id == "global"


def test_work_centre_override_wins_over_factory(session):
    base = dict(resolve_rules(session, FACTORY)["R08"].params)
    _add_version(session, "R08", FACTORY, 2, {**base, "keys": base["keys"][:4]})
    _add_version(session, "R08", WORK_CENTRE, 3, {**base, "keys": base["keys"][:2]})
    assert len(resolve_rules(session, WORK_CENTRE)["R08"].params["keys"]) == 2
    assert len(resolve_rules(session, FACTORY)["R08"].params["keys"]) == 4


def test_draft_override_does_not_affect_runs(session):
    base = dict(resolve_rules(session, FACTORY)["R08"].params)
    _add_version(session, "R08", FACTORY, 2, {**base, "keys": base["keys"][:1]}, status="draft")
    assert resolve_rules(session, FACTORY)["R08"].version.version == 1


def test_settings_most_specific_wins(session):
    assert resolve_settings(session, FACTORY)["missing_rule_behaviour"].scope_id == "global"
    session.add(
        Setting(
            key="missing_rule_behaviour",
            scope_id=WORK_CENTRE,
            value="needs_decision",
            options=["legacy_height_and_flag", "needs_decision"],
            question_da="",
            extra={},
        )
    )
    session.commit()
    assert resolve_settings(session, WORK_CENTRE)["missing_rule_behaviour"].value == "needs_decision"
    assert resolve_settings(session, FACTORY)["missing_rule_behaviour"].value == "legacy_height_and_flag"


def test_reference_rows_merge_by_key(session):
    group = next(iter(resolve_item_groups(session, FACTORY)))
    session.add(ItemGroup(scope_id=WORK_CENTRE, item_group=group, family="X", finish_first="height"))
    session.commit()
    wc = resolve_item_groups(session, WORK_CENTRE)
    assert wc[group].family == "X"
    assert len(wc) == 16


@pytest.mark.parametrize(
    "rule_type,params",
    [
        (
            "extract_dimensions",
            {"dimension": "depth", "name_pattern": "x", "group_index": 1, "dimension_source_setting": "s"},
        ),
        ("primary_dimension", {"reference_table": "item_groups"}),
        ("sequence", {"keys": [{"field": "colour", "direction": "asc"}]}),
        ("lookup_family", {"reference_table": "item_groups", "family_source_setting": "s", "extra": 1}),
    ],
)
def test_invalid_params_are_rejected(rule_type, params):
    with pytest.raises(ValueError):
        validate_params(rule_type, params)
