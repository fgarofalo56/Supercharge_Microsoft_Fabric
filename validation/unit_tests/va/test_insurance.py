"""Tests for the VA insurance generator (synthetic)."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import insurance as ins

POL = "bronze_va_insurance_policies"
CLM = "bronze_va_insurance_claims"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return ins.build(None, 42, 30_000)


def test_registry_contract():
    assert ins.KEY == "va_insurance"
    assert ins.STEMS == [POL, CLM]
    assert 0 < ins.DEFAULT_COUNT <= 500_000


def test_deterministic(frames):
    again = ins.build(None, 42, 30_000)
    for stem in ins.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    assert not frames[POL].equals(ins.build(None, 7, 30_000)[POL])


def test_writes_nothing(tmp_path):
    out = ins.build(tmp_path, 1, 300)
    assert set(out) == set(ins.STEMS)
    assert list(tmp_path.iterdir()) == []


def test_schema_and_dates(frames):
    p, c = frames[POL], frames[CLM]
    assert list(p.columns) == ins.POLICY_COLUMNS
    assert list(c.columns) == ins.CLAIM_COLUMNS
    assert p["policy_id"].is_unique
    assert set(c["policy_id"]) <= set(p["policy_id"])
    assert pd.to_datetime(p["issue_date"]).max() <= pd.Timestamp(_dims.FY_END)
    cd = pd.to_datetime(c["claim_date"])
    assert cd.min() >= pd.Timestamp(_dims.FY_START)
    assert cd.max() <= pd.Timestamp(_dims.FY_END)


def test_business_rules(frames):
    p, c = frames[POL], frames[CLM]
    paid = c["claim_status"] == "Paid"
    assert c.loc[paid, "paid_date"].notna().all()
    assert c.loc[~paid, "paid_date"].isna().all()
    assert (pd.to_datetime(c.loc[paid, "paid_date"]) <= _dims.FY_END).all()
    merged = c[paid].merge(p, on="policy_id")
    assert (merged["amount_paid"] == merged["coverage_amount"]).all()
    assert (merged["policy_status"] == "Claim Paid").all()
    assert set(p["policy_status"]) == set(ins.POLICY_STATUSES)
    # A claim is filed after the policy was issued.
    both = c.merge(p[["policy_id", "issue_date"]], on="policy_id")
    assert (
        pd.to_datetime(both["claim_date"]) > pd.to_datetime(both["issue_date"])
    ).all()


def test_story_service_disabled_slowest(frames):
    c = frames[CLM]
    days = c.groupby("product")["days_to_pay"].mean()
    assert days.idxmax() == "Service-Disabled Life"


def test_count_cap_and_floor():
    assert len(ins.build(None, 1, 10)[POL]) == 10
    assert len(ins.build(None, 1, 0)[POL]) == 1
    assert ins.MAX_COUNT == 500_000
