"""Synthetic VA-style caregiver support program applications and stipend payments.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Applications carry no personal identifiers.

Story baked into the data: applications grow across FY24-FY26, the approval
rate rises and decision days fall as processing improves, tier 3 is the
smallest tier but the largest stipend, and a few facilities are slow to decide.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_caregiver"
STEMS = [
    "bronze_va_caregiver_facilities",
    "bronze_va_caregiver_applications",
    "bronze_va_caregiver_payments",
]
DEFAULT_COUNT = 30_000
MAX_COUNT = 500_000
MAX_PAYMENT_MONTHS = 6

STATUSES = ("Approved", "Denied", "Pending")
TIERS = ("Tier 1", "Tier 2", "Tier 3")
NO_TIER = "Not Assigned"
TIER_WEIGHTS = (0.30, 0.52, 0.18)
# Mean monthly stipend (USD, synthetic) by tier.
TIER_STIPEND = (850.0, 1650.0, 2500.0)

APPLICATION_COLUMNS = [
    "application_id",
    "facility_id",
    "application_date",
    "decision_date",
    "status",
    "program_tier",
    "decision_days",
]
PAYMENT_COLUMNS = [
    "payment_id",
    "application_id",
    "facility_id",
    "payment_month",
    "program_tier",
    "stipend_amount",
]


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 8201])

    fac = _dims.facilities(seed)
    n_fac = len(fac)
    ftype = fac["facility_type"].to_numpy()
    size = np.where(ftype == "VAMC", 3.0, np.where(ftype == "CBOC", 1.0, 0.05))
    size = size * rng.uniform(0.7, 1.3, n_fac)
    slow = np.ones(n_fac)
    slow[rng.choice(n_fac, size=10, replace=False)] = rng.uniform(1.6, 2.2, 10)

    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    mw = 1.0 + 0.03 * np.arange(len(months))
    month_idx = rng.choice(len(months), size=n, p=mw / mw.sum())
    t = month_idx / (len(months) - 1)
    fac_idx = rng.choice(n_fac, size=n, p=size / size.sum())

    starts = months[month_idx]
    day_off = (rng.random(n) * starts.days_in_month.to_numpy()).astype(int)
    app_dates = starts + pd.to_timedelta(day_off, unit="D")

    mean_days = 58.0 * slow[fac_idx] * (1.0 - 0.35 * t)
    days = np.maximum(5, np.round(rng.gamma(3.0, mean_days / 3.0))).astype(int)
    dec_dates = app_dates + pd.to_timedelta(days, unit="D")
    decided = dec_dates <= pd.Timestamp(_dims.FY_END)

    approve = rng.random(n) < (0.54 + 0.12 * t)
    status_idx = np.where(~decided, 2, np.where(approve, 0, 1))
    tier_idx = rng.choice(3, size=n, p=TIER_WEIGHTS)
    approved = status_idx == 0

    apps = pd.DataFrame(
        {
            "application_id": [f"CG{i + 1:08d}" for i in range(n)],
            "facility_id": fac["facility_id"].to_numpy()[fac_idx],
            "application_date": app_dates.strftime("%Y-%m-%d"),
            "decision_date": np.where(decided, dec_dates.strftime("%Y-%m-%d"), None),
            "status": np.array(STATUSES)[status_idx],
            "program_tier": np.where(approved, np.array(TIERS)[tier_idx], NO_TIER),
            "decision_days": np.where(decided, days, np.nan),
        },
        columns=APPLICATION_COLUMNS,
    )
    apps = apps.sort_values(["application_date", "application_id"], kind="stable")
    apps = apps.reset_index(drop=True)

    # Stipend payments: up to MAX_PAYMENT_MONTHS monthly payments after approval.
    a_idx = np.flatnonzero(approved)
    first = (dec_dates[a_idx] + pd.offsets.MonthBegin(1)).normalize()
    first = pd.DatetimeIndex(first)
    last = pd.Timestamp(_dims.FY_END)
    avail = ((last.year - first.year) * 12 + (last.month - first.month) + 1).to_numpy()
    n_pay = np.clip(avail, 0, MAX_PAYMENT_MONTHS)
    rep = np.repeat(a_idx, n_pay)
    k = (
        np.concatenate([np.arange(c) for c in n_pay])
        if n_pay.sum()
        else np.array([], int)
    )
    first_rep = np.repeat(first.to_numpy(), n_pay)
    pay_month = pd.DatetimeIndex(
        [
            pd.Timestamp(d) + pd.DateOffset(months=int(i))
            for d, i in zip(first_rep, k, strict=True)
        ]
    )
    stipend = np.array(TIER_STIPEND)[tier_idx[rep]] * rng.uniform(0.92, 1.08, len(rep))
    pay = pd.DataFrame(
        {
            "payment_id": [f"PAY{i + 1:09d}" for i in range(len(rep))],
            "application_id": apps_id(n)[rep],
            "facility_id": fac["facility_id"].to_numpy()[fac_idx[rep]],
            "payment_month": pay_month.strftime("%Y-%m-%d"),
            "program_tier": np.array(TIERS)[tier_idx[rep]],
            "stipend_amount": np.round(stipend, 2),
        },
        columns=PAYMENT_COLUMNS,
    )
    pay = pay.sort_values(["payment_month", "payment_id"], kind="stable")
    pay = pay.reset_index(drop=True)
    return {
        "bronze_va_caregiver_facilities": fac.copy(),
        "bronze_va_caregiver_applications": apps,
        "bronze_va_caregiver_payments": pay,
    }


def apps_id(n: int) -> np.ndarray:
    """Application ids in generation order (before the date sort)."""
    return np.array([f"CG{i + 1:08d}" for i in range(n)])
