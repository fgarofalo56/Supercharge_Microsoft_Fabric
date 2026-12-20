# 🔀 Capability Refresh 06: Pipelines, Airflow, dbt, Gateways and Connection Governance

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Data movement

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **Data movement** › **Pipelines, Airflow, dbt, Gateways and Connection Governance**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud). Part B lists **portal steps** with expected observations taken from the official articles. 14 of 23 capabilities here are **public preview**; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

A clinic operations team runs a nightly batch (visits, validation, transform, notify) that must survive throttling, wait for upstream regional runs, and reach on-premises sources through gateways. The synthetic inputs are an activity graph with scripted failures, 12 upstream runs keyed by region and date, 24 hourly windows and a 16-row gateway inventory. There is no patient data: every value is a synthetic code or count. Third-party names appear only where Fabric's own adapters mention them (Snowflake, PostgreSQL for dbt; Oracle for gateway versions).

Use-case page: [Commercial healthcare operations](../../../../use-cases/commercial-healthcare-operations.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `dm-pipelines-core` | Data Factory pipelines and Copy activity | **GA** | [Learn](https://learn.microsoft.com/fabric/data-factory/data-factory-overview) |
| `dm-pipelines-approval-activity` | Pipeline Approval activity | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/approval-activity) |
| `dm-pipelines-conditional-retries` | Conditional activity retries | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/activity-overview) |
| `dm-pipelines-retry-backoff` | Pipeline retry backoff | **GA** | [Learn](https://learn.microsoft.com/fabric/data-factory/activity-retries) |
| `dm-pipelines-level-dependencies` | Pipeline-level dependencies (run conditions) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/pipeline-run-conditions) |
| `dm-pipelines-invoke-ssis` | Invoke SSIS Package activity | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/invoke-ssis-package-activity) |
| `dm-pipelines-adaptive-performance` | Data Factory adaptive performance tuning (copy activity) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/copy-data-activity) |
| `dm-connections-recency-sharepoint-picker` | Connections: recency properties and SharePoint site picker | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/data-source-management) |
| `dm-airflow-job` | Apache Airflow job | **GA** | [Learn](https://learn.microsoft.com/fabric/data-factory/apache-airflow-jobs-concepts) |
| `dm-airflow-fabric-item-operators` | Airflow job: run Fabric items, workspace identity, copy job orchestration | **GA** | [Learn](https://learn.microsoft.com/fabric/data-factory/apache-airflow-jobs-run-fabric-item-job) |
| `dm-dbt-job` | dbt job in Fabric Data Factory | **GA** | [Learn](https://learn.microsoft.com/fabric/data-factory/dbt-job-overview) |
| `dm-opdg` | On-premises data gateway | **GA** | [Learn](https://learn.microsoft.com/data-integration/gateway/service-gateway-onprem) |
| `dm-opdg-update-softdelete` | On-premises gateway manual update option and soft delete | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/data-source-management) |
| `dm-vnet-gateway` | Virtual network data gateway | **GA** | [Learn](https://learn.microsoft.com/data-integration/vnet/overview) |
| `dm-vnet-gateway-autoscale-modern-engine` | VNet gateway autoscaling and modern evaluation engine | **Public preview** | [Learn](https://learn.microsoft.com/data-integration/vnet/modern-evaluation-engine) |
| `dm-connections-gateways-rest-apis` | REST APIs for connections and gateways | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/data-source-management) |
| `dm-pipelines-interval-schedule` | Pipeline interval-based schedule (tumbling-window style) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/pipeline-runs) |
| `dm-pipelines-activity-business-actions` | Business actions activity (Logic Apps connectors) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/business-actions-activity) |
| `dm-pipelines-activity-fabric-actions` | Fabric actions activity (run any Fabric REST operation) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/fabric-actions-activity) |
| `dm-pipelines-activity-lakehouse-utility-suite` | Lakehouse Maintenance and Refresh SQL analytics endpoint activities | **GA** | [Learn](https://learn.microsoft.com/fabric/data-factory/lakehouse-maintenance-activity) |
| `dm-pipelines-activity-deactivate` | Deactivate activity (comment out activities) | **GA** | [Learn](https://learn.microsoft.com/fabric/data-factory/activity-overview) |
| `dm-pipelines-activity-refresh-mlv` | Refresh materialized lake view activity (pipelines) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/refresh-materialized-lake-view-activity) |
| `dm-dbt-fusion-preview` | dbt Fusion 2.0.0 engine in dbt job | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/dbt-v2-public-preview) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | Your capacity region. Airflow jobs are limited to the regions listed in the official article; check it before choosing a workspace. |
| SKU | F SKU (F2 is enough for the pipeline steps). VNet data gateways need P, F (F8 or larger recommended) or A4 and above; Airflow jobs are not available on Free or PPU workspaces. |
| License | Fabric license; Power BI Pro or PPU is not a substitute for capacity. |
| Tenant settings | "Service principals can call Fabric public APIs" if the Airflow job uses a service principal. Gateway installer settings are managed in the admin portal. |
| Permissions | Member or Contributor on the scratch workspace; gateway admin only on gateways you installed for this demo. |

Tools (local): Python 3.11.5 or later with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; the simulation itself uses only the standard library). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data. A pass here means the logic of the demo is sound; it says nothing about the service.

