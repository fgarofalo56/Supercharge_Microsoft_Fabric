"""Tests for the VA appeals generator (synthetic)."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import appeals as ap

DEC = "bronze_va_appeals_decisions"
INV = "bronze_va_appeals_inventory"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return ap.build(None, 42, 10_000)


def test_registry_contract():
    assert ap.KEY == "va_appeals"
    assert ap.STEMS == [DEC, INV]
    assert 0 < ap.DEFAULT_COUNT <= 500_000


def test_deterministic(frames):
    again = ap.build(None, 42, 10_000)
    for stem in ap.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    assert not frames[DEC].equals(ap.build(None, 7, 10_000)[DEC])


def test_writes_nothing(tmp_path):
    out = ap.build(tmp_path, 1, 200)
    assert set(out) == set(ap.STEMS)
    assert list(tmp_path.iterdir()) == []


def test_schema_and_dates(frames):
    d = frames[DEC]
    assert list(d.columns) == ap.DECISION_COLUMNS
    assert list(frames[INV].columns) == ap.INVENTORY_COLUMNS
    assert d["appeal_id"].is_unique
    recv = pd.to_datetime(d["received_date"])
    assert recv.min() >= pd.Timestamp(_dims.FY_START)
    assert recv.max() <= pd.Timestamp(_dims.FY_END)
    assert set(d["lane"]) == set(ap.LANES)


def test_business_rules(frames):
    d = frames[DEC]
    decided = d["status"] == "Decided"
    assert d.loc[~decided, "decision_date"].isna().all()
    assert d.loc[~decided, "outcome"].eq("Pending").all()
    assert set(d.loc[decided, "outcome"]) == set(ap.OUTCOMES)
    gap = pd.to_datetime(d.loc[decided, "decision_date"]) - pd.to_datetime(
        d.loc[decided, "received_date"]
    )
    assert (gap.dt.days == d.loc[decided, "days_to_decision"]).all()
    assert (pd.to_datetime(d.loc[decided, "decision_date"]) <= _dims.FY_END).all()


def test_story_board_slowest_and_most_remands(frames):
    d = frames[DEC]
    days = d.groupby("lane")["days_to_decision"].mean()
    assert days.idxmax() == "Board Appeal"
    done = d[d["status"] == "Decided"]
    remand = (done["outcome"] == "Remand").groupby(done["lane"]).mean()
    assert remand.idxmax() == "Board Appeal"
    inv = frames[INV]
    assert (inv["pending_count"] >= 0).all()
    assert len(inv) == 36 * len(ap.LANES)


def test_count_cap_and_floor():
    assert len(ap.build(None, 1, 10)[DEC]) == 10
    assert len(ap.build(None, 1, 0)[DEC]) == 1
    assert ap.MAX_COUNT == 500_000
