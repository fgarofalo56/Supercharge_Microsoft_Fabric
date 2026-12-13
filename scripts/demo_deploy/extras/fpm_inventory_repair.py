"""Publish the items the fpm-fabric-inventory Jumpstart install left out.

The install of ``fpm-fabric-inventory`` (fabric-platform-monitoring v0.2.3) stops
when the "Platform Monitoring" KQL dashboard fails to publish, so the dashboard
and the three refresh pipelines are missing from the workspace. Both carry the
source repo's *logical* ids:

- each pipeline's ``notebookId`` is the logical id of its extractor notebook, and
  its ``workspaceId`` is all zeros;
- the dashboard's "Platform Inventory" data source holds the KQL database's
  logical id with an empty cluster URI, and its "Activity Events" data source
  points at the upstream author's workspace.

This script rewrites those ids to the deployed items' real ids (resolved by name
in this tenant) and creates the four items. The "Activity Events" source is
pointed at the ``fpm-activity-events`` Jumpstart's KQL database when that
workspace exists; otherwise that source and the tiles that use it are dropped.

It also fixes three faults that leave tiles empty once the data is loaded:

- four tiles query ``database("Activity Events")`` from the Platform Inventory
  database, which fails when the two Jumpstarts have separate Eventhouses. The
  reference gets an explicit ``cluster()``;
- the time range defaults to one hour, which is empty between daily loads. It
  becomes seven days;
- "Monitoring Extraction Inventory" ingests tenant settings and apps by column
  position, and semantic-link-labs has since added columns to both, so
  ``scanTime`` lands as null and the ``TenantSettings`` and ``Apps`` tables stay
  empty. The deployed notebook is patched to select the tables' columns by name.

Existing pipelines are left alone so that a rerun can't disturb their schedules.

Dry run by default: prints what it would create. ``--apply`` calls Fabric.
Runs from a laptop with ``az login`` (tenant Private Link blocks this from Spark)::

    python -m scripts.demo_deploy.extras.fpm_inventory_repair            # dry run
    python -m scripts.demo_deploy.extras.fpm_inventory_repair --apply

No tenant, workspace or item id is stored here; everything is resolved by name.
"""

from __future__ import annotations

import argparse
import base64
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from .. import fabric as f

REPO = "https://github.com/ecotte/fabric-platform-monitoring.git"
TAG = "v0.2.3"
SOLUTION = "fabric-inventory/src/fabric-platform-monitoring"
INVENTORY_WS = "JS - Fabric Platform Monitoring - Fabric Inventory"
ACTIVITY_WS = "JS - Fabric Platform Monitoring - Activity Events"
INVENTORY_DB = "Platform Inventory"
ACTIVITY_DB = "Activity Events"
DASHBOARD = "Platform Monitoring"
PIPELINES = ("Refresh Inventory", "Refresh Refreshables", "Refresh Scanner API")
ZERO_GUID = "00000000-0000-0000-0000-000000000000"
ACTIVITY_REF = f'database("{ACTIVITY_DB}")'
# Seven days. The dashboard schema doesn't enumerate its units; upstream uses "hours".
TIME_RANGE = {"kind": "dynamic", "count": 168, "unit": "hours"}
INVENTORY_NOTEBOOK = "Monitoring Extraction Inventory"
# Library calls whose result is ingested by position, with the column order of the
# target history table, less scanTime (the notebook appends it later).
POSITIONAL_CALLS = {
    "df = labs.admin.list_tenant_settings()": [
        "Setting Name",
        "Title",
        "Enabled",
        "Can Specify Security Groups",
        "Tenant Setting Group",
        "Enabled Security Groups",
    ],
    "df_temp = labs.admin.list_apps(top=5000, skip=skip)": [
        "App Name",
        "App Id",
        "Description",
        "Published By",
        "Last Update",
    ],
}


# ------------------------------------------------------------------ pure rewrites
def logical_id(item_dir: Path) -> str:
    """The ``config.logicalId`` of a Fabric git-format item folder."""
    platform = json.loads((item_dir / ".platform").read_text(encoding="utf-8-sig"))
    return str(platform["config"]["logicalId"])


