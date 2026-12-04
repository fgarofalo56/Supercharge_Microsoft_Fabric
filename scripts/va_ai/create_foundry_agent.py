#!/usr/bin/env python3
"""Create or update the Foundry agent ``va-benefits-assistant``.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

The agent uses the Azure AI Search tool bound to the ``va-benefits-policy``
index and, optionally (``--fabric-iq WORKSPACE_ID DATA_AGENT_ID``), the published
claims data agent through the Fabric IQ tool. (The older ``fabric_dataagent_preview``
tool was retired on 2026-11-06; Fabric IQ replaces it.) The Fabric IQ connection uses
the caller's own Entra identity, so each user needs read access to the data agent.
Plain REST + Entra tokens (no SDK dependency):

* Agent versions: ``POST {FOUNDRY_PROJECT_ENDPOINT}/agents/{name}/versions``
  (token scope ``https://ai.azure.com/.default``).
* Project connection to Azure AI Search (AAD auth) is created through ARM if it
  does not exist (token scope ``https://management.azure.com/.default``).

Environment::

    FOUNDRY_PROJECT_ENDPOINT   https://<account>.services.ai.azure.com/api/projects/<project>
    SEARCH_ENDPOINT, SEARCH_INDEX (default va-benefits-policy)
    AOAI_CHAT_DEPLOYMENT       (default gpt-5.2-chat)
    AZURE_SUBSCRIPTION_ID, FOUNDRY_RESOURCE_GROUP   (only if the connection must be
                               created; falls back to ``az account show`` / required)
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from typing import Any
from urllib.parse import urlparse

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

AGENT_NAME = "va-benefits-assistant"
DEFAULT_INDEX = "va-benefits-policy"
DEFAULT_CHAT = "gpt-5.2-chat"
DEFAULT_CONNECTION = "va-search-connection"
AGENT_API = "v1"
ARM_API = "2025-06-01"
AGENT_SCOPE = "https://ai.azure.com/.default"
ARM_SCOPE = "https://management.azure.com/.default"
ARM_PREVIEW_API = "2025-10-01-preview"  # RemoteTool connections need the preview API
FABRIC_API_HOST = "api.fabric.microsoft.com"
FABRIC_IQ_AUDIENCE = "https://analysis.windows.net/powerbi/api"
FABRIC_IQ_CONNECTION = "va-claims-fabric-iq"
FABRIC_IQ_LABEL = "va_claims_data"
DISCLAIMER = (
    "Demo built with synthetic data. Not an official U.S. Department of "
    "Veterans Affairs system and not endorsed by VA."
)

INSTRUCTIONS = f"""You are the VA benefits assistant for a synthetic demo.
{DISCLAIMER}
Begin every first answer in a conversation with that disclaimer sentence.

Rules:
- Answer only from retrieved policy text or the data tool; if the answer is not
  there, say you don't know and suggest contacting a (fictional) benefits advisor.
