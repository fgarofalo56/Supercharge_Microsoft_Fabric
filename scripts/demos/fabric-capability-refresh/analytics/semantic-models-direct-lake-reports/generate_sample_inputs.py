"""Generate deterministic synthetic inputs for the semantic-model and Direct Lake demo.

Scenario: synthetic casino-resort food, beverage and retail sales (no PII).
Outputs (written to --out, default ``sample_inputs/generated/``, not committed):

- ``sales_fact.csv``         2,000 rows with salted-hash cashier ids
- ``dim_outlet.csv``         8 outlets
- ``model_scenarios.json``   simulated model configurations for the fallback logic
- ``composite_cases.json``   simulated table-mode combinations
- ``org_app_cases.json``     simulated org-app audience counts
- ``manifest.json``          sha256 of each file

Run from the repository root:

    FABRIC_POC_HASH_SALT=<any-local-string> python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/generate_sample_inputs.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SEED = 8
ROWS = 2000
CASHIERS = 40
START = date(2026, 9, 1)
OUTLETS = (
    ("O01", "Harbor Grill", "food"),
    ("O02", "Tide Pool Cafe", "food"),
    ("O03", "Summit Steakhouse", "food"),
    ("O04", "Lobby Bar", "beverage"),
    ("O05", "Sky Lounge", "beverage"),
    ("O06", "Gift Gallery", "retail"),
    ("O07", "Resort Boutique", "retail"),
    ("O08", "Sundries Shop", "retail"),
)
DEFAULT_OUT = Path(__file__).parent / "sample_inputs" / "generated"


def hash_id(raw: str, salt: str) -> str:
    """Return the first 16 hex chars of a salted sha256."""
    return hashlib.sha256(f"{salt}:{raw}".encode()).hexdigest()[:16]


def build_sales(rng: random.Random, salt: str) -> pd.DataFrame:
    """2,000 synthetic sales lines."""
    cashiers = [hash_id(f"CASHIER-{i:03d}", salt) for i in range(CASHIERS)]
    rows = []
    for i in range(ROWS):
        outlet = rng.choice(OUTLETS)
        rows.append(
            {
                "sale_id": i + 1,
                "outlet_id": outlet[0],
                "sale_date": (START + timedelta(days=rng.randrange(90))).isoformat(),
                "cashier_hash": rng.choice(cashiers),
                "amount": round(rng.uniform(4, 180), 2),
            }
        )
    return pd.DataFrame(rows)


def model_scenarios() -> list[dict[str, object]]:
    """Simulated models: storage mode, SKU, table size and what the query touches."""
    base = {
        "sku": "F64",
        "rows": 2_000,
        "parquet_files": 20,
        "row_groups": 20,
        "uses_sql_view": False,
        "sql_granular_security": False,
        "direct_lake_behavior": "Automatic",
    }
    return [
        {**base, "name": "onelake_small", "mode": "onelake"},
        {**base, "name": "sql_small", "mode": "sql"},
        {**base, "name": "sql_view", "mode": "sql", "uses_sql_view": True},
        {**base, "name": "sql_rls", "mode": "sql", "sql_granular_security": True},
        {
            **base,
            "name": "sql_view_directlakeonly",
            "mode": "sql",
            "uses_sql_view": True,
            "direct_lake_behavior": "DirectLakeOnly",
        },
        {**base, "name": "sql_rows_over_f64", "mode": "sql", "rows": 1_600_000_000},
        {
            **base,
            "name": "onelake_rows_over_f64",
            "mode": "onelake",
            "rows": 1_600_000_000,
        },
        {
            **base,
            "name": "sql_files_over_f2",
            "mode": "sql",
            "sku": "F2",
            "parquet_files": 1_001,
        },
        {
            **base,
            "name": "sql_files_at_f2_limit",
            "mode": "sql",
            "sku": "F2",
            "parquet_files": 1_000,
        },
    ]


def composite_cases() -> list[dict[str, object]]:
    """Table-mode combinations inside one model."""
    return [
        {"name": "onelake_plus_import", "modes": ["directlake_onelake", "import"]},
        {
            "name": "onelake_plus_directquery",
            "modes": ["directlake_onelake", "directquery"],
        },
        {"name": "sql_plus_import", "modes": ["directlake_sql", "import"]},
        {"name": "sql_plus_directquery", "modes": ["directlake_sql", "directquery"]},
        {"name": "sql_plus_dual", "modes": ["directlake_sql", "dual"]},
    ]


def org_app_cases() -> list[dict[str, int]]:
    """Org app audience counts (documented maximum is 25)."""
    return [{"audiences": 1}, {"audiences": 25}, {"audiences": 26}]


def write_json(path: Path, payload: object) -> None:
    """Write stable, sorted JSON."""
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)

    salt = os.environ.get("FABRIC_POC_HASH_SALT", "")
    if not salt:
        print("FABRIC_POC_HASH_SALT must be set (any non-empty string for local runs)")
        return 1
    rng = random.Random(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    build_sales(rng, salt).to_csv(
        args.out / "sales_fact.csv", index=False, lineterminator="\n"
    )
    pd.DataFrame(OUTLETS, columns=["outlet_id", "outlet_name", "category"]).to_csv(
        args.out / "dim_outlet.csv", index=False, lineterminator="\n"
    )
    write_json(args.out / "model_scenarios.json", model_scenarios())
    write_json(args.out / "composite_cases.json", composite_cases())
    write_json(args.out / "org_app_cases.json", org_app_cases())
    manifest = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(args.out.iterdir())
        if p.is_file() and p.name != "manifest.json"
    }
    write_json(args.out / "manifest.json", manifest)
    total = sum(p.stat().st_size for p in args.out.iterdir() if p.is_file())
    print(
        f"wrote {len(manifest)} files to {args.out} ({total} bytes, seed={args.seed})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
