"""Synthetic VA-style women veterans' health metrics by facility and month.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Only facility-month aggregate counts are emitted.

Story baked into the data: the enrolled women veteran population grows about
5 percent a year, women's health primary care provider coverage and the
mammography screening rate both improve, maternity care coordination within 7
days improves, and a set of rural-leaning facilities has thin provider coverage.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_women"
STEMS = ["bronze_va_women_facilities", "bronze_va_women_facility_monthly"]
DEFAULT_COUNT = 6_120
MAX_COUNT = 500_000

MONTHLY_COLUMNS = [
    "record_id",
    "facility_id",
    "month",
    "enrolled_women_veterans",
    "wh_pcp_count",
    "women_with_wh_pcp",
    "maternity_referrals",
    "maternity_coordinated_7d",
    "mammography_eligible",
    "mammography_screened",
]


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 8401])

    fac = _dims.facilities(seed)
    n_fac = len(fac)
    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    n_m = len(months)
    ftype = fac["facility_type"].to_numpy()
    size = np.where(ftype == "VAMC", 3.0, np.where(ftype == "CBOC", 1.0, 0.25))
    size = size * rng.uniform(0.7, 1.3, n_fac)
    thin = np.zeros(n_fac)
    thin[rng.choice(n_fac, size=14, replace=False)] = 1.0

    total = n_fac * n_m
    idx = np.arange(total)
    if n < total:
        idx = np.sort(rng.choice(total, size=n, replace=False))
    f_idx, m_idx = idx // n_m, idx % n_m
    t = m_idx / (n_m - 1)
    fid = fac["facility_id"].to_numpy()[f_idx]
    tag = months.strftime("%Y%m").to_numpy()[m_idx]

    enrolled = rng.poisson(520 * size[f_idx] * (1.0 + 0.15 * t)) + 5
    providers = np.maximum(
        0, np.round(enrolled / 260.0 * (0.8 + 0.4 * t) * (1.0 - 0.6 * thin[f_idx]))
    ).astype(int)
    cov_rate = np.clip(0.58 + 0.17 * t - 0.25 * thin[f_idx], 0.05, 0.98)
    covered = rng.binomial(enrolled, cov_rate)
    mat_ref = rng.poisson(0.012 * enrolled * 10 / 12 + 0.2)
    coord_rate = np.clip(0.66 + 0.16 * t - 0.12 * thin[f_idx], 0.05, 0.98)
    coordinated = rng.binomial(mat_ref, coord_rate)
    eligible = rng.binomial(enrolled, 0.34)
    mammo_rate = np.clip(0.72 + 0.08 * t - 0.07 * thin[f_idx], 0.05, 0.98)
    screened = rng.binomial(eligible, mammo_rate)

    df = pd.DataFrame(
        {
            "record_id": [f"{a}-{b}" for a, b in zip(fid, tag, strict=True)],
            "facility_id": fid,
            "month": months.strftime("%Y-%m-%d").to_numpy()[m_idx],
            "enrolled_women_veterans": enrolled,
            "wh_pcp_count": providers,
            "women_with_wh_pcp": covered,
            "maternity_referrals": mat_ref,
            "maternity_coordinated_7d": coordinated,
            "mammography_eligible": eligible,
            "mammography_screened": screened,
        },
        columns=MONTHLY_COLUMNS,
    )
    return {
        "bronze_va_women_facilities": fac.copy(),
        "bronze_va_women_facility_monthly": df,
    }
