#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the apps-writeback demo.

Scenario: transportation safety. Inspectors update the status of vehicle
inspection records through a write-back function (translytical task flow) and
a Fabric app; a public viewer may only see a published subset. No real people:
inspector codes are synthetic. No hashing, so FABRIC_POC_HASH_SALT is unused.

Writes to ``--out`` (default ``sample_inputs/generated/``, not committed):
``inspections.csv``, ``writeback_requests.jsonl``, ``anonymous_roles.json``,
``connector_access.json``.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path
from typing import Any

DEFAULT_SEED = 4123
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
STATUSES = ["open", "in_review", "cleared", "failed"]
CLASSES = ["bus", "truck", "rail-car", "ferry"]


def inspections(rng: random.Random) -> list[dict[str, Any]]:
    return [
        {
            "inspection_id": f"INS-{i:03d}",
            "vehicle_class": rng.choice(CLASSES),
            "site": f"SITE-{rng.randint(1, 5)}",
            "status": "open",
            "severity": rng.randint(1, 5),
            "version": 1,
            "published": int(rng.random() < 0.4),
        }
        for i in range(30)
    ]


def requests(rng: random.Random) -> list[dict[str, Any]]:
    """60 write-back requests: valid, stale-version, illegal-transition, unknown id, duplicate key."""
    reqs: list[dict[str, Any]] = []
    for n in range(60):
        iid = f"INS-{rng.randint(0, 29):03d}"
        kind = rng.choice(["valid", "valid", "valid", "stale", "illegal", "unknown"])
        reqs.append(
            {
                "idempotency_key": f"req-{n:03d}",
                "inspection_id": "INS-999" if kind == "unknown" else iid,
                "new_status": rng.choice(["in_review", "cleared", "failed"])
                if kind != "illegal"
                else "open",
                "expected_version": 99
                if kind == "stale"
                else None,  # None = use current version
            }
        )
    reqs += [dict(reqs[0]), dict(reqs[5])]  # replayed idempotency keys
    return reqs


def anonymous_roles() -> dict[str, Any]:
    return {
        "anonymous_role": {
            "rows": "published = 1",
            "columns": ["inspection_id", "vehicle_class", "site", "status"],
        },
        "authenticated_role": {
            "rows": "all",
            "columns": [
                "inspection_id",
                "vehicle_class",
                "site",
                "status",
                "severity",
                "version",
                "published",
            ],
        },
    }


def connector_access() -> dict[str, Any]:
    """Documented access modes used by the local access-rule check."""
    return {
        "lakehouse": {"read": True, "write": False, "via": "SQL analytics endpoint"},
        "warehouse": {"read": True, "write": True, "via": "T-SQL"},
        "sql_database": {"read": True, "write": True, "via": "T-SQL"},
    }


def generate(out: Path, seed: int = DEFAULT_SEED) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    rows = inspections(rng)
    paths = {
        n: out / n
        for n in (
            "inspections.csv",
            "writeback_requests.jsonl",
            "anonymous_roles.json",
            "connector_access.json",
        )
    }
    with paths["inspections.csv"].open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    paths["writeback_requests.jsonl"].write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in requests(rng)),
        encoding="utf-8",
    )
    paths["anonymous_roles.json"].write_text(
        json.dumps(anonymous_roles(), indent=1) + "\n", encoding="utf-8"
    )
    paths["connector_access.json"].write_text(
        json.dumps(connector_access(), indent=1) + "\n", encoding="utf-8"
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
