# 🪞 Data movement 02: Mirroring: database sources, extended capabilities and change feed

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Data movement](../index.md) | **Rows covered:** 18 (3 public preview) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

A payments risk team wants near-real-time transaction data in OneLake for fraud analytics without writing ETL. The synthetic source is a `transactions` table (300 rows) with an ordered stream of 20 inserts, 25 updates and 8 deletes and a mid-stream schema change that adds `merchant_category`. The same scenario is repeated for each supported source; the per-source sections below list what must be true of that source before mirroring will work, then what to observe.

Related use case: [Financial Fraud Detection](../../../../use-cases/financial-fraud-detection.md). Related feature pages: [Mirroring feature page](../../../../features/mirroring.md); [Mirrored catalogs and extended capabilities](../../../../features/mirrored-catalogs-and-extended-capabilities.md); [Fabric SQL database](../../../../features/fabric-sql-database.md); [Tutorial 08: Database Mirroring](../../../08-database-mirroring/README.md).

## 📋 Capabilities covered

| Row id | Capability | Availability (2026-12-04) | Official source |
|---|---|---|---|
| `dm-mirror-azure-sql-db` | Mirroring: Azure SQL Database | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/azure-sql-database) |
| `dm-mirror-azure-sql-mi` | Mirroring: Azure SQL Managed Instance | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/azure-sql-managed-instance-limitations) |
| `dm-mirror-sql-server-2016-2022` | Mirroring: SQL Server 2016-2022 (CDC-based) | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/sql-server) |
| `dm-mirror-sql-server-2025` | Mirroring: SQL Server 2025 (change feed, Azure Arc) | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/sql-server) |
| `dm-mirror-cosmos-db` | Mirroring: Azure Cosmos DB (NoSQL API) | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/azure-cosmos-db) |
| `dm-mirror-snowflake` | Mirroring: Snowflake (database mirroring) | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/snowflake) |
| `dm-mirror-postgresql` | Mirroring: Azure Database for PostgreSQL | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/azure-database-postgresql) |
| `dm-mirror-mysql` | Mirroring: Azure Database for MySQL | Public preview | [Learn](https://learn.microsoft.com/fabric/mirroring/azure-database-mysql) |
| `dm-mirror-oracle` | Mirroring: Oracle | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/oracle) |
| `dm-mirror-sap-datasphere` | Mirroring: SAP via SAP Datasphere | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/sap) |
| `dm-mirror-bigquery` | Mirroring: Google BigQuery | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/google-bigquery) |
| `dm-mirror-sharepoint-list` | Mirroring: SharePoint List | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/sharepoint-list) |
| `dm-mirror-fabric-sql-database` | Mirroring: SQL database in Fabric (automatic) | GA | [Learn](https://learn.microsoft.com/fabric/database/sql/mirroring-overview) |
| `dm-mirror-delta-cdf` | Mirroring extended capabilities: Delta change data feed | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/extended-capabilities) |
| `dm-mirror-views-snowflake` | Mirroring views (Snowflake) | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/extended-capabilities-views) |
| `dm-mirror-snowflake-security-roles` | Snowflake security-role mirroring | Public preview | [Learn](https://learn.microsoft.com/fabric/mirroring/extended-capabilities) |
| `dm-mirror-change-feed-eventstream` | Mirrored database change feed source for Eventstream | Public preview | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-mirrored-database-change-feed) |
| `dm-mirror-snowflake-iceberg-storage-integration` | Snowflake mirroring: Iceberg tables and storage integration | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/snowflake) |

Preview rows must be labelled preview in any result you record. Nothing here is advertised as runnable in your tenant until you have confirmed it there.

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | Fabric capacity F2 or larger (or trial) in a sandbox workspace. Mirroring replication compute is free, but extended capabilities (change data feed, views) are billed; see Cost bounds. |
| Region | Mirroring availability differs by source, cloud and region (for example Cosmos DB mirroring is not available in sovereign clouds). Confirm in the portal; commercial documentation does not establish GCC/FedRAMP availability. |
| License | Fabric capacity license; Free license holders can use the sandbox workspace on that capacity. |
| Tenant settings | Service principals/users can create Fabric items; the mirroring-related tenant switch for your source if shown in the admin portal. This demo changes no tenant setting. |
| Permissions | Workspace Contributor+; source-side permissions per source article (for example database-owner rights, `sysadmin` for SQL Server CDC setup, Snowflake role grants). Mirroring identity (system-assigned managed identity) needs Read and Write on the mirrored item for several sources. |
| Source | One throw-away database per source you choose to test. Every source row below is independent; run only the sources you can legitimately provision. |
| Local tools | Python 3.11.5+, repository dependencies. No new packages. |

