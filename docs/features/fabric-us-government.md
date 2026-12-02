---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Microsoft Fabric for US Government (GCC, GCC High, DoD)
type: feature
---
# Microsoft Fabric for US Government (GCC, GCC High, DoD)

<div align="center" markdown>

**Which Fabric environment fits your government tenant, and what this repo's content means for each one**

![Category](https://img.shields.io/badge/Category-Government_Cloud-purple?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Current-success?style=for-the-badge)
![Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-02` | **Version:** 1.0.0

---

## Overview

As of December 2026, Microsoft Fabric is available to US government customers in two ways. Which one applies depends on your Microsoft 365 cloud:

- **GCC customers** can use the full commercial Fabric platform by signing a **Commercial Fabric for GCC** amendment. Fabric runs in the Microsoft commercial cloud, where it is FedRAMP High authorized. See [Commercial Fabric for GCC Customers](federated-fabric-gcc.md).
- **GCC High customers** use a dedicated Fabric environment in **US Gov Virginia and US Gov Texas**. It supports a defined list of workloads and several platform features are not available. FedRAMP High for GCC High is **currently under assessment** (all artifacts submitted), not yet authorized.
- **DoD (IL5/IL6) and IC / air-gapped** environments are **not announced** by either Microsoft Learn page.

!!! note "Source of truth"
    Everything on this page is taken from two Microsoft Learn articles, current as of December 2026: [Fabric for US Government GCC customers](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-medium) and [Fabric for US Government GCC High customers](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high). Feature lists change; re-check Learn before committing to a design. Items not listed on the GCC High page are not currently available.

---

## Environment Comparison

| | **Commercial** | **Commercial Fabric for GCC** | **GCC High** | **DoD / IC** |
|---|---|---|---|---|
| **Cloud** | Microsoft commercial | Microsoft **commercial** cloud (customer is a GCC organization) | Azure Government | Not announced |
| **Sign-in URL** | `app.fabric.microsoft.com` | `app.fabric.microsoft.com` (Fabric); `app.powerbigov.us` stays for Power BI in GCC | `app.high.powerbigov.us` | Not announced |
| **Fabric REST endpoint** | `api.fabric.microsoft.com` | `api.fabric.microsoft.com` (Power BI REST: `api.powerbi.com`) | `highapi.fabric.microsoft.us` (Power BI REST: `api.high.powerbigov.us`) | Not announced |
| **Regions** | All Fabric regions | Azure public regions (most government customers choose US regions); **not** Azure Government regions | US Gov Virginia, US Gov Texas only | Not announced |
| **Licensing / eligibility** | Standard | Signed amendment; GCC Pro/PPU map 1:1 to commercial at no extra charge | Government Community Cloud eligibility intake form; no free licences or trials; Power BI Pro required | Not announced |
| **Capacity** | F SKUs, trial available | F2 to F8192 bought separately in a commercial Azure subscription (PAYG or reservation) | Fabric capacity for non-Power BI workloads | Not announced |
| **FedRAMP status** | FedRAMP High authorized | FedRAMP High authorized (commercial service) | High: artifacts submitted, **under assessment** | Not announced |
| **CJIS / DFARS / CMMC** | Not in scope | Not designed to meet them; use GCC High | GCC High is the path for these requirements; confirm with your compliance team | Not announced |
| **Feature parity with public Fabric** | Full | Same as public Fabric, no reduction | Partial; see tables below | Not announced |

---

## Which Environment?

```mermaid
flowchart TD
    A(["Start: government Fabric workload"]) --> B{"Need CJIS, DFARS,<br/>CMMC or data residency<br/>in US Gov regions?"}
    B -->|Yes| C{"DoD IL5/IL6 or<br/>IC / air-gapped?"}
    C -->|Yes| D["Not announced<br/>by Microsoft Learn"]
    C -->|No| E["GCC High Fabric<br/>US Gov Virginia / Texas"]
    B -->|No| F{"Organization is<br/>M365 GCC?"}
    F -->|Yes| G{"Compliance team accepts<br/>commercial terms and<br/>data leaving GCC?"}
    G -->|Yes| H["Commercial Fabric for GCC<br/>sign the amendment"]
    G -->|No| E
    F -->|No| I["Standard commercial Fabric"]
```

!!! warning "The amendment changes your terms"
    Commercial Fabric for GCC is a commercial service under commercial Product Terms and Online Services terms. GCC commitments such as data residency and personnel screening do not apply, and data can leave the GCC environment. You make your own compliance determination. Details: [Commercial Fabric for GCC Customers](federated-fabric-gcc.md). A decision-focused view lives in [Choosing a Fabric Cloud Environment](../decisions/fabric-cloud-environment.md).

---

## GCC High: Available Workloads

| Area | Available items |
|------|-----------------|
| **Data Engineering** | Lakehouse, SQL analytics endpoint, notebook, Spark job definition, environment, lakehouse with schema, API for GraphQL, Spark connector for SQL DW |
| **Data Factory** | Pipeline, Dataflow Gen2, Copy job, VNet data gateway, on-premises gateway |
| **Data Science** | ML model, experiment |
| **Data Warehouse** | Warehouse, SQL analytics endpoint |
| **Developer experience** | Deployment pipelines, variable library |
| **Governance** | Sensitivity labels, share item |
| **Mirroring** | Mirrored Azure SQL Database only |
| **Fabric databases** | SQL database in Fabric |
| **Power BI** | Reports, dashboards, scorecards, semantic models, Direct Lake on SQL and on OneLake, paginated reports, org apps |
| **Real-Time Intelligence** | KQL queryset, Activator, eventhouse / KQL database, eventstream, Real-Time dashboard |

**Platform features**

- **OneLake** is the same as public Fabric, except shortcuts (see below).
- **Tenant-level Private Link** is supported.
- **Real-Time hub, OneLake security, and OneLake disaster recovery** are the same as public Fabric.
- **Copilot** is limited to Power BI (report pane summaries, ask data questions, narrative visual, email-subscription summaries, Desktop report authoring, measure descriptions, DAX query view) plus Dataflow Gen2.

### Not Supported or Partial in GCC High

| Capability | Status in GCC High |
|-----------|--------------------|
| Customer-managed keys (CMK) | Not supported |
| Outbound access protection | Not supported |
| Workspace identity | Not supported |
| Workspace monitoring | Not supported |
| Fabric IQ items (graph model, graph queryset, operations agent, ontology) | Not supported |
| Workspace-level Private Link | Not supported |
| User Data Functions | Not supported |
| Shortcuts | **Partial**: Azure Blob Storage and ADLS Gen2 only; external connectivity not supported |
| Copilot | **Partial**: Power BI and Dataflow Gen2 only |

!!! note "Anything not listed is unavailable"
    The GCC High article states that items it does not list are not currently available. Do not assume a workload is present because it exists in public Fabric.

---

## How This Repo's Tutorials and Features Map to GCC High

This repo targets public Fabric (F64). If you deploy it to GCC High, use this table to see which content applies as written. Commercial Fabric for GCC has no reduction in features, so everything in the repo applies there.

| Repo feature or topic | GCC High availability | Repo reference |
|-----------------------|-----------------------|----------------|
| Lakehouse, medallion notebooks (bronze/silver/gold) | Supported (lakehouse, lakehouse with schema, notebooks) | [Medallion deep dive](../best-practices/medallion-architecture-deep-dive.md) |
| Warehouse | Supported | [Lakehouse vs Warehouse vs SQL DB](../decisions/lakehouse-warehouse-sqldb.md) |
| Real-Time Intelligence (eventstream, eventhouse, KQL, Activator, Real-Time dashboard) | Supported | [Real-Time Intelligence](real-time-intelligence.md), [Data Activator](data-activator.md) |
| Direct Lake | Supported (on SQL and on OneLake) | [Direct Lake](direct-lake.md) |
| Pipelines, Dataflow Gen2, Copy job | Supported | [Dataflow Gen2](dataflow-gen2.md), [Copy Job CDC](copy-job-cdc.md) |
| Deployment pipelines, variable library | Supported | [Deployment pipelines](deployment-pipelines.md), [Variable libraries](variable-libraries.md) |
| SQL database in Fabric | Supported | [Fabric SQL Database](fabric-sql-database.md) |
| API for GraphQL | Supported | [API for GraphQL](api-for-graphql.md) |
| OneLake security | Supported (same as public) | [OneLake Security](onelake-security.md) |
| Tenant-level Private Link | Supported | [Network security](../best-practices/network-security.md) |
| Mirroring | **Azure SQL Database only** | [Mirroring](mirroring.md) |
| OneLake shortcuts | **ADLS Gen2 and Blob Storage only** (the S3, GCS and Dataverse shortcuts in the repo do not apply) | [Shortcuts to S3, GCS, Dataverse](onelake-shortcuts-s3-gcs-dataverse.md) |
| Copilot / AI configuration | **Partial**: Power BI and Dataflow Gen2 only | [AI Copilot configuration](ai-copilot-configuration.md) |
| Customer-managed keys | Not supported | [Customer-managed keys](../best-practices/customer-managed-keys.md) |
| Outbound access protection | Not supported | [Outbound access protection](../best-practices/outbound-access-protection.md) |
| Workspace identity | Not supported | [Identity and RBAC patterns](../best-practices/identity-rbac-patterns.md) |
| Workspace monitoring | Not supported | [Workspace monitoring](workspace-monitoring.md) |
| Fabric IQ (ontology, graph, operations agent) | Not supported | [Fabric IQ](fabric-iq.md), [Graph in Fabric](graph-in-fabric.md) |
| User Data Functions | Not supported | [User Data Functions](user-data-functions.md) |

!!! tip "Planning a GCC High deployment"
    Where a repo pattern depends on an unsupported capability, plan an alternative before you start (for example, service principals instead of workspace identity, and platform-level monitoring instead of workspace monitoring). Validate each alternative against your own compliance requirements.

---

## Related Pages

- [Commercial Fabric for GCC Customers](federated-fabric-gcc.md)
- [Choosing a Fabric Cloud Environment](../decisions/fabric-cloud-environment.md)
- [FedRAMP compliance](../compliance/fedramp.md)
- [Fabric for US Government GCC customers (Microsoft Learn)](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-medium)
- [Fabric for US Government GCC High customers (Microsoft Learn)](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high)
