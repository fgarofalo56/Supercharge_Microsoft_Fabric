"""Synthetic acquisition and supply-chain dataset for the VA Mission Showcase (NN 87).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Vendors are invented company names; no real
contracts, vendors or products are described.

Story baked into the data:

* a few weak vendors deliver late far more often than the rest;
* medical-supply on-time delivery dips in the middle of the window (a synthetic
  disruption) and then recovers;
* open-market (off-contract) buying grows over time;
* a small number of vendors take a large share of spend.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_acquisition"
STEMS = ["bronze_va_acq_vendors", "bronze_va_acq_orders"]
DEFAULT_COUNT = 60_000

CATEGORIES = (
    "Medical Supplies",
    "Pharmaceuticals",
    "IT Equipment",
    "Facilities Services",
    "Prosthetics",
    "Vehicles and Equipment",
)
_CAT_SHARE = (0.34, 0.22, 0.10, 0.16, 0.10, 0.08)
_CAT_UNIT = (45.0, 120.0, 900.0, 2400.0, 1500.0, 7500.0)
_CAT_LEAD_DAYS = (9, 6, 21, 30, 25, 45)
CONTRACT_VEHICLES = ("Federal Schedule", "Enterprise IDIQ", "Open Market")
VENDOR_COUNT = 120
_NAME_A = (
    "Alder", "Beacon", "Cobalt", "Delta", "Ember", "Falcon", "Granite", "Harbor",
    "Ivory", "Juniper", "Keystone", "Lumen", "Meridian", "Nova", "Orchard",
    "Pioneer", "Quartz", "Redwood", "Sterling", "Talon", "Union", "Vertex",
)  # fmt: skip
_NAME_B = (
    "Medical", "Health", "Logistics", "Systems", "Supply", "Industries",
    "Solutions", "Dynamics", "Partners", "Works",
)  # fmt: skip
N_MONTHS = 36


def _vendors(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng([seed, 87, 1])
    used: set[str] = set()
    rows = []
    for i in range(VENDOR_COUNT):
        while True:
            name = f"{rng.choice(_NAME_A)} {rng.choice(_NAME_B)} {int(rng.integers(1, 99)):02d}"
            if name not in used:
                used.add(name)
                break
        rows.append(
            {
                "vendor_id": f"VN{i + 1:04d}",
                "vendor_name": name,
                "primary_category": str(rng.choice(CATEGORIES, p=_CAT_SHARE)),
                "is_small_business": int(rng.random() < 0.42),
                "state": str(rng.choice(_dims.STATES)),
            }
        )
    return pd.DataFrame(rows)


def build(output_dir: Path | None, seed: int, records: int) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; never writes files."""
    rng = np.random.default_rng([seed, 87, 2])
    vendors = _vendors(seed)
    fac = _dims.facilities(seed)
    n = max(int(records), 50)

    # skewed vendor popularity; three weak performers get a normal share
    pop = rng.pareto(1.6, size=VENDOR_COUNT) + 0.4
    weak = rng.choice(VENDOR_COUNT, size=3, replace=False)
    late_p = np.full(VENDOR_COUNT, 0.10)
    late_p[weak] = 0.55

    cat_idx = rng.choice(len(CATEGORIES), size=n, p=_CAT_SHARE)
    # the vendor must supply the category: sample inside primary-category groups
    vcat = vendors["primary_category"].to_numpy()
    vendor_idx = np.empty(n, dtype=int)
    for ci, cat in enumerate(CATEGORIES):
        m = cat_idx == ci
        cand = np.flatnonzero(vcat == cat)
        if len(cand) == 0:
            cand = np.arange(VENDOR_COUNT)
        w = pop[cand] / pop[cand].sum()
        vendor_idx[m] = rng.choice(cand, size=int(m.sum()), p=w)

    month = rng.integers(0, N_MONTHS, size=n)
    day = rng.integers(0, 28, size=n)
    start = pd.Timestamp(_dims.FY_START)
    order_dates = [
        (start + pd.DateOffset(months=int(m), days=int(d)))
        for m, d in zip(month, day, strict=True)
    ]
    order_ts = pd.DatetimeIndex(order_dates)

    # contract vehicle: open-market share grows from ~12% to ~30%
    open_p = np.linspace(0.12, 0.30, N_MONTHS)[month]
    u = rng.random(n)
    veh = np.where(
        u < open_p,
        2,
        np.where(rng.random(n) < 0.62, 0, 1),
    )

    fidx = rng.integers(0, len(fac), size=n)
    lead = np.array(_CAT_LEAD_DAYS)[cat_idx]
    promised = order_ts + pd.to_timedelta(lead, unit="D")

    # delay probability: vendor effect plus a mid-window medical supply disruption
    p_late = late_p[vendor_idx].copy()
    disruption = (cat_idx == 0) & (month >= 14) & (month <= 20)
    p_late = np.where(disruption, np.minimum(p_late + 0.30, 0.9), p_late)
    is_late = rng.random(n) < p_late
    delay = np.where(
        is_late,
        np.clip(rng.gamma(2.2, 4.0, size=n), 1, 60).round().astype(int),
        -rng.integers(0, 3, size=n),
    )
    delivered = promised + pd.to_timedelta(delay, unit="D")

    end = pd.Timestamp(_dims.FY_END)
    status = np.full(n, "Delivered", dtype=object)
    cancelled = rng.random(n) < 0.02
    still_open = (delivered > end) & ~cancelled
    status[cancelled] = "Cancelled"
    status[still_open] = "Open"
    delivered_str = np.where(
        (status == "Delivered"),
        delivered.strftime("%Y-%m-%d"),
        np.array(None, dtype=object),
    )

    qty_scale = np.array(_CAT_UNIT)[cat_idx]
    quantity = np.maximum(1, rng.lognormal(2.2, 0.9, size=n)).round().astype(int)
    unit_cost = (qty_scale * rng.uniform(0.7, 1.4, size=n)).round(2)
    # large vehicle orders carry fewer units
    quantity = np.where(cat_idx == 5, np.minimum(quantity, 6), quantity)

    orders = pd.DataFrame(
        {
            "order_id": [f"PO{i + 1:08d}" for i in range(n)],
            "vendor_id": vendors["vendor_id"].to_numpy()[vendor_idx],
            "facility_id": fac["facility_id"].to_numpy()[fidx],
            "state": fac["state"].to_numpy()[fidx],
            "category": np.array(CATEGORIES)[cat_idx],
            "contract_vehicle": np.array(CONTRACT_VEHICLES)[veh],
            "order_date": order_ts.strftime("%Y-%m-%d"),
            "promised_date": promised.strftime("%Y-%m-%d"),
            "delivered_date": delivered_str,
            "order_status": status.astype(str),
            "quantity": quantity,
            "unit_cost": unit_cost,
            "order_amount": (quantity * unit_cost).round(2),
        }
    )
    return {
        "bronze_va_acq_vendors": vendors,
        "bronze_va_acq_orders": orders.iloc[:records].reset_index(drop=True),
    }
