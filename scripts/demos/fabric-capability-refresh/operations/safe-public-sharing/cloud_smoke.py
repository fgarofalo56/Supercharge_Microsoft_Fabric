"""Cloud smoke test for operations group 09 (Safe public sharing).

NOT EXECUTED IN FABRIC (as of 2026-12-14). READ-ONLY in every mode:

* no flags: prints the plan and makes no network call;
* ``--assess``: read-only GET requests that (1) read the Publish to web tenant
  setting and (2) list Publish to web embed codes. Both need a Fabric
  administrator; a caller who is not one gets ``needs admin`` for that step, which is
  a result, not an error. The Publish to web setting can also be unavailable for
  other reasons (for example tenant-level Private Link with public access blocked
  greys it out); that is reported as a finding, not as a failure;
* ``--execute --scope-file <approved-scope.json>``: this group has NO mutating
  operation (``MUTATIONS`` is empty), so ``--execute`` only refuses.

No tenant setting is changed, no embed code is created or deleted, and nothing is
published to the web by any mode. Never deletes anything.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/cloud_smoke.py
    python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/cloud_smoke.py --assess

Authentication is DefaultAzureCredential (Azure CLI or developer sign-in); the
access token is held in memory only and never printed.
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

FABRIC_HOST = "api.fabric.microsoft.com"
POWERBI_HOST = "api.powerbi.com"
# https://learn.microsoft.com/rest/api/fabric/articles/get-started/fabric-api-quickstart
FABRIC_SCOPE = "https://api.fabric.microsoft.com/.default"
POWERBI_SCOPE = "https://analysis.windows.net/powerbi/api/.default"
SCOPES = {FABRIC_HOST: FABRIC_SCOPE, POWERBI_HOST: POWERBI_SCOPE}
GUID = re.compile(r"^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
MAX_RETRIES = 3
HTTP_TIMEOUT = 30
REQUIRED_ENV = ("FABRIC_TENANT_ID",)
SETTING_NAME = "PublishToWeb"

# kind: admin = needs the Fabric administrator role (403 is reported as "needs admin").
OPERATIONS: list[dict[str, Any]] = [
    {
        "name": "Read the Publish to web tenant setting",
        "method": "GET",
        "host": FABRIC_HOST,
        "path": "/v1/admin/tenantsettings",
        "kind": "admin",
        "doc": "https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing#publish-to-web",
    },
    {
        "name": "List Publish to web embed codes",
        "method": "GET",
        "host": POWERBI_HOST,
        "path": "/v1.0/myorg/admin/widelySharedArtifacts/publishedToWeb",
        "kind": "admin",
        "doc": "https://learn.microsoft.com/fabric/admin/service-admin-portal-embed-codes",
    },
]

# Mutating operations: none. This group never creates, edits or deletes anything.
MUTATIONS: list[dict[str, Any]] = []

PORTAL_STEPS: list[str] = [
    "Changing the Publish to web tenant setting, deleting an embed code and every other change are portal steps for a Fabric administrator; this demo changes none of them",
    "Review embed codes in the admin portal: OneLake catalog > Govern > Configurations > Embed codes",
    "Record the Publish to web setting before reading it; with tenant-level Private Link the setting may be unavailable, which is a finding",
]


def planned_lines() -> list[str]:
    """Human-readable plan (placeholders only; no ids, no network)."""
    lines = []
    for op in OPERATIONS:
        lines.append(
            f"[REST read-only (--assess), needs a Fabric administrator] {op['method']} https://{op['host']}{op['path']}  <- {op['name']}  (doc: {op['doc']})"
        )
    for op in MUTATIONS:
        lines.append(
            f"[REST MUTATING] {op['method']} {op['path']}  <- {op['name']}  (doc: {op['doc']})"
        )
    if not MUTATIONS:
        lines.append(
            "[no mutating operation exists for this group; every change is a portal step]"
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


def get_token(host: str) -> str:
    """Acquire a token for one API host (imports azure-identity lazily)."""
    try:
        from azure.identity import DefaultAzureCredential
    except ImportError as exc:
        sys.stderr.write("ERROR: azure-identity is required for --assess\n")
        raise SystemExit(2) from exc
    return DefaultAzureCredential().get_token(SCOPES[host]).token


# --- SSRF guard: URLs are rebuilt from a constant host plus validated, quoted segments. ---
_ID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_WORD_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,63}$")
_VERSION_RE = re.compile(r"^v[0-9]+(\.[0-9]+)?$")
_QUERY_VALUE_RE = re.compile(r"^[A-Za-z0-9_.:/ '-]{0,256}$")
# A continuation token is opaque base64-like text (decoded here, re-encoded once below).
_TOKEN_VALUE_RE = re.compile(r"^[A-Za-z0-9_.:/ '=+,~-]{0,2048}$")
_HOSTS = (FABRIC_HOST, POWERBI_HOST)


def safe_url(url: str) -> str:
    """Return a request URL rebuilt from a hard-coded host and validated path segments.

    Every path segment must be a GUID, a plain API word or a version (``v1``,
    ``v1.0``); anything else (``..``, ``@``, ``%2f``, full URLs) is rejected before
    any network call. Query keys and values are checked and re-encoded.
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
        raise ValueError("refusing to call a URL outside the fixed API hosts")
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
        allowed = _TOKEN_VALUE_RE if key == "continuationToken" else _QUERY_VALUE_RE
        if not _WORD_RE.match(key) or not allowed.match(value):
            raise ValueError(f"refusing query parameter {key[:40]!r}")
    quoted = "/".join(urllib.parse.quote(segment, safe="") for segment in segments)
    query = (
        "?" + urllib.parse.urlencode(pairs, quote_via=urllib.parse.quote)
        if pairs
        else ""
    )
    return "https://" + host + "/" + quoted + query


