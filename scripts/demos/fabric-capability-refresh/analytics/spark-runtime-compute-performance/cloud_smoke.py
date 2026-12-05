"""Cloud smoke test for the spark-runtime-compute-performance demo: Spark Runtime 2.0, custom pools and performance measurement.

NOT EXECUTED IN FABRIC (as of 2026-12-04). Default mode is a dry run that
prints the planned operations and makes no network call. ``--execute`` needs
``--scope-file`` naming the approved workspace, capacity and budget.

REST endpoints used (all verified in Microsoft Learn on 2026-12-04):
- Create/Delete custom pool: https://learn.microsoft.com/rest/api/fabric/spark/custom-pools/create-workspace-custom-pool
- Run notebook job: https://learn.microsoft.com/fabric/data-engineering/notebook-public-api
Anything without a documented API is printed as a portal step.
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
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

API = "https://api.fabric.microsoft.com/v1"
SCOPE = "https://api.fabric.microsoft.com/.default"
GUID = re.compile(r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$")
MAX_BUDGET_USD = 50
NAME = "cr4a-spark-smoke"
RESOURCE = "pool"
MAX_POLLS = 30
POLL_SECONDS = 20
MAX_RETRIES = 3
PORTAL_STEPS = [
    "Workspace settings > Data Engineering/Science > Spark settings: confirm Runtime 2.0 and the custom pool created for the demo.",
    "Environment: set resource profile, publish mode (Quick vs Full) and (preview) Maven pom.xml import.",
    "Run the notebook twice per engine setting (native execution on and off) and record seconds and rows_out for 3 runs each.",
    "Configure custom live pool schedule (GA) and delegated management (preview) only inside the approved capacity budget.",
]


@dataclass(frozen=True)
class Op:
    step: str
    method: str
    path: str
    body: dict[str, Any] | None
    doc: str


def planned_ops(workspace: str, notebook_id: str) -> list[Op]:
    ops: list[Op] = []
    ops.append(
        Op(
            "create custom pool (Small, 1-2 nodes)",
            "POST",
            f"/workspaces/{workspace}/spark/pools",
            {
                "name": NAME,
                "nodeFamily": "MemoryOptimized",
                "nodeSize": "Small",
                "autoScale": {"enabled": True, "minNodeCount": 1, "maxNodeCount": 2},
                "dynamicExecutorAllocation": {
                    "enabled": True,
                    "minExecutors": 1,
                    "maxExecutors": 1,
                },
            },
            "https://learn.microsoft.com/rest/api/fabric/spark/custom-pools/create-workspace-custom-pool",
        )
    )
    ops.append(
        Op(
            "run imported notebook (optional, scope notebook_id)",
            "POST",
            f"/workspaces/{workspace}/notebooks/{notebook_id}/jobs/execute/instances?jobType=RunNotebook",
            None,
            "https://learn.microsoft.com/fabric/data-engineering/notebook-public-api",
        )
    )
    ops.append(
        Op(
            "delete the custom pool created above (by recorded id)",
            "DELETE",
            f"/workspaces/{workspace}/spark/pools/<recorded-pool-id>",
            None,
            "https://learn.microsoft.com/rest/api/fabric/spark/custom-pools/delete-workspace-custom-pool",
        )
    )
    return ops


def load_scope(path: Path) -> dict[str, Any]:
    scope = json.loads(path.read_text(encoding="utf-8"))
    errors = []
    for key in ("workspace_id", "capacity_id"):
        if not GUID.match(str(scope.get(key, ""))):
            errors.append(f"{key} must be a GUID")
    budget = scope.get("approved_budget_usd")
    if not isinstance(budget, (int, float)) or not 0 < budget <= MAX_BUDGET_USD:
        errors.append(f"approved_budget_usd must be > 0 and <= {MAX_BUDGET_USD}")
    if not scope.get("approved_by"):
        errors.append("approved_by is required")
    try:
        if date.fromisoformat(str(scope.get("expires_on"))) < date.today():
            errors.append("scope has expired")
    except ValueError:
        errors.append("expires_on must be YYYY-MM-DD")
    if scope.get("notebook_id") and not GUID.match(str(scope["notebook_id"])):
        errors.append("notebook_id must be a GUID when given")
    if errors:
        raise SystemExit("scope file rejected: " + "; ".join(errors))
    return scope


def _token() -> str:
    from azure.identity import DefaultAzureCredential  # lazy: no import-time network

    return DefaultAzureCredential().get_token(SCOPE).token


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
    token: str, method: str, url: str, body: dict[str, Any] | None
) -> tuple[int, dict[str, str], Any]:
    url = safe_url(url)
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(MAX_RETRIES + 1):
        request = urllib.request.Request(url, data=data, method=method)
        request.add_header("Authorization", f"Bearer {token}")
        request.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                raw = response.read()
                return (
                    response.status,
                    dict(response.headers),
                    json.loads(raw) if raw else None,
                )
        except urllib.error.HTTPError as err:
            if err.code == 429 and attempt < MAX_RETRIES:
                time.sleep(min(int(err.headers.get("Retry-After", "10")), 60))
                continue
            raise SystemExit(f"{method} {url} failed: HTTP {err.code}") from err
    raise SystemExit("retries exhausted")


def find_lakehouse(token: str, workspace: str) -> str | None:
    """Exact displayName match only (never a wildcard)."""
    _, _, body = call(
        token, "GET", f"{API}/workspaces/{seg(workspace)}/lakehouses", None
    )
    ids = [i["id"] for i in (body or {}).get("value", []) if i["displayName"] == NAME]
    return ids[0] if len(ids) == 1 else None


def wait_for_job(token: str, location: str) -> str:
    if not location.startswith(API + "/"):
        return "RefusedForeignLocation"
    for _ in range(MAX_POLLS):
        _, _, body = call(token, "GET", location, None)
        status = (body or {}).get("status", "")
        if status in {"Completed", "Failed", "Cancelled"}:
            return status
        time.sleep(POLL_SECONDS)
    return "TimedOut"


def execute(scope: dict[str, Any], ledger: Path) -> int:
    token = _token()
    workspace = scope["workspace_id"]
    created: dict[str, str] = json.loads(ledger.read_text()) if ledger.exists() else {}
    if "pool" in created:
        print("ledger already records a pool; run --cleanup first", file=sys.stderr)
        return 2
    _, _, body = call(
        token,
        "POST",
        f"{API}/workspaces/{seg(workspace)}/spark/pools",
        {
            "name": NAME,
            "nodeFamily": "MemoryOptimized",
            "nodeSize": "Small",
            "autoScale": {"enabled": True, "minNodeCount": 1, "maxNodeCount": 2},
            "dynamicExecutorAllocation": {
                "enabled": True,
                "minExecutors": 1,
                "maxExecutors": 1,
            },
        },
    )
    pool_id = (body or {}).get("id")
    if not pool_id:
        print("pool id missing from response", file=sys.stderr)
        return 1
    created["pool"] = pool_id
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(json.dumps(created), encoding="utf-8")
    print(f"created pool {pool_id}")
    notebook = scope.get("notebook_id")
    if notebook:
        _, headers, _ = call(
            token,
            "POST",
            f"{API}/workspaces/{seg(workspace)}/notebooks/{seg(notebook)}/jobs/execute/instances?jobType=RunNotebook",
            None,
        )
        location = headers.get("Location")
        outcome = wait_for_job(token, location) if location else "NoLocation"
        print(f"notebook job: {outcome}")
        if outcome != "Completed":
            print(
                "job not completed; run --execute --cleanup to remove created resources",
                file=sys.stderr,
            )
            return 1
    return 0


def cleanup(scope: dict[str, Any], ledger: Path) -> int:
    """Delete only the resource ids recorded in the ledger."""
    if not ledger.exists():
        print("ledger not found; nothing to clean up")
        return 0
    token = _token()
    created: dict[str, str] = json.loads(ledger.read_text())
    pool_id = created.get("pool")
    if pool_id:
        call(
            token,
            "DELETE",
            f"{API}/workspaces/{seg(scope['workspace_id'])}/spark/pools/{seg(pool_id)}",
            None,
        )
        print(f"deleted pool {pool_id}")
    ledger.unlink()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--execute", action="store_true", help="really call Fabric (needs --scope-file)"
    )
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="with --execute: delete ledger-recorded ids",
    )
    parser.add_argument("--scope-file", type=Path)
    parser.add_argument(
        "--ledger",
        type=Path,
        default=Path("temp/spark-runtime-compute-performance-ledger.json"),
    )
    args = parser.parse_args()

    if not args.execute:
        print("DRY RUN: not executed in Fabric; no network calls are made.")
        for op in planned_ops("<workspace-id>", "<notebook-id>"):
            print(f"  {op.step}: {op.method} {API}{op.path}")
            if op.body:
                print(f"      body: {json.dumps(op.body)}")
            print(f"      doc: {op.doc}")
        print("Portal steps (no documented API):")
        for number, step in enumerate(PORTAL_STEPS, 1):
            print(f"  {number}. {step}")
        print(
            f"Cost bound: scope budget must be <= {MAX_BUDGET_USD} USD; poll cap {MAX_POLLS} x {POLL_SECONDS}s."
        )
        return 0
    if args.scope_file is None:
        print(
            "--execute requires --scope-file (approved workspace, capacity, budget)",
            file=sys.stderr,
        )
        return 2
    scope = load_scope(args.scope_file)
    return cleanup(scope, args.ledger) if args.cleanup else execute(scope, args.ledger)


if __name__ == "__main__":
    raise SystemExit(main())
