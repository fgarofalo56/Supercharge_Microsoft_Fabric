"""Tests for the VA PACT Act toxic-exposure generator."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims, pact_act

N = 4000


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return pact_act.build(None, 42, N)


def test_module_contract():
    assert pact_act.KEY == "va_pact"
    assert pact_act.DEFAULT_COUNT <= 500_000
    assert all(s.startswith("bronze_va_pact_") for s in pact_act.STEMS)
    assert not pact_act.REQUIRES_ENV


def test_keys_and_determinism(frames):
    assert list(frames) == pact_act.STEMS
    again = pact_act.build(None, 42, N)
    for stem in pact_act.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    other = pact_act.build(None, 7, N)
    assert not frames[pact_act.STEMS[1]].equals(other[pact_act.STEMS[1]])


def test_schema(frames):
    scr = frames["bronze_va_pact_screenings"]
    assert list(scr.columns) == [
        "screening_id",
        "veteran_id",
        "facility_id",
        "screening_date",
        "service_era",
        "exposure_type",
        "screen_positive",
        "followup_completed",
        "followup_days",
    ]
    assert scr["screening_id"].is_unique
    assert scr["screen_positive"].dtype == bool
    clm = frames["bronze_va_pact_claims"]
    assert clm["claim_id"].is_unique
    assert set(clm["decision"]) <= {"Granted", "Denied", "Pending"}
    fac = frames["bronze_va_pact_facilities"]
    assert set(scr["facility_id"]) <= set(fac["facility_id"])


def test_dates_pinned_to_fiscal_window(frames):
    scr = frames["bronze_va_pact_screenings"]
    assert scr["screening_date"].min() >= _dims.FY_START
    assert scr["screening_date"].max() <= _dims.FY_END
    clm = frames["bronze_va_pact_claims"]
    assert clm["claim_date"].max() <= _dims.FY_END


def test_followup_only_for_positive_screens(frames):
    scr = frames["bronze_va_pact_screenings"]
    assert not scr.loc[~scr["screen_positive"], "followup_completed"].any()
    assert (scr.loc[~scr["screen_positive"], "exposure_type"] == "None").all()
    assert (scr.loc[scr["screen_positive"], "exposure_type"] != "None").all()
    done = scr[scr["followup_completed"]]
    assert done["followup_days"].notna().all()


def test_era_story(frames):
    scr = frames["bronze_va_pact_screenings"]
    rate = scr.groupby("service_era")["screen_positive"].mean()
    assert rate["Post-9/11"] > rate["Korea"] + 0.2
    assert rate["Vietnam"] > rate["Peacetime"] + 0.2
    pos = scr[scr["screen_positive"]]
    top = pos.groupby("service_era")["exposure_type"].agg(
        lambda s: s.value_counts().idxmax()
    )
    assert top["Post-9/11"] == "Burn pits / airborne hazards"
    assert top["Vietnam"] == "Herbicide (Agent Orange-style)"


def test_claims_link_to_screenings_and_followup_lifts_filing(frames):
    scr = frames["bronze_va_pact_screenings"]
    clm = frames["bronze_va_pact_claims"]
    assert set(clm["screening_id"]) <= set(scr["screening_id"])
    pos = scr[scr["screen_positive"]].copy()
    pos["filed"] = pos["screening_id"].isin(clm["screening_id"])
    by_followup = pos.groupby("followup_completed")["filed"].mean()
    assert by_followup[True] > by_followup[False]
    granted = (clm["decision"] == "Granted").sum()
    decided = clm["decision"].isin(["Granted", "Denied"]).sum()
    assert 0.5 < granted / decided < 0.95
    pending = clm[clm["decision"] == "Pending"]
    assert pending["decision_date"].isna().all()


def test_count_cap_and_scaling():
    small = pact_act.build(None, 42, 50)
    assert len(small["bronze_va_pact_screenings"]) == 50
    assert pact_act.DEFAULT_COUNT <= 500_000
