# 🧪 Test Plan: Capability Refresh 08 (apps-writeback)

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (5): `dm-apps-rayfin-backend`, `dm-apps-functions-connectors-storage`, `dm-apps-anonymous-access`, `dm-translytical-task-flows`, `dm-udf-scheduled`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/generate_sample_inputs.py --out temp/apps-writeback` | `wrote ...` lines, exit 0 |
| 2 | `python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/local_validation.py` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/local_validation.py --inputs temp/apps-writeback` | same result from the pre-generated files |
| 4 | `python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/preflight.py` | `PREFLIGHT FAILED`, exit 2 |
| 5 | `python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 2 on 2026-12-04 (seed default):

```text
LOCAL SIMULATION - nothing here ran in Fabric
PASS  30 inspections, 62 requests (60 + 2 replays)
PASS  outcome counts match golden
PASS  every request accounted for exactly once
PASS  no row left in an illegal status
PASS  version bumped once per applied write
INFO  final-state digest cfdf1a90fade (deterministic for seed 4123)
PASS  15-min schedule fires 96 times/day
PASS  overlap guard skips firings while a 20-min run is active
PASS  anonymous view hides unpublished rows
PASS  anonymous view hides severity/version/published columns
PASS  lakehouse is read-only, warehouse and SQL database are writable
PASS  coverage map has all 5 row ids
PASS  README mentions every row id
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note.

- [ ] `dm-apps-rayfin-backend` (Public preview): Fabric SSO works only after deployment. Capacity or a Pro workspace is required.
- [ ] `dm-apps-functions-connectors-storage` (Public preview): Locally: lakehouse reads go through the SQL endpoint and are read-only; warehouse and SQL database allow read/write. In the portal: the same split.
- [ ] `dm-apps-anonymous-access` (Public preview): Locally: only published rows and the 4 allowed columns are visible. In the portal: unauthenticated users see the same subset and nothing else.
- [ ] `dm-translytical-task-flows` (GA): Locally: 13 applied, 10 stale, 28 illegal transitions, 9 unknown ids and 2 replays rejected without changing data. In the portal: an invalid request returns an error and the table is unchanged.
- [ ] `dm-udf-scheduled` (Public preview): Locally: 96 firings per day, 48 when each run takes 20 minutes and overlapping firings are skipped. In the portal: the run history shows the cadence.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with Member or Admin on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: The cloud smoke test is READ-ONLY (list items in the approved workspace). Fabric Apps, anonymous access, the translytical button and scheduled user data functions have no REST operation used here, so they are portal-only.

Manual checks after the run: the workspace contains no item whose name starts with `smk-` and your run id; the cost shown for the capacity for the period stays within the scope budget; every portal-only capability has its observation recorded in Section 2.