Environment variables checked by `preflight.py` (names only, never values): `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_CAPACITY_ID`, `FABRIC_POC_HASH_SALT`, `FABRIC_SOURCE_CONNECTION_ID`. Ids must be GUIDs; `FABRIC_POC_HASH_SALT` is any non-secret demo value.

## 🧭 How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Deterministic synthetic inputs and Python assertions. Proves expected-result invariants only.
2. **Part B (Fabric portal, manual).** One section per matrix row with steps and expected observations. Not executed.
3. **Part C (cloud smoke test, approved scope only).** Dry-run by default; never run without written approval.

---

## 💻 Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    Everything in Part A models what the portal run *should* produce. A pass here is not evidence that Fabric behaves this way.

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/data-movement-02`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in [`sample_inputs/README.md`](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/local_validation.py --inputs <out-dir>
```

Expected: every row id prints `PASS` (or `PORTAL` for portal-only rows), the last line reports all assertions passed, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<workspace-name>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing.

### P-01. Azure SQL Database (`dm-mirror-azure-sql-db`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/azure-sql-database)). **Execution:** not executed in Fabric.

**Documented restrictions:** Single-workspace mirror; CT-based; table limits per source article

**Steps:**

1. Enable the logical server's system-assigned managed identity and grant it access as the Azure SQL tutorial describes.
2. In the sandbox workspace choose **New item > Mirrored <source>** (the item name varies by source), create or select the connection to `<source-connection>`, leave **Mirror all data** on, and select **Mirror database**.
3. Wait 2 to 5 minutes, open **Monitor replication**, and wait for status **Running** and a **Last refresh** date on every table.
4. Apply the change batch from `sample_inputs/README.md` to the source (inserts, updates, deletes, then the added column) and watch the replication monitor.

**Expected observations:** Mirrored tables reach 'Running'. After the change batch the SQL analytics endpoint shows the source's row count (300 snapshot rows + 20 inserts - 8 deletes = 312), updated values, and the new `merchant_category` column on rows written after the schema change. Record replication lag from the monitor; the local simulation checks only the lag-computation logic, not a service level. Single-workspace mirror; change tracking based.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-azure-sql-db`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. Azure SQL Managed Instance (`dm-mirror-azure-sql-mi`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/azure-sql-managed-instance-limitations)). **Execution:** not executed in Fabric.

**Documented restrictions:** Update policy must be Always up to date or SQL Server 2025; no geo-DR; 1000 tables; no CDC/replication on source

**Steps:**

1. Confirm the instance update policy is **Always up to date** or **SQL Server 2025**, geo-DR is off, the instance has no CDC/replication on the source, and fewer than 1,000 tables.
2. In the sandbox workspace choose **New item > Mirrored <source>** (the item name varies by source), create or select the connection to `<source-connection>`, leave **Mirror all data** on, and select **Mirror database**.
3. Wait 2 to 5 minutes, open **Monitor replication**, and wait for status **Running** and a **Last refresh** date on every table.
4. Apply the change batch from `sample_inputs/README.md` to the source (inserts, updates, deletes, then the added column) and watch the replication monitor.

**Expected observations:** Mirrored tables reach 'Running'. After the change batch the SQL analytics endpoint shows the source's row count (300 snapshot rows + 20 inserts - 8 deletes = 312), updated values, and the new `merchant_category` column on rows written after the schema change. Record replication lag from the monitor; the local simulation checks only the lag-computation logic, not a service level.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-azure-sql-mi`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. SQL Server 2016-2022 (`dm-mirror-sql-server-2016-2022`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/sql-server)). **Execution:** not executed in Fabric.

**Documented restrictions:** CDC required; sysadmin for CDC setup; primary DB of AG; OPDG/VNet gateway; tables need PK; 1000 tables

**Steps:**

1. Enable CDC (needs sysadmin), mirror the primary database of the availability group, give every table a primary key, and install an on-premises data gateway or VNet gateway.
2. In the sandbox workspace choose **New item > Mirrored <source>** (the item name varies by source), create or select the connection to `<source-connection>`, leave **Mirror all data** on, and select **Mirror database**.
3. Wait 2 to 5 minutes, open **Monitor replication**, and wait for status **Running** and a **Last refresh** date on every table.
4. Apply the change batch from `sample_inputs/README.md` to the source (inserts, updates, deletes, then the added column) and watch the replication monitor.

