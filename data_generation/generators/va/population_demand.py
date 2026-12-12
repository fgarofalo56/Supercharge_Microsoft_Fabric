"""Synthetic veteran-population and service-demand dataset (NN 89).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. The population table is Census ACS-*shaped*
(estimate, margin of error, reliability class by geography x age band x service
era x year) but is generated, not downloaded: counties are invented names and
no real count is reproduced.

Story baked into the data:

* the veteran population shrinks about 2.5% a year overall;
* it ages: the 75+ share rises while Vietnam-era counts fall and Post-9/11
  counts grow;
* rural counties have fewer veterans but higher demand per veteran and a larger
  capacity gap;
* demand is highest for primary care and mental health.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_popdemand"
STEMS = ["bronze_va_popdemand_population", "bronze_va_popdemand_demand"]
DEFAULT_COUNT = 54_000

AGE_BANDS = ("18-34", "35-54", "55-64", "65-74", "75-84", "85+")
ERAS = _dims.SERVICE_ERAS
# valid (era, age band) combinations and a relative weight per fiscal year FY24..FY26
_COMBOS: dict[tuple[str, str], tuple[float, float, float]] = {
    ("Post-9/11", "18-34"): (1.00, 0.97, 0.94),
    ("Post-9/11", "35-54"): (1.00, 1.04, 1.08),
    ("Post-9/11", "55-64"): (0.40, 0.50, 0.62),
    ("Gulf War", "35-54"): (1.00, 0.90, 0.80),
    ("Gulf War", "55-64"): (1.00, 1.03, 1.05),
    ("Gulf War", "65-74"): (0.30, 0.40, 0.55),
    ("Vietnam", "65-74"): (1.00, 0.93, 0.85),
    ("Vietnam", "75-84"): (1.00, 1.02, 1.03),
    ("Vietnam", "85+"): (0.25, 0.30, 0.36),
    ("Korea", "85+"): (1.00, 0.85, 0.70),
    ("Peacetime", "55-64"): (1.00, 0.97, 0.93),
    ("Peacetime", "65-74"): (1.00, 0.98, 0.96),
    ("Peacetime", "75-84"): (0.70, 0.70, 0.70),
}
_COMBO_BASE = {
    ("Post-9/11", "18-34"): 150, ("Post-9/11", "35-54"): 340, ("Post-9/11", "55-64"): 40,
    ("Gulf War", "35-54"): 120, ("Gulf War", "55-64"): 210, ("Gulf War", "65-74"): 30,
    ("Vietnam", "65-74"): 330, ("Vietnam", "75-84"): 300, ("Vietnam", "85+"): 40,
    ("Korea", "85+"): 25,
    ("Peacetime", "55-64"): 90, ("Peacetime", "65-74"): 150, ("Peacetime", "75-84"): 85,
}  # fmt: skip
FISCAL_YEARS = ("FY24", "FY25", "FY26")
SERVICE_LINES = (
    "Primary Care",
    "Mental Health",
    "Specialty Care",
    "Disability Claims",
    "Education Benefits",
)
_LINE_PER_1000 = (620.0, 310.0, 540.0, 95.0, 40.0)  # annual demand units per 1,000 vets
_LINE_AGE_SKEW = (
    0.5,
    -0.2,
    0.7,
    0.1,
    -1.0,
)  # older mix raises (+) or lowers (-) demand
SETTINGS = ("Urban", "Suburban", "Rural")
_SETTING_P = (0.30, 0.35, 0.35)
_VET_SCALE = {"Urban": 2.4, "Suburban": 1.2, "Rural": 0.45}
_DEMAND_MULT = {"Urban": 0.95, "Suburban": 1.0, "Rural": 1.22}
_CAPACITY_FACTOR = {"Urban": 1.06, "Suburban": 1.0, "Rural": 0.82}

_NAME_START = (
    "Ash", "Bay", "Bell", "Birch", "Cedar", "Clay", "Dune", "East", "Fair", "Glen",
    "Hart", "Iron", "Lake", "Maple", "North", "Oak", "Pine", "Quarry", "Raven",
    "River", "Silver", "South", "Summit", "West", "Willow",
)  # fmt: skip
_NAME_END = ("brook", "crest", "field", "ford", "haven", "ridge", "ton", "vale", "wood")


def _counties(seed: int, n: int) -> pd.DataFrame:
    rng = np.random.default_rng([seed, 89, 1])
    st = rng.choice(_dims.STATES, size=n)
    used: set[tuple[str, str]] = set()
    names = []
    for s in st:
        while True:
            nm = f"{rng.choice(_NAME_START)}{rng.choice(_NAME_END)} County"
            if (str(s), nm) not in used:
                used.add((str(s), nm))
                break
        names.append(nm)
    setting = rng.choice(SETTINGS, size=n, p=_SETTING_P)
    return pd.DataFrame(
        {
            "county_id": [f"C{i + 1:05d}" for i in range(n)],
            "county_name": names,
            "state": st.astype(str),
            "setting": setting.astype(str),
            "scale": rng.lognormal(0.0, 0.35, size=n)
            * np.array([_VET_SCALE[s] for s in setting]),
        }
    )


def build(output_dir: Path | None, seed: int, records: int) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; never writes files."""
    rng = np.random.default_rng([seed, 89, 2])
    n_combo = len(_COMBOS) * len(FISCAL_YEARS)
    n_cty = max(4, int(records) // n_combo)
    cty = _counties(seed, n_cty)

    rows = []
    for c in cty.itertuples(index=False):
        county_noise = rng.lognormal(0.0, 0.08, size=len(_COMBOS))
        for k, ((era, age), weights) in enumerate(_COMBOS.items()):
            for fy_i, fy in enumerate(FISCAL_YEARS):
                est = _COMBO_BASE[(era, age)] * cast("float", c.scale) * weights[fy_i]
                est *= (0.975**fy_i) * county_noise[k]
                est = max(0, round(est + rng.normal(0, max(est, 1) * 0.03)))
                moe = round(1.645 * (3.0 + 0.9 * np.sqrt(max(est, 1))))
                cv = (moe / 1.645) / max(est, 1) * 100.0
                rel = "High" if cv < 15 else ("Medium" if cv < 30 else "Low")
                rows.append(
                    {
                        "county_id": c.county_id,
                        "fiscal_year": fy,
                        "age_band": age,
                        "service_era": era,
                        "veterans_estimate": int(est),
                        "margin_of_error": int(moe),
                        "reliability": rel,
                    }
                )
    population = pd.DataFrame(rows)

    # demand per county / year / line from the (true) population mix
    pop = population.copy()
    pop["senior"] = pop["age_band"].isin(["75-84", "85+"])
    agg = pop.groupby(["county_id", "fiscal_year"]).agg(
        vets=("veterans_estimate", "sum"),
    )
    senior = (
        pop[pop["senior"]]
        .groupby(["county_id", "fiscal_year"])["veterans_estimate"]
        .sum()
    )
    agg["senior_share"] = (senior / agg["vets"]).reindex(agg.index).fillna(0.0)
    agg = agg.reset_index().merge(cty[["county_id", "setting"]], on="county_id")
    drows = []
    for r in agg.itertuples(index=False):
        for li, line in enumerate(SERVICE_LINES):
            per_k = _LINE_PER_1000[li] * (
                1.0 + _LINE_AGE_SKEW[li] * (cast("float", r.senior_share) - 0.2)
            )
            demand = (
                cast("float", r.vets) / 1000.0 * per_k * _DEMAND_MULT[str(r.setting)]
            )
            demand *= float(rng.lognormal(0.0, 0.05))
            cap = (
                demand
                * _CAPACITY_FACTOR[str(r.setting)]
                * float(rng.uniform(0.9, 1.08))
            )
            drows.append(
                {
                    "county_id": r.county_id,
                    "fiscal_year": r.fiscal_year,
                    "service_line": line,
                    "demand_units": round(demand),
                    "capacity_units": round(cap),
                }
            )
    demand_df = pd.DataFrame(drows)
    return {
        "bronze_va_popdemand_population": population.merge(
            cty[["county_id", "county_name", "state", "setting"]], on="county_id"
        )[
            [
                "county_id",
                "county_name",
                "state",
                "setting",
                "fiscal_year",
                "age_band",
                "service_era",
                "veterans_estimate",
                "margin_of_error",
                "reliability",
            ]
        ],
        "bronze_va_popdemand_demand": demand_df,
    }
