"""Synthetic disability-claims backlog dataset for the VA Mission Showcase (NN 63).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Processing centers are invented.

Story baked into the data:

* a surge in receipts during FY24-FY25 (a presumptive-condition style law
  change) pushes the backlog (pending > 125 days) up and then back down;
* processing speeds up through FY25-FY26, so the backlog recedes;
* two outlier centers process claims ~50% slower than the rest;
* priority groups (terminally ill, homeless, PACT Act) move faster than standard.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_claims"
STEMS = ["bronze_va_claims_centers", "bronze_va_claims_claims"]
DEFAULT_COUNT = 60_000

BACKLOG_DAYS = 125

CLAIM_TYPES = ("Original", "Supplemental", "Increase")
CLAIM_TYPE_WEIGHTS = (0.22, 0.38, 0.40)
_TYPE_MEDIAN_DAYS = {"Original": 150.0, "Supplemental": 95.0, "Increase": 115.0}

PRIORITY_GROUPS = ("Standard", "PACT Act", "Homeless", "Terminally Ill")
PRIORITY_WEIGHTS = (0.66, 0.24, 0.07, 0.03)
_PRIORITY_SPEED = {
    "Standard": 1.0,
    "PACT Act": 0.92,
    "Homeless": 0.55,
    "Terminally Ill": 0.30,
}

DECISIONS = ("Grant", "Partial Grant", "Deny")
RATING_BANDS = ("0", "10-30", "40-60", "70-90", "100")  # "none" for denials

CENTER_COUNT = 12
# Indexes of the two deliberately slow centers (outliers).
OUTLIER_CENTERS = (3, 8)

_CENTER_START = (
    "Ash", "Bay", "Birch", "Cedar", "Crane", "Dune", "Fox", "Glen", "Hart",
    "Iron", "Lark", "Maple", "Oak", "Pine", "Raven", "Sage", "Stone", "Willow",
)  # fmt: skip
_CENTER_END = ("brook", "crest", "field", "ford", "haven", "ridge", "vale", "wood")


def _centers(seed: int) -> tuple[pd.DataFrame, dict[str, int]]:
    rng = np.random.default_rng([seed, 63, 1])
    fac = _dims.facilities(seed)
    names: list[str] = []
    used: set[str] = set()
    while len(names) < CENTER_COUNT:
        n = str(rng.choice(_CENTER_START)) + str(rng.choice(_CENTER_END))
        if n not in used:
            used.add(n)
            names.append(f"{n} Regional Processing Center")
    # spread the states over centers round-robin (shuffled) so every state maps
    states = list(_dims.STATES)
    rng.shuffle(states)
    center_of_state = {st: i % CENTER_COUNT for i, st in enumerate(states)}
    primary: dict[int, str] = {}
    for st in states:
        primary.setdefault(center_of_state[st], st)
    net_of_state = fac.groupby("state")["network_id"].agg(lambda s: s.mode().iloc[0])
    rows = []
    for i in range(CENTER_COUNT):
        st = primary[i]
        rows.append(
            {
                "center_id": f"C{i + 1:02d}",
                "center_name": names[i],
                "primary_state": st,
                "network_id": str(net_of_state.get(st, "Network 01")),
                "states_served": ",".join(
                    sorted(s for s, c in center_of_state.items() if c == i)
                ),
            }
        )
    return pd.DataFrame(rows), center_of_state


def build(output_dir: Path | None, seed: int, records: int) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; never writes files."""
    rng = np.random.default_rng([seed, 63, 2])
    centers, center_of_state = _centers(seed)

    vets = _dims.veterans(max(1_000, records // 2), seed)
    pick = rng.integers(0, len(vets), size=records)
    vet_ids = vets["veteran_id"].to_numpy()[pick]
    vet_state = vets["state"].to_numpy()[pick]
    center_idx = np.array([center_of_state[s] for s in vet_state], dtype=int)

    # --- receipt dates: seasonality + FY24-FY25 surge -----------------------
    spine = _dims.date_spine()
    dates = pd.DatetimeIndex(spine["date"])
    n_days = len(dates)
    day = np.arange(n_days)
    weekday = dates.dayofweek.to_numpy()
    month = spine["month"].to_numpy()
    w = np.where(weekday >= 5, 0.15, 1.0)
    w = w * (1.0 + 0.15 * np.cos(2 * np.pi * (month - 3) / 12.0))  # spring peak
    w = w * (1.0 + 0.9 * np.exp(-(((day - 220) / 130.0) ** 2)))  # surge
    w = w / w.sum()
    recv_idx = rng.choice(n_days, size=records, p=w)
    received = dates[recv_idx]

    claim_type = rng.choice(CLAIM_TYPES, size=records, p=CLAIM_TYPE_WEIGHTS)
    priority = rng.choice(PRIORITY_GROUPS, size=records, p=PRIORITY_WEIGHTS)
    # PACT Act claims only start arriving once the surge begins
    priority = np.where(
        (priority == "PACT Act") & (recv_idx < 120), "Standard", priority
    )

    # --- days to complete: lognormal, shaped by type, priority, center, time
    base = np.array([_TYPE_MEDIAN_DAYS[t] for t in claim_type])
    speed = np.array([_PRIORITY_SPEED[p] for p in priority])
    trend = np.interp(recv_idx, [0, 300, 650, n_days], [1.05, 1.45, 0.95, 0.80])
    center_factor = rng.uniform(0.9, 1.1, size=CENTER_COUNT)
    center_factor[list(OUTLIER_CENTERS)] *= 1.5
    median = base * speed * trend * center_factor[center_idx]
    days = np.clip(
        np.rint(median * np.exp(rng.normal(0.0, 0.45, size=records))), 7, 900
    ).astype(int)
    completed = received + pd.to_timedelta(days, unit="D")
    is_done = np.asarray(completed <= pd.Timestamp(_dims.FY_END))

    # --- rating decisions (completed claims only) ---------------------------
    p_deny = np.where(claim_type == "Original", 0.22, 0.12)
    p_deny = np.where(priority == "Terminally Ill", 0.04, p_deny)
    u = rng.random(records)
    decision = np.where(
        u < p_deny, "Deny", np.where(u < p_deny + 0.28, "Partial Grant", "Grant")
    )
    band = rng.choice(RATING_BANDS, size=records, p=[0.18, 0.36, 0.26, 0.14, 0.06])
    band = np.where(priority == "Terminally Ill", "100", band)
    band = np.where((decision == "Partial Grant") & (band == "100"), "70-90", band)
    band = np.where(decision == "Deny", "none", band)
    conditions = np.clip(rng.poisson(2.6, size=records) + 1, 1, 14)

    done_str = np.asarray(completed.strftime("%Y-%m-%d"), dtype=object)
    claims = pd.DataFrame(
        {
            "claim_id": [f"CLM{i + 1:08d}" for i in range(records)],
            "veteran_id": vet_ids,
            "center_id": [f"C{c + 1:02d}" for c in center_idx],
            "state": vet_state,
            "claim_type": claim_type,
            "priority_group": priority,
            "conditions_claimed": conditions.astype(int),
            "received_date": received.strftime("%Y-%m-%d"),
            "completed_date": np.where(is_done, done_str, np.array(None, dtype=object)),
            "days_to_complete": np.where(is_done, days, -1).astype(int),
            "rating_decision": np.where(
                is_done, decision, np.array(None, dtype=object)
            ),
            "combined_rating_band": np.where(
                is_done, band, np.array(None, dtype=object)
            ),
        }
    )
    claims = claims.sort_values(["received_date", "claim_id"], kind="stable")
    claims = claims.reset_index(drop=True)
    return {
        "bronze_va_claims_centers": centers,
        "bronze_va_claims_claims": claims,
    }
