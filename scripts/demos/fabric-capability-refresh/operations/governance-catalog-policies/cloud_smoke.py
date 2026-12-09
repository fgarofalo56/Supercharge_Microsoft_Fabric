"""Cloud smoke test for operations group 02 (Governance, catalog, policies, labels and connections).

NOT EXECUTED IN FABRIC (as of 2026-12-04). READ-ONLY by default:

* no flags: prints the plan and makes no network call;
* ``--assess``: read-only GET requests (a POST only for the read-only catalog
  search) against the workspace/capacity named in the environment;
* ``--execute --scope-file <approved-scope.json>``: the only mode that can
  change state. This group has no verified mutating REST operation, so ``--execute`` only refuses with portal guidance.

Every REST endpoint below is cited to its Microsoft Learn page (verified
2026-12-04). Where no documented API was verified, ``PORTAL_STEPS`` is printed
and the README holds the details. No tenant setting is changed and no
permission is granted by any mode. Never deletes by wildcard or name.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py
    python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py --assess
    python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py --execute --scope-file <approved-scope.json>

Scope file shape::

    {"approved_by": "<name>", "approval_ref": "<ticket-or-email>",
     "workspace_id": "<guid>", "budget_usd": 0,
     "allow_actions": [], "rollback_file": "temp/operations-02-rollback.json"}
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
TOKEN_SCOPE = "https://api.fabric.microsoft.com/.default"  # https://learn.microsoft.com/rest/api/fabric/articles/get-started/fabric-api-quickstart
GUID = re.compile(r"^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
MAX_RETRIES = 3
HTTP_TIMEOUT = 30
REQUIRED_ENV = ("FABRIC_TENANT_ID", "FABRIC_WORKSPACE_ID", "FABRIC_POC_HASH_SALT")

# kind: read (GET, or the read-only catalog POST) | admin (needs --admin)
OPERATIONS: list[dict[str, Any]] = [
    {
        "name": "List workspaces",
        "method": "GET",
        "path": "/v1/workspaces",
        "kind": "read",
        "doc": "https://learn.microsoft.com/rest/api/fabric/core/workspaces/list-workspaces",
    },
    {
        "name": "OneLake catalog search (preview, read-only POST)",
        "method": "POST",
        "path": "/v1/catalog/search",
        "kind": "read",
        "doc": "https://learn.microsoft.com/rest/api/fabric/articles/onelakecatalog/overview",
        "body": {"search": "*", "pageSize": 10, "filter": "Type eq 'Workspace'"},
    },
]

# Mutating operations: only reachable with --execute, --scope-file, allow_actions and a rollback file.
MUTATIONS: list[dict[str, Any]] = []

PORTAL_STEPS: list[str] = [
    "Policies (policy sets, activation), domains, tags, endorsement, labels, connection allowlists and every "
    "tenant setting are portal steps; no mutating REST call was verified for this demo",
    "Record each tenant setting before reading it; this demo changes no tenant setting",
    "Fabric policies REST APIs (preview) exist but their paths were not verified here, so they are not called",
]


def planned_lines() -> list[str]:
    """Human-readable plan (placeholders only; no ids, no network)."""
    lines = []
    for op in OPERATIONS:
        gate = (
            "read-only, needs --admin"
            if op["kind"] == "admin"
            else "read-only (--assess)"
        )
        lines.append(
            f"[REST {gate}] {op['method']} {op['path']}  <- {op['name']}  (doc: {op['doc']})"
        )
    for op in MUTATIONS:
        lines.append(
            f"[REST MUTATING, --execute + scope allow_actions '{op['flag']}' + rollback file] {op['method']} {op['path']}  <- {op['name']}  (doc: {op['doc']})"
        )
    if not MUTATIONS:
        lines.append(
            "[no mutating REST operation was verified for this group; every change is a portal step]"
        )
    lines += [f"[PORTAL] {s}" for s in PORTAL_STEPS]
    return lines


def env_values() -> dict[str, str]:
    """Collect required environment values or exit 2 naming what is missing."""
    missing = [n for n in REQUIRED_ENV if not os.environ.get(n)]
    bad = [
        n
        for n in REQUIRED_ENV
        if n.endswith("_ID") and os.environ.get(n) and not GUID.match(os.environ[n])
    ]
    if missing or bad:
        sys.stderr.write("ERROR: environment incomplete (nothing was contacted):\n")
        sys.stderr.write(
            "".join(f"  - missing {n}\n" for n in missing)
            + "".join(f"  - {n} must be a GUID\n" for n in bad)
        )
        raise SystemExit(2)
    return {n: os.environ[n] for n in REQUIRED_ENV}


def get_token() -> str:
    """Acquire a Fabric API token (imports azure-identity lazily; no import-time work)."""
    from azure.identity import DefaultAzureCredential

    return DefaultAzureCredential().get_token(TOKEN_SCOPE).token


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


def call(
    method: str, path: str, token: str, body: dict[str, Any] | None = None
) -> tuple[int, dict[str, Any]]:
    """One bounded HTTP call to the fixed Fabric API host.

    Retries only HTTP 429 and 5xx, at most MAX_RETRIES attempts, honouring Retry-After.
    """
    if not path.startswith("/v1/"):
        raise ValueError("only /v1/ Fabric API paths are allowed")
    url = safe_url(API_ROOT + path)
    for attempt in range(1, MAX_RETRIES + 1):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            url, data=data, method=method, headers={"Authorization": f"Bearer {token}"}
        )
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
                raw = resp.read().decode("utf-8") or "{}"
                return resp.status, json.loads(raw)
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                time.sleep(min(int(exc.headers.get("Retry-After", "5") or 5), 60))
                continue
            return exc.code, {"error": f"HTTP {exc.code}"}
    return 0, {"error": "retries exhausted"}


def fill(path: str, values: dict[str, str]) -> str:
    """Substitute the documented placeholders with environment values."""
    return path.replace(
        "<workspace-id>", seg(values.get("FABRIC_WORKSPACE_ID", ""))
    ).replace("<item-id>", seg(values.get("FABRIC_ITEM_ID", "")))


def assess(admin: bool) -> int:
    """Run the read-only operations; a 403/404 is reported, not retried."""
    values = env_values()
    token = get_token()
    ok = True
    for op in OPERATIONS:
        if op["kind"] == "admin" and not admin:
            print(f"skip (needs --admin): {op['name']}")
            continue
        path = fill(op["path"], values)
        status, body = call(op["method"], path, token, op.get("body"))
        print(
            f"  {op['method']} {op['name']} -> HTTP {status} {json.dumps(body)[:200]}"
        )
        if status == 403:
            print(
                "  denied (HTTP 403): expected for the role-negative check when the caller lacks the required role"
            )
        if body.get("continuationToken"):
            print("  more pages exist; not followed (bounded to one page)")
        ok = ok and (status < 400 or status in (403, 404))
    return 0 if ok else 1


def load_scope(path: Path) -> dict[str, Any]:
    """Load and validate the approval scope; exit 2 on any problem."""
    try:
        scope = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        sys.stderr.write(f"ERROR: scope file unreadable: {exc}\n")
        raise SystemExit(2) from exc
    problems = [
        f"missing key {k}"
        for k in (
            "approved_by",
            "approval_ref",
            "workspace_id",
            "budget_usd",
            "allow_actions",
            "rollback_file",
        )
        if k not in scope
    ]
    if not problems:
        if (
            not str(scope["approved_by"]).strip()
            or not str(scope["approval_ref"]).strip()
        ):
            problems.append("approved_by / approval_ref must be non-empty")
        if not GUID.match(str(scope["workspace_id"])):
            problems.append("workspace_id must be a GUID")
        if not scope["allow_actions"]:
            problems.append("allow_actions is empty: nothing is approved to change")
    if problems:
        sys.stderr.write(
            "ERROR: invalid scope file:\n" + "".join(f"  - {p}\n" for p in problems)
        )
        raise SystemExit(2)
    return scope


def execute(scope: dict[str, Any], *, restore: bool) -> int:
    """No mutating REST operation was verified for this group, so there is nothing to execute."""
    sys.stderr.write(
        "ERROR: this group has no verified mutating REST operation. Every change is a portal step with its own\n"
        "rollback (see the README). No call was made. Scope file accepted for approval record: "
        f"{scope['approval_ref']}\n"
    )
    return 2


def main(argv: list[str] | None = None) -> int:
    """CLI entry point; read-only plan unless --assess or --execute."""
    parser = argparse.ArgumentParser(
        description="Cloud smoke test (read-only by default)."
    )
    parser.add_argument(
        "--assess", action="store_true", help="run the read-only GET assessment"
    )
    parser.add_argument(
        "--admin",
        action="store_true",
        help="include operations that need the Fabric admin role",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="apply approved changes (needs --scope-file)",
    )
    parser.add_argument(
        "--scope-file", type=Path, default=None, help="approved scope JSON"
    )
    parser.add_argument(
        "--restore",
        action="store_true",
        help="with --execute, restore the saved rollback state",
    )
    args = parser.parse_args(argv)
    if args.execute:
        if args.scope_file is None:
            sys.stderr.write(
                "ERROR: --execute requires --scope-file naming the approved workspace, actions and rollback file.\n"
            )
            return 2
        return execute(load_scope(args.scope_file), restore=args.restore)
    if args.assess:
        print(
            "READ-ONLY ASSESSMENT - not executed in Fabric before; no state is changed."
        )
        return assess(args.admin)
    print(
        "DRY RUN - not executed in Fabric. No network calls are made. Planned operations:"
    )
    for line in planned_lines():
        print("  " + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
