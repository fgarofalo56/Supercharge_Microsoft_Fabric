"""Synthetic VA-style memorial benefit requests and timeliness targets.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Requests, amounts and timelines are invented.

Story baked into the data: certificate requests are the highest-volume and
fastest request type, burial allowance requests miss their timeliness target
more often than the others, pre-need eligibility is the slowest to decide, and
all three speed up across FY24-FY26.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_memorial"
STEMS = [
    "bronze_va_memorial_targets",
    "bronze_va_memorial_requests",
]
DEFAULT_COUNT = 40_000
MAX_COUNT = 500_000

REQUEST_TYPES = ("Burial Allowance", "Memorial Certificate", "Pre-Need Eligibility")
TYPE_WEIGHTS = (0.35, 0.45, 0.20)
TARGET_DAYS = (30, 14, 45)
MEAN_DAYS = (38.0, 12.0, 42.0)
APPROVE_SHARE = (0.88, 0.96, 0.83)
MEAN_ALLOWANCE = 2_000.0

TARGET_COLUMNS = ["request_type", "target_days"]
REQUEST_COLUMNS = [
    "request_id",
    "request_type",
    "state",
    "request_date",
    "decision_date",
    "days_to_complete",
    "outcome",
    "allowance_amount",
    "within_target",
]


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 7701])

    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    mw = (1.0 + 0.10 * np.cos((months.month.to_numpy() - 1) / 12 * 2 * np.pi)) * (
        1.0 + 0.01 * np.arange(len(months))
    )
    midx = rng.choice(len(months), size=n, p=mw / mw.sum())
    t = midx / (len(months) - 1)
    starts = months[midx]
    off = (rng.random(n) * starts.days_in_month.to_numpy()).astype(int)
    req = starts + pd.to_timedelta(off, unit="D")

    type_idx = rng.choice(len(REQUEST_TYPES), size=n, p=TYPE_WEIGHTS)
    mean = np.array(MEAN_DAYS)[type_idx] * (1.0 - 0.2 * t)
    days = np.maximum(1, np.round(rng.gamma(3.0, mean / 3.0))).astype(int)
    dec = req + pd.to_timedelta(days, unit="D")
    pending = np.asarray(dec > pd.Timestamp(_dims.FY_END))
    approved = (~pending) & (rng.random(n) < np.array(APPROVE_SHARE)[type_idx])
    outcome = np.where(pending, "Pending", np.where(approved, "Approved", "Denied"))
    allowance = np.round(MEAN_ALLOWANCE * rng.lognormal(-0.05, 0.3, n), 2)
    is_burial = type_idx == 0
    target = np.array(TARGET_DAYS)[type_idx]

    requests = pd.DataFrame(
        {
            "request_id": [f"MEM{i + 1:08d}" for i in range(n)],
            "request_type": np.array(REQUEST_TYPES)[type_idx],
            "state": rng.choice(_dims.STATES, size=n),
            "request_date": req.strftime("%Y-%m-%d"),
            "decision_date": np.where(pending, None, dec.strftime("%Y-%m-%d")),
            "days_to_complete": np.where(pending, np.nan, days),
            "outcome": outcome,
            "allowance_amount": np.where(approved & is_burial, allowance, np.nan),
            "within_target": (~pending) & (days <= target),
        },
        columns=REQUEST_COLUMNS,
    )
    requests = requests.sort_values(["request_date", "request_id"], kind="stable")
    requests = requests.reset_index(drop=True)
    targets = pd.DataFrame(
        {"request_type": list(REQUEST_TYPES), "target_days": list(TARGET_DAYS)},
        columns=TARGET_COLUMNS,
    )
    return {
        "bronze_va_memorial_targets": targets,
        "bronze_va_memorial_requests": requests,
    }
