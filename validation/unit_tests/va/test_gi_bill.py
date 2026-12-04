"""Tests for the synthetic VA GI Bill education generator."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import VA_BUILDERS, _dims
from generators.va import gi_bill as gb

N = 6_000


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return gb.build(None, 42, N)


@pytest.fixture(scope="module")
def merged(frames) -> pd.DataFrame:
    return frames["bronze_va_gibill_enrollments"].merge(
        frames["bronze_va_gibill_institutions"], on="institution_id"
    )


def test_registry_attrs():
    assert gb.KEY == "va_gibill"
    assert all(s.startswith("bronze_va_gibill_") for s in gb.STEMS)
    assert 0 < gb.DEFAULT_COUNT <= 500_000
    assert "va_gibill" in VA_BUILDERS


def test_keys_match_stems(frames):
    assert sorted(frames) == sorted(gb.STEMS)


def test_deterministic(frames):
    again = gb.build(None, 42, N)
    for stem in gb.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    other = gb.build(None, 7, N)
    assert not frames["bronze_va_gibill_enrollments"].equals(
        other["bronze_va_gibill_enrollments"]
    )


def test_does_not_write_files(tmp_path):
    gb.build(tmp_path, 42, 500)
    assert list(tmp_path.iterdir()) == []


def test_count_cap_and_schema(frames):
    enr = frames["bronze_va_gibill_enrollments"]
    inst = frames["bronze_va_gibill_institutions"]
    assert len(enr) == N
    assert enr["enrollment_id"].is_unique
    assert len(inst) == gb.INSTITUTION_COUNT
    assert set(inst["institution_type"]) == set(gb.INSTITUTION_TYPES)
    assert enr["institution_id"].isin(inst["institution_id"]).all()
    assert enr["benefit_chapter"].isin(gb.CHAPTERS).all()
    assert enr.notna().all().all()


def test_terms_pinned_to_fiscal_window(frames):
    starts = pd.to_datetime(frames["bronze_va_gibill_enrollments"]["term_start"])
    assert starts.min() >= pd.Timestamp(_dims.FY_START)
    assert starts.max() <= pd.Timestamp(_dims.FY_END)
    assert starts.nunique() == gb.N_TERMS


def test_payment_rules(merged):
    assert (merged["tuition_payment"] >= 0).all()
    assert (merged["housing_payment"] >= 0).all()
    assert (
        merged.loc[merged["institution_type"] == "Apprenticeship", "tuition_payment"]
        == 0
    ).all()
    assert merged["entitlement_months_remaining"].between(0, 48).all()


def test_one_chapter_and_institution_per_student(merged):
    per = merged.groupby("veteran_id")[["benefit_chapter", "institution_id"]].nunique()
    assert (per == 1).all().all()


def test_outcome_rules(merged):
    assert set(merged["term_outcome"]) <= {"Completed Term", "Withdrawn", "In Progress"}
    # a withdrawn term is a student's last one
    wd = merged[merged["term_outcome"] == "Withdrawn"]
    assert (wd["persisted_next_term"] == 0).all()
    last_term = merged["term_start"].max()
    assert (
        merged.loc[merged["term_start"] == last_term, "persisted_next_term"] == 0
    ).all()


def test_for_profit_completes_less_than_public(merged):
    fin = merged[merged["term_outcome"] != "In Progress"]
    rate = (
        (fin["term_outcome"] == "Completed Term")
        .groupby(fin["institution_type"])
        .mean()
    )
    assert rate["For-Profit"] < rate["Public"]


def test_online_grows_over_time(merged):
    online = (
        merged[merged["institution_type"] == "Online"]
        .groupby("term_start")["veteran_id"]
        .nunique()
    )
    assert online.iloc[-4:].mean() > online.iloc[:4].mean()
