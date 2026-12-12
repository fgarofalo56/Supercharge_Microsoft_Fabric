"""Tests for the VA telehealth visits generator (synthetic)."""

from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import telehealth as mod

REPO_ROOT = Path(__file__).resolve().parents[3]
STEMS = ["bronze_va_telehealth_facilities", "bronze_va_telehealth_visits"]
FACT = "bronze_va_telehealth_visits"
GOLD_NB = REPO_ROOT / "notebooks" / "gold" / "79_va_telehealth_visits_kpis.py"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return mod.build(None, 42, 20_000)


def test_registry_contract():
    assert mod.KEY == "va_telehealth"
    assert mod.STEMS == STEMS
    assert 0 < mod.DEFAULT_COUNT <= 500_000
    assert all(s.startswith("bronze_va_telehealth_") for s in mod.STEMS)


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
    assert list(frames["bronze_va_telehealth_facilities"].columns) == [
        "facility_id",
        "facility_name",
        "facility_type",
        "network_id",
        "state",
        "city",
        "latitude",
        "longitude",
    ]
    assert frames["bronze_va_telehealth_facilities"]["facility_id"].is_unique
    assert list(frames["bronze_va_telehealth_visits"].columns) == [
        "visit_id",
        "facility_id",
        "visit_date",
        "modality",
        "specialty",
        "patient_area",
        "visit_status",
        "no_show",
        "duration_minutes",
        "satisfaction_score",
    ]
    assert frames["bronze_va_telehealth_visits"]["visit_id"].is_unique


def test_dates_pinned(frames):
    lo, hi = pd.Timestamp(_dims.FY_START), pd.Timestamp(_dims.FY_END)
    d = pd.to_datetime(frames["bronze_va_telehealth_visits"]["visit_date"])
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
        assert table.startswith("gold_va_telehealth_")
        assert "data_label" in names
        assert len(names) == len(set(names))


V = "bronze_va_telehealth_visits"


def test_business_rules(frames):
    v = frames[V]
    assert set(v["modality"]) == set(mod.MODALITIES)
    assert set(v["specialty"]) == set(mod.SPECIALTIES)
    assert set(v["patient_area"]) == set(mod.AREAS)
    assert (v["no_show"] == (v["visit_status"] == "No-Show")).all()
    assert (v.loc[v["no_show"], "duration_minutes"] == 0).all()
    assert v.loc[v["no_show"], "satisfaction_score"].isna().all()
    ok = v["satisfaction_score"].dropna()
    assert ok.between(1, 5).all()
    assert "patient_id" not in v.columns


def test_story_phone_noshow_highest_and_video_grows(frames):
    v = frames[V]
    rate = v.groupby("modality")["no_show"].mean()
    assert rate.idxmax() == "Phone"
    v["year"] = v["visit_date"].str[:4]
    video = v["modality"].str.startswith("Video").groupby(v["year"]).mean()
    assert video.loc["2026"] > video.loc["2023"]
    spec = v.groupby("specialty").size()
    assert spec.idxmax() == "Mental Health"
