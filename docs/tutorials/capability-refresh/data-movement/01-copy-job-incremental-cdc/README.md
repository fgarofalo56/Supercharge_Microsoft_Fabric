# 🔁 Data movement 01: Copy job: full, watermark and log-based CDC

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Data movement](../index.md) | **Rows covered:** 16 (4 public preview) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

A retail operations team keeps an `orders` table in an operational database and needs the demand-forecasting lakehouse (see the use-case page) to track every order change, including cancellations. A nightly full copy is too slow and a watermark copy silently keeps cancelled (deleted) orders. This walkthrough contrasts the Copy job modes on one synthetic dataset: 200 base orders, then a change batch of 20 inserts, 30 updated orders (3 updated twice) and 10 deletes, then a source schema change that adds a `channel` column.

Related use case: [Retail Demand Forecasting](../../../../use-cases/retail-demand-forecasting.md). Related feature pages: [Copy job CDC feature page](../../../../features/copy-job-cdc.md); [Mirroring (alternative for continuous replication)](../../../../features/mirroring.md).

## 📋 Capabilities covered

| Row id | Capability | Availability (2026-12-04) | Official source |
|---|---|---|---|
| `dm-copyjob-full-and-watermark` | Copy job: full copy and watermark-based incremental copy | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job) |
| `dm-copyjob-cdc-azure-sql-sqlserver` | Copy job CDC: Azure SQL DB, Azure SQL MI, on-premises SQL Server sources | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job) |
| `dm-copyjob-cdc-oracle` | Copy job CDC from Oracle (initial-load improvements GA) | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-oracle) |
| `dm-copyjob-cdc-snowflake` | Copy job read-only CDC from Snowflake | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-snowflake) |
| `dm-copyjob-cdc-bigquery` | Copy job CDC from Google BigQuery | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job) |
| `dm-copyjob-cdc-sap-datasphere` | Copy job CDC from SAP via SAP Datasphere Outbound | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/copy-job-tutorial-sap-datasphere) |
| `dm-copyjob-scd2` | Copy job SCD Type 2 write method | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job) |
| `dm-copyjob-audit-columns` | Copy job audit columns | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/audit-columns-copy-job) |
| `dm-copyjob-custom-staging` | Custom Copy job staging database and schema (CDC / SCD2) | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job) |
| `dm-copyjob-destination-cdf` | Copy job: Enable CDF on destination Lakehouse tables | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job) |
| `dm-copyjob-workspace-monitoring` | Copy job workspace monitoring | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/copy-job-workspace-monitoring) |
| `dm-copyjob-auto-partitioning` | Copy job auto-partitioning (incl. extended Oracle, Lakehouse, SAP HANA) | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job) |
| `dm-copyjob-eventstream-integration` | Copy job and Eventstream integration | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job) |
| `dm-copyjob-lakehouse-upsert` | Lakehouse connector upsert (Copy job and copy activity) | Public preview | [Learn](https://learn.microsoft.com/fabric/data-factory/connector-lakehouse-copy-activity) |
| `dm-copyjob-connectors-multifolder-sharepoint-pg` | Copy job connectors: multi-folder, SharePoint folders, Azure Database for PostgreSQL | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/copy-job-connectors) |
| `dm-copyjob-operations-schedules-gateway-cicd` | Copy job operations: multiple schedules, event trigger via activity, gateway hosting, Git/CI-CD, Variable library | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job) |

> **Availability:** Oracle, Snowflake and BigQuery Copy job CDC connectors are documented as Preview (sources: https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-oracle, .../cdc-copy-job-snowflake, .../cdc-copy-job-bigquery); the release tracker lists Copy job CDC GA for Azure SQL sources and Snowflake read-only CDC in September 2026, and the specific articles win. SCD Type 2 is Public preview; custom capture instance names are unconfirmed (the Learn articles contradict each other).

