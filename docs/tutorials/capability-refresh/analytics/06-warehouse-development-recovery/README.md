# 06: Warehouse Development and Recovery: T-SQL, Clone, Time Travel, Snapshots, Ingestion and CI/CD

![Status](https://img.shields.io/badge/Status-Authored%2C%20not%20executed%20in%20Fabric-orange) ![Group](https://img.shields.io/badge/Bundle-Analytics-blue) ![Rows](https://img.shields.io/badge/Capability%20rows-18-informational)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    This walkthrough was authored from Microsoft Learn and the repository's capability matrix. No step has been run against a Fabric tenant by this repository. The local scripts are a **simulation of documented rules** and prove nothing about service behaviour. A feature page's Complete badge is neither product availability nor execution evidence.

!!! note "Local simulation versus Fabric"
    Steps marked **LOCAL** run on your machine with Python and pandas and never touch Fabric. Steps marked **FABRIC** or **PORTAL** need an approved workspace and capacity. Expected observations are written next to each; record yours in `TEST_PLAN.md` and treat any difference as a finding.

**Test plan:** [TEST_PLAN.md](TEST_PLAN.md) | **Scripts:** `scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/`

## 🎯 Business use case

A casino compliance team keeps cage transactions (synthetic: 1,200 rows, 150 hashed player ids, 12 rows at or above the $10,000 CTR threshold, no PII) in a Fabric warehouse. After a bad delete and an accidental table drop, they must show they can query yesterday's state, clone a point-in-time copy for an investigation, pin a read-only snapshot for an audit, and restore the warehouse.

Related use-case page: [Financial fraud detection](../../../../use-cases/financial-fraud-detection.md).

## ✅ Availability (as of 2026-12-04)

Labels come from the capability matrix (`docs/validation/fabric-capability-coverage.yaml`). Never present a preview item as generally available, and never run a roadmap or unconfirmed item.

| Row id | Availability | Mode | Caveat |
|---|---|---|---|
| `analytics-warehouse-overview-tsql` | GA | Local+Portal | The SQL analytics endpoint stays read-only; DML needs a warehouse. |
| `analytics-warehouse-data-retention-config` | Public preview | Portal | Public preview; whole days 1 to 120; default 30; decreasing is irreversible for data access. |
| `analytics-warehouse-time-travel` | GA | Local+Portal | UTC only; one `FOR TIMESTAMP AS OF` per SELECT; not in view definitions; not in Power BI Desktop DirectQuery. |
| `analytics-warehouse-sql-endpoint-time-travel` | Public preview | Portal | Public preview for the endpoint; only endpoints with the new metadata sync; limited by Delta vacuum retention, not warehouse retention. |
| `analytics-warehouse-clone-table` | GA | Local+Portal | Same warehouse only; no schema or warehouse clone; not on the SQL analytics endpoint. |
| `analytics-warehouse-snapshots` | GA | Portal | Read-only child item; not Direct Lake; not on the SQL analytics endpoint; not a shortcut source. |
| `analytics-warehouse-restore-in-place` | GA | Local+Portal | Warehouse only; Workspace Admin restores; cannot restore to a new name or workspace; restore points every 8 h. |
| `analytics-warehouse-dropped-warehouse-recovery` | GA | Portal | Needs the Item Recovery tenant setting. |
| `analytics-warehouse-alter-column` | Public preview | Local+Portal | Public preview; warehouse only; see the restriction table on the feature page for allowed changes. |
| `analytics-warehouse-ai-functions` | Public preview | Docs only unless the tenant is approved for preview | Public preview; needs AI prerequisites. |
| `analytics-warehouse-tsql-enhancements-qualify` | Public preview | Local+Portal | Preview per the matrix; the feature page labels the stage unconfirmed, so treat as preview. Scalar user-defined functions are Public preview and are not run in this demo. |
| `analytics-warehouse-identity-columns` | GA | Local+Portal | `bigint` only; no seed or increment; cannot be added to an existing table; values unique but not ordered or gap-free. |
| `analytics-warehouse-copy-into-workspace-identity` | GA | Portal | Needs a workspace identity with access to the source. |
| `analytics-warehouse-bulk-copy-api` | Public preview | Docs only unless the tenant is approved for preview | Public preview; Entra authentication only; warehouse only. |
| `analytics-warehouse-source-control-cicd` | Public preview | Portal | Public preview (source control, CI/CD 2.0, deployment pipeline pre/post scripts). |
| `analytics-warehouse-user-data-function-integration` | Public preview | Docs only unless the tenant is approved for preview | Public preview. |
| `analytics-warehouse-mcp-and-skills` | Public preview | Docs only unless the tenant is approved for preview | MCP server is preview; the sqldw-cli read-only diagnostics are GA (split). |
| `analytics-warehouse-tsql-regex-functions` | Public preview | Local+Portal | Public preview; scalar functions only (no table-valued regex functions). |

Feature pages (corrected in this refresh; this walkthrough does not override them):

- [Warehouse recovery, clone and time travel](../../../../features/warehouse-recovery-clone-time-travel.md)
- [ALTER DATABASE SET](../../../../features/warehouse-alter-database-set.md)
- [Warehouse T-SQL enhancements](../../../../features/warehouse-t-sql-enhancements.md)
- [ALTER COLUMN](../../../../features/warehouse-alter-column.md)
- [Warehouse AI functions](../../../../features/warehouse-ai-functions.md)

## 🔧 Prerequisites

| Need | Detail |
|---|---|
| Local | Python 3.11.5 or later, `pandas` and `pyyaml` from the repository requirements, run from the repository root |
| Region and SKU | Fabric capacity F2 or larger (F64 is the POC SKU) in a region supporting Warehouse. Restore points cannot be created while the capacity is paused. |
| License | Fabric capacity (F, P or trial). Preview items need a tenant where the preview is available; AI functions also need the Copilot and AI prerequisites on the feature page. |
| Environment | `FABRIC_POC_HASH_SALT` set to any non-empty string for local runs (used to hash synthetic identifiers; never commit a real value) |
| Cloud approval | A scope file naming the approved workspace, capacity, budget and approver; only needed for `cloud_smoke.py --execute` |

### Tenant and workspace settings

- Item Recovery tenant setting on (default on, 3 to 90 days) for dropped warehouse recovery.
- Workspace identity configured for `COPY INTO` with workspace identity.
- Preview features (retention configuration, ALTER COLUMN, AI functions, regex, Bulk Copy API, CI/CD 2.0, MCP) only where the tenant exposes them.

### Authentication and minimal permissions

Local scripts need no credentials. `cloud_smoke.py` uses `DefaultAzureCredential` (your signed-in identity or a managed identity); no secret is stored in a file or typed on a command line.

| Task | Minimal permission |
|---|---|
| Create warehouse, tables, time travel queries, clones, user-defined restore points | Workspace Admin, Member or Contributor (Viewer can query and see restore points) |
| Restore in place; set retention period | Workspace Admin |
| Create or manage snapshots | Admin, Member or Contributor |
| Recover a dropped warehouse | Contributor or higher (the official article); the matrix lists Admin, see the feature page discrepancy note |
| Clone | `SELECT` on all source rows and columns, `CREATE TABLE` in the target schema |

## 🧪 Part A: LOCAL simulation (no Fabric)

All commands run from the repository root. Working directory: `<repo-root>`.

1. Set the salt (placeholder value; any non-empty string):

   ```bash
   export FABRIC_POC_HASH_SALT=<any-local-string>
   ```
2. Check the environment (no network calls). Expect exit 0 and `PREFLIGHT OK`:

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/preflight.py
   ```
3. Generate the deterministic inputs (seeded; reruns are byte-identical; output is not committed):

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/generate_sample_inputs.py --out scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/sample_inputs/generated
   ```
   Expect `wrote 3 files to <out> (48406 bytes, seed=6)`.
4. Run the local assertions. Expect exit 0:

   ```bash
   python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/local_validation.py
   ```
   Expect 21 `PASS` lines, no `FAIL`, ending with the last line below. Selected expected lines:

   ```text
   PASS cage_transactions has 1200 rows (got 1200)
   PASS time travel at T+10h returns 1000 rows
   PASS restore in place from 'before_drop' recovers 1150 rows
   LOCAL VALIDATION OK (simulation only; not executed in Fabric)
   ```

## ☁️ Part B: FABRIC and PORTAL steps (approved scope only)

Run these only in a workspace and capacity you have approved in writing. Replace every `<placeholder>` with your own value; record the id of everything you create (cleanup uses those ids only).

1. **Create the warehouse (Fabric portal).** In the approved workspace create warehouse `wh_cage_demo`. Record its item id as `<warehouse-id>`. (Or let `cloud_smoke.py --execute` create it after approval.)
2. **Stage the CSV.** Put `cage_transactions.csv` in a lakehouse `lh_bronze` under `Files/landing/` and note the path.
3. **Create and load (warehouse query editor).** Documented syntax, adjust the path:

   ```sql
   CREATE TABLE dbo.cage_transactions (
       txn_id INT, player_hash VARCHAR(16), txn_type VARCHAR(20), amount DECIMAL(12,2));
   COPY INTO dbo.cage_transactions
   FROM 'https://onelake.dfs.fabric.microsoft.com/<workspace-id>/<lakehouse-id>/Files/landing/cage_transactions.csv'
   WITH (FILE_TYPE = 'CSV', FIRSTROW = 2);
   SELECT COUNT(*) AS rows_loaded FROM dbo.cage_transactions;   -- expect 1200
   SELECT SYSUTCDATETIME() AS t1_utc;                           -- record as <t1-utc>
   ```
4. **Retention (Admin, preview).** Increase only:

   ```sql
   ALTER DATABASE CURRENT SET TIME_TRAVEL_RETENTION_PERIOD = 45 DAYS;
   SELECT name, time_travel_retention_period_days, time_travel_retention_cutoff_date FROM sys.databases;
   ```
5. **Change then time travel.**

   ```sql
   DELETE FROM dbo.cage_transactions WHERE txn_id BETWEEN 1 AND 50;
   SELECT COUNT(*) FROM dbo.cage_transactions;                                              -- expect 1150
   SELECT COUNT(*) FROM dbo.cage_transactions OPTION (FOR TIMESTAMP AS OF '<t1-utc>');      -- expect 1200
   ```
6. **Clone.**

   ```sql
   CREATE TABLE dbo.cage_transactions_clone AS CLONE OF dbo.cage_transactions AT '<t1-utc>';
   SELECT COUNT(*) FROM dbo.cage_transactions_clone;                                        -- expect 1200
   ```
7. **QUALIFY, regex and IDENTITY (preview features, where available).**

   ```sql
   SELECT txn_id, player_hash FROM dbo.cage_transactions
   QUALIFY ROW_NUMBER() OVER (PARTITION BY player_hash ORDER BY txn_id DESC) = 1;           -- expect 149 rows
   SELECT SUM(CASE WHEN REGEXP_LIKE(txn_type, '^cash_') THEN 1 ELSE 0 END) FROM dbo.cage_transactions;  -- expect 565 (592 on all 1,200 rows, before step 5)
   ```
8. **Snapshot.** Ribbon Management > New warehouse snapshot at `<t1-utc>`; query it.
9. **Restore in place.** Warehouse Settings > Restore points > Add a restore point named `before_drop`; then `DROP TABLE dbo.cage_transactions_clone;` and `DROP TABLE dbo.cage_transactions;`; as Workspace Admin restore `before_drop`. Expect `dbo.cage_transactions` back with 1,150 rows.
10. **Dropped warehouse recovery.** Delete only `wh_cage_demo` (the id you recorded), open the workspace Recycle bin and Restore it.

The dry-run scripted equivalent is `python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/cloud_smoke.py` (prints the planned REST calls and portal steps, makes no network calls). `--execute --scope-file <path-to-scope.json>` is only for an approved tenant; the scope file must name `workspace_id`, `capacity_name`, `budget_usd` and `approved_by`.

## 🔎 Row-by-row sections and verification

Every capability row has one section: what it is, how to verify it, and what you should observe. **Local** results come from Part A; **Portal** results from Part B. Anything marked *Docs only* has no runnable step here.

### `analytics-warehouse-overview-tsql`

- **Availability:** GA. **Mode:** Local+Portal. The SQL analytics endpoint stays read-only; DML needs a warehouse.
- **What:** Warehouse core: T-SQL, multi-table ACID transactions and `COPY INTO`.
- **Verify:** Create `dbo.cage_transactions` and load the 1,200-row CSV with `COPY INTO` (step 3).
- **Expect:** `SELECT COUNT(*)` returns 1,200 and `SELECT COUNT(*) WHERE amount >= 10000` returns 12.

### `analytics-warehouse-data-retention-config`

- **Availability:** Public preview. **Mode:** Portal. Public preview; whole days 1 to 120; default 30; decreasing is irreversible for data access.
- **What:** `TIME_TRAVEL_RETENTION_PERIOD` controls the window for time travel, clones, restore points and snapshots.
- **Verify:** Workspace Admin: increase (never decrease) the setting and read it back from `sys.databases` (step 4).
- **Expect:** `time_travel_retention_period_days` shows 45 and `time_travel_retention_cutoff_date` is populated.

### `analytics-warehouse-time-travel`

- **Availability:** GA. **Mode:** Local+Portal. UTC only; one `FOR TIMESTAMP AS OF` per SELECT; not in view definitions; not in Power BI Desktop DirectQuery.
- **What:** `OPTION (FOR TIMESTAMP AS OF '<utc-timestamp>')` returns data as it existed in the past.
- **Verify:** Local: replay shows 1,000 / 1,200 / 1,150 rows at T+10h / T+30h / T+50h. Portal: step 5.
- **Expect:** As of `<t1-utc>` (before the delete) 1,200 rows; current table 1,150 rows.

### `analytics-warehouse-sql-endpoint-time-travel`

- **Availability:** Public preview. **Mode:** Portal. Public preview for the endpoint; only endpoints with the new metadata sync; limited by Delta vacuum retention, not warehouse retention.
- **What:** Time travel against a lakehouse SQL analytics endpoint.
- **Verify:** On a preview tenant, run the same OPTION clause against a lakehouse table whose history you created.
- **Expect:** Row counts match the Delta history you wrote; a timestamp beyond vacuum retention fails.

### `analytics-warehouse-clone-table`

- **Availability:** GA. **Mode:** Local+Portal. Same warehouse only; no schema or warehouse clone; not on the SQL analytics endpoint.
- **What:** `CREATE TABLE ... AS CLONE OF` makes a zero-copy, then independent, table (current or past point in retention).
- **Verify:** Local: clone at T+10h holds 1,000 rows and edits do not touch the source. Portal: step 6.
- **Expect:** Clone as of `<t1-utc>` has 1,200 rows while the source has 1,150; updating the clone leaves the source unchanged.

### `analytics-warehouse-snapshots`

- **Availability:** GA. **Mode:** Portal. Read-only child item; not Direct Lake; not on the SQL analytics endpoint; not a shortcut source.
- **What:** A snapshot pins the warehouse at a UTC timestamp within retention; roll forward with `ALTER DATABASE [<snapshot>] SET TIMESTAMP`.
- **Verify:** Create a snapshot at `<t1-utc>` (step 8) and query it.
- **Expect:** The snapshot shows 1,200 rows; `INSERT` into it is rejected as read-only.

### `analytics-warehouse-restore-in-place`

- **Availability:** GA. **Mode:** Local+Portal. Warehouse only; Workspace Admin restores; cannot restore to a new name or workspace; restore points every 8 h.
- **What:** A restore overwrites the warehouse with a system or user-defined restore point (metadata operation).
- **Verify:** Local: dropped table recovered with 1,150 rows. Portal: step 9 (create restore point, drop table, restore).
- **Expect:** After restore the table exists with 1,150 rows; Error 5064 means resubmit the restore. Local minimum restore points: 1 day -> 1, 7 -> 5, 20 -> 14, 30+ -> 20.

### `analytics-warehouse-dropped-warehouse-recovery`

- **Availability:** GA. **Mode:** Portal. Needs the Item Recovery tenant setting.
- **What:** A deleted warehouse can be restored from the workspace Recycle bin.
- **Verify:** Delete only the demo warehouse id recorded in the state file, then Restore from Recycle bin (step 10).
- **Expect:** The warehouse reappears with its tables; a name clash is auto-renamed in the portal.

### `analytics-warehouse-alter-column`

- **Availability:** Public preview. **Mode:** Local+Portal. Public preview; warehouse only; see the restriction table on the feature page for allowed changes.
- **What:** Metadata-only schema change with `ALTER TABLE ... ALTER COLUMN`.
- **Verify:** Local: a metadata-only change leaves all row values unchanged. Portal: pick an allowed change from the feature page and confirm row count is unchanged.
- **Expect:** Row count stays 1,150 and values are identical before and after.

### `analytics-warehouse-ai-functions`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Public preview; needs AI prerequisites.
- **What:** AI functions in T-SQL (classify, sentiment, extraction and others).
- **Verify:** On an approved preview tenant follow the feature page example; no local simulation is possible.
- **Expect:** Per the feature page; record the output type and row count.

### `analytics-warehouse-tsql-enhancements-qualify`

- **Availability:** Public preview. **Mode:** Local+Portal. Preview per the matrix; the feature page labels the stage unconfirmed, so treat as preview. Scalar user-defined functions are Public preview and are not run in this demo.
- **What:** `QUALIFY` filters window-function results without a subquery.
- **Verify:** Local: latest row per player via pandas. Portal: step 7.
- **Expect:** 149 rows (one per distinct player in the fixture).

### `analytics-warehouse-identity-columns`

- **Availability:** GA. **Mode:** Local+Portal. `bigint` only; no seed or increment; cannot be added to an existing table; values unique but not ordered or gap-free.
- **What:** `IDENTITY` surrogate keys with `IDENTITY_INSERT` and `DBCC CHECKIDENT ... RESEED`.
- **Verify:** Local: uniqueness after reseed. Portal: create `dbo.audit_log` with an IDENTITY column, insert 5 rows, count distinct ids.
- **Expect:** 5 rows, 5 distinct ids (do not assert ordering).

### `analytics-warehouse-copy-into-workspace-identity`

- **Availability:** GA. **Mode:** Portal. Needs a workspace identity with access to the source.
- **What:** `COPY INTO ... WITH (CREDENTIAL = (IDENTITY = 'Workspace Identity'))`.
- **Verify:** Repeat the load in step 3 using workspace identity.
- **Expect:** 1,200 rows loaded with no secret in the statement.

### `analytics-warehouse-bulk-copy-api`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Public preview; Entra authentication only; warehouse only.
- **What:** `bcp` / `SqlBulkCopy` ingestion.
- **Verify:** On an approved preview tenant load the CSV with `bcp` using Entra auth.
- **Expect:** 1,200 rows; vendor batch guidance (roughly 150 MB to 1 GB) is guidance, not a measurement.

### `analytics-warehouse-source-control-cicd`

- **Availability:** Public preview. **Mode:** Portal. Public preview (source control, CI/CD 2.0, deployment pipeline pre/post scripts).
- **What:** Warehouse items in Git as SQL database project files; deployment pipelines.
- **Verify:** Connect the workspace to a test Git repo you own and commit the warehouse.
- **Expect:** The commit contains the `.sqlproj` and table `.sql` files. `ALTER DATABASE ... SET` is not propagated by deployments (apply as post-deploy steps).

### `analytics-warehouse-user-data-function-integration`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. Public preview.
- **What:** Call a User Data Function from T-SQL (external function).
- **Verify:** Follow the feature page `user-data-functions.md` on a preview tenant.
- **Expect:** Per the feature page.

### `analytics-warehouse-mcp-and-skills`

- **Availability:** Public preview. **Mode:** Docs only unless the tenant is approved for preview. MCP server is preview; the sqldw-cli read-only diagnostics are GA (split).
- **What:** Warehouse MCP server, Skills for Fabric and `sqldw-cli` diagnostics.
- **Verify:** Follow `fabric-mcp.md` with a read-only identity; do not give an agent write access to the demo warehouse.
- **Expect:** Read-only diagnostics return metadata only.

### `analytics-warehouse-tsql-regex-functions`

- **Availability:** Public preview. **Mode:** Local+Portal. Public preview; scalar functions only (no table-valued regex functions).
- **What:** `REGEXP_LIKE`, `REGEXP_REPLACE`, `REGEXP_SUBSTR`, `REGEXP_INSTR`, `REGEXP_COUNT`.
- **Verify:** Local: pandas `str.match('^cash_')` count. Portal: step 7 regex query.
- **Expect:** 592 rows of the full 1,200 start with `cash_` (565 after the step 5 delete leaves 1,150 rows).

## 🛠️ Error recovery

| Symptom | Recovery |
|---|---|
| `FOR TIMESTAMP AS OF` fails | Use UTC, at most 3 fractional-second digits, one hint per SELECT, and a time inside the retention window. |
| Clone beyond retention errors | Increase retention first (cannot recover data already cleaned up) or pick a newer timestamp. |
| Restore returns Error 5064 | Resubmit the restore. |
| Retention decrease blocked | An existing snapshot would be invalidated; advance or delete it first. |
| Restore point not created | The capacity may be paused or the warehouse inactive; resume and retry. |

## 💰 Cost bounds

- Compute for clone, restore-point creation and restore consumes capacity; restore itself adds no storage charge.
- Longer retention raises OneLake storage in proportion to daily change volume; this demo uses 1,200 rows, so storage is negligible.
- Pause the capacity when finished. Set `budget_usd` in the scope file to an amount you approve.

## 🧹 Cleanup (only what you created)

Delete by recorded id or exact name. Never delete by wildcard or name pattern, and never touch a resource you did not create.

- Drop `dbo.cage_transactions_clone` and `dbo.cage_transactions` and `dbo.audit_log` (tables this demo created).
- Delete the snapshot by its recorded name and the user-defined restore point `before_drop`.
- Delete warehouse `wh_cage_demo` by the recorded item id only if you created it for this demo (it is also the dropped-recovery target).
- Delete `lh_bronze` `Files/landing/cage_transactions.csv`, and `lh_bronze` itself only if you created it and recorded its id.
- Delete `sample_inputs/generated/` locally.

## 🔗 Related

- [Warehouse recovery, clone and time travel](../../../../features/warehouse-recovery-clone-time-travel.md)
- [ALTER DATABASE SET](../../../../features/warehouse-alter-database-set.md)
- [Warehouse T-SQL enhancements](../../../../features/warehouse-t-sql-enhancements.md)
- [ALTER COLUMN](../../../../features/warehouse-alter-column.md)
- [Warehouse AI functions](../../../../features/warehouse-ai-functions.md)
- [Financial fraud detection](../../../../use-cases/financial-fraud-detection.md)
- [TEST_PLAN.md](TEST_PLAN.md)
