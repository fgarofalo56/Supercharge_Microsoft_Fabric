# 🧪 Data movement 04: Dataflow Gen2 authoring, diagnostics and AI-assisted authoring

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Data movement](../index.md) | **Rows covered:** 14 (8 public preview) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

A lending analytics team receives a monthly extract of small-business guaranteed loans with duplicate loan ids, padded state codes and a few unparseable amounts. A Dataflow Gen2 cleans the extract (types, trim, dedupe), aggregates by state, and loads a lakehouse table whose name depends on the fiscal year. The synthetic extract has 412 raw rows (400 distinct loans, 12 exact duplicates, 7 bad amounts, 25 padded states) across six states.

Related use case: [Small Business Lending Analytics](../../../../use-cases/small-business-lending-analytics.md). Related feature pages: [Dataflow Gen2 feature page](../../../../features/dataflow-gen2.md); [Dataflow Gen2 AI prompt transform](../../../../features/dataflow-gen2-ai-prompt-transform.md); [Dataflow Gen2 migration and upgrade](../../../../features/dataflow-gen2-migration-and-upgrade.md); [Best practices: dataflows](../../../../best-practices/06-dataflows.md).

## 📋 Capabilities covered

| Row id | Capability | Availability (2026-12-04) | Official source |
|---|---|---|---|
| `dm-pipelines-mcp` | Data Factory MCP (Dataflow Gen2 authoring by AI assistants) | Public preview | [Learn](https://github.com/microsoft/fabric-data-factory-mcp) |
| `dm-dataflow-gen2-core` | Dataflow Gen2 (Power Query ETL, destinations, incremental refresh) | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflows-gen2-overview) |
| `dm-dataflow-partitioned-compute` | Partitioned compute for Dataflow Gen2 | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-partitioned-compute) |
| `dm-dataflow-new-destinations` | Dataflow Gen2 new destinations (Excel workbook, Snowflake) | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-data-destinations-excel-advanced) |
| `dm-dataflow-optimized-lakehouse-copy` | Optimized Dataflow copy to lakehouse | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-staged-data-options) |
| `dm-dataflow-my-queries` | My Queries (personal reusable queries) | GA | [Learn](https://aka.ms/DFGen2MySharedQueries) |
| `dm-dataflow-shared-queries` | Shared queries in Dataflow Gen2 | Public preview | [Learn](https://aka.ms/DFGen2MySharedQueries) |
| `dm-dataflow-diagnostics-download` | Dataflow diagnostics download | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflows-gen2-monitor) |
| `dm-dataflow-monitoring-hub-details` | Dataflow refresh details in Monitoring hub | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflows-gen2-monitor) |
| `dm-dataflow-destination-expressions-schema` | Dataflow dynamic destination expressions and dynamic warehouse schema | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-dynamic-expression-editor-data-destinations) |
| `dm-dataflow-public-api-parameters` | Dataflow Gen2 public APIs and public parameter values for refresh | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-public-apis) |
| `dm-dataflow-authoring-enhancements` | Dataflow authoring enhancements: advanced edit for destination queries, data visuals, offset transform, custom sort, recent data, send email, query-result backup | Public preview | [Learn](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| `dm-dataflow-ai-prompt-transform` | Dataflow Gen2 AI prompt transform | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-ai-functions) |
| `dm-dataflow-cicd-default-save-as` | Dataflow Gen2 CI/CD by default and Save As migration | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/dataflows-gen2-overview) |

Preview rows must be labelled preview in any result you record. Nothing here is advertised as runnable in your tenant until you have confirmed it there.

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | Fabric capacity F2 or larger (or trial) in a sandbox workspace. Dataflow refreshes consume capacity units; the AI prompt transform bills as Fabric AI Functions. |
| Region | Preview features (partitioned compute, shared queries, Monitoring hub details, destination expressions, public API parameters, AI prompt transform, authoring enhancements) are not assumed available in every region; confirm in the portal. |
| License | Fabric capacity license; Free license holders can author in a workspace on that capacity. |
| Tenant settings | Users can create Fabric items; AI features (Copilot / AI Functions) are enabled by the tenant admin for the AI row. No tenant setting is changed by this demo. |
| Permissions | Workspace Contributor+ on the sandbox. Public REST API: a Microsoft Entra user token (not a service principal; service principals are unsupported for Dataflow Gen2 APIs per the doc) with Workspace.ReadWrite.All and Item.ReadWrite.All. |
| Item type | Dataflow Gen2 (CI/CD). Classic (non-CI/CD) creation was removed in April 2026; existing classic items keep working. |
| Local tools | Python 3.10+, repository dependencies. No new packages. |

