# 🧪 Test Plan: Capability Refresh 06 (pipelines-orchestration-gateways)

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (23): `dm-pipelines-core`, `dm-pipelines-approval-activity`, `dm-pipelines-conditional-retries`, `dm-pipelines-retry-backoff`, `dm-pipelines-level-dependencies`, `dm-pipelines-invoke-ssis`, `dm-pipelines-adaptive-performance`, `dm-connections-recency-sharepoint-picker`, `dm-airflow-job`, `dm-airflow-fabric-item-operators`, `dm-dbt-job`, `dm-opdg`, `dm-opdg-update-softdelete`, `dm-vnet-gateway`, `dm-vnet-gateway-autoscale-modern-engine`, `dm-connections-gateways-rest-apis`, `dm-pipelines-interval-schedule`, `dm-pipelines-activity-business-actions`, `dm-pipelines-activity-fabric-actions`, `dm-pipelines-activity-lakehouse-utility-suite`, `dm-pipelines-activity-deactivate`, `dm-pipelines-activity-refresh-mlv`, `dm-dbt-fusion-preview`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/generate_sample_inputs.py --out temp/pipelines-orchestration-gateways` | `wrote ...` lines, exit 0 |
| 2 | `python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/local_validation.py` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/local_validation.py --inputs temp/pipelines-orchestration-gateways` | same result from the pre-generated files |
| 4 | `python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/preflight.py` | `PREFLIGHT FAILED`, exit 2 |
| 5 | `python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 2 on 2026-12-04 (seed default):

```text
LOCAL SIMULATION - nothing here ran in Fabric
PASS  dependency order respected
PASS  fixed retry: 2 failures x 30s waited
PASS  increasing delay total within documented ranges
PASS  range doubles then caps at max
PASS  conditional retry stops on non-matching code (401), waited once
PASS  downstream of failed activity is Skipped
PASS  deactivated activity does not run and unblocks downstream
PASS  custom run condition: east/2026-09-19 stays blocked (validate missing)
PASS  custom run condition: every dimension value evaluated once
PASS  window coverage blocked while hour 13 failed
PASS  window coverage unblocks after the failed window is rerun
PASS  OPDG Oracle-mirroring version rule flags old builds
PASS  soft delete: only items past 30 days are purge-eligible
PASS  VNet gateway SKU rule flags A2
PASS  VNet F2 gets a size warning (F8+ recommended)
PASS  coverage map has all 23 row ids
PASS  README mentions every row id
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note.

- [ ] `dm-pipelines-core` (GA): Locally: dependents never run before their dependencies. In the portal: the run's activity order in monitoring matches the canvas dependencies.
- [ ] `dm-pipelines-approval-activity` (Public preview): The run pauses at the activity until the approver responds; the approval outcome appears in the activity output.
- [ ] `dm-pipelines-conditional-retries` (Public preview): Locally: a 401 failure is not retried, but the retry interval is still waited once before the condition is evaluated. In the portal: the same ordering (interval first, then condition) per the official note.
- [ ] `dm-pipelines-retry-backoff` (GA): Locally: each wait falls inside the documented doubling range and caps at the maximum. In the portal: observed gaps between attempts fall inside the same ranges (random within range).
- [ ] `dm-pipelines-level-dependencies` (Public preview): Locally: the downstream stays blocked when one upstream run for a dimension value is missing, runs once per value, and window coverage unblocks only after the failed hourly window is rerun. In the portal: the blocked state is visible in pipeline monitoring.
- [ ] `dm-pipelines-invoke-ssis` (Public preview): Without SSIS package hosting the activity cannot be configured; record that outcome. Nothing is created for you by this repo.
- [ ] `dm-pipelines-adaptive-performance` (Public preview): Record what the activity output reports; do not claim a speed-up without a before/after measurement.
- [ ] `dm-connections-recency-sharepoint-picker` (Public preview): Recency properties are visible on connections; the picker lists sites you can access.
- [ ] `dm-airflow-job` (GA): The job starts and the DAG run is visible. Not available on Free or PPU workspaces; private/virtual networks are not supported.
- [ ] `dm-airflow-fabric-item-operators` (GA): The Fabric item runs. If it fails with 403, check the tenant setting that lets service principals call Fabric public APIs.
- [ ] `dm-dbt-job` (GA): The run completes and models appear in the warehouse. There is no build caching, so rerunning rebuilds.
- [ ] `dm-opdg` (GA): Locally: one synthetic Oracle-mirroring gateway below 3000.282.5 is flagged. In the portal: your real gateway version is at least 3000.282.5 if you intend to mirror Oracle.
- [ ] `dm-opdg-update-softdelete` (Public preview): Locally: only gateways deleted more than 30 days ago are purge-eligible. In the portal: a deleted test gateway is retained (default 30 days) before removal.
- [ ] `dm-vnet-gateway` (GA): Locally: A2 is flagged and F2 gets a size warning. In the portal: the gateway shows online.
- [ ] `dm-vnet-gateway-autoscale-modern-engine` (Public preview): The options are visible on the gateway; record the defaults before changing anything.
- [ ] `dm-connections-gateways-rest-apis` (Public preview): No automation was run; record the API reference version you compared.
- [ ] `dm-pipelines-interval-schedule` (Public preview): Locally: 24 hourly windows per day and failed-window blocking. In the portal: the schedule cannot be edited or disabled once created and at most 20 schedules fit on a pipeline, so create it on a throwaway pipeline.
- [ ] `dm-pipelines-activity-business-actions` (Public preview): The activity waits for completion by polling and returns the connector output.
- [ ] `dm-pipelines-activity-fabric-actions` (Public preview): One operation runs per activity under the connection identity; the response is available as activity output.
- [ ] `dm-pipelines-activity-lakehouse-utility-suite` (GA): Both succeed. Maintenance is not supported on schema-enabled lakehouses or in Private Link workspaces; refresh can fail on lock contention (rerun).
- [ ] `dm-pipelines-activity-deactivate` (GA): Locally: a deactivated activity does not run and its downstream proceeds per the chosen status. In the portal: the activity is excluded from validation.
- [ ] `dm-pipelines-activity-refresh-mlv` (Public preview): The activity triggers a refresh. Overlaps the analytics bundle; the official article was not fetched in the matrix, so verify its stage first.
- [ ] `dm-dbt-fusion-preview` (Public preview): The run uses the Fusion engine; any other adapter is not offered.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with Member or Admin on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: The cloud smoke test creates ONE empty data pipeline named `smk-pipelines-<run-id>` using the documented Items API, verifies it, and deletes that exact item id. Gateway, Airflow, dbt and every preview activity are portal-only; the preview connections/gateways REST API is deliberately not called.

Manual checks after the run: the workspace contains no item whose name starts with `smk-` and your run id; the cost shown for the capacity for the period stays within the scope budget; every portal-only capability has its observation recorded in Section 2.
