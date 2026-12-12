"""Synthetic education-benefit (GI Bill style) dataset for the VA Mission Showcase (NN 64).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. Institutions and "Chapter" labels are invented.

Story baked into the data:

* online enrollment grows term over term;
* for-profit institutions have the lowest term completion and high payments
  per student, with three very weak outlier schools;
* public institutions complete best; apprenticeships have no tuition;
* enrollment peaks in the fall term (October start in the fiscal calendar).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_gibill"
STEMS = ["bronze_va_gibill_institutions", "bronze_va_gibill_enrollments"]
DEFAULT_COUNT = 80_000

INSTITUTION_TYPES = (
    "Public",
    "Private Nonprofit",
    "For-Profit",
    "Online",
    "Apprenticeship",
)
INSTITUTION_COUNT = 150
_TYPE_SHARE = (0.30, 0.22, 0.20, 0.13, 0.15)
# share of students by institution type (online grows over time, see build)
_STUDENT_SHARE = np.array([0.38, 0.20, 0.14, 0.18, 0.10])
_COMPLETE_P = {  # P(student finishes a program rather than withdrawing)
    "Public": 0.82,
    "Private Nonprofit": 0.78,
    "For-Profit": 0.55,
    "Online": 0.62,
    "Apprenticeship": 0.88,
}
_TUITION_MEAN = {
    "Public": 4200.0,
    "Private Nonprofit": 11800.0,
    "For-Profit": 9600.0,
    "Online": 6200.0,
    "Apprenticeship": 0.0,
}

CHAPTERS = (
    "Chapter A - Post-9/11 style",
    "Chapter B - Montgomery style",
    "Chapter C - VR&E style",
    "Chapter D - DEA style",
)
_CHAPTER_P = (0.70, 0.14, 0.10, 0.06)
_ENTITLEMENT_MONTHS = {
    CHAPTERS[0]: 36.0,
    CHAPTERS[1]: 36.0,
    CHAPTERS[2]: 48.0,
    CHAPTERS[3]: 45.0,
}
_HOUSING_PER_TERM = {
    CHAPTERS[0]: 7800.0,
    CHAPTERS[1]: 5400.0,
    CHAPTERS[2]: 7200.0,
    CHAPTERS[3]: 4800.0,
}

N_TERMS = 12  # one term per fiscal quarter, FY24 Q1 .. FY26 Q4
_TERM_LABELS = ("Fall", "Winter", "Spring", "Summer")
_TERM_WEIGHT = (1.25, 0.95, 1.0, 0.65)
MONTHS_PER_TERM = 3.0

_PLACE_START = (
    "Ash", "Bay", "Bell", "Birch", "Cedar", "Crane", "Dune", "East", "Fair",
    "Glen", "Hart", "Iron", "Lake", "Maple", "North", "Oak", "Pine", "Quarry",
    "Raven", "River", "Silver", "South", "Summit", "West", "Willow",
)  # fmt: skip
_PLACE_END = (
    "brook",
    "crest",
    "field",
    "ford",
    "haven",
    "ridge",
    "ton",
    "vale",
    "wood",
)
_NAME_SUFFIX = {
    "Public": "State University",
    "Private Nonprofit": "College",
    "For-Profit": "Career Institute",
    "Online": "Online University",
    "Apprenticeship": "Trades Apprenticeship Program",
}


def _term_starts() -> list[pd.Timestamp]:
    start = pd.Timestamp(_dims.FY_START)
    return [start + pd.DateOffset(months=3 * i) for i in range(N_TERMS)]


def _institutions(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng([seed, 64, 1])
    counts = np.floor(np.array(_TYPE_SHARE) * INSTITUTION_COUNT).astype(int)
    counts[0] += INSTITUTION_COUNT - counts.sum()
    types: list[str] = []
    for t, c in zip(INSTITUTION_TYPES, counts, strict=True):
        types.extend([t] * int(c))
    used: set[str] = set()
    rows = []
    for i, t in enumerate(types):
        while True:
            name = (
                f"{rng.choice(_PLACE_START)}{rng.choice(_PLACE_END)} {_NAME_SUFFIX[t]}"
            )
            if name not in used:
                used.add(name)
                break
        rows.append(
            {
                "institution_id": f"I{i + 1:04d}",
                "institution_name": name,
                "institution_type": t,
                "state": str(rng.choice(_dims.STATES)),
            }
        )
    return pd.DataFrame(rows)


def build(output_dir: Path | None, seed: int, records: int) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; never writes files."""
    rng = np.random.default_rng([seed, 64, 2])
    inst = _institutions(seed)
    n_inst = len(inst)
    by_type = {
        t: np.flatnonzero(inst["institution_type"].to_numpy() == t)
        for t in INSTITUTION_TYPES
    }
    # outlier weak for-profit schools (lowest completion)
    fp = by_type["For-Profit"]
    weak = set(rng.choice(fp, size=3, replace=False).tolist())
    inst_complete = np.array([_COMPLETE_P[t] for t in inst["institution_type"]])
    for k in weak:
        inst_complete[k] = 0.30
    inst_cost = rng.uniform(0.8, 1.25, size=n_inst)
    # institution popularity weights (skewed)
    pop = rng.pareto(2.5, size=n_inst) + 0.5

    starts = _term_starts()
    term_w = np.array([_TERM_WEIGHT[i % 4] for i in range(N_TERMS)])
    term_w = term_w * np.linspace(0.9, 1.15, N_TERMS)
    term_w /= term_w.sum()

    n_students = max(records // 2 + 10, 50)
    while True:
        vets = _dims.veterans(n_students, seed)
        start_term = rng.choice(N_TERMS, size=n_students, p=term_w)
        # online share grows with start term
        online_boost = np.linspace(0.8, 1.6, N_TERMS)[start_term]
        share = np.tile(_STUDENT_SHARE, (n_students, 1))
        share[:, 3] *= online_boost
        share /= share.sum(axis=1, keepdims=True)
        u = rng.random(n_students)
        type_idx = (u[:, None] > np.cumsum(share, axis=1)).sum(axis=1).clip(0, 4)
        inst_idx = np.empty(n_students, dtype=int)
        for ti, t in enumerate(INSTITUTION_TYPES):
            m = type_idx == ti
            cand = by_type[t]
            p = pop[cand] / pop[cand].sum()
            inst_idx[m] = rng.choice(cand, size=int(m.sum()), p=p)
        chapter_idx = rng.choice(4, size=n_students, p=_CHAPTER_P)
        planned = np.clip(rng.geometric(0.28, size=n_students), 1, N_TERMS)
        finishes = rng.random(n_students) < inst_complete[inst_idx]
        # students who withdraw leave after a shorter stint
        planned = np.where(finishes, planned, np.maximum(1, planned // 2))
        planned = np.minimum(planned, N_TERMS - start_term)
        if int(planned.sum()) >= records:
            break
        n_students *= 2

    rep = np.repeat(np.arange(n_students), planned)
    seq = np.concatenate([np.arange(k) for k in planned])
    term = start_term[rep] + seq
    is_last = seq == (planned[rep] - 1)
    in_progress = is_last & (term == N_TERMS - 1)
    ended_early = is_last & ~in_progress
    withdrew = ended_early & ~finishes[rep]
    outcome = np.where(
        in_progress, "In Progress", np.where(withdrew, "Withdrawn", "Completed Term")
    )
    persisted = (~is_last).astype(int)

    typ = np.array(INSTITUTION_TYPES)[type_idx[rep]]
    chap = np.array(CHAPTERS)[chapter_idx[rep]]
    ii = inst_idx[rep]
    tuition_mean = np.array([_TUITION_MEAN[t] for t in typ]) * inst_cost[ii]
    tuition = np.where(
        typ == "Apprenticeship",
        0.0,
        tuition_mean * rng.uniform(0.8, 1.2, size=len(rep)),
    )
    housing_base = np.array([_HOUSING_PER_TERM[c] for c in chap])
    housing_scale = np.where(
        typ == "Online", 0.5, np.where(typ == "Apprenticeship", 0.85 ** (seq + 1), 1.0)
    )
    housing = housing_base * housing_scale * rng.uniform(0.85, 1.15, size=len(rep))
    # weak for-profit outliers charge more per student
    tuition = np.where(np.isin(ii, list(weak)), tuition * 1.35, tuition)
    credits = np.where(
        typ == "Apprenticeship",
        0,
        rng.choice([6, 9, 12, 15], size=len(rep), p=[0.1, 0.2, 0.4, 0.3]),
    )

    ent0 = np.array([_ENTITLEMENT_MONTHS[c] for c in CHAPTERS])[chapter_idx]
    used_before = rng.uniform(0, 14, size=n_students)
    remaining = np.clip(
        ent0[rep] - used_before[rep] - MONTHS_PER_TERM * (seq + 1), 0, None
    )

    out = pd.DataFrame(
        {
            "enrollment_id": [f"ENR{i + 1:08d}" for i in range(len(rep))],
            "veteran_id": vets["veteran_id"].to_numpy()[rep],
            "institution_id": inst["institution_id"].to_numpy()[ii],
            "benefit_chapter": chap,
            "term_start": [starts[t].strftime("%Y-%m-%d") for t in term],
            "term_label": [f"{_TERM_LABELS[t % 4]} FY{24 + t // 4}" for t in term],
            "credit_hours": credits.astype(int),
            "tuition_payment": tuition.round(2),
            "housing_payment": housing.round(2),
            "term_outcome": outcome,
            "persisted_next_term": persisted.astype(int),
            "entitlement_months_remaining": remaining.round(1),
        }
    )
    # cap to the requested record count (students are in random order)
    out = out.iloc[:records].reset_index(drop=True)
    return {"bronze_va_gibill_institutions": inst, "bronze_va_gibill_enrollments": out}