**Expected observations:** Mirrored tables reach 'Running'. After the change batch the SQL analytics endpoint shows the source's row count (300 snapshot rows + 20 inserts - 8 deletes = 312), updated values, and the new `merchant_category` column on rows written after the schema change. Record replication lag from the monitor; the local simulation checks only the lag-computation logic, not a service level.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-sql-server-2016-2022`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-04. SQL Server 2025 (`dm-mirror-sql-server-2025`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/sql-server)). **Execution:** not executed in Fabric.

**Documented restrictions:** Needs Azure Arc + SQL extension; on-premises only (not Azure VM, not Linux); incompatible with CDC/replication on source

**Steps:**

1. Connect the on-premises server to Azure Arc and install the SQL extension; the instance must be on-premises (not an Azure VM, not Linux) and must not use CDC/replication on the source.
2. In the sandbox workspace choose **New item > Mirrored <source>** (the item name varies by source), create or select the connection to `<source-connection>`, leave **Mirror all data** on, and select **Mirror database**.
3. Wait 2 to 5 minutes, open **Monitor replication**, and wait for status **Running** and a **Last refresh** date on every table.
4. Apply the change batch from `sample_inputs/README.md` to the source (inserts, updates, deletes, then the added column) and watch the replication monitor.

**Expected observations:** Mirrored tables reach 'Running'. After the change batch the SQL analytics endpoint shows the source's row count (300 snapshot rows + 20 inserts - 8 deletes = 312), updated values, and the new `merchant_category` column on rows written after the schema change. Record replication lag from the monitor; the local simulation checks only the lag-computation logic, not a service level.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-sql-server-2025`. Portal: tick **P-04** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-05. Azure Cosmos DB (NoSQL API) (`dm-mirror-cosmos-db`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/azure-cosmos-db)). **Execution:** not executed in Fabric.

**Documented restrictions:** NoSQL API only; not in sovereign clouds

**Steps:**

1. Use an account with the NoSQL API in a non-sovereign cloud; load the fixture as JSON documents.
2. In the sandbox workspace choose **New item > Mirrored <source>** (the item name varies by source), create or select the connection to `<source-connection>`, leave **Mirror all data** on, and select **Mirror database**.
3. Wait 2 to 5 minutes, open **Monitor replication**, and wait for status **Running** and a **Last refresh** date on every table.
4. Apply the change batch from `sample_inputs/README.md` to the source (inserts, updates, deletes, then the added column) and watch the replication monitor.

**Expected observations:** Documents appear as rows; nested JSON is flattened into columns in the SQL analytics endpoint (the local check models the flattening only). Other Cosmos APIs and sovereign clouds are not supported.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-cosmos-db`. Portal: tick **P-05** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-06. Snowflake (third-party source) (`dm-mirror-snowflake`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/snowflake)). **Execution:** not executed in Fabric.

**Documented restrictions:** Third-party notice

**Steps:**

1. Prepare the Snowflake account, role and connection per the Snowflake tutorial.
2. In the sandbox workspace choose **New item > Mirrored <source>** (the item name varies by source), create or select the connection to `<source-connection>`, leave **Mirror all data** on, and select **Mirror database**.
3. Wait 2 to 5 minutes, open **Monitor replication**, and wait for status **Running** and a **Last refresh** date on every table.
4. Apply the change batch from `sample_inputs/README.md` to the source (inserts, updates, deletes, then the added column) and watch the replication monitor.
5. Leave the source idle for several minutes and watch the replication cadence.

**Expected observations:** Mirrored tables reach 'Running'. After the change batch the SQL analytics endpoint shows the source's row count (300 snapshot rows + 20 inserts - 8 deletes = 312), updated values, and the new `merchant_category` column on rows written after the schema change. Record replication lag from the monitor; the local simulation checks only the lag-computation logic, not a service level. With no source changes the replicator backs off exponentially up to one hour and resumes when changes appear.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-snowflake`. Portal: tick **P-06** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-07. Azure Database for PostgreSQL (`dm-mirror-postgresql`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/azure-database-postgresql)). **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Prepare the server per the PostgreSQL tutorial (managed identity, replication settings).
2. In the sandbox workspace choose **New item > Mirrored <source>** (the item name varies by source), create or select the connection to `<source-connection>`, leave **Mirror all data** on, and select **Mirror database**.
3. Wait 2 to 5 minutes, open **Monitor replication**, and wait for status **Running** and a **Last refresh** date on every table.
4. Apply the change batch from `sample_inputs/README.md` to the source (inserts, updates, deletes, then the added column) and watch the replication monitor.

