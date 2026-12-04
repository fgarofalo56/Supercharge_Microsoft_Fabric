"""Synthetic VA-style pension and survivor benefit claims and monthly payments.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Claims, beneficiaries and amounts are invented.

Story baked into the data: processing days fall across FY24-FY26, survivor
compensation claims are processed fastest and paid at the highest monthly
rate, and monthly payments grow as granted claims accumulate.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_pension"
STEMS = [
    "bronze_va_pension_claims",
    "bronze_va_pension_payments",
]
DEFAULT_COUNT = 40_000
MAX_COUNT = 500_000

BENEFIT_TYPES = ("Veterans Pension", "Survivors Pension", "Survivor Compensation")
BENEFIT_WEIGHTS = (0.34, 0.24, 0.42)
# Beneficiary types allowed per benefit type, with their probabilities.
BENEFICIARIES = {
    "Veterans Pension": (("Veteran",), (1.0,)),
    "Survivors Pension": (("Surviving Spouse", "Child"), (0.82, 0.18)),
    "Survivor Compensation": (
        ("Surviving Spouse", "Child", "Parent"),
        (0.70, 0.20, 0.10),
    ),
}
MEAN_DAYS = (110.0, 100.0, 80.0)
MEAN_MONTHLY = (1400.0, 900.0, 1650.0)
GRANT_SHARE = (0.62, 0.66, 0.78)

CLAIM_COLUMNS = [
    "claim_id",
    "benefit_type",
    "beneficiary_type",
    "state",
    "received_date",
    "decision_date",
    "days_to_decision",
    "decision",
    "monthly_amount",
]
PAYMENT_COLUMNS = [
    "payment_month",
    "benefit_type",
    "beneficiary_type",
    "beneficiaries",
    "total_paid",
]


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 7501])

    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    n_m = len(months)
    mw = 1.0 + 0.012 * np.arange(n_m)
    midx = rng.choice(n_m, size=n, p=mw / mw.sum())
    t = midx / (n_m - 1)
    starts = months[midx]
    off = (rng.random(n) * starts.days_in_month.to_numpy()).astype(int)
    recv = starts + pd.to_timedelta(off, unit="D")

    bt_idx = rng.choice(len(BENEFIT_TYPES), size=n, p=BENEFIT_WEIGHTS)
    ben = np.empty(n, dtype=object)
    for i, bt in enumerate(BENEFIT_TYPES):
        names, probs = BENEFICIARIES[bt]
        sel = bt_idx == i
        ben[sel] = rng.choice(names, size=int(sel.sum()), p=probs)

    days = np.maximum(
        1, np.round(rng.gamma(3.0, np.array(MEAN_DAYS)[bt_idx] * (1 - 0.25 * t) / 3.0))
    ).astype(int)
    dec = recv + pd.to_timedelta(days, unit="D")
    pending = np.asarray(dec > pd.Timestamp(_dims.FY_END))
    granted = (~pending) & (rng.random(n) < np.array(GRANT_SHARE)[bt_idx])
    decision = np.where(pending, "Pending", np.where(granted, "Granted", "Denied"))
    amount = np.round(np.array(MEAN_MONTHLY)[bt_idx] * rng.lognormal(-0.05, 0.3, n), 2)

    claims = pd.DataFrame(
        {
            "claim_id": [f"PEN{i + 1:08d}" for i in range(n)],
            "benefit_type": np.array(BENEFIT_TYPES)[bt_idx],
            "beneficiary_type": ben.astype(str),
            "state": rng.choice(_dims.STATES, size=n),
            "received_date": recv.strftime("%Y-%m-%d"),
            "decision_date": np.where(pending, None, dec.strftime("%Y-%m-%d")),
            "days_to_decision": np.where(pending, np.nan, days),
            "decision": decision,
            "monthly_amount": np.where(granted, amount, np.nan),
        },
        columns=CLAIM_COLUMNS,
    )
    claims = claims.sort_values(["received_date", "claim_id"], kind="stable")
    claims = claims.reset_index(drop=True)

    # Monthly payments: a granted claim is paid from the month after its decision.
    dec_month = (dec.year.to_numpy() - 2023) * 12 + dec.month.to_numpy() - 10
    first_pay = dec_month + 1
    rows = []
    for i, bt in enumerate(BENEFIT_TYPES):
        for bn in BENEFICIARIES[bt][0]:
            sel = granted & (bt_idx == i) & (ben == bn) & (first_pay < n_m)
            cnt = np.bincount(first_pay[sel], minlength=n_m)
            paid = np.bincount(first_pay[sel], weights=amount[sel], minlength=n_m)
            cnt, paid = cnt.cumsum(), paid.cumsum()
            for m in range(n_m):
                if cnt[m] > 0:
                    rows.append(
                        (
                            months[m].strftime("%Y-%m-%d"),
                            bt,
                            bn,
                            int(cnt[m]),
                            round(float(paid[m]), 2),
                        )
                    )
    pay = pd.DataFrame(rows, columns=PAYMENT_COLUMNS)
    return {
        "bronze_va_pension_claims": claims,
        "bronze_va_pension_payments": pay,
    }
