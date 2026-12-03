"""Tests for the VA pharmacy opioid safety generator (synthetic)."""

from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import pharmacy_opioid as mod

REPO_ROOT = Path(__file__).resolve().parents[3]
STEMS = [
    "bronze_va_pharmacy_facilities",
    "bronze_va_pharmacy_opioid_safety",
    "bronze_va_pharmacy_fills",
]
FACT = "bronze_va_pharmacy_opioid_safety"
GOLD_NB = REPO_ROOT / "notebooks" / "gold" / "80_va_pharmacy_opioid_safety_kpis.py"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return mod.build(None, 42, 20_000)


def test_registry_contract():
    assert mod.KEY == "va_pharmacy"
    assert mod.STEMS == STEMS
    assert 0 < mod.DEFAULT_COUNT <= 500_000
    assert all(s.startswith("bronze_va_pharmacy_") for s in mod.STEMS)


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
    assert list(frames["bronze_va_pharmacy_facilities"].columns) == [
        "facility_id",
        "facility_name",
        "facility_type",
        "network_id",
        "state",
        "city",
        "latitude",
        "longitude",
    ]
    assert frames["bronze_va_pharmacy_facilities"]["facility_id"].is_unique
    assert list(frames["bronze_va_pharmacy_opioid_safety"].columns) == [
        "record_id",
        "facility_id",
        "month",
        "opioid_patients",
        "high_dose_patients",
        "naloxone_coprescribed",
        "benzo_concurrent",
    ]
    assert frames["bronze_va_pharmacy_opioid_safety"]["record_id"].is_unique
    assert list(frames["bronze_va_pharmacy_fills"].columns) == [
        "record_id",
        "facility_id",
        "month",
        "channel",
        "fills",
        "days_supply_total",
        "opioid_fills",
    ]
    assert frames["bronze_va_pharmacy_fills"]["record_id"].is_unique


def test_dates_pinned(frames):
    lo, hi = pd.Timestamp(_dims.FY_START), pd.Timestamp(_dims.FY_END)
    d = pd.to_datetime(frames["bronze_va_pharmacy_opioid_safety"]["month"])
    assert d.min() >= lo and d.max() <= hi
    d = pd.to_datetime(frames["bronze_va_pharmacy_fills"]["month"])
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
        assert table.startswith("gold_va_pharmacy_")
        assert "data_label" in names
        assert len(names) == len(set(names))


S = "bronze_va_pharmacy_opioid_safety"
FL = "bronze_va_pharmacy_fills"


def test_business_rules(frames):
    s, f = frames[S], frames[FL]
    assert (s["high_dose_patients"] <= s["opioid_patients"]).all()
    assert (s["naloxone_coprescribed"] <= s["opioid_patients"]).all()
    assert (s["benzo_concurrent"] <= s["opioid_patients"]).all()
    assert set(f["channel"]) == set(mod.CHANNELS)
    assert (f["opioid_fills"] <= f["fills"]).all()
    assert not s.duplicated(["facility_id", "month"]).any()
    assert all("patient_id" not in c and "prescriber" not in c for c in s.columns)


def test_story_safety_improves_and_mail_order_grows(frames):
    s, f = frames[S], frames[FL]
    s = s.assign(year=s["month"].str[:4])
    g = s.groupby("year")[
        ["opioid_patients", "high_dose_patients", "naloxone_coprescribed"]
    ].sum()
    assert g.loc["2026", "naloxone_coprescribed"] / g.loc["2026", "opioid_patients"] > (
        g.loc["2023", "naloxone_coprescribed"] / g.loc["2023", "opioid_patients"]
    )
    assert g.loc["2026", "high_dose_patients"] / g.loc["2026", "opioid_patients"] < (
        g.loc["2023", "high_dose_patients"] / g.loc["2023", "opioid_patients"]
    )
    f = f.assign(year=f["month"].str[:4])
    mail = f[f["channel"] == "Mail Order"].groupby("year")["fills"].sum()
    allf = f.groupby("year")["fills"].sum()
    assert (mail / allf).loc["2026"] > (mail / allf).loc["2023"]
