# 🧪 Test Plan: Capability Refresh 07 (operational-databases-hub)

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (13): `dm-migration-assistant-sql-database`, `dm-sqldb-core`, `dm-sqldb-vector-indexes`, `dm-sqldb-change-event-streaming`, `dm-sqldb-data-virtualization`, `dm-sqldb-max-vcores-skills-privatelinks`, `dm-cosmosdb-in-fabric`, `dm-horizondb-core`, `dm-horizondb-mirroring-federation-copyjob`, `dm-database-hub`, `dm-database-hub-agents`, `dm-database-hub-telemetry-adx`, `dm-horizondb-ai-extensions`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/generate_sample_inputs.py --out temp/operational-databases-hub` | `wrote ...` lines, exit 0 |
| 2 | `python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/local_validation.py` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/local_validation.py --inputs temp/operational-databases-hub` | same result from the pre-generated files |
| 4 | `python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/preflight.py` | `PREFLIGHT FAILED`, exit 2 |
| 5 | `python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 2 on 2026-12-04 (seed default):

```text
LOCAL SIMULATION - nothing here ran in Fabric
PASS  nearest neighbour is the planted note
PASS  vector dimension consistent
PASS  29 delivered events incl. 5 duplicates
PASS  consumer ends with last update per key (seq 3k)
PASS  hub inventory excludes unsupported engines
PASS  perf page only for monitoring-enabled resources
PASS  p95 per query hash is within observed range
PASS  validation precedes provisioning
PASS  stand-in pre-check flags exactly 2 objects
PASS  HorizonDB region/capacity are unconfirmed placeholders
PASS  HorizonDB creation is portal-only and preview off by default
PASS  extension list is requested, never assumed present
PASS  coverage map has all 13 row ids
PASS  README mentions every row id
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note.

- [ ] `dm-migration-assistant-sql-database` (GA): Locally: validation precedes provisioning and 2 stand-in objects are flagged. In the portal: the assistant reports findings before provisioning.
- [ ] `dm-sqldb-core` (GA): The database appears with its SQL analytics endpoint and OneLake replica. Delete only the database id you created.
- [ ] `dm-sqldb-vector-indexes` (GA): Locally: the planted note N-017 is top-1. In the portal: a vector search returns the same planted row; the local brute-force version is a stand-in, not an index.
- [ ] `dm-sqldb-change-event-streaming` (Public preview): Locally: 5 duplicate deliveries ignored and last write per key wins. In the portal: CloudEvents arrive at the destination.
- [ ] `dm-sqldb-data-virtualization` (Public preview): A query over the file returns its rows.
- [ ] `dm-sqldb-max-vcores-skills-privatelinks` (Public preview): Settings are visible; do not enable private links on a shared workspace.
- [ ] `dm-cosmosdb-in-fabric` (GA): The database is created, with no CMK or Private Link, and a 25 container cap. The stage is inferred from banner absence (moderate confidence).
- [ ] `dm-horizondb-core` (Public preview): Locally: region and capacity stay `<unconfirmed>` placeholders and creation is portal-only. In the portal: record the region you were offered; only the creating Entra user can connect and there is no superuser.
- [ ] `dm-horizondb-mirroring-federation-copyjob` (Public preview): Only possible if HorizonDB exists in your tenant; record the preview limits you hit.
- [ ] `dm-database-hub` (GA): Locally: 16 of 28 resources are hub-eligible; Cosmos DB in Fabric, mirrored databases and Fabric Data Warehouse are excluded. In the portal: resources of supported engines appear after provider registration.
- [ ] `dm-database-hub-agents` (Public preview): The agent returns manual responses only; record the preview limits.
- [ ] `dm-database-hub-telemetry-adx` (Public preview): Locally: p95 per query hash lies within the observed range. In the portal: Azure SQL Database needs Enable Performance Monitoring; elastic pools, managed instance and Fabric SQL DB lack the Performance page.
- [ ] `dm-horizondb-ai-extensions` (Public preview): An extension being present does not mean a model endpoint exists; the set varies by preview environment.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with Member or Admin on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: The cloud smoke test creates ONE SQL database named `smk-operational-<run-id>` (documented `sqldatabases` endpoint), resolves its id by exact name with a bounded poll, verifies it with Get Item and deletes that exact id. Cosmos DB, HorizonDB and Database Hub steps are portal-only; HorizonDB is never created by script.

Manual checks after the run: the workspace contains no item whose name starts with `smk-` and your run id; the cost shown for the capacity for the period stays within the scope budget; every portal-only capability has its observation recorded in Section 2.
