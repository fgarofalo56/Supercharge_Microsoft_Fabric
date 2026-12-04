"""Tests for the VA women veterans health generator (synthetic)."""

from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import women_veterans as mod

REPO_ROOT = Path(__file__).resolve().parents[3]
STEMS = ["bronze_va_women_facilities", "bronze_va_women_facility_monthly"]
FACT = "bronze_va_women_facility_monthly"
GOLD_NB = REPO_ROOT / "notebooks" / "gold" / "84_va_women_facility_monthly_kpis.py"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return mod.build(None, 42, 20_000)


def test_registry_contract():
    assert mod.KEY == "va_women"
    assert mod.STEMS == STEMS
    assert 0 < mod.DEFAULT_COUNT <= 500_000
    assert all(s.startswith("bronze_va_women_") for s in mod.STEMS)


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
    assert list(frames["bronze_va_women_facilities"].columns) == [
        "facility_id",
        "facility_name",
        "facility_type",
        "network_id",
        "state",
        "city",
        "latitude",
        "longitude",
    ]
    assert frames["bronze_va_women_facilities"]["facility_id"].is_unique
    assert list(frames["bronze_va_women_facility_monthly"].columns) == [
        "record_id",
        "facility_id",
        "month",
        "enrolled_women_veterans",
        "wh_pcp_count",
        "women_with_wh_pcp",
        "maternity_referrals",
        "maternity_coordinated_7d",
        "mammography_eligible",
        "mammography_screened",
    ]
    assert frames["bronze_va_women_facility_monthly"]["record_id"].is_unique


def test_dates_pinned(frames):
    lo, hi = pd.Timestamp(_dims.FY_START), pd.Timestamp(_dims.FY_END)
    d = pd.to_datetime(frames["bronze_va_women_facility_monthly"]["month"])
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
        assert table.startswith("gold_va_women_")
        assert "data_label" in names
        assert len(names) == len(set(names))


M = "bronze_va_women_facility_monthly"


def test_business_rules(frames):
    m = frames[M]
    assert (m["women_with_wh_pcp"] <= m["enrolled_women_veterans"]).all()
    assert (m["maternity_coordinated_7d"] <= m["maternity_referrals"]).all()
    assert (m["mammography_screened"] <= m["mammography_eligible"]).all()
    assert (m["mammography_eligible"] <= m["enrolled_women_veterans"]).all()
    assert not m.duplicated(["facility_id", "month"]).any()
    assert set(m["facility_id"]) <= set(
        frames["bronze_va_women_facilities"]["facility_id"]
    )


def test_story_enrolment_grows_and_coverage_improves():
    m = mod.build(None, 42, 10_000_000)[M].assign(year=lambda d: d["month"].str[:4])
    g = m.groupby("year")[
        [
            "enrolled_women_veterans",
            "women_with_wh_pcp",
            "mammography_screened",
            "mammography_eligible",
        ]
    ].sum()
    assert (
        g.loc["2025", "enrolled_women_veterans"]
        > g.loc["2024", "enrolled_women_veterans"]
    )
    cov = g["women_with_wh_pcp"] / g["enrolled_women_veterans"]
    assert cov.loc["2026"] > cov.loc["2023"]
    scr = g["mammography_screened"] / g["mammography_eligible"]
    assert scr.loc["2026"] > scr.loc["2023"]
