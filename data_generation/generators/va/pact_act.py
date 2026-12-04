"""Synthetic PACT Act toxic-exposure screening data for the VA showcase.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Story: after the 2022 PACT Act, screening volume ramps up across FY24-FY26.
Positive-screen rates and the dominant exposure type depend on service era
(Post-9/11 -> airborne hazards / burn pits, Vietnam -> herbicide, Gulf War ->
Gulf War illness and contaminated water, Korea/Peacetime -> low and mostly
radiation). Follow-up completion improves over time, and screened veterans who
complete follow-up file (and are granted) presumptive-condition claims more
often. Exposure labels are generic; no real condition lists or counts are used.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_pact"
STEMS = [
    "bronze_va_pact_facilities",
    "bronze_va_pact_screenings",
    "bronze_va_pact_claims",
]
DEFAULT_COUNT = 20_000
REQUIRES_ENV: tuple[str, ...] = ()

EXPOSURES = (
    "Burn pits / airborne hazards",
    "Herbicide (Agent Orange-style)",
    "Radiation",
    "Gulf War illness",
    "Contaminated water",
)
# Chance a screen is positive, by service era, and mix of exposure when positive.
POSITIVE_RATE = {
    "Post-9/11": 0.46,
    "Gulf War": 0.38,
    "Vietnam": 0.41,
    "Korea": 0.08,
    "Peacetime": 0.11,
}
EXPOSURE_MIX = {
    "Post-9/11": (0.80, 0.00, 0.03, 0.12, 0.05),
    "Gulf War": (0.34, 0.00, 0.04, 0.46, 0.16),
    "Vietnam": (0.02, 0.88, 0.06, 0.00, 0.04),
    "Korea": (0.00, 0.10, 0.70, 0.00, 0.20),
    "Peacetime": (0.10, 0.05, 0.40, 0.00, 0.45),
}
# Generic presumptive-condition categories linked to each exposure type.
CONDITIONS = {
    EXPOSURES[0]: ("Chronic sinusitis", "Asthma", "Respiratory cancer"),
    EXPOSURES[1]: ("Ischemic heart disease", "Type 2 diabetes", "Parkinsonism"),
    EXPOSURES[2]: ("Thyroid cancer", "Leukemia", "Skin cancer"),
    EXPOSURES[3]: ("Chronic fatigue", "Fibromyalgia", "Functional GI disorder"),
    EXPOSURES[4]: ("Kidney cancer", "Bladder cancer", "Liver disease"),
}
GRANT_RATE = {EXPOSURES[0]: 0.74, EXPOSURES[1]: 0.84, EXPOSURES[2]: 0.78}
_DEFAULT_GRANT = 0.66


def build(
    output_dir: Path | None, seed: int = 42, records: int = DEFAULT_COUNT
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; writes nothing."""
    n = max(1, int(records))
    rng = np.random.default_rng([seed, 67])
    fac = _dims.facilities(seed)
    vets = _dims.veterans(n, seed)
    start = pd.Timestamp(_dims.FY_START)
    end = pd.Timestamp(_dims.FY_END)
    span = (end - start).days

    # Volume ramps up over the three fiscal years.
    frac = rng.beta(1.9, 1.0, size=n)
    days = np.minimum((frac * (span + 1)).astype(int), span)
    sdate = start + pd.to_timedelta(days, unit="D")
    ramp = days / span  # 0 -> 1 across the window

    era = vets["service_era"].to_numpy()
    p_pos = np.array([POSITIVE_RATE[e] for e in era])
    positive = rng.random(n) < p_pos
    exposure = np.full(n, "None", dtype=object)
    for e in POSITIVE_RATE:
        idx = np.flatnonzero(positive & (era == e))
        if idx.size:
            exposure[idx] = rng.choice(EXPOSURES, size=idx.size, p=EXPOSURE_MIX[e])

    # Follow-up completion improves from ~55% to ~85%; negatives need none.
    p_follow = 0.55 + 0.30 * ramp
    followup = positive & (rng.random(n) < p_follow)
    followup_days = np.where(
        followup, np.clip(rng.lognormal(3.4 - 0.4 * ramp, 0.5), 3, 180), np.nan
    ).round(0)

    screenings = pd.DataFrame(
        {
            "screening_id": [f"SCR{i + 1:08d}" for i in range(n)],
            "veteran_id": vets["veteran_id"],
            "facility_id": vets["home_facility_id"],
            "screening_date": sdate.strftime("%Y-%m-%d"),
            "service_era": vets["service_era"],
            "exposure_type": exposure.astype(str),
            "screen_positive": positive,
            "followup_completed": followup,
            "followup_days": followup_days,
        }
    )

    # Claims: positives file ~20% (62% after completed follow-up), negatives ~2%.
    p_claim = np.where(positive, np.where(followup, 0.62, 0.20), 0.02)
    filed = rng.random(n) < p_claim
    ci = np.flatnonzero(filed)
    m = ci.size
    exp_c = exposure[ci].copy()
    neg = exp_c == "None"
    if neg.any():  # a negative screen can still precede an unrelated-exposure claim
        exp_c[neg] = rng.choice(EXPOSURES, size=int(neg.sum()))
    condition = [str(rng.choice(CONDITIONS[e])) for e in exp_c]
    delay = rng.integers(7, 120, size=m)
    cdate = sdate[ci] + pd.to_timedelta(delay, unit="D")
    decision_days = np.clip(rng.lognormal(4.3 - 0.25 * ramp[ci], 0.45), 20, 400)
    ddate = cdate + pd.to_timedelta(decision_days.astype(int), unit="D")
    grant_p = np.array([GRANT_RATE.get(e, _DEFAULT_GRANT) for e in exp_c])
    grant_p = np.where(positive[ci] & followup[ci], grant_p + 0.08, grant_p - 0.15)
    granted = rng.random(m) < np.clip(grant_p, 0.05, 0.95)
    pending = np.asarray(ddate > end)
    decision = np.where(pending, "Pending", np.where(granted, "Granted", "Denied"))
    claims = pd.DataFrame(
        {
            "claim_id": [f"PCL{i + 1:08d}" for i in range(m)],
            "screening_id": screenings["screening_id"].to_numpy()[ci],
            "veteran_id": vets["veteran_id"].to_numpy()[ci],
            "facility_id": vets["home_facility_id"].to_numpy()[ci],
            "claim_date": cdate.strftime("%Y-%m-%d"),
            "exposure_type": exp_c.astype(str),
            "presumptive_condition": condition,
            "decision": decision,
            "decision_date": np.where(pending, None, ddate.strftime("%Y-%m-%d")),
            "days_to_decision": np.where(pending, np.nan, decision_days.round(0)),
        }
    )
    claims = claims[claims["claim_date"] <= end.strftime("%Y-%m-%d")].reset_index(
        drop=True
    )

    facilities = fac[
        ["facility_id", "facility_name", "facility_type", "network_id", "state"]
    ].copy()
    return {STEMS[0]: facilities, STEMS[1]: screenings, STEMS[2]: claims}
