"""Cloud smoke test for analytics group 10 (table health, file-based views, hot cache).

NOT EXECUTED IN FABRIC (as of 2026-12-19). This script never contacts anything:

* no flags: prints the plan and exits 0;
* ``--execute --scope-file <approved-scope.json>``: this group has NO mutating
  operation (``MUTATIONS`` is empty), so ``--execute`` only refuses.

Every step in the plan is a manual step in the Fabric portal or a SQL editor.
Running OPTIMIZE, creating a view and changing a query acceleration policy are
separate actions that need their own approval.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/cloud_smoke.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Read-only manual checks (run by a person in the portal or the SQL analytics endpoint).
READ_ONLY_STEPS: list[dict[str, str]] = [
    {
        "name": "Read table health for one Lakehouse table",
        "where": "SQL analytics endpoint query editor",
        "statement": "EXEC sys.sp_get_table_health_metrics @table_name = 'dbo.<table>';",
        "doc": "https://learn.microsoft.com/sql/relational-databases/system-stored-procedures/sp-get-table-health-metrics-transact-sql?view=fabric",
    },
    {
        "name": "Read the current query acceleration policy",
        "where": "KQL queryset on the Eventhouse",
        "statement": ".show external table <name> policy query_acceleration",
        "doc": "https://learn.microsoft.com/kusto/management/smart-hot-cache?view=microsoft-fabric",
    },
]

# Mutating operations: none. This group never creates, edits or removes anything.
MUTATIONS: list[dict[str, Any]] = []

PORTAL_STEPS: list[str] = [
    "OPTIMIZE runs from a Spark notebook, the Lakehouse or a pipeline, never from the SQL analytics endpoint; this demo runs none",
    "File-based materialized lake view (public preview): create it only in a sandbox lakehouse with approval",
    "Smart hot cache (public preview): changing the policy is a separate approved step; this demo changes none",
]


def planned_lines() -> list[str]:
    """Human-readable plan (placeholders only; no ids, no network)."""
    lines = [
        f"[MANUAL, read-only] {s['name']} in the {s['where']}: {s['statement']}  (doc: {s['doc']})"
        for s in READ_ONLY_STEPS
    ]
    lines += [
        f"[MUTATING] {op.get('name', '?')}  (doc: {op.get('doc', '?')})"
        for op in MUTATIONS
    ]
    if not MUTATIONS:
        lines.append(
            "[no mutating operation exists for this group; every change is a portal step]"
        )
    lines += [f"[PORTAL] {s}" for s in PORTAL_STEPS]
    return lines


def load_scope(path: Path) -> dict[str, Any]:
    """Load the approval scope; exit 2 on any problem."""
    if ".." in path.parts or path.suffix.lower() != ".json" or not path.is_file():
        sys.stderr.write("ERROR: scope file must be an existing .json file\n")
        raise SystemExit(2)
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
        "ERROR: this group has no mutating operation (MUTATIONS is empty). "
        "No call was made. "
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
    print("DRY RUN - not executed in Fabric. No network calls are made. Planned steps:")
    for line in planned_lines():
        print("  " + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
