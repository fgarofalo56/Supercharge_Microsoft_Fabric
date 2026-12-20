# 07: Warehouse Performance Features and SQL Analytics Endpoint Behavior

![Status](https://img.shields.io/badge/Status-Authored%2C%20not%20executed%20in%20Fabric-orange) ![Group](https://img.shields.io/badge/Bundle-Analytics-blue) ![Rows](https://img.shields.io/badge/Capability%20rows-12-informational)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    This walkthrough was authored from Microsoft Learn and the repository's capability matrix. No step has been run against a Fabric tenant by this repository. The local scripts are a **simulation of documented rules** and prove nothing about service behaviour. A feature page's Complete badge is neither product availability nor execution evidence.

!!! note "Local simulation versus Fabric"
    Steps marked **LOCAL** run on your machine with Python and pandas and never touch Fabric. Steps marked **FABRIC** or **PORTAL** need an approved workspace and capacity. Expected observations are written next to each; record yours in `TEST_PLAN.md` and treat any difference as a finding.

**Test plan:** [TEST_PLAN.md](TEST_PLAN.md) | **Scripts:** `scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/`

## 🎯 Business use case

A casino operations analytics team queries slot telemetry (synthetic: 2,000 rows, 100 hashed machine ids, 4 floor zones, no PII) through a warehouse and a lakehouse SQL analytics endpoint. They want to know which performance features they can switch on, which are engine-internal and cannot be tuned, how SQL pools separate reporting from loads, and how to keep endpoint metadata in step with Spark writes. No speed-up is claimed anywhere in this demo: you compare row counts, file counts and `queryinsights` columns on your own data.

Related use-case page: [Manufacturing predictive maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md).

## ✅ Availability (as of 2026-12-04)

Labels come from the capability matrix (`docs/validation/fabric-capability-coverage.yaml`). Never present a preview item as generally available, and never run a roadmap or unconfirmed item.

| Row id | Availability | Mode | Caveat |
|---|---|---|---|
| `analytics-warehouse-data-clustering` | Public preview | Local+Portal | Public preview; 1 to 4 columns set at CREATE TABLE or CTAS only; no SELECT INTO; unsupported types include bit, LOB, varbinary, uniqueidentifier. |
| `analytics-warehouse-result-set-caching` | GA | Local+Portal | Table of at least 100,000 rows and result of at most 10,000 rows; not used with RLS, DDM, time travel, cross-database queries, explicit transactions, window aggregates or non-deterministic functions. |
| `analytics-warehouse-distributed-bitmap-filters` | GA | Docs only | Engine optimization; not user-configurable. |
| `analytics-warehouse-usage-based-estimations` | GA | Docs only | Engine optimization; not user-configurable. |
| `analytics-warehouse-gpu-query-acceleration` | Public preview | Docs only | Limited public preview, gated by registration and Microsoft approval; separate higher-rate CU meter; enabling cancels running queries. |
| `analytics-warehouse-sql-pool-classifier` | GA | Local+Portal | Workspace Admin only; one classifier type per workspace; pool percentages sum to 100 or less; applies to the warehouse and endpoint together. |
| `analytics-warehouse-monitor-query-insights` | Public preview | Portal | Monitor is public preview and Workspace Admin only; Query Insights is GA with 30 days of history and about 15 minutes lag. |
| `analytics-warehouse-query-editor-sharing-activator` | GA | Portal | Editor enhancements GA; sharing and Activator integration are preview. |
| `analytics-sqlep-metadata-sync-v2` | GA | Local+Portal | GA (Nov 2026); multi-part checkpoints, id-mode column mapping and 1,000+ commits since checkpoint must be addressed before upgrade; upgrade modifies tables, so use a maintenance window. |
| `analytics-sqlep-delta-column-mapping` | Public preview | Local+Portal | Preview on the endpoint: name mapping supported, by-ID not. |
| `analytics-sqlep-refresh-activity` | Public preview | Portal | Public preview; fails intermittently under lock contention. |
| `analytics-sqlep-delta-checkpoint-v2` | GA | Local+Portal | GA; classic and v2 checkpoint policies are supported; multi-part checkpoints are deprecated and fail to update. |

Feature pages (corrected in this refresh; this walkthrough does not override them):

- [Warehouse performance features](../../../../features/warehouse-performance-features.md)
- [SQL analytics endpoint sync](../../../../features/sql-analytics-endpoint-sync.md)
- [ALTER DATABASE SET](../../../../features/warehouse-alter-database-set.md)

## 🔧 Prerequisites

| Need | Detail |
|---|---|
| Local | Python 3.11.5 or later, `pandas` and `pyyaml` from the repository requirements, run from the repository root |
| Region and SKU | Fabric capacity F2 or larger (F64 is the POC SKU). GPU query acceleration is limited to East US, East US 2, South Central US, South East Asia and Germany West Central, by registration and approval only. |
| License | Fabric capacity (F, P or trial). No extra license for caching, pools or Query Insights; GPU acceleration bills on a separate, higher-rate meter once enabled. |
| Environment | `FABRIC_POC_HASH_SALT` set to any non-empty string for local runs (used to hash synthetic identifiers; never commit a real value) |
| Cloud approval | A scope file naming the approved workspace, capacity, budget and approver; only needed for `cloud_smoke.py --execute` |

### Tenant and workspace settings

- Workspace setting Data Warehouse > New metadata sync (for new SQL analytics endpoints; existing endpoints need the upgrade APIs).
- Workspace monitoring enabled for the warehouse activity table (Admin; billed at Eventhouse rates).
- GPU query acceleration: Microsoft approval after the registration form; never assume it is available.

### Authentication and minimal permissions

Local scripts need no credentials. `cloud_smoke.py` uses `DefaultAzureCredential` (your signed-in identity or a managed identity); no secret is stored in a file or typed on a command line.

| Task | Minimal permission |
|---|---|
| Run queries, view `queryinsights` views | Contributor or higher (Query Insights); Viewer can query |
| Custom SQL pools and classifier; Monitor; query acceleration toggle | Workspace Admin |
| `ALTER DATABASE ... SET RESULT_SET_CACHING` | Item Admin, Member or Contributor |
| Refresh SQL analytics endpoint metadata (REST, pipeline activity) | Contributor or higher |
| `sys.sp_dw_refresh_ext_table` | Contributor or above on the endpoint workspace |

## 🧪 Part A: LOCAL simulation (no Fabric)

All commands run from the repository root. Working directory: `<repo-root>`.

1. Set the salt (placeholder value; any non-empty string):

   ```bash
   export FABRIC_POC_HASH_SALT=<any-local-string>
   ```
2. Check the environment (no network calls). Expect exit 0 and `PREFLIGHT OK`:

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/preflight.py
   ```
3. Generate the deterministic inputs (seeded; reruns are byte-identical; output is not committed):

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/generate_sample_inputs.py --out scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/sample_inputs/generated
   ```
   Expect `wrote 4 files to <out> (103890 bytes, seed=7)`.
4. Run the local assertions. Expect exit 0:

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/local_validation.py
   ```
   Expect 20 `PASS` lines, no `FAIL`, ending with the last line below. Selected expected lines:

   ```text
   PASS repeated query returns an identical result hash
   INFO result rows: 60
   INFO files read for zone='high-limit': unclustered=20/20, clustered=6/20
   LOCAL VALIDATION OK (simulation only; not executed in Fabric)
   ```

## ☁️ Part B: FABRIC and PORTAL steps (approved scope only)

Run these only in a workspace and capacity you have approved in writing. Replace every `<placeholder>` with your own value; record the id of everything you create (cleanup uses those ids only).

1. **Create the objects (Fabric portal).** Create warehouse `wh_slots_demo` and lakehouse `lh_gold` in the approved workspace. Record both ids.
2. **Load telemetry.** Upload `slot_telemetry.csv` to `lh_gold` `Files/landing/`, then load `dbo.fact_slot_telemetry` in the warehouse with `COPY INTO` (see group 06 for the pattern). Expect 2,000 rows.
3. **Build a table big enough for caching.** Result set caching needs at least 100,000 rows:

   ```sql
   SELECT t.*, k.n AS copy_no INTO dbo.fact_slot_telemetry_big
   FROM dbo.fact_slot_telemetry t
   CROSS JOIN (SELECT TOP (60) ROW_NUMBER() OVER (ORDER BY event_id) AS n FROM dbo.fact_slot_telemetry) k;
   SELECT COUNT(*) FROM dbo.fact_slot_telemetry_big;   -- expect 120000
   ```
4. **Cache check.** Run this twice and read the cache columns:

   ```sql
   SELECT event_date, SUM(coin_in) AS coin_in FROM dbo.fact_slot_telemetry_big WHERE zone = 'high-limit' GROUP BY event_date;
   SELECT TOP 5 result_cache_hit FROM queryinsights.exec_requests_history ORDER BY start_time DESC;  -- allow ~15 min lag
   ```
5. **Clustering (preview).** Create a clustered copy and compare scan columns:

   ```sql
   CREATE TABLE dbo.fact_slot_telemetry_clustered WITH (CLUSTER BY (zone, event_date))
   AS SELECT * FROM dbo.fact_slot_telemetry;
   ```
6. **SQL pools.** Workspace settings > SQL pool: create `ReportingPool` (60) and `LoadPool` (40) with an application-name classifier; run a query from each application name; read `sql_pool_name` after 10 to 15 minutes.
7. **Endpoint sync.** In `lh_gold` write a Delta table from a notebook, open its SQL analytics endpoint, and compare freshness; check `sys.dm_db_external_tables_log_status`; refresh one table with `EXEC sys.sp_dw_refresh_ext_table "dbo.<table>";` (data-only change) or the REST refresh for schema changes.
8. **Metadata sync version.** Open the endpoint item details and read Metadata sync. Run only the preflight API for upgrade assessment.

The dry-run scripted equivalent is `python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/cloud_smoke.py` (prints the planned REST calls and portal steps, makes no network calls). `--execute --scope-file <path-to-scope.json>` is only for an approved tenant; the scope file must name `workspace_id`, `capacity_name`, `budget_usd` and `approved_by`.

## 🔎 Row-by-row sections and verification

Every capability row has one section: what it is, how to verify it, and what you should observe. **Local** results come from Part A; **Portal** results from Part B. Anything marked *Docs only* has no runnable step here.

### `analytics-warehouse-data-clustering`

- **Availability:** Public preview. **Mode:** Local+Portal. Public preview; 1 to 4 columns set at CREATE TABLE or CTAS only; no SELECT INTO; unsupported types include bit, LOB, varbinary, uniqueidentifier.
- **What:** `CLUSTER BY` co-locates rows with similar key values. Benefit depends on your data and filters.
- **Verify:** Local: count of simulated files a predicate must read, unsorted versus sorted by the cluster keys. Portal: compare `data_scanned_*` and `allocated_cpu_time_ms` in `queryinsights.exec_requests_history` for a clustered copy against the original; do not compare wall-clock time.
- **Expect:** Local fixture prints `files read for zone='high-limit': unclustered=20/20, clustered=6/20` (a file-skipping illustration only). Portal numbers are yours to record; no improvement is promised.

### `analytics-warehouse-result-set-caching`

- **Availability:** GA. **Mode:** Local+Portal. Table of at least 100,000 rows and result of at most 10,000 rows; not used with RLS, DDM, time travel, cross-database queries, explicit transactions, window aggregates or non-deterministic functions.
- **What:** Repeated identical queries can be served from the result set cache; on by default.
- **Verify:** Local: the repeated query hash is identical and the eligibility rules hold. Portal: build a 120,000-row table, run the same aggregate twice and read `result_cache_hit`.
- **Expect:** Both runs return the same 60 result rows and the same hash; `result_cache_hit` = 1 (created) then 2 (hit). Do not report timing.

### `analytics-warehouse-distributed-bitmap-filters`

- **Availability:** GA. **Mode:** Docs only. Engine optimization; not user-configurable.
- **What:** Join-time filter pushdown for fact-to-dimension joins.
- **Verify:** Nothing to configure or demo. Verification: confirm no setting exists (feature page) and that no gain is asserted in this demo.
- **Expect:** No measured claim; recorded as documentation-only.

### `analytics-warehouse-usage-based-estimations`

- **Availability:** GA. **Mode:** Docs only. Engine optimization; not user-configurable.
- **What:** The optimizer reuses cardinalities from prior runs.
- **Verify:** Nothing to configure. Verification as above.
- **Expect:** No measured claim; documentation-only.

### `analytics-warehouse-gpu-query-acceleration`

- **Availability:** Public preview. **Mode:** Docs only. Limited public preview, gated by registration and Microsoft approval; separate higher-rate CU meter; enabling cancels running queries.
- **What:** GPU-accelerated execution for eligible read-only analytical queries.
- **Verify:** Not scripted and not demonstrated. If your tenant is approved, follow the feature page and read `is_accelerated` in `queryinsights.exec_requests_history`.
- **Expect:** Do not publish an acceleration number without measured, comparable runs.

### `analytics-warehouse-sql-pool-classifier`

- **Availability:** GA. **Mode:** Local+Portal. Workspace Admin only; one classifier type per workspace; pool percentages sum to 100 or less; applies to the warehouse and endpoint together.
- **What:** Custom SQL pools with a statement classifier (statement type, application name or app-name regex).
- **Verify:** Local: classifier routing and pool-percentage checks. Portal: Workspace settings > SQL pool, create `ReportingPool` 60 and `LoadPool` 40, wait 10 to 15 minutes, read `sql_pool_name`.
- **Expect:** Local: `pipeline-loader` -> LoadPool, `powerbi` and `ssms` -> ReportingPool. Portal shows the same pool names in `exec_requests_history`; revert to built-in at the end.

### `analytics-warehouse-monitor-query-insights`

- **Availability:** Public preview. **Mode:** Portal. Monitor is public preview and Workspace Admin only; Query Insights is GA with 30 days of history and about 15 minutes lag.
- **What:** Monitor (formerly Query Activity) and the `queryinsights` views.
- **Verify:** Run three queries; open Monitor as Admin and query `queryinsights.exec_requests_history`.
- **Expect:** The three statements appear (after the documented lag) with row counts and `data_scanned_*` values.

### `analytics-warehouse-query-editor-sharing-activator`

- **Availability:** GA. **Mode:** Portal. Editor enhancements GA; sharing and Activator integration are preview.
- **What:** SQL query editor improvements, copy/share queries with context, Activator alerts.
- **Verify:** Open a saved query, share it with a colleague in your test tenant and (preview) create an Activator rule.
- **Expect:** The recipient opens the query text; the rule fires only on the condition you set.

### `analytics-sqlep-metadata-sync-v2`

- **Availability:** GA. **Mode:** Local+Portal. GA (Nov 2026); multi-part checkpoints, id-mode column mapping and 1,000+ commits since checkpoint must be addressed before upgrade; upgrade modifies tables, so use a maintenance window.
- **What:** New metadata sync (V2): external-tables architecture; upgrade assessment and upgrade REST APIs.
- **Verify:** Local: preflight findings on four simulated tables. Portal: item details > Metadata sync; run the preflight API only (no upgrade) on a copy.
- **Expect:** Local: 1 clean table and 3 flagged (`multi-part checkpoint`, `id column mapping`, `more than 1,000 commits since last checkpoint`).

### `analytics-sqlep-delta-column-mapping`

- **Availability:** Public preview. **Mode:** Local+Portal. Preview on the endpoint: name mapping supported, by-ID not.
- **What:** Delta tables with column mapping surface on the SQL analytics endpoint.
- **Verify:** Local: `name` passes, `id` is flagged. Portal: write a Delta table with name mapping in a lakehouse and query its endpoint.
- **Expect:** The table appears with its logical column names.

### `analytics-sqlep-refresh-activity`

- **Availability:** Public preview. **Mode:** Portal. Public preview; fails intermittently under lock contention.
- **What:** Pipeline activity that refreshes endpoint metadata (REST `refreshMetadata` is the scripted equivalent).
- **Verify:** Add one activity at the end of a pipeline, or use `cloud_smoke.py` with an approved scope.
- **Expect:** The refresh returns per-table statuses; if lock contention fails it, use a single activity at the end or a 15-minute schedule.

### `analytics-sqlep-delta-checkpoint-v2`

- **Availability:** GA. **Mode:** Local+Portal. GA; classic and v2 checkpoint policies are supported; multi-part checkpoints are deprecated and fail to update.
- **What:** Metadata sync supports Delta checkpoint V2.
- **Verify:** Local: the v2-policy fixture table has no findings. Portal: inspect `sys.dm_db_external_tables_log_status` for `latest_checkpoint_version`.
- **Expect:** `is_blocked` = 0 and `latest_checkpoint_version` is populated for the v2 table.

## 🛠️ Error recovery

| Symptom | Recovery |
|---|---|
| `result_cache_hit` stays 0 | The table has fewer than 100,000 rows, the result exceeds 10,000 rows or the query uses an excluded feature (RLS, time travel, explicit transaction, non-deterministic function). |
| No new rows on the endpoint | Trigger a refresh (portal, `sys.sp_dw_refresh_ext_table`, or REST); schedule table maintenance to cut file counts. |
| Refresh fails with `LockConflict` | Use one refresh at the end of the pipeline or a recurring 15-minute refresh. |
| `sql_pool_name` empty | Wait 10 to 15 minutes; confirm the classifier type and that the app name matches exactly. |
| Upgrade preflight reports blockers | Fix them (checkpoint policy, id column mapping, checkpoint creation) before any upgrade; failed tables stay V1 and do not sync automatically. |

## 💰 Cost bounds

- Clustering adds ingestion cost; caching and Query Insights have no separate documented charge.
- GPU acceleration is not used. Workspace monitoring (if enabled) bills at Eventhouse rates; disable it afterwards.
- The 120,000-row table is small; pause the capacity when done and set `budget_usd` to an amount you approve.

## 🧹 Cleanup (only what you created)

Delete by recorded id or exact name. Never delete by wildcard or name pattern, and never touch a resource you did not create.

- Drop `dbo.fact_slot_telemetry_big`, `dbo.fact_slot_telemetry_clustered` and `dbo.fact_slot_telemetry` (tables you created).
- Revert the SQL pool configuration to the built-in setup (or set `customSQLPoolsEnabled` to false) and delete the pools you created by name.
- Disable workspace monitoring only if you enabled it for this demo.
- Delete `wh_slots_demo` and `lh_gold` only if you created them and recorded their ids; delete uploaded landing files.
- Delete `sample_inputs/generated/` locally.

## 🔗 Related

- [Warehouse performance features](../../../../features/warehouse-performance-features.md)
- [SQL analytics endpoint sync](../../../../features/sql-analytics-endpoint-sync.md)
- [ALTER DATABASE SET](../../../../features/warehouse-alter-database-set.md)
- [Manufacturing predictive maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md)
- [TEST_PLAN.md](TEST_PLAN.md)
