# 🧪 Test Plan: Capability Refresh Intelligence 03 (eventhouse-operations-security)

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (10): `analytics-lakehouse-update-policies-accelerated-shortcuts`, `intel-eventhouse-kql-database-core`, `intel-eventhouse-update-policies-accelerated-shortcuts`, `intel-eventhouse-continuous-ingestion-azure-storage`, `intel-eventhouse-azure-monitor-ingestion`, `intel-eventhouse-entity-diagram`, `intel-eventhouse-security-opp-cmk-private-link`, `intel-eventhouse-endpoint-lakehouse-warehouse`, `intel-eventhouse-vector-search`, `intel-eventhouse-openai-plugins`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/generate_sample_inputs.py --out temp/eventhouse-operations-security` | `wrote ...` lines, exit 0 |
| 2 | `python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/local_validation.py` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/local_validation.py --inputs temp/eventhouse-operations-security` | same result from the pre-generated files |
| 4 | `python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/preflight.py` | `PREFLIGHT FAILED`, exit 2 |
| 5 | `python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 2 on 2026-12-04 (seed default):

```text
LOCAL SIMULATION - nothing here ran in Fabric
PASS  arg_max latest-per-equipment: pandas equals pure Python
PASS  hourly avg(temp_c) bins: 4 hourly bins for 240 minutes
PASS  6 equipment have a latest row
PASS  update policy: target rows == filtered source rows
PASS  update policy transactional + failing transform: source batch not stored
PASS  update policy non-transactional + failing transform: source stored, target empty
PASS  accelerated shortcut prerequisites accepted for external delta + acceleration
PASS  accelerated shortcut prerequisites rejected without acceleration
PASS  continuous ingestion: batch1 ingested once, re-scan is a no-op
PASS  continuous ingestion: new blobs picked up, nothing duplicated
PASS  monitor mapping keeps 4 columns and drops the extra one
PASS  entity diagram: every relationship column exists
PASS  entity diagram text is deterministic and has 3 edges
PASS  outbound access: allow-list verdicts match expectations
PASS  read-only endpoint: selects allowed, writes denied
PASS  CMK and workspace private link config present with placeholders only
PASS  vector search: top-1 is the note the query was derived from
PASS  vector search: scores sorted descending
PASS  openai plugin callout: only allow-listed endpoint is callable
PASS  coverage map equals the matrix row ids for the group
PASS  coverage map has all 10 row ids
PASS  README mentions every row id
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note.

- [ ] `analytics-lakehouse-update-policies-accelerated-shortcuts` (Public preview): Local: prerequisites accepted for external delta + acceleration and rejected without acceleration. Portal: the policy is accepted and target rows appear. Verify: Local `PASS  accelerated shortcut prerequisites accepted ...`.
- [ ] `intel-eventhouse-kql-database-core` (GA): Local: pandas arg_max equals pure Python, 4 hourly bins. Portal: the materialized view returns one latest row per equipment. Verify: Local `PASS  arg_max latest-per-equipment`; portal view row count is 6.
- [ ] `intel-eventhouse-update-policies-accelerated-shortcuts` (GA): Local: transactional failure stores nothing, non-transactional stores the source rows only. Portal: same behaviour from ingestion results. Verify: Local `PASS  update policy ...` (three checks).
- [ ] `intel-eventhouse-continuous-ingestion-azure-storage` (Public preview): Local: each blob is ingested once and a re-scan is a no-op. Portal: new blobs appear in the table, old ones are not duplicated. Verify: Local `PASS  continuous ingestion` (two checks); portal row count equals total rows in the blobs.
- [ ] `intel-eventhouse-azure-monitor-ingestion` (Public preview): Local: the mapping keeps four columns and drops the extra one. Portal: only if you own Azure Monitor resources. Verify: Local `PASS  monitor mapping keeps 4 columns`.
- [ ] `intel-eventhouse-entity-diagram` (GA): Local: every relationship column exists and the diagram text has three edges. Portal: the diagram shows the same relationships. Verify: Local `PASS  entity diagram` (two checks).
- [ ] `intel-eventhouse-security-opp-cmk-private-link` (GA): Local: allow-list verdicts match; CMK and Private Link config carry placeholders only. Portal: a blocked egress is reported as blocked. Verify: Local `PASS  outbound access: allow-list verdicts match expectations`.
- [ ] `intel-eventhouse-endpoint-lakehouse-warehouse` (GA): Local: selects are allowed, writes are denied. Portal: an insert is rejected. Verify: Local `PASS  read-only endpoint`.
- [ ] `intel-eventhouse-vector-search` (GA): Local: top-1 equals the note the query was derived from. Portal: the same note ranks first. Verify: Local `PASS  vector search: top-1 ...`.
- [ ] `intel-eventhouse-openai-plugins` (Public preview): Local: only the allow-listed endpoint is callable. Portal: a call to an unlisted endpoint is refused. Verify: Local `PASS  openai plugin callout: only allow-listed endpoint is callable`.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with Member or Admin on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: The cloud smoke test creates ONE Eventhouse named `smk-eventhouse-<run-id>` (Create Eventhouse API, long-running; a default KQL database is created with it), resolves its id by exact name, reads it back and deletes only that Eventhouse id. KQL, update policies, ingestion, vector search and security settings are portal or KQL-editor steps.

Manual checks after the run: the workspace contains no item whose name starts with `smk-` and your run id; the cost shown for the capacity for the period stays within the scope budget; every portal-only capability has its observation recorded in Section 2.
