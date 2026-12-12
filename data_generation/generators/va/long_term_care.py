"""Synthetic VA-style long-term care census and home-based primary care enrolment.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Only facility-month aggregate counts are emitted.

Story baked into the data: community living center census recovers toward
capacity, quality star scores drift up, home-based primary care enrolment grows
(a shift from institutional to home-based care), and a handful of centers run
chronically low.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_ltc"
STEMS = [
    "bronze_va_ltc_facilities",
    "bronze_va_ltc_clc_census",
    "bronze_va_ltc_hbpc",
]
DEFAULT_COUNT = 6_120
MAX_COUNT = 500_000

CLC_COLUMNS = [
    "record_id",
    "facility_id",
    "month",
    "bed_capacity",
    "avg_daily_census",
    "admissions",
    "discharges",
    "quality_star",
]
HBPC_COLUMNS = [
    "record_id",
    "facility_id",
    "month",
    "hbpc_capacity",
    "hbpc_enrolled",
    "hbpc_visits",
]


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 8501])

    fac = _dims.facilities(seed)
    n_fac = len(fac)
    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    n_m = len(months)
    ftype = fac["facility_type"].to_numpy()
    is_vamc = ftype == "VAMC"
    beds = np.where(is_vamc, rng.integers(40, 130, n_fac), 0)
    base_occ = rng.uniform(0.74, 0.90, n_fac)
    base_occ[rng.choice(n_fac, size=10, replace=False)] = rng.uniform(0.55, 0.66, 10)
    base_star = np.clip(rng.normal(3.3, 0.7, n_fac), 1, 5)
    hbpc_cap = np.where(
        is_vamc, rng.integers(60, 240, n_fac), rng.integers(0, 30, n_fac)
    )

    total = n_fac * n_m
    idx = np.arange(total)
    if n < total:
        idx = np.sort(rng.choice(total, size=n, replace=False))
    f_idx, m_idx = idx // n_m, idx % n_m
    t = m_idx / (n_m - 1)
    fid = fac["facility_id"].to_numpy()[f_idx]
    mstr = months.strftime("%Y-%m-%d").to_numpy()[m_idx]
    tag = months.strftime("%Y%m").to_numpy()[m_idx]
    rec = np.array([f"{a}-{b}" for a, b in zip(fid, tag, strict=True)])

    # Community living centers exist only at VAMC-type facilities.
    keep = is_vamc[f_idx]
    b = beds[f_idx][keep]
    occ = np.clip(
        base_occ[f_idx][keep] + 0.05 * t[keep] + rng.normal(0, 0.015, keep.sum()),
        0.3,
        0.99,
    )
    adc = np.minimum(b, np.round(b * occ)).astype(int)
    star = np.clip(
        np.round(
            base_star[f_idx][keep] + 0.5 * t[keep] + rng.normal(0, 0.4, keep.sum())
        ),
        1,
        5,
    )
    clc = pd.DataFrame(
        {
            "record_id": rec[keep],
            "facility_id": fid[keep],
            "month": mstr[keep],
            "bed_capacity": b,
            "avg_daily_census": adc,
            "admissions": rng.poisson(adc * 0.22),
            "discharges": rng.poisson(adc * 0.21),
            "quality_star": star.astype(int),
        },
        columns=CLC_COLUMNS,
    )

    cap = hbpc_cap[f_idx]
    enr_rate = np.clip(0.62 + 0.20 * t + rng.normal(0, 0.03, len(idx)), 0.2, 1.0)
    enrolled = np.round(cap * enr_rate).astype(int)
    hbpc = pd.DataFrame(
        {
            "record_id": rec,
            "facility_id": fid,
            "month": mstr,
            "hbpc_capacity": cap,
            "hbpc_enrolled": enrolled,
            "hbpc_visits": rng.poisson(enrolled * 1.4),
        },
        columns=HBPC_COLUMNS,
    )
    return {
        "bronze_va_ltc_facilities": fac.copy(),
        "bronze_va_ltc_clc_census": clc,
        "bronze_va_ltc_hbpc": hbpc,
    }
