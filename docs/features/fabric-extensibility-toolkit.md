---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Extensibility Toolkit — Build Custom Workloads on Fabric
type: feature
---
# 🧩 Fabric Extensibility Toolkit — Build Custom Workloads on Fabric

<div align="center" markdown>

**Embed Your Own Items, Editors, and Experiences Natively in the Fabric Portal**

![Category](https://img.shields.io/badge/Category-Development_%26_Integration-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-21` | **Version:** 2.0.1

---

## 🎯 Overview

The **Microsoft Fabric Extensibility Toolkit** (generally available since March 2026, see the table below) lets partners and enterprises build **custom workloads** that run natively inside the Fabric portal. A workload can define new item types — with their own creation flow, editor UI, job execution, and OneLake integration — that appear alongside Lakehouses, Warehouses, and Pipelines as first-class Fabric citizens.

Where the REST APIs let you *automate* Fabric from the outside, the Extensibility Toolkit lets you *extend* Fabric from the inside: your application's frontend is embedded in a sandboxed `<iframe>` in the portal, wired into Fabric's item lifecycle, security, and governance through the Workload Client SDK.

### Availability (re-read 2026-12-21)

!!! info "Generally available: stage from the Fabric March 2026 feature summary (settled 2026-12-21)"
    **Settled 2026-12-21 (#253).** The body of the [Fabric March 2026 feature summary](https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-march-2026-feature-summary/5172245) says, under "Extensibility (Generally Available)", that after six months in preview partners and customers can build, validate and publish custom Fabric workloads to production with full Microsoft support, and that the core capabilities (OneLake storage, item lifecycle, Entra token acquisition, Workload Hub publishing) are stable and supported. The Learn overview (last updated 2026-04-30) still states no stage, and no release tracker entry names the toolkit. When Learn states no stage, the capability matrix takes the stage from the monthly post, so the toolkit is GA. CI/CD and remote support for the toolkit are preview in the same post.

    **Earlier reading.** The [overview](https://learn.microsoft.com/fabric/extensibility-toolkit/extensibility-toolkit-overview) carries no release-stage statement for the toolkit itself; it calls the toolkit "the modern evolution of the Workload Development Kit". Earlier versions of this page said "GA March 2026"; no official text supports that, so it was removed. The tenant setting *Workspace admins can add and remove additional workloads (preview)* is labelled preview, while the capacity-level setting carries no label, and workload publishing offers preview and GA stages through the Workload Hub form.

    On 2026-12-17 only the post's headings had been compared, so the toolkit stayed unconfirmed until the body was read. The tenant setting *Workspace admins can add and remove additional workloads (preview)* belongs to a separate capability (workspace-level workload assignment, in the table below). Matrix row `ops-extensibility-toolkit`.

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Fabric Extensibility Toolkit (custom workloads; evolution of the Workload Development Kit) | **GA** (Fabric March 2026 feature summary; Learn states no stage); CI/CD and remote support are preview | [Overview](https://learn.microsoft.com/fabric/extensibility-toolkit/extensibility-toolkit-overview) | Not supported in Power BI Pro capacities; blocked under tenant or workspace Private Link per [capability audit](../validation/fabric-capability-audit.md); you host the workload |
| Workload Hub (tenant, capacity and workspace availability of partner workloads) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [How to consume workloads](https://learn.microsoft.com/fabric/extensibility-toolkit/consume-workloads) | Admin controls availability; individual workloads carry their own preview or GA flags |
| Workload Hub: workspace-level workload assignment | **Public preview** | [Tenant settings for additional workloads](https://learn.microsoft.com/fabric/admin/service-admin-portal-additional-workloads) | Tenant setting *Workspace admins can add and remove additional workloads (preview)*; capacity and tenant assignment carry no preview label; user data and tokens (including name and email) go to the publisher; sensitivity labels and protection (including encryption) are not applied to workload items |

**Verified 2026-12-04.** Workload Hub GA relies on the capability matrix; the other rows were verified against the fetched articles. Commercial documentation does not establish GCC or FedRAMP availability.

**Hands-on walkthrough:** [Extensibility and UDF](../tutorials/capability-refresh/operations/07-extensibility-and-udf/README.md) (created by a later lane of this refresh; the link resolves once that tutorial lands).

### Consuming workloads (Workload Hub)

| Level | Who | Steps |
|---|---|---|
| Tenant | Tenant admin | Workload Hub > select workload > **Add to Tenant** > review permissions > confirm |
| Capacity | Capacity admin | Workload Hub > **Add to Capacity** > choose capacities (workload is then available in workspaces on those capacities) |
| Workspace | Workspace admin (needs the preview tenant setting) | Workload Hub from the workspace > **Add to Workspace** |

Unvalidated workloads additionally need the tenant setting *Users can see and work with additional workloads not validated by Microsoft*, and the first user (or a tenant admin on behalf of the organization) must consent to the workload's Entra application. **Rollback:** deactivate the workload under **OneLake catalog > Govern > Configurations > Workloads** (the active version cannot be deleted until deactivated), or clear all capacities under **Manage capacities**. Existing items keep working when the add/remove settings are turned off.

### When to Use the Extensibility Toolkit

| Scenario | Fit |
|----------|-----|
| **Data application** — combine Fabric and non-Fabric capabilities into one complete app | ✅ Core scenario |
| **Data store** — manage and store data with custom query/write APIs (like Lakehouse or Cosmos DB) | ✅ Core scenario |
| **Data visualization** — apps built on Fabric data items (custom reports, dashboards) | ✅ Core scenario |
| **Fabric customization** — provision preconfigured workspaces, add admin functionality | ✅ Core scenario |
| Pure automation of existing items (create/refresh/deploy) | ❌ Use [REST APIs](fabric-rest-apis.md) instead |

### Out-of-the-Box Samples

The [Extensibility Samples](https://aka.ms/fabric-extensibility-toolkit-samples) repo provides item types you can use directly or adapt:

1. **Package Installer** — installs predefined packages (items, data, job schedules) into new or existing workspaces
2. **OneLake Editor** — opens and visualizes OneLake data for Fabric items, including items created via the toolkit

---

## 🏗️ Architecture

```mermaid
flowchart TB
    subgraph Portal["🌐 Fabric Portal"]
        IFRAME["🖼️ Sandboxed iframe<br/>ISV-hosted React app<br/>Workload Client SDK (npm)"]
        RIBBON["🎀 Fluent UI Ribbon<br/>Matches Fabric look & feel"]
        IFRAME --- RIBBON
    end

    subgraph Backend["⚙️ ISV Backend"]
        API["Workload Backend API<br/>Item CRUD · Job execution"]
        STORE["(Your data store / logic)"]
        API --- STORE
    end

    subgraph Fabric["☁️ Fabric Platform"]
        ONELAKE["OneLake"]
        AUTH["Entra ID AuthN/AuthZ"]
        JOBS["Fabric Job Scheduler"]
        GOV["Governance · Lineage · Purview"]
    end

    IFRAME <-->|"Client SDK calls"| Fabric
    IFRAME <-->|"HTTPS"| API
    API <-->|"Fabric REST APIs"| Fabric

    style IFRAME fill:#2E86C1,stroke:#1B4F72,color:#fff
    style API fill:#6C3483,stroke:#4A235A,color:#fff
    style ONELAKE fill:#148F77,stroke:#0B5345,color:#fff
```

### Components

| Component | Role |
|-----------|------|
| **Workload manifest** | Declares the workload, its item types, and their capabilities to Fabric |
| **Frontend (React)** | Your item editor UI, hosted by you, embedded via sandboxed iframe |
| **Workload Client SDK** | npm package providing bootstrap, APIs, and interfaces to operate as a micro-frontend in the portal |
| **Backend API** | Implements item lifecycle (create/read/update/delete), job execution, and data plane operations |
| **Developer mode** | Fabric developer mode lets you observe changes in real time while iterating |

---

## 🚀 Getting Started

### 1. Start from the Starter-Kit

Use the official [Starter-Kit](https://aka.ms/fabric-extensibility-starter-kit) (local and cloud development are supported) and the [Extensibility Samples](https://aka.ms/fabric-extensibility-toolkit-samples). Earlier versions of this page pointed to the Workload Development Kit sample repository, which is the predecessor.

### 2. Define Your Item Type

Entry points, capabilities and permissions are declared in the workload **manifest**. The workload name must have the form `[Publisher].[Workload]` (for example `Contoso.SalesInsights`; the workload part is at most 32 characters). See the official [manifest overview](https://learn.microsoft.com/fabric/extensibility-toolkit/manifest-overview) for the schema; the earlier inline JSON example on this page was not taken from the documentation and was removed.

### 3. Implement the Backend

Your backend implements the workload API contract — item CRUD, job execution callbacks, and (optionally) OneLake read/write via the Fabric REST APIs with the user's delegated Entra token.

### 4. Test in Developer Mode

Enable the development tenant setting (*Workspace admins can develop partner workloads*), connect your local DevGateway, and iterate. While DevGateway is connected, the developer workload takes precedence over the activated tenant workload for registered workspaces.

---

## 🎰 POC Relevance — CSA-in-a-Box

The Extensibility Toolkit is the delivery vehicle for productizing POC accelerators:

| POC Asset | As a Workload |
|-----------|---------------|
| 58 tutorials + medallion notebooks | **Package Installer** pattern — one-click install of a preconfigured casino analytics workspace (items, sample data, job schedules) |
| Compliance rules (CTR/SAR/W-2G) | Custom **Compliance Rule Pack** item with its own editor and validation job |
| OneLake sample data browser | Adapt the **OneLake Editor** sample for guided demo data exploration |

This turns the POC from "a repo you clone" into "a workload you install" — the CSA-in-a-Box pattern.

---

## 🔒 Security & Governance

- **Entra ID throughout** — user identity flows from portal → iframe → your backend via token exchange; no separate auth silo
- **Sandboxed iframe** — the frontend is isolated; all Fabric interaction goes through the SDK's audited surface
- **Workspace roles apply** — your items honor the same Admin/Member/Contributor/Viewer model as native items
- **Lineage & Purview** — items created through the toolkit participate in workspace lineage and can be scanned like native items

---

## ⚠️ Considerations

| Consideration | Detail |
|---------------|--------|
| **You host the frontend** | The web app runs on your infrastructure — plan for availability, TLS, and scaling |
| **Backend contract** | Job execution and item lifecycle callbacks must meet Fabric's reliability expectations |
| **Tenant opt-in** | Admins control which workloads are available. Publishing to other tenants goes through **OneLake catalog > Govern > Configurations > Workloads** (up to 20 selected tenant IDs for testing before broader distribution; the Workload Name is permanently reserved once confirmed) |
| **Not for automation** | If you only need to script existing item types, use the [REST APIs](fabric-rest-apis.md) or [fabric-cicd](../best-practices/fabric-cicd-deployment.md) |

---

## 🔗 Related Documents

- [Fabric REST APIs](fabric-rest-apis.md) — Automate existing Fabric resources programmatically
- [Fabric MCP](fabric-mcp.md) — Model Context Protocol integration for AI agents
- [Git Integration](git-integration.md) — Source control for Fabric items
- [Fabric CI/CD Deployment](../best-practices/fabric-cicd-deployment.md) — Deploy Fabric items via CI/CD
- [Tenant Settings Reference](tenant-settings-reference.md) — Additional workloads settings
- [Network Isolation, OAP and Keys](network-isolation-oap-and-keys.md) — Workloads are blocked under Private Link
- [Multi-Tenant Workspace Architecture](../best-practices/multi-tenant-workspace-architecture.md) — Workspace patterns for ISV scenarios

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Platform Engineering, Partner Solutions
> - **Classification**: Internal
> - **Next Review**: 2026-11-22
