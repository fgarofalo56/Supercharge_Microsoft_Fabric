"""Tests for the VA readiness and employment generator (synthetic)."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import vre

CNS = "bronze_va_vre_counselors"
APP = "bronze_va_vre_applicants"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return vre.build(None, 42, 20_000)


def test_registry_contract():
    assert vre.KEY == "va_vre"
    assert vre.STEMS == [CNS, APP]
    assert 0 < vre.DEFAULT_COUNT <= 500_000


def test_deterministic(frames):
    again = vre.build(None, 42, 20_000)
    for stem in vre.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    assert not frames[APP].equals(vre.build(None, 7, 20_000)[APP])


def test_writes_nothing(tmp_path):
    out = vre.build(tmp_path, 1, 300)
    assert set(out) == set(vre.STEMS)
    assert list(tmp_path.iterdir()) == []


def test_schema_and_dates(frames):
    a = frames[APP]
    assert list(a.columns) == vre.APPLICANT_COLUMNS
    assert list(frames[CNS].columns) == vre.COUNSELOR_COLUMNS
    assert a["applicant_id"].is_unique
    assert set(a["counselor_id"]) <= set(frames[CNS]["counselor_id"])
    d = pd.to_datetime(a["application_date"])
    assert d.min() >= pd.Timestamp(_dims.FY_START)
    assert d.max() <= pd.Timestamp(_dims.FY_END)
    assert set(a["case_status"]) == set(vre.CASE_STATUSES)


def test_business_rules(frames):
    a = frames[APP]
    pend = a["case_status"] == "Pending Decision"
    assert a.loc[pend, "decision_date"].isna().all()
    assert a.loc[~pend, "decision_date"].notna().all()
    assert (a.loc[~pend, "days_to_decision"] >= 1).all()
    # Employed implies rehabilitated.
    assert (a.loc[a["employed"], "case_status"] == "Rehabilitated").all()
    assert (pd.to_datetime(a.loc[~pend, "decision_date"]) <= _dims.FY_END).all()


def test_story_caseload_skew_and_entitlement(frames):
    a = frames[APP]
    load = a["counselor_id"].value_counts()
    assert load.max() > 2 * load.median()
    decided = a[a["case_status"] != "Pending Decision"]
    share = (decided["case_status"] != "Not Entitled").mean()
    assert 0.65 < share < 0.82


def test_count_cap_and_floor():
    assert len(vre.build(None, 1, 10)[APP]) == 10
    assert len(vre.build(None, 1, 0)[APP]) == 1
    assert vre.MAX_COUNT == 500_000
