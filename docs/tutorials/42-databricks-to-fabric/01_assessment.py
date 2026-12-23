"""Tutorial 42: inventory a Databricks workspace, plan waves and pick an F-SKU.

The other live scripts in this folder load ``workspace_client`` and ``run_sql``
from here.
"""

from __future__ import annotations

import base64
import os
import re
import sys
import time
from collections import defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import (
    capacity,
    cli,
    outputs,
    scoring,
    validation,
    waves,
)

WAVE_LABELS = (
    "Independent reference tables",
    "Bronze tables",
    "Silver and cleansed dimension tables",
    "Gold and fact tables",
    "DLT pipelines, jobs and notebooks",
    "MLflow models and serving endpoints",
    "DBSQL workloads and Power BI rebinding",
    "Decommission Databricks workspace",
)

# (upper bound of average active DBU per hour, F-SKU), as in the README table.
DBU_TABLE = (
    (1, "F8"),
    (4, "F16"),
    (10, "F32"),
    (25, "F64"),
    (50, "F128"),
    (100, "F256"),
    (200, "F512"),
    (400, "F1024"),
    (800, "F2048"),
)

INVENTORY_FILES: dict[str, tuple[str, ...]] = {
    "notebooks_inventory.csv": (
        "path",
        "language",
        "size_bytes",
        "last_run",
        "dependencies",
        "widget_calls",
        "secret_calls",
    ),
    "jobs_inventory.csv": (
        "job_id",
        "name",
        "schedule",
        "continuous",
        "file_arrival",
        "task_types",
        "cluster_config",
        "last_run_status",
    ),
    "clusters_inventory.csv": (
        "cluster_id",
        "name",
        "source",
        "dbr_runtime",
        "node_type",
        "min_workers",
        "max_workers",
    ),
    "unity_catalog_inventory.csv": (
        "table",
        "table_type",
        "format",
        "size_bytes",
        "last_modified",
        "complex_columns",
        "depends_on",
    ),
    "mlflow_models_inventory.csv": ("model", "registry", "production_version"),
    "dlt_pipelines_inventory.csv": ("pipeline_id", "name", "mode"),
    "dbsql_warehouses_inventory.csv": ("warehouse_id", "name", "size", "photon"),
    "dbu_consumption_30d.csv": (
        "usage_hour",
        "workspace_id",
        "billing_origin_product",
        "sku_name",
        "dbus",
    ),
}

DBU_QUERY = (
    "SELECT date_trunc('HOUR', usage_start_time) AS usage_hour, workspace_id, "
    "billing_origin_product, sku_name, SUM(usage_quantity) AS dbus "
    "FROM system.billing.usage WHERE usage_unit = 'DBU' "
    "AND usage_date >= date_sub(current_date(), 30) GROUP BY ALL"
)
LINEAGE_QUERY = (
    "SELECT DISTINCT source_table_full_name, target_table_full_name "
    "FROM system.access.table_lineage "
    "WHERE source_table_full_name IS NOT NULL "
    "AND target_table_full_name IS NOT NULL"
)
SHARES_QUERY = "SELECT share_name, share_owner FROM system.information_schema.shares"

_NUMERIC_TYPES = {"BYTE", "SHORT", "INT", "LONG", "FLOAT", "DOUBLE", "DECIMAL"}
_COMPLEX = re.compile(r"\b(array|map|struct)\s*<", re.IGNORECASE)


# ------------------------------------------------------------- Databricks access
def workspace_client(host: str | None, token_env: str) -> Any:
    """A ``databricks-sdk`` client. The token comes from the named variable."""
    host = host or os.environ.get("DATABRICKS_HOST", "")
    if not host.startswith("https://"):
        raise cli.CliError(
            "Pass --databricks-host (or set DATABRICKS_HOST) as https://..."
        )
    sdk = cli.require_module("databricks.sdk", "databricks-sdk")
    return sdk.WorkspaceClient(host=host, token=cli.read_secret(token_env))


def _text(value: Any) -> str:
    """The wire value of an SDK enum, or the string itself."""
    return str(getattr(value, "value", value) or "")


def _cell(value: Any, type_name: str) -> Any:
    if value is None:
        return None
    if type_name == "BOOLEAN":
        return str(value).lower() == "true"
    if type_name in _NUMERIC_TYPES:
        try:
            return Decimal(str(value))
        except InvalidOperation:
            return value
    return value


