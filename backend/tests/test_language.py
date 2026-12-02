"""Every rule parameter has a sentence template, and changing the parameter changes the sentence."""

import copy

import pytest

from app.language.templates import sentence
from app.rules.scope import resolve_rules, resolve_settings
from tests.conftest import FACTORY

CHANGES = [
    ("R01", lambda p: p.update(accepted_date_formats=["yyyymmdd"])),
    ("R09", lambda p: p.update(trigger_item_group="OTHER")),
    ("R09", lambda p: p.update(copy_fields=["gtc"])),
    ("R03", lambda p: p.update(group_index=2)),
    ("R04", lambda p: p.update(dimension="height")),
    ("R06", lambda p: p.update(legacy_flag_text="INGEN REGEL")),
    ("R06", lambda p: p.update(legacy_default_dimension="width")),
    ("R08", lambda p: p["keys"][2].update(direction="asc")),
    ("R08", lambda p: p["keys"].pop()),
    ("R08", lambda p: p.update(block_break_fields=["gtc"])),
    ("R13", lambda p: p.update(work_centre="X1")),
    ("R14", lambda p: p.update(checks=["missing_gtc"])),
]


@pytest.mark.parametrize("key,change", CHANGES)
def test_changing_a_parameter_changes_the_sentence(session, key, change):
    rule = resolve_rules(session, FACTORY)[key]
    settings = resolve_settings(session, FACTORY)
    before = sentence(rule.rule.type, rule.params, settings)
    params = copy.deepcopy(rule.params)
    change(params)
    assert sentence(rule.rule.type, params, settings) != before


def test_settings_change_the_sentence(session):
    rule = resolve_rules(session, FACTORY)["R06"]
    legacy = sentence("primary_dimension", rule.params, {"missing_rule_behaviour": "legacy_height_and_flag"})
    decide = sentence("primary_dimension", rule.params, {"missing_rule_behaviour": "needs_decision"})
    assert "MANGLER REGEL" in legacy and "Kræver beslutning" in decide


def test_every_seeded_rule_has_a_real_sentence(session):
    settings = resolve_settings(session, FACTORY)
    for r in resolve_rules(session, FACTORY).values():
        text = sentence(r.rule.type, r.params, settings)
        assert text and "ingen sætning" not in text, r.rule.key


def test_example_comes_from_the_pattern(session):
    r = resolve_rules(session, FACTORY)["R03"]
    assert "giver 2144" in sentence(r.rule.type, r.params)
    assert "giver 580" in sentence(r.rule.type, {**r.params, "group_index": 2})
