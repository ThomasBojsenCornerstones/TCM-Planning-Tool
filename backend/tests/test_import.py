import pytest

from app.adapters.cms100_file import Cms100FileSource
from app.adapters.m3_api import M3ApiMockSource
from app.domain.orders import ImportRejected
from app.services import import_context, read_orders
from tests.conftest import FACTORY, needs_private, private
from tests.helpers import csv_bytes, xlsx_bytes

BASE = {"facility": "x", "item_group": "G", "item_name": "G 100 x 50 x 16", "product_no": "0000123"}


def _orders(n=3, **extra):
    return [{**BASE, "order_no": f"10000{i:05d}", **extra} for i in range(n)]


def _read(session, data, filename):
    return read_orders(session, FACTORY, Cms100FileSource(), data, filename=filename)


def test_xlsx_with_title_rows_and_offset(session):
    rows = _orders(3, status=90, alternate_routing=1, start_date=151026, start_time=700)
    rows[1].update(status="90", alternate_routing="01", start_date=71026)
    res = _read(session, xlsx_bytes(rows, header_row=2, offset=1), "master.xlsx")
    assert res.report.header_row == 2
    assert [o.status for o in res.orders] == ["90", "90", "90"]
    assert [o.alternate_routing for o in res.orders] == ["01", "01", "01"]
    assert res.orders[0].start_date.isoformat() == "2026-10-15"
    assert res.orders[1].start_date.isoformat() == "2026-10-07"
    assert res.orders[0].start_time == "07:00"
    assert res.orders[0].product_no == "0000123"
    codes = {w.code for w in res.report.warnings}
    assert "mixed_types_normalised" in codes


def test_csv_semicolon(session):
    res = _read(session, csv_bytes(_orders(4, quantity="12,5")), "export.csv")
    assert res.report.rows_read == 4 and res.report.rows_accepted == 4
    assert str(res.orders[0].quantity) == "12.5"


def test_rejections_are_counted_with_reasons(session):
    rows = _orders(3)
    rows.append({**BASE, "order_no": rows[0]["order_no"]})
    rows.append({**BASE, "order_no": None})
    res = _read(session, xlsx_bytes(rows), "x.xlsx")
    assert res.report.rows_read == 5 and res.report.rows_accepted == 3
    assert {r.code: r.count for r in res.report.rejected} == {"duplicate_order_no": 1, "missing_order_no": 1}


def test_row_limit_warns(session):
    ctx = import_context(session, FACTORY)
    ctx.settings["import_row_limit"] = 5
    res = Cms100FileSource().read(csv_bytes(_orders(5)), ctx, filename="x.csv")
    assert any(w.code == "row_limit_reached" for w in res.report.warnings)
    assert not res.report.blocked
    ctx.settings["import_row_limit_action"] = "stop"
    res = Cms100FileSource().read(csv_bytes(_orders(5)), ctx, filename="x.csv")
    assert res.report.blocked


def test_schedule_number_columns_disagree(session):
    rows = _orders(3, schedule_no="202641005", schedule_no_alt1="202641005", schedule_no_alt2="202641005")
    rows[2]["schedule_no_alt1"] = "202641006"
    res = _read(session, xlsx_bytes(rows), "x.xlsx")
    warn = {w.code: w.count for w in res.report.warnings}
    assert warn == {"schedule_no_mismatch_schedule_no_alt1": 1}


def test_wrong_layout_is_rejected(session):
    with pytest.raises(ImportRejected):
        _read(session, b"a;b;c\n1;2;3\n", "x.csv")


def test_truncated_xlsx_is_rejected(session):
    data = xlsx_bytes(_orders(3))
    with pytest.raises(ImportRejected):
        _read(session, data[: len(data) // 2], "x.xlsx")


def test_unknown_file_type_is_rejected(session):
    with pytest.raises(ImportRejected):
        _read(session, b"", "x.pdf")


def test_m3_api_mock_source(session):
    res = M3ApiMockSource().read([{"order_no": "1"}, {"order_no": ""}], import_context(session, FACTORY))
    assert res.report.rows_accepted == 1 and res.report.rejected_count == 1


@needs_private("cms100_export_2026-12-02.xlsx")
def test_dec_2_export_hits_row_limit(session):
    path = private("cms100_export_2026-12-02.xlsx")
    res = read_orders(session, FACTORY, Cms100FileSource(), path)
    assert len(res.orders) == 9999
    assert any(w.code == "row_limit_reached" for w in res.report.warnings)


@needs_private("master_workbook.xlsm")
def test_master_workbook_orders(session):
    res = read_orders(session, FACTORY, Cms100FileSource(), private("master_workbook.xlsm"))
    assert len(res.orders) == 102
    by_no = {o.order_no: o for o in res.orders}
    assert all(o.status is None or len(o.status) == 2 for o in by_no.values())
