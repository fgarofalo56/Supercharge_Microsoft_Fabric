"""CMS Medicare Part D deployer (lakehouse or warehouse gold) + data agents.

Ports the public ``fabric-samples-healthcare`` CMS installer to run from this
machine: Fabric REST for items, T-SQL (Entra token) for the warehouse gold
layer. Source files come from a pinned commit (see ``_common.SAMPLES_COMMIT``).
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .. import fabric
from .. import model as model_mod
from . import _common as c

if TYPE_CHECKING:
    from ..state import DeployState

SAMPLE_DIR = "analytics-bi-directlake-starschema"
LH, WH = "cms_lakehouse", "cms_warehouse"
SM, RPT = "cms_semantic_model", "cms_report"
PL_LAKEHOUSE = "cms_pipeline"
PL_LH_BRONZE_SILVER = "PopulateCMSLakehouse_Pipeline"
PL_WH_GOLD = "Populate_WH_Star_Schema"
NOTEBOOKS_LH = {
    "DownloadCMSDataset": "01-DownloadCMSDataCsvFiles",
    "CreateCMSDataFlatTable": "02-CreateCMSDataTable",
    "CreateCMSStarSchemaTables": "03-CreateCMSStarSchemaTables",
}
NOTEBOOKS_WH = {
    k: v for k, v in NOTEBOOKS_LH.items() if k != "CreateCMSStarSchemaTables"
}
SPROCS = [
    (
        "Populate Dims SPROC",
        "usp_CreateAndPopulateDimTables",
        "01_CMS_provider_dimensions_SPROC.sql",
    ),
    (
        "Populate Fact SPROC",
        "usp_CreateAndPopulateFactTable",
        "02_CMS_provider_fact_SPROC.sql",
    ),
]
VARIANTS = ("lakehouse", "warehouse")
PHASES = ("build", "gold", "agents")
# A cms_pipeline run normally takes about 30 minutes (download + Spark).
DATA_TIMEOUT_S = 3600


def _fix_pbir(sm_id: str):
    def _edit(txt: str) -> str:
        d = json.loads(txt)
        d["datasetReference"]["byConnection"]["pbiModelDatabaseName"] = sm_id
        return json.dumps(d, indent=2)

    return _edit


def _create_agent(
    rec: c.Recorder, name: str, description: str, parts: list[dict[str, str]]
) -> None:
    rec.plan.append(f"DataAgent {name}")
    if rec.dry_run:
        return
    existing = fabric.find(rec.ws_id, name, "DataAgent")
    if not existing:
        fabric.lro(
            "POST",
            f"workspaces/{rec.ws_id}/dataAgents",
            {
                "displayName": name,
                "description": description,
                "definition": {"parts": parts},
            },
            label=f"create DataAgent {name}",
        )
        existing = fabric.find(rec.ws_id, name, "DataAgent")
    if existing:
        rec.state.record_item(rec.ws_name, "DataAgent", name, existing)


def _agent_dirs(art: Path) -> dict[str, Path]:
    return {p.name: p for p in sorted((art / "data_agents").iterdir()) if p.is_dir()}


def _retarget(root: Path, rewrite) -> list[dict[str, str]]:
    """Definition parts for an agent folder, rewriting its datasource folder/file."""
    parts = []
    for p in c.folder_parts(root, skip_platform=True):
        path, payload = p["path"], p["payload"]
        if "/draft/" in path and path.count("/") >= 4:
            folder = path.split("/")[-2]
            new_folder, content = rewrite(folder, path.split("/")[-1], c.decode_part(p))
            path = path.replace(f"/{folder}/", f"/{new_folder}/")
            payload = fabric.b64(content)
        parts.append({"path": path, "payload": payload, "payloadType": "InlineBase64"})
    # publish the draft so the agent is usable straight away
    for p in list(parts):
        if p["path"].startswith("Files/Config/draft/"):
            parts.append(dict(p, path=p["path"].replace("/draft/", "/published/")))
    parts.append(
        fabric.part(
            "Files/Config/publish_info.json",
            json.dumps({"$schema": "1.0.0", "description": "Published by demo_deploy"}),
        )
    )
    return parts


def _to_warehouse_elements(elems: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for e in elems:
        t = e["type"]
        if t in ("schema_grouping", "table_grouping"):
            out += _to_warehouse_elements(e.get("children", []))
            continue
        e2 = {k: v for k, v in e.items() if k != "children"}
        e2["id"] = str(uuid.uuid4())
        e2["type"] = t.replace("lakehouse_tables.", "warehouse_tables.")
        e2["children"] = _to_warehouse_elements(e.get("children", []))
        out.append(e2)
    return out


def _agents(
    rec: c.Recorder, art: Path, variant: str, ids: dict[str, str | None]
) -> None:
    dirs = {} if rec.dry_run else _agent_dirs(art)
    sm_id = ids.get("sm") or (
        None if rec.dry_run else fabric.find(rec.ws_id, SM, "SemanticModel")
    )

    def sm_rewrite(_folder: str, fname: str, content: str) -> tuple[str, str]:
        if fname == "datasource.json":
            ds = json.loads(content)
            ds.update(artifactId=sm_id, workspaceId=rec.ws_id, displayName=SM)
            content = json.dumps(ds, indent=2)
        return f"semantic-model-{SM}", content

    def lh_rewrite(_folder: str, fname: str, content: str) -> tuple[str, str]:
        if fname == "datasource.json":
            ds = json.loads(content)
            ds.update(artifactId=ids.get("lh"), workspaceId=rec.ws_id, displayName=LH)
            content = json.dumps(ds, indent=2)
        return f"lakehouse-tables-{LH}", content

    def wh_rewrite(_folder: str, fname: str, content: str) -> tuple[str, str]:
        if fname == "datasource.json":
            ds = json.loads(content)
            ds.update(
                artifactId=ids.get("wh"),
                workspaceId=rec.ws_id,
                displayName=WH,
                type="data_warehouse",
            )
            ds["elements"] = _to_warehouse_elements(ds.get("elements", []))
            content = json.dumps(ds, indent=2)
        return f"data_warehouse-{WH}", content

    if variant == "warehouse":
        plan = [
            ("cms_lh_data_agent.DataAgent", "cms_wh_data_agent", wh_rewrite, WH),
            ("cms_sm_data_agent.DataAgent", "cms_sm_data_agent", sm_rewrite, SM),
        ]
    else:
        plan = [
            ("cms_lh_data_agent.DataAgent", "cms_lh_data_agent", lh_rewrite, LH),
            ("cms_sm_data_agent.DataAgent", "cms_sm_data_agent", sm_rewrite, SM),
        ]
    for folder, name, rw, target in plan:
        parts = [] if rec.dry_run else _retarget(dirs[folder], rw)
        _create_agent(rec, name, f"CMS Part D agent over {target}", parts)


def deploy_cms(
    ws_id: str,
    ws_name: str,
    state: DeployState,
    *,
    cache_dir: Path | None = None,
    dry_run: bool = False,
    is_service_principal: bool = False,
    variant: str = "lakehouse",
    phases: tuple[str, ...] = ("build", "agents"),
    wait_pipeline: bool = False,
) -> dict[str, Any]:
    """Deploy the CMS Part D demo into an existing workspace.

    ``variant="lakehouse"`` builds the star schema with notebooks;
    ``variant="warehouse"`` builds the gold layer in a Warehouse via stored
    procedures. ``phases`` picks among ``build`` (items + start Bronze/Silver
    pipeline), ``gold`` (start the warehouse gold pipeline) and ``agents``.
    Returns ``{"plan": [...], "jobs": {pipeline_name: job_id}}``.
    """
    if variant not in VARIANTS:
        raise ValueError(f"variant must be one of {VARIANTS}")
    bad = set(phases) - set(PHASES)
    if bad:
        raise ValueError(f"unknown phases {sorted(bad)} (known: {PHASES})")
    state.record_workspace(
        ws_name,
        ws_id,
        "showcase",
        f"extras.cms.{variant}",
        description="CMS Medicare Part D demo (public fabric-samples-healthcare)",
    )
    rec = c.Recorder(
        state,
        ws_id,
        ws_name,
        is_service_principal=is_service_principal,
        dry_run=dry_run,
    )
    jobs: dict[str, str] = {}
    sample: Path | None = None
    art: Path | None = None
    if not dry_run:
        root = c.fetch_samples(cache_dir)
        sample = root / SAMPLE_DIR
        art = c.extract_zip(sample / "demoautomation" / "artifacts.zip", root / "art")
    ids: dict[str, str | None] = {}
    wh_conn = ""

    lh_id = rec.item("Lakehouse", LH)
    ids["lh"] = lh_id
    if variant == "warehouse":
        ids["wh"] = rec.item("Warehouse", WH)
        if ids["wh"]:
            _, _, wh = fabric.call("GET", f"workspaces/{ws_id}/warehouses/{ids['wh']}")
            wh_conn = wh["properties"]["connectionString"]

    if "build" in phases:
        notebooks = NOTEBOOKS_LH if variant == "lakehouse" else NOTEBOOKS_WH
        nb_ids: dict[str, str] = {}
        for act, nb in notebooks.items():
            definition = None
            if not dry_run and sample and lh_id:
                definition = c.notebook_definition(
                    sample / f"{nb}.ipynb", ws_id, lh_id, LH
                )
            nid = rec.item("Notebook", nb, definition)
            if nid:
                nb_ids[act] = nid

        pipe: dict[str, Any] = {}
        if art:
            pipe = json.loads(
                (art / "cms_pipeline.DataPipeline" / "pipeline-content.json").read_text(
                    encoding="utf-8"
                )
            )
            pipe["properties"]["activities"] = [
                a for a in pipe["properties"]["activities"] if a["name"] in nb_ids
            ]
            for a in pipe["properties"]["activities"]:
                a["typeProperties"].update(
                    workspaceId=ws_id, notebookId=nb_ids[a["name"]]
                )
        pl_name = PL_LAKEHOUSE if variant == "lakehouse" else PL_LH_BRONZE_SILVER
        pl_id = rec.item(
            "DataPipeline",
            pl_name,
            c.pipeline_definition(pipe) if art else None,
            "Download CMS CSVs and build the flat Delta table",
        )

        sm_id = None
        if variant == "lakehouse":
            if lh_id:
                ep = fabric.lakehouse_sql_endpoint(ws_id, lh_id)
                sm_edit = {
                    "definition/expressions.tmdl": lambda t: c.rebind_sql_database(
                        t, ep["connectionString"], ep["id"]
                    )
                }
            else:
                sm_edit = {}
        else:
            sm_edit = {
                "definition/expressions.tmdl": lambda t: c.rebind_sql_database(
                    t, wh_conn, str(ids.get("wh"))
                )
            }
            wh_id = ids.get("wh")
            if sample and wh_id:
                _warehouse_gold(rec, sample, wh_id, wh_conn)
        sm_def = (
            {
                "parts": c.folder_parts(
                    art / "CMS_Direct_Lake_Star_Schema.SemanticModel",
                    skip_platform=True,
                    edits=sm_edit,
                )
            }
            if art
            else None
        )
        sm_id = rec.item("SemanticModel", SM, sm_def, "CMS Direct Lake star schema")
        ids["sm"] = sm_id
        rpt_def = None
        if art and sm_id:
            rpt_def = {
                "parts": c.folder_parts(
                    art / "CMS Medicare Part D Star Schema.Report",
                    skip_platform=True,
                    edits={"definition.pbir": _fix_pbir(sm_id)},
                )
            }
        rec.item("Report", RPT, rpt_def, "CMS Medicare Part D report")
        if pl_id and not dry_run:
            jobs[pl_name] = fabric.run_job(ws_id, pl_id, "Pipeline")
            if wait_pipeline:
                fabric.wait_job(ws_id, pl_id, jobs[pl_name])

    if "gold" in phases and variant == "warehouse" and not dry_run:
        gold = fabric.find(ws_id, PL_WH_GOLD, "DataPipeline")
        if gold:
            jobs[PL_WH_GOLD] = fabric.run_job(ws_id, gold, "Pipeline")
            if wait_pipeline:
                fabric.wait_job(ws_id, gold, jobs[PL_WH_GOLD])

    if "agents" in phases:
        _agents(rec, art or Path("."), variant, ids)

    state.save()
    return {"plan": rec.plan, "jobs": jobs}


def finish_cms_data(ws_id: str, job: str, timeout: int = DATA_TIMEOUT_S) -> None:
    """Wait for a ``cms_pipeline`` run, then make its tables queryable.

    The model and SQL endpoint exist before the pipeline has written any table,
    so a successful run still needs a metadata sync and a model refresh before
    the hub's KPI query can see the data. Raises ``RuntimeError`` when any step
    does not complete.
    """
    pl_id = fabric.find(ws_id, PL_LAKEHOUSE, "DataPipeline")
    lh_id = fabric.find(ws_id, LH, "Lakehouse")
    sm_id = fabric.find(ws_id, SM, "SemanticModel")
    if not (pl_id and lh_id and sm_id):
        raise RuntimeError("CMS pipeline, lakehouse or semantic model not found")
    try:
        status = fabric.wait_job(ws_id, pl_id, job, timeout=timeout).get("status")
    except TimeoutError:
        # wait_job's message carries the job id; hub output never prints ids.
        raise RuntimeError(
            f"{PL_LAKEHOUSE} still running after {timeout // 60} min"
        ) from None
    print(f"  {PL_LAKEHOUSE}: {status}")
    if status != "Completed":
        bad = [
            str(a.get("activityName"))
            for a in fabric.pipeline_activity_runs(ws_id, job)
            if a.get("status") == "Failed"
        ]
        detail = f" (failed: {', '.join(bad)})" if bad else ""
        raise RuntimeError(f"{PL_LAKEHOUSE} ended {status}{detail}")
    endpoint = fabric.lakehouse_sql_endpoint(ws_id, lh_id)
    fabric.refresh_sql_metadata(ws_id, endpoint["id"])
    refreshed = model_mod.refresh_model(ws_id, sm_id).split("(")[0]
    print(f"  model refresh: {refreshed}")
    if refreshed != "Completed":
        raise RuntimeError(f"{SM} refresh ended {refreshed}")


def _warehouse_gold(rec: c.Recorder, sample: Path, wh_id: str, wh_conn: str) -> None:
    """Create gold-layer stored procedures and the pipeline that runs them."""
    for _, proc, script in SPROCS:
        sql = (sample / "scripts" / script).read_text(encoding="utf-8-sig")
        sql = re.split(r"^\s*GO\s*$", sql, flags=re.M | re.I)[0]
        c.sql_exec(
            wh_conn,
            WH,
            [f"IF OBJECT_ID('dbo.{proc}') IS NOT NULL DROP PROCEDURE dbo.{proc}", sql],
        )
    acts: list[dict[str, Any]] = []
    prev = None
    for name, proc, _ in SPROCS:
        acts.append(
            {
                "name": name,
                "type": "SqlServerStoredProcedure",
                "dependsOn": (
                    [{"activity": prev, "dependencyConditions": ["Succeeded"]}]
                    if prev
                    else []
                ),
                "policy": {
                    "timeout": "0.12:00:00",
                    "retry": 0,
                    "retryIntervalInSeconds": 30,
                    "secureOutput": False,
                    "secureInput": False,
                },
                "typeProperties": {"storedProcedureName": f"[dbo].[{proc}]"},
                "linkedService": {
                    "name": WH,
                    "properties": {
                        "annotations": [],
                        "type": "DataWarehouse",
                        "typeProperties": {
                            "endpoint": wh_conn,
                            "artifactId": wh_id,
                            "workspaceId": rec.ws_id,
                        },
                    },
                },
            }
        )
        prev = name
    rec.item(
        "DataPipeline",
        PL_WH_GOLD,
        c.pipeline_definition({"properties": {"activities": acts}}),
        "Gold: build the star schema in cms_warehouse via stored procedures",
    )
