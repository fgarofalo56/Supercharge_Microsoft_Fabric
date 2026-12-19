"""Cloud smoke test for operations group 10 (Recovery windows).

NOT EXECUTED IN FABRIC. This script makes no network call in any mode and has no
mutating operation:

* no flags: prints the plan of read-only checks a person can run by hand, and
  the portal steps, then exits 0;
* ``--execute --scope-file <approved-scope.json>``: ``MUTATIONS`` is empty, so
  this only refuses. ``--execute`` without a scope file also exits 2.

Nothing here restores a database, changes a retention period, restores a
workspace or recovers an item. Those are portal steps for the people named in
the walkthrough, each with its own approval.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/recovery-windows/cloud_smoke.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Read-only T-SQL a person runs in the SQL query editor or against the source
# database. The script never runs it.
READ_ONLY_SQL: list[dict[str, str]] = [
    {
        "name": "List the backups the restore points come from (SQL database in Fabric)",
        "sql": "SELECT * FROM sys.dm_database_backups WHERE in_retention = 1 ORDER BY backup_finish_date DESC;",
        "doc": "https://learn.microsoft.com/fabric/database/sql/backup",
    },
    {
        "name": "Check whether mirroring holds the log (source database)",
        "sql": "SELECT [name], log_reuse_wait_desc FROM sys.databases WHERE is_data_lake_replication_enabled = 1;",
        "doc": "https://learn.microsoft.com/fabric/mirroring/azure-sql-database-automatic-reseed",
    },
]

# Mutating operations: none. This group never creates, edits or removes anything.
MUTATIONS: list[dict[str, Any]] = []

PORTAL_STEPS: list[str] = [
    "SQL database: workspace Settings > Restore Points shows the earliest and latest restore point; Restore database creates a new database",
    "Workspace: OneLake catalog > Govern > Workspaces lists deleted workspaces with status Deleted; Restore needs a tenant admin",
    "Item: workspace Recycle bin > Restore, as a Contributor, Member or Admin",
    "Record the retention settings before reading any window; this demo changes none of them",
]


def planned_lines() -> list[str]:
    """Human-readable plan (no ids, no network)."""
    lines = [
        f"[READ-ONLY T-SQL, run by a person] {q['sql']}  <- {q['name']}  (doc: {q['doc']})"
        for q in READ_ONLY_SQL
    ]
    lines += [f"[REST MUTATING] {m['method']} {m['path']}" for m in MUTATIONS]
    if not MUTATIONS:
        lines.append(
            "[no mutating operation exists for this group; every change is a portal step]"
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
        "ERROR: this group has no mutating operation (MUTATIONS is empty). Restores and recoveries "
        "are portal steps. No call was made. "
        f"Scope file read for the approval record: {scope.get('approval_ref', '(none)')}\n"
    )
    return 2


def main(argv: list[str] | None = None) -> int:
    """CLI entry point; a plan unless --execute."""
    parser = argparse.ArgumentParser(
        description="Cloud smoke test (no network, no mutation)."
    )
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
