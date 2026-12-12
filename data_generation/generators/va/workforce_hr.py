"""Synthetic workforce / HR dataset for the VA Mission Showcase (NN 86).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Employees carry invented IDs only; there are no
names, no real positions and no real facilities.

Story baked into the data:

* clinical occupations (nurse, mental health) lose staff faster than others, and
  their attrition steps up in the last fiscal year;
* the same occupations carry the highest vacancy rates and the longest time to
  fill, so vacancy and attrition tell one story;
* a share of employees are veterans, higher in claims and police roles.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_workforce"
STEMS = ["bronze_va_workforce_employees", "bronze_va_workforce_vacancies"]
DEFAULT_COUNT = 40_000

OCCUPATIONS = (
    "Registered Nurse",
    "Physician",
    "Mental Health Clinician",
    "Medical Support Assistant",
    "Claims Examiner",
    "IT Specialist",
    "Police Officer",
    "Administrative",
)
_OCC_SHARE = np.array([0.24, 0.08, 0.07, 0.17, 0.12, 0.08, 0.05, 0.19])
# annual attrition rate before / after the switch month (index into the window)
_ATTR_BEFORE = (0.12, 0.08, 0.13, 0.16, 0.11, 0.08, 0.12, 0.07)
_ATTR_AFTER = (0.19, 0.09, 0.22, 0.17, 0.11, 0.08, 0.12, 0.07)
_SWITCH_MONTH = 24  # FY26 starts 24 months into the window
_VETERAN_P = (0.25, 0.20, 0.22, 0.38, 0.45, 0.30, 0.60, 0.33)
_VACANCY_BASE = (0.11, 0.14, 0.17, 0.07, 0.06, 0.09, 0.08, 0.05)
_DAYS_TO_FILL = (78, 112, 104, 55, 62, 70, 66, 48)
_AUTH_PER_FACILITY = {"VAMC": 60, "CBOC": 12, "Vet Center": 5}
_OCC_AUTH_WEIGHT = _OCC_SHARE

GRADE_BANDS = ("GS-1 to GS-7", "GS-8 to GS-11", "GS-12 to GS-13", "GS-14 and above")
_GRADE_P = {
    "Registered Nurse": (0.05, 0.60, 0.33, 0.02),
    "Physician": (0.0, 0.0, 0.35, 0.65),
    "Mental Health Clinician": (0.02, 0.38, 0.55, 0.05),
    "Medical Support Assistant": (0.62, 0.36, 0.02, 0.0),
    "Claims Examiner": (0.25, 0.60, 0.14, 0.01),
    "IT Specialist": (0.05, 0.40, 0.45, 0.10),
    "Police Officer": (0.30, 0.60, 0.09, 0.01),
    "Administrative": (0.40, 0.40, 0.17, 0.03),
}
SEPARATION_REASONS = ("Resignation", "Retirement", "Transfer", "End of Appointment")
_REASON_P = (0.50, 0.25, 0.17, 0.08)
N_QUARTERS = 12


def _employees(seed: int, n: int) -> pd.DataFrame:
    rng = np.random.default_rng([seed, 86, 1])
    fac = _dims.facilities(seed)
    weight = fac["facility_type"].map({"VAMC": 6.0, "CBOC": 1.5, "Vet Center": 0.6})
    p = (weight / weight.sum()).to_numpy()
    fidx = rng.choice(len(fac), size=n, p=p)
    occ_idx = rng.choice(len(OCCUPATIONS), size=n, p=_OCC_SHARE / _OCC_SHARE.sum())

    start = pd.Timestamp(_dims.FY_START)
    end = pd.Timestamp(_dims.FY_END)
    window_days = (end - start).days
    incumbent = rng.random(n) < 0.78
    back_days = rng.integers(30, 365 * 22, size=n)
    new_days = rng.integers(0, window_days, size=n)
    epoch_day = (start - pd.Timestamp("1970-01-01")).days
    hire = np.where(incumbent, epoch_day - back_days, epoch_day + new_days)
    hire_ts = pd.to_datetime(hire, unit="D")
    start_month = np.where(
        incumbent,
        0.0,
        new_days / 30.4375,
    )

    before = np.array(_ATTR_BEFORE)[occ_idx]
    after = np.array(_ATTR_AFTER)[occ_idx]
    t1 = start_month + rng.exponential(12.0 / before)
    late_start = np.maximum(start_month, _SWITCH_MONTH)
    t2 = late_start + rng.exponential(12.0 / after)
    sep_month = np.where(t1 < _SWITCH_MONTH, t1, t2)
    sep_days = np.floor(sep_month * 30.4375).astype(int)
    sep_ts = start + pd.to_timedelta(sep_days, unit="D")
    separated = (sep_ts <= end) & (sep_ts >= hire_ts)
    sep_str = np.where(
        separated, sep_ts.strftime("%Y-%m-%d"), np.array(None, dtype=object)
    )
    reason = np.where(
        separated,
        rng.choice(SEPARATION_REASONS, size=n, p=_REASON_P),
        np.array(None, dtype=object),
    )

    grade = np.empty(n, dtype=object)
    for i, occ in enumerate(OCCUPATIONS):
        m = occ_idx == i
        grade[m] = rng.choice(GRADE_BANDS, size=int(m.sum()), p=_GRADE_P[occ])

    return pd.DataFrame(
        {
            "employee_id": [f"E{i + 1:07d}" for i in range(n)],
            "facility_id": fac["facility_id"].to_numpy()[fidx],
            "network_id": fac["network_id"].to_numpy()[fidx],
            "state": fac["state"].to_numpy()[fidx],
            "occupation": np.array(OCCUPATIONS)[occ_idx],
            "grade_band": grade,
            "is_veteran": (rng.random(n) < np.array(_VETERAN_P)[occ_idx]).astype(int),
            "hire_date": hire_ts.strftime("%Y-%m-%d"),
            "separation_date": sep_str,
            "separation_reason": reason,
        }
    )


def _vacancies(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng([seed, 86, 2])
    fac = _dims.facilities(seed)
    quarters = [
        pd.Timestamp(_dims.FY_START) + pd.DateOffset(months=3 * i)
        for i in range(N_QUARTERS)
    ]
    # persistent facility strain: some sites are harder to staff
    strain = rng.normal(0.0, 0.03, size=len(fac))
    rows = []
    for fi, f in enumerate(fac.itertuples(index=False)):
        base_auth = _AUTH_PER_FACILITY[str(f.facility_type)]
        for oi, occ in enumerate(OCCUPATIONS):
            authorized = max(1, round(base_auth * _OCC_AUTH_WEIGHT[oi] * 2.0))
            for qi, q in enumerate(quarters):
                trend = 0.012 * qi if oi in (0, 2) else 0.003 * qi
                rate = float(
                    np.clip(_VACANCY_BASE[oi] + strain[fi] + trend, 0.0, 0.6)
                    + rng.normal(0.0, 0.01)
                )
                rate = min(max(rate, 0.0), 0.7)
                filled = round(authorized * (1.0 - rate))
                rows.append(
                    {
                        "facility_id": f.facility_id,
                        "network_id": f.network_id,
                        "state": f.state,
                        "occupation": occ,
                        "quarter_start": q.strftime("%Y-%m-%d"),
                        "authorized_positions": int(authorized),
                        "filled_positions": filled,
                        "avg_days_to_fill": round(
                            _DAYS_TO_FILL[oi] * (1.0 + 4.0 * rate)
                            + float(rng.normal(0, 4)),
                            1,
                        ),
                    }
                )
    return pd.DataFrame(rows)


def build(output_dir: Path | None, seed: int, records: int) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; never writes files."""
    n = max(int(records), 50)
    return {
        "bronze_va_workforce_employees": _employees(seed, n)
        .iloc[:records]
        .reset_index(drop=True),
        "bronze_va_workforce_vacancies": _vacancies(seed),
    }
