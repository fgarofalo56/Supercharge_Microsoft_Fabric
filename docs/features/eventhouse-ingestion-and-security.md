---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Eventhouse Ingestion, Enrichment and Security
type: feature
---
# 🔒 Eventhouse Ingestion, Enrichment and Security

<div align="center" markdown>

**Update Policies on Accelerated Shortcuts, Continuous Storage Ingestion, Mirrored Azure Monitor Data, the Lakehouse and Warehouse Endpoint, and Network and Key Controls**

![Category](https://img.shields.io/badge/Category-Real_Time_Intelligence-orange?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-17` | **Version:** 1.1.0

---

## 🎯 Overview

This page covers the Eventhouse capabilities that sit around the core KQL database: how data gets in and is enriched (update policies, continuous ingestion from Azure Storage, mirrored Azure Monitor data), how lakehouse and warehouse data is exposed through an Eventhouse endpoint, and how the Eventhouse is secured (outbound access protection, Private Link, customer-managed keys). For the core engine see [Real-Time Intelligence](real-time-intelligence.md); for vectors see [Eventhouse Vector Database](eventhouse-vector-database.md).

## ✅ Availability and Verification (2026-12-17)

> The page's **Status** badge describes authoring progress only. Stage labels below come from Microsoft Learn. Rows read on 2026-12-17 were re-fetched that day; rows dated 2026-12-04 were not re-read in this pass. Commercial documentation does not establish GCC, GCC High or FedRAMP availability; region and cloud parity must be confirmed per capability.

| Capability | Stage | Date read | Official source | Restrictions |
|---|---|---|---|---|
| Update policies with accelerated shortcuts; folders in the Eventhouse tree | **GA** per What's new (July 2026); the Fabric September 2026 feature summary lists "Update Policy on Accelerated Shortcuts in Eventhouse (Preview)" | 2026-12-04 | [Manage and monitor a KQL database table](https://learn.microsoft.com/fabric/real-time-intelligence/manage-monitor-table) | Accelerated shortcut limits (900 columns, delta features must be static); charged on the OneLake Premium cache meter. See the conflict note below |
| Continuous ingestion from Azure Storage (BlobCreated, BlobRenamed) | Public preview | 2026-12-04 | [Get data from Azure Storage](https://learn.microsoft.com/fabric/real-time-intelligence/get-data-azure-storage) | Creates a `<storage_account>_eventstream`; do not delete it; can affect billing |
| Azure Monitor agent data collection rules with a Fabric eventhouse destination | **Retired** on 2026-09-01 (the article is still titled "(Preview)" and says the preview "retires on September 1, 2026") | 2026-12-17 | [Send virtual machine client data to Fabric and Azure Data Explorer](https://learn.microsoft.com/azure/azure-monitor/vm/send-fabric-destination) | The article names Mirror Azure Monitor as the replacement. Matrix row `intel-eventhouse-azure-monitor-ingestion` |
| Mirror Azure Monitor into Fabric (read through the Eventhouse endpoint or an Eventhouse OneLake shortcut) | Public preview, as the retirement article labels it ("Mirror Azure Monitor (preview)"); the tutorial itself states no stage | 2026-12-17 | [Mirror Azure Monitor tutorial](https://learn.microsoft.com/fabric/mirroring/catalog-mirroring/azure-monitor-tutorial) | Needs a Log Analytics workspace and a tenant admin to enable the Mirrored catalog item; only new data is mirrored; about 500 tables per item |
| Eventhouse endpoint for lakehouse and warehouse | **GA** (no preview banner; the article states no stage explicitly) | 2026-12-04 | [Eventhouse endpoint](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse-as-endpoint) | Read-only; source tables must be Delta without unsupported features |
| Workspace outbound access protection (OAP) for Eventhouse | **GA** | 2026-12-04 | [OAP for Eventhouse](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-eventhouse) | Allow-list by data connection rule; Copilot not supported when OAP is on |
| Workspace-level Private Link for Eventhouse | **GA** (Eventhouse is listed without a preview label) | 2026-12-04 | [Workspace-level private link scenarios](https://learn.microsoft.com/fabric/security/security-workspace-level-private-links-support) | No T-SQL (TDS) endpoint, no queued ingestion, no consuming events from Eventstreams in the same configuration |
| Customer-managed keys (CMK) for Eventhouse | **GA** (the article title carries no preview marker and the article states no stage; What's new lists "Eventhouse customer-managed keys (Generally Available)" for September 2026) | 2026-12-17 | [Data encryption in Fabric Eventhouse](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse-encryption) | Minimum 16 virtual cores; queries are not encrypted with CMK. Matrix row `ops-workspace-cmk-eventhouse` |
| CMK for a workspace hosted on a BYOK capacity | **Public preview** | 2026-12-17 | [Customer-managed keys for Fabric workspaces](https://learn.microsoft.com/fabric/security/workspace-customer-managed-keys) | The limitations list says the same or separate keys can protect items in the workspace and semantic models on the BYOK capacity, marked "(preview)". Matrix row `ops-workspace-cmk-eventhouse-and-byok` |
| Eventhouse capacity planner and minimum capacity schedule | No stage stated | 2026-12-17 | [Schedule smart Eventhouse capacity control](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse-smart-capacity-control) | Schedule changes take up to 30 minutes to apply; see the section below. Matrix row `intel-eventhouse-capacity-planner-scheduler` is `ga` on the absence of a label |
| OneLake availability for a KQL database or table | No stage stated | 2026-12-17 | [Turn on OneLake availability for an eventhouse](https://learn.microsoft.com/fabric/real-time-intelligence/event-house-onelake-availability) | Details on [Eventhouse shortcuts and storage](eventhouse-shortcuts-and-storage.md). Matrix row `intel-eventhouse-onelake-availability` |
| Database shortcuts and OneLake shortcuts in a KQL database | No stage stated | 2026-12-17 | [Create a database shortcut](https://learn.microsoft.com/fabric/real-time-intelligence/database-shortcut) | Details on [Eventhouse shortcuts and storage](eventhouse-shortcuts-and-storage.md). Matrix row `intel-eventhouse-database-and-onelake-shortcuts` |
| Query acceleration over OneLake shortcuts | No stage stated | 2026-12-17 | [Query acceleration for OneLake shortcuts - overview](https://learn.microsoft.com/fabric/real-time-intelligence/query-acceleration-overview) | Details on [Eventhouse shortcuts and storage](eventhouse-shortcuts-and-storage.md). Matrix row `intel-eventhouse-query-acceleration-onelake-shortcuts` |
| Hot windows for querying cold data | No stage stated | 2026-12-17 | [Query cold data with hot windows](https://learn.microsoft.com/fabric/real-time-intelligence/query-cold-data-hot-windows) | Details on [Eventhouse shortcuts and storage](eventhouse-shortcuts-and-storage.md). Matrix row `intel-eventhouse-hot-windows-cold-data` |
| Migrate Azure Synapse Data Explorer to Eventhouse | **Public preview** | 2026-12-17 | [Migrate from Azure Synapse Data Explorer to Fabric Eventhouse (preview)](https://learn.microsoft.com/fabric/real-time-intelligence/migrate-synapse-data-explorer) | Whole-cluster, irreversible, done through Fabric REST APIs; see the section below |
| Large message support (Allow large values, 1 MB to 32 MB per cell) | **Public preview** | 2026-12-17 | [Get data overview](https://learn.microsoft.com/fabric/real-time-intelligence/get-data-overview) | Not supported for shortcuts (external tables) or tables with query acceleration; the Fabric September 2026 summary lists it as "Large Messages support in Eventstream and Eventhouse (Preview)" |
| Skills for Fabric for Eventhouse and KQL databases | **Public preview** | 2026-12-17 | [Build AI agents for Real-Time Intelligence (preview)](https://learn.microsoft.com/fabric/real-time-intelligence/ai-agents-eventhouse) | Two skills, eventhouse-authoring-cli and eventhouse-consumption-cli, from an open-source repository |

**Corrections on 2026-12-17.** The Azure Monitor row on this page read "Public preview". The Learn article says the data collection rule destination retired on 2026-09-01, so the row now says retired and the replacement is listed separately. The CMK row read "Public preview per the Learn article title". The article title no longer has a preview marker, so Eventhouse CMK is listed as GA, and the preview stage that remains belongs to workspaces on BYOK capacities.

**Conflicts between sources.**
- Update policies on accelerated shortcuts: Learn's What's new page lists "Eventhouse update policies with accelerated shortcuts (Generally Available)" for July 2026, while the Fabric September 2026 feature summary has a heading "Update Policy on Accelerated Shortcuts in Eventhouse (Preview)". The query acceleration overview also still says update policies are not supported on accelerated shortcuts, while the update policy article allows an accelerated external table with a hot period of 100 years or more. This page keeps GA from What's new and flags the conflict; confirm in the portal.
- The Synapse migration article is stale in one place: its banner says Azure Synapse Data Explorer was to be retired on 2025-10-07, a date already past, and it keeps the preview label.
- The retirement article for Azure Monitor data collection rules still carries "(Preview)" in its title and "This feature is in public preview" in its first paragraph, next to the retirement notice. The notice wins here because the date has passed.
- Several rows say "No stage stated" because the article carries no label. The matrix records them as `ga` on that basis only; read it as an absence of a preview label, not a confirmed GA statement.


Hands-on walkthrough: [Eventhouse operations and security](../tutorials/capability-refresh/intelligence/03-eventhouse-operations-security/README.md) (created by the tutorial lanes).

## 🔐 Prerequisites and Permissions

- A workspace on a Fabric-enabled capacity and an Eventhouse with a KQL database.
- Database roles for management commands (admin or contributor-level for policies); contributors on the parent lakehouse or warehouse get contributor on its Eventhouse endpoint.
- For OAP, Private Link and CMK: a workspace admin and, for CMK and tenant-level networking, tenant or security administrators plus an Azure Key Vault you control.
- OAP and Private Link are workspace settings; CMK is configured through [Customer-managed keys for Fabric workspaces](https://learn.microsoft.com/fabric/security/workspace-customer-managed-keys).

## ⚙️ How It Works

```mermaid
flowchart LR
    subgraph Ingest["Ingestion"]
        ES["Eventstream"]
        AZS["Azure Storage events<br/>(preview)"]
        AMON["Mirror Azure Monitor<br/>(preview)"]
    end
    subgraph EH["Eventhouse"]
        RAW["Raw table"]
        UP["Update policy"]
        SC["Accelerated shortcut<br/>(reference data)"]
        CUR["Enriched table"]
    end
    LH["Lakehouse / warehouse<br/>Eventhouse endpoint"] --> EH
    ES --> RAW
    AZS --> RAW
    AMON -.->|OneLake shortcut| EH
    RAW --> UP
    SC --> UP
    UP --> CUR
```

An update policy runs a KQL query when data lands in a source table and writes the result to a target table. With accelerated shortcuts GA, that query can join to a OneLake shortcut that Fabric caches and indexes (query acceleration), giving governed ingestion-time enrichment from lakehouse reference data without copying it.

## 🛠️ Configuration Steps (Portal)

### Enrich at ingestion with an accelerated shortcut

1. In the KQL database choose **+ New** > **OneLake shortcut** and select the lakehouse reference table; keep **acceleration** enabled and set the cache period (days).
2. Organize tables, shortcuts, materialized views and functions with folders in the Eventhouse tree.
3. Create the target table and an update policy whose query joins the source table to the accelerated shortcut. Test the query manually before enabling the policy.

### Continuous ingestion from Azure Storage (preview)

1. In the KQL database select **Get data** > **Azure Storage**.
2. Choose a destination table, keep **Continuous ingestion** on, and connect to the storage account (a new connection creates `<storage_account_name>_eventstream`).
3. Optionally filter by folder path and file extension, and choose event types (BlobCreated by default; BlobRenamed optional). Preview the data and finish.

### Eventhouse endpoint for a lakehouse or warehouse

1. In the workspace or OneLake catalog open the more-options menu (**...**) on the lakehouse or warehouse and choose **Eventhouse endpoint** (or **Analyze data with** > **Eventhouse endpoint**).
2. The endpoint creates a read-only KQL database named `<name>_EventhouseEndpoint` with a OneLake shortcut per table. Shortcuts sync within seconds; the default cache period is 30 days (1 to 36,500 days).
3. Share by configuring permissions on both the source item and the endpoint.

### Secure the Eventhouse

1. **Outbound:** enable workspace outbound access protection, then add data connection rules for each external endpoint you need (for example Azure Event Hubs, storage accounts, another Azure Data Explorer cluster). Rules grant network access only; data permissions are separate.
2. **Inbound:** configure workspace-level Private Link and block public access. OAP and Private Link are complementary controls.
3. **Keys:** configure customer-managed keys for the workspace (Azure Key Vault). Revoking the key suspends the Eventhouse and deletes cached data until access returns. Eventhouse CMK is GA; CMK for workspaces on BYOK capacities is public preview.

## 🗓️ Capacity planner and minimum capacity schedule

Capacity planner mode (previously Always-on) keeps the eventhouse running and removes the OneLake cache storage charge. You set a default minimum capacity for the week and can override it in 60-minute blocks across a seven-day schedule. The schedule sets a floor only: autoscale still scales up above it, and nothing forces a scale-down while demand is high. A block with no minimum uses the default, and with no default the floor is 2 CUs (25 GB of premium storage). Changes take up to 30 minutes to apply, and when two settings cover the same block the higher minimum wins. A scheduled value above what the SKU allows shows a warning in the pane.

| Minimum CUs | SSD storage (GB) |
|---|---|
| 2 (default) | 25 |
| 8 | 200 |
| 16 | 3,500 to 4,000 |
| 48 | 10,500 to 12,000 |

The article lists more steps between these; custom values run at about 200 GB per CU. Source: [Schedule smart Eventhouse capacity control](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse-smart-capacity-control), read 2026-12-17.

## 🚚 Migrate Azure Synapse Data Explorer to Eventhouse (preview)

The migration moves every database of one Synapse Data Explorer cluster into a new eventhouse and redirects the cluster's query and ingestion endpoints to it, so existing clients keep working. You need the Owner role on the source cluster and Admin on the target workspace, and the cluster and the eventhouse must share a tenant and region. The steps are Fabric REST calls: validate, migrate, monitor, then check that the eventhouse is Running.

- The migration cannot be undone. The source cluster moves to a Migrated state and stays redirected for up to 90 days; update clients inside that window.
- During the run, the source serves queries but does not process new ingestion. Queued requests are processed afterward; streaming ingestion does not work in that period.
- Not migrated: purge, cluster-level policies, data connections, data export operations, follower and leader clusters, database pretty names, customer-managed keys, network-injected or private-endpoint clusters, and firewall rules. Remove or recreate each by hand as the article's table says.

Source: [Migrate from Azure Synapse Data Explorer to Fabric Eventhouse (preview)](https://learn.microsoft.com/fabric/real-time-intelligence/migrate-synapse-data-explorer), read 2026-12-17.

## 📦 Large messages (preview)

For data from an Eventstream or a local file, the Get data preview shows an **Allow large values** checkbox on `string` and `dynamic` columns. When on, a single cell can hold 1 MB to 32 MB, and the column gets the `BigObjectIndexed32` encoding policy, which indexes large values and uses more memory. Schema inference checks the first 1,000 records only, and AVRO, Parquet and TXT are not scanned, so tick the box yourself when you expect large values later in the data. Turning it on for an existing column affects new data only: older `string` values stay truncated at the 1 MB default and older `dynamic` values stay null. The article advises splitting a large payload into columns where the scenario allows, through the Eventstream processing editor or an update policy. It is not supported for shortcuts (external tables) or for tables with query acceleration.

Source: [Get data overview](https://learn.microsoft.com/fabric/real-time-intelligence/get-data-overview), read 2026-12-17.

## 🤖 Skills for Fabric (preview)

Learn's article on AI agents for Real-Time Intelligence lists two skills in the open-source Skills for Fabric repository for Eventhouse and KQL databases. The authoring skill runs KQL management commands (tables, ingestion, policies, functions, materialized views) from a CLI. The consumption skill runs KQL queries, schema discovery and time-series patterns. The same article covers the local and remote Eventhouse and Activator MCP servers. Source: [Build AI agents for Real-Time Intelligence (preview)](https://learn.microsoft.com/fabric/real-time-intelligence/ai-agents-eventhouse), read 2026-12-17.

## 🌊 Shortcuts, OneLake availability and hot windows

Database and OneLake shortcuts, query acceleration, OneLake availability and hot windows are on a separate page: [Eventhouse shortcuts and storage](eventhouse-shortcuts-and-storage.md).

## ⚠️ Limitations

- Accelerated shortcuts: up to 900 columns, delta tables assumed to have static advanced features (disable acceleration before changing column mapping or partitions), compressed Parquet files over 6 GB are not cached.
- Eventhouse endpoint: cannot be enabled from inside an open lakehouse; tables with unsupported Delta features (timestamp columns without timezone, V2 checkpoints, catalog-managed tables) are not created and an advisor banner lists them.
- OAP: Copilot, query against an Eventhouse in another workspace, and Eventstream push-mode ingestion are blocked; there is a short activation period after creating an Eventstream connection.
- Private Link: no T-SQL endpoint and no queued ingestion; Eventhouse as an Eventstream direct-ingestion destination is unsupported with Eventstream private links.
- CMK: minimum 16 virtual cores, may increase CU consumption, queries are not encrypted with CMK. Workspaces on a BYOK capacity are in public preview.

## 💰 Cost Considerations

- Accelerated shortcut data is charged on the OneLake Premium cache meter; indexing can add CU consumption.
- Continuous ingestion keeps an eventstream running, which can affect billing.
- The Eventhouse endpoint uses a limited portion of capacity for sync and caching.
- CMK can force a scale-out to at least 16 virtual cores.

## 🔗 Related Documents

- [Real-Time Intelligence](real-time-intelligence.md) -- core Eventhouse, Eventstream and dashboards
- [Eventstream connectors and processing](eventstream-connectors-and-processing.md) -- sources, processing and private networking
- [Eventhouse shortcuts and storage](eventhouse-shortcuts-and-storage.md) -- shortcuts, query acceleration, OneLake availability, hot windows
- [Eventhouse Entity Diagrams](eventhouse-entity-diagrams.md) -- lineage view of a KQL database
- [Eventhouse Vector Database](eventhouse-vector-database.md) -- vector search
- [OneLake Security](onelake-security.md) -- data access roles

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Classification**: Internal
> - **Verified**: 2026-12-17 against Microsoft Learn (rows dated 2026-12-04 in the table were not re-read)
