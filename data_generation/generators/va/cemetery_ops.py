"""Synthetic national-cemetery operations for the VA memorial flagship (NN 70).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Cemetery names are invented (``<place> National
Cemetery`` built from syllable lists) and no real cemetery is represented.

Outputs (one deterministic generator):

* ``bronze_va_cemetery_cemeteries`` - ~150 invented cemeteries with capacity.
* ``bronze_va_cemetery_interments`` - one row per interment (``records`` rows)
  with request date, interment date and type.
* ``bronze_va_cemetery_marker_orders`` - headstone/marker orders and days to set.
* ``bronze_va_cemetery_grounds_audits`` - quarterly synthetic grounds scores.

Embedded story: a handful of the busiest cemeteries schedule slowly, ten
cemeteries carry a marker backlog (and a mid-FY25 surge hits everyone), a dozen
cemeteries are within a few years of running out of space, and cremation keeps
gaining share over the three fiscal years.
"""

from __future__ import annotations

from datetime import timedelta
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_cemetery"
STEMS = [
    "bronze_va_cemetery_cemeteries",
    "bronze_va_cemetery_interments",
    "bronze_va_cemetery_marker_orders",
    "bronze_va_cemetery_grounds_audits",
]
DEFAULT_COUNT = 12000

CEMETERY_COUNT = 150
BUSY_COUNT = 15  # busiest cemeteries: slower scheduling
BACKLOG_COUNT = 10  # cemeteries with a marker backlog
NEAR_CLOSURE_COUNT = 12  # cemeteries within ~5 years of closure
MARKER_TARGET_DAYS = 60

INTERMENT_TYPES = ("Casketed", "Cremated", "Columbarium", "Memorial Wall")
MARKER_TYPES = (
    "Flat Granite",
    "Flat Bronze",
    "Upright Marble",
    "Niche Cover",
    "Memorial Wall Inscription",
)

_END_BUFFER_DAYS = 30


def _rng(seed: int, stream: int) -> np.random.Generator:
    return np.random.default_rng([seed, 70, stream])


def cemeteries(seed: int = 42) -> pd.DataFrame:
    """~150 invented cemeteries with plots, annual pace and years to closure."""
    rng = _rng(seed, 1)
    n = CEMETERY_COUNT
    states = rng.choice(_dims.STATES, size=n)
    names: list[str] = []
    used: set[str] = set()
    for _ in range(n):
        while True:
            place = str(rng.choice(_dims._PLACE_START)) + str(
                rng.choice(_dims._PLACE_END)
            )
            name = f"{place} National Cemetery"
            if name not in used:
                used.add(name)
                break
        names.append(name)
    lats = np.empty(n)
    lons = np.empty(n)
    for i, st in enumerate(states):
        lat_min, lat_max, lon_min, lon_max = _dims.STATE_BOXES[str(st)]
        lats[i] = rng.uniform(lat_min, lat_max)
        lons[i] = rng.uniform(lon_min, lon_max)

    # annual interments pace: skewed so a few cemeteries are very busy
    annual = np.clip(rng.lognormal(mean=6.2, sigma=0.7, size=n), 120, 4500).round()
    order = np.argsort(-annual)
    near_closure = rng.choice(n, size=NEAR_CLOSURE_COUNT, replace=False)
    years_left = rng.uniform(8, 70, size=n)
    years_left[near_closure] = rng.uniform(1.0, 5.0, size=NEAR_CLOSURE_COUNT)
    remaining = (annual * years_left).round().astype(int)
    used_plots = (annual * rng.uniform(20, 90, size=n)).round().astype(int)
    busy = np.zeros(n, dtype=bool)
    busy[order[:BUSY_COUNT]] = True
    return pd.DataFrame(
        {
            "cemetery_id": [f"C{i + 1:03d}" for i in range(n)],
            "cemetery_name": names,
            "state": states.astype(str),
            "latitude": lats.round(4),
            "longitude": lons.round(4),
            "total_plots": (remaining + used_plots).astype(int),
            "plots_remaining": remaining,
            "annual_interment_pace": annual.astype(int),
            "years_to_closure": np.round(remaining / annual, 1),
            "is_busy_site": busy,
        }
    )


def interments(
    cem: pd.DataFrame, seed: int = 42, records: int = DEFAULT_COUNT
) -> pd.DataFrame:
    n = int(records)
    rng = _rng(seed, 2)
    weights = cem["annual_interment_pace"].to_numpy(dtype=float)
    weights = weights / weights.sum()
    idx = rng.choice(len(cem), size=n, p=weights)
    busy = cem["is_busy_site"].to_numpy()[idx]

    start = pd.Timestamp(_dims.FY_START)
    span = (pd.Timestamp(_dims.FY_END) - start).days - _END_BUFFER_DAYS
    req_off = rng.integers(0, span + 1, size=n)
    progress = req_off / span  # 0..1 across the three fiscal years

    # cremation (incl. columbarium / wall) share rises over time
    p_casket = 0.42 - 0.10 * progress
    p_crem = 0.24 + 0.02 * progress
    p_col = 0.22 + 0.05 * progress
    r = rng.random(n)
    itype = np.where(
        r < p_casket,
        "Casketed",
        np.where(
            r < p_casket + p_crem,
            "Cremated",
            np.where(r < p_casket + p_crem + p_col, "Columbarium", "Memorial Wall"),
        ),
    )
    lead = np.clip(np.round(rng.lognormal(mean=1.55, sigma=0.5, size=n)), 1, 30)
    lead = lead + np.where(busy, rng.integers(3, 9, size=n), 0)
    lead = lead + np.where(itype == "Memorial Wall", rng.integers(2, 10, size=n), 0)
    lead = np.clip(lead, 1, 45).astype(int)

    request = start + pd.to_timedelta(req_off, unit="D")
    interment = request + pd.to_timedelta(lead, unit="D")
    df = pd.DataFrame(
        {
            "interment_id": [f"INT-{i + 1:06d}" for i in range(n)],
            "cemetery_id": cem["cemetery_id"].to_numpy()[idx],
            "request_date": request.strftime("%Y-%m-%d"),
            "interment_date": interment.strftime("%Y-%m-%d"),
            "interment_type": itype,
            "scheduling_lead_days": lead,
            "service_branch": rng.choice(
                _dims.BRANCHES, size=n, p=_dims.BRANCH_WEIGHTS
            ).astype(str),
            "service_era": rng.choice(
                _dims.SERVICE_ERAS, size=n, p=_dims.SERVICE_ERA_WEIGHTS
            ).astype(str),
        }
    )
    return df.sort_values(["interment_date", "interment_id"]).reset_index(drop=True)


