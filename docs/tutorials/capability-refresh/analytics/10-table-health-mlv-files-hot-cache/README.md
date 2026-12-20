# Analytics 10: Table health, file-based materialized lake views and smart hot cache

!!! warning "Not executed in Fabric (as of 2026-12-19)"
    Nothing here ran in a Fabric tenant. The local steps are a simulation in plain Python over synthetic files, and the portal steps in Part B were written from Microsoft Learn. Two of the three parts are public preview: file-based materialized lake views and smart hot cache.

> **Bundle:** [Analytics](../index.md) | **Rows covered:** 3 (2 public preview) | **Learn pages read:** 2026-12-19 | **Execution evidence:** not-executed-in-fabric

---

## Business use case

A fictional permits office keeps its tables in a Lakehouse and wants three questions answered before it touches a tenant. Which tables need OPTIMIZE? Which files does a materialized lake view read when it refreshes a folder of CSV files? What Hot period would smart hot cache choose for an external table in an Eventhouse? The simulation shows each rule on small synthetic inputs so you can see the decision and the reason.

| Part | Question | Stage |
|---|---|---|
| Table health | Which action does the procedure's anomaly code call for? | GA |
| File-based materialized lake view | Which files does each refresh read? | Public preview |
| Smart hot cache | Which Hot period is chosen between MinHot and MaxHot? | Public preview |

Related pages, not repeated here: [Materialized lake views walkthrough](../04-materialized-lake-views/README.md) for table-based views and refresh, and [Eventhouse shortcuts and storage](../../../../features/eventhouse-shortcuts-and-storage.md) for the query acceleration policy.

## Capabilities covered

