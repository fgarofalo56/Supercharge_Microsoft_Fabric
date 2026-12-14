"""Tests for ``generate.py --dataset <key>`` (PRP use-case-demo-deployments, AC7)."""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import generate
import pandas as pd
import pytest

from generators.dataset_builders import BUILDERS
from generators.dataset_catalog import DATASET_OUTPUTS, DATASET_STEMS
from generators.programs import PROGRAM_BUILDERS
from generators.va import VA_BUILDERS

NEW_KEYS = sorted(BUILDERS)
CASINO_KEYS = [
    k
    for k in DATASET_OUTPUTS
    if k not in BUILDERS and k not in PROGRAM_BUILDERS and k not in VA_BUILDERS
]
# The shared fixture CSV is gitignored (*.csv), so write a tiny one per test.
VA_FACILITIES_CSV_TEXT = (
    "facility_id,facility_name,latitude,longitude,city,state,facility_type\n"
    "001,Test Facility A,40.0,-100.0,Springfield,IL,health_care\n"
    "002,Test Facility B,35.0,-90.0,Memphis,TN,health_care\n"
)
START = datetime(2026, 1, 1)
END = datetime(2026, 1, 31)

# (file stem, columns that must be present, id column used for determinism)
EXPECTED: dict[str, tuple[str, set[str], str]] = {
    "pharma": (
        "bronze_pharma_subjects",
        {"subject_id", "study_id", "arm"},
        "subject_id",
    ),
    "retail": ("bronze_retail_pos", {"txn_id", "store_id", "sku"}, "txn_id"),
    "energy": (
        "bronze_energy_outage_events",
        {"event_id", "feeder_id", "cause_code"},
        "feeder_id",
    ),
    "insurance": (
        "bronze_insurance_claims",
        {"claim_id", "policy_id", "loss_type"},
        "claim_id",
    ),
    "media": ("bronze_media_events", {"event_id", "user_id", "content_id"}, "user_id"),
    "manufacturing": (
        "bronze_manufacturing_work_orders",
        {"machine_id"},
        "machine_id",
    ),
    "healthcare": (
        "bronze_healthcare_admissions",
        {"encounter_id", "mrn_hash", "drg_code"},
        "drg_code",
    ),
    "financial": ("bronze_financial_accounts", {"acct_id", "card_hash"}, "acct_id"),
    "telecom": (
        "bronze_telecom_cell_sites",
        {"cell_id", "sector", "technology"},
        "cell_id",
    ),
    "doj": ("bronze_doj_antitrust", set(), ""),
    "usda": ("bronze_usda_food_safety", set(), ""),
    "sba": ("bronze_sba_7a_504_loans", {"loan_id", "program_type"}, "loan_id"),
    "noaa": (
        "bronze_noaa_stations",
        {"station_id", "latitude", "longitude"},
        "station_id",
    ),
    "epa": ("bronze_epa_water_systems", {"system_id", "system_type"}, "system_id"),
    "doi": ("bronze_doi_water_sites", {"site_no", "latitude", "longitude"}, "site_no"),
    "dot_faa": ("bronze_dot_safety_incidents", set(), ""),
    "tribal_health": ("bronze_tribal_health_encounters", set(), ""),
}


def test_every_builder_key_is_cataloged() -> None:
    assert set(BUILDERS) <= set(DATASET_STEMS)
    assert set(CASINO_KEYS) == {
        "slot_telemetry",
        "table_games",
        "player_profile",
        "financial_txn",
        "security_events",
        "compliance_filings",
    }


def test_generate_reexports_catalog() -> None:
    assert generate.DATASET_OUTPUTS is DATASET_OUTPUTS


def test_canonical_names() -> None:
    for key, files in DATASET_OUTPUTS.items():
        for f in files:
            assert f.startswith("bronze_") and f.endswith(".parquet"), (key, f)
    # casino names are unchanged
    assert DATASET_OUTPUTS["slot_telemetry"] == ["bronze_slot_telemetry.parquet"]


