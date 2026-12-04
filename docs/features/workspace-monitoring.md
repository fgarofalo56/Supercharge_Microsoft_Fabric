---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Workspace Monitoring - Observability for Fabric Workloads
type: feature
---
# 📊 Workspace Monitoring - Observability for Fabric Workloads

<div align="center" markdown>

**Eventhouse-Backed Logs and Metrics for Supported Fabric Items, Plus OneLake Diagnostics**

![Category](https://img.shields.io/badge/Category-Monitoring-orange?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

!!! warning "Not available in GCC High"
    Workspace monitoring is **not supported** in Microsoft Fabric for US Government GCC High (as of December 2026; see [Microsoft Learn](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high)). It **is** available in Commercial Microsoft Fabric, including Commercial Fabric for eligible GCC customers (Azure public regions). See [Microsoft Fabric for US Government](fabric-us-government.md) for the environment comparison.

!!! note "Correction (2026-12-04)"
    Earlier versions of this page described workspace monitoring as Spark SQL system tables in a "Monitoring Lakehouse" with columns such as CU seconds per execution. That is not how the feature works and the tables and queries were removed. Workspace monitoring writes to an **Eventhouse (KQL database)** inside a **monitoring item**, and you query it with KQL.

## 🎯 Overview

Workspace monitoring collects logs and metrics from supported Fabric items in a workspace into an Eventhouse. Contributors can query the monitoring database with KQL, build Real-Time Dashboards or Power BI reports, and create alerts. **OneLake diagnostics** is a separate feature that records data-plane access events as JSON in a lakehouse.

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Workspace monitoring (monitoring item, Eventhouse logs, KQL) | **Public preview** | [What is workspace monitoring (preview)?](https://learn.microsoft.com/fabric/fundamentals/workspace-monitoring-overview) | Tenant setting for admins to turn on monitoring; workspace admin role; one monitoring item per workspace; same Azure region when sharing a destination; 30-day default retention; read-only database; consumes capacity; not in GCC High; logs can contain customer data |
| Item job event logs (`ItemJobEventLogs`) | **Public preview** (part of workspace monitoring) | [Item job event logs](https://learn.microsoft.com/fabric/fundamentals/item-job-event-logs) | Requires workspace monitoring |
| Eventhouse monitoring tables (capacity throttling, sub-optimal size, scale-out events) | **Public preview** (part of workspace monitoring) | [Monitor Eventhouse](https://learn.microsoft.com/fabric/real-time-intelligence/monitor-eventhouse) | Requires workspace monitoring |
| OneLake diagnostics | **GA** per [capability audit](../validation/fabric-capability-audit.md) (the full article carries no stage banner) | [OneLake diagnostics](https://learn.microsoft.com/fabric/onelake/onelake-diagnostics-overview) | See limitations below |
| Legacy workspace monitoring (single-Eventhouse model) | **Superseded** by the monitoring-item model | same overview article, "Legacy workspace monitoring" | Private links unsupported for legacy |

**Verified 2026-12-04.** Commercial documentation does not establish GCC or FedRAMP availability.

**Hands-on walkthrough:** [Monitoring and audit](../tutorials/capability-refresh/operations/05-monitoring-and-audit/README.md) (created by a later lane of this refresh; the link resolves once that tutorial lands).

---

## 🔐 Prerequisites and permissions

| Need | Minimum |
|---|---|
| Enable workspace monitoring | Workspace **admin**; the tenant setting that lets workspace admins turn on monitoring must be enabled by a Fabric admin |
| Query the monitoring database | Workspace **Contributor** or higher |
| Enable OneLake diagnostics | Workspace **admin** on the source workspace and **Contributor** on the destination lakehouse, which must be in the **same capacity** |
| Redact user identifiers in OneLake diagnostics | Tenant admin: disable **Include end-user identifiers in OneLake diagnostic logs** |

---

## 🏗️ How workspace monitoring works

You manage workspace monitoring through a **monitoring item**. The item holds an Eventhouse (or points to the Eventhouse of another monitoring item, which centralizes telemetry from several workspaces), plus an activator, the Operations Agent and related items you opt into. Data collection is off when the item is created, and nothing is backfilled.

```mermaid
flowchart LR
    W[Supported items<br/>in workspace] -->|logs and metrics| E[(Monitoring Eventhouse<br/>KQL database, read-only)]
    E --> Q[KQL queries / Queryset]
    E --> D[Real-Time Dashboard<br/>Power BI report]
    E --> A[Activator alerts]
    E --> O[Operations Agent investigation]
```

### Supported telemetry (from the official overview)

| Workload | Items |
|---|---|
| Databases | SQL database in Fabric |
| Data Engineering | GraphQL API |
| Data Factory | Copy job, Dataflow Gen2, Pipeline activity |
| Data Warehouse | Warehouse, SQL analytics endpoint, warehouse snapshot |
| Mirroring | Mirrored database |
| Power BI | Semantic models |
| Fabric IQ | Graph model |
| Real-Time hub | Job events, Event schema set |
| Real-Time Intelligence | Activator, Eventhouse (metrics, command, data operation, query, ingestion results, capacity throttling, sub-optimal size and scale-out logs), Eventstream, Map, KQL Queryset, Real-Time Dashboards |

Sample queries are in the [Fabric samples repository](https://github.com/microsoft/fabric-samples/tree/main/workspace-monitoring); dashboard templates are in the [fabric-toolbox repository](https://github.com/microsoft/fabric-toolbox/tree/main/monitoring/workspace-monitoring-dashboards).

---

## ⚙️ Configuration

### Enable workspace monitoring

1. Ask a Fabric admin to confirm the tenant setting allowing workspace admins to turn on monitoring is enabled (see [Tenant Settings Reference](tenant-settings-reference.md)).
2. In the workspace, open **Workspace settings** > **Monitoring** and select **Enable**. Review the optional capabilities (diagnostic data, telemetry, AI-powered investigation); all are on by default and can be deselected.
3. Choose whether data goes to the Eventhouse in this monitoring item or to another monitoring item. **This choice cannot be changed later.**
4. Save, then turn on collection.

Retention and caching are changed on the monitoring KQL database under **Manage** > **Data policies** (cache period must be less than or equal to retention).

**Rollback:** delete the monitoring item to stop collection and cost; the database is read-only so it cannot be edited in place. Recreating a deleted legacy monitoring database requires waiting about 15 minutes.

### Enable OneLake diagnostics

1. Create a lakehouse in the same capacity as the workspace.
2. Workspace settings > **OneLake** tab > turn on **Add diagnostic events to a lakehouse** and pick the lakehouse. Events begin to appear within about one hour.
3. Optional: set an **immutability period** on the workspace that holds the diagnostic lakehouse. It cannot be shortened or removed once applied; plan a cleanup job for files after the period ends.

Events land as JSON at `Files/DiagnosticLogs/OneLake/Workspaces/<WorkspaceId>/y=YYYY/m=MM/d=DD/h=HH/m=00/PT1H.json`.

**Rollback:** toggle **Add diagnostic events to a lakehouse** off, or use **Replace lakehouse** to redirect new events. Already captured events stay where they are. Changes are audited as `ModifyOneLakeDiagnosticSettings`.

---

## ⚠️ Limitations

| Area | Limitation |
|---|---|
| Monitoring item | One item per workspace; destination choice immutable; cross-workspace destination needs the same Azure region; a workspace holds at most 1,000 items and each source workspace adds a KQL database to the destination |
| Data | Read-only database; 30-day default retention; no backfill; tables appear after the item emits telemetry |
| Sensitivity | Logs can include customer-provided values (parameters, inputs, outputs). Restrict access and avoid secrets in item inputs |
| Private links | Supported for the new model; if enabling fails, disable the private link, enable monitoring, then re-enable the link |
| OneLake diagnostics | Moving the workspace to another capacity disables it; not compatible with workspace OAP across workspaces (use a lakehouse in the same workspace); destination lakehouse deletion disables diagnostics on pointing workspaces |
| Sovereign clouds | Not in GCC High |

---

## 💰 Cost considerations

Workspace monitoring consumes Fabric capacity (Eventhouse, KQL database and Eventstream consumption). Monitoring ingestion, Eventhouse queries and Real-Time Dashboards continue during capacity throttling, while Power BI reports and Activator alerts on the data respect the capacity state. OneLake diagnostics costs are comparable to Azure Storage diagnostics; immutability adds no charge but delays deletion so storage grows. Both can generate large logs in busy workspaces, so enable selectively.

---

## 📚 References

| Resource | URL |
|---|---|
| What is workspace monitoring (preview)? | https://learn.microsoft.com/fabric/fundamentals/workspace-monitoring-overview |
| Item job event logs | https://learn.microsoft.com/fabric/fundamentals/item-job-event-logs |
| Monitor Eventhouse | https://learn.microsoft.com/fabric/real-time-intelligence/monitor-eventhouse |
| OneLake diagnostics | https://learn.microsoft.com/fabric/onelake/onelake-diagnostics-overview |
| Capacity Metrics app | https://learn.microsoft.com/fabric/enterprise/metrics-app |

---

## 🔗 Related Documents

- [Fabric Unified Admin Monitoring](fabric-unified-admin-monitoring.md) -- tenant-wide monitoring, audit log and Monitor hub
- [Capacity Surge Protection and Billing](capacity-surge-and-billing.md) -- capacity-side monitoring
- [Tenant Settings Reference](tenant-settings-reference.md)
- [Network Isolation, OAP and Keys](network-isolation-oap-and-keys.md) -- OAP and private link interactions
- [Real-Time Intelligence](real-time-intelligence.md) -- Eventhouse background
- [Fabric IQ](fabric-iq.md)
- [Data Governance Deep Dive](../best-practices/data-governance-deep-dive.md)
- [SQL Audit Logs Compliance](../best-practices/sql-audit-logs-compliance.md)
- [Performance Best Practices](../best-practices/performance-parallelism.md)
- [Architecture](../architecture.md)