- Cite sources with document titles (for example: Source: "Sample Guide: Disability
  Compensation Overview") for every policy statement.
- For claim counts, pending claims, backlog or processing-center questions, use the
  va_claims_data tool (the synthetic claims backlog data agent), not the policy index.
- When a number comes from the data tool, say it came from the claims data.
- All content is invented sample material; never present it as real VA policy,
  and never ask for or repeat personal information."""


def parse_project_endpoint(endpoint: str) -> tuple[str, str]:
    """Return ``(account, project)`` from a Foundry project endpoint."""
    parsed = urlparse(endpoint)
    account = (parsed.hostname or "").split(".")[0]
    parts = [p for p in parsed.path.split("/") if p]
    if not account or len(parts) < 3 or parts[-2] != "projects":
        raise ValueError(f"unexpected Foundry project endpoint: {endpoint}")
    return account, parts[-1]


def build_search_tool(connection_id: str, index_name: str) -> dict[str, Any]:
    return {
        "type": "azure_ai_search",
        "azure_ai_search": {
            "indexes": [
                {
                    "project_connection_id": connection_id,
                    "index_name": index_name,
                    "query_type": "vector_semantic_hybrid",
                    "top_k": 5,
                }
            ]
        },
    }


def fabric_iq_server_url(workspace_id: str, data_agent_id: str) -> str:
    """MCP endpoint of a published Fabric data agent (Fabric IQ tool target)."""
    return (
        f"https://{FABRIC_API_HOST}/v1/mcp/workspaces/{workspace_id}"
        f"/dataagents/{data_agent_id}/agent"
    )


def build_fabric_iq_tool(connection_id: str, server_url: str) -> dict[str, Any]:
    """Fabric IQ tool (replaces the retired ``fabric_dataagent_preview`` tool)."""
    return {
        "type": "fabric_iq_preview",
        "project_connection_id": connection_id,
        "server_label": FABRIC_IQ_LABEL,
        "server_url": server_url,
        # Read-only NL-to-SQL over the caller's own access; without this every call
        # stops at an mcp_approval_request and the agent returns no answer.
        "require_approval": "never",
    }


def build_agent_body(
    model: str,
    search_conn_id: str,
    index: str,
    fabric: tuple[str, str] | None = None,
) -> dict[str, Any]:
    """``fabric`` is ``(project_connection_id, server_url)`` of the claims data agent."""
    tools = [build_search_tool(search_conn_id, index)]
    if fabric:
        tools.append(build_fabric_iq_tool(*fabric))
    return {
        "description": "Synthetic VA benefits assistant (demo).",
        "definition": {
            "kind": "prompt",
            "model": model,
            "instructions": INSTRUCTIONS,
            "tools": tools,
        },
    }


def _token(scope: str) -> str:
    from azure.identity import DefaultAzureCredential

    cred = DefaultAzureCredential(exclude_interactive_browser_credential=True)
    return cred.get_token(scope).token


ALLOWED_HOST_SUFFIXES = (
    ".services.ai.azure.com",
    ".cognitiveservices.azure.com",
    ".search.windows.net",
    "management.azure.com",
)


def _checked_url(url: str) -> str:
    """Only HTTPS calls to Azure AI / Search / ARM hosts are allowed (SSRF guard)."""
    from urllib.parse import urlparse

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not host.endswith(ALLOWED_HOST_SUFFIXES):
        raise SystemExit(f"refusing non-Azure endpoint: {parsed.scheme}://{host}")
    return url


def _call(method: str, url: str, token: str, **kw: Any) -> Any:
    import requests

    url = _checked_url(url)
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    resp = requests.request(method, url, headers=headers, timeout=120, **kw)
    if resp.status_code == 404 and method == "GET":
        return None
    if resp.status_code >= 400:
        raise RuntimeError(
            f"{method} {url.split('?')[0]} -> {resp.status_code}: {resp.text[:600]}"
        )
    return resp.json() if resp.text else {}


def _az(*args: str) -> str:
    out = subprocess.run(
        ["az", *args, "-o", "tsv"],
        capture_output=True,
        text=True,
        check=True,
        shell=(os.name == "nt"),
    )
    return out.stdout.strip()


def _arm_connection_url(
    account: str, project: str, name: str, api: str = ARM_API
) -> str:
    sub = os.environ.get("AZURE_SUBSCRIPTION_ID") or _az(
        "account", "show", "--query", "id"
    )
    rg = os.environ.get("FOUNDRY_RESOURCE_GROUP")
    if not rg:
        raise SystemExit("Set FOUNDRY_RESOURCE_GROUP to create the project connection")
    return (
        f"https://management.azure.com/subscriptions/{sub}/resourceGroups/{rg}"
        f"/providers/Microsoft.CognitiveServices/accounts/{account}/projects/{project}"
        f"/connections/{name}?api-version={api}"
    )


def ensure_search_connection(
    project_endpoint: str, name: str, search_endpoint: str, agent_token: str
) -> str:
    """Return the connection resource id, creating an AAD connection if missing."""
    existing = _call(
        "GET",
        f"{project_endpoint}/connections/{name}?api-version={AGENT_API}",
        agent_token,
    )
    if existing and existing.get("id"):
        print(f"connection {name}: exists")
        return existing["id"]
    account, project = parse_project_endpoint(project_endpoint)
    url = _arm_connection_url(account, project, name)
    body = {
        "properties": {
            "category": "CognitiveSearch",
            "target": search_endpoint.rstrip("/"),
            "authType": "AAD",
        }
    }
    created = _call("PUT", url, _token(ARM_SCOPE), json=body)
    print(f"connection {name}: created")
    return created["id"]


def fabric_iq_connection_body(server_url: str) -> dict[str, Any]:
    """RemoteTool connection that calls the data agent as the signed-in user (OBO)."""
    host = (urlparse(server_url).hostname or "").lower()
    if urlparse(server_url).scheme != "https" or host != FABRIC_API_HOST:
        raise SystemExit(f"Fabric IQ server must be https://{FABRIC_API_HOST}/...")
    return {
        "properties": {
            "category": "RemoteTool",
            "authType": "UserEntraToken",
            "target": server_url,
            "audience": FABRIC_IQ_AUDIENCE,
            "isSharedToAll": False,
        }
    }


def ensure_fabric_iq_connection(
    project_endpoint: str, name: str, server_url: str
) -> str:
    """Create or update the Fabric IQ project connection; return its resource id."""
    account, project = parse_project_endpoint(project_endpoint)
    url = _arm_connection_url(account, project, name, ARM_PREVIEW_API)
    res = _call(
        "PUT", url, _token(ARM_SCOPE), json=fabric_iq_connection_body(server_url)
    )
    print(f"connection {name}: ready (Fabric IQ, user identity)")
    return res["id"]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument(
        "--fabric-iq",
        nargs=2,
        metavar=("WORKSPACE_ID", "DATA_AGENT_ID"),
        help="attach the published claims data agent through the Fabric IQ tool",
    )
    ap.add_argument("--fabric-iq-connection", default=FABRIC_IQ_CONNECTION)
    ap.add_argument("--search-connection", default=DEFAULT_CONNECTION)
    ap.add_argument(
        "--dry-run", action="store_true", help="print the agent JSON; no network"
    )
    args = ap.parse_args(argv)

    index = os.environ.get("SEARCH_INDEX", DEFAULT_INDEX)
    model = os.environ.get("AOAI_CHAT_DEPLOYMENT", DEFAULT_CHAT)

    server_url = fabric_iq_server_url(*args.fabric_iq) if args.fabric_iq else None
    if args.dry_run:
        body = build_agent_body(
            model,
            "<search-connection-id>",
            index,
            ("<fabric-iq-connection-id>", server_url) if server_url else None,
        )
        print(json.dumps(body, indent=2))
        return 0

    project = os.environ.get("FOUNDRY_PROJECT_ENDPOINT", "").rstrip("/")
    search = os.environ.get("SEARCH_ENDPOINT", "")
    if not project or not search:
        raise SystemExit("Set FOUNDRY_PROJECT_ENDPOINT and SEARCH_ENDPOINT")

    tok = _token(AGENT_SCOPE)
    search_id = ensure_search_connection(project, args.search_connection, search, tok)
    fabric = (
        (
            ensure_fabric_iq_connection(project, args.fabric_iq_connection, server_url),
            server_url,
        )
        if server_url
        else None
    )
    body = build_agent_body(model, search_id, index, fabric)
    res = _call(
        "POST",
        f"{project}/agents/{AGENT_NAME}/versions?api-version={AGENT_API}",
        tok,
        json=body,
    )
    print(f"agent {res.get('name', AGENT_NAME)} version {res.get('version')}: ready")
    print("tools: azure_ai_search" + (" + fabric_iq_preview" if fabric else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
