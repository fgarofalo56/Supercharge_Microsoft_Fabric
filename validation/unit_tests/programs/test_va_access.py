"""Tests for the facility access generator (real facilities, synthetic metrics)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from data_generation.generators.programs.va_access import (
    ENV_VAR,
    FacilitiesInputError,
    VaAccessGenerator,
)

FIXTURE = Path(__file__).parent / "fixtures" / "va_facilities_fixture.csv"
START, END = datetime(2026, 1, 1), datetime(2026, 4, 30)


def test_reads_fixture(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_VAR, str(FIXTURE))
    f = VaAccessGenerator(seed=1, start_date=START, end_date=END).generate_all()
    src = pd.read_csv(FIXTURE, dtype={"facility_id": str})
    pd.testing.assert_frame_equal(f["bronze_va_facilities"], src)
    m = f["bronze_va_access_metrics"]
    assert len(m) == 3 * 4
    assert m["is_synthetic"].all()
    assert set(m["facility_id"]) == set(src["facility_id"])
    assert {
        "avg_wait_days_new",
        "avg_wait_days_established",
        "access_score",
        "appointment_volume",
    } <= set(m.columns)


def test_env_missing_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(ENV_VAR, raising=False)
    with pytest.raises(FacilitiesInputError, match=ENV_VAR):
        VaAccessGenerator(seed=1, start_date=START, end_date=END)


def test_file_missing_raises(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv(ENV_VAR, str(tmp_path / "nope.csv"))
    with pytest.raises(FacilitiesInputError, match="not found"):
        VaAccessGenerator(seed=1, start_date=START, end_date=END)


def test_deterministic(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(ENV_VAR, str(FIXTURE))
    a = VaAccessGenerator(seed=5, start_date=START, end_date=END).generate_all()
    b = VaAccessGenerator(seed=5, start_date=START, end_date=END).generate_all()
    pd.testing.assert_frame_equal(
        a["bronze_va_access_metrics"], b["bronze_va_access_metrics"]
    )