**Expected observations:** Mirrored tables reach 'Running'. After the change batch the SQL analytics endpoint shows the source's row count (300 snapshot rows + 20 inserts - 8 deletes = 312), updated values, and the new `merchant_category` column on rows written after the schema change. Record replication lag from the monitor; the local simulation checks only the lag-computation logic, not a service level.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-postgresql`. Portal: tick **P-07** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-08. Azure Database for MySQL (preview) (`dm-mirror-mysql`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/azure-database-mysql)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** Preview banner confirmed ("This feature is in preview"). Publicly accessible or Private Link/private endpoint servers only; VNet-enabled and HA servers not supported; Burstable tier not supported as source

**Steps:**

1. Use a server that is publicly accessible or reachable by Private Link/private endpoint, not VNet-injected, not high-availability, and not on the Burstable tier.
2. In the sandbox workspace choose **New item > Mirrored <source>** (the item name varies by source), create or select the connection to `<source-connection>`, leave **Mirror all data** on, and select **Mirror database**.
3. Wait 2 to 5 minutes, open **Monitor replication**, and wait for status **Running** and a **Last refresh** date on every table.
4. Apply the change batch from `sample_inputs/README.md` to the source (inserts, updates, deletes, then the added column) and watch the replication monitor.

**Expected observations:** Mirrored tables reach 'Running'. After the change batch the SQL analytics endpoint shows the source's row count (300 snapshot rows + 20 inserts - 8 deletes = 312), updated values, and the new `merchant_category` column on rows written after the schema change. Record replication lag from the monitor; the local simulation checks only the lag-computation logic, not a service level. This source is in preview: label every result accordingly.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-mysql`. Portal: tick **P-08** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-09. Oracle (third-party source) (`dm-mirror-oracle`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/oracle)). **Execution:** not executed in Fabric.

**Documented restrictions:** LogMiner, archive log, supplemental logging; OPDG >= 3000.282.5; 1000 tables; names under 30 chars

**Steps:**

1. Enable LogMiner, archive-log mode and supplemental logging; install an on-premises data gateway at version 3000.282.5 or later; keep table names shorter than 30 characters and at most 1,000 tables.
2. In the sandbox workspace choose **New item > Mirrored <source>** (the item name varies by source), create or select the connection to `<source-connection>`, leave **Mirror all data** on, and select **Mirror database**.
3. Wait 2 to 5 minutes, open **Monitor replication**, and wait for status **Running** and a **Last refresh** date on every table.
4. Apply the change batch from `sample_inputs/README.md` to the source (inserts, updates, deletes, then the added column) and watch the replication monitor.

**Expected observations:** Mirrored tables reach 'Running'. After the change batch the SQL analytics endpoint shows the source's row count (300 snapshot rows + 20 inserts - 8 deletes = 312), updated values, and the new `merchant_category` column on rows written after the schema change. Record replication lag from the monitor; the local simulation checks only the lag-computation logic, not a service level. The generated catalog includes a 36-character table name to show the name-length check; rename or exclude it.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-oracle`. Portal: tick **P-09** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-10. SAP Datasphere (third-party source) (`dm-mirror-sap-datasphere`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/sap)). **Execution:** not executed in Fabric.

**Documented restrictions:** Replication flow: Parquet, Group Delta None; SAP Datasphere Premium Outbound pricing

**Steps:**

1. Configure the SAP Datasphere replication flow with **Parquet** output and **Group Delta = None**; SAP Datasphere Premium Outbound pricing applies outside Fabric.
2. In the sandbox workspace choose **New item > Mirrored <source>** (the item name varies by source), create or select the connection to `<source-connection>`, leave **Mirror all data** on, and select **Mirror database**.
3. Wait 2 to 5 minutes, open **Monitor replication**, and wait for status **Running** and a **Last refresh** date on every table.
4. Apply the change batch from `sample_inputs/README.md` to the source (inserts, updates, deletes, then the added column) and watch the replication monitor.

