---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — HorizonDB — Managed PostgreSQL in Fabric
type: feature
---
# 🐘 Fabric HorizonDB — Managed PostgreSQL in Microsoft Fabric (Preview)

<div align="center" markdown>

**A Managed PostgreSQL Database as a Native Fabric Item, with Federated Analytics**

![Category](https://img.shields.io/badge/Category-Operational_Databases-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-Public_Preview-orange?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

> ⚠️ **Public preview.** Capabilities, limits and behavior may change before general availability. Use a dedicated development or test workspace and synthetic, nonsensitive data only. This page documents assessment and portal steps; nothing here is presented as a production recommendation.

## 🎯 Overview

Fabric HorizonDB is a managed PostgreSQL service where each database is a native Fabric item. Applications connect through the PostgreSQL protocol; Fabric manages compute (platform-managed autoscaling, optional scale to zero), durable storage and integration with analytical workloads. In the portal the item appears as **HorizonDB database (preview)** under **+ New item**.

## 🏷️ Availability (as of 2026-12-04)

| Capability | Availability | Official source | Verified | Restrictions |
|------------|--------------|-----------------|----------|--------------|
| HorizonDB database item (core) | **Public preview** | [Overview](https://learn.microsoft.com/fabric/database/horizondb/overview) | 2026-12-04 | Preview-enabled tenant, workspace, capacity and region required; only the creating Entra identity can connect; no PostgreSQL superuser; portal creation (do not assume a REST API) |
| Mirroring to OneLake, federated queries (`pg_fabric_fdw`), data delivery with Copy job | **Public preview** | [Federated Analytics overview](https://learn.microsoft.com/fabric/database/horizondb/federated-analytics-overview) | 2026-12-04 | Foreign tables are read-only; Copy job destination is insert-oriented, Full copy only; no CDC, replay or schema evolution on that path |
| AI and search extensions (`vector`, `pg_diskann`, `pg_textsearch`, `azure_ai`) | **Public preview** | [Overview](https://learn.microsoft.com/fabric/database/horizondb/overview), [AI use case](https://learn.microsoft.com/fabric/database/horizondb/use-case-ai-application) | 2026-12-04 | Extension set varies by preview environment; inspect `pg_extension`. An extension does not provide a model endpoint, quota or permission. (Overview fully fetched; the AI use-case article was reviewed from search excerpts only) |

Commercial documentation does not establish GCC, GCC High or FedRAMP availability. HorizonDB is not on the Database Hub supported list, but Database Agents for PostgreSQL mention HorizonDB support as "coming soon" ([Database Hub](database-hub.md)).

> 🧪 **Hands-on walkthrough:** [Operational databases and Database Hub](../tutorials/capability-refresh/data-movement/07-operational-databases-hub/README.md)

---

## ✅ Prerequisites and Permissions

- Preview enablement for your tenant, workspace, capacity and region.
- A Fabric capacity-backed workspace used for development or test.
- Microsoft Entra authentication. In the current preview **only the identity that created the database can connect**; sharing the item does not change this. Other users, service principals and managed identities cannot connect. There is no PostgreSQL user/role management and no per-table permissions.

## ⚙️ How It Works

```mermaid
flowchart LR
    APP[Application<br/>PostgreSQL endpoint] --> H[(HorizonDB database)]
    H -->|Mirroring, asynchronous| OL[OneLake + SQL analytics endpoint]
    FAB[Fabric warehouse / SQL endpoint] -->|pg_fabric_fdw, read-only| H
    FAB -->|Copy job: stage then publish| H
```

| Path | Direction | Best for | Freshness |
|------|-----------|----------|-----------|
| Mirroring | HorizonDB to Fabric | Reporting and notebooks away from the operational endpoint | Asynchronous after initial copy |
| Query Fabric data | PostgreSQL reads Fabric | Selective joins with supported Fabric data, no local copy | At query time |
| Load Fabric data | Fabric to HorizonDB | Reverse ETL of scores and summaries | Last successful load and publish |

Use the **PostgreSQL endpoint** for application reads and writes and the read-only **SQL analytics endpoint** for the mirrored copy. The three paths fail independently, so monitor each separately and keep a batch identifier with delivered data.

## 🛠️ Configuration Steps (portal)

Follow the official articles in order: [create a HorizonDB database](https://learn.microsoft.com/fabric/database/horizondb/create), create tables, load sample data, query, then validate PostgreSQL access. Use the Fabric SQL editor, the Microsoft PostgreSQL extension for VS Code, or a PostgreSQL-compatible client. Inspect the engine version in the SQL editor rather than assuming one.

For federation, run `EXPLAIN (VERBOSE)` and inspect the `Fabric SQL` line to see what is pushed to Fabric. Do not drop or alter the default `fabric_dw` foreign server or other service-managed extensions.

## ⚠️ Limitations

- Preview limits and behavior can change; confirm encryption, backup, restore and recovery options before use and do not assume production recovery.
- Sessions, temporary state and caches are not guaranteed to survive pause, scale or maintenance; reconnect with bounded retry for safe operations.
- No superuser, host or filesystem access, arbitrary native libraries or unrestricted server configuration.
- Mirroring eligibility depends on keys, data types, schema changes and item limits.
- Do not infer pricing or paused-state charges from PostgreSQL counters; review the consumption information for your preview capacity.

## 💰 Cost Considerations

Consumption is reported against Fabric capacity during preview ([usage reporting](https://learn.microsoft.com/fabric/database/horizondb/usage-reporting)). Mirroring, federated queries and Copy jobs add their own consumption. Scale to zero, where enabled, reduces idle compute but adds resume latency.

## 🔗 Related Documents

- [Database Hub](database-hub.md) -- operational database estate view
- [Fabric SQL Database](fabric-sql-database.md) -- the relational counterpart
- [Cosmos DB in Fabric](cosmos-db-in-fabric.md) -- NoSQL counterpart
- [Mirroring](mirroring.md) -- how mirroring works for other sources
- [Copy Job](copy-job-cdc.md) -- the data-movement tool used for data delivery

---

> 📝 **Document Metadata**
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
