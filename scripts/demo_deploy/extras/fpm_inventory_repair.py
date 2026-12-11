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

Dry run by default: prints what it would create. ``--apply`` calls Fabric.
Runs from a laptop with ``az login`` (tenant Private Link blocks this from Spark)::

    python -m scripts.demo_deploy.extras.fpm_inventory_repair            # dry run
    python -m scripts.demo_deploy.extras.fpm_inventory_repair --apply

No tenant, workspace or item id is stored here; everything is resolved by name.
"""

from __future__ import annotations

import argparse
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


def rewrite_dashboard(
    dash: dict[str, Any],
    inventory: dict[str, str],
    activity: dict[str, str] | None,
) -> tuple[dict[str, Any], list[str]]:
    """Bind the dashboard's data sources to real KQL databases.

    ``inventory`` and ``activity`` are ``{"clusterUri", "database", "workspace"}``.
    When ``activity`` is None the "Activity Events" source, its queries and the
    tiles that render them are removed. Returns the new dashboard and the titles
    of any dropped tiles.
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

    dropped_titles: list[str] = []
    if dropped_sources:
        dropped_queries = {
            q["id"]
            for q in out.get("queries", [])
            if q.get("dataSource", {}).get("dataSourceId") in dropped_sources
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


def plan(src: Path) -> dict[str, Any]:
    """Resolve every id and build the four item definitions (no writes)."""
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
    }


def apply(p: dict[str, Any]) -> None:
    ws = p["ws"]
    for name, content in p["pipelines"].items():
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
        print(f"  pipelines to publish: {', '.join(p['pipelines'])}")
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
