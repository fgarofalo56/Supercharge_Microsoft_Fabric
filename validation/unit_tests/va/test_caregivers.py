"""Tests for the VA caregiver support program generator (synthetic)."""

from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import caregivers as mod

REPO_ROOT = Path(__file__).resolve().parents[3]
STEMS = [
    "bronze_va_caregiver_facilities",
    "bronze_va_caregiver_applications",
    "bronze_va_caregiver_payments",
]
FACT = "bronze_va_caregiver_applications"
GOLD_NB = REPO_ROOT / "notebooks" / "gold" / "82_va_caregiver_applications_kpis.py"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return mod.build(None, 42, 20_000)


def test_registry_contract():
    assert mod.KEY == "va_caregiver"
    assert mod.STEMS == STEMS
    assert 0 < mod.DEFAULT_COUNT <= 500_000
    assert all(s.startswith("bronze_va_caregiver_") for s in mod.STEMS)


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
    assert list(frames["bronze_va_caregiver_facilities"].columns) == [
        "facility_id",
        "facility_name",
        "facility_type",
        "network_id",
        "state",
        "city",
        "latitude",
        "longitude",
    ]
    assert frames["bronze_va_caregiver_facilities"]["facility_id"].is_unique
    assert list(frames["bronze_va_caregiver_applications"].columns) == [
        "application_id",
        "facility_id",
        "application_date",
        "decision_date",
        "status",
        "program_tier",
        "decision_days",
    ]
    assert frames["bronze_va_caregiver_applications"]["application_id"].is_unique
    assert list(frames["bronze_va_caregiver_payments"].columns) == [
        "payment_id",
        "application_id",
        "facility_id",
        "payment_month",
        "program_tier",
        "stipend_amount",
    ]
    assert frames["bronze_va_caregiver_payments"]["payment_id"].is_unique


def test_dates_pinned(frames):
    lo, hi = pd.Timestamp(_dims.FY_START), pd.Timestamp(_dims.FY_END)
    d = pd.to_datetime(frames["bronze_va_caregiver_applications"]["application_date"])
    assert d.min() >= lo and d.max() <= hi
    d = pd.to_datetime(frames["bronze_va_caregiver_payments"]["payment_month"])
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
        assert table.startswith("gold_va_caregiver_")
        assert "data_label" in names
        assert len(names) == len(set(names))


AP = "bronze_va_caregiver_applications"
PY = "bronze_va_caregiver_payments"


def test_business_rules(frames):
    a, p = frames[AP], frames[PY]
    assert set(a["status"]) == set(mod.STATUSES)
    approved = a["status"] == "Approved"
    assert set(a.loc[approved, "program_tier"]) == set(mod.TIERS)
    assert (a.loc[~approved, "program_tier"] == mod.NO_TIER).all()
    assert a.loc[a["status"] == "Pending", "decision_date"].isna().all()
    assert a.loc[a["status"] != "Pending", "decision_date"].notna().all()
    assert (a.loc[a["status"] == "Pending", "decision_days"].isna()).all()
    assert set(p["application_id"]) <= set(a.loc[approved, "application_id"])
    assert (p["stipend_amount"] > 0).all()
    assert p.groupby("application_id").size().max() <= mod.MAX_PAYMENT_MONTHS
    assert "veteran_id" not in a.columns


def test_story_decisions_speed_up_and_tier3_pays_most(frames):
    a, p = frames[AP], frames[PY]
    d = a[a["decision_days"].notna()].copy()
    d["year"] = d["application_date"].str[:4]
    by = d.groupby("year")["decision_days"].mean()
    assert by.loc["2025"] < by.loc["2023"]
    assert p.groupby("program_tier")["stipend_amount"].mean().idxmax() == "Tier 3"
    tier = a.loc[a["status"] == "Approved", "program_tier"].value_counts()
    assert tier.idxmax() == "Tier 2"
    assert tier.idxmin() == "Tier 3"
