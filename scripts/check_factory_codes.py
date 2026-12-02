#!/usr/bin/env python3
"""Fails if factory data appears in source code outside seed/ and tests.

The codes are read from seed/ itself, so the check grows with the configuration:
facility, warehouse, company, division and status numbers, work centres, item groups and GTC codes.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SEED = ROOT / "seed"
SCAN = [
    (ROOT / "backend" / "app", {".py"}),
    (ROOT / "backend" / "alembic", {".py"}),
    (ROOT / "frontend" / "src", {".ts", ".tsx", ".json", ".css"}),
]
SKIP_PARTS = {"tests", "__pycache__", "node_modules", "e2e"}


def collect_codes() -> tuple[set[str], set[str], set[str]]:
    """Returns (word codes, distinctive numbers matched anywhere, numbers matched only when quoted)."""
    words: set[str] = set()
    bare_numbers: set[str] = set()
    quoted_numbers: set[str] = set()
    factories = yaml.safe_load((SEED / "factories.yaml").read_text(encoding="utf-8"))
    for scope in factories.get("scopes", []):
        sid = scope["id"]
        if "/wc:" in sid:
            words.add(sid.split("/wc:")[1])
        m3 = scope.get("m3") or {}
        for key in ("facility", "warehouse"):
            if m3.get(key):
                bare_numbers.add(str(m3[key]))
        for key in ("company", "division", "planned_order_status_on_upload"):
            if m3.get(key):
                quoted_numbers.add(str(m3[key]))
    with (SEED / "item_groups.csv").open(encoding="utf-8") as fh:
        words |= {r["item_group"] for r in csv.DictReader(fh)}
    with (SEED / "gtc_codes.csv").open(encoding="utf-8") as fh:
        words |= {r["gtc"] for r in csv.DictReader(fh)}
    rules = yaml.safe_load((SEED / "rules.yaml").read_text(encoding="utf-8"))
    for rule in rules.get("rules", []):
        params = rule.get("params") or {}
        for key in ("work_centre", "trigger_item_group"):
            if params.get(key):
                words.add(str(params[key]))
    return words, bare_numbers, quoted_numbers


def patterns() -> list[tuple[str, re.Pattern]]:
    words, bare, quoted = collect_codes()
    out = [(w, re.compile(rf"(?<![A-Za-z0-9_]){re.escape(w)}(?![A-Za-z0-9_])")) for w in sorted(words)]
    out += [(n, re.compile(rf"(?<![\w.#-]){re.escape(n)}(?![\w.%])")) for n in sorted(bare)]
    out += [(n, re.compile(rf"""(["'`:]){re.escape(n)}(["'`])""")) for n in sorted(quoted)]
    return out


def main() -> int:
    pats = patterns()
    findings: list[str] = []
    for base, suffixes in SCAN:
        if not base.exists():
            continue
        for path in sorted(base.rglob("*")):
            if path.suffix not in suffixes or SKIP_PARTS & set(path.relative_to(ROOT).parts):
                continue
            for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                for code, pat in pats:
                    if pat.search(line):
                        findings.append(f"{path.relative_to(ROOT)}:{line_no}: '{code}' -> {line.strip()[:100]}")
    if findings:
        print("Factory data found in source code (move it to seed/):")
        print("\n".join(findings))
        return 1
    print(f"OK: no factory codes in source ({len(pats)} codes checked).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
