"""Tests for the VA home loans generator (synthetic)."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import home_loans as hl

LOANS = "bronze_va_homeloan_loans"
DEFS = "bronze_va_homeloan_defaults"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return hl.build(None, 42, 20_000)


def test_registry_contract():
    assert hl.KEY == "va_homeloan"
    assert hl.STEMS == [LOANS, DEFS]
    assert 0 < hl.DEFAULT_COUNT <= 500_000


def test_deterministic(frames):
    again = hl.build(None, 42, 20_000)
    for stem in hl.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    assert not frames[LOANS].equals(hl.build(None, 7, 20_000)[LOANS])


def test_writes_nothing(tmp_path):
    out = hl.build(tmp_path, 1, 300)
    assert set(out) == set(hl.STEMS)
    assert list(tmp_path.iterdir()) == []


def test_schema_and_dates(frames):
    loans, defs = frames[LOANS], frames[DEFS]
    assert list(loans.columns) == hl.LOAN_COLUMNS
    assert list(defs.columns) == hl.DEFAULT_COLUMNS
    assert loans["loan_id"].is_unique
    assert set(defs["loan_id"]) <= set(loans["loan_id"])
    g = pd.to_datetime(loans["guaranty_date"])
    assert g.min() >= pd.Timestamp(_dims.FY_START)
    assert g.max() <= pd.Timestamp(_dims.FY_END)
    assert pd.to_datetime(defs["default_date"]).max() <= pd.Timestamp(_dims.FY_END)


def test_business_rules(frames):
    loans, defs = frames[LOANS], frames[DEFS]
    assert (loans.loc[loans["fee_exempt"], "funding_fee"] == 0).all()
    assert (loans.loc[~loans["fee_exempt"], "funding_fee"] > 0).all()
    assert (loans["appraisal_within_10"] == (loans["appraisal_days"] <= 10)).all()
    assert set(defs["outcome"]) == set(hl.OUTCOMES)
    assert (defs["foreclosure_avoided"] == (defs["outcome"] != "Foreclosure")).all()


def test_story_foreclosure_share_falls(frames):
    d = frames[DEFS].copy()
    d["year"] = pd.to_datetime(d["default_date"]).dt.year
    fc = (d["outcome"] == "Foreclosure").groupby(d["year"]).mean()
    assert fc.loc[2026] < fc.loc[2024]
    loans = frames[LOANS]
    assert loans["loan_purpose"].value_counts().idxmax() == "Purchase"


def test_count_cap_and_floor():
    assert len(hl.build(None, 1, 10)[LOANS]) == 10
    assert len(hl.build(None, 1, 0)[LOANS]) == 1
    assert hl.MAX_COUNT == 500_000