def rewrite_pipeline(content: str, id_map: dict[str, str], workspace_id: str) -> str:
    """Swap logical ids for real item ids and the zero workspace for ``workspace_id``."""
    for logical, real in id_map.items():
        content = content.replace(logical, real)
    return content.replace(ZERO_GUID, workspace_id)


def patch_inventory_notebook(content: str) -> str | None:
    """Select the ingested columns by name. None when already patched."""
    out = content
    for call, columns in POSITIONAL_CALLS.items():
        patched = f"{call}[{columns!r}]"
        if patched in out:
            continue
        if out.count(call) != 1:
            raise ValueError(f"expected one {call!r} in {INVENTORY_NOTEBOOK!r}")
        out = out.replace(call, patched)
    return out if out != content else None


def rewrite_dashboard(
    dash: dict[str, Any],
    inventory: dict[str, str],
    activity: dict[str, str] | None,
) -> tuple[dict[str, Any], list[str]]:
    """Bind the dashboard's data sources to real KQL databases.

    ``inventory`` and ``activity`` are ``{"clusterUri", "database", "workspace"}``.
    When ``activity`` is None the "Activity Events" source is removed, with every
    query that reads that database (directly or by cross-database reference) and
    the tiles that render them. Returns the new dashboard and the titles of any
    dropped tiles.
    """
    out = copy.deepcopy(dash)
    bindings = {INVENTORY_DB: inventory, ACTIVITY_DB: activity}
    dropped_sources: set[str] = set()
    kept_sources = []
    for src in out.get("dataSources", []):
        target = bindings.get(src.get("name", ""), "unknown")
        if target == "unknown":
            kept_sources.append(src)
        elif target is None:
            dropped_sources.add(src["id"])
        else:
            src.update(target)
            kept_sources.append(src)
    out["dataSources"] = kept_sources

    for param in out.get("parameters", []):
        if param.get("kind") == "duration":
            param["defaultValue"] = dict(TIME_RANGE)
    if activity:
        remote = f'cluster("{activity["clusterUri"]}").{ACTIVITY_REF}'
        for query in out.get("queries", []):
            query["text"] = query["text"].replace(ACTIVITY_REF, remote)

    dropped_titles: list[str] = []
    if dropped_sources:
        dropped_queries = {
            q["id"]
            for q in out.get("queries", [])
            if q.get("dataSource", {}).get("dataSourceId") in dropped_sources
            or ACTIVITY_REF in q["text"]
        }
        out["queries"] = [
            q for q in out.get("queries", []) if q["id"] not in dropped_queries
        ]
        kept_tiles = []
        for tile in out.get("tiles", []):
            if tile.get("queryRef", {}).get("queryId") in dropped_queries:
                dropped_titles.append(str(tile.get("title", tile.get("id"))))
            else:
                kept_tiles.append(tile)
        out["tiles"] = kept_tiles
    return out, dropped_titles


# --------------------------------------------------------------------- tenant I/O
def clone_source(dest: Path) -> Path:
    subprocess.run(
        [
            "git",
            "-c",
            "core.longpaths=true",
            "clone",
            "-q",
            "--depth",
            "1",
            "--branch",
            TAG,
            REPO,
            str(dest),
        ],
        check=True,
    )
    return dest / SOLUTION


def kql_binding(ws: str, db_name: str) -> dict[str, str] | None:
    db = f.find(ws, db_name, "KQLDatabase")
    if not db:
        return None
    status, _, res = f.call("GET", f"workspaces/{ws}/kqlDatabases/{db}")
    if status != 200:
        raise RuntimeError(f"read KQL database {db_name}: HTTP {status} {res}")
    return {
        "clusterUri": res["properties"]["queryServiceUri"],
        "database": db,
        "workspace": ws,
    }


def notebook_patch(ws: str) -> dict[str, Any] | None:
    """The patched definition of the deployed Inventory notebook, if it needs one."""
    item = f.find(ws, INVENTORY_NOTEBOOK, "Notebook")
    res = f.lro(
        "POST",
        f"workspaces/{ws}/items/{item}/getDefinition?format=fabricGitSource",
        label=f"read {INVENTORY_NOTEBOOK}",
    )
    for p in res["definition"]["parts"]:
        if p["path"] == "notebook-content.py":
            source = base64.b64decode(p["payload"]).decode("utf-8")
            patched = patch_inventory_notebook(source)
            if patched is None:
                return None
            return {
                "format": "fabricGitSource",
                "parts": [f.part("notebook-content.py", patched)],
            }
    raise RuntimeError(f"{INVENTORY_NOTEBOOK!r} has no notebook-content.py part")