**Expected observations:** Mirrored tables reach 'Running'. After the change batch the SQL analytics endpoint shows the source's row count (300 snapshot rows + 20 inserts - 8 deletes = 312), updated values, and the new `merchant_category` column on rows written after the schema change. Record replication lag from the monitor; the local simulation checks only the lag-computation logic, not a service level.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-sap-datasphere`. Portal: tick **P-10** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-11. Google BigQuery (third-party source) (`dm-mirror-bigquery`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/google-bigquery)). **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Prepare the BigQuery project and connection per the BigQuery article.
2. In the sandbox workspace choose **New item > Mirrored <source>** (the item name varies by source), create or select the connection to `<source-connection>`, leave **Mirror all data** on, and select **Mirror database**.
3. Wait 2 to 5 minutes, open **Monitor replication**, and wait for status **Running** and a **Last refresh** date on every table.
4. Apply the change batch from `sample_inputs/README.md` to the source (inserts, updates, deletes, then the added column) and watch the replication monitor.

**Expected observations:** Mirrored tables reach 'Running'. After the change batch the SQL analytics endpoint shows the source's row count (300 snapshot rows + 20 inserts - 8 deletes = 312), updated values, and the new `merchant_category` column on rows written after the schema change. Record replication lag from the monitor; the local simulation checks only the lag-computation logic, not a service level.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-bigquery`. Portal: tick **P-11** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-12. SharePoint lists (database and metadata mirroring) (`dm-mirror-sharepoint-list`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/sharepoint-list)). **Execution:** not executed in Fabric.

**Documented restrictions:** Database mirroring plus metadata mirroring (document library via shortcuts); free replication compute. Mirroring overview and tutorial link text still say "(preview)" (lagging)

**Steps:**

1. Mirror a SharePoint list as a database. For a document library, mirror its metadata and reach the files through shortcuts.
2. Add, edit and delete list items, then check the mirrored table.

**Expected observations:** List items replicate as rows (the local check models item add/edit/delete). The mirroring overview and tutorial link text still say preview while the article is GA; record both labels you see.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-sharepoint-list`. Portal: tick **P-12** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-13. SQL database in Fabric (built-in mirroring) (`dm-mirror-fabric-sql-database`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/database/sql/mirroring-overview)). **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Create a SQL database in Fabric, load the fixture, and open its SQL analytics endpoint; mirroring to OneLake is automatic.

**Expected observations:** Tables are readable through the SQL analytics endpoint within seconds to minutes of a change. This row is 'retain': the existing feature page is accurate; no new demo automation is added.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-fabric-sql-database`. Portal: tick **P-13** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-14. Delta change data feed on mirrored tables (extended capabilities) (`dm-mirror-delta-cdf`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/extended-capabilities)). **Execution:** not executed in Fabric.

**Documented restrictions:** Paid add-on compute; extra _change_data storage; all sources incl. open mirroring partners

**Steps:**

1. In the mirrored database settings, turn on the extended capability for change data feed and acknowledge the billing notice.
2. After the change batch, read the table's change feed from a notebook or the SQL endpoint where supported.

**Expected observations:** The feed lists 20 inserts, 25 update pre/post-image pairs and 8 deletes (the local check asserts the same totals) and extra `_change_data` storage appears. Applies to all sources, including open mirroring partners.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-delta-cdf`. Portal: tick **P-14** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-15. Mirroring Snowflake views and materialized views (`dm-mirror-views-snowflake`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/extended-capabilities-views)). **Execution:** not executed in Fabric.

**Documented restrictions:** Snowflake only; views and materialized views refresh every 12 hours (not near real time); billed as extended capabilities (acknowledge billing); F2+ or trial; complex views with nested subqueries may fail

**Steps:**

1. Enable view mirroring in the Snowflake mirror (billed as extended capabilities; needs F2 or higher or a trial) and select `v_flagged_by_day` and `mv_account_exposure`.
2. Change source rows, then compare the mirrored view at one hour and after the 12-hour refresh.

**Expected observations:** Views refresh every 12 hours, not in near real time, so a source change is invisible in the mirror until the next refresh (the local check models this). Complex views with nested subqueries may fail; the fixture marks one as at risk.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-views-snowflake`. Portal: tick **P-15** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-16. Snowflake security roles in mirroring (preview) (`dm-mirror-snowflake-security-roles`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/extended-capabilities)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** Third-party notice

**Steps:**

1. In the Snowflake mirror (preview), configure the role mapping option for `FRAUD_ANALYST` and `AUDITOR` and query the mirror as a user in each role.

