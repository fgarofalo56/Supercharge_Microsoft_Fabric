---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Copy Job - Continuous Ingestion with Change Data Capture
type: feature
---
# 📋 Copy Job - Continuous Ingestion with Change Data Capture

<div align="center" markdown>

**Low-Code Incremental Data Ingestion for Microsoft Fabric**

![Category](https://img.shields.io/badge/Category-Data_Factory-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-GA_(some_features_Preview)-green?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## 🏷️ Availability (as of 2026-12-04)

The **Status** badge above is this page's authoring status, not product availability. Copy job and its CDC capability are **generally available**; individual sub-features are split below. Every row was checked against the cited Microsoft Learn article on 2026-12-04.

| Capability | Availability | Official source | Restrictions |
|------------|--------------|-----------------|--------------|
| Copy job: full copy and watermark incremental copy | **GA** | [What is Copy job?](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job) | Watermark columns: ROWVERSION, datetime, date, integer, string read as datetime. Reset to full copy per job or per table |
| CDC: Azure SQL DB, Azure SQL MI, SQL Server | **GA** | [CDC in copy job](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job) | Net change capture only; mixing CDC and non-CDC tables falls back to watermark for all tables |
| CDC: Oracle | **Public preview** | [CDC from Oracle](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-oracle) | Documented as Preview in the connector article (the release tracker lists Oracle initial-load improvements as GA). SCD Type 2 not supported |
| CDC: Snowflake | **Public preview** | [CDC from Snowflake](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-snowflake) | The tutorial title reads "(Preview)"; the September 2026 release notes list read-only Snowflake CDC as GA, and the specific article wins. Change tracking retention must exceed the schedule interval |
| CDC: Google BigQuery | **Public preview** | [CDC from BigQuery](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-bigquery) | Listed as a CDC source in the connector table, but the dedicated tutorial is titled "(Preview)". Earlier matrix inference of GA from the absence of a label is superseded by that title. Change history retention must exceed the schedule interval |
| CDC: SAP Datasphere Outbound | **GA** | [SAP Datasphere tutorial](https://learn.microsoft.com/fabric/data-factory/copy-job-tutorial-sap-datasphere) | Replication flow must use Group Delta = None, Parquet, load type Initial and Delta; SAP Datasphere Premium Outbound licensing; sources only (ADLS Gen2, S3, GCS) |
| SCD Type 2 write method | **Public preview** | [CDC in copy job: SCD Type 2](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job#scd-type-2-historical-tracking-preview) | Source conflict: the article header and note say Preview; the September 2026 release notes list "Copy job SCD Type 2 (Generally Available)". This page follows the article banner. Not for Oracle CDC or user-created destination schemas; adds `Valid_From`, `Valid_To`, `Is_Current` and soft-deletes |
| Custom capture instance names (SQL Server, Azure SQL DB/MI) | **Availability unconfirmed — official sources conflict (as of 2026-12-04)** | [CDC in copy job: Known limitations](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job#known-limitations); [Azure SQL CDC tutorial](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-azure-sql-database) | Not runnable until resolved. See the quoted statements below |
| Audit columns | **GA** | [Audit columns in Copy job](https://learn.microsoft.com/fabric/data-factory/audit-columns-copy-job) | Appends extraction time, source file path, workspace/job/run IDs, incremental window bounds, custom values |
| Custom Copy job staging | **GA** (per release notes) | [Release notes, September 2026](https://learn.microsoft.com/fabric/fundamentals/whats-new) | Evidence is the tracker entry; the dedicated article was not independently re-fetched |
| Change data feed on destination | **GA** | [What is Copy job?: Change data feed](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job#change-data-feed) | Only Lakehouse tables Copy job creates; **Enable CDF on destination** in Write settings |
| Workspace monitoring for Copy job | **GA** | [Workspace monitoring for Copy job](https://learn.microsoft.com/fabric/data-factory/copy-job-workspace-monitoring) | Requires workspace monitoring enabled |
| Auto-partitioning | **Public preview** | [What is Copy job?: Performance](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job#performance) | Watermark-based copy only; connectors listed in the article (SQL Server family, Oracle, SAP HANA, Fabric Warehouse and Lakehouse tables) |
| Copy job and Eventstream integration | **Public preview** | [Release notes (preview table)](https://learn.microsoft.com/fabric/fundamentals/whats-new) | Evidence is the tracker entry; the dedicated article was not independently re-fetched |
| Upsert to Delta tables with the Lakehouse connector | **Public preview** | [Lakehouse connector](https://learn.microsoft.com/fabric/data-factory/connector-lakehouse-copy-activity) | Merge on the Lakehouse destination carries the connector's preview label |
| New connectors: multi-folder, SharePoint folder, PostgreSQL | **GA** | [Copy job connectors](https://learn.microsoft.com/fabric/data-factory/copy-job-connectors) | PostgreSQL: full and watermark incremental only |
| Operations: multiple schedules, event triggers (via pipeline Copy job activity), on-premises or VNet gateway hosting, Git/CI-CD and Variable library | **GA** | [What is Copy job?](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job) | See the operations section below |

**Custom capture names — the two conflicting statements:**

- CDC in copy job, Known limitations: "Custom capture instances aren't supported; only the default capture instance is supported."
- Azure SQL CDC tutorial note, and the September 2026 release notes entry "SQL CDC custom capture names (Generally Available)": Copy job supports choosing a custom capture instance under **Advanced settings > Read settings**.

Until Microsoft corrects one of the articles this page treats the capability as unconfirmed and gives no runnable steps for it.

Commercial documentation does not establish GCC, GCC High or FedRAMP availability; Copy job follows [Fabric regional availability](https://learn.microsoft.com/fabric/admin/region-availability).

> 🧪 **Hands-on walkthrough:** [Copy job incremental copy and CDC](../tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md)

---

## 🎯 Overview

Copy Job is a Microsoft Fabric workspace item (generally available; see the availability table for per-feature stage) designed for **continuous, low-code data ingestion with built-in change data capture (CDC)**. It fills a critical gap in the Fabric data movement spectrum -- between the one-shot Copy Activity (which runs once per pipeline execution) and database Mirroring (which provides full real-time replication). Copy Job provides a middle ground: **scheduled incremental ingestion** that automatically tracks what has changed since the last run and loads only the delta.

Think of Copy Job as a managed, low-code alternative to building custom watermark-based incremental notebooks. Instead of writing PySpark logic to track high-water marks, manage checkpoints, and handle schema drift, Copy Job handles all of this through a visual configuration experience.

### Where Copy Job Fits

```mermaid
flowchart LR
    subgraph Spectrum["📊 Data Movement Spectrum"]
        CA["Copy Activity<br/>One-shot, pipeline-driven<br/>Full or filtered load"]
        CJ["📋 Copy Job<br/>Scheduled incremental<br/>Watermark-based CDC"]
        MR["Mirroring<br/>Real-time replication<br/>Full database CDC"]
    end

    CA -->|"More automation"| CJ -->|"More real-time"| MR

    style CJ fill:#6C3483,stroke:#4A235A,color:#fff
    style CA fill:#2471A3,stroke:#1A5276,color:#fff
    style MR fill:#E67E22,stroke:#CA6F1E,color:#fff
```

### Key Capabilities

| Capability | Description |
|-----------|-------------|
| **Scheduled Incremental Loads** | Run once or on one or more schedules; incremental runs load only new or changed data |
| **Automatic Watermark Tracking** | Copy Job manages high-water mark state internally -- no manual checkpoint management |
| **Multi-Table Support** | Ingest multiple tables from the same source in a single Copy Job with independent watermarks |
| **Schema Mapping** | Visual column mapping with support for type conversion and column renaming |
| **Watermark and CDC Read Methods** | Watermark-based incremental copy (ROWVERSION, datetime, date, integer) and log-based CDC where the source has CDC enabled and the connector supports it |
| **Delta Lake Output** | All data lands in OneLake as Delta tables, ready for Lakehouse querying |
| **Built-In Monitoring** | Execution history, rows loaded, duration, and error details per table per run |
| **Low-Code Experience** | No PySpark or SQL required -- fully visual configuration in the Fabric portal |

### Copy Job vs. Alternatives

| Feature | Copy Activity | Copy Job | Mirroring |
|---------|-------------|----------|-----------|
| **Setup Complexity** | Medium (pipeline + parameters) | Low (visual wizard) | Low (connection + select tables) |
| **Incremental Support** | Manual (watermark logic) | Built-in (automatic watermarks) | Automatic (CDC log tailing) |
| **Schedule Flexibility** | Pipeline triggers | Built-in scheduler (5 min - daily) | Continuous (near real-time) |
| **Multi-Table** | One per activity (or ForEach) | Multiple tables per job | Entire database |
| **Target Format** | Delta, Parquet, CSV | Delta only | Delta (read-only mirror) |
| **Write Mode** | Overwrite, Append, Upsert | Append, Upsert | Mirror (system-managed) |
| **Source Changes** | Full requery per run | Watermark-filtered queries | Log-based CDC |
| **Best For** | One-time loads, complex transforms | Scheduled incremental ETL | Full database replication |

---

## 🏗️ Architecture

Copy Job operates as a managed orchestration item within the Fabric workspace. Each Copy Job encapsulates source connectivity, table mappings, watermark state, scheduling, and execution monitoring.

### Component Architecture

```mermaid
flowchart LR
    subgraph Source["📡 Data Sources"]
        SQL["SQL Server"]
        ORA["Oracle"]
        PG["PostgreSQL"]
        MY["MySQL"]
        REST["REST API"]
        BLOB["Azure Blob"]
    end

    subgraph CopyJob["📋 Copy Job"]
        CONN["Connection<br/>Manager"]
        MAP["Table & Column<br/>Mapping"]
        WM["Watermark<br/>Tracker"]
        SCH["Scheduler<br/>(5 min - daily)"]
        EXEC["Execution<br/>Engine"]
    end

    subgraph Target["💾 OneLake"]
        DT["Delta Tables<br/>(Lakehouse)"]
    end

    Source --> CONN --> MAP --> WM --> EXEC --> Target
    SCH -->|"Trigger"| EXEC

    style Source fill:#2471A3,stroke:#1A5276,color:#fff
    style CopyJob fill:#6C3483,stroke:#4A235A,color:#fff
    style Target fill:#27AE60,stroke:#1E8449,color:#fff
```

### Execution Flow

```mermaid
sequenceDiagram
    participant SCH as Scheduler
    participant CJ as Copy Job Engine
    participant WM as Watermark Store
    participant SRC as Source Database
    participant OL as OneLake (Delta)

    SCH->>CJ: Trigger scheduled run
    CJ->>WM: Read last watermark per table
    WM-->>CJ: watermark = 2026-04-12T18:30:00Z

    loop For Each Mapped Table
        CJ->>SRC: SELECT * WHERE modified_date > '2026-04-12T18:30:00Z'
        SRC-->>CJ: Changed rows (delta)
        CJ->>OL: Write delta rows to Delta table (append or upsert)
        CJ->>WM: Update watermark to MAX(modified_date) from delta
    end

    CJ->>CJ: Log execution metrics (rows, duration, status)

    Note over CJ,SRC: Only changed data is queried
    Note over CJ,OL: Delta format with ACID guarantees
```

### Copy Job Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Created: New Copy Job
    Created --> Configured: Map tables & columns
    Configured --> Scheduled: Enable schedule
    Scheduled --> Running: Trigger fires
    Running --> Succeeded: All tables loaded
    Running --> PartiallyFailed: Some tables failed
    Running --> Failed: Critical error
    Succeeded --> Scheduled: Wait for next trigger
    PartiallyFailed --> Scheduled: Retry on next run
    Failed --> Scheduled: Auto-retry (configurable)
    Scheduled --> Paused: Manual pause
    Paused --> Scheduled: Resume
```

---

## ⚙️ Configuration

### Step 1: Create the Copy Job Item

```
Workspace → + New → Copy job
  Name: cj-casino-slot-logs
  Description: Incremental ingestion of slot machine transaction logs from Oracle
```

### Step 2: Configure the Source Connection

```
Copy Job → Source → + Add Connection
  Connection Type: Oracle
  Server: <oracle-host>:1521
  Database: GAMING_OPS
  Authentication: Service Principal (recommended)
  
  Advanced:
  ├── Connection Timeout: 30 seconds
  ├── Command Timeout: 600 seconds
  └── Encryption: Required
```

### Step 3: Select and Map Tables

```
Copy Job → Tables → + Add Tables
  ☑ SLOT_TRANSACTIONS       → bronze_slot_transactions
  ☑ PLAYER_SESSIONS          → bronze_player_sessions
  ☑ MACHINE_STATUS_LOG       → bronze_machine_status
  ☑ COMPLIANCE_EVENTS        → bronze_compliance_events
```

### Step 4: Configure Incremental Column

For each table, specify the column used to detect changes:

| Source Table | Incremental Column | Type | Write Mode |
|-------------|-------------------|------|------------|
| `SLOT_TRANSACTIONS` | `TRANSACTION_TIMESTAMP` | Timestamp | Append |
| `PLAYER_SESSIONS` | `SESSION_END_TIME` | Timestamp | Append |
| `MACHINE_STATUS_LOG` | `STATUS_CHANGE_ID` | Integer (monotonic) | Append |
| `COMPLIANCE_EVENTS` | `MODIFIED_DATE` | Timestamp | Upsert (on `event_id`) |

### Step 5: Configure Column Mapping

```
Copy Job → Tables → SLOT_TRANSACTIONS → Column Mapping

  Source Column          → Target Column              Type Conversion
  ─────────────────────────────────────────────────────────────────
  TRANSACTION_ID         → transaction_id             VARCHAR → string
  MACHINE_ID             → machine_id                 VARCHAR → string
  TRANSACTION_TIMESTAMP  → transaction_timestamp      TIMESTAMP → timestamp
  TRANSACTION_TYPE       → transaction_type           VARCHAR → string
  AMOUNT                 → amount                     NUMBER(18,2) → decimal(18,2)
  PLAYER_ID              → player_id                  VARCHAR → string (nullable)
  DENOMINATION           → denomination               NUMBER(5,2) → decimal(5,2)
  FLOOR_LOCATION         → floor_location             VARCHAR → string
  
  Exclude Columns:
  ☐ INTERNAL_AUDIT_FLAG (internal use only)
  ☐ RAW_SAS_PAYLOAD (too large for bronze)
```

### Step 6: Configure Schedule

```
Copy Job → Schedule
  Frequency: Every 15 minutes
  Start Time: Immediate
  End Time: None (continuous)
  
  Advanced:
  ├── Retry on Failure: 3 attempts with 5-minute backoff
  ├── Timeout per Table: 10 minutes
  ├── Concurrent Table Loads: 4 (parallel)
  └── Alert on Failure: Email data-engineering@casino.com
```

### Step 7: Initial Load

Before starting scheduled incremental runs, perform an initial full load:

```
Copy Job → Run → Initial Load
  Mode: Full (load all existing data)
  Tables: All mapped tables
  
  Progress:
  ├── SLOT_TRANSACTIONS     █████████████████████░ 95% (4.2M rows)
  ├── PLAYER_SESSIONS       ████████████████████░░ 88% (1.8M rows)
  ├── MACHINE_STATUS_LOG    █████████████████████████ 100% (320K rows)
  └── COMPLIANCE_EVENTS     █████████████████████████ 100% (45K rows)
```

> 📝 **Note**: The initial full load establishes the baseline watermark for each table. Subsequent scheduled runs will only load rows with incremental column values greater than the stored watermark.

---

## 🔄 CDC Patterns

Copy Job supports two read methods: **watermark-based** incremental copy and **CDC-based** incremental copy (patterns 1-2 and 3 below). Choose the one that matches your source system's capabilities.

### Pattern Comparison

| Pattern | Mechanism | Source Requirement | Accuracy | Performance |
|---------|-----------|-------------------|----------|-------------|
| **Watermark (Timestamp)** | Query rows where `modified_date > last_watermark` | Table has a reliable `modified_date` column | High (if timestamp is always updated) | Good (index on timestamp column recommended) |
| **Watermark (Integer)** | Query rows where `id > last_watermark` | Table has a monotonically increasing integer column | High (for append-only tables) | Excellent (primary key scan) |
| **Log-based CDC** | Source-native CDC read by Copy job (official CDC read method) | CDC enabled on the source tables and a connector that supports CDC | Exact net changes (includes deletes) | Good (no incremental column, no table scans) |

### Pattern 1: Timestamp-Based Watermark

The most common pattern. Requires a column that is updated whenever the row is modified (e.g., `modified_date`, `updated_at`, `last_change_timestamp`).

```mermaid
flowchart LR
    subgraph Source["📡 Source Table"]
        R1["Row 1: modified_date = Apr 10"]
        R2["Row 2: modified_date = Apr 11"]
        R3["Row 3: modified_date = Apr 12"]
        R4["Row 4: modified_date = Apr 13 ← NEW"]
    end

    subgraph CopyJob["📋 Copy Job"]
        WM["Watermark: Apr 12 00:00"]
        QRY["SELECT * WHERE<br/>modified_date > Apr 12"]
    end

    subgraph Target["💾 Delta Table"]
        D["Append: Row 4"]
    end

    Source --> QRY --> Target
    WM -.->|"Filter"| QRY

    style CopyJob fill:#6C3483,stroke:#4A235A,color:#fff
```

**Configuration:**

```json
{
    "table": "SLOT_TRANSACTIONS",
    "incremental_column": "TRANSACTION_TIMESTAMP",
    "incremental_type": "timestamp",
    "write_mode": "append",
    "watermark_initial": "1970-01-01T00:00:00Z"
}
```

**Advantages:**
- Works with any database that supports timestamp columns
- Simple to implement and understand
- Good performance with index on timestamp column

**Considerations:**
- Does not detect deletes (deleted rows are not captured)
- Requires the timestamp column to be updated on every modification
- Clock skew between source servers can cause missed rows (rare)

### Pattern 2: Integer-Based Watermark

Best for append-only tables with an auto-increment primary key. The watermark tracks the highest loaded ID value.

```json
{
    "table": "MACHINE_STATUS_LOG",
    "incremental_column": "STATUS_CHANGE_ID",
    "incremental_type": "integer",
    "write_mode": "append",
    "watermark_initial": 0
}
```

**Advantages:**
- Extremely efficient (primary key index scan)
- No false positives -- each ID is loaded exactly once
- No dependency on timestamps or clock synchronization

**Considerations:**
- Only works for append-only tables (no updates to existing rows)
- ID gaps (from rollbacks or deletes) are harmless but may seem unexpected

### Pattern 3: Log-Based CDC (Official CDC Read Method)

The official CDC read method in Copy job uses the change data capture that the **source** provides, not a custom query over system tables. When a source table has CDC enabled and the connector supports it, Copy job shows a CDC icon next to the table, needs no incremental column, defaults the update method to **Merge** (keys default to the source primary key), runs a full load first and then applies inserts, updates and deletes on each run. Official walkthroughs: [Azure SQL DB](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-azure-sql-database), [Oracle](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-oracle), [Snowflake](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-snowflake), [SAP Datasphere](https://learn.microsoft.com/fabric/data-factory/copy-job-tutorial-sap-datasphere).

> ⚠️ **Correction (2026-12-04).** An earlier revision of this page described a "SQL Server Change Tracking" pattern in which Copy job reads the Change Tracking system tables. That mechanism is **not documented** in the official Copy job CDC article, so it is no longer presented as a Copy job feature. SQL Server **Change Tracking** (a lightweight, key-only change feature) and SQL Server **CDC** (a log-based feature that writes capture tables) are different SQL Server features. The documented Copy job CDC path for SQL Server and Azure SQL is CDC. If you rely on Change Tracking elsewhere (for example in Fabric mirroring prerequisites for Azure SQL Database) follow that feature's own article.

```mermaid
flowchart LR
    subgraph Source["Source with CDC enabled"]
        LOG["Transaction log / source change history"]
        TBL["Source tables"]
    end
    subgraph CopyJob["Copy job (CDC read method)"]
        FULL["First run: full load"]
        INC["Later runs: inserts, updates, deletes"]
    end
    subgraph Dest["Destination"]
        M["SCD Type 1 merge (default)"]
        H["SCD Type 2 history (Preview)"]
    end
    TBL --> FULL
    LOG --> INC
    FULL --> M
    INC --> M
    INC --> H
```

**Considerations:**

- Net change capture only today; mixed CDC and non-CDC tables in one job fall back to watermark for all tables.
- Source retention (for example Snowflake change tracking, BigQuery change history) must be longer than the schedule interval.
- Choose watermark when CDC is unavailable and you only need inserts and updates; choose CDC when deletes, continuous sync, SCD Type 2 or low scan load on high-change tables matter.

### Upsert (Merge) Write Mode

When using the Upsert write mode, Copy Job performs a Delta Lake MERGE operation:

```sql
-- Conceptual merge logic executed by Copy Job
MERGE INTO bronze_compliance_events AS target
USING (SELECT * FROM staging_batch) AS source
ON target.event_id = source.event_id
WHEN MATCHED THEN
    UPDATE SET
        target.event_type = source.event_type,
        target.amount = source.amount,
        target.modified_date = source.modified_date,
        target._last_updated = current_timestamp()
WHEN NOT MATCHED THEN
    INSERT (event_id, event_type, amount, modified_date, _last_updated)
    VALUES (source.event_id, source.event_type, source.amount,
            source.modified_date, current_timestamp());
```

> 💡 **Tip**: Use Append mode for high-volume, insert-only tables (telemetry, logs, transactions). Use Upsert mode for slowly changing dimension tables or tables where existing rows are updated (compliance events, player profiles, machine configurations).

---

## 📐 Source & Destination Mapping

The authoritative lists are the [Copy job connectors](https://learn.microsoft.com/fabric/data-factory/copy-job-connectors) page and the CDC connector table in [CDC in copy job](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job). Verified 2026-12-04.

### CDC sources and destinations (log-based or source-native CDC)

| Connector | CDC source | CDC destination | SCD Type 2 write (Preview) |
|-----------|:---------:|:--------------:|:-------------------------:|
| Azure SQL Database | Yes | Yes | Yes |
| Azure SQL Managed Instance | Yes | Yes | Yes |
| SQL Server (on-premises) | Yes | Yes | Yes |
| Oracle | Yes | Yes | **No** |
| Snowflake | Yes | Yes | Yes |
| Google BigQuery | Yes | Yes | Yes |
| Fabric Lakehouse table | Yes | Yes | Yes |
| Fabric Data Warehouse / Synapse Data Warehouse | No | Yes | Yes |
| SQL database in Fabric | No | Yes | Yes |
| SAP Datasphere Outbound (ADLS Gen2, AWS S3, Google Cloud Storage) | Yes | No | No |

### Other source connectors (full and watermark incremental copy)

PostgreSQL supports full and watermark incremental copy only. This release also adds multi-folder and SharePoint folder sources (see the availability table). For file and object stores, REST sources and the rest of the catalog, use the connectors page rather than this summary.

### Destinations

Destinations are not limited to Lakehouse Delta tables. Copy job writes to databases (append, merge, overwrite or SCD Type 2 where supported) and to storage (new files; an existing file with the same name is replaced). Automatic table creation and truncate-before-full-load are supported for Azure SQL DB, Azure SQL MI, Azure Synapse SQL pool, Fabric Lakehouse tables, Fabric Warehouse, SQL Server, Oracle, Snowflake and SQL database in Fabric.

### Type Mapping Reference

| Source Type (Oracle) | Source Type (SQL Server) | Delta Lake Type |
|---------------------|------------------------|-----------------|
| VARCHAR2 | VARCHAR / NVARCHAR | string |
| NUMBER(p,s) | DECIMAL(p,s) | decimal(p,s) |
| NUMBER (no scale) | INT / BIGINT | long |
| DATE | DATETIME / DATETIME2 | timestamp |
| TIMESTAMP | DATETIME2(7) | timestamp |
| CLOB | NVARCHAR(MAX) | string |
| BLOB | VARBINARY(MAX) | binary |
| RAW | BINARY | binary |

---

## 🎰 Casino Implementation

Casino gaming systems generate high-volume transactional data in operational databases (typically Oracle or SQL Server). Copy Job provides a low-code way to continuously ingest this data into the Fabric Bronze layer without building custom incremental notebooks.

### Casino Ingestion Architecture

```mermaid
flowchart TB
    subgraph Sources["🎰 Casino Source Systems"]
        SAS["SAS/G2S Protocol<br/>Slot Machine Events"]
        TGS["Table Game System<br/>RFID Chip Tracking"]
        CMS["Casino Mgmt System<br/>Player & Compliance"]
    end

    subgraph Oracle["📡 Oracle Gaming DB"]
        T1["SLOT_TRANSACTIONS<br/>~500K rows/day"]
        T2["PLAYER_SESSIONS<br/>~50K rows/day"]
        T3["MACHINE_STATUS<br/>~100K rows/day"]
        T4["COMPLIANCE_EVENTS<br/>~5K rows/day"]
    end

    subgraph CopyJob["📋 Copy Job: cj-casino-bronze"]
        WM["Watermark Tracking<br/>per table"]
        SCH["Schedule: Every 15 min"]
    end

    subgraph Bronze["💾 Lakehouse: lh_bronze"]
        B1["bronze_slot_transactions"]
        B2["bronze_player_sessions"]
        B3["bronze_machine_status"]
        B4["bronze_compliance_events"]
    end

    Sources --> Oracle
    Oracle --> CopyJob --> Bronze

    style Sources fill:#E67E22,stroke:#CA6F1E,color:#fff
    style Oracle fill:#2471A3,stroke:#1A5276,color:#fff
    style CopyJob fill:#6C3483,stroke:#4A235A,color:#fff
    style Bronze fill:#27AE60,stroke:#1E8449,color:#fff
```

### Incremental Oracle Slot Logs (Every 15 Minutes)

The primary casino ingestion scenario: slot machine transaction logs are loaded incrementally from Oracle every 15 minutes.

**Copy Job Configuration:**

```json
{
    "copy_job_name": "cj-casino-slot-logs",
    "source": {
        "type": "Oracle",
        "connection": "<oracle-host>:1521/GAMING_OPS",
        "authentication": "service_principal"
    },
    "tables": [
        {
            "source_table": "GAMING_OPS.SLOT_TRANSACTIONS",
            "target_table": "bronze_slot_transactions",
            "target_lakehouse": "lh_bronze",
            "incremental_column": "TRANSACTION_TIMESTAMP",
            "incremental_type": "timestamp",
            "write_mode": "append",
            "column_mapping": [
                {"source": "TRANSACTION_ID", "target": "transaction_id"},
                {"source": "MACHINE_ID", "target": "machine_id"},
                {"source": "TRANSACTION_TIMESTAMP", "target": "transaction_timestamp"},
                {"source": "TRANSACTION_TYPE", "target": "transaction_type"},
                {"source": "AMOUNT", "target": "amount"},
                {"source": "PLAYER_ID", "target": "player_id"},
                {"source": "DENOMINATION", "target": "denomination"},
                {"source": "FLOOR_LOCATION", "target": "floor_location"}
            ]
        }
    ],
    "schedule": {
        "frequency": "every_15_minutes",
        "retry_count": 3,
        "retry_interval_minutes": 5,
        "timeout_minutes": 10
    }
}
```

### Compliance Event Upsert

Compliance events (CTR, SAR, W-2G) can be modified after initial creation (status changes, review outcomes). Use Upsert mode to keep the Bronze layer current:

```json
{
    "source_table": "GAMING_OPS.COMPLIANCE_EVENTS",
    "target_table": "bronze_compliance_events",
    "incremental_column": "MODIFIED_DATE",
    "write_mode": "upsert",
    "upsert_key": ["event_id"],
    "column_mapping": [
        {"source": "EVENT_ID", "target": "event_id"},
        {"source": "EVENT_TYPE", "target": "event_type"},
        {"source": "PLAYER_ID", "target": "player_id"},
        {"source": "AMOUNT", "target": "amount"},
        {"source": "STATUS", "target": "status"},
        {"source": "REVIEWER_ID", "target": "reviewer_id"},
        {"source": "CREATED_DATE", "target": "created_date"},
        {"source": "MODIFIED_DATE", "target": "modified_date"}
    ]
}
```

> ⚠️ **Warning**: Compliance data (CTR, SAR, W-2G) must be ingested completely and accurately. Configure alerts for any Copy Job failures on compliance tables. NIGC MICS requires that all reportable transactions are captured within regulatory time windows.

---

## 🏛️ Federal Agency Implementation

Federal agencies can use Copy Job to incrementally ingest data from agency source systems, public APIs, and partner databases into the Fabric Bronze layer.

### USDA -- Commodity Price Delta Loads

USDA commodity price data is updated daily in a PostgreSQL database maintained by the NASS QuickStats system. Copy Job loads only the new or updated price records.

```mermaid
flowchart LR
    subgraph USDA["🌾 USDA Source"]
        PG["PostgreSQL<br/>NASS QuickStats<br/>commodity_prices"]
    end

    subgraph CJ["📋 Copy Job"]
        WM["Watermark:<br/>load_timestamp"]
        SCH["Schedule: Daily 6 AM"]
    end

    subgraph Bronze["💾 lh_bronze"]
        BT["bronze_usda_<br/>commodity_prices"]
    end

    USDA --> CJ --> Bronze

    style USDA fill:#27AE60,stroke:#1E8449,color:#fff
    style CJ fill:#6C3483,stroke:#4A235A,color:#fff
```

**Configuration:**

```json
{
    "copy_job_name": "cj-usda-commodity-prices",
    "source": {
        "type": "PostgreSQL",
        "connection": "nass-quickstats.usda.gov:5432/quickstats",
        "authentication": "entra_id"
    },
    "tables": [
        {
            "source_table": "public.commodity_prices",
            "target_table": "bronze_usda_commodity_prices",
            "target_lakehouse": "lh_bronze",
            "incremental_column": "load_timestamp",
            "incremental_type": "timestamp",
            "write_mode": "append"
        },
        {
            "source_table": "public.crop_production_estimates",
            "target_table": "bronze_usda_crop_production",
            "target_lakehouse": "lh_bronze",
            "incremental_column": "release_date",
            "incremental_type": "timestamp",
            "write_mode": "upsert",
            "upsert_key": ["state_fips", "commodity_code", "year"]
        }
    ],
    "schedule": {
        "frequency": "daily",
        "time": "06:00",
        "timezone": "America/New_York"
    }
}
```

### DOT/FAA -- Flight Status Delta Loads

The DOT Bureau of Transportation Statistics updates flight performance data in near-real-time. Copy Job loads delta records from the BTS REST API.

**Configuration:**

```json
{
    "copy_job_name": "cj-dot-flight-status",
    "source": {
        "type": "REST_API",
        "base_url": "https://api.bts.dot.gov/v1/flights",
        "authentication": {
            "type": "api_key",
            "header": "X-API-Key"
        },
        "pagination": {
            "type": "offset",
            "page_size": 10000
        }
    },
    "tables": [
        {
            "source_endpoint": "/on-time-performance",
            "target_table": "bronze_dot_flight_performance",
            "target_lakehouse": "lh_bronze",
            "incremental_column": "last_updated",
            "incremental_type": "timestamp",
            "write_mode": "upsert",
            "upsert_key": ["flight_id", "flight_date"]
        },
        {
            "source_endpoint": "/delays",
            "target_table": "bronze_dot_flight_delays",
            "target_lakehouse": "lh_bronze",
            "incremental_column": "delay_record_id",
            "incremental_type": "integer",
            "write_mode": "append"
        }
    ],
    "schedule": {
        "frequency": "every_30_minutes"
    }
}
```

### Multi-Agency Copy Job Summary

| Agency | Source | Tables | Schedule | CDC Pattern | Daily Volume |
|--------|--------|--------|----------|-------------|-------------|
| **USDA** | PostgreSQL | commodity_prices, crop_production | Daily 6 AM | Timestamp | ~50K rows |
| **SBA** | Azure SQL DB | ppp_loans, 7a_loans, disaster_loans | Daily 7 AM | Timestamp | ~30K rows |
| **NOAA** | REST API | observations, alerts, storm_events | Every 30 min | Timestamp | ~200K rows |
| **EPA** | PostgreSQL | tri_releases, aqs_daily, facility_registry | Daily 5 AM | Timestamp | ~100K rows |
| **DOI** | REST API | earthquake_events, land_transactions | Every hour | Integer | ~20K rows |
| **DOT/FAA** | REST API | flight_performance, delay_records | Every 30 min | Timestamp/Integer | ~150K rows |

> 💡 **Tip**: Group agency tables by source system into a single Copy Job. For example, all USDA tables that come from the same PostgreSQL instance should be in one Copy Job to minimize connection overhead and simplify monitoring.

---

## 📊 Monitoring and Troubleshooting

### Execution History

Copy Job provides built-in execution history accessible from the Fabric portal:

```
Copy Job → Monitor → Run History

  Run ID          Start Time           Duration    Tables  Rows Loaded  Status
  ────────────────────────────────────────────────────────────────────────────
  run-2026-0413-1  2026-04-13 18:15:00  2m 34s     4       12,847      ✅ Succeeded
  run-2026-0413-2  2026-04-13 18:00:00  2m 18s     4       11,230      ✅ Succeeded
  run-2026-0413-3  2026-04-13 17:45:00  3m 02s     4       15,102      ✅ Succeeded
  run-2026-0413-4  2026-04-13 17:30:00  8m 15s     4       14,890      ⚠️ Partial
  run-2026-0413-5  2026-04-13 17:15:00  2m 45s     4       13,445      ✅ Succeeded
```

### Per-Table Run Details

```
Copy Job → Monitor → Run Details (run-2026-0413-4)

  Table                        Rows   Duration  Status    Error
  ──────────────────────────────────────────────────────────────
  bronze_slot_transactions     8,230  1m 45s    ✅        —
  bronze_player_sessions       2,100  0m 32s    ✅        —
  bronze_machine_status        4,560  0m 48s    ✅        —
  bronze_compliance_events     0      5m 10s    ❌ Failed  ORA-12170: TNS:Connect timeout
```

### Watermark State Inspection

```
Copy Job → Monitor → Watermark State

  Table                        Current Watermark              Last Updated
  ─────────────────────────────────────────────────────────────────────────
  bronze_slot_transactions     2026-04-13T18:14:59.123Z       2026-04-13 18:17:34
  bronze_player_sessions       2026-04-13T18:12:30.456Z       2026-04-13 18:17:34
  bronze_machine_status        STATUS_CHANGE_ID = 4,823,107   2026-04-13 18:17:34
  bronze_compliance_events     2026-04-13T17:28:00.000Z       2026-04-13 17:33:15 ← STALE
```

### Common Issues and Resolutions

| Issue | Symptom | Root Cause | Resolution |
|-------|---------|-----------|------------|
| **Connection Timeout** | `ORA-12170: TNS:Connect timeout` | Source database unreachable | Check network connectivity, VPN/ExpressRoute, firewall rules |
| **Stale Watermark** | Table shows old watermark, new data not loading | Previous run failed before watermark update | Manually reset watermark or retry |
| **Duplicate Rows** | Target table has duplicate records | Source timestamp column not unique | Add upsert key; switch to Upsert write mode |
| **Schema Drift** | `Column 'NEW_COL' not found in mapping` | Source table added new column | Update column mapping in Copy Job configuration |
| **Slow Initial Load** | Initial full load takes hours | Large source table with no partitioning | Use parallel load (increase concurrent table limit) |
| **Throttling** | `429 Too Many Requests` (REST API source) | API rate limit exceeded | Reduce schedule frequency or add backoff settings |

---

## ⚡ Performance Optimization

### Source Query Optimization

| Optimization | Description | Impact |
|-------------|-------------|--------|
| **Index on Incremental Column** | Ensure the watermark column has an index on the source database | 10-100x faster incremental queries |
| **Partition Elimination** | If source table is partitioned by date, watermark queries benefit from partition pruning | Significant for large tables |
| **Column Projection** | Map only needed columns; exclude large BLOB/CLOB columns | Reduces network transfer and target storage |
| **Read Replicas** | Point Copy Job to a read replica instead of the primary database | Zero impact on OLTP performance |

### Copy Job Tuning

Copy job optimizes performance automatically based on data volume, and the official articles do not document user-tunable concurrency, batch-size or timeout settings. Earlier revisions listed such settings and per-scenario CU estimates; they are unpublished figures and were removed. The documented levers are:

- **Auto-partitioning (Preview):** parallel reads on large watermark-based copies (Advanced settings).
- **Subset queries:** filter at the source with a database query.
- **Staging:** custom Copy job staging for connectors that need it (see availability table).
- **Measure, do not assume:** use run history and [pricing for Copy job](https://learn.microsoft.com/fabric/data-factory/pricing-copy-job) with your own workload to estimate capacity use.

---

## 🧰 Write Settings, Observability and Operations

Documented in [What is Copy job?](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job) (verified 2026-12-04). Portal settings only; no REST or CLI calls are shown because none are documented for these options.

| Area | What to know |
|------|--------------|
| **Update methods** | Append (default), Merge (key columns default to the primary key), Overwrite, SCD Type 2 (Preview, CDC only). Storage destinations write new files and replace same-name files |
| **Subset copy** | Use a database query to copy a region, top N rows, or to cast a column (for example numeric `varchar` to integer) so it can serve as the watermark |
| **Audit columns** | Enable to add extraction time, source file path, workspace, job and run IDs, incremental window bounds and custom values to each destination row |
| **Change data feed** | In **Write settings** select **Enable CDF on destination**; applies to Lakehouse tables Copy job creates |
| **Auto-partitioning (Preview)** | Toggle under **Advanced settings** for large watermark-based copies |
| **Schedules and triggers** | Multiple schedules per job; **Run** at any time (incremental still moves only new changes). Use the Copy job activity in a pipeline for event triggers |
| **Hosting** | Choose cloud, on-premises data gateway or virtual network data gateway on the connection page |
| **CI/CD** | Git integration and deployment pipelines; a Variable library can parameterize connections per stage |
| **Monitoring** | Run history in the Copy job pane; with workspace monitoring enabled, query Copy job logs with KQL (see [Workspace Monitoring](workspace-monitoring.md)) |
| **Cost** | Serverless; see [pricing for Copy job](https://learn.microsoft.com/fabric/data-factory/pricing-copy-job). Earlier CU estimates on this page were removed because they are not published figures |

---

## ⚠️ Limitations

Limits below come from the official [CDC in copy job](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job) and [What is Copy job?](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job) articles (verified 2026-12-04). Earlier revisions of this page listed numeric caps (tables per job, parallelism, schedule minimum) that are not stated in those articles; they were removed rather than carried forward.

| Limitation | Details |
|-----------|---------|
| **Mixed CDC and non-CDC tables** | If a job selects both CDC-enabled and non-CDC tables, Copy job treats **all** tables as watermark-based incremental copy |
| **Net change capture only** | Full change capture is "coming later" per the official article |
| **Custom capture instances** | The CDC limitations list says only the default capture instance is supported. See the unconfirmed row above; do not rely on custom capture names |
| **SCD Type 2** | Preview. Not supported for Oracle CDC sources or when the destination schema was created by the user |
| **Change data feed** | The CDF toggle applies only to Lakehouse tables Copy job creates; CDF state on existing Lakehouse tables cannot be detected automatically |
| **Schema changes** | With column mapping, new source columns are ignored and a deleted or renamed mapped column fails the run. Without mapping, new columns are not synced and deleted columns stop syncing without removing destination data. Type changes must remain castable |
| **PostgreSQL** | Full and watermark incremental copy only (no CDC) |
| **Retention windows** | Snowflake change tracking and BigQuery change history retention must exceed the schedule interval or changes can be lost |
| **Region and sovereign clouds** | Same regional availability as Fabric; commercial documentation does not establish GCC or FedRAMP availability |

### Reset and recovery

A failed run does not change the state Copy job manages, and the next run resumes from the end of the last successful run. You can reset incremental copy back to a full copy at any time, for the whole job or per table.

> 📝 **Note**: Copy job is designed for incremental ingestion and replication. For complex transformation, joins and business logic continue to use Spark notebooks or Dataflow Gen2 in the Silver layer.

---

## 📚 References

| Resource | URL |
|----------|-----|
| What is Copy job? | https://learn.microsoft.com/fabric/data-factory/what-is-copy-job |
| CDC in copy job | https://learn.microsoft.com/fabric/data-factory/cdc-copy-job |
| Incremental copy in Copy job | https://learn.microsoft.com/fabric/data-factory/incremental-copy-job |
| Audit columns in Copy job | https://learn.microsoft.com/fabric/data-factory/audit-columns-copy-job |
| Workspace monitoring for Copy job | https://learn.microsoft.com/fabric/data-factory/copy-job-workspace-monitoring |
| Copy job connectors | https://learn.microsoft.com/fabric/data-factory/copy-job-connectors |
| Pricing for Copy job | https://learn.microsoft.com/fabric/data-factory/pricing-copy-job |
| SAP Datasphere CDC tutorial | https://learn.microsoft.com/fabric/data-factory/copy-job-tutorial-sap-datasphere |

---

## 🔗 Related Documents

- [Mirroring](mirroring.md) -- near-real-time replication when a Copy job schedule is not enough
- [Mirrored Catalogs and Extended Capabilities](mirrored-catalogs-and-extended-capabilities.md) -- Delta change data feed on mirrored data
- [Workspace Monitoring](workspace-monitoring.md) -- KQL logs for Copy job runs
- [Data Factory Pipeline Orchestration](data-factory-pipeline-orchestration.md) -- Copy job activity inside pipelines
- [Real-Time Intelligence](real-time-intelligence.md) -- For sub-second latency, use Eventstreams instead of Copy Job
- [Fabric IQ](fabric-iq.md) -- Query Copy Job-loaded Bronze tables with natural language
- [Data Governance Deep Dive](../best-practices/data-governance-deep-dive.md) -- Governance for incremental ingestion
- [Performance Best Practices](../best-practices/performance-parallelism.md) -- Delta table optimization post-ingestion
- [Fabric CI/CD Deployment](../best-practices/fabric-cicd-deployment.md) -- Deploy Copy Job configurations via CI/CD
- [Architecture](../architecture.md) -- System architecture overview

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Data Engineering, Data Factory, Platform Operations
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
