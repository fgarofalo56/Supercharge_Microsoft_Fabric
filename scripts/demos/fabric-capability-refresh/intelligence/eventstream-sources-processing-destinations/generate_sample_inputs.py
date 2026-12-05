#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the eventstream-sources-processing-destinations demo.

Scenario: manufacturing predictive maintenance. 12 synthetic presses (EQ-001..EQ-012)
emit temperature and vibration telemetry through several source styles. No people,
no PII. Equipment ids are not hashed, so FABRIC_POC_HASH_SALT is unused.

Writes to ``--out`` (default ``sample_inputs/generated/``, not committed):
``telemetry.jsonl``, ``reference_equipment.csv``, ``cdc_changes.jsonl``,
``connectors.json``, ``telemetry_schema.json``.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DEFAULT_SEED = 5101
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
START = datetime(2026, 12, 1, 8, 0, 0, tzinfo=timezone.utc)
SOURCES = ["event-hubs", "kafka", "mqtt", "custom-endpoint"]
N_EQUIPMENT = 12
MINUTES = 20

TELEMETRY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["event_id", "equipment_id", "ts", "temp_c", "source"],
    "properties": {
        "event_id": {"type": "string"},
        "equipment_id": {"type": "string"},
        "ts": {"type": "string"},
        "temp_c": {"type": "number", "minimum": -40, "maximum": 400},
        "vibration_mm_s": {"type": "number", "minimum": 0, "maximum": 100},
        "source": {"type": "string", "enum": SOURCES},
        "payload_bytes": {"type": "integer", "minimum": 0},
    },
}

# availability values below are cross-checked against the coverage matrix by
# local_validation.py when the matrix file is present.
CONNECTORS = [
    ["intel-eventstream-sources-azure-messaging", "ga", False],
    ["intel-eventstream-sources-kafka-cloud-streams", "ga", False],
    ["intel-eventstream-source-mqtt", "ga", False],
    ["intel-eventstream-source-custom-endpoint", "ga", False],
    ["intel-eventstream-source-database-cdc", "ga", False],
    ["intel-eventstream-source-oracle-cdc", "public-preview", True],
    ["intel-eventstream-source-fabric-capacity-events", "ga", False],
    ["intel-eventstream-source-workspace-identity-eventhubs", "public-preview", True],
    ["intel-eventstream-source-http-pagination", "public-preview", True],
    ["intel-eventstream-custom-connector", "public-preview", True],
    ["intel-eventstream-source-azure-data-explorer", "public-preview", True],
    ["intel-eventstream-source-cribl", "ga", False],
    ["intel-eventstream-source-solace", "ga", False],
    ["intel-eventstream-source-sap-datasphere", "ga", False],
    ["intel-eventstream-source-azure-iot-operations", "ga", False],
    ["intel-eventstream-source-sample-and-weather", "ga", False],
    ["intel-eventstream-source-capacity-operation-events", "public-preview", True],
]


def telemetry(rng: random.Random) -> list[dict[str, Any]]:
    """12 equipment x 30 minutes x 2 readings/min; two schema versions; a few oversize events."""
    rows: list[dict[str, Any]] = []
    n = 0
    for minute in range(MINUTES):
        for eq in range(1, N_EQUIPMENT + 1):
            for half in range(2):
                ts = START + timedelta(minutes=minute, seconds=30 * half)
                base = 60 + (eq % 4) * 5
                temp = round(
                    base + rng.gauss(0, 3) + (12 if eq == 7 and minute >= 14 else 0), 2
                )
                rec: dict[str, Any] = {
                    "event_id": f"EV-{n:05d}",
                    "equipment_id": f"EQ-{eq:03d}" if eq != 12 else "EQ-099",
                    "ts": ts.isoformat().replace("+00:00", "Z"),
                    "temp_c": temp,
                    "source": SOURCES[(eq + half) % len(SOURCES)],
                    "payload_bytes": rng.randint(200, 900),
                }
                if eq % 2 == 0:  # schema v2 adds vibration
                    rec["vibration_mm_s"] = round(abs(rng.gauss(2.5, 0.8)), 3)
                if n % 997 == 5:
                    rec["payload_bytes"] = (
                        1_500_000  # declared size only; no real payload
                    )
                rows.append(rec)
                n += 1
    return rows


def reference(rng: random.Random) -> list[dict[str, Any]]:
    return [
        {
            "equipment_id": f"EQ-{i:03d}",
            "line": f"LINE-{(i - 1) // 4 + 1}",
            "criticality": rng.choice(["low", "medium", "high"]),
        }
        for i in range(
            1, N_EQUIPMENT
        )  # EQ-012 deliberately absent; telemetry uses EQ-099
    ]


def cdc(rng: random.Random) -> list[dict[str, Any]]:
    """Work-order table CDC: inserts, updates, deletes (for DeltaFlow-style flattening)."""
    ops: list[dict[str, Any]] = []
    for i in range(1, 9):
        ops.append(
            {
                "seq": len(ops),
                "op": "c",
                "wo_id": f"WO-{i:03d}",
                "equipment_id": f"EQ-{rng.randint(1, 11):03d}",
                "status": "open",
            }
        )
    for i in (2, 4, 6):
        ops.append(
            {
                "seq": len(ops),
                "op": "u",
                "wo_id": f"WO-{i:03d}",
                "status": "in_progress",
            }
        )
    ops.append({"seq": len(ops), "op": "u", "wo_id": "WO-002", "status": "closed"})
    ops.append({"seq": len(ops), "op": "d", "wo_id": "WO-008"})
    return ops


def generate(out: Path, seed: int = DEFAULT_SEED) -> None:
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    tele = telemetry(rng)
    with (out / "telemetry.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for rec in tele:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
    with (out / "reference_equipment.csv").open(
        "w", encoding="utf-8", newline=""
    ) as fh:
        writer = csv.DictWriter(
            fh, fieldnames=["equipment_id", "line", "criticality"], lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(reference(rng))
    with (out / "cdc_changes.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for rec in cdc(rng):
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
    conn = [
        {"row_id": r, "availability": a, "needs_external_system": e}
        for r, a, e in CONNECTORS
    ]
    (out / "connectors.json").write_text(
        json.dumps(conn, indent=1) + "\n", encoding="utf-8"
    )
    (out / "telemetry_schema.json").write_text(
        json.dumps(TELEMETRY_SCHEMA, indent=1, sort_keys=True) + "\n", encoding="utf-8"
    )
    for name in (
        "telemetry.jsonl",
        "reference_equipment.csv",
        "cdc_changes.jsonl",
        "connectors.json",
        "telemetry_schema.json",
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
