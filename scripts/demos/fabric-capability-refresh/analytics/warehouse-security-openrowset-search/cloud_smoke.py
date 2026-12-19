"""Cloud smoke test for analytics group 09 (Warehouse security, OPENROWSET and search).

NOT EXECUTED IN FABRIC (as of 2026-12-19). This group has NO mutating operation
and NO network call in any mode:

* no flags: prints the plan and exits 0;
* ``--execute --scope-file <approved-scope.json>``: ``MUTATIONS`` is empty, so it
  only refuses (exit 2). ``--execute`` without ``--scope-file`` also exits 2.

Everything the group shows in Fabric is a portal or T-SQL step run by a person in
an approved sandbox warehouse; the walkthrough lists them. Nothing is created,
changed or deleted by this script.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/cloud_smoke.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Mutating operations: none.
MUTATIONS: list[dict[str, Any]] = []

PORTAL_STEPS: list[str] = [
    "Row-level, column-level and masking T-SQL: run the printed script in a sandbox warehouse as a workspace Admin, then query as two analysts (portal, T-SQL editor)",
    "OPENROWSET on OneLake paths (PUBLIC PREVIEW): upload the three sample CSV files to a sandbox lakehouse Files folder and run the printed queries in the warehouse",
    "Cosmos DB in Fabric search: load the ten sample documents into a sandbox container and run the printed RRF queries",
    "Record what differs from the local simulation; the simulation is not evidence of Fabric behaviour",
]


def planned_lines() -> list[str]:
    """Human-readable plan (no ids, no network)."""
    lines = [
        f"[REST MUTATING] {m['method']} {m['path']}  <- {m['name']}" for m in MUTATIONS
    ]
    if not MUTATIONS:
        lines.append(
            "[no mutating operation exists for this group; every step is manual]"
        )
    lines += [f"[PORTAL] {s}" for s in PORTAL_STEPS]
    return lines


def load_scope(path: Path) -> dict[str, Any]:
    """Load the approval scope; exit 2 on any problem."""
    try:
        scope = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"ERROR: scope file unreadable: {exc}\n")
        raise SystemExit(2) from exc
    if not isinstance(scope, dict):
        sys.stderr.write("ERROR: scope file must contain a JSON object\n")
        raise SystemExit(2)
    return scope


def execute(scope: dict[str, Any]) -> int:
    """This group has no mutating operation, so there is nothing to execute."""
    sys.stderr.write(
        "ERROR: this group has no mutating operation (MUTATIONS is empty). No call was made. "
        f"Scope file read for the approval record: {scope.get('approval_ref', '(none)')}\n"
    )
    return 2


def main(argv: list[str] | None = None) -> int:
    """CLI entry point; prints the plan unless --execute."""
    parser = argparse.ArgumentParser(description="Cloud smoke test (plan only).")
    parser.add_argument(
        "--execute", action="store_true", help="refuses: no mutating operation exists"
    )
    parser.add_argument("--scope-file", type=Path, default=None)
    args = parser.parse_args(argv)
    if args.execute:
        if args.scope_file is None:
            sys.stderr.write("ERROR: --execute requires --scope-file.\n")
            return 2
        return execute(load_scope(args.scope_file))
    print(
        "DRY RUN - not executed in Fabric. No network calls are made. Planned operations:"
    )
    for line in planned_lines():
        print("  " + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
