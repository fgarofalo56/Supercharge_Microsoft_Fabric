"""Tests for the synthetic VA workforce / HR generator."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import VA_BUILDERS, _dims
from generators.va import workforce_hr as wf

N = 6_000


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return wf.build(None, 42, N)


def test_registry_attrs():
    assert wf.KEY == "va_workforce"
    assert all(s.startswith("bronze_va_workforce_") for s in wf.STEMS)
    assert 0 < wf.DEFAULT_COUNT <= 500_000
    assert "va_workforce" in VA_BUILDERS


def test_keys_match_stems(frames):
    assert sorted(frames) == sorted(wf.STEMS)


def test_deterministic(frames):
    again = wf.build(None, 42, N)
    for stem in wf.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    other = wf.build(None, 7, N)
    assert not frames["bronze_va_workforce_employees"].equals(
        other["bronze_va_workforce_employees"]
    )


def test_does_not_write_files(tmp_path):
    wf.build(tmp_path, 42, 500)
    assert list(tmp_path.iterdir()) == []


def test_employee_schema_and_count(frames):
    emp = frames["bronze_va_workforce_employees"]
    assert len(emp) == N
    assert emp["employee_id"].is_unique
    assert set(emp["occupation"]) == set(wf.OCCUPATIONS)
    assert emp["grade_band"].isin(wf.GRADE_BANDS).all()
    assert set(emp["is_veteran"]) <= {0, 1}
    fac = _dims.facilities(42)
    assert emp["facility_id"].isin(fac["facility_id"]).all()


def test_separations_follow_hire_and_stay_in_window(frames):
    emp = frames["bronze_va_workforce_employees"]
    sep = emp[emp["separation_date"].notna()]
    assert len(sep) > 0
    assert (
        pd.to_datetime(sep["separation_date"]) >= pd.to_datetime(sep["hire_date"])
    ).all()
    assert pd.to_datetime(sep["separation_date"]).max() <= pd.Timestamp(_dims.FY_END)
    assert sep["separation_reason"].isin(wf.SEPARATION_REASONS).all()
    active = emp[emp["separation_date"].isna()]
    assert active["separation_reason"].isna().all()


def test_clinical_attrition_higher_than_admin(frames):
    emp = frames["bronze_va_workforce_employees"]
    rate = emp["separation_date"].notna().groupby(emp["occupation"]).mean()
    assert rate["Mental Health Clinician"] > rate["Administrative"]
    assert rate["Registered Nurse"] > rate["Administrative"]


def test_vacancies_consistent_and_rising_for_clinical(frames):
    vac = frames["bronze_va_workforce_vacancies"]
    assert (vac["filled_positions"] <= vac["authorized_positions"]).all()
    assert (vac["filled_positions"] >= 0).all()
    assert vac["quarter_start"].nunique() == wf.N_QUARTERS
    q = pd.to_datetime(vac["quarter_start"])
    assert q.min() >= pd.Timestamp(_dims.FY_START)
    assert q.max() <= pd.Timestamp(_dims.FY_END)
    nurse = vac[vac["occupation"] == "Registered Nurse"]
    by_q = nurse.groupby("quarter_start")[
        ["authorized_positions", "filled_positions"]
    ].sum()
    rate = 1 - by_q["filled_positions"] / by_q["authorized_positions"]
    assert rate.iloc[-1] > rate.iloc[0]
    admin = vac[vac["occupation"] == "Administrative"]
    a = admin[["authorized_positions", "filled_positions"]].sum()
    n = nurse[["authorized_positions", "filled_positions"]].sum()
    assert (
        1 - n["filled_positions"] / n["authorized_positions"]
        > 1 - a["filled_positions"] / a["authorized_positions"]
    )
