"""Synthetic homelessness / HUD-VASH-style housing data for the VA showcase.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Story: voucher allocations grow each fiscal year. Three networks are
"strained" -- lower voucher utilisation, longer referral-to-housing times and
weaker 12-month retention -- so a leader can see where case-management
capacity, not voucher supply, is the bottleneck. Outreach contacts rise with
referrals. Vouchers and referrals are generic, HUD-VASH-style constructs; no
real counts, sites or people are represented.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_homeless"
STEMS = [
    "bronze_va_homeless_facilities",
    "bronze_va_homeless_vouchers",
    "bronze_va_homeless_outreach",
    "bronze_va_homeless_referrals",
]
DEFAULT_COUNT = 8_000
REQUIRES_ENV: tuple[str, ...] = ()

STRAINED_NETWORKS = ("Network 03", "Network 09", "Network 14")
RETENTION_WINDOW_DAYS = 365
HOUSING_TYPES = ("Voucher - tenant based", "Voucher - project based", "Supportive")


def _months() -> pd.DatetimeIndex:
    return pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")


def build(
    output_dir: Path | None, seed: int = 42, records: int = DEFAULT_COUNT
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; writes nothing."""
    n = max(1, int(records))
    rng = np.random.default_rng([seed, 68])
    fac = _dims.facilities(seed)
    eligible = fac[fac["facility_type"] != "Vet Center"].reset_index(drop=True)
    strained_f = eligible["network_id"].isin(STRAINED_NETWORKS).to_numpy()
    months = _months()

    # Voucher allocation per facility (fixed base), growing ~8%/year.
    base = rng.integers(20, 140, size=len(eligible))
    rows = []
    for mi, month in enumerate(months):
        grow = 1.0 + 0.08 * (mi / 12)
        alloc = np.round(base * grow).astype(int)
        util = np.clip(rng.normal(np.where(strained_f, 0.66, 0.91), 0.05), 0.35, 1.0)
        used = np.minimum(alloc, np.round(alloc * util).astype(int))
        rows.append(
            pd.DataFrame(
                {
                    "facility_id": eligible["facility_id"],
                    "month": month.strftime("%Y-%m-%d"),
                    "vouchers_allocated": alloc,
                    "vouchers_utilized": used,
                }
            )
        )
    vouchers = pd.concat(rows, ignore_index=True)

    # Referrals: one row per referred veteran.
    vets = _dims.veterans(n, seed)
    pick = rng.integers(0, len(eligible), size=n)
    strained = strained_f[pick]
    start = pd.Timestamp(_dims.FY_START)
    end = pd.Timestamp(_dims.FY_END)
    span = (end - start).days
    rdays = rng.integers(0, span + 1, size=n)
    rdate = start + pd.to_timedelta(rdays, unit="D")

    placed_p = np.where(strained, 0.68, 0.86)
    to_house = np.clip(
        rng.lognormal(np.where(strained, 4.75, 4.05), 0.5), 7, 420
    ).round(0)
    placement = rdate + pd.to_timedelta(to_house.astype(int), unit="D")
    housed = (rng.random(n) < placed_p) & np.asarray(placement <= end)

    eligible_ret = housed & np.asarray(
        placement <= end - pd.Timedelta(days=RETENTION_WINDOW_DAYS)
    )
    retained_p = np.where(strained, 0.74, 0.90)
    retained = eligible_ret & (rng.random(n) < retained_p)
    returned = eligible_ret & ~retained & (rng.random(n) < 0.8)

    outreach_contacts = np.where(
        housed,
        rng.poisson(np.where(strained, 5.0, 3.0)) + 1,
        rng.poisson(np.where(strained, 7.0, 5.0)) + 1,
    )
    referrals = pd.DataFrame(
        {
            "referral_id": [f"HVR{i + 1:08d}" for i in range(n)],
            "veteran_id": vets["veteran_id"],
            "facility_id": eligible["facility_id"].to_numpy()[pick],
            "referral_date": rdate.strftime("%Y-%m-%d"),
            "placement_date": np.where(
                housed, placement.strftime("%Y-%m-%d"), np.array(None, dtype=object)
            ),
            "housed": housed,
            "days_to_housing": np.where(housed, to_house, np.nan),
            "housing_type": rng.choice(HOUSING_TYPES, size=n, p=[0.62, 0.22, 0.16]),
            "retention_eligible": eligible_ret,
            "retained_12m": retained,
            "returned_to_homelessness": returned,
            "outreach_contacts": outreach_contacts.astype(int),
        }
    )

    # Outreach contacts per facility-month, scaling with allocation and strain.
    orows = []
    for mi, month in enumerate(months):
        lam = np.where(strained_f, 55, 40) * (1.0 + 0.1 * (mi / 12))
        orows.append(
            pd.DataFrame(
                {
                    "facility_id": eligible["facility_id"],
                    "month": month.strftime("%Y-%m-%d"),
                    "outreach_contacts": rng.poisson(lam).astype(int),
                    "veterans_engaged": rng.poisson(lam * 0.45).astype(int),
                }
            )
        )
    outreach = pd.concat(orows, ignore_index=True)

    facilities = fac[
        ["facility_id", "facility_name", "facility_type", "network_id", "state"]
    ].copy()
    return {
        STEMS[0]: facilities,
        STEMS[1]: vouchers,
        STEMS[2]: outreach,
        STEMS[3]: referrals,
    }
