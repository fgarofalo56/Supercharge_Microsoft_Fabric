"""Tests for the synthetic VA disability-claims generator."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import VA_BUILDERS, _dims
from generators.va import disability_claims as dc

N = 6_000


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return dc.build(None, 42, N)


@pytest.fixture(scope="module")
def claims(frames) -> pd.DataFrame:
    return frames["bronze_va_claims_claims"]


def test_registry_attrs():
    assert dc.KEY == "va_claims"
    assert all(s.startswith("bronze_va_claims_") for s in dc.STEMS)
    assert 0 < dc.DEFAULT_COUNT <= 500_000
    assert "va_claims" in VA_BUILDERS


def test_keys_match_stems(frames):
    assert sorted(frames) == sorted(dc.STEMS)


def test_deterministic(frames):
    again = dc.build(None, 42, N)
    for stem in dc.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    other = dc.build(None, 7, N)
    assert not frames["bronze_va_claims_claims"].equals(
        other["bronze_va_claims_claims"]
    )


def test_does_not_write_files(tmp_path):
    dc.build(tmp_path, 42, 500)
    assert list(tmp_path.iterdir()) == []


def test_count_and_schema(claims, frames):
    assert len(claims) == N
    assert claims["claim_id"].is_unique
    assert list(claims.columns) == [
        "claim_id", "veteran_id", "center_id", "state", "claim_type",
        "priority_group", "conditions_claimed", "received_date",
        "completed_date", "days_to_complete", "rating_decision",
        "combined_rating_band",
    ]  # fmt: skip
    assert len(frames["bronze_va_claims_centers"]) == dc.CENTER_COUNT
    assert (
        claims["center_id"].isin(frames["bronze_va_claims_centers"]["center_id"]).all()
    )


def test_dates_pinned_to_fiscal_window(claims):
    received = pd.to_datetime(claims["received_date"])
    assert received.min() >= pd.Timestamp(_dims.FY_START)
    assert received.max() <= pd.Timestamp(_dims.FY_END)
    done = claims.dropna(subset=["completed_date"])
    assert pd.to_datetime(done["completed_date"]).max() <= pd.Timestamp(_dims.FY_END)


def test_completion_consistency(claims):
    done = claims["completed_date"].notna()
    assert (claims.loc[done, "days_to_complete"] > 0).all()
    assert (claims.loc[~done, "days_to_complete"] == -1).all()
    assert claims.loc[done, "rating_decision"].isin(dc.DECISIONS).all()
    assert claims.loc[~done, "rating_decision"].isna().all()
    span = (
        pd.to_datetime(claims.loc[done, "completed_date"])
        - pd.to_datetime(claims.loc[done, "received_date"])
    ).dt.days
    assert (span == claims.loc[done, "days_to_complete"]).all()


def test_rating_rules(claims):
    done = claims[claims["completed_date"].notna()]
    assert (
        done.loc[done["rating_decision"] == "Deny", "combined_rating_band"] == "none"
    ).all()
    granted = done[done["rating_decision"] != "Deny"]
    assert granted["combined_rating_band"].isin(dc.RATING_BANDS).all()
    assert granted["conditions_claimed"].between(1, 14).all()


def test_priority_groups_are_faster(claims):
    done = claims[claims["completed_date"].notna()]
    mean = done.groupby("priority_group")["days_to_complete"].mean()
    assert mean["Terminally Ill"] < mean["Standard"]
    assert mean["Homeless"] < mean["Standard"]


def test_outlier_centers_are_slower(claims):
    done = claims[claims["completed_date"].notna()]
    mean = done.groupby("center_id")["days_to_complete"].mean()
    slow = [f"C{i + 1:02d}" for i in dc.OUTLIER_CENTERS]
    rest = mean.drop(slow)
    assert mean[slow].min() > rest.median()


def test_backlog_peaks_then_recedes():
    big = dc.build(None, 42, 30_000)["bronze_va_claims_claims"]
    r = pd.to_datetime(big["received_date"])
    c = pd.to_datetime(big["completed_date"])

    def backlog_share(month_end: str) -> float:
        me = pd.Timestamp(month_end)
        pending = (r <= me) & (c.isna() | (c > me))
        backlog = pending & ((me - r).dt.days > dc.BACKLOG_DAYS)
        return float(backlog.sum() / pending.sum())

    assert backlog_share("2024-09-30") > backlog_share("2026-03-31")
