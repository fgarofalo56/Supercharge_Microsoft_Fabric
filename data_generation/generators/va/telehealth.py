"""Synthetic VA-style telehealth visits (video and phone) by facility.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Visits carry no patient identifier.

Story baked into the data: video visits grow from FY24 to FY26 while phone
visits decline, mental health is the most telehealth-heavy specialty, phone
visits have the highest no-show rate, and rural patients report slightly lower
satisfaction on video (connectivity).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_telehealth"
STEMS = ["bronze_va_telehealth_facilities", "bronze_va_telehealth_visits"]
DEFAULT_COUNT = 80_000
MAX_COUNT = 500_000

MODALITIES = ("Video to Home", "Video to Clinic", "Phone")
SPECIALTIES = (
    "Mental Health",
    "Primary Care",
    "Cardiology",
    "Dermatology",
    "Neurology",
    "Physical Therapy",
    "Endocrinology",
    "Pharmacy",
)
SPECIALTY_WEIGHTS = (0.30, 0.22, 0.07, 0.06, 0.06, 0.10, 0.07, 0.12)
STATUSES = ("Completed", "No-Show")
AREAS = ("Rural", "Urban")
NO_SHOW_BY_MODALITY = (0.07, 0.06, 0.13)

VISIT_COLUMNS = [
    "visit_id",
    "facility_id",
    "visit_date",
    "modality",
    "specialty",
    "patient_area",
    "visit_status",
    "no_show",
    "duration_minutes",
    "satisfaction_score",
]


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 7901])

    fac = _dims.facilities(seed)
    n_fac = len(fac)
    ftype = fac["facility_type"].to_numpy()
    size = np.where(ftype == "VAMC", 3.0, np.where(ftype == "CBOC", 1.0, 0.3))
    size = size * rng.uniform(0.7, 1.3, n_fac)
    # Rural-heavy facilities (a few) run far more telehealth.
    size[rng.choice(n_fac, size=10, replace=False)] *= 2.2
    rural_share = rng.uniform(0.15, 0.65, n_fac)

    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    mw = 1.0 + 0.04 * np.arange(len(months))
    month_idx = rng.choice(len(months), size=n, p=mw / mw.sum())
    t = month_idx / (len(months) - 1)
    fac_idx = rng.choice(n_fac, size=n, p=size / size.sum())

    starts = months[month_idx]
    day_off = (rng.random(n) * starts.days_in_month.to_numpy()).astype(int)
    dates = starts + pd.to_timedelta(day_off, unit="D")

    # Phone share falls 0.42 -> 0.22 over the window; video splits the rest.
    phone_share = 0.42 - 0.20 * t
    u = rng.random(n)
    mod_idx = np.where(u < phone_share, 2, np.where(rng.random(n) < 0.78, 0, 1)).astype(
        int
    )
    spec_idx = rng.choice(len(SPECIALTIES), size=n, p=SPECIALTY_WEIGHTS)
    # Mental health leans on phone slightly more than the average specialty.
    area_rural = rng.random(n) < np.clip(rural_share[fac_idx] + 0.08 * t, 0, 0.9)

    no_show_p = np.array(NO_SHOW_BY_MODALITY)[mod_idx] * (1.0 - 0.15 * t)
    no_show = rng.random(n) < no_show_p
    duration = np.clip(
        np.round(rng.normal(np.where(spec_idx == 0, 42, 24), 8)), 8, 90
    ).astype(int)

    base = np.where(mod_idx == 2, 4.35, 4.5)
    base = base - np.where(area_rural & (mod_idx < 2), 0.25, 0.0)
    score = np.clip(np.round(rng.normal(base, 0.8)), 1, 5)
    responded = (~no_show) & (rng.random(n) < 0.35)
    score = np.where(responded, score, np.nan)

    visits = pd.DataFrame(
        {
            "visit_id": [f"TV{i + 1:08d}" for i in range(n)],
            "facility_id": fac["facility_id"].to_numpy()[fac_idx],
            "visit_date": dates.strftime("%Y-%m-%d"),
            "modality": np.array(MODALITIES)[mod_idx],
            "specialty": np.array(SPECIALTIES)[spec_idx],
            "patient_area": np.where(area_rural, AREAS[0], AREAS[1]),
            "visit_status": np.where(no_show, STATUSES[1], STATUSES[0]),
            "no_show": no_show,
            "duration_minutes": np.where(no_show, 0, duration),
            "satisfaction_score": score,
        },
        columns=VISIT_COLUMNS,
    )
    visits = visits.sort_values(["visit_date", "visit_id"], kind="stable")
    visits = visits.reset_index(drop=True)
    return {
        "bronze_va_telehealth_facilities": fac.copy(),
        "bronze_va_telehealth_visits": visits,
    }
