"""Tests for the synthetic improper-payment review generator."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import VA_BUILDERS, _dims
from generators.va import oig_improper_payments as oig

N = 20_000


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return oig.build(None, 42, N)


@pytest.fixture(scope="module")
def merged(frames) -> pd.DataFrame:
    return frames["bronze_va_oig_reviews"].merge(
        frames["bronze_va_oig_payments"], on="payment_id"
    )


def test_registry_attrs():
    assert oig.KEY == "va_oig"
    assert all(s.startswith("bronze_va_oig_") for s in oig.STEMS)
    assert 0 < oig.DEFAULT_COUNT <= 500_000
    assert "va_oig" in VA_BUILDERS


def test_keys_match_stems(frames):
    assert sorted(frames) == sorted(oig.STEMS)


def test_deterministic(frames):
    again = oig.build(None, 42, N)
    for stem in oig.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    other = oig.build(None, 7, N)
    assert not frames["bronze_va_oig_payments"].equals(other["bronze_va_oig_payments"])


def test_does_not_write_files(tmp_path):
    oig.build(tmp_path, 42, 500)
    assert list(tmp_path.iterdir()) == []


def test_schema_and_integrity(frames):
    p = frames["bronze_va_oig_payments"]
    r = frames["bronze_va_oig_reviews"]
    assert len(p) == N
    assert p["payment_id"].is_unique
    assert r["review_id"].is_unique
    assert r["payment_id"].is_unique  # at most one review per payment
    assert r["payment_id"].isin(p["payment_id"]).all()
    assert p["program"].isin(oig.PROGRAMS).all()
    assert (p["amount"] >= 0).all()
    assert p["risk_score"].between(0, 100).all()
    assert set(p["risk_band"]) == set(oig.RISK_BANDS)
    dates = pd.to_datetime(p["payment_date"])
    assert dates.min() >= pd.Timestamp(_dims.FY_START)
    assert dates.max() <= pd.Timestamp(_dims.FY_END)
    assert pd.to_datetime(r["review_date"]).max() <= pd.Timestamp(_dims.FY_END)


def test_payee_refs_are_opaque(frames):
    refs = frames["bronze_va_oig_payments"]["payee_ref"]
    assert refs.str.fullmatch(r"P\d{8}").all()


def test_review_rules(frames, merged):
    r = frames["bronze_va_oig_reviews"]
    assert set(r["is_improper"]) <= {0, 1}
    ok = r[r["is_improper"] == 0]
    assert (ok["error_type"] == "None").all()
    assert (ok["error_amount"] == 0).all()
    bad = r[r["is_improper"] == 1]
    assert bad["error_type"].isin(oig.ERROR_TYPES).all()
    assert (bad["error_amount"] >= 0).all()
    # an error never exceeds the payment it describes
    assert (merged["error_amount"] <= merged["amount"] + 0.01).all()
    # about a third of payments are reviewed, high risk more than low
    cover = len(r) / N
    assert 0.2 < cover < 0.5


def test_risk_band_concentrates_errors(merged):
    rate = merged.groupby("risk_band")["is_improper"].mean()
    assert rate["High"] > rate["Medium"] > rate["Low"]


def test_community_care_highest_pension_lowest(merged):
    rate = merged.groupby("program")["is_improper"].mean()
    assert rate.idxmax() == "Community Care Claims"
    assert rate["Pension"] < rate["Community Care Claims"]


def test_duplicates_cluster_in_one_window(merged):
    dups = merged[merged["error_type"] == "Duplicate Payment"].copy()
    month = (
        pd.to_datetime(dups["payment_date"]).dt.year * 12
        + pd.to_datetime(dups["payment_date"]).dt.month
    )
    start = pd.Timestamp(_dims.FY_START)
    idx = month - (start.year * 12 + start.month)
    in_window = idx.between(oig.DUP_QUARTER[0], oig.DUP_QUARTER[1]).mean()
    assert in_window > 0.2  # 3 of 36 months would be ~8% if uniform
