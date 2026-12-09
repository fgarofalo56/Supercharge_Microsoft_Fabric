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

## 🧪 Documented tables used in this page

KQL below uses only tables and columns from the official articles. Workspace monitoring tables appear when the source items emit telemetry, so a table can be missing until it has data. If `ItemJobEventLogs` is missing from an Eventhouse created before the feature existed, turn **Log workspace activity** off and on again in the workspace **Monitoring** settings, as the item job event logs article describes.

| Table | Source | Columns used here | Official source |
|---|---|---|---|
| `ItemJobEventLogs` | Job results for pipelines, notebooks, lakehouse operations, copy jobs, Dataflow Gen2 and others | `Timestamp`, `ItemId`, `ItemKind`, `ItemName`, `WorkspaceId`, `WorkspaceName`, `CapacityId`, `DurationMs`, `ExecutingPrincipalId`, `ExecutingPrincipalType`, `JobInstanceId`, `JobInvokeType`, `JobType`, `JobStatus`, `JobScheduleTime`, `JobStartTime`, `JobEndTime` | [Item job event logs](https://learn.microsoft.com/fabric/fundamentals/item-job-event-logs) |
| `EventhouseQueryLogs` | Queries run against Eventhouse databases | `Timestamp`, `DatabaseName`, `DurationMs`, `FailureReason`, `ScannedRowsCount`, `SourceApplication`, `Status`, `OperationId`, `QueryText` | [Query logs](https://learn.microsoft.com/fabric/real-time-intelligence/monitor-logs-query) |
| `EventhouseDataOperationsLogs` | Batch ingestion, update policies, materialized views | `Timestamp`, `DatabaseName`, `TableName`, `DataOperationKind`, `DurationMs`, `TotalRowsCount`, `OriginalSizeInBytes` | [Data operation logs](https://learn.microsoft.com/fabric/real-time-intelligence/monitor-logs-data-operation) |
| `QuerysetOperationLogs` | KQL queryset operations | `Timestamp`, `OperationName`, `ItemName`, `Status`, `ExecutingPrincipalId`, `FailureReason` | [Monitor KQL querysets](https://learn.microsoft.com/fabric/real-time-intelligence/monitor-kql-querysets-with-workspace-monitoring) |
| `FabricDataPipelinesActivityRunsLogs` | Pipeline activity (L2) runs | table name only; see its article for the schema | [Monitor pipeline runs](https://learn.microsoft.com/fabric/data-factory/workspace-monitoring) |

Documented `JobStatus` values are `Not started`, `In progress`, `Completed` and `Failed`. `JobInvokeType` distinguishes on-demand from scheduled runs; check the exact strings in your own data before filtering on them, because the article does not list the literal values.

First check, taken from the official pipeline monitoring article:

```kusto
ItemJobEventLogs
| where ItemKind == "Pipeline"
| summarize count() by JobStatus
```

---

## 🎰 Casino implementation

!!! info "Illustrative design"
    Item names, the `nb_`/`pl_` naming convention, gaming-domain classification and deadlines below are an example design. The tables and columns are the documented ones. Item job event logs record **duration, status, principal and timing**; they do not contain capacity-unit consumption, so cost views here are duration-based proxies. Use the Capacity Metrics app for CU numbers (see [Fabric Unified Admin Monitoring](fabric-unified-admin-monitoring.md)).

### Naming convention that makes the logs queryable

Name items so the domain is machine-readable, for example `pl_silver_cash_txn` (pipeline), `nb_gold_slot_performance` (notebook), `cj_bronze_player_cdc` (copy job). The queries classify by `ItemName`. No such convention is required by Fabric; it is a repo practice that makes the monitoring queries short.

### Compliance batch monitoring (illustrative design)

The nightly compliance chain builds the Silver cash-transaction table that feeds CTR (above $10,000), SAR structuring (repeated $8,000 to $9,900 cash-ins) and W-2G ($1,200 slots, $600 keno, $5,000 poker) checks. If it fails or finishes late, compliance staff work from stale data, so the chain gets its own health view.

```kusto
// Run health of the compliance chain over the last 7 days
ItemJobEventLogs
| where Timestamp >= ago(7d)
| where ItemName startswith "pl_silver_cash" or ItemName startswith "nb_silver_compliance" or ItemName startswith "nb_gold_ctr"
| summarize Runs = count(),
            Failed = countif(JobStatus == "Failed"),
            P95Minutes = round(percentile(DurationMs, 95) / 60000.0, 1),
            LastEnd = max(JobEndTime)
          by ItemName, ItemKind, JobType
| order by Failed desc, P95Minutes desc
```

```kusto
// SLA check: completed compliance jobs that ended after 11:00 UTC (example deadline)
ItemJobEventLogs
| where Timestamp >= ago(14d)
| where ItemName startswith "nb_silver_compliance" or ItemName startswith "pl_silver_cash"
| where JobStatus == "Completed"
| extend EndHourUtc = hourofday(JobEndTime)
| where EndHourUtc >= 11
| project JobEndTime, WorkspaceName, ItemName, DurationMs, JobInvokeType, JobInstanceId
| order by JobEndTime desc
```

```kusto
// Failed runs with the trigger type, newest first
ItemJobEventLogs
| where Timestamp >= ago(3d)
| where JobStatus == "Failed"
| where ItemName has "compliance" or ItemName has "cash"
| project Timestamp, WorkspaceName, ItemKind, ItemName, JobType, JobInvokeType, DurationMs, JobInstanceId
| order by Timestamp desc
```

Turn the failure query into an alert: from the monitoring item, create an Activator alert on query results (the overview lists alerts as a supported use of the data). Send it to the compliance on-call group, not to the whole workspace.

### Real-time floor telemetry ingestion (illustrative design)

When slot telemetry lands in an Eventhouse in the monitored workspace, the data operation logs show whether ingestion keeps up. `SlotTelemetry` and `JackpotEvents` are example table names.

```kusto
EventhouseDataOperationsLogs
| where Timestamp >= ago(24h)
| where TableName in ("SlotTelemetry", "JackpotEvents")
| summarize Operations = count(),
            RowsIngested = sum(TotalRowsCount),
            P95DurationMs = percentile(DurationMs, 95)
          by TableName, DataOperationKind, bin(Timestamp, 1h)
| order by Timestamp desc
```

```kusto
// Dashboard queries against the floor database that failed or scanned a lot
EventhouseQueryLogs
| where Timestamp >= ago(24h)
| where DatabaseName == "FloorTelemetry"
| where isnotempty(FailureReason) or ScannedRowsCount > 100000000
| project Timestamp, SourceApplication, DurationMs, ScannedRowsCount, FailureReason, OperationId
| order by DurationMs desc
```

Peak-hour error detection is the same query bucketed by `bin(Timestamp, 15m)` over the busiest gaming hours of your property; the 100 million row threshold is an example to tune.

### Cost attribution by gaming domain (duration proxy, illustrative design)

```kusto
ItemJobEventLogs
| where Timestamp >= ago(30d)
| extend Domain = case(
    ItemName has "slot",       "Slot operations",
    ItemName has "player",     "Player analytics",
    ItemName has "compliance" or ItemName has "cash" or ItemName has "ctr", "Compliance",
    ItemName has "table",      "Table games",
    "Unclassified")
| summarize Runs = count(),
            FailedRuns = countif(JobStatus == "Failed"),
            ComputeHours = round(sum(DurationMs) / 3600000.0, 1)
          by Domain, CapacityId
| order by ComputeHours desc
```

Duration is not CU. Parallel Spark sessions, different SKUs and idle time make hours a poor billing basis. Use this view to find which domain's jobs run longest or fail most, and use the Capacity Metrics app for chargeback numbers.

### Who accessed which data: OneLake diagnostics (documented events)

OneLake diagnostics writes JSON events to the lakehouse you chose. The documented properties include `executingPrincipalId`, `executingPrincipalType`, `operationName`, `operationCategory`, `accessStartTime`, `originatingApp`, `serviceEndpoint`, `Resource`, `httpStatusCode`, `isShortcut`, `accessedViaResource` and `capacityId`. `executingUPN` and `callerIPAddress` are present only if the tenant setting **Include end-user identifiers in OneLake diagnostic logs** is on.

Run this in a notebook attached to the diagnostics lakehouse. It is an illustrative design: sample a file first to confirm the exact JSON layout in your tenant, because the article specifies properties, not the line format.

```python
from pyspark.sql import functions as F

workspace_id = "<diagnosed-workspace-guid>"
base = f"Files/DiagnosticLogs/OneLake/Workspaces/{workspace_id}"

events = (
    spark.read.option("recursiveFileLookup", "true")
    .option("pathGlobFilter", "*.json")
    .json(base)
)

player_reads = (
    events
    .where(F.col("operationCategory") == "Read")
    .where(F.col("Resource").contains("casino/player_value"))      # example path filter
    .groupBy("executingPrincipalId", "executingPrincipalType", "originatingApp", "isShortcut")
    .agg(F.count("*").alias("reads"), F.max("accessStartTime").alias("last_access"))
    .orderBy(F.desc("reads"))
)
player_reads.show(50, truncate=False)
```

`FabricWorkloadAccess` events record that temporary access was granted to a Fabric workload; look in the engine-specific logs for the detail. Retention of these files is your job: schedule a cleanup, and keep the retention longer than any immutability period you set.

---

## 🏛️ Federal implementation

!!! info "Illustrative design"
    Workspace names, agency codes and the audit report shape are examples. Workspace monitoring is **not available in GCC High**, and commercial documentation does not establish availability for other sovereign environments (see the warning at the top of this page and [Fabric for US Government](fabric-us-government.md)). These queries produce operational evidence; they do not by themselves satisfy FISMA, FedRAMP or NIST 800-53 audit requirements.

### One workspace per agency, central monitoring (illustrative design)

Each agency's workspace (`ws-usda-prod`, `ws-sba-prod`, `ws-noaa-prod`, `ws-epa-prod`, `ws-doi-prod`) enables workspace monitoring and points its data at the Eventhouse of **one central monitoring item**, which is the documented way to centralize telemetry from several workspaces. Constraints from the official overview: the destination choice cannot be changed later, source and destination must be in the same Azure region, and each source workspace adds a KQL database to the destination workspace. Anyone with Contributor or higher on the monitoring workspace can query it, so keep that workspace's membership to the platform team.

### Pipeline health per agency

```kusto
ItemJobEventLogs
| where Timestamp >= ago(7d)
| extend Agency = toupper(tostring(split(WorkspaceName, "-")[1]))      // ws-usda-prod -> USDA
| summarize Runs = count(),
            Failed = countif(JobStatus == "Failed"),
            FailureRatePct = round(100.0 * countif(JobStatus == "Failed") / count(), 1),
            P95Minutes = round(percentile(DurationMs, 95) / 60000.0, 1)
          by Agency
| order by FailureRatePct desc
```

### Execution audit: who or what ran each job (illustrative design)

Item job event logs record the executing principal, its type, and whether the run was scheduled or on demand. That answers "which identity executed this agency job" for operational review.

```kusto
ItemJobEventLogs
| where Timestamp >= ago(30d)
| extend Agency = toupper(tostring(split(WorkspaceName, "-")[1]))
| summarize Runs = count(),
            LastRun = max(JobStartTime)
          by Agency, ExecutingPrincipalType, ExecutingPrincipalId, JobInvokeType
| order by Agency asc, Runs desc
```

```kusto
// Manual runs only: review anything not started by a schedule (check the literal JobInvokeType strings first)
ItemJobEventLogs
| where Timestamp >= ago(30d)
| summarize Runs = count() by JobInvokeType
```

Then filter the main query on the literal value you see. Expected steady state for production pipelines is scheduled runs under a service principal or workspace identity; a user principal running a production job on demand is the finding worth following up. Map `ExecutingPrincipalId` to a display name in Entra or the audit log; the monitoring table holds the identifier.

### Agency data-access evidence from OneLake diagnostics

Use the same notebook pattern as the casino section, filtered to an agency path, and add the cross-workspace case: diagnostics capture events from the source workspace of a shortcut, so reads that arrive through a shortcut show `isShortcut` true and `accessedViaResource` set to the shortcut location.

```python
from pyspark.sql import functions as F

events = (
    spark.read.option("recursiveFileLookup", "true")
    .option("pathGlobFilter", "*.json")
    .json("Files/DiagnosticLogs/OneLake/Workspaces/<epa-workspace-guid>")
)

(events
 .where(F.col("Resource").contains("Tables/epa"))
 .where(F.col("operationCategory").isin("Read", "Write", "Delete"))
 .groupBy("operationCategory", "executingPrincipalType", "originatingApp", "isShortcut", "httpStatusCode")
 .count()
 .orderBy(F.desc("count"))
 .show(50, truncate=False))
```

If the audit requirement is tamper evidence, set an immutability period on the diagnostics workspace (documented; it cannot be shortened once applied), restrict who is admin there, and remember immutability does not stop someone deleting the workspace or lakehouse itself.

### Cross-agency comparison

```kusto
ItemJobEventLogs
| where Timestamp >= ago(30d)
| extend Agency = toupper(tostring(split(WorkspaceName, "-")[1]))
| summarize Runs = count(), ComputeHours = round(sum(DurationMs) / 3600000.0, 1) by Agency, bin(Timestamp, 1d)
| render timechart
```

Share a Real-Time Dashboard built on the monitoring database (or the dashboard templates from the fabric-toolbox repository) with oversight staff. Dashboard viewers still query through the monitoring item, so grant access deliberately.

### Evidence checklist (illustrative design)

| Question | Source | Documented table or event |
|---|---|---|
| Did the nightly federal pipelines run, and did they succeed? | Workspace monitoring | `ItemJobEventLogs` (`JobStatus`) |
| Which identity executed a production job? | Workspace monitoring | `ItemJobEventLogs` (`ExecutingPrincipalType`, `ExecutingPrincipalId`) |
| Who read a given agency path? | OneLake diagnostics | `executingPrincipalId`, `Resource`, `operationName` |
| Were diagnostics settings changed? | Microsoft 365 security logs | `ModifyOneLakeDiagnosticSettings` |
| Were OneLake security roles changed? | Fabric audit log | `CreateOrUpdateDataAccessRoles`, `UpdateArtifactRoles` |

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
