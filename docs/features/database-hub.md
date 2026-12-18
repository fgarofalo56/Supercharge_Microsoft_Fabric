---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Database Hub — Unified Database Management
type: feature
---
# 🗄️ Database Hub — Unified Database Management

<div align="center" markdown>

**One Place to Detect, Investigate and Act on Issues Across Your Database Estate**

![Category](https://img.shields.io/badge/Category-Data_Management-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-GA_(Agents_and_Telemetry:_Preview)-green?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-17` | **Version:** 2.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

---

## 🏷️ Availability (as of 2026-12-17)

The **Status** badge above is this page's authoring status. It is not product availability. Availability is per capability:

| Capability | Availability | Official source | Verified | Restrictions |
|------------|--------------|-----------------|----------|--------------|
| Database Hub (Overview, Estate, Performance, saved/shared views, Create resource) | **GA** | [What is the Database Hub?](https://learn.microsoft.com/fabric/database/hub/overview) | 2026-12-17 | Free license, no capacity needed. Resource provider registration and per-engine setup required. Not supported: Cosmos DB in Fabric, mirrored databases in Fabric, Fabric Data Warehouse |
| Database Agents | **Public preview** | [What are Database Agents?](https://learn.microsoft.com/fabric/database/hub/database-agents) | 2026-12-04 | Azure SQL Database in Database Hub; PostgreSQL flexible server is a limited preview in VS Code only (approval required); manual response only |
| Query performance telemetry through an ADX-compatible endpoint | **Public preview** (the article title ends "(preview)" and says "This feature is in preview") | [Query performance monitoring telemetry](https://learn.microsoft.com/fabric/database/hub/microsoft-sql-query-performance-monitoring-telemetry) | 2026-12-17 | Microsoft SQL databases only; Azure SQL Database needs Enable Performance Monitoring; Elastic Pools, Managed Instance and SQL database in Fabric do not yet show on the Performance page |

> **Corrected 2026-12-17.** This page listed query performance telemetry as GA. The Learn article is titled "Query performance monitoring telemetry (preview)", so the row now says public preview. The article that enables it, [Enable performance monitoring for Microsoft SQL](https://learn.microsoft.com/fabric/database/hub/add-sql), is also labelled preview in the matrix walk. Matrix row `dm-database-hub-telemetry-adx`.

> **Conflict note on the hub itself.** The sources disagree. The Database Hub overview on Learn says "Database Hub is currently generally available, while Database Agents is in preview" (read 2026-12-17). The Fabric September 2026 feature summary has the heading "Database Hub (Preview)". The 2026 year-in-review post on the Fabric blog says the hub is generally available. The SQL database in Fabric overview article still describes the hub as "currently a preview feature". This page follows Learn's Database Hub overview and treats the hub as GA; confirm in your tenant before presenting it as GA.

> **Sovereign / government clouds.** Commercial documentation does not establish Database Hub availability in GCC, GCC High or other sovereign clouds. Verify tenant and region availability on the [region availability](https://learn.microsoft.com/fabric/admin/region-availability) page before planning.

> 🧪 **Hands-on walkthrough:** [Operational databases and Database Hub](../tutorials/capability-refresh/data-movement/07-operational-databases-hub/README.md)

---

## 🎯 Overview

[Database Hub](https://learn.microsoft.com/fabric/database/hub/overview) is a Fabric experience that gives database teams one place to discover the databases they already have access to, prioritize findings, investigate telemetry, and act. It uses your existing Microsoft Entra identity and Azure RBAC permissions and does not grant extra access or modify resources by discovering them.

It does not move your databases into Fabric. Databases stay in their own subscriptions; the hub brings together operational metadata, signals and actions.

### Supported resources

Database Hub can show resources from Azure, Fabric and on-premises, including: Azure SQL Database, Azure SQL Elastic Pools, Azure SQL Managed Instance, SQL database in Fabric, SQL Server enabled by Azure Arc, SQL Server on Azure Virtual Machines, Azure Database for PostgreSQL flexible server, and Azure Cosmos DB.

**Not currently supported in the hub:** Cosmos DB in Fabric, mirrored databases in Fabric, and Fabric Data Warehouse. Seeing a resource in **Estate** does not mean every monitoring or agent capability exists for that engine.

### How it works

```mermaid
flowchart LR
    A[Detect: Overview issues and suggestions] --> B[Monitor: Performance page]
    B --> C[Investigate: query telemetry via ADX-compatible endpoint]
    C --> D[Act: database tools, Database Agents guidance]
    D --> E[Extend: Power BI, OneLake, alerts, custom apps]
```

| Page | Purpose |
|------|---------|
| **Overview** | Issues (need timely attention) and Suggestions (security, performance, utilization, cost) across supported resources |
| **Estate** | Cross-engine inventory with filters, saved and shared views, and **Create resource** |
| **Performance** | Estate-level real-time and historical performance for supported engines |

Sharing a view shares its configuration, not access; each person sees only what their own permissions allow.

---

## ⚙️ Prerequisites and Setup

- A Fabric Free license is enough to open the hub. No Fabric capacity or separate hub license is needed (resources you create from the hub can have their own licensing and capacity needs).
- **Reader** (or higher) on each Azure subscription containing resources you want to monitor.
- Register the Azure resource provider in each subscription so Microsoft SQL resources appear in Overview and Estate. See [Add Microsoft SQL resources to Database Hub](https://learn.microsoft.com/fabric/database/hub/add-sql).
- **Azure SQL Database:** an extended property must be added to start collecting performance data. Select **Enable Performance Monitoring** on the Estate page, or run the T-SQL scripts in the same article.
- Check that the hub is available for your tenant and region.

### Create a database from the hub

1. Open **Estate** and select **Create resource**.
2. Choose a supported database platform.
3. Select the target Fabric workspace or Azure subscription.
4. Complete the service-specific creation experience.

For Azure Cosmos DB the hub supports account creation only; create containers separately.

### Ways to reach hub data

The Fabric portal, direct URL, Power BI, supported Azure entry points, VS Code (Microsoft and MSSQL extensions) and an entry point from Registered Servers in SSMS. Ready-made agent skills are published in the [Microsoft SQL GitHub repository](https://github.com/microsoft/microsoft-sql/tree/main/plugins/microsoft-sql-fdh).

---

## 📊 Performance Telemetry

For supported resources, the hub exposes query performance monitoring telemetry through an Azure Data Explorer-compatible endpoint, usable from KQL queries, Power BI, dashboards and notebooks. Today this is available for Microsoft SQL databases only, and Learn labels it public preview (read 2026-12-17). Follow [Query performance monitoring telemetry](https://learn.microsoft.com/fabric/database/hub/microsoft-sql-query-performance-monitoring-telemetry) for connection and query instructions; this page does not reproduce endpoint details.

**Performance page coverage today:**

- Azure SQL Database: supported after Enable Performance Monitoring.
- Azure SQL Elastic Pools, Azure SQL Managed Instance and SQL database in Fabric: inventory only, not yet on the Performance page.
- Azure Database for PostgreSQL flexible server: Estate lists servers (not individual databases); the Performance page uses Azure Monitor metrics without query-level diagnostics.

---

## 🤖 Database Agents (Public Preview)

Database Agents detect and investigate supported performance conditions and give guidance. **They do not apply database changes**; every response is manual through your authorized workflow.

| Engine | Where | Stage |
|--------|-------|-------|
| Azure SQL Database (including serverless and Hyperscale) | Fabric Database Hub (**Manage agents** > **Database agent settings**) | Public preview |
| Azure Database for PostgreSQL flexible server (PG 16+) | Visual Studio Code only; access requires approval | Limited preview (South Central US, West US 3, Sweden Central); Database Hub support "coming soon" |

Azure SQL scenarios: high CPU, high memory, high I/O, long-running query, blocking query, missing index, unused or duplicate indexes, query plan regression. Not supported: elastic pools, one-vCore serverless, Managed Instance, SQL Server on VMs, SQL Server enabled by Azure Arc. The database must be in the supported region associated with the Fabric tenant home region.

Azure SQL core investigation does not use an LLM; optional contextual AI assistance for high CPU and long-running queries uses the Copilot capacity assigned by your admin. Each PostgreSQL investigation is AI-assisted. Allow about 15 minutes after enabling for a new issue to appear.

Verified 2026-12-04: [What are Database Agents?](https://learn.microsoft.com/fabric/database/hub/database-agents)

---

## 🎰 Casino and 🏛️ Federal Scenarios

Illustrative mapping of the hub to this repo's domains (no data shown is real):

- **Casino:** an operations team holds Azure SQL Database instances for floor systems and a SQL database in Fabric for player services. The hub gives one estate view and saved views per property. Mirrored casino databases and Cosmos DB in Fabric accounts will **not** appear in the hub; track those through [Mirroring](mirroring.md) monitoring and [Workspace Monitoring](workspace-monitoring.md).
- **Federal:** an agency platform team uses saved views per program office. Sharing a view does not grant access, which fits least-privilege review. Commercial documentation does not establish GCC or FedRAMP availability; confirm before use.

---

## ⚠️ Limitations

- Agents are preview; findings require operator review.
- Supported engines, signals, actions and regions change as the hub evolves.
- Visible resources depend on each user's Azure and Fabric permissions (the hub uses Azure Resource Graph for Azure resources).
- Validate against your organization's production, compliance and data-residency requirements before depending on it operationally.

## 💰 Cost Considerations

The hub itself needs no capacity or license beyond Fabric Free. Costs come from the resources you create or monitor, from Copilot capacity consumed by optional AI assistance, and (for PostgreSQL agents) from billing that starts before GA; the limited preview is not billed.

---

## 📚 References

| Resource | Link |
|----------|------|
| What is the Database Hub? | <https://learn.microsoft.com/fabric/database/hub/overview> |
| Database Agents | <https://learn.microsoft.com/fabric/database/hub/database-agents> |
| Add Microsoft SQL resources | <https://learn.microsoft.com/fabric/database/hub/add-sql> |
| Query performance monitoring telemetry | <https://learn.microsoft.com/fabric/database/hub/microsoft-sql-query-performance-monitoring-telemetry> |

## 🔗 Related Documents

- [Fabric SQL Database](fabric-sql-database.md) -- SQL database in Fabric (inventory-only on the Performance page)
- [Cosmos DB in Fabric](cosmos-db-in-fabric.md) -- not supported in the hub
- [Mirroring](mirroring.md) -- mirrored databases are not supported in the hub
- [Workspace Monitoring](workspace-monitoring.md) -- Workspace-level monitoring alongside database monitoring
- [Identity & RBAC Patterns](../best-practices/identity-rbac-patterns.md) -- Access control for database assets

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
