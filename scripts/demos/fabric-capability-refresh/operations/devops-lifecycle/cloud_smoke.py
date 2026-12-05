"""Cloud smoke test for the Git, deployment pipelines, plans, variable libraries, fabric-cicd and APIs demo (group 06).

NOT EXECUTED IN FABRIC (as of 2026-12-04). Default mode is a dry run: it prints
the planned read-only calls and makes no network call. ``--execute`` needs
``--scope-file`` naming the approved workspace, capacity and budget, and then
issues ONLY the documented GET/list calls in ``OPERATIONS``. This script
implements NO mutating call: there is nothing to roll back, nothing is created
and nothing is deleted. Every state-changing step is a portal step listed in
``PORTAL_STEPS`` and in the README, each with its own approval and rollback.

REST endpoints used (verified on Microsoft Learn on 2026-12-04; the doc URL is
repeated per operation in ``OPERATIONS``). Fabric Admin APIs are UNCONFIRMED and
are never called.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/cloud_smoke.py
    python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/cloud_smoke.py --execute --scope-file <approved-scope.json>

Scope file shape::

    {"approved_by": "<name>", "approval_ref": "<ticket-or-email>",
     "workspace_id": "<guid>", "capacity_id": "<guid>", "budget_usd": 5,
     "allow_actions": []}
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
from pathlib import Path
from typing import Any

API_ROOT = "https://api.fabric.microsoft.com"
# Token scope: https://learn.microsoft.com/rest/api/fabric/articles/get-started/fabric-api-quickstart
TOKEN_SCOPE = "https://api.fabric.microsoft.com/.default"
GUID = re.compile(r"^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
MAX_POLLS = 10
POLL_SECONDS = 15
MAX_RETRIES = 3
HTTP_TIMEOUT = 30
DONE_STATES = {"Succeeded", "Failed", "Cancelled", "Undefined"}

# Every operation is a read-only GET.
OPERATIONS: list[dict[str, Any]] = [
    {
        "name": "List items in the approved workspace",
        "path": "/v1/workspaces/<workspace-id>/items",
        "doc": "https://learn.microsoft.com/rest/api/fabric/core/items/list-items",
        "method": "GET",
    },
    {
        "name": "Get Git connection",
        "path": "/v1/workspaces/<workspace-id>/git/connection",
        "doc": "https://learn.microsoft.com/rest/api/fabric/core/git/get-connection",
        "method": "GET",
    },
    {
        "name": "Get Git status (long running operation)",
        "path": "/v1/workspaces/<workspace-id>/git/status",
        "doc": "https://learn.microsoft.com/rest/api/fabric/core/git/get-status",
        "lro": True,
        "method": "GET",
    },
    {
        "name": "List deployment pipelines",
        "path": "/v1/deploymentPipelines",
        "doc": "https://learn.microsoft.com/rest/api/fabric/core/deployment-pipelines/list-deployment-pipelines",
        "method": "GET",
    },
]

PORTAL_STEPS: list[str] = [
    "Connect the workspace to Git, branch out, compare and commit selected files in the Source "
    "control panel",
    "Create the deployment pipeline, rules, and the deployment plan (preview) in the portal; run a "
    "deployment only after separate approval",
    "Create the variable library and value sets, and switch the active value set in the portal",
    "fabric-cicd, Fabric CLI, Create Workspace Relation API and any admin API are not called here; "
    "Fabric Admin APIs are UNCONFIRMED",
]


def planned_lines() -> list[str]:
    """Human-readable plan (placeholders only; no ids, no network)."""
    lines = [
        f"[REST read-only] GET {op['path']}  <- {op['name']}  (doc: {op['doc']})"
        for op in OPERATIONS
    ]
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
    for key in (
        "approved_by",
        "approval_ref",
        "workspace_id",
        "capacity_id",
        "budget_usd",
    ):
        if key not in scope:
            problems.append(f"missing key {key}")
    if not problems:
        if (
            not str(scope["approved_by"]).strip()
            or not str(scope["approval_ref"]).strip()
        ):
            problems.append("approved_by / approval_ref must be non-empty")
        budget = scope["budget_usd"]
        if (
            isinstance(budget, bool)
            or not isinstance(budget, (int, float))
            or budget <= 0
        ):
            problems.append("budget_usd must be positive")
        problems += [
            f"{k} must be a GUID"
            for k in ("workspace_id", "capacity_id")
            if not GUID.match(str(scope[k]))
        ]
        if scope.get("allow_actions"):
            problems.append(
                "allow_actions must be empty: this script implements no mutating call"
            )
    if problems:
        sys.stderr.write(
            "ERROR: invalid scope file:\n" + "".join(f"  - {p}\n" for p in problems)
        )
        raise SystemExit(2)
    return scope


def refuse_non_commercial() -> None:
    """Refuse to run against government environments (public endpoints only)."""
    env = os.environ.get("FABRIC_CLOUD_ENVIRONMENT", "commercial")
    if env != "commercial":
        sys.stderr.write(
            f"ERROR: FABRIC_CLOUD_ENVIRONMENT={env}. This script calls the public commercial Fabric API only; "
            "commercial documentation does not establish REST availability in GCC or GCC High. Use the portal steps.\n"
        )
        raise SystemExit(2)


def get_token() -> str:
    """Acquire a Fabric API token (imports azure-identity lazily; no import-time work)."""
    from azure.identity import DefaultAzureCredential

    return str(DefaultAzureCredential().get_token(TOKEN_SCOPE).token)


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


def get_json(url: str, token: str) -> tuple[int, dict[str, Any], dict[str, str]]:
    """One bounded GET to the fixed Fabric API host; retries 429/5xx only."""
    if not url.startswith(API_ROOT + "/v1/"):
        raise ValueError("only https://api.fabric.microsoft.com/v1/ URLs are allowed")
    url = safe_url(url)
    for attempt in range(1, MAX_RETRIES + 1):
        req = urllib.request.Request(
            url, method="GET", headers={"Authorization": f"Bearer {token}"}
        )
        try:
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
                raw = resp.read().decode("utf-8") or "{}"
                return resp.status, json.loads(raw), dict(resp.headers)
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                time.sleep(min(int(exc.headers.get("Retry-After", "5") or 5), 60))
                continue
            return exc.code, {"error": f"HTTP {exc.code}"}, {}
    return 0, {"error": "retries exhausted"}, {}


def run_op(op: dict[str, Any], workspace: str, token: str) -> bool:
    """Run one read-only operation; bounded polling for long running operations."""
    path = op["path"].replace("<workspace-id>", seg(workspace))
    status, body, headers = get_json(API_ROOT + path, token)
    print(f"  GET {op['name']} -> HTTP {status} {json.dumps(body)[:160]}")
    if status != 202 or not op.get("lro"):
        return status < 400
    # Long running operation: https://learn.microsoft.com/rest/api/fabric/articles/long-running-operation
    location = headers.get("Location", "")
    for poll in range(1, MAX_POLLS + 1):
        if not location:
            print("  202 without a Location header; stopping")
            return False
        time.sleep(
            min(int(headers.get("Retry-After", POLL_SECONDS) or POLL_SECONDS), 60)
        )
        status, body, headers = get_json(location, token)
        state = body.get("status", "?")
        print(f"  poll {poll}/{MAX_POLLS}: HTTP {status} status={state}")
        if state in DONE_STATES:
            return state == "Succeeded"
    print(f"  gave up after {MAX_POLLS} polls (bounded)")
    return False


def execute(scope: dict[str, Any]) -> int:
    """Run the read-only calls against the approved workspace."""
    refuse_non_commercial()
    token = get_token()
    ws = str(scope["workspace_id"])
    ok = True
    for op in OPERATIONS:
        ok &= run_op(op, ws, token)
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    """CLI entry point; dry-run unless --execute."""
    parser = argparse.ArgumentParser(
        description="Cloud smoke test (dry-run by default; read-only)."
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="really call the read-only Fabric API operations",
    )
    parser.add_argument(
        "--scope-file", type=Path, default=None, help="approved scope JSON"
    )
    args = parser.parse_args(argv)
    if not args.execute:
        print(
            "DRY RUN - not executed in Fabric. No network calls are made. Planned operations:"
        )
        for line in planned_lines():
            print("  " + line)
        return 0
    if args.scope_file is None:
        sys.stderr.write(
            "ERROR: --execute requires --scope-file naming the approved workspace, capacity and budget.\n"
        )
        return 2
    scope = load_scope(args.scope_file)
    print(
        f"EXECUTING read-only calls against approved workspace {scope['workspace_id']} (approval {scope['approval_ref']}, budget ${scope['budget_usd']})"
    )
    return execute(scope)


if __name__ == "__main__":
    raise SystemExit(main())