| Row id | Capability | Stage | Official source |
|---|---|---|---|
| `analytics-lakehouse-table-health-check` | Lakehouse table health check with `sys.sp_get_table_health_metrics` | GA | [Learn](https://learn.microsoft.com/sql/relational-databases/system-stored-procedures/sp-get-table-health-metrics-transact-sql?view=fabric) |
| `analytics-spark-mlv-file-data-ingestion` | Materialized lake views over CSV and Parquet files (`USING OneLake_Files`) | Public preview | [Learn](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/create-materialized-lake-view) |
| `intel-eventhouse-smart-query-acceleration` | Smart hot cache for query acceleration | Public preview | [Learn](https://learn.microsoft.com/kusto/management/smart-hot-cache?view=microsoft-fabric) |

Where the stage comes from. The smart hot cache page says public preview in its title and in a warning. The health procedure page and the file-ingestion section state no stage. For those two rows the matrix takes the stage from the Fabric July 2026 feature summary (health check, GA) and the Fabric November 2026 feature summary (file ingestion, public preview).

## Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | None for Part A. Part B needs a Lakehouse and, for smart hot cache, an Eventhouse with an external delta table. |
| Region | Any. |
| Permissions | Part A needs none. The health procedure needs at least VIEW DEFINITION on the table through the SQL analytics endpoint. Creating a view or changing a policy needs write access in a sandbox. Use the lowest role that works and grant nothing to make a step pass. |
| Local tools | Python 3.11.5 or later. The code uses the standard library only. |

## How this walkthrough is organised

1. Part A runs the simulation on your machine. It prints every decision.
2. Part B has one section per row id with portal steps and expected results. None of it was executed.
3. Part C is a dry-run script that prints a plan and never changes anything.

---

## Part A: Local simulation (no Fabric, no network)

Everything in Part A is a model of the rules Learn describes. A pass means the demo agrees with itself, not that Fabric behaves this way. Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/generate_sample_inputs.py --out temp/analytics-10
python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/local_validation.py --inputs temp/analytics-10
```

Expected: the first command writes six files; the second prints one section per row id and ends with `3/3 simulated rows checked, 0 portal-only rows, 0 failure(s)`. Output is identical on every run.

### A1. Table health (GA)

The procedure returns one row for a Lakehouse table through the SQL analytics endpoint. It does not cover Warehouse tables. The demo decides the action from `PotentialAnomalyType` alone. The counts and histograms explain the decision but never change it, and the check blanks them to prove it.

| Table (fictional) | Scenario | Code | Action |
|---|---|---|---|
| `dbo.PermitApplications` | healthy | 0 | no action |
| `dbo.InspectionEvents` | many small files | 3 | OPTIMIZE to compact |
| `dbo.ClaimAdjustments` | many deleted rows | 2 | OPTIMIZE to rewrite without deleted rows |
| `dbo.LicenseRenewals` | invalid file statistics | 1 | investigate the Delta log, re-run ingestion or OPTIMIZE |
| `dbo.FieldVisits` | no recent checkpoint | 4 | OPTIMIZE or trigger a checkpoint from Spark |
| `dbo.StagingEmpty` | empty table | 0 | no action |

The explanation lines compare the table's average rows per file with the 2 million that Learn gives, and its average file size with 1.2 GB. For `dbo.InspectionEvents` the average is 100,000 rows and 25,165,824 bytes per file, which is below both. For `dbo.ClaimAdjustments` the file sizes look fine and 24,000,000 of 60,000,000 rows are deleted, so the action comes from code 2 and the deleted-row count explains it. For `dbo.FieldVisits` the files look fine too. Only the code, with a snapshot 240 versions past the checkpoint, calls for action. Learn says the procedure returns only the most severe anomaly, so after maintenance you run it again.

OPTIMIZE does not run from the SQL analytics endpoint, which is read-only. Use a Spark notebook, the Lakehouse or a pipeline.

### A2. File-based materialized lake view (public preview)

Preview: the file-ingesting form of materialized lake views, `USING OneLake_Files`, is a public preview row. The simulation reads a folder of five CSV files and keeps a ledger of files already read. The ledger is the demo's device, not a Fabric structure.

| Refresh mode | Step | Files read | Rows after |
|---|---|---|---|
| `APPEND_ONLY` | create over files 01 and 02 | 01, 02 | 10 |
| `APPEND_ONLY` | add file 03, refresh | 03 only | 15 |
| `FULL` | add file 03, refresh | 01, 02, 03 | 15 |
| `FULL` | remove file 01, refresh | 02, 03 | 10 |
| `MIRROR` | add file 03, refresh | 03 only | 15 |
| `MIRROR` | remove file 01, refresh | none | 10 |

`APPEND_ONLY` never reads old files again. Learn says `MIRROR` reflects additions and deletions but not which files it reads; the demo reads only the added file and drops the rows of a removed one, and prints that as an assumption.

Schema modes, with `APPEND_ONLY`:

| Schema mode | Step | Result |
|---|---|---|
| `DYNAMIC` | add file 04 with a new `channel` column | column added; 10 earlier rows get NULL |
| `DYNAMIC` | add file 05 with no `region` column | 5 new rows get NULL for `region` |
| `FIXED` | add file 04 | refresh rejected, ledger unchanged |
| `FIXED` | create over files 01 and 04 | creation fails (documented) |

Left out on purpose: an overwritten file under `APPEND_ONLY`, a removed file under `APPEND_ONLY`, and an overwritten file under `MIRROR`. Learn does not describe them, so the code refuses to simulate them and prints that. The same page asks for a single-file source to use `FULL` semantics; the demo does not model single files. The inputs are CSV only; Learn also supports Parquet.

### A3. Smart hot cache (public preview)

Preview: smart hot cache is public preview, and Learn warns that functionality and syntax can change before general availability. It sets Hot once a day to the P95 query lookback of the previous seven days, held between MinHot and MaxHot. The demo uses seven days of five query lookbacks each, in hours.

| Case | MinHot | MaxHot | Profile | P95 | Hot |
|---|---|---|---|---|---|
| P95 inside the range | 1.00:00:00 | 30.00:00:00 | Performance | 144 h | 6.00:00:00 |
| P95 above MaxHot | 1.00:00:00 | 4.00:00:00 | Performance | 144 h | 4.00:00:00 |
| P95 below MinHot | 10.00:00:00 | 30.00:00:00 | Performance | 144 h | 10.00:00:00 |
| No signal, current Hot 5 days | 1.00:00:00 | 30.00:00:00 | Performance | none | 5.00:00:00 |
| No signal | 1.00:00:00 | 30.00:00:00 | Cost | none | 1.00:00:00 |

The simulation rejects these policies, with the reason it prints: MaxHot missing, MinHot missing, equal bounds (Learn says equal bounds mean a static Hot period), MinHot under one day, MinHot above MaxHot, and a policy that sets Hot.

### Demo assumptions

These are printed by the simulation and are not Fabric behaviour.

| Assumption | Why it is needed |
|---|---|
| Sample health counts and histograms are invented. Some sizes exceed the int type Learn lists. | Learn gives the shape of the output, not sample values. |
| 1.2 GB is read as 1.2 GiB. | Learn does not define the unit. |
| A ledger of files already read. | Learn does not say how Fabric tracks files. |
| `MIRROR` reads only an added file. | Learn gives the outcome, not the read set. |
| `FIXED` rejects the whole refresh on any column difference. | Learn says only that it rejects drift. |
| P95 pools all lookbacks of the seven days and uses nearest rank. | Learn names no method. |
| Timespans use `d.hh:mm:ss` and Hot is not rounded. | Learn shows only that format. |

### What Microsoft Learn does not say

| Topic | What the page leaves open | What the demo does |
|---|---|---|
| Many small files, many deleted rows | No thresholds. | Takes the code from the row and prints the ratios as explanation only. |
| Severity order | Only that the most severe anomaly is returned. | Does not model several anomalies. |
| Default `refresh_mode` | Not stated. | Always sets the mode explicitly. |
| `APPEND_ONLY` with an overwritten or removed file | Not stated. | Refuses to simulate. |
| `MIRROR` with an overwritten file | Not stated. | Refuses to simulate. |
| Percentile method | Not stated. | Nearest rank, labelled an assumption. |
| Stage of the health procedure and of file ingestion | The Learn pages show none. | Uses the feature summaries named in the matrix. |

---

## Part B: Fabric portal walkthrough (manual, not executed)

### P-01. Table health check (`analytics-lakehouse-table-health-check`)

Stage: GA, from the Fabric July 2026 feature summary; the Learn page states none. Execution: not executed in Fabric. Minimum permission: VIEW DEFINITION on the table.

1. Open the SQL analytics endpoint of a sandbox Lakehouse and run `EXEC sys.sp_get_table_health_metrics @table_name = 'dbo.<table>';`.
2. Read `PotentialAnomalyType` first, then the summary columns and histograms.
3. If the code is 1, 2, 3 or 4, run OPTIMIZE from a Spark notebook, the Lakehouse or a pipeline, then run the procedure again.

Expected: one row. An empty table returns all zeros and code 0. A Warehouse table is not supported by this procedure. Rollback: the procedure only reads. OPTIMIZE keeps older file versions until VACUUM removes them, so check your time travel needs before any VACUUM.

### P-02. Materialized lake views over files, public preview (`analytics-spark-mlv-file-data-ingestion`)

Preview. Stage: public preview, from the Fabric November 2026 feature summary; the Learn page states none. Execution: not executed in Fabric. Minimum permission: write access to a sandbox Lakehouse.

1. Put three small CSV files with a header row in a folder under `Files/` in a sandbox Lakehouse.
2. Create a view with `USING OneLake_Files`, `'format' = 'csv'`, `'header' = 'true'`, the folder path, `'schema_mode' = 'DYNAMIC'` and `'refresh_mode' = 'APPEND_ONLY'`. Project `__filepath__` so each row shows its file.
3. Add a fourth file and refresh. Check which `__filepath__` values are new.
4. Repeat with `FULL` and `MIRROR`, and with `FIXED` and a file whose columns differ.

Expected: the results in Part A are a model, so compare and record differences rather than assuming they match. Rollback: drop the view and delete the sandbox files. Paths with a space or `%20` are not accepted.

### P-03. Smart hot cache, public preview (`intel-eventhouse-smart-query-acceleration`)

Preview. Stage: public preview (the Learn page says so). Execution: not executed in Fabric. Minimum permission: write access to an Eventhouse database with an external delta table.

1. Read the current policy with `.show external table <name> policy query_acceleration`.
2. Set `MinHot` of 1 day and `MaxHot` of 30 days with the `Performance` profile, and leave `Hot` out.
3. After a day with query traffic, read the policy again and compare `Hot` with the P95 lookback of your queries.

Expected: `Hot` starts at `MinHot` and then moves inside the range. Rollback: set `MinHot` and `MaxHot` to the same value to return to a static period.

---

## Part C: Cloud smoke test (dry run only)

Not executed in Fabric. `cloud_smoke.py` has no mutating operation and contacts nothing. With no arguments it prints a plan and exits 0. `--execute` needs `--scope-file` and then refuses.

```bash
python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/preflight.py
python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/cloud_smoke.py
```

`preflight.py` exits 2 until `FABRIC_TENANT_ID` and `FABRIC_WORKSPACE_ID` are set to GUIDs.

### Error recovery

| Symptom | Likely cause | Recovery |
|---|---|---|
| `missing inputs` and exit 2 | The generator has not run | Run `generate_sample_inputs.py` first. |
| `PREFLIGHT FAILED` | Missing or malformed variable | Set the named variable. Nothing was contacted. |
| `skipped:` lines | A case Learn leaves open | Expected. See the table above. |

### Cost bounds

The simulation is free and offline. Part B uses a sandbox Lakehouse and Eventhouse; OPTIMIZE and view refresh consume capacity, so use small tables and a paused capacity when you are not testing.

### Cleanup

Delete the local `temp/analytics-10` folder. In a tenant, drop the sandbox view and files, and restore the query acceleration policy you recorded.

## Sample inputs

See `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/sample_inputs/README.md`. The committed fixtures are `fixtures/health_rows.json` and `fixtures/hot_cache_cases.json`.

## Related

- [Analytics bundle index](../index.md) | [Test plan](TEST_PLAN.md)
- [Materialized lake views walkthrough](../04-materialized-lake-views/README.md)
- [Eventhouse shortcuts and storage](../../../../features/eventhouse-shortcuts-and-storage.md)
- Scripts: `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
