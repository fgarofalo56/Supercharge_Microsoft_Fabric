"""Local deterministic validation for the semantic-model and Direct Lake demo.

LOCAL SIMULATION ONLY. It encodes the documented Direct Lake fallback and
composite-model rules from docs/features/direct-lake.md and
docs/features/composite-models.md and checks them against synthetic scenarios,
plus row-count and total assertions on the synthetic sales fixture. It does not
connect to Power BI or Fabric.

Run from the repository root, after generate_sample_inputs.py:

    python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/local_validation.py

Exit code 0 when every assertion holds, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

DEFAULT_IN = Path(__file__).parent / "sample_inputs" / "generated"
ORG_APP_MAX_AUDIENCES = 25

# SKU -> (parquet files per table, row groups per table, rows per table in millions).
# Source: docs/features/direct-lake.md guardrail table (verified 2026-12-04).
GUARDRAILS: dict[str, tuple[int, int, int]] = {
    "F2": (1_000, 1_000, 300),
    "F4": (1_000, 1_000, 300),
    "F8": (1_000, 1_000, 300),
    "F16": (1_000, 1_000, 300),
    "F32": (1_000, 1_000, 300),
    "F64": (5_000, 5_000, 1_500),
}


def guardrail_exceeded(scenario: dict[str, object]) -> bool:
    """True when files, row groups or rows exceed the SKU limits."""
    files, groups, million_rows = GUARDRAILS[str(scenario["sku"])]
    return (
        int(scenario["parquet_files"]) > files  # type: ignore[arg-type]
        or int(scenario["row_groups"]) > groups  # type: ignore[arg-type]
        or int(scenario["rows"]) > million_rows * 1_000_000  # type: ignore[arg-type]
    )


def query_outcome(scenario: dict[str, object]) -> str:
    """Documented outcome for a query: direct-lake, directquery-fallback or error.

    Direct Lake on OneLake never falls back (guardrail breach makes refresh fail
    and the model unqueryable). Direct Lake on SQL falls back for SQL views, SQL
    granular security and guardrail breaches unless behavior is DirectLakeOnly.
    """
    exceeded = guardrail_exceeded(scenario)
    if scenario["mode"] == "onelake":
        return "error" if exceeded else "direct-lake"
    needs_fallback = (
        exceeded
        or bool(scenario["uses_sql_view"])
        or bool(scenario["sql_granular_security"])
    )
    if not needs_fallback:
        return "direct-lake"
    return (
        "error"
        if scenario["direct_lake_behavior"] == "DirectLakeOnly"
        else "directquery-fallback"
    )


def composite_allowed(modes: list[str]) -> bool:
    """Direct Lake on SQL cannot share a model with DirectQuery or Dual tables."""
    return not ("directlake_sql" in modes and ({"directquery", "dual"} & set(modes)))


def tmdl_for(
    table: str, columns: list[tuple[str, str]], measure: tuple[str, str]
) -> str:
    """Render a minimal TMDL table (documented keywords only, tab indentation)."""
    lines = [f"table {table}"]
    for name, data_type in columns:
        lines += [
            f"\tcolumn {name}",
            f"\t\tdataType: {data_type}",
            f"\t\tsourceColumn: {name}",
        ]
    lines += [f"\tmeasure '{measure[0]}' = {measure[1]}"]
    return "\n".join(lines) + "\n"


def run(inputs: Path) -> list[str]:
    """Run every check and return failure messages (empty means pass)."""
    failures: list[str] = []

    def check(condition: bool, message: str) -> None:
        print(("PASS " if condition else "FAIL ") + message)
        if not condition:
            failures.append(message)

    sales = pd.read_csv(inputs / "sales_fact.csv")
    outlets = pd.read_csv(inputs / "dim_outlet.csv")
    check(len(sales) == 2000, f"sales_fact has 2000 rows (got {len(sales)})")
    check(len(outlets) == 8, "dim_outlet has 8 rows")
    check(
        sales["outlet_id"].isin(outlets["outlet_id"]).all(),
        "every sale joins to an outlet",
    )
    check(sales["cashier_hash"].str.len().eq(16).all(), "cashier ids are salted hashes")
    joined = sales.merge(outlets, on="outlet_id")
    check(len(joined) == len(sales), "join preserves 2000 rows (no fan-out)")
    by_category = joined.groupby("category")["amount"].sum().round(2)
    check(
        abs(by_category.sum() - sales["amount"].sum()) < 0.01,
        "category totals add up to the fact total",
    )
    print(
        f"INFO total amount: {sales['amount'].sum():.2f}; by category: {by_category.to_dict()}"
    )

    scenarios = {
        s["name"]: s
        for s in json.loads(
            (inputs / "model_scenarios.json").read_text(encoding="utf-8")
        )
    }
    expected = {
        "onelake_small": "direct-lake",
        "sql_small": "direct-lake",
        "sql_view": "directquery-fallback",
        "sql_rls": "directquery-fallback",
        "sql_view_directlakeonly": "error",
        "sql_rows_over_f64": "directquery-fallback",
        "onelake_rows_over_f64": "error",
        "sql_files_over_f2": "directquery-fallback",
        "sql_files_at_f2_limit": "direct-lake",
    }
    for name, outcome in expected.items():
        check(query_outcome(scenarios[name]) == outcome, f"{name}: {outcome}")

    composites = {
        c["name"]: c["modes"]
        for c in json.loads(
            (inputs / "composite_cases.json").read_text(encoding="utf-8")
        )
    }
    check(
        composite_allowed(composites["onelake_plus_import"]),
        "Direct Lake on OneLake + Import is allowed",
    )
    check(
        composite_allowed(composites["onelake_plus_directquery"]),
        "Direct Lake on OneLake + DirectQuery is allowed (via XMLA tools)",
    )
    check(
        composite_allowed(composites["sql_plus_import"]),
        "Direct Lake on SQL + Import has no documented conflict",
    )
    check(
        not composite_allowed(composites["sql_plus_directquery"]),
        "Direct Lake on SQL + DirectQuery is rejected",
    )
    check(
        not composite_allowed(composites["sql_plus_dual"]),
        "Direct Lake on SQL + Dual is rejected",
    )

    audiences = [
        c["audiences"]
        for c in json.loads((inputs / "org_app_cases.json").read_text(encoding="utf-8"))
    ]
    check(
        [a <= ORG_APP_MAX_AUDIENCES for a in audiences] == [True, True, False],
        "org app audiences: 1 and 25 allowed, 26 rejected (documented maximum 25)",
    )

    tmdl = tmdl_for(
        "fact_sales",
        [("sale_id", "int64"), ("amount", "double")],
        ("Total Sales", "SUM(fact_sales[amount])"),
    )
    check(
        tmdl.startswith("table fact_sales\n") and "\tcolumn amount\n" in tmdl,
        "generated TMDL uses table/column keywords with tab indentation",
    )
    check(
        tmdl
        == tmdl_for(
            "fact_sales",
            [("sale_id", "int64"), ("amount", "double")],
            ("Total Sales", "SUM(fact_sales[amount])"),
        ),
        "TMDL rendering is deterministic",
    )

    manifest = json.loads((inputs / "manifest.json").read_text(encoding="utf-8"))
    check(
        {"sales_fact.csv", "dim_outlet.csv"} <= set(manifest),
        "manifest lists the fixtures",
    )
    return failures


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--inputs", "--in", dest="inputs", type=Path, default=DEFAULT_IN
    )
    args = parser.parse_args(argv)
    if not (args.inputs / "manifest.json").is_file():
        print(
            f"no generated inputs in {args.inputs}; run generate_sample_inputs.py first"
        )
        return 1
    failures = run(args.inputs)
    if failures:
        print(f"LOCAL VALIDATION FAILED: {len(failures)} check(s)")
        return 1
    print("LOCAL VALIDATION OK (simulation only; not executed in Fabric)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
