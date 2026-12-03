"""Tests for the VA gravesite locator generator (synthetic)."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import gravesite_locator as gl

REC = "bronze_va_gravesite_records"
SRC = "bronze_va_gravesite_searches"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return gl.build(None, 42, 20_000)


def test_registry_contract():
    assert gl.KEY == "va_gravesite"
    assert gl.STEMS == [REC, SRC]
    assert 0 < gl.DEFAULT_COUNT <= 500_000


def test_deterministic(frames):
    again = gl.build(None, 42, 20_000)
    for stem in gl.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    assert not frames[SRC].equals(gl.build(None, 7, 20_000)[SRC])


def test_writes_nothing(tmp_path):
    out = gl.build(tmp_path, 1, 300)
    assert set(out) == set(gl.STEMS)
    assert list(tmp_path.iterdir()) == []


def test_schema_and_dates(frames):
    r, s = frames[REC], frames[SRC]
    assert list(r.columns) == gl.RECORD_COLUMNS
    assert list(s.columns) == gl.SEARCH_COLUMNS
    assert r["gravesite_id"].is_unique
    assert s["search_id"].is_unique
    assert set(s["cemetery_id"]) <= set(r["cemetery_id"])
    d = pd.to_datetime(s["search_date"])
    assert d.min() >= pd.Timestamp(_dims.FY_START)
    assert d.max() <= pd.Timestamp(_dims.FY_END)
    assert set(s["channel"]) == set(gl.CHANNELS)


def test_business_rules(frames):
    r, s = frames[REC], frames[SRC]
    found = s["found"]
    assert (s.loc[found, "results_count"] >= 1).all()
    assert (s.loc[~found, "results_count"] == 0).all()
    assert s.loc[~found, "matched_gravesite_id"].isna().all()
    m = s[found].merge(
        r[["gravesite_id", "cemetery_id"]],
        left_on="matched_gravesite_id",
        right_on="gravesite_id",
        suffixes=("", "_g"),
    )
    assert len(m) == int(found.sum())
    assert (m["cemetery_id"] == m["cemetery_id_g"]).all()


def test_story_channels_and_seasonality(frames):
    s = frames[SRC]
    rate = s.groupby("channel")["found"].mean()
    assert rate["Phone"] > rate["Web"]
    month = pd.to_datetime(s["search_date"]).dt.month.value_counts()
    assert month.loc[[5, 11]].min() > month.drop([5, 11]).median()
    top = s["cemetery_id"].value_counts()
    assert top.iloc[:8].sum() > 0.3 * len(s)


def test_count_cap_and_floor():
    assert len(gl.build(None, 1, 10)[SRC]) == 10
    assert len(gl.build(None, 1, 0)[SRC]) == 1
    assert gl.MAX_COUNT == 500_000
