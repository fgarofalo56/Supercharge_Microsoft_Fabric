"""Cloud smoke test for operations group 04 (Private links, outbound access protection, managed endpoints and keys).

NOT EXECUTED IN FABRIC (as of 2026-12-04). READ-ONLY by default:

* no flags: prints the plan and makes no network call;
* ``--assess``: read-only GET requests (a POST only for the read-only catalog
  search) against the workspace/capacity named in the environment;
* ``--execute --scope-file <approved-scope.json>``: the only mode that can
  change state. The only mutating operation is the documented Set Network Communication Policy call; the prior policy is written to ``rollback_file`` first and ``--restore`` puts it back.

Every REST endpoint below is cited to its Microsoft Learn page (verified
2026-12-04). Where no documented API was verified, ``PORTAL_STEPS`` is printed
and the README holds the details. No tenant setting is changed and no
permission is granted by any mode. Never deletes by wildcard or name.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/cloud_smoke.py
    python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/cloud_smoke.py --assess
    python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/cloud_smoke.py --execute --scope-file <approved-scope.json>

Scope file shape::

    {"approved_by": "<name>", "approval_ref": "<ticket-or-email>",
     "workspace_id": "<guid>", "budget_usd": 0,
     "allow_actions": [], "rollback_file": "temp/operations-04-rollback.json",
     "network_policy_body": {"inbound": {"publicAccessRules": {"defaultAction": "Allow"}}, "outbound": {"publicAccessRules": {"defaultAction": "Deny"}}}}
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
        "name": "Get workspace network communication policy",
        "method": "GET",
        "path": "/v1/workspaces/<workspace-id>/networking/communicationPolicy",
        "kind": "read",
        "doc": "https://learn.microsoft.com/rest/api/fabric/core/workspaces/get-network-communication-policy",
    },
    {
        "name": "Get workspace IP firewall rules (preview)",
        "method": "GET",
        "path": "/v1/workspaces/<workspace-id>/networking/communicationpolicy/inbound/firewall",
        "kind": "read",
        "doc": "https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-set-up#configure-workspace-ip-firewall-rules",
    },
    {
        "name": "Get workspace encryption (CMK status)",
        "method": "GET",
        "path": "/v1/workspaces/<workspace-id>/encryption",
        "kind": "read",
        "doc": "https://learn.microsoft.com/rest/api/fabric/core/workspaces/get-workspace-encryption",
    },
    {
        "name": "List networking communication policies (admin)",
        "method": "GET",
        "path": "/v1/admin/workspaces/networking/communicationpolicies?filter=outbound%2FpublicAccessRules%2FdefaultAction%20eq%20%27deny%27",
        "kind": "admin",
        "doc": "https://learn.microsoft.com/rest/api/fabric/admin/workspaces/list-networking-communication-policies",
    },
]

# Mutating operations: only reachable with --execute, --scope-file, allow_actions and a rollback file.
MUTATIONS: list[dict[str, Any]] = [
    {
        "name": "Set workspace network communication policy",
        "method": "PUT",
        "path": "/v1/workspaces/<workspace-id>/networking/communicationPolicy",
        "flag": "set_network_policy",
        "doc": "https://learn.microsoft.com/rest/api/fabric/core/workspaces/set-network-communication-policy",
    }
]

PORTAL_STEPS: list[str] = [
    "Tenant private link, workspace private link, managed private endpoints, trusted workspace access, "
    "workspace identity, customer-managed keys and Conditional Access are portal (or Azure) steps; no mutating "
    "REST call for them was verified for this demo",
    "The Assign and Reset Workspace Encryption APIs exist but are NOT called here; enable or disable CMK in "
    "Workspace settings > Encryption",
    "Always include your own egress address before denying inbound public access",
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

    Networking retry logic lives here only: retries HTTP 429 and 5xx, at most MAX_RETRIES
    attempts, honouring Retry-After. Capacity administration code is kept separate.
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


def checked_scope_file(path: Path) -> Path:
    """Accept only an existing .json/.yaml/.yml file whose given path has no '..' component."""
    if ".." in path.parts:
        raise SystemExit(f"--scope-file rejected: path must not contain '..': {path}")
    if path.suffix.lower() not in (".json", ".yaml", ".yml"):
        raise SystemExit("--scope-file rejected: expected a .json, .yaml or .yml file")
    if not path.is_file():
        raise SystemExit(f"--scope-file rejected: file not found: {path}")
    return path.resolve()


def rollback_path(raw: object) -> Path:
    """The rollback record is always a .json file directly under ./temp (only the file name is taken)."""
    name = os.path.basename(str(raw).replace("\\", "/"))
    if not name.endswith(".json") or name.startswith("."):
        raise SystemExit(
            f"rollback_file rejected: expected a *.json file name, got {str(raw)[:60]!r}"
        )
    return Path("temp") / name


def load_scope(path: Path) -> dict[str, Any]:
    """Load and validate the approval scope; exit 2 on any problem."""
    try:
        scope = json.loads(checked_scope_file(path).read_text(encoding="utf-8"))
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


_ACTIONS = {"Allow": "Allow", "Deny": "Deny"}


def rebuild_policy(body: dict[str, Any]) -> dict[str, Any]:
    """Rebuild the policy payload from fixed keys and the two allowed action values only."""
    rebuilt: dict[str, Any] = {}
    for direction in ("inbound", "outbound"):
        rules = (body.get(direction) or {}).get("publicAccessRules", {})
        action = _ACTIONS.get(str(rules.get("defaultAction")))
        if action is not None:
            rebuilt[direction] = {"publicAccessRules": {"defaultAction": action}}
    return rebuilt


def execute(scope: dict[str, Any], *, restore: bool) -> int:
    """Apply the approved network policy change, recording the prior policy first."""
    if restore:
        return restore_policy(scope)
    allowed = set(scope["allow_actions"])
    op = MUTATIONS[0]
    if op["flag"] not in allowed:
        print(f"skip (not allowed in scope): {op['name']}")
        return 0
    body = scope.get("network_policy_body")
    problems = []
    for direction in ("inbound", "outbound"):
        if direction in (body or {}) and "defaultAction" not in body[direction].get(
            "publicAccessRules", {}
        ):
            problems.append(
                f"{direction}.publicAccessRules.defaultAction must be stated explicitly (an omitted value defaults to Allow)"
            )
    if not isinstance(body, dict) or not body or problems:
        sys.stderr.write(
            "ERROR: scope network_policy_body is missing or unsafe:\n"
            + "".join(f"  - {p}\n" for p in problems)
        )
        return 2
    body = rebuild_policy(body)
    if not body:
        sys.stderr.write(
            "ERROR: scope network_policy_body must set inbound/outbound defaultAction to Allow or Deny.\n"
        )
        return 2
    rollback = rollback_path(scope["rollback_file"])
    if rollback.exists():
        sys.stderr.write(
            f"ERROR: rollback file {rollback} already exists; refusing to overwrite a recorded rollback.\n"
        )
        return 2
    ws = str(scope["workspace_id"])
    token = get_token()
    path = op["path"].replace("<workspace-id>", seg(ws))
    status, before = call("GET", path, token)
    if status != 200:
        sys.stderr.write(
            f"ERROR: could not read the current policy (HTTP {status}); nothing was changed.\n"
        )
        return 1
    rollback.parent.mkdir(parents=True, exist_ok=True)
    rollback.write_text(
        json.dumps({"workspace_id": ws, "policy": before}, indent=2), encoding="utf-8"
    )
    print(f"recorded rollback state in {rollback}")
    status, resp = call("PUT", path, token, body)
    print(f"  PUT {op['name']} -> HTTP {status} {json.dumps(resp)[:160]}")
    status, after = call("GET", path, token)
    print(f"  verify GET -> HTTP {status} {json.dumps(after)[:200]}")
    return 0 if status == 200 else 1


def restore_policy(scope: dict[str, Any]) -> int:
    """PUT the policy recorded before the change (both directions stated explicitly)."""
    saved = json.loads(
        rollback_path(scope["rollback_file"]).read_text(encoding="utf-8")
    )
    if str(saved["workspace_id"]).lower() != str(scope["workspace_id"]).lower():
        sys.stderr.write("ERROR: rollback file belongs to a different workspace.\n")
        return 2
    policy = saved["policy"]
    body = {
        d: {
            "publicAccessRules": {
                "defaultAction": _ACTIONS.get(
                    str(
                        policy.get(d, {})
                        .get("publicAccessRules", {})
                        .get("defaultAction")
                    ),
                    "Allow",
                )
            }
        }
        for d in ("inbound", "outbound")
    }
    token = get_token()
    path = MUTATIONS[0]["path"].replace("<workspace-id>", seg(scope["workspace_id"]))
    status, resp = call("PUT", path, token, body)
    print(f"  restore PUT -> HTTP {status} {json.dumps(resp)[:160]}")
    return 0 if status < 400 else 1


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
