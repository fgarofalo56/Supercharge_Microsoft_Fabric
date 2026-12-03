"""Synthetic VA-style suicide prevention program AGGREGATES (facility and network, monthly).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Privacy by design: this generator emits ONLY facility- and network-level monthly
counts. There are no person-level rows, no individual identifiers and no
individual scores anywhere in the output, not even in bronze.

Story baked into the data: outreach and enrolment grow across FY24-FY26, the
safety-plan completion rate and the 7-day follow-up rate improve, and one
network lags the others.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_sprev"
STEMS = [
    "bronze_va_sprev_facilities",
    "bronze_va_sprev_facility_monthly",
    "bronze_va_sprev_network_monthly",
]
DEFAULT_COUNT = 6_120
MAX_COUNT = 500_000
LAGGING_NETWORK = "Network 07"

COUNT_COLUMNS = [
    "outreach_contacts",
    "crisis_line_referrals",
    "program_enrolments",
    "safety_plans_due",
    "safety_plans_completed",
    "followups_due",
    "followups_within_7d",
    "partnership_events",
]
FACILITY_COLUMNS = ["record_id", "facility_id", "month", *COUNT_COLUMNS]
NETWORK_COLUMNS = ["record_id", "network_id", "month", *COUNT_COLUMNS]


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 8301])

    fac = _dims.facilities(seed).rename(columns={"facility_name": "facility_label"})
    n_fac = len(fac)
    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    n_m = len(months)

    ftype = fac["facility_type"].to_numpy()
    size = np.where(ftype == "VAMC", 3.0, np.where(ftype == "CBOC", 1.0, 0.5))
    size = size * rng.uniform(0.7, 1.3, n_fac)
    lagging = (fac["network_id"] == LAGGING_NETWORK).to_numpy()

    # Full facility x month grid, then a deterministic subsample if records is smaller.
    f_idx = np.repeat(np.arange(n_fac), n_m)
    m_idx = np.tile(np.arange(n_m), n_fac)
    t = m_idx / (n_m - 1)
    season = 1.0 + 0.06 * np.cos((months.month.to_numpy()[m_idx] - 9) / 12 * 2 * np.pi)
    lam = size[f_idx] * (1.0 + 0.35 * t) * season

    outreach = rng.poisson(40 * lam)
    referrals = rng.poisson(9 * lam)
    enrol = rng.poisson(4 * lam)
    due = rng.poisson(6 * lam) + 1
    plan_rate = np.clip(0.78 + 0.12 * t - np.where(lagging[f_idx], 0.12, 0.0), 0, 0.99)
    plans = rng.binomial(due, plan_rate)
    fu_due = rng.poisson(5 * lam) + 1
    fu_rate = np.clip(0.70 + 0.14 * t - np.where(lagging[f_idx], 0.10, 0.0), 0, 0.99)
    fu = rng.binomial(fu_due, fu_rate)
    events = rng.poisson(0.9 * size[f_idx])

    fid = fac["facility_id"].to_numpy()[f_idx]
    ym = months.strftime("%Y%m").to_numpy()[m_idx]
    full = pd.DataFrame(
        {
            "record_id": [f"{a}-{b}" for a, b in zip(fid, ym, strict=True)],
            "facility_id": fid,
            "month": months.strftime("%Y-%m-%d").to_numpy()[m_idx],
            "outreach_contacts": outreach,
            "crisis_line_referrals": referrals,
            "program_enrolments": enrol,
            "safety_plans_due": due,
            "safety_plans_completed": plans,
            "followups_due": fu_due,
            "followups_within_7d": fu,
            "partnership_events": events,
        },
        columns=FACILITY_COLUMNS,
    )

    net = full.merge(fac[["facility_id", "network_id"]], on="facility_id")
    net = net.groupby(["network_id", "month"], as_index=False)[COUNT_COLUMNS].sum()
    tag = net["month"].str[:7].str.replace("-", "", regex=False)
    net.insert(0, "record_id", net["network_id"].str.replace(" ", "") + "-" + tag)
    net = net[NETWORK_COLUMNS].sort_values(["network_id", "month"])
    net = net.reset_index(drop=True)

    if n < len(full):
        keep = np.sort(rng.choice(len(full), size=n, replace=False))
        full = full.iloc[keep].reset_index(drop=True)
    return {
        "bronze_va_sprev_facilities": fac.copy(),
        "bronze_va_sprev_facility_monthly": full,
        "bronze_va_sprev_network_monthly": net,
    }
