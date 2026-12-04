"""Tests for the VA ehr go-live operations generator (synthetic)."""

from __future__ import annotations

import ast
from pathlib import Path

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import ehr_golive as mod

REPO_ROOT = Path(__file__).resolve().parents[3]
STEMS = ["bronze_va_ehr_sites", "bronze_va_ehr_tickets", "bronze_va_ehr_adoption"]
FACT = "bronze_va_ehr_tickets"
GOLD_NB = REPO_ROOT / "notebooks" / "gold" / "81_va_ehr_golive_ops_kpis.py"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return mod.build(None, 42, 20_000)


def test_registry_contract():
    assert mod.KEY == "va_ehr"
    assert mod.STEMS == STEMS
    assert 0 < mod.DEFAULT_COUNT <= 500_000
    assert all(s.startswith("bronze_va_ehr_") for s in mod.STEMS)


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
    assert list(frames["bronze_va_ehr_sites"].columns) == [
        "site_id",
        "site_name",
        "network_id",
        "state",
        "wave",
        "go_live_date",
        "user_count",
    ]
    assert frames["bronze_va_ehr_sites"]["site_id"].is_unique
    assert list(frames["bronze_va_ehr_tickets"].columns) == [
        "ticket_id",
        "site_id",
        "opened_date",
        "category",
        "severity",
        "resolved",
        "hours_to_resolve",
    ]
    assert frames["bronze_va_ehr_tickets"]["ticket_id"].is_unique
    assert list(frames["bronze_va_ehr_adoption"].columns) == [
        "record_id",
        "site_id",
        "month",
        "users_total",
        "users_trained",
        "active_users",
        "downtime_minutes",
    ]
    assert frames["bronze_va_ehr_adoption"]["record_id"].is_unique


def test_dates_pinned(frames):
    lo, hi = pd.Timestamp(_dims.FY_START), pd.Timestamp(_dims.FY_END)
    d = pd.to_datetime(frames["bronze_va_ehr_tickets"]["opened_date"])
    assert d.min() >= lo and d.max() <= hi
    d = pd.to_datetime(frames["bronze_va_ehr_adoption"]["month"])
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
        assert table.startswith("gold_va_ehr_")
        assert "data_label" in names
        assert len(names) == len(set(names))


SITES = "bronze_va_ehr_sites"
TK = "bronze_va_ehr_tickets"
AD = "bronze_va_ehr_adoption"


def test_business_rules(frames):
    sites, t, a = frames[SITES], frames[TK], frames[AD]
    assert len(sites) == mod.SITE_COUNT
    assert set(sites["wave"]) == set(mod.WAVES)
    assert set(t["site_id"]) <= set(sites["site_id"])
    assert set(t["severity"]) == set(mod.SEVERITIES)
    assert set(t["category"]) == set(mod.CATEGORIES)
    assert t.loc[~t["resolved"], "hours_to_resolve"].isna().all()
    assert t.loc[t["resolved"], "hours_to_resolve"].notna().all()
    assert (a["users_trained"] <= a["users_total"]).all()
    assert (a["active_users"] <= a["users_total"]).all()


def test_tickets_only_after_go_live(frames):
    t = frames[TK].merge(frames[SITES][["site_id", "go_live_date"]], on="site_id")
    assert (t["opened_date"] >= t["go_live_date"]).all()
    a = frames[AD].merge(frames[SITES][["site_id", "go_live_date"]], on="site_id")
    assert (a["month"] >= a["go_live_date"].str[:7] + "-01").all()


def test_story_sev1_fastest_wave3_slowest_and_training_improves(frames):
    t = frames[TK].merge(frames[SITES][["site_id", "wave"]], on="site_id")
    r = t[t["resolved"]]
    assert r.groupby("severity")["hours_to_resolve"].mean().idxmin() == "Sev 1"
    assert r.groupby("wave")["hours_to_resolve"].mean().idxmax() == "Wave 3"
    a = frames[AD].copy()
    a["rate"] = a["users_trained"] / a["users_total"]
    a = a.merge(frames[SITES][["site_id", "go_live_date"]], on="site_id")
    first = a[a["month"] == a["go_live_date"].str[:7] + "-01"]["rate"].mean()
    assert a["rate"].max() > first
