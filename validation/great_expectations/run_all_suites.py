"""Run domain expectation suites against deterministic generator records."""

from __future__ import annotations

import json
import sys
import warnings
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

warnings.filterwarnings("ignore")

import great_expectations as gx
from great_expectations.core.expectation_configuration import (
    ExpectationConfiguration,
)
from great_expectations.core.expectation_suite import ExpectationSuite
from great_expectations.expectations.registry import (
    get_expectation_impl,
)

if TYPE_CHECKING:
    import pandas as pd

ROOT = Path(__file__).parent
REPO_ROOT = ROOT.parents[1]
EXPECT_DIR = ROOT / "expectations"
RECORD_COUNT = 100
SEED = 20261117

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from data_generation.generators.compliance_generator import ComplianceGenerator
from data_generation.generators.financial_generator import FinancialGenerator
from data_generation.generators.player_generator import PlayerGenerator
from data_generation.generators.security_generator import SecurityGenerator
from data_generation.generators.slot_machine_generator import SlotMachineGenerator
from data_generation.generators.table_games_generator import TableGamesGenerator


def generate_suite_data() -> list[tuple[str, pd.DataFrame]]:
    """Generate deterministic records using each suite's canonical generator."""
    start_date = datetime(2026, 1, 1)
    end_date = datetime(2026, 1, 31)
    generators = [
        ("slot_machine_suite", SlotMachineGenerator),
        ("player_suite", PlayerGenerator),
        ("compliance_suite", ComplianceGenerator),
        ("financial_suite", FinancialGenerator),
        ("security_suite", SecurityGenerator),
        ("table_games_suite", TableGamesGenerator),
    ]
    return [
        (
            suite_name,
            generator(
                seed=SEED,
                start_date=start_date,
                end_date=end_date,
            ).generate(RECORD_COUNT, show_progress=False),
        )
        for suite_name, generator in generators
    ]


def load_suite(name: str) -> ExpectationSuite:
    """Load a legacy JSON suite, rejecting unsupported expectation types."""
    path = EXPECT_DIR / f"{name}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    suite = ExpectationSuite(expectation_suite_name=name, meta=data.get("meta", {}))
    configs = []
    for exp in data["expectations"]:
        etype = exp["expectation_type"]
        get_expectation_impl(etype)
        configs.append(
            ExpectationConfiguration(
                expectation_type=etype,
                kwargs=exp.get("kwargs", {}),
                meta=exp.get("meta", {}),
            )
        )
    suite.add_expectation_configurations(configs)
    return suite


def validate_suite(
    context: Any,
    datasource: Any,
    suite_name: str,
    dataframe: pd.DataFrame,
) -> dict[str, Any]:
    """Validate one generated DataFrame and return a concise result summary."""
    suite = load_suite(suite_name)
    context.add_or_update_expectation_suite(expectation_suite=suite)

    asset_name = f"{suite_name}_generated"
    asset = datasource.add_dataframe_asset(name=asset_name)
    batch_request = asset.build_batch_request(dataframe=dataframe)
    validator = context.get_validator(
        batch_request=batch_request,
        expectation_suite_name=suite_name,
    )
    result = validator.validate(result_format="BASIC")
    stats = result.statistics
    return {
        "suite": suite_name,
        "generator": suite_name.removesuffix("_suite"),
        "rows": len(dataframe),
        "success": result.success,
        "evaluated": stats.get("evaluated_expectations"),
        "successful": stats.get("successful_expectations"),
        "unsuccessful": stats.get("unsuccessful_expectations"),
        "success_percent": round(stats.get("success_percent", 0), 1),
        "failed": [
            {
                "type": item.expectation_config.expectation_type,
                "column": item.expectation_config.kwargs.get("column"),
                "unexpected_count": (item.result or {}).get("unexpected_count", 0),
            }
            for item in result.results
            if not item.success
        ][:8],
    }


def main() -> int:
    """Validate all six generated domains and return a process exit code."""
    context = gx.get_context(mode="ephemeral")
    datasource = context.sources.add_pandas(name="pandas_runtime")
    summaries = [
        validate_suite(context, datasource, suite_name, dataframe)
        for suite_name, dataframe in generate_suite_data()
    ]
    print(json.dumps(summaries, indent=2, default=str))

    total = len(summaries)
    passed = sum(1 for summary in summaries if summary["success"])
    print(f"\n=== Overall: {passed}/{total} suites passed ===", file=sys.stderr)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
