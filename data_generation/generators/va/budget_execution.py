"""Synthetic federal budget execution for the VA enterprise flagship (NN 71).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA. The *shape* mirrors public spending data
(appropriation account, program activity, object class, fiscal period,
obligations vs outlays, award-level sample) but every account title,
recipient and dollar amount here is invented.

Outputs (one deterministic generator):

* ``bronze_va_budget_appropriations`` - enacted budget per account per fiscal year.
* ``bronze_va_budget_transactions`` - monthly obligations and outlays by account,
  program activity and object class.
* ``bronze_va_budget_awards`` - ``records`` invented contract/grant awards.

Embedded story: benefits and health-care accounts obligate almost everything,
construction runs far behind and bunches into Q4, and community care presses
against its ceiling in FY25.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import numpy as np
import pandas as pd

from . import _dims

if TYPE_CHECKING:
    from pathlib import Path

KEY = "va_budget"
STEMS = [
    "bronze_va_budget_appropriations",
    "bronze_va_budget_transactions",
    "bronze_va_budget_awards",
]
DEFAULT_COUNT = 2000

FISCAL_YEARS = ("FY24", "FY25", "FY26")

# account_id, title, administration, FY24 enacted ($), annual growth,
# obligation rate by FY, outlay lag (months), outlay ratio, Q4 bunching
ACCOUNTS = [
    ("ACCT-01", "Veteran Health Care Services", "Health", 72.0e9, 0.07,
     (0.985, 0.980, 0.975), 1, 0.90, 0.10),
    ("ACCT-02", "Community Care Network Services", "Health", 31.0e9, 0.14,
     (0.960, 0.995, 0.990), 2, 0.86, 0.12),
    ("ACCT-03", "Disability Compensation and Pensions", "Benefits", 146.0e9, 0.06,
     (0.998, 0.997, 0.997), 0, 0.99, 0.02),
    ("ACCT-04", "Readjustment and Education Benefits", "Benefits", 15.5e9, 0.03,
     (0.940, 0.930, 0.925), 1, 0.92, 0.06),
    ("ACCT-05", "Facilities Construction and Renovation", "Infrastructure", 3.6e9, 0.04,
     (0.640, 0.610, 0.520), 6, 0.55, 0.45),
    ("ACCT-06", "Information Technology Systems", "Enterprise", 6.2e9, 0.05,
     (0.930, 0.910, 0.900), 3, 0.78, 0.30),
    ("ACCT-07", "General Administration", "Enterprise", 0.42e9, 0.03,
     (0.975, 0.970, 0.972), 1, 0.94, 0.08),
]  # fmt: skip

PROGRAM_ACTIVITIES = {
    "ACCT-01": ("Inpatient and Outpatient Care", "Mental Health Programs", "Prosthetics and Sensory Aids"),
    "ACCT-02": ("Community Provider Payments", "Urgent and Emergency Care", "Care Coordination Services"),
    "ACCT-03": ("Disability Compensation", "Survivor and Dependency Benefits", "Pension Programs"),
    "ACCT-04": ("Education Assistance", "Vocational Rehabilitation", "Housing Assistance Grants"),
    "ACCT-05": ("Major Construction Projects", "Minor Construction Projects", "Grants for State Facilities"),
    "ACCT-06": ("Systems Development", "Operations and Maintenance", "Cybersecurity and Infrastructure"),
    "ACCT-07": ("Executive Direction", "Financial Management", "Human Resources and Support"),
}  # fmt: skip

# OMB-style object classes (invented shares per account below)
OBJECT_CLASSES = {
    "11": "Personnel compensation",
    "12": "Personnel benefits",
    "21": "Travel and transportation",
    "23": "Rent, communications and utilities",
    "25": "Other contractual services",
    "26": "Supplies and materials",
    "31": "Equipment",
    "32": "Land and structures",
    "41": "Grants, subsidies and contributions",
    "42": "Insurance claims and indemnities",
}
OC_SHARES = {
    "ACCT-01": {"11": 0.38, "12": 0.12, "25": 0.20, "26": 0.20, "31": 0.07, "23": 0.03},
    "ACCT-02": {"25": 0.55, "41": 0.35, "11": 0.05, "12": 0.05},
    "ACCT-03": {"42": 0.97, "11": 0.02, "12": 0.01},
    "ACCT-04": {"41": 0.70, "42": 0.25, "25": 0.05},
    "ACCT-05": {"32": 0.72, "25": 0.18, "11": 0.05, "12": 0.02, "31": 0.03},
    "ACCT-06": {"25": 0.58, "31": 0.20, "11": 0.15, "12": 0.05, "23": 0.02},
    "ACCT-07": {"11": 0.55, "12": 0.18, "25": 0.14, "23": 0.08, "21": 0.05},
}  # fmt: skip

AWARD_TYPES = ("Contract", "Grant", "Cooperative Agreement")
_RECIPIENT_SUFFIX = {
    "ACCT-01": ("Medical Supply Co", "Health Partners LLC", "Clinical Services Inc"),
    "ACCT-02": ("Care Network LLC", "Health Alliance", "Provider Group Inc"),
    "ACCT-03": ("Records Services LLC", "Claims Support Group"),
    "ACCT-04": ("Education Foundation", "Training Institute", "Housing Partners"),
    "ACCT-05": ("Construction Group", "Builders Inc", "Engineering and Design LLC"),
    "ACCT-06": ("Systems Integrators", "Software Solutions Inc", "Cyber Services LLC"),
    "ACCT-07": ("Consulting Group", "Business Services LLC"),
}  # fmt: skip
_AWARD_DESC = {
    "ACCT-01": "Clinical supplies and equipment",
    "ACCT-02": "Community provider services",
    "ACCT-03": "Benefits processing support",
    "ACCT-04": "Education and training support",
    "ACCT-05": "Facility construction and renovation",
    "ACCT-06": "Information systems development",
    "ACCT-07": "Administrative support services",
}
_ACCOUNT_AWARD_WEIGHTS = (0.26, 0.18, 0.04, 0.08, 0.20, 0.18, 0.06)
_ACCOUNT_AWARD_MEDIAN = {
    "ACCT-01": 450_000, "ACCT-02": 900_000, "ACCT-03": 300_000,
    "ACCT-04": 250_000, "ACCT-05": 4_500_000, "ACCT-06": 2_000_000,
    "ACCT-07": 150_000,
}  # fmt: skip


def _rng(seed: int, stream: int) -> np.random.Generator:
    return np.random.default_rng([seed, 71, stream])


def _fy_label(ts: pd.DatetimeIndex) -> list[str]:
    fy = np.where(ts.month >= 10, ts.year + 1, ts.year)
    return [f"FY{int(y) % 100:02d}" for y in fy]


def _fq_label(ts: pd.DatetimeIndex) -> list[str]:
    return [f"Q{int(q)}" for q in ((ts.month - 10) % 12) // 3 + 1]


def appropriations(seed: int = 42) -> pd.DataFrame:
    rng = _rng(seed, 1)
    rows = []
    for acct, title, admin, base, growth, *_ in ACCOUNTS:
        for i, fy in enumerate(FISCAL_YEARS):
            jitter = 1.0 + float(rng.normal(0, 0.004))
            rows.append(
                {
                    "account_id": acct,
                    "account_title": title,
                    "administration": admin,
                    "fiscal_year": fy,
                    "enacted_budget": round(base * (1 + growth) ** i * jitter, 2),
                }
            )
    return pd.DataFrame(rows)


def _month_weights(q4_bunch: float, rng: np.random.Generator) -> np.ndarray:
    """Obligation weights across the 12 fiscal months (Oct..Sep)."""
    w = np.ones(12)
    w[9:] += q4_bunch * 4.0  # Jul-Sep
    w[11] += q4_bunch * 4.0  # September rush
    w = w * rng.uniform(0.85, 1.15, size=12)
    return np.asarray(w / w.sum())


def transactions(approp: pd.DataFrame, seed: int = 42) -> pd.DataFrame:
    rng = _rng(seed, 2)
    months = pd.date_range(_dims.FY_START, _dims.FY_END, freq="MS")
    fy_of = _fy_label(months)
    fq_of = _fq_label(months)
    enacted = {
        (str(r.account_id), str(r.fiscal_year)): cast("float", r.enacted_budget)
        for r in approp.itertuples()
    }
    rows = []
    for acct, title, _admin, _b, _g, rates, lag, ratio, q4 in ACCOUNTS:
        pas = PROGRAM_ACTIVITIES[acct]
        pa_share = rng.dirichlet(np.array([6.0, 3.0, 2.0]))
        ocs = list(OC_SHARES[acct])
        oc_share = np.array([OC_SHARES[acct][o] for o in ocs])
        oc_share = oc_share / oc_share.sum()
        # per-FY obligation matrix [cells x 12 months], normalised to the target
        cell_obl = {}
        for fi, fy in enumerate(FISCAL_YEARS):
            budget = enacted[(acct, fy)]
            target = min(
                budget * rates[fi] * float(rng.normal(1, 0.003)), budget * 0.999
            )
            mw = _month_weights(q4, rng)
            raw = np.zeros((len(pas), len(ocs), 12))
            for pi in range(len(pas)):
                for oi in range(len(ocs)):
                    noise = rng.lognormal(0, 0.12, size=12)
                    raw[pi, oi] = pa_share[pi] * oc_share[oi] * mw * noise
            cell_obl[fy] = raw / raw.sum() * target
        for pi, pa in enumerate(pas):
            for oi, oc in enumerate(ocs):
                series = np.concatenate([cell_obl[fy][pi, oi] for fy in FISCAL_YEARS])
                lagged = np.concatenate([np.full(lag, series[0]), series])[
                    : len(series)
                ]
                outlay = lagged * ratio * rng.uniform(0.97, 1.03, size=len(series))
                for mi, month in enumerate(months):
                    rows.append(
                        {
                            "account_id": acct,
                            "account_title": title,
                            "program_activity": pa,
                            "object_class_code": oc,
                            "object_class_name": OBJECT_CLASSES[oc],
                            "fiscal_year": fy_of[mi],
                            "fiscal_quarter": fq_of[mi],
                            "period_month": month.strftime("%Y-%m-%d"),
                            "obligations": round(float(series[mi]), 2),
                            "outlays": round(float(outlay[mi]), 2),
                        }
                    )
    return pd.DataFrame(rows)


def awards(seed: int = 42, records: int = DEFAULT_COUNT) -> pd.DataFrame:
    n = int(records)
    rng = _rng(seed, 3)
    acct_ids = [a[0] for a in ACCOUNTS]
    titles = {a[0]: a[1] for a in ACCOUNTS}
    p = np.array(_ACCOUNT_AWARD_WEIGHTS) / sum(_ACCOUNT_AWARD_WEIGHTS)
    pick = rng.choice(len(acct_ids), size=n, p=p)
    # a pool of invented recipients per account (so names repeat realistically)
    pool: dict[str, list[str]] = {}
    for acct in acct_ids:
        names: list[str] = []
        for _ in range(40):
            place = str(rng.choice(_dims._PLACE_START)) + str(
                rng.choice(_dims._PLACE_END)
            )
            names.append(f"{place} {rng.choice(_RECIPIENT_SUFFIX[acct])}")
        pool[acct] = names
    span = (pd.Timestamp(_dims.FY_END) - pd.Timestamp(_dims.FY_START)).days
    action = pd.Timestamp(_dims.FY_START) + pd.to_timedelta(
        rng.integers(0, span + 1, size=n), unit="D"
    )
    rows = []
    for i in range(n):
        acct = acct_ids[int(pick[i])]
        ocs = list(OC_SHARES[acct])
        oc = ocs[int(rng.integers(len(ocs)))]
        if acct in ("ACCT-04", "ACCT-02") and rng.random() < 0.45:
            atype = "Grant"
        else:
            atype = str(rng.choice(AWARD_TYPES, p=[0.82, 0.14, 0.04]))
        amount = float(
            np.clip(
                rng.lognormal(np.log(_ACCOUNT_AWARD_MEDIAN[acct]), 1.25),
                10_000,
                600_000_000,
            )
        )
        rows.append(
            {
                "award_id": f"AWD-{i + 1:06d}",
                "award_type": atype,
                "recipient_name": pool[acct][int(rng.integers(len(pool[acct])))],
                "recipient_state": str(rng.choice(_dims.STATES)),
                "account_id": acct,
                "account_title": titles[acct],
                "object_class_code": oc,
                "award_description": _AWARD_DESC[acct],
                "action_date": action[i].strftime("%Y-%m-%d"),
                "fiscal_year": _fy_label(pd.DatetimeIndex([action[i]]))[0],
                "fiscal_quarter": _fq_label(pd.DatetimeIndex([action[i]]))[0],
                "obligated_amount": round(amount, 2),
            }
        )
    return pd.DataFrame(rows)


def build(
    output_dir: Path | None, seed: int = 42, records: int = DEFAULT_COUNT
) -> dict[str, pd.DataFrame]:
    """Return ``{stem: DataFrame}``; never writes files."""
    approp = appropriations(seed)
    return {
        "bronze_va_budget_appropriations": approp,
        "bronze_va_budget_transactions": transactions(approp, seed),
        "bronze_va_budget_awards": awards(seed, records),
    }
