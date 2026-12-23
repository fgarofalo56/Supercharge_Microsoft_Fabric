"""Complexity bands and effort days, as in Tutorial 41's ``01_assessment.py``."""

from __future__ import annotations

#: (upper score, band). A score equal to the upper value stays in that band.
COMPLEXITY_BANDS: tuple[tuple[int, str], ...] = (
    (10, "Easy"),
    (30, "Medium"),
    (70, "Hard"),
    (10**9, "Very Hard"),
)

#: Approximate effort in days per band, used by wave planning.
EFFORT_DAYS_PER_BAND: dict[str, float] = {
    "Easy": 0.5,
    "Medium": 1.5,
    "Hard": 3.5,
    "Very Hard": 7.0,
}


def band_for_score(score: float) -> str:
    """Return the band label for a numeric complexity score."""
    for upper, label in COMPLEXITY_BANDS:
        if score <= upper:
            return label
    return COMPLEXITY_BANDS[-1][1]


def effort_days(band: str) -> float:
    """Return the effort for a band. An unknown or blank band counts as Medium."""
    return EFFORT_DAYS_PER_BAND.get(band, EFFORT_DAYS_PER_BAND["Medium"])
