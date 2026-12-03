"""Tests for the VA memorial benefits generator (synthetic)."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import memorial_benefits as mb

TGT = "bronze_va_memorial_targets"
REQ = "bronze_va_memorial_requests"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return mb.build(None, 42, 20_000)


def test_registry_contract():
    assert mb.KEY == "va_memorial"
    assert mb.STEMS == [TGT, REQ]
    assert 0 < mb.DEFAULT_COUNT <= 500_000


def test_deterministic(frames):
    again = mb.build(None, 42, 20_000)
    for stem in mb.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    assert not frames[REQ].equals(mb.build(None, 7, 20_000)[REQ])


def test_writes_nothing(tmp_path):
    out = mb.build(tmp_path, 1, 300)
    assert set(out) == set(mb.STEMS)
    assert list(tmp_path.iterdir()) == []


def test_schema_and_dates(frames):
    r = frames[REQ]
    assert list(r.columns) == mb.REQUEST_COLUMNS
    assert list(frames[TGT].columns) == mb.TARGET_COLUMNS
    assert r["request_id"].is_unique
    assert set(r["request_type"]) == set(mb.REQUEST_TYPES)
    d = pd.to_datetime(r["request_date"])
    assert d.min() >= pd.Timestamp(_dims.FY_START)
    assert d.max() <= pd.Timestamp(_dims.FY_END)


def test_business_rules(frames):
    r = frames[REQ].merge(frames[TGT], on="request_type")
    pend = r["outcome"] == "Pending"
    assert r.loc[pend, "decision_date"].isna().all()
    assert not r.loc[pend, "within_target"].any()
    done = ~pend
    assert (
        r.loc[done, "within_target"]
        == (r.loc[done, "days_to_complete"] <= r.loc[done, "target_days"])
    ).all()
    allowance = r["allowance_amount"].notna()
    assert (r.loc[allowance, "request_type"] == "Burial Allowance").all()
    assert (r.loc[allowance, "outcome"] == "Approved").all()


def test_story_types(frames):
    r = frames[REQ]
    days = r.groupby("request_type")["days_to_complete"].mean()
    assert days.idxmin() == "Memorial Certificate"
    assert r["request_type"].value_counts().idxmax() == "Memorial Certificate"
    done = r[r["outcome"] != "Pending"]
    met = done.groupby("request_type")["within_target"].mean()
    assert met.idxmin() == "Burial Allowance"


def test_count_cap_and_floor():
    assert len(mb.build(None, 1, 10)[REQ]) == 10
    assert len(mb.build(None, 1, 0)[REQ]) == 1
    assert mb.MAX_COUNT == 500_000