**Expected observations:** Each role sees only the tables it is granted. The local check models a role-to-table allow-list only; observe and record the real enforcement behavior for this preview.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-snowflake-security-roles`. Portal: tick **P-16** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-17. Mirrored database change feed to Eventstream (preview) (`dm-mirror-change-feed-eventstream`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-mirrored-database-change-feed)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** Azure SQL, Cosmos DB, Oracle, PostgreSQL, Snowflake, open mirroring; overlaps intel group

**Steps:**

1. Create an eventstream with a **Mirrored database change feed** source from a supported source (Azure SQL, Cosmos DB, Oracle, PostgreSQL, Snowflake or open mirroring), then apply the change batch.

**Expected observations:** The eventstream receives one event per change (53 events for the fixture batch). Event schema is not asserted locally; inspect and record it. The Real-Time Intelligence lane may cover the same source.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-change-feed-eventstream`. Portal: tick **P-17** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-18. Snowflake Iceberg tables with a storage integration (`dm-mirror-snowflake-iceberg-storage-integration`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/snowflake)). **Execution:** not executed in Fabric.

**Documented restrictions:** Iceberg tables need a storage connection (same connection per mirror); storage integration for PREVENT_UNLOAD_TO_INLINE_URL; no workspace identity or direct Private Link; external/transient/temporary/dynamic tables unsupported; key-pair, password and Entra SSO auth. Article has no stage banner (GA inferred)

**Steps:**

1. Create a storage connection for the Iceberg tables (one connection per mirror), configure the Snowflake storage integration for the `PREVENT_UNLOAD_TO_INLINE_URL` setting, and authenticate with key-pair, password or Entra SSO.
2. Include one standard and one Iceberg table; try to include an external, transient, temporary or dynamic table.

**Expected observations:** Iceberg tables mirror through the storage connection; external, transient, temporary and dynamic tables are not supported, and workspace identity and direct Private Link cannot be used. The article carries no stage banner, so GA is inferred: record the banner you see.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-snowflake-iceberg-storage-integration`. Portal: tick **P-18** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (approved scope only)

!!! danger "Requires separate written approval"
    `cloud_smoke.py --execute` refuses to run without `--scope-file` naming the approved workspace, capacity and budget. Never use an existing deployment (for example the Tutorial 57 workspace) as the target.

1. Create the resources in Part B by hand in the approved sandbox and record each item id.
2. Write `<scope.json>` (shape in the docstring of `cloud_smoke.py`) listing those ids under `resources` and `created_item_ids`.
3. Run the preflight with the scope file, then the read-only status calls. Working directory: repository root.

```bash
FABRIC_TENANT_ID=<tenant-id> FABRIC_WORKSPACE_ID=<workspace-id> FABRIC_CAPACITY_ID=<capacity-id> FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/cloud_smoke.py --execute --scope-file <scope.json>
```

Only the endpoints listed in the dry-run output are used; each is cited to its Learn page in the script. Everything else is a portal step. Polling is capped (20 polls, 15 seconds apart) and retries are capped at 3.

## 🛠️ Error recovery

| Symptom | What to do |
|---|---|
| Mirroring stays in Initializing or Failed | Check the source prerequisites in the section (CDC, logging, gateway, managed identity permission). Use **Monitor replication** and the mirrored database logs; fix the source side, then stop and start mirroring. |
| No updates and replication seems idle (Snowflake) | The replicator backs off exponentially up to one hour when no changes are found; it resumes automatically when data changes. Not an error. |
| A table is missing from the mirror | Tables need a primary key and must be within the per-source table limit (1,000 for several sources). The fixture includes a table without a key to show this. |
| Extended-capability bill is higher than expected | Turn off change data feed / views for the mirror and delete only the extra `_change_data` artifacts you created. |

## 💰 Cost bounds

Mirroring replication compute and the base mirrored storage are free up to your capacity size; extended capabilities (Delta change data feed, mirroring views) are paid add-on compute and extra storage. Mirror only the one synthetic database per source, stop mirroring when idle, and acknowledge extended-capability billing only on the mirrors you intend to test. Pre-approve a budget ceiling in the scope file (suggested: US$25).

## 🧹 Cleanup

Stop mirroring, then delete only the mirrored database items whose ids you recorded in `created_item_ids`. Drop the throw-away source databases you created yourself. Remove the managed-identity permission you granted only if you created that identity for this demo.

Local cleanup: delete your `<out-dir>`; nothing else is created on disk. `sample_inputs/generated/` is git-ignored.

<a id="sample-inputs"></a>

## 🔗 Related

- [Test plan](TEST_PLAN.md)
- [Data movement bundle index](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/`
- Sample-input recipe: `scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/sample_inputs/README.md`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml) (rows listed above)