@pytest.mark.parametrize("key", NEW_KEYS)
def test_builder_frames_match_catalog(
    key: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FABRIC_POC_HASH_SALT", "unit-test-salt")
    frames = BUILDERS[key](40, 7, START, END)
    assert sorted(f"{s}.parquet" for s in frames) == sorted(DATASET_OUTPUTS[key])
    for stem, df in frames.items():
        assert isinstance(df, pd.DataFrame), stem
        assert len(df.columns) > 0, stem
    # every entity should hold data except violations, which depend on the draw
    for stem, df in frames.items():
        if stem != "bronze_epa_water_violations":
            assert len(df) > 0, stem


@pytest.mark.parametrize("key", sorted(EXPECTED))
def test_expected_columns_and_determinism(
    key: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FABRIC_POC_HASH_SALT", "unit-test-salt")
    stem, cols, id_col = EXPECTED[key]
    first = BUILDERS[key](40, 11, START, END)[stem]
    second = BUILDERS[key](40, 11, START, END)[stem]
    assert cols <= set(first.columns), cols - set(first.columns)
    if id_col:
        assert first[id_col].tolist() == second[id_col].tolist()


def test_extra_bronze_entities(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("FABRIC_POC_HASH_SALT", "unit-test-salt")
    sba = BUILDERS["sba"](200, 3, START, END)["bronze_sba_7a_504_loans"]
    assert {"504", "7A"} <= set(sba["program_type"])
    epa = BUILDERS["epa"](200, 3, START, END)
    assert {"violation_id", "system_id"} <= set(
        epa["bronze_epa_water_violations"].columns
    )
    assert {"chemical", "release_lbs"} <= set(epa["bronze_epa_toxic_releases"].columns)
    doi = BUILDERS["doi"](100, 3, START, END)
    assert set(doi["bronze_doi_streamflow"]["site_no"]) <= set(
        doi["bronze_doi_water_sites"]["site_no"]
    )
    mfg = BUILDERS["manufacturing"](100, 3, START, END)
    assert len(mfg["bronze_manufacturing_work_orders"]) > 0
    energy = BUILDERS["energy"](200, 3, START, END)
    assert len(energy["bronze_energy_outage_events"]) > 0


def test_healthcare_emits_only_ingested_admissions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Claims/staffing parquet were never ingested by any notebook, so they are not generated."""
    monkeypatch.setenv("FABRIC_POC_HASH_SALT", "unit-test-salt")
    assert DATASET_OUTPUTS["healthcare"] == ["bronze_healthcare_admissions.parquet"]
    assert list(BUILDERS["healthcare"](40, 7, START, END)) == [
        "bronze_healthcare_admissions"
    ]


@pytest.mark.parametrize("key", sorted(DATASET_OUTPUTS))
def test_cli_emits_exactly_catalog_files(
    key: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FABRIC_POC_HASH_SALT", "unit-test-salt")
    if key == "va_access":
        va_csv = tmp_path / "va_facilities.csv"
        va_csv.write_text(VA_FACILITIES_CSV_TEXT, encoding="utf-8")
        monkeypatch.setenv("VA_FACILITIES_CSV", str(va_csv))
    out = tmp_path / "out"
    monkeypatch.setattr(
        sys,
        "argv",
        ["generate.py", "--dataset", key, "--count", "30", "--output", str(out)],
    )
    assert generate.main() == 0
    assert sorted(p.name for p in out.iterdir()) == sorted(DATASET_OUTPUTS[key])


def test_unknown_dataset_key_exits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("FABRIC_POC_HASH_SALT", "unit-test-salt")
    monkeypatch.setattr(
        sys, "argv", ["generate.py", "--dataset", "nope", "--output", str(tmp_path)]
    )
    with pytest.raises(SystemExit) as exc:
        generate.main()
    assert exc.value.code == 2


def test_hospital_generator_has_no_hardcoded_salt() -> None:
    src = (
        Path(generate.__file__).parent
        / "generators"
        / "healthcare"
        / "hospital_operations_generator.py"
    ).read_text(encoding="utf-8")
    assert "demo-salt" not in src
