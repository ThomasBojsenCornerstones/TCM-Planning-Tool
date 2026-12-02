import csv
from decimal import Decimal

import pytest

from app.adapters.cms100_file import Cms100FileSource
from app.engine.pipeline import STEPS, run_pipeline
from app.language.templates import DIMENSION_LABEL_DA
from app.services import engine_input, read_orders
from tests.conftest import FACTORY, needs_private, private
from tests.helpers import golden_orders


@pytest.fixture
def golden_plan(session, golden_rows):
    return run_pipeline(golden_orders(golden_rows), engine_input(session, FACTORY))


def _dec(text: str):
    return Decimal(text) if text != "" else ""


def test_golden_sort_keys_match_exactly(golden_plan, golden_rows):
    assert len(golden_plan.items) == 102
    for item, g in zip(golden_plan.items, golden_rows, strict=True):
        v = item.values
        label = v.get("flag") or DIMENSION_LABEL_DA[v["primary_dimension"]]
        got = (v["family"], v["height"], v["width"], v["primary_sort_value"], v["secondary_sort_value"], label)
        want = (
            g["family"],
            _dec(g["height_mm"]),
            _dec(g["width_mm"]),
            _dec(g["primary_sort_value"]),
            _dec(g["secondary_sort_value"]),
            g["primary_dimension_or_flag"],
        )
        assert got == want, f"sheet row {g['sheet_row']}"


def test_every_order_has_a_trace_entry_per_step(golden_plan):
    steps = {s for s, _ in STEPS}
    for item in golden_plan.items:
        assert steps <= {t["step"] for t in item.trace}
        assert all({"rule", "version", "code", "inputs", "outcome"} <= set(t) for t in item.trace)


def test_sequence_follows_the_five_keys(golden_plan):
    placed = sorted((i for i in golden_plan.items if i.position), key=lambda i: i.position)
    assert len(placed) == 102
    gtcs = [i.values["gtc"] for i in placed]
    # GTC A-Z: a material group is never split in two runs
    assert len(gtcs) == len(set(gtcs)) + sum(1 for a, b in zip(gtcs, gtcs[1:], strict=False) if a == b)
    for a, b in zip(placed, placed[1:], strict=False):
        if a.values["gtc"] == b.values["gtc"] and a.values["family"] == b.values["family"]:
            assert a.values["primary_sort_value"] >= b.values["primary_sort_value"]
    # Missing family is "" (text), which sorts first within the GTC, as in Excel
    first_in_fskab = next(i for i in placed if i.values["gtc"] == "F-SKAB")
    assert first_in_fskab.values["family"] == ""


def test_blocks_break_on_gtc_family_and_primary(golden_plan):
    placed = sorted((i for i in golden_plan.items if i.position), key=lambda i: i.position)
    for a, b in zip(placed, placed[1:], strict=False):
        same = all(a.values[f] == b.values[f] for f in ("gtc", "family", "primary_sort_value"))
        assert (a.block == b.block) == same


def test_needs_decision_setting_takes_orders_without_rule_out_of_the_sequence(session, golden_rows):
    inp = engine_input(session, FACTORY)
    inp.settings["missing_rule_behaviour"] = "needs_decision"
    plan = run_pipeline(golden_orders(golden_rows), inp)
    undecided = [i for i in plan.items if i.needs_decision]
    assert undecided and all(i.position is None for i in undecided)
    assert all(not i.has_rule for i in undecided)
    assert plan.summary["in_plan"] == 102 - len(undecided)
    assert "flag" not in undecided[0].values


def test_split_part_inherits_from_parent(session):
    inp = engine_input(session, FACTORY)
    orders = [
        {"order_no": "A", "gtc": "G1", "item_group": "FRONTU", "item_name": "FRONTU 700 x 596 x 16"},
        {"order_no": "B", "gtc": None, "item_group": "SPLIT", "ref_order_no": "A", "item_name": "SPLIT 1 x 2 x 3"},
    ]
    plan = run_pipeline(orders, inp)
    child = plan.items[1]
    assert child.values["gtc"] == "G1" and child.values["item_group"] == "FRONTU"
    assert any(t["code"] == "inherit.copied" for t in child.trace)


@needs_private("expected_sequence.csv")
def test_sequence_equals_excel(golden_plan, golden_rows):
    with private("expected_sequence.csv").open(encoding="utf-8-sig") as fh:
        expected = [r["mo_no"] for r in sorted(csv.DictReader(fh), key=lambda r: int(r["position"]))]
    got = [i.values["order_no"] for i in sorted(golden_plan.items, key=lambda i: i.position)]
    assert got == expected


@needs_private("cms100_export_2026-12-02.xlsx")
def test_dec_2_export_counts(session):
    res = read_orders(session, FACTORY, Cms100FileSource(), private("cms100_export_2026-12-02.xlsx"))
    plan = run_pipeline([o.model_dump() for o in res.orders], engine_input(session, FACTORY))
    assert plan.summary["without_rule"] == 6520
    assert plan.summary["without_gtc"] == 8714
    assert plan.summary["without_dimensions"] == 1053
