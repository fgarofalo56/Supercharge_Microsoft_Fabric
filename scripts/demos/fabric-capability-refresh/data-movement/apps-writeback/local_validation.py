#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): apps-writeback demo.

Simulates, on deterministic synthetic inputs, the validation logic a
write-back user data function should contain:
  * typed request validation, allowed status transitions, optimistic
    concurrency (version), idempotency keys, unknown-id rejection;
  * a 15-minute schedule fires 96 times per day, with no overlapping run;
  * an anonymous role sees only published rows and a column subset;
  * lakehouse targets are read-only, warehouse / SQL database are writable.

This is a teaching model. It is not the Fabric user data functions runtime,
Fabric Apps (Rayfin) or the Power BI translytical button.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/local_validation.py [--inputs <dir>]
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
README = (
    ROOT / "docs/tutorials/capability-refresh/data-movement/08-apps-writeback/README.md"
)
ALLOWED = {
    "open": {"in_review"},
    "in_review": {"cleared", "failed"},
    "cleared": set(),
    "failed": {"in_review"},
}
EXPECTED_OUTCOMES = {
    "applied": 13,
    "stale_version": 10,
    "illegal_transition": 28,
    "unknown_id": 9,
    "replayed": 2,
}

COVERAGE = {
    "dm-apps-rayfin-backend": "portal-only",
    "dm-apps-functions-connectors-storage": "simulated: connector access rules",
    "dm-apps-anonymous-access": "simulated: anonymous role projection",
    "dm-translytical-task-flows": "simulated: write-back validation",
    "dm-udf-scheduled": "simulated: schedule firing",
}


def apply(rows: dict[str, dict[str, Any]], reqs: list[dict[str, Any]]) -> Counter[str]:
    """Apply write-back requests; return an outcome counter."""
    outcomes: Counter[str] = Counter()
    seen: set[str] = set()
    for req in reqs:
        if req["idempotency_key"] in seen:
            outcomes["replayed"] += 1
            continue
        seen.add(req["idempotency_key"])
        row = rows.get(req["inspection_id"])
        if row is None:
            outcomes["unknown_id"] += 1
            continue
        expected = (
            req["expected_version"]
            if req["expected_version"] is not None
            else row["version"]
        )
        if expected != row["version"]:
            outcomes["stale_version"] += 1
            continue
        if req["new_status"] not in ALLOWED[row["status"]]:
            outcomes["illegal_transition"] += 1
            continue
        row["status"] = req["new_status"]
        row["version"] += 1
        outcomes["applied"] += 1
    return outcomes


def schedule_firings(interval_min: int, minutes: int, run_minutes: int) -> int:
    """Count firings in a window; skip a firing if the previous run is still going."""
    fired, busy_until = 0, -1
    for t in range(0, minutes, interval_min):
        if t >= busy_until:
            fired += 1
            busy_until = t + run_minutes
    return fired


def run(inputs: Path) -> list[str]:
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(
            f"{'PASS' if ok else 'FAIL'}  {name}{(': ' + detail) if detail and not ok else ''}"
        )
        if not ok:
            failures.append(name)

    with (inputs / "inspections.csv").open(encoding="utf-8", newline="") as s:
        rows = {
            r["inspection_id"]: {**r, "version": int(r["version"])}
            for r in csv.DictReader(s)
        }
    reqs = [
        json.loads(x)
        for x in (inputs / "writeback_requests.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    check(
        "30 inspections, 62 requests (60 + 2 replays)",
        (len(rows), len(reqs)) == (30, 62),
        f"{len(rows)}/{len(reqs)}",
    )

    outcomes = apply(rows, reqs)
    check(
        "outcome counts match golden",
        dict(outcomes) == {k: v for k, v in EXPECTED_OUTCOMES.items() if v},
        str(dict(outcomes)),
    )
    check("every request accounted for exactly once", sum(outcomes.values()) == 62)
    check(
        "no row left in an illegal status",
        all(r["status"] in ALLOWED for r in rows.values()),
    )
    check(
        "version bumped once per applied write",
        sum(r["version"] - 1 for r in rows.values()) == outcomes["applied"],
    )
    digest = hashlib.sha256(
        json.dumps(
            {k: [v["status"], v["version"]] for k, v in sorted(rows.items())}
        ).encode()
    ).hexdigest()[:12]
    print(
        f"INFO  final-state digest {digest} (deterministic for seed {gen.DEFAULT_SEED})"
    )

    check("15-min schedule fires 96 times/day", schedule_firings(15, 24 * 60, 5) == 96)
    check(
        "overlap guard skips firings while a 20-min run is active",
        schedule_firings(15, 24 * 60, 20) == 48,
    )

    roles = json.loads((inputs / "anonymous_roles.json").read_text(encoding="utf-8"))
    with (inputs / "inspections.csv").open(encoding="utf-8", newline="") as s:
        base = list(csv.DictReader(s))
    anon = [
        {c: r[c] for c in roles["anonymous_role"]["columns"]}
        for r in base
        if r["published"] == "1"
    ]
    check("anonymous view hides unpublished rows", 0 < len(anon) < len(base))
    check(
        "anonymous view hides severity/version/published columns",
        all(set(a) == set(roles["anonymous_role"]["columns"]) for a in anon),
    )

    access = json.loads((inputs / "connector_access.json").read_text(encoding="utf-8"))
    check(
        "lakehouse is read-only, warehouse and SQL database are writable",
        access["lakehouse"]["write"] is False
        and access["warehouse"]["write"]
        and access["sql_database"]["write"],
    )

    check("coverage map has all 5 row ids", len(COVERAGE) == 5)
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