def call(
    method: str, url: str, token: str, body: dict[str, Any] | None = None
) -> tuple[int, dict[str, Any]]:
    """One bounded HTTP call to a fixed API host.

    Retries only HTTP 429 and 5xx, at most MAX_RETRIES attempts, honouring Retry-After.
    """
    checked = safe_url(url)
    for attempt in range(1, MAX_RETRIES + 1):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(
            checked,
            data=data,
            method=method,
            headers={"Authorization": f"Bearer {token}"},
        )
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as resp:
                raw = resp.read().decode("utf-8") or "{}"
                parsed = json.loads(raw)
                return resp.status, parsed if isinstance(parsed, dict) else {
                    "value": parsed
                }
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < MAX_RETRIES:
                time.sleep(min(int(exc.headers.get("Retry-After", "5") or 5), 60))
                continue
            return exc.code, {"error": f"HTTP {exc.code}"}
    return 0, {"error": "retries exhausted"}


def describe_setting(body: dict[str, Any]) -> str:
    """One line about the Publish to web setting (names and counts only, never ids)."""
    for setting in body.get("tenantSettings", []):
        if setting.get("settingName") == SETTING_NAME:
            groups = setting.get("enabledSecurityGroups") or []
            return (
                f"Publish to web setting: enabled={setting.get('enabled')}, "
                f"scoped to security groups={bool(setting.get('canSpecifySecurityGroups')) and bool(groups)} "
                f"({len(groups)} group(s))"
            )
    return f"Publish to web setting: '{SETTING_NAME}' not present in the response (unavailable; a finding, not an error)"


def assess() -> int:
    """Run the read-only operations. 401/403 means 'needs admin'; other 4xx is reported as unavailable."""
    env_values()
    ok = True
    tokens: dict[str, str] = {}
    for op in OPERATIONS:
        host = op["host"]
        if host not in tokens:
            tokens[host] = get_token(host)
        status, body = call(op["method"], f"https://{host}{op['path']}", tokens[host])
        if status in (401, 403):
            print(
                f"  needs admin: {op['name']} (HTTP {status}); run as a Fabric administrator"
            )
        elif status == 404 or (status >= 400 and status < 500):
            print(
                f"  unavailable: {op['name']} (HTTP {status}); a tenant restriction such as Private Link can cause this, which is a finding"
            )
        elif status >= 500 or status == 0:
            print(f"  error: {op['name']} (HTTP {status})")
            ok = False
        elif op["path"].endswith("tenantsettings"):
            print("  " + describe_setting(body))
        else:
            entities = body.get(
                "artifactAccessEntities", body.get("ArtifactAccessEntities", [])
            )
            print(f"  embed codes returned: {len(entities)}")
            if body.get("continuationToken"):
                print("  more pages exist; not followed (bounded to one page)")
    return 0 if ok else 1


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
        "ERROR: this group has no mutating operation (MUTATIONS is empty). Changing Publish to web or "
        "embed codes is a portal step for a Fabric administrator. No call was made. "
        f"Scope file read for the approval record: {scope.get('approval_ref', '(none)')}\n"
    )
    return 2


def main(argv: list[str] | None = None) -> int:
    """CLI entry point; read-only plan unless --assess."""
    parser = argparse.ArgumentParser(description="Cloud smoke test (read-only).")
    parser.add_argument(
        "--assess", action="store_true", help="run the read-only GET assessment"
    )
    parser.add_argument(
        "--admin",
        action="store_true",
        help="accepted for symmetry with exposure_sweep.py; the admin reads are attempted either way",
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
    if args.assess:
        print(
            "READ-ONLY ASSESSMENT - not executed in Fabric before; no state is changed."
        )
        return assess()
    print(
        "DRY RUN - not executed in Fabric. No network calls are made. Planned operations:"
    )
    for line in planned_lines():
        print("  " + line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
