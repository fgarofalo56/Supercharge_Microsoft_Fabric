# 🧪 Test Plan: Capability Refresh Intelligence 06 (iq-ontology-graph-plan-twin)

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (12): `intel-iq-workload-overview`, `intel-iq-ontology`, `intel-iq-ontology-integrations`, `intel-iq-graph-item`, `intel-iq-graph-nl2gql-data-agent`, `intel-iq-plan`, `intel-iq-plan-native-engine`, `intel-digital-twin-builder-core`, `intel-iq-ontology-agent`, `intel-iq-ontology-import-export-versions`, `intel-iq-ontology-graph-materialization`, `intel-iq-plan-components`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network, no model calls.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/generate_sample_inputs.py --out temp/iq-ontology-graph-plan-twin` | `wrote ...` lines, exit 0 |
| 2 | `python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/local_validation.py --inputs temp/iq-ontology-graph-plan-twin` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/preflight.py` (no `FABRIC_*` or `AZURE_*` variables set) | `PREFLIGHT FAILED`, exit 2 |
| 4 | `python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 1 and step 2 on 2026-12-04 (default seed):

```text
wrote {out-dir}/access.json (205 bytes)
wrote {out-dir}/agencies.json (116 bytes)
wrote {out-dir}/awards.json (2693 bytes)
wrote {out-dir}/budget.json (258 bytes)
wrote {out-dir}/drivers.json (152 bytes)
wrote {out-dir}/ontology.json (1520 bytes)
wrote {out-dir}/programs.json (383 bytes)
wrote {out-dir}/proposals.json (212 bytes)
wrote {out-dir}/recipients.json (949 bytes)
wrote {out-dir}/stages.json (114 bytes)
wrote {out-dir}/tables.json (259 bytes)
wrote {out-dir}/twin.json (974 bytes)
LOCAL SIMULATION - nothing here ran in Fabric
PASS  stage map: ontology and graph preview, plan and operations agent GA
PASS  ontology schema and bindings valid
PASS  validator catches an unknown entity and an unbound column
PASS  TotalAwarded metric equals independent sum
PASS  BFS reachability equals join-based recipients per agency
PASS  every agency reaches at least one recipient
PASS  restricted role sees fewer recipients (9 < 13)
PASS  schema-only graph has zero instance nodes
PASS  opt-in materialization yields one node per bound row
PASS  program budgets sum to the total
PASS  scenario totals equal base times factor
PASS  loop and aggregate totals agree (native engine model)
PASS  driver tree: units x price equals reported revenue
PASS  write-back rows reconcile to the sheet total
PASS  twin mappings match entity properties and time series are numeric
PASS  twin relationship endpoints exist
PASS  Autoscale Billing for Spark is off for the twin workspace
PASS  approved proposal adds its entity, unapproved does not
PASS  export then import restores entities and relationships
PASS  import into a non-empty ontology is refused
PASS  coverage map has all 12 row ids of the group
PASS  README mentions every row id (missing: [])
PASS  README carries an availability label for every row
PASS  no row in this group is advertised as runnable while deprecated
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note. Check grounding, permissions and schema or bounded metrics; do not compare exact answer text.

- [ ] `intel-iq-workload-overview` (Public preview): Locally: the stage map has ontology and graph as preview and plan as GA. In the portal: record the labels you see; the workload itself is labelled preview, so do not describe the whole workload as GA.
- [ ] `intel-iq-ontology` (Public preview): Locally: every relationship endpoint exists, every key and bound column exists in its table, and the total-awarded metric matches an independent computation. In the portal: the bindings validate and the preview shows instances; operations agents are not supported with a semantic-model-bound ontology (known issue).
- [ ] `intel-iq-ontology-integrations` (Public preview): Locally: an agent answering over the ontology may only count recipients whose source rows the role can read. In the portal: the restricted user gets a smaller count than the owner, with the same schema; the ontology MCP server row is covered in the Copilot walkthrough.
- [ ] `intel-iq-graph-item` (Public preview): Locally: breadth-first reachability and a join-based count give the same recipients per agency. In the portal: the graph is a separate OneLake item (not a feature of the ontology item) and the GQL result has the same column schema; record the region and compute limits you meet.
- [ ] `intel-iq-graph-nl2gql-data-agent` (Public preview): The agent returns a GQL query and a result with the same columns as your hand-written query. Compare schema and counts, not wording. It uses Copilot and AI capacity.
- [ ] `intel-iq-plan` (GA): Locally: allocations sum to the total within one cent and scenario totals equal base times growth. In the portal: the planning sheet totals match the local numbers for the same inputs.
- [ ] `intel-iq-plan-native-engine` (Public preview): Locally: a loop and a vectorized-style sum give the same totals. In the portal: totals before and after switching the engine are identical for the same inputs; if they differ, record it as a preview defect.
- [ ] `intel-digital-twin-builder-core` (Public preview): Locally: every mapped property exists, time-series properties are numeric, relationship endpoints exist, and Autoscale Billing for Spark is off. In the portal: the explorer shows the twin instances; the item is not compatible with Autoscale Billing for Spark.
- [ ] `intel-iq-ontology-agent` (Public preview): Locally: an unapproved proposal never changes the ontology; an approved one adds exactly its items. In the portal: nothing changes until you accept the proposal.
- [ ] `intel-iq-ontology-import-export-versions` (Public preview): Locally: export then import into an empty ontology restores the same entity and relationship sets; import into a non-empty ontology is refused; versions are named in order. In the portal: import only works into an empty ontology.
- [ ] `intel-iq-ontology-graph-materialization` (Public preview): Locally: the schema-only graph holds zero instance nodes until you opt in, then node count equals the bound row count. In the portal: no instance data appears until you materialize.
- [ ] `intel-iq-plan-components` (GA): Locally: the driver tree recomputes revenue as units times price and write-back rows reconcile to the sheet total. In the portal: components render over the same data; read the known-limitations page before relying on write-back.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, optional `max_model_calls` of 20 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with at least Viewer on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: one `step N list <ItemType> -> HTTP 200, <count> item(s)` line per item type (Ontology, GraphModel, GraphQuerySet, Plan, DigitalTwinBuilder); the script then repeats the manual portal and notebook steps. It creates and deletes nothing. Model calls stay at zero unless you add `--allow-model-calls N` within the approved cap, and even then the script only prints notebook steps.

Manual checks after the run: the capacity cost for the period stays within the scope budget; Copilot and AI capacity usage matches the number of questions you asked; every portal-only capability has its observation recorded in Section 2.
