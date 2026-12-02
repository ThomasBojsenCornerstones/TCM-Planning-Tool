from datetime import date, datetime, time
from decimal import Decimal

import pytest

from app.domain.values import ValueProblem, date_to_m3, hhmm_to_m3, to_date, to_decimal, to_hhmm, to_text


@pytest.mark.parametrize(
    "raw,expected",
    [
        (151026, date(2026, 10, 15)),
        (71026, date(2026, 10, 7)),
        ("071026", date(2026, 10, 7)),
        (20261015, date(2026, 10, 15)),
        ("20261015", date(2026, 10, 15)),
        (datetime(2026, 10, 15), date(2026, 10, 15)),
        ("2026-10-15", date(2026, 10, 15)),
        (None, None),
        (0, None),
    ],
)
def test_start_dates(raw, expected):
    assert to_date(raw)[0] == expected


def test_bad_date_is_reported():
    with pytest.raises(ValueProblem):
        to_date(321399)


@pytest.mark.parametrize(
    "raw,pad,expected",
    [
        (90, 2, "90"),
        ("90", 2, "90"),
        (1, 2, "01"),
        ("01", 2, "01"),
        (90.0, 2, "90"),
        ("0042", None, "0042"),
        (300000000000597, None, "300000000000597"),
    ],
)
def test_text_keeps_leading_zeros(raw, pad, expected):
    assert to_text(raw, pad) == expected


@pytest.mark.parametrize(
    "raw,expected", [(700, "07:00"), (2359, "23:59"), ("7:05", "07:05"), (0, "00:00"), (time(6, 30), "06:30")]
)
def test_times(raw, expected):
    assert to_hhmm(raw) == expected


def test_m3_formats():
    assert hhmm_to_m3("07:00") == 700
    assert date_to_m3(date(2026, 10, 1)) == 20261001


def test_decimals():
    assert to_decimal("120,5") == Decimal("120.5")
    assert to_decimal("1.234,5") == Decimal("1234.5")
