"""Synthetic VA-style pharmacy fills and opioid safety metrics (facility level, aggregates).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Only facility-month aggregate counts are
emitted; there are no prescriber or patient rows.

Story baked into the data: the high-dose share falls and naloxone
co-prescribing rises across FY24-FY26, concurrent benzodiazepine use falls,
mail-order share of fills grows, and a handful of facilities lag on safety.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_pharmacy"
STEMS = [
    "bronze_va_pharmacy_facilities",
    "bronze_va_pharmacy_opioid_safety",
    "bronze_va_pharmacy_fills",
]
DEFAULT_COUNT = 6_120
MAX_COUNT = 500_000
CHANNELS = ("Mail Order", "Window")

FILL_COLUMNS = [
    "record_id",
    "facility_id",
    "month",
    "channel",
    "fills",
    "days_supply_total",
    "opioid_fills",
]
SAFETY_COLUMNS = [
    "record_id",
    "facility_id",
    "month",
    "opioid_patients",
    "high_dose_patients",
    "naloxone_coprescribed",
    "benzo_concurrent",
]


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 8001])

    fac = _dims.facilities(seed)
    n_fac = len(fac)
    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    n_m = len(months)
    ftype = fac["facility_type"].to_numpy()
    size = np.where(ftype == "VAMC", 3.0, np.where(ftype == "CBOC", 1.0, 0.1))
    size = size * rng.uniform(0.7, 1.3, n_fac)
    laggard = np.zeros(n_fac)
    laggard[rng.choice(n_fac, size=9, replace=False)] = 1.0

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

    # Opioid safety counts (facility level).
    opioid = rng.poisson(160 * size[f_idx] * (1.0 - 0.08 * t)) + 1
    high_rate = np.clip(0.085 - 0.03 * t + 0.03 * laggard[f_idx], 0.005, 0.5)
    nalox_rate = np.clip(0.30 + 0.35 * t - 0.12 * laggard[f_idx], 0.02, 0.98)
    benzo_rate = np.clip(0.105 - 0.035 * t + 0.02 * laggard[f_idx], 0.005, 0.5)
    safety = pd.DataFrame(
        {
            "record_id": rec,
            "facility_id": fid,
            "month": mstr,
            "opioid_patients": opioid,
            "high_dose_patients": rng.binomial(opioid, high_rate),
            "naloxone_coprescribed": rng.binomial(opioid, nalox_rate),
            "benzo_concurrent": rng.binomial(opioid, benzo_rate),
        },
        columns=SAFETY_COLUMNS,
    )

    # Fills by channel: mail-order share grows from 0.55 to 0.68.
    mail_share = 0.55 + 0.13 * t
    total_fills = rng.poisson(2400 * size[f_idx]) + 2
    mail = rng.binomial(total_fills, mail_share)
    fill_counts = np.concatenate([mail, total_fills - mail])
    rep = np.tile(np.arange(len(idx)), 2)
    chan = np.repeat(np.arange(2), len(idx))
    days_mean = np.where(chan == 0, 78.0, 34.0)
    opioid_share = np.where(chan == 0, 0.025, 0.07)
    fills = pd.DataFrame(
        {
            "record_id": [
                f"{rec[r]}-{CHANNELS[c][:1]}" for r, c in zip(rep, chan, strict=True)
            ],
            "facility_id": fid[rep],
            "month": mstr[rep],
            "channel": np.array(CHANNELS)[chan],
            "fills": fill_counts,
            "days_supply_total": np.round(
                fill_counts * days_mean * rng.uniform(0.95, 1.05, len(rep))
            ).astype(int),
            "opioid_fills": rng.binomial(fill_counts, opioid_share),
        },
        columns=FILL_COLUMNS,
    )
    fills = fills.sort_values(["month", "record_id"], kind="stable").reset_index(
        drop=True
    )
    return {
        "bronze_va_pharmacy_facilities": fac.copy(),
        "bronze_va_pharmacy_fills": fills,
        "bronze_va_pharmacy_opioid_safety": safety,
    }
