"""Synthetic VA-style EHR modernization go-live operations (sites, tickets, adoption).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Sites, dates, tickets and counts are invented.

Story baked into the data: help-desk tickets spike in the first weeks after a
site goes live and then decay, severity-1 tickets resolve fastest, wave 3 has
an interface-integration problem (more tickets, slower resolution), training
completion and active use climb over time, and downtime is worst at go-live.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_ehr"
STEMS = ["bronze_va_ehr_sites", "bronze_va_ehr_tickets", "bronze_va_ehr_adoption"]
DEFAULT_COUNT = 40_000
MAX_COUNT = 500_000
SITE_COUNT = 24

WAVES = ("Wave 1", "Wave 2", "Wave 3", "Wave 4")
WAVE_GO_LIVE = ("2024-03-09", "2024-11-16", "2025-05-17", "2026-01-24")
WAVE_SITES = (4, 6, 8, 6)
CATEGORIES = (
    "Login and Access",
    "Order Entry",
    "Pharmacy",
    "Scheduling",
    "Interface and Integration",
    "Device and Printer",
    "Training Request",
)
CATEGORY_WEIGHTS = (0.20, 0.18, 0.12, 0.14, 0.12, 0.12, 0.12)
SEVERITIES = ("Sev 1", "Sev 2", "Sev 3", "Sev 4")
SEVERITY_WEIGHTS = (0.04, 0.16, 0.46, 0.34)
# Mean hours to resolve by severity.
SEVERITY_HOURS = (3.0, 10.0, 30.0, 70.0)

SITE_COLUMNS = [
    "site_id",
    "site_name",
    "network_id",
    "state",
    "wave",
    "go_live_date",
    "user_count",
]
TICKET_COLUMNS = [
    "ticket_id",
    "site_id",
    "opened_date",
    "category",
    "severity",
    "resolved",
    "hours_to_resolve",
]
ADOPTION_COLUMNS = [
    "record_id",
    "site_id",
    "month",
    "users_total",
    "users_trained",
    "active_users",
    "downtime_minutes",
]


def _sites(rng: np.random.Generator, fac: pd.DataFrame) -> pd.DataFrame:
    vamc = fac[fac["facility_type"] == "VAMC"]
    pick = vamc.iloc[rng.choice(len(vamc), size=SITE_COUNT, replace=False)]
    waves = np.repeat(np.arange(len(WAVES)), WAVE_SITES)
    return pd.DataFrame(
        {
            "site_id": pick["facility_id"].to_numpy(),
            "site_name": pick["facility_name"].to_numpy(),
            "network_id": pick["network_id"].to_numpy(),
            "state": pick["state"].to_numpy(),
            "wave": np.array(WAVES)[waves],
            "go_live_date": np.array(WAVE_GO_LIVE)[waves],
            "user_count": rng.integers(900, 4200, SITE_COUNT),
        },
        columns=SITE_COLUMNS,
    )


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 8101])

    fac = _dims.facilities(seed)
    sites = _sites(rng, fac)
    go_live = pd.to_datetime(sites["go_live_date"])
    max_days = (pd.Timestamp(_dims.FY_END) - go_live).dt.days.to_numpy()
    users = sites["user_count"].to_numpy().astype(float)

    # Tickets: site weight by user count, wave 3 noisier.
    w = users * np.where(sites["wave"].to_numpy() == "Wave 3", 1.5, 1.0)
    site_idx = rng.choice(SITE_COUNT, size=n, p=w / w.sum())
    days = np.floor(rng.exponential(38.0, n)).astype(int)
    over = days > max_days[site_idx]
    days = np.where(over, (rng.random(n) * max_days[site_idx]).astype(int), days)
    opened = go_live.to_numpy()[site_idx] + pd.to_timedelta(days, unit="D").to_numpy()

    is_w3 = sites["wave"].to_numpy()[site_idx] == "Wave 3"
    cat_p = np.array(CATEGORY_WEIGHTS)
    cat_idx = rng.choice(len(CATEGORIES), size=n, p=cat_p)
    iface = rng.random(n) < 0.20
    cat_idx = np.where(is_w3 & iface, 4, cat_idx)
    sev_idx = rng.choice(len(SEVERITIES), size=n, p=SEVERITY_WEIGHTS)
    hours_mean = np.array(SEVERITY_HOURS)[sev_idx] * np.where(is_w3, 1.5, 1.0)
    hours_mean = hours_mean * np.clip(1.4 - days / 120.0, 0.6, 1.4)
    hours = np.round(rng.gamma(2.0, hours_mean / 2.0), 1)
    # Tickets opened in the last 3 days of the window are still open.
    resolved = days < (max_days[site_idx] - 3)
    resolved = resolved | (rng.random(n) < 0.5)
    resolved = resolved & (rng.random(n) < 0.985)
    tickets = pd.DataFrame(
        {
            "ticket_id": [f"TKT{i + 1:08d}" for i in range(n)],
            "site_id": sites["site_id"].to_numpy()[site_idx],
            "opened_date": pd.to_datetime(opened).strftime("%Y-%m-%d"),
            "category": np.array(CATEGORIES)[cat_idx],
            "severity": np.array(SEVERITIES)[sev_idx],
            "resolved": resolved,
            "hours_to_resolve": np.where(resolved, hours, np.nan),
        },
        columns=TICKET_COLUMNS,
    )
    tickets = tickets.sort_values(["opened_date", "ticket_id"], kind="stable")
    tickets = tickets.reset_index(drop=True)

    # Adoption: one row per site-month from the go-live month onward.
    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    rows: list[tuple] = []
    for _, s in sites.iterrows():
        g = pd.Timestamp(s["go_live_date"])
        for m in months:
            if m + pd.offsets.MonthEnd(0) < g:
                continue
            k = (m.year - g.year) * 12 + (m.month - g.month)  # months since go-live
            total = int(s["user_count"] * (1.0 + 0.01 * k))
            train = np.clip(0.72 + 0.045 * k + rng.normal(0, 0.02), 0, 0.99)
            active = np.clip(0.58 + 0.04 * k + rng.normal(0, 0.03), 0, 0.97)
            down = max(0.0, rng.gamma(2.0, 260.0 / (1 + 2.0 * k)))
            rows.append(
                (
                    f"{s['site_id']}-{m:%Y%m}",
                    s["site_id"],
                    f"{m:%Y-%m-%d}",
                    total,
                    int(total * train),
                    int(total * active),
                    round(down),
                )
            )
    adoption = pd.DataFrame(rows, columns=ADOPTION_COLUMNS)
    return {
        "bronze_va_ehr_sites": sites,
        "bronze_va_ehr_tickets": tickets,
        "bronze_va_ehr_adoption": adoption,
    }
