# 🧪 Operations 05 test plan: Workspace monitoring, audit logs and diagnostics

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

Three kinds of evidence are kept apart on purpose: **(1)** local deterministic validation (a simulation), **(2)** portal manual validation, **(3)** a cloud smoke test that has **not** been executed. A pass in (1) is never a pass in (2) or (3).

---

## 1. Local deterministic validation

Working directory: repository root. `<out-dir>` below is `temp/operations-05` (git-ignored scratch). Python 3.11.5+; no extra packages.

### 1.1 Generate inputs

```bash
FABRIC_POC_HASH_SALT=demo python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/generate_sample_inputs.py --out <out-dir>
```

Expected (exit 0):

```text
wrote 4 data files and manifest.json to <out-dir>
```

### 1.2 Run the local assertions

```bash
python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/local_validation.py --inputs <out-dir>
```

Expected (exit 0):

```text
LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)
PORTAL ops-admin-monitoring-workspace
PASS   ops-onelake-diagnostics
PASS   ops-workspace-monitoring
PASS   ops-item-job-event-logs
PORTAL ops-eventhouse-monitoring-tables
PORTAL ops-observability-insights-operations-agent
PASS   ops-sql-audit-logs-warehouse
PASS   ops-sql-database-auditing
PASS   ops-fabric-audit-log
PORTAL ops-monitoring-hub
PASS   ops-monitor-hub-failure-notifications
PASS   README mentions every row id
12/12 local checks passed
```

### 1.3 Preflight fails cleanly with no configuration

With no `FABRIC_*` or `AZURE_*` variables set:

```bash
python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/preflight.py
```

Expected (exit 2, no traceback, no network):

```text
PREFLIGHT FAILED (nothing was contacted):
  - missing environment variable FABRIC_TENANT_ID
  - missing environment variable FABRIC_WORKSPACE_ID
  - missing environment variable FABRIC_CAPACITY_ID
  - missing environment variable FABRIC_POC_HASH_SALT
See the README prerequisites section for each variable.
```

### 1.4 Cloud smoke dry-run makes no network call

```bash
python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/cloud_smoke.py
```

Expected (exit 0):

```text
DRY RUN - not executed in Fabric. No network calls are made. Planned operations:
  [REST read-only] GET /v1/workspaces  <- List workspaces  (doc: https://learn.microsoft.com/rest/api/fabric/core/workspaces/list-workspaces)
  [REST read-only] GET /v1/workspaces/<workspace-id>/items  <- List items in the approved workspace  (doc: https://learn.microsoft.com/rest/api/fabric/core/items/list-items)
  [PORTAL] Enable workspace monitoring (workspace settings, Monitoring) and query the monitoring Eventhouse with KQL
  [PORTAL] Enable OneLake diagnostics, SQL audit logs and SQL database auditing in their settings pages, then read the logs in OneLake
  [PORTAL] Search the Purview unified audit log and open the Monitor hub pages and failure-notification settings
  [PORTAL] No documented REST surface was verified for these settings; none is called by this script
```

### 1.5 Determinism

Run 1.1 twice into two folders with the same salt and compare (`diff -r <out-dir-a> <out-dir-b>`): expected no differences. Changing the salt changes only the hashed identifier values.

### 1.6 Local evidence table

| Check | Result recorded at authoring time (2026-12-04) |
|---|---|
| 1.1 generate | exit 0 |
| 1.2 local assertions | exit 0 |
| 1.3 preflight (no config) | exit 2 |
| 1.4 cloud dry-run | exit 0 |

---

## 2. Portal manual validation

Tenant-side checklist. Every box is **unticked** at authoring time. Use the README Part B section with the same number. Tick a box only after you personally observed the expected result; write the observation next to it. Complete the role-negative checks with a second, lower-privileged account.

- [ ] **P-01** `ops-admin-monitoring-workspace` (Public preview): Admin monitoring workspace (Govern report, usage semantic model) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-02** `ops-onelake-diagnostics` (GA): OneLake diagnostics (data-plane access events to a lakehouse) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-03** `ops-workspace-monitoring` (Public preview): Workspace monitoring (monitoring item, Eventhouse logs, KQL) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-04** `ops-item-job-event-logs` (Public preview): Item job event logs (ItemJobEventLogs) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-05** `ops-eventhouse-monitoring-tables` (Public preview): Eventhouse monitoring logs (throttling, sub-optimal size, scale-out events). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-06** `ops-observability-insights-operations-agent` (Public preview): Fabric Observability Insights (operations agent investigating pipeline failures). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-07** `ops-sql-audit-logs-warehouse` (GA): SQL audit logs in Fabric Data Warehouse and SQL analytics endpoint + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-08** `ops-sql-database-auditing` (GA): Auditing for SQL database in Fabric + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-09** `ops-fabric-audit-log` (GA): Fabric audit log activities (Purview unified audit) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-10** `ops-monitoring-hub` (Public preview): Monitor hub (job runs, applications, capacity and cost, agents, alerts) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-11** `ops-monitor-hub-failure-notifications` (Public preview): Monitor hub job alerts and failure notifications (Schedule failures page). Result: ______ (observed as expected / differently / not offered)

---

## 3. Cloud smoke test (not executed in Fabric)

!!! danger "Not executed in Fabric"
    No cloud smoke test has been run. Skipping it is not a pass.

**Precise prerequisites**

- A separately approved sandbox workspace and capacity, with a written budget ceiling, recorded in a scope file (`approved_by`, `approval_ref`, `workspace_id`, `capacity_id`, `budget_usd`, empty `allow_actions`).
- The approved scope must say that the run is read-only; any state-changing step (README Part B change blocks) needs its own written approval, rollback and limits, and is performed by hand.
- Environment variables from README Prerequisites and a signed-in identity that `DefaultAzureCredential` can use.
- Nothing in the run may change a tenant setting or a permission.

**Command (only after approval)**

```bash
python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/cloud_smoke.py --execute --scope-file <scope.json>
```

Behavior: documented GET/list calls only; bounded polling (10) and retries (3); no deletion and no wildcard of any kind.

**Manual checks after the run**

- The HTTP statuses printed are 2xx for every call, or the failure is recorded verbatim.
- Each portal-only row has an outcome recorded in section 2.
- Every setting you turned on is turned off again and every created item id is deleted or logged.
- The capacity metrics app shows no job still running.

**Evidence to attach:** the console output, the scope file with ids redacted, and a screenshot or query result per checked row. Until then every row stays `not-executed-in-fabric`.

---

## Related

- [Walkthrough README](README.md)
- [Operations bundle index](../index.md)