**Step A1. Generate deterministic inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file; running it twice produces byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/pipelines-orchestration-gateways`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/local_validation.py
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, and the exit code is 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. This is the intended behaviour with no configuration. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned REST calls each with its documentation link, the portal-only steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test creates ONE empty data pipeline named `smk-pipelines-<run-id>` using the documented Items API, verifies it, and deletes that exact item id. Gateway, Airflow, dbt and every preview activity are portal-only; the preview connections/gateways REST API is deliberately not called.

To run the cloud smoke test you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script polls with a bounded timeout, retries only 429/503 and deletes only the id it created.

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `dm-pipelines-core`: Data Factory pipelines and Copy activity

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/data-factory/data-factory-overview))
- **Mode**: Local simulation
- **Restrictions**: none observed
- **Do**: Run the local dependency-order check. In the portal, build a 3-activity pipeline on synthetic data (Copy, Notebook, Notify) in a scratch workspace.
- **Expect**: Locally: dependents never run before their dependencies. In the portal: the run's activity order in monitoring matches the canvas dependencies.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-pipelines-approval-activity`: Pipeline Approval activity

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/approval-activity))
- **Mode**: Portal (manual)
- **Restrictions**: Outlook/Teams approver
- **Do**: Add an Approval activity (preview) to the scratch pipeline with a test approver (Outlook or Teams) and run it.
- **Expect**: The run pauses at the activity until the approver responds; the approval outcome appears in the activity output.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-pipelines-conditional-retries`: Conditional activity retries

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/activity-overview))
- **Mode**: Local simulation
- **Restrictions**: none observed
- **Do**: Run the local retry-condition model. In the portal, set Retry conditions (preview) on a Copy activity: Error code contains 429.
- **Expect**: Locally: a 401 failure is not retried, but the retry interval is still waited once before the condition is evaluated. In the portal: the same ordering (interval first, then condition) per the official note.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-pipelines-retry-backoff`: Pipeline retry backoff

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/data-factory/activity-retries))
- **Mode**: Local simulation
- **Restrictions**: Not the same as capacity surge protection; keep separate from Item 6 networking retry sample
- **Do**: Run the local increasing-delay model. In the portal, set Retry interval type to Increasing Delay with Retry interval (sec) and Max retry interval (sec) on an activity that you make fail on purpose.
- **Expect**: Locally: each wait falls inside the documented doubling range and caps at the maximum. In the portal: observed gaps between attempts fall inside the same ranges (random within range).
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-pipelines-level-dependencies`: Pipeline-level dependencies (run conditions)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/pipeline-run-conditions))
- **Mode**: Local simulation
- **Restrictions**: Preview; run conditions add dependency criteria (upstream pipeline runs, required data, covered time windows); do not replace schedules or event triggers
- **Do**: Run the local custom run condition and window coverage models. In the portal, add a Custom run condition (preview) on a downstream pipeline with a run dimension such as region plus date.
- **Expect**: Locally: the downstream stays blocked when one upstream run for a dimension value is missing, runs once per value, and window coverage unblocks only after the failed hourly window is rerun. In the portal: the blocked state is visible in pipeline monitoring.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-pipelines-invoke-ssis`: Invoke SSIS Package activity

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/invoke-ssis-package-activity))
- **Mode**: Portal (manual)
- **Restrictions**: Requires SSIS package hosting
- **Do**: Do not run unless you already host an SSIS package. If you do, add an Invoke SSIS Package activity (preview) in a scratch pipeline.
- **Expect**: Without SSIS package hosting the activity cannot be configured; record that outcome. Nothing is created for you by this repo.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-pipelines-adaptive-performance`: Data Factory adaptive performance tuning (copy activity)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/copy-data-activity))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Do**: Run a Copy activity on a synthetic file set and look for the adaptive performance tuning information in the activity output (preview).
- **Expect**: Record what the activity output reports; do not claim a speed-up without a before/after measurement.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-connections-recency-sharepoint-picker`: Connections: recency properties and SharePoint site picker

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/data-source-management))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Do**: Open Manage connections and gateways, inspect the recency properties on a connection and use the SharePoint site picker (preview) on a scratch SharePoint site.
- **Expect**: Recency properties are visible on connections; the picker lists sites you can access.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-airflow-job`: Apache Airflow job

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/data-factory/apache-airflow-jobs-concepts))
- **Mode**: Portal (manual)
- **Restrictions**: Private/virtual networks not supported; region list in article; Airflow version fixed per job; not on Free/PPU workspaces; no stage banner (treated GA)
- **Do**: Create an Apache Airflow job from New item in a scratch workspace on a paid capacity and run its sample DAG once.
- **Expect**: The job starts and the DAG run is visible. Not available on Free or PPU workspaces; private/virtual networks are not supported.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-airflow-fabric-item-operators`: Airflow job: run Fabric items, workspace identity, copy job orchestration

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/data-factory/apache-airflow-jobs-run-fabric-item-job))
- **Mode**: Portal (manual)
- **Restrictions**: Service principal or workspace identity; 'Service principals can call Fabric public APIs' tenant setting
- **Do**: In the Airflow job, use the Fabric item operators to run one Fabric item (for example the smoke pipeline) with a service principal or workspace identity.
- **Expect**: The Fabric item runs. If it fails with 403, check the tenant setting that lets service principals call Fabric public APIs.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-dbt-job`: dbt job in Fabric Data Factory

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/data-factory/dbt-job-overview))
- **Mode**: Portal (manual)
- **Restrictions**: Adapters: Fabric DW, Fabric Lakehouse, Azure SQL DB, PostgreSQL, Snowflake (runtime V1.0, dbt Core 1.11); dbt Fusion 2.0.0 is Preview (separate row); no build caching; classic PAT for GitHub only
- **Do**: Create a dbt job (adapters: Fabric Warehouse, Lakehouse, Azure SQL, PostgreSQL, Snowflake) against a synthetic Fabric Warehouse and run it once.
- **Expect**: The run completes and models appear in the warehouse. There is no build caching, so rerunning rebuilds.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-opdg`: On-premises data gateway