Environment variables checked by `preflight.py` (names only, never values): `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_CAPACITY_ID`, `FABRIC_POC_HASH_SALT`, `FABRIC_DESTINATION_LAKEHOUSE_ID`. Ids must be GUIDs; `FABRIC_POC_HASH_SALT` is any non-secret demo value.

## 🧭 How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Deterministic synthetic inputs and Python assertions. Proves expected-result invariants only.
2. **Part B (Fabric portal, manual).** One section per matrix row with steps and expected observations. Not executed.
3. **Part C (cloud smoke test, approved scope only).** Dry-run by default; never run without written approval.

---

## 💻 Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    Everything in Part A models what the portal run *should* produce. A pass here is not evidence that Fabric behaves this way.

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/data-movement-04`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in [`sample_inputs/README.md`](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/local_validation.py --inputs <out-dir>
```

Expected: every row id prints `PASS` (or `PORTAL` for portal-only rows), the last line reports all assertions passed, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<workspace-name>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing.

### P-01. Data Factory MCP tooling (preview) (`dm-pipelines-mcp`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://github.com/microsoft/fabric-data-factory-mcp)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** GitHub project; URL taken from tracker link text, not independently fetched

**Steps:**

1. Open the `microsoft/fabric-data-factory-mcp` GitHub project from the release tracker and read its README; connect it to an MCP-capable client against your sandbox workspace only after the scope is approved.

**Expected observations:** A client can list and inspect Data Factory items through the MCP server. The matrix records that the URL came from tracker link text and was not independently fetched, so verify the project and its supported operations before relying on it. No automation is added here.

**Verification:** local: portal-only (no local simulation). Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. Dataflow Gen2 core: clean, aggregate, load (`dm-dataflow-gen2-core`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/dataflows-gen2-overview)). **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Create a Dataflow Gen2 (CI/CD), upload `loans.csv` to the lakehouse Files area and connect to it with **Get data > Text/CSV**.
2. Apply: Changed type (amount to whole number), Trim (state), Remove duplicates (loan id), group by state.
3. Add data destination: lakehouse `<lakehouse-name>`, table `Loans_<fiscal-year>`, then **Save and run**.

**Expected observations:** The loans table has between 393 and 400 rows (distinct loans minus rows with bad amounts, less any loan whose only good copy was a duplicate); six states in the aggregate; no padded state values. The local simulation computes the same figures.

**Verification:** local: run Step A2 and expect `PASS  dm-dataflow-gen2-core`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. Partitioned compute (preview) (`dm-dataflow-partitioned-compute`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-partitioned-compute)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. In the dataflow settings enable partitioned compute (preview) and partition the cleaning query by `state`, then run.

**Expected observations:** Same output as the single-pass run (the local check asserts partitioned equals unpartitioned) with refresh work split by state. Compare refresh duration with the earlier run; do not draw performance conclusions from 412 rows.

**Verification:** local: run Step A2 and expect `PASS  dm-dataflow-partitioned-compute`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-04. New data destinations and update methods (`dm-dataflow-new-destinations`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-data-destinations-excel-advanced)). **Execution:** not executed in Fabric.

**Documented restrictions:** Snowflake: third-party notice

**Steps:**

1. Add a second destination of a type listed in the destinations article (for example a warehouse table; Snowflake is third-party) and set the update method to **Append**, run twice, then switch to **Replace** and run again.
2. Map columns explicitly, including one rename.

**Expected observations:** Append doubles the rows after a rerun, Replace leaves them unchanged, and unmapped columns are reported before saving (all modelled locally). Which destinations are offered depends on your tenant; record the list you see.

**Verification:** local: run Step A2 and expect `PASS  dm-dataflow-new-destinations`. Portal: tick **P-04** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-05. Optimized lakehouse copy / staged-data options (`dm-dataflow-optimized-lakehouse-copy`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-staged-data-options)). **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Run the dataflow with staging enabled and again with staging disabled, using the staged-data options page as the guide.

