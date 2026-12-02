"""Loads everything in `seed/` into the planning logic database. Idempotent: running twice adds nothing.

Seed data creates; it never overwrites what planners have changed. A rule's seeded version is
version 1 at the scope given in rules.yaml (default: global), status draft, owner empty.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import SEED_DIR
from app.db.models import (
    ExportColumn,
    GtcCode,
    ImportColumn,
    ItemGroup,
    Rule,
    RuleAssumption,
    RuleVersion,
    Scope,
    Setting,
)
from app.rules.schemas import validate_params
from app.rules.scope import SEED_AUTHOR

IMPORT_MAPPING = "cms100"
EXPORT_MAPPING = "pms170mi"


@dataclass
class SeedReport:
    created: dict[str, int] = field(default_factory=dict)

    def add(self, table: str, n: int = 1) -> None:
        self.created[table] = self.created.get(table, 0) + n


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _blank(value: str | None) -> str | None:
    return value if value not in (None, "") else None


def _scope_kind(scope_id: str) -> str:
    if scope_id == "global":
        return "global"
    return "work_centre" if "/wc:" in scope_id else "factory"


def load_scopes(session: Session, data: dict, report: SeedReport) -> None:
    for item in data.get("scopes", []):
        if session.get(Scope, item["id"]) is not None:
            continue
        config = {k: v for k, v in item.items() if k not in ("id", "parent", "name_da")}
        session.add(
            Scope(
                id=item["id"],
                parent_id=item.get("parent"),
                kind=_scope_kind(item["id"]),
                name_da=item.get("name_da", item["id"]),
                config=config,
            )
        )
        session.flush()
        report.add("scopes")


def load_rules(session: Session, data: dict, report: SeedReport) -> None:
    for item in data.get("rules", []):
        params = item.get("params") or {}
        validate_params(item["type"], params)
        rule = session.scalar(select(Rule).where(Rule.key == item["key"]))
        if rule is None:
            rule = Rule(
                key=item["key"],
                type=item["type"],
                step=str(item["step"]),
                title_da=item["title_da"],
                description_en=item.get("description_en", ""),
                scope_proposal=item.get("scope_proposal", "to_be_decided"),
                source=item.get("source", ""),
            )
            session.add(rule)
            session.flush()
            report.add("rules")
        scope_id = item.get("scope", "global")
        exists = session.scalar(
            select(RuleVersion).where(RuleVersion.rule_id == rule.id, RuleVersion.scope_id == scope_id)
        )
        if exists is None:
            session.add(
                RuleVersion(
                    rule_id=rule.id,
                    scope_id=scope_id,
                    version=1,
                    params=params,
                    status=item.get("status", "draft"),
                    owner=item.get("owner"),
                    created_by=SEED_AUTHOR,
                    change_note="Indlæst fra regneark-analysen",
                )
            )
            report.add("rule_versions")
        for text in item.get("assumptions", []) or []:
            if (
                session.scalar(
                    select(RuleAssumption).where(RuleAssumption.rule_id == rule.id, RuleAssumption.text == text)
                )
                is None
            ):
                session.add(RuleAssumption(rule_id=rule.id, text=text, confirmed=False))
                report.add("rule_assumptions")


SETTING_FIELDS = {"key", "scope", "value", "options", "question_da", "options_da"}


def load_settings(session: Session, data: dict, report: SeedReport) -> None:
    for item in data.get("settings", []):
        if item.get("options") and item["value"] not in item["options"]:
            raise ValueError(f"Setting {item['key']}: value {item['value']!r} not in options")
        exists = session.scalar(select(Setting).where(Setting.key == item["key"], Setting.scope_id == item["scope"]))
        if exists is not None:
            continue
        session.add(
            Setting(
                key=item["key"],
                scope_id=item["scope"],
                value=item["value"],
                options=item.get("options"),
                question_da=item.get("question_da", ""),
                options_da=item.get("options_da"),
                extra={k: v for k, v in item.items() if k not in SETTING_FIELDS},
            )
        )
        report.add("settings")


def load_item_groups(session: Session, rows: list[dict], report: SeedReport) -> None:
    for row in rows:
        if row["finish_first"] not in ("height", "width"):
            raise ValueError(f"Item group {row['item_group']}: finish_first must be height or width")
        exists = session.scalar(
            select(ItemGroup).where(ItemGroup.scope_id == row["scope"], ItemGroup.item_group == row["item_group"])
        )
        if exists is not None:
            continue
        session.add(
            ItemGroup(
                scope_id=row["scope"],
                item_group=row["item_group"],
                family=row["family"],
                finish_first=row["finish_first"],
                business_name_da=_blank(row.get("business_name_da")),
                source_text_width=_blank(row.get("source_text_measurement_2_width")),
                source_text_height=_blank(row.get("source_text_measurement_1_height")),
                source=_blank(row.get("source")),
            )
        )
        report.add("item_groups")


def load_gtc_codes(session: Session, rows: list[dict], report: SeedReport) -> None:
    for row in rows:
        exists = session.scalar(select(GtcCode).where(GtcCode.scope_id == row["scope"], GtcCode.gtc == row["gtc"]))
        if exists is not None:
            continue
        session.add(
            GtcCode(
                scope_id=row["scope"],
                gtc=row["gtc"],
                description=row.get("description", ""),
                field_c_unlabelled=_blank(row.get("field_c_unlabelled")),
            )
        )
        report.add("gtc_codes")


def load_import_mapping(session: Session, rows: list[dict], report: SeedReport) -> None:
    for row in rows:
        idx = int(row["column_index"])
        exists = session.scalar(
            select(ImportColumn).where(ImportColumn.mapping == IMPORT_MAPPING, ImportColumn.column_index == idx)
        )
        if exists is not None:
            continue
        session.add(
            ImportColumn(
                mapping=IMPORT_MAPPING,
                column_index=idx,
                column_letter=row["column_letter"],
                export_header=row["export_header"],
                canonical_field=row["canonical_field"],
                type=row["type"],
                pad_to=int(row["pad_to"]) if _blank(row.get("pad_to")) else None,
                notes=_blank(row.get("notes")),
            )
        )
        report.add("import_columns")


def load_export_mapping(session: Session, rows: list[dict], report: SeedReport) -> None:
    for position, row in enumerate(rows, start=1):
        exists = session.scalar(
            select(ExportColumn).where(ExportColumn.mapping == EXPORT_MAPPING, ExportColumn.position == position)
        )
        if exists is not None:
            continue
        session.add(
            ExportColumn(
                mapping=EXPORT_MAPPING,
                position=position,
                column_letter=row["column_letter"],
                field=row["field"],
                source=row["source"],
                value_or_rule=_blank(row.get("value_or_rule")),
                description=_blank(row.get("description")),
                notes=_blank(row.get("notes")),
            )
        )
        report.add("export_columns")


def load_seed(session: Session, seed_dir: Path = SEED_DIR) -> SeedReport:
    report = SeedReport()
    load_scopes(session, yaml.safe_load((seed_dir / "factories.yaml").read_text(encoding="utf-8")), report)
    load_rules(session, yaml.safe_load((seed_dir / "rules.yaml").read_text(encoding="utf-8")), report)
    load_settings(session, yaml.safe_load((seed_dir / "settings.yaml").read_text(encoding="utf-8")), report)
    load_item_groups(session, _read_csv(seed_dir / "item_groups.csv"), report)
    load_gtc_codes(session, _read_csv(seed_dir / "gtc_codes.csv"), report)
    load_import_mapping(session, _read_csv(seed_dir / "cms100_import_mapping.csv"), report)
    load_export_mapping(session, _read_csv(seed_dir / "pms170mi_export_mapping.csv"), report)
    session.commit()
    return report


def main() -> None:  # pragma: no cover - CLI
    from app.db.session import SessionLocal

    with SessionLocal() as session:
        report = load_seed(session)
    print("Seed loaded:", report.created or "nothing new")


if __name__ == "__main__":  # pragma: no cover
    main()
