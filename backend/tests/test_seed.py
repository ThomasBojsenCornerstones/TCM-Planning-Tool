from datetime import UTC, datetime

from sqlalchemy import func, select

from app.db.models import GtcCode, ItemGroup, Rule, RuleVersion, Setting
from app.rules.scope import resolve_gtc_codes, resolve_item_groups, resolve_rules
from app.seed.loader import load_seed
from tests.conftest import FACTORY

WORKBOOK_RULES = {f"R{i:02d}" for i in range(1, 14)}


def _counts(session):
    return {
        m.__tablename__: session.scalar(select(func.count()).select_from(m))
        for m in (Rule, RuleVersion, Setting, ItemGroup, GtcCode)
    }


def test_seed_twice_gives_no_duplicates(session):
    before = _counts(session)
    report = load_seed(session)
    assert report.created == {}
    assert _counts(session) == before


def test_factory_sees_all_workbook_rules_item_groups_and_gtc_codes(session):
    rules = resolve_rules(session, FACTORY)
    assert set(rules) >= WORKBOOK_RULES  # the 13 rules from the workbook
    assert set(rules) - WORKBOOK_RULES == {"R14"}  # the added control step
    assert len(resolve_item_groups(session, FACTORY)) == 16
    assert len(resolve_gtc_codes(session, FACTORY)) == 36


def test_rule_version_stores_who_approved_and_when(session):
    version = session.scalar(select(RuleVersion).join(Rule).where(Rule.key == "R05"))
    assert version.status == "draft" and version.approved_by is None
    now = datetime.now(UTC)
    version.status, version.approved_by, version.approved_at = "approved", "Planlægger A", now
    session.commit()
    session.expire_all()
    again = session.get(RuleVersion, version.id)
    assert again.approved_by == "Planlægger A"
    assert again.approved_at is not None