def marker_orders(
    cem: pd.DataFrame, ints: pd.DataFrame, seed: int = 42
) -> pd.DataFrame:
    rng = _rng(seed, 3)
    n_ints = len(ints)
    take = rng.random(n_ints) < 0.88
    sub = ints[take].reset_index(drop=True)
    n = len(sub)
    cids = cem["cemetery_id"].to_numpy()
    backlog_ids = set(rng.choice(cids, size=BACKLOG_COUNT, replace=False).tolist())
    is_backlog = sub["cemetery_id"].isin(backlog_ids).to_numpy()

    interment_dt = pd.to_datetime(sub["interment_date"])
    order_dt = interment_dt + pd.to_timedelta(rng.integers(0, 11, size=n), unit="D")

    base = rng.gamma(shape=4.0, scale=10.5, size=n)  # mean ~42 days
    base = base + np.where(is_backlog, rng.gamma(4.0, 11.0, size=n), 0.0)
    # mid-FY25 supply surge slows every cemetery
    surge = (order_dt >= pd.Timestamp("2025-01-01")) & (
        order_dt < pd.Timestamp("2025-07-01")
    )
    base = base + np.where(surge.to_numpy(), rng.gamma(3.0, 6.0, size=n), 0.0)
    days = np.clip(np.round(base), 5, 240).astype(int)
    set_dt = order_dt + pd.to_timedelta(days, unit="D")
    end = pd.Timestamp(_dims.FY_END)
    pending = (set_dt > end).to_numpy()

    mtype = np.empty(n, dtype=object)
    it = sub["interment_type"].to_numpy()
    for i in range(n):
        if it[i] == "Columbarium":
            mtype[i] = "Niche Cover"
        elif it[i] == "Memorial Wall":
            mtype[i] = "Memorial Wall Inscription"
        else:
            mtype[i] = rng.choice(
                ["Flat Granite", "Flat Bronze", "Upright Marble"], p=[0.62, 0.23, 0.15]
            )
    out = pd.DataFrame(
        {
            "order_id": [f"MKR-{i + 1:06d}" for i in range(n)],
            "interment_id": sub["interment_id"].to_numpy(),
            "cemetery_id": sub["cemetery_id"].to_numpy(),
            "marker_type": mtype.astype(str),
            "order_date": order_dt.dt.strftime("%Y-%m-%d").to_numpy(),
            "set_date": np.where(
                pending, np.array(None, dtype=object), set_dt.dt.strftime("%Y-%m-%d")
            ),
            "days_to_set": pd.array(np.where(pending, -1, days), dtype="Int64"),
            "order_status": np.where(pending, "Pending", "Set"),
        }
    )
    out.loc[pending, "days_to_set"] = pd.NA
    return out


def grounds_audits(cem: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    rng = _rng(seed, 4)
    quarters = pd.date_range(_dims.FY_START, _dims.FY_END, freq="QS-OCT")
    rows = []
    for rec in cem.to_dict("records"):
        base_h = rng.normal(88.0, 4.5) - (5.0 if rec["is_busy_site"] else 0.0)
        base_c = rng.normal(90.0, 4.0) - (3.5 if rec["is_busy_site"] else 0.0)
        for qi, q in enumerate(quarters):
            # winter quarter (Q2) cleanliness dips; slight slow improvement
            dip = -3.0 if q.month == 1 else 0.0
            h = base_h + 0.4 * qi + rng.normal(0, 2.5)
            c = base_c + dip + 0.2 * qi + rng.normal(0, 2.5)
            audit_dt = q + timedelta(days=int(rng.integers(20, 70)))
            rows.append(
                {
                    "audit_id": f"AUD-{rec['cemetery_id']}-{qi + 1:02d}",
                    "cemetery_id": rec["cemetery_id"],
                    "audit_date": audit_dt.strftime("%Y-%m-%d"),
                    "height_alignment_score": round(float(np.clip(h, 40, 100)), 1),
                    "cleanliness_score": round(float(np.clip(c, 40, 100)), 1),
                    "sections_inspected": int(rng.integers(6, 40)),
                }
            )
    return pd.DataFrame(rows)


def build(
    output_dir: Path | None, seed: int = 42, records: int = DEFAULT_COUNT
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; never writes files."""
    cem = cemeteries(seed)
    ints = interments(cem, seed, records)
    markers = marker_orders(cem, ints, seed)
    audits = grounds_audits(cem, seed)
    return {
        "bronze_va_cemetery_cemeteries": cem,
        "bronze_va_cemetery_interments": ints,
        "bronze_va_cemetery_marker_orders": markers,
        "bronze_va_cemetery_grounds_audits": audits,
    }
