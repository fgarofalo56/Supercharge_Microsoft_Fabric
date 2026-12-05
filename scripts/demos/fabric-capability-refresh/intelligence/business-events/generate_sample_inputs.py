#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the business-events demo.

Scenario: manufacturing predictive maintenance. Business events describe
operational facts (``MaintenanceThresholdBreached``, ``WorkOrderClosed``)
published by several item types and consumed by Eventstream and Activator
independently. No people, no PII; equipment ids are plain codes, so
FABRIC_POC_HASH_SALT is unused.

Writes to ``--out`` (default ``sample_inputs/generated/``, not committed):
``event_schema_set.json``, ``publish_batch.jsonl``, ``bus_fixture.jsonl``,
``consumers.json``.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/business-events/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DEFAULT_SEED = 5202
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
START = datetime(2026, 12, 2, 6, 0, 0, tzinfo=timezone.utc)
PUBLISHERS = ["notebook", "udf", "eventstream", "activator"]

SCHEMA_SET: dict[str, Any] = {
    "name": "ess-maintenance-demo",
    "region": "eastus2",
    "eventTypes": {
        "MaintenanceThresholdBreached": {
            "version": "v1",
            "schema": {
                "type": "object",
                "required": ["equipmentId", "metric", "value", "threshold"],
                "properties": {
                    "equipmentId": {"type": "string"},
                    "metric": {"type": "string", "enum": ["temp_c", "vibration_mm_s"]},
                    "value": {"type": "number"},
                    "threshold": {"type": "number"},
                },
            },
        },
        "WorkOrderClosed": {
            "version": "v1",
            "schema": {
                "type": "object",
                "required": ["workOrderId", "equipmentId", "durationMin"],
                "properties": {
                    "workOrderId": {"type": "string"},
                    "equipmentId": {"type": "string"},
                    "durationMin": {"type": "integer", "minimum": 0},
                },
            },
        },
    },
}

CONSUMERS = [
    {
        "name": "eventstream-consumer",
        "kind": "eventstream",
        "region": "eastus2",
        "schemaSet": "ess-maintenance-demo",
        "eventTypes": ["MaintenanceThresholdBreached", "WorkOrderClosed"],
    },
    {
        "name": "activator-consumer",
        "kind": "activator",
        "region": "eastus2",
        "schemaSet": "ess-maintenance-demo",
        "eventTypes": ["MaintenanceThresholdBreached"],
    },
    {
        "name": "wrong-region-consumer",
        "kind": "eventstream",
        "region": "westus3",
        "schemaSet": "ess-maintenance-demo",
        "eventTypes": ["WorkOrderClosed"],
    },
]


def make_event(rng: random.Random, n: int, publisher: str) -> dict[str, Any]:
    ts = (START + timedelta(minutes=n)).isoformat().replace("+00:00", "Z")
    eq = f"EQ-{rng.randint(1, 12):03d}"
    if rng.random() < 0.6:
        kind = "MaintenanceThresholdBreached"
        data: dict[str, Any] = {
            "equipmentId": eq,
            "metric": rng.choice(["temp_c", "vibration_mm_s"]),
            "value": round(rng.uniform(70, 95), 2),
            "threshold": 70.0,
        }
    else:
        kind = "WorkOrderClosed"
        data = {
            "workOrderId": f"WO-{n:04d}",
            "equipmentId": eq,
            "durationMin": rng.randint(5, 240),
        }
    return {
        "seq": n,
        "publisher": publisher,
        "eventTypeName": kind,
        "dataVersion": "v1",
        "time": ts,
        "eventData": data,
    }


def generate(out: Path, seed: int = DEFAULT_SEED) -> None:
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    batch = [make_event(rng, n, PUBLISHERS[n % len(PUBLISHERS)]) for n in range(60)]
    for n in (7, 23, 41):  # three deliberately invalid events
        batch[n]["eventData"].pop("equipmentId")
    batch[55]["eventTypeName"] = "UnknownEventType"
    fixture = [make_event(rng, 1000 + n, "fixture") for n in range(40)]
    (out / "event_schema_set.json").write_text(
        json.dumps(SCHEMA_SET, indent=1, sort_keys=True) + "\n", encoding="utf-8"
    )
    (out / "consumers.json").write_text(
        json.dumps(CONSUMERS, indent=1, sort_keys=True) + "\n", encoding="utf-8"
    )
    for name, rows in (("publish_batch.jsonl", batch), ("bus_fixture.jsonl", fixture)):
        with (out / name).open("w", encoding="utf-8", newline="\n") as fh:
            for rec in rows:
                fh.write(json.dumps(rec, sort_keys=True) + "\n")
    for name in (
        "event_schema_set.json",
        "publish_batch.jsonl",
        "bus_fixture.jsonl",
        "consumers.json",
    ):
        print(f"wrote {out / name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)
    generate(args.out, args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
