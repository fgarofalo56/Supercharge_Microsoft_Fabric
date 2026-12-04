---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Warehouse Performance Features
type: feature
---
# 🚀 Warehouse Performance Features — Caching, Clustering, SQL Pools, Query Acceleration and Monitoring

<div align="center" markdown>

**Which Warehouse Performance Features Are GA, Preview or Gated (Verified 2026-12-04)**

![Category](https://img.shields.io/badge/Category-Data_Warehouse-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Fabric Data Warehouse and the lakehouse SQL analytics endpoint share a distributed engine. This page covers the performance features that a platform owner can switch on or tune, and, as important, the ones that **cannot** be tuned and should not be advertised as configurable. No performance number is claimed here; Microsoft's own guidance is quoted only where cited, and any improvement must be measured on your own data.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability.

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| Result set caching | **GA** (What's new Sept 2026; no stage banner) | On by default for warehouses and SQL analytics endpoints; table of at least 100,000 rows, result at most 10,000 rows; not used with RLS, DDM, time travel, cross-database queries, explicit transactions | [Result set caching](https://learn.microsoft.com/fabric/data-warehouse/result-set-caching) |
| Custom SQL pools and SQL pool statement classifier | **GA** (What's new Sept 2026) | Workspace Admin only; one classifier type per workspace; pool percentages sum to 100% or less | [Custom SQL pools](https://learn.microsoft.com/fabric/data-warehouse/custom-sql-pools) |
| Data clustering (`CLUSTER BY`) | **Public preview** (article banner) | 1-4 columns, set at `CREATE TABLE` or CTAS only; no `SELECT INTO`; not on `bit`, LOB, `varbinary`, `uniqueidentifier`; no change after creation | [Data clustering](https://learn.microsoft.com/fabric/data-warehouse/data-clustering) |
| GPU query acceleration | **Public preview, gated (limited preview)** | Registration form and approval by Microsoft; 5 regions only; separate, higher-rate CU meter; see below | [Query acceleration (preview)](https://learn.microsoft.com/fabric/data-warehouse/query-acceleration) |
| Monitor (query activity) | **Public preview** (article banner) | Workspace Admin only | [Monitor T-SQL queries (Preview)](https://learn.microsoft.com/fabric/data-warehouse/monitor) |
| Warehouse activity in workspace monitoring (`WarehouseExecutions`) | **Public preview** | Needs workspace monitoring enabled (Admin); billed at Eventhouse rates | [Workspace monitoring for warehouse](https://learn.microsoft.com/fabric/data-warehouse/warehouse-workspace-monitoring) |
| Query Insights (`queryinsights` views) | **GA** (no preview banner) | 30 days of history; Contributor or higher; up to ~15 minutes lag | [Query Insights](https://learn.microsoft.com/fabric/data-warehouse/query-insights) |
| Distributed bitmap filters; usage-based resource estimations | **GA** engine optimizations (What's new Sept and July 2026) | **Not user-configurable.** No setting, so no demo or tuning guidance; do not claim a measured gain | [What's new](https://learn.microsoft.com/fabric/fundamentals/whats-new) |

!!! warning "Sovereign clouds"
    Commercial-cloud documentation does not establish availability of any feature above in GCC, GCC High or FedRAMP boundaries. See [Fabric for US Government](fabric-us-government.md).

## 🔐 Prerequisites and permissions

| Feature | Who | Notes |
|---|---|---|
| Result set caching | Item Admin/Member/Contributor to run `ALTER DATABASE` | Per item; query-level opt-out by hint |
| Custom SQL pools | Workspace **Admin** | Portal (Workspace settings, SQL pool) or Fabric REST API |
| Data clustering | Table creator | Decide at table creation |
| Query acceleration | Workspace Admin to enable; Microsoft approval first | Capacity must be in a supported region |
| Monitor | Workspace Admin | Members, Contributors, Viewers cannot open it |

## 🧠 How it works

```mermaid
flowchart TD
    Q[T-SQL request] --> C{Classifier}
    C -->|statement type or app name| P1[SQL pool A]
    C --> P2[SQL pool B]
    P1 --> E[Distributed engine]
    P2 --> E
    E -->|eligible operators, if enabled and approved| G[GPU co-processor]
    E --> RC[(Result set cache)]
```

Autonomous workload management already isolates `SELECT` from non-`SELECT` work (a 50/50 split of the endpoint's compute). Custom SQL pools replace that with administrator-defined pools classified by statement type, application name or an application-name regex.

## ⚙️ Configuration steps

### Result set caching

```sql
SELECT name, is_result_set_caching_on FROM sys.databases WHERE database_id = db_id();
ALTER DATABASE <Fabric_item_name> SET RESULT_SET_CACHING OFF;   -- opt out for the item
-- per query:
-- OPTION ( USE HINT ('DISABLE_RESULT_SET_CACHE') );
```

Check a hit in the query message output ("Result set cache was used") or `queryinsights.exec_requests_history.result_cache_hit` (2 = hit, 1 = created, 0 = not applicable). Source: [result set caching](https://learn.microsoft.com/fabric/data-warehouse/result-set-caching).

### Data clustering

```sql
CREATE TABLE Sales (
    SaleID INT, CustomerID INT, SaleDate DATE, Amount DECIMAL(10,2)
) WITH (CLUSTER BY (CustomerID, SaleDate));
```

Microsoft's guidance: choose mid-to-high-cardinality columns that appear in `WHERE` filters; load in batches of at least about 1 million rows; clustering adds ingestion cost, so compare `allocated_cpu_time_ms` and `data_scanned_*` in `queryinsights.exec_requests_history` for a clustered copy against the original. Source: [data clustering](https://learn.microsoft.com/fabric/data-warehouse/data-clustering).

### Custom SQL pools

Portal: **Workspace settings > SQL pool** (Workspace Admin). API: set `customSQLPoolsEnabled` to true with a `customSQLPools` list, exactly one default pool, and `maxResourcePercentage` values that sum to 100 or less ([REST how-to](https://learn.microsoft.com/fabric/data-warehouse/configure-custom-sql-pools-api)). Verify routing with `queryinsights.exec_requests_history.sql_pool_name` (allow 10-15 minutes). **Revert to built-in setup** in the portal, or set `customSQLPoolsEnabled` to false.

### GPU query acceleration (limited preview, gated)

!!! warning "Approved tenant required"
    This feature cannot be turned on without Microsoft's approval. Treat this section as documentation, not a runnable demo.

1. Submit the [registration form](https://aka.ms/GPU-FabricDW); access is first-come, first-served and confirmed by email.
2. Use a capacity in **East US, East US 2, South Central US, South East Asia or Germany West Central**.
3. Workspace settings > **Fabric Warehouse** > **Query Acceleration** toggle. Enabling or disabling **cancels running queries** in the workspace.
4. Once enabled it applies to eligible T-SQL queries on all warehouses and SQL analytics endpoints in the workspace; read-only analytical operations only.

Eligibility: limited support for `nvarchar` and case-insensitive collations; designed for data up to about 1 TB. Billing: a **separate meter at a higher CU rate**, applied to all queries once enabled. Observe use through `queryinsights.exec_requests_history.is_accelerated` and the Monitor **Query Acceleration** column.

## ⚠️ Limitations

- Result set caching is not used for queries with window aggregates, non-deterministic functions, `GETDATE()`, temp tables, or `OPTION` time travel.
- Clustering cannot be added to an existing table (use CTAS to rebuild).
- Custom pools affect the whole workspace (warehouse and SQL analytics endpoint together).

## 💰 Cost considerations

Clustering increases ingestion CU cost in exchange for potentially cheaper reads. GPU acceleration bills on a higher-rate meter. Workspace monitoring is billed at standard Eventhouse rates. Query Insights and caching have no separate documented charge.

## 🧪 Hands-on walkthrough

[Warehouse performance and SQL endpoint walkthrough](../tutorials/capability-refresh/analytics/07-warehouse-performance-sql-endpoint/README.md) (created by a later lane). GPU acceleration is documentation-only in that walkthrough.

## 🔗 Related pages

- [SQL analytics endpoint sync](sql-analytics-endpoint-sync.md)
- [ALTER DATABASE SET](warehouse-alter-database-set.md)
- [Capacity Planning and Cost Optimization](../best-practices/capacity-planning-cost-optimization.md)
