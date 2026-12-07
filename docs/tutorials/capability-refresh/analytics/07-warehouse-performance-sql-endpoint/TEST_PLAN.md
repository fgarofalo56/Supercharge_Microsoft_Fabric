# 07: Test Plan, Warehouse Performance Features and SQL Analytics Endpoint Behavior

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is a simulation of documented rules. Sections 2 and 3 are unexecuted procedures; no result below is evidence of Fabric behaviour until you record it.

Walkthrough: [README.md](README.md)

## 1. Local deterministic validation

Run from the repository root. Working directory: `<repo-root>`.

- [ ] `export FABRIC_POC_HASH_SALT=<any-local-string>`
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/preflight.py` -> exit 0, prints `PREFLIGHT OK for warehouse-performance-sql-endpoint (no network calls were made)`.
- [ ] With the salt unset, `python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/preflight.py` -> exit 1 and prints `PREFLIGHT FAILED` naming `FABRIC_POC_HASH_SALT`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/generate_sample_inputs.py --out scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/sample_inputs/generated` -> exit 0, `wrote 4 files to <out> (103890 bytes, seed=7)`.
- [ ] Re-run the generator with `--out <second-dir>`; `manifest.json` is byte-identical (seeded, deterministic).
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/local_validation.py` -> exit 0; 20 `PASS`, 0 `FAIL`; last line `LOCAL VALIDATION OK (simulation only; not executed in Fabric)`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/cloud_smoke.py` (default dry run) -> exit 0; prints `DRY RUN (no network calls)`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/cloud_smoke.py --execute` -> exit 2 and prints that `--scope-file` is required.
- [ ] Fixtures under `sample_inputs/generated/` stay under 200 KB in total.

Selected expected output:

```text
PASS repeated query returns an identical result hash
INFO result rows: 60
INFO files read for zone='high-limit': unclustered=20/20, clustered=6/20
LOCAL VALIDATION OK (simulation only; not executed in Fabric)
```

## 2. Portal manual validation

Record the observed value next to each box. A preview item must be labelled preview in anything you publish. *Docs only* rows have nothing to tick except confirming the label.

- [ ] `analytics-warehouse-data-clustering` (Public preview, Local+Portal): Local: count of simulated files a predicate must read, unsorted versus sorted by the cluster keys. Portal: compare `data_scanned_*` and `allocated_cpu_time_ms` in `queryinsights.exec_requests_history` for a clustered copy against the original; do not compare wall-clock time. Expect: Local fixture prints `files read for zone='high-limit': unclustered=20/20, clustered=6/20` (a file-skipping illustration only). Portal numbers are yours to record; no improvement is promised.
- [ ] `analytics-warehouse-result-set-caching` (GA, Local+Portal): Local: the repeated query hash is identical and the eligibility rules hold. Portal: build a 120,000-row table, run the same aggregate twice and read `result_cache_hit`. Expect: Both runs return the same 60 result rows and the same hash; `result_cache_hit` = 1 (created) then 2 (hit). Do not report timing.
- [ ] `analytics-warehouse-distributed-bitmap-filters` (GA, Docs only): Nothing to configure or demo. Verification: confirm no setting exists (feature page) and that no gain is asserted in this demo. Expect: No measured claim; recorded as documentation-only.
- [ ] `analytics-warehouse-usage-based-estimations` (GA, Docs only): Nothing to configure. Verification as above. Expect: No measured claim; documentation-only.
- [ ] `analytics-warehouse-gpu-query-acceleration` (Public preview, Docs only): Not scripted and not demonstrated. If your tenant is approved, follow the feature page and read `is_accelerated` in `queryinsights.exec_requests_history`. Expect: Do not publish an acceleration number without measured, comparable runs.
- [ ] `analytics-warehouse-sql-pool-classifier` (GA, Local+Portal): Local: classifier routing and pool-percentage checks. Portal: Workspace settings > SQL pool, create `ReportingPool` 60 and `LoadPool` 40, wait 10 to 15 minutes, read `sql_pool_name`. Expect: Local: `pipeline-loader` -> LoadPool, `powerbi` and `ssms` -> ReportingPool. Portal shows the same pool names in `exec_requests_history`; revert to built-in at the end.
- [ ] `analytics-warehouse-monitor-query-insights` (Public preview, Portal): Run three queries; open Monitor as Admin and query `queryinsights.exec_requests_history`. Expect: The three statements appear (after the documented lag) with row counts and `data_scanned_*` values.
- [ ] `analytics-warehouse-query-editor-sharing-activator` (GA, Portal): Open a saved query, share it with a colleague in your test tenant and (preview) create an Activator rule. Expect: The recipient opens the query text; the rule fires only on the condition you set.
- [ ] `analytics-sqlep-metadata-sync-v2` (GA, Local+Portal): Local: preflight findings on four simulated tables. Portal: item details > Metadata sync; run the preflight API only (no upgrade) on a copy. Expect: Local: 1 clean table and 3 flagged (`multi-part checkpoint`, `id column mapping`, `more than 1,000 commits since last checkpoint`).
- [ ] `analytics-sqlep-delta-column-mapping` (Public preview, Local+Portal): Local: `name` passes, `id` is flagged. Portal: write a Delta table with name mapping in a lakehouse and query its endpoint. Expect: The table appears with its logical column names.
- [ ] `analytics-sqlep-refresh-activity` (Public preview, Portal): Add one activity at the end of a pipeline, or use `cloud_smoke.py` with an approved scope. Expect: The refresh returns per-table statuses; if lock contention fails it, use a single activity at the end or a 15-minute schedule.
- [ ] `analytics-sqlep-delta-checkpoint-v2` (GA, Local+Portal): Local: the v2-policy fixture table has no findings. Portal: inspect `sys.dm_db_external_tables_log_status` for `latest_checkpoint_version`. Expect: `is_blocked` = 0 and `latest_checkpoint_version` is populated for the v2 table.

## 3. Cloud smoke test (not executed in Fabric)

**Status: not executed in Fabric (as of 2026-12-04).** No result exists. Do not mark any box until a human has run it in an approved tenant.

Prerequisites:

- [ ] A written approval naming the workspace, the Fabric capacity and a budget cap; recorded in a scope JSON file (`workspace_id`, `capacity_name`, `budget_usd`, `approved_by`, plus the group-specific id the script names).
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/preflight.py --scope-file <path-to-scope.json>` exits 0.
- [ ] Signed in with an identity that has the minimal permissions in the README (Azure CLI, Visual Studio Code or a managed identity); no secret on the command line.

Approved-scope run (only after the approval above):

- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/cloud_smoke.py` first, and review the planned operations.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/cloud_smoke.py --execute --scope-file <path-to-scope.json>` -> exit 0 or a clear stop message; polling is bounded (`--max-polls`, default 20).
- [ ] Open `temp/fabric-capability-refresh/item4b/created_resources.json` (the state file) and confirm it lists every id created.

Manual checks after the smoke run:

- [ ] The resources created exist in the approved workspace only.
- [ ] Capacity usage in the Capacity Metrics app stays within the approved budget.
- [ ] Cleanup done by recorded id (README cleanup section); nothing deleted by wildcard.

Evidence to attach when it is eventually run: tenant, region, SKU, date, scope file name (not its secrets), outputs, and any deviation from the README expectations.
