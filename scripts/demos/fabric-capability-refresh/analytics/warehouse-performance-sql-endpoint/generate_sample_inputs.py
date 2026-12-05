"""Generate deterministic synthetic inputs for the warehouse performance demo.

Scenario: synthetic casino slot telemetry (machines, zones, coin-in; no PII).
Outputs (written to --out, default ``sample_inputs/generated/``, not committed):

- ``slot_telemetry.csv``    2,000 rows with salted-hash machine ids
- ``delta_tables.json``     simulated Delta table properties for the sync-upgrade preflight
- ``pool_config.json``      simulated custom SQL pool and classifier configuration
- ``statements.json``       simulated statements used to exercise the classifier
- ``manifest.json``         sha256 of each file

Run from the repository root:

    FABRIC_POC_HASH_SALT=<any-local-string> python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/generate_sample_inputs.py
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

SEED = 7
ROWS = 2000
MACHINES = 100
START = date(2026, 10, 1)
ZONES = ("high-limit", "main-floor", "bar-top", "sportsbook-annex")
DEFAULT_OUT = Path(__file__).parent / "sample_inputs" / "generated"


def hash_id(raw: str, salt: str) -> str:
    """Return the first 16 hex chars of a salted sha256."""
    return hashlib.sha256(f"{salt}:{raw}".encode()).hexdigest()[:16]


def build_telemetry(rng: random.Random, salt: str) -> pd.DataFrame:
    """2,000 synthetic telemetry rows."""
    machines = [hash_id(f"SLOT-{i:04d}", salt) for i in range(MACHINES)]
    rows = []
    for i in range(ROWS):
        rows.append(
            {
                "event_id": i + 1,
                "machine_hash": rng.choice(machines),
                "zone": rng.choice(ZONES),
                "event_date": (START + timedelta(days=rng.randrange(60))).isoformat(),
                "coin_in": round(rng.uniform(1, 500), 2),
            }
        )
    return pd.DataFrame(rows)


def delta_tables() -> list[dict[str, object]]:
    """Simulated table properties relevant to metadata sync V2 (documented blockers only)."""
    return [
        {
            "table": "dbo.fact_slot_telemetry",
            "checkpoint_policy": "v2",
            "multi_part_checkpoint": False,
            "column_mapping": "name",
            "commits_since_checkpoint": 12,
            "rows": 2000,
        },
        {
            "table": "dbo.fact_legacy_events",
            "checkpoint_policy": "classic",
            "multi_part_checkpoint": True,
            "column_mapping": "none",
            "commits_since_checkpoint": 40,
            "rows": 500,
        },
        {
            "table": "dbo.dim_slot_id_mapped",
            "checkpoint_policy": "classic",
            "multi_part_checkpoint": False,
            "column_mapping": "id",
            "commits_since_checkpoint": 5,
            "rows": 100,
        },
        {
            "table": "dbo.fact_noisy_commits",
            "checkpoint_policy": "classic",
            "multi_part_checkpoint": False,
            "column_mapping": "name",
            "commits_since_checkpoint": 1400,
            "rows": 800,
        },
    ]


def pool_config() -> dict[str, object]:
    """Simulated custom SQL pool setup; sums to 100 percent with one default pool."""
    return {
        "customSQLPoolsEnabled": True,
        "customSQLPools": [
            {"name": "ReportingPool", "maxResourcePercentage": 60, "default": True},
            {"name": "LoadPool", "maxResourcePercentage": 40, "default": False},
        ],
        "classifier": {
            "type": "application_name",
            "rules": [
                {"match": "pipeline-loader", "pool": "LoadPool"},
                {"match": "powerbi", "pool": "ReportingPool"},
            ],
        },
    }


def statements() -> list[dict[str, str]]:
    """Simulated statements tagged with application names."""
    return [
        {
            "id": "s1",
            "application_name": "pipeline-loader",
            "text": "INSERT INTO dbo.fact_slot_telemetry SELECT 1",
        },
        {
            "id": "s2",
            "application_name": "powerbi",
            "text": "SELECT TOP 10 * FROM dbo.fact_slot_telemetry",
        },
        {
            "id": "s3",
            "application_name": "ssms",
            "text": "SELECT COUNT(*) FROM dbo.fact_slot_telemetry",
        },
    ]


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
    build_telemetry(rng, salt).to_csv(
        args.out / "slot_telemetry.csv", index=False, lineterminator="\n"
    )
    write_json(args.out / "delta_tables.json", delta_tables())
    write_json(args.out / "pool_config.json", pool_config())
    write_json(args.out / "statements.json", statements())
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
