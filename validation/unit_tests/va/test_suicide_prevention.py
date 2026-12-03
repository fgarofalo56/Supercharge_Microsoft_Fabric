"""Tests for the VA suicide prevention program aggregates generator (synthetic)."""

from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import suicide_prevention as mod

REPO_ROOT = Path(__file__).resolve().parents[3]
STEMS = [
    "bronze_va_sprev_facilities",
    "bronze_va_sprev_facility_monthly",
    "bronze_va_sprev_network_monthly",
]
FACT = "bronze_va_sprev_facility_monthly"
GOLD_NB = REPO_ROOT / "notebooks" / "gold" / "83_va_sprev_program_aggregates_kpis.py"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return mod.build(None, 42, 20_000)


def test_registry_contract():
    assert mod.KEY == "va_sprev"
    assert mod.STEMS == STEMS
    assert 0 < mod.DEFAULT_COUNT <= 500_000
    assert all(s.startswith("bronze_va_sprev_") for s in mod.STEMS)


def test_deterministic(frames):
    again = mod.build(None, 42, 20_000)
    for stem in mod.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    assert not frames[FACT].equals(mod.build(None, 7, 20_000)[FACT])


def test_build_returns_exact_stems_and_writes_nothing(tmp_path):
    out = mod.build(tmp_path, 1, 500)
    assert set(out) == set(mod.STEMS)
    assert list(tmp_path.iterdir()) == []


def test_schema_and_keys(frames):
    assert list(frames["bronze_va_sprev_facilities"].columns) == [
        "facility_id",
        "facility_label",
        "facility_type",
        "network_id",
        "state",
        "city",
        "latitude",
        "longitude",
    ]
    assert frames["bronze_va_sprev_facilities"]["facility_id"].is_unique
    assert list(frames["bronze_va_sprev_facility_monthly"].columns) == [
        "record_id",
        "facility_id",
        "month",
        "outreach_contacts",
        "crisis_line_referrals",
        "program_enrolments",
        "safety_plans_due",
        "safety_plans_completed",
        "followups_due",
        "followups_within_7d",
        "partnership_events",
    ]
    assert frames["bronze_va_sprev_facility_monthly"]["record_id"].is_unique
    assert list(frames["bronze_va_sprev_network_monthly"].columns) == [
        "record_id",
        "network_id",
        "month",
        "outreach_contacts",
        "crisis_line_referrals",
        "program_enrolments",
        "safety_plans_due",
        "safety_plans_completed",
        "followups_due",
        "followups_within_7d",
        "partnership_events",
    ]
    assert frames["bronze_va_sprev_network_monthly"]["record_id"].is_unique


def test_dates_pinned(frames):
    lo, hi = pd.Timestamp(_dims.FY_START), pd.Timestamp(_dims.FY_END)
    d = pd.to_datetime(frames["bronze_va_sprev_facility_monthly"]["month"])
    assert d.min() >= lo and d.max() <= hi
    d = pd.to_datetime(frames["bronze_va_sprev_network_monthly"]["month"])
    assert d.min() >= lo and d.max() <= hi


def test_count_cap_and_floor():
    assert len(mod.build(None, 1, 10)[FACT]) <= 10
    assert len(mod.build(None, 1, 0)[FACT]) >= 1
    assert mod.MAX_COUNT == 500_000


def _gold_columns() -> dict[str, list[str]]:
    tree = ast.parse(GOLD_NB.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
            getattr(t, "id", "") == "GOLD_COLUMNS" for t in node.targets
        ):
            return ast.literal_eval(node.value)
    raise AssertionError("GOLD_COLUMNS not found")


def test_gold_columns_declared_and_labelled():
    cols = _gold_columns()
    assert cols
    for table, names in cols.items():
        assert table.startswith("gold_va_sprev_")
        assert "data_label" in names
        assert len(names) == len(set(names))


FORBIDDEN = ("veteran", "patient", "person", "ssn", "name", "risk_score")


def _forbidden(cols):
    return [c for c in cols if any(f in c.lower() for f in FORBIDDEN)]


def test_no_person_level_columns_in_any_frame(frames):
    for stem, df in frames.items():
        assert _forbidden(df.columns) == [], (stem, _forbidden(df.columns))


def test_no_person_level_columns_in_gold_schemas():
    for table, names in _gold_columns().items():
        assert _forbidden(names) == [], (table, _forbidden(names))


def test_every_row_keyed_by_facility_or_network_and_month(frames):
    fm = frames["bronze_va_sprev_facility_monthly"]
    nm = frames["bronze_va_sprev_network_monthly"]
    assert not fm.duplicated(["facility_id", "month"]).any()
    assert not nm.duplicated(["network_id", "month"]).any()
    assert fm[["facility_id", "month"]].notna().all().all()
    assert nm[["network_id", "month"]].notna().all().all()
    assert set(fm["facility_id"]) <= set(
        frames["bronze_va_sprev_facilities"]["facility_id"]
    )
    assert set(nm["network_id"]) == set(
        frames["bronze_va_sprev_facilities"]["network_id"]
    )
    for table, names in _gold_columns().items():
        assert ("facility_id" in names) or ("network_id" in names), table
        assert "month" in names, table


def test_counts_are_non_negative_and_consistent(frames):
    for stem in ("bronze_va_sprev_facility_monthly", "bronze_va_sprev_network_monthly"):
        df = frames[stem]
        assert (df[mod.COUNT_COLUMNS] >= 0).all().all()
        assert (df["safety_plans_completed"] <= df["safety_plans_due"]).all()
        assert (df["followups_within_7d"] <= df["followups_due"]).all()


def test_network_rows_are_sums_of_facility_rows():
    out = mod.build(None, 42, 10_000_000)
    fm = out["bronze_va_sprev_facility_monthly"].merge(
        out["bronze_va_sprev_facilities"][["facility_id", "network_id"]],
        on="facility_id",
    )
    summed = fm.groupby(["network_id", "month"])["outreach_contacts"].sum()
    nm = out["bronze_va_sprev_network_monthly"].set_index(["network_id", "month"])
    assert (nm["outreach_contacts"] == summed.reindex(nm.index)).all()


def test_story_rates_improve_and_one_network_lags():
    out = mod.build(None, 42, 10_000_000)
    nm = out["bronze_va_sprev_network_monthly"]
    nm["year"] = nm["month"].str[:4]
    by_year = nm.groupby("year")[["safety_plans_completed", "safety_plans_due"]].sum()
    rate = by_year["safety_plans_completed"] / by_year["safety_plans_due"]
    assert rate.loc["2026"] > rate.loc["2023"]
    tot = nm.groupby("network_id")[["safety_plans_completed", "safety_plans_due"]].sum()
    net_rate = tot["safety_plans_completed"] / tot["safety_plans_due"]
    assert net_rate.idxmin() == mod.LAGGING_NETWORK
