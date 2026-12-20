# ✍️ Capability Refresh 08: Fabric Apps and Translytical Write-back

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Data movement

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **Data movement** › **Fabric Apps and Translytical Write-back**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud). Part B lists **portal steps** with expected observations taken from the official articles. 4 of 5 capabilities here are **public preview**; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

Transportation safety inspectors update the status of vehicle inspection records through a write-back function and a Fabric app; a public viewer may only see published records. The synthetic inputs are 30 inspections, 62 write-back requests (valid, stale-version, illegal-transition, unknown-id and replayed idempotency keys), a role definition for anonymous access and the connector read/write matrix.

Use-case page: [Transportation safety analytics](../../../../use-cases/transportation-safety-analytics.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `dm-apps-rayfin-backend` | Fabric Apps backend with the Rayfin SDK | **Public preview** | [Learn](https://learn.microsoft.com/fabric/apps/overview) |
| `dm-apps-functions-connectors-storage` | Fabric Apps functions, connectors, file storage | **Public preview** | [Learn](https://learn.microsoft.com/fabric/apps/connectors) |
| `dm-apps-anonymous-access` | Anonymous data access for Fabric Apps | **Public preview** | [Learn](https://learn.microsoft.com/fabric/apps/anonymous-data-access) |
| `dm-translytical-task-flows` | Translytical task flows (write-back via user data functions) | **GA** | [Learn](https://learn.microsoft.com/power-bi/create-reports/translytical-task-flow-overview) |
| `dm-udf-scheduled` | Scheduled user data functions | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/schedule-functions) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | Your capacity region; Fabric Apps is preview, so confirm it is offered in the portal before starting. |
| SKU | A Fabric capacity or a Pro workspace for Fabric Apps. Translytical task flows need a user data function and a Power BI report on a capacity workspace. |
| License | Fabric license; Pro for the Power BI report authoring steps. |
| Tenant settings | Fabric Apps tenant setting (admin). Anonymous data access needs its own tenant setting plus data-model roles. Ask the tenant admin; this repo never changes tenant settings. |
| Permissions | Member or Contributor on the scratch workspace; write access only to the warehouse or SQL database you created for the demo. |

Tools (local): Python 3.11.5 or later with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; the simulation itself uses only the standard library). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data. A pass here means the logic of the demo is sound; it says nothing about the service.

**Step A1. Generate deterministic inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file; running it twice produces byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/apps-writeback`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/local_validation.py
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, and the exit code is 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. This is the intended behaviour with no configuration. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned REST calls each with its documentation link, the portal-only steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test is READ-ONLY (list items in the approved workspace). Fabric Apps, anonymous access, the translytical button and scheduled user data functions have no REST operation used here, so they are portal-only.

To run the cloud smoke test you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script polls with a bounded timeout, retries only 429/503 and deletes only the id it created.

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `dm-apps-rayfin-backend`: Fabric Apps backend with the Rayfin SDK

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/apps/overview))
- **Mode**: Portal (manual)
- **Restrictions**: Tenant setting Fabric Apps; capacity or Pro workspace; Fabric SSO only after deploy; TypeScript, Node
- **Do**: Enable the Fabric Apps tenant setting (admin), create the sample app backend with the Rayfin SDK (TypeScript, Node) and deploy it to the scratch workspace.
- **Expect**: Fabric SSO works only after deployment. Capacity or a Pro workspace is required.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-apps-functions-connectors-storage`: Fabric Apps functions, connectors, file storage

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/apps/connectors))
- **Mode**: Local simulation
- **Restrictions**: Lakehouse read via SQL endpoint; warehouse/SQL DB read-write
- **Do**: Run the local connector access rules. In the portal, add one function, one connector (warehouse or SQL database) and file storage to the app.
- **Expect**: Locally: lakehouse reads go through the SQL endpoint and are read-only; warehouse and SQL database allow read/write. In the portal: the same split.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-apps-anonymous-access`: Anonymous data access for Fabric Apps

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/apps/anonymous-data-access))
- **Mode**: Local simulation
- **Restrictions**: Tenant setting plus data-model roles
- **Do**: Run the local role projection. In the portal, enable the tenant setting and define data-model roles, then open the app unauthenticated.
- **Expect**: Locally: only published rows and the 4 allowed columns are visible. In the portal: unauthenticated users see the same subset and nothing else.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-translytical-task-flows`: Translytical task flows (write-back via user data functions)

- **Availability**: GA ([official article](https://learn.microsoft.com/power-bi/create-reports/translytical-task-flow-overview))
- **Mode**: Local simulation
- **Restrictions**: Cosmos DB variant article still says public preview; overlaps analytics lane
- **Do**: Run the local write-back validation. In the portal, wire a Power BI report button to a user data function that updates inspection status.
- **Expect**: Locally: 13 applied, 10 stale, 28 illegal transitions, 9 unknown ids and 2 replays rejected without changing data. In the portal: an invalid request returns an error and the table is unchanged.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-udf-scheduled`: Scheduled user data functions

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/schedule-functions))
- **Mode**: Local simulation
- **Restrictions**: Overlaps analytics lane
- **Do**: Run the local schedule model. In the portal, schedule a user data function (preview) every 15 minutes.
- **Expect**: Locally: 96 firings per day, 48 when each run takes 20 minutes and overlapping firings are skipped. In the portal: the run history shows the cadence.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| Translytical button returns an error | Check the function's input types against the request; the local simulation shows which request shapes are rejected. |
| Anonymous user sees nothing | Check that the tenant setting and the data-model role both exist; both are required. |
| Scheduled function overlaps | Shorten the run or lengthen the interval; the local model skips overlapping firings, the service behaviour must be observed in run history. |

## 💰 Cost bounds

Local simulation costs nothing. Portal steps use scratch capacity; the scheduled function fires every 15 minutes while enabled, so disable it when you finish. Smoke `budget_usd_max` must be 50 or less.

## 🧹 Cleanup

Remove only resource ids you created and wrote down. Never delete by wildcard or name pattern.

- Local: delete the `--out` folder.
- Disable the scheduled user data function, then delete the function item you created (by id).
- Delete the deployed demo app and the report you created; revoke the anonymous-access role you added.
- Delete only the warehouse or SQL database you created for write-back, by id.

## 🔗 Related

- [Fabric Apps](../../../../features/fabric-apps.md)
- [Translytical task flows](../../../../features/translytical-task-flows.md)
- [User data functions](../../../../features/user-data-functions.md)
- [API for GraphQL](../../../../features/api-for-graphql.md)
- [Use case: Transportation safety analytics](../../../../use-cases/transportation-safety-analytics.md)
- [Test plan for this demo](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `apps-writeback`)
