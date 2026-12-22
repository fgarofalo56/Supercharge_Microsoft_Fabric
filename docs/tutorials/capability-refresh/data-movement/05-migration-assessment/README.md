# 🧭 Capability Refresh 05: Migration Assessment: Mapping Data Flows, ADF/Synapse, Teradata

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Data movement

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **Data movement** › **Migration Assessment**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud). Part B lists **portal steps** with expected observations taken from the official articles. 5 of 7 capabilities here are **public preview**; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

An insurance claims analytics team runs claims pipelines in Azure Data Factory, a few legacy Dataflow Gen1 items and a Teradata claims schema. Before touching anything they need an inventory and a read-only assessment that says which assets move as-is, which move with follow-up and which need redesign. The synthetic estate here has 40 ADF assets (8 are mapping data flows), 12 Gen1 dataflows and 30 Teradata objects. All names are synthetic asset codes; nothing is hashed because nothing is personal.

Use-case page: [Insurance claims analytics](../../../../use-cases/insurance-claims-analytics.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `dm-dataflow-mdf-transforms` | Mapping Data Flow transforms in Dataflow Gen2 | **GA** | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms) |
| `dm-dataflow-mdf-upgrade` | Built-in Mapping Data Flow migration experience (ADF/Synapse pipelines) | **GA** | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms-upgrade) |
| `dm-dataflow-gen1-upgrade-wizard` | Upgrade Dataflow Gen1 to Gen2 with the Upgrade Wizard | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/migrate-to-dataflow-gen2-using-upgrade-wizard) |
| `dm-adf-migration-assessment` | Fabric Migration Assessment for Data Factory (ADF pipelines) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/how-to-upgrade-your-azure-data-factory-pipelines-to-fabric-data-factory) |
| `dm-synapse-ai-migration-skills` | AI-assisted Synapse to Fabric migration skills | **Public preview** | [Learn](https://learn.microsoft.com/fabric/fundamentals/skills-for-fabric-overview) |
| `dm-warehouse-migration-assistant-teradata` | Fabric Migration Assistant for Data Warehouse (Teradata) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-warehouse/migration-assistant) |
| `dm-adf-factory-item-view-in-fabric` | View in Fabric (Preview): Azure Data Factory item in a Fabric workspace and Start upgrade | **Public preview** | [Learn](https://learn.microsoft.com/fabric/data-factory/how-to-upgrade-your-azure-data-factory-pipelines-to-fabric-data-factory) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | Any region that offers your Fabric capacity. Assessment features are tied to the workspace capacity region; use the region of your scratch workspace. |
| SKU | An F SKU capacity for the scratch workspace. Viewing an ADF factory in Fabric consumes no capacity; running anything does. Teradata Migration Assistant runs in a Fabric Warehouse (capacity needed). |
| License | Fabric license for the person using the portal steps (required for View in Fabric). |
| Tenant settings | None named by the matrix rows. If a portal step is blocked, record the admin setting the message names. |
| Permissions | Contributor or Member on the scratch workspace; Reader on the throwaway ADF factory and Synapse workspace. No write access to production factories. |

Tools (local): Python 3.11.5 or later with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; the simulation itself uses only the standard library). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data. A pass here means the logic of the demo is sound; it says nothing about the service.

