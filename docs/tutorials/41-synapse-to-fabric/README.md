[Home](../../index.md) > [Tutorials](../index.md) > Synapse Analytics to Fabric Migration

# 🔷 Tutorial 41: Azure Synapse Analytics → Microsoft Fabric Migration {#tutorial-41-azure-synapse-analytics--microsoft-fabric-migration}

> **Last Updated**: 2026-04-27 | **Phase**: 14 (Wave 4) | **Anchor for Wave 4 Migration Tutorials**
> **Status**: ✅ Final | **Maintainer**: Platform Team

<div align="center" markdown>

![Difficulty](https://img.shields.io/badge/Difficulty-Advanced-red?style=for-the-badge)
![Category](https://img.shields.io/badge/Category-Migration-blue?style=for-the-badge)
![Time](https://img.shields.io/badge/Time-180--240%20min-orange?style=for-the-badge)
![Phase](https://img.shields.io/badge/Phase-14%20Wave%204-green?style=for-the-badge)

</div>

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

---

## 🔷 Tutorial 41: Azure Synapse Analytics → Microsoft Fabric Migration

| | |
|---|---|
| **Difficulty** | ⭐⭐⭐ Advanced |
| **Time** | ⏱️ 180-240 minutes |
| **Focus** | Most-asked enterprise migration: Synapse Dedicated SQL pool, Spark pool, ADLS Gen2, Synapse Pipelines → Fabric Warehouse, Fabric Spark, OneLake, Fabric Data Pipelines |

---

## 📊 Progress Tracker

| Tutorial | Status |
|----------|:------:|
| 00 — Environment Setup → 38 — DOJ Justice | ✅ Complete (Phases 1-13) |
| **41 — Synapse → Fabric (this tutorial)** | 🔵 **YOU ARE HERE** |
| 42 — Databricks → Fabric | ⬜ |
| 43 — Redshift → Fabric | ⬜ |
| 44 — BigQuery → Fabric | ⬜ |
| 45 — On-Prem SSAS/SSIS/SSRS → Fabric | ⬜ |

| Navigation | |
|---|---|
| ⬅️ **Previous** | [40 — RAG Production](../40-rag-production/README.md) |
| ➡️ **Next** | [42 — Databricks → Fabric](../42-databricks-to-fabric/README.md) |

---

## 📖 Overview

Azure Synapse Analytics → Fabric is the **most-asked migration** because Synapse and Fabric share Microsoft DNA — but the architectural differences are real. This tutorial walks through migrating each Synapse workload type into its Fabric equivalent, with assessment scripts, schema-conversion tools, and validation patterns.

### Why Migrate from Synapse to Fabric?

| Concern | Synapse Behavior | Fabric Behavior |
|---------|------------------|-----------------|
| **Compute model** | DWU per workload, fixed pools | CU pool shared across all workloads |
| **Storage** | ADLS Gen2 separate from compute | OneLake unified, no copy needed |
| **Spark + SQL together** | Two separate engines, separate billing | Unified, V-Order Delta works for both |
| **BI integration** | Power BI Premium connector or DirectQuery | Direct Lake (no copy, no refresh) |
| **Real-time** | Add-on Stream Analytics, Event Hubs | Eventstream + Eventhouse native |
| **Lifecycle** | Microsoft is investing in Fabric, not Synapse | Synapse SQL pools enter sustaining mode |

### What This Tutorial Covers

1. Inventory + complexity scoring of your Synapse workspace
2. T-SQL schema conversion (Synapse → Fabric Warehouse)
3. ADLS Gen2 → OneLake shortcut migration (no data copy)
4. Spark pool → Fabric Spark notebook migration
5. Synapse Pipeline → Fabric Data Pipeline conversion
6. DWU → CU sizing
7. Validation: row counts, hashes, query parity, performance benchmarks
8. Coexistence pattern (Synapse + Fabric in parallel until cutover)
9. Cutover playbook
10. Decommissioning checklist

---

## 🎯 Learning Objectives

By the end of this tutorial, you will be able to:

- [ ] Run a comprehensive Synapse workspace inventory and complexity score
- [ ] Translate Synapse Dedicated SQL pool DDL to Fabric Warehouse DDL (and identify what won't translate)
- [ ] Migrate ADLS Gen2 storage to OneLake using shortcuts (no data movement)
- [ ] Convert Synapse Spark notebooks to Fabric notebooks
- [ ] Convert Synapse Pipelines to Fabric Data Pipelines
- [ ] Size F-SKU capacity from existing DWU + Spark pool consumption
- [ ] Validate migrated workloads via row count + hash + query parity
- [ ] Establish a coexistence period for risk-free cutover
- [ ] Decommission Synapse safely without data loss

---

## 🏗️ Reference Architecture

```mermaid
flowchart LR
    subgraph Synapse["🔷 Source: Azure Synapse Analytics"]
        SDP[(Dedicated SQL Pool)]
        SSP[Spark Pool]
        SPIPE[Synapse Pipelines]
        SADLS[(ADLS Gen2)]
        SSA[Stream Analytics]
    end

    subgraph Fabric["⚡ Target: Microsoft Fabric"]
        FW[(Fabric Warehouse)]
        FS[Fabric Spark]
        FPIPE[Fabric Pipelines]
        OL[(OneLake)]
        EVS[Eventstream + Eventhouse]
    end

    subgraph Migration["🔄 Migration Layer"]
        Assess[Assessment Script]
        Convert[Schema Converter]
        Shortcut[OneLake Shortcut]
        Validate[Validation Suite]
    end

    SDP --> Assess
    SSP --> Assess
    SPIPE --> Assess
    Assess --> Convert
    Convert --> FW
    Convert --> FS
    Convert --> FPIPE
    SADLS -->|shortcut, no copy| Shortcut
    Shortcut --> OL
    SSA --> EVS
    FW --> Validate
    FS --> Validate
    FPIPE --> Validate
    OL --> Validate
```

### Component Mapping (the canonical reference)

| Synapse Component | Fabric Equivalent | Migration Approach |
|-------------------|-------------------|--------------------|
| Dedicated SQL pool (DWUs) | Fabric Warehouse (CUs) | DDL conversion + CTAS bulk load |
| Serverless SQL pool | Fabric SQL endpoint over Lakehouse | Often direct (T-SQL → Lakehouse SQL) |
| Spark pool | Fabric Spark + notebooks | Notebook code mostly portable |
| Synapse Pipelines | Fabric Data Pipelines | Activities mostly compatible (some renamed) |
| Mapping Data Flows | Fabric Dataflow Gen2 (MDF transforms, GA) | Assess, then use the built-in upgrade for eligible pipelines; redesign unsupported transformations (see Step 6) |
| ADLS Gen2 (linked) | OneLake shortcut | **No data movement needed** |
| Synapse Studio notebooks | Fabric notebooks | Minor API tweaks (`mssparkutils` shim) |
| Spark Job Definitions | Fabric Spark Job Definitions | Direct port |
| Synapse Link for Cosmos DB | Fabric Mirroring for Cosmos DB | Re-configure mirror |
| Linked services | Connections | Recreate; secrets to Key Vault |
| Stream Analytics | Eventstream + Eventhouse | Re-author logic |
| Synapse Pipeline triggers | Fabric Pipeline schedules | Direct |

---

## 📋 Prerequisites

- [ ] Tutorial 00 (Environment Setup) complete
- [ ] Tutorials 01-03 (Bronze/Silver/Gold medallion) understood
- [ ] Tutorial 12 (CI/CD) for fabric-cicd
- [ ] Tutorial 13 (Migration Planning) for governance overview
- [ ] **Source**: Existing Azure Synapse Analytics workspace (read access at minimum)
- [ ] **Target**: Fabric F64+ capacity provisioned
- [ ] Service Principal with `Synapse Administrator` on source + `Workspace Admin` on target
- [ ] Azure CLI ≥ 2.60 with `synapse` extension
- [ ] PowerShell 7.x with `Az.Synapse` and `Az.Fabric` modules
- [ ] Estimated 2-4 hours active time + multi-day coexistence period

---

## 🚀 Step-by-Step

### Step 1 — Assess Your Synapse Workspace

Run the assessment script to inventory tables, pipelines, notebooks, and complexity.

To try the scripts without a Synapse workspace, add `--mock-mode` to `01_assessment.py inventory` (after the word `inventory`), `02_schema_conversion.py`, `04_validation_suite.py` or `05_backup_synapse_metadata.py`. The `wave-plan` and `capacity-recommendation` commands take no `--mock-mode`: they read the `inventory.csv` that a mock inventory writes.

```bash
cd docs/tutorials/41-synapse-to-fabric/
pip install azure-mgmt-synapse azure-synapse-artifacts azure-identity six
export AZURE_SUBSCRIPTION_ID="<subscription-id>"
python 01_assessment.py inventory \
    --synapse-workspace "syn-prod-ws01" \
    --resource-group "rg-analytics-prod" \
    --output-dir "./assessment-output"
```

> ✅ **Verification**: Output directory contains:
> - `inventory.csv` — every table, pipeline, notebook with size + last-used + dependency count
> - `complexity_scores.csv` — per-workload "Easy / Medium / Hard / Very Hard" classification
> - `dependency_graph.json` — what depends on what (used for migration ordering)
> - `unsupported_features.md` — Synapse features that don't have a 1:1 Fabric equivalent

> 💡 **Tip**: Run assessment **monthly** during the migration project. New tables, new dependencies, and dropped objects all show up here.

### Step 2 — Plan Migration Wave Order

Use the dependency graph to plan migration waves. Migrate leaves first, roots last.

```bash
python 01_assessment.py wave-plan \
    --inventory ./assessment-output/inventory.csv \
    --max-wave-effort-days 10
```

The tool produces `migration-waves.md` with:
- Wave 1: Independent reference tables, no consumers
- Wave 2: Bronze tables (Synapse staging → Fabric Bronze)
- Wave 3: Silver / dimension tables
- Wave 4: Gold / fact tables
- Wave 5: BI semantic models, Power BI rebinding
- Wave 6: Decommission Synapse

> ⚠️ **Gotcha**: If your Synapse has cross-database queries (linked Synapse SQL pools), those become **cross-Lakehouse / cross-Warehouse queries** in Fabric. Plan to migrate the database boundary together to avoid mid-migration latency spikes.

### Step 3 — Convert Schemas (Dedicated SQL Pool → Fabric Warehouse)

```bash
python 02_schema_conversion.py \
    --source-conn "Server=tcp:syn-prod-ws01.sql.azuresynapse.net;..." \
    --target-warehouse "wh-analytics-prod" \
    --target-workspace "ws-analytics-prod" \
    --output-ddl ./output-ddl/
```

The script:
1. Reads source schema via `INFORMATION_SCHEMA` queries
2. Translates types (most are direct; flags incompatibilities)
3. Removes Synapse-specific clauses (`DISTRIBUTION = HASH(...)`, `CLUSTERED COLUMNSTORE INDEX`) — Fabric Warehouse handles these automatically
4. Generates Fabric Warehouse DDL with comments noting changes
5. Writes per-table `CREATE TABLE` to `output-ddl/{schema}.{table}.sql`

#### Type Conversion Table

| Synapse Type | Fabric Warehouse Type | Notes |
|--------------|----------------------|-------|
| `bigint` | `bigint` | Direct |
| `int` | `int` | Direct |
| `tinyint` | `smallint` | Fabric Warehouse has [no `tinyint`](https://learn.microsoft.com/fabric/data-warehouse/data-types) |
| `decimal(p,s)` | `decimal(p,s)` | Direct |
| `nvarchar(n)`, `nchar(n)` | `varchar(3n)`, `char(3n)` | Fabric counts `n` in [bytes](https://learn.microsoft.com/sql/t-sql/data-types/char-and-varchar-transact-sql?view=fabric), not characters. UTF-8 needs up to 3 bytes for each unit that `nvarchar` counts, so the script triples `n`, or uses `varchar(max)` when `3n` is over 8,000. If a column holds only ASCII, set it back to `n` |
| `nvarchar(max)` | `varchar(max)` | Direct |
| `datetime` | `datetime2(6)` | Recommended upgrade |
| `datetime2(n)` | `datetime2(n)`, at most `datetime2(6)` | The script warns when it reduces `datetime2(7)` |
| `time(n)` | `time(6)` | Direct |
| `uniqueidentifier` | `uniqueidentifier` | Direct |
| `binary(n)` | `varbinary(n)` | Recommended |
| `image` / `text` | `varchar(max)` / `varbinary(max)` | Deprecated — replace |
| `xml` | NOT SUPPORTED | Convert to `varchar(max)` + JSON |
| `geography`, `geometry` | NOT SUPPORTED in Warehouse | Use Lakehouse + `sedona` |
| `hierarchyid` | NOT SUPPORTED | Convert to materialized path string |
| `sql_variant` | NOT SUPPORTED | Convert to `varchar(max)` + type column |

#### Synapse-Specific Features to Remove

| Synapse Feature | Action |
|-----------------|--------|
| `DISTRIBUTION = HASH/REPLICATE/ROUND_ROBIN` | Remove — Fabric handles automatically |
| `CLUSTERED COLUMNSTORE INDEX` | Remove — Fabric uses Delta + V-Order |
| `WITH (HEAP)` / `CLUSTERED INDEX` | Remove |
| `EXTERNAL TABLE` over PolyBase | Convert to OneLake shortcut + Lakehouse table |
| `MASTER KEY` / column encryption | Migrate to OneLake Security + sensitivity labels |
| `WORKLOAD GROUP` / Resource governor | Use Fabric workspace + capacity assignment |

> ✅ **Verification**:
> ```sql
> -- Run in Fabric Warehouse SQL endpoint
> SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE';
> -- Should equal source Synapse table count (excluding NOT SUPPORTED rows)
> ```

> 💡 **Tip**: Synapse-specific `OPTION` hints (`HASH JOIN`, `LABEL`, etc.) almost never need to be kept. Fabric optimizer is different.

### Step 4 — Migrate Storage (ADLS Gen2 → OneLake)

This is the **biggest win** in the migration. Don't copy data. Use OneLake shortcuts.

Create the shortcut in the Lakehouse UI (**Get data > New shortcut > Azure Data Lake Storage Gen2**), or with the OneLake shortcuts REST API ([Create Shortcut](https://learn.microsoft.com/rest/api/fabric/core/onelake-shortcuts/create-shortcut)):

```bash
# REST; $TOKEN is a Fabric API access token you obtained
curl -X POST "https://api.fabric.microsoft.com/v1/workspaces/$WS_ID/items/$LH_ID/shortcuts" \
    -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
    -d '{
      "path": "Files",
      "name": "synapse-data-lake",
      "target": {
        "adlsGen2": {
          "location": "https://youraccount.dfs.core.windows.net",
          "subpath": "/yourcontainer/path",
          "connectionId": "'"$ADLS_CONNECTION_ID"'"
        }
      }
    }'
```

Do not use an `az fabric onelake-shortcut` command or a `Microsoft.Fabric/workspaces/items/shortcuts` Bicep resource: neither is documented. The request shape above follows the AdlsGen2 example on the Create Shortcut page. It has not been run in Fabric.

**Why this is huge:**
- Petabyte-scale data is *not* copied
- Source ADLS retains full backup
- Fabric reads in place at OneLake performance
- Zero downtime
- Bidirectional during coexistence (Synapse and Fabric both read same data)

> ✅ **Verification**: Query a sample table in Fabric and compare row count to Synapse.
> ```python
> # Fabric notebook
> df = spark.read.format("delta").load("Files/synapse-data-lake/customer")
> print(df.count())
> ```

> ⚠️ **Gotcha**: If Synapse stored data as Parquet (not Delta), you'll need to **convert to Delta** when reading into Fabric Lakehouse Tables. Convert via `CONVERT TO DELTA` SQL or rewrite via PySpark.

### Step 5 — Migrate Synapse Spark Notebooks

Synapse and Fabric Spark are very similar. Most notebooks port with minor changes.

#### Conversion Checklist

| Synapse Pattern | Fabric Pattern |
|-----------------|----------------|
| `mssparkutils` (Synapse) | `notebookutils.mssparkutils` (Fabric) — same API mostly |
| `linkedService = "..."` | `notebookutils.credentials.getToken(...)` |
| Spark config via Synapse Studio | Environment file + Variable Library |
| `%%spark` magic | `%%spark` (works) |
| Notebook → Pipeline activity | Same — just point to new notebook |

```python
# Synapse:
data = mssparkutils.fs.ls("abfss://...")

# Fabric:
from notebookutils import mssparkutils
data = mssparkutils.fs.ls("abfss://...")
```

> ✅ **Verification**: Run the migrated notebook end-to-end. Output should match Synapse output (within floating-point tolerance for aggregations).

> 💡 **Tip**: Use Fabric's notebook **environment files** (Wave 7 doc landing soon) to pin library versions for reproducibility.

### Step 6 — Migrate Synapse Pipelines → Fabric Data Pipelines

Follow the [pipeline migration and cutover guide](03_pipeline_migration.md).

Use the [official Synapse pipeline migration experience (preview)](https://learn.microsoft.com/azure/data-factory/how-to-upgrade-your-azure-synapse-analytics-pipelines-to-fabric-data-factory) to assess compatibility before migrating a nonproduction pilot:

1. Migrate dependent notebooks and Spark job definitions first.
2. Review the assessment's activity-level compatibility findings; do not assume an equivalent activity guarantees identical behavior.
3. Map and validate Fabric connections, credentials, parameters, expressions, and target items.
4. Keep triggers disabled while testing outputs, retries, failure paths, and replay behavior.
5. Enable approved triggers only after reconciliation and cutover sign-off.

#### Mapping Data Flows: MDF transforms and the built-in upgrade (GA)

> **Capability refresh note (2026-12-04).** Mapping data flow (MDF) transforms in Dataflow Gen2 and the built-in Mapping Data Flow migration experience are **generally available** (Fabric release notes, Nov 2026; both Learn articles open with a GA statement). Verified on 2026-12-04 against [Mapping data flow transforms in Dataflow Gen2](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms) and [Upgrade ADF pipelines with Mapping Data Flows to Fabric](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms-upgrade). **Not executed in Fabric.**

What Learn documents:

- The built-in upgrade converts supported Mapping Data Flows to **MDF transforms in Dataflow Gen2** and upgrades the referenced pipelines to Fabric pipelines together. The upgrade article walks through the **Azure Data Factory** path (View in Fabric, **Assess and upgrade**, review connections, start the upgrade); the transforms article says Azure Data Factory and Synapse Mapping Data Flows can be migrated. Source-specific Synapse screens are not described separately, so verify them in your workspace.
- The assessment is read-only. Pipelines marked **Review** need remediation before upgrading, and only eligible pipelines should be selected. Source pipelines and data flows stay unchanged; upgraded items land in a folder prefixed with the source factory name.
- The entry screens still carry **(Preview)** labels (for example *View in Fabric (Preview)* and *Start upgrade (Preview)*), and the Synapse pipeline article's related-content link still labels the MDF article "(preview)". That is a labelling lag against the GA statements: an **unresolved documentation conflict**, so treat the screen labels as authoritative for what you see and record them.
- **Limitations of MDF transforms:** flowlets, the Data Flow Library and user-defined functions are not supported; MDF transforms run only through the pipeline **Dataflow activity** (only **Save** is available in Dataflow Gen2, not run); managed virtual network private endpoints are not supported at GA; **on-premises and VNet data gateways are not supported**; execution is Spark-based and not every Mapping Data Flow capability exists. Dataflow Gen2 pricing applies ([pricing](https://learn.microsoft.com/fabric/data-factory/pricing-dataflows-gen2)). Unsupported transformations still require redesign.
- Validate before cutover: row counts, schema and null handling, upsert and delete behavior, parameters, idempotent reruns, and runtime (do not assume identical duration).

Walkthrough with a local classification simulation: [Capability refresh 05: migration assessment](../capability-refresh/data-movement/05-migration-assessment/README.md).

#### Optional: AI-assisted migration skills (public preview)

[Skills for Microsoft Fabric](https://learn.microsoft.com/fabric/fundamentals/skills-for-fabric-overview) are reusable instruction files for AI coding tools (GitHub Copilot CLI, VS Code, Claude Code, Cursor); the [discover page](https://learn.microsoft.com/fabric/fundamentals/skills-for-fabric-discover) lists a **Migration** area covering Azure Databricks, Azure Synapse Analytics, Azure HDInsight and Synapse pipelines. The Fabric release notes describe *AI-assisted Synapse to Fabric migration skills (Preview)* as moving Synapse Spark pools, lake databases, notebooks, Spark job definitions and Data Factory pipelines from the command line by using REST APIs, with lift-and-shift and migrate-and-modernize paths and a **read-only assessment step**. Skills are static knowledge, so an AI agent decides what to call: keep this tutorial's manual, reviewed steps as the controlled path, run the read-only assessment first, use a nonproduction target, and review every generated change. This repository has not run them (**not executed in Fabric**), and the skill names and commands are not reproduced here because they live in the [microsoft/skills-for-fabric](https://github.com/microsoft/skills-for-fabric) repository and can change.

Pipeline parameters do not automatically become variable library entries. Evaluate shared environment configuration separately, and test parameter behavior in each migrated pipeline.

### Step 7 — Size Fabric Capacity from Synapse Consumption

```bash
python 01_assessment.py capacity-recommendation \
    --inventory ./assessment-output/inventory.csv \
    --dwu-baseline 5000 \
    --spark-pool-vcores 200 \
    --query-history-csv ./synapse-query-history.csv
```

Output: F-SKU recommendation with rationale.

#### DWU → CU Rough Sizing (Starting Point — Validate Empirically)

| Synapse Workload | Approximate Fabric F-SKU |
|------------------|--------------------------|
| DW100c | F8 |
| DW500c | F32 |
| DW1000c | F64 |
| DW3000c | F128 |
| DW6000c | F256 |
| DW7500c | F512 |
| DW15000c | F1024 |
| DW30000c | F2048 |

> ⚠️ **Gotcha**: This is a starting point only. Spark pool consumption + Power BI usage + real-time workloads all draw from the same CU pool in Fabric. Always run a parallel measurement during coexistence.

### Step 8 — Validate Migration {#step-8--validate-migration}

The validation script compares each table listed in a YAML file: row count, a hash of sampled rows, your aggregate queries and their latency.

```bash
pip install pyodbc azure-identity PyYAML
export SYN_CONN="Driver={ODBC Driver 18 for SQL Server};Server=tcp:syn-prod-ws01.sql.azuresynapse.net,1433;Database=<pool>;Authentication=ActiveDirectoryInteractive;Encrypt=yes"
python 04_validation_suite.py \
    --source-conn-env SYN_CONN \
    --target-warehouse "$FAB_WH_ID" \
    --target-workspace "$FAB_WS_ID" \
    --tables-yaml ./tables-to-validate.yaml \
    --output-report ./validation-report.html
```

| Option | Meaning |
|--------|---------|
| `--source-conn-env` | Name of the environment variable that holds the Synapse ODBC connection string. Default `SYN_CONN` |
| `--target-warehouse`, `--target-workspace` | Fabric warehouse ID and workspace ID (GUIDs) |
| `--tables-yaml` | Tables to compare |
| `--output-report` | HTML report path. Default `./validation-report.html`. It lists the key values of rows that differ |
| `--sample-size` | Rows hashed per table. Default 1000 |
| `--mock-mode` | Built-in sample data; no source, target or YAML file needed |

The script exits 0 when at least 95% of the tables pass, 3 when fewer do, and 1 on bad input or a failed connection.

`tables-to-validate.yaml` looks like this:

```yaml
tables:
  - source: dbo.fact_sales          # one to three part name
    target: dbo.fact_sales
    key: [sale_id]                  # required list; orders and matches the sample
    columns: [sale_id, amount]      # optional; default is every column
    aggregates:                     # optional
      - name: total amount
        source_sql: SELECT SUM(amount) FROM dbo.fact_sales
        target_sql: SELECT SUM(amount) FROM dbo.fact_sales
```

Aggregate SQL must be a single `SELECT` or `WITH` statement. It runs as written, so use read-only credentials.

> ⚠️ **Not run against a real source.** The live path of this script has not been run against a Synapse pool or a Fabric warehouse. Try it on a nonproduction system first.

#### Three-Tier Validation

```
   Tier 1: ROW COUNT     ─────▶  count(*) match per table
   Tier 2: SAMPLED HASH  ─────▶  rows matched by key; values normalised in Python, then SHA-256 hashed
   Tier 3: QUERY PARITY  ─────▶  your aggregate queries match within tolerance
```

Tier 2 reads the first rows in key order from both sides and hashes them in Python, because number and timestamp formatting differs between engines. It does not cover rows outside the sample. If the two engines sort string keys differently, the samples can hold different rows and show as a mismatch.

| Check | Pass Threshold | Action on Fail |
|-------|----------------|----------------|
| Row count | exact match | Re-run incremental load, check filter predicates |
| Content hash | every sampled row matches | Investigate type conversion or NULL handling |
| Aggregation parity | within 0.001% (floating point) | Type precision review |
| Query latency | target p95 within 2× source p95 (aggregate queries, 3 runs) | Tune V-Order, partition strategy, query plan |

> ✅ **Verification**: At least 95% of in-scope tables pass every check before you declare the migration complete.

### Step 9 — Coexistence Period (Run Both for 2-4 Weeks)

During coexistence:
- Both Synapse and Fabric read the same OneLake-shortcut data
- Writes go to **both** systems (idempotent design helps; or use Fabric as truth, replicate to Synapse one-way)
- BI reports point to Fabric; Synapse only used for legacy edge cases
- Daily validation report confirms parity

> 💡 **Tip**: Use Action Groups (Wave 1 Bicep module) to alert on validation failures during coexistence.

### Step 10 — Cutover

When validation has been green for 7 consecutive days:

1. **Freeze Synapse** — pause pipelines, set DBs to read-only
2. **Final delta sync** — capture last incremental changes
3. **Switch BI** — repoint Power BI workspace to Fabric semantic model
4. **Switch consumers** — apps, APIs, integrations to Fabric endpoints
5. **Monitor for 48 hours** — close on-call bridge after no incidents
6. **Decommission** (Step 11)

### Step 11 — Decommission Synapse

```bash
# After 30-day grace period with all validation green:

# 1. Pause Dedicated SQL Pool (no compute charges, data retained)
az synapse sql pool pause --workspace-name $SYN_WS --name $POOL

# 2. Backup metadata for audit
python 05_backup_synapse_metadata.py --workspace $SYN_WS --output ./synapse-backup/

# 3. After 90 more days, delete pool (data is in OneLake/ADLS, not lost)
az synapse sql pool delete --workspace-name $SYN_WS --name $POOL --yes

# 4. After 180 days total, delete workspace if no other workloads
```

The backup script writes one JSON file per pipeline, notebook, linked service, dataset and trigger into a folder for each type, plus `manifest.json` with the counts. It needs `pip install azure-synapse-artifacts azure-identity`, a Synapse RBAC role that can read published artifacts, and network access to the workspace development endpoint. `--workspace` takes the workspace name and `--output` the folder (default `./synapse-backup/`).

It replaces `SecureString` values, secret-named properties and secrets inside connection strings (`password=`, `pwd=`, `AccountKey=`, `SharedAccessKey=`, `sig=`) with `***REMOVED***`, and keeps Key Vault references. The matching is pattern based. A secret written another way, for example in a notebook cell, can survive, so review the files before you share them. The live path of this script has not been run against a real Synapse workspace.

> ⚠️ **Gotcha**: ADLS Gen2 data referenced by OneLake shortcuts is NOT decommissioned — Fabric reads in place. Only the Synapse compute layer is removed.

---

## ✅ Verification (Final Checklist)

- [ ] All in-scope Synapse tables have Fabric Warehouse / Lakehouse equivalents
- [ ] Three-tier validation green for 7+ consecutive days
- [ ] OneLake shortcuts to ADLS Gen2 working at performance parity
- [ ] All Synapse Spark notebooks ported and producing identical output
- [ ] All Synapse Pipelines converted; Mapping Data Flows assessed and upgraded to MDF transforms in Dataflow Gen2 (eligible ones) or redesigned (unsupported ones)
- [ ] Power BI semantic models repointed to Fabric (Direct Lake)
- [ ] Apps, APIs, integrations cut over
- [ ] F-SKU sized correctly (CU usage in steady-state band, see [SLO/SLI doc](../../best-practices/operations/slo-sli-fabric.md))
- [ ] Synapse paused (or deleted post-grace-period)
- [ ] Cutover postmortem published
- [ ] Cost reduction realized vs prior Synapse + ADLS bill

---

## 🧹 Cleanup

This tutorial creates assessment artifacts in `./assessment-output/` and conversion artifacts in `./output-ddl/`. Retain for audit; archive to long-term storage.

If your assessment ran against a real Synapse workspace, the read-only queries leave no trace. No rollback needed.

---

## 🚦 Next Steps

- **[Tutorial 42 — Databricks → Fabric](../42-databricks-to-fabric/README.md)** — for shops with Databricks alongside Synapse
- **[Tutorial 45 — On-Prem SSAS/SSIS/SSRS → Fabric](../45-onprem-ssas-ssis-ssrs/README.md)** — for legacy SQL Server BI stacks
- **[Migration Patterns Best Practices](../../best-practices/migration-patterns.md)** — cross-source patterns
- **[fabric-cicd Deployment](../../best-practices/fabric-cicd-deployment.md)** — automate the deployment of migrated artifacts
- **[SLO/SLI for Fabric](../../best-practices/operations/slo-sli-fabric.md)** — set service objectives for the new workloads

---

## 🛠️ Troubleshooting

| Issue | Cause | Resolution |
|-------|-------|------------|
| `Type 'xml' is not supported` during DDL apply | Synapse-specific type | Convert column to `varchar(max)` + parse to JSON in Silver layer |
| Row counts mismatch by ~1% | Different default `NULL` handling | Inspect type conversions; CDC catch-up may be in flight |
| Spark notebook fails on `mssparkutils` import | Synapse-specific module path | Replace with `from notebookutils import mssparkutils` |
| OneLake shortcut shows 0 rows | Permissions on ADLS Gen2 | Grant Storage Blob Data Reader to Workspace Identity |
| Pipeline activity "not supported" | Mapping Data Flow | Run the read-only assessment and use the built-in MDF upgrade (MDF transforms in Dataflow Gen2); redesign transformations the assessment marks unsupported |
| Aggregation off by 0.01% | float vs decimal precision | Cast aggregation column to decimal explicitly |
| F-SKU throttles after migration | Workload concurrency higher than Synapse | Scale F-SKU; use [capacity-throttling runbook](../../runbooks/capacity-throttling-response.md) |
| Power BI Direct Lake fails to refresh | Schema drift in Warehouse | Refresh metadata; see workspace monitoring |

---

## 📁 Key Files Referenced

| Step | File |
|------|------|
| 1, 2, 7 | `tutorials/41-synapse-to-fabric/01_assessment.py` |
| 3 | `tutorials/41-synapse-to-fabric/02_schema_conversion.py` |
| 6 | `tutorials/41-synapse-to-fabric/03_pipeline_migration.md` |
| 8 | `tutorials/41-synapse-to-fabric/04_validation_suite.py` |
| 11 | `tutorials/41-synapse-to-fabric/05_backup_synapse_metadata.py` |
| All | `data_generation/generators/migration/synapse_workload_inventory.py` |

---

## 📚 References

### Microsoft Documentation
- [Synapse to Fabric migration guide](https://learn.microsoft.com/fabric/data-engineering/migrate-synapse-overview)
- [Fabric Warehouse T-SQL surface area](https://learn.microsoft.com/fabric/data-warehouse/data-warehousing)
- [OneLake shortcuts](https://learn.microsoft.com/fabric/onelake/onelake-shortcuts)
- [Fabric Pipelines vs Synapse Pipelines](https://learn.microsoft.com/fabric/data-factory/)
- [Mapping data flow transforms in Dataflow Gen2 (GA)](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms)
- [Upgrade ADF pipelines with Mapping Data Flows to Fabric (GA)](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms-upgrade)
- [Skills for Microsoft Fabric (AI-assisted migration, preview)](https://learn.microsoft.com/fabric/fundamentals/skills-for-fabric-overview)
- [Capability refresh 05: migration assessment](../capability-refresh/data-movement/05-migration-assessment/README.md)

### Related Tutorials & Docs
- [Tutorial 24 — Snowflake → Fabric](../24-snowflake-to-fabric/README.md) (existing)
- [Tutorial 10 — Teradata → Fabric](../10-teradata-migration/README.md) (existing)
- [Tutorial 42 — Databricks → Fabric](../42-databricks-to-fabric/README.md) (Wave 4)
- [Migration Patterns](../../best-practices/migration-patterns.md)
- [fabric-cicd Deployment](../../best-practices/fabric-cicd-deployment.md)
- [Capacity Planning](../../best-practices/capacity-planning-cost-optimization.md)

---

[⬆️ Back to Top](#tutorial-41-azure-synapse-analytics--microsoft-fabric-migration) | [📚 Tutorial Index](../index.md) | [🏠 Home](../../index.md)
