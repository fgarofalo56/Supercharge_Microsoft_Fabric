#!/usr/bin/env python3
"""Cloud smoke for the migration-assessment demo (Migration assessment: mapping data flows, ADF/Synapse, Teradata).

NOT EXECUTED IN FABRIC as of 2026-12-04. Dry-run is the default and prints the
planned operations without touching the network. ``--execute`` additionally
needs ``--scope-file`` naming the approved workspace, capacity and budget.

Only documented Fabric REST operations are used (cited next to each one).
Anything without a documented API is printed as a portal step, never automated.
Deletion is by exact item id recorded by this run, after a display-name prefix
check; there is no wildcard or list-based delete.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/cloud_smoke.py
    python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/cloud_smoke.py \
        --execute --scope-file <approved-scope.json> --run-id <run-id>
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GROUP = "migration-assessment"
FABRIC_API = "https://api.fabric.microsoft.com/v1"
# Token scope per the Fabric API quickstart:
# https://learn.microsoft.com/rest/api/fabric/articles/get-started/fabric-api-quickstart
TOKEN_SCOPE = "https://api.fabric.microsoft.com/.default"
# Item type created by this smoke test, or None when the smoke test is read-only.
CREATE_ITEM_TYPE: str | None = None
# Create endpoint (relative to the workspace) and its doc.
CREATE_PATH = "/items"
CREATE_DOC = "n/a (read-only smoke test)"
MAX_HTTP_ATTEMPTS = 4
MAX_RETRY_AFTER_SECONDS = 60
POLL_INTERVAL_SECONDS = 5

PORTAL_STEPS: list[str] = [
    "ADF: open the factory item in a Fabric workspace, choose View in Fabric, run the READ-ONLY assessment first (https://learn.microsoft.com/fabric/data-factory/how-to-upgrade-your-azure-data-factory-pipelines-to-fabric-data-factory)",
    "Dataflow Gen1: use the Upgrade Wizard on a COPY of a synthetic dataflow (https://learn.microsoft.com/fabric/data-factory/migrate-to-dataflow-gen2-using-upgrade-wizard)",
    "Mapping data flows: review transform eligibility in the assessment output (https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms-upgrade)",
    "Synapse skills: follow https://learn.microsoft.com/fabric/skills-for-fabric-overview, assessment step only",
    "Teradata: Migration Assistant in the Warehouse (https://learn.microsoft.com/fabric/data-warehouse/migration-assistant), synthetic DDL only",
]

RUN_ID_RE = re.compile(r"^[a-z0-9]{4,12}$")
GUID_RE = re.compile(r"^[0-9a-fA-F-]{36}$")


@dataclass(frozen=True)
class Operation:
    """One planned REST call."""

    step: int
    method: str
    path: str
    body: dict[str, Any] | None
    purpose: str
    doc: str


def display_name(run_id: str) -> str:
    """Unique, prefix-checkable name for the one item this run may create."""
    return f"smk-{GROUP.split('-')[0]}-{run_id}"


def build_plan(workspace_id: str, run_id: str) -> list[Operation]:
    """Return the ordered operations; pure function, no I/O."""
    ws = f"/workspaces/{workspace_id}"
    list_doc = "https://learn.microsoft.com/rest/api/fabric/core/items/list-items"
    plan = [
        Operation(
            1,
            "GET",
            f"{ws}/items",
            None,
            "List items (reachability, baseline)",
            list_doc,
        )
    ]
    if CREATE_ITEM_TYPE is None:
        return plan
    name = display_name(run_id)
    body: dict[str, Any] = {"displayName": name, "description": f"smoke {run_id}"}
    if CREATE_PATH == "/items":
        body["type"] = CREATE_ITEM_TYPE
    plan += [
        Operation(
            2,
            "POST",
            f"{ws}{CREATE_PATH}",
            body,
            f"Create one {CREATE_ITEM_TYPE} named {name}",
            CREATE_DOC,
        ),
        Operation(
            3,
            "GET",
            f"{ws}/items",
            None,
            "Resolve the created item id by exact display name (bounded poll)",
            list_doc,
        ),
        Operation(
            4,
            "GET",
            f"{ws}/items/<created-item-id>",
            None,
            "Verify the created item",
            "https://learn.microsoft.com/rest/api/fabric/core/items/get-item",
        ),
        Operation(
            5,
            "DELETE",
            f"{ws}/items/<created-item-id>",
            None,
            "Delete ONLY that id after the name-prefix check",
            "https://learn.microsoft.com/rest/api/fabric/core/items/delete-item",
        ),
        Operation(
            6,
            "GET",
            f"{ws}/items",
            None,
            "Confirm the id is gone (bounded poll)",
            list_doc,
        ),
    ]
    return plan


def print_plan(plan: list[Operation], mode: str) -> None:
    print(f"[{mode}] group={GROUP} (NOT executed in Fabric as of 2026-12-04)")
    for op in plan:
        print(f"  step {op.step}: {op.method} {FABRIC_API}{op.path}")
        print(f"          {op.purpose}  (doc: {op.doc})")
    print("Portal-only steps (no documented API is used for these):")
    for line in PORTAL_STEPS:
        print(f"  - {line}")


def load_scope(path: Path) -> dict[str, Any]:
    """Load and validate the approved-scope file; raises ValueError on problems."""
    scope = json.loads(path.read_text(encoding="utf-8"))
    for key in (
        "workspace_id",
        "capacity_id",
        "budget_usd_max",
        "approved_by",
        "expires_utc",
    ):
        if key not in scope:
            raise ValueError(f"scope file missing '{key}'")
    if not GUID_RE.match(str(scope["workspace_id"])):
        raise ValueError("scope workspace_id is not a GUID")
    expires = datetime.fromisoformat(str(scope["expires_utc"]).replace("Z", "+00:00"))
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires <= datetime.now(timezone.utc):
        raise ValueError("scope file has expired")
    return scope


# --- SSRF guard: URLs are rebuilt from a constant host plus validated, quoted segments. ---
_ID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_WORD_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,63}$")
_VERSION_RE = re.compile(r"^v[0-9]+(\.[0-9]+)?$")
_QUERY_VALUE_RE = re.compile(r"^[A-Za-z0-9_.:/ '-]{0,256}$")
_HOSTS = ("api.fabric.microsoft.com",)


def seg(value: object) -> str:
    """Validate an id as a GUID and return it URL-quoted for use as one path segment."""
    text = str(value)
    if not _ID_RE.match(text):
        raise SystemExit(f"refusing to build a URL from a non-GUID id: {text[:40]!r}")
    return urllib.parse.quote(text, safe="")


def safe_url(url: str) -> str:
    """Return a request URL rebuilt from a hard-coded host and validated path segments.

    Every path segment must be a GUID, a plain API word (``workspaces``, ``items``)
    or a version (``v1``); anything else (``..``, ``@``, ``%2f``, full URLs) is
    rejected before any network call. Query keys/values are checked and re-encoded.
    """
    parts = urllib.parse.urlsplit(url)
    host = next((h for h in _HOSTS if h == parts.hostname), None)
    if (
        parts.scheme != "https"
        or host is None
        or parts.port not in (None, 443)
        or parts.username
        or parts.password
    ):
        raise ValueError("refusing to call a URL outside the fixed Fabric API hosts")
    segments = parts.path.split("/")[1:]
    for segment in segments:
        if not (
            _ID_RE.match(segment)
            or _WORD_RE.match(segment)
            or _VERSION_RE.match(segment)
        ):
            raise ValueError(
                f"refusing URL path segment that is not a GUID or API word: {segment[:40]!r}"
            )
    pairs = urllib.parse.parse_qsl(
        parts.query, keep_blank_values=True, strict_parsing=bool(parts.query)
    )
    for key, value in pairs:
        if not _WORD_RE.match(key) or not _QUERY_VALUE_RE.match(value):
            raise ValueError(f"refusing query parameter {key[:40]!r}")
    quoted = "/".join(urllib.parse.quote(segment, safe="") for segment in segments)
    query = (
        "?" + urllib.parse.urlencode(pairs, quote_via=urllib.parse.quote)
        if pairs
        else ""
    )
    return "https://" + host + "/" + quoted + query


def _request(
    method: str, path: str, token: str, body: dict[str, Any] | None
) -> tuple[int, Any]:
    """HTTP call with bounded retry on 429/503 (honours Retry-After, capped)."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    for attempt in range(1, MAX_HTTP_ATTEMPTS + 1):
        req = urllib.request.Request(
            safe_url(FABRIC_API + path),
            data=data,
            method=method,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8")
                return resp.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as err:
            if err.code in (429, 503) and attempt < MAX_HTTP_ATTEMPTS:
                wait = min(
                    int(err.headers.get("Retry-After", "5") or "5"),
                    MAX_RETRY_AFTER_SECONDS,
                )
                time.sleep(wait)
                continue
            return err.code, err.read().decode("utf-8", "replace")[:500]
    return 0, "exhausted retries"


def _find_by_name(workspace_id: str, token: str, name: str) -> str | None:
    status, payload = _request(
        "GET", f"/workspaces/{seg(workspace_id)}/items", token, None
    )
    if status != 200 or not isinstance(payload, dict):
        return None
    for item in payload.get("value", []):
        if item.get("displayName") == name:
            return str(item["id"])
    return None


def execute(args: argparse.Namespace) -> int:
    """Run the plan against the approved workspace. Never called by default."""
    if not RUN_ID_RE.match(args.run_id or ""):
        print("--run-id is required (4-12 lowercase letters/digits)", file=sys.stderr)
        return 2
    try:
        scope = load_scope(args.scope_file)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"scope file rejected: {exc}", file=sys.stderr)
        return 2
    workspace_id = str(scope["workspace_id"])
    if os.environ.get("FABRIC_WORKSPACE_ID") != workspace_id:
        print(
            "FABRIC_WORKSPACE_ID must equal the scope file workspace_id",
            file=sys.stderr,
        )
        return 2
    from azure.identity import (
        DefaultAzureCredential,  # lazy: no import-time side effects
    )

    token = DefaultAzureCredential().get_token(TOKEN_SCOPE).token
    name = display_name(args.run_id)
    created_id: str | None = None
    failures = 0
    try:
        status, _ = _request(
            "GET", f"/workspaces/{seg(workspace_id)}/items", token, None
        )
        print(f"step 1 list items -> HTTP {status}")
        if status != 200:
            return 1
        if CREATE_ITEM_TYPE is not None:
            plan = build_plan(seg(workspace_id), args.run_id)
            status, _ = _request("POST", plan[1].path, token, plan[1].body)
            print(f"step 2 create -> HTTP {status}")
            deadline = time.monotonic() + args.max_poll_seconds
            while created_id is None and time.monotonic() < deadline:
                created_id = _find_by_name(workspace_id, token, name)
                if created_id is None:
                    time.sleep(POLL_INTERVAL_SECONDS)
            print(
                f"step 3 resolved id by name -> {'found' if created_id else 'NOT FOUND'}"
            )
            if created_id is None:
                failures += 1
            else:
                status, item = _request(
                    "GET",
                    f"/workspaces/{seg(workspace_id)}/items/{seg(created_id)}",
                    token,
                    None,
                )
                print(f"step 4 verify -> HTTP {status}")
                failures += int(status != 200)
    finally:
        if created_id is not None:
            status, item = _request(
                "GET",
                f"/workspaces/{seg(workspace_id)}/items/{seg(created_id)}",
                token,
                None,
            )
            if (
                status == 200
                and isinstance(item, dict)
                and str(item.get("displayName")) == name
            ):
                dstatus, _ = _request(
                    "DELETE",
                    f"/workspaces/{seg(workspace_id)}/items/{seg(created_id)}",
                    token,
                    None,
                )
                print(f"step 5 delete id {created_id} -> HTTP {dstatus}")
                failures += int(dstatus not in (200, 202, 204))
            else:
                print(
                    f"REFUSING to delete {created_id}: display name prefix check failed",
                    file=sys.stderr,
                )
                failures += 1
    print("Manual portal steps still required:")
    for line in PORTAL_STEPS:
        print(f"  - {line}")
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--execute", action="store_true", help="really call Fabric (needs --scope-file)"
    )
    parser.add_argument("--scope-file", type=Path, default=None)
    parser.add_argument("--run-id", default=os.environ.get("DEMO_RUN_ID", "dryrun"))
    parser.add_argument(
        "--workspace-id",
        default=os.environ.get("FABRIC_WORKSPACE_ID", "<workspace-id>"),
    )
    parser.add_argument("--max-poll-seconds", type=int, default=120)
    args = parser.parse_args(argv)
    if not args.execute:
        print_plan(build_plan(args.workspace_id, args.run_id), "DRY-RUN")
        print(
            "Dry-run only: no network calls were made. Re-run with --execute --scope-file <file> after approval."
        )
        return 0
    if args.scope_file is None:
        print(
            "--execute requires --scope-file naming the approved workspace, capacity and budget",
            file=sys.stderr,
        )
        return 2
    return execute(args)


if __name__ == "__main__":
    sys.exit(main())