**Step A1. Generate deterministic inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file; running it twice produces byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/migration-assessment`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/local_validation.py
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, and the exit code is 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. This is the intended behaviour with no configuration. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned REST calls each with its documentation link, the portal-only steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test for this group is READ-ONLY: it lists items in the approved workspace to prove reachability. Every migration step is portal-only because no REST API is documented for the assessment tools; none is invented.

To run the cloud smoke test you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script polls with a bounded timeout, retries only 429/503 and deletes only the id it created.

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `dm-dataflow-mdf-transforms`: Mapping Data Flow transforms in Dataflow Gen2

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms))
- **Mode**: Local simulation
- **Restrictions**: Spark-based; MDF transform networking limitations apply; Dataflow Gen2 pricing
- **Do**: Run the local classifier on the 8 synthetic mapping-data-flow assets. In the portal, open a Dataflow Gen2 on a scratch workspace and review the mapping data flow transform list described in the official article.
- **Expect**: Locally: assets using a transform outside the stand-in supported set are flagged `needs_redesign`. In the portal: record which transforms the official article lists and compare with your own flow; note the Spark-based pricing and networking caveats.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-dataflow-mdf-upgrade`: Built-in Mapping Data Flow migration experience (ADF/Synapse pipelines)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms-upgrade))
- **Mode**: Local simulation
- **Restrictions**: Only eligible pipelines; unsupported transformations need redesign; run assessment before migration
- **Do**: Run the local assess-first plan. In the portal, use the built-in Mapping Data Flow migration experience only on an ADF/Synapse pipeline you created for this demo, and only after the assessment step.
- **Expect**: Locally: `assess` precedes the first mutating phase. In the portal: only eligible pipelines are offered; ineligible ones are reported, not silently converted.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-dataflow-gen1-upgrade-wizard`: Upgrade Dataflow Gen1 to Gen2 with the Upgrade Wizard

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/migrate-to-dataflow-gen2-using-upgrade-wizard))
- **Mode**: Local simulation
- **Restrictions**: In-place; retains IDs, names, schedules, connections
- **Do**: Run the local in-place upgrade model. In the portal, run the Upgrade Wizard on a COPY of a synthetic Gen1 dataflow (preview).
- **Expect**: Locally: id, name, schedule and connection count are unchanged. In the portal: the upgraded item keeps its id, name, schedule and connections, as the official article states; record any difference.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-adf-migration-assessment`: Fabric Migration Assessment for Data Factory (ADF pipelines)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/how-to-upgrade-your-azure-data-factory-pipelines-to-fabric-data-factory))
- **Mode**: Local simulation
- **Restrictions**: Assess before migrate; read-only assessment first
- **Do**: Run the local classifier on the 40 synthetic ADF assets, then run the READ-ONLY Fabric Migration Assessment for Data Factory (preview) against a throwaway factory.
- **Expect**: Locally: 4 ready, 12 ready with follow-up, 24 need redesign (golden for seed 4120). In the portal: an assessment report appears before any pipeline is created in Fabric.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-synapse-ai-migration-skills`: AI-assisted Synapse to Fabric migration skills

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/fundamentals/skills-for-fabric-overview))
- **Mode**: Portal (manual)
- **Restrictions**: Command line + REST; read-only assessment step; lift-and-shift vs modernize
- **Do**: Follow the Skills for Fabric overview (command line plus REST) for the assessment step only, against a scratch Synapse workspace. Choose lift-and-shift or modernize and write the choice down. Do not run any apply step.
- **Expect**: A read-only assessment output exists and no Fabric item was created by it.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-warehouse-migration-assistant-teradata`: Fabric Migration Assistant for Data Warehouse (Teradata)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-warehouse/migration-assistant))
- **Mode**: Local simulation
- **Restrictions**: none observed
- **Do**: Run the local object triage on 30 synthetic Teradata object names, then open the Migration Assistant in a Fabric Warehouse and feed it synthetic DDL only (preview).
- **Expect**: Locally: 18 auto-candidates (plain tables/views), 12 manual review (procedures, macros, vendor-specific SQL). In the portal: the assistant reports per-object conversion status for the synthetic DDL.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-adf-factory-item-view-in-fabric`: View in Fabric (Preview): Azure Data Factory item in a Fabric workspace and Start upgrade

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/data-factory/how-to-upgrade-your-azure-data-factory-pipelines-to-fabric-data-factory))
- **Mode**: Local simulation
- **Restrictions**: Needs Fabric license and capacity; viewing consumes no capacity and execution/billing stay in ADF; SHIR, managed VNet IR, SSIS IR, tumbling-window and custom event triggers, long-tail connectors not upgraded; schedule/storage-event triggers upgrade disabled
- **Do**: Run the local trigger/runtime exclusion check. In the portal, open the throwaway ADF factory as an item in a Fabric workspace (View in Fabric, preview) and inspect, without choosing Start upgrade.
- **Expect**: Viewing consumes no Fabric capacity and execution/billing stay in ADF. Self-hosted, managed VNet and SSIS runtimes, tumbling-window and custom event triggers and long-tail connectors are listed as not upgraded; schedule and storage-event triggers would arrive disabled.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| Assessment shows no results | Confirm the factory is visible as an item in the workspace and that you have Reader on it; rerun the read-only assessment. |
| Upgrade Wizard greyed out | It is preview; confirm the workspace has the dataflow in Gen1 form and that you own it. Use a copy. |
| Local validation fails on golden counts | Regenerate with the default seed; golden values are pinned to seed 4120. Do not edit the golden values to make it pass. |

## 💰 Cost bounds

No capacity is consumed by the local simulation. Portal steps run on the scratch capacity; keep it paused when idle. Smoke scope `budget_usd_max` must be 50 or less (preflight enforces the cap).

## 🧹 Cleanup

Remove only resource ids you created and wrote down. Never delete by wildcard or name pattern.

- Local: delete the folder you passed to `--out` (default `sample_inputs/generated/`).
- ADF: delete only the throwaway factory you created for this demo (record its resource id in your notes). Do not delete by name pattern.
- Fabric: delete only the upgraded copy items you created, by item id. Never run Start upgrade against a factory you do not own.
- Teradata: drop only the scratch warehouse you created for the Migration Assistant, by id.

## 🔗 Related

- [Dataflow Gen2 migration and upgrade](../../../../features/dataflow-gen2-migration-and-upgrade.md)
- [Tutorial 41: Synapse to Fabric](../../../41-synapse-to-fabric/README.md)
- [Tutorial 10: Teradata migration](../../../10-teradata-migration/README.md)
- [Migration patterns](../../../../best-practices/migration-patterns.md)
- [Use case: Insurance claims analytics](../../../../use-cases/insurance-claims-analytics.md)
- [Test plan for this demo](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `migration-assessment`)
