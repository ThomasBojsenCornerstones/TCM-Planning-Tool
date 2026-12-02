"""Builds synthetic CMS100 files for tests. Never uses client data."""

from __future__ import annotations

import csv
import io

from openpyxl import Workbook

from app.config import SEED_DIR


def mapping() -> list[dict[str, str]]:
    with (SEED_DIR / "cms100_import_mapping.csv").open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def headers() -> list[str]:
    return [m["export_header"] for m in mapping()]


def row_from(values: dict) -> list:
    return [values.get(m["canonical_field"]) for m in mapping()]


def xlsx_bytes(rows: list[dict], header_row: int = 1, offset: int = 0, title: str = "Report") -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = title
    for _ in range(header_row - 1):
        ws.append(["Ad hoc report"])
    ws.append([None] * offset + headers())
    for r in rows:
        ws.append([None] * offset + row_from(r))
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def csv_bytes(rows: list[dict], delimiter: str = ";") -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=delimiter)
    w.writerow(headers())
    for r in rows:
        w.writerow(["" if v is None else v for v in row_from(r)])
    return buf.getvalue().encode("utf-8")


def golden_orders(golden_rows: list[dict]) -> list[dict]:
    """Canonical-looking order dicts from the golden file's input columns."""
    return [
        {
            "source_row": int(g["sheet_row"]),
            "order_no": g["mo_no"],
            "gtc": g["gtc"] or None,
            "item_group": g["item_group"] or None,
            "product_no": g["product"],
            "item_name": g["name"],
        }
        for g in golden_rows
    ]
