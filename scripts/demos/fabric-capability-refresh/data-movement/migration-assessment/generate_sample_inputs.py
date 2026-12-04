#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the migration-assessment demo.

Scenario: an insurance claims analytics team inventories an Azure Data Factory
estate, legacy Dataflow Gen1 items and a Teradata schema BEFORE changing
anything. No real names, no PII, no hashing needed (identifiers are asset codes).

Writes three CSVs to ``--out`` (default ``sample_inputs/generated/``, not committed):
``adf_inventory.csv``, ``gen1_dataflows.csv``, ``teradata_objects.csv``.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

DEFAULT_SEED = 4120
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
ADF_ROWS = 40
GEN1_ROWS = 12
TERADATA_ROWS = 30

TRIGGERS = ["none", "schedule", "storage_event", "tumbling_window", "custom_event"]
CONNECTORS = ["sql", "blob", "adls", "rest", "sap", "longtail"]
# SYNTHETIC stand-in transform names. The real eligibility list comes from the
# Fabric assessment output, never from this file.
MDF_TRANSFORMS = [
    "select",
    "filter",
    "join",
    "aggregate",
    "derive",
    "window",
    "pivot",
    "externalcall",
]


def adf_inventory(rng: random.Random) -> list[dict[str, object]]:
    """Return ADF-like pipeline / mapping-data-flow inventory rows."""
    rows: list[dict[str, object]] = []
    for i in range(ADF_ROWS):
        kind = "mapping_dataflow" if i % 5 == 4 else "pipeline"
        transforms = (
            ";".join(sorted(rng.sample(MDF_TRANSFORMS, rng.randint(2, 4))))
            if kind == "mapping_dataflow"
            else ""
        )
        rows.append(
            {
                "asset_id": f"ADF-{i:03d}",
                "kind": kind,
                "name": f"claims_{kind}_{i:03d}",
                "activity_count": rng.randint(2, 18),
                "uses_shir": int(rng.random() < 0.12),
                "uses_managed_vnet_ir": int(rng.random() < 0.08),
                "uses_ssis_ir": int(rng.random() < 0.06),
                "trigger_type": rng.choice(TRIGGERS),
                "connector": rng.choice(CONNECTORS),
                "mdf_transforms": transforms,
            }
        )
    return rows


def gen1_dataflows(rng: random.Random) -> list[dict[str, object]]:
    """Return Dataflow Gen1 items with schedule and connection metadata."""
    return [
        {
            "dataflow_id": f"DF1-{i:03d}",
            "name": f"claims_gen1_{i:03d}",
            "schedule_cron": rng.choice(["0 2 * * *", "30 3 * * 1-5", "0 */6 * * *"]),
            "connection_count": rng.randint(1, 4),
        }
        for i in range(GEN1_ROWS)
    ]


def teradata_objects(rng: random.Random) -> list[dict[str, object]]:
    """Return a synthetic Teradata schema manifest (names only, no DDL bodies)."""
    types = ["table", "table", "view", "view", "procedure", "macro"]
    return [
        {
            "object_id": f"TD-{i:03d}",
            "object_type": rng.choice(types),
            "name": f"CLAIMS_{i:03d}",
            "lines_of_sql": rng.randint(5, 400),
            "teradata_specific": int(rng.random() < 0.3),
        }
        for i in range(TERADATA_ROWS)
    ]


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def generate(out: Path, seed: int = DEFAULT_SEED) -> dict[str, Path]:
    """Write all inputs deterministically; return name -> path."""
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    files = {
        "adf_inventory": (out / "adf_inventory.csv", adf_inventory(rng)),
        "gen1_dataflows": (out / "gen1_dataflows.csv", gen1_dataflows(rng)),
        "teradata_objects": (out / "teradata_objects.csv", teradata_objects(rng)),
    }
    for path, rows in files.values():
        write_csv(path, rows)
    return {name: path for name, (path, _) in files.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)
    for name, path in generate(args.out, args.seed).items():
        print(f"wrote {name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
