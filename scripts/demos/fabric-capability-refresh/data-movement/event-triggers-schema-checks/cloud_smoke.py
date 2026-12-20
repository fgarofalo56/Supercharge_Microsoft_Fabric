"""Cloud smoke test for data-movement group 09 (Event triggers and schema checks).

NOT EXECUTED IN FABRIC (as of 2026-12-19). This script has NO operation that contacts
Fabric and NO mutating operation:

* no flags: prints the plan and exits 0;
* ``--execute --scope-file <approved-scope.json>``: this group has no mutating operation
  (``MUTATIONS`` is empty), so ``--execute`` only refuses and exits 2;
* ``--execute`` without ``--scope-file`` exits 2 as well.

Creating a pipeline trigger, an Activator rule or a schema-aware eventstream (preview) is a
portal step with its own approval; the steps are in the walkthrough, Part B. This script
imports no Azure library and opens no socket.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/cloud_smoke.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Mutating operations: none. This group never creates, edits or deletes anything.
MUTATIONS: list[dict[str, Any]] = []

PORTAL_STEPS: list[str] = [
    "Pipeline trigger: in the pipeline editor choose Trigger, pick OneLake or Azure Blob events, set a Subject filter, and create the trigger (it is saved as a Reflex item)",
    "Activator rule: on a pipeline, Spark job or notebook choose Create and manage rules, select the failed template and check that the item is in the same region as the rule",
    "Schema-aware eventstream (preview): create a NEW eventstream with the schema-aware option, associate a supported source with an event schema set, and read the Runtime logs for validation errors",
    "Delete whatever you created in the portal when the check is done; nothing here deletes it for you",
]


def planned_lines() -> list[str]:
    """Human-readable plan (no ids, no network)."""
    lines = [f"[REST MUTATING] {m['method']} {m['path']}" for m in MUTATIONS]
    if not MUTATIONS:
        lines.append(
            "[no operation contacts Fabric and no mutating operation exists for this group]"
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
        "ERROR: this group has no mutating operation (MUTATIONS is empty). Creating triggers, rules "
        "or eventstreams is a portal step. No call was made. "
        f"Scope file read for the approval record: {scope.get('approval_ref', '(none)')}\n"
    )
    return 2


def main(argv: list[str] | None = None) -> int:
    """CLI entry point; prints the plan unless --execute is given."""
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
