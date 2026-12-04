"""Tests for the synthetic veteran population and service demand generator."""

from __future__ import annotations

import pandas as pd
import pytest

from generators.va import VA_BUILDERS, _dims
from generators.va import population_demand as pdm

N = 20_000


@pytest.fixture(scope="module")
def frames() -> dict[str, pd.DataFrame]:
    return pdm.build(None, 42, N)


def test_registry_attrs():
    assert pdm.KEY == "va_popdemand"
    assert all(s.startswith("bronze_va_popdemand_") for s in pdm.STEMS)
    assert 0 < pdm.DEFAULT_COUNT <= 500_000
    assert "va_popdemand" in VA_BUILDERS


def test_keys_match_stems(frames):
    assert sorted(frames) == sorted(pdm.STEMS)


def test_deterministic(frames):
    again = pdm.build(None, 42, N)
    for stem in pdm.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])
    other = pdm.build(None, 7, N)
    assert not frames["bronze_va_popdemand_population"].equals(
        other["bronze_va_popdemand_population"]
    )


def test_does_not_write_files(tmp_path):
    pdm.build(tmp_path, 42, 500)
    assert list(tmp_path.iterdir()) == []


def test_population_schema_and_cap(frames):
    pop = frames["bronze_va_popdemand_population"]
    assert 0 < len(pop) <= N
    assert pop.notna().all().all()
    assert (pop["veterans_estimate"] >= 0).all()
    assert (pop["margin_of_error"] >= 0).all()
    assert set(pop["fiscal_year"]) == set(pdm.FISCAL_YEARS)
    assert set(pop["age_band"]) == set(pdm.AGE_BANDS)
    assert set(pop["setting"]) == set(pdm.SETTINGS)
    assert set(pop["reliability"]) <= {"High", "Medium", "Low"}
    assert pop["state"].isin(_dims.STATES).all()
    key = ["county_id", "fiscal_year", "age_band", "service_era"]
    assert not pop.duplicated(key).any()
    # only plausible (era, age band) pairs exist
    pairs = set(zip(pop["service_era"], pop["age_band"], strict=True))
    assert pairs == set(pdm._COMBOS)


def test_county_names_are_invented(frames):
    pop = frames["bronze_va_popdemand_population"]
    assert pop["county_name"].str.endswith(" County").all()
    # one state and setting per county
    per = pop.groupby("county_id")[["state", "setting", "county_name"]].nunique()
    assert (per == 1).all().all()


def test_population_declines_and_ages(frames):
    pop = frames["bronze_va_popdemand_population"]
    total = pop.groupby("fiscal_year")["veterans_estimate"].sum()
    assert total["FY26"] < total["FY24"]
    senior = (
        pop[pop["age_band"].isin(["75-84", "85+"])]
        .groupby("fiscal_year")["veterans_estimate"]
        .sum()
    )
    assert senior["FY26"] / total["FY26"] > senior["FY24"] / total["FY24"]
    era = pop.pivot_table(
        index="service_era",
        columns="fiscal_year",
        values="veterans_estimate",
        aggfunc="sum",
    )
    assert era.loc["Vietnam", "FY26"] < era.loc["Vietnam", "FY24"]


def test_demand_integrity_and_rural_gap(frames):
    pop = frames["bronze_va_popdemand_population"]
    dem = frames["bronze_va_popdemand_demand"]
    assert dem["county_id"].isin(pop["county_id"]).all()
    assert set(dem["service_line"]) == set(pdm.SERVICE_LINES)
    assert (dem["demand_units"] >= 0).all()
    assert (dem["capacity_units"] >= 0).all()
    assert not dem.duplicated(["county_id", "fiscal_year", "service_line"]).any()
    geo = pop[["county_id", "setting"]].drop_duplicates()
    m = dem.merge(geo, on="county_id")
    g = m.groupby("setting")[["demand_units", "capacity_units"]].sum()
    gap = 1 - g["capacity_units"] / g["demand_units"]
    assert gap["Rural"] > gap["Urban"]
