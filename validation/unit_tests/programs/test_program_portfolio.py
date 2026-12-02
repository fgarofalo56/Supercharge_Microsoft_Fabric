"""Tests for the program-portfolio generator."""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from data_generation.generators.programs.program_portfolio import (
    ProgramPortfolioGenerator,
    over_budget_programs,
)

START, END = datetime(2026, 1, 1), datetime(2026, 3, 31)


def _gen(seed: int = 42, n: int = 12) -> dict[str, pd.DataFrame]:
    return ProgramPortfolioGenerator(
        seed=seed, start_date=START, end_date=END
    ).generate_all(n)


def test_schema() -> None:
    f = _gen()
    assert list(f["bronze_program_intake"].columns) == [
        "program_id",
        "name",
        "sponsor_role",
        "stage",
        "start_date",
        "primary_cloud",
    ]
    assert set(f["bronze_program_cloud_cost"]["provider"]) == {"AWS", "Azure", "GCP"}
    assert {"usage_date", "program_id", "service", "cost_usd"} <= set(
        f["bronze_program_cloud_cost"].columns
    )
    assert {"cu_seconds", "workspace_id", "program_id"} <= set(
        f["bronze_program_fabric_usage"].columns
    )
    assert {"program_id", "budget_month", "budget_usd"} <= set(
        f["bronze_program_budget"].columns
    )


def test_at_least_two_over_budget() -> None:
    for seed in (1, 42, 99):
        f = _gen(seed)
        over = over_budget_programs(
            f["bronze_program_cloud_cost"], f["bronze_program_budget"]
        )
        assert len(over) >= 2, (seed, over)


def test_determinism() -> None:
    a, b = _gen(), _gen()
    for k in a:
        pd.testing.assert_frame_equal(a[k], b[k])