**Expected observations:** Output rows are identical either way (asserted locally); only the engine path and duration may differ. Record both durations without drawing conclusions from this volume.

**Verification:** local: run Step A2 and expect `PASS  dm-dataflow-optimized-lakehouse-copy`. Portal: tick **P-05** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-06. My queries (`dm-dataflow-my-queries`)

**Availability:** GA, verified 2026-12-04 ([official article](https://aka.ms/DFGen2MySharedQueries)). **Execution:** not executed in Fabric.

**Documented restrictions:** aka.ms redirect from tracker; target not independently fetched

**Steps:**

1. In the dataflow editor open **My queries**, save the cleaning query there, and reuse it from a second dataflow.

**Expected observations:** The saved query is available from a new dataflow without copy/paste. Portal-only: the matrix cites an aka.ms redirect that was not independently fetched, so confirm the feature name in the product.

**Verification:** local: portal-only (no local simulation). Portal: tick **P-06** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-07. Shared queries (preview) (`dm-dataflow-shared-queries`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://aka.ms/DFGen2MySharedQueries)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** aka.ms redirect from tracker

**Steps:**

1. Share the cleaning query with a second user in the sandbox workspace and open it from that user's dataflow.

**Expected observations:** The second user can use the shared query and the original author keeps ownership. Preview and portal-only; never share queries that contain real connection details.

**Verification:** local: portal-only (no local simulation). Portal: tick **P-07** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-08. Download refresh diagnostics (`dm-dataflow-diagnostics-download`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/dataflows-gen2-monitor)). **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Open the refresh history for the dataflow and download the diagnostics for one refresh.

**Expected observations:** A diagnostics export is downloaded. Compare its per-step durations with `diagnostics.csv` in the sample inputs; the local check parses the synthetic file shape only, so record the real column names you see.

**Verification:** local: run Step A2 and expect `PASS  dm-dataflow-diagnostics-download`. Portal: tick **P-08** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-09. Monitoring hub dataflow details (preview) (`dm-dataflow-monitoring-hub-details`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/dataflows-gen2-monitor)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. In the Monitoring hub open a dataflow refresh and expand the detail view.

**Expected observations:** Per-query and per-activity detail appears for the run. Portal-only preview.

**Verification:** local: portal-only (no local simulation). Portal: tick **P-09** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-10. Dynamic expressions and schema in destinations (preview) (`dm-dataflow-destination-expressions-schema`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-dynamic-expression-editor-data-destinations)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. In the destination settings use the dynamic expression editor to set the table name from the `fiscal_year` and `region` parameters and choose a destination schema.

**Expected observations:** The table is created as `Loans_2026_mountain_west` in the chosen schema (the local check resolves the same name). Expressions and schema selection are preview.

**Verification:** local: run Step A2 and expect `PASS  dm-dataflow-destination-expressions-schema`. Portal: tick **P-10** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-11. Public API with parameters (preview) (`dm-dataflow-public-api-parameters`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-public-apis)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** Dataflow with CI/CD support

**Steps:**

1. Create the dataflow with a definition through the documented Items API (POST `/v1/workspaces/<workspace-id>/items`, type `Dataflow`) using the Base64 `dataflow-content.json` part, then GET it back.
2. Add the destination in the portal (a destination cannot be authored through the definition API), then refresh from the portal with a parameter override.

**Expected observations:** The definition round-trips unchanged. The doc states service principals are unsupported and that the Run APIs can be invoked but the actual run never succeeds, so `cloud_smoke.py` never triggers a refresh; refresh in the portal. Parameter override precedence (override beats default) is asserted locally.

**Verification:** local: run Step A2 and expect `PASS  dm-dataflow-public-api-parameters`. Portal: tick **P-11** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-12. Authoring experience enhancements (preview) (`dm-dataflow-authoring-enhancements`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/fundamentals/whats-new)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** UI-only; portal walkthrough

**Steps:**

1. Open the dataflow editor and try the new authoring features listed in the release notes (the matrix names no single article).

**Expected observations:** UI-only observations; record the feature names and behavior you see. No automation is invented.

**Verification:** local: portal-only (no local simulation). Portal: tick **P-12** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-13. AI prompt transform (preview) (`dm-dataflow-ai-prompt-transform`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-ai-functions)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** Dataflow Gen2 (CI/CD) only; billed as Fabric AI Functions (operation name AI Functions); VNet data gateway not supported; cloud connection auto-created on first use; privacy levels required for other sources

**Steps:**

1. In the cleaning query add the AI prompt transform on a 50-row sample to label loans `very-large` or `standard` by amount, using a prompt you write; confirm the cloud connection is created on first use.

**Expected observations:** A new column with the labels appears; billing shows under Fabric AI Functions. The local check uses a deterministic stand-in (explicitly not AI Functions) only to prove the 50-row cap and output contract; AI output quality is not asserted.

**Verification:** local: run Step A2 and expect `PASS  dm-dataflow-ai-prompt-transform`. Portal: tick **P-13** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-14. CI/CD default, Save As and Gen1 migration (`dm-dataflow-cicd-default-save-as`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/dataflows-gen2-overview)). **Execution:** not executed in Fabric.

**Documented restrictions:** Classic (non-CI/CD) creation removed April 2026; existing classic items keep working; Gen1 migration: export/import PQT, copy/paste, Save As

**Steps:**

1. Create a new dataflow and note it is Dataflow Gen2 (CI/CD) by default; use **Save as** to copy it; connect the workspace to Git and commit if you have a Git-connected sandbox.
2. For a Gen1 dataflow, try export/import PQT, copy/paste, or Save As to Gen2.

**Expected observations:** Save As yields a separate item with a new logical id; the Git commit contains the definition files. Classic creation is no longer available (April 2026); existing classic items keep working.

**Verification:** local: run Step A2 and expect `PASS  dm-dataflow-cicd-default-save-as`. Portal: tick **P-14** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (approved scope only)

!!! danger "Requires separate written approval"
    `cloud_smoke.py --execute` refuses to run without `--scope-file` naming the approved workspace, capacity and budget. Never use an existing deployment (for example the Tutorial 57 workspace) as the target.

1. Create the resources in Part B by hand in the approved sandbox and record each item id.
2. Write `<scope.json>` (shape in the docstring of `cloud_smoke.py`) listing those ids under `resources` and `created_item_ids`.
3. Run the preflight with the scope file, then the read-only status calls. Working directory: repository root.

```bash
FABRIC_TENANT_ID=<tenant-id> FABRIC_WORKSPACE_ID=<workspace-id> FABRIC_CAPACITY_ID=<capacity-id> FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/cloud_smoke.py --execute --scope-file <scope.json>
```

Only the endpoints listed in the dry-run output are used; each is cited to its Learn page in the script. Everything else is a portal step. Polling is capped (20 polls, 15 seconds apart) and retries are capped at 3.

## 🛠️ Error recovery

| Symptom | What to do |
|---|---|
| Refresh fails on a data type conversion | Check the unparseable amounts (7 rows in the fixture) are handled by the Changed-type step; remove errors or replace them, republish, and refresh. |
| Destination mapping error | Re-open Add data destination, fix column mappings, and publish. Appending twice duplicates rows by design; choose Replace for idempotent reruns. |
| Run APIs return success but the refresh never completes | The Learn doc lists this as a current limitation; run refreshes from the portal and use the API only for create/get/update/delete. |
| AI prompt transform unavailable | It supports Dataflow Gen2 (CI/CD) only, not the VNet data gateway, and needs privacy levels for other sources. Record it as not offered if the tenant lacks AI features. |

## 💰 Cost bounds

412 rows is tiny; the cost driver is refresh frequency and the AI transform. Refresh manually, cap the AI step at the 50-row limit in `params.json`, and never leave a schedule enabled. Pre-approve a budget ceiling in the scope file (suggested: US$10).

## 🧹 Cleanup

Delete only the Dataflow Gen2 items and destination lakehouse tables whose ids you recorded in `created_item_ids`; items are soft-deleted into the workspace recycle bin, so permanently delete only those same ids if you need the space. Do not delete shared queries that other people created.

Local cleanup: delete your `<out-dir>`; nothing else is created on disk. `sample_inputs/generated/` is git-ignored.

<a id="sample-inputs"></a>

## 🔗 Related

- [Test plan](TEST_PLAN.md)
- [Data movement bundle index](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/`
- Sample-input recipe: `scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/sample_inputs/README.md`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml) (rows listed above)
