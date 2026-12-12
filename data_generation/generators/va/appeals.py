"""Synthetic VA-style decision review (appeals) records and pending inventory.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Lanes, volumes and timelines are invented.

Story baked into the data: Board appeals take years while higher-level review
and supplemental claims take months, the Board lane has the highest remand
share, and review lanes speed up across FY24-FY26.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_appeals"
STEMS = [
    "bronze_va_appeals_decisions",
    "bronze_va_appeals_inventory",
]
DEFAULT_COUNT = 40_000
MAX_COUNT = 500_000

LANES = ("Higher-Level Review", "Supplemental Claim", "Board Appeal")
LANE_WEIGHTS = (0.34, 0.46, 0.20)
# Mean days to decision by lane (synthetic).
LANE_MEAN_DAYS = (95.0, 120.0, 640.0)
# (Grant, Deny, Remand) probabilities by lane.
LANE_OUTCOMES = ((0.32, 0.58, 0.10), (0.41, 0.49, 0.10), (0.30, 0.38, 0.32))
OUTCOMES = ("Grant", "Deny", "Remand")
ISSUE_TYPES = (
    "Service Connection",
    "Increased Rating",
    "Effective Date",
    "Unemployability",
    "Other",
)
ISSUE_WEIGHTS = (0.38, 0.34, 0.10, 0.06, 0.12)

DECISION_COLUMNS = [
    "appeal_id",
    "lane",
    "issue_type",
    "state",
    "received_date",
    "decision_date",
    "days_to_decision",
    "outcome",
    "status",
]
INVENTORY_COLUMNS = ["snapshot_month", "lane", "pending_count", "avg_age_days"]


def _state_weights() -> np.ndarray:
    w = np.ones(len(_dims.STATES))
    for i, st in enumerate(_dims.STATES):
        if st in ("TX", "FL", "CA", "VA", "NC", "GA"):
            w[i] = 2.5
    return np.asarray(w / w.sum())


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 7201])

    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    mw = (1.0 + 0.08 * np.cos((months.month.to_numpy() - 1) / 12 * 2 * np.pi)) * (
        1.0 + 0.015 * np.arange(len(months))
    )
    midx = rng.choice(len(months), size=n, p=mw / mw.sum())
    t = midx / (len(months) - 1)
    starts = months[midx]
    off = (rng.random(n) * starts.days_in_month.to_numpy()).astype(int)
    recv = starts + pd.to_timedelta(off, unit="D")

    lane_idx = rng.choice(len(LANES), size=n, p=LANE_WEIGHTS)
    mean = np.array(LANE_MEAN_DAYS)[lane_idx] * np.where(
        lane_idx < 2, 1.0 - 0.2 * t, 1.0
    )
    days = np.maximum(1, np.round(rng.gamma(3.0, mean / 3.0))).astype(int)
    dec = recv + pd.to_timedelta(days, unit="D")
    pending = np.asarray(dec > pd.Timestamp(_dims.FY_END))

    probs = np.array(LANE_OUTCOMES)[lane_idx]
    u = rng.random(n)[:, None]
    out_idx = (u > probs.cumsum(axis=1)).sum(axis=1).clip(0, 2)
    outcome = np.where(pending, "Pending", np.array(OUTCOMES)[out_idx])

    dec_df = pd.DataFrame(
        {
            "appeal_id": [f"APL{i + 1:08d}" for i in range(n)],
            "lane": np.array(LANES)[lane_idx],
            "issue_type": rng.choice(ISSUE_TYPES, size=n, p=ISSUE_WEIGHTS),
            "state": rng.choice(_dims.STATES, size=n, p=_state_weights()),
            "received_date": recv.strftime("%Y-%m-%d"),
            "decision_date": np.where(pending, None, dec.strftime("%Y-%m-%d")),
            "days_to_decision": np.where(pending, np.nan, days),
            "outcome": outcome,
            "status": np.where(pending, "Pending", "Decided"),
        },
        columns=DECISION_COLUMNS,
    )
    dec_df = dec_df.sort_values(["received_date", "appeal_id"], kind="stable")
    dec_df = dec_df.reset_index(drop=True)

    # Month-end pending inventory per lane, derived from the decision rows.
    recv_np = recv.to_numpy()
    dec_np = dec.to_numpy()
    rows = []
    for me in months + pd.offsets.MonthEnd(0):
        me64 = np.datetime64(me)
        open_mask = (recv_np <= me64) & (pending | (dec_np > me64))
        for li, lane in enumerate(LANES):
            m = open_mask & (lane_idx == li)
            cnt = int(m.sum())
            age = (
                float(((me64 - recv_np[m]) / np.timedelta64(1, "D")).mean())
                if cnt
                else 0.0
            )
            rows.append((me.strftime("%Y-%m-%d"), lane, cnt, round(age, 1)))
    inv = pd.DataFrame(rows, columns=INVENTORY_COLUMNS)
    return {
        "bronze_va_appeals_decisions": dec_df,
        "bronze_va_appeals_inventory": inv,
    }
