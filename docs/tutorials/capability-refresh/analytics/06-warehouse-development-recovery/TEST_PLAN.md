# 06: Test Plan, Warehouse Development and Recovery: T-SQL, Clone, Time Travel, Snapshots, Ingestion and CI/CD

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is a simulation of documented rules. Sections 2 and 3 are unexecuted procedures; no result below is evidence of Fabric behaviour until you record it.

Walkthrough: [README.md](README.md)

## 1. Local deterministic validation

Run from the repository root. Working directory: `<repo-root>`.

- [ ] `export FABRIC_POC_HASH_SALT=<any-local-string>`
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/preflight.py` -> exit 0, prints `PREFLIGHT OK for warehouse-development-recovery (no network calls were made)`.
- [ ] With the salt unset, `python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/preflight.py` -> exit 1 and prints `PREFLIGHT FAILED` naming `FABRIC_POC_HASH_SALT`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/generate_sample_inputs.py --out scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/sample_inputs/generated` -> exit 0, `wrote 3 files to <out> (48406 bytes, seed=6)`.
- [ ] Re-run the generator with `--out <second-dir>`; `manifest.json` is byte-identical (seeded, deterministic).
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/local_validation.py` -> exit 0; 21 `PASS`, 0 `FAIL`; last line `LOCAL VALIDATION OK (simulation only; not executed in Fabric)`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/cloud_smoke.py` (default dry run) -> exit 0; prints `DRY RUN (no network calls)`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/cloud_smoke.py --execute` -> exit 2 and prints that `--scope-file` is required.
- [ ] Fixtures under `sample_inputs/generated/` stay under 200 KB in total.

Selected expected output:

```text
PASS cage_transactions has 1200 rows (got 1200)
PASS time travel at T+10h returns 1000 rows
PASS restore in place from 'before_drop' recovers 1150 rows
LOCAL VALIDATION OK (simulation only; not executed in Fabric)
```

## 2. Portal manual validation

Record the observed value next to each box. A preview item must be labelled preview in anything you publish. *Docs only* rows have nothing to tick except confirming the label.

- [ ] `analytics-warehouse-overview-tsql` (GA, Local+Portal): Create `dbo.cage_transactions` and load the 1,200-row CSV with `COPY INTO` (step 3). Expect: `SELECT COUNT(*)` returns 1,200 and `SELECT COUNT(*) WHERE amount >= 10000` returns 12.
- [ ] `analytics-warehouse-data-retention-config` (Public preview, Portal): Workspace Admin: increase (never decrease) the setting and read it back from `sys.databases` (step 4). Expect: `time_travel_retention_period_days` shows 45 and `time_travel_retention_cutoff_date` is populated.
- [ ] `analytics-warehouse-time-travel` (GA, Local+Portal): Local: replay shows 1,000 / 1,200 / 1,150 rows at T+10h / T+30h / T+50h. Portal: step 5. Expect: As of `<t1-utc>` (before the delete) 1,200 rows; current table 1,150 rows.
- [ ] `analytics-warehouse-sql-endpoint-time-travel` (Public preview, Portal): On a preview tenant, run the same OPTION clause against a lakehouse table whose history you created. Expect: Row counts match the Delta history you wrote; a timestamp beyond vacuum retention fails.
- [ ] `analytics-warehouse-clone-table` (GA, Local+Portal): Local: clone at T+10h holds 1,000 rows and edits do not touch the source. Portal: step 6. Expect: Clone as of `<t1-utc>` has 1,200 rows while the source has 1,150; updating the clone leaves the source unchanged.
- [ ] `analytics-warehouse-snapshots` (GA, Portal): Create a snapshot at `<t1-utc>` (step 8) and query it. Expect: The snapshot shows 1,200 rows; `INSERT` into it is rejected as read-only.
- [ ] `analytics-warehouse-restore-in-place` (GA, Local+Portal): Local: dropped table recovered with 1,150 rows. Portal: step 9 (create restore point, drop table, restore). Expect: After restore the table exists with 1,150 rows; Error 5064 means resubmit the restore. Local minimum restore points: 1 day -> 1, 7 -> 5, 20 -> 14, 30+ -> 20.
- [ ] `analytics-warehouse-dropped-warehouse-recovery` (GA, Portal): Delete only the demo warehouse id recorded in the state file, then Restore from Recycle bin (step 10). Expect: The warehouse reappears with its tables; a name clash is auto-renamed in the portal.
- [ ] `analytics-warehouse-alter-column` (Public preview, Local+Portal): Local: a metadata-only change leaves all row values unchanged. Portal: pick an allowed change from the feature page and confirm row count is unchanged. Expect: Row count stays 1,150 and values are identical before and after.
- [ ] `analytics-warehouse-ai-functions` (Public preview, Docs only unless the tenant is approved for preview): On an approved preview tenant follow the feature page example; no local simulation is possible. Expect: Per the feature page; record the output type and row count.
- [ ] `analytics-warehouse-tsql-enhancements-qualify` (Public preview, Local+Portal): Local: latest row per player via pandas. Portal: step 7. Expect: 149 rows (one per distinct player in the fixture).
- [ ] `analytics-warehouse-identity-columns` (GA, Local+Portal): Local: uniqueness after reseed. Portal: create `dbo.audit_log` with an IDENTITY column, insert 5 rows, count distinct ids. Expect: 5 rows, 5 distinct ids (do not assert ordering).
- [ ] `analytics-warehouse-copy-into-workspace-identity` (GA, Portal): Repeat the load in step 3 using workspace identity. Expect: 1,200 rows loaded with no secret in the statement.
- [ ] `analytics-warehouse-bulk-copy-api` (Public preview, Docs only unless the tenant is approved for preview): On an approved preview tenant load the CSV with `bcp` using Entra auth. Expect: 1,200 rows; vendor batch guidance (roughly 150 MB to 1 GB) is guidance, not a measurement.
- [ ] `analytics-warehouse-source-control-cicd` (Public preview, Portal): Connect the workspace to a test Git repo you own and commit the warehouse. Expect: The commit contains the `.sqlproj` and table `.sql` files. `ALTER DATABASE ... SET` is not propagated by deployments (apply as post-deploy steps).
- [ ] `analytics-warehouse-user-data-function-integration` (Public preview, Docs only unless the tenant is approved for preview): Follow the feature page `user-data-functions.md` on a preview tenant. Expect: Per the feature page.
- [ ] `analytics-warehouse-mcp-and-skills` (Public preview, Docs only unless the tenant is approved for preview): Follow `fabric-mcp.md` with a read-only identity; do not give an agent write access to the demo warehouse. Expect: Read-only diagnostics return metadata only.
- [ ] `analytics-warehouse-tsql-regex-functions` (Public preview, Local+Portal): Local: pandas `str.match('^cash_')` count. Portal: step 7 regex query. Expect: 592 rows of the full 1,200 start with `cash_` (565 after the step 5 delete leaves 1,150 rows).

## 3. Cloud smoke test (not executed in Fabric)

**Status: not executed in Fabric (as of 2026-12-04).** No result exists. Do not mark any box until a human has run it in an approved tenant.

Prerequisites:

- [ ] A written approval naming the workspace, the Fabric capacity and a budget cap; recorded in a scope JSON file (`workspace_id`, `capacity_name`, `budget_usd`, `approved_by`, plus the group-specific id the script names).
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/preflight.py --scope-file <path-to-scope.json>` exits 0.
- [ ] Signed in with an identity that has the minimal permissions in the README (Azure CLI, Visual Studio Code or a managed identity); no secret on the command line.

Approved-scope run (only after the approval above):

- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/cloud_smoke.py` first, and review the planned operations.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/cloud_smoke.py --execute --scope-file <path-to-scope.json>` -> exit 0 or a clear stop message; polling is bounded (`--max-polls`, default 20).
- [ ] Open `temp/fabric-capability-refresh/item4b/created_resources.json` (the state file) and confirm it lists every id created.

Manual checks after the smoke run:

- [ ] The resources created exist in the approved workspace only.
- [ ] Capacity usage in the Capacity Metrics app stays within the approved budget.
- [ ] Cleanup done by recorded id (README cleanup section); nothing deleted by wildcard.

Evidence to attach when it is eventually run: tenant, region, SKU, date, scope file name (not its secrets), outputs, and any deviation from the README expectations.
