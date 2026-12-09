#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the eventhouse-operations-security demo.

Scenario: manufacturing predictive maintenance. Press telemetry lands in an
Eventhouse; maintenance notes are embedded for vector search; blobs arrive in a
storage container; access rules are evaluated. No people, no PII; ids are plain
codes, so FABRIC_POC_HASH_SALT is unused. Embeddings are 8-dimensional random
vectors, NOT output of any model.

Writes to ``--out`` (default ``sample_inputs/generated/``, not committed):
``readings.csv``, ``maintenance_notes.json``, ``blob_manifest.json``,
``entity_model.json``, ``security_config.json``, ``monitor_logs.jsonl``.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

DEFAULT_SEED = 5303
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
START = datetime(2026, 12, 3, 0, 0, 0, tzinfo=timezone.utc)
DIM = 8
N_NOTES = 12


def readings(rng: random.Random) -> list[dict[str, Any]]:
    rows = []
    for i in range(240):
        rows.append(
            {
                "equipment_id": f"EQ-{(i % 6) + 1:03d}",
                "ts": (START + timedelta(minutes=i)).isoformat().replace("+00:00", "Z"),
                "temp_c": round(rng.gauss(66, 6), 2),
                "vibration_mm_s": round(abs(rng.gauss(2.5, 0.9)), 3),
            }
        )
    return rows


def notes(rng: random.Random) -> dict[str, Any]:
    topics = [
        "bearing wear",
        "coolant leak",
        "belt slack",
        "sensor drift",
        "lubrication due",
        "motor overheating",
        "gear noise",
        "valve sticking",
        "filter clogged",
        "alignment off",
        "seal failure",
        "fan fault",
    ]
    items = [
        {
            "note_id": f"N-{i:02d}",
            "equipment_id": f"EQ-{(i % 6) + 1:03d}",
            "text": f"Technician note: {topics[i]}",
            "embedding": [round(rng.uniform(-1, 1), 4) for _ in range(DIM)],
        }
        for i in range(N_NOTES)
    ]
    target = 3
    query = [round(v + rng.uniform(-0.02, 0.02), 4) for v in items[target]["embedding"]]
    return {
        "dimension": DIM,
        "items": items,
        "query_embedding": query,
        "expected_top1": items[target]["note_id"],
    }


def blobs() -> dict[str, Any]:
    first = [
        {"name": f"telemetry/2026-12-03/part-{i:03d}.csv", "size": 1000 + i}
        for i in range(5)
    ]
    second = [
        {"name": f"telemetry/2026-12-03/part-{i:03d}.csv", "size": 1000 + i}
        for i in range(5, 8)
    ]
    return {"container": "<container>", "batch1": first, "batch2": second}


ENTITY_MODEL = {
    "tables": {
        "Readings": ["equipment_id", "ts", "temp_c", "vibration_mm_s"],
        "Equipment": ["equipment_id", "line"],
        "Alerts": ["equipment_id", "ts", "severity"],
        "Notes": ["note_id", "equipment_id", "text"],
    },
    "relationships": [
        ["Readings", "equipment_id", "Equipment", "equipment_id"],
        ["Alerts", "equipment_id", "Equipment", "equipment_id"],
        ["Notes", "equipment_id", "Equipment", "equipment_id"],
    ],
}

SECURITY = {
    "outbound_allowlist": [
        "onelake.dfs.fabric.microsoft.com",
        "<approved-openai-endpoint>",
    ],
    "egress_attempts": [
        {"id": "E1", "host": "onelake.dfs.fabric.microsoft.com", "expect": "allow"},
        {"id": "E2", "host": "example-unapproved.invalid", "expect": "block"},
        {"id": "E3", "host": "<approved-openai-endpoint>", "expect": "allow"},
    ],
    "cmk": {"enabled": True, "key_uri": "<key-vault-key-uri>"},
    "workspace_private_link": {"enabled": True, "public_access": "disabled"},
    "sql_endpoint_ops": [
        {"id": "S1", "item": "lakehouse", "op": "select", "expect": "allow"},
        {"id": "S2", "item": "lakehouse", "op": "insert", "expect": "deny"},
        {"id": "S3", "item": "warehouse", "op": "select", "expect": "allow"},
        {"id": "S4", "item": "warehouse", "op": "update", "expect": "deny"},
    ],
    "shortcut_table": {
        "kind": "external-delta",
        "acceleration_enabled": True,
        "update_policy_source": True,
    },
}


def monitor_logs(rng: random.Random) -> list[dict[str, Any]]:
    cats = ["Administrative", "Alert", "Policy"]
    return [
        {
            "TimeGenerated": (START + timedelta(minutes=i))
            .isoformat()
            .replace("+00:00", "Z"),
            "Category": rng.choice(cats),
            "Level": rng.choice(["Info", "Warning"]),
            "Message": f"synthetic monitor record {i}",
            "ExtraField": "dropped-by-mapping",
        }
        for i in range(30)
    ]


def generate(out: Path, seed: int = DEFAULT_SEED) -> None:
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "readings.csv").open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["equipment_id", "ts", "temp_c", "vibration_mm_s"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(readings(rng))
    payloads = {
        "maintenance_notes.json": notes(rng),
        "blob_manifest.json": blobs(),
        "entity_model.json": ENTITY_MODEL,
        "security_config.json": SECURITY,
    }
    for name, obj in payloads.items():
        (out / name).write_text(
            json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8"
        )
    with (out / "monitor_logs.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for rec in monitor_logs(rng):
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
    for name in ("readings.csv", *payloads, "monitor_logs.jsonl"):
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
