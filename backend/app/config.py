"""Runtime configuration. Paths and the database URL only; no factory data here."""

from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SEED_DIR = Path(os.environ.get("PLANNING_SEED_DIR", REPO_ROOT / "seed"))
PRIVATE_FIXTURES_DIR = Path(os.environ.get("PLANNING_PRIVATE_DIR", REPO_ROOT / "fixtures" / "private"))
DATABASE_URL = os.environ.get("PLANNING_DATABASE_URL", f"sqlite:///{REPO_ROOT / 'backend' / 'planning.sqlite'}")
