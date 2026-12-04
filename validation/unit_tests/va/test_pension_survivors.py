"""Tests for the VA pension and survivors generator (synthetic)."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import pension_survivors as ps

CLM = "bronze_va_pension_claims"
PAY = "bronze_va_pension_payments"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return ps.build(None, 42, 20_000)


def test_registry_contract():
    assert ps.KEY == "va_pension"
    assert ps.STEMS == [CLM, PAY]
    assert 0 < ps.DEFAULT_COUNT <= 500_000


def test_deterministic(frames):
    again = ps.build(None, 42, 20_000)
    for stem in ps.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    assert not frames[CLM].equals(ps.build(None, 7, 20_000)[CLM])


def test_writes_nothing(tmp_path):
    out = ps.build(tmp_path, 1, 300)
    assert set(out) == set(ps.STEMS)
    assert list(tmp_path.iterdir()) == []


def test_schema_and_dates(frames):
    c = frames[CLM]
    assert list(c.columns) == ps.CLAIM_COLUMNS
    assert list(frames[PAY].columns) == ps.PAYMENT_COLUMNS
    assert c["claim_id"].is_unique
    recv = pd.to_datetime(c["received_date"])
    assert recv.min() >= pd.Timestamp(_dims.FY_START)
    assert recv.max() <= pd.Timestamp(_dims.FY_END)
    assert set(c["benefit_type"]) == set(ps.BENEFIT_TYPES)


def test_business_rules(frames):
    c = frames[CLM]
    granted = c["decision"] == "Granted"
    assert c.loc[granted, "monthly_amount"].gt(0).all()
    assert c.loc[~granted, "monthly_amount"].isna().all()
    pend = c["decision"] == "Pending"
    assert c.loc[pend, "decision_date"].isna().all()
    assert set(c.loc[c["benefit_type"] == "Veterans Pension", "beneficiary_type"]) == {
        "Veteran"
    }
    assert "Veteran" not in set(
        c.loc[c["benefit_type"] != "Veterans Pension", "beneficiary_type"]
    )


def test_payments_reconcile_and_grow(frames):
    p = frames[PAY]
    total = p.groupby("payment_month")["beneficiaries"].sum()
    assert total.is_monotonic_increasing
    last = p[p["payment_month"] == p["payment_month"].max()]
    c = frames[CLM]
    granted_paid = (c["decision"] == "Granted") & (
        pd.to_datetime(c["decision_date"]) < pd.Timestamp("2026-09-01")
    )
    assert last["beneficiaries"].sum() == granted_paid.sum()
    assert (p["total_paid"] > 0).all()


def test_story_dic_fastest(frames):
    days = frames[CLM].groupby("benefit_type")["days_to_decision"].mean()
    assert days.idxmin() == "Survivor Compensation"


def test_count_cap_and_floor():
    assert len(ps.build(None, 1, 10)[CLM]) == 10
    assert len(ps.build(None, 1, 0)[CLM]) == 1
    assert ps.MAX_COUNT == 500_000
