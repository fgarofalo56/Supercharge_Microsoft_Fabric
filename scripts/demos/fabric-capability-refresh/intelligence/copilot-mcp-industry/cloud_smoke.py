#!/usr/bin/env python3
"""Cloud smoke for the copilot-mcp-industry demo (Copilot, MCP servers and industry solutions).

NOT EXECUTED IN FABRIC as of 2026-12-04. Dry-run is the default and prints the
planned operations without touching the network. ``--execute`` additionally
needs ``--scope-file`` naming the approved workspace, capacity and budget.

This smoke test is READ-ONLY: it lists workspace items filtered by item type
(reachability, permission and inventory baseline). It creates nothing and
deletes nothing, so there is no cleanup and no wildcard delete. Every feature
in this group is otherwise a portal or notebook step, printed below; no
undocumented or preview REST API is called.

Model calls are opt-in. This script never calls a model itself: with
``--allow-model-calls N`` it only prints the bounded notebook steps, and N must
not exceed ``max_model_calls`` in the approved scope file (hard ceiling 20).

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/cloud_smoke.py
    python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/cloud_smoke.py \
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

GROUP = "copilot-mcp-industry"
FABRIC_API = "https://api.fabric.microsoft.com/v1"
# Token scope per the Fabric API quickstart:
# https://learn.microsoft.com/rest/api/fabric/articles/get-started/fabric-api-quickstart
TOKEN_SCOPE = "https://api.fabric.microsoft.com/.default"
# Item types from the ItemType enumeration documented at
# https://learn.microsoft.com/rest/api/fabric/core/items/list-items
ITEM_TYPES: tuple[str, ...] = ("DataAgent", "OperationsAgent", "Ontology")
LIST_DOC = "https://learn.microsoft.com/rest/api/fabric/core/items/list-items"
MAX_HTTP_ATTEMPTS = 4
MAX_RETRY_AFTER_SECONDS = 60
MAX_PAGES = 5
MODEL_CALLS_CEILING = 20

PORTAL_STEPS: list[str] = [
    "MCP clients: add only servers from the official Fabric MCP catalogue and sign in with Entra; "
    "list tools before using any write tool",
    "Microsoft 365 Copilot Chat, Cowork, Agent Builder, Copilot Studio and Foundry: portal steps from "
    "the walkthrough with a licensed test user",
    "Copilot admin settings and Copilot capacity: read the admin portal, change nothing",
    "Industry rows are assessment-only: nothing is deployed; nonprofit and sustainability are "
    "deprecated and never run",
]

MODEL_CALL_STEPS: list[str] = [
    "In your own Copilot or MCP client, ask at most N questions; record only whether the answer cited "
    "an allowed source and the item count",
    "Stop at N; do not loop; do not paste answers containing real data into the repository",
]

RUN_ID_RE = re.compile(r"^[a-z0-9]{4,12}$")
GUID_RE = re.compile(r"^[0-9a-fA-F-]{36}$")


@dataclass(frozen=True)
class Operation:
    """One planned REST call."""

    step: int
    method: str
    path: str
    purpose: str
    doc: str


def build_plan(workspace_id: str) -> list[Operation]:
    """Return the ordered read-only operations; pure function, no I/O."""
    ws = f"/workspaces/{workspace_id}"
    return [
        Operation(
            i,
            "GET",
            f"{ws}/items?type={item_type}",
            f"List {item_type} items (permission and inventory baseline; read-only)",
            LIST_DOC,
        )
        for i, item_type in enumerate(ITEM_TYPES, start=1)
    ]


def print_plan(plan: list[Operation], mode: str, model_calls: int) -> None:
    print(f"[{mode}] group={GROUP} (NOT executed in Fabric as of 2026-12-04)")
    for op in plan:
        print(f"  step {op.step}: {op.method} {FABRIC_API}{op.path}")
        print(f"          {op.purpose}  (doc: {op.doc})")
    print("Portal and notebook steps (no documented API is used for these):")
    for line in PORTAL_STEPS:
        print(f"  - {line}")
    if model_calls:
        print(
            f"Opt-in model calls requested: {model_calls} (never made by this script):"
        )
        for line in MODEL_CALL_STEPS:
            print(f"  - {line}")
    else:
        print("Model calls: none (opt-in with --allow-model-calls N, capped by scope).")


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


def _request(path: str, token: str) -> tuple[int, Any]:
    """GET with bounded retry on 429/503 (honours Retry-After, capped)."""
    for attempt in range(1, MAX_HTTP_ATTEMPTS + 1):
        req = urllib.request.Request(
            safe_url(FABRIC_API + path),
            method="GET",
            headers={"Authorization": f"Bearer {token}"},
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
            return err.code, err.read().decode("utf-8", "replace")[:300]
    return 0, "exhausted retries"


def count_items(workspace_id: str, item_type: str, token: str) -> tuple[int, int]:
    """Return (http_status, item_count) over at most MAX_PAGES pages."""
    total = 0
    path = f"/workspaces/{seg(workspace_id)}/items?type={item_type}"
    for _ in range(MAX_PAGES):
        status, payload = _request(path, token)
        if status != 200 or not isinstance(payload, dict):
            return status, total
        total += len(payload.get("value", []))
        cont = payload.get("continuationToken")
        if not cont:
            break
        path = (
            f"/workspaces/{seg(workspace_id)}/items?type={item_type}"
            f"&continuationToken={urllib.parse.quote(str(cont))}"
        )
    return 200, total


def execute(args: argparse.Namespace) -> int:
    """Run the read-only plan against the approved workspace. Never called by default."""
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
    allowed = int(scope.get("max_model_calls", 0))
    if args.allow_model_calls > min(allowed, MODEL_CALLS_CEILING):
        print(
            f"--allow-model-calls {args.allow_model_calls} exceeds the approved cap "
            f"({min(allowed, MODEL_CALLS_CEILING)})",
            file=sys.stderr,
        )
        return 2
    from azure.identity import (
        DefaultAzureCredential,  # lazy: no import-time side effects
    )

    token = DefaultAzureCredential().get_token(TOKEN_SCOPE).token
    failures = 0
    for i, item_type in enumerate(ITEM_TYPES, start=1):
        status, count = count_items(workspace_id, item_type, token)
        print(f"step {i} list {item_type} -> HTTP {status}, {count} item(s)")
        failures += int(status != 200)
    print("Manual portal and notebook steps still required:")
    for line in PORTAL_STEPS:
        print(f"  - {line}")
    if args.allow_model_calls:
        print(
            f"Model-call steps (run by you in a notebook, max {args.allow_model_calls} call(s)):"
        )
        for line in MODEL_CALL_STEPS:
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
    parser.add_argument(
        "--allow-model-calls",
        type=int,
        default=0,
        help="opt in to N bounded model calls in the printed notebook steps (default 0)",
    )
    args = parser.parse_args(argv)
    if not 0 <= args.allow_model_calls <= MODEL_CALLS_CEILING:
        print(f"--allow-model-calls must be 0-{MODEL_CALLS_CEILING}", file=sys.stderr)
        return 2
    if not args.execute:
        print_plan(build_plan(args.workspace_id), "DRY-RUN", args.allow_model_calls)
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
