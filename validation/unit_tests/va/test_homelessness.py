"""Tests for the VA homelessness / HUD-VASH-style generator."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims, homelessness

N = 4000


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return homelessness.build(None, 42, N)


def test_module_contract():
    assert homelessness.KEY == "va_homeless"
    assert homelessness.DEFAULT_COUNT <= 500_000
    assert all(s.startswith("bronze_va_homeless_") for s in homelessness.STEMS)


def test_keys_and_determinism(frames):
    assert list(frames) == homelessness.STEMS
    again = homelessness.build(None, 42, N)
    for stem in homelessness.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    other = homelessness.build(None, 9, N)
    assert not frames[homelessness.STEMS[3]].equals(other[homelessness.STEMS[3]])


def test_schema(frames):
    ref = frames["bronze_va_homeless_referrals"]
    assert list(ref.columns) == [
        "referral_id",
        "veteran_id",
        "facility_id",
        "referral_date",
        "placement_date",
        "housed",
        "days_to_housing",
        "housing_type",
        "retention_eligible",
        "retained_12m",
        "returned_to_homelessness",
        "outreach_contacts",
    ]
    assert ref["referral_id"].is_unique
    vou = frames["bronze_va_homeless_vouchers"]
    assert not vou.duplicated(["facility_id", "month"]).any()
    assert set(vou["facility_id"]) <= set(
        frames["bronze_va_homeless_facilities"]["facility_id"]
    )


def test_vouchers_never_exceed_allocation(frames):
    vou = frames["bronze_va_homeless_vouchers"]
    assert (vou["vouchers_utilized"] <= vou["vouchers_allocated"]).all()
    assert (vou["vouchers_utilized"] >= 0).all()
    assert vou["month"].min() >= _dims.FY_START
    assert vou["month"].max() <= _dims.FY_END


def test_referral_business_rules(frames):
    ref = frames["bronze_va_homeless_referrals"]
    housed = ref[ref["housed"]]
    assert housed["placement_date"].notna().all()
    assert housed["placement_date"].max() <= _dims.FY_END
    assert (housed["placement_date"] >= housed["referral_date"]).all()
    assert ref.loc[~ref["housed"], "placement_date"].isna().all()
    # retention is only measurable 12 months after placement, and only for housed
    assert ref.loc[~ref["housed"], "retention_eligible"].sum() == 0
    elig = ref[ref["retention_eligible"]]
    assert elig["placement_date"].max() <= "2025-09-30"
    assert not (ref["retained_12m"] & ~ref["retention_eligible"]).any()
    assert not (ref["retained_12m"] & ref["returned_to_homelessness"]).any()
    assert (ref["outreach_contacts"] >= 1).all()


def test_strained_networks_story(frames):
    fac = frames["bronze_va_homeless_facilities"].set_index("facility_id")["network_id"]
    ref = frames["bronze_va_homeless_referrals"].copy()
    ref["network_id"] = ref["facility_id"].map(fac)
    ref["strained"] = ref["network_id"].isin(homelessness.STRAINED_NETWORKS)
    housed = ref[ref["housed"]]
    days = housed.groupby("strained")["days_to_housing"].median()
    assert days[True] > days[False] * 1.5
    elig = ref[ref["retention_eligible"]]
    retention = elig.groupby("strained")["retained_12m"].mean()
    assert retention[False] > retention[True] + 0.05
    vou = frames["bronze_va_homeless_vouchers"].copy()
    vou["strained"] = vou["facility_id"].map(fac).isin(homelessness.STRAINED_NETWORKS)
    util = vou.groupby("strained")[["vouchers_utilized", "vouchers_allocated"]].sum()
    rate = util["vouchers_utilized"] / util["vouchers_allocated"]
    assert rate[False] > rate[True] + 0.1


def test_count_cap_and_scaling():
    small = homelessness.build(None, 42, 100)
    assert len(small["bronze_va_homeless_referrals"]) == 100
    assert homelessness.DEFAULT_COUNT <= 500_000
