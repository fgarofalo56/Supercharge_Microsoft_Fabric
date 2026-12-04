"""Shared synthetic dimensions for the VA Mission Showcase.

Everything here is invented and deterministic for a fixed seed (numpy
``default_rng``; no global random state). Facility names are built from
syllable lists, never from a real facility list.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

DISCLAIMER = (
    "Demo built with synthetic data. Not an official U.S. Department of "
    "Veterans Affairs system and not endorsed by VA."
)

# Every VA generator pins its window to these (never datetime.now()).
FY_START = "2023-10-01"  # start of FY24
FY_END = "2026-09-30"  # end of FY26

FACILITY_COUNT = 170
NETWORK_COUNT = 18
FACILITY_TYPES = ("VAMC", "CBOC", "Vet Center")
FACILITY_TYPE_WEIGHTS = (0.25, 0.55, 0.20)

SERVICE_ERAS = ("Post-9/11", "Gulf War", "Vietnam", "Korea", "Peacetime")
SERVICE_ERA_WEIGHTS = (0.30, 0.20, 0.30, 0.03, 0.17)
BRANCHES = ("Army", "Navy", "Air Force", "Marine Corps", "Coast Guard", "Space Force")
BRANCH_WEIGHTS = (0.42, 0.20, 0.20, 0.14, 0.035, 0.005)
DISABILITY_BANDS = ("none", "0", "10-30", "40-60", "70-90", "100")
DISABILITY_WEIGHTS = (0.30, 0.08, 0.20, 0.17, 0.15, 0.10)

# state -> (lat_min, lat_max, lon_min, lon_max): rough bounding boxes (synthetic use only)
STATE_BOXES: dict[str, tuple[float, float, float, float]] = {
    "AL": (30.3, 35.0, -88.4, -85.0),
    "AK": (55.0, 70.0, -163.0, -141.0),
    "AZ": (31.4, 37.0, -114.7, -109.1),
    "AR": (33.1, 36.4, -94.5, -90.2),
    "CA": (32.6, 41.9, -124.3, -114.3),
    "CO": (37.1, 40.9, -108.9, -102.1),
    "CT": (41.0, 42.0, -73.6, -71.9),
    "DE": (38.5, 39.7, -75.7, -75.1),
    "FL": (25.2, 30.9, -87.5, -80.2),
    "GA": (30.7, 34.9, -85.5, -81.1),
    "HI": (19.5, 22.2, -159.6, -155.1),
    "ID": (42.1, 48.9, -116.9, -111.2),
    "IL": (37.2, 42.4, -91.4, -87.7),
    "IN": (37.9, 41.7, -87.9, -84.9),
    "IA": (40.5, 43.4, -96.5, -90.3),
    "KS": (37.1, 39.9, -101.9, -94.7),
    "KY": (36.6, 38.9, -88.9, -82.0),
    "LA": (29.1, 32.9, -93.8, -89.1),
    "ME": (43.2, 47.3, -70.9, -67.1),
    "MD": (38.0, 39.6, -78.9, -75.2),
    "MA": (41.4, 42.7, -73.4, -70.9),
    "MI": (42.0, 46.4, -88.0, -82.6),
    "MN": (43.6, 48.9, -96.6, -90.2),
    "MS": (30.3, 34.9, -91.4, -88.4),
    "MO": (36.2, 40.5, -94.9, -90.3),
    "MT": (44.6, 48.9, -113.9, -104.2),
    "NE": (40.1, 42.9, -103.9, -96.6),
    "NV": (35.1, 41.9, -119.9, -114.2),
    "NH": (42.8, 44.9, -72.2, -71.1),
    "NJ": (39.2, 41.2, -75.3, -74.1),
    "NM": (31.5, 36.9, -108.9, -103.1),
    "NY": (40.6, 44.9, -79.5, -73.5),
    "NC": (34.1, 36.4, -83.9, -76.2),
    "ND": (46.0, 48.9, -103.9, -97.1),
    "OH": (38.5, 41.8, -84.7, -80.6),
    "OK": (34.1, 36.9, -99.9, -94.6),
    "OR": (42.1, 45.9, -123.9, -117.2),
    "PA": (39.8, 41.9, -80.4, -75.1),
    "RI": (41.2, 42.0, -71.7, -71.2),
    "SC": (32.2, 34.9, -82.9, -79.9),
    "SD": (43.1, 45.8, -103.9, -96.6),
    "TN": (35.1, 36.5, -89.5, -82.1),
    "TX": (26.1, 36.4, -105.9, -94.2),
    "UT": (37.1, 41.9, -113.9, -109.1),
    "VT": (42.8, 45.0, -73.3, -71.6),
    "VA": (36.7, 39.2, -83.2, -76.3),
    "WA": (45.7, 48.9, -123.9, -117.2),
    "WV": (37.3, 40.5, -82.5, -77.8),
    "WI": (42.6, 46.8, -92.7, -87.2),
    "WY": (41.1, 44.9, -110.9, -104.2),
}
STATES = tuple(STATE_BOXES)

# Overall continental + AK/HI envelope, handy for tests and validation.
US_LAT_RANGE = (18.0, 72.0)
US_LON_RANGE = (-170.0, -66.0)

_PLACE_START = (
    "Ash", "Bay", "Bell", "Birch", "Black", "Bright", "Cedar", "Clear", "Cold",
    "Copper", "Crane", "Dune", "East", "Elk", "Fair", "Fox", "Glen", "Gold",
    "Gray", "Green", "Hart", "High", "Iron", "Jade", "Kettle", "Lake", "Lark",
    "Maple", "Mill", "Moon", "North", "Oak", "Pine", "Quarry", "Raven", "Red",
    "River", "Rock", "Sage", "Silver", "South", "Stone", "Summit", "Thorn",
    "Willow", "West", "Wren",
)  # fmt: skip
_PLACE_END = (
    "brook", "burg", "crest", "dale", "field", "ford", "gate", "haven", "hill",
    "hollow", "land", "meadow", "mont", "port", "ridge", "shire", "spring",
    "stead", "ton", "vale", "view", "wood",
)  # fmt: skip

_SUFFIX = {
    "VAMC": "VA Medical Center",
    "CBOC": "Community Clinic",
    "Vet Center": "Vet Center",
}


def _rng(seed: int, stream: int = 0) -> np.random.Generator:
    return np.random.default_rng([seed, stream])


def facilities(seed: int = 42) -> pd.DataFrame:
    """Return ~170 fictional facilities across 18 networks (deterministic)."""
    rng = _rng(seed, 1)
    n = FACILITY_COUNT
    # round-robin guarantees all 18 networks are used, then shuffle assignment
    networks = np.arange(n) % NETWORK_COUNT + 1
    rng.shuffle(networks)
    types = rng.choice(FACILITY_TYPES, size=n, p=FACILITY_TYPE_WEIGHTS)
    # ensure every type is present regardless of seed
    types[:3] = FACILITY_TYPES
    states = rng.choice(STATES, size=n)

    names: list[str] = []
    cities: list[str] = []
    used: set[str] = set()
    for i in range(n):
        while True:
            place = str(rng.choice(_PLACE_START)) + str(rng.choice(_PLACE_END))
            name = f"{place} {_SUFFIX[str(types[i])]}"
            if name not in used:
                used.add(name)
                break
        names.append(name)
        # city is a separate invented place
        cities.append(str(rng.choice(_PLACE_START)) + str(rng.choice(_PLACE_END)))

    lats = np.empty(n)
    lons = np.empty(n)
    for i, st in enumerate(states):
        lat_min, lat_max, lon_min, lon_max = STATE_BOXES[str(st)]
        lats[i] = rng.uniform(lat_min, lat_max)
        lons[i] = rng.uniform(lon_min, lon_max)

    return pd.DataFrame(
        {
            "facility_id": [f"F{i + 1:04d}" for i in range(n)],
            "facility_name": names,
            "facility_type": types.astype(str),
            "network_id": [f"Network {int(x):02d}" for x in networks],
            "state": states.astype(str),
            "city": cities,
            "latitude": lats.round(4),
            "longitude": lons.round(4),
        }
    )


def veterans(n: int, seed: int = 42) -> pd.DataFrame:
    """Return a synthetic veteran cohort of ``n`` rows (deterministic)."""
    rng = _rng(seed, 2)
    fac = facilities(seed)
    home_idx = rng.integers(0, len(fac), size=n)
    home = fac.iloc[home_idx]
    era = rng.choice(SERVICE_ERAS, size=n, p=SERVICE_ERA_WEIGHTS)
    birth_lo = {
        "Post-9/11": 1975,
        "Gulf War": 1960,
        "Vietnam": 1940,
        "Korea": 1925,
        "Peacetime": 1950,
    }
    birth_span = {
        "Post-9/11": 30,
        "Gulf War": 15,
        "Vietnam": 12,
        "Korea": 8,
        "Peacetime": 35,
    }
    offsets = rng.random(n)
    birth_year = np.array(
        [
            birth_lo[e] + int(o * birth_span[e])
            for e, o in zip(era, offsets, strict=True)
        ]
    )
    return pd.DataFrame(
        {
            "veteran_id": [f"V{i + 1:07d}" for i in range(n)],
            "service_era": era.astype(str),
            "branch": rng.choice(BRANCHES, size=n, p=BRANCH_WEIGHTS).astype(str),
            "disability_rating_band": rng.choice(
                DISABILITY_BANDS, size=n, p=DISABILITY_WEIGHTS
            ).astype(str),
            "state": home["state"].to_numpy(),
            "home_facility_id": home["facility_id"].to_numpy(),
            "birth_year": birth_year,
            "sex": rng.choice(["M", "F"], size=n, p=[0.88, 0.12]).astype(str),
        }
    )


def date_spine(start: str = FY_START, end: str = FY_END) -> pd.DataFrame:
    """Daily date spine with federal fiscal year (Oct start), quarter and month."""
    dates = pd.date_range(start, end, freq="D")
    month = dates.month
    fy = np.where(month >= 10, dates.year + 1, dates.year)
    fq = ((month - 10) % 12) // 3 + 1
    return pd.DataFrame(
        {
            "date": dates,
            "fiscal_year": [f"FY{int(y) % 100:02d}" for y in fy],
            "fiscal_quarter": [f"Q{int(q)}" for q in fq],
            "month": month,
        }
    )
