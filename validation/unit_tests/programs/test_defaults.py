"""Catalog registration for the program dataset keys."""

from __future__ import annotations

import pytest

from data_generation.generators.dataset_catalog import DATASET_OUTPUTS, DEFAULT_COUNTS
from data_generation.generators.programs import PROGRAM_BUILDERS

KEYS = ["appointment_reminder", "program_portfolio", "pbi_activity", "va_access"]


@pytest.mark.parametrize("key", KEYS)
def test_registered(key: str) -> None:
    assert key in DATASET_OUTPUTS
    assert key in DEFAULT_COUNTS
    assert key in PROGRAM_BUILDERS
    assert 0 < DEFAULT_COUNTS[key] <= 500_000
