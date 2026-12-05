---
hero: assets/heroes/best-practices.svg
hero_alt: "Best practice — Pipelines & Data Movement"
type: deep-dive
---
[Home](../index.md) > [Best Practices](../best-practices.md) > Pipelines & Data Movement

# 🔄 Pipelines & Data Movement {#pipelines--data-movement}

> **Last Updated**: 2026-12-04 | **Version**: 2.1
> **Status**: ✅ Final | **Maintainer**: Documentation Team

<div align="center" markdown>

![Category](https://img.shields.io/badge/Category-Pipeline-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-April_2026-blue?style=for-the-badge)

</div>
---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## 📋 Overview

This guide covers best practices for data movement in Microsoft Fabric, including ETL vs ELT patterns, copy activity optimization, and different load strategies (full, incremental, CDC).

![Pipeline with Copy Activity](https://learn.microsoft.com/en-us/fabric/data-factory/media/copy-data-activity/pipeline-with-copy-activity.png)

*Source: [Microsoft Learn - Copy Data Activity](https://learn.microsoft.com/en-us/fabric/data-factory/copy-data-activity)*

---

## ⚖️ ETL vs ELT Decision Framework

### Comparison

| Aspect | ETL (Extract-Transform-Load) | ELT (Extract-Load-Transform) |
|--------|------------------------------|------------------------------|
| Transform Location | Source/staging | Destination (Lakehouse/Warehouse) |
| Best For | Complex pre-processing | Large volumes, Spark transforms |
| Tools | Dataflows, gateway | Pipelines + Spark/SQL |
| Performance | Gateway limited | Scales with capacity |
| Complexity | Moderate | Lower initial, higher transform |

### Decision Tree

```mermaid
flowchart TD
    A[Data Movement Need] --> B{Data Volume}
    B -->|"< 1 GB"| C{Complex Transform?}
    B -->|1-100 GB| D{Transform Complexity}
    B -->|"> 100 GB"| E[ELT Pattern]

    C -->|Yes| F[ETL with Dataflow]
    C -->|No| G[Direct Copy]

    D -->|Simple| H[Copy + SQL Transform]
    D -->|Complex| I[Copy + Spark Transform]

    E --> J[Copy to Bronze]
    J --> K[Spark Transform]

    F --> L[Target: Lakehouse/Warehouse]
    G --> L
    H --> L
    I --> L
    K --> L
```

### Recommended Pattern: ELT for Fabric

**For most Fabric workloads, ELT is preferred:**

```
1. EXTRACT: Copy raw data to Bronze lakehouse
2. LOAD: Land in Delta format
3. TRANSFORM: Use Spark notebooks or Warehouse SQL
```

**Benefits:**
- Leverages Fabric compute scaling
- Reduces gateway load
- Enables data replay from Bronze
- Supports incremental processing

---

## 📋 Copy Activity Optimization

### Parallel Copy Configuration

![Use Copy Assistant](https://learn.microsoft.com/en-us/fabric/data-factory/media/copy-data-activity/use-copy-assistant.png)

*Source: [Microsoft Learn - Copy Data Activity](https://learn.microsoft.com/en-us/fabric/data-factory/copy-data-activity)*

```json
{
  "name": "OptimizedCopyActivity",
  "type": "Copy",
  "typeProperties": {
    "source": {
      "type": "SqlServerSource",
      "partitionOption": "DynamicRange",
      "partitionSettings": {
        "partitionColumnName": "ModifiedDate",
        "partitionUpperBound": "2024-12-31",
        "partitionLowerBound": "2024-01-01"
      }
    },
    "sink": {
      "type": "LakehouseTableSink"
    },
    "parallelCopies": 16,
    "dataIntegrationUnits": 32
  }
}
```

### Partition Options

| Partition Type | Use Case | Configuration |
|----------------|----------|---------------|
| **Physical Partitions** | Table has partitions | Auto-detected |
| **Dynamic Range** | Integer/DateTime column | Specify column, bounds |
| **None** | Small tables | Default behavior |

### Parallel Copy Settings

| Setting | Default | Recommendation |
|---------|---------|----------------|
| Parallel Copies | Auto | 4-32 based on source |
| Data Integration Units | Auto | 4-256 based on volume |
| Degree of Copy Parallelism | Auto | Match partition count |

### Performance by Scenario

| Source | Destination | Partition | Parallelism | Expected Throughput |
|--------|-------------|-----------|-------------|---------------------|
| SQL Server | Lakehouse | None | Auto | ~100 MB/min |
| SQL Server | Lakehouse | Dynamic | 16 | ~500 MB/min |
| SQL Server | Lakehouse | Logical* | 50 | ~2 GB/min |
| Oracle | Lakehouse | Physical | Auto | ~300 MB/min |
| Oracle | Lakehouse | Dynamic | 16 | ~800 MB/min |

*Logical partitioning uses ForEach with date ranges

---

## 📦 Load Patterns

![Configure Source Connection in Pipeline](https://learn.microsoft.com/en-us/fabric/data-factory/media/copy-data-activity/configure-source-connection-in-pipeline-new.png)

*Source: [Microsoft Learn - Copy Data Activity](https://learn.microsoft.com/en-us/fabric/data-factory/copy-data-activity)*

### 1. Full Load (Truncate and Load)

**Use Case:** Small-medium tables, reference data, complete refresh needed

```json
{
  "name": "FullLoadPipeline",
  "activities": [
    {
      "name": "TruncateTarget",
      "type": "Script",
      "typeProperties": {
        "scripts": [{
          "text": "TRUNCATE TABLE target_table"
        }]
      }
    },
    {
      "name": "CopyFullData",
      "type": "Copy",
      "dependsOn": [{"activity": "TruncateTarget"}],
      "typeProperties": {
        "source": {"type": "SqlServerSource"},
        "sink": {"type": "LakehouseTableSink"}
      }
    }
  ]
}
```

### 2. Incremental Load (Watermark-Based)

**Use Case:** Large tables with timestamp/ID column for tracking

```json
{
  "name": "IncrementalLoadPipeline",
  "activities": [
    {
      "name": "LookupLastWatermark",
      "type": "Lookup",
      "typeProperties": {
        "source": {
          "type": "LakehouseSource",
          "query": "SELECT MAX(watermark_value) as last_watermark FROM watermark_table WHERE table_name = 'source_table'"
        }
      }
    },
    {
      "name": "LookupCurrentWatermark",
      "type": "Lookup",
      "typeProperties": {
        "source": {
          "type": "SqlServerSource",
          "query": "SELECT MAX(ModifiedDate) as current_watermark FROM source_table"
        }
      }
    },
    {
      "name": "CopyIncrementalData",
      "type": "Copy",
      "dependsOn": [
        {"activity": "LookupLastWatermark"},
        {"activity": "LookupCurrentWatermark"}
      ],
      "typeProperties": {
        "source": {
          "type": "SqlServerSource",
          "query": {
            "value": "SELECT * FROM source_table WHERE ModifiedDate > '@{activity('LookupLastWatermark').output.firstRow.last_watermark}' AND ModifiedDate <= '@{activity('LookupCurrentWatermark').output.firstRow.current_watermark}'",
            "type": "Expression"
          }
        },
        "sink": {
          "type": "LakehouseTableSink",
          "tableOption": "autoCreate"
        }
      }
    },
    {
      "name": "UpdateWatermark",
      "type": "Script",
      "dependsOn": [{"activity": "CopyIncrementalData"}],
      "typeProperties": {
        "scripts": [{
          "text": {
            "value": "UPDATE watermark_table SET watermark_value = '@{activity('LookupCurrentWatermark').output.firstRow.current_watermark}' WHERE table_name = 'source_table'",
            "type": "Expression"
          }
        }]
      }
    }
  ]
}
```

### 3. Change Data Capture (CDC)

**Use Case:** Real-time or near-real-time sync, captures inserts, updates, deletes

#### Enable CDC on SQL Server Source

```sql
-- Enable CDC at database level
EXEC sys.sp_cdc_enable_db;

-- Enable CDC on specific table
EXEC sys.sp_cdc_enable_table
    @source_schema = N'dbo',
    @source_name = N'slot_telemetry',
    @role_name = N'cdc_admin',
    @supports_net_changes = 1;
```

#### Copy Job with CDC (Recommended)

```
Copy Job Configuration:
├── Source: SQL Server (CDC enabled)
├── Mode: Incremental copy
├── Update Method: Merge
├── Key Columns: Auto-detected from PK
└── Schedule: Every 15 minutes
```

**Benefits of Copy Job CDC:**
- Zero manual intervention
- Automatic insert/update/delete handling
- Initial full load + subsequent incremental
- Built-in checkpointing

**Limits to plan for (verified 2026-12-04):**
- CDC captures **net changes only**; a row updated twice between runs lands once in its final state.
- If a job selects both CDC-enabled and non-CDC tables, **all** tables use watermark copy, so deletes stop being captured. Keep them in separate jobs.
- Watermark copy (the non-CDC path) cannot see source deletes; a reset to a full copy removes the ghost rows.
- Source-specific retention must exceed the schedule interval (archived redo logs for Oracle, change tracking retention for Snowflake, change history for BigQuery). See [Incremental Refresh & CDC](./incremental-refresh-cdc.md#fabric-copy-job-cdc-semantics-verified-2026-12-04) for the three change-detection methods and the per-source status.
- Which source is generally available differs by source and some Learn titles still read "(Preview)"; see the status table in [Copy Job CDC](../features/copy-job-cdc.md).

### 4. Delta Load with Merge

**Use Case:** Upsert pattern - insert new, update existing

```python
# PySpark MERGE pattern in notebook
from delta.tables import DeltaTable

# Read incremental data
df_incremental = spark.read.format("delta").load("/bronze/slot_telemetry_incremental")

# Get target Delta table
delta_table = DeltaTable.forPath(spark, "/silver/slot_telemetry")

# Perform MERGE
delta_table.alias("target").merge(
    df_incremental.alias("source"),
    "target.event_id = source.event_id"
).whenMatchedUpdate(
    set={
        "event_timestamp": "source.event_timestamp",
        "bet_amount": "source.bet_amount",
        "win_amount": "source.win_amount",
        "_updated_at": "current_timestamp()"
    }
).whenNotMatchedInsert(
    values={
        "event_id": "source.event_id",
        "machine_id": "source.machine_id",
        "player_id": "source.player_id",
        "event_timestamp": "source.event_timestamp",
        "bet_amount": "source.bet_amount",
        "win_amount": "source.win_amount",
        "_inserted_at": "current_timestamp()",
        "_updated_at": "current_timestamp()"
    }
).execute()
```

---

## ⚡ Pipeline Performance Optimization

### ForEach Parallel Execution

![Schedule Pipeline Run](https://learn.microsoft.com/en-us/fabric/data-factory/media/pipeline-runs/schedule-pipeline-run.png)

*Source: [Microsoft Learn - Pipeline Overview](https://learn.microsoft.com/en-us/fabric/data-factory/pipeline-overview)*

**Use ForEach for parallel table processing:**

```json
{
  "name": "ParallelTableLoad",
  "type": "ForEach",
  "typeProperties": {
    "isSequential": false,
    "batchCount": 20,
    "items": "@pipeline().parameters.tableList",
    "activities": [
      {
        "name": "CopyTable",
        "type": "Copy",
        "typeProperties": {
          "source": {
            "type": "SqlServerSource",
            "query": "@concat('SELECT * FROM ', item().schemaName, '.', item().tableName)"
          }
        }
      }
    ]
  }
}
```

**ForEach Settings:**
| Setting | Max Value | Recommendation |
|---------|-----------|----------------|
| batchCount | 50 | 10-20 for gateway, 30-50 for cloud |
| isSequential | false | Always false for parallelism |

### Logical Partitioning Design

**For very large tables (100GB+), use logical partitioning:**

```
Pipeline Structure:
├── Set Variables (date ranges)
├── ForEach (date buckets, batchCount=50)
│   └── Copy Activity (filtered by date range)
└── Verify Completion
```

**Date Range Generation:**

```json
{
  "name": "GenerateDateRanges",
  "type": "SetVariable",
  "typeProperties": {
    "variableName": "dateRanges",
    "value": {
      "value": "@range(0, div(sub(ticks(pipeline().parameters.endDate), ticks(pipeline().parameters.startDate)), ticks('50.00:00:00')))",
      "type": "Expression"
    }
  }
}
```

---

## 🏗️ Pipeline Patterns for Large Tables

### Pattern 1: Chunked Full Load

```mermaid
flowchart LR
    A[Get Row Count] --> B[Calculate Chunks]
    B --> C[ForEach Chunk]
    C --> D1[Copy Rows 1-1M]
    C --> D2[Copy Rows 1M-2M]
    C --> D3[Copy Rows 2M-3M]
    D1 --> E[Verify/Merge]
    D2 --> E
    D3 --> E
```

### Pattern 2: Partitioned Incremental

```mermaid
flowchart LR
    A[Get Last Watermark] --> B[Get Current Max]
    B --> C[Calculate Partitions]
    C --> D[ForEach Partition]
    D --> E1[Copy Partition 1]
    D --> E2[Copy Partition 2]
    D --> E3[Copy Partition N]
    E1 --> F[Update Watermark]
    E2 --> F
    E3 --> F
```

---

## 🎯 Sink Optimization

### Lakehouse Table Sink

![Configure Lakehouse Destination](https://learn.microsoft.com/en-us/fabric/data-factory/media/create-first-pipeline-with-sample-data/lakehouse-destination.png)

*Source: [Microsoft Learn - Create First Pipeline](https://learn.microsoft.com/en-us/fabric/data-factory/create-first-pipeline-with-sample-data)*

```json
{
  "sink": {
    "type": "LakehouseTableSink",
    "tableActionOption": "Append",
    "partitionOption": "None"
  }
}
```

**Options:**
- `Append` - Add rows (incremental)
- `Overwrite` - Replace table (full load)

### Warehouse Sink

```json
{
  "sink": {
    "type": "WarehouseSink",
    "writeBehavior": "Insert",
    "preCopyScript": "TRUNCATE TABLE dbo.target_table",
    "tableOption": "autoCreate"
  }
}
```

### File Sink Best Practices

| Setting | Recommendation | Reason |
|---------|----------------|--------|
| File format | Parquet | Compression, columnar |
| File size | 100MB - 1GB | Optimal for Spark |
| Compression | Snappy | Balance of speed/size |
| Max rows per file | 1M - 10M | Prevents small files |

---

## 🛡️ Error Handling and Retry

### Retry Configuration

```json
{
  "policy": {
    "timeout": "7.00:00:00",
    "retry": 3,
    "retryIntervalInSeconds": 30,
    "secureOutput": false,
    "secureInput": false
  }
}
```

### Retry Interval Types (verified 2026-12-04)

The portal exposes retry settings on the activity's **General** tab (**Enable retries**). The documented behavior, from [Activity retries](https://learn.microsoft.com/fabric/data-factory/activity-retries):

| Setting | Documented behavior |
|---------|---------------------|
| Retry | 1 to 1000 attempts; default 1 |
| Retry interval type: **Fixed** (default) | Waits the same number of seconds between attempts; **Retry interval (sec)** defaults to 30 |
| Retry interval type: **Increasing Delay** (GA) | Exponential back-off: before each attempt the engine waits a random interval from a range that doubles with each retry, capped at **Max retry interval (sec)** (default 3600). **Retry interval (sec)** is the base of the range (default 30) |
| Retry conditions (public preview) | Retry only when an error message, failure type or error code matches (for example error code contains `429`), so authentication failures are not retried. The retry interval is still waited once before the condition is evaluated |

Retry interval fields do not accept dynamic expressions; use static integers. Use **Fixed** for brief, predictable failures and **Increasing Delay** for longer outages and shared upstream systems, where the random range also reduces simultaneous retries. Retry back-off is an activity-level setting and is unrelated to Fabric capacity surge protection; for throttled capacity follow [capacity throttling response](../runbooks/capacity-throttling-response.md). The `retryIntervalInSeconds` JSON above describes the fixed interval only; configure Increasing Delay in the portal and check the saved pipeline definition rather than assuming property names.

### Error Handling Pattern

```json
{
  "activities": [
    {
      "name": "TryCopyData",
      "type": "Copy",
      "...": "..."
    },
    {
      "name": "LogError",
      "type": "Script",
      "dependsOn": [
        {
          "activity": "TryCopyData",
          "dependencyConditions": ["Failed"]
        }
      ],
      "typeProperties": {
        "scripts": [{
          "text": "INSERT INTO error_log VALUES ('@{activity('TryCopyData').error.message}', GETDATE())"
        }]
      }
    },
    {
      "name": "SendAlert",
      "type": "WebActivity",
      "dependsOn": [
        {
          "activity": "TryCopyData",
          "dependencyConditions": ["Failed"]
        }
      ]
    }
  ]
}
```

---

## 📊 Performance Benchmarks

### Copy Activity Performance Reference

| Source | Volume | Partition | Parallelism | Duration |
|--------|--------|-----------|-------------|----------|
| SQL Server (on-prem) | 10 GB | None | Auto | ~25 min |
| SQL Server (on-prem) | 10 GB | Dynamic | 16 | ~8 min |
| SQL Server (on-prem) | 100 GB | Logical | 50 | ~45 min |
| Oracle (on-prem) | 10 GB | Physical | Auto | ~15 min |
| Oracle (on-prem) | 100 GB | Dynamic | 32 | ~60 min |
| Azure SQL | 10 GB | Dynamic | 16 | ~5 min |
| Azure SQL | 100 GB | Dynamic | 32 | ~25 min |

*Benchmarks vary based on network, gateway, and source performance. The throughput and duration figures in this guide are illustrative planning numbers from earlier versions of this page; they are not taken from Microsoft documentation, so measure your own sources before sizing. The Copy activity's adaptive performance tuning is public preview as of 2026-12-04: read what the activity output reports and do not claim a speed-up without a before and after measurement.*

---

## 🆕 Orchestration Capabilities (verified 2026-12-04)

Recommendations for the capabilities added to Data Factory pipelines. Stage labels follow the most specific Microsoft Learn article on 2026-12-04; nothing here has been executed in Fabric. Runnable steps: [Pipelines, Airflow, dbt, gateways and connection governance](../tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md). Feature reference: [Data Factory pipeline orchestration](../features/data-factory-pipeline-orchestration.md).

| Need | Capability (stage) | Recommendation and caveat |
|------|--------------------|---------------------------|
| Wait for upstream runs | Pipeline-level dependencies, run conditions (public preview) | Gate a downstream pipeline on upstream runs by a dimension such as region and date. Does not replace schedules or event triggers. |
| Fixed non-overlapping windows | Interval-based schedule (public preview) | Exposes window start and end as parameters. Time-slice monitoring and backfill are not yet available, a created schedule cannot be edited or disabled, and a pipeline holds at most 20 schedules: trial it on a throwaway pipeline and keep fixed schedules for production. |
| Human sign-off | Approval activity (public preview) | Outlook or Teams approver; the run pauses until the response. See [Approval activity](../features/pipeline-approval-activity.md). |
| Selective retry | Conditional retries (public preview), Increasing Delay (GA) | See [Retry Interval Types](#retry-interval-types-verified-2026-12-04). |
| Skip a step safely | Deactivate activity (GA) | Mark as Succeeded, Failed or Skipped; the activity is excluded from validation. Prefer it over deleting an activity during maintenance windows. |
| Table upkeep and endpoint freshness | Lakehouse Maintenance (Optimize and Vacuum) and Refresh SQL analytics endpoint activities (GA, stage inferred) | Maintenance is not supported for schema-enabled lakehouses or in Private Link workspaces. Refresh can fail on lock contention: rerun. |
| Materialized lake view refresh | Refresh materialized lake view activity (public preview) | The stage came from the release tracker; the article was not fetched. Verify before relying on it. |
| Any Fabric operation | Fabric actions activity (public preview) | One operation per activity, as the connection identity; preview or beta REST operations can change. |
| Outside notification or approval flows | Business actions activity (public preview) | A prioritized subset of Logic Apps connectors only. |
| Legacy packages | Invoke SSIS Package activity (public preview) | Requires existing SSIS package hosting. |
| Code-first orchestration | Apache Airflow job (GA), Fabric item operators (GA), dbt job (GA), dbt Fusion engine (public preview) | Airflow: no private or virtual network support, not on Free or PPU workspaces, Airflow version fixed per job. Service principal or workspace identity needs the tenant setting that lets service principals call Fabric public APIs. dbt: no build caching. See [Apache Airflow job](../features/apache-airflow-job.md) and [dbt integration](../features/dbt-fabric-integration.md). |

Choose one orchestrator per workflow: pipelines for low-code, activity-based flows and Fabric item chaining; Airflow when the team already maintains DAGs; dbt jobs for SQL model builds. Mixing them for the same dependency chain makes failure triage harder; see [Pipeline Failure Triage](../runbooks/pipeline-failure-triage.md).

### Tooling note: Data Factory MCP (public preview)

The Fabric release notes list a Data Factory MCP in preview, for AI assistants authoring Dataflow Gen2. **Verify it before use.** The repository link taken from the release tracker, `microsoft/fabric-data-factory-mcp`, returned HTTP 404 on 2026-12-04, so this guide gives no install steps and no supported-operations list. Check the current release notes for the project's location and run it only against a sandbox workspace after approval. Related: [Fabric MCP](../features/fabric-mcp.md) and the [Dataflow Gen2 walkthrough](../tutorials/capability-refresh/data-movement/04-dataflow-gen2-authoring/README.md).

---

## ✅ Best Practices Checklist

### Copy Activity
- [ ] Use parallel copy with partitioning for large tables
- [ ] Set appropriate DIU based on volume
- [ ] Use Dynamic Range for tables without physical partitions
- [ ] Enable staging for cross-region copies

### Incremental Loads
- [ ] Use watermark columns (timestamp or incremental ID)
- [ ] Store watermarks in control table
- [ ] Handle late-arriving data with buffer
- [ ] Consider CDC for real-time needs

### Pipeline Design
- [ ] Use ForEach for parallel table processing
- [ ] Implement proper error handling
- [ ] Add logging and monitoring
- [ ] Use parameters for reusability
- [ ] Document pipeline dependencies
- [ ] Set retry count and interval type deliberately (Increasing Delay for shared upstream systems); label preview retry conditions as preview
- [ ] Label every preview orchestration feature (run conditions, interval schedules, Approval, Fabric and business actions) as preview in runbooks

---

## 🔗 Related Documents

| Document | Description |
|----------|-------------|
| [Metadata-Driven Pipelines](./04-metadata-driven-pipelines.md) | Dynamic, configuration-based pipeline patterns |
| [Data Gateway Optimization](./02-data-gateway.md) | Gateway configuration for on-premises sources |
| [Source-Specific Patterns](./09-source-specific-patterns.md) | Oracle and SQL Server extraction patterns |
| [Decision Guide](./10-decision-guide.md) | Choosing the right data movement tool |
| [Incremental Refresh & CDC](./incremental-refresh-cdc.md) | Advanced incremental and CDC patterns |
| [Copy Job CDC](../features/copy-job-cdc.md) | Copy Job CDC feature documentation |

---

[⬆️ Back to Top](#pipelines--data-movement) | [📚 Best Practices](../best-practices.md) | [🏠 Home](../index.md)
