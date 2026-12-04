"""The demo exports in fixtures/demo (built from seed/golden by scripts/make_demo_import.py) import and plan."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.conftest import FACTORY

DEMO = Path(__file__).resolve().parents[2] / "fixtures" / "demo"


def _import(client, name: str) -> dict:
    data = (DEMO / name).read_bytes()
    res = client.post("/api/imports", params={"scope": FACTORY}, files={"file": (name, data, "x")})
    assert res.status_code == 200, res.text
    return res.json()


@pytest.mark.skipif(not (DEMO / "cms100_demo.xlsx").exists(), reason="demo files not built")
def test_clean_demo_file_imports_and_plans(client):
    imp = _import(client, "cms100_demo.xlsx")
    assert imp["orders"] == 102
    assert not imp["report"]["rejected"] and not imp["report"]["warnings"]
    summary = client.post("/api/plans", json={"import_id": imp["id"]}).json()["summary"]
    assert summary["in_plan"] == 102 and summary["without_gtc"] == 0 and summary["without_dimensions"] == 0


@pytest.mark.skipif(not (DEMO / "cms100_demo_med_fejl.xlsx").exists(), reason="demo files not built")
def test_faulty_demo_file_is_reported(client):
    imp = _import(client, "cms100_demo_med_fejl.xlsx")
    report = imp["report"]
    assert {r["code"] for r in report["rejected"]} == {"missing_order_no", "duplicate_order_no"}
    assert any(w["code"].startswith("schedule_no_mismatch") for w in report["warnings"])
    summary = client.post("/api/plans", json={"import_id": imp["id"]}).json()["summary"]
    assert summary["without_gtc"] >= 1 and summary["without_dimensions"] >= 1 and summary["without_rule"] >= 19
