"""Sorting with Excel's semantics (legacy mode) and a plain improved variant.

Excel's sort dialog, as used in the workbook:
- ascending: numbers < text < blank cells; descending: text > numbers, blank cells always last;
- a formula returning "" is text (the empty string), not a blank cell;
- text compares case-insensitively; hyphen and apostrophe are ignored unless they are the only difference;
- the sort is stable: equal rows keep their order in the sheet.
Danish collation puts Æ, Ø, Å after Z.
"""

from __future__ import annotations

import unicodedata
from decimal import Decimal
from functools import cmp_to_key
from typing import Any

BLANK = None


_DANISH_TAIL = {"æ": 26, "ø": 27, "å": 28}
_IGNORED = {"-", "'", "’"}


def _char_weight(ch: str) -> tuple[int, int]:
    if ch in _DANISH_TAIL:
        return (2, _DANISH_TAIL[ch])
    if "a" <= ch <= "z":
        return (2, ord(ch) - ord("a"))
    if ch.isdigit():
        return (1, int(ch))
    base = unicodedata.normalize("NFD", ch)[0]
    if "a" <= base <= "z":
        return (2, ord(base) - ord("a"))
    return (0, ord(ch))


def text_key(value: str) -> tuple:
    folded = value.casefold()
    primary = tuple(_char_weight(c) for c in folded if c not in _IGNORED)
    secondary = tuple(_char_weight(c) for c in folded)
    return (primary, secondary)


def kind(value: Any) -> str:
    if value is BLANK:
        return "blank"
    if isinstance(value, str):
        return "text"
    if isinstance(value, int | float | Decimal) and not isinstance(value, bool):
        return "number"
    return "text"


def _cmp_plain(a, b) -> int:
    return (a > b) - (a < b)


def compare_excel(a: Any, b: Any, descending: bool) -> int:
    ka, kb = kind(a), kind(b)
    if ka == "blank" or kb == "blank":
        return 0 if ka == kb else (1 if ka == "blank" else -1)  # blanks last in both directions
    if ka != kb:
        # asc: number < text; desc: text first
        number_first = -1 if ka == "number" else 1
        return -number_first if descending else number_first
    result = _cmp_plain(text_key(a), text_key(b)) if ka == "text" else _cmp_plain(Decimal(str(a)), Decimal(str(b)))
    return -result if descending else result


def compare_improved(a: Any, b: Any, descending: bool) -> int:
    """Improved mode: empty text counts as missing; missing always last; otherwise as Excel."""
    a = BLANK if isinstance(a, str) and a == "" else a
    b = BLANK if isinstance(b, str) and b == "" else b
    return compare_excel(a, b, descending)


def sort_rows(rows: list[Any], keys: list[tuple[str, str]], get, legacy: bool = True) -> list[Any]:
    """Stable multi-key sort. keys: [(field, 'asc'|'desc')]; get(row, field) returns the cell value."""
    compare = compare_excel if legacy else compare_improved

    def cmp(r1, r2) -> int:
        for field, direction in keys:
            c = compare(get(r1, field), get(r2, field), direction == "desc")
            if c:
                return c
        return 0

    return sorted(rows, key=cmp_to_key(cmp))  # Python's sort is stable, like Excel's
