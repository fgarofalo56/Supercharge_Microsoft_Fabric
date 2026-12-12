"""Shared plumbing for the VA platform showcase deploy scripts.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Every script defaults to a dry run: ``Api`` prints the exact REST call and
payload it would send and returns placeholders, with no network access. Only
``--apply`` makes real Fabric calls, through the shared ``scripts.demo_deploy.fabric``
helpers (az-login tokens, never printed). Nothing here stores tenant, workspace
or item ids: everything is resolved by display name at run time.
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DISCLAIMER = (
    "Demo built with synthetic data. Not an official U.S. Department of "
    "Veterans Affairs system and not endorsed by VA."
)

WS_BENEFITS = "VA - Benefits"
WS_HEALTH_ACCESS = "VA - Health Access"
WS_HEALTH_PROGRAMS = "VA - Health Programs"
WS_MEMORIAL = "VA - Memorial"
WS_ENTERPRISE = "VA - Enterprise"
WS_AI_AGENTS = "VA - AI Agents"
GOLD_LAKEHOUSE = "lh_gold"

ALLOWED_HOSTS = (
    "api.fabric.microsoft.com",
    "api.powerbi.com",
)
ALLOWED_HOST_SUFFIXES = (".fabric.microsoft.com", ".database.windows.net")


def checked_url(url: str) -> str:
    """Only HTTPS calls to Fabric / Power BI API hosts are allowed (SSRF guard)."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    ok = host in ALLOWED_HOSTS or host.endswith(ALLOWED_HOST_SUFFIXES)
    if parsed.scheme != "https" or not ok:
        raise SystemExit(f"refusing non-Fabric endpoint: {parsed.scheme}://{host}")
    return url


def safe_path(raw: str, base: Path | None = None) -> Path:
    """CLI paths must stay under the working directory (no traversal)."""
    root = (base or Path.cwd()).resolve()
    path = (root / raw).resolve()
    if path != root and root not in path.parents:
        raise SystemExit(f"path must stay under {root}: {raw}")
    return path


def quote_sql_literal(value: str) -> str:
    """T-SQL string literal (used only for static role filters, never user input)."""
    return "'" + value.replace("'", "''") + "'"


def json_part(path: str, obj: Any) -> dict[str, str]:
    """Inline-base64 definition part holding JSON."""
    from scripts.demo_deploy import fabric as f

    return f.part(path, json.dumps(obj, indent=2))


def summarize_body(body: Any) -> Any:
    """Copy of a request body with base64 payloads shortened for printing."""
    out = copy.deepcopy(body)

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if "payload" in node and isinstance(node["payload"], str):
                node["payload"] = f"<base64 {len(node['payload'])} chars>"
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(out)
    return out


class Api:
    """Fabric REST wrapper that is a printing no-op unless ``apply`` is true."""

    def __init__(self, apply: bool) -> None:
        self.apply = apply
        self.calls: list[tuple[str, str, Any]] = []

    # ------------------------------------------------------------ logging
    def say(self, text: str = "") -> None:
        print(text)

    def step(self, title: str) -> None:
        print(f"\n== {title}")

    def manual(self, title: str, steps: list[str]) -> None:
        """Print portal steps for something the API cannot do (or is unconfirmed)."""
        print(f"\n-- MANUAL STEP: {title}")
        for i, line in enumerate(steps, 1):
            print(f"   {i}. {line}")

    # --------------------------------------------------------------- calls
    def _record(self, method: str, path: str, body: Any) -> None:
        self.calls.append((method, path, body))
        tag = "APPLY" if self.apply else "dry-run"
        print(f"[{tag}] {method} {path}")
        if body is not None:
            print(json.dumps(summarize_body(body), indent=2))

    def request(
        self, method: str, path: str, body: dict[str, Any] | None = None
    ) -> tuple[int, Any]:
        """One call. Dry run: print and return ``(0, {})``."""
        if path.startswith("http"):
            checked_url(path)
        self._record(method, path, body)
        if not self.apply:
            return 0, {}
        from scripts.demo_deploy import fabric as f

        status, _, res = f.call(method, path, body)
        return status, res

    def lro(
        self, method: str, path: str, body: dict[str, Any] | None, label: str
    ) -> Any:
        if not self.apply:
            self._record(method, path, body)
            return {}
        from scripts.demo_deploy import fabric as f

        self._record(method, path, body)
        return f.lro(method, path, body, label=label)

    # ----------------------------------------------------------- resolvers
    def workspace(self, name: str) -> str:
        if not self.apply:
            return f"<id of workspace '{name}'>"
        from scripts.demo_deploy import fabric as f

        ws = f.find_workspace(name)
        if not ws:
            raise SystemExit(f"workspace not found: {name}")
        return ws

    def find(self, ws: str, name: str, typ: str) -> str | None:
        if not self.apply:
            return f"<id of {typ} '{name}'>"
        from scripts.demo_deploy import fabric as f

        return f.find(ws, name, typ)

    def ensure_typed(
        self,
        ws: str,
        collection: str,
        typ: str,
        name: str,
        *,
        description: str = "",
        definition: dict[str, Any] | None = None,
        extra: dict[str, Any] | None = None,
    ) -> str:
        """Create (typed endpoint, LRO) or update-definition. Idempotent by name."""
        existing = self.find(ws, name, typ)
        if not self.apply:
            body: dict[str, Any] = {"displayName": name, "description": description}
            if definition:
                body["definition"] = definition
            body.update(extra or {})
            self._record("POST", f"workspaces/{ws}/{collection}", body)
            return f"<id of {typ} '{name}'>"
        from scripts.demo_deploy import fabric as f

        if existing:
            print(f"   exists: {typ} {name}")
            if definition:
                self.lro(
                    "POST",
                    f"workspaces/{ws}/{collection}/{existing}/updateDefinition",
                    {"definition": definition},
                    f"update {typ} {name}",
                )
            return existing
        body = {"displayName": name, "description": description}
        if definition:
            body["definition"] = definition
        body.update(extra or {})
        self.lro("POST", f"workspaces/{ws}/{collection}", body, f"create {typ} {name}")
        import time

        for _ in range(12):
            iid = f.find(ws, name, typ)
            if iid:
                return iid
            time.sleep(3)
        raise RuntimeError(f"{typ} {name} not found after create")
