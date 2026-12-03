"""Synthetic VA-style Veteran Readiness and Employment applicants and counselors.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Applicants, counselors, tracks and outcomes are
invented.

Story baked into the data: most applicants are found entitled, entitlement
decisions speed up across FY24-FY26, a minority of counselors carry far larger
caseloads than the rest, and older cases are far more likely to be
rehabilitated or employed than recent ones.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_vre"
STEMS = [
    "bronze_va_vre_counselors",
    "bronze_va_vre_applicants",
]
DEFAULT_COUNT = 30_000
MAX_COUNT = 500_000
MAX_COUNSELORS = 120
TARGET_CASELOAD = 125

TRACKS = (
    "Reemployment",
    "Rapid Access to Employment",
    "Self-Employment",
    "Long-Term Employment Services",
    "Independent Living",
)
TRACK_WEIGHTS = (0.10, 0.34, 0.06, 0.40, 0.10)
CASE_STATUSES = (
    "Pending Decision",
    "Not Entitled",
    "Plan Active",
    "Rehabilitated",
    "Discontinued",
)
ENTITLED_SHARE = 0.74
EMPLOYED_SHARE = 0.85

COUNSELOR_COLUMNS = ["counselor_id", "state", "target_caseload"]
APPLICANT_COLUMNS = [
    "applicant_id",
    "application_date",
    "state",
    "counselor_id",
    "track",
    "decision_date",
    "days_to_decision",
    "case_status",
    "employed",
]


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 7401])

    n_c = int(max(5, min(MAX_COUNSELORS, n // 100)))
    c_state = rng.choice(_dims.STATES, size=n_c)
    counselors = pd.DataFrame(
        {
            "counselor_id": [f"CNS{i + 1:04d}" for i in range(n_c)],
            "state": c_state,
            "target_caseload": np.full(n_c, TARGET_CASELOAD),
        },
        columns=COUNSELOR_COLUMNS,
    )
    # A few counselors take a much larger share of applicants.
    cw = rng.uniform(0.7, 1.3, n_c)
    cw[rng.choice(n_c, size=max(1, n_c // 10), replace=False)] *= 2.6
    c_idx = rng.choice(n_c, size=n, p=cw / cw.sum())

    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    mw = 1.0 + 0.01 * np.arange(len(months))
    midx = rng.choice(len(months), size=n, p=mw / mw.sum())
    t = midx / (len(months) - 1)
    starts = months[midx]
    off = (rng.random(n) * starts.days_in_month.to_numpy()).astype(int)
    app = starts + pd.to_timedelta(off, unit="D")

    days = np.maximum(1, np.round(rng.gamma(3.0, 48.0 * (1.0 - 0.3 * t) / 3.0)))
    days = days.astype(int)
    dec = app + pd.to_timedelta(days, unit="D")
    pending = np.asarray(dec > pd.Timestamp(_dims.FY_END))
    entitled = rng.random(n) < ENTITLED_SHARE

    # Entitled cases mature: only older plans can be rehabilitated or discontinued.
    elapsed = np.asarray((pd.Timestamp(_dims.FY_END) - dec).days)
    u = rng.random(n)
    mature = elapsed > 240
    p_rehab = np.where(mature, 0.52, 0.06)
    p_disc = np.where(mature, 0.18, 0.04)
    plan = np.where(
        u < p_rehab,
        "Rehabilitated",
        np.where(u < p_rehab + p_disc, "Discontinued", "Plan Active"),
    )
    status = np.where(
        pending, "Pending Decision", np.where(entitled, plan, "Not Entitled")
    )
    employed = (status == "Rehabilitated") & (rng.random(n) < EMPLOYED_SHARE)

    app_df = pd.DataFrame(
        {
            "applicant_id": [f"VRE{i + 1:08d}" for i in range(n)],
            "application_date": app.strftime("%Y-%m-%d"),
            "state": c_state[c_idx],
            "counselor_id": counselors["counselor_id"].to_numpy()[c_idx],
            "track": rng.choice(TRACKS, size=n, p=TRACK_WEIGHTS),
            "decision_date": np.where(pending, None, dec.strftime("%Y-%m-%d")),
            "days_to_decision": np.where(pending, np.nan, days),
            "case_status": status,
            "employed": employed,
        },
        columns=APPLICANT_COLUMNS,
    )
    app_df = app_df.sort_values(["application_date", "applicant_id"], kind="stable")
    app_df = app_df.reset_index(drop=True)
    return {
        "bronze_va_vre_counselors": counselors,
        "bronze_va_vre_applicants": app_df,
    }
