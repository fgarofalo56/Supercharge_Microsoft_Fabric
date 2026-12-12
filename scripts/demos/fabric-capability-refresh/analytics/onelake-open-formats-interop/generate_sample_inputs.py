"""Generate deterministic synthetic inputs for the OneLake open-formats demo.

Scenario: a synthetic federal energy-grid meter feed (no real people, no PII).
Outputs (written to --out, default ``sample_inputs/generated/``, not committed):

- ``meter_readings.csv``      2,000 rows (40 meters x 50 days), hashed meter ids
- ``table_metadata.json``     simulated Delta table properties used by local checks
- ``storage_files.json``      simulated file ages and tiers for lifecycle checks
- ``shortcut_graph.json``     simulated shortcut chain for the hop-limit check
- ``item_inventory.json``     simulated per-item file counts for the size report
- ``manifest.json``           sha256 of every file, for byte-identical rerun checks

Run from the repository root:

    FABRIC_POC_HASH_SALT=<any-local-string> python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/generate_sample_inputs.py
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

SEED = 5
METERS = 40
DAYS = 50
START = date(2026, 1, 1)
REGIONS = ("ridge-north", "ridge-south", "delta-east", "delta-west")
DEFAULT_OUT = Path(__file__).parent / "sample_inputs" / "generated"


def hash_id(raw: str, salt: str) -> str:
    """Return the first 16 hex chars of a salted sha256 (keeps fixtures small)."""
    return hashlib.sha256(f"{salt}:{raw}".encode()).hexdigest()[:16]


def build_meter_readings(rng: random.Random, salt: str) -> pd.DataFrame:
    """40 synthetic meters x 50 days of daily kWh."""
    rows = []
    for m in range(METERS):
        meter = hash_id(f"METER-{m:04d}", salt)
        region = REGIONS[m % len(REGIONS)]
        base = 180 + (m % 7) * 15
        for d in range(DAYS):
            rows.append(
                {
                    "meter_hash": meter,
                    "region": region,
                    "reading_date": (START + timedelta(days=d)).isoformat(),
                    "kwh": round(base + rng.uniform(-20, 20), 2),
                }
            )
    return pd.DataFrame(rows)


def table_metadata() -> list[dict[str, object]]:
    """Simulated Delta table properties (documented fields only)."""
    return [
        {
            "table": "meter_readings",
            "commits": 120,
            "data_format": "parquet",
            "deletion_vectors": False,
            "column_mapping": "name",
            "iceberg_compat": "V2",
            "void_columns": 0,
            "nested_without_field_ids": 0,
            "region": "eastus2",
        },
        {
            "table": "meter_events_hot",
            "commits": 5200,
            "data_format": "parquet",
            "deletion_vectors": False,
            "column_mapping": "name",
            "iceberg_compat": "V2",
            "void_columns": 0,
            "nested_without_field_ids": 0,
            "region": "eastus2",
        },
        {
            "table": "meter_corrections",
            "commits": 640,
            "data_format": "parquet",
            "deletion_vectors": True,
            "column_mapping": "name",
            "iceberg_compat": "V3",
            "void_columns": 1,
            "nested_without_field_ids": 0,
            "region": "eastus2",
        },
        {
            "table": "meter_attributes",
            "commits": 80,
            "data_format": "parquet",
            "deletion_vectors": False,
            "column_mapping": "none",
            "iceberg_compat": "none",
            "void_columns": 0,
            "nested_without_field_ids": 2,
            "region": "eastus2",
        },
        {
            "table": "partner_iceberg_equality",
            "commits": 30,
            "data_format": "parquet",
            "deletion_vectors": False,
            "column_mapping": "name",
            "iceberg_compat": "V2",
            "void_columns": 0,
            "nested_without_field_ids": 0,
            "region": "eastus2",
            "iceberg_equality_deletes": True,
        },
    ]


def storage_files(rng: random.Random) -> list[dict[str, object]]:
    """Simulated files: (file_id, age_days, tier, deleted_after_days)."""
    tiers = ("hot", "cool", "cold")
    out = []
    for i in range(60):
        tier = tiers[i % 3]
        out.append(
            {
                "file_id": f"f{i:03d}",
                "tier": tier,
                "stored_days_before_delete": rng.choice(
                    [5, 20, 29, 30, 45, 89, 90, 120]
                ),
            }
        )
    return out


def shortcut_graph() -> dict[str, object]:
    """A chain of shortcuts: lh_a -> lh_b -> ... plus one over-limit chain."""
    ok = [f"shortcut_{i}" for i in range(1, 6)]
    too_deep = [f"shortcut_{i}" for i in range(1, 8)]
    return {"max_hops": 5, "chains": {"within_limit": ok, "over_limit": too_deep}}


def item_inventory() -> list[dict[str, object]]:
    """Per-item file counts for the iterative-read arithmetic."""
    return [
        {"item": "lh_energy_bronze", "files": 12000},
        {"item": "lh_energy_silver", "files": 4999},
        {"item": "lh_energy_gold", "files": 5001},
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

    build_meter_readings(rng, salt).to_csv(
        args.out / "meter_readings.csv", index=False, lineterminator="\n"
    )
    write_json(args.out / "table_metadata.json", table_metadata())
    write_json(args.out / "storage_files.json", storage_files(rng))
    write_json(args.out / "shortcut_graph.json", shortcut_graph())
    write_json(args.out / "item_inventory.json", item_inventory())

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
