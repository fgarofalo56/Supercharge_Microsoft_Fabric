"""Cloud smoke test for the Mirroring: database sources, extended capabilities and change feed demo (group 02).

NOT EXECUTED IN FABRIC (as of 2026-12-04). Dry-run by default: it only prints the
planned operations and makes no network call. ``--execute`` additionally needs
``--scope-file`` naming the approved workspace, capacity and budget, plus the
resource ids the operator created by hand in the portal. Only read-only status
calls run by default; anything that changes state needs an explicit scope flag,
and deletion needs ``--confirm-delete`` and an exact id listed in the scope
file's ``created_item_ids`` (never a wildcard or a name match).

REST endpoints used (each verified in official Microsoft Learn docs on 2026-12-04,
cited per operation in ``OPERATIONS``). Where no documented API exists, the
portal steps in ``PORTAL_STEPS`` are printed instead; the README holds the details.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/cloud_smoke.py
    python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/cloud_smoke.py --execute --scope-file <approved-scope.json>

Scope file shape::

    {"approved_by": "<name>", "approval_ref": "<ticket-or-email>",
     "workspace_id": "<guid>", "capacity_id": "<guid>", "budget_usd": 25,
     "resources": {"mirrored_database_ids": ["<guid>"]},
     "created_item_ids": ["<guid>"], "allow_actions": []}
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

API_ROOT = "https://api.fabric.microsoft.com"
TOKEN_SCOPE = "https://api.fabric.microsoft.com/.default"  # Fabric API quickstart: https://learn.microsoft.com/rest/api/fabric/articles/get-started/fabric-api-quickstart
GUID = re.compile(r"^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
MAX_POLLS = 20
POLL_SECONDS = 15
MAX_RETRIES = 3
HTTP_TIMEOUT = 30
RESOURCE_KEY = "mirrored_database_ids"

# kind: read (default, status only) | action (changes state; needs scope allow_actions) | cleanup (delete/stop)
OPERATIONS: list[dict[str, Any]] = [{'name': 'Get mirroring status (poll until Running)',
  'method': 'POST',
  'path': '/v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>/getMirroringStatus',
  'kind': 'read',
  'until_field': 'status',
  'until': ['Running'],
  'doc': 'https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#get-mirroring-status'},
 {'name': 'Get tables mirroring status',
  'method': 'POST',
  'path': '/v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>/getTablesMirroringStatus',
  'kind': 'read',
  'doc': 'https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#get-tables-mirroring-status'},
 {'name': 'Start mirroring',
  'method': 'POST',
  'path': '/v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>/startMirroring',
  'kind': 'action',
  'flag': 'start_mirroring',
  'doc': 'https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#start-mirroring'},
 {'name': 'Stop mirroring',
  'method': 'POST',
  'path': '/v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>/stopMirroring',
  'kind': 'cleanup',
  'doc': 'https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#stop-mirroring'},
 {'name': 'Delete mirrored database',
  'method': 'DELETE',
  'path': '/v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>',
  'kind': 'cleanup',
  'doc': 'https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#delete-mirrored-database'}]

PORTAL_STEPS: list[str] = ['Create the mirrored item and connection in the portal (creating a mirror via REST needs source-specific '
 'definitions and managed-identity setup that this demo does not automate)',
 'Extended capabilities (change data feed, views), Snowflake security roles, Iceberg storage integration and '
 'the Eventstream change-feed source are configured in the portal only',
 'Inspect **Monitor replication** and the mirrored database logs for status, lag and errors']


def planned_lines() -> list[str]:
    """Human-readable plan (placeholders only; no ids, no network)."""
    lines = []
    for op in OPERATIONS:
        gate = {
            "read": "read-only",
            "action": f"needs allow_actions: {op.get('flag', '')}",
            "cleanup": "needs --confirm-delete",
        }[op["kind"]]
        lines.append(f"[REST {gate}] {op['method']} {op['path']}  <- {op['name']}  (doc: {op['doc']})")
    lines += [f"[PORTAL] {s}" for s in PORTAL_STEPS]
    return lines


def load_scope(path: Path) -> dict[str, Any]:
    """Load and validate the approval scope; exit 2 on any problem."""
    problems: list[str] = []
    try:
        scope = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"ERROR: scope file unreadable: {exc}\n")
        raise SystemExit(2) from exc
    for key in ("approved_by", "approval_ref", "workspace_id", "capacity_id", "budget_usd", "resources"):
        if key not in scope:
            problems.append(f"missing key {key}")
    if not problems:
        if not str(scope["approved_by"]).strip() or not str(scope["approval_ref"]).strip():
            problems.append("approved_by / approval_ref must be non-empty")
        if not isinstance(scope["budget_usd"], (int, float)) or scope["budget_usd"] <= 0:
            problems.append("budget_usd must be positive")
        for key in ("workspace_id", "capacity_id"):
            if not GUID.match(str(scope[key])):
                problems.append(f"{key} must be a GUID")
        ids = list(scope["resources"].get(RESOURCE_KEY, [])) + list(scope.get("created_item_ids", []))
        problems += [f"not a GUID: {i}" for i in ids if not GUID.match(str(i))]
        if not scope["resources"].get(RESOURCE_KEY):
            problems.append(f"resources.{RESOURCE_KEY} must list at least one id you created")
    if problems:
        sys.stderr.write("ERROR: invalid scope file:\n" + "".join(f"  - {p}\n" for p in problems))
        raise SystemExit(2)
    return scope


def get_token() -> str:
    """Acquire a Fabric API token (imports azure-identity lazily; no import-time work)."""
    from azure.identity import DefaultAzureCredential

    return DefaultAzureCredential().get_token(TOKEN_SCOPE).token


def call(method: str, path: str, token: str) -> tuple[int, dict[str, Any]]:
    """One bounded HTTP call to the fixed Fabric API host; retries 429/5xx only."""
    if not path.startswith("/v1/"):
        raise ValueError("only /v1/ Fabric API paths are allowed")
    url = API_ROOT + path
    for attempt in range(1, MAX_RETRIES + 1):
        req = urllib.request.Request(url, method=method, headers={"Authorization": f"Bearer {token}"})  # noqa: S310
        if method == "POST":
            req.add_header("Content-Length", "0")
        try:
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:  # noqa: S310
                raw = resp.read().decode("utf-8") or "{}"
                return resp.status, json.loads(raw)
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                wait = min(int(exc.headers.get("Retry-After", "5") or 5), 60)
                time.sleep(wait)
                continue
            return exc.code, {"error": f"HTTP {exc.code}"}
    return 0, {"error": "retries exhausted"}


def run_op(op: dict[str, Any], workspace: str, item: str, token: str) -> bool:
    """Run one operation for one id, with bounded polling when the op declares it."""
    path = op["path"].replace("<workspace-id>", workspace).replace("<item-id>", item)
    for poll in range(1, MAX_POLLS + 1):
        status, body = call(op["method"], path, token)
        print(f"  {op['method']} {op['name']} item={item[:8]}... -> HTTP {status} {json.dumps(body)[:160]}")
        if status >= 400 or "until" not in op:
            return status < 400
        if body.get(op["until_field"]) in op["until"]:
            return True
        if poll < MAX_POLLS:
            time.sleep(POLL_SECONDS)
    print(f"  gave up after {MAX_POLLS} polls (bounded)")
    return False


def execute(scope: dict[str, Any], confirm_delete: bool) -> int:
    """Run approved operations against exactly the ids in the scope file."""
    token = get_token()
    ws = str(scope["workspace_id"])
    allowed = set(scope.get("allow_actions", []))
    created = {str(i).lower() for i in scope.get("created_item_ids", [])}
    ok = True
    for op in OPERATIONS:
        ids = [str(i) for i in scope["resources"].get(RESOURCE_KEY, [])]
        if op["kind"] == "action" and op["flag"] not in allowed:
            print(f"skip (not allowed in scope): {op['name']}")
            continue
        if op["kind"] == "cleanup":
            if not confirm_delete:
                print(f"skip (no --confirm-delete): {op['name']}")
                continue
            ids = [i for i in ids if i.lower() in created]
        for item in ids:
            ok &= run_op(op, ws, item, token)
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    """CLI entry point; dry-run unless --execute."""
    parser = argparse.ArgumentParser(description="Cloud smoke test (dry-run by default).")
    parser.add_argument("--execute", action="store_true", help="really call the Fabric API")
    parser.add_argument("--scope-file", type=Path, default=None, help="approved scope JSON")
    parser.add_argument("--confirm-delete", action="store_true", help="allow cleanup of created ids")
    args = parser.parse_args(argv)
    if not args.execute:
        print("DRY RUN - not executed in Fabric. No network calls are made. Planned operations:")
        for line in planned_lines():
            print("  " + line)
        return 0
    if args.scope_file is None:
        sys.stderr.write("ERROR: --execute requires --scope-file naming the approved workspace, capacity and budget.\n")
        return 2
    scope = load_scope(args.scope_file)
    print(f"EXECUTING against approved workspace {scope['workspace_id']} (approval {scope['approval_ref']}, budget ${scope['budget_usd']})")
    return execute(scope, args.confirm_delete)


if __name__ == "__main__":
    raise SystemExit(main())
