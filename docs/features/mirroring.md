---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Mirroring - Near-Real-Time Database Replication
type: feature
---
# 🔄 Mirroring - Near-Real-Time Database Replication


<div align="center" markdown>

**Replicate External Databases into OneLake Delta Tables — No ETL Pipelines Required**

![Category](https://img.shields.io/badge/Category-Data_Replication-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-GA_(some_sources_Preview)-green?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! note "Limited in GCC High"
    In GCC High, mirroring supports **mirrored Azure SQL Database only**; other mirroring sources on this page are not available there. See [Microsoft Learn](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high) (as of December 2026) and [Microsoft Fabric for US Government](fabric-us-government.md).

## 🏷️ Availability (as of 2026-12-04)

The **Status** badge above is this page's authoring status, not product availability. Availability is per source. Sources: [What is Mirroring in Fabric?](https://learn.microsoft.com/fabric/mirroring/overview) and each linked article, all checked 2026-12-04.

| Source | Mirroring type | Availability | Official article | Restrictions |
|--------|----------------|--------------|------------------|--------------|
| Azure SQL Database | Database | **GA** | [Azure SQL Database](https://learn.microsoft.com/fabric/mirroring/azure-sql-database) | One mirror per workspace source; 1,000 tables |
| Azure SQL Managed Instance | Database | **GA** | [Limitations](https://learn.microsoft.com/fabric/mirroring/azure-sql-managed-instance-limitations) | Update policy must be Always up to date or SQL Server 2025; no geo-DR; 1,000 tables; no CDC or replication on the source |
| SQL Server 2016-2022 | Database | **GA** | [SQL Server](https://learn.microsoft.com/fabric/mirroring/sql-server) | Needs CDC (sysadmin to set up), primary database of an availability group, on-premises or VNet data gateway, tables need a primary key, 1,000 tables |
| SQL Server 2025 | Database | **GA** | [SQL Server](https://learn.microsoft.com/fabric/mirroring/sql-server) | Azure Arc plus SQL extension; on-premises only (not Azure VM, not Linux); incompatible with CDC or replication on the source |
| Azure Cosmos DB (NoSQL API) | Database | **GA** | [Azure Cosmos DB](https://learn.microsoft.com/fabric/mirroring/azure-cosmos-db) | NoSQL API only; not available in sovereign clouds |
| Snowflake | Database and metadata | **GA** | [Snowflake](https://learn.microsoft.com/fabric/mirroring/snowflake) | Native and Iceberg tables, views (12-hour sync); no external, transient, temporary or dynamic tables; 1,000 tables; no direct Private Link or workspace identity; RLS/CLS not replicated |
| Azure Database for PostgreSQL | Database | **GA** | [PostgreSQL](https://learn.microsoft.com/fabric/mirroring/azure-database-postgresql) | Listed without a preview label in the overview |
| Google BigQuery | Database | **GA** | [BigQuery](https://learn.microsoft.com/fabric/mirroring/google-bigquery) | Overview banner: "now generally available. Production workloads are fully supported." |
| Azure Database for MySQL | Database | **Public preview** | [MySQL](https://learn.microsoft.com/fabric/mirroring/azure-database-mysql) | Public or private-endpoint servers only; VNet-enabled and HA servers unsupported; Burstable tier not supported as a source |
| Oracle | Database | **GA** | [Oracle](https://learn.microsoft.com/fabric/mirroring/oracle) | LogMiner, archive log and supplemental logging; on-premises data gateway 3000.282.5 or later; 1,000 tables; names under 30 characters |
| SAP (via SAP Datasphere) | Database | **GA** | [SAP](https://learn.microsoft.com/fabric/mirroring/sap) | Replication flow to ADLS Gen2: Parquet, Group Delta = None; SAP Datasphere Premium Outbound pricing |
| SharePoint list | Database and metadata | **GA** (per release notes) | [SharePoint list](https://learn.microsoft.com/fabric/mirroring/sharepoint-list) | The article has no preview banner and the September 2026 release notes list GA, but the mirroring overview table still labels it "(preview)". Moderate confidence |
| Azure Databricks Unity Catalog | Metadata (shortcuts) | **GA** | [Azure Databricks](https://learn.microsoft.com/fabric/mirroring/azure-databricks) | Metadata only, no data replication; views and metric views not shown; non-Delta external tables hidden |
| Open mirroring | Open | **GA** | [Open mirroring](https://learn.microsoft.com/fabric/mirroring/open-mirroring) | Landing-zone files plus public API |
| SQL database in Fabric | Database (automatic) | **GA** | [Mirroring overview](https://learn.microsoft.com/fabric/database/sql/mirroring-overview) | Automatically configured |

For catalog mirrors (Dremio, AWS Glue, Google), Azure Monitor, Delta change data feed, Snowflake views and the mirrored-database change feed, see [Mirrored Catalogs and Extended Capabilities](mirrored-catalogs-and-extended-capabilities.md).

Commercial documentation does not establish GCC, GCC High or FedRAMP availability. The GCC High note above predates this refresh and should be re-checked on Microsoft Learn before reliance.

> 🧪 **Hands-on walkthroughs:** [Mirroring database sources](../tutorials/capability-refresh/data-movement/02-mirroring-database-sources/README.md) and [Mirroring catalogs and open mirroring](../tutorials/capability-refresh/data-movement/03-mirroring-catalog-and-open/README.md)

---

## 🎯 Overview

Mirroring in Microsoft Fabric provides near-real-time replication of external databases into OneLake as Delta Lake tables. Instead of building complex ETL pipelines to extract, transform, and load data from operational systems, Mirroring captures changes at the source database level and continuously applies them to a mirrored Lakehouse or Warehouse in Fabric.

This fundamentally simplifies the data integration pattern: operational databases remain untouched while their data becomes instantly available for analytics, reporting, and AI workloads across the Fabric platform.

### Key Capabilities

| Capability | Description |
|-----------|-------------|
| **Near-Real-Time Sync** | Changes replicate within seconds to minutes, not hours or days |
| **No ETL Required** | Direct database-to-OneLake replication without pipeline code |
| **Delta Lake Output** | All mirrored data lands as Delta tables in OneLake |
| **Schema Propagation** | DDL changes (new columns, type changes) propagate automatically |
| **Initial Snapshot** | Full table snapshot on first sync, then incremental changes |
| **Multiple Sources** | Single Fabric workspace can mirror from multiple database engines |
| **SQL Analytics Endpoint** | Mirrored data is immediately queryable via SQL analytics endpoint |
| **Governance Integration** | Purview lineage, sensitivity labels, and RLS apply to mirrored data |

### Why Mirroring Matters

Traditional data integration requires teams to build and maintain ETL pipelines for every source system. Each pipeline needs error handling, retry logic, schema evolution, monitoring, and testing. Mirroring eliminates this entire category of work for supported databases.

```mermaid
flowchart LR
    subgraph Traditional["❌ Traditional ETL"]
        SRC1["Source DB"] --> EXT["Extract<br/>Scripts"]
        EXT --> TRN["Transform<br/>Logic"]
        TRN --> LDR["Load<br/>Pipeline"]
        LDR --> TGT1["Target<br/>Tables"]
    end

    subgraph Mirroring["✅ Fabric Mirroring"]
        SRC2["Source DB"] --> MIR["Mirroring<br/>(Automatic)"]
        MIR --> TGT2["OneLake<br/>Delta Tables"]
    end

    style Traditional fill:#E74C3C,stroke:#C0392B,color:#fff
    style Mirroring fill:#27AE60,stroke:#1E8449,color:#fff
```

> 📝 **Note**: Mirroring is not a replacement for all ETL. It replicates source data as-is (bronze layer). You still need Silver and Gold layer transformations for business logic, deduplication, and aggregation. Mirroring replaces only the ingestion pipeline.

---

## 🏗️ Architecture

### Replication Architecture

Mirroring operates through a change feed mechanism that varies by source database type. At a high level, the architecture follows this pattern:

```mermaid
flowchart TB
    subgraph Sources["🗄️ Source Databases"]
        ORA["Oracle<br/>Gaming System"]
        SAP["SAP<br/>(via Datasphere)"]
        CSDB["Cosmos DB<br/>IoT Data"]
        ASQL["Azure SQL DB<br/>Operations"]
        BQ["BigQuery<br/>Analytics"]
        MY["MySQL<br/>Web App"]
    end

    subgraph Replication["🔄 Mirroring Engine"]
        CF["Change Feed<br/>Capture"]
        SNAP["Initial<br/>Snapshot"]
        INCR["Incremental<br/>Sync"]
        SCH["Schema<br/>Propagation"]
    end

    subgraph OneLake["🏠 OneLake"]
        DLT["Delta Lake<br/>Tables"]
        SQL["SQL Analytics<br/>Endpoint"]
        META["Metadata<br/>& Lineage"]
    end

    subgraph Consumers["📊 Consumers"]
        LH["Lakehouse<br/>Notebooks"]
        WH["Warehouse<br/>T-SQL"]
        PBI["Power BI<br/>Direct Lake"]
        NB["Spark<br/>Notebooks"]
    end

    Sources --> Replication
    CF --> SNAP
    CF --> INCR
    CF --> SCH
    Replication --> OneLake
    OneLake --> Consumers

    style Sources fill:#E74C3C,stroke:#C0392B,color:#fff
    style Replication fill:#6C3483,stroke:#4A235A,color:#fff
    style OneLake fill:#2471A3,stroke:#1A5276,color:#fff
    style Consumers fill:#27AE60,stroke:#1E8449,color:#fff
```

### Replication Process

```mermaid
sequenceDiagram
    participant SRC as Source Database
    participant MIR as Mirroring Engine
    participant OL as OneLake
    participant SQL as SQL Endpoint
    participant PBI as Power BI

    Note over SRC,MIR: Phase 1: Initial Snapshot
    MIR->>SRC: Read full table contents
    SRC-->>MIR: Return all rows
    MIR->>OL: Write Delta Parquet files
    OL-->>SQL: Auto-register tables

    Note over SRC,MIR: Phase 2: Incremental Sync
    loop Every few seconds
        MIR->>SRC: Poll change feed / log
        SRC-->>MIR: Return changed rows (INSERT/UPDATE/DELETE)
        MIR->>OL: Apply changes to Delta tables
        OL-->>SQL: Update metadata
    end

    Note over SRC,MIR: Phase 3: Schema Evolution
    SRC->>MIR: DDL change detected (ALTER TABLE)
    MIR->>OL: Propagate schema change
    OL-->>SQL: Update column definitions

    PBI->>SQL: Query mirrored data
    SQL-->>PBI: Return results (Direct Lake)
```

### Component Responsibilities

| Component | Role | Details |
|-----------|------|---------|
| **Change Feed** | Captures changes from source | Uses CDC, transaction logs, or change tracking depending on source |
| **Snapshot Engine** | Performs initial full load | Reads entire tables in parallel chunks for fast initial sync |
| **Incremental Engine** | Applies ongoing changes | Processes inserts, updates, and deletes in near-real-time |
| **Schema Manager** | Handles DDL propagation | Detects column additions, type changes, and table drops |
| **Landing Zone** | Temporary staging | Buffers changes before committing to Delta tables |
| **Delta Writer** | Writes to OneLake | Converts changes to Delta Lake format with proper partitioning |
| **SQL Endpoint** | Provides query access | Auto-generates views over mirrored Delta tables |

---

## 🔌 Supported Sources

### Source Database Matrix

Table caps and mechanisms below come from each source's official limitations article (verified 2026-12-04). Per-source stage is in the availability table above.

| Source | Capture mechanism (official) | Max tables | Notes |
|--------|------------------------------|-----------|-------|
| **Azure SQL Database** | Change Tracking based | 1,000 | Earlier revisions of this page said 500 |
| **Azure SQL Managed Instance** | Source-native | 1,000 | Update policy prerequisite (see availability table) |
| **SQL Server 2016-2022** | Native CDC | 1,000 | CDC must be enabled; sysadmin for setup |
| **SQL Server 2025** | Engine scans transaction log and publishes files to the Fabric landing zone | 1,000 | Azure Arc required |
| **Azure Cosmos DB** | Change feed | See article | NoSQL API only |
| **Snowflake** | Replicator polls the source and backs off up to one hour when idle; DDL changes can trigger a reseed | 1,000 | Earlier revisions described Snowflake Streams, which the official article does not document |
| **Oracle** | LogMiner | 1,000 | Earlier revisions said 500 |
| **SAP** | SAP Datasphere replication flow lands Parquet in ADLS Gen2 | See article | Not SAP HANA via SLT or triggers |
| **Google BigQuery / PostgreSQL / MySQL** | Source-native change capture | See each article | BigQuery and PostgreSQL GA; MySQL preview |
| **SharePoint list** | Per the SharePoint list article | See article | Earlier revisions listed a 100-table cap that is not in the official article |
| **Azure Databricks Unity Catalog** | Metadata mirroring through shortcuts | n/a | Not Delta change data feed |
| **Open mirroring** | Application writes files to the landing zone | n/a | No SDK |

Mirroring runs continuously; changes can be published as fast as every 15 seconds depending on source, region, volume and gateway resources. For database mirroring on provisioned capacity F2 or higher, replica storage is free up to 1 TB per capacity unit purchased, and background replication compute is free (queries over the data are billed normally). A running capacity is required.

### Open Mirroring

Open mirroring lets any application land change data into a mirrored database item based on the open Delta Lake table format and the public APIs. It is a **file-based landing zone**, not an SDK. Create an open mirrored database in the portal or through the public API, then write files to the landing zone URL shown on the item **Home** page.

Documented landing-zone rules ([format reference](https://learn.microsoft.com/fabric/mirroring/open-mirroring-landing-zone-format)):

- Path: `https://onelake.dfs.fabric.microsoft.com/<workspace id>/<mirrored database id>/Files/LandingZone/<TableName>/` (use `<schema>.schema` folders for schemas).
- Each table folder contains `_metadata.json` with `keyColumns`; without key columns updates and deletes are not possible, and key columns cannot be changed once set.
- Data files are Parquet or delimited text (optionally Snappy, GZIP or ZSTD), named with 20 digits in increasing order (`00000000000000000001.parquet`).
- Incremental rows carry a final `__rowMarker__` column: `0` insert, `1` update, `2` delete, `4` upsert. The initial load does not need it.

```json
{
   "keyColumns" : ["EmployeeID"]
}
```

```text
EmployeeID,EmployeeLocation,__rowMarker__
E0001,Redmond,0
E0002,Redmond,0
E0001,Bellevue,1
```

> 💡 **Tip**: For on-premises sources that cannot be reached directly, run a partner or custom application behind your firewall that writes to the landing zone over outbound HTTPS. Check the open mirroring article for supported partners.

---

## ⚙️ Configuration & Setup

### Prerequisites

| Requirement | Details |
|------------|---------|
| **Fabric Capacity** | F64 or higher recommended for production mirroring workloads |
| **Fabric Workspace** | Workspace with Contributor or higher permissions |
| **Source Access** | Read access to source database with CDC/change tracking enabled |
| **Network** | Source database accessible from Fabric (public endpoint, managed VNet, or on-premises gateway) |
| **Mirroring Enabled** | Tenant admin must enable Mirroring in Fabric admin portal |

### Setup: Oracle Database Mirroring

Oracle mirroring (GA March 2026) uses Oracle LogMiner to capture changes from the redo logs.

**Step 1: Prepare Oracle Source**

```sql
-- Enable supplemental logging (Oracle DBA)
ALTER DATABASE ADD SUPPLEMENTAL LOG DATA;
ALTER DATABASE ADD SUPPLEMENTAL LOG DATA (ALL) COLUMNS;

-- Create a dedicated mirroring user
CREATE USER fabric_mirror IDENTIFIED BY "<strong-password>";
GRANT CREATE SESSION TO fabric_mirror;
GRANT SELECT ANY TABLE TO fabric_mirror;
GRANT SELECT_CATALOG_ROLE TO fabric_mirror;
GRANT EXECUTE_CATALOG_ROLE TO fabric_mirror;
GRANT SELECT ON V_$LOGMNR_CONTENTS TO fabric_mirror;
GRANT SELECT ON V_$LOG TO fabric_mirror;
GRANT SELECT ON V_$ARCHIVED_LOG TO fabric_mirror;
GRANT LOGMINING TO fabric_mirror;  -- Oracle 12c+
```

**Step 2: Create Mirrored Database in Fabric**

```
Workspace → + New → Mirrored Database
  Name: mir-oracle-gaming
  Description: Mirror of Oracle gaming management system
  Source Type: Oracle Database
```

**Step 3: Configure Connection**

```
Connection Settings:
  Server: <oracle-host>
  Port: 1521
  Service Name: GAMINGDB
  Authentication: Basic (username/password)
  Username: fabric_mirror
  Password: (from Key Vault)

Network:
  ☑ Use on-premises data gateway
  Gateway: gw-casino-datacenter
```

**Step 4: Select Tables**

```
Available Tables:
  ☑ GAMING.SLOT_MACHINES        (125,000 rows)
  ☑ GAMING.PLAYER_ACCOUNTS      (2,500,000 rows)
  ☑ GAMING.TRANSACTIONS         (50,000,000 rows)
  ☑ GAMING.COMPLIANCE_EVENTS    (500,000 rows)
  ☑ GAMING.TABLE_GAME_SESSIONS  (10,000,000 rows)
  ☐ GAMING.AUDIT_LOG            (excluded — too large for initial sync)
  ☐ SYS.%                       (system tables — not available)

Table Selection: 5 of 7 tables selected
Estimated Initial Snapshot: ~45 minutes
```

**Step 5: Start Mirroring**

```
Review Configuration:
  Source: Oracle 19c — <oracle-host>:1521/GAMINGDB
  Tables: 5 selected
  Target: mir-oracle-gaming (Mirrored Database)
  Replication Mode: Continuous (initial snapshot + incremental)
  
  [Start Mirroring]
```

### Setup: Azure Cosmos DB Mirroring

Cosmos DB mirroring uses the native Cosmos DB change feed, which provides a built-in ordered log of all changes.

**Step 1: Enable Change Feed on Cosmos DB**

```json
// Cosmos DB container must have change feed enabled (default for new containers)
// For existing containers, verify:
{
    "id": "sensor-readings",
    "changeFeedPolicy": {
        "retentionDuration": "P7D",
        "logRetentionDuration": 10080
    }
}
```

**Step 2: Create Mirrored Database**

```
Workspace → + New → Mirrored Database
  Name: mir-cosmos-iot
  Description: Mirror of Cosmos DB IoT sensor data
  Source Type: Azure Cosmos DB

Connection:
  Account: cosmos-epa-sensors.documents.azure.com
  Authentication: Account Key or Managed Identity
  Database: iot-telemetry

Containers:
  ☑ sensor-readings      (50M documents)
  ☑ device-registry      (10K documents)
  ☑ alert-history        (500K documents)

Options:
  ☑ Include nested properties as columns
  ☑ Flatten arrays (max depth: 3)
```

> 📝 **Note**: Cosmos DB mirroring flattens the JSON document structure into tabular columns. Deeply nested objects may require post-processing in a notebook or Warehouse view to fully normalize.

### Setup: SAP Mirroring (SAP Datasphere)

Mirroring for SAP is built on **SAP Datasphere**, not SAP HANA SLT or triggers (stage: GA; see the [SAP article](https://learn.microsoft.com/fabric/mirroring/sap) and [tutorial](https://learn.microsoft.com/fabric/mirroring/sap-datasphere-tutorial)).

1. In SAP Datasphere, create a **replication flow** from your SAP source to **ADLS Gen2** as the target.
2. Configure the flow with **Group Delta = None**, **Parquet** as the file format and load type **Initial and Delta**.
3. In Fabric, create a mirrored database for SAP and connect it to the target storage, following the tutorial.
4. Budget for **SAP Datasphere Premium Outbound** licensing, which is billed by SAP and is separate from Fabric.

Restrictions and exact prerequisites are in the official article; this page does not reproduce SAP-side configuration screens.

---

## 🔄 Change Data Capture Mechanics

### CDC Methods by Source

Each source database uses a different mechanism to capture changes. Understanding these differences is critical for capacity planning and latency expectations.

| Source | CDC Method | How It Works | Latency | Impact on Source |
|--------|-----------|-------------|---------|-----------------|
| **Azure SQL DB** | Change Tracking based | Source-native change tracking per the Azure SQL Database article | Seconds | Minimal (built-in feature) |
| **SQL Server 2016-2022** | Native CDC | CDC enabled on the source database and tables | Seconds to minutes | CDC capture jobs on the source |
| **Oracle** | LogMiner | Reads Oracle redo logs to extract DML operations | Minutes | Moderate (log reading CPU) |
| **Cosmos DB** | Change Feed | Built-in ordered log of all document changes | Seconds | None (native feature) |
| **SAP** | SAP Datasphere replication flow | Delta files landed in ADLS Gen2 and picked up by Fabric | Minutes | Handled on the SAP Datasphere side |
| **Snowflake** | Polling replicator | Fabric polls source tables and backs off when idle; DDL changes can trigger a reseed | Minutes | Snowflake warehouse compute while polling |
| **MySQL** | Binary Log | Reads MySQL binlog for row-level changes | Minutes | Minimal (binlog always on) |
| **BigQuery** | CDC Stream | BigQuery change data capture streaming | Minutes | Minimal |
| **Databricks Unity** | Metadata mirroring | Catalog, schema and table metadata synchronized; data read in place through shortcuts | Seconds to minutes | None (no data replication) |

### Initial Snapshot vs. Incremental Sync

```mermaid
flowchart TB
    subgraph Snapshot["📸 Initial Snapshot"]
        S1["Read source table<br/>in parallel chunks"]
        S2["Convert to Delta<br/>Parquet format"]
        S3["Write to OneLake<br/>landing zone"]
        S4["Register in SQL<br/>analytics endpoint"]
        S1 --> S2 --> S3 --> S4
    end

    subgraph Incremental["🔄 Incremental Sync"]
        I1["Poll change feed<br/>(every few seconds)"]
        I2["Extract INSERT /<br/>UPDATE / DELETE"]
        I3["Apply MERGE to<br/>Delta table"]
        I4["Compact Delta<br/>files periodically"]
        I1 --> I2 --> I3 --> I4
        I4 -.->|"Loop"| I1
    end

    Snapshot -->|"Snapshot complete"| Incremental

    style Snapshot fill:#2471A3,stroke:#1A5276,color:#fff
    style Incremental fill:#27AE60,stroke:#1E8449,color:#fff
```

### How Changes Are Applied

Mirroring uses Delta Lake MERGE operations to apply incremental changes:

```sql
-- Conceptual MERGE operation (executed internally by Mirroring engine)
MERGE INTO onelake.gaming_transactions AS target
USING staging.gaming_transactions_changes AS source
ON target.transaction_id = source.transaction_id
WHEN MATCHED AND source._operation = 'UPDATE' THEN
    UPDATE SET
        target.amount = source.amount,
        target.status = source.status,
        target._mirror_updated_at = source._change_timestamp
WHEN MATCHED AND source._operation = 'DELETE' THEN
    DELETE
WHEN NOT MATCHED AND source._operation = 'INSERT' THEN
    INSERT (transaction_id, amount, status, _mirror_updated_at)
    VALUES (source.transaction_id, source.amount, source.status, source._change_timestamp);
```

### System Columns Added by Mirroring

Every mirrored table includes system columns for tracking replication state:

| Column | Type | Description |
|--------|------|-------------|
| `_mirror_created_at` | datetime2 | When the row was first replicated |
| `_mirror_updated_at` | datetime2 | When the row was last updated by mirroring |
| `_mirror_operation` | varchar | Last operation type (INSERT, UPDATE, DELETE) |
| `_mirror_sequence` | bigint | Monotonically increasing sequence number |

> ⚠️ **Warning**: Do not use `_mirror_*` columns in your business logic. These are internal tracking columns that may change format between Fabric updates. Use source-side timestamps for business time-based queries.

---

## 📊 Monitoring Mirroring

### Replication Status Dashboard

Fabric provides a built-in monitoring dashboard for each mirrored database item:

> **Mirrored Database → Monitor Tab**

| Metric | Value |
|---|---|
| **Overall Status** | 🟢 Running |
| **Last Sync** | `2026-04-13 14:30:22 UTC` |
| **Replication Lag** | 12 seconds |
| **Tables** | 5 / 5 syncing |
| **Rows Replicated** | 63,125,000 |
| **Data Size** | 24.8 GB (Delta compressed) |

### Per-Table Metrics

| Metric | Description | Alert Threshold |
|--------|-------------|-----------------|
| **Replication Lag** | Time between source change and OneLake commit | > 5 minutes |
| **Rows Pending** | Changes captured but not yet applied | > 100,000 |
| **Snapshot Progress** | Percentage of initial snapshot completed | Stalled > 1 hour |
| **Error Count** | Replication errors in last 24 hours | > 0 |
| **Throughput (rows/sec)** | Current replication throughput | < 100 sustained |
| **Delta File Count** | Number of Delta files (compaction indicator) | > 1,000 per table |

### Monitoring KQL Queries

If you forward mirroring metrics to an Eventhouse or Log Analytics workspace:

```kql
// Replication lag trend over last 24 hours
MirroringMetrics
| where TimeGenerated > ago(24h)
| where MetricName == "ReplicationLagSeconds"
| summarize AvgLag = avg(MetricValue), MaxLag = max(MetricValue) by bin(TimeGenerated, 15m), TableName
| render timechart
```

```kql
// Tables with replication errors
MirroringMetrics
| where TimeGenerated > ago(24h)
| where MetricName == "ErrorCount" and MetricValue > 0
| summarize TotalErrors = sum(MetricValue), LastError = max(TimeGenerated) by TableName
| order by TotalErrors desc
```

### Alerting Configuration

| Alert | Condition | Severity | Action |
|-------|-----------|----------|--------|
| **High Replication Lag** | Lag > 5 min for 10+ min | Warning | Notify data engineering team |
| **Replication Stopped** | No sync activity for 30+ min | Critical | Page on-call + investigate source |
| **Snapshot Failure** | Initial snapshot fails or stalls | Critical | Review source connectivity |
| **Schema Conflict** | DDL change cannot be propagated | Warning | Manual schema review required |
| **Capacity Throttling** | CU exhaustion throttling mirroring | Critical | Scale capacity or pause non-critical workloads |

---

## 🎰 Casino Implementation

### Scenario: Mirror Oracle Gaming Management System

A casino operates an Oracle 19c database as its core gaming management system (GMS). This system tracks slot machine configurations, player accounts, financial transactions, and compliance events. The goal is to mirror this data into Fabric for real-time analytics without impacting the production GMS.

### Architecture

```mermaid
flowchart TB
    subgraph OnPrem["🏢 Casino Data Center"]
        ORA["Oracle 19c<br/>Gaming Management<br/>System"]
        GW["On-Premises<br/>Data Gateway"]
    end

    subgraph Fabric["🔷 Microsoft Fabric"]
        MIR["Mirrored Database<br/>mir-oracle-gaming"]
        LH["Lakehouse<br/>lh_silver"]
        WH["Warehouse<br/>wh_gold"]
        PBI["Power BI<br/>Floor Dashboard"]
    end

    subgraph Analytics["📊 Use Cases"]
        RT["Real-Time<br/>Floor Monitor"]
        COMP["Compliance<br/>CTR/SAR"]
        PERF["Slot<br/>Performance"]
        PLY["Player<br/>360 View"]
    end

    ORA -->|"CDC via LogMiner"| GW
    GW -->|"Outbound HTTPS"| MIR
    MIR -->|"Delta Tables"| LH
    LH -->|"Transformed"| WH
    WH -->|"Direct Lake"| PBI
    PBI --> Analytics

    style OnPrem fill:#E74C3C,stroke:#C0392B,color:#fff
    style Fabric fill:#6C3483,stroke:#4A235A,color:#fff
    style Analytics fill:#27AE60,stroke:#1E8449,color:#fff
```

### Mirrored Tables

| Oracle Table | Rows | Sync Frequency | Fabric Table | Use Case |
|-------------|------|----------------|-------------|----------|
| `GAMING.SLOT_MACHINES` | 125,000 | Minutes | `mir_slot_machines` | Asset tracking, utilization |
| `GAMING.PLAYER_ACCOUNTS` | 2,500,000 | Minutes | `mir_player_accounts` | Player 360, loyalty analytics |
| `GAMING.TRANSACTIONS` | 50,000,000 | Minutes | `mir_transactions` | Revenue analytics, CTR detection |
| `GAMING.COMPLIANCE_EVENTS` | 500,000 | Minutes | `mir_compliance_events` | SAR/CTR filing, audit trail |
| `GAMING.TABLE_GAME_SESSIONS` | 10,000,000 | Minutes | `mir_table_sessions` | Table game performance |

### Casino Analytics on Mirrored Data

```sql
-- Revenue by slot denomination (last 24 hours) — runs on SQL analytics endpoint
SELECT
    sm.denomination,
    sm.manufacturer,
    COUNT(DISTINCT t.machine_id) AS active_machines,
    SUM(t.wager_amount) AS total_coin_in,
    SUM(t.payout_amount) AS total_coin_out,
    ROUND((SUM(t.wager_amount) - SUM(t.payout_amount)) / NULLIF(SUM(t.wager_amount), 0) * 100, 2) AS hold_pct
FROM mir_transactions t
    INNER JOIN mir_slot_machines sm ON t.machine_id = sm.machine_id
WHERE t._mirror_updated_at >= DATEADD(hour, -24, GETUTCDATE())
GROUP BY sm.denomination, sm.manufacturer
ORDER BY total_coin_in DESC;
```

```sql
-- CTR threshold detection (transactions >= $10,000)
SELECT
    pa.player_id,
    pa.first_name,
    pa.last_name,
    t.transaction_type,
    t.amount,
    t.transaction_time,
    ce.filing_status
FROM mir_transactions t
    INNER JOIN mir_player_accounts pa ON t.player_id = pa.player_id
    LEFT JOIN mir_compliance_events ce ON t.transaction_id = ce.source_transaction_id
WHERE t.amount >= 10000
    AND t.transaction_type IN ('cash_in', 'cash_out', 'chip_purchase')
    AND t.transaction_time >= DATEADD(day, -1, GETUTCDATE())
ORDER BY t.amount DESC;
```

### Compliance Benefits

| Requirement | Traditional Approach | With Mirroring |
|------------|---------------------|----------------|
| **CTR Filing** | Nightly batch extract, next-day detection | Near-real-time detection within minutes |
| **SAR Pattern Detection** | Weekly batch analysis of structuring | Continuous monitoring of transaction patterns |
| **Audit Trail** | Separate audit database with lag | Mirrored audit events with replication lineage |
| **Regulatory Reporting** | Manual export from Oracle | Automated Power BI reports on mirrored data |

---

## 🏛️ Federal Agency Implementation

### 🌾 USDA: Mirror SAP for Grant Disbursement

The USDA uses SAP for managing agricultural grant programs. Mirroring SAP data (through SAP Datasphere) into Fabric enables analytics teams to track grant disbursement, vendor payments, and budget utilization without accessing the production SAP system.

```mermaid
flowchart TB
    subgraph SAP["🏛️ USDA SAP"]
        BKPF["BKPF<br/>Accounting Headers"]
        BSEG["BSEG<br/>Line Items"]
        EKPO["EKPO<br/>Purchase Orders"]
        VBAK["VBAK<br/>Sales Documents"]
    end

    subgraph Fabric["🔷 Fabric"]
        MIR2["Mirrored Database<br/>mir-sap-grants"]
        NB["Notebook<br/>Grant Analytics"]
        PBI2["Power BI<br/>Budget Dashboard"]
    end

    SAP -->|"SAP Datasphere replication flow"| MIR2
    MIR2 --> NB
    MIR2 --> PBI2

    style SAP fill:#E74C3C,stroke:#C0392B,color:#fff
    style Fabric fill:#2471A3,stroke:#1A5276,color:#fff
```

**Key analytics on mirrored SAP data:**

```sql
-- Grant disbursement tracking by program
SELECT
    bkpf.BUKRS AS company_code,
    bseg.HKONT AS gl_account,
    bseg.ZUONR AS grant_program,
    COUNT(*) AS document_count,
    SUM(bseg.DMBTR) AS total_disbursed,
    MIN(bkpf.BUDAT) AS earliest_posting,
    MAX(bkpf.BUDAT) AS latest_posting
FROM mir_bkpf bkpf
    INNER JOIN mir_bseg bseg ON bkpf.BELNR = bseg.BELNR AND bkpf.BUKRS = bseg.BUKRS
WHERE bkpf.BLART = 'KZ'  -- Payment document type
    AND bkpf.GJAHR = 2026
GROUP BY bkpf.BUKRS, bseg.HKONT, bseg.ZUONR
ORDER BY total_disbursed DESC;
```

### 🌊 EPA: Mirror Cosmos DB for IoT Sensors

The EPA uses Azure Cosmos DB to store real-time water quality sensor readings from treatment plants nationwide. Mirroring enables analytics and compliance reporting without impacting the operational IoT pipeline.

**Mirrored containers:**

| Cosmos Container | Documents | Partition Key | Fabric Table | Purpose |
|-----------------|-----------|--------------|-------------|---------|
| `sensor-readings` | 50M | `/station_id` | `mir_sensor_readings` | Water quality time-series |
| `device-registry` | 10K | `/region` | `mir_device_registry` | Sensor metadata |
| `alert-history` | 500K | `/facility_id` | `mir_alert_history` | Compliance alerts |

```sql
-- EPA compliance: Stations exceeding Safe Drinking Water Act MCLs
SELECT
    dr.station_name,
    dr.facility_name,
    dr.region,
    sr.parameter_name,
    AVG(sr.value) AS avg_reading,
    MAX(sr.value) AS max_reading,
    CASE
        WHEN sr.parameter_name = 'turbidity' AND MAX(sr.value) > 4.0 THEN 'VIOLATION'
        WHEN sr.parameter_name = 'lead' AND MAX(sr.value) > 0.015 THEN 'VIOLATION'
        WHEN sr.parameter_name = 'ph' AND (MIN(sr.value) < 6.5 OR MAX(sr.value) > 8.5) THEN 'VIOLATION'
        ELSE 'COMPLIANT'
    END AS compliance_status
FROM mir_sensor_readings sr
    INNER JOIN mir_device_registry dr ON sr.station_id = dr.station_id
WHERE sr._mirror_updated_at >= DATEADD(day, -7, GETUTCDATE())
GROUP BY dr.station_name, dr.facility_name, dr.region, sr.parameter_name
HAVING compliance_status = 'VIOLATION'
ORDER BY max_reading DESC;
```

### 🏔️ DOI: Mirror for Park Visitor Analytics

The Department of Interior mirrors its park management database to analyze visitor patterns, resource allocation, and environmental impact across the National Park System.

### ✈️ DOT/FAA: Mirror for Flight Operations

The DOT/FAA mirrors its operational databases to provide near-real-time flight delay analytics and runway utilization reporting, supporting both operational decisions and public transparency requirements.

> 💡 **Tip**: Federal agencies should enable Managed VNet for mirroring connections to ensure all data flows through Azure backbone network and meets FedRAMP boundary requirements. See [Network Security Best Practices](../best-practices/network-security.md) for configuration details.

---

## 🔐 Security & Governance

### Network Security

| Connectivity Option | Use Case | Configuration |
|--------------------|----------|---------------|
| **Public Endpoint** | Cloud-hosted sources (Azure SQL, Cosmos DB) | Firewall rules to allow Fabric service IPs |
| **Managed VNet** | Cloud sources requiring private connectivity | Private endpoints within Fabric managed VNet |
| **On-Premises Gateway** | On-prem databases (Oracle, SAP) | Self-hosted integration runtime behind firewall |
| **ExpressRoute** | High-throughput, low-latency replication | Dedicated circuit from data center to Azure |

### Authentication

| Source | Supported Auth | Recommended |
|--------|---------------|-------------|
| **Azure SQL DB** | SQL Auth, AAD, MI | Managed Identity (MI) |
| **Oracle** | Basic (username/password) | Dedicated service account + Key Vault |
| **Cosmos DB** | Account Key, AAD, MI | Managed Identity (MI) |
| **SAP (Datasphere)** | See the SAP article | Follow the official SAP mirroring article |
| **Snowflake** | Basic, Key Pair | Key Pair authentication |
| **MySQL** | Basic | Dedicated service account + Key Vault |

### Data Governance

| Governance Feature | Support | Details |
|-------------------|---------|---------|
| **Purview Lineage** | ✅ Automatic | Source-to-mirrored-table lineage tracked automatically |
| **Sensitivity Labels** | ✅ Inherited | Labels from source propagate to mirrored tables |
| **Row-Level Security** | ✅ On mirrored data | RLS policies defined on SQL analytics endpoint |
| **Column-Level Security** | ✅ On mirrored data | CLS restricts column access on SQL endpoint |
| **Data Masking** | ✅ DDM on SQL endpoint | Dynamic data masking on mirrored columns |
| **Audit Logs** | ✅ Full | All access to mirrored data logged in audit trail |

### Compliance Considerations

| Standard | Requirement | How Mirroring Addresses |
|----------|-------------|------------------------|
| **NIGC MICS** | Gaming data integrity | Full audit trail via `_mirror_*` columns |
| **FinCEN BSA** | Transaction monitoring | Near-real-time CTR/SAR detection on mirrored data |
| **FedRAMP** | Data residency & encryption | Managed VNet + CMK encryption on OneLake |
| **HIPAA** | PHI protection | CLS/DDM on mirrored health data columns |
| **PCI-DSS** | Cardholder data | DDM on card number columns in mirrored tables |

> ⚠️ **Warning**: Mirroring replicates data as-is from the source. If the source contains PII, PHI, or regulated data, ensure appropriate security controls (RLS, CLS, DDM, sensitivity labels) are configured on the mirrored database item BEFORE granting user access.

---

## ⚠️ Limitations

### Current Limitations

| Limitation | Details | Workaround |
|-----------|---------|------------|
| **Table Count** | Maximum 1,000 tables per mirrored database for the sources whose limitations articles state it (Azure SQL MI, SQL Server, Oracle, Snowflake); confirm other sources in their articles | Create multiple mirrored database items |
| **Row Size** | Maximum 4 MB per row after serialization | Split large LOB columns into separate tables |
| **Column Types** | Spatial, XML, and certain LOB types not supported | Extract as text/JSON before mirroring |
| **DDL Scope** | Only ADD COLUMN propagated for some sources | Manual schema sync for DROP/RENAME |
| **Delete Handling** | Soft deletes may not propagate for all sources | Use change tracking columns at source |
| **Initial Snapshot** | Large tables (100M+ rows) may take hours | Schedule during maintenance window |
| **Replication Lag** | Varies by source: seconds (Azure SQL) to minutes (Oracle) | Design for eventual consistency |
| **Single Region** | Mirrored database must be in same region as capacity | Use shortcuts for cross-region access |
| **No Write-Back** | Mirroring is read-only into Fabric | Use Translytical Task Flows for write-back |
| **Source Impact** | Oracle LogMiner and SQL Server CDC consume source resources | Size source servers for CDC overhead |
| **Schema Conflicts** | Column name collisions with system columns | Rename source columns before mirroring |

### What Mirroring Is Not

| Expectation | Reality |
|------------|---------|
| **Bi-directional sync** | Mirroring is one-way: source → Fabric only |
| **Real-time (sub-second)** | Near-real-time (seconds to minutes depending on source) |
| **ETL replacement** | Replaces ingestion only; Silver/Gold transformations still needed |
| **Database migration** | Not a migration tool; the source database continues to operate |
| **Streaming** | For true streaming, use Eventstream; Mirroring is change-based batch |

---

## 📚 References

| Resource | URL |
|----------|-----|
| Mirroring Overview | https://learn.microsoft.com/fabric/database/mirrored-database/overview |
| Mirror Azure SQL Database | https://learn.microsoft.com/fabric/database/mirrored-database/azure-sql-database |
| Mirror Cosmos DB | https://learn.microsoft.com/fabric/database/mirrored-database/azure-cosmos-db |
| Mirror Oracle | https://learn.microsoft.com/fabric/database/mirrored-database/oracle |
| Mirror SAP (SAP Datasphere) | https://learn.microsoft.com/fabric/mirroring/sap |
| Mirror Snowflake | https://learn.microsoft.com/fabric/database/mirrored-database/snowflake |
| Mirror Azure Databricks | https://learn.microsoft.com/fabric/database/mirrored-database/azure-databricks |
| Open Mirroring | https://learn.microsoft.com/fabric/database/mirrored-database/open-mirroring |
| Mirroring Monitoring | https://learn.microsoft.com/fabric/database/mirrored-database/monitor |
| Mirroring Troubleshooting | https://learn.microsoft.com/fabric/database/mirrored-database/troubleshoot |
| Mirroring Security | https://learn.microsoft.com/fabric/database/mirrored-database/security |
| On-Premises Data Gateway | https://learn.microsoft.com/data-integration/gateway/service-gateway-onprem |
| Delta Lake MERGE | https://docs.delta.io/latest/delta-update.html#upsert-into-a-table-using-merge |

---

### SharePoint List Mirroring (GA per release notes)

SharePoint list mirroring brings list data into OneLake as Delta tables for SQL, Spark and Power BI. Stage: the [SharePoint list article](https://learn.microsoft.com/fabric/mirroring/sharepoint-list) has no preview banner and the September 2026 release notes list it as generally available, but the mirroring overview table still labels it "(preview)"; treat as GA with moderate confidence and recheck before customer commitments. It supports database mirroring plus metadata mirroring (document libraries through shortcuts), and replication compute is free like other mirroring.

Configure it in the portal by creating a mirrored database, choosing **SharePoint list** as the source, authenticating, and selecting the site and lists, as in the [tutorial](https://learn.microsoft.com/fabric/mirroring/sharepoint-list-tutorial). Earlier revisions of this page stated a Graph change-notification mechanism, a 100-column cap and a 5-minute minimum sync frequency; those are not in the official article and were removed.

**Casino use case:** shift schedules, equipment maintenance logs and vendor lists maintained in SharePoint can be joined to slot downtime telemetry. **Federal use case:** project milestones and procurement status lists can sit beside budget actuals in Power BI.

---

## 🔗 Related Documents

- [Direct Lake](direct-lake.md) — Power BI reads mirrored Delta tables directly
- [Copy Job CDC](copy-job-cdc.md) — Alternative low-code ingestion with CDC
- [OneLake Iceberg Interoperability](onelake-iceberg-interop.md) — Cross-platform access to mirrored data
- [OneLake Security](onelake-security.md) — Workspace Identity and managed VNet for mirroring
- [Fabric SQL Database](fabric-sql-database.md) — OLTP database with built-in OneLake replication
- [Data Sharing & Federation](../best-practices/data-sharing-federation.md) — Shortcuts and federation over mirrored data
- [Network Security](../best-practices/network-security.md) — Private endpoints and gateway configuration
- [Incremental Refresh & CDC](../best-practices/incremental-refresh-cdc.md) — Delta MERGE patterns used by mirroring
- [Real-Time Intelligence](real-time-intelligence.md) — Streaming complement to mirroring
- [Architecture](../architecture.md) — System architecture overview

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Data Engineering, Database Administration, Security, Compliance
> - **Classification**: Internal
> - **Next Review**: 2026-07-13
