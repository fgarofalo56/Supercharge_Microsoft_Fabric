"""Synthetic gravesite records and gravesite locator search-log analytics.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Cemeteries, names and gravesites are invented
from syllable lists; no real person or cemetery is represented.

Story baked into the data: searches spike around late May and November, a few
cemeteries draw most of the searches, phone and kiosk searches are found more
often than web and mobile searches, and the found rate improves across
FY24-FY26.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_gravesite"
STEMS = [
    "bronze_va_gravesite_records",
    "bronze_va_gravesite_searches",
]
DEFAULT_COUNT = 40_000
MAX_COUNT = 500_000
MAX_CEMETERIES = 80

CHANNELS = ("Web", "Mobile App", "Phone", "Kiosk")
CHANNEL_WEIGHTS = (0.52, 0.22, 0.18, 0.08)
CHANNEL_FOUND = (0.84, 0.80, 0.93, 0.90)
BRANCHES = _dims.BRANCHES
BRANCH_WEIGHTS = _dims.BRANCH_WEIGHTS

_SURNAME_A = (
    "Mar", "Hal", "Ren", "Cor", "Dal", "Fen", "Gar", "Lin", "Per", "Sel",
    "Tay", "Wex", "Bro", "Cal", "Dun", "Ell",
)  # fmt: skip
_SURNAME_B = (
    "den", "brook", "ley", "ton", "wick", "ford", "ham", "son", "ridge", "vale",
    "man", "well", "more", "stead",
)  # fmt: skip
_GIVEN_A = (
    "Al", "Bar", "Cor", "Del", "Em", "Fay", "Gil", "Har", "Ira", "Jor",
    "Kel", "Lor", "Mer", "Nor", "Ol", "Pat",
)  # fmt: skip
_GIVEN_B = ("an", "ek", "ia", "ion", "la", "ric", "so", "ton", "vin", "wyn")
_PLACE_A = (
    "Ash", "Bay", "Cedar", "Dune", "Elk", "Fair", "Glen", "Hart", "Iron",
    "Lake", "Maple", "North", "Oak", "Pine", "River", "Sage", "Stone", "West",
)  # fmt: skip
_PLACE_B = ("brook", "field", "haven", "hill", "ridge", "vale", "view", "wood")

RECORD_COLUMNS = [
    "gravesite_id",
    "cemetery_id",
    "cemetery_name",
    "state",
    "section",
    "interment_year",
    "branch",
    "full_name",
]
SEARCH_COLUMNS = [
    "search_id",
    "search_date",
    "channel",
    "cemetery_id",
    "cemetery_name",
    "state",
    "found",
    "results_count",
    "matched_gravesite_id",
]


def build(
    output_dir: Path | None, seed: int = 42, records: int | None = None
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; deterministic per seed; writes no files."""
    n = DEFAULT_COUNT if records is None else int(records)
    n = max(1, min(n, MAX_COUNT))
    rng = np.random.default_rng([seed, 7801])

    n_g = max(5, n // 2)
    n_c = min(MAX_CEMETERIES, n_g)
    cem_state = rng.choice(_dims.STATES, size=n_c)
    cem_names: list[str] = []
    used: set[str] = set()
    while len(cem_names) < n_c:
        nm = f"{rng.choice(_PLACE_A)}{rng.choice(_PLACE_B)} National Cemetery"
        if nm in used:
            nm = f"{nm} {len(cem_names) + 1}"
        used.add(nm)
        cem_names.append(nm)
    cem_ids = np.array([f"CEM{i + 1:03d}" for i in range(n_c)])
    cem_names_a = np.array(cem_names)

    # Every cemetery gets at least one gravesite; the rest follow a size skew.
    size_w = rng.pareto(1.5, n_c) + 1.0
    g_cem = np.concatenate(
        [np.arange(n_c), rng.choice(n_c, size=n_g - n_c, p=size_w / size_w.sum())]
    )[:n_g]
    rng.shuffle(g_cem)
    surnames = [
        f"{rng.choice(_SURNAME_A)}{rng.choice(_SURNAME_B)}".title() for _ in range(n_g)
    ]
    givens = [f"{rng.choice(_GIVEN_A)}{rng.choice(_GIVEN_B)}" for _ in range(n_g)]
    records_df = pd.DataFrame(
        {
            "gravesite_id": [f"GRV{i + 1:08d}" for i in range(n_g)],
            "cemetery_id": cem_ids[g_cem],
            "cemetery_name": cem_names_a[g_cem],
            "state": cem_state[g_cem],
            "section": [f"Section {int(s)}" for s in rng.integers(1, 61, size=n_g)],
            "interment_year": rng.integers(1980, 2027, size=n_g),
            "branch": rng.choice(BRANCHES, size=n_g, p=BRANCH_WEIGHTS),
            "full_name": [f"{g} {s}" for g, s in zip(givens, surnames, strict=True)],
        },
        columns=RECORD_COLUMNS,
    )

    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    m_all = months.month.to_numpy()
    mw = (1.0 + 0.9 * np.isin(m_all, (5, 11))) * (1.0 + 0.015 * np.arange(len(months)))
    midx = rng.choice(len(months), size=n, p=mw / mw.sum())
    t = midx / (len(months) - 1)
    starts = months[midx]
    off = (rng.random(n) * starts.days_in_month.to_numpy()).astype(int)
    sdate = starts + pd.to_timedelta(off, unit="D")

    pop = rng.pareto(1.2, n_c) + 1.0
    s_cem = rng.choice(n_c, size=n, p=pop / pop.sum())
    ch_idx = rng.choice(len(CHANNELS), size=n, p=CHANNEL_WEIGHTS)
    found = rng.random(n) < (np.array(CHANNEL_FOUND)[ch_idx] + 0.06 * t)

    # Matched gravesite: a random gravesite within the searched cemetery.
    order = np.argsort(g_cem, kind="stable")
    counts = np.bincount(g_cem, minlength=n_c)
    offsets = np.concatenate([[0], counts.cumsum()[:-1]])
    pick = offsets[s_cem] + (rng.random(n) * counts[s_cem]).astype(int)
    matched = records_df["gravesite_id"].to_numpy()[order[pick]]

    searches = pd.DataFrame(
        {
            "search_id": [f"SRC{i + 1:09d}" for i in range(n)],
            "search_date": sdate.strftime("%Y-%m-%d"),
            "channel": np.array(CHANNELS)[ch_idx],
            "cemetery_id": cem_ids[s_cem],
            "cemetery_name": cem_names_a[s_cem],
            "state": cem_state[s_cem],
            "found": found,
            "results_count": np.where(found, rng.integers(1, 4, size=n), 0),
            "matched_gravesite_id": np.where(found, matched, None),
        },
        columns=SEARCH_COLUMNS,
    )
    searches = searches.sort_values(["search_date", "search_id"], kind="stable")
    searches = searches.reset_index(drop=True)
    return {
        "bronze_va_gravesite_records": records_df,
        "bronze_va_gravesite_searches": searches,
    }
