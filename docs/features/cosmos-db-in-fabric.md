---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Cosmos DB in Fabric — NoSQL Database for AI Apps
type: feature
---
# 🌌 Cosmos DB in Microsoft Fabric — NoSQL Database for AI Applications

<div align="center" markdown>

**An AI-Optimized NoSQL Database Inside Fabric, Automatically Mirrored to OneLake**

![Category](https://img.shields.io/badge/Category-Operational_Databases-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-GA_(inferred)-green?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Cosmos DB in Microsoft Fabric is a NoSQL database item that uses the same engine and infrastructure as Azure Cosmos DB for NoSQL, with simplified management, Microsoft Entra-only authentication and automatic replication of data into OneLake as Delta Parquet. It targets AI applications (built-in vector, full-text and hybrid search) and serves as a low-latency serving layer for analytics.

> This is a different item from **mirroring an Azure Cosmos DB account** into Fabric (see [Mirroring](mirroring.md)). Cosmos DB in Fabric is the database itself, running in your Fabric capacity.

## 🏷️ Availability (as of 2026-12-04)

| Capability | Availability | Official source | Verified | Restrictions |
|------------|--------------|-----------------|----------|--------------|
| Cosmos DB in Fabric (database item) | **GA (inferred)** | [Overview](https://learn.microsoft.com/fabric/database/cosmos-db/overview) | 2026-12-04 | The overview, FAQ and limitations articles carry no preview banner, but no article states "generally available" and the release tracker has no GA entry. Treat as GA with moderate confidence and recheck before customer commitments |
| Mirrored SQL analytics endpoint over the database | Same stage as the item | [Mirror OneLake in Cosmos DB](https://learn.microsoft.com/fabric/database/cosmos-db/mirror-onelake) | 2026-12-04 | Strings over 8 KB truncated in the SQL analytics endpoint |
| Translytical task flows with Cosmos DB | **Public preview** | [Translytical task flows](translytical-task-flows.md) | 2026-12-04 | The Cosmos DB variant article still says public preview |
| Database Hub visibility | **Not supported** | [Database Hub overview](https://learn.microsoft.com/fabric/database/hub/overview) | 2026-12-04 | Cosmos DB in Fabric is listed as not currently supported in the hub |

Commercial documentation does not establish GCC, GCC High or FedRAMP availability. Verify through [Fabric region availability](https://learn.microsoft.com/fabric/admin/region-availability).

> 🧪 **Hands-on walkthrough:** [Operational databases and Database Hub](../tutorials/capability-refresh/data-movement/07-operational-databases-hub/README.md)

---

## ✅ Prerequisites and Permissions

- A Fabric capacity (Power BI Premium, Fabric capacity or trial). Free licenses cannot create the item.
- A workspace on that capacity. The database lives in the workspace/capacity region.
- Authentication is **Microsoft Entra only**: there are no primary/secondary keys. Use the Cosmos DB SDKs with the Azure Identity library against the endpoint Fabric exposes ([connect with Entra ID](https://learn.microsoft.com/fabric/database/cosmos-db/how-to-authenticate)).
- Fabric item permissions apply to all Cosmos DB items in the workspace.

## ⚙️ How It Works

```mermaid
flowchart LR
    APP[Application / AI agent<br/>Cosmos DB SDK + Entra ID] --> DB[(Cosmos DB in Fabric)]
    DB -->|automatic mirroring| OL[OneLake<br/>Delta Parquet]
    OL --> SQL[SQL analytics endpoint]
    OL --> SPARK[Notebooks / Spark]
    SQL --> PBI[Power BI Direct Lake]
```

Usage is metered in Fabric capacity units, not request units, and billed through the capacity. Containers use autoscale throughput only.

## 🛠️ Configuration Steps (portal)

1. Open the Fabric portal and the target workspace.
2. Select **Create**; if needed **See all**, then under **Databases** choose **Cosmos DB database**.
3. Name the database and select **Create**.
4. Optional: on **Build your database** select **Sample data** and **Start** to load the `SampleData` container.
5. Open the container and **New SQL Query**, for example the documented sample query that returns the top 10 products by `currentPrice`.

Official walkthrough: [Quickstart: Create a Cosmos DB database in Fabric](https://learn.microsoft.com/fabric/database/cosmos-db/quickstart-portal). For reporting, see [Create Power BI reports using Cosmos DB in Fabric](https://learn.microsoft.com/fabric/database/cosmos-db/how-to-create-reports): the SQL analytics endpoint (Direct Lake, no RU consumption) is the recommended path for complex or evolving schemas, and the Azure Cosmos DB v2 connector (DirectQuery or Import) suits direct real-time reads.

## ⚠️ Limitations (per the official limitations article)

- Maximum 25 containers per database (support ticket can raise it).
- Autoscale only; maximum 50,000 RU/s per container; portal-created containers get 5,000 RU/s max; SDK-created containers must set autoscale at creation.
- **No customer-managed keys, no Private Link.**
- No stored procedures, triggers or user-defined functions.
- No item renaming; documents limited to 2 MB; JSON strings above 8 KB are truncated through the mirrored SQL analytics endpoint (use a Lakehouse shortcut and Spark instead).
- Single region (no multi-region); not supported in India West, Qatar Central, UAE Central, Austria East, Chile Central, South Central US.
- Data Explorer is en-us only. No `run-as` with workspace identity.

## 💰 Cost Considerations

Consumption is billed in capacity units against your Fabric capacity (see [billing and utilization](https://learn.microsoft.com/fabric/database/cosmos-db/billing-usage)). Heavy autoscale and the OneLake mirror both draw on the same capacity, so size it with the rest of your workloads in mind. See [Capacity Planning](../best-practices/capacity-planning-cost-optimization.md).

## 🔗 Related Documents

- [Mirroring](mirroring.md) -- mirroring an external Azure Cosmos DB account
- [Database Hub](database-hub.md) -- does not list Cosmos DB in Fabric
- [Translytical Task Flows](translytical-task-flows.md) -- write-back, including the Cosmos DB preview variant
- [API for GraphQL](api-for-graphql.md) -- query layer over operational data
- [User Data Functions](user-data-functions.md) -- build an API over nonrelational data
- [Direct Lake](direct-lake.md) -- reporting over the mirrored tables

---

> 📝 **Document Metadata**
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
