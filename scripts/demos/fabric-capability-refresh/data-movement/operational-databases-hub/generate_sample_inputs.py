#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the operational-databases-hub demo.

Scenario: manufacturing predictive maintenance. A plant keeps equipment
telemetry in an operational database, searches maintenance notes by vector
similarity, streams row changes, and reviews its database estate in one place.
Equipment ids are synthetic codes (no PII), so no salted hashing is used.

Writes to ``--out`` (default ``sample_inputs/generated/``, not committed):
``telemetry.csv``, ``note_vectors.json``, ``change_events.jsonl``,
``db_estate.csv``, ``query_stats.csv``, ``schema_manifest.json``,
``horizondb_config.json``.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from pathlib import Path
from typing import Any

DEFAULT_SEED = 4122
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
DIM = 8
ENGINES = [
    "azure-sql-db",
    "azure-sql-mi",
    "fabric-sql-db",
    "postgres-flexible",
    "cosmos-fabric",
    "mirrored-db",
    "fabric-warehouse",
]


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def unit(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def telemetry(rng: random.Random) -> list[dict[str, Any]]:
    rows = []
    for eq in range(10):
        for minute in range(24):
            rows.append(
                {
                    "equipment_id": f"EQ-{eq:03d}",
                    "ts": f"2026-09-18T{minute // 6:02d}:{(minute % 6) * 10:02d}:00Z",
                    "vibration_mm_s": round(rng.gauss(2.5 + (eq == 7) * 3, 0.4), 3),
                    "temp_c": round(rng.gauss(61, 3), 2),
                    "status": "ok",
                }
            )
    return rows


def note_vectors(rng: random.Random) -> dict[str, Any]:
    notes = []
    for i in range(40):
        notes.append(
            {
                "note_id": f"N-{i:03d}",
                "vector": unit([rng.gauss(0, 1) for _ in range(DIM)]),
            }
        )
    target = notes[17]["vector"]
    query = unit(
        [v + rng.gauss(0, 0.02) for v in target]
    )  # planted nearest neighbour: N-017
    return {"dim": DIM, "notes": notes, "query": query, "expected_top1": "N-017"}


def change_events(rng: random.Random) -> list[dict[str, Any]]:
    """CloudEvents-shaped row changes with duplicates and out-of-order delivery."""
    events = []
    seq = 0
    for key in range(1, 9):
        for op in ("insert", "update", "update"):
            seq += 1
            events.append(
                {
                    "specversion": "1.0",
                    "id": f"evt-{seq:04d}",
                    "source": "synthetic://plant/sqldb/equipment",
                    "type": f"synthetic.row.{op}",
                    "time": f"2026-09-18T10:{seq % 60:02d}:00Z",
                    "data": {"key": f"EQ-{key:03d}", "seq": seq, "status": f"s{seq}"},
                }
            )
    events += [dict(e) for e in rng.sample(events, 5)]  # duplicate deliveries
    rng.shuffle(events)
    return events


def db_estate(rng: random.Random) -> list[dict[str, Any]]:
    return [
        {
            "resource_id": f"RES-{i:03d}",
            "engine": ENGINES[i % len(ENGINES)],
            "p95_ms": round(rng.uniform(5, 400), 1),
            "perf_monitoring_enabled": int(rng.random() > 0.3),
        }
        for i in range(28)
    ]


def query_stats(rng: random.Random) -> list[dict[str, Any]]:
    return [
        {"query_hash": f"q{i % 7}", "duration_ms": rng.randint(5, 900)}
        for i in range(70)
    ]


def schema_manifest() -> dict[str, Any]:
    """Names-only DACPAC stand-in. The flags are SYNTHETIC; the real validation is Fabric's."""
    objects = [{"name": f"dbo.T{i}", "kind": "table", "flag": None} for i in range(12)]
    objects += [
        {
            "name": "dbo.sp_legacy",
            "kind": "procedure",
            "flag": "uses-unsupported-feature",
        },
        {"name": "dbo.fn_clr", "kind": "function", "flag": "uses-unsupported-feature"},
    ]
    return {"package": "plant_ops_synthetic.dacpac", "objects": objects}


def horizondb_config() -> dict[str, Any]:
    return {
        "preview_enabled": False,
        "region": "<unconfirmed: check the portal>",
        "capacity": "<unconfirmed>",
        "extensions_requested": ["vector", "pg_diskann", "pg_textsearch", "azure_ai"],
        "creation": "portal-only",
    }


def generate(out: Path, seed: int = DEFAULT_SEED) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    paths = {
        n: out / n
        for n in (
            "telemetry.csv",
            "note_vectors.json",
            "change_events.jsonl",
            "db_estate.csv",
            "query_stats.csv",
            "schema_manifest.json",
            "horizondb_config.json",
        )
    }
    write_csv(paths["telemetry.csv"], telemetry(rng))
    paths["note_vectors.json"].write_text(
        json.dumps(note_vectors(rng), indent=1) + "\n", encoding="utf-8"
    )
    paths["change_events.jsonl"].write_text(
        "".join(json.dumps(e, sort_keys=True) + "\n" for e in change_events(rng)),
        encoding="utf-8",
    )
    write_csv(paths["db_estate.csv"], db_estate(rng))
    write_csv(paths["query_stats.csv"], query_stats(rng))
    paths["schema_manifest.json"].write_text(
        json.dumps(schema_manifest(), indent=1) + "\n", encoding="utf-8"
    )
    paths["horizondb_config.json"].write_text(
        json.dumps(horizondb_config(), indent=1) + "\n", encoding="utf-8"
    )
    return paths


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
