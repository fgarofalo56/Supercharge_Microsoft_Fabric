"""Fixtures for the VA Mission Showcase tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
GENERATORS_DIR = REPO_ROOT / "data_generation"
VA_PACKAGE_DIR = GENERATORS_DIR / "generators" / "va"
MANIFEST_DIR = REPO_ROOT / "scripts" / "demo_deploy" / "usecases"

if str(GENERATORS_DIR) not in sys.path:
    sys.path.insert(0, str(GENERATORS_DIR))


@pytest.fixture(scope="session")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.fixture(scope="session")
def facilities_df():
    from generators.va import _dims

    return _dims.facilities(42)
