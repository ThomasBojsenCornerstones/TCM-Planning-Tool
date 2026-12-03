import io

from openpyxl import load_workbook

from tests.conftest import FACTORY
from tests.helpers import golden_orders, xlsx_bytes


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_rules_and_settings(client):
    rules = client.get("/api/rules", params={"scope": FACTORY}).json()
    assert len(rules) == 14 and all(r["sentence_da"] for r in rules)
    settings = client.get("/api/settings", params={"scope": FACTORY}).json()
    assert any(s["key"] == "missing_rule_behaviour" for s in settings)
    assert client.get("/api/rules", params={"scope": "nope"}).status_code == 404


def test_import_plan_schedule_export(client, golden_rows):
    orders = golden_orders(golden_rows)
    data = xlsx_bytes([{k: v for k, v in o.items() if k != "source_row"} for o in orders], header_row=2)
    res = client.post(
        "/api/imports", params={"scope": FACTORY}, files={"file": ("master.xlsx", data, "application/octet-stream")}
    )
    assert res.status_code == 200, res.text
    assert res.json()["orders"] == 102
    plan = client.post("/api/plans", json={"import_id": res.json()["id"]}).json()
    assert plan["summary"]["in_plan"] == 102
    first = plan["items"][0]
    assert first["position"] == 1 and "trace" not in first
    trace = client.get(f"/api/plans/{plan['id']}/orders/{first['values']['order_no']}/trace").json()
    assert {t["step"] for t in trace["trace"]} >= {"1", "2", "3", "4", "5"}
    blocks = sorted({i["block"] for i in plan["items"]})
    put = client.put(
        f"/api/plans/{plan['id']}/schedule",
        json={"blocks": blocks, "start_date": "2026-10-01", "start_time": "700", "schedule_no": "202641005"},
    )
    assert put.status_code == 200
    export = client.get(f"/api/plans/{plan['id']}/export")
    ws = load_workbook(io.BytesIO(export.content)).active
    assert ws.max_row == 104
    row3 = dict(zip([c.value for c in ws[1]], [c.value for c in ws[3]], strict=True))
    assert row3["STDT"] == 20261001 and row3["MSTI"] == 700 and row3["SCHN"] == "202641005"
    status = client.get("/api/status", params={"scope": FACTORY}).json()
    assert status["last_run"]["id"] == plan["id"]


def test_rejected_file_gives_danish_message(client):
    res = client.post("/api/imports", params={"scope": FACTORY}, files={"file": ("x.csv", b"a;b\n1;2\n", "text/csv")})
    assert res.status_code == 422
    assert "Kolonneoverskrifterne" in res.json()["detail"]["message_da"]


def test_history_lists(client, golden_rows):
    orders = golden_orders(golden_rows)
    data = xlsx_bytes([{k: v for k, v in o.items() if k != "source_row"} for o in orders])
    imp = client.post("/api/imports", params={"scope": FACTORY}, files={"file": ("a.xlsx", data, "x")}).json()
    plan = client.post("/api/plans", json={"import_id": imp["id"]}).json()
    imports = client.get("/api/imports", params={"scope": FACTORY}).json()
    assert imports[0]["id"] == imp["id"] and imports[0]["filename"] == "a.xlsx"
    plans = client.get("/api/plans", params={"scope": FACTORY}).json()
    assert plans[0]["id"] == plan["id"] and plans[0]["filename"] == "a.xlsx" and plans[0]["scheduled_blocks"] == 0
    scopes = client.get("/api/scopes").json()
    assert any(s["config"].get("m3") for s in scopes)


def test_export_preview(client, golden_rows):
    orders = golden_orders(golden_rows)
    data = xlsx_bytes([{k: v for k, v in o.items() if k != "source_row"} for o in orders])
    imp = client.post("/api/imports", params={"scope": FACTORY}, files={"file": ("a.xlsx", data, "x")}).json()
    plan = client.post("/api/plans", json={"import_id": imp["id"]}).json()
    prev = client.get(f"/api/plans/{plan['id']}/export/preview", params={"limit": 3}).json()
    assert len(prev["fields"]) == 34 and len(prev["rows"]) == 3 and prev["total_rows"] == 102
    assert prev["rows"][0]["PLPN"] == plan["items"][0]["values"]["order_no"]
