"""Tests for the VA long-term care generator (synthetic)."""

from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import long_term_care as mod

REPO_ROOT = Path(__file__).resolve().parents[3]
STEMS = ["bronze_va_ltc_facilities", "bronze_va_ltc_clc_census", "bronze_va_ltc_hbpc"]
FACT = "bronze_va_ltc_clc_census"
GOLD_NB = REPO_ROOT / "notebooks" / "gold" / "85_va_ltc_census_kpis.py"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return mod.build(None, 42, 20_000)


def test_registry_contract():
    assert mod.KEY == "va_ltc"
    assert mod.STEMS == STEMS
    assert 0 < mod.DEFAULT_COUNT <= 500_000
    assert all(s.startswith("bronze_va_ltc_") for s in mod.STEMS)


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
    assert list(frames["bronze_va_ltc_facilities"].columns) == [
        "facility_id",
        "facility_name",
        "facility_type",
        "network_id",
        "state",
        "city",
        "latitude",
        "longitude",
    ]
    assert frames["bronze_va_ltc_facilities"]["facility_id"].is_unique
    assert list(frames["bronze_va_ltc_clc_census"].columns) == [
        "record_id",
        "facility_id",
        "month",
        "bed_capacity",
        "avg_daily_census",
        "admissions",
        "discharges",
        "quality_star",
    ]
    assert frames["bronze_va_ltc_clc_census"]["record_id"].is_unique
    assert list(frames["bronze_va_ltc_hbpc"].columns) == [
        "record_id",
        "facility_id",
        "month",
        "hbpc_capacity",
        "hbpc_enrolled",
        "hbpc_visits",
    ]
    assert frames["bronze_va_ltc_hbpc"]["record_id"].is_unique


def test_dates_pinned(frames):
    lo, hi = pd.Timestamp(_dims.FY_START), pd.Timestamp(_dims.FY_END)
    d = pd.to_datetime(frames["bronze_va_ltc_clc_census"]["month"])
    assert d.min() >= lo and d.max() <= hi
    d = pd.to_datetime(frames["bronze_va_ltc_hbpc"]["month"])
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
        assert table.startswith("gold_va_ltc_")
        assert "data_label" in names
        assert len(names) == len(set(names))


CLC = "bronze_va_ltc_clc_census"
HB = "bronze_va_ltc_hbpc"


def test_business_rules(frames):
    c, h = frames[CLC], frames[HB]
    fac = frames["bronze_va_ltc_facilities"].set_index("facility_id")
    assert (fac.loc[c["facility_id"].unique(), "facility_type"] == "VAMC").all()
    assert (c["avg_daily_census"] <= c["bed_capacity"]).all()
    assert (c["bed_capacity"] > 0).all()
    assert c["quality_star"].between(1, 5).all()
    assert (h["hbpc_enrolled"] <= h["hbpc_capacity"]).all()
    assert not c.duplicated(["facility_id", "month"]).any()
    assert not h.duplicated(["facility_id", "month"]).any()


def test_story_hbpc_and_stars_improve():
    out = mod.build(None, 42, 10_000_000)
    h = (
        out[HB]
        .assign(year=lambda d: d["month"].str[:4])
        .groupby("year")[["hbpc_enrolled", "hbpc_capacity"]]
        .sum()
    )
    assert h.loc["2026", "hbpc_enrolled"] / h.loc["2026", "hbpc_capacity"] > (
        h.loc["2023", "hbpc_enrolled"] / h.loc["2023", "hbpc_capacity"]
    )
    c = out[CLC].assign(year=lambda d: d["month"].str[:4])
    stars = c.groupby("year")["quality_star"].mean()
    assert stars.loc["2026"] > stars.loc["2023"]
    occ = c.groupby("year")[["avg_daily_census", "bed_capacity"]].sum()
    assert (occ["avg_daily_census"] / occ["bed_capacity"]).loc["2026"] > (
        occ["avg_daily_census"] / occ["bed_capacity"]
    ).loc["2023"]
