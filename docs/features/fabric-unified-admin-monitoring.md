---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Fabric Unified Admin Monitoring (FUAM) - Tenant-Wide Observability
type: feature
---
# 📊 Fabric Unified Admin Monitoring (FUAM) - Tenant-Wide Observability

<div align="center" markdown>

**Tenant-Wide Admin Monitoring: Capacity Metrics App, Admin Monitoring Workspace, Monitor Hub, Audit Log and the FUAM Accelerator**

![Category](https://img.shields.io/badge/Category-Administration-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

!!! note "Correction (2026-12-04)"
    Earlier versions of this page described FUAM as a tenant setting that auto-provisions an "AdminMonitoring" lakehouse with tables such as `capacity_operations`, and labelled the Capacity Metrics app a "deprecated path". Neither is supported by official documentation and both were removed. The Capacity Metrics app is the current official capacity monitoring tool (its Sep 2026 enhancements are GA). **FUAM** is a Microsoft open-source monitoring accelerator you deploy yourself; it is not a built-in feature.

## 🎯 Overview

Administrators have several complementary tenant-level monitoring surfaces. This page maps each to its purpose, stage and prerequisites so you pick the right one.

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Capacity Metrics app (default report, v3.0, incl. Sep 2026 enhancements) | **GA** | [What is the Capacity Metrics app?](https://learn.microsoft.com/fabric/enterprise/metrics-app) | Capacity admin; installed from AppSource; 14-day compute view; no alerts (use capacity events); semantic model not supported for reuse; not supported on workspaces with workspace-level private links |
| Capacity Metrics app preview report (redesigned Health, Compute, Workspace Detail, Storage) | **Public preview** | same article, "Fabric Capacity Metrics app preview report" | Shown beside the default report in app v3.0; default report stays the default |
| Admin monitoring workspace (Govern report, usage semantic models) | **Public preview** (article title carries "(preview)") | [What is the admin monitoring workspace? (preview)](https://learn.microsoft.com/fabric/admin/monitoring-workspace) | Fabric admin role assigned directly (not through a group); read-only; private links unsupported; GDAP unsupported |
| Monitor hub (job runs, applications, capacity and cost, agents, alerts) | **Public preview** | [What is the Monitor hub?](https://learn.microsoft.com/fabric/admin/monitoring-hub) | Any user, limited to items they can view |
| Monitor hub job alerts and failure notifications | **Public preview** | [Set up job alerts in the Monitor hub (preview)](https://learn.microsoft.com/fabric/admin/monitoring-hub-alerts) | Activator-based alerts need workspace monitoring (preview) and a region where it is available; semantic models not yet supported on Schedule failures |
| Fabric Observability Insights (Operations Agent investigating failures) | **Public preview** | [Workspace monitoring overview](https://learn.microsoft.com/fabric/fundamentals/workspace-monitoring-overview) | Part of the workspace monitoring monitoring item; operations agent licensing and region apply; see [Workspace Monitoring](workspace-monitoring.md) |
| Fabric audit log (Purview unified audit) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Audit log activities](https://learn.microsoft.com/purview/audit-log-activities) | Purview audit must be enabled; Fabric activities include `ApplyWorkspaceEncryption`, `CreatedWorkspaceRelation`, `GitSwitchedBranch` |
| FUAM (Fabric Unified Admin Monitoring) accelerator | **Community/open-source solution, not a Fabric feature; no stage applies** | [fabric-toolbox: FUAM](https://github.com/microsoft/fabric-toolbox/tree/main/monitoring/fabric-unified-admin-monitoring) | You deploy and maintain it; consult its repository for current requirements |

**Verified 2026-12-04.** The audit-log row relies on the matrix entry and the activity names it records; confirm operation names in the official activity list before building detections. Commercial documentation does not establish GCC or FedRAMP availability.

**Hands-on walkthroughs:** [Monitoring and audit](../tutorials/capability-refresh/operations/05-monitoring-and-audit/README.md) and [Capacity, surge and cost](../tutorials/capability-refresh/operations/01-capacity-surge-cost/README.md) (created by later lanes of this refresh; links resolve once those tutorials land).

---

## 🔐 Prerequisites and permissions

| Surface | Minimum permission |
|---|---|
| Capacity Metrics app | Capacity admin installs and configures it; others need the report shared with them |
| Admin monitoring workspace | **Fabric administrator** role assigned directly. First open of **Workspaces > Admin monitoring** triggers installation (minutes); first refresh starts about five minutes later; models then refresh daily |
| Monitor hub schedule failure emails | **Contributor** in the workspace or **Write** on the item |
| Monitor hub Activator-based alerts | Workspace **Owner** or **Contributor**, plus workspace monitoring enabled |
| Audit log | Purview audit enabled and an audit role in Purview |

---

## 🏗️ How the surfaces fit together

```mermaid
flowchart TD
    Q[What do I need to see?] --> A{Capacity health, CU use, throttling?}
    A -- yes --> CM[Capacity Metrics app<br/>GA default report]
    A -- no --> B{Tenant inventory, sharing, labels, DLP?}
    B -- yes --> AW[Admin monitoring workspace<br/>and OneLake catalog Govern report]
    B -- no --> C{Job run health and failures?}
    C -- yes --> MH[Monitor hub and job alerts]
    C -- no --> D{Who did what?}
    D -- yes --> AL[Purview audit log]
    D -- no --> WM[Workspace monitoring<br/>item-level logs]
```

### Capacity Metrics app

Default report pages: Health, Compute (14-day view), On-demand Compute, Storage (30 days), Timepoint, Timepoint summary, Timepoint item detail, On-demand Compute for Spark and its detail page. Usage data usually appears 10 to 15 minutes after activity; capacity, workspace and item dimensions refresh at midnight. The app does not provide alerts; use Real-Time hub capacity overview and operation events with Activator. Threshold lines on throttling visuals do not reflect surge protection settings; read those from capacity settings (see [Capacity Surge Protection and Billing](capacity-surge-and-billing.md)).

### Admin monitoring workspace

Hosts the Govern report data (inventory, capacities, domains, workspaces, feature usage, activities, sharing, endorsement, sensitivity label coverage, DLP activity) and the read-only semantic models you can connect to for custom reports. See [OneLake Catalog](onelake-catalog.md) for the Govern experience.

**Reinitialize / rollback:** access given to the workspace cannot be removed without reinitializing it. The official procedure calls the Power BI admin workspace delete API for the admin monitoring workspace ID and then reopens **Admin monitoring** to reinstall. This is destructive to shared access; capture who has access first.

### Monitor hub

The unified pane for job runs, applications, capacity and cost, agents and alerts. For alerts, choose between free email notifications for failed **scheduled** jobs and paid Activator-based rules (more events such as Started and Succeeded, richer actions).

Configure schedule failure emails: **Monitor** > **Alerts** > **Schedule failure emails** > **+ Configure notifications** > select the item > recipients (Entra users or groups, including B2B guests; no raw external email addresses) > **Save**. Roll back with **Remove notifications** on the item.

---

## ⚠️ Limitations

| Area | Limitation |
|---|---|
| Capacity Metrics app | No alerts; semantic model not supported for reuse; data latency of 10 to 15 minutes; new capacities or workspaces appear after the next refresh; workspace-level private links unsupported on the app workspace |
| Admin monitoring workspace | Private links unsupported; admin role must be direct; PIM must be active at refresh time; read-only; models not usable with Fabric data agents |
| Monitor hub alerts | Failure notifications cover scheduled runs only, not manual runs |
| FUAM | Not covered by Microsoft Learn; support and maintenance come from the repository |

---

## 💰 Cost considerations

The Capacity Metrics app and failure emails are free to use; the admin monitoring workspace is Pro-licensed by default, so viewers need Pro unless you reassign it to a capacity (OneLake catalog > Govern > Workspaces > Actions > Reassign workspace). Activator-based alerts and workspace monitoring consume capacity.

---

## 📚 References

| Resource | URL |
|---|---|
| Capacity Metrics app | https://learn.microsoft.com/fabric/enterprise/metrics-app |
| Admin monitoring workspace | https://learn.microsoft.com/fabric/admin/monitoring-workspace |
| Monitor hub | https://learn.microsoft.com/fabric/admin/monitoring-hub |
| Monitor hub job alerts | https://learn.microsoft.com/fabric/admin/monitoring-hub-alerts |
| Audit log activities | https://learn.microsoft.com/purview/audit-log-activities |
| Workspace monitoring | https://learn.microsoft.com/fabric/fundamentals/workspace-monitoring-overview |

---

## 🔗 Related Documents

- [Workspace Monitoring](workspace-monitoring.md) -- item-level logs and OneLake diagnostics
- [Capacity Surge Protection and Billing](capacity-surge-and-billing.md) -- surge protection, on-demand billing, chargeback
- [OneLake Catalog](onelake-catalog.md) -- Govern experience
- [Tenant Settings Reference](tenant-settings-reference.md)
- [Fabric REST APIs](fabric-rest-apis.md)
- [Capacity Planning and Cost Optimization](../best-practices/capacity-planning-cost-optimization.md)
- [Monitoring and Observability](../best-practices/monitoring-observability.md)
