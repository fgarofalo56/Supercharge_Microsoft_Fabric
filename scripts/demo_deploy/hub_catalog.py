"""Generate the demo-hub catalog from the deployed-state record.

Only workspaces recorded in state are emitted (an allow-list); the workspace
listing is never swept by name. Prints counts only, never IDs.
"""

from __future__ import annotations

import base64
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import fabric as f

if TYPE_CHECKING:
    from .state import DeployState

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = REPO_ROOT / "demo-hub" / "src" / "data" / "demo-catalog.json"
SKIP_TYPES = {"SQLEndpoint"}

ROUTE = {
    "DataAgent": "aiskills",
    "DataPipeline": "pipelines",
    "Environment": "sparkenvironments",
    "Eventhouse": "eventhouses",
    "Eventstream": "eventstreams",
    "KQLDatabase": "databases",
    "KQLDashboard": "kustodashboards",
    "KQLQueryset": "queryworkbenches",
    "Lakehouse": "lakehouses",
    "Notebook": "synapsenotebooks",
    "Ontology": "ontologies",
    "Report": "reports",
    "SemanticModel": "datasets",
    "SparkJobDefinition": "sparkjobdefinitions",
    "SQLDatabase": "sqldatabases",
    "VariableLibrary": "variablelibraries",
    "Warehouse": "warehouses",
    "Reflex": "reflexes",
    "MLExperiment": "mlexperiments",
    "MLModel": "mlmodels",
    "GraphModel": "graphmodels",
    "UserDataFunction": "userdatafunctions",
    "CopyJob": "copyjobs",
    "Dataflow": "dataflows",
}


def link(
    tenant: str, ws: str, typ: str | None = None, iid: str | None = None
) -> str | None:
    """Deep link to a workspace (no ``typ``) or an item; None for unrouted types."""
    base = f"https://app.fabric.microsoft.com/groups/{ws}"
    tail = f"ctid={tenant}&experience=fabric-developer"
    if not typ:
        return f"{base}/list?{tail}"
    route = ROUTE.get(typ)
    if not route:
        return None
    return f"{base}/{route}/{iid}?{tail}"


def tenant_from_token(tok: str) -> str:
    """``tid`` claim of a JWT (base64url payload, no signature check)."""
    payload = tok.split(".")[1]
    payload += "=" * (-len(payload) % 4)
    claims = json.loads(base64.urlsafe_b64decode(payload))
    return str(claims["tid"])


def build_catalog(state: DeployState) -> dict[str, Any]:
    tenant = tenant_from_token(f.token())
    out: list[dict[str, Any]] = []
    for name, rec in sorted(state.workspaces.items()):
        ws_id = rec["id"]
        status, _, _ = f.call("GET", f"workspaces/{ws_id}")
        if status == 404:
            print(
                f"warning: workspace '{name}' is in state but gone live; omitted",
                file=sys.stderr,
            )
            continue
        live = f.items(ws_id)
        items = [
            {
                "type": it["type"],
                "name": it["displayName"],
                "id": it["id"],
                "url": link(tenant, ws_id, it["type"], it["id"]),
            }
            for it in live
            if it.get("type") not in SKIP_TYPES
        ]
        items.sort(key=lambda i: (i["type"], i["name"]))
        out.append(
            {
                "name": name,
                "id": ws_id,
                "url": link(tenant, ws_id),
                "description": rec.get("description", ""),
                "kind": rec["kind"],
                "jumpstart": rec.get("jumpstart"),
                "items": items,
            }
        )
    return {"tenant": tenant, "prefix": state.prefix, "workspaces": out}


def write_catalog(state: DeployState, out: Path = DEFAULT_OUT) -> int:
    catalog = build_catalog(state)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    n_items = sum(len(w["items"]) for w in catalog["workspaces"])
    print(f"catalog: {len(catalog['workspaces'])} workspaces, {n_items} items -> {out}")
    return 0
