import io
from datetime import date

from openpyxl import load_workbook

from app.adapters.m3_api import M3ApiMockSink
from app.adapters.pms170mi_file import Pms170miFileSink
from app.ports.plan_sink import PlanLine
from app.services import export_context
from tests.conftest import FACTORY, needs_private, private

LINE = PlanLine(
    order={"order_no": "1000020481", "responsible": "ABC", "acquisition_code": "X", "quantity": 4},
    schedule_no="202641005",
    start_date=date(2026, 10, 1),
    start_time="07:00",
)


def _sheet(session, ctx=None):
    result = Pms170miFileSink().write([LINE], ctx or export_context(session, FACTORY))
    return load_workbook(io.BytesIO(result.content)).active


def test_layout_34_columns_names_and_descriptions(session):
    ws = _sheet(session)
    assert ws.max_column == 34
    names = [c.value for c in ws[1]]
    assert names[:7] == ["CONO", "PLPN", "RESP", "PUIT", "SCHN", "STDT", "MSTI"] and names[-1] == "IGWA"
    assert all(c.value for c in ws[2])


def test_values_and_formats(session):
    ctx = export_context(session, FACTORY)
    row = {
        ws_name: cell.value
        for ws_name, cell in zip([c.value for c in _sheet(session, ctx)[1]], _sheet(session, ctx)[3], strict=True)
    }
    m3 = ctx.factory_config["m3"]
    assert row["CONO"] == str(m3["company"])
    assert row["PSTS"] == str(m3["planned_order_status_on_upload"])
    assert row["PLPN"] == "1000020481" and row["SCHN"] == "202641005"
    assert row["STDT"] == 20261001 and row["MSTI"] == 700
    assert all(row[f] == "1" for f in m3["warning_flags"])
    assert row["ORQA"] is None and row["AOID"] is None and row["FIDT"] is None


def test_constants_come_from_factory_config(session):
    ctx = export_context(session, FACTORY)
    ctx.factory_config = {"m3": {**ctx.factory_config["m3"], "company": "777", "warning_flags": ["DSP1"]}}
    ws = _sheet(session, ctx)
    row = dict(zip([c.value for c in ws[1]], [c.value for c in ws[3]], strict=True))
    assert row["CONO"] == "777" and row["DSP1"] == "1" and row["DSP3"] is None


def test_quantity_setting(session):
    ctx = export_context(session, FACTORY)
    ctx.settings["export_quantity"] = "from_order"
    ws = _sheet(session, ctx)
    row = dict(zip([c.value for c in ws[1]], [c.value for c in ws[3]], strict=True))
    assert row["ORQA"] == "4"


def test_m3_api_mock_sink(session):
    sink = M3ApiMockSink()
    result = sink.write([LINE, LINE], export_context(session, FACTORY))
    assert result.rows_written == 2 and sink.transactions[0]["PLPN"] == "1000020481"


@needs_private("pms170mi_template.xlsx")
def test_matches_client_template(session):
    template = load_workbook(private("pms170mi_template.xlsx"), read_only=True).worksheets[0]
    head = [list(r) for r in template.iter_rows(min_row=1, max_row=2, values_only=True)]
    ws = _sheet(session)
    assert [c.value for c in ws[1]] == head[0][:34]
    assert [c.value for c in ws[2]] == head[1][:34]