def run_sql(client: Any, warehouse_id: str, statement: str) -> list[dict[str, Any]]:
    """Run one statement on a SQL warehouse and return rows as dictionaries."""
    api = client.statement_execution
    reply = api.execute_statement(
        statement=statement, warehouse_id=warehouse_id, wait_timeout="50s"
    )
    deadline = time.monotonic() + 600
    while _text(reply.status.state) in ("PENDING", "RUNNING"):
        if time.monotonic() > deadline:
            raise cli.CliError("The SQL statement did not finish in 600 s.")
        time.sleep(2)
        reply = api.get_statement(reply.statement_id)
    if _text(reply.status.state) != "SUCCEEDED":
        detail = getattr(reply.status.error, "message", "")
        raise cli.CliError(f"SQL statement failed: {detail}")
    columns = [(c.name, _text(c.type_name)) for c in reply.manifest.schema.columns]
    chunk, rows = reply.result, []
    while chunk is not None:
        rows.extend(chunk.data_array or [])
        index = chunk.next_chunk_index
        chunk = (
            None
            if index is None
            else api.get_statement_result_chunk_n(reply.statement_id, index)
        )
    return [
        {name: _cell(v, kind) for (name, kind), v in zip(columns, row, strict=True)}
        for row in rows
    ]


# ------------------------------------------------------------------- inventory
def _dependencies(source: str) -> str:
    found = re.findall(r"%run\s+([^\s\"']+)", source)
    found += re.findall(r"dbutils\.notebook\.run\(\s*[\"']([^\"']+)", source)
    found += re.findall(r"%pip\s+install\s+([^\n]+)", source)
    return ";".join(dict.fromkeys(f.strip() for f in found))


def _notebooks(client: Any) -> tuple[list[dict[str, Any]], list[str]]:
    rows, photon_only = [], []
    for item in client.workspace.list("/", recursive=True):
        info = item.as_dict()
        if info.get("object_type") != "NOTEBOOK":
            continue
        content = client.workspace.export(info["path"]).content or ""
        source = base64.b64decode(content).decode("utf-8", errors="replace")
        if "regexp_extract_all" in source:
            photon_only.append(info["path"])
        rows.append(
            {
                "path": info["path"],
                "language": info.get("language", ""),
                "size_bytes": info.get("size") or len(source.encode("utf-8")),
                "last_run": "",
                "dependencies": _dependencies(source),
                "widget_calls": source.count("dbutils.widgets."),
                "secret_calls": source.count("dbutils.secrets."),
            }
        )
    return rows, photon_only


def _jobs(client: Any) -> list[dict[str, Any]]:
    rows = []
    for listed in client.jobs.list(expand_tasks=True):
        job = listed.as_dict()
        settings = job.get("settings", {})
        tasks = settings.get("tasks", [])
        if job.get("has_more"):
            tasks = client.jobs.get(job["job_id"]).as_dict()["settings"]["tasks"]
        runs = [r.as_dict() for r in client.jobs.list_runs(job_id=job["job_id"])][:1]
        state = runs[0].get("state", {}) if runs else {}
        clusters = [c.get("new_cluster", {}) for c in settings.get("job_clusters", [])]
        clusters += [t["new_cluster"] for t in tasks if "new_cluster" in t]
        rows.append(
            {
                "job_id": job["job_id"],
                "name": settings.get("name", ""),
                "schedule": settings.get("schedule", {}).get(
                    "quartz_cron_expression", ""
                ),
                "continuous": "continuous" in settings,
                "file_arrival": "file_arrival" in settings.get("trigger", {}),
                "task_types": ";".join(
                    sorted({k for t in tasks for k in t if k.endswith("_task")})
                ),
                "cluster_config": ";".join(
                    f"{c.get('spark_version', '')} {c.get('node_type_id', '')}"
                    for c in clusters
                ),
                "last_run_status": state.get("result_state")
                or state.get("life_cycle_state", ""),
            }
        )
    return rows


def _clusters(client: Any) -> list[dict[str, Any]]:
    rows = []
    for item in client.clusters.list():
        info = item.as_dict()
        scale = info.get("autoscale", {})
        workers = info.get("num_workers", "")
        rows.append(
            {
                "cluster_id": info.get("cluster_id", ""),
                "name": info.get("cluster_name", ""),
                "source": info.get("cluster_source", ""),
                "dbr_runtime": info.get("spark_version", ""),
                "node_type": info.get("node_type_id", ""),
                "min_workers": scale.get("min_workers", workers),
                "max_workers": scale.get("max_workers", workers),
            }
        )
    return rows


