---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Mirrored Catalogs and Extended Mirroring Capabilities
type: feature
---
# 🪞 Mirrored Catalogs and Extended Mirroring Capabilities

<div align="center" markdown>

**Metadata Mirroring for External Catalogs, Delta Change Data Feed, Views and Related Add-Ons**

![Category](https://img.shields.io/badge/Category-Data_Replication-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-Mixed_GA_and_Preview-yellow?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## 🎯 Overview

Besides database mirroring (see [Mirroring](mirroring.md)), Fabric offers **metadata mirroring**, which synchronizes catalog, schema and table metadata and reads the data in place through OneLake shortcuts, and **extended capabilities**, optional paid add-ons built on core mirroring: Delta change data feed (CDF) and mirroring views. This page covers external catalogs (Dremio, AWS Glue, Google), Azure Monitor mirroring, CDF, Snowflake views, Snowflake security roles, the mirrored-database change feed into Eventstream, and Snowflake Iceberg storage integration.

## 🏷️ Availability (as of 2026-12-04)

| Capability | Availability | Official source | Verified | Restrictions |
|------------|--------------|-----------------|----------|--------------|
| Delta change data feed | **GA** | [Extended capabilities](https://learn.microsoft.com/fabric/mirroring/extended-capabilities) | 2026-12-04 | All mirroring sources including open mirroring partners; paid add-on compute; extra `_change_data` storage; enabled per mirrored database |
| Mirroring views (Snowflake only) | **GA** | [Mirroring views](https://learn.microsoft.com/fabric/mirroring/extended-capabilities-views) | 2026-12-04 | Snowflake only; views and materialized views sync every 12 hours; billed as extended capabilities; F2 or higher or trial; complex nested-subquery views may fail. Conflict: the extended-capabilities overview note still says "views are only supported in preview"; the views article says it is now generally available and the September 2026 release notes agree, so this page follows the views article |
| Snowflake Iceberg tables and storage integration | **GA** (stage inferred) | [Mirroring Snowflake](https://learn.microsoft.com/fabric/mirroring/snowflake) | 2026-12-04 | No stage banner on the article. Iceberg tables need a storage connection (same connection per mirror); storage integration for `PREVENT_UNLOAD_TO_INLINE_URL`; no workspace identity or direct Private Link |
| Dremio catalog mirroring | **Public preview** | [Dremio catalog](https://learn.microsoft.com/fabric/mirroring/catalog-mirroring/dremio) | 2026-12-04 | Metadata mirroring; needs a Dremio environment |
| AWS Glue mirroring | **Public preview** | [Release notes](https://learn.microsoft.com/fabric/fundamentals/whats-new) | 2026-12-04 | Stage from the release tracker; dedicated article not independently re-fetched |
| Google lakehouse catalog mirroring | **Public preview** | [Google lakehouse runtime catalog](https://learn.microsoft.com/fabric/mirroring/catalog-mirroring/google-lakehouse-runtime) | 2026-12-04 | Stage from the release tracker; dedicated article not independently re-fetched |
| Azure Monitor mirroring | **Public preview** | [Release notes](https://learn.microsoft.com/fabric/fundamentals/whats-new) | 2026-12-04 | Outbound access protection support is preview per the security matrix |
| Snowflake security roles | **Public preview** | [Extended capabilities](https://learn.microsoft.com/fabric/mirroring/extended-capabilities) | 2026-12-04 | Release-tracker stage; Fabric does not replicate Snowflake RLS/CLS policies, so reconfigure security in Fabric |
| Mirrored-database change feed in Eventstream | **Public preview** | [Add mirrored database change feed](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-mirrored-database-change-feed) | 2026-12-04 | Only the **All tables** option is in preview; sources: Azure SQL, Cosmos DB, Oracle, PostgreSQL, Snowflake, open mirroring |

Commercial documentation does not establish GCC, GCC High or FedRAMP availability.

> 🧪 **Hands-on walkthroughs:** [Mirroring catalogs and open mirroring](../tutorials/capability-refresh/data-movement/03-mirroring-catalog-and-open/README.md) and [Mirroring database sources](../tutorials/capability-refresh/data-movement/02-mirroring-database-sources/README.md)

---

## ✅ Prerequisites and Permissions

- A running Fabric capacity (F2 or higher for the free core compute; F0 and trial have separate rules). Extended capabilities are billed add-ons.
- Permission to create a mirrored database item in the workspace; source-side credentials with read access (see each source's article).
- Metadata mirroring uses OneLake shortcuts, so consumers also need access to the source storage.
- Catalog mirrors require an environment you own (Dremio, AWS, Google); these are documentation-only in this repo unless you have a tenant.

## ⚙️ How It Works

```mermaid
flowchart LR
    CAT[External catalog<br/>Databricks, Dremio, Glue, Google] -->|metadata sync| MIR[Mirrored catalog item]
    MIR -->|OneLake shortcuts| DATA[(Data stays in source storage)]
    DB[Mirrored database] -->|core replication| DELTA[Delta tables in OneLake]
    DELTA -->|CDF enabled| CDF[_change_data files]
    DB -->|change feed preview| ES[Eventstream]
```

- **Metadata mirroring:** no data is copied; latency reflects source access time and shortcut performance. It also supports cross-tenant sharing through OneLake external data sharing.
- **Delta change data feed:** captures inserts, updates and deletes and applies them to Delta tables, so downstream jobs process only changes. Billing is usage-based on incremental compute with no charge for idle runs; core mirroring stays free. Details: [Delta change data feed](https://learn.microsoft.com/fabric/mirroring/extended-capabilities-delta-change-data-feed) and [billing](https://learn.microsoft.com/fabric/mirroring/extended-capabilities-billing).
- **Mirroring views:** replicate Snowflake logical views instead of only tables; refresh is every 12 hours, not near real time.

## 🛠️ Configuration Steps

1. Create the mirrored item (catalog or database) in the target workspace and choose the source connector.
2. Authenticate (Snowflake supports key-pair, password and Entra SSO; an Iceberg storage connection is required for Iceberg tables).
3. To enable CDF, turn it on at the mirrored database level in its settings and follow the CDF article; enable it only on databases that need incremental processing.
4. For the change feed, add the mirrored database as an Eventstream source and select **All tables** (the only preview option).
5. Validate in the mirroring monitor page; watch for repeated initial-copy behavior, which signals reseeds.

All steps are portal based; no REST calls are shown because none were verified for these features in this pass.

## ⚠️ Limitations

- Snowflake: native, Iceberg, view and materialized-view objects only; external, transient, temporary and dynamic tables are unsupported; DDL changes can reseed tables and incur Snowflake compute.
- CDF increases OneLake storage with `_change_data` files. Copy job's own Lakehouse change data feed setting is separate (see [Copy Job](copy-job-cdc.md)).
- Preview features (catalog mirrors other than Databricks, Azure Monitor, security roles, change feed) can change or be withdrawn.

## 💰 Cost Considerations

Core mirroring compute and storage are free on F2 or higher up to the documented free storage. CDF and views are paid and usage based; CDF adds storage. Snowflake compute for polling is billed by Snowflake. See [Mirroring](mirroring.md) and [Capacity Planning](../best-practices/capacity-planning-cost-optimization.md).

## 🔗 Related Documents

- [Mirroring](mirroring.md) -- database, Databricks metadata and open mirroring
- [Copy Job](copy-job-cdc.md) -- Copy job change data feed on its own Lakehouse destinations
- [Real-Time Intelligence](real-time-intelligence.md) -- Eventstream destinations
- [OneLake Iceberg Interop](onelake-iceberg-interop.md) -- Iceberg tables in OneLake
- [Database Hub](database-hub.md) -- mirrored databases are not supported in the hub

---

> 📝 **Document Metadata**
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
