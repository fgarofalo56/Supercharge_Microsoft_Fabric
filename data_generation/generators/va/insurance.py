"""Synthetic VA-style life insurance policies and death claims.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Products, policies, premiums and claims are
invented.

Story baked into the data: group products hold most policies in force, the
service-disabled product has the highest lapse-free retention but the slowest
claims, claim payment speeds up across FY24-FY26, and claims on recent dates
are still pending.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_insurance"
STEMS = [
    "bronze_va_insurance_policies",
    "bronze_va_insurance_claims",
]
DEFAULT_COUNT = 40_000
MAX_COUNT = 500_000

POLICY_START = "2000-01-01"
PRODUCTS = (
    "Term Group Life",
    "Veterans Group Life",
    "Service-Disabled Life",
    "Whole Life",
)
PRODUCT_WEIGHTS = (0.34, 0.30, 0.16, 0.20)
COVERAGE_CHOICES = (
    (100_000, 250_000, 400_000),
    (50_000, 150_000, 250_000),
    (10_000, 20_000, 40_000),
    (25_000, 50_000, 100_000),
)
# Synthetic monthly premium per $1,000 of coverage.
PREMIUM_RATE = (0.07, 0.09, 0.22, 0.30)
LAPSE_SHARE = (0.06, 0.10, 0.02, 0.07)
CLAIM_RATE = 0.012
# Mean days from claim to payment (Service-Disabled is the slow product).
PAY_MEAN_DAYS = (9.0, 10.0, 21.0, 12.0)
POLICY_STATUSES = ("In Force", "Lapsed", "Claim Paid")
CLAIM_STATUSES = ("Paid", "Pending", "Denied")

POLICY_COLUMNS = [
    "policy_id",
    "product",
    "state",
    "issue_date",
    "coverage_amount",
    "monthly_premium",
    "policy_status",
]
CLAIM_COLUMNS = [
    "claim_id",
    "policy_id",
    "product",
    "state",
    "claim_date",
    "paid_date",
    "amount_paid",
    "days_to_pay",
    "claim_status",
]


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 7601])

    prod_idx = rng.choice(len(PRODUCTS), size=n, p=PRODUCT_WEIGHTS)
    cov = np.empty(n)
    for i, choices in enumerate(COVERAGE_CHOICES):
        sel = prod_idx == i
        cov[sel] = rng.choice(choices, size=int(sel.sum()), p=(0.3, 0.45, 0.25))
    premium = np.round(
        cov / 1000.0 * np.array(PREMIUM_RATE)[prod_idx] * rng.lognormal(0, 0.25, n), 2
    )

    span = (pd.Timestamp(_dims.FY_END) - pd.Timestamp(POLICY_START)).days
    # Square-root skew puts more issue dates in recent years.
    issue = pd.Timestamp(POLICY_START) + pd.to_timedelta(
        (np.sqrt(rng.random(n)) * span).astype(int), unit="D"
    )
    state = rng.choice(_dims.STATES, size=n)

    # Claims in the window, filed after the policy was issued.
    pick = np.flatnonzero(rng.random(n) < CLAIM_RATE)
    window_days = (pd.Timestamp(_dims.FY_END) - pd.Timestamp(_dims.FY_START)).days
    cdate = pd.Timestamp(_dims.FY_START) + pd.to_timedelta(
        rng.integers(0, window_days + 1, size=len(pick)), unit="D"
    )
    keep = np.asarray(issue[pick] < cdate)
    pick, cdate = pick[keep], cdate[keep]
    k = len(pick)
    t = np.asarray((cdate - pd.Timestamp(_dims.FY_START)).days) / window_days
    mean = np.array(PAY_MEAN_DAYS)[prod_idx[pick]] * (1.0 - 0.2 * t)
    days = np.maximum(2, np.round(rng.gamma(3.0, mean / 3.0))).astype(int)
    pdate = cdate + pd.to_timedelta(days, unit="D")
    status_idx = rng.choice(3, size=k, p=[0.97, 0.0, 0.03])
    pending = np.asarray(pdate > pd.Timestamp(_dims.FY_END)) & (status_idx == 0)
    status_idx = np.where(pending, 1, status_idx)
    paid = status_idx == 0
    claims = pd.DataFrame(
        {
            "claim_id": [f"INC{i + 1:07d}" for i in range(k)],
            "policy_id": [f"POL{i + 1:08d}" for i in pick],
            "product": np.array(PRODUCTS)[prod_idx[pick]],
            "state": state[pick],
            "claim_date": cdate.strftime("%Y-%m-%d"),
            "paid_date": np.where(
                paid, pdate.strftime("%Y-%m-%d"), np.array(None, dtype=object)
            ),
            "amount_paid": np.where(paid, cov[pick], np.nan),
            "days_to_pay": np.where(paid, days, np.nan),
            "claim_status": np.array(CLAIM_STATUSES)[status_idx],
        },
        columns=CLAIM_COLUMNS,
    )
    claims = claims.sort_values(["claim_date", "claim_id"], kind="stable")
    claims = claims.reset_index(drop=True)

    lapsed = rng.random(n) < np.array(LAPSE_SHARE)[prod_idx]
    claimed = np.zeros(n, dtype=bool)
    claimed[pick[paid]] = True
    pstatus = np.where(claimed, "Claim Paid", np.where(lapsed, "Lapsed", "In Force"))
    policies = pd.DataFrame(
        {
            "policy_id": [f"POL{i + 1:08d}" for i in range(n)],
            "product": np.array(PRODUCTS)[prod_idx],
            "state": state,
            "issue_date": issue.strftime("%Y-%m-%d"),
            "coverage_amount": cov,
            "monthly_premium": premium,
            "policy_status": pstatus,
        },
        columns=POLICY_COLUMNS,
    )
    return {
        "bronze_va_insurance_policies": policies,
        "bronze_va_insurance_claims": claims,
    }
