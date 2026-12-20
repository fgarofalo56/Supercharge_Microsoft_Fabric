# 05: OneLake Open Formats: Iceberg/Delta Virtualization, Table APIs and External-Engine Interop

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

![Status](https://img.shields.io/badge/Status-Authored%2C%20not%20executed%20in%20Fabric-orange) ![Group](https://img.shields.io/badge/Bundle-Analytics-blue) ![Rows](https://img.shields.io/badge/Capability%20rows-7-informational)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    This walkthrough was authored from Microsoft Learn and the repository's capability matrix. No step has been run against a Fabric tenant by this repository. The local scripts are a **simulation of documented rules** and prove nothing about service behaviour. A feature page's Complete badge is neither product availability nor execution evidence.

!!! note "Local simulation versus Fabric"
    Steps marked **LOCAL** run on your machine with Python and pandas and never touch Fabric. Steps marked **FABRIC** or **PORTAL** need an approved workspace and capacity. Expected observations are written next to each; record yours in `TEST_PLAN.md` and treat any difference as a finding.

**Test plan:** [TEST_PLAN.md](TEST_PLAN.md) | **Scripts:** `scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/`

## 🎯 Business use case

A federal energy-grid analytics team holds daily smart-meter readings (synthetic: 40 meters x 50 days = 2,000 rows, hashed meter ids, no PII) in a OneLake lakehouse. External analysts use their own Iceberg-capable engines, including Databricks and other engines, so the team wants one copy of the data readable as both Delta and Iceberg, with storage cost controls and predictable shortcut behaviour.

Related use-case page: [Energy grid analytics](../../../../use-cases/energy-grid-analytics.md).

## ✅ Availability (as of 2026-12-04)

Labels come from the capability matrix (`docs/validation/fabric-capability-coverage.yaml`). Never present a preview item as generally available, and never run a roadmap or unconfirmed item.

| Row id | Availability | Mode | Caveat |
|---|---|---|---|
| `analytics-onelake-iceberg-delta-virtualization` | GA | Local+Portal | - |
| `analytics-onelake-table-apis-iceberg-rest` | GA | Portal | Stage word not stated by the official article; the feature page treats it as GA by absence of a preview marking. |
| `analytics-onelake-table-read-api` | Public preview | Docs only unless the tenant is approved for preview | Public preview. |
| `analytics-onelake-storage-tiers-lifecycle` | GA | Local+Portal | - |
| `analytics-onelake-item-size-reporting` | GA | Local+Portal | - |
| `analytics-onelake-shortcuts-core` | GA | Local+Portal | - |
| `analytics-onelake-access-file-explorer-adls-apis` | GA | Portal | OneLake file explorer is Windows only. |

Feature pages (corrected in this refresh; this walkthrough does not override them):

- [OneLake Iceberg interoperability](../../../../features/onelake-iceberg-interop.md)
- [OneLake shortcuts](../../../../features/onelake-shortcuts-s3-gcs-dataverse.md)

## 🔧 Prerequisites

| Need | Detail |
|---|---|
| Local | Python 3.11.5 or later, `pandas` and `pyyaml` from the repository requirements, run from the repository root |
| Region and SKU | Fabric capacity F2 or larger (F64 is the POC SKU). Trial capacity is acceptable for the portal steps. Table format virtualization is not available with private links and not in Qatar Central or Norway West. |
| License | A Fabric capacity (F SKU, P SKU or trial) and Microsoft Fabric (Free) licenses for users on an F64 or larger capacity; Pro or PPU is needed for Power BI consumers only. |
| Environment | `FABRIC_POC_HASH_SALT` set to any non-empty string for local runs (used to hash synthetic identifiers; never commit a real value) |
| Cloud approval | A scope file naming the approved workspace, capacity, budget and approver; only needed for `cloud_smoke.py --execute` |

### Tenant and workspace settings

- OneLake data-access and workspace settings: the tenant or workspace setting that enables automatic Delta to Iceberg conversion must be on (needed to read Delta tables through Iceberg metadata).
- Users can access data stored in OneLake with apps external to Fabric (needed for file explorer and external engines).
- Item size reporting and lifecycle management are workspace-admin features.

### Authentication and minimal permissions

Local scripts need no credentials. `cloud_smoke.py` uses `DefaultAzureCredential` (your signed-in identity or a managed identity); no secret is stored in a file or typed on a command line.

| Task | Minimal permission |
|---|---|
| Create lakehouse, tables, shortcuts | Workspace Contributor or higher |
| Storage tier lifecycle policy; item-size report | Workspace Admin |
| External Iceberg client reads | Entra identity with read access to the item (storage audience token) |
| Table read API (preview) | Read access; OneLake security (RLS, CLS) is enforced for the caller |

## 🧪 Part A: LOCAL simulation (no Fabric)

All commands run from the repository root. Working directory: `<repo-root>`.

1. Set the salt (placeholder value; any non-empty string):

   ```bash
   export FABRIC_POC_HASH_SALT=<any-local-string>
   ```
2. Check the environment (no network calls). Expect exit 0 and `PREFLIGHT OK`:

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/preflight.py
   ```
3. Generate the deterministic inputs (seeded; reruns are byte-identical; output is not committed):

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/generate_sample_inputs.py --out scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/sample_inputs/generated
   ```
   Expect `wrote 5 files to <out> (100861 bytes, seed=5)`.
4. Run the local assertions. Expect exit 0:

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/local_validation.py
   ```
   Expect 23 `PASS` lines, no `FAIL`, ending with the last line below. Selected expected lines:

   ```text
   PASS meter_readings has 2000 rows (got 2000)
   INFO early-deletion candidates in fixture: 23
   PASS 12,000 files -> 3 iterative reads
   LOCAL VALIDATION OK (simulation only; not executed in Fabric)
   ```

## ☁️ Part B: FABRIC and PORTAL steps (approved scope only)

Run these only in a workspace and capacity you have approved in writing. Replace every `<placeholder>` with your own value; record the id of everything you create (cleanup uses those ids only).

1. **Create the lakehouse (Fabric portal).** In the approved workspace create `lh_bronze` (schemas optional). Record its item id as `<lakehouse-id>`.
2. **Upload the fixture.** Upload `meter_readings.csv` from `sample_inputs/generated/` to `Files/landing/meter_readings/` in `lh_bronze`.
3. **Run the notebook.** Import `scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/notebook_source.py`, attach `lh_bronze` and run all cells. Expect `OK: bronze_energy_meter_readings has 2000 rows` and a table folder listing that includes `_delta_log`.
4. **Check Iceberg virtualization.** Wait up to 2 minutes, then open the table folder (right-click the table, View files). Expect a `metadata` directory. Read the conversion log for `Status` and `Error Category`.
5. **Connect an external Iceberg client.** Point it at `https://onelake.table.fabric.microsoft.com/iceberg` with `warehouse=<workspace-id>/<lakehouse-id>`. Expect namespace `dbo` and one table.
6. **Shortcut.** In a second lakehouse `lh_silver` create an internal shortcut to `Tables/bronze_energy_meter_readings`. Expect 2,000 rows when queried.
7. **Storage report and tiers.** As Workspace Admin refresh the storage report once; optionally add one lifecycle rule scoped to a folder you created.
8. **Cloud smoke (optional, approved scope only).** `python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/cloud_smoke.py` (dry run) lists the read-only call it would make.

The dry-run scripted equivalent is `python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/cloud_smoke.py` (prints the planned REST calls and portal steps, makes no network calls). `--execute --scope-file <path-to-scope.json>` is only for an approved tenant; the scope file must name `workspace_id`, `capacity_name`, `budget_usd` and `approved_by`.

## 🔎 Row-by-row sections and verification

Every capability row has one section: what it is, how to verify it, and what you should observe. **Local** results come from Part A; **Portal** results from Part B. Anything marked *Docs only* has no runnable step here.

### `analytics-onelake-iceberg-delta-virtualization`

- **Availability:** GA. **Mode:** Local+Portal.
- **What:** A Delta table in OneLake is virtualized as Iceberg (V2 output) without copying data. Limits: Parquet only, fewer than 5,000 commits, 5 seconds to 2 minutes latency; use IcebergCompatV2 (or V3 when deletion vectors exist).
- **Verify:** Local: the eligibility checks in `local_validation.py` (5,200-commit table rejected, deletion-vector table gets V3). Portal: open the table folder with View files or OneLake file explorer and look for a `metadata` directory next to `_delta_log`, then read the conversion log.
- **Expect:** `bronze_energy_meter_readings` has 2,000 rows; `metadata` appears within about 2 minutes of the last commit; the conversion log shows no `USER` or `SYSTEM` error.

### `analytics-onelake-table-apis-iceberg-rest`

- **Availability:** GA. **Mode:** Portal. Stage word not stated by the official article; the feature page treats it as GA by absence of a preview marking.
- **What:** OneLake exposes an Iceberg REST catalog at `https://onelake.table.fabric.microsoft.com/iceberg`; namespaces are schemas. Reading Delta tables through it needs the automatic conversion setting.
- **Verify:** From an Iceberg client, request the catalog config, then list namespaces and tables for `warehouse=<workspace-id>/<item-id>` (token for the `https://storage.azure.com/.default` audience).
- **Expect:** Namespace `dbo` (default schema for a lakehouse without schemas) lists `bronze_energy_meter_readings`; the table schema has the 4 columns of the CSV.

### `analytics-onelake-table-read-api`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Public preview.
- **What:** Preview REST read: `POST .../read` starts a session, `GET .../readStream/<stream-id>` returns Apache Arrow IPC. Sessions expire after 60 minutes, OneLake security (RLS, CLS) is enforced, cross-region shortcuts are unsupported and `POST /read` is billed.
- **Verify:** Only on an approved preview tenant: read the table and count Arrow rows. Never put a token in a command or file.
- **Expect:** Arrow row count equals 2,000. A second read after 60 minutes needs a new session.

### `analytics-onelake-storage-tiers-lifecycle`

- **Availability:** GA. **Mode:** Local+Portal.
- **What:** Hot, cool and cold tiers with lifecycle rules. Minimum storage days: cool 30, cold 90 (early deletion fees apply). One lifecycle policy per workspace with up to 10 rules; runs about daily and can take up to 24 hours to apply; block blobs only; Workspace Admin required; cool and cold reads raise CU consumption.
- **Verify:** Local: boundary checks (29 days flagged, 30 not; 89 flagged, 90 not) and the fixture's early-deletion candidates. Portal: add one rule scoped to a test folder you created, then check the next day.
- **Expect:** Local prints 23 early-deletion candidates out of 60 simulated files. Portal: the rule is saved; tier changes appear after the next daily run, not immediately.

### `analytics-onelake-item-size-reporting`

- **Availability:** GA. **Mode:** Local+Portal.
- **What:** The workspace storage report splits visible, hidden system and soft-deleted data. A refresh scans the workspace and consumes CUs (matrix figure: 1,626 CU per 10,000 iterative reads, 5,000 files per read); results are cached for 8 hours; Workspace Admin only.
- **Verify:** Local: the iterative-read arithmetic. Portal: refresh the report once and note the CU use in the Capacity Metrics app (do not extrapolate).
- **Expect:** Local: 12,000 files -> 3 reads, 4,999 -> 1, 5,001 -> 2. Portal: a second refresh within 8 hours returns the cached result.

### `analytics-onelake-shortcuts-core`

- **Availability:** GA. **Mode:** Local+Portal.
- **What:** Internal and external shortcuts. Limits: 100,000 shortcuts per item, 100 unique connections per item, 10 shortcuts per path, 5 shortcut-to-shortcut hops. Cache 1 to 28 days for object-store shortcuts (files over 1 GB are not cached).
- **Verify:** Local: a 5-hop chain passes and a 7-hop chain fails. Portal: create one internal shortcut from a second lakehouse to the table folder and query it.
- **Expect:** The shortcut table returns 2,000 rows, identical to the source; the shortcut is listed in cleanup by the name you recorded.

### `analytics-onelake-access-file-explorer-adls-apis`

- **Availability:** GA. **Mode:** Portal. OneLake file explorer is Windows only.
- **What:** OneLake is reachable through OneLake file explorer and ADLS Gen2-compatible APIs (workspace = container, item = folder).
- **Verify:** Open the lakehouse in OneLake file explorer and browse `Tables/bronze_energy_meter_readings`; optionally list the same folder with an ADLS Gen2 client using your own Entra identity.
- **Expect:** Both views show `_delta_log` and (after virtualization) `metadata`.

## 🛠️ Error recovery

| Symptom | Recovery |
|---|---|
| No `metadata` folder after 2 minutes | Check commit count (`DESCRIBE HISTORY`), that the table is Parquet-backed Delta, and that the automatic conversion setting is on; compact the log if it has 5,000 or more commits. |
| Iceberg client sees no tables | Confirm the `warehouse=<workspace-id>/<item-id>` value and the token audience; check the conversion log for `USER` errors. |
| Shortcut returns a permissions error | Shortcut access uses the caller (or the item owner for delegated paths); check OneLake security roles on the source. |
| Table read API session expired | Sessions last 60 minutes; start a new session. |

## 💰 Cost bounds

- Fabric capacity is the only billable resource. Run on an F2 to F64 capacity; pause the capacity when the demo ends.
- The size-report refresh and cool/cold tier reads consume CUs; run the report once and apply the lifecycle rule only to a folder you created.
- Table read API `POST /read` is billed; stay within one read of 2,000 rows.
- Suggested budget in the scope file: set `budget_usd` to a value you approve; the demo needs well under one capacity-hour of F64 work.

## 🧹 Cleanup (only what you created)

Delete by recorded id or exact name. Never delete by wildcard or name pattern, and never touch a resource you did not create.

- Drop only `bronze_energy_meter_readings` (the table this demo created): `DROP TABLE bronze_energy_meter_readings;`.
- Delete only the shortcut names you recorded in step 6.
- Delete only the lifecycle rule id or name you created in step 7.
- Delete `Files/landing/meter_readings/` (the folder you uploaded).
- Delete `lh_bronze` and `lh_silver` only if you created them for this demo and recorded their item ids.
- Remove local files: delete `scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/sample_inputs/generated/`.

## 🔗 Related

- [OneLake Iceberg interoperability](../../../../features/onelake-iceberg-interop.md)
- [OneLake shortcuts](../../../../features/onelake-shortcuts-s3-gcs-dataverse.md)
- [Energy grid analytics](../../../../use-cases/energy-grid-analytics.md)
- [TEST_PLAN.md](TEST_PLAN.md)
