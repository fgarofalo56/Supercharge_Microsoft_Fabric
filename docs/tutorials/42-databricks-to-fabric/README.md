[Home](../../index.md) > [Tutorials](../index.md) > Databricks to Fabric Migration

# 🧱 Tutorial 42: Databricks → Microsoft Fabric Migration {#tutorial-42-databricks--microsoft-fabric-migration}

> **Last Updated**: 2026-04-27 | **Phase**: 14 (Wave 4) | **Companion to Tutorial 41 (Synapse)**
> **Status**: ✅ Final | **Maintainer**: Platform Team

<div align="center" markdown>

![Difficulty](https://img.shields.io/badge/Difficulty-Advanced-red?style=for-the-badge)
![Category](https://img.shields.io/badge/Category-Migration-blue?style=for-the-badge)
![Time](https://img.shields.io/badge/Time-200--260%20min-orange?style=for-the-badge)
![Phase](https://img.shields.io/badge/Phase-14%20Wave%204-green?style=for-the-badge)

</div>

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## 🧱 Tutorial 42: Databricks → Microsoft Fabric Migration

| | |
|---|---|
| **Difficulty** | ⭐⭐⭐ Advanced |
| **Time** | ⏱️ 200-260 minutes |
| **Focus** | Workspace + Unity Catalog + Delta tables + Workflows + MLflow + DBSQL → Fabric Workspace, OneLake Catalog, Lakehouse Delta, Fabric Pipelines, Fabric MLflow, Fabric Warehouse SQL endpoint |

---

## 📊 Progress Tracker

| Tutorial | Status |
|----------|:------:|
| 00 — Environment Setup → 38 — DOJ Justice | ✅ Complete (Phases 1-13) |
| 41 — Synapse → Fabric | ✅ Complete |
| **42 — Databricks → Fabric (this tutorial)** | 🔵 **YOU ARE HERE** |
| 43 — Redshift → Fabric | ⬜ |
| 44 — BigQuery → Fabric | ⬜ |
| 45 — On-Prem SSAS/SSIS/SSRS → Fabric | ⬜ |

| Navigation | |
|---|---|
| ⬅️ **Previous** | [41 — Synapse → Fabric](../41-synapse-to-fabric/README.md) |
| ➡️ **Next** | [43 — Redshift → Fabric](../43-redshift-to-fabric/README.md) |

---

## 📖 Overview

Databricks → Fabric tends to be a relatively **smooth cloud-to-cloud migration** because both platforms speak Delta Lake natively. Databricks is a mature, best-in-class lakehouse and Spark platform with deep ML/AI tooling, and for many teams it is the right long-term home. This tutorial is for teams that have decided to consolidate onto a Microsoft platform that bundles BI, real-time, governance, and ML alongside Spark, with a single capacity-based commercial model and tighter Microsoft 365 integration — not an argument that one platform is better than the other.

### Comparing Databricks and Fabric

The table below summarizes differences based on each vendor's publicly available documentation (as of this doc's date). It is descriptive, not a ranking — Databricks' Photon engine, DLT, and Unity Catalog are genuine strengths, and the most cost-effective choice depends entirely on your workload mix.

| Concern | Databricks Behavior | Fabric Behavior |
|---------|---------------------|-----------------|
| **Compute model** | DBUs per cluster, billed per workspace | Capacity Units (CUs) shared across Spark, SQL, Power BI, RTI, ML |
| **Storage** | Customer-managed ADLS / S3 / GCS | OneLake unified, but ADLS shortcuts work too (no copy) |
| **BI integration** | Power BI via DBSQL connector or DirectQuery | Direct Lake (no copy, no refresh) on Delta — read-from-OneLake |
| **Real-time** | Structured Streaming + DLT (Delta Live Tables) | Eventstream + Eventhouse + Materialized Lake Views |
| **Governance** | Unity Catalog (Databricks-native, mature) | OneLake Catalog + Microsoft Purview (org-wide) |
| **MLOps** | MLflow (managed) + Model Serving | Fabric MLflow + AutoML + Real-Time Endpoints |
| **DBSQL Warehouses** | Photon-accelerated SQL warehouses (separately billed) | Fabric Warehouse + SQL endpoint over Lakehouse |
| **Notebook UX** | Databricks notebooks | Fabric notebooks (similar; `notebookutils` API differences) |
| **Workflows** | Databricks Workflows / Jobs | Fabric Data Pipelines |
| **DLT (Declarative)** | Delta Live Tables | Materialized Lake Views (Wave 9) |
| **Cost shape** | Variable (per-DBU + storage + serverless DBSQL surcharge) | Fixed monthly F-SKU — predictability differs by workload pattern |
| **Microsoft estate fit** | Bring your own M365 / Power BI / Purview | Native, single tenant, single bill |

### What This Tutorial Covers

1. Inventory + complexity scoring of your Databricks workspace
2. Mapping Unity Catalog → OneLake Catalog (governance migration)
3. Moving Delta tables to OneLake (in-place via shortcut, OR rewrite for V-Order)
4. Notebook conversion: `dbutils` → `notebookutils`, magic command parity, library management
5. Databricks Workflows → Fabric Data Pipelines
6. Delta Live Tables → Materialized Lake Views (or scheduled notebooks)
7. MLflow registry export + import to Fabric MLflow
8. DBSQL → Fabric Warehouse SQL endpoint
9. DBU → CU sizing
10. Three-tier validation (row count + hash + ML model parity)
11. Coexistence pattern (both platforms read same OneLake/ADLS Delta)
12. Cutover + decommission

---

## 🎯 Learning Objectives

By the end of this tutorial, you will be able to:

- [ ] Run a comprehensive Databricks workspace inventory (notebooks, jobs, clusters, tables, models)
- [ ] Map Unity Catalog three-level namespace to OneLake Catalog
- [ ] Migrate Delta tables to OneLake using shortcuts (zero-copy) or rewrite (V-Order optimized)
- [ ] Convert Databricks notebooks to Fabric notebooks with a `notebookutils` shim
- [ ] Translate Databricks Workflows into Fabric Data Pipelines
- [ ] Map Delta Live Tables to Materialized Lake Views or scheduled notebooks
- [ ] Export an MLflow model registry from Databricks and import into Fabric MLflow
- [ ] Migrate DBSQL warehouses to Fabric Warehouse / SQL endpoint
- [ ] Size F-SKU capacity from existing DBU consumption
- [ ] Validate parity via row counts, content hashes, query parity, and ML prediction parity
- [ ] Run Databricks and Fabric in coexistence over the same OneLake-shortcut data
- [ ] Decommission Databricks workspace safely without data loss

---

## 🏗️ Reference Architecture

```mermaid
flowchart LR
    subgraph DB["🧱 Source: Databricks Workspace"]
        DBWS[Databricks Workspace]
        UC[(Unity Catalog)]
        DBT[(Delta Tables on ADLS/S3)]
        DBWF[Workflows / Jobs]
        DLT[Delta Live Tables]
        DBSQL[(DBSQL Warehouses)]
        DBNB[Notebooks]
        DBML[MLflow Registry]
        DBCP[Cluster Pools]
    end

    subgraph Fabric["⚡ Target: Microsoft Fabric"]
        FWS[Fabric Workspace]
        OLC[(OneLake Catalog)]
        LH[(Lakehouse Delta in OneLake)]
        FPIPE[Fabric Pipelines]
        MLV[Materialized Lake Views]
        FWH[(Fabric Warehouse / SQL endpoint)]
        FNB[Fabric Notebooks]
        FML[Fabric MLflow]
        FCAP[F-SKU Capacity]
    end

    subgraph Migration["🔄 Migration Layer"]
        Assess[Assessment Script]
        DeltaCompat[Delta Compatibility Check]
        WFConvert[Workflow → Pipeline Converter]
        MLExport[MLflow Registry Export]
        Validate[Validation Suite]
    end

    DBWS --> Assess
    UC --> Assess
    DBT --> DeltaCompat
    DBWF --> WFConvert
    DBML --> MLExport
    DBNB --> Assess

    Assess --> FWS
    UC -.governance map.-> OLC
    DeltaCompat -->|shortcut OR rewrite| LH
    WFConvert --> FPIPE
    DLT -.declarative map.-> MLV
    MLExport --> FML
    DBSQL -.SQL endpoint.-> FWH
    DBNB -.dbutils shim.-> FNB
    DBCP -.DBU→CU.-> FCAP

    LH --> Validate
    FPIPE --> Validate
    FML --> Validate
```

### Component Mapping (the canonical reference)

| Databricks Component | Fabric Equivalent | Migration Approach |
|----------------------|-------------------|--------------------|
| Databricks Workspace | Fabric Workspace | New workspace per source workspace; preserve naming |
| Unity Catalog (catalog.schema.table) | OneLake Catalog + Lakehouse schemas | Direct map — three-part name preserved |
| Hive Metastore (legacy) | Lakehouse default schema | Bulk register tables to Lakehouse |
| Delta tables on ADLS Gen2 | Delta in OneLake | **Shortcut (zero-copy)** OR rewrite for V-Order |
| Delta tables on S3 / GCS | Delta in OneLake | OneLake S3/GCS shortcut OR copy |
| Iceberg tables (UniForm) | OneLake Iceberg shortcut | Direct — see [Iceberg Interop](../../features/onelake-iceberg-interop.md) |
| Databricks Notebooks | Fabric Notebooks | Port code; `dbutils` → `notebookutils` |
| Databricks Workflows / Jobs | Fabric Data Pipelines | Activity translation (see Step 5) |
| Delta Live Tables (DLT) | Materialized Lake Views | Declarative SQL maps directly; Python DLT rewrites |
| DBR Runtime (e.g., 14.3 LTS) | Fabric Spark Runtime 1.3 / 2.0 | Most code portable; see [runtime migration](../../best-practices/spark-runtime-migration.md) |
| Cluster pools | Fabric Spark capacity (CUs) | No 1:1 — Fabric autoscales within F-SKU |
| Photon engine | Fabric V-Order + Native Execution Engine | Different code path, similar perf for BI workloads |
| MLflow Tracking Server | Fabric MLflow (built-in) | Re-point experiments; export-import models |
| MLflow Model Registry | Fabric Model Registry | `mlflow export-import` tool (Step 7) |
| Model Serving | Fabric Real-Time Endpoints | Re-deploy registered model |
| DBSQL Warehouses | Fabric Warehouse + SQL endpoint | DDL conversion + V-Order; Power BI repoints |
| Unity Catalog Volumes | Lakehouse Files section | Copy non-tabular files |
| Secret Scopes | Azure Key Vault + Workspace Identity | Recreate; reference via [OAP](../../best-practices/outbound-access-protection.md) |
| Cluster init scripts | Fabric Environment files | Repackage as conda/pip env |
| Repos (Git folders) | Fabric Git Integration | Connect workspace to same repo |

---

## 📋 Prerequisites

- [ ] Tutorial 00 (Environment Setup) complete
- [ ] Tutorials 01-03 (Bronze/Silver/Gold medallion) understood
- [ ] Tutorial 12 (CI/CD) for fabric-cicd workflow
- [ ] Tutorial 13 (Migration Planning) for governance overview
- [ ] Tutorial 41 (Synapse → Fabric) recommended for shared assessment patterns
- [ ] **Source**: Existing Databricks workspace (workspace admin or `account_admin` for Unity Catalog inventory)
- [ ] **Target**: Fabric F64+ capacity provisioned, workspace created
- [ ] Databricks PAT (Personal Access Token) with `workspace.access` + `metastore.read`
- [ ] Service Principal with `Workspace Admin` on Fabric target
- [ ] Databricks CLI ≥ 0.220 (`databricks --version`)
- [ ] Python 3.11 with `databricks-sdk`, `mlflow`, `azure-identity`
- [ ] Network path between Databricks ADLS Gen2 (or S3) and Fabric (Workspace Identity granted Storage Blob Data Reader)
- [ ] Estimated 3-5 hours active time + 2-4 weeks coexistence period

---

## 🚀 Step-by-Step

### Step 1 — Assess Your Databricks Workspace

Inventory notebooks, jobs, clusters, Unity Catalog tables, and MLflow models.

Every script command in this tutorial also accepts `--mock-mode`, which runs it on built-in sample data with no network, credentials or vendor SDK. The live paths (without `--mock-mode`) have not been run against a real Databricks workspace or Fabric tenant, so try them on a nonproduction system first.

```bash
cd docs/tutorials/42-databricks-to-fabric/
python 01_assessment.py \
    --databricks-host "https://adb-1234567890123456.1.azuredatabricks.net" \
    --databricks-token-env DATABRICKS_TOKEN \
    --warehouse-id "$DATABRICKS_WAREHOUSE_ID" \
    --output-dir "./assessment-output"
```

Table sizes, lineage, DBU usage and shares come from SQL, so they need `--warehouse-id`. Without it those columns and `dbu_consumption_30d.csv` are empty, and `unsupported_features.md` says so.

> ✅ **Verification**: Output directory contains:
> - `notebooks_inventory.csv` — every notebook with size, last-run, language, dependencies
> - `jobs_inventory.csv` — Workflows, schedules, cluster config, last-run status
> - `clusters_inventory.csv` — interactive + job clusters with DBR runtime, node type, autoscale ranges
> - `unity_catalog_inventory.csv` — every table with catalog.schema.table, format (Delta/Iceberg/Parquet), size, last-modified
> - `mlflow_models_inventory.csv` — every registered model + production-stage version
> - `dlt_pipelines_inventory.csv` — Delta Live Tables pipelines with mode (triggered/continuous)
> - `dbsql_warehouses_inventory.csv` — DBSQL warehouses with t-shirt size + Photon flag
> - `dbu_consumption_30d.csv` — last 30 days DBU usage by workspace + workload type
> - `complexity_scores.csv` — per-asset Easy/Medium/Hard/VeryHard rating
> - `unsupported_features.md` — items with no 1:1 Fabric equivalent (Photon-only SQL functions, Workflows-only triggers, etc.)

> 💡 **Tip**: Run assessment **monthly** during the migration project. New tables, dropped models, and shifting cluster usage all surface here.

> ⚠️ **Gotcha**: If your Databricks workspace was created before Unity Catalog (legacy `hive_metastore`), the assessment will report tables under `hive_metastore.<schema>.<table>`. These need explicit promotion to a UC catalog first **or** direct Lakehouse registration. Don't skip this — Hive metastore tables can have weaker schema enforcement.

### Step 2 — Plan Migration Wave Order

Use the dependency graph to plan migration waves. Migrate leaves (no consumers) first, roots (most-consumed) last.

```bash
python 01_assessment.py --command wave-plan \
    --inventory ./assessment-output/ \
    --max-wave-effort-days 10
```

The tool writes `migration-waves.md` into the inventory folder. A wave that goes over the effort limit is split, so the numbers can run past eight. The labels are:

- **Wave 1** — Independent reference tables (dimensions with no consumers)
- **Wave 2** — Bronze tables (raw ingestion → Fabric Bronze Lakehouse)
- **Wave 3** — Silver / cleansed dimension tables
- **Wave 4** — Gold / fact tables + aggregations
- **Wave 5**: DLT pipelines → Materialized Lake Views, plus jobs and notebooks
- **Wave 6** — MLflow models + serving endpoints
- **Wave 7** — DBSQL workloads + Power BI rebinding
- **Wave 8** — Decommission Databricks workspace

> ⚠️ **Gotcha**: Cross-workspace Delta Sharing creates hidden dependencies. If Workspace A consumes a share from Workspace B, migrate the producer first, then the consumer. The assessment script reads `system.information_schema.shares` and lists these in `unsupported_features.md`.

### Step 3 — Migrate Delta Tables to OneLake

This is the easiest part of the migration. Both Databricks and Fabric speak Delta Lake natively. You have two options:

#### Option A — OneLake Shortcut (zero-copy, recommended)

If your Databricks Delta tables live on ADLS Gen2 (Azure) or S3 (AWS), create a OneLake shortcut. **No data movement.**

Create the shortcut in the Lakehouse UI (**Get data > New shortcut**), or with the OneLake shortcuts REST API ([Create Shortcut](https://learn.microsoft.com/rest/api/fabric/core/onelake-shortcuts/create-shortcut)). A shortcut under `Tables/` should point at one Delta table folder:

```bash
# ADLS Gen2 shortcut (REST; $TOKEN is a Fabric API access token you obtained)
curl -X POST "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$LH_ID/shortcuts" \
    -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
    -d '{
      "path": "Tables",
      "name": "fact_slot_revenue",
      "target": {
        "adlsGen2": {
          "location": "https://adlsgendb01.dfs.core.windows.net",
          "subpath": "/databricks-data/gold/fact_slot_revenue",
          "connectionId": "'"$ADLS_CONNECTION_ID"'"
        }
      }
    }'
```

For S3, use an `amazonS3` target with the same three fields. Do not use an `az fabric onelake-shortcut` command or a `Microsoft.Fabric/workspaces/items/shortcuts` Bicep resource: neither is documented.

**Why shortcuts are huge here:**
- Petabyte-scale Delta tables are **not copied**
- Source ADLS / S3 retains full history
- Both Databricks and Fabric read the same Delta files in place
- Zero downtime, true bidirectional during coexistence

#### Option B — Rewrite for V-Order

If your top BI tables benefit from V-Order (Power BI Direct Lake), rewrite them through Fabric Spark with `delta.parquet.vorder.default=true`:

```python
# In a Fabric notebook
from delta.tables import DeltaTable

source_path = "abfss://databricks-data@adlsgendb01.dfs.core.windows.net/gold/fact_slot_revenue"
target_table = "lh_gold.fact_slot_revenue"

(spark.read.format("delta").load(source_path)
    .write
    .format("delta")
    .mode("overwrite")
    .option("delta.parquet.vorder.default", "true")
    .saveAsTable(target_table))

# Then OPTIMIZE for full V-Order benefit
spark.sql(f"OPTIMIZE {target_table} VORDER")
```

#### OPTIMIZE / Z-ORDER Differences

| Databricks | Fabric |
|-----------|--------|
| `OPTIMIZE table ZORDER BY (col)` | `OPTIMIZE table ZORDER BY (col)` (supported) |
| `OPTIMIZE table` (file compaction only) | `OPTIMIZE table VORDER` (V-Order + compaction) |
| `VACUUM table RETAIN N HOURS` | `VACUUM table RETAIN N HOURS` (same syntax) |
| Liquid clustering (`CLUSTER BY`) | Liquid clustering supported in Fabric Runtime 1.3+ |
| Photon-only functions | NEE-supported subset; check assessment output |

> ✅ **Verification**:
> ```python
> # In Fabric notebook
> df = spark.read.format("delta").load("Tables/fact_slot_revenue")
> print(f"Row count: {df.count()}")
>
> # Compare against Databricks notebook output
> # Row count must match exactly
> ```

> 💡 **Tip**: Don't blindly rewrite every table. Shortcut first; only rewrite the top 10-20 BI hot paths where V-Order pays for itself in CU savings.

> ⚠️ **Gotcha**: Databricks-managed Delta tables (no explicit `LOCATION`) live in DBFS root, which is **not** accessible to Fabric shortcuts. You must `ALTER TABLE ... SET LOCATION` to ADLS first, or copy via Spark.

### Step 4 — Convert Databricks Notebooks

Databricks and Fabric notebooks are very similar. Most port with mechanical changes.

#### Conversion Checklist

| Databricks Pattern | Fabric Pattern |
|--------------------|----------------|
| `dbutils.fs.ls(...)` | `notebookutils.fs.ls(...)` |
| `dbutils.fs.cp(...)` | `notebookutils.fs.cp(...)` |
| `dbutils.secrets.get(scope=..., key=...)` | `notebookutils.credentials.getSecret(vault_url, secret_name)` |
| `dbutils.notebook.run(...)` | `notebookutils.notebook.run(...)` |
| `dbutils.notebook.exit(...)` | `notebookutils.notebook.exit(...)` |
| `dbutils.widgets.text(...)` | A parameter cell, filled by pipeline parameters |
| `%pip install pkg` | `%pip install pkg` (works); prefer an Environment file |
| `%conda install pkg` | Environment file conda_dependencies block |
| `%sql` magic | `%%sql` magic (note double percent) |
| `%md` magic | Markdown cell, or `%%markdown` |
| `%run ./other_notebook` | `%run other_notebook` (same workspace only) |
| `display(df)` | `display(df)` (works in Fabric) |
| `spark.conf.set("spark.databricks.delta...")` | Map to `spark.conf.set("spark.microsoft.delta...")` where applicable |
| Cluster init script | Environment custom library or pip requirements |
| `/Workspace/Repos/...` paths | Fabric Git Integration paths |
| `/dbfs/...` paths | OneLake `Files/` paths |

Microsoft says the older `mssparkutils` namespace will be retired, so new code should use [`notebookutils`](https://learn.microsoft.com/fabric/data-engineering/notebook-utilities).

#### Code-Level Shim

`dbutils.secrets.get(scope, key)` takes a scope name, while `notebookutils.credentials.getSecret` takes a Key Vault URL. A small class can map one to the other:

```python
# Fabric notebook compatibility shim
import notebookutils

# Secret scope name -> Key Vault URL
VAULT_URLS = {
    "casino-kv": "https://<vault-name>.vault.azure.net/",
}


class _Secrets:
    def get(self, scope, key):
        return notebookutils.credentials.getSecret(VAULT_URLS[scope], key)


class _DBUtils:
    fs = notebookutils.fs
    notebook = notebookutils.notebook
    secrets = _Secrets()


dbutils = _DBUtils()
```

> ✅ **Verification**: Run the migrated notebook end-to-end. Output must match Databricks output (row counts exact; aggregations within float tolerance).

> 💡 **Tip**: Run the conversion script over a folder of `.py`, `.sql` and `.ipynb` exports. It writes one `.ipynb` per notebook, plus `manual-review.md` listing every widget, unmapped call and path to check, by line. `--apply-shim` adds the shim above to notebooks that still need `dbutils`:
> ```bash
> python 02_notebook_migration.py \
>     --source-export ./databricks-export/Workspace/ \
>     --target-dir ./fabric-notebooks/ \
>     --apply-shim
> ```

> ⚠️ **Gotcha**: `dbutils.widgets` and Fabric notebook parameters are not 1:1. Fabric uses notebook **parameter cells** (tagged with `parameters`) and pipeline activity parameters. The conversion script moves widgets with literal names into a parameter cell and lists each one for review.

### Step 5 — Migrate Databricks Workflows → Fabric Data Pipelines

Workflows JSON definitions translate to Fabric Pipeline JSON via the conversion script. Most task types have direct Fabric activity equivalents.

For each job the script writes `<job>.pipeline.json` and the create request `<job>.request.json`, and sends the request only with `--apply`. Notebook, Spark job definition and child pipeline IDs are placeholders that you fill in, and `manual-review.md` lists them with schedules, triggers and tasks that have no mapping. An unmapped task stays in the pipeline as an inactive activity that reports Failed.

```bash
python 03_workflow_migration.py \
    --source-jobs-folder ./databricks-export/Jobs/ \
    --target-workspace "$FABRIC_WS_ID" \
    --output-dir ./fabric-pipelines/
```

#### Task / Activity Compatibility

| Databricks Task Type | Fabric Activity | Notes |
|----------------------|-----------------|-------|
| `notebook_task` | Notebook | Re-point notebook reference |
| `python_wheel_task` | Spark Job Definition | Repackage wheel |
| `spark_jar_task` | Spark Job Definition | Repackage JAR |
| `spark_submit_task` | Spark Job Definition | Translate args |
| `sql_task` (DBSQL query) | Script (T-SQL) or Lookup | Re-point to Fabric Warehouse / SQL endpoint |
| `pipeline_task` (DLT) | Materialized Lake Views or chained notebooks | Manual rewrite (Step 6) |
| `dbt_task` | Notebook with `dbt-fabric` | See [dbt integration](../../features/dbt-fabric-integration.md) |
| `run_job_task` | Invoke Pipeline | Direct map |
| `condition_task` (If/Else) | If Condition | Direct map |
| `for_each_task` | ForEach | Direct map |
| Job parameters | Pipeline parameters / Variable Library | Promote to Variable Library where reused |
| Job triggers (cron) | Pipeline schedule trigger | Direct map |
| Job triggers (file arrival) | Storage event trigger / Eventstream | Re-author |
| Job clusters | Fabric Spark capacity (autoscale) | No explicit cluster — Fabric manages |

> ⚠️ **Gotcha**: **Continuous job triggers** in Databricks (always-on streaming jobs) become **Fabric streaming jobs** running against Eventstream — not Pipelines. The conversion script flags these and points to Tutorial 04 (Real-Time Analytics) for re-authoring.

> 💡 **Tip**: Promote any parameter referenced by ≥ 3 jobs to the **Variable Library**. Cleanup opportunity during migration.

### Step 6 — Migrate Delta Live Tables → Materialized Lake Views

DLT pipelines are declarative. Pure-SQL DLT maps cleanly to **Materialized Lake Views** (MLV — Wave 9 feature). Python DLT pipelines need rewrite.

#### SQL DLT → Materialized Lake View

```sql
-- Databricks DLT (Python or SQL):
CREATE OR REFRESH STREAMING TABLE bronze_slot_telemetry
AS SELECT * FROM cloud_files("/mnt/raw/slots/", "json");

CREATE OR REFRESH LIVE TABLE silver_slot_telemetry
COMMENT "Cleansed slot telemetry"
AS SELECT
    machine_id,
    CAST(event_time AS TIMESTAMP) AS event_time,
    coin_in,
    coin_out
FROM LIVE.bronze_slot_telemetry
WHERE coin_in IS NOT NULL;

-- Fabric Materialized Lake View:
CREATE MATERIALIZED LAKE VIEW silver_slot_telemetry
AS SELECT
    machine_id,
    CAST(event_time AS TIMESTAMP) AS event_time,
    coin_in,
    coin_out
FROM bronze_slot_telemetry
WHERE coin_in IS NOT NULL;
```

#### Python DLT → Scheduled Notebook

If the DLT pipeline uses `@dlt.table` decorators with custom Python logic, rewrite as a scheduled Fabric notebook with explicit `MERGE INTO`:

```python
# Databricks DLT:
# import dlt
# @dlt.table
# @dlt.expect_or_drop("valid_amount", "coin_in > 0")
# def silver_slot_telemetry():
#     return dlt.read_stream("bronze_slot_telemetry")...

# Fabric scheduled notebook with quality enforcement:
df = (spark.readStream.format("delta")
      .table("lh_bronze.bronze_slot_telemetry")
      .filter("coin_in > 0"))  # equivalent to expect_or_drop

(df.writeStream
   .format("delta")
   .outputMode("append")
   .option("checkpointLocation", "Files/checkpoints/silver_slot_telemetry")
   .trigger(availableNow=True)
   .toTable("lh_silver.silver_slot_telemetry"))
```

> ✅ **Verification**: Compare last 7 days of output between DLT pipeline and the migrated MLV / notebook. Row counts and aggregations must match.

> ⚠️ **Gotcha**: DLT **Expectations** with `expect_or_fail` action have no direct MLV equivalent. Migrate as Great Expectations checks in the upstream notebook, or as a `CHECK` constraint when the table is rewritten.

### Step 7 — Migrate MLflow Models

Databricks MLflow → Fabric MLflow is a registry export-import.

```bash
# Step 7a: Export from Databricks
# mlflow-export-import reads DATABRICKS_HOST and DATABRICKS_TOKEN from the environment
pip install mlflow-export-import
export MLFLOW_TRACKING_URI=databricks

export-models \
    --output-dir ./mlflow-export/ \
    --models "fraud_detection,player_ltv,slot_anomaly" \
    --stages "Production,Staging" \
    --notebook-formats SOURCE

# Step 7b: Import to Fabric MLflow
export MLFLOW_TRACKING_URI="$FABRIC_MLFLOW_URI"

import-models --input-dir ./mlflow-export/
```

`01_delta_compatibility.py` also has an `mlflow-sync` command; `python 01_delta_compatibility.py --mock-mode mlflow-sync` shows its output.

| Item | Databricks | Fabric | Migration |
|------|-----------|--------|-----------|
| Tracking server | Managed MLflow | Fabric MLflow (per workspace) | Re-point `MLFLOW_TRACKING_URI` |
| Registered models | UC `models` schema | Fabric Model Registry | `mlflow-export-import` |
| Model versions | Stages (Staging, Production, Archived) | Stages (preserved) | Stages map directly |
| Run artifacts | DBFS / UC Volumes | OneLake `Files/mlflow-artifacts/` | Bulk copy during export |
| Model Serving endpoints | Databricks Model Serving | Fabric Real-Time Endpoints | Re-deploy registered model |
| Feature Store | UC Feature Store | Fabric Lakehouse + Semantic Link | Republish features |

#### ML Model Parity Validation

Score the same hold-out dataset on both platforms; predictions must match within tolerance.

```python
# Validate model parity
import mlflow

mlflow.set_tracking_uri(DATABRICKS_TRACKING_URI)
src_model = mlflow.pyfunc.load_model("models:/fraud_detection/Production")
mlflow.set_tracking_uri(FABRIC_TRACKING_URI)
tgt_model = mlflow.pyfunc.load_model("models:/fraud_detection/Production")

src_pred = src_model.predict(holdout_df)
tgt_pred = tgt_model.predict(holdout_df)

# Classification: exact match expected
assert (src_pred == tgt_pred).all(), "Prediction mismatch!"
# Regression: within 1e-6 tolerance
# np.allclose(src_pred, tgt_pred, atol=1e-6)
```

> ⚠️ **Gotcha**: Models trained on **Photon-specific UDFs** may produce slightly different predictions in Fabric Spark due to floating-point operation ordering. Tolerance ≤ 1e-6 is normal; > 1e-3 is a red flag — investigate.

### Step 8 — Migrate DBSQL → Fabric Warehouse / SQL Endpoint

Two paths depending on workload:

| DBSQL Workload | Recommended Target | Why |
|----------------|--------------------|-----|
| Read-only BI queries on Delta tables | **Fabric SQL endpoint over Lakehouse** | Zero ETL — just query the same Delta |
| Heavy stored procedures, multi-statement transactions | **Fabric Warehouse** | Full T-SQL DDL + DML |
| Power BI Direct Query | **Direct Lake** (preferred) | Read-from-OneLake, no refresh |
| Tabular semantic models | **Fabric semantic model** | Re-author or use Power BI desktop migrate |

DDL conversion via the helper:

```bash
python 04_dbsql_ddl_conversion.py \
    --source-host "$DBSQL_HOST" \
    --target-warehouse "wh-analytics-prod" \
    --target-workspace "$FABRIC_WS_ID" \
    --output-ddl ./output-ddl/
```

The script reads table definitions from Unity Catalog with the token in `DATABRICKS_TOKEN` and writes one `.sql` file per table. It creates nothing. `manual-review.md` lists views, unmapped types and the tables it refused.

| DBSQL Type | Fabric Warehouse Type | Notes |
|-----------|----------------------|-------|
| `BIGINT` | `BIGINT` | Direct |
| `INT` | `INT` | Direct |
| `DECIMAL(p,s)` | `DECIMAL(p,s)` | Direct |
| `STRING` | `VARCHAR(8000)` (sized) | Choose explicit length; `VARCHAR(MAX)` for unbounded |
| `BOOLEAN` | `BIT` | Direct |
| `TIMESTAMP` | `DATETIME2(6)` | Recommended |
| `DATE` | `DATE` | Direct |
| `BINARY` | `VARBINARY(MAX)` | Direct |
| `TINYINT`, `SMALLINT` | `SMALLINT` | Warehouse has no `TINYINT` |
| `FLOAT` | `REAL` | Direct |
| `DOUBLE` | `FLOAT` | Direct |
| `TIMESTAMP_NTZ` | `DATETIME2(6)` | No time zone on either side |
| `ARRAY<T>` | NOT SUPPORTED in Warehouse | Move to Lakehouse + Spark; or normalize |
| `MAP<K,V>` | NOT SUPPORTED | Convert to JSON `VARCHAR(MAX)` |
| `STRUCT<...>` | NOT SUPPORTED | Convert to JSON `VARCHAR(MAX)` |

> 💡 **Tip**: Most BI dashboards backed by DBSQL don't need a Warehouse — point them at the **Lakehouse SQL endpoint** instead. Same Delta tables, no ETL.

### Step 9 — Iceberg Interoperability (UniForm Tables)

If your Databricks tables use **Delta UniForm** (write Delta, expose as Iceberg), the files are still Delta, so a shortcut to the table folder is enough. For a table that exists only as Iceberg, a table shortcut to its folder (the one holding `metadata` and `data`) makes OneLake [generate Delta metadata](https://learn.microsoft.com/fabric/onelake/onelake-iceberg-tables) for it.

```bash
curl -X POST "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$LH_ID/shortcuts" \
    -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
    -d '{
      "path": "Tables",
      "name": "databricks_iceberg",
      "target": {
        "adlsGen2": {
          "location": "https://adlsdb01.dfs.core.windows.net",
          "subpath": "/uniform/iceberg-tables/fact_table",
          "connectionId": "'"$ADLS_CONNECTION_ID"'"
        }
      }
    }'
```

> ✅ **Verification**:
> ```python
> df = spark.read.format("delta").load("Tables/databricks_iceberg")
> print(df.count())  # Match the Databricks query
> ```

> 💡 **Tip**: For read-only consumption from Snowflake, BigQuery, or Trino in parallel, UniForm + Iceberg shortcut means **one copy of data, three engines**.

### Step 10 — Photon vs Fabric Spark — Performance Considerations

| Concern | Databricks Photon | Fabric Spark |
|---------|-------------------|--------------|
| Vectorized engine | Photon (C++ runtime) | Native Execution Engine (NEE) |
| Format optimization | Delta + Photon-aware caching | Delta + V-Order + NEE caching |
| BI workload latency | Sub-second on hot cache | Sub-second on Direct Lake (no cache needed) |
| Function coverage | Wide; some Photon-only | Growing; check NEE coverage matrix |
| Separate billing | Photon cluster surcharge | None — included in F-SKU |

> ⚠️ **Gotcha**: Some Photon-accelerated SQL functions (e.g., `regexp_extract_all`) may run on **JVM Spark** in Fabric (not NEE) — slower for big datasets. Assessment script flags Photon-heavy workloads. For these, plan an extra perf-tuning pass post-migration.

### Step 11 — Unity Catalog → OneLake Catalog (Governance Migration)

Unity Catalog organizes objects as `catalog.schema.table` with grants and lineage. OneLake Catalog provides equivalent capability inside Fabric, with Microsoft Purview for org-wide governance.

| Unity Catalog Concept | Fabric Equivalent | Migration Approach |
|-----------------------|-------------------|--------------------|
| `catalog` | Fabric domain or workspace | Map 1:1 (domain for orgs; workspace for teams) |
| `schema` | Lakehouse / Warehouse | Direct map |
| `table` | Delta table | Direct map |
| `view` | View (T-SQL or Spark) | DDL conversion |
| `volume` | Lakehouse Files section | Copy non-tabular files |
| `function` | Spark UDF / T-SQL function | Re-register |
| `model` | MLflow model | See Step 7 |
| GRANT `SELECT` ON TABLE | OneLake Security row/column policies | Re-author |
| GRANT `MODIFY` | Workspace role (Contributor) | Map principals to roles |
| Lineage | Microsoft Purview lineage | Auto-captured once Purview connected |
| Tags / labels | Sensitivity labels (M365) | Re-apply via Purview |

```bash
# Reads DATABRICKS_HOST and DATABRICKS_TOKEN; lineage also needs --warehouse-id
python 05_unity_catalog_export.py \
    --metastore-id "$UC_METASTORE_ID" \
    --output-dir ./uc-export/

# Outputs:
#   uc-export/catalogs.json
#   uc-export/schemas.json
#   uc-export/tables.json
#   uc-export/grants.json   ← critical for security migration
#   uc-export/lineage.json  ← reference for Purview re-bootstrap
```

> 💡 **Tip**: Connect Microsoft Purview to the Fabric tenant **before** migration. Lineage captures from day one and you don't have to backfill.

### Step 12 — Size Fabric Capacity from DBU Consumption

```bash
python 01_assessment.py --command capacity-recommendation \
    --inventory ./assessment-output/ \
    --dbu-30d ./assessment-output/dbu_consumption_30d.csv
```

The script writes `capacity-recommendation.md` with the F-SKU and the rationale. It averages DBU over the hours that had any usage, then rounds up to the next row of the table below.

#### DBU → CU Rough Sizing (Starting Point — Validate Empirically)

| Databricks Workload (avg active DBU/hr) | Approximate Fabric F-SKU | Notes |
|-----------------------------------------|--------------------------|-------|
| ~1 DBU/hr (small dev) | F8 | One small team |
| ~4 DBU/hr | F16 | Single project, light Power BI |
| ~10 DBU/hr | F32 | Mid-size team, Bronze/Silver/Gold |
| ~25 DBU/hr | F64 | **POC/production baseline** |
| ~50 DBU/hr | F128 | Multi-team, RTI workloads |
| ~100 DBU/hr | F256 | Enterprise scale |
| ~200 DBU/hr | F512 | Multi-LOB |
| ~400 DBU/hr | F1024 | Federation / very large estate |
| ~800 DBU/hr | F2048 | Top-tier enterprise |

> ⚠️ **Gotcha**: This table is a **starting point only**. Photon-DBU and serverless-SQL-DBU consume different ratios in Databricks; in Fabric all draw from the same CU pool plus Power BI users. **Always measure during coexistence and adjust before cutover.**

> 💡 **Tip**: Use [capacity planning best practices](../../best-practices/capacity-planning-cost-optimization.md) for the full sizing methodology and CU smoothing patterns.

### Step 13 — Validate Migration

Validation runs four categories of checks: row counts, content hashes, query parity, and ML model parity.

```bash
python 06_validation_suite.py \
    --source-databricks-host "$DATABRICKS_HOST" \
    --source-databricks-token-env DATABRICKS_TOKEN \
    --source-warehouse-id "$DATABRICKS_WAREHOUSE_ID" \
    --target-workspace "$FABRIC_WS_ID" \
    --target-warehouse "$FABRIC_WAREHOUSE_ID" \
    --tables-yaml ./tables-to-validate.yaml \
    --models-yaml ./models-to-validate.yaml \
    --output-report ./validation-report.html
```

`tables-to-validate.yaml` lists the tables. `key` orders and matches the sample, and `columns` and `aggregates` are optional:

```yaml
tables:
  - source: main.gold.fact_slot_revenue   # Databricks name
    target: gold.fact_slot_revenue        # Fabric name
    key: [machine_id, day]
    columns: [machine_id, day, revenue]
    aggregates:
      - name: total revenue
        source_sql: SELECT SUM(revenue) FROM main.gold.fact_slot_revenue
        target_sql: SELECT SUM(revenue) FROM gold.fact_slot_revenue
```

`models-to-validate.yaml` lists the models. `holdout` is a CSV file that both models score:

```yaml
models:
  - name: fraud_detection
    type: classification                  # or regression
    source_uri: models:/fraud_detection/Production
    target_uri: models:/fraud_detection/Production
    target_tracking_uri: <your Fabric MLflow URI>
    holdout: ./holdout.csv
```

The content hash covers a key-ordered sample (`--sample-size`, default 1000 rows), with values normalised in Python because the two engines format numbers and timestamps differently. The report states the sample size. A model counts as one asset in the 95% rule.

#### Four-Tier Validation

```
Tier 1: ROW COUNT       ──▶  count(*) match per table
Tier 2: CONTENT HASH    ──▶  hash of a key-ordered sample, computed in Python
Tier 3: QUERY PARITY    ──▶  representative aggregations match within tolerance
Tier 4: MODEL PARITY    ──▶  predictions on hold-out match within tolerance
```

| Check | Pass Threshold | Action on Fail |
|-------|----------------|----------------|
| Row count | exact match | Re-run incremental load, check filter predicates |
| Content hash | 100% match of the sample | Investigate type conversion / NULL handling / collation |
| Aggregation parity | within 0.001% | Type precision review |
| Query latency | within 2× source p95 | Tune V-Order, partitioning, NEE-eligible rewrites |
| Model prediction parity (classification) | exact match | Investigate Photon-only function in featurization |
| Model prediction parity (regression) | within 1e-6 | Check float ordering; usually safe |

> ✅ **Verification**: All four tiers pass for ≥ 95% of in-scope assets before declaring migration complete.

### Step 14 — Coexistence Period (2-4 Weeks)

During coexistence:
- Both Databricks and Fabric read the same OneLake-shortcut Delta tables
- Writes go to **one truth** — pick Fabric early; replicate read-only mirror to Databricks if needed
- BI repoints to Fabric (Direct Lake); Databricks SQL warehouses suspended for cost savings
- Daily validation report confirms parity

> 💡 **Tip**: Pause expensive Databricks job clusters and DBSQL warehouses during coexistence to halve coexistence-period cost. They're not running production traffic — Fabric is.

### Step 15 — Cutover

When validation has been green for 7 consecutive days:

1. **Freeze Databricks** — pause Workflows, set Unity Catalog tables to read-only
2. **Final delta sync** — capture last incremental changes
3. **Switch BI** — repoint Power BI workspaces to Fabric semantic models / Direct Lake
4. **Switch consumers** — apps, APIs, dbt projects to Fabric endpoints
5. **Switch ML serving** — re-route inference traffic to Fabric Real-Time Endpoints
6. **Monitor for 48 hours** — close on-call bridge after no incidents
7. **Decommission** (Step 16)

### Step 16 — Decommission Databricks

```bash
# After 30-day grace period with all validation green:

# 1. Disable all Workflows
databricks jobs list --output JSON | jq -r '.jobs[].job_id' \
  | xargs -I {} databricks jobs delete --job-id {}

# 2. Stop and pin DBSQL warehouses (no auto-restart)
databricks warehouses list --output JSON | jq -r '.warehouses[].id' \
  | xargs -I {} databricks warehouses stop --id {}

# 3. Backup workspace metadata for audit
python 07_backup_databricks_metadata.py \
    --databricks-host "$DATABRICKS_HOST" \
    --databricks-token-env DATABRICKS_TOKEN \
    --output ./databricks-backup/

# 4. After 90 more days, delete clusters + DBSQL warehouses
# 5. After 180 days total, delete workspace if no other workloads remain
```

> ⚠️ **Gotcha**: The backup replaces values under secret-like names with `***`, but saves notebook source as it is. Keep the folder private.

> ⚠️ **Gotcha**: ADLS Gen2 / S3 storage referenced by OneLake shortcuts is **NOT decommissioned** — Fabric reads in place. Only the Databricks compute + control plane is removed. If you also want to retire the storage account, copy data to OneLake first via Step 3 Option B.

---

## ✅ Verification (Final Checklist)

- [ ] All in-scope Databricks Delta tables accessible via Fabric Lakehouse / Warehouse
- [ ] Four-tier validation (row count + hash + query + model) green for 7+ consecutive days
- [ ] OneLake shortcuts to ADLS Gen2 / S3 reading at performance parity
- [ ] All Databricks notebooks ported, `dbutils` replaced with `notebookutils`
- [ ] All Databricks Workflows converted to Fabric Pipelines
- [ ] All DLT pipelines mapped to Materialized Lake Views or scheduled notebooks
- [ ] MLflow registry exported from Databricks and imported to Fabric MLflow
- [ ] Model serving endpoints redeployed as Fabric Real-Time Endpoints
- [ ] DBSQL workloads on Fabric Warehouse / SQL endpoint with Power BI repointed
- [ ] Unity Catalog grants re-authored as OneLake Security policies
- [ ] Microsoft Purview connected; lineage captured
- [ ] F-SKU sized correctly (CU usage in steady-state band — see [SLO/SLI doc](../../best-practices/operations/slo-sli-fabric.md))
- [ ] Databricks Workflows disabled, DBSQL warehouses stopped
- [ ] Cutover postmortem published
- [ ] DBU spend → CU spend cost reduction realized

---

## 🧹 Cleanup

This tutorial creates assessment artifacts in `./assessment-output/`, conversion artifacts in `./fabric-notebooks/` and `./fabric-pipelines/`, and a metadata backup in `./databricks-backup/`. Retain for audit; archive to long-term storage.

If your assessment ran against a real Databricks workspace, the read-only API calls leave no trace. No rollback needed.

---

## 🚦 Next Steps

- **[Tutorial 43 — Redshift → Fabric](../43-redshift-to-fabric/README.md)** — for shops also retiring AWS Redshift
- **[Tutorial 44 — BigQuery → Fabric](../44-bigquery-to-fabric/README.md)** — for GCP exits
- **[Migration Patterns Best Practices](../../best-practices/migration-patterns.md)** — cross-source patterns
- **[Spark Runtime Migration](../../best-practices/spark-runtime-migration.md)** — DBR → Fabric Spark Runtime details
- **[OneLake Iceberg Interop](../../features/onelake-iceberg-interop.md)** — UniForm and cross-engine reads
- **[dbt Fabric Integration](../../features/dbt-fabric-integration.md)** — for shops migrating dbt projects
- **[fabric-cicd Deployment](../../best-practices/fabric-cicd-deployment.md)** — automate the deployment of migrated artifacts

---

## 🛠️ Troubleshooting

| Issue | Cause | Resolution |
|-------|-------|------------|
| OneLake shortcut shows 0 rows from ADLS | Workspace Identity lacks Storage Blob Data Reader | Grant role on storage account or container |
| `dbutils` is undefined in Fabric notebook | Databricks-specific module | Apply shim from Step 4 OR replace with `notebookutils` |
| `%conda install` fails in Fabric | `%conda` not supported | Use Environment file conda dependencies, or `%pip install` |
| Photon-only function fails on Fabric | Function not in NEE coverage | Rewrite using portable Spark SQL; flag in assessment |
| MLflow import errors on `models/<n>/MLmodel` | Stage encoding differences across MLflow versions | Pin `mlflow-export-import` to same major MLflow version on both sides |
| DLT `expect_or_fail` has no equivalent | DLT-specific quality control | Add Great Expectations checkpoint upstream; or `CHECK` constraint |
| Row counts off by ~1% post-migration | Time-zone drift on partitioned timestamps | Cast partition columns to `TIMESTAMP_NTZ` explicitly |
| Direct Lake fallback to DirectQuery | Schema not V-Ordered or unsupported types | Run `OPTIMIZE table VORDER`; check VARCHAR(MAX) usage |
| Cluster init script broke on migration | Init scripts not portable | Repackage as Fabric Environment custom library |
| F-SKU throttles after cutover | Concurrent BI users + Spark + ML draw same CU pool | Scale F-SKU; review [throttling runbook](../../runbooks/capacity-throttling-response.md) |

---

## 📁 Key Files Referenced

| Step | File |
|------|------|
| 1, 2, 12 | `tutorials/42-databricks-to-fabric/01_assessment.py` |
| 3 | `tutorials/42-databricks-to-fabric/01_delta_compatibility.py` |
| 4 | `tutorials/42-databricks-to-fabric/02_notebook_migration.py` |
| 5 | `tutorials/42-databricks-to-fabric/02_workflow_migration.md` |
| 5 | `tutorials/42-databricks-to-fabric/03_workflow_migration.py` |
| 7 | `mlflow-export-import` (Step 7), or `tutorials/42-databricks-to-fabric/01_delta_compatibility.py ... mlflow-sync` |
| 8 | `tutorials/42-databricks-to-fabric/04_dbsql_ddl_conversion.py` |
| 11 | `tutorials/42-databricks-to-fabric/05_unity_catalog_export.py` |
| 13 | `tutorials/42-databricks-to-fabric/06_validation_suite.py` |
| 16 | `tutorials/42-databricks-to-fabric/07_backup_databricks_metadata.py` |
| All | `data_generation/generators/migration/databricks_workload_inventory.py` |

---

## 📚 References

### Databricks Documentation
- [Databricks REST API reference](https://docs.databricks.com/api/)
- [Unity Catalog overview](https://docs.databricks.com/data-governance/unity-catalog/index.html)
- [Delta Live Tables](https://docs.databricks.com/delta-live-tables/index.html)
- [MLflow on Databricks](https://docs.databricks.com/mlflow/index.html)

### Microsoft Documentation
- [Fabric migration guide (Databricks)](https://learn.microsoft.com/fabric/fundamentals/migration)
- [OneLake shortcuts](https://learn.microsoft.com/fabric/onelake/onelake-shortcuts)
- [Fabric Spark runtime](https://learn.microsoft.com/fabric/data-engineering/runtime)
- [Fabric MLflow](https://learn.microsoft.com/fabric/data-science/mlflow-autologging)
- [Materialized Lake Views](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/overview-materialized-lake-view)

### Related Tutorials & Docs
- [Tutorial 41 — Synapse → Fabric](../41-synapse-to-fabric/README.md) (Wave 4 anchor)
- [Tutorial 24 — Snowflake → Fabric](../24-snowflake-to-fabric/README.md)
- [Tutorial 10 — Teradata → Fabric](../10-teradata-migration/README.md)
- [Migration Patterns](../../best-practices/migration-patterns.md)
- [Spark Runtime Migration](../../best-practices/spark-runtime-migration.md)
- [OneLake Iceberg Interop](../../features/onelake-iceberg-interop.md)
- [dbt Fabric Integration](../../features/dbt-fabric-integration.md)
- [Capacity Planning](../../best-practices/capacity-planning-cost-optimization.md)
- [fabric-cicd Deployment](../../best-practices/fabric-cicd-deployment.md)

---

[⬆️ Back to Top](#tutorial-42-databricks--microsoft-fabric-migration) | [📚 Tutorial Index](../index.md) | [🏠 Home](../../index.md)
