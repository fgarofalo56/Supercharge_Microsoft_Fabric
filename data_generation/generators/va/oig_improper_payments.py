"""Synthetic improper-payment review dataset for the VA Mission Showcase (NN 88).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. These are illustrative analytics on invented
payments: payees are opaque synthetic references, nothing here describes a real
payment, payee, review or finding, and a flag is never an accusation.

Story baked into the data:

* a payment risk score is generated first, and review outcomes depend on it, so
  high-score payments are improper far more often than low-score ones;
* community-care claim payments have the highest improper rate, pension the
  lowest;
* duplicate payments cluster in one synthetic quarter (a system-change story);
* review coverage is risk-weighted: about a third of payments are reviewed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_oig"
STEMS = ["bronze_va_oig_payments", "bronze_va_oig_reviews"]
DEFAULT_COUNT = 120_000

PROGRAMS = (
    "Disability Compensation",
    "Pension",
    "Education Benefits",
    "Community Care Claims",
    "Vendor Payments",
)
_PROGRAM_SHARE = (0.30, 0.10, 0.18, 0.27, 0.15)
_PROGRAM_MEAN = (1800.0, 1350.0, 5200.0, 1600.0, 9500.0)
_PROGRAM_ERR = (0.045, 0.025, 0.05, 0.11, 0.07)  # base improper rate
ERROR_TYPES = (
    "Duplicate Payment",
    "Overpayment",
    "Underpayment",
    "Missing Documentation",
    "Ineligible Recipient",
)
_ERROR_P = (0.18, 0.34, 0.14, 0.24, 0.10)
PAYMENT_TYPES = ("Recurring", "One-time", "Retroactive")
RISK_BANDS = ("Low", "Medium", "High")
N_MONTHS = 36
DUP_QUARTER = (15, 17)  # month indexes of the duplicate-payment cluster


def build(output_dir: Path | None, seed: int, records: int) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; never writes files."""
    rng = np.random.default_rng([seed, 88, 1])
    n = max(int(records), 1)

    prog = rng.choice(len(PROGRAMS), size=n, p=_PROGRAM_SHARE)
    month = rng.integers(0, N_MONTHS, size=n)
    day = rng.integers(0, 28, size=n)
    start = pd.Timestamp(_dims.FY_START)
    pay_ts = pd.DatetimeIndex(
        [
            start + pd.DateOffset(months=int(m), days=int(d))
            for m, d in zip(month, day, strict=True)
        ]
    )
    states = np.array(_dims.STATES)
    state = rng.choice(states, size=n)

    amount = np.array(_PROGRAM_MEAN)[prog] * rng.lognormal(0.0, 0.55, size=n)
    amount = amount.round(2)
    ptype = rng.choice(PAYMENT_TYPES, size=n, p=[0.55, 0.30, 0.15])

    # synthetic risk score 0-100 built from a few illustrative signals
    base = rng.beta(2.0, 5.0, size=n) * 70.0
    signals = (
        (amount > np.array(_PROGRAM_MEAN)[prog] * 2.0) * 12.0
        + (ptype == "Retroactive") * 8.0
        + (prog == 3) * 5.0
        + ((month >= DUP_QUARTER[0]) & (month <= DUP_QUARTER[1])) * 6.0
    )
    risk = np.clip(base + signals + rng.normal(0, 3, size=n), 0, 100).round(1)
    band = np.where(risk >= 60, "High", np.where(risk >= 35, "Medium", "Low"))

    payments = pd.DataFrame(
        {
            "payment_id": [f"PAY{i + 1:09d}" for i in range(n)],
            "payee_ref": [
                f"P{int(x):08d}" for x in rng.integers(1, 40_000_000, size=n)
            ],
            "program": np.array(PROGRAMS)[prog],
            "payment_type": ptype,
            "payment_date": pay_ts.strftime("%Y-%m-%d"),
            "state": state,
            "amount": amount,
            "risk_score": risk,
            "risk_band": band,
        }
    )

    # risk-weighted review selection (~33% overall, higher for high risk)
    rev_p = np.where(band == "High", 0.70, np.where(band == "Medium", 0.38, 0.20))
    reviewed = rng.random(n) < rev_p
    ridx = np.flatnonzero(reviewed)
    k = len(ridx)
    rrng = np.random.default_rng([seed, 88, 2])

    lift = np.where(
        band[ridx] == "High", 3.2, np.where(band[ridx] == "Medium", 1.4, 0.45)
    )
    p_err = np.clip(np.array(_PROGRAM_ERR)[prog[ridx]] * lift, 0.0, 0.85)
    improper = rrng.random(k) < p_err
    err_type = rrng.choice(ERROR_TYPES, size=k, p=_ERROR_P)
    in_dup = (month[ridx] >= DUP_QUARTER[0]) & (month[ridx] <= DUP_QUARTER[1])
    dup_flip = improper & in_dup & (rrng.random(k) < 0.45)
    err_type = np.where(dup_flip, "Duplicate Payment", err_type)
    err_type = np.where(improper, err_type, "None")

    frac = np.where(
        err_type == "Duplicate Payment",
        1.0,
        np.where(
            err_type == "Underpayment",
            rrng.uniform(0.05, 0.3, size=k),
            np.where(
                err_type == "Missing Documentation",
                1.0,
                np.where(
                    err_type == "Ineligible Recipient",
                    1.0,
                    rrng.uniform(0.05, 0.6, size=k),
                ),
            ),
        ),
    )
    err_amount = np.where(improper, amount[ridx] * frac, 0.0).round(2)
    review_lag = rrng.integers(14, 120, size=k)
    review_ts = pay_ts[ridx] + pd.to_timedelta(review_lag, unit="D")
    review_ts = review_ts.where(
        review_ts <= pd.Timestamp(_dims.FY_END), pd.Timestamp(_dims.FY_END)
    )
    reviews = pd.DataFrame(
        {
            "review_id": [f"REV{i + 1:09d}" for i in range(k)],
            "payment_id": payments["payment_id"].to_numpy()[ridx],
            "review_date": review_ts.strftime("%Y-%m-%d"),
            "review_method": np.where(
                band[ridx] == "High", "Risk-Flag Review", "Statistical Sample"
            ),
            "error_type": err_type,
            "is_improper": improper.astype(int),
            "error_amount": err_amount,
        }
    )
    return {
        "bronze_va_oig_payments": payments,
        "bronze_va_oig_reviews": reviews,
    }