def _table_size(client: Any, warehouse_id: str | None, name: str) -> Any:
    if not warehouse_id:
        return ""
    try:
        quoted = validation.quote_identifier(name, "backtick")
        detail = run_sql(client, warehouse_id, f"DESCRIBE DETAIL {quoted}")
    except cli.CliError as exc:
        cli.logger.warning("No size for %s: %s", name, exc)
        return ""
    return detail[0].get("sizeInBytes", "") if detail else ""


def _tables(
    client: Any, warehouse_id: str | None, lineage: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    upstream: dict[str, set[str]] = defaultdict(set)
    for edge in lineage:
        upstream[edge["target_table_full_name"]].add(edge["source_table_full_name"])
    rows = []
    for catalog in client.catalogs.list():
        if catalog.name == "system":
            continue
        for schema in client.schemas.list(catalog_name=catalog.name):
            if schema.name == "information_schema":
                continue
            for item in client.tables.list(
                catalog_name=catalog.name, schema_name=schema.name
            ):
                info = item.as_dict()
                name = f"{catalog.name}.{schema.name}.{info['name']}"
                kind = info.get("data_source_format", "")
                complex_columns = [
                    c["name"]
                    for c in info.get("columns", [])
                    if _COMPLEX.match(c.get("type_text", ""))
                ]
                rows.append(
                    {
                        "table": name,
                        "table_type": info.get("table_type", ""),
                        "format": kind,
                        "size_bytes": _table_size(client, warehouse_id, name)
                        if kind == "DELTA"
                        else "",
                        "last_modified": info.get("updated_at", ""),
                        "complex_columns": ";".join(complex_columns),
                        "depends_on": ";".join(sorted(upstream.get(name, ()))),
                    }
                )
    return rows


def _models(client: Any) -> list[dict[str, Any]]:
    rows = [
        {
            "model": m.full_name,
            "registry": "unity_catalog",
            # Unity Catalog uses aliases, not stages.
            "production_version": "",
        }
        for m in client.registered_models.list()
    ]
    for model in client.model_registry.list_models():
        info = model.as_dict()
        versions = [
            v.get("version", "")
            for v in info.get("latest_versions", [])
            if v.get("current_stage") == "Production"
        ]
        rows.append(
            {
                "model": info.get("name", ""),
                "registry": "workspace",
                "production_version": ";".join(versions),
            }
        )
    return rows


def _pipelines(client: Any) -> list[dict[str, Any]]:
    rows = []
    for item in client.pipelines.list_pipelines():
        spec = client.pipelines.get(item.pipeline_id).as_dict().get("spec", {})
        rows.append(
            {
                "pipeline_id": item.pipeline_id,
                "name": item.name,
                "mode": "continuous" if spec.get("continuous") else "triggered",
            }
        )
    return rows


def _warehouses(client: Any) -> list[dict[str, Any]]:
    return [
        {
            "warehouse_id": w.get("id", ""),
            "name": w.get("name", ""),
            "size": w.get("cluster_size", ""),
            "photon": bool(w.get("enable_photon")),
        }
        for w in (item.as_dict() for item in client.warehouses.list())
    ]


def collect_inventory(
    client: Any, warehouse_id: str | None
) -> tuple[dict[str, list[dict[str, Any]]], list[str]]:
    """Read every inventory file's rows, plus notes for unsupported features."""
    notes: list[str] = []
    lineage: list[dict[str, Any]] = []
    usage: list[dict[str, Any]] = []

    def query(label: str, statement: str) -> list[dict[str, Any]]:
        try:
            return run_sql(client, warehouse_id, statement)
        except cli.CliError as exc:
            notes.append(f"Manual review: {label} could not be read ({exc})")
            return []

    if warehouse_id:
        lineage = query("table lineage", LINEAGE_QUERY)
        usage = query("DBU usage", DBU_QUERY)
        for share in query("shares", SHARES_QUERY):
            notes.append(
                f"Delta Sharing share `{share['share_name']}`: migrate the producer "
                "before its consumers"
            )
    else:
        notes.append(
            "Manual review: no --warehouse-id, so table sizes, lineage, DBU usage "
            "and shares were not read"
        )
    notebooks, photon_only = _notebooks(client)
    notes += [f"`{p}` uses regexp_extract_all (check NEE)" for p in photon_only]
    rows = {
        "notebooks_inventory.csv": notebooks,
        "jobs_inventory.csv": _jobs(client),
        "clusters_inventory.csv": _clusters(client),
        "unity_catalog_inventory.csv": _tables(client, warehouse_id, lineage),
        "mlflow_models_inventory.csv": _models(client),
        "dlt_pipelines_inventory.csv": _pipelines(client),
        "dbsql_warehouses_inventory.csv": _warehouses(client),
        "dbu_consumption_30d.csv": usage,
    }
    return rows, notes


def mock_inventory() -> dict[str, list[dict[str, Any]]]:
    """Fixed sample rows, one value per column of ``INVENTORY_FILES``."""
    data: dict[str, list[tuple[Any, ...]]] = {
        "notebooks_inventory.csv": [
            ("/Shared/etl/bronze_slots", "PYTHON", 4200, "2026-12-01", "", 2, 1),
            ("/Shared/etl/legacy_rollup", "SCALA", 98000, "2026-11-30", "", 0, 0),
        ],
        "jobs_inventory.csv": [
            (
                101,
                "nightly_etl",
                "0 0 2 * * ?",
                False,
                False,
                "notebook_task;pipeline_task",
                "14.3.x Standard_E8s_v3",
                "SUCCESS",
            ),
            (
                102,
                "slot_stream",
                "",
                True,
                False,
                "notebook_task",
                "14.3.x Standard_E8s_v3",
                "RUNNING",
            ),
        ],
        "clusters_inventory.csv": [
            (
                "0101-abc",
                "shared-etl",
                "UI",
                "14.3.x-scala2.12",
                "Standard_E8s_v3",
                2,
                8,
            ),
        ],
        "unity_catalog_inventory.csv": [
            ("main.ref.dim_game", "MANAGED", "DELTA", 2_000_000, "2026-12-01", "", ""),
            (
                "main.bronze.slot_telemetry",
                "EXTERNAL",
                "DELTA",
                412_000_000_000,
                "2026-12-01",
                "payload",
                "",
            ),
            (
                "main.silver.slot_cleansed",
                "MANAGED",
                "DELTA",
                90_000_000_000,
                "2026-12-01",
                "",
                "main.bronze.slot_telemetry",
            ),
            (
                "main.gold.fact_slot_revenue",
                "MANAGED",
                "DELTA",
                24_000_000_000,
                "2026-12-01",
                "",
                "main.silver.slot_cleansed;main.ref.dim_game",
            ),
            (
                "hive_metastore.legacy.dim_customer",
                "MANAGED",
                "PARQUET",
                128_000_000,
                "2026-09-15",
                "",
                "",
            ),
        ],
        "mlflow_models_inventory.csv": [
            ("main.models.fraud_detection", "unity_catalog", ""),
            ("player_ltv", "workspace", "4"),
        ],
        "dlt_pipelines_inventory.csv": [
            ("p-1", "slot_dlt", "continuous"),
        ],
        "dbsql_warehouses_inventory.csv": [
            ("w-1", "bi-warehouse", "Medium", True),
        ],
        "dbu_consumption_30d.csv": [
            ("2026-12-01T02:00:00Z", "1234", "JOBS", "STANDARD_JOBS_COMPUTE", "18.5"),
            ("2026-12-01T03:00:00Z", "1234", "SQL", "PREMIUM_SQL_COMPUTE", "24.0"),
        ],
    }
    return {
        name: [dict(zip(INVENTORY_FILES[name], row, strict=True)) for row in rows]
        for name, rows in data.items()
    }


# ---------------------------------------------------------- scoring and waves
def _flag(value: Any) -> bool:
    return str(value).lower() == "true"


def score_asset(asset_type: str, row: dict[str, Any]) -> int:
    """A rough complexity score. Higher means more manual work."""
    if asset_type == "table":
        score = 5
        score += 20 if int(float(row["size_bytes"] or 0)) > 100 * 10**9 else 0
        score += 20 if str(row["table"]).startswith("hive_metastore.") else 0
        score += 20 if row["format"] not in ("DELTA", "") else 0
        score += 15 if row["table_type"] in ("VIEW", "MATERIALIZED_VIEW") else 0
        return score + (15 if row["complex_columns"] else 0)
    if asset_type == "notebook":
        score = 5 + 3 * (int(row["widget_calls"]) + int(row["secret_calls"]))
        score += 30 if row["language"] in ("SCALA", "R") else 0
        return score + min(int(row["size_bytes"] or 0) // 10_000, 30)
    if asset_type == "job":
        types = str(row["task_types"]).split(";")
        score = 8 * len([t for t in types if t])
        score += 30 if "pipeline_task" in types else 0
        score += 40 if _flag(row["continuous"]) else 0
        return score + (20 if _flag(row["file_arrival"]) else 0)
    if asset_type == "dlt_pipeline":
        return 75 if row["mode"] == "continuous" else 40
    if asset_type == "model":
        return 20
    return 30 if _flag(row["photon"]) else 10


_ASSETS = (
    ("table", "unity_catalog_inventory.csv", "table"),
    ("notebook", "notebooks_inventory.csv", "path"),
    ("job", "jobs_inventory.csv", "name"),
    ("dlt_pipeline", "dlt_pipelines_inventory.csv", "name"),
    ("model", "mlflow_models_inventory.csv", "model"),
    ("warehouse", "dbsql_warehouses_inventory.csv", "name"),
)
_STAGE_BY_ASSET = {
    "notebook": 4,
    "job": 4,
    "dlt_pipeline": 4,
    "model": 5,
    "warehouse": 6,
}


def table_stage(name: str) -> int:
    """Wave label index for a table, from its schema and name."""
    parts = name.lower().split(".")
    schema, table = parts[-2] if len(parts) > 1 else "", parts[-1]
    if "bronze" in schema:
        return 1
    if "gold" in schema or table.startswith("fact_"):
        return 3
    if "silver" in schema:
        return 2
    return 0


def complexity_rows(
    inventory: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    rows = []
    for asset_type, filename, name_column in _ASSETS:
        for row in inventory.get(filename, []):
            score = score_asset(asset_type, row)
            band = scoring.band_for_score(score)
            rows.append(
                {
                    "asset_type": asset_type,
                    "asset": row[name_column],
                    "score": score,
                    "band": band,
                    "effort_days": scoring.effort_days(band),
                }
            )
    return rows


def wave_items(
    inventory: dict[str, list[dict[str, Any]]],
) -> list[waves.WaveItem]:
    upstream = {
        row["table"]: tuple(d for d in str(row["depends_on"]).split(";") if d)
        for row in inventory.get("unity_catalog_inventory.csv", [])
    }
    items: dict[str, waves.WaveItem] = {}
    for row in complexity_rows(inventory):
        kind, name = row["asset_type"], str(row["asset"])
        item_id = name if kind == "table" else f"{kind}:{name}"
        if item_id in items:  # two jobs can share a name
            item_id = f"{item_id} ({len(items)})"
        items[item_id] = waves.WaveItem(
            item_id,
            row["effort_days"],
            depends_on=upstream.get(name, ()) if kind == "table" else (),
            stage=table_stage(name) if kind == "table" else _STAGE_BY_ASSET[kind],
        )
    return list(items.values())


def unsupported_features(
    inventory: dict[str, list[dict[str, Any]]], notes: list[str]
) -> list[str]:
    found = list(notes)
    for row in inventory["unity_catalog_inventory.csv"]:
        name = row["table"]
        if str(name).startswith("hive_metastore."):
            found.append(f"`{name}` is a Hive metastore table")
        if row["complex_columns"]:
            found.append(
                f"`{name}` has ARRAY, MAP or STRUCT columns: {row['complex_columns']}"
            )
    for row in inventory["jobs_inventory.csv"]:
        if _flag(row["continuous"]):
            found.append(f"Job `{row['name']}` has a continuous trigger")
        if _flag(row["file_arrival"]):
            found.append(f"Job `{row['name']}` has a file arrival trigger")
    found += [
        f"DLT pipeline `{r['name']}` ({r['mode']}) needs a rewrite or a "
        "materialized lake view"
        for r in inventory["dlt_pipelines_inventory.csv"]
    ]
    found += [
        f"Warehouse `{r['name']}` uses Photon"
        for r in inventory["dbsql_warehouses_inventory.csv"]
        if _flag(r["photon"])
    ]
    return found


def write_inventory(
    out: Path, inventory: dict[str, list[dict[str, Any]]], notes: list[str]
) -> None:
    for filename, columns in INVENTORY_FILES.items():
        outputs.write_csv(out / filename, inventory[filename], fieldnames=columns)
    outputs.write_csv(
        out / "complexity_scores.csv",
        complexity_rows(inventory),
        fieldnames=("asset_type", "asset", "score", "band", "effort_days"),
    )
    features = unsupported_features(inventory, notes)
    outputs.write_markdown(
        out / "unsupported_features.md",
        ["# Items with no one-to-one Fabric equivalent", ""]
        + [f"- {f}" for f in features or ["None found."]],
    )


def read_inventory(folder: Path) -> dict[str, list[dict[str, Any]]]:
    missing = [n for n in INVENTORY_FILES if not (folder / n).is_file()]
    if missing:
        raise cli.CliError(f"{folder} lacks {', '.join(missing)}. Run inventory first.")
    return {name: outputs.read_csv(folder / name) for name in INVENTORY_FILES}


# -------------------------------------------------------------------- capacity
def average_active_dbu(rows: list[dict[str, Any]]) -> float:
    """Total DBU divided by the number of hours that used any."""
    hours: dict[str, float] = defaultdict(float)
    for row in rows:
        hours[str(row["usage_hour"])] += float(row["dbus"] or 0)
    active = [v for v in hours.values() if v > 0]
    if not active:
        raise cli.CliError("The DBU file has no usage, so there is nothing to size.")
    return sum(active) / len(active)


# ------------------------------------------------------------------------- cli
def _build_parser():
    parser = cli.build_parser("Assess a Databricks workspace before migration.")
    parser.add_argument(
        "--command",
        choices=("inventory", "wave-plan", "capacity-recommendation"),
        default="inventory",
    )
    parser.add_argument("--databricks-host", help="Or set DATABRICKS_HOST.")
    parser.add_argument(
        "--databricks-token-env",
        default="DATABRICKS_TOKEN",
        help="Name of the variable holding the token.",
    )
    parser.add_argument(
        "--warehouse-id",
        default=os.environ.get("DATABRICKS_WAREHOUSE_ID"),
        help="SQL warehouse for sizes, lineage, DBU usage and shares.",
    )
    parser.add_argument("--output-dir", help="Default ./assessment-output.")
    parser.add_argument("--inventory", help="Folder written by the inventory command.")
    parser.add_argument("--max-wave-effort-days", type=float, default=10)
    parser.add_argument("--dbu-30d", help="dbu_consumption_30d.csv")
    return parser


def _run(args) -> int:
    if args.command == "inventory":
        out = Path(args.output_dir or "./assessment-output")
        if args.mock_mode:
            inventory, notes = mock_inventory(), []
        else:
            client = workspace_client(args.databricks_host, args.databricks_token_env)
            inventory, notes = collect_inventory(client, args.warehouse_id)
        write_inventory(out, inventory, notes)
        print(f"Inventory written to {out}")
        return cli.EXIT_OK

    out = Path(args.output_dir or args.inventory or ".")
    if args.command == "wave-plan":
        cli.require_args(args, "inventory")
        inventory = (
            mock_inventory() if args.mock_mode else read_inventory(Path(args.inventory))
        )
        plan = waves.plan_waves(
            wave_items(inventory),
            max_effort_days=args.max_wave_effort_days,
            labels=WAVE_LABELS,
        )
        path = out / "migration-waves.md"
        waves.write_waves_md(path, plan, script="01_assessment.py")
        print(f"{len(plan)} waves written to {path}")
        return cli.EXIT_OK

    cli.require_args(args, "dbu_30d")
    rows = (
        mock_inventory()["dbu_consumption_30d.csv"]
        if args.mock_mode
        else outputs.read_csv(args.dbu_30d)
    )
    average = average_active_dbu(rows)
    sku = capacity.lookup_sku(average, DBU_TABLE)
    text = (
        f"Recommended starting SKU: {sku}. Average active usage over the file is "
        f"{average:.1f} DBU per hour, looked up in the DBU to F-SKU table in the "
        "Tutorial 42 README."
    )
    outputs.write_markdown(
        out / "capacity-recommendation.md",
        ["# Capacity recommendation", "", text, "", capacity.SIZING_NOTE],
    )
    print(text)
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
