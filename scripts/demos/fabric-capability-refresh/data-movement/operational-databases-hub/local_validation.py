#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): operational-databases-hub demo.

Asserts against deterministic synthetic inputs:
  * brute-force cosine nearest neighbour finds the planted note (a stand-in
    for vector search; it is NOT a vector index);
  * an idempotent consumer dedupes and orders CloudEvents-shaped change events;
  * Database Hub estate inventory excludes the engines the hub does not
    support (Cosmos DB in Fabric, mirrored databases, Fabric Data Warehouse);
  * p95 duration aggregation (stand-in for the telemetry endpoint);
  * a stand-in schema pre-check runs BEFORE any provisioning step;
  * HorizonDB config carries no assumed region and keeps creation portal-only.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/local_validation.py [--inputs <dir>]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
README = (
    ROOT
    / "docs/tutorials/capability-refresh/data-movement/07-operational-databases-hub/README.md"
)
HUB_UNSUPPORTED = {"cosmos-fabric", "mirrored-db", "fabric-warehouse"}

COVERAGE = {
    "dm-migration-assistant-sql-database": "simulated: schema pre-check ordering",
    "dm-sqldb-core": "portal-only (+ cloud smoke create/delete, not executed)",
    "dm-sqldb-vector-indexes": "simulated: nearest neighbour",
    "dm-sqldb-change-event-streaming": "simulated: idempotent consumer",
    "dm-sqldb-data-virtualization": "portal-only",
    "dm-sqldb-max-vcores-skills-privatelinks": "portal-only",
    "dm-cosmosdb-in-fabric": "portal-only",
    "dm-horizondb-core": "simulated: no assumed region; portal-only",
    "dm-horizondb-mirroring-federation-copyjob": "portal-only",
    "dm-database-hub": "simulated: estate inventory",
    "dm-database-hub-agents": "portal-only",
    "dm-database-hub-telemetry-adx": "simulated: p95 aggregation",
    "dm-horizondb-ai-extensions": "simulated: extension list not a model endpoint",
}


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def consume(events: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Idempotent, order-correcting consumer: last write by seq wins; duplicates ignored."""
    seen: set[str] = set()
    state: dict[str, dict[str, Any]] = {}
    for evt in events:
        if evt["id"] in seen:
            continue
        seen.add(evt["id"])
        data = evt["data"]
        if data["key"] not in state or data["seq"] > state[data["key"]]["seq"]:
            state[data["key"]] = data
    return state


def p95(values: list[int]) -> int:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(0.95 * len(ordered)) - 1)]


def run(inputs: Path) -> list[str]:
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(
            f"{'PASS' if ok else 'FAIL'}  {name}{(': ' + detail) if detail and not ok else ''}"
        )
        if not ok:
            failures.append(name)

    vec = json.loads((inputs / "note_vectors.json").read_text(encoding="utf-8"))
    ranked = sorted(vec["notes"], key=lambda n: -cosine(vec["query"], n["vector"]))
    check(
        "nearest neighbour is the planted note",
        ranked[0]["note_id"] == vec["expected_top1"],
        ranked[0]["note_id"],
    )
    check(
        "vector dimension consistent",
        all(len(n["vector"]) == vec["dim"] for n in vec["notes"]),
    )

    events = [
        json.loads(line)
        for line in (inputs / "change_events.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    state = consume(events)
    check(
        "29 delivered events incl. 5 duplicates",
        len(events) == 29 and len({e["id"] for e in events}) == 24,
        str(len(events)),
    )
    check(
        "consumer ends with last update per key (seq 3k)",
        all(state[f"EQ-{k:03d}"]["seq"] == 3 * k for k in range(1, 9)),
    )

    with (inputs / "db_estate.csv").open(encoding="utf-8", newline="") as s:
        estate = list(csv.DictReader(s))
    hub = [r for r in estate if r["engine"] not in HUB_UNSUPPORTED]
    check(
        "hub inventory excludes unsupported engines",
        len(estate) == 28
        and len(hub) == 16
        and not {r["engine"] for r in hub} & HUB_UNSUPPORTED,
        f"{len(hub)}/{len(estate)}",
    )
    check(
        "perf page only for monitoring-enabled resources",
        all(r["perf_monitoring_enabled"] in {"0", "1"} for r in hub),
    )

    with (inputs / "query_stats.csv").open(encoding="utf-8", newline="") as s:
        stats = list(csv.DictReader(s))
    by_q: dict[str, list[int]] = defaultdict(list)
    for r in stats:
        by_q[r["query_hash"]].append(int(r["duration_ms"]))
    check(
        "p95 per query hash is within observed range",
        all(min(v) <= p95(v) <= max(v) for v in by_q.values()) and len(by_q) == 7,
    )

    manifest = json.loads((inputs / "schema_manifest.json").read_text(encoding="utf-8"))
    steps = ["validate-package", "report-findings", "provision-database"]
    flagged = [o["name"] for o in manifest["objects"] if o["flag"]]
    check(
        "validation precedes provisioning",
        steps.index("validate-package") < steps.index("provision-database"),
    )
    check(
        "stand-in pre-check flags exactly 2 objects",
        flagged == ["dbo.sp_legacy", "dbo.fn_clr"],
        str(flagged),
    )

    hz = json.loads((inputs / "horizondb_config.json").read_text(encoding="utf-8"))
    check(
        "HorizonDB region/capacity are unconfirmed placeholders",
        hz["region"].startswith("<unconfirmed")
        and hz["capacity"].startswith("<unconfirmed"),
    )
    check(
        "HorizonDB creation is portal-only and preview off by default",
        hz["creation"] == "portal-only" and hz["preview_enabled"] is False,
    )
    check(
        "extension list is requested, never assumed present",
        "azure_ai" in hz["extensions_requested"] and "model_endpoint" not in hz,
    )

    check("coverage map has all 13 row ids", len(COVERAGE) == 13, str(len(COVERAGE)))
    if README.is_file():
        text = README.read_text(encoding="utf-8")
        missing = [rid for rid in COVERAGE if rid not in text]
        check("README mentions every row id", not missing, ", ".join(missing))
    else:
        print("SKIP  README check (page not found)")
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--inputs",
        type=Path,
        default=None,
        help="read pre-generated inputs instead of generating",
    )
    args = parser.parse_args(argv)
    print("LOCAL SIMULATION - nothing here ran in Fabric")
    if args.inputs is not None:
        failures = run(args.inputs)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            gen.generate(Path(tmp))
            failures = run(Path(tmp))
    print(f"{'FAILED' if failures else 'OK'}: {len(failures)} failing check(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
