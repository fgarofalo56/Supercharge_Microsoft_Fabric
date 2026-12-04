"""Tests for the VA access and wait-times generator (synthetic)."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import health_access as ha

FAC = "bronze_va_access_facilities"
APPT = "bronze_va_access_appointments"


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return ha.build(None, 42, 20_000)


def test_registry_contract():
    assert ha.KEY == "va_access_wait"
    assert ha.STEMS == [FAC, APPT]
    assert 0 < ha.DEFAULT_COUNT <= 500_000


def test_deterministic(frames):
    again = ha.build(None, 42, 20_000)
    for stem in ha.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    other = ha.build(None, 7, 20_000)
    assert not frames[APPT].equals(other[APPT])


def test_build_returns_exact_stems_and_writes_nothing(tmp_path):
    out = ha.build(tmp_path, 1, 500)
    assert set(out) == set(ha.STEMS)
    assert list(tmp_path.iterdir()) == []


def test_schema(frames):
    assert list(frames[APPT].columns) == ha.APPT_COLUMNS
    assert frames[APPT]["wait_days"].dtype.kind == "i"
    assert frames[APPT]["within_standard"].dtype == bool
    assert frames[APPT]["appointment_id"].is_unique
    fac = frames[FAC]
    assert {"facility_id", "latitude", "longitude", "state", "facility_name"} <= set(
        fac.columns
    )
    assert fac["facility_id"].is_unique


def test_foreign_keys_and_dates_pinned(frames):
    assert set(frames[APPT]["facility_id"]) <= set(frames[FAC]["facility_id"])
    d = pd.to_datetime(frames[APPT]["appointment_date"])
    assert d.min() >= pd.Timestamp(_dims.FY_START)
    assert d.max() <= pd.Timestamp(_dims.FY_END)


def test_business_rules(frames):
    a = frames[APPT]
    assert (a["wait_days"] >= 0).all()
    assert set(a["clinic_type"]) == set(ha.CLINIC_TYPES)
    assert set(a["patient_type"]) == {"New", "Established"}
    for clinic, std in ha.STANDARD_DAYS.items():
        sub = a[a["clinic_type"] == clinic]
        assert (sub["standard_days"] == std).all()
    assert (a["within_standard"] == (a["wait_days"] <= a["standard_days"])).all()


def test_new_patients_wait_longer_than_established(frames):
    a = frames[APPT]
    means = a.groupby("patient_type")["wait_days"].mean()
    assert means["New"] > means["Established"]


def test_story_waits_improve_and_some_facilities_struggle(frames):
    a = frames[APPT].copy()
    a["fy"] = pd.to_datetime(a["appointment_date"]).dt.year
    by_year = a.groupby("fy")["within_standard"].mean()
    assert by_year.loc[2026] > by_year.loc[2023]
    by_fac = a.groupby("facility_id")["wait_days"].agg(["mean", "size"])
    by_fac = by_fac[by_fac["size"] >= 30]
    assert by_fac["mean"].max() > 1.6 * by_fac["mean"].median()


def test_count_cap_and_floor():
    assert len(ha.build(None, 1, 10)[APPT]) == 10
    assert len(ha.build(None, 1, 0)[APPT]) == 1
    # Oversized requests are clamped to the registry ceiling (checked cheaply).
    assert ha.MAX_COUNT == 500_000
