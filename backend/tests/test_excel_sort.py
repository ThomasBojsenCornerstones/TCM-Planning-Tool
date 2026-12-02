from decimal import Decimal

from app.engine.excel_sort import compare_excel, sort_rows, text_key


def _sort(values, direction, legacy=True):
    return [r[0] for r in sort_rows([(v,) for v in values], [("v", direction)], lambda r, f: r[0], legacy)]


def test_ascending_numbers_then_text_then_blanks():
    assert _sort([None, "B", 3, "", "a", Decimal(1)], "asc") == [Decimal(1), 3, "", "a", "B", None]


def test_descending_text_then_numbers_blanks_last():
    assert _sort([None, 5, "", "x", 10], "desc") == ["x", "", 10, 5, None]


def test_improved_mode_treats_empty_text_as_missing():
    assert _sort([None, 5, "", 10], "desc", legacy=False) == [10, 5, None, ""]


def test_case_insensitive_and_hyphen_ignored():
    assert compare_excel("abc", "ABC", False) == 0
    assert text_key("F-SKAB") > text_key("FIXMAAL")  # hyphen ignored: compares FSKAB with FIXMAAL
    assert _sort(["F-SKAB", "F-BLUM", "FA"], "asc") == ["FA", "F-BLUM", "F-SKAB"]


def test_danish_letters_after_z():
    assert _sort(["HKORRÅ", "HKORZ", "HKOR81"], "asc") == ["HKOR81", "HKORRÅ", "HKORZ"]
    assert text_key("Å") > text_key("Z") and text_key("Æ") < text_key("Ø") < text_key("Å")


def test_sort_is_stable():
    rows = [("a", 1), ("a", 2), ("a", 3)]
    assert sort_rows(rows, [("k", "asc")], lambda r, f: r[0]) == rows
