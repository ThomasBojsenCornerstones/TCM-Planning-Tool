"""Value conversion shared by adapters. Status, routing and product numbers are text; leading zeros kept."""

from __future__ import annotations

import re
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation


class ValueProblem(ValueError):
    pass


def is_blank(value) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def to_text(value, pad_to: int | None = None) -> str | None:
    if is_blank(value):
        return None
    integral = (
        isinstance(value, bool)
        or (isinstance(value, float) and value.is_integer())
        or (isinstance(value, Decimal) and value == value.to_integral_value())
    )
    if integral:
        text = str(int(value))
    elif isinstance(value, datetime | date):
        text = value.strftime("%Y%m%d")
    else:
        text = str(value).strip()
    if pad_to and text.isdigit() and len(text) < pad_to:
        text = text.zfill(pad_to)
    return text


def to_decimal(value) -> Decimal | None:
    if is_blank(value):
        return None
    if isinstance(value, int | float | Decimal) and not isinstance(value, bool):
        return Decimal(str(value))
    text = str(value).strip().replace(" ", "").replace(" ", "")
    if "," in text and "." in text:
        text = text.replace(".", "").replace(",", ".")  # 1.234,5
    elif "," in text:
        text = text.replace(",", ".")
    try:
        return Decimal(text)
    except InvalidOperation as exc:
        raise ValueProblem(f"'{value}' er ikke et tal") from exc


_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})")


def to_date(value, accepted: tuple[str, ...] = ("excel_date", "yyyymmdd", "ddmmyy")) -> tuple[date | None, str | None]:
    """Returns (date, format used). Accepts a date cell, YYYYMMDD, or DDMMYY with or without leading zero."""
    if is_blank(value):
        return None, None
    if isinstance(value, datetime):
        if "excel_date" not in accepted:
            raise ValueProblem("datoceller er ikke tilladt")
        return value.date(), "excel_date"
    if isinstance(value, date):
        return value, "excel_date"
    text = to_text(value) or ""
    m = _ISO.match(text)
    if m and "excel_date" in accepted:
        return date(int(m[1]), int(m[2]), int(m[3])), "excel_date"
    if not text.isdigit():
        raise ValueProblem(f"'{value}' kan ikke læses som dato")
    if int(text) == 0:
        return None, None
    try:
        if len(text) == 8 and "yyyymmdd" in accepted:
            return date(int(text[:4]), int(text[4:6]), int(text[6:])), "yyyymmdd"
        if len(text) in (5, 6) and "ddmmyy" in accepted:
            text = text.zfill(6)
            return date(2000 + int(text[4:]), int(text[2:4]), int(text[:2])), "ddmmyy"
    except ValueError as exc:
        raise ValueProblem(f"'{value}' er ikke en gyldig dato") from exc
    raise ValueProblem(f"'{value}' kan ikke læses som dato")


def to_hhmm(value) -> str | None:
    """M3 time HMM (700 = 07:00) or a time cell -> 'HH:MM'."""
    if is_blank(value):
        return None
    if isinstance(value, datetime):
        value = value.time()
    if isinstance(value, time):
        return f"{value.hour:02d}:{value.minute:02d}"
    text = to_text(value) or ""
    if ":" in text:
        h, _, m = text.partition(":")
    elif text.isdigit() and len(text) <= 4:
        text = text.zfill(4)
        h, m = text[:2], text[2:]
    else:
        raise ValueProblem(f"'{value}' kan ikke læses som klokkeslæt")
    hours, minutes = int(h), int(m[:2])
    if not (0 <= hours < 24 and 0 <= minutes < 60):
        raise ValueProblem(f"'{value}' er ikke et gyldigt klokkeslæt")
    return f"{hours:02d}:{minutes:02d}"


def hhmm_to_m3(value: str | None) -> int | None:
    """'07:00' -> 700 (HMM, no leading zero)."""
    if not value:
        return None
    h, _, m = value.partition(":")
    return int(h) * 100 + int(m)


def date_to_m3(value: date | None) -> int | None:
    """date -> YYYYMMDD."""
    return int(value.strftime("%Y%m%d")) if value else None
