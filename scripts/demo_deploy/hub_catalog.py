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


def _label_names(local: Any) -> dict[str, str]:
    """Label id -> display name, from the operator's local config (ids stay local)."""
    return {str(v): str(k) for k, v in local.label_ids.items() if v}


def governance_for(
    ws_name: str,
    ws_id: str,
    live: list[dict[str, Any]],
    manifests: list[Any],
    prefix: str,
    label_names: dict[str, str],
) -> dict[str, Any] | None:
    """Governance read back live for the one use case that owns this workspace.

    Returns ``None`` (the catalog then has no ``governance`` key) when the
    workspace maps to no single manifest, or when nothing governance-shaped is
    found on its items. Only display names are returned, never ids. Tags come
    from the live items; the label is the live label of the report/model items,
    named through the local label-id config (an unmapped id gives ``None``).
    ``shareable`` is true only when the manifest asks for it AND every labelled
    item carries the configured label: a configured flag alone never shows as
    shareable. It is ``None`` (unknown) when no label was read back at all.
    """
    from . import governance as gov  # heavy import, only when a manifest matches

    owners = [m for m in manifests if prefix + m.workspace_name == ws_name]
    if len(owners) != 1:  # none, or several demos sharing one workspace
        return None
    uc = owners[0]
    wanted = {(t.name, t.type) for t in gov.targets(uc)}
    present = [it for it in live if (it.get("displayName"), it.get("type")) in wanted]
    if not present:
        return None
    tags: list[str] = []
    for it in present:
        for name in gov._item_tags(it).values():
            if name and name not in tags:
                tags.append(name)
    cfg = gov.resolve(uc)
    non_lake = [it for it in present if it.get("type") != "Lakehouse"]
    ids = gov.read_labels(ws_id, non_lake)
    found = {i for i in ids.values() if i}
    # Every item that should carry the label must have it (and the same one): an
    # item with none, or one that could not be read, is not "labelled".
    all_labelled = bool(ids) and all(ids.values())
    label = (
        label_names.get(next(iter(found))) if all_labelled and len(found) == 1 else None
    )
    if not tags and label is None:
        return None
    shareable: bool | None
    if all_labelled and label is not None:
        shareable = bool(
            uc.governance is not None
            and uc.governance.public_shareable
            and gov.normalize_label(label) == gov.normalize_label(cfg.label)
        )
    elif found:
        shareable = (
            False  # a label was read, but not on every item / not the wanted one
        )
    else:
        shareable = None  # no label read back: unknown, the hub shows no sharing text
    return {"tags": tags, "label": label, "shareable": shareable}


def build_catalog(state: DeployState) -> dict[str, Any]:
    tenant = tenant_from_token(f.token())
    out: list[dict[str, Any]] = []
    manifests: list[Any] = []
    label_names: dict[str, str] = {}
    try:
        from . import governance as gov
        from . import manifest as mf

        manifests = mf.load_all()
        label_names = _label_names(gov.load_local())
    except Exception as exc:  # governance is optional: never fail the catalog
        print(f"note: governance not read ({type(exc).__name__})", file=sys.stderr)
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
        entry: dict[str, Any] = {
            "name": name,
            "id": ws_id,
            "url": link(tenant, ws_id),
            "description": rec.get("description", ""),
            "kind": rec["kind"],
            "jumpstart": rec.get("jumpstart"),
            "items": items,
        }
        if manifests:
            try:
                gv = governance_for(
                    name, ws_id, live, manifests, state.prefix, label_names
                )
            except Exception as exc:
                gv = None
                print(
                    f"note: governance for '{name}' not read ({type(exc).__name__})",
                    file=sys.stderr,
                )
            if gv is not None:
                entry["governance"] = gv
        out.append(entry)
    return {"tenant": tenant, "prefix": state.prefix, "workspaces": out}


def write_catalog(state: DeployState, out: Path = DEFAULT_OUT) -> int:
    catalog = build_catalog(state)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(catalog, indent=2) + "\n", encoding="utf-8")
    n_items = sum(len(w["items"]) for w in catalog["workspaces"])
    print(f"catalog: {len(catalog['workspaces'])} workspaces, {n_items} items -> {out}")
    return 0
