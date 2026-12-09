---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — SQL Analytics Endpoint Metadata Sync
type: feature
---
# 🔄 SQL Analytics Endpoint Metadata Sync — New Sync (V2), Upgrade, Refresh Activity and Delta Support

<div align="center" markdown>

**How the Lakehouse SQL Analytics Endpoint Stays in Sync With Delta Tables, and How to Upgrade and Refresh It**

![Category](https://img.shields.io/badge/Category-Data_Warehouse-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Every lakehouse, warehouse, database and mirrored database has exactly one SQL analytics endpoint, a read-only T-SQL surface over its Delta tables. A background **metadata sync** reads the Delta logs under `/Tables` and keeps table discovery, data freshness and schema in step. The **new metadata sync (V2)** moves this to an external-tables architecture that makes data queryable within seconds of landing, supports on-demand refresh at query time, and is required for newer endpoint features such as time travel. Legacy sync (V1) endpoints can be assessed and upgraded with REST APIs.

This page is documentation only; the repository has not run these APIs against a tenant.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability.

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| New metadata sync (V2), upgrade assessment and upgrade APIs | **GA** (What's new, Nov 2026; article has no preview banner) | Multi-part checkpoints and `id`-mode column mapping must be addressed before upgrade; upgrade is a maintenance activity that modifies tables | [Metadata sync](https://learn.microsoft.com/fabric/data-engineering/sql-analytics-endpoint-metadata-sync) |
| Metadata sync support for Delta checkpoint V2 | **GA** (What's new, Aug 2026) | Multi-part checkpoints are a deprecated Delta feature and fail to update under new sync; classic and V2 checkpoint policies are supported | [Metadata sync](https://learn.microsoft.com/fabric/data-engineering/sql-analytics-endpoint-metadata-sync) |
| Delta column mapping on the endpoint | **Public preview** (name mapping supported; by-ID not supported) | Matrix: per the lakehouse-sql-analytics-endpoint limitations list; not re-fetched in this pass | [SQL analytics endpoint](https://learn.microsoft.com/fabric/data-engineering/lakehouse-sql-analytics-endpoint) |
| Refresh SQL analytics endpoint pipeline activity | **Public preview** (What's new preview table; the Learn activity article carries no stage banner, so the sources do not contradict) | Intermittent failures when concurrent writers hold locks; reachable from What's new through the short link aka.ms/RSQLDocs | [Refresh SQL analytics endpoint activity](https://learn.microsoft.com/fabric/data-factory/refresh-sql-endpoint-activity) |
| Time travel on the endpoint | **Public preview** | Only on endpoints with new metadata sync; see [recovery page](warehouse-recovery-clone-time-travel.md) | [Time travel](https://learn.microsoft.com/fabric/data-warehouse/time-travel) |

!!! warning "Sovereign clouds"
    Commercial-cloud documentation does not establish that these features are available in GCC, GCC High or FedRAMP boundaries. See [Fabric for US Government](fabric-us-government.md).

## 🔐 Prerequisites and permissions

- A lakehouse (or other item) with a SQL analytics endpoint in a workspace on Fabric capacity.
- To change the workspace default: Workspace settings > **Data Warehouse** > **New metadata sync**.
- The pipeline identity running the refresh activity needs permission to call the [Refresh SQL analytics endpoint metadata API](https://learn.microsoft.com/rest/api/fabric/sqlendpoint/items/refresh-sql-endpoint-metadata).

## 🧠 How it works

```mermaid
flowchart LR
    S[Spark / pipeline writes Delta] --> L[(Delta log in OneLake /Tables)]
    L -->|background sync + on-demand at query time| E[SQL analytics endpoint tables]
    E --> Q[T-SQL, Power BI, cross-database queries]
    A[Refresh activity / REST / sp_dw_refresh_ext_table] -.manual.-> E
```

New sync detects schema and data changes separately and checks for data updates periodically; when a read query arrives and the data is not fresh, it refreshes on demand. Automatic discovery is a single instance per workspace, so many lakehouses in one workspace can add latency; the official guidance is to spread them across workspaces and to schedule table maintenance.

## ⚙️ Configuration steps

### Check the sync version

- **Portal:** open the endpoint, open item details, read **Metadata sync**. **Legacy** means V1.
- **REST:** [Get Sql Endpoint Metadata Sync Migration Status](https://learn.microsoft.com/rest/api/fabric/sqlendpoint/items/get-sql-endpoint-metadata-sync-migration-status) returns `V1` (legacy) or `V2` (new).

### Assess, then upgrade

1. Run [Preflight Sql Endpoint Metadata Sync Upgrade](https://learn.microsoft.com/rest/api/fabric/sqlendpoint/items/preflight-sql-endpoint-metadata-sync-upgrade). It assesses each table without changing it.
2. Fix findings: multi-part checkpoints (move to `classic` or `v2` checkpoint policy), more than 1,000 commits since the last checkpoint (create a checkpoint), `id` column mapping (do not assume you can flip `delta.columnMapping.mode`; removal can rewrite files and needs concurrent writers paused).
3. Schedule a maintenance window and call [Upgrade Sql Endpoint Metadata Sync](https://learn.microsoft.com/rest/api/fabric/sqlendpoint/items/upgrade-sql-endpoint-metadata-sync). If at least one table upgrades, the endpoint reports V2; failed tables stay V1 and **do not sync automatically**. Fix errors and send the same request again; only remaining tables are processed.

### Refresh manually

```sql
EXEC sys.sp_dw_refresh_ext_table "dbo.publicholidays";   -- data-only change; requires new metadata sync
```

Use the REST refresh API (optionally with the `tables` parameter) only for schema changes. In pipelines, add the **Refresh SQL analytics endpoint** activity once at the end of processing; Microsoft documents a recurring 15-minute refresh as the fallback when lock contention causes failures. Check freshness with `sys.dm_db_external_tables_log_status` (`last_update_time_utc`, `latest_log_version`, `latest_checkpoint_version`, `is_blocked`).

## ⚠️ Limitations

- The endpoint is read-only for table data; tables and DML exist only in a warehouse.
- Not every Delta feature is supported by every engine; see [Delta Lake table format interoperability](https://learn.microsoft.com/fabric/fundamentals/delta-lake-interoperability).
- Large ETL change volumes cause an expected processing delay.

## 💰 Cost considerations

Sync and refresh use Fabric capacity as ordinary background and interactive operations; no separate meter is documented. Table maintenance that keeps file counts low reduces sync latency.

## 🧪 Hands-on walkthrough

[Warehouse performance and SQL endpoint walkthrough](../tutorials/capability-refresh/analytics/07-warehouse-performance-sql-endpoint/README.md) (created by a later lane; the link resolves once it exists).

## 🔗 Related pages

- [Warehouse performance features](warehouse-performance-features.md)
- [OneLake shortcuts](onelake-shortcuts-s3-gcs-dataverse.md)
- [Lakehouse schemas, transformations and maintenance](lakehouse-schemas-transformations-maintenance.md)
- [Warehouse recovery, clone and time travel](warehouse-recovery-clone-time-travel.md)
