"""Synthetic VA-style access and wait-time appointments (Health Access flagship).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. The access standard (20 days for primary care and
mental health, 28 days for specialty care) is a synthetic demo threshold.

Story baked into the data: waits improve steadily across FY24-FY26, demand and
waits rise in winter (mental health surges in January-February), and a handful
of struggling facilities run well above their peers and drift the wrong way.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_access_wait"
STEMS = ["bronze_va_access_facilities", "bronze_va_access_appointments"]
DEFAULT_COUNT = 120_000
MAX_COUNT = 500_000

CLINIC_TYPES = ("Primary Care", "Mental Health", "Specialty Care")
CLINIC_WEIGHTS = (0.42, 0.23, 0.35)
# Synthetic access standard in days, by clinic type.
STANDARD_DAYS = {"Primary Care": 20, "Mental Health": 20, "Specialty Care": 28}
# Baseline mean wait (days) for a NEW patient at an average facility in FY24.
BASE_NEW_WAIT = {"Primary Care": 19.0, "Mental Health": 17.0, "Specialty Care": 27.0}
ESTABLISHED_FACTOR = 0.55
NEW_PATIENT_SHARE = 0.30
STRUGGLING_COUNT = 9

APPT_COLUMNS = [
    "appointment_id",
    "facility_id",
    "appointment_date",
    "clinic_type",
    "patient_type",
    "wait_days",
    "standard_days",
    "within_standard",
]


def _month_weights(months: pd.DatetimeIndex) -> np.ndarray:
    """Seasonal demand: winter peak, summer dip, mild growth over time."""
    m = months.month.to_numpy()
    seasonal = 1.0 + 0.18 * np.cos((m - 1) / 12 * 2 * np.pi)
    growth = 1.0 + 0.012 * np.arange(len(months))
    weights: np.ndarray = seasonal * growth
    return weights


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 6501])

    fac = _dims.facilities(seed)
    n_fac = len(fac)

    # Facility personality: lognormal wait multiplier, a few clearly struggling.
    fac_mult = rng.lognormal(0.0, 0.14, n_fac)
    struggling = rng.choice(n_fac, size=STRUGGLING_COUNT, replace=False)
    fac_mult[struggling] *= rng.uniform(1.9, 2.6, STRUGGLING_COUNT)
    drift = np.zeros(n_fac)  # struggling sites get worse over time
    drift[struggling] = rng.uniform(0.25, 0.5, STRUGGLING_COUNT)
    # Facility volume weight (medical centers larger than clinics).
    ftype = fac["facility_type"].to_numpy()
    size = np.where(ftype == "VAMC", 3.0, np.where(ftype == "CBOC", 1.0, 0.4))
    size = size * rng.uniform(0.7, 1.3, n_fac)

    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    mw = _month_weights(months)
    month_idx = rng.choice(len(months), size=n, p=mw / mw.sum())
    fac_idx = rng.choice(n_fac, size=n, p=size / size.sum())
    clinic_idx = rng.choice(len(CLINIC_TYPES), size=n, p=CLINIC_WEIGHTS)
    is_new = rng.random(n) < NEW_PATIENT_SHARE

    starts = months[month_idx]
    day_off = (rng.random(n) * starts.days_in_month.to_numpy()).astype(int)
    dates = starts + pd.to_timedelta(day_off, unit="D")

    t = month_idx / (len(months) - 1)  # 0..1 over the window
    cal_month = starts.month.to_numpy()
    base = np.array([BASE_NEW_WAIT[c] for c in CLINIC_TYPES])[clinic_idx]
    winter = 1.0 + 0.10 * np.cos((cal_month - 1) / 12 * 2 * np.pi)
    mh_surge = np.where((clinic_idx == 1) & np.isin(cal_month, (1, 2)), 1.15, 1.0)
    improve = 1.0 - 0.20 * t  # network-wide improvement across FY24-FY26
    mean = (
        base
        * np.where(is_new, 1.0, ESTABLISHED_FACTOR)
        * fac_mult[fac_idx]
        * (improve + drift[fac_idx] * t)
        * winter
        * mh_surge
    )
    shape = 2.5
    wait = np.maximum(0, np.round(rng.gamma(shape, mean / shape))).astype(int)
    standard = np.array([STANDARD_DAYS[c] for c in CLINIC_TYPES])[clinic_idx]

    appts = pd.DataFrame(
        {
            "appointment_id": [f"APT{i + 1:08d}" for i in range(n)],
            "facility_id": fac["facility_id"].to_numpy()[fac_idx],
            "appointment_date": dates.strftime("%Y-%m-%d"),
            "clinic_type": np.array(CLINIC_TYPES)[clinic_idx],
            "patient_type": np.where(is_new, "New", "Established"),
            "wait_days": wait,
            "standard_days": standard,
            "within_standard": wait <= standard,
        },
        columns=APPT_COLUMNS,
    )
    appts = appts.sort_values(["appointment_date", "appointment_id"], kind="stable")
    appts = appts.reset_index(drop=True)
    return {
        "bronze_va_access_facilities": fac.copy(),
        "bronze_va_access_appointments": appts,
    }
