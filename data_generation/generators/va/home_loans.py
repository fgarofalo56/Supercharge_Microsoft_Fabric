"""Synthetic VA-style home loan guaranty volume, funding fees and defaults.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Loans, amounts, fee rates and outcomes are
invented.

Story baked into the data: purchase loans dominate volume, a share of loans is
fee-exempt, appraisal turnaround improves across FY24-FY26, and the share of
defaults that end in foreclosure falls as foreclosure-avoidance options grow.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_homeloan"
STEMS = [
    "bronze_va_homeloan_loans",
    "bronze_va_homeloan_defaults",
]
DEFAULT_COUNT = 40_000
MAX_COUNT = 500_000

PURPOSES = ("Purchase", "Interest Rate Reduction Refi", "Cash-Out Refi")
PURPOSE_WEIGHTS = (0.58, 0.24, 0.18)
PURPOSE_MEAN_AMOUNT = (360_000.0, 280_000.0, 315_000.0)
# Synthetic funding-fee rates by purpose (fraction of loan amount).
FEE_RATE = (0.0215, 0.005, 0.0215)
FEE_EXEMPT_SHARE = 0.18
APPRAISAL_TARGET_DAYS = 10
DEFAULT_RATE = 0.05

OUTCOMES = (
    "Cured",
    "Repayment Plan",
    "Loan Modification",
    "Short Sale",
    "Deed in Lieu",
    "Foreclosure",
)
AVOIDANCE_WEIGHTS = (0.28, 0.24, 0.28, 0.10, 0.10)  # all non-foreclosure outcomes

LOAN_COLUMNS = [
    "loan_id",
    "state",
    "loan_purpose",
    "guaranty_date",
    "loan_amount",
    "fee_exempt",
    "funding_fee",
    "appraisal_days",
    "appraisal_within_10",
]
DEFAULT_COLUMNS = [
    "default_id",
    "loan_id",
    "state",
    "loan_purpose",
    "default_date",
    "outcome",
    "foreclosure_avoided",
    "days_to_resolution",
]


def _state_weights() -> np.ndarray:
    w = np.ones(len(_dims.STATES))
    for i, st in enumerate(_dims.STATES):
        if st in ("TX", "FL", "CA", "VA", "NC", "GA", "CO", "WA"):
            w[i] = 3.0
    return np.asarray(w / w.sum())


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 7301])

    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    mw = (1.0 + 0.15 * np.cos((months.month.to_numpy() - 6) / 12 * 2 * np.pi)) * (
        1.0 + 0.01 * np.arange(len(months))
    )
    midx = rng.choice(len(months), size=n, p=mw / mw.sum())
    t = midx / (len(months) - 1)
    starts = months[midx]
    off = (rng.random(n) * starts.days_in_month.to_numpy()).astype(int)
    gdates = starts + pd.to_timedelta(off, unit="D")

    purpose_idx = rng.choice(len(PURPOSES), size=n, p=PURPOSE_WEIGHTS)
    mean_amt = np.array(PURPOSE_MEAN_AMOUNT)[purpose_idx]
    amount = np.round(mean_amt * rng.lognormal(-0.08, 0.35, n) / 1000.0) * 1000.0
    exempt = rng.random(n) < FEE_EXEMPT_SHARE
    fee = np.where(exempt, 0.0, np.round(amount * np.array(FEE_RATE)[purpose_idx], 2))
    appr = np.maximum(1, np.round(rng.gamma(4.0, 3.2 * (1.0 - 0.3 * t) / 4.0)))
    appr = appr.astype(int)

    loans = pd.DataFrame(
        {
            "loan_id": [f"LN{i + 1:08d}" for i in range(n)],
            "state": rng.choice(_dims.STATES, size=n, p=_state_weights()),
            "loan_purpose": np.array(PURPOSES)[purpose_idx],
            "guaranty_date": gdates.strftime("%Y-%m-%d"),
            "loan_amount": amount,
            "fee_exempt": exempt,
            "funding_fee": fee,
            "appraisal_days": appr,
            "appraisal_within_10": appr <= APPRAISAL_TARGET_DAYS,
        },
        columns=LOAN_COLUMNS,
    )

    # Defaults: a small share of loans default 6-30 months after guaranty.
    pick = np.flatnonzero(rng.random(n) < DEFAULT_RATE)
    lag = rng.integers(180, 900, size=len(pick))
    ddate = gdates[pick] + pd.to_timedelta(lag, unit="D")
    keep = np.asarray(ddate <= pd.Timestamp(_dims.FY_END))
    pick, ddate = pick[keep], ddate[keep]
    k = len(pick)
    tt = t[pick]
    fc_share = 0.24 - 0.12 * tt
    other = rng.choice(5, size=k, p=np.array(AVOIDANCE_WEIGHTS))
    out_idx = np.where(rng.random(k) < fc_share, 5, other)
    res_days = np.maximum(
        10, np.round(rng.gamma(3.0, 60.0 * (1.0 + 0.5 * (out_idx == 5)) / 3.0))
    )
    defaults = pd.DataFrame(
        {
            "default_id": [f"DF{i + 1:07d}" for i in range(k)],
            "loan_id": loans["loan_id"].to_numpy()[pick],
            "state": loans["state"].to_numpy()[pick],
            "loan_purpose": loans["loan_purpose"].to_numpy()[pick],
            "default_date": ddate.strftime("%Y-%m-%d"),
            "outcome": np.array(OUTCOMES)[out_idx],
            "foreclosure_avoided": out_idx != 5,
            "days_to_resolution": res_days.astype(int),
        },
        columns=DEFAULT_COLUMNS,
    )
    loans = loans.sort_values(["guaranty_date", "loan_id"], kind="stable")
    loans = loans.reset_index(drop=True)
    defaults = defaults.sort_values(["default_date", "default_id"], kind="stable")
    defaults = defaults.reset_index(drop=True)
    return {
        "bronze_va_homeloan_loans": loans,
        "bronze_va_homeloan_defaults": defaults,
    }
