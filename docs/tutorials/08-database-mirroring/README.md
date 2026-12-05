# 🔄 Tutorial 08: Database Mirroring

> **Last Updated**: 2026-04-15 | **Version**: 2.0
> **Status**: ✅ Final | **Maintainer**: Documentation Team

> **🏠 [Home](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/README.md)** > **📖 [Tutorials](../index.md)** > **🔄 Database Mirroring**

---

<div align="center" markdown>

![Difficulty](https://img.shields.io/badge/⭐_Difficulty-Advanced-red?style=for-the-badge)
![Duration](https://img.shields.io/badge/⏱️_Duration-90--120_mins-blue?style=for-the-badge)
![Prerequisites](https://img.shields.io/badge/📋_Prerequisites-Tutorial_00-orange?style=for-the-badge)

</div>

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## 🔄 Tutorial 08: Database Mirroring - Real-Time Replication

| | |
|---|---|
| **Difficulty** | ⭐⭐⭐ Advanced |
| **Time** | ⏱️ 60-75 minutes |
| **Focus** | Data Integration |

---

### 📊 Progress Tracker

```
┌────────┬────────┬────────┬────────┬────────┬────────┬────────┬────────┬────────┬────────┐
│   00   │   01   │   02   │   03   │   04   │   05   │   06   │   07   │   08   │   09   │
│ SETUP  │ BRONZE │ SILVER │  GOLD  │  RT    │  PBI   │ PIPES  │  GOV   │ MIRROR │  AI/ML │
├────────┼────────┼────────┼────────┼────────┼────────┼────────┼────────┼────────┼────────┤
│   ✅   │   ✅   │   ✅   │   ✅   │   ✅   │   ✅   │   ✅   │   ✅   │  🔵   │   ⬚   │
└────────┴────────┴────────┴────────┴────────┴────────┴────────┴────────┴────────┴────────┘
                                                                           ▲
                                                                      YOU ARE HERE
```

| Navigation | |
|---|---|
| ⬅️ **Previous** | [07-Governance & Purview](../07-governance-purview/README.md) |
| ➡️ **Next** | [09-Advanced AI/ML](../09-advanced-ai-ml/README.md) |

---

## 📖 Overview

This tutorial covers implementing **Database Mirroring** to replicate data from external sources into Microsoft Fabric. You will set up near real-time replication from operational databases directly into OneLake, enabling unified analytics across your entire data estate.

Database Mirroring is a game-changer for casino operations, allowing you to bring in data from slot management systems, player tracking databases, and compliance systems without writing complex ETL code.

---

## 🎯 Learning Objectives

By the end of this tutorial, you will be able to:

- [ ] Understand Database Mirroring concepts and architecture
- [ ] Configure Azure SQL Database/SQL Server mirroring
- [ ] Set up Snowflake mirroring
- [ ] Configure Azure Cosmos DB mirroring
- [ ] Monitor replication status and latency
- [ ] Query mirrored data with Spark and SQL
- [ ] Troubleshoot common mirroring issues

---

## 🔄 Database Mirroring Overview

Database Mirroring provides **near real-time replication** of data into Fabric OneLake. The change-capture mechanism depends on the source: SQL Server 2016 to 2022 uses SQL Server Change Data Capture (CDC), while other sources (for example Azure SQL Database, Cosmos DB and Snowflake) use their own mechanisms and **must not** have CDC enabled by hand. See the source table below.

!!! info "Capability refresh note (2026-12-04)"
    This tutorial was reconciled with the dated capability audit. Corrections applied below: Azure SQL Database mirroring does not use CDC (a database with CDC enabled cannot be mirrored), the table limit is 1,000 tables for the SQL sources, Snowflake mirroring is a polling replicator with reseeds, and Cosmos DB mirroring needs continuous backup. All statements are from Microsoft Learn (links in the final section) and are **not executed in Fabric**; confirm each in your own tenant. For the full, per-source capability walkthroughs see [Capability refresh 02: mirroring database sources](../capability-refresh/data-movement/02-mirroring-database-sources/README.md) and [03: mirroring catalogs and open mirroring](../capability-refresh/data-movement/03-mirroring-catalog-and-open/README.md), and the [Mirroring feature page](../../features/mirroring.md).

![Fabric Database Mirroring Architecture](https://learn.microsoft.com/en-us/fabric/database/mirrored-database/media/overview/mirroring-flow.png)

*Source: [What is Mirroring in Microsoft Fabric?](https://learn.microsoft.com/en-us/fabric/database/mirrored-database/overview)*

```mermaid
flowchart LR
    subgraph Sources["Source Databases"]
        SQL[(SQL Server)]
        ASQL[(Azure SQL DB)]
        SF[(Snowflake)]
        CDB[(Cosmos DB)]
    end

    subgraph CDC["Mirroring replicator (source-specific change capture)"]
        CDC1[Replicator]
    end

    subgraph Fabric["Microsoft Fabric"]
        OL[(OneLake)]
        DT[(Delta Tables)]
        LH[Lakehouse]
    end

    SQL --> CDC1
    ASQL --> CDC1
    SF --> CDC1
    CDB --> CDC1

    CDC1 --> OL
    OL --> DT
    DT --> LH
```

### 🌟 Key Benefits

| Benefit | Description |
|---------|-------------|
| **Near Real-Time** | Data available within minutes of source changes |
| **No ETL Code** | Automatic replication without custom development |
| **Schema Sync** | Automatic schema synchronization and evolution |
| **Delta Format** | Data stored in optimized Delta Lake format |
| **Query Flexibility** | Access via Spark, T-SQL, or Power BI |

### 🎰 Supported Data Sources

| Source | Version / Requirement | Change-capture method (per Learn) | Status |
|--------|---------------------|------------|--------|
| **SQL Server 2016-2022** | Windows Standard/Enterprise/Developer; Linux 2017 CU18+, 2019, 2022 | SQL Server CDC (sysadmin needed to set it up) | GA |
| **SQL Server 2025** | On-premises only, needs Azure Arc; not Azure VM or Linux; CDC must not be enabled on the source database | Fabric mirroring change feed | GA |
| **Azure SQL Database** | Writable primary database; not mirrorable with CDC, Azure Synapse Link for SQL or an existing mirror in another workspace | Not CDC (the cited articles do not name the mechanism) | GA |
| **Azure Cosmos DB** | API for NoSQL only; 7-day or 30-day continuous backup required; not in sovereign clouds | Managed by the mirroring replicator (continuous backup prerequisite) | GA |
| **Snowflake** | Managed and Iceberg tables, plus views and materialized views (12-hourly sync) | Polling replicator with exponential back-off when idle; DDL changes, stop/start and long capacity pauses trigger a full-table **reseed** | GA |

Both SQL sources are limited to **1,000 mirrored tables** (with *Mirror all data*, the first 1,000 alphabetically by schema then table). Snowflake is documented with the same 1,000-table limit. Other mirroring sources exist (for example BigQuery, Oracle, PostgreSQL, SQL Managed Instance, SAP Datasphere, open mirroring); Azure Database for MySQL and Dremio are labelled preview on the Learn overview, and SharePoint List is labelled **preview on the Learn overview** while the Item 2 tracker records it GA (release notes list it as generally available): treat that as an **unresolved documentation conflict** and verify before use. Snowflake security-role mirroring is public preview; Snowflake views and materialized views mirroring (extended capabilities) is GA.

---

## 📋 Prerequisites

Before starting this tutorial, ensure you have:

- [ ] Completed [Tutorial 00: Environment Setup](../00-environment-setup/README.md)
- [ ] Completed [Tutorial 01-03: Medallion Architecture](../01-bronze-layer/README.md)
- [ ] Fabric workspace with sufficient capacity (F64+ recommended)
- [ ] Source database with appropriate permissions
- [ ] Network connectivity between Fabric and source databases

> 💡 **Tip:** For testing, you can use Azure SQL Database with sample data. No on-premises infrastructure is required for this tutorial.

---

## 🛠️ Step 1: SQL Server / Azure SQL Database Mirroring

### Requirements

- SQL Server 2016-2022 (CDC-based) or Azure SQL Database
- **SQL Server only:** CDC (Change Data Capture) enabled on the source. **Azure SQL Database:** do **not** enable CDC; a database with CDC enabled cannot be mirrored
- Network access from Fabric to the source database (a data gateway when the source is not publicly reachable)
- Permission `ALTER ANY EXTERNAL MIRROR` for the connecting principal (included in `CONTROL` and `db_owner`), plus `SELECT`
- **SQL Server 2016-2022 CDC setup:** membership in the `sysadmin` server role, and `db_owner` on the database, is required to enable and maintain CDC; once CDC exists, mirroring only needs `CONNECT`/`SELECT`
- For SQL Server, the database must be the **primary** database of an availability group if one is used

### 1.1 Enable CDC on Source Database (SQL Server 2016-2022 only)

> ⚠️ **Warning:** Skip steps 1.1 and 1.2 for Azure SQL Database: it cannot be mirrored while CDC is enabled. Enabling CDC on SQL Server needs `sysadmin` (Microsoft's tutorial adds the mirroring login to `sysadmin` temporarily) and can add transaction-log and performance overhead. Test in non-production environments first. Long-running transactions hold log truncation until mirroring catches up, so monitor the source log.

Connect to your source SQL Server database and enable CDC:

```sql
-- Enable CDC at the database level
EXEC sys.sp_cdc_enable_db;
GO

-- Verify CDC is enabled
SELECT name, is_cdc_enabled
FROM sys.databases
WHERE name = DB_NAME();
GO
```

### 1.2 Enable CDC on Tables (SQL Server 2016-2022 only)

Enable CDC on each table you want to mirror:

```sql
-- Enable CDC on slot_transactions table
EXEC sys.sp_cdc_enable_table
    @source_schema = N'gaming',
    @source_name = N'slot_transactions',
    @role_name = NULL,
    @supports_net_changes = 1;
GO

-- Enable CDC on player_sessions table
EXEC sys.sp_cdc_enable_table
    @source_schema = N'gaming',
    @source_name = N'player_sessions',
    @role_name = NULL,
    @supports_net_changes = 1;
GO

-- Enable CDC on cage_operations table
EXEC sys.sp_cdc_enable_table
    @source_schema = N'gaming',
    @source_name = N'cage_operations',
    @role_name = NULL,
    @supports_net_changes = 1;
GO

-- Verify CDC is enabled on tables
SELECT t.name AS table_name, ct.capture_instance
FROM sys.tables t
JOIN cdc.change_tables ct ON t.object_id = ct.source_object_id;
GO
```

> 💡 **Tip:** The `@supports_net_changes` parameter enables net change queries, which return only the final state of changed rows rather than all intermediate changes.

### 1.3 Create Mirrored Database in Fabric

1. Open your workspace `casino-fabric-poc`
2. Click **+ New** > **Mirrored database**
3. Select **Azure SQL Database** or **SQL Server**

![Database Mirroring Architecture](https://learn.microsoft.com/en-us/fabric/database/mirrored-database/media/azure-sql-database/fabric-mirroring-sql-database.svg)

*Database mirroring architecture showing Azure SQL Database connected to Fabric OneLake. Source: [Mirror Azure SQL Database](https://learn.microsoft.com/en-us/fabric/database/mirrored-database/azure-sql-database)*

### 1.4 Configure Connection

| Setting | Azure SQL Database | SQL Server (On-Premises) |
|---------|-------------------|-------------------------|
| **Server** | `your-server.database.windows.net` | `your-server.domain.com` |
| **Database** | `CasinoOperational` | `CasinoOperational` |
| **Authentication** | Microsoft Entra ID or SQL Auth | SQL Auth |
| **Gateway** | Not required when publicly reachable; otherwise a VNet or on-premises data gateway | On-premises or VNet data gateway when the instance is not publicly reachable |

1. Enter connection details
2. Click **Test connection** to verify connectivity
3. Select tables to mirror:
   - `gaming.slot_transactions`
   - `gaming.player_sessions`
   - `gaming.cage_operations`
4. Click **Mirror database**

> ⚠️ **Warning:** When SQL Server is not publicly accessible, set up an on-premises data gateway or a virtual network data gateway whose network can reach the SQL Server instance (see [Tutorial 23](../23-shir-data-gateways/README.md)). Mirroring across Microsoft Entra tenants is not supported for Azure SQL Database.

### 1.5 Monitor Initial Sync

1. Open the mirrored database in your workspace
2. View **Replication status** tab
3. Monitor:
   - **Initial snapshot progress** (percentage complete)
   - **Rows synchronized** (per table)
   - **Estimated completion time**

---

## 🛠️ Step 2: Snowflake Mirroring

### Requirements

- Snowflake account
- A Snowflake user with `CREATE STREAM`, `SELECT` on tables, and `SHOW`/`DESCRIBE` tables privileges (the permission list in the Learn Snowflake article); `ACCOUNTADMIN` is not documented as required
- Network connectivity to Snowflake
- Authentication: username and password, Microsoft Entra ID SSO, or key pair are supported per Learn; the connection block below uses username/password only as an example

### 2.1 Create Mirrored Database

1. Click **+ New** > **Mirrored database**
2. Select **Snowflake**

### 2.2 Configure Connection

```
Account: your-account.snowflakecomputing.com
Warehouse: COMPUTE_WH
Database: CASINO_DW
Schema: ANALYTICS
Authentication: User/Password, Entra ID SSO or key pair
```

| Setting | Description | Example |
|---------|-------------|---------|
| **Account** | Full Snowflake account URL | `org-account.snowflakecomputing.com` |
| **Warehouse** | Compute warehouse for queries | `COMPUTE_WH` |
| **Database** | Source database name | `CASINO_DW` |
| **Schema** | Schema containing tables | `ANALYTICS` |
| **Role** | Role with SELECT privileges | `FABRIC_READER` |

### 2.3 Select Tables

Choose tables to mirror from your Snowflake data warehouse:

- `ANALYTICS.DAILY_SLOT_SUMMARY`
- `ANALYTICS.PLAYER_METRICS`
- `ANALYTICS.COMPLIANCE_REPORTS`
- `ANALYTICS.JACKPOT_HISTORY`

### 2.4 Start Mirroring

1. Review configuration summary
2. Click **Start mirroring**
3. Monitor initial sync progress

> 💡 **Tip:** Per Microsoft Learn, the Snowflake replicator **polls** for changes (backing off for up to an hour when a table is idle), and a **reseed** (full reload of a table) is triggered by DDL changes, by stopping and restarting mirroring, and by an extended capacity pause. Reseeds can cost significant Snowflake compute, so schedule schema changes (for example `dbt run`) outside mirroring windows. Learn's permission list still names `CREATE STREAM`; this tutorial does not claim how Snowflake objects are used internally, so verify current behavior in Snowflake's official documentation. Views and materialized views sync every 12 hours; external, transient, temporary and dynamic tables are not supported. Snowflake CDC through a **Copy job** is a separate feature (GA per the release notes, though the title of [Tutorial 24](../24-snowflake-to-fabric/README.md) may still show Preview).

---

## 🛠️ Step 3: Azure Cosmos DB Mirroring

### Requirements

- Azure Cosmos DB account for NoSQL (the only API supported; not available in Azure Government or Azure China)
- **7-day or 30-day continuous backup** enabled on the account (a documented prerequisite; 7-day is free of charge and recommended when enabling it only for mirroring)
- Network connectivity from Fabric
- Workspace admin or member role to enable mirroring

### 3.1 Create Mirrored Database

1. Click **+ New** > **Mirrored database**
2. Select **Azure Cosmos DB**

### 3.2 Configure Connection

```
Account: your-cosmos-account.documents.azure.com
Database: casino-realtime
Containers:
  - player-activity
  - security-events
  - jackpot-alerts
```

### 3.3 Cosmos DB Considerations

> ⚠️ **Important:** Cosmos DB mirroring has specific data transformation behaviors (from the Learn limitations article):

| Source Structure | Destination Behavior |
|-----------------|---------------------|
| **Nested JSON objects** | Represented as **JSON strings** in the SQL tables; expand selectively with `OPENJSON`, `CROSS APPLY`/`OUTER APPLY` (or `ToJson` in Power Query) |
| **Property type changes across items** | Upcast where possible; data that does not fit becomes a null type (for example an array changed to a string) |
| **New / missing properties** | New properties add columns automatically; missing properties are null |

Expansion of arrays into separate rows is **not documented** in the Learn articles above, so do not assume it. Verify how arrays land in your own mirrored tables.

Illustrative (not documented output) transformation, showing nested objects as JSON strings:

```json
// Source document in Cosmos DB
{
  "id": "evt-001",
  "player": {
    "id": "P123",
    "name": "John Doe"
  },
  "events": ["login", "play", "win"]
}

// Mirrored table structure (nested object kept as a JSON string; verify array handling in your tenant)
| id      | player                                  | events                      |
|---------|-----------------------------------------|-----------------------------|
| evt-001 | {"id":"P123","name":"John Doe"}         | (verify array representation) |
```

---

## 🛠️ Step 4: Query Mirrored Data

### 4.1 Data Location in Lakehouse

Mirrored data automatically appears in a designated Lakehouse:

```
lh_mirrored/
├── Tables/
│   ├── slot_transactions/
│   ├── player_sessions/
│   ├── cage_operations/
│   └── _metadata/
└── Files/
    └── _delta_log/
```

### 4.2 Query with PySpark

```python
# Read mirrored slot transactions
df_slots = spark.table("lh_mirrored.slot_transactions")

# Show recent transactions
from pyspark.sql.functions import col, desc

df_slots.filter(col("transaction_time") > "2024-01-01") \
    .orderBy(desc("transaction_time")) \
    .show(10)

# Calculate daily statistics
df_slots.groupBy("machine_id", "transaction_date") \
    .agg(
        count("*").alias("spin_count"),
        sum("amount").alias("total_coin_in"),
        avg("amount").alias("avg_bet")
    ) \
    .orderBy(desc("transaction_date")) \
    .show()
```

### 4.3 Query with T-SQL

Access mirrored data through the SQL Analytics Endpoint:

```sql
-- Recent transaction summary
SELECT
    CAST(transaction_timestamp AS DATE) AS transaction_date,
    COUNT(*) AS transaction_count,
    SUM(amount) AS total_amount,
    AVG(amount) AS avg_amount
FROM lh_mirrored.slot_transactions
WHERE transaction_timestamp >= DATEADD(day, -7, GETDATE())
GROUP BY CAST(transaction_timestamp AS DATE)
ORDER BY transaction_date DESC;

-- Player session analysis
SELECT
    player_id,
    COUNT(DISTINCT session_id) AS session_count,
    SUM(DATEDIFF(minute, session_start, session_end)) AS total_minutes,
    AVG(DATEDIFF(minute, session_start, session_end)) AS avg_session_length
FROM lh_mirrored.player_sessions
WHERE session_start >= DATEADD(day, -30, GETDATE())
GROUP BY player_id
ORDER BY total_minutes DESC;
```

### 4.4 Join Mirrored Data with Gold Layer

```python
# Join mirrored operational data with Gold analytics
df_mirrored = spark.table("lh_mirrored.player_sessions")
df_gold = spark.table("lh_gold.gold_player_360")

# Enrich real-time sessions with player analytics
df_enriched = df_mirrored.join(
    df_gold,
    df_mirrored.player_id == df_gold.player_id,
    "left"
).select(
    df_mirrored["*"],
    df_gold.loyalty_tier,
    df_gold.player_value_score,
    df_gold.lifetime_value,
    df_gold.churn_risk_score
)

# Identify high-value players currently on floor
df_enriched.filter(
    (col("session_end").isNull()) &  # Active session
    (col("loyalty_tier").isin("Platinum", "Diamond"))
).show()
```

---

## 🛠️ Step 5: Monitor and Manage Replication

### 5.1 Replication Dashboard

1. Open your mirrored database
2. Navigate to **Monitor** tab
3. Review key metrics

### 5.2 Key Metrics

| Metric | Description | Target | Alert Threshold |
|--------|-------------|--------|-----------------|
| **Replication Lag** | Time behind source | < 5 minutes | > 15 minutes |
| **Throughput** | Rows synchronized/second | Varies | Sudden drop |
| **Error Rate** | Failed operations | 0% | > 1% |
| **Storage Used** | OneLake storage size | Monitor growth | 80% capacity |
| **CDC Capture Jobs** | Active capture processes (SQL Server 2016-2022 sources only) | All running | Any stopped |

### 5.3 Handle Replication Issues

#### Lag Increasing

```mermaid
flowchart TD
    A[Lag Increasing] --> B{Check Source}
    B -->|High Load| C[Optimize source queries]
    B -->|Normal| D{Check Network}
    D -->|Latency| E[Review gateway config]
    D -->|OK| F{Check Fabric}
    F -->|Capacity| G[Scale up capacity]
    F -->|OK| H[Contact support]
```

**Troubleshooting steps:**

1. **Check source database load** - High OLTP activity can delay change processing (CDC processing on SQL Server 2016-2022)
2. **Verify network connectivity** - Test latency between source and Fabric
3. **Review table sizes** - Large tables may need partitioning
4. **Check Fabric capacity** - Ensure sufficient CUs available

#### Schema Changes Detected

When source schema changes:

| Change Type | Mirroring Behavior |
|-------------|-------------------|
| **New column** | Automatically added |
| **Column removed** | Marked as nullable |
| **Data type change** | May require restart |
| **Table renamed** | Requires reconfiguration |

```sql
-- Check for schema drift in source
SELECT
    c.name AS column_name,
    t.name AS data_type,
    c.is_nullable
FROM sys.columns c
JOIN sys.types t ON c.system_type_id = t.system_type_id
WHERE c.object_id = OBJECT_ID('gaming.slot_transactions')
ORDER BY c.column_id;
```

---

## 🛠️ Step 6: Integration Patterns

### 6.1 Hybrid Architecture

```mermaid
flowchart TB
    subgraph Operational["Operational Sources"]
        SQL[(SQL Server<br/>OLTP)]
        SF[(Snowflake<br/>Data Warehouse)]
        CDB[(Cosmos DB<br/>NoSQL)]
    end

    subgraph Fabric["Microsoft Fabric"]
        subgraph Mirror["Mirrored Layer"]
            LHM[lh_mirrored]
        end

        subgraph Medallion["Medallion Architecture"]
            LHB[lh_bronze]
            LHS[lh_silver]
            LHG[lh_gold]
        end

        subgraph Presentation["Presentation"]
            SM[Semantic Model]
            PBI[Power BI]
        end
    end

    SQL -->|Mirroring| LHM
    SF -->|Mirroring| LHM
    CDB -->|Mirroring| LHM

    LHM --> LHS
    LHB --> LHS
    LHS --> LHG
    LHG --> SM
    SM --> PBI
```

### 6.2 Casino Use Cases

| Use Case | Source | Mirroring Value |
|----------|--------|-----------------|
| **Real-time player tracking** | Cosmos DB | Sub-minute latency for floor operations |
| **Operational reporting** | SQL Server | Live slot performance data |
| **Historical analytics** | Snowflake | Consolidate enterprise data in Fabric |
| **Compliance monitoring** | SQL Server | Near real-time transaction auditing |
| **Marketing automation** | SQL Server | Live player eligibility for promotions |

---

## ✅ Validation Checklist

Before moving to the next tutorial, verify:

- [ ] **CDC Enabled** - Source database CDC enabled and verified
- [ ] **Mirrored Database Created** - Database exists in Fabric workspace
- [ ] **Initial Sync Complete** - 100% of data synchronized successfully
- [ ] **Replication Active** - Ongoing sync with lag < 5 minutes
- [ ] **Data Queryable via Spark** - Can read tables in PySpark notebooks
- [ ] **SQL Endpoint Working** - Can query via SQL Analytics Endpoint

<details>
<summary>🔍 Verification Commands</summary>

### Verify CDC Enabled on Source

```sql
-- Check CDC is enabled at database level
SELECT name, is_cdc_enabled
FROM sys.databases
WHERE name = DB_NAME();
-- Expected: is_cdc_enabled = 1

-- Verify CDC enabled on tables
SELECT
    t.name AS table_name,
    ct.capture_instance,
    ct.start_lsn
FROM sys.tables t
JOIN cdc.change_tables ct ON t.object_id = ct.source_object_id
ORDER BY t.name;
-- Expected: List of mirrored tables with capture instances
```

### Verify Mirrored Database Created

```python
# List all mirrored databases in workspace
# In Fabric UI: Navigate to workspace > Filter by "Mirrored database"
# Expected: Your mirrored database appears in the list
```

### Check Initial Sync Status

```python
# In Fabric portal:
# 1. Open mirrored database
# 2. Go to "Monitor" tab
# 3. Check "Initial sync status"
# Expected: All tables show 100% complete

# Or via notebook:
tables = ["slot_transactions", "player_sessions", "cage_operations"]
for table in tables:
    try:
        count = spark.table(f"lh_mirrored.{table}").count()
        print(f"✅ {table}: {count:,} rows")
    except Exception as e:
        print(f"❌ {table}: {e}")
```

### Verify Replication Lag

```python
# Check replication lag in Fabric portal
# Monitor tab > Replication lag metric
# Expected: < 5 minutes for all tables

# Compare timestamps
from pyspark.sql.functions import max as spark_max

df_mirrored = spark.table("lh_mirrored.slot_transactions")
latest_timestamp = df_mirrored.select(spark_max("transaction_timestamp")).collect()[0][0]
print(f"Latest mirrored transaction: {latest_timestamp}")
# Compare to current time - should be within 5 minutes
```

### Query Mirrored Data with Spark

```python
# Read mirrored table
df = spark.table("lh_mirrored.slot_transactions")

# Verify data
print(f"Row count: {df.count():,}")
print(f"Columns: {len(df.columns)}")

# Show sample
df.show(5)
# Expected: Data displays successfully
```

### Query via SQL Analytics Endpoint

```sql
-- Open SQL Analytics Endpoint in Fabric
-- Run test query
SELECT TOP 10
    transaction_id,
    machine_id,
    amount,
    transaction_timestamp
FROM lh_mirrored.slot_transactions
ORDER BY transaction_timestamp DESC;
-- Expected: Query returns recent transactions
```

### Test Join with Gold Layer

```python
# Join mirrored data with Gold analytics
df_mirrored = spark.table("lh_mirrored.player_sessions")
df_gold = spark.table("lh_gold.gold_player_360")

df_joined = df_mirrored.join(
    df_gold,
    df_mirrored.player_id == df_gold.player_id,
    "inner"
).select(
    df_mirrored.session_id,
    df_mirrored.player_id,
    df_gold.loyalty_tier,
    df_gold.lifetime_value
)

print(f"Joined records: {df_joined.count():,}")
df_joined.show(5)
# Expected: Successfully joined records display
```

</details>

---

## 🔧 Troubleshooting

### Initial Sync Fails

| Symptom | Possible Cause | Resolution |
|---------|----------------|------------|
| Connection timeout | Firewall blocking | Configure firewall rules |
| Authentication failed | Wrong credentials | Verify username/password |
| Table not found | Wrong schema | Check schema.table naming |
| Unsupported type | Data type incompatibility | Review supported types |

### Replication Stops

1. **Check source database status**
   ```sql
   -- SQL Server 2016-2022 only: verify CDC jobs are running
   EXEC sys.sp_cdc_help_jobs;
   ```

2. **Review error logs in Fabric**
   - Navigate to mirrored database > Monitor > Errors

3. **Verify CDC is still enabled** (SQL Server 2016-2022 only; on Azure SQL Database CDC must stay disabled)
   ```sql
   SELECT is_cdc_enabled FROM sys.databases WHERE name = DB_NAME();
   ```

4. **Restart mirroring if needed**
   - Stop and restart from Fabric portal

### Data Inconsistency

```sql
-- Compare row counts
-- Source
SELECT COUNT(*) FROM gaming.slot_transactions;

-- Destination (Fabric SQL endpoint)
SELECT COUNT(*) FROM lh_mirrored.slot_transactions;
```

> 💡 **Tip:** Small differences are normal due to replication lag. Significant differences may indicate CDC capture issues.

---

## 📚 Best Practices

1. **Start Small** - Mirror critical tables first, expand gradually
2. **Monitor Lag** - Set up alerts for replication latency > 15 minutes
3. **Plan for Growth** - Consider storage costs and capacity needs
4. **Test Failover** - Document and practice restart procedures
5. **Document Dependencies** - Track downstream reports and notebooks
6. **Version Control** - Keep CDC enable scripts in source control
7. **Staging Environment** - Test schema changes in non-production first

---

## 🎉 Summary

Congratulations! You have successfully completed Tutorial 08. You have learned to:

- ✅ Configure Database Mirroring for SQL Server/Azure SQL
- ✅ Set up Snowflake and Cosmos DB replication
- ✅ Query mirrored data with Spark and SQL
- ✅ Join mirrored data with existing Gold layer analytics
- ✅ Monitor and troubleshoot replication health
- ✅ Understand hybrid architecture patterns

---

## ➡️ Next Steps

Continue to **[Tutorial 09: Advanced AI/ML](../09-advanced-ai-ml/README.md)** to build predictive models for player churn and fraud detection using Fabric Data Science.

---

## 📚 Additional Resources

- [Mirroring overview](https://learn.microsoft.com/fabric/mirroring/overview)
- [Azure SQL Database Mirroring](https://learn.microsoft.com/fabric/mirroring/azure-sql-database) and [limitations](https://learn.microsoft.com/fabric/mirroring/azure-sql-database-limitations)
- [SQL Server Mirroring](https://learn.microsoft.com/fabric/mirroring/sql-server) and [limitations](https://learn.microsoft.com/fabric/mirroring/sql-server-limitations)
- [Snowflake Mirroring](https://learn.microsoft.com/fabric/mirroring/snowflake) and [limitations](https://learn.microsoft.com/fabric/mirroring/snowflake-limitations)
- [Cosmos DB Mirroring](https://learn.microsoft.com/fabric/mirroring/azure-cosmos-db) and [limitations](https://learn.microsoft.com/fabric/mirroring/azure-cosmos-db-limitations)
- [Mirroring feature page](../../features/mirroring.md) and [capability refresh walkthroughs](../capability-refresh/data-movement/index.md)

---

## 🧭 Navigation

| ⬅️ Previous | ⬆️ Up | ➡️ Next |
|------------|------|--------|
| [07-Governance & Purview](../07-governance-purview/README.md) | [Tutorials Index](../index.md) | [09-Advanced AI/ML](../09-advanced-ai-ml/README.md) |

---

> 💬 **Questions or issues?** Open an issue in the [GitHub repository](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/issues).

---

[⬆️ Back to Top](#tutorial-08-database-mirroring) | [📚 Tutorials](../index.md) | [🏠 Home](../../index.md)