def plan(src: Path) -> dict[str, Any]:
    """Resolve every id and build the item definitions (no writes)."""
    ws = f.find_workspace(INVENTORY_WS)
    if not ws:
        raise SystemExit(f"workspace not found: {INVENTORY_WS!r}")
    inventory = kql_binding(ws, INVENTORY_DB)
    if not inventory:
        raise SystemExit(f"KQL database {INVENTORY_DB!r} not found in {INVENTORY_WS!r}")
    activity_ws = f.find_workspace(ACTIVITY_WS)
    activity = kql_binding(activity_ws, ACTIVITY_DB) if activity_ws else None

    id_map: dict[str, str] = {}
    for nb_dir in (src / "extractors").glob("*.Notebook"):
        name = nb_dir.name.removesuffix(".Notebook")
        real = f.find(ws, name, "Notebook")
        if not real:
            raise SystemExit(f"notebook {name!r} not found in {INVENTORY_WS!r}")
        id_map[logical_id(nb_dir)] = real

    pipelines = {}
    for name in PIPELINES:
        raw = (
            src / "extractors" / f"{name}.DataPipeline" / "pipeline-content.json"
        ).read_text(encoding="utf-8-sig")
        pipelines[name] = rewrite_pipeline(raw, id_map, ws)

    dash_raw = json.loads(
        (src / f"{DASHBOARD}.KQLDashboard" / "RealTimeDashboard.json").read_text(
            encoding="utf-8-sig"
        )
    )
    dashboard, dropped = rewrite_dashboard(dash_raw, inventory, activity)
    return {
        "ws": ws,
        "pipelines": pipelines,
        "dashboard": dashboard,
        "dropped": dropped,
        "activity": bool(activity),
        "notebook": notebook_patch(ws),
        "existing": {n for n in PIPELINES if f.find(ws, n, "DataPipeline")},
    }


def apply(p: dict[str, Any]) -> None:
    ws = p["ws"]
    if p["notebook"]:
        f.ensure_item(ws, INVENTORY_NOTEBOOK, "Notebook", p["notebook"])
        print(f"  notebook {INVENTORY_NOTEBOOK!r}: columns patched")
    for name, content in p["pipelines"].items():
        if name in p["existing"]:
            print(f"  pipeline {name!r}: exists, left as is")
            continue
        f.ensure_item(
            ws,
            name,
            "DataPipeline",
            {"parts": [f.part("pipeline-content.json", content)]},
        )
        print(
            f"  pipeline {name!r}: published (schedule left off; enable it in the portal)"
        )
    f.ensure_item(
        ws,
        DASHBOARD,
        "KQLDashboard",
        {"parts": [f.part("RealTimeDashboard.json", json.dumps(p["dashboard"]))]},
    )
    print(f"  KQL dashboard {DASHBOARD!r}: published")


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--apply", action="store_true", help="create the items (default: dry run)"
    )
    ap.add_argument(
        "--source",
        type=Path,
        help="an existing checkout of fabric-platform-monitoring (default: clone the tag)",
    )
    args = ap.parse_args(argv)

    with tempfile.TemporaryDirectory() as tmp:
        src = args.source / SOLUTION if args.source else clone_source(Path(tmp) / "fpm")
        p = plan(src)
        print(f"workspace {INVENTORY_WS!r}: resolved")
        new = [n for n in p["pipelines"] if n not in p["existing"]]
        print(f"  pipelines to publish: {', '.join(new) or 'none, all exist'}")
        state = "to patch" if p["notebook"] else "already patched"
        print(f"  notebook {INVENTORY_NOTEBOOK!r}: {state}")
        print(f"  dashboard {DASHBOARD!r}: {len(p['dashboard']['tiles'])} tiles")
        if p["activity"]:
            print(f"  'Activity Events' tiles bound to {ACTIVITY_WS!r}")
        else:
            print(f"  {ACTIVITY_WS!r} not found: dropped tiles {p['dropped']}")
        if not args.apply:
            print("dry run: nothing sent. Re-run with --apply.")
            return 0
        apply(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