Preview rows must be labelled preview in any result you record. Nothing here is advertised as runnable in your tenant until you have confirmed it there.

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | A Fabric capacity (F2 or larger, or a trial) in a sandbox workspace you own. Copy job consumes capacity units while it runs; see Cost bounds. |
| Region | Any region where your capacity runs. Do not assume connector or preview availability by region; confirm in the portal before you rely on a row. |
| License | Fabric capacity license; the signed-in user needs a Fabric (Free) license plus workspace access on that capacity. |
| Tenant settings | Users can create Fabric items (Data Factory items). Workspace monitoring must be enabled by a workspace admin for the monitoring row. Nothing else is changed by this demo. |
| Permissions | Workspace Contributor (or higher) on the sandbox workspace; connection permission on the source. CDC setup on the source needs the database-side rights stated in the Learn article (for SQL Server CDC this includes sysadmin for enabling CDC). |
| Source | A throw-away database you control, loaded from the generated CSVs. Never point this demo at a production database. |
| Local tools | Python 3.10+, repository dependencies installed (`uv sync` or the repo's documented install). No new packages. |

Environment variables checked by `preflight.py` (names only, never values): `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_CAPACITY_ID`, `FABRIC_POC_HASH_SALT`, `FABRIC_SOURCE_CONNECTION_ID`, `FABRIC_DESTINATION_LAKEHOUSE_ID`. Ids must be GUIDs; `FABRIC_POC_HASH_SALT` is any non-secret demo value.

## 🧭 How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Deterministic synthetic inputs and Python assertions. Proves expected-result invariants only.
2. **Part B (Fabric portal, manual).** One section per matrix row with steps and expected observations. Not executed.
3. **Part C (cloud smoke test, approved scope only).** Dry-run by default; never run without written approval.

---

## 💻 Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    Everything in Part A models what the portal run *should* produce. A pass here is not evidence that Fabric behaves this way.

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/data-movement-01`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in [`sample_inputs/README.md`](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/local_validation.py --inputs <out-dir>
```

Expected: every row id prints `PASS` (or `PORTAL` for portal-only rows), the last line reports all assertions passed, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<workspace-name>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing.

### P-01. Full copy and watermark incremental copy (`dm-copyjob-full-and-watermark`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job)). **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Create a Copy job (**New item > Copy job**) from `<source-connection>` table `orders` to lakehouse `<lakehouse-name>`, **Full copy**, **Save + Run**.
2. Load change batch t1 into the source (see `sample_inputs/README.md`), edit the job to **Incremental copy** with incremental column `modified_at`, run again.

**Expected observations:** Run 1 reads 200 rows. The watermark run reads only rows newer than the stored watermark (50: 30 updated keys plus 20 inserts). The 10 deleted orders remain in the destination as ghosts, because deletions cannot be captured from a source store in watermark mode; a new full copy removes them.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-full-and-watermark`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. Log-based CDC from Azure SQL / SQL Server (`dm-copyjob-cdc-azure-sql-sqlserver`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job)). **Execution:** not executed in Fabric.

**Documented restrictions:** Net change capture only; mixing CDC and non-CDC tables falls back to watermark for all tables

**Steps:**

1. Enable CDC on the source database and `orders` table following the CDC Copy job article (prerequisites there, including required database roles).
2. Create a Copy job with **Incremental copy > Change data capture**, run the initial load, apply batch t1, run again.
3. Add a second table that is not CDC-enabled to the same job and rerun; record the mode the job reports.

**Expected observations:** After the second run the destination has 210 rows: the 10 deletes and 20 inserts are applied, and the 3 doubly-updated orders show only their final state (net change capture). With a non-CDC table added, all tables fall back to watermark and deletes stop being captured.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-cdc-azure-sql-sqlserver`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. Log-based CDC from Oracle (`dm-copyjob-cdc-oracle`)

**Availability:** Public preview, verified 2026-12-05 ([official article](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-oracle)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** SCD Type 2 not supported for Oracle CDC

**Steps:**

1. Prepare the Oracle source and an on-premises data gateway as the Oracle CDC article requires, then repeat the CDC steps from the previous section.
2. In the destination write-method list, look for SCD Type 2.

**Expected observations:** Same 210-row result as the SQL source. SCD Type 2 is not offered for Oracle CDC sources (matrix restriction); record what the portal shows.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-cdc-oracle`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-04. Log-based CDC from Snowflake (third-party source) (`dm-copyjob-cdc-snowflake`)

**Availability:** Public preview, verified 2026-12-05 ([official article](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-snowflake)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** Third-party vendor: keep good-faith notice on any repo page

**Steps:**

1. Prepare the Snowflake source as its CDC article describes and repeat the CDC steps.

**Expected observations:** Same destination state as the SQL source (210 rows). Snowflake is a third-party product; verify its prerequisites in its own current documentation.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-cdc-snowflake`. Portal: tick **P-04** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-05. Log-based CDC from Google BigQuery (third-party source) (`dm-copyjob-cdc-bigquery`)

**Availability:** Public preview, verified 2026-12-05 ([official article](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-bigquery)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** No dedicated article observed; status inferred from absence of preview label in cdc-copy-job table

**Steps:**

1. Create a Copy job with BigQuery as source and open the incremental options.
2. If change data capture is offered, repeat the CDC steps; if not, record it as a documentation discrepancy and stop this section.

**Expected observations:** When CDC is offered, the destination matches the SQL result (210 rows). The matrix notes there is no dedicated article and GA status was inferred, so absence of the option is a valid, recordable outcome.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-cdc-bigquery`. Portal: tick **P-05** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-06. Log-based CDC from SAP Datasphere (third-party source) (`dm-copyjob-cdc-sap-datasphere`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/copy-job-tutorial-sap-datasphere)). **Execution:** not executed in Fabric.

**Documented restrictions:** Replication flow must use Group Delta=None, Parquet, load type Initial and Delta; SAP Datasphere Premium Outbound licensing

**Steps:**

1. Follow the SAP Datasphere Copy job tutorial. In Datasphere create the replication flow with **Group Delta = None**, **Parquet** output and load type **Initial and Delta**.
2. Create the Copy job on the replication flow output and run initial plus delta loads.

**Expected observations:** Initial and delta loads land in the destination. Outbound replication needs SAP Datasphere Premium Outbound licensing, which is outside Fabric and outside this demo's budget; stop here if you do not have it.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-cdc-sap-datasphere`. Portal: tick **P-06** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-07. SCD Type 2 write method (preview) (`dm-copyjob-scd2`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** SCD2 not supported for Oracle CDC sources or when the destination schema is user-created; destinations Azure SQL DB/MI, SQL Server, Fabric Warehouse/Lakehouse, SQL database in Fabric, Snowflake, BigQuery; adds Valid_From/Valid_To/Is_Current columns and soft-deletes. STAGE CONFLICT (resolved by article banner): cdc-copy-job says SCD Type 2 (Preview); whats-new Sept 2026 lists GA

**Steps:**

1. Create a CDC Copy job whose destination is a Fabric Lakehouse or Warehouse table that the job creates (user-created destination schemas are not supported) and choose **SCD Type 2**.
2. Run the initial load, apply t1, run again, then query the destination.

**Expected observations:** The destination has `Valid_From`, `Valid_To` and `Is_Current` columns: 250 rows in total, 210 with `Is_Current = true`, 40 closed rows (30 updated keys plus 10 soft-deleted). Stage note: the CDC article labels SCD Type 2 preview while the release tracker lists GA; treat it as preview.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-scd2`. Portal: tick **P-07** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-08. Audit columns (`dm-copyjob-audit-columns`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/audit-columns-copy-job)). **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. In the Copy job destination mapping, add the audit columns offered by the job and run.

**Expected observations:** Every written row carries the audit values (run identifier, load time). Column names and options come from the audit-columns article; record the exact names you observe. The local simulation uses illustrative names only.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-audit-columns`. Portal: tick **P-08** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-09. Custom staging storage (`dm-copyjob-custom-staging`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job)). **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. In the Copy job settings, choose your own staging storage (a storage account you control) instead of the default, then run a CDC load.

**Expected observations:** The load succeeds and intermediate files appear in your staging location. Cost: staging storage is billed to you; delete the staging container contents you created at the end.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-custom-staging`. Portal: tick **P-09** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-10. Delta change data feed on destination tables (`dm-copyjob-destination-cdf`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job)). **Execution:** not executed in Fabric.

**Documented restrictions:** Applies only to tables Copy job creates

**Steps:**

1. Enable change data feed on the destination in the Copy job settings (applies only to tables the Copy job creates), run the CDC job twice.
2. In a notebook attached to the lakehouse, read the table's change feed between the two versions.

**Expected observations:** The feed shows 20 inserts, 30 update pre-image and post-image pairs, and 10 deletes between the two table versions (the same invariant the local simulation asserts).

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-destination-cdf`. Portal: tick **P-10** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-11. Workspace monitoring for Copy job runs (`dm-copyjob-workspace-monitoring`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/copy-job-workspace-monitoring)). **Execution:** not executed in Fabric.

**Documented restrictions:** Requires workspace monitoring enabled

**Steps:**

1. Enable workspace monitoring (workspace settings, admin) and run the job.
2. Query the monitoring Eventhouse for the Copy job run records and compare rows read/written to the job panel.

**Expected observations:** Run records appear with matching rows read and written. Monitoring is a prerequisite, not a default; if it is disabled no records exist.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-workspace-monitoring`. Portal: tick **P-11** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-12. Auto-partitioning for watermark copy (preview) (`dm-copyjob-auto-partitioning`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** Watermark-based copy only; listed connectors

**Steps:**

1. Create a watermark-based Copy job on a large numeric/date key from a listed connector and look for the automatic partitioning option.

**Expected observations:** The option is available only for watermark-based copy and listed connectors; the job reads in parallel ranges that together cover every row exactly once (the local simulation checks this partition invariant). Use a large synthetic table you generate yourself; do not scale up on the shared capacity.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-auto-partitioning`. Portal: tick **P-12** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-13. Copy job and Eventstream integration (preview) (`dm-copyjob-eventstream-integration`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Open the Copy job and Eventstream integration entry point as described in the release notes, route change events to an eventstream, and preview the events.

**Expected observations:** Change events (inserted, updated, deleted) arrive in the eventstream in order. Only the generic ordering invariant is simulated locally; the real event schema is not asserted here, so record what you see.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-eventstream-integration`. Portal: tick **P-13** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-14. Lakehouse destination upsert (preview) (`dm-copyjob-lakehouse-upsert`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/connector-lakehouse-copy-activity)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Set the write method to **Upsert** on a lakehouse table destination with `order_id` as key and run the same incremental job twice with no new source changes.
2. Apply the t2 schema-change batch (adds `channel`) and run again.

**Expected observations:** The second run with no changes leaves the table identical (no duplicates). Record whether `channel` appears in the destination after the t2 batch; do not assume the service propagates schema changes.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-lakehouse-upsert`. Portal: tick **P-14** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-15. Connectors: multi-folder, SharePoint and PostgreSQL (`dm-copyjob-connectors-multifolder-sharepoint-pg`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/copy-job-connectors)). **Execution:** not executed in Fabric.

**Documented restrictions:** PostgreSQL: full and watermark incremental only

**Steps:**

1. Create a file-based Copy job selecting several folders at once; create one with a SharePoint source; create one with PostgreSQL as source and open the incremental options.

**Expected observations:** Multi-folder selection copies only the selected folders. For PostgreSQL only full and watermark incremental copy are offered (no CDC). SharePoint behaves as a file/list source per the connector article.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-connectors-multifolder-sharepoint-pg`. Portal: tick **P-15** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-16. Operations: schedules, gateways, CI/CD and pipeline activity (`dm-copyjob-operations-schedules-gateway-cicd`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-factory/what-is-copy-job)). **Execution:** not executed in Fabric.

**Documented restrictions:** Copy job activity in pipelines for event triggers

**Steps:**

1. Set a schedule (every 60 minutes), then disable it. Create a job using an on-premises data gateway connection if your source needs one.
2. Add the Copy job as an activity in a pipeline to start it from an event trigger; commit the Copy job to Git if your workspace is Git-connected.

**Expected observations:** The schedule runs at the configured interval (the local simulation computes the expected run count). The pipeline activity starts the job. Schedules are the largest cost risk: disable every schedule when finished.

**Verification:** local: run Step A2 and expect `PASS  dm-copyjob-operations-schedules-gateway-cicd`. Portal: tick **P-16** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (approved scope only)

!!! danger "Requires separate written approval"
    `cloud_smoke.py --execute` refuses to run without `--scope-file` naming the approved workspace, capacity and budget. Never use an existing deployment (for example the Tutorial 57 workspace) as the target.

1. Create the resources in Part B by hand in the approved sandbox and record each item id.
2. Write `<scope.json>` (shape in the docstring of `cloud_smoke.py`) listing those ids under `resources` and `created_item_ids`.
3. Run the preflight with the scope file, then the read-only status calls. Working directory: repository root.

```bash
FABRIC_TENANT_ID=<tenant-id> FABRIC_WORKSPACE_ID=<workspace-id> FABRIC_CAPACITY_ID=<capacity-id> FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/cloud_smoke.py --execute --scope-file <scope.json>
```

Only the endpoints listed in the dry-run output are used; each is cited to its Learn page in the script. Everything else is a portal step. Polling is capped (20 polls, 15 seconds apart) and retries are capped at 3.

## 🛠️ Error recovery

| Symptom | What to do |
|---|---|
| Copy job run fails on the source connection | Re-check the connection in Manage connections and gateways; confirm firewall/private-endpoint access from Fabric. Fix, then rerun; incremental modes resume from the stored watermark/CDC position. |
| Destination row count is higher than expected after re-running a watermark job in append mode | Expected: append duplicates updated rows. Switch the destination write method to Upsert, or truncate only the destination table you created and run a full copy. |
| CDC option is greyed out | Confirm CDC is enabled on the source and the table qualifies per the Learn article; mixed CDC and non-CDC tables fall back to watermark for all tables. |
| A preview option is missing in your tenant | Record it as 'not offered in tenant' in the test evidence and stop that section; do not substitute another feature. |

## 💰 Cost bounds

Keep the sandbox small: 235 total synthetic rows, one Copy job per section, schedule runs no more often than every 15 minutes and disable every schedule when you finish. A job that is left running on a one-minute schedule consumes capacity continuously; pause or delete it at the end of each session. Pre-approve a budget ceiling in the scope file (suggested: US$25 for a full pass) and stop when you reach it.

## 🧹 Cleanup

Delete only the Copy job items, destination lakehouse tables and source tables whose ids you recorded in `created_item_ids` of your scope file. Disable any schedule first. Do not delete by name pattern, do not delete the workspace, and leave connections that other items use.

Local cleanup: delete your `<out-dir>`; nothing else is created on disk. `sample_inputs/generated/` is git-ignored.

<a id="sample-inputs"></a>

## 🔗 Related

- [Test plan](TEST_PLAN.md)
- [Data movement bundle index](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/`
- Sample-input recipe: `scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/sample_inputs/README.md`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml) (rows listed above)
