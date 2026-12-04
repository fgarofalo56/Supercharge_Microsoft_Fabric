"""Databricks + Fabric, zero copy: the appeals tables built in Azure Databricks, served in Fabric.

Prerequisites (see docs/use-cases/va/platform-showcase.md, section D):
  1. Run scripts/va_platform/databricks/va_appeals.sql in Azure Databricks (Unity Catalog).
  2. Create a "Mirrored Azure Databricks catalog" item named mir_va_appeals_databricks in VA - Benefits
     over catalog va_showcase, schema appeals (portal: New item > Mirrored Azure Databricks catalog).

This script then, add-only and idempotent:
  3. creates OneLake shortcuts dbx_* in VA - Benefits lh_gold that point at the mirrored tables (no copy),
  4. syncs the lh_gold SQL endpoint metadata,
  5. publishes the Direct Lake model, the themed report and the data agent from
     scripts/va_platform/databricks/va-appeals-databricks.yaml.

Dry run by default (prints the plan, sends nothing). Names are resolved at run time; no ids are stored.
Usage: python -m scripts.va_platform.deploy_dbx_appeals [--apply]
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from scripts.demo_deploy import manifest

MANIFEST = Path(__file__).resolve().parent / "databricks" / "va-appeals-databricks.yaml"
MIRROR = "mir_va_appeals_databricks"
SCHEMA = "appeals"
# Lakehouse table name -> mirrored Unity Catalog table name
SHORTCUTS = {
    "dbx_appeals_office_scorecard": "gold_appeals_office_scorecard",
    "dbx_appeals_monthly": "gold_appeals_monthly",
    "dbx_appeals": "appeals",
    "dbx_appeals_offices": "offices",
}


def shortcut_body(name: str, source: str, ws: str, mirror_id: str) -> dict:
    """OneLake shortcut in lh_gold/Tables pointing at a mirrored catalog table."""
    return {
        "path": "Tables",
        "name": name,
        "target": {"oneLake": {"workspaceId": ws, "itemId": mirror_id, "path": f"Tables/{SCHEMA}/{source}"}},
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--apply", action="store_true", help="call Fabric (default: dry run)")
    args = ap.parse_args(argv)
    uc = manifest.load(MANIFEST)
    if not args.apply:
        print(f"[dry-run] workspace {uc.workspace_name}, mirror {MIRROR}, lakehouse lh_gold")
        for name, src in SHORTCUTS.items():
            print(f"[dry-run] shortcut Tables/{name} -> {MIRROR}/Tables/{SCHEMA}/{src}")
        print(f"[dry-run] model {uc.id}_model, report {uc.id}_report, agent {uc.id}_data_agent")
        print("dry run complete; nothing was sent. Re-run with --apply.")
        return 0

    from scripts.demo_deploy import agent as agent_mod
    from scripts.demo_deploy import fabric as f
    from scripts.demo_deploy import model as model_mod
    from scripts.demo_deploy import report as report_mod

    ws = f.find_workspace(uc.workspace_name)
    lh = f.find(ws, "lh_gold", "Lakehouse") if ws else None
    mirror_id = f.find(ws, MIRROR, "MirroredAzureDatabricksCatalog") if ws else None
    if not (ws and lh and mirror_id):
        print(f"missing: workspace {uc.workspace_name}, lh_gold or {MIRROR} (create the mirror first)")
        return 1
    _, _, existing = f.call("GET", f"workspaces/{ws}/items/{lh}/shortcuts")
    have = {s.get("name") for s in (existing or {}).get("value", [])}
    for name, src in SHORTCUTS.items():
        if name in have:
            print(f"shortcut {name}: exists")
            continue
        st, _, res = f.call("POST", f"workspaces/{ws}/items/{lh}/shortcuts", shortcut_body(name, src, ws, mirror_id))
        print(f"shortcut {name}: {st}", "" if st in (200, 201) else str(res)[:300])

    sql = f.lakehouse_sql_endpoint(ws, lh)
    f.refresh_sql_metadata(ws, sql["id"])
    columns: dict = {}
    for _ in range(12):  # endpoint metadata can lag shortcut creation
        try:
            columns = model_mod.fetch_columns_sql(sql["connectionString"], "lh_gold", uc.gold_tables)
            if all(columns.get(t) for t in uc.gold_tables):
                break
        except Exception as exc:
            print(f"columns not ready: {str(exc)[:120]}")
        time.sleep(20)
    model_id = model_mod.deploy_model(ws, uc, sql, lambda: columns)
    print(f"model refresh: {model_mod.refresh_model(ws, model_id)}")
    print(f"DAX smoke: {model_mod.execute_dax(ws, model_id, uc.dax_smoke)}")
    report_mod.deploy_report(ws, uc, model_id)
    print("report published")
    agent_mod.deploy_agent(ws, uc, lh, "lh_gold", columns)
    print("data agent published (ask it one question to warm it up)")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