- **Availability**: GA ([official article](https://learn.microsoft.com/data-integration/gateway/service-gateway-onprem))
- **Mode**: Local simulation
- **Restrictions**: Mirroring Oracle needs OPDG >= 3000.282.5
- **Do**: Run the local gateway version rule. In the portal, review the installed on-premises gateway version if you have a gateway; skip otherwise.
- **Expect**: Locally: one synthetic Oracle-mirroring gateway below 3000.282.5 is flagged. In the portal: your real gateway version is at least 3000.282.5 if you intend to mirror Oracle.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-opdg-update-softdelete`: On-premises gateway manual update option and soft delete

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/data-source-management))
- **Mode**: Local simulation
- **Restrictions**: Soft delete retains gateways 30 days by default
- **Do**: Run the local soft-delete retention check. In the portal, review the manual update option and soft delete settings (preview).
- **Expect**: Locally: only gateways deleted more than 30 days ago are purge-eligible. In the portal: a deleted test gateway is retained (default 30 days) before removal.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-vnet-gateway`: Virtual network data gateway

- **Availability**: GA ([official article](https://learn.microsoft.com/data-integration/vnet/overview))
- **Mode**: Local simulation
- **Restrictions**: P, F (F8+ recommended) and A4+ SKUs; not GCC L2 (GCC L4/L5 supported); OAuth2 token refresh limitation; 1,000 data sources per gateway
- **Do**: Run the local SKU rule. In the portal, create a virtual network data gateway only if you have a supported capacity SKU and a delegated subnet.
- **Expect**: Locally: A2 is flagged and F2 gets a size warning. In the portal: the gateway shows online.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-vnet-gateway-autoscale-modern-engine`: VNet gateway autoscaling and modern evaluation engine

- **Availability**: Public preview ([official article](https://learn.microsoft.com/data-integration/vnet/modern-evaluation-engine))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Do**: Open the VNet gateway settings and review autoscaling and the modern evaluation engine options (preview).
- **Expect**: The options are visible on the gateway; record the defaults before changing anything.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-connections-gateways-rest-apis`: REST APIs for connections and gateways

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/data-source-management))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Do**: The REST APIs for connections and gateways are in preview. This demo does NOT call them. Use the Manage connections and gateways page and compare with the official reference.
- **Expect**: No automation was run; record the API reference version you compared.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-pipelines-interval-schedule`: Pipeline interval-based schedule (tumbling-window style)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/pipeline-runs))
- **Mode**: Local simulation
- **Restrictions**: Preview; Window start/end trigger parameters; time-slice monitoring and backfill not yet available; cannot enable/disable/edit once created; up to 20 schedules per pipeline
- **Do**: Run the local hourly window model. In the portal, add an interval-based schedule (preview) with window start and end trigger parameters to the scratch pipeline.
- **Expect**: Locally: 24 hourly windows per day and failed-window blocking. In the portal: the schedule cannot be edited or disabled once created and at most 20 schedules fit on a pipeline, so create it on a throwaway pipeline.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-pipelines-activity-business-actions`: Business actions activity (Logic Apps connectors)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/business-actions-activity))
- **Mode**: Portal (manual)
- **Restrictions**: Prioritized subset of Logic Apps connectors only; uses Fabric connection framework; wait-for-completion polling
- **Do**: Add a Business actions activity (Logic Apps connector subset, preview) with a connection to a scratch mailbox.
- **Expect**: The activity waits for completion by polling and returns the connector output.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-pipelines-activity-fabric-actions`: Fabric actions activity (run any Fabric REST operation)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/fabric-actions-activity))
- **Mode**: Portal (manual)
- **Restrictions**: One operation per activity; runs as the Fabric connection identity; base URL https://api.fabric.microsoft.com; operations marked preview/beta in REST reference can change
- **Do**: Add a Fabric actions activity (preview) with the Fabric connection and choose one operation such as List Items.
- **Expect**: One operation runs per activity under the connection identity; the response is available as activity output.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-pipelines-activity-lakehouse-utility-suite`: Lakehouse Maintenance and Refresh SQL analytics endpoint activities

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/data-factory/lakehouse-maintenance-activity))
- **Mode**: Portal (manual)
- **Restrictions**: Maintenance activity: Optimize and Vacuum; not supported for schema-enabled lakehouses; not supported in Private Link workspaces; refresh activity can fail on lock contention. Neither article carries a stage banner (GA inferred from banner absence, moderate confidence)
- **Do**: Add Lakehouse Maintenance (Optimize, Vacuum) and Refresh SQL analytics endpoint activities against a non-schema lakehouse.
- **Expect**: Both succeed. Maintenance is not supported on schema-enabled lakehouses or in Private Link workspaces; refresh can fail on lock contention (rerun).
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-pipelines-activity-deactivate`: Deactivate activity (comment out activities)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/data-factory/activity-overview))
- **Mode**: Local simulation
- **Restrictions**: Mark as Succeeded/Failed/Skipped; excluded from validation; no stage banner (GA inferred)
- **Do**: Run the local deactivation check. In the portal, deactivate one activity and mark it Succeeded, Failed or Skipped.
- **Expect**: Locally: a deactivated activity does not run and its downstream proceeds per the chosen status. In the portal: the activity is excluded from validation.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-pipelines-activity-refresh-mlv`: Refresh materialized lake view activity (pipelines)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/refresh-materialized-lake-view-activity))
- **Mode**: Portal (manual)
- **Restrictions**: Overlaps analytics lane (materialized lake views); article not fetched, stage from tracker
- **Do**: Add the Refresh materialized lake view activity (preview) against a scratch lakehouse that already has a materialized lake view.
- **Expect**: The activity triggers a refresh. Overlaps the analytics bundle; the official article was not fetched in the matrix, so verify its stage first.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-dbt-fusion-preview`: dbt Fusion 2.0.0 engine in dbt job

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/dbt-v2-public-preview))
- **Mode**: Portal (manual)
- **Restrictions**: Adapters: Fabric Data Warehouse and Snowflake only; version 2.0.0-preview.218
- **Do**: Switch the dbt job engine to dbt Fusion 2.0.0 (preview, adapters: Fabric Data Warehouse and Snowflake only).
- **Expect**: The run uses the Fusion engine; any other adapter is not offered.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| Preview activity not in the palette | The feature is preview or not enabled in your region; record it as an observation, do not substitute another activity. |
| Pipeline run throttled (429) | Retry with Increasing Delay (see the retry-backoff row). This is activity retry, separate from capacity surge protection. |
| Airflow operator returns 403 | Check the service principal tenant setting and the identity's workspace role. |
| Smoke test cannot find the created item | Increase `--max-poll-seconds` once; if still missing, list the workspace in the portal and delete by id if it exists. |

## 💰 Cost bounds

Local simulation costs nothing. An empty pipeline item costs no run capacity; any pipeline you run, Airflow job or dbt job consumes capacity units while running. Keep runs to one execution each and pause the capacity afterwards. Smoke `budget_usd_max` must be 50 or less.

## 🧹 Cleanup

Remove only resource ids you created and wrote down. Never delete by wildcard or name pattern.

- Local: delete the `--out` folder.
- Smoke test: the script prints the created item id and deletes it after a display-name prefix check. If it was interrupted, delete the printed id by hand; never delete by listing and matching a pattern.
- Portal pipelines, Airflow job, dbt job: delete only the items you created, recorded by name and id in your run notes.
- Gateways: remove only gateways you created. Soft delete keeps a deleted gateway for 30 days by default (preview), so a removal is not immediate.
- Interval-based schedules cannot be edited or removed once created (preview): create them only on a throwaway pipeline and delete that pipeline.

## 🔗 Related

- [Data Factory pipeline orchestration](../../../../features/data-factory-pipeline-orchestration.md)
- [Pipeline Approval activity](../../../../features/pipeline-approval-activity.md)
- [Apache Airflow job](../../../../features/apache-airflow-job.md)
- [dbt in Fabric](../../../../features/dbt-fabric-integration.md)
- [VNet data gateway](../../../../features/vnet-data-gateway.md)
- [Gateway PowerShell automation](../../../../features/gateway-powershell-automation.md)
- [Tutorial 06: Data pipelines](../../../06-data-pipelines/README.md)
- [Tutorial 23: SHIR and data gateways](../../../23-shir-data-gateways/README.md)
- [Energy grid analytics use case](../../../../use-cases/energy-grid-analytics.md)
- [Use case: Commercial healthcare operations](../../../../use-cases/commercial-healthcare-operations.md)
- [Test plan for this demo](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `pipelines-orchestration-gateways`)
