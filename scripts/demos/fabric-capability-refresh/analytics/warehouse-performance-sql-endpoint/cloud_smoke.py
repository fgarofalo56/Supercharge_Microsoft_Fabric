"""Cloud smoke test for the warehouse-performance-sql-endpoint demo. NOT EXECUTED IN FABRIC (as of 2026-12-04).

Default mode is a dry run: it prints the operations and portal steps it would
perform and makes no network call. ``--execute`` additionally requires
``--scope-file`` naming the approved workspace, capacity and budget. Only REST
endpoints documented on Microsoft Learn are used, and every one cites its page.
Anything without a verified endpoint is printed as a portal step instead.

Usage, from the repository root:

    python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/cloud_smoke.py
    python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/cloud_smoke.py --execute --scope-file <path-to-scope.json>

This file never deletes anything. Created resource ids are written to the state
file so cleanup can target exactly those ids in the portal.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

GROUP = "warehouse-performance-sql-endpoint"
FABRIC_SCOPE = "https://api.fabric.microsoft.com/.default"
PBI_SCOPE = "https://analysis.windows.net/powerbi/api/.default"
ALLOWED_HOSTS = {"api.fabric.microsoft.com", "api.powerbi.com"}
MAX_RETRIES = 3
HTTP_TIMEOUT_SECONDS = 60
REQUIRED_SCOPE_KEYS = (
    "workspace_id",
    "capacity_name",
    "budget_usd",
    "approved_by",
    "sql_endpoint_id",
)


@dataclass
class Operation:
    """One REST call the smoke test would make."""

    name: str
    method: str
    url: str
    scope: str
    doc: str
    body: dict[str, Any] | None = None
    poll: str | None = None  # "fabric_lro", "pbi_refresh" or None
    record_id: bool = False
    note: str = ""


@dataclass
class Plan:
    """Operations plus the portal-only steps for this group."""

    operations: list[Operation] = field(default_factory=list)
    portal_steps: list[str] = field(default_factory=list)


def build_plan(scope: dict[str, Any]) -> Plan:
    """Build the plan from scope values (placeholders are used for a dry run)."""
    ws = str(scope.get("workspace_id", "<workspace-id>"))
    plan = Plan()
    endpoint = str(scope.get("sql_endpoint_id", "<sql-endpoint-id>"))
    plan.operations.append(
        Operation(
            name="refresh SQL analytics endpoint metadata for one table (long-running)",
            method="POST",
            url=f"https://api.fabric.microsoft.com/v1/workspaces/{ws}/sqlEndpoints/{endpoint}/refreshMetadata",
            scope=FABRIC_SCOPE,
            # https://learn.microsoft.com/rest/api/fabric/sqlendpoint/items/refresh-sql-endpoint-metadata
            doc="https://learn.microsoft.com/rest/api/fabric/sqlendpoint/items/refresh-sql-endpoint-metadata",
            body={"tables": [{"schema": "dbo", "tableNames": ["fact_slot_telemetry"]}]},
            poll="fabric_lro",
            note="requires Contributor; schema-change refresh only, data-only changes use sys.sp_dw_refresh_ext_table",
        )
    )
    plan.portal_steps = [
        "Result set caching: run the same SELECT twice and read queryinsights.exec_requests_history.result_cache_hit (2 = hit).",
        "Data clustering (preview): create the CLUSTER BY copy and compare data_scanned_* columns, not elapsed time.",
        "Custom SQL pools and classifier: Workspace settings > SQL pool (Workspace Admin); verify with sql_pool_name after 10-15 minutes.",
        "GPU query acceleration is limited preview and gated by registration; documentation only, never scripted.",
        "Monitor and Query Insights: open Monitor as Workspace Admin; Query Insights has up to ~15 minutes lag.",
        "Metadata sync V2: check item details > Metadata sync; run preflight/upgrade APIs only in a maintenance window.",
    ]
    return plan


def validate_scope(scope: dict[str, Any]) -> list[str]:
    """Return problems with an approved-scope object (no network)."""
    problems = []
    for key in REQUIRED_SCOPE_KEYS:
        value = scope.get(key)
        if value in (None, "") or (isinstance(value, str) and "<" in value):
            problems.append(f"scope is missing or has a placeholder for '{key}'")
    budget = scope.get("budget_usd")
    if isinstance(budget, bool) or not isinstance(budget, (int, float)) or budget <= 0:
        problems.append("scope 'budget_usd' must be a positive number")
    return problems


def print_plan(plan: Plan, executing: bool) -> None:
    """Print the plan in a form a reviewer can approve."""
    mode = "EXECUTE" if executing else "DRY RUN (no network calls)"
    print(f"== {GROUP} cloud smoke: {mode} ==")
    print("Status: not executed in Fabric (as of 2026-12-04).")
    for index, op in enumerate(plan.operations, start=1):
        print(f"[{index}] {op.name}: {op.method} {op.url}")
        print(f"    doc: {op.doc}")
        if op.body is not None:
            print(f"    body: {json.dumps(op.body, sort_keys=True)}")
        if op.note:
            print(f"    note: {op.note}")
    if not plan.operations:
        print("(no REST operations: every step for this group is a portal step)")
    print("Portal steps (no verified REST endpoint, or UI-only):")
    for step in plan.portal_steps:
        print(f"  - {step}")


# --- SSRF guard: URLs are rebuilt from a constant host plus validated, quoted segments. ---
_ID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_WORD_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,63}$")
_VERSION_RE = re.compile(r"^v[0-9]+(\.[0-9]+)?$")
_QUERY_VALUE_RE = re.compile(r"^[A-Za-z0-9_.:/ '-]{0,256}$")
_HOSTS = ("api.fabric.microsoft.com", "api.powerbi.com")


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
    op: Operation, token: str, url: str, method: str
) -> tuple[int, dict[str, str], Any]:
    """Send one HTTPS request with bounded retries on 429 and 5xx."""
    url = safe_url(url)
    data = (
        json.dumps(op.body).encode("utf-8")
        if op.body is not None and method == "POST"
        else None
    )
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    last_error = "no attempt made"
    for _ in range(MAX_RETRIES):
        request = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(
                request, timeout=HTTP_TIMEOUT_SECONDS
            ) as response:
                raw = response.read().decode("utf-8")
                return (
                    response.status,
                    dict(response.headers),
                    json.loads(raw) if raw else {},
                )
        except urllib.error.HTTPError as exc:
            last_error = f"HTTP {exc.code}"
            if exc.code == 429 or exc.code >= 500:
                wait = min(int(exc.headers.get("Retry-After", "5") or 5), 60)
                time.sleep(wait)
                continue
            raise
    raise RuntimeError(
        f"gave up after {MAX_RETRIES} attempts ({last_error}) for {op.name}"
    )


def _poll(op: Operation, token: str, location: str, polls: int, seconds: int) -> str:
    """Poll a long-running operation a bounded number of times."""
    for _ in range(polls):
        time.sleep(seconds)
        _, _, body = _request(op, token, location, "GET")
        status = str(body.get("status", "")).lower()
        if op.poll == "fabric_lro" and status in {"succeeded", "failed"}:
            return status
        if op.poll == "pbi_refresh" and status in {
            "completed",
            "failed",
            "cancelled",
            "disabled",
        }:
            return status
    return "timed-out"


def execute(
    plan: Plan, scope: dict[str, Any], polls: int, seconds: int, state_file: Path
) -> int:
    """Run the plan. Imports azure-identity lazily so import stays side-effect free."""
    from azure.identity import DefaultAzureCredential  # lazy: no auth on import

    credential = DefaultAzureCredential()
    created: list[dict[str, str]] = []
    for op in plan.operations:
        token = credential.get_token(op.scope).token
        print(f"-> {op.name}")
        status, headers, body = _request(op, token, op.url, op.method)
        print(f"   HTTP {status}")
        if op.record_id and isinstance(body, dict) and body.get("id"):
            created.append({"operation": op.name, "id": str(body["id"])})
        location = headers.get("Location") or headers.get("location")
        if op.poll and location and status == 202:
            outcome = _poll(op, token, location, polls, seconds)
            print(f"   poll outcome: {outcome}")
            if outcome != "succeeded" and outcome != "completed":
                print("   stopping: operation did not complete; inspect in the portal")
                state_file.write_text(json.dumps(created, indent=2), encoding="utf-8")
                return 1
    state_file.write_text(json.dumps(created, indent=2), encoding="utf-8")
    print(f"created resource ids recorded in {state_file}: {len(created)}")
    print(
        "Cleanup: delete only the recorded ids in the portal; never delete by name pattern."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--execute",
        action="store_true",
        help="perform the operations (requires --scope-file)",
    )
    parser.add_argument(
        "--scope-file",
        type=Path,
        default=None,
        help="JSON naming the approved workspace, capacity and budget",
    )
    parser.add_argument(
        "--max-polls", type=int, default=20, help="bounded polling attempts"
    )
    parser.add_argument(
        "--poll-seconds", type=int, default=15, help="seconds between polls"
    )
    parser.add_argument(
        "--state-file",
        type=Path,
        default=Path("temp/fabric-capability-refresh/item4b/created_resources.json"),
    )
    args = parser.parse_args(argv)

    scope: dict[str, Any] = {}
    if args.scope_file is not None:
        if not args.scope_file.is_file():
            print(f"scope file not found: {args.scope_file}")
            return 1
        scope = json.loads(args.scope_file.read_text(encoding="utf-8"))
    if args.execute:
        if args.scope_file is None:
            print(
                "--execute requires --scope-file naming the approved workspace, capacity and budget"
            )
            return 2
        problems = validate_scope(scope)
        if problems:
            print("scope file rejected:")
            for problem in problems:
                print(f"  - {problem}")
            return 2
        if not 1 <= args.max_polls <= 120:
            print("--max-polls must be between 1 and 120")
            return 2

    plan = build_plan(scope)
    print_plan(plan, args.execute)
    if not args.execute:
        print("Dry run only. Re-run with --execute --scope-file <path> after approval.")
        return 0
    args.state_file.parent.mkdir(parents=True, exist_ok=True)
    return execute(plan, scope, args.max_polls, args.poll_seconds, args.state_file)


if __name__ == "__main__":
    sys.exit(main())
