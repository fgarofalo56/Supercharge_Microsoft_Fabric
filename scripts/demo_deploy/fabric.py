"""Fabric REST helper driven by the operator's interactive ``az login``.

Ported from the proven prior-art ``fabapi.py``. No secrets: tokens come from
``az account get-access-token`` and are never printed. No tenant or capacity
IDs live in code; callers read them from the environment.
"""

from __future__ import annotations

import base64
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from .state import ci_mask

API = "https://api.fabric.microsoft.com/v1/"
PBI_API = "https://api.powerbi.com/v1.0/myorg/"

RES_FABRIC = "https://api.fabric.microsoft.com"
RES_STORAGE = "https://storage.azure.com/"
RES_SQL = "https://database.windows.net/"
RES_PBI = "https://analysis.windows.net/powerbi/api"

_tokens: dict[str, tuple[str, float]] = {}


def az_json(args: list[str]) -> Any:
    """Run an ``az`` command and parse its JSON output.

    On failure only the Entra ``AADSTS`` codes from stderr are surfaced, never the
    raw stderr (it can carry tenant/app ids into a public CI log).
    """
    exe = shutil.which("az") or "az"
    res = subprocess.run(
        [exe, *args, "-o", "json"], capture_output=True, text=True, check=False
    )
    if res.returncode != 0:
        codes = sorted(set(re.findall(r"AADSTS\d+", res.stderr or "")))
        raise RuntimeError(
            f"az {args[0]} {args[1] if len(args) > 1 else ''} failed "
            f"(exit {res.returncode}{', ' + ', '.join(codes) if codes else ''})"
        )
    out = res.stdout
    return json.loads(out) if out.strip() else {}


# ------------------------------------------------------- GitHub OIDC refresh
# azure/login signs az in with GitHub's OIDC id token as a client assertion, and
# that assertion is valid for minutes. Once it expires az cannot get a token for
# a new resource (or refresh one), so a long `hub up` failed mid-run. In Actions,
# re-login with a fresh id token before fetching tokens. Needs `id-token: write`
# and AZURE_CLIENT_ID / AZURE_TENANT_ID in the step env.
_OIDC_REFRESH_EVERY = 240.0
_oidc_login_at = 0.0


def _oidc_available() -> bool:
    env = os.environ
    return env.get("GITHUB_ACTIONS") == "true" and all(
        env.get(k)
        for k in (
            "ACTIONS_ID_TOKEN_REQUEST_URL",
            "ACTIONS_ID_TOKEN_REQUEST_TOKEN",
            "AZURE_CLIENT_ID",
            "AZURE_TENANT_ID",
        )
    )


