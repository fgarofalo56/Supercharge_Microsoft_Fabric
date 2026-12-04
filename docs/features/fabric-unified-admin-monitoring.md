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

## 🎰 Casino implementation

!!! info "Illustrative design"
    Capacity names, workspace names, report names, user groups and thresholds are an example design for this POC. The monitoring surfaces (Capacity Metrics app, Monitor hub, audit log, admin monitoring workspace) and the audit operation names are documented. Nothing here is a Microsoft-prescribed casino pattern, and no table or column outside the documented ones is assumed.

### Scenario: protect the floor from the compliance batch

The casino estate runs two kinds of load on a single capacity: always-on floor dashboards and the Real-Time Intelligence telemetry that feed them, and the nightly Silver and Gold batch that builds the cash-transaction, CTR (above $10,000), SAR structuring ($8,000 to $9,900) and W-2G ($1,200 slots, $600 keno, $5,000 poker) tables. The administrator's question is whether the batch ever pushes the capacity into a state that slows the floor.

| Question | Surface | Where to look |
|---|---|---|
| Did the capacity throttle overnight? | Capacity Metrics app (default report) | **Health** and **Compute** pages (14-day view) |
| Which item consumed the peak? | Capacity Metrics app | **Timepoint** and **Timepoint item detail** pages for the spike |
| Did Spark background work drive it? | Capacity Metrics app | **On-demand Compute for Spark** and its detail page |
| Did the compliance pipeline fail or run late? | Monitor hub; workspace monitoring | Job runs in the Monitor hub; `ItemJobEventLogs` in [Workspace Monitoring](workspace-monitoring.md#casino-implementation) |
| Who exported or shared player reports? | Fabric audit log | Activities in the table below |
| Which gaming-domain workspaces hold which sensitivity labels? | Admin monitoring workspace | Govern report sensitivity-label coverage |

Run the investigation in this order: Health page to confirm whether throttling occurred, Timepoint to isolate the minute, Timepoint item detail to name the item, then job history to see what started it. The Capacity Metrics app has a 10 to 15 minute data lag, and capacity, workspace and item dimensions refresh at midnight, so a workspace created today can be missing from the item list until the next refresh.

### Alerting for capacity states (documented approach)

The Capacity Metrics app has no alerts. The documented route is the Real-Time hub capacity overview and capacity operation events with Activator. Build the rule on the capacity overview and operation events in the Real-Time hub and route it to the platform on-call group, not to compliance staff. Surge protection thresholds are read from capacity settings, not from the Metrics app visuals (see [Capacity Surge Protection and Billing](capacity-surge-and-billing.md)).

### Failure emails for the compliance chain

Compliance staff need to know when the batch fails, without needing capacity access. The free route covers failed **scheduled** runs:

1. Open **Monitor** > **Alerts** > **Schedule failure emails** > **+ Configure notifications**.
2. Select the pipeline or notebook item for the cash-transaction build.
3. Add the compliance on-call Entra group (groups and B2B guests are allowed; raw external email addresses are not) and **Save**.
4. Verify by reviewing the item's notification list; remove with **Remove notifications**.

Manual runs are not covered. For richer events such as Started and Succeeded, use Activator-based job alerts, which require workspace monitoring and consume capacity.

### Audit log detections (illustrative design)

The Fabric audit log records activities by operation name. These are documented operation names from the [Fabric operation list](https://learn.microsoft.com/fabric/admin/operation-list); the thresholds and groupings are examples.

| Detection idea | Operation names |
|---|---|
| Player-value report exported to a file | `ExportReport` |
| Player-value report shared | `ShareReport` |
| Sensitivity label lowered or removed on a compliance item | `SensitivityLabelChanged`, `SensitivityLabelRemoved` |
| OneLake data access roles changed on a gaming lakehouse | `CreateOrUpdateDataAccessRoles`, `UpdateArtifactRoles` |
| Workspace access or roles changed (admin API variants and UI access updates) | `AddWorkspaceRoleViaAdminApi`, `UpdateWorkspaceRoleViaAdminApi`, `DeleteWorkspaceRoleViaAdminApi`, `UpdateWorkspaceAccess` |
| IP firewall or inbound protection changed | `SetFolderFirewallRules`, `EnableWorkspaceInboundAccessProtection`, `DisableWorkspaceInboundAccessProtection` |
| Activity log itself exported in bulk | `ExportActivityEvents` |

Pull one day of `ExportReport` events with the Power BI Management cmdlet. The activity events API accepts one UTC day per request, events usually appear within 30 minutes and can lag up to 60, and the cmdlet handles continuation tokens. The caller must be a Fabric administrator.

```powershell
Connect-PowerBIServiceAccount

$day = '2026-12-03'
$events = Get-PowerBIActivityEvent `
    -StartDateTime "${day}T00:00:00" `
    -EndDateTime   "${day}T23:59:59" `
    -ActivityType  'ExportReport' | ConvertFrom-Json

$events | Group-Object UserId | Sort-Object Count -Descending |
    Select-Object Name, Count -First 20
```

Check the property names in your own output (`UserId`, `Activity`, `ReportName` and similar) before building a report on them; this snippet assumes the user identifier property is named `UserId`. Keep the result free of personal data by storing the principal's object ID or a hash, and restrict who can read the stored extract.

### Workspace and label inventory

The Govern report in the OneLake catalog, backed by the admin monitoring workspace, covers inventory, capacities, domains, workspaces, feature usage, activities, sharing, endorsement, sensitivity-label coverage and DLP activity. For the casino estate use it for three checks: every compliance workspace is on the expected capacity, every compliance item carries a sensitivity label, and sharing of compliance items stays within the compliance domain. The admin monitoring workspace is Pro-licensed by default; reassign it to a capacity if report viewers lack Pro licenses.

---

## 🏛️ Federal implementation

!!! info "Illustrative design"
    Agency capacities, workspace names and the control questions below are an example design. The monitoring surfaces and operation names are documented. Commercial documentation does not establish availability of these surfaces in GCC or GCC High, and monitoring evidence is not by itself a FedRAMP or FISMA authorization; see [Fabric for US Government](fabric-us-government.md).

### Scenario: per-agency visibility without a shared admin view

Five agencies (USDA, SBA, NOAA, EPA, DOI) each have a production workspace, and a smaller oversight workspace reports across them. The platform team needs tenant-wide visibility; each agency should see only its own operational data.

| Audience | What they use | Why it fits |
|---|---|---|
| Platform administrators | Capacity Metrics app, admin monitoring workspace, Purview audit log | Tenant-wide; requires admin roles |
| Agency data engineers | Monitor hub | Shows only items the user can view, so each agency sees its own jobs |
| Agency compliance leads | Schedule failure emails and shared Govern or audit extracts | Targeted notification without admin roles |
| Oversight analysts | Shared report from the admin monitoring workspace | Read access to one report instead of the workspace |

### Sharing admin monitoring data safely

The admin monitoring workspace is read-only, and the documentation warns that once access is given to the workspace or its underlying content, access **cannot be removed without reinitializing** the workspace. For agencies that rotate oversight staff, prefer sharing individual reports or semantic models by link or direct access, because sharing links **can** be modified like in any workspace. Reserve the workspace Viewer role for a small, stable group. Set up the workspace with an admin whose Fabric admin role is assigned directly (not via a group), and keep PIM active during the daily refresh window, or refreshes fail.

### Capacity attribution by agency (illustrative design)

Capacity Metrics gives compute by capacity, workspace and item. A defensible allocation model is:

1. One capacity per agency tier where the budget requires hard separation, otherwise one shared capacity with one workspace per agency.
2. Monthly, export the workspace-level compute from the Capacity Metrics app for each agency workspace and attach the numbers to the allocation record.
3. For an agency billed on usage, use the on-demand and billing guidance in [Capacity Surge Protection and Billing](capacity-surge-and-billing.md) rather than job duration; job duration from workspace monitoring is only a trend indicator.

A shared-capacity model needs surge protection settings reviewed by the capacity admin so one agency's job cannot starve the others; that is a capacity setting, not a Metrics app feature.

### Control evidence map (illustrative design)

This table maps common review questions to the documented surface that can answer them. It does not map to specific NIST 800-53 control numbers, because that mapping is an assessor's decision.

| Review question | Surface | Operation or report |
|---|---|---|
| Who changed agency workspace access or roles? | Fabric audit log | `AddWorkspaceRoleViaAdminApi`, `UpdateWorkspaceRoleViaAdminApi`, `DeleteWorkspaceRoleViaAdminApi`, `UpdateWorkspaceAccess` |
| Who changed OneLake data access roles? | Fabric audit log | `CreateOrUpdateDataAccessRoles`, `UpdateArtifactRoles` |
| Who changed network restrictions? | Fabric audit log | `SetFolderFirewallRules`, `EnableWorkspaceInboundAccessProtection`, `DisableWorkspaceInboundAccessProtection`, `UpdateWorkspaceOutboundConnections` |
| Was workspace CMK encryption applied? | Fabric audit log | `ApplyWorkspaceEncryption` |
| Which workspaces have labeled content? | Admin monitoring workspace | Govern report, sensitivity-label coverage |
| Who read agency data in OneLake? | OneLake diagnostics | Events in the diagnostics lakehouse; the operation list notes the audit log is not a complete source for OneLake data-plane activity |
| Did agency jobs run as scheduled? | Workspace monitoring | `ItemJobEventLogs`; see [Workspace Monitoring](workspace-monitoring.md#federal-implementation) |

Pull a day of workspace-role changes for agency review with the same cmdlet pattern as the casino example, using `-ActivityType 'UpdateWorkspaceAccess'` or one of the role operations, and store the extract in a lakehouse with restricted access. Record the retention period you apply; the tools do not impose one.

### Reviewing the review pipeline (illustrative design)

Audit extracts are themselves sensitive. Treat the job that exports them like any federal pipeline: run it under a service principal or workspace identity, put its schedule failure emails on the platform on-call group, and record the `ExportActivityEvents` activity it generates so that bulk exports of the log appear in the log.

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
