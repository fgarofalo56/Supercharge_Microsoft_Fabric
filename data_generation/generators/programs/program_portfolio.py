"""Program-portfolio generator: intake, cloud cost, Fabric usage and budgets.

All programs are made-up and neutral. A fixed set of programs is deliberately
over budget (budget is set below actual spend), so "which programs are over
budget" has a deterministic answer for a given seed.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from ..base_generator import BaseGenerator
from ._common import guid, month_starts, window_days

PROGRAM_NAMES = (
    "Project Alder",
    "Project Birch",
    "Project Cedar",
    "Project Dune",
    "Project Ember",
    "Project Fjord",
    "Project Granite",
    "Project Harbor",
    "Project Iris",
    "Project Juniper",
    "Project Kestrel",
    "Project Lantern",
    "Project Meadow",
    "Project Nimbus",
    "Project Orchid",
    "Project Prism",
)
SPONSOR_ROLES = (
    "Chief Data Officer",
    "VP Operations",
    "Director of Analytics",
    "Head of Customer Care",
    "Chief Information Officer",
    "Finance Director",
)
STAGES = ("Intake", "Discovery", "Pilot", "Scale", "Sustain")
CLOUDS = ("AWS", "Azure", "GCP")
SERVICES = {
    "AWS": ("EC2", "S3", "Redshift", "Lambda"),
    "Azure": ("Virtual Machines", "Blob Storage", "Synapse", "Functions"),
    "GCP": ("Compute Engine", "Cloud Storage", "BigQuery", "Cloud Run"),
}
MIN_PROGRAMS = 6
MAX_PROGRAMS = 16
OVER_BUDGET_COUNT = 3
FABRIC_CAPACITY_NAME = "Example-F64-Capacity"
F64_CU_PER_DAY = 64 * 86_400

INTAKE_COLUMNS = [
    "program_id",
    "name",
    "sponsor_role",
    "stage",
    "start_date",
    "primary_cloud",
]
COST_COLUMNS = [
    "usage_date",
    "program_id",
    "provider",
    "service",
    "cost_usd",
]
FABRIC_COLUMNS = [
    "usage_date",
    "workspace_id",
    "workspace_name",
    "program_id",
    "capacity_name",
    "cu_seconds",
]
BUDGET_COLUMNS = ["program_id", "budget_month", "budget_usd"]


class ProgramPortfolioGenerator(BaseGenerator):
    """Generate the four ``bronze_program_*`` tables."""

    def __init__(self, num_programs: int = 12, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.num_programs = int(min(MAX_PROGRAMS, max(MIN_PROGRAMS, num_programs)))
        self.over_budget_programs: list[str] = []

    def generate_record(self) -> dict[str, Any]:
        """Return one intake record."""
        return {str(k): v for k, v in self._intake().iloc[0].to_dict().items()}

    def _intake(self) -> pd.DataFrame:
        rng = self.rng
        names = rng.permutation(len(PROGRAM_NAMES))[: self.num_programs]
        rows = []
        for i, nidx in enumerate(names):
            rows.append(
                {
                    "program_id": f"PRG-{i + 1:03d}",
                    "name": PROGRAM_NAMES[int(nidx)],
                    "sponsor_role": SPONSOR_ROLES[
                        int(rng.integers(len(SPONSOR_ROLES)))
                    ],
                    "stage": STAGES[int(rng.integers(len(STAGES)))],
                    "start_date": (
                        self.start_date - pd.Timedelta(days=int(rng.integers(30, 540)))
                    ).date(),
                    "primary_cloud": CLOUDS[int(rng.integers(len(CLOUDS)))],
                }
            )
        return pd.DataFrame(rows, columns=INTAKE_COLUMNS)

    def _cost(self, intake: pd.DataFrame) -> pd.DataFrame:
        rng = self.rng
        days = window_days(self.start_date, self.end_date)
        frames = []
        for p in intake.itertuples(index=False):
            scale = float(rng.uniform(300, 2500))
            others = [c for c in CLOUDS if c != p.primary_cloud]
            providers = [
                (str(p.primary_cloud), 1.0),
                (others[int(rng.integers(2))], 0.12),
            ]
            for provider, share in providers:
                for svc in SERVICES[provider]:
                    svc_w = float(rng.uniform(0.1, 0.5))
                    noise = rng.normal(1.0, 0.08, size=len(days)).clip(0.6, 1.5)
                    frames.append(
                        pd.DataFrame(
                            {
                                "usage_date": days,
                                "program_id": p.program_id,
                                "provider": provider,
                                "service": svc,
                                "cost_usd": np.round(scale * share * svc_w * noise, 2),
                            }
                        )
                    )
        return pd.concat(frames, ignore_index=True)[COST_COLUMNS]

    def _fabric(self, intake: pd.DataFrame) -> pd.DataFrame:
        rng = self.rng
        days = window_days(self.start_date, self.end_date)
        frames = []
        for p in intake.itertuples(index=False):
            share = float(rng.uniform(0.01, 0.08))
            noise = rng.normal(1.0, 0.15, size=len(days)).clip(0.3, 2.0)
            frames.append(
                pd.DataFrame(
                    {
                        "usage_date": days,
                        "workspace_id": guid(rng),
                        "workspace_name": f"ws_{str(p.name).split()[-1].lower()}",
                        "program_id": p.program_id,
                        "capacity_name": FABRIC_CAPACITY_NAME,
                        "cu_seconds": np.round(F64_CU_PER_DAY * share * noise, 0),
                    }
                )
            )
        return pd.concat(frames, ignore_index=True)[FABRIC_COLUMNS]

    def _budget(self, intake: pd.DataFrame, cost: pd.DataFrame) -> pd.DataFrame:
        rng = self.rng
        pids = list(intake["program_id"])
        over = {pids[int(i)] for i in rng.permutation(len(pids))[:OVER_BUDGET_COUNT]}
        self.over_budget_programs = sorted(over)
        months = month_starts(self.start_date, self.end_date)
        cost = cost.assign(
            budget_month=pd.to_datetime(cost["usage_date"]).dt.to_period("M")
        )
        monthly = cost.groupby(["program_id", "budget_month"])["cost_usd"].sum()
        rows = []
        for pid in pids:
            # Over-budget programs get a budget below actual spend, others above.
            factor = float(
                rng.uniform(0.70, 0.85) if pid in over else rng.uniform(1.2, 1.5)
            )
            for m in months:
                actual = float(monthly.get((pid, pd.Period(m, "M")), 0.0))
                rows.append(
                    {
                        "program_id": pid,
                        "budget_month": m,
                        "budget_usd": round(actual * factor, 2),
                    }
                )
        return pd.DataFrame(rows, columns=BUDGET_COLUMNS)

    def generate_all(self, n: int | None = None) -> dict[str, pd.DataFrame]:
        """Generate all tables. ``n`` (if given) sets the number of programs."""
        if n is not None:
            self.num_programs = int(min(MAX_PROGRAMS, max(MIN_PROGRAMS, n)))
        intake = self._intake()
        cost = self._cost(intake)
        fabric = self._fabric(intake)
        budget = self._budget(intake, cost)
        return {
            "bronze_program_intake": intake,
            "bronze_program_cloud_cost": cost,
            "bronze_program_fabric_usage": fabric,
            "bronze_program_budget": budget,
        }


def over_budget_programs(cost: pd.DataFrame, budget: pd.DataFrame) -> list[str]:
    """Program ids whose total spend exceeds their total budget."""
    spend = cost.groupby("program_id")["cost_usd"].sum()
    bud = budget.groupby("program_id")["budget_usd"].sum()
    return sorted(spend.index[spend > bud.reindex(spend.index)].tolist())
