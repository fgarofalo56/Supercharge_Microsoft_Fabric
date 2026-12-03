"""Tests for the VA community care generator (synthetic)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from generators.va import _dims
from generators.va import community_care as cc

FAC = "bronze_va_ccare_facilities"
PROV = "bronze_va_ccare_providers"
REF = "bronze_va_ccare_referrals"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return cc.build(None, 42, 20_000)


def test_registry_contract():
    assert cc.KEY == "va_ccare"
    assert cc.STEMS == [FAC, PROV, REF]
    assert 0 < cc.DEFAULT_COUNT <= 500_000


def test_deterministic(frames):
    again = cc.build(None, 42, 20_000)
    for stem in cc.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    assert not frames[REF].equals(cc.build(None, 7, 20_000)[REF])


def test_build_returns_exact_stems_and_writes_nothing(tmp_path):
    out = cc.build(tmp_path, 1, 500)
    assert set(out) == set(cc.STEMS)
    assert list(tmp_path.iterdir()) == []


def test_schema_and_keys(frames):
    assert list(frames[REF].columns) == cc.REFERRAL_COLUMNS
    assert frames[REF]["referral_id"].is_unique
    assert frames[PROV]["provider_id"].is_unique
    assert "slowness" not in frames[PROV].columns
    assert set(frames[REF]["facility_id"]) <= set(frames[FAC]["facility_id"])
    assert set(frames[REF]["provider_id"]) <= set(frames[PROV]["provider_id"])
    assert set(frames[PROV]["provider_network"]) == set(cc.PROVIDER_NETWORKS)


def test_dates_pinned_and_ordered(frames):
    r = frames[REF]
    ref = pd.to_datetime(r["referral_date"])
    assert ref.min() >= pd.Timestamp(_dims.FY_START)
    assert ref.max() <= pd.Timestamp(_dims.FY_END)
    appt = pd.to_datetime(r["appointment_date"])
    assert ((appt - ref).dt.days == r["days_referral_to_appt"]).all()
    assert (r["days_referral_to_appt"] >= 1).all()


def test_business_rules(frames):
    r = frames[REF]
    assert set(r["eligibility_reason"]) == set(cc.ELIGIBILITY_REASONS)
    assert set(r["claim_status"]) == set(cc.CLAIM_STATUSES)
    assert (r["episode_cost"] > 0).all()
    paid = r["claim_status"] == "Paid"
    assert r.loc[paid, "claim_paid_date"].notna().all()
    assert r.loc[~paid, "claim_paid_date"].isna().all()
    assert r.loc[~paid, "days_to_pay"].isna().all()
    assert (r["paid_within_30"] == (paid & (r["days_to_pay"] <= 30))).all()


def test_story_slow_network_and_falling_wait_share(frames):
    r = frames[REF].merge(frames[PROV], on="provider_id")
    by_net = r.groupby("provider_network")["days_referral_to_appt"].mean()
    assert by_net.idxmax() == "Cobalt Community Care"
    r["year"] = pd.to_datetime(r["referral_date"]).dt.year
    share = (r["eligibility_reason"] == "Wait Time").groupby(r["year"]).mean()
    assert share.loc[2026] < share.loc[2023]
    assert np.isfinite(share).all()


def test_count_cap_and_floor():
    assert len(cc.build(None, 1, 10)[REF]) == 10
    assert len(cc.build(None, 1, 0)[REF]) == 1
    assert cc.MAX_COUNT == 500_000
