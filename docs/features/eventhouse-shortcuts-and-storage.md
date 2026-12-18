---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Eventhouse Shortcuts, OneLake Availability and Storage Tiers
type: feature
---
# 🗄️ Eventhouse Shortcuts, OneLake Availability and Storage Tiers

<div align="center" markdown>

**Database Shortcuts, OneLake Shortcuts, Query Acceleration, OneLake Availability and Hot Windows**

![Category](https://img.shields.io/badge/Category-Real_Time_Intelligence-orange?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-17` | **Version:** 1.0.0

---

## 🎯 Overview

An Eventhouse can read data it did not ingest (database shortcuts and OneLake shortcuts), speed up that read (query acceleration), publish its own data to the rest of Fabric (OneLake availability), and reach deep into old data without keeping all of it cached (hot windows). This page covers those four areas. For ingestion, update policies, the Eventhouse endpoint, network controls, keys, capacity scheduling and migration, see [Eventhouse ingestion, enrichment and security](eventhouse-ingestion-and-security.md). For the core engine see [Real-Time Intelligence](real-time-intelligence.md).

## ✅ Availability and Verification (2026-12-17)

> The page's **Status** badge describes authoring progress only. Stages come from the Microsoft Learn articles below, each read on 2026-12-17. "No stage stated" means the article carries no preview or GA label; the capability matrix records those rows as `ga` on that basis alone, which is an absence of a preview label and not a statement of GA. Commercial documentation does not establish GCC, GCC High or FedRAMP availability.

| Capability | Stage | Date read | Official source | Matrix row |
|---|---|---|---|---|
| OneLake availability for a KQL database or table | No stage stated | 2026-12-17 | [Turn on OneLake availability for an eventhouse](https://learn.microsoft.com/fabric/real-time-intelligence/event-house-onelake-availability) | `intel-eventhouse-onelake-availability` (ga) |
| Database shortcut (follower database) and OneLake shortcuts in a KQL database | No stage stated | 2026-12-17 | [Create a database shortcut](https://learn.microsoft.com/fabric/real-time-intelligence/database-shortcut) | `intel-eventhouse-database-and-onelake-shortcuts` (ga) |
| Query acceleration over OneLake shortcuts | No stage stated | 2026-12-17 | [Query acceleration for OneLake shortcuts - overview](https://learn.microsoft.com/fabric/real-time-intelligence/query-acceleration-overview) | `intel-eventhouse-query-acceleration-onelake-shortcuts` (ga) |
| Hot windows in the cache policy | No stage stated | 2026-12-17 | [Query cold data with hot windows](https://learn.microsoft.com/fabric/real-time-intelligence/query-cold-data-hot-windows) | `intel-eventhouse-hot-windows-cold-data` (ga) |

The matrix and the articles agree on all four rows. Two items the Fabric feature summaries mention were not confirmed on Learn on 2026-12-17: "Smart Query Acceleration for Eventhouse (Preview)" in the November 2026 summary and "Eventhouse OneLake now supports schema evolution" in the April 2026 summary. Neither is described as a stage on the articles above, so this page does not claim a stage for them. The OneLake availability article does mention schema synchronization, which keeps the Delta representation aligned with the KQL database.

The query acceleration overview says materialized views and update policies are not supported on accelerated shortcuts. Learn's update policy article allows an accelerated external table inside an update policy if its hot period is 100 years or more, and What's new lists that as GA in July 2026 while the Fabric September 2026 summary lists it as preview. See [Eventhouse ingestion, enrichment and security](eventhouse-ingestion-and-security.md) for the conflict note.

## ⚙️ How it works

```mermaid
flowchart LR
    SRC["Source KQL or Azure Data Explorer database"] -->|database shortcut, read-only| FOL["Follower database"]
    LH["Lakehouse, warehouse or external Delta"] -->|OneLake shortcut| EXT["External table"]
    EXT -->|query acceleration policy| CACHE["Cached and indexed copy"]
    EH["Eventhouse tables"] -->|OneLake availability| DL["Delta tables in OneLake"]
    DL --> ENG["Lakehouse, warehouse, notebooks, Direct Lake"]
    EH --> HOT["Hot cache"]
    EH --> COLD["Cold storage"]
    COLD -.->|hot_window| HOT
```

### Database shortcut

A database shortcut gives read-only access to another KQL database or an Azure Data Explorer database without ingesting the data again. The consumer picks the source from the OneLake catalog, a cluster URI, or an invitation link (the link works only when the source is in Azure Data Explorer). Under **Shared entities** the consumer shares all entities or selects tables, shortcut tables, materialized views and functions. Selecting a view or function pulls in the tables it references, and deselecting a table drops the views and functions that depend on it. With all entities selected, additions and removals in the source synchronize on their own; with a subset, new source items are not added. Data lags the source by a few seconds to a few minutes. The source and the shortcut must be in the same tenant and region. Only the cache policy, principals and permissions can be changed on the shortcut. Useful for isolating compute for non-production work and for charging query cost to the team that runs the queries.

### OneLake shortcut and query acceleration

A OneLake shortcut in a KQL database points at a Fabric or external source and is read in KQL through `external_table()`. Without help it is slower than ingested data because each query fetches from storage and there are no indexes. A query acceleration policy caches the Delta data for a number of days and indexes it, which the article says brings performance close to ingested data without a pipeline or a second copy. Turn it on with the **Accelerate** toggle when creating the shortcut, or under **Manage** > **Data policies** on an existing one. Progress is visible with `.show external table operations query_acceleration statistics`.

Limits from the article: up to 900 columns; performance can suffer above 2.5 million data files; the table must keep static advanced features (disable the policy before changing column mapping or partitions, then re-enable it); schema changes need a matching `.alter` of the external table schema and can restart acceleration; no index-based pruning on partitions; compressed Parquet files over 6 GB are not cached. Accelerated data is billed on the OneLake Premium cache meter and shows in the Fabric metrics app under the Eventhouse that holds the shortcut. Keep the Eventhouse capacity in the same region as the data when compliance requires it.

### OneLake availability

Turning on OneLake availability, at database or table level, writes a logical Delta Lake copy of the KQL data to OneLake. Other engines read it: Direct Lake in Power BI, a lakehouse or warehouse shortcut, and notebooks. The database retention policy applies to the OneLake copy. The article states there is no extra storage cost. Choose **Apply to existing tables** for a historic backfill. With schema synchronization on, **Analyze data with** > **SQL analytics endpoint** queries the Delta copy in near real time. Availability uses open mirroring, so progress is in the `MirroredDatabaseTableExecution` table of the workspace monitoring database. A mirroring policy can partition the Delta tables (`.alter-merge table policy mirroring`).

While it is on you cannot rename tables, change a column type, apply row-level security, or delete, truncate or purge data. Turn it off, do the task, and turn it on again. Turning it off soft-deletes the OneLake copy and the next enable backfills it. Some older enablements still use delayed batching; an off and on cycle moves them to near-real-time updates.

### Hot windows

The cache policy decides which data is hot (cached on the cluster) and which is cold (fetched from storage at higher latency). Point-in-time queries on cold data are usually fine. For a scan over a large amount of cold data, add hot windows to the cache policy:

```kusto
.alter table MyTable policy caching
    hot = 14d,
    hot_window = datetime(2021-01-01) .. datetime(2021-02-01),
    hot_window = datetime(2021-04-01) .. datetime(2021-05-01)
```

Several windows can be set per database or table. The cache can take up to an hour to settle. Record the old policy with `.show table MyDatabase.MyTable policy caching` first and restore it afterward, and the cluster shrinks back under optimized autoscale.

## ⚠️ Limitations

- Database shortcuts: same tenant and region only; read-only except for cache policy and permissions; querying a shortcut table inside a followed database needs permission on both the followed database and the shortcut's source data.
- Query acceleration: the limits listed above, plus the stated lack of support for materialized views and update policies on accelerated shortcuts (see the conflict note).
- Large values: tables with query acceleration and shortcut tables do not support the Allow large values option.
- OneLake availability: the blocked operations listed above while it is on.

## 💰 Cost considerations

- Accelerated shortcut data uses the OneLake Premium cache meter, and indexing can add CU consumption.
- OneLake availability has no extra storage charge per the article.
- A longer hot period or more hot windows keeps more data in cache, which costs more; the cold tier is cheaper but slower.
- A database shortcut lets the consumer pay for its own compute.

## 🔗 Related documents

- [Eventhouse ingestion, enrichment and security](eventhouse-ingestion-and-security.md)
- [Real-Time Intelligence](real-time-intelligence.md)
- [Direct Lake](direct-lake.md)
- [Eventhouse Vector Database](eventhouse-vector-database.md)

## 📚 References

| Topic | Microsoft Learn | Read |
|---|---|---|
| OneLake availability | [Turn on OneLake availability for an eventhouse](https://learn.microsoft.com/fabric/real-time-intelligence/event-house-onelake-availability) | 2026-12-17 |
| Database shortcut | [Create a database shortcut](https://learn.microsoft.com/fabric/real-time-intelligence/database-shortcut) | 2026-12-17 |
| Query acceleration | [Query acceleration for OneLake shortcuts - overview](https://learn.microsoft.com/fabric/real-time-intelligence/query-acceleration-overview) | 2026-12-17 |
| Query acceleration setup | [Query acceleration over OneLake shortcuts](https://learn.microsoft.com/fabric/real-time-intelligence/query-acceleration) | search excerpt only, 2026-12-17 |
| Hot windows | [Query cold data with hot windows](https://learn.microsoft.com/fabric/real-time-intelligence/query-cold-data-hot-windows) | 2026-12-17 |

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Classification**: Internal
> - **Verified**: 2026-12-17 against Microsoft Learn
