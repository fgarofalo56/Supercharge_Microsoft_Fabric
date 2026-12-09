---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Eventhouse Ingestion, Enrichment and Security
type: feature
---
# 🔒 Eventhouse Ingestion, Enrichment and Security

<div align="center" markdown>

**Update Policies on Accelerated Shortcuts, Continuous Storage Ingestion, Azure Monitor Data, the Lakehouse and Warehouse Endpoint, and Network and Key Controls**

![Category](https://img.shields.io/badge/Category-Real_Time_Intelligence-orange?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

This page covers the Eventhouse capabilities that sit around the core KQL database: how data gets in and is enriched (update policies, continuous ingestion from Azure Storage, Azure Monitor data), how lakehouse and warehouse data is exposed through an Eventhouse endpoint, and how the Eventhouse is secured (outbound access protection, Private Link, customer-managed keys). For the core engine see [Real-Time Intelligence](real-time-intelligence.md); for vectors see [Eventhouse Vector Database](eventhouse-vector-database.md).

## ✅ Availability and Verification (2026-12-04)

> The page's **Status** badge describes authoring progress only. Stage labels below come from Microsoft Learn, verified **2026-12-04**. Commercial documentation does not establish GCC, GCC High or FedRAMP availability; region and cloud parity must be confirmed per capability.

| Capability | Stage | Official source | Restrictions |
|---|---|---|---|
| Update policies with accelerated shortcuts; folders in the Eventhouse tree | **GA** (July 2026) | [Manage and monitor a KQL database table](https://learn.microsoft.com/fabric/real-time-intelligence/manage-monitor-table) | Accelerated shortcut limits (900 columns, delta features must be static); charged on the OneLake Premium cache meter |
| Continuous ingestion from Azure Storage (BlobCreated, BlobRenamed) | Public preview | [Get data from Azure Storage](https://learn.microsoft.com/fabric/real-time-intelligence/get-data-azure-storage) | Creates a `<storage_account>_eventstream`; do not delete it; can affect billing |
| Azure Monitor to Fabric Eventhouse (mirrored Azure Monitor shortcut) | Public preview | [Mirror Azure Monitor tutorial](https://learn.microsoft.com/fabric/mirroring/catalog-mirroring/azure-monitor-tutorial) | Needs Azure Monitor tenant resources; assessment-only demo |
| Eventhouse endpoint for lakehouse and warehouse | **GA** (no preview banner; the article states no stage explicitly) | [Eventhouse endpoint](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse-as-endpoint) | Read-only; source tables must be Delta without unsupported features |
| Workspace outbound access protection (OAP) for Eventhouse | **GA** | [OAP for Eventhouse](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-eventhouse) | Allow-list by data connection rule; Copilot not supported when OAP is on |
| Workspace-level Private Link for Eventhouse | **GA** (Eventhouse is listed without a preview label) | [Workspace-level private link scenarios](https://learn.microsoft.com/fabric/security/security-workspace-level-private-links-support) | No T-SQL (TDS) endpoint, no queued ingestion, no consuming events from Eventstreams in the same configuration |
| Customer-managed keys (CMK) for Eventhouse | **Public preview per the Learn article title** (What's new lists GA in September 2026) | [Data encryption in Fabric Eventhouse](https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse-encryption) | Minimum 16 CU Eventhouse; queries are not encrypted with CMK |

**Discrepancy (2026-12-04):** the research matrix and What's new describe Eventhouse OAP, workspace Private Link and CMK as GA (September 2026). The CMK article is still titled "(Preview)". This page follows the specific article for CMK and the OAP article ("generally available") for OAP. Verify the stage in the portal before relying on CMK for compliance.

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
        AMON["Azure Monitor<br/>(preview)"]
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
3. **Keys:** configure customer-managed keys for the workspace (Azure Key Vault). Revoking the key suspends the Eventhouse and deletes cached data until access returns.

## ⚠️ Limitations

- Accelerated shortcuts: up to 900 columns, delta tables assumed to have static advanced features (disable acceleration before changing column mapping or partitions), compressed Parquet files over 6 GB are not cached.
- Eventhouse endpoint: cannot be enabled from inside an open lakehouse; tables with unsupported Delta features (timestamp columns without timezone, V2 checkpoints, catalog-managed tables) are not created and an advisor banner lists them.
- OAP: Copilot, query against an Eventhouse in another workspace, and Eventstream push-mode ingestion are blocked; there is a short activation period after creating an Eventstream connection.
- Private Link: no T-SQL endpoint and no queued ingestion; Eventhouse as an Eventstream direct-ingestion destination is unsupported with Eventstream private links.
- CMK: minimum 16 CU, may increase CU consumption, queries are not encrypted with CMK.

## 💰 Cost Considerations

- Accelerated shortcut data is charged on the OneLake Premium cache meter; indexing can add CU consumption.
- Continuous ingestion keeps an eventstream running, which can affect billing.
- The Eventhouse endpoint uses a limited portion of capacity for sync and caching.
- CMK can force a scale-out to at least 16 virtual cores.

## 🔗 Related Documents

- [Real-Time Intelligence](real-time-intelligence.md) -- core Eventhouse, Eventstream and dashboards
- [Eventstream connectors and processing](eventstream-connectors-and-processing.md) -- sources, processing and private networking
- [Eventhouse Entity Diagrams](eventhouse-entity-diagrams.md) -- lineage view of a KQL database
- [Eventhouse Vector Database](eventhouse-vector-database.md) -- vector search
- [OneLake Security](onelake-security.md) -- data access roles

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
