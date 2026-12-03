"""Tests for the Synthea -> bronze population-health converter."""

from __future__ import annotations

import csv
from typing import TYPE_CHECKING

import pandas as pd
import pytest

from generators.va import _dims
from generators.va import population_health as ph

if TYPE_CHECKING:
    from pathlib import Path

FIXTURE = ph.FIXTURE_DIR


@pytest.fixture(autouse=True)
def _use_fixture(monkeypatch):
    monkeypatch.delenv(ph.ENV_VAR, raising=False)


@pytest.fixture
def frames() -> dict[str, pd.DataFrame]:
    return ph.build(None, 42, ph.DEFAULT_COUNT)


def test_module_contract():
    assert ph.KEY == "va_pophealth"
    assert ph.DEFAULT_COUNT <= 500_000
    assert ph.REQUIRES_ENV == ()
    assert all(s.startswith("bronze_va_pophealth_") for s in ph.STEMS)


def test_fixture_is_synthea_layout_and_fake():
    with (FIXTURE / "patients.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 40
    assert list(rows[0])[:4] == ["Id", "BIRTHDATE", "DEATHDATE", "SSN"]
    assert {r["SSN"] for r in rows} == {"999-00-0000"}
    assert all(r["FIRST"].startswith("Fixture") for r in rows)


def test_default_source_is_fixture():
    assert ph.source_dir() == FIXTURE


def test_keys_and_determinism(frames):
    assert list(frames) == ph.STEMS
    again = ph.build(None, 42, ph.DEFAULT_COUNT)
    for stem in ph.STEMS:
        pd.testing.assert_frame_equal(frames[stem], again[stem])


def test_no_direct_identifiers_in_bronze(frames):
    for stem, df in frames.items():
        bad = {c.lower() for c in df.columns} & ph.FORBIDDEN_COLUMNS
        assert not bad, f"{stem} carries identifier column(s) {bad}"
        for col in df.select_dtypes(include=["object", "string"]).columns:
            assert not df[col].astype(str).str.contains("999-00-0000").any()


def test_schema_and_referential_integrity(frames):
    pat = frames["bronze_va_pophealth_patients"]
    assert list(pat.columns) == [
        "patient_id",
        "birth_date",
        "death_date",
        "gender",
        "race",
        "ethnicity",
        "marital_status",
        "state",
        "facility_id",
    ]
    assert pat["patient_id"].is_unique
    enc = frames["bronze_va_pophealth_encounters"]
    assert enc["encounter_id"].is_unique
    ids = set(pat["patient_id"])
    for stem in ("conditions", "encounters", "medications"):
        assert set(frames[f"bronze_va_pophealth_{stem}"]["patient_id"]) <= ids
    fac_ids = set(frames["bronze_va_pophealth_facilities"]["facility_id"])
    assert set(pat["facility_id"]) <= fac_ids


def test_patients_map_to_facility_in_same_state(frames):
    fac = frames["bronze_va_pophealth_facilities"].set_index("facility_id")["state"]
    pat = frames["bronze_va_pophealth_patients"]
    in_state = set(fac)  # states that actually have a facility
    states_with_fac = set(fac.values)
    checked = 0
    for row in pat.itertuples():
        if row.state in states_with_fac:
            assert fac[row.facility_id] == row.state
            checked += 1
    assert checked > 0 and in_state


def test_dates_are_anchored_to_fiscal_window_not_clock(frames):
    enc = frames["bronze_va_pophealth_encounters"]
    assert enc["start_date"].max() == _dims.FY_END
    pat = frames["bronze_va_pophealth_patients"]
    assert (pat["birth_date"] < enc["start_date"].min()).all()
    dead = pat[pat["death_date"].notna()]
    assert len(dead) == 2
    assert (dead["death_date"] <= _dims.FY_END).all()


def test_records_caps_patients_deterministically():
    a = ph.build(None, 42, 10)
    b = ph.build(None, 42, 10)
    c = ph.build(None, 43, 10)
    assert len(a["bronze_va_pophealth_patients"]) == 10
    pd.testing.assert_frame_equal(
        a["bronze_va_pophealth_patients"], b["bronze_va_pophealth_patients"]
    )
    assert set(a["bronze_va_pophealth_patients"]["patient_id"]) != set(
        c["bronze_va_pophealth_patients"]["patient_id"]
    )
    ids = set(a["bronze_va_pophealth_patients"]["patient_id"])
    assert set(a["bronze_va_pophealth_encounters"]["patient_id"]) <= ids


def test_chronic_conditions_present_for_gold(frames):
    desc = frames["bronze_va_pophealth_conditions"]["description"].str.lower()
    assert desc.str.contains("diabet").any()
    assert desc.str.contains("hypertension").any()
    assert desc.str.contains("post.?traumatic").any()
    classes = set(frames["bronze_va_pophealth_encounters"]["encounter_class"])
    assert {"ambulatory", "emergency", "inpatient", "wellness"} <= classes


def test_env_override_reads_other_directory(tmp_path: Path, monkeypatch):
    for name in ("patients", "conditions", "encounters", "medications"):
        (tmp_path / f"{name}.csv").write_text(
            (FIXTURE / f"{name}.csv").read_text(encoding="utf-8"), encoding="utf-8"
        )
    monkeypatch.setenv(ph.ENV_VAR, str(tmp_path))
    out = ph.build(None, 42, 5)
    assert len(out["bronze_va_pophealth_patients"]) == 5


def test_missing_file_is_a_clear_error(tmp_path: Path, monkeypatch):
    monkeypatch.setenv(ph.ENV_VAR, str(tmp_path))
    with pytest.raises(FileNotFoundError, match="SYNTHEA_CSV_DIR"):
        ph.build(None, 42, 5)
