from __future__ import annotations

import csv
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import PRIVATE_FIXTURES_DIR, SEED_DIR
from app.db.models import Base
from app.db.session import get_session
from app.main import app
from app.seed.loader import load_seed

FACTORY = "facility:130"
WORK_CENTRE = "facility:130/wc:M6300"
GOLDEN = SEED_DIR / "golden" / "master_sort_keys.csv"


def private(name: str) -> Path:
    return PRIVATE_FIXTURES_DIR / name


def needs_private(name: str):
    return pytest.mark.skipif(not private(name).exists(), reason=f"client file {name} not present")


@pytest.fixture
def session_factory():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as s:
        load_seed(s)
    return factory


@pytest.fixture
def session(session_factory):
    with session_factory() as s:
        yield s


@pytest.fixture
def client(session_factory):
    def _override():
        with session_factory() as s:
            yield s

    app.dependency_overrides[get_session] = _override
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def golden_rows() -> list[dict[str, str]]:
    with GOLDEN.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))
