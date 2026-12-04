"""Builds demo CMS100 exports from the golden orders in seed/golden. No client files are read.

    backend/.venv/bin/python scripts/make_demo_import.py

Writes fixtures/demo/cms100_demo.xlsx (clean) and fixtures/demo/cms100_demo_med_fejl.xlsx (with problems the
import report must catch).
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

import yaml
from openpyxl import Workbook
from openpyxl.styles import Font

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "seed"
OUT = ROOT / "fixtures" / "demo"


def load() -> tuple[list[dict], list[dict], dict]:
    with (SEED / "cms100_import_mapping.csv").open(encoding="utf-8") as fh:
        mapping = list(csv.DictReader(fh))
    with (SEED / "golden" / "master_sort_keys.csv").open(encoding="utf-8") as fh:
        golden = list(csv.DictReader(fh))
    factories = yaml.safe_load((SEED / "factories.yaml").read_text(encoding="utf-8"))
    factory = next(s for s in factories["scopes"] if s.get("m3"))
    return mapping, golden, factory["m3"]


def orders(golden: list[dict], m3: dict) -> list[dict]:
    rnd = random.Random(130)
    first = date(2026, 12, 7)
    out: list[dict] = []
    for i, g in enumerate(golden):
        h, w = float(g["height_mm"] or 0), float(g["width_mm"] or 0)
        day = first + timedelta(days=i // 25)
        row = {
            "facility": m3["facility"],
            "gtc": g["gtc"] or None,
            "order_no": g["mo_no"],
            "responsible": "PLAN1",
            "start_date": int(day.strftime("%Y%m%d")),
            "start_time": 700,
            "quantity": rnd.choice([1, 2, 4, 6, 8, 10, 12, 20]),
            "unit": "STK",
            "status": "20",
            "priority": "5",
            "alternate_routing": "1",
            "warehouse": m3["warehouse"],
            "product_no": g["product"],
            "item_name": g["name"],
            "item_group": g["item_group"] or None,
            "item_height_m": round(h / 1000, 3) if h else None,
            "item_length_m": round(w / 1000, 3) if w else None,
            "net_weight": round(h * w * 16 * 0.00000065, 2) if h and w else None,
        }
        if g["item_group"] == "SPLIT" and out:
            row["ref_order_no"] = out[-1]["order_no"]
            row["ref_order_line"] = "1"
        out.append(row)
    return out


def write(path: Path, mapping: list[dict], rows: list[dict]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "CMS100"
    ws.append([m["export_header"] for m in mapping])
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for r in rows:
        ws.append([r.get(m["canonical_field"]) for m in mapping])
    for col in ("D", "P", "Q", "W"):
        for cell in ws[col][1:]:
            cell.number_format = "@"
    ws.freeze_panes = "A2"
    wb.save(path)


def main() -> None:
    mapping, golden, m3 = load()
    OUT.mkdir(parents=True, exist_ok=True)
    clean = orders(golden, m3)
    write(OUT / "cms100_demo.xlsx", mapping, clean)

    faulty = [dict(r) for r in clean]
    faulty[3]["order_no"] = None  # no order number -> rejected
    faulty.append(dict(faulty[10]))  # duplicate order -> rejected
    faulty[5]["start_date"] = "081226"  # DDMMYY -> read as 8 Dec 2026
    faulty[6]["start_date"] = "81226"  # DDMMYY without leading zero
    faulty[7]["schedule_no"], faulty[7]["schedule_no_alt1"] = "202650001", "202650002"  # columns disagree
    faulty[8]["gtc"] = None  # no technology group
    faulty[9]["item_name"] = "BAGPLADE UDEN MÅL"  # no dimensions in the name
    faulty[12]["item_group"] = "NYGRUPPE"  # item group without a rule
    write(OUT / "cms100_demo_med_fejl.xlsx", mapping, faulty)
    print(f"Wrote {len(clean)} + {len(faulty)} rows to {OUT}")


if __name__ == "__main__":
    main()