def refresh_oidc_login(force: bool = False) -> bool:
    """Re-run ``az login`` with a fresh GitHub OIDC token; no-op outside Actions.

    Returns whether a login is in place. The id token is a credential: it is
    masked and passed only to ``az``, never printed.
    """
    global _oidc_login_at
    if not _oidc_available():
        return False
    if not force and time.time() - _oidc_login_at < _OIDC_REFRESH_EVERY:
        return True
    env = os.environ
    req = urllib.request.Request(
        env["ACTIONS_ID_TOKEN_REQUEST_URL"]
        + "&audience="
        + urllib.parse.quote("api://AzureADTokenExchange", safe=""),
        headers={"Authorization": "Bearer " + env["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        id_token = str(json.loads(resp.read().decode())["value"])
    ci_mask(id_token)
    exe = shutil.which("az") or "az"
    res = subprocess.run(
        [
            exe,
            "login",
            "--service-principal",
            "--username",
            env["AZURE_CLIENT_ID"],
            "--tenant",
            env["AZURE_TENANT_ID"],
            "--federated-token",
            id_token,
            "--allow-no-subscriptions",
            "-o",
            "none",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if res.returncode != 0:
        codes = sorted(set(re.findall(r"AADSTS\d+", res.stderr or "")))
        raise RuntimeError(f"az OIDC re-login failed ({', '.join(codes) or 'no code'})")
    _oidc_login_at = time.time()
    return True


def token(resource: str = RES_FABRIC) -> str:
    """Return a cached access token for ``resource`` (refreshed 5 min early)."""
    cached = _tokens.get(resource)
    if cached and cached[1] > time.time() + 300:
        return cached[0]
    refresh_oidc_login()
    try:
        data = az_json(["account", "get-access-token", "--resource", resource])
    except RuntimeError:
        if not refresh_oidc_login(force=True):
            raise
        data = az_json(["account", "get-access-token", "--resource", resource])
    expires = float(data.get("expires_on", time.time() + 3000))
    _tokens[resource] = (data["accessToken"], expires)
    return str(data["accessToken"])


def _request(
    method: str,
    url: str,
    body: Any,
    resource: str,
    timeout: int,
) -> tuple[int, dict[str, str], str]:
    data: bytes | None
    if body is None:
        data = b"{}" if method == "POST" else None
    else:
        data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token(resource))
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read().decode()
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers), err.read().decode()


def call(
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
    *,
    resource: str = RES_FABRIC,
    timeout: int = 120,
) -> tuple[int, dict[str, str], Any]:
    """Call the Fabric API. Returns (status, headers, parsed-json-or-text)."""
    url = path if path.startswith("http") else API + path
    status, headers, text = _request(method, url, body, resource, timeout)
    try:
        parsed: Any = json.loads(text) if text.strip() else {}
    except ValueError:
        parsed = text
    return status, headers, parsed


def _hdr(headers: dict[str, str], name: str) -> str | None:
    for key, value in headers.items():
        if key.lower() == name.lower():
            return value
    return None


def poll_lro(location: str, label: str, retry_after: int = 3) -> Any:
    """Poll an LRO ``Location`` URL, then fetch ``/result`` when it succeeds."""
    for _ in range(240):
        time.sleep(retry_after)
        _, _, op = call("GET", location)
        status = op.get("status") if isinstance(op, dict) else None
        if status == "Succeeded":
            code, _, out = call("GET", location.rstrip("/") + "/result")
            return out if code == 200 else op
        if status in ("Failed", "Cancelled"):
            raise RuntimeError(f"{label}: {status} {op}")
    raise TimeoutError(label)


def lro(
    method: str, path: str, body: dict[str, Any] | None = None, label: str = ""
) -> Any:
    """Call and follow a long-running operation (202 + Location) to its result."""
    status, headers, res = call(method, path, body)
    if status in (200, 201):
        return res
    if status != 202:
        raise RuntimeError(f"{label}: HTTP {status} {res}")
    location = _hdr(headers, "Location")
    if not location:
        raise RuntimeError(f"{label}: 202 without Location header")
    return poll_lro(location, label, int(_hdr(headers, "Retry-After") or 3))


def b64(value: str | bytes) -> str:
    if isinstance(value, str):
        value = value.encode("utf-8")
    return base64.b64encode(value).decode("ascii")


def part(path: str, content: str | bytes) -> dict[str, str]:
    """One inline-base64 definition part."""
    return {"path": path, "payload": b64(content), "payloadType": "InlineBase64"}


# ---------------------------------------------------------------- workspaces
def find_workspace(name: str) -> str | None:
    _, _, res = call("GET", "workspaces")
    for ws in res.get("value", []):
        if ws["displayName"] == name:
            return str(ws["id"])
    return None


def ensure_workspace(name: str, capacity_id: str) -> str:
    """Find or create the workspace and assign it to ``capacity_id``."""
    ws = find_workspace(name)
    if not ws:
        status, _, res = call("POST", "workspaces", {"displayName": name})
        if status not in (200, 201):
            raise RuntimeError(f"create workspace {name}: HTTP {status} {res}")
        ws = str(res["id"])
    ci_mask(ws)  # before any error below can echo it into a public CI log
    status, _, res = call(
        "POST", f"workspaces/{ws}/assignToCapacity", {"capacityId": capacity_id}
    )
    # 200/202 = assigned; a 4xx when already on that capacity is benign.
    if status >= 500:
        raise RuntimeError(f"assign capacity: HTTP {status} {res}")
    return ws


# --------------------------------------------------------------------- items
def items(ws: str, typ: str | None = None) -> list[dict[str, Any]]:
    query = f"workspaces/{ws}/items" + (f"?type={typ}" if typ else "")
    _, _, res = call("GET", query)
    value = res.get("value", []) if isinstance(res, dict) else []
    return list(value)


def find(ws: str, name: str, typ: str) -> str | None:
    for item in items(ws, typ):
        if item["displayName"] == name:
            return str(item["id"])
    return None


def ensure_item(
    ws: str,
    name: str,
    typ: str,
    definition: dict[str, Any] | None = None,
    description: str = "",
    update_existing: bool = True,
) -> str:
    """Create the item, or update its definition in place. Idempotent by name+type."""
    existing = find(ws, name, typ)
    if existing:
        if definition and update_existing:
            lro(
                "POST",
                f"workspaces/{ws}/items/{existing}/updateDefinition",
                {"definition": definition},
                label=f"update {typ} {name}",
            )
        return existing
    body: dict[str, Any] = {
        "displayName": name,
        "type": typ,
        "description": description,
    }
    if definition:
        body["definition"] = definition
    lro("POST", f"workspaces/{ws}/items", body, label=f"create {typ} {name}")
    for _ in range(10):
        iid = find(ws, name, typ)
        if iid:
            return iid
        time.sleep(3)
    raise RuntimeError(f"{typ} {name} not found after create")


def ensure_lakehouse(ws: str, name: str) -> str:
    """Lakehouse without schemas (the API default)."""
    return ensure_item(ws, name, "Lakehouse", update_existing=False)


def lakehouse_sql_endpoint(ws: str, lh_id: str) -> dict[str, str]:
    """Return ``{"id", "connectionString"}`` for the lakehouse SQL endpoint."""
    for _ in range(40):
        _, _, lh = call("GET", f"workspaces/{ws}/lakehouses/{lh_id}")
        props = (lh.get("properties") or {}) if isinstance(lh, dict) else {}
        sql = props.get("sqlEndpointProperties") or {}
        if sql.get("connectionString") and sql.get("id"):
            return {
                "id": str(sql["id"]),
                "connectionString": str(sql["connectionString"]),
            }
        time.sleep(15)
    raise TimeoutError("lakehouse SQL endpoint not provisioned")


def refresh_sql_metadata(ws: str, sql_endpoint_id: str) -> dict[str, str]:
    """Sync SQL endpoint metadata so new Delta tables are visible.

    Returns ``{table: status}`` (Success, Failure or NotRun); empty when the
    service gives no per-table result.
    """
    res = lro(
        "POST",
        f"workspaces/{ws}/sqlEndpoints/{sql_endpoint_id}/refreshMetadata",
        {},
        label="refresh SQL endpoint metadata",
    )
    rows = res.get("value") if isinstance(res, dict) else None
    return {
        str(r.get("tableName", "")).rsplit(".", 1)[-1]: str(r.get("status", ""))
        for r in rows or []
    }


# ---------------------------------------------------------------------- jobs
def run_job(
    ws: str, item: str, job_type: str, execution_data: dict[str, Any] | None = None
) -> str:
    body = {"executionData": execution_data} if execution_data else None
    status, headers, res = call(
        "POST", f"workspaces/{ws}/items/{item}/jobs/instances?jobType={job_type}", body
    )
    if status != 202:
        raise RuntimeError(f"run {job_type}: HTTP {status} {res}")
    location = _hdr(headers, "Location") or ""
    return location.rstrip("/").split("/")[-1]


def job_status(ws: str, item: str, job: str) -> dict[str, Any]:
    _, _, res = call("GET", f"workspaces/{ws}/items/{item}/jobs/instances/{job}")
    return res if isinstance(res, dict) else {}


def wait_job(
    ws: str, item: str, job: str, poll: int = 20, timeout: int = 4 * 3600
) -> dict[str, Any]:
    """Poll a job instance until terminal. Returns the final status document."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        doc = job_status(ws, item, job)
        if doc.get("status") in ("Completed", "Failed", "Cancelled", "Deduped"):
            return doc
        time.sleep(poll)
    raise TimeoutError(f"job {job} did not finish")


def pipeline_activity_runs(ws: str, job: str) -> list[dict[str, Any]]:
    """Per-activity status for a pipeline run."""
    fmt = "%Y-%m-%dT%H:%M:%SZ"
    after = time.strftime(fmt, time.gmtime(time.time() - 7 * 86400))
    before = time.strftime(fmt, time.gmtime(time.time() + 3600))
    _, _, res = call(
        "POST",
        f"workspaces/{ws}/datapipelines/pipelineruns/{job}/queryactivityruns",
        {"filters": [], "lastUpdatedAfter": after, "lastUpdatedBefore": before},
    )
    value = res.get("value", []) if isinstance(res, dict) else []
    return list(value)


# ----------------------------------------------------------------- Power BI
def pbi(method: str, path: str, body: dict[str, Any] | None = None) -> tuple[int, Any]:
    status, _, text = _request(method, PBI_API + path, body, RES_PBI, 300)
    try:
        return status, json.loads(text) if text.strip() else {}
    except ValueError:
        return status, text[:800]
