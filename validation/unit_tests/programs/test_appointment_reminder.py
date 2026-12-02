"""Tests for the appointment-reminder pilot generator."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import pytest

from data_generation.generators.programs.appointment_reminder import (
    APPOINTMENT_COLUMNS,
    AppointmentReminderGenerator,
    site_no_show_deltas,
)

START, END = datetime(2026, 1, 1), datetime(2026, 4, 30)
TABLES = [
    "bronze_pilot_facilities",
    "bronze_pilot_sites",
    "bronze_pilot_appointments",
    "bronze_pilot_reminder_app_logs",
    "bronze_pilot_vendor_logs",
    "bronze_pilot_outreach_results",
    "bronze_pilot_site_tracker",
]


def _gen(seed: int = 42, n: int = 12_000) -> dict[str, pd.DataFrame]:
    return AppointmentReminderGenerator(
        seed=seed, start_date=START, end_date=END
    ).generate_all(n)


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return _gen()


def test_tables_and_schema(frames: dict[str, pd.DataFrame]) -> None:
    assert list(frames) == TABLES
    assert all(len(df) > 0 for df in frames.values())
    assert list(frames["bronze_pilot_appointments"].columns) == APPOINTMENT_COLUMNS
    assert {"site_id", "cohort", "go_live_date"} <= set(
        frames["bronze_pilot_sites"].columns
    )
    assert {"site_id", "status", "owner_role", "next_milestone"} <= set(
        frames["bronze_pilot_site_tracker"].columns
    )
    assert set(frames["bronze_pilot_appointments"]["status"]) == {
        "attended",
        "no_show",
        "cancelled",
    }
    assert set(frames["bronze_pilot_sites"]["cohort"]) == {"pilot", "control"}


def test_determinism(frames: dict[str, pd.DataFrame]) -> None:
    again = _gen()
    for name in TABLES:
        pd.testing.assert_frame_equal(frames[name], again[name])


def test_pilot_reduction_beats_control(frames: dict[str, pd.DataFrame]) -> None:
    d = site_no_show_deltas(
        frames["bronze_pilot_appointments"], frames["bronze_pilot_sites"]
    )
    pilot = d[d["cohort"] == "pilot"]
    control = d[d["cohort"] == "control"]
    assert pilot["reduction"].mean() > control["reduction"].mean() + 0.05
    assert pilot["reduction"].min() > control["reduction"].max()
    # distinct ranking among pilot sites
    assert pilot["reduction"].round(4).is_unique


def test_ranking_stable_across_counts() -> None:
    tops = []
    for n in (6_000, 12_000):
        f = _gen(n=n)
        d = site_no_show_deltas(f["bronze_pilot_appointments"], f["bronze_pilot_sites"])
        tops.append(d[d["cohort"] == "pilot"]["site_id"].head(3).tolist())
    assert tops[0][0] == tops[1][0]
