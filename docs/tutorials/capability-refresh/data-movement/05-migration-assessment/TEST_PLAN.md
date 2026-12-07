# 🧪 Test Plan: Capability Refresh 05 (migration-assessment)

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (7): `dm-dataflow-mdf-transforms`, `dm-dataflow-mdf-upgrade`, `dm-dataflow-gen1-upgrade-wizard`, `dm-adf-migration-assessment`, `dm-synapse-ai-migration-skills`, `dm-warehouse-migration-assistant-teradata`, `dm-adf-factory-item-view-in-fabric`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/generate_sample_inputs.py --out temp/migration-assessment` | `wrote ...` lines, exit 0 |
| 2 | `python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/local_validation.py` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/local_validation.py --inputs temp/migration-assessment` | same result from the pre-generated files |
| 4 | `python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/preflight.py` | `PREFLIGHT FAILED`, exit 2 |
| 5 | `python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 2 on 2026-12-04 (seed default):

```text
LOCAL SIMULATION - nothing here ran in Fabric
PASS  row counts 40/12/30
PASS  assess precedes first mutating phase
PASS  inventory and assess are read-only
PASS  ADF classification matches golden
PASS  Teradata triage matches golden
PASS  mapping data flows present (8)
PASS  some MDF assets flagged for redesign (unsupported transform)
PASS  trigger/runtime exclusions all classified needs_redesign
PASS  Gen1 upgrade retains id/name/schedule/connections
PASS  coverage map has all 7 row ids
PASS  README mentions every row id
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note.

- [ ] `dm-dataflow-mdf-transforms` (GA): Locally: assets using a transform outside the stand-in supported set are flagged `needs_redesign`. In the portal: record which transforms the official article lists and compare with your own flow; note the Spark-based pricing and networking caveats.
- [ ] `dm-dataflow-mdf-upgrade` (GA): Locally: `assess` precedes the first mutating phase. In the portal: only eligible pipelines are offered; ineligible ones are reported, not silently converted.
- [ ] `dm-dataflow-gen1-upgrade-wizard` (Public preview): Locally: id, name, schedule and connection count are unchanged. In the portal: the upgraded item keeps its id, name, schedule and connections, as the official article states; record any difference.
- [ ] `dm-adf-migration-assessment` (Public preview): Locally: 4 ready, 12 ready with follow-up, 24 need redesign (golden for seed 4120). In the portal: an assessment report appears before any pipeline is created in Fabric.
- [ ] `dm-synapse-ai-migration-skills` (Public preview): A read-only assessment output exists and no Fabric item was created by it.
- [ ] `dm-warehouse-migration-assistant-teradata` (Public preview): Locally: 18 auto-candidates (plain tables/views), 12 manual review (procedures, macros, vendor-specific SQL). In the portal: the assistant reports per-object conversion status for the synthetic DDL.
- [ ] `dm-adf-factory-item-view-in-fabric` (Public preview): Viewing consumes no Fabric capacity and execution/billing stay in ADF. Self-hosted, managed VNet and SSIS runtimes, tumbling-window and custom event triggers and long-tail connectors are listed as not upgraded; schedule and storage-event triggers would arrive disabled.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with Member or Admin on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: The cloud smoke test for this group is READ-ONLY: it lists items in the approved workspace to prove reachability. Every migration step is portal-only because no REST API is documented for the assessment tools; none is invented.

Manual checks after the run: the workspace contains no item whose name starts with `smk-` and your run id; the cost shown for the capacity for the period stays within the scope budget; every portal-only capability has its observation recorded in Section 2.
