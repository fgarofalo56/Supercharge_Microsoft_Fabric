# 🛠️ Operations 05: Workspace monitoring, audit logs and diagnostics

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Rows covered:** 11 (7 public preview) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

A casino compliance team runs nightly CTR and SAR pipeline jobs in one workspace. The head of compliance wants three answers without opening each item: which nightly jobs failed this week, who ran or changed what, and who read which data. This walkthrough shows where each answer lives (the monitoring Eventhouse, the SQL and OneLake audit logs, the Purview audit log and the Monitor hub) on one synthetic dataset: 300 job events across 45 days (about 15 percent failures), 24 audit records, 60 SQL audit rows and 48 OneLake diagnostic events.

Related use case: [Financial Fraud Detection](../../../../use-cases/financial-fraud-detection.md). Related feature pages: [Workspace monitoring](../../../../features/workspace-monitoring.md); [Unified admin monitoring (Capacity Metrics app GA; Monitor hub public preview)](../../../../features/fabric-unified-admin-monitoring.md); [SQL audit logs compliance](../../../../best-practices/sql-audit-logs-compliance.md).

## 📋 Capabilities covered

| Row id | Capability | Availability (2026-12-04) | Official article |
|---|---|---|---|
| `ops-admin-monitoring-workspace` | Admin monitoring workspace (Govern report, usage semantic model) | Public preview | [Learn](https://learn.microsoft.com/fabric/admin/monitoring-workspace) |
| `ops-onelake-diagnostics` | OneLake diagnostics (data-plane access events to a lakehouse) | GA | [Learn](https://learn.microsoft.com/fabric/onelake/onelake-diagnostics-overview) |
| `ops-workspace-monitoring` | Workspace monitoring (monitoring item, Eventhouse logs, KQL) | Public preview | [Learn](https://learn.microsoft.com/fabric/fundamentals/workspace-monitoring-overview) |
| `ops-item-job-event-logs` | Item job event logs (ItemJobEventLogs) | Public preview | [Learn](https://learn.microsoft.com/fabric/fundamentals/item-job-event-logs) |
| `ops-eventhouse-monitoring-tables` | Eventhouse monitoring logs (throttling, sub-optimal size, scale-out events) | Public preview | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/monitor-eventhouse) |
| `ops-observability-insights-operations-agent` | Fabric Observability Insights (operations agent investigating pipeline failures) | Public preview | [Learn](https://learn.microsoft.com/fabric/fundamentals/workspace-monitoring-overview) |
| `ops-sql-audit-logs-warehouse` | SQL audit logs in Fabric Data Warehouse and SQL analytics endpoint | GA | [Learn](https://learn.microsoft.com/fabric/data-warehouse/sql-audit-logs) |
| `ops-sql-database-auditing` | Auditing for SQL database in Fabric | GA | [Learn](https://learn.microsoft.com/fabric/database/sql/auditing) |
| `ops-fabric-audit-log` | Fabric audit log activities (Purview unified audit) | GA | [Learn](https://learn.microsoft.com/purview/audit-log-activities) |
| `ops-monitoring-hub` | Monitor hub (job runs, applications, capacity and cost, agents, alerts) | Public preview | [Learn](https://learn.microsoft.com/fabric/admin/monitoring-hub) |
| `ops-monitor-hub-failure-notifications` | Monitor hub job alerts and failure notifications (Schedule failures page) | Public preview | [Learn](https://learn.microsoft.com/fabric/admin/monitoring-hub-alerts) |

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | A Fabric capacity (F2 or larger, or a trial) in a sandbox workspace you own. Workspace monitoring, OneLake diagnostics and auditing consume capacity or OneLake storage. |
| Region | Any commercial region where your capacity runs; availability of preview items and of user data functions varies by region and is not assumed. Confirm in the portal before relying on a row. |
| License | Fabric capacity license; the signed-in user needs a Fabric (Free) license plus access on that capacity. |
| Tenant settings | Tenant setting that lets workspace admins turn on workspace monitoring (a Fabric admin must have enabled it; this demo never changes it). Optional tenant setting for end-user identifiers in OneLake diagnostics. Purview auditing must already be enabled. |
| Minimal role / permissions | Workspace **Admin** on the sandbox workspace for anything that turns a log on; Contributor to query the monitoring database; Fabric administrator only for the read-only admin monitoring workspace and tenant-setting checks; the **Audit queries** permission for SQL audit logs; a Purview audit role for the unified audit log. |
| Authentication for cloud_smoke | `DefaultAzureCredential` with your own signed-in identity (Azure CLI sign-in or equivalent). No secrets in files, flags or this repository. |
| Local tools | Python 3.11.5+ and the repository dependencies (`uv sync`); `azure-identity` is imported only under `--execute`. No new packages. |

Environment variables checked by `preflight.py` (names only, never values): `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_CAPACITY_ID`, `FABRIC_POC_HASH_SALT`. Ids must be GUIDs; `FABRIC_POC_HASH_SALT` is any non-secret demo value.

!!! note "Safety defaults"
    Import, preflight and the local tests change nothing: no tenant setting, no permission, no cloud call. `cloud_smoke.py` is a dry run by default and, with `--execute`, issues only documented read-only GET calls. It implements no mutating call, so there is nothing to roll back from the script. Every state-changing step below is a manual portal step with its own approved scope, rollback, expected result and cost or availability limits.

## 🧭 How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Deterministic synthetic inputs and Python assertions. Proves expected-result invariants only.
2. **Part B (Fabric portal, manual).** One section per matrix row with steps, expected observations, any role-negative check, and for every state-changing step a scope, rollback and limits block. Not executed.
3. **Part C (cloud smoke test, approved scope only).** Dry-run by default; read-only calls only.

---

## 💻 Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    Everything in Part A models what the portal run *should* produce, using documented rules. A pass here is not evidence that Fabric behaves this way.

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/operations-05`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in the [sample-input recipe](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/local_validation.py --inputs <out-dir>
```

Expected: each row id prints `PASS` or `PORTAL` (portal-only rows carry at most a structural check), the README check passes, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<sandbox-workspace>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing.

### P-01. Admin monitoring workspace (Govern report, usage semantic model) (`ops-admin-monitoring-workspace`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/monitoring-workspace)). **Execution:** not executed in Fabric.

**Documented restrictions:** Fabric admin; read-only reports in system workspace

**Feature pages:** [fabric-unified-admin-monitoring](../../../../features/fabric-unified-admin-monitoring.md)

**Steps (portal, manual):**

1. Sign in as a Fabric administrator. In the Admin portal, open the admin monitoring workspace (the menu label can differ by release; follow the Learn article linked above).
2. Open the Govern report and the usage semantic model listed there. This is read-only.
3. If the portal offers to install or enable anything, stop and record it: that would be a change that needs its own approval.

**Expected observations:** The workspace is visible only to Fabric administrators, its reports render, and the items are read-only (no edit option).

**Role-negative check (expected denial):** Sign in as a workspace Contributor who is not a Fabric administrator: the admin monitoring workspace is not listed, or opening it is denied.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-admin-monitoring-workspace`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. OneLake diagnostics (data-plane access events to a lakehouse) (`ops-onelake-diagnostics`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/onelake/onelake-diagnostics-overview)). **Execution:** not executed in Fabric.

**Documented restrictions:** Workspace admin to enable plus contributor on destination lakehouse in the same capacity; events land as JSON under Files/DiagnosticLogs/OneLake/Workspaces/<id>/; up to 1 h to start; optional immutable (WORM) retention; disabled when workspace moves capacity; not compatible with workspace OAP across workspaces; tenant setting 'Include end-user identifiers in OneLake diagnostic logs' controls UPN/IP; no stage banner in the full article

**Steps (portal, manual):**

1. As workspace admin of `<sandbox-workspace>`, create or pick a destination lakehouse `<diagnostics-lakehouse>` in the same capacity (you need Contributor on it).
2. Open workspace settings, find the OneLake diagnostics setting and enable it with `<diagnostics-lakehouse>` as the destination.
3. Read and write a few files in any lakehouse in the workspace, wait for the next hourly file, then browse `Files/DiagnosticLogs/OneLake/Workspaces/<workspace-id>/y=YYYY/m=MM/d=DD/h=HH/m=00/PT1H.json` in the destination.

**Expected observations:** Hourly JSON files appear under that path. With the tenant setting **Include end-user identifiers in OneLake diagnostic logs** disabled, user identifier fields are empty; local simulation mirrors this as a null user.

**Role-negative check (expected denial):** A workspace Viewer cannot open the workspace OneLake diagnostics setting.

!!! warning "Admin change: separately approved"
    **Scope:** Workspace setting on `<sandbox-workspace>` only, destination `<diagnostics-lakehouse>`. The tenant setting for end-user identifiers is a separate tenant-admin change with its own approval.

    **Expected result:** Diagnostic JSON files accumulate hourly in the destination lakehouse.

    **Rollback:** Disable the setting in workspace settings; delete only the destination lakehouse you created (recorded id). If you changed the tenant setting, restore the value you recorded before the change.

    **Cost / availability limits:** Storage grows with activity and cost is comparable to Azure Storage diagnostics; enable only for the test window. GA.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-onelake-diagnostics`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. Workspace monitoring (monitoring item, Eventhouse logs, KQL) (`ops-workspace-monitoring`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/fundamentals/workspace-monitoring-overview)). **Execution:** not executed in Fabric.

**Documented restrictions:** Tenant setting 'Workspace admins can turn on monitoring'; admin role; one monitoring item per workspace; same region for shared destination; 30-day default retention; read-only DB; consumes capacity; not in GCC High; contains customer data

**Feature pages:** [workspace-monitoring](../../../../features/workspace-monitoring.md)

**Steps (portal, manual):**

1. Read-only check first: ask a Fabric admin to confirm the tenant setting that lets workspace admins turn on monitoring is enabled (see the [tenant settings reference](../../../../features/tenant-settings-reference.md)). Do not change it from this walkthrough.
2. As workspace admin, open workspace settings > **Monitoring** and turn on **Log workspace activity**. Record the id of the monitoring item that is created.
3. Run a pipeline or notebook in the workspace, wait for logs to arrive (tables appear after the item emits telemetry; there is no backfill), then open the monitoring KQL database and run `ItemJobEventLogs | take 10`.

**Expected observations:** One monitoring item exists for the workspace; the KQL database is read-only; default retention is 30 days. Local simulation excludes events older than the 30-day window.

**Role-negative check (expected denial):** A Contributor can query the monitoring database but cannot turn monitoring on; a Viewer can do neither.

!!! warning "Admin change: separately approved"
    **Scope:** Workspace `<sandbox-workspace>` only. The tenant setting is a separate Fabric-admin change with its own approval.

    **Expected result:** A monitoring Eventhouse and KQL database receive logs and metrics.

    **Rollback:** Turn **Log workspace activity** off; delete only the monitoring item whose id you recorded (this deletes the logs).

    **Cost / availability limits:** Public preview; consumes capacity (Eventhouse, KQL database, Eventstream); one monitoring item per workspace; same region when sharing a destination; logs can contain customer-provided values, so never put secrets in item inputs.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-workspace-monitoring`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-04. Item job event logs (ItemJobEventLogs) (`ops-item-job-event-logs`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/fundamentals/item-job-event-logs)). **Execution:** not executed in Fabric.

**Documented restrictions:** Part of workspace monitoring (preview)

**Steps (portal, manual):**

1. In the monitoring KQL database from the previous section, run the query below. It uses only columns documented on the Learn schema page.
```kusto
ItemJobEventLogs
| where Timestamp > ago(7d)
| summarize total = count(), failed = countif(JobStatus == "Failed"), p95_ms = percentile(DurationMs, 95) by ItemKind
| order by failed desc
```

3. If the `ItemJobEventLogs` table is missing (an Eventhouse created before the feature existed), the Learn article says to turn **Log workspace activity** off and on again. That is a change to the same setting recorded in the previous section.

**Expected observations:** One row per item kind that ran, with failure counts and a 95th-percentile duration. The shape matches the local simulation, which computes the same aggregate over the synthetic `item_job_event_logs.csv`.

**Role-negative check (expected denial):** A Viewer on the workspace cannot query the monitoring database.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-item-job-event-logs`. Portal: tick **P-04** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-05. Eventhouse monitoring logs (throttling, sub-optimal size, scale-out events) (`ops-eventhouse-monitoring-tables`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/monitor-eventhouse)). **Execution:** not executed in Fabric.

**Documented restrictions:** Workspace monitoring preview

**Steps (portal, manual):**

1. Open the Learn article linked above and note which Eventhouse log categories it lists (throttling, sub-optimal size, scale-out events).
2. In the monitoring KQL database, list the tables present and record the exact names you observe. Do not infer table names that you did not see: this bundle does not state them.
3. If an Eventhouse in the workspace has produced such events, query the matching table with `take 10`.

**Expected observations:** You record observed table names, or 'not offered / no events yet'. Nothing is created by this section.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-eventhouse-monitoring-tables`. Portal: tick **P-05** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-06. Fabric Observability Insights (operations agent investigating pipeline failures) (`ops-observability-insights-operations-agent`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/fundamentals/workspace-monitoring-overview)). **Execution:** not executed in Fabric.

**Documented restrictions:** Preview; operations agent licensing/region

**Steps (portal, manual):**

1. Check the Learn article linked above for licensing and region constraints of the operations agent (preview); record whether your tenant offers it.
2. If offered, create a deliberately failing run in the sandbox (for example a pipeline pointing at a source table that does not exist) and ask Observability Insights to investigate the failed run.

**Expected observations:** The agent identifies the failed run and its error. If the capability is not offered in your tenant, record 'not offered' and stop; do not substitute another feature.

**Note:** Details of this preview capability were not re-fetched for this bundle; treat the steps as a checklist to confirm against the article.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-observability-insights-operations-agent`. Portal: tick **P-06** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-07. SQL audit logs in Fabric Data Warehouse and SQL analytics endpoint (`ops-sql-audit-logs-warehouse`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-warehouse/sql-audit-logs)). **Execution:** not executed in Fabric.

**Documented restrictions:** Default OFF; Audit queries permission; logs as .XEL in OneLake Audit folder; query with sys.fn_get_audit_file_v2; SQL endpoint: DML not captured, no folder access; not for default workspace or warehouse snapshots; may drop events under heavy load

**Feature pages:** [sql-audit-logs-compliance](../../../../best-practices/sql-audit-logs-compliance.md)

**Steps (portal, manual):**

1. As an administrator of the sandbox warehouse `<warehouse-name>`, enable **SQL audit logs** in its settings (default is off).
2. Run a `SELECT` and an `INSERT` against the warehouse, and a `SELECT` against the lakehouse SQL analytics endpoint.
3. Query the audit files with `sys.fn_get_audit_file_v2`, using the exact call shown in the Learn article. Logs are `.XEL` files in the OneLake Audit folder.

**Expected observations:** Warehouse events include the `SELECT` and the DML. The SQL analytics endpoint records no DML and offers no folder access; the local simulation asserts this gap.

**Role-negative check (expected denial):** A user without the **Audit queries** permission gets a permission error from the audit function.

!!! warning "Admin change: separately approved"
    **Scope:** Setting on the sandbox warehouse `<warehouse-name>` only.

    **Expected result:** Audit files are written to the OneLake Audit folder.

    **Rollback:** Turn **SQL audit logs** off; delete only the sandbox warehouse you created.

    **Cost / availability limits:** GA. Audit logs consume OneLake storage; keep the test window short. See also the [SQL audit logs best practice](../../../../best-practices/sql-audit-logs-compliance.md).

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-sql-audit-logs-warehouse`. Portal: tick **P-07** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-08. Auditing for SQL database in Fabric (`ops-sql-database-auditing`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/database/sql/auditing)). **Execution:** not executed in Fabric.

**Documented restrictions:** Logs in OneLake Audit/sqldbauditlogs; no extra charge currently

**Steps (portal, manual):**

1. In the sandbox SQL database in Fabric `<sql-database-name>`, open its settings and enable auditing.
2. Run a few statements as a test user, then open the OneLake `Audit/sqldbauditlogs` folder.

**Expected observations:** Audit files appear under `Audit/sqldbauditlogs`. The Learn article currently states no extra charge for auditing; re-check before relying on that.

**Role-negative check (expected denial):** A user without access to the database cannot read the audit folder.

!!! warning "Admin change: separately approved"
    **Scope:** Auditing setting on `<sql-database-name>` only.

    **Expected result:** Audit files are written to OneLake.

    **Rollback:** Disable auditing; delete only the sandbox database you created.

    **Cost / availability limits:** GA; OneLake storage for the logs.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-sql-database-auditing`. Portal: tick **P-08** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-09. Fabric audit log activities (Purview unified audit) (`ops-fabric-audit-log`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/purview/audit-log-activities)). **Execution:** not executed in Fabric.

**Documented restrictions:** Purview audit enabled; operation names e.g. ApplyWorkspaceEncryption, CreatedWorkspaceRelation, GitSwitchedBranch

**Steps (portal, manual):**

1. Confirm Purview auditing is enabled for the tenant (read-only check with your compliance team).
2. In the Purview audit search, filter by the operation names `CreatedWorkspaceRelation` and `GitSwitchedBranch` after you run the branching steps of bundle [06](../06-devops-lifecycle/README.md). `ApplyWorkspaceEncryption` needs customer-managed keys and is not exercised here.

**Expected observations:** Audit records with those operation names appear for the user who performed the actions. Local simulation only checks that operation names stay inside the documented set.

**Role-negative check (expected denial):** A user without a Purview audit role cannot search the log.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-fabric-audit-log`. Portal: tick **P-09** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-10. Monitor hub (job runs, applications, capacity and cost, agents, alerts) (`ops-monitoring-hub`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/monitoring-hub)). **Execution:** not executed in Fabric.

**Documented restrictions:** Preview ('The Monitor hub is currently in preview'); any Fabric user, sees only items they can view; pages: Job runs, Applications, Capacity and cost, Agents, Alerts; failed-pipeline investigation via Operations agent is a separate preview; What's New lists 'Refreshed Monitor hub (Preview)', 'Dataflow refresh details in Monitoring hub (Preview)' and 'Manage failure notifications from the monitoring hub (Preview)'

**Steps (portal, manual):**

1. As any Fabric user, open the **Monitor hub**. It is in public preview.
2. Visit each page the Learn article lists (Job runs, Applications, Capacity and cost, Agents, Alerts) and filter Job runs for a failed run.

**Expected observations:** You see only items you are allowed to view. A run you triggered appears under Job runs with its status.

**Role-negative check (expected denial):** A user with no access to an item does not see that item's runs in the Monitor hub.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-monitoring-hub`. Portal: tick **P-10** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-11. Monitor hub job alerts and failure notifications (Schedule failures page) (`ops-monitor-hub-failure-notifications`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/monitoring-hub-alerts)). **Execution:** not executed in Fabric.

**Documented restrictions:** Preview per What's New 'Manage failure notifications from the monitoring hub in Fabric (Preview)'; article not fetched

**Steps (portal, manual):**

1. Open the Monitor hub page for schedule failures and configure a failure notification for a scheduled sandbox pipeline `<pipeline-name>`, following the Learn article.
2. Make the scheduled run fail once, then check the recipient inbox.

**Expected observations:** One notification per failed scheduled run and none for completed or on-demand runs; local simulation asserts the same counting rule.

!!! warning "Admin change: separately approved"
    **Scope:** One notification rule on `<pipeline-name>`; recipient is your own test mailbox.

    **Expected result:** A notification is sent when a scheduled run fails.

    **Rollback:** Delete the notification rule and disable the schedule.

    **Cost / availability limits:** Public preview. Scheduled runs consume capacity; use a tiny pipeline and a 15-minute or longer schedule.

**Note:** The matrix records that this article was not fetched when it was verified; confirm every step in the portal and record differences.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-monitor-hub-failure-notifications`. Portal: tick **P-11** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (approved scope only)

!!! danger "Requires separate written approval"
    `cloud_smoke.py --execute` refuses to run without `--scope-file` naming the approved workspace, capacity and budget. Never use an existing deployment (for example the Tutorial 57 workspace) as the target.

1. Create the resources in Part B by hand in the approved sandbox and record each item id.
2. Write `<scope.json>` with `approved_by`, `approval_ref`, `workspace_id`, `capacity_id`, `budget_usd` and an empty `allow_actions` list (the script implements no mutating call).
3. Run the preflight with the scope file, then the read-only calls. Working directory: repository root.

```bash
FABRIC_TENANT_ID=<tenant-id> FABRIC_WORKSPACE_ID=<workspace-id> FABRIC_CAPACITY_ID=<capacity-id> FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/cloud_smoke.py --execute --scope-file <scope.json>
```

Only the endpoints in the dry-run output are used; each is cited to its Learn page in the script. Polling is capped (10 polls) and retries are capped at 3. Everything that changes state is a portal step in Part B. Fabric Admin APIs are unconfirmed and are not called.

## 🛠️ Error recovery

| Symptom | What to do |
|---|---|
| `ItemJobEventLogs` table is missing | The Eventhouse predates the feature. Per the Learn article, turn **Log workspace activity** off and on again (a change to the setting you already approved). |
| No diagnostics files after an hour | Files are hourly; confirm the destination lakehouse is in the same capacity and you have Contributor on it, then wait for the next hour. |
| Audit function returns a permission error | That is the expected denial for a user without **Audit queries**; use an authorized account for the positive check. |
| A preview page or setting is missing | Record 'not offered in tenant' and stop that section; do not substitute another feature. |

## 💰 Cost bounds

Keep the window short: enable each log, run a few small jobs, read the output, then disable it. Workspace monitoring consumes capacity continuously while on (Eventhouse, KQL database, Eventstream); OneLake diagnostics and audit logs grow storage with activity. Pre-approve a ceiling in the scope file (suggested: US$5 for the read-only calls; the portal changes are billed by capacity use you control by turning the settings off the same day).

## 🧹 Cleanup

Turn off every log you turned on (workspace monitoring, OneLake diagnostics, SQL audit logs, database auditing), then delete only the monitoring item, destination lakehouse, warehouse, SQL database and notification rule whose ids you recorded. Do not delete by name pattern and do not delete the workspace. Restore any tenant setting an administrator changed to its recorded previous value.

Local cleanup: delete your `<out-dir>`; nothing else is created on disk. `sample_inputs/generated/` is git-ignored.

<a id="sample-inputs"></a>

## 🔗 Related

- [Test plan](TEST_PLAN.md)
- [Operations bundle index](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/`
- Sample-input recipe: `scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/sample_inputs/README.md`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml) (rows listed above)
