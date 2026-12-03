"""Synthetic VA-style community care referrals, providers and claims.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Provider networks, names and costs are invented.

Story baked into the data: referral volume grows across FY24-FY26, wait-time
driven referrals shrink as access improves while drive-time referrals hold
steady, one provider network and a few providers are slow to schedule and slow
to be paid, and referrals peak in winter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_ccare"
STEMS = [
    "bronze_va_ccare_facilities",
    "bronze_va_ccare_providers",
    "bronze_va_ccare_referrals",
]
DEFAULT_COUNT = 60_000
MAX_COUNT = 500_000
PROVIDER_COUNT = 420

ELIGIBILITY_REASONS = (
    "Drive Time",
    "Wait Time",
    "Service Not Available",
    "Best Medical Interest",
)
SERVICE_LINES = (
    "Primary Care",
    "Mental Health",
    "Orthopedics",
    "Cardiology",
    "Physical Therapy",
    "Imaging",
    "Oncology",
    "Ophthalmology",
)
SERVICE_WEIGHTS = (0.16, 0.14, 0.13, 0.10, 0.17, 0.14, 0.06, 0.10)
# Mean episode cost (USD, synthetic) by service line.
SERVICE_COST = (420, 380, 4800, 3100, 650, 900, 12500, 1100)
PROVIDER_NETWORKS = (
    "Meridian Care Network",
    "Atlas Health Partners",
    "Cobalt Community Care",
    "Summit Provider Alliance",
    "Harbor Health Collective",
)
NETWORK_WEIGHTS = (0.28, 0.24, 0.18, 0.16, 0.14)
# Cobalt is the slow network (scheduling and payment).
NETWORK_SLOWNESS = (1.0, 0.95, 1.7, 1.05, 0.9)
CLAIM_STATUSES = ("Paid", "Pending", "Denied")

_NAME_A = (
    "Ridgeway", "Lakeside", "Northgate", "Pinecrest", "Harborview", "Stonebridge",
    "Evergreen", "Brightwater", "Oakmont", "Clearview", "Fairhaven", "Westfield",
)  # fmt: skip
_NAME_B = (
    "Family Practice", "Orthopedic Group", "Imaging Center", "Behavioral Health",
    "Cardiology Associates", "Physical Therapy", "Eye Institute", "Cancer Care",
    "Medical Group", "Specialty Clinic",
)  # fmt: skip

REFERRAL_COLUMNS = [
    "referral_id",
    "facility_id",
    "provider_id",
    "referral_date",
    "eligibility_reason",
    "service_line",
    "appointment_date",
    "days_referral_to_appt",
    "episode_cost",
    "claim_status",
    "claim_paid_date",
    "days_to_pay",
    "paid_within_30",
]


def _providers(rng: np.random.Generator, fac: pd.DataFrame) -> pd.DataFrame:
    n = PROVIDER_COUNT
    net_idx = rng.choice(len(PROVIDER_NETWORKS), size=n, p=NETWORK_WEIGHTS)
    names: list[str] = []
    used: set[str] = set()
    while len(names) < n:
        nm = f"{rng.choice(_NAME_A)} {rng.choice(_NAME_B)}"
        if nm in used:
            nm = f"{nm} {len(names) + 1}"
        used.add(nm)
        names.append(nm)
    slow = np.zeros(n)
    slow[rng.choice(n, size=10, replace=False)] = rng.uniform(1.8, 2.6, 10)
    return pd.DataFrame(
        {
            "provider_id": [f"P{i + 1:05d}" for i in range(n)],
            "provider_name": names,
            "provider_network": np.array(PROVIDER_NETWORKS)[net_idx],
            "state": rng.choice(fac["state"].to_numpy(), size=n),
            "slowness": np.where(slow > 0, slow, 1.0)
            * np.array(NETWORK_SLOWNESS)[net_idx],
        }
    )


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 6601])

    fac = _dims.facilities(seed)
    n_fac = len(fac)
    prov = _providers(rng, fac)
    slowness = prov.pop("slowness").to_numpy()

    ftype = fac["facility_type"].to_numpy()
    size = np.where(ftype == "VAMC", 3.0, np.where(ftype == "CBOC", 1.0, 0.3))
    size = size * rng.uniform(0.7, 1.3, n_fac)
    # Rural-ish facilities (a few) refer far more heavily.
    size[rng.choice(n_fac, size=8, replace=False)] *= 2.5

    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    m_all = months.month.to_numpy()
    mw = (1.0 + 0.12 * np.cos((m_all - 1) / 12 * 2 * np.pi)) * (
        1.0 + 0.025 * np.arange(len(months))
    )
    month_idx = rng.choice(len(months), size=n, p=mw / mw.sum())
    fac_idx = rng.choice(n_fac, size=n, p=size / size.sum())
    prov_idx = rng.integers(0, len(prov), size=n)
    t = month_idx / (len(months) - 1)

    # Eligibility mix drifts: wait-time share falls from 0.38 to 0.22.
    wait_share = 0.38 - 0.16 * t
    other = np.array([0.34, 0.0, 0.16, 0.20])
    u = rng.random(n)
    reason_idx = np.where(
        u < wait_share,
        1,
        rng.choice([0, 2, 3], size=n, p=other[[0, 2, 3]] / other[[0, 2, 3]].sum()),
    )
    svc_idx = rng.choice(len(SERVICE_LINES), size=n, p=SERVICE_WEIGHTS)

    starts = months[month_idx]
    day_off = (rng.random(n) * starts.days_in_month.to_numpy()).astype(int)
    ref_dates = starts + pd.to_timedelta(day_off, unit="D")

    slow = slowness[prov_idx]
    mean_appt = 13.0 * slow * (1.0 - 0.12 * t) * np.where(svc_idx == 6, 0.6, 1.0)
    appt_days = np.maximum(1, np.round(rng.gamma(3.0, mean_appt / 3.0))).astype(int)
    appt_dates = ref_dates + pd.to_timedelta(appt_days, unit="D")

    cost_mean = np.array(SERVICE_COST, dtype=float)[svc_idx]
    cost = np.round(cost_mean * rng.lognormal(-0.18, 0.6, n), 2)

    status_idx = rng.choice(3, size=n, p=[0.93, 0.045, 0.025])
    # Claims on recent appointments are still pending.
    recent = appt_dates > pd.Timestamp(_dims.FY_END) - pd.Timedelta(days=45)
    status_idx = np.where(recent & (status_idx == 0), 1, status_idx)
    pay_mean = 20.0 * (1.0 + 0.35 * (slow - 1.0)) * (1.0 - 0.15 * t)
    days_to_pay = np.maximum(3, np.round(rng.gamma(4.0, pay_mean / 4.0))).astype(float)
    paid = status_idx == 0
    paid_dates = appt_dates + pd.to_timedelta(np.where(paid, days_to_pay, 0), unit="D")
    days_to_pay = np.where(paid, days_to_pay, np.nan)

    ref = pd.DataFrame(
        {
            "referral_id": [f"REF{i + 1:08d}" for i in range(n)],
            "facility_id": fac["facility_id"].to_numpy()[fac_idx],
            "provider_id": prov["provider_id"].to_numpy()[prov_idx],
            "referral_date": ref_dates.strftime("%Y-%m-%d"),
            "eligibility_reason": np.array(ELIGIBILITY_REASONS)[reason_idx],
            "service_line": np.array(SERVICE_LINES)[svc_idx],
            "appointment_date": appt_dates.strftime("%Y-%m-%d"),
            "days_referral_to_appt": appt_days,
            "episode_cost": cost,
            "claim_status": np.array(CLAIM_STATUSES)[status_idx],
            "claim_paid_date": np.where(paid, paid_dates.strftime("%Y-%m-%d"), None),
            "days_to_pay": days_to_pay,
            "paid_within_30": paid & (days_to_pay <= 30),
        },
        columns=REFERRAL_COLUMNS,
    )
    ref = ref.sort_values(["referral_date", "referral_id"], kind="stable")
    ref = ref.reset_index(drop=True)
    return {
        "bronze_va_ccare_facilities": fac.copy(),
        "bronze_va_ccare_providers": prov,
        "bronze_va_ccare_referrals": ref,
    }
