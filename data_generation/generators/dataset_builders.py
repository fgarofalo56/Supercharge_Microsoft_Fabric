"""Builders behind ``generate.py --dataset <key>``.

Each builder takes a primary record count ``n`` and returns
``{file_stem: DataFrame}`` matching :data:`dataset_catalog.DATASET_STEMS`.
Reference/secondary entities that the generators do not expose directly
(NOAA stations, EPA TRI / water systems, DOI water sites ...) are derived here
from the generator output or synthesised with a seeded RNG, so output is
deterministic for a given seed.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any, cast

import numpy as np
import pandas as pd

Frames = dict[str, pd.DataFrame]
Builder = Callable[[int, int, datetime, datetime], Frames]


def _rows(gen: Any, n: int, **kw: Any) -> pd.DataFrame:
    """Build ``n`` records from ``gen.generate_record(**kw)``."""
    return pd.DataFrame([gen.generate_record(**kw) for _ in range(n)])


def _kw(seed: int, start: datetime, end: datetime) -> dict[str, Any]:
    return {"seed": seed, "start_date": start, "end_date": end}


# --------------------------------------------------------------------------
# Industry generators
# --------------------------------------------------------------------------


def build_pharma(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .pharma.trial_generator import TrialGenerator

    gen = TrialGenerator(**_kw(seed, start, end))
    return {
        "bronze_pharma_subjects": _rows(gen, n, domain="subject"),
        "bronze_pharma_adverse_events": _rows(
            gen, max(1, n * 2), domain="adverse_event"
        ),
        "bronze_pharma_visits": _rows(gen, max(1, n * 4), domain="visit"),
    }


def build_retail(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .retail.sales_generator import RetailSalesGenerator

    gen = RetailSalesGenerator(
        num_stores=max(5, min(450, n // 50)),
        num_skus=max(20, min(5000, n // 10)),
        num_customers=max(20, min(50_000, n // 5)),
        **_kw(seed, start, end),
    )
    return {
        "bronze_retail_pos": gen.generate(n, show_progress=False),
        "bronze_retail_product_master": pd.DataFrame(gen._products),
        "bronze_retail_store_master": pd.DataFrame(gen._stores),
    }


def build_energy(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .energy.meter_generator import MeterReadingGenerator

    gen = MeterReadingGenerator(
        num_meters=max(10, min(5000, n // 20)), **_kw(seed, start, end)
    )
    outages = pd.DataFrame(
        [gen.generate_outage_event() for _ in range(max(5, n // 100))]
    )
    return {
        "bronze_energy_meters": gen.generate(n, show_progress=False),
        "bronze_energy_meter_assets": pd.DataFrame(gen.generate_meter_assets()),
        "bronze_energy_outage_events": outages,
    }


def build_insurance(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .insurance.claims_generator import InsuranceClaimsGenerator

    gen = InsuranceClaimsGenerator(
        num_policies=max(10, min(1000, n // 2)),
        num_adjusters=max(3, min(50, n // 20)),
        **_kw(seed, start, end),
    )
    return {
        "bronze_insurance_claims": gen.generate(n, show_progress=False),
        "bronze_insurance_policies": pd.DataFrame(gen._policies),
        "bronze_insurance_adjusters": pd.DataFrame(gen._adjusters),
    }


def build_media(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .media.event_generator import MediaEventGenerator

    gen = MediaEventGenerator(
        catalog_size=max(10, min(2000, n // 20)),
        user_pool_size=max(10, min(20_000, n // 10)),
        **_kw(seed, start, end),
    )
    return {"bronze_media_events": gen.generate(n, show_progress=False)}


def build_manufacturing(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .manufacturing.sensor_generator import ManufacturingSensorGenerator

    gen = ManufacturingSensorGenerator(
        num_machines=max(5, min(200, n // 50)), **_kw(seed, start, end)
    )
    return {
        "bronze_manufacturing_sensors": gen.generate(n, show_progress=False),
        "bronze_manufacturing_work_orders": gen.generate_work_orders(max(5, n // 20)),
    }


def build_healthcare(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .healthcare.hospital_operations_generator import HospitalOperationsGenerator

    gen = HospitalOperationsGenerator(**_kw(seed, start, end))
    # Admissions only: no bronze/silver/gold notebook ingests claims or staffing, so writing them
    # produced orphan parquet. HospitalOperationsGenerator.generate_claims / generate_staffing_records
    # remain available (tutorial 46); re-add the stems here and in dataset_catalog when wired.
    return {"bronze_healthcare_admissions": gen.generate_admissions(n)}


def build_financial(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .financial.transaction_generator import TransactionGenerator

    gen = TransactionGenerator(
        num_customers=max(10, min(2000, n // 5)), **_kw(seed, start, end)
    )
    return {
        "bronze_financial_transactions": gen.generate(n, show_progress=False),
        "bronze_financial_accounts": gen.generate_accounts(),
    }


def build_telecom(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .telecom.cdr_generator import TelecomCDRGenerator

    gen = TelecomCDRGenerator(
        num_subscribers=max(10, min(5000, n // 20)),
        num_cell_sites=max(5, min(500, n // 100)),
        **_kw(seed, start, end),
    )
    return {
        "bronze_telecom_cdr": gen.generate(n, show_progress=False),
        "bronze_telecom_cell_sites": pd.DataFrame(gen.cell_sites),
        "bronze_telecom_subscribers": pd.DataFrame(gen.subscribers),
    }


# --------------------------------------------------------------------------
# Federal
# --------------------------------------------------------------------------


def build_doj(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .federal.doj_generator import DOJGenerator

    gen = DOJGenerator(**_kw(seed, start, end))
    return {
        "bronze_doj_crime_stats": _rows(gen, n, domain="crime_stats"),
        "bronze_doj_federal_cases": _rows(gen, n, domain="federal_cases"),
        "bronze_doj_antitrust": _rows(gen, max(1, n // 5), domain="antitrust"),
        "bronze_doj_drug_enforcement": _rows(gen, n, domain="drug_enforcement"),
    }


def build_usda(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .federal.usda_generator import USDAGenerator

    gen = USDAGenerator(**_kw(seed, start, end))
    return {
        "bronze_usda_crop_production": _rows(gen, n, domain="crop_production"),
        "bronze_usda_food_safety": _rows(gen, max(1, n // 2), domain="food_safety"),
    }


def build_sba(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .federal.sba_generator import SBAGenerator

    gen = SBAGenerator(**_kw(seed, start, end))
    loans = _rows(gen, n, domain="7a")
    # Relabel ~30% as SBA 504 loans so the 7(a)/504 file carries both programs.
    rng = np.random.default_rng(seed)
    is_504 = rng.random(len(loans)) < 0.30
    loans.loc[is_504, "program_type"] = "504"
    return {
        "bronze_sba_ppp_loans": _rows(gen, n, domain="ppp"),
        "bronze_sba_7a_504_loans": loans,
    }


def build_noaa(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .federal.noaa_generator import NOAAGenerator

    gen = NOAAGenerator(**_kw(seed, start, end))
    weather = gen.generate(n, show_progress=False, domain="weather")
    storms = gen.generate(max(1, n // 10), show_progress=False, domain="storm")
    stations = (
        weather[["station_id", "station_name", "latitude", "longitude", "elevation_m"]]
        .drop_duplicates("station_id")
        .reset_index(drop=True)
    )
    daily = weather.assign(
        observation_date=pd.to_datetime(weather["timestamp"]).dt.date.astype(str)
    )
    climate = (
        daily.groupby(
            ["station_id", "station_name", "observation_date", "parameter"],
            as_index=False,
        )["value"]
        .agg(avg_value="mean", min_value="min", max_value="max", obs_count="count")
        .round(3)
    )
    return {
        "bronze_noaa_weather": weather,
        "bronze_noaa_storm_events": storms,
        "bronze_noaa_stations": stations,
        # named aggregation on a groupby column yields a DataFrame at runtime;
        # pandas-stubs types the chained call as Series.
        "bronze_noaa_climate": cast("pd.DataFrame", climate),
    }


def build_epa(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .federal.epa_generator import EPAGenerator

    gen = EPAGenerator(**_kw(seed, start, end))
    air = _rows(gen, n, domain="air_quality")
    water = _rows(gen, n, domain="water_quality")

    systems = (
        water[
            [
                "system_id",
                "system_name",
                "system_type",
                "state_code",
                "county_served",
                "population_served",
                "source_type",
                "primacy_agency",
            ]
        ]
        .drop_duplicates("system_id")
        .reset_index(drop=True)
    )
    violations = water.loc[
        water["mcl_violation"].astype(bool),
        [
            "system_id",
            "violation_type",
            "contaminant",
            "contaminant_code",
            "result_value",
            "mcl",
            "sample_date",
        ],
    ].reset_index(drop=True)
    violations.insert(
        0, "violation_id", [f"VIOL-{i:07d}" for i in range(len(violations))]
    )

    rng = np.random.default_rng(seed)
    m = max(1, n // 2)
    chemicals = [
        "Lead",
        "Mercury",
        "Benzene",
        "Toluene",
        "Ammonia",
        "Xylene",
        "Chromium",
        "Zinc",
    ]
    release_types = ["AIR", "WATER", "LAND", "UNDERGROUND_INJECTION"]
    states = ["TX", "LA", "OH", "PA", "CA", "IL", "NC", "GA", "NM", "OK"]
    tri = pd.DataFrame(
        {
            "tri_facility_id": [f"TRI{int(x):09d}" for x in rng.integers(1, 10**8, m)],
            "facility_name": [f"Facility {int(x)}" for x in rng.integers(1, 5000, m)],
            "state_code": rng.choice(states, m),
            "chemical": rng.choice(chemicals, m),
            "release_type": rng.choice(release_types, m),
            "release_lbs": np.round(rng.exponential(2500.0, m), 2),
            "carcinogen_flag": rng.random(m) < 0.25,
            "reporting_year": rng.integers(2018, 2025, m),
            "latitude": np.round(rng.uniform(25.0, 48.0, m), 5),
            "longitude": np.round(rng.uniform(-123.0, -71.0, m), 5),
        }
    )
    return {
        "bronze_epa_air_quality": air,
        "bronze_epa_toxic_releases": tri,
        "bronze_epa_water_quality": water,
        "bronze_epa_water_systems": systems,
        "bronze_epa_water_violations": violations,
    }


def build_doi(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .federal.doi_generator import DOIGenerator

    gen = DOIGenerator(**_kw(seed, start, end))
    quakes = _rows(gen, n, domain="earthquake")

    rng = np.random.default_rng(seed)
    n_sites = max(3, min(500, n // 10))
    states = ["CO", "WA", "OR", "ID", "MT", "UT", "AZ", "NM", "CA", "NV"]
    site_ids = [
        f"{int(x):08d}"
        for x in rng.choice(np.arange(10**7, 10**8), n_sites, replace=False)
    ]
    sites = pd.DataFrame(
        {
            "site_no": site_ids,
            "site_name": [f"River Gage {i + 1}" for i in range(n_sites)],
            "state": rng.choice(states, n_sites),
            "latitude": np.round(rng.uniform(31.0, 49.0, n_sites), 5),
            "longitude": np.round(rng.uniform(-124.0, -102.0, n_sites), 5),
            "drainage_area_sqmi": np.round(rng.lognormal(6.0, 1.2, n_sites), 1),
            "site_type": rng.choice(
                ["ST", "LK", "GW", "SP"], n_sites, p=[0.7, 0.1, 0.15, 0.05]
            ),
        }
    )
    day0 = pd.Timestamp(start).normalize()
    span = max(1, (end - start).days)
    flow = pd.DataFrame(
        {
            "site_no": rng.choice(site_ids, n),
            "reading_date": (
                day0 + pd.to_timedelta(rng.integers(0, span + 1, n), unit="D")
            ).strftime("%Y-%m-%d"),
            "discharge_cfs": np.round(rng.lognormal(5.0, 1.3, n), 2),
            "gage_height_ft": np.round(rng.uniform(0.5, 18.0, n), 2),
            "quality_code": rng.choice(["A", "P", "E"], n, p=[0.6, 0.35, 0.05]),
        }
    )
    parks = [
        "Emberfall",
        "Redmantle",
        "Gullhaven",
        "Ochre Gorge",
        "Mistwood Peaks",
        "Frostmere",
        "Stonebow",
        "Heronmarsh",
    ]
    m = max(1, n // 5)
    park_df = pd.DataFrame(
        {
            "park_code": rng.choice([p[:4].upper() for p in parks], m),
            "park_name": rng.choice(parks, m),
            "year": rng.integers(2018, 2026, m),
            "month": rng.integers(1, 13, m),
            "recreation_visits": rng.integers(1_000, 900_000, m),
            "non_recreation_visits": rng.integers(0, 40_000, m),
        }
    )
    return {
        "bronze_doi_earthquakes": quakes,
        "bronze_doi_water_sites": sites,
        "bronze_doi_streamflow": flow,
        "bronze_doi_park_visitation": park_df,
    }


def build_dot_faa(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .federal.dot_faa_generator import DOTFAAGenerator

    gen = DOTFAAGenerator(**_kw(seed, start, end))
    return {
        "bronze_dot_flight_operations": _rows(gen, n, domain="flight_operations"),
        "bronze_dot_safety_incidents": _rows(
            gen, max(1, n // 10), domain="safety_incident"
        ),
        "bronze_dot_traffic_statistics": _rows(
            gen, max(1, n // 5), domain="traffic_statistics"
        ),
        "bronze_dot_infrastructure": _rows(
            gen, max(1, n // 10), domain="infrastructure"
        ),
    }


def build_tribal_health(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .federal.tribal_healthcare_generator import TribalHealthcareGenerator

    gen = TribalHealthcareGenerator(**_kw(seed, start, end))
    return {"bronze_tribal_health_encounters": _rows(gen, n)}


def build_sap_erp(n: int, seed: int, start: datetime, end: datetime) -> Frames:
    from .sap.erp_generator import build_sap_erp as _build

    return _build(n, seed, start, end)


BUILDERS: dict[str, Builder] = {
    "sap_erp": build_sap_erp,
    "pharma": build_pharma,
    "retail": build_retail,
    "energy": build_energy,
    "insurance": build_insurance,
    "media": build_media,
    "manufacturing": build_manufacturing,
    "healthcare": build_healthcare,
    "financial": build_financial,
    "telecom": build_telecom,
    "doj": build_doj,
    "usda": build_usda,
    "sba": build_sba,
    "noaa": build_noaa,
    "epa": build_epa,
    "doi": build_doi,
    "dot_faa": build_dot_faa,
    "tribal_health": build_tribal_health,
}

__all__ = ["BUILDERS", "Builder"]
