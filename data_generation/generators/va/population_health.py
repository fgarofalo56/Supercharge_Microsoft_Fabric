"""Synthea CSV -> bronze converter for the VA population-health showcase.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Synthea is an open-source *synthetic* patient generator; its CSV exporter
writes ``patients.csv``, ``conditions.csv``, ``encounters.csv``, ``medications.csv``
and ``observations.csv``. Only HbA1c rows (LOINC ``4548-4``) are kept from
``observations.csv`` (read with ``usecols`` and filtered chunk by chunk, since the
real file has ~1.7M rows). This module reads those files from ``SYNTHEA_CSV_DIR``
(a Synthea ``output/csv`` folder) or, when unset, from a small committed
fixture, and reshapes them into bronze frames.

Design notes
------------
* Direct identifiers are never carried through: SSN, DRIVERS, PASSPORT, names,
  address lines, coordinates and ZIP are dropped. Only a synthetic id, birth /
  death dates and coarse demographics remain.
* Synthea dates are relative to the day the run was made, so every date is
  shifted by one constant number of days so the newest encounter lands on
  ``_dims.FY_END`` (ages and intervals are preserved). ``datetime.now()`` is
  never used.
* Patients are mapped to the synthetic VA facilities of ``_dims.facilities`` by
  state (a deterministic pick among that state's facilities; any facility when
  the state has none).
* ``records`` caps the patient count; when there are more patients than that,
  a deterministic sample (by seed) is kept, and the other tables are filtered
  to it.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

from . import _dims

KEY = "va_pophealth"
STEMS = [
    "bronze_va_pophealth_facilities",
    "bronze_va_pophealth_patients",
    "bronze_va_pophealth_conditions",
    "bronze_va_pophealth_encounters",
    "bronze_va_pophealth_medications",
    "bronze_va_pophealth_hba1c",
]
HBA1C_CODE = "4548-4"
OBS_COLUMNS = ["PATIENT", "DATE", "CODE", "VALUE", "UNITS"]
DEFAULT_COUNT = 2_000
REQUIRES_ENV: tuple[str, ...] = ()

ENV_VAR = "SYNTHEA_CSV_DIR"
FIXTURE_DIR = (
    Path(__file__).resolve().parents[3]
    / "validation"
    / "unit_tests"
    / "va"
    / "fixtures"
    / "synthea_min"
)

# Columns that identify a person or a location line and must never reach bronze.
FORBIDDEN_COLUMNS = frozenset(
    {
        "ssn",
        "drivers",
        "passport",
        "prefix",
        "first",
        "middle",
        "last",
        "suffix",
        "maiden",
        "birthplace",
        "address",
        "city",
        "county",
        "fips",
        "zip",
        "lat",
        "lon",
    }
)

STATE_ABBR = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR",
    "California": "CA", "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID",
    "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS",
    "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE",
    "Nevada": "NV", "New Hampshire": "NH", "New Jersey": "NJ",
    "New Mexico": "NM", "New York": "NY", "North Carolina": "NC",
    "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR",
    "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC",
    "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
    "Vermont": "VT", "Virginia": "VA", "Washington": "WA",
    "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}  # fmt: skip


def source_dir() -> Path:
    """Directory the Synthea CSVs are read from (env override, else fixture)."""
    env = os.environ.get(ENV_VAR, "").strip()
    return Path(env) if env else FIXTURE_DIR


def _read(directory: Path, name: str) -> pd.DataFrame:
    path = directory / name
    if not path.is_file():
        raise FileNotFoundError(
            f"Synthea file {name} not found in {directory} "
            f"(set {ENV_VAR} to a Synthea output/csv folder)"
        )
    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")
    df.columns = [c.strip() for c in df.columns]
    return df


def _read_hba1c(directory: Path) -> pd.DataFrame:
    """HbA1c rows only (LOINC 4548-4) from observations.csv, filtered while reading."""
    path = directory / "observations.csv"
    if not path.is_file():
        raise FileNotFoundError(
            f"Synthea file observations.csv not found in {directory} "
            f"(set {ENV_VAR} to a Synthea output/csv folder)"
        )
    parts = [
        chunk[chunk["CODE"].str.strip() == HBA1C_CODE]
        for chunk in pd.read_csv(
            path,
            dtype=str,
            keep_default_na=False,
            encoding="utf-8",
            usecols=lambda c: c.strip() in OBS_COLUMNS,
            chunksize=200_000,
        )
    ]
    out = pd.concat(parts, ignore_index=True)
    out.columns = [c.strip() for c in out.columns]
    return out[OBS_COLUMNS]


def _day(series: pd.Series, shift: pd.Timedelta) -> pd.Series:
    """Parse Synthea date or timestamp strings -> shifted 'YYYY-MM-DD' (or None)."""
    parsed = pd.to_datetime(series.replace("", None), errors="coerce", utc=True)
    parsed = parsed.dt.tz_localize(None).dt.normalize() + shift
    return parsed.dt.strftime("%Y-%m-%d").astype(object).where(parsed.notna(), None)


def _num(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.replace("", None), errors="coerce")


def build(
    output_dir: Path | None, seed: int = 42, records: int = DEFAULT_COUNT
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; reads Synthea CSVs, writes nothing."""
    directory = source_dir()
    pat = _read(directory, "patients.csv")
    con = _read(directory, "conditions.csv")
    enc = _read(directory, "encounters.csv")
    med = _read(directory, "medications.csv")
    obs = _read_hba1c(directory)

    # Deterministic cap on patients (sorted ids first so order is stable).
    pat = pat.sort_values("Id").reset_index(drop=True)
    cap = max(1, int(records))
    if len(pat) > cap:
        rng = np.random.default_rng([seed, 69])
        keep = np.sort(rng.choice(len(pat), size=cap, replace=False))
        pat = pat.iloc[keep].reset_index(drop=True)
    ids = set(pat["Id"])
    con = con[con["PATIENT"].isin(ids)].reset_index(drop=True)
    enc = enc[enc["PATIENT"].isin(ids)].reset_index(drop=True)
    med = med[med["PATIENT"].isin(ids)].reset_index(drop=True)
    obs = obs[obs["PATIENT"].isin(ids)].reset_index(drop=True)

    # One constant shift puts the newest encounter on FY_END.
    latest = pd.to_datetime(enc["START"], errors="coerce", utc=True).max()
    end = pd.Timestamp(_dims.FY_END)
    if pd.isna(latest):
        shift = pd.Timedelta(0)
    else:
        shift = end - latest.tz_localize(None).normalize()

    # Facility mapping by state.
    fac = _dims.facilities(seed)
    rng_f = np.random.default_rng([seed, 691])
    by_state = {s: g["facility_id"].tolist() for s, g in fac.groupby("state")}
    all_ids = fac["facility_id"].tolist()
    state_abbr = pat["STATE"].map(
        lambda s: STATE_ABBR.get(s.strip(), s.strip()[:2].upper())
    )
    fac_ids = [str(rng_f.choice(by_state.get(st, all_ids))) for st in state_abbr]

    patients = pd.DataFrame(
        {
            "patient_id": pat["Id"],
            "birth_date": _day(pat["BIRTHDATE"], shift),
            "death_date": _day(pat["DEATHDATE"], shift),
            "gender": pat["GENDER"],
            "race": pat["RACE"],
            "ethnicity": pat["ETHNICITY"],
            "marital_status": pat["MARITAL"],
            "state": state_abbr.to_numpy(),
            "facility_id": fac_ids,
        }
    )
    conditions = pd.DataFrame(
        {
            "patient_id": con["PATIENT"],
            "encounter_id": con["ENCOUNTER"],
            "start_date": _day(con["START"], shift),
            "stop_date": _day(con["STOP"], shift),
            "code": con["CODE"],
            "description": con["DESCRIPTION"],
        }
    )
    encounters = pd.DataFrame(
        {
            "encounter_id": enc["Id"],
            "patient_id": enc["PATIENT"],
            "start_date": _day(enc["START"], shift),
            "stop_date": _day(enc["STOP"], shift),
            "encounter_class": enc["ENCOUNTERCLASS"].str.lower(),
            "code": enc["CODE"],
            "description": enc["DESCRIPTION"],
            "reason_description": enc["REASONDESCRIPTION"],
            "total_claim_cost": _num(enc["TOTAL_CLAIM_COST"]).fillna(0.0),
        }
    )
    medications = pd.DataFrame(
        {
            "patient_id": med["PATIENT"],
            "encounter_id": med["ENCOUNTER"],
            "start_date": _day(med["START"], shift),
            "stop_date": _day(med["STOP"], shift),
            "code": med["CODE"],
            "description": med["DESCRIPTION"],
            "dispenses": _num(med["DISPENSES"]).fillna(0).astype("int64"),
            "total_cost": _num(med["TOTALCOST"]).fillna(0.0),
            "reason_description": med["REASONDESCRIPTION"],
        }
    )
    hba1c = pd.DataFrame(
        {
            "patient_id": obs["PATIENT"],
            "observation_date": _day(obs["DATE"], shift),
            "code": obs["CODE"].str.strip(),
            "value": _num(obs["VALUE"]),
            "units": obs["UNITS"],
        }
    )
    facilities = fac[
        ["facility_id", "facility_name", "facility_type", "network_id", "state"]
    ].copy()
    return {
        STEMS[0]: facilities,
        STEMS[1]: patients,
        STEMS[2]: conditions,
        STEMS[3]: encounters,
        STEMS[4]: medications,
        STEMS[5]: hba1c,
    }
