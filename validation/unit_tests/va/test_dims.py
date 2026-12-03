"""Tests for the shared synthetic VA dimensions."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import _dims


def test_disclaimer_verbatim() -> None:
    assert _dims.DISCLAIMER == (
        "Demo built with synthetic data. Not an official U.S. Department of "
        "Veterans Affairs system and not endorsed by VA."
    )


def test_facilities_deterministic() -> None:
    pd.testing.assert_frame_equal(_dims.facilities(7), _dims.facilities(7))


def test_facilities_differ_by_seed() -> None:
    a, b = _dims.facilities(1), _dims.facilities(2)
    assert not a["facility_name"].equals(b["facility_name"])


def test_facility_count_and_ids(facilities_df: pd.DataFrame) -> None:
    assert 165 <= _dims.FACILITY_COUNT <= 175
    assert len(facilities_df) == _dims.FACILITY_COUNT
    assert facilities_df["facility_id"].is_unique
    assert facilities_df["facility_name"].is_unique
    assert facilities_df["facility_id"].iloc[0] == "F0001"


def test_18_networks_all_used(facilities_df: pd.DataFrame) -> None:
    expected = {f"Network {i:02d}" for i in range(1, 19)}
    assert set(facilities_df["network_id"]) == expected


def test_facility_types_and_names(facilities_df: pd.DataFrame) -> None:
    assert set(facilities_df["facility_type"]) == {"VAMC", "CBOC", "Vet Center"}
    suffix = {
        "VAMC": "VA Medical Center",
        "CBOC": "Community Clinic",
        "Vet Center": "Vet Center",
    }
    for row in facilities_df.itertuples():
        assert row.facility_name.endswith(suffix[row.facility_type])


def test_lat_lon_inside_state_box(facilities_df: pd.DataFrame) -> None:
    for row in facilities_df.itertuples():
        lat_min, lat_max, lon_min, lon_max = _dims.STATE_BOXES[row.state]
        assert lat_min <= row.latitude <= lat_max
        assert lon_min <= row.longitude <= lon_max
        assert _dims.US_LAT_RANGE[0] <= row.latitude <= _dims.US_LAT_RANGE[1]
        assert _dims.US_LON_RANGE[0] <= row.longitude <= _dims.US_LON_RANGE[1]
        assert len(row.state) == 2


def test_veterans_deterministic_and_fk() -> None:
    a, b = _dims.veterans(500, seed=3), _dims.veterans(500, seed=3)
    pd.testing.assert_frame_equal(a, b)
    assert a["veteran_id"].is_unique
    fac_ids = set(_dims.facilities(3)["facility_id"])
    assert set(a["home_facility_id"]) <= fac_ids
    assert set(a["service_era"]) <= set(_dims.SERVICE_ERAS)
    assert set(a["disability_rating_band"]) <= set(_dims.DISABILITY_BANDS)


def test_veterans_state_matches_home_facility() -> None:
    vets = _dims.veterans(200, seed=5)
    fac = _dims.facilities(5).set_index("facility_id")
    assert (
        vets["state"].to_numpy()
        == fac.loc[vets["home_facility_id"], "state"].to_numpy()
    ).all()


def test_veterans_differ_by_seed() -> None:
    assert not _dims.veterans(100, seed=1)["home_facility_id"].equals(
        _dims.veterans(100, seed=2)["home_facility_id"]
    )


def test_date_spine_fiscal_years() -> None:
    spine = _dims.date_spine()
    assert spine["date"].min() == pd.Timestamp(_dims.FY_START)
    assert spine["date"].max() == pd.Timestamp(_dims.FY_END)
    assert set(spine["fiscal_year"]) == {"FY24", "FY25", "FY26"}
    assert set(spine["fiscal_quarter"]) == {"Q1", "Q2", "Q3", "Q4"}
    row = spine[spine["date"] == "2023-10-01"].iloc[0]
    assert (row.fiscal_year, row.fiscal_quarter) == ("FY24", "Q1")
    row = spine[spine["date"] == "2024-09-30"].iloc[0]
    assert (row.fiscal_year, row.fiscal_quarter) == ("FY24", "Q4")
    assert spine["date"].is_unique


@pytest.mark.parametrize("seed", [1, 42])
def test_no_global_random_state_used(seed: int) -> None:
    import random

    import numpy as np

    random.seed(0)
    np.random.seed(0)
    before = (random.getstate(), np.random.get_state()[1].copy())
    _dims.facilities(seed)
    _dims.veterans(10, seed)
    after = (random.getstate(), np.random.get_state()[1])
    assert before[0] == after[0]
    assert (before[1] == after[1]).all()
