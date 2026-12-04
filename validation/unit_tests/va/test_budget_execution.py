"""Offline tests for the VA budget execution generator (NN 71)."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import budget_execution as be


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return be.build(None, 42, 800)


def test_keys_and_stems(frames) -> None:
    assert be.KEY == "va_budget"
    assert set(frames) == set(be.STEMS)
    assert all(s.startswith("bronze_va_budget_") for s in be.STEMS)
    assert be.DEFAULT_COUNT <= 500_000


def test_deterministic_and_seed_sensitive() -> None:
    a, b = be.build(None, 7, 100), be.build(None, 7, 100)
    for stem in be.STEMS:
        pd.testing.assert_frame_equal(a[stem], b[stem])
    c = be.build(None, 8, 100)
    assert not a["bronze_va_budget_transactions"].equals(
        c["bronze_va_budget_transactions"]
    )


def test_appropriations_schema(frames) -> None:
    ap = frames["bronze_va_budget_appropriations"]
    assert len(ap) == len(be.ACCOUNTS) * len(be.FISCAL_YEARS)
    assert not ap.duplicated(["account_id", "fiscal_year"]).any()
    assert (ap["enacted_budget"] > 0).all()
    one = ap[ap["account_id"] == "ACCT-01"].sort_values("fiscal_year")
    assert one["enacted_budget"].is_monotonic_increasing


def test_transactions_within_budget_and_period(frames) -> None:
    tx = frames["bronze_va_budget_transactions"]
    ap = frames["bronze_va_budget_appropriations"]
    assert (tx["obligations"] >= 0).all() and (tx["outlays"] >= 0).all()
    months = pd.to_datetime(tx["period_month"])
    assert months.min() >= pd.Timestamp(_dims.FY_START)
    assert months.max() <= pd.Timestamp(_dims.FY_END)
    assert set(tx["fiscal_year"]) == set(be.FISCAL_YEARS)
    assert set(tx["fiscal_quarter"]) == {"Q1", "Q2", "Q3", "Q4"}
    assert not tx.duplicated(
        ["account_id", "program_activity", "object_class_code", "period_month"]
    ).any()
    g = (
        tx.groupby(["account_id", "fiscal_year"])[["obligations", "outlays"]]
        .sum()
        .reset_index()
        .merge(ap, on=["account_id", "fiscal_year"])
    )
    assert (g["obligations"] <= g["enacted_budget"]).all()
    assert (g["outlays"] <= g["obligations"] * 1.05).all()


def test_story_construction_lags_benefits(frames) -> None:
    tx = frames["bronze_va_budget_transactions"]
    ap = frames["bronze_va_budget_appropriations"]
    g = (
        tx.groupby("account_id")["obligations"].sum()
        / ap.groupby("account_id")["enacted_budget"].sum()
    )
    assert g["ACCT-05"] < 0.7  # construction runs behind
    assert g["ACCT-03"] > 0.97  # compensation and pensions obligate nearly all
    cons = tx[tx["account_id"] == "ACCT-05"]
    q4 = cons[cons["fiscal_quarter"] == "Q4"]["obligations"].sum()
    assert q4 / cons["obligations"].sum() > 0.30  # bunching into Q4


def test_object_classes_known(frames) -> None:
    tx = frames["bronze_va_budget_transactions"]
    assert set(tx["object_class_code"]) <= set(be.OBJECT_CLASSES)
    names = tx.drop_duplicates("object_class_code").set_index("object_class_code")
    for code, name in names["object_class_name"].items():
        assert be.OBJECT_CLASSES[code] == name


def test_awards_rules(frames) -> None:
    aw = frames["bronze_va_budget_awards"]
    assert len(aw) == 800 and aw["award_id"].is_unique
    assert aw["award_type"].isin(be.AWARD_TYPES).all()
    assert (aw["obligated_amount"] >= 10_000).all()
    assert aw["account_id"].isin([a[0] for a in be.ACCOUNTS]).all()
    dates = pd.to_datetime(aw["action_date"])
    assert dates.min() >= pd.Timestamp(_dims.FY_START)
    assert dates.max() <= pd.Timestamp(_dims.FY_END)
    assert aw["recipient_name"].str.len().gt(5).all()


def test_no_wallclock_dependence() -> None:
    import inspect

    src = inspect.getsource(be)
    assert "datetime.now" not in src and "date.today" not in src
