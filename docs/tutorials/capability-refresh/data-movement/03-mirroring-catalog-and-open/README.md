# 📚 Data movement 03: Mirroring: catalogs, open mirroring and platform sources

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Data movement](../index.md) | **Rows covered:** 6 (4 public preview) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

A fraud-analytics team keeps risk scores and ledger tables in other platforms' catalogs and wants them visible in Fabric without copying data, while its own scoring application pushes change records into a mirrored database through the open-mirroring landing zone. The synthetic catalog fixture has four catalogs (Databricks-style, AWS Glue-style, Dremio-style, Google-style); the landing-zone fixture has an initial file of 100 rows and two incremental files that exercise insert, update, delete, upsert and a key change.

Related use case: [Financial Fraud Detection](../../../../use-cases/financial-fraud-detection.md). Related feature pages: [Mirrored catalogs and extended capabilities](../../../../features/mirrored-catalogs-and-extended-capabilities.md); [Mirroring feature page](../../../../features/mirroring.md); [Tutorial 57: Databricks Better Together](../../../57-databricks-better-together/README.md); [Tutorial 43: Redshift to Fabric](../../../43-redshift-to-fabric/README.md).

## 📋 Capabilities covered

| Row id | Capability | Availability (2026-12-04) | Official source |
|---|---|---|---|
| `dm-mirror-databricks-catalog` | Mirroring: Azure Databricks catalog (metadata mirroring) | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/azure-databricks) |
| `dm-mirror-open-mirroring` | Open mirroring (landing zone, public APIs) | GA | [Learn](https://learn.microsoft.com/fabric/mirroring/open-mirroring) |
| `dm-mirror-dremio-catalog` | Mirrored Dremio catalog | Public preview | [Learn](https://learn.microsoft.com/fabric/mirroring/catalog-mirroring/dremio) |
| `dm-mirror-aws-glue` | Mirrored AWS Glue catalog (Iceberg) | Public preview | [Learn](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| `dm-mirror-google-lakehouse-catalog` | Google Lakehouse Runtime Catalog mirroring | Public preview | [Learn](https://learn.microsoft.com/fabric/mirroring/catalog-mirroring/google-lakehouse-runtime) |
| `dm-mirror-azure-monitor` | Azure Monitor Logs mirroring | Public preview | [Learn](https://learn.microsoft.com/fabric/fundamentals/whats-new) |

Preview rows must be labelled preview in any result you record. Nothing here is advertised as runnable in your tenant until you have confirmed it there.

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | Fabric capacity F2 or larger (or trial) in a sandbox workspace. Catalog mirroring stores metadata and shortcuts only; open mirroring stores Delta tables in OneLake. |
| Region | Preview catalog sources are not assumed to be available in every region or cloud; check in the portal before relying on a row. |
| License | Fabric capacity license; the partner platform needs its own account and billing, which is outside this demo's budget. |
| Tenant settings | Users can create Fabric items. Azure Monitor mirroring is preview and, per the security matrix, outbound access protection is preview; do not enable either on a shared workspace. |
| Permissions | Workspace Contributor+; read access on the external catalog's service principal/token as the connector article requires. For open mirroring: write access to the landing zone through OneLake (Storage Blob Data Contributor-style workspace role). |
| Source | Throw-away catalogs/schemas that you created for the demo in each partner platform. Never point at a production catalog. |
| Local tools | Python 3.11.5+, repository dependencies. No new packages. |

Environment variables checked by `preflight.py` (names only, never values): `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_CAPACITY_ID`, `FABRIC_POC_HASH_SALT`, `FABRIC_CATALOG_CONNECTION_ID`. Ids must be GUIDs; `FABRIC_POC_HASH_SALT` is any non-secret demo value.

## 🧭 How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Deterministic synthetic inputs and Python assertions. Proves expected-result invariants only.
2. **Part B (Fabric portal, manual).** One section per matrix row with steps and expected observations. Not executed.
3. **Part C (cloud smoke test, approved scope only).** Dry-run by default; never run without written approval.

---

## 💻 Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    Everything in Part A models what the portal run *should* produce. A pass here is not evidence that Fabric behaves this way.

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/data-movement-03`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in [`sample_inputs/README.md`](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/local_validation.py --inputs <out-dir>
```

Expected: every row id prints `PASS` (or `PORTAL` for portal-only rows), the last line reports all assertions passed, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<workspace-name>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing.

### P-01. Azure Databricks Unity Catalog mirroring (metadata only) (`dm-mirror-databricks-catalog`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/azure-databricks)). **Execution:** not executed in Fabric.

**Documented restrictions:** Metadata only via shortcuts (no data replication); views and metric views not shown; non-Delta external tables hidden; propagation seconds to minutes

**Steps:**

1. Create the connection to `<catalog-connection>` and choose **New item > Mirrored catalog** for the source; select the catalog and review which schemas and tables are listed.
2. Exclude one table and unselect one schema, save, then re-select the schema; keep **automatically sync future changes** on.
3. Add a table and remove a table in the source catalog and refresh the mirrored catalog.

**Expected observations:** Only Delta tables are listed: views, metric views and non-Delta external tables are hidden. The mirrored catalog holds shortcuts, not copies of data, and metadata changes propagate in seconds to minutes. The mirroring REST API in the Learn docs does not apply to Azure Databricks mirrors, so there is no automation here; Tutorial 57 documents its own deployment steps.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-databricks-catalog`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. Open mirroring landing zone (`dm-mirror-open-mirroring`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/open-mirroring)). **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Create an open mirrored database (**New item > Mirrored database > Open mirroring**).
2. In the table folder `Files/LandingZone/Transactions/` upload `_metadata.json` (`keyColumns: ["txn_id"]`), then the data files in order: `...01` (initial), `...02`, `...03`. Use Parquet in a real run; the repository fixture uses CSV stand-ins with identical names and marker rules.
3. Wait for **Running**, then query the SQL analytics endpoint.

**Expected observations:** The table ends with 104 rows: key 3 holds the last update (88800), key 5 was upserted, keys 20 and 21 are gone, key 500 was inserted by upsert, 9999 (deleting a missing key) changed nothing, and the key change turned 30 into 1030. This mirrors the documented `__rowMarker__` semantics: 0 insert, 1 update, 2 delete, 4 upsert.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-open-mirroring`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. Dremio catalog mirroring (preview, third-party) (`dm-mirror-dremio-catalog`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/catalog-mirroring/dremio)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** Third-party notice

**Steps:**

1. Create the connection to `<catalog-connection>` and choose **New item > Mirrored catalog** for the source; select the catalog and review which schemas and tables are listed.
2. Exclude one table and unselect one schema, save, then re-select the schema; keep **automatically sync future changes** on.
3. Add a table and remove a table in the source catalog and refresh the mirrored catalog.

**Expected observations:** The selection and sync controls behave like the other catalog mirrors if the connector follows the same model; this is documented for Azure Databricks and AWS Glue, so observe and record it for Dremio rather than assuming it.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-dremio-catalog`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-04. AWS Glue catalog mirroring (preview, third-party) (`dm-mirror-aws-glue`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/fundamentals/whats-new)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Create the connection to `<catalog-connection>` and choose **New item > Mirrored catalog** for the source; select the catalog and review which schemas and tables are listed.
2. Exclude one table and unselect one schema, save, then re-select the schema; keep **automatically sync future changes** on.
3. Add a table and remove a table in the source catalog and refresh the mirrored catalog.

**Expected observations:** With automatic sync on, newly created Iceberg tables in selected databases appear without a manual refresh; unselecting a database unselects its tables and re-selecting restores them; schema/data changes follow normal propagation intervals. The matrix lists the release tracker as the source because the connector article was not located; verify the current article in the portal.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-aws-glue`. Portal: tick **P-04** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-05. Google lakehouse catalog mirroring (preview, third-party) (`dm-mirror-google-lakehouse-catalog`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/mirroring/catalog-mirroring/google-lakehouse-runtime)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** none observed

**Steps:**

1. Create the connection to `<catalog-connection>` and choose **New item > Mirrored catalog** for the source; select the catalog and review which schemas and tables are listed.
2. Exclude one table and unselect one schema, save, then re-select the schema; keep **automatically sync future changes** on.
3. Add a table and remove a table in the source catalog and refresh the mirrored catalog.

**Expected observations:** Listing, selection and sync behave as documented in the Google lakehouse runtime catalog article; record any difference from the other catalog sources.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-google-lakehouse-catalog`. Portal: tick **P-05** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-06. Azure Monitor mirroring (preview) (`dm-mirror-azure-monitor`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/fundamentals/whats-new)). Label every result as preview. **Execution:** not executed in Fabric.

**Documented restrictions:** Outbound access protection: preview per security matrix

**Steps:**

1. From the release-tracker entry, open **New item > Mirrored database** and look for the Azure Monitor source; if offered, connect a Log Analytics workspace you own and mirror one table.
2. Run a KQL or SQL query over the mirrored table and compare counts to the source.

**Expected observations:** A mirrored table of log records appears and is queryable. No dedicated article was located (the matrix cites the release tracker and notes outbound access protection is preview), so every observation, including absence of the source, is evidence to record. The local check only validates log-row arithmetic.

**Verification:** local: run Step A2 and expect `PASS  dm-mirror-azure-monitor`. Portal: tick **P-06** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (approved scope only)

!!! danger "Requires separate written approval"
    `cloud_smoke.py --execute` refuses to run without `--scope-file` naming the approved workspace, capacity and budget. Never use an existing deployment (for example the Tutorial 57 workspace) as the target.

1. Create the resources in Part B by hand in the approved sandbox and record each item id.
2. Write `<scope.json>` (shape in the docstring of `cloud_smoke.py`) listing those ids under `resources` and `created_item_ids`.
3. Run the preflight with the scope file, then the read-only status calls. Working directory: repository root.

```bash
FABRIC_TENANT_ID=<tenant-id> FABRIC_WORKSPACE_ID=<workspace-id> FABRIC_CAPACITY_ID=<capacity-id> FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/cloud_smoke.py --execute --scope-file <scope.json>
```

Only the endpoints listed in the dry-run output are used; each is cited to its Learn page in the script. Everything else is a portal step. Polling is capped (20 polls, 15 seconds apart) and retries are capped at 3.

## 🛠️ Error recovery

| Symptom | What to do |
|---|---|
| Mirrored catalog shows no tables | Check the connector's visibility rules (views, metric views and non-Delta external tables are hidden for Azure Databricks) and that the credential can read the schema. |
| Open mirroring ignores a file | Names must be 20 digits and continuous (`00000000000000000001`, `...02`); `__rowMarker__` must be the last column; `_metadata.json` with `keyColumns` must exist and cannot be changed once set. Re-upload a corrected file with the next number; do not edit processed files. |
| Update did not apply | Rows are applied strictly in file and row order and updates need the full row. A key change must be sent as a delete of the old key plus an insert of the new one. |
| Preview source not offered | Record it as 'not offered in tenant' and stop that section. |

## 💰 Cost bounds

Catalog mirroring does not copy data, so Fabric-side cost is capacity time only; the partner platform bills its own compute and egress, so keep partner queries to the metadata sync. Open mirroring writes 100 to 110 rows. Pre-approve a budget ceiling in the scope file (suggested: US$10 for Fabric, partner costs separate) and stop when reached.

## 🧹 Cleanup

Delete only the mirrored catalog and mirrored database items whose ids you recorded in `created_item_ids`, and remove the landing-zone folders you wrote. In partner platforms delete only the demo catalogs/schemas you created. Do not touch Tutorial 57 or any pre-existing deployment.

Local cleanup: delete your `<out-dir>`; nothing else is created on disk. `sample_inputs/generated/` is git-ignored.

<a id="sample-inputs"></a>

## 🔗 Related

- [Test plan](TEST_PLAN.md)
- [Data movement bundle index](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/`
- Sample-input recipe: `scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/sample_inputs/README.md`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml) (rows listed above)
