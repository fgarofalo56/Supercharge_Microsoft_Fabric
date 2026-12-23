---
name: migration-companion-scripts
status: shipped
priority: P2
order: 1
depends_on: []
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-22
started: 2026-12-22
shipped: 2026-12-22
pr: 282
branch: feat/migration-companion-scripts
issues: [280]
execution: session
max_lanes: 4
---

# PRP: Companion scripts for migration tutorials 41 to 45 (#280)

## Goal
Tutorials 41 to 45 tell readers to run 32 Python scripts that are not in the repo, so a reader stops at "No such file or directory". This PRP writes 27 of them, rewrites the steps that call the other 5, and adds a contract test that fails when a tutorial runs a script that does not exist. Every new script has a mock mode, so a reader can see the output before connecting a source, and CI can test it without one. The live paths are real code, but nobody here has a Redshift, BigQuery, Databricks or MSBI source, so they ship labelled as not run against one.

## Acceptance criteria
- [x] **AC1 (no missing scripts).** `python scripts/check_tutorial_commands.py docs/tutorials` exits 0. It exits 1 and names the file and line when a run command, or a script path in a Markdown table row, points at a file that is not there. Evidence: `check_tutorial_commands.py docs/tutorials` prints "No missing scripts found" and exits 0; with `43/03_pipeline_copy.py` renamed it names README lines 445 and 831.
- [x] **AC2 (contract).** `tests/test_documentation_contracts.py` runs the same check and fails on a missing script. A test with a temporary README proves it. Evidence: `tests/test_documentation_contracts.py`: `test_tutorial_commands_name_existing_scripts` and `test_missing_tutorial_script_is_reported`.
- [x] **AC3 (options match).** For every `python NN_*.py` command in the READMEs of Tutorials 41 to 45, the script's own argument parser accepts the command as written. Evidence: `test_migration_tutorial_commands_parse` passes for 41 to 45.
- [x] **AC4 (mock mode).** Each of those commands that calls a new script exits 0 with `--mock-mode` added, in an empty folder, with no network, credentials or vendor SDK, and writes every output file the README names for it. Evidence: all 36 new-script commands exit 0 as separate processes in empty folders with `--mock-mode`; `egress-estimate` prints its result and names no file.
- [x] **AC5 (unit tests).** Each of the 27 scripts has at least one unit test of its own logic (a mapping, a score, a comparison), plus a stand-in test of its live path where it has one. Evidence: 381 migration tests pass; each of the 27 scripts is covered in its tutorial's test file.
- [x] **AC6 (no secrets on the command line).** No new script takes a token or password value as an argument. No README command passes one to a new script. Secrets come from a named environment variable and are never logged. Evidence: options carry environment variable names only (`--password-env`, `--databricks-token-env`, `--source-conn-env`). `--source-conn` remains only on the existing `41/02_schema_conversion.py`.
- [x] **AC7 (nothing is created by default).** Scripts that would create something in Fabric, AWS or Google Cloud write the request to a file, and send it only with `--apply`. Evidence: `fabric.submit_create` writes the request and sends it only with `apply=True`; stand-in tests cover both.
- [x] **AC8 (honest labels).** `--help` for each script with a live path, and each README, say the live path has not been run against a real source. The five READMEs contain no "planned" script labels. Evidence: `--help` of the 24 scripts with a live path carries the note; the other 3 have no live path; no "planned" labels in the five READMEs.
- [x] **AC9 (corrected facts).** The README errors listed under "README facts to correct" are fixed, and the scripts encode the corrected version. Evidence: each row of the table is fixed in the README and encoded in the script.
- [x] **AC10 (gates).** New code passes ruff check and format in CI. Snyk code scan reports no unexplained issue on it (reworded with the operator on 2026-12-22; the accepted ones are in the completion note). The mkdocs build passes. Evidence: Lint & Type Check green in CI; mkdocs build passes; 8 Snyk findings accepted, listed below.

## Clarifications (decided)
The operator answered 1 to 8 on 2026-12-22. Rows 9 to 14 are design defaults chosen while writing this PRP; the operator can overrule them at plan approval.

| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | How many scripts to write | 27 and rewrite 5; about 15; none | Write 27, rewrite 5 |
| 2 | Behaviour without `--mock-mode` | Live code labelled untested; mock and exported files only; test on real sources | Live code, labelled untested |
| 3 | Where repeated logic lives | One shared folder; standalone scripts | One shared folder. The three existing scripts stay as they are |
| 4 | Similar gaps in other tutorials | Test all tutorials and fix references; 41 to 45 only; also write the files | Test all, fix the references, write no extra scripts or generators |
| 5 | Priority | P2, P1, P3 | P2 |
| 6 | Execution | Session with 4 lanes; 2 lanes; factory | Session, 4 lanes |
| 7 | Independent review | None; required | None |
| 8 | Live smoke | None; Fabric side only | None. The capacity stays paused |
| 9 | Creating things in a target | (default) | Dry run unless `--apply`, as the capability demos do |
| 10 | How content hashes are compared | (default) | Read a key-ordered sample from both sides, normalise the values in Python and hash there. Hashing in each engine fails on number and timestamp formatting, and Tutorial 43 contradicts itself about it. The report states the sample size |
| 11 | What `--mock-mode` replaces | (default) | Every external input: source, target and input files. Each command then runs alone |
| 12 | SQL translation in Tutorial 44 | (default) | Rules from the README tables, no new dependency. Anything outside the rules is marked for manual review and never silently passed through |
| 13 | Fake `az fabric onelake-shortcut` commands in 41, 42 and 44 | (default) | Replace them, and the Bicep shortcut resource beside them, with the REST call Tutorial 43 already uses. It is the same failure for the reader, in files this PRP edits anyway |
| 14 | Defects in the three existing scripts | (default) | Out of scope. File one follow-up issue (see Close-out) |

### The five steps to rewrite
| Tutorial | Script no longer called | Replacement |
|---|---|---|
| 41 | `03_pipeline_migration.py` | Already points at `03_pipeline_migration.md`. Keep the guide link and drop the sentence naming the script |
| 42 | `03_mlflow_migration.py` | Key Files row only. Point at Step 7 (`mlflow-export-import`) and `01_delta_compatibility.py ... mlflow-sync` |
| 44 | `08_capacity_telemetry.py` | No documented API returns capacity usage history. Use the Capacity Metrics app, and capacity overview events for a stored history |
| 44 | `06_materialize_shortcut.py` | A PySpark notebook cell. It needs a Spark session, so a laptop command could not work |
| 45 | `04_create_pbi_subscriptions.py` | The Power BI REST reference lists only read operations for subscriptions. Recreate them in the service from the exported manifest, using it as a checklist |

### Out of scope
- Edits to `41/01_assessment.py`, `41/02_schema_conversion.py` and `42/01_delta_compatibility.py`
- The generators `redshift_workload_inventory.py` and `msbi_workload_inventory.py`: remove the README rows
- Running anything in Fabric, AWS, Google Cloud or Databricks
- Checking price and SKU sizing tables against vendors. Scripts reuse the README tables and print that they are a starting point

## Context manifest (curated codebase intelligence)

### Files that matter
- `docs/tutorials/4[1-5]-*/README.md`: the specification for each script. Line numbers below are from commit `028bbe95`; search for the command if they have moved
- `docs/tutorials/41-synapse-to-fabric/01_assessment.py`: scoring, wave planning, capacity sizing, mock inventory
- `docs/tutorials/41-synapse-to-fabric/02_schema_conversion.py`: type conversion and DDL output
- `docs/tutorials/42-databricks-to-fabric/01_delta_compatibility.py`: token handling, HTML report, UTF-8 stdout guard
- `validation/unit_tests/migration/test_synapse_assessment_live.py`: how to load a numbered script and stand in for an SDK
- `tests/test_documentation_contracts.py`: where the contract goes
- `scripts/check_internal_links.py` and `tests/test_check_internal_links.py`: the shape of a docs checker and its tests
- `.github/workflows/run-tests.yml`: lines 35-56 path filter, 63-71 contract tests on every PR, 98-102 ruff paths

### Patterns to match
- `41/01_assessment.py:85-98`: optional SDK import with an `_AVAILABLE` flag; lines 378-383 are the error that names the package and `--mock-mode`
- `41/02_schema_conversion.py:84-117`: pyodbc, then pymssql, then a helpful failure
- `42/01_delta_compatibility.py:197-210`: read a token from a named environment variable without logging it
- `42/01_delta_compatibility.py:1111-1113`: reconfigure stdout to UTF-8. Every new `main` needs it
- `42/01_delta_compatibility.py:871-874, 969-1011`: escaped HTML report
- `41/01_assessment.py:113-127`: complexity bands and effort days
- `41/01_assessment.py:736-942`: wave planning, topological sort and `migration-waves.md`
- `test_synapse_assessment_live.py:15-28`: load by path and register in `sys.modules` before `exec_module`, which dataclasses need. Lines 102-123 replace the SDK
- `docs/tutorials/43-redshift-to-fabric/README.md:398-419`: the REST shortcut call and the note saying why the CLI form is wrong

### Conventions
- `main(argv: list[str] | None = None) -> int`, ending with `sys.exit(main())`. Every new script exposes `_build_parser()`; the AC3 test calls it. (`41/02` has `_parse_args(argv)` instead, so the test handles both.)
- Subcommands are chosen with `--command <name>`, as the READMEs already write. The default is `inventory`. Only `41/01` uses positional subcommands
- Exit codes for new scripts: 0 done, including when items need manual review; 1 bad input, missing SDK or failed connection; 2 usage error (argparse); 3 validation ran and failed
- Standard library plus PyYAML at import time. Vendor SDKs load lazily. Type hints and dataclasses throughout, Python 3.11
- UTF-8 on every read and write. CSV uses `newline=""` and `quoting=csv.QUOTE_ALL`
- Mock data is fixed: no `random` without a seed and no "today" in outputs, apart from one generated-at line

### Gotchas
- Script names repeat between tutorials (`01_assessment.py` in four of them). A test that looks up a bare file name passes on the wrong file, as `test_use_case_notebook_names_exist` would. Resolve against the README's own folder, then the repo root
- A folder name that starts with a digit cannot be imported. Scripts put `Path(__file__).resolve().parents[1]` on `sys.path` and import `_migration_common`. Those import lines need `# noqa: E402`
- Commands continue with `\`, and one in Tutorial 42 (line 398) sits inside a blockquote with a `> ` prefix
- mkdocs publishes `.py` files under `docs/` as static files. That is existing behaviour and harmless; a helper folder does not affect nav
- Fabric needs a workspace ID to look up a warehouse's SQL endpoint, but the validation commands in 41, 43 and 44 pass only `--target-warehouse`. Add `--target-workspace` to those scripts and READMEs. Likewise `02_create_copy_job.py` needs `--workspace-id` and `--source-connection-id`
- `.dtsx` and `.rdl` are XML. Refuse a file that contains `<!DOCTYPE`, which blocks entity expansion without a new dependency
- SQL identifiers from YAML or a source catalog go into queries. Validate and quote them; Snyk will flag string-built SQL
- `.claude/hooks/run-tests.ps1` is git-ignored and tests the checkout it sits in. In a worktree, run the commands from `config.ps1` directly
- `tests/test_maintenance_contract.py --noconftest` needs `PYTHONPATH=.`
- Implementers have no web tool. Microsoft Learn returns Markdown to `curl -H "Accept: text/markdown" <url>`
- `git worktree remove` can fail here on long paths and leave the folder behind

### README facts to correct
Checked against vendor pages on 2026-12-22 unless marked.

| Where | README says | Correct |
|---|---|---|
| 43:295, 43:726 | `IDENTITY(1,1)` carries over unchanged | Fabric Warehouse takes `BIGINT IDENTITY` only, with no seed or increment. Widen the column and note it. Values are unique but can have gaps |
| 43:315, 44:941, 44:949 | Use `datetimeoffset` in Warehouse tables | Not a supported column type. Convert to UTC and store `datetime2(6)` |
| 43:520 and nearby | Redshift Python UDFs are a current feature | AWS ended support after 2026-06-30. Say so; the port to a notebook is still right |
| 43:245-258 | Query history for 30 days from `STL_QUERY` | STL views keep seven days. Query what is there and report the real window |
| 44:226-236 | `row_count`, `size_bytes` in `TABLE_STORAGE` | `total_rows` and `total_logical_bytes`. The view needs a region qualifier |
| 42:364 | Widgets map to `mssparkutils.notebook.exit` | Widgets map to a parameter cell. `notebook.exit` returns a value, so it replaces `dbutils.notebook.exit` |
| 42:358-395 | `mssparkutils` throughout; the shim aliases `secrets` to `credentials` | Microsoft says `mssparkutils` will be retired: use `notebookutils`. `dbutils.secrets.get(scope, key)` has a different signature from `credentials.getSecret(vault_url, name)`, so the shim needs a small class that maps scope to vault URL |
| 43:501-504 | A Parquet shortcut registers as a Lakehouse table | Learn documents table shortcuts for Delta. Put Parquet under `Files/`, then read it with Spark or load it with the Load Table API (preview) |
| 44:679 | `BIGNUMERIC` becomes `DECIMAL(38,38)` | (38,38) leaves no digits before the decimal point, so any value of 1 or more overflows. Default to `DECIMAL(38,9)` and mark it for review |
| 44:696 | "No direct DATE_TRUNC", then "use DATETRUNC" | Contradicts line 697. Use `DATETRUNC` for both, once confirmed (see below) |
| 44:833-836 | $2,210 plus 20% is $2,500 | It is $2,652. Print what the script computes |
| 41, 43 and 44 Tier 2 text | Hashes computed in each engine | Decision 10 |
| 41:281-, 42:275-, 42:600-, 44:364- | `az fabric onelake-shortcut create` and a Bicep shortcut resource | Decision 13 |

**Confirm before encoding.** These were not settled. Open the vendor page, record the URL and date in the completion note, and mark the mapping "manual review" if the page does not settle it:
- Fabric Warehouse support for `PERCENTILE_CONT`, `APPROX_COUNT_DISTINCT`, `DATETRUNC`, `STRING_AGG` and `HASHBYTES`, and the maximum decimal precision
- Redshift: whether `VARCHAR(n)` counts bytes, and how `SUPER` and `HLLSKETCH` behave. Fabric `varchar(n)` length semantics too, since 41:243 and 43:323 disagree
- BigQuery: `BIGNUMERIC` precision and scale, and the `JOBS_BY_PROJECT` column names
- Databricks: SDK calls for jobs, clusters, Unity Catalog and grants, and `system.access.table_lineage`
- SSRS: REST API v2.0 subscription endpoint and the first version that has it (45)
- SQL Server: the version claims at 45:383

### External references
Opened on 2026-12-22:
- Warehouse types: https://learn.microsoft.com/en-us/fabric/data-warehouse/data-types ; IDENTITY: https://learn.microsoft.com/en-us/fabric/data-warehouse/identity ; T-SQL surface: https://learn.microsoft.com/en-us/fabric/data-warehouse/tsql-surface-area
- Shortcuts: https://learn.microsoft.com/en-us/rest/api/fabric/core/onelake-shortcuts/create-shortcut (target keys include `adlsGen2`, `amazonS3`, `googleCloudStorage`) ; https://learn.microsoft.com/en-us/fabric/onelake/onelake-shortcuts
- Pipeline: https://learn.microsoft.com/en-us/rest/api/fabric/datapipeline/items/create-data-pipeline and https://learn.microsoft.com/en-us/rest/api/fabric/articles/item-management/definitions/datapipeline-definition (part `pipeline-content.json`, top-level `properties.activities`)
- Copy job: https://learn.microsoft.com/en-us/rest/api/fabric/copyjob/items/create-copy-job and https://learn.microsoft.com/en-us/rest/api/fabric/articles/item-management/definitions/copyjob-definition (part `copyjob-content.json`, `properties.jobMode` is `Batch` or `CDC`) ; CDC limits: https://learn.microsoft.com/en-us/fabric/data-factory/cdc-copy-job
- Schedule: https://learn.microsoft.com/en-us/rest/api/fabric/core/job-scheduler/create-item-schedule (hourly is `type: Cron`, `interval: 60`)
- Load Table (preview): https://learn.microsoft.com/en-us/rest/api/fabric/lakehouse/tables/load-table
- Notebook utilities: https://learn.microsoft.com/en-us/fabric/data-engineering/notebook-utilities
- Paginated report export: https://learn.microsoft.com/en-us/power-bi/developer/embedded/export-paginated-report (asynchronous; needs a capacity-backed workspace) ; SSRS PDF by URL: https://learn.microsoft.com/en-us/sql/reporting-services/url-access-parameter-reference (`rs:Format=PDF`)
- Capacity usage: https://learn.microsoft.com/en-us/fabric/enterprise/metrics-app and https://learn.microsoft.com/en-us/fabric/real-time-hub/explore-fabric-capacity-overview-events
- Power BI subscriptions, read only: https://learn.microsoft.com/en-us/rest/api/power-bi/admin
- BigQuery storage view: https://docs.cloud.google.com/bigquery/docs/information-schema-table-storage
- Redshift STL retention: https://docs.aws.amazon.com/redshift/latest/dg/c_intro_STL_tables.html
- Databricks usage: https://docs.databricks.com/aws/en/admin/system-tables/billing (`usage_quantity` where `usage_unit` is `DBU`)

Not opened yet; confirm the response shape before using it: https://learn.microsoft.com/en-us/rest/api/fabric/warehouse/items/get-warehouse (SQL endpoint for a warehouse ID).

## Implementation blueprint
Item 1 lands first. Items 2 to 6 share no files, so four run at once and the fifth starts when a lane frees up. Item 7 is last, because its contract test fails until the others are merged.

Rules for Items 2 to 6:
- Take the behaviour from the README lines given. Where the README names an output file, produce that name
- Update the README in the same item: command options, corrected facts, the "not run against a real source" note, the Key Files table, and one line near Step 1 saying `--mock-mode` works on every command
- The README edits are prose a person reads, so follow the `human-voice` skill and run `ai_tells.py`
- The tests go in one file per tutorial. It includes the AC4 run of every new-script command from the README

### Item 1: shared helper and command checker
- Deliverable:
  - `_migration_common/` with small modules:
    - `cli.py`: stdout guard, logging, `--mock-mode` and `--verbose`, exit codes, secret from an environment variable, the "not run against a real source" help text
    - `outputs.py`: CSV, Markdown, JSON and escaped HTML writers
    - `scoring.py`: complexity bands and effort days with the values in `41/01:113-127`
    - `waves.py`: dependency order, effort limit, optional second limit (44 needs egress TB), caller-supplied wave labels, `migration-waves.md`
    - `capacity.py`: the F-SKU ladder and a lookup from a caller-supplied table
    - `validation.py`: `tables.yaml` loader, the row count, sampled hash, aggregate and latency checks, the 95% pass rule, HTML report
    - `fabric.py`: Fabric REST client (token from `azure-identity`, retry on 429, long-running operations), warehouse connection, dry-run or `--apply` for create calls
  - `scripts/check_tutorial_commands.py`: `find_commands(markdown_path)` returns line, script and arguments. The command line form takes a folder, prints each missing script and exits 1. It accepts a path that the same page creates under a line starting `Create file:`
- `tables.yaml` schema, used by all four validation scripts and shown in each README: a `tables` list with `source`, `target`, `key` (list), optional `columns`, and optional `aggregates` (each `name`, `source_sql`, `target_sql`)
- Owned files: `docs/tutorials/_migration_common/**`, `scripts/check_tutorial_commands.py`, `tests/test_check_tutorial_commands.py`, `validation/unit_tests/migration/test_migration_common.py`
- Must NOT touch: any tutorial README, the three existing scripts, workflows
- Depends on: none
- Acceptance criteria: every public helper has a test. The validation tests cover a pass, a count mismatch, a changed value, equal values formatted differently (`1.50` and `1.5`, two timestamp formats, NULL and an empty string kept distinct) and the 95% boundary. Wave tests cover a dependency cycle and an item larger than the limit. The checker finds the existing gaps in 41 to 45, including the blockquoted command, when run on the current tree
- Pattern references: all under "Patterns to match"

### Item 2: Tutorial 41, Synapse (2 scripts) [P]
- Deliverable: `04_validation_suite.py` (README 408-435) and `05_backup_synapse_metadata.py` (461-473). The backup writes one JSON file per pipeline, notebook, linked service, dataset and trigger, plus a manifest with counts, and strips secret values
- Owned files: `docs/tutorials/41-synapse-to-fabric/04_validation_suite.py`, `docs/tutorials/41-synapse-to-fabric/05_backup_synapse_metadata.py`, `docs/tutorials/41-synapse-to-fabric/README.md`, `validation/unit_tests/migration/test_tutorial_41_scripts.py`
- Must NOT touch: `01_assessment.py`, `02_schema_conversion.py`, shared helper
- Depends on: 1
- Acceptance criteria: AC3 to AC9 for this tutorial. The README's commands for the two existing scripts still parse. A linked service with a connection string is backed up without its secret. `--source-conn` for the validation script becomes `--source-conn-env`
- Pattern references: `41/01:422-522` for the Synapse artifact client; `41/02:84-117` for the driver

### Item 3: Tutorial 42, Databricks (7 scripts) [P]
- Deliverable:
  - `01_assessment.py` (216-263, 665-684): commands `inventory`, `wave-plan`, `capacity-recommendation`; ten output files at 226-236; eight waves; DBU table
  - `02_notebook_migration.py` (356-404): rewrites `.py`, `.sql` and `.ipynb` exports, and writes `manual-review.md` listing every widget and unmapped call by line
  - `03_workflow_migration.py` (408-436): Jobs JSON to pipeline JSON
  - `04_dbsql_ddl_conversion.py` (571-592)
  - `05_unity_catalog_export.py` (648-657): five JSON files
  - `06_validation_suite.py` (695-720): shared checks plus model parity, exact for classification and 1e-6 for regression
  - `07_backup_databricks_metadata.py` (760-763)
- Owned files: `docs/tutorials/42-databricks-to-fabric/01_assessment.py`, `02_notebook_migration.py`, `03_workflow_migration.py`, `04_dbsql_ddl_conversion.py`, `05_unity_catalog_export.py`, `06_validation_suite.py`, `07_backup_databricks_metadata.py` and `README.md` in the same folder, and `validation/unit_tests/migration/test_tutorial_42_scripts.py`
- Must NOT touch: `01_delta_compatibility.py`, `02_workflow_migration.md`, shared helper
- Depends on: 1
- Acceptance criteria: AC3 to AC9 for this tutorial. `--databricks-token "$DATABRICKS_TOKEN"` becomes `--databricks-token-env DATABRICKS_TOKEN` in every command. A rewritten notebook compiles as Python. Text inside strings and comments that only mentions `dbutils` is not rewritten. A task type with no mapping appears in the review list and is not dropped. `ARRAY` columns are refused with the README's reason
- Pattern references: `42/01:197-210, 340-440`; the task map in `02_workflow_migration.md:50-80`

### Item 4: Tutorial 43, Redshift (7 scripts) [P]
- Deliverable:
  - `01_assessment.py` (205-276, 552-592): commands `inventory`, `wave-plan`, `wlm-mapping`, `capacity-recommendation`; six output files at 251-256
  - `02_schema_conversion.py` (283-323, 728): includes `--include-views`
  - `03_pipeline_copy.py` (439-452): pipeline JSON with an S3 source and Lakehouse sink
  - `04_spectrum_to_shortcut.py` (494-504): one shortcut request per external table
  - `05_udf_conversion.py` (518-534): three files per UDF
  - `06_validation_suite.py` (603-628)
  - `07_backup_redshift_metadata.py` (663-665)
- Owned files: those seven scripts and `README.md` in `docs/tutorials/43-redshift-to-fabric/`, and `validation/unit_tests/migration/test_tutorial_43_scripts.py`
- Must NOT touch: shared helper
- Depends on: 1
- Acceptance criteria: AC3 to AC9 for this tutorial. Tests assert that `IDENTITY(1,1)` on an `INTEGER` column becomes `BIGINT IDENTITY`, `TIMESTAMPTZ` becomes `datetime2(6)`, and no DISTKEY, SORTKEY, DISTSTYLE or ENCODE clause survives. `05_udf_conversion.py` reads UDF bodies, which `inventory.csv` does not hold, so the assessment also writes `udfs.json` and both the script and README use it. The database password comes from an environment variable or IAM
- Pattern references: `41/02:644-895` for conversion and DDL output

### Item 5: Tutorial 44, BigQuery (6 scripts, 2 steps rewritten) [P]
- Deliverable:
  - `01_assessment.py` (212-280, 588-592, 823-840): commands `inventory`, `wave-plan`, `capacity-recommendation`, `egress-estimate`; five output files at 259-264, plus `in-scope-tables.yaml`, which Step 4 reads
  - `02_sql_translator.py` (297-312, 673-786)
  - `03_export_to_gcs.py` (318-351): `EXPORT DATA` statements per table and partition; runs them only with `--apply`
  - `04_dataflow_to_fabric.py` (524-540): parses Airflow DAG files with `ast` and never imports them. The README text says Beam but the option takes DAGs; describe what the script reads
  - `05_validation_suite.py` (601-616)
  - `07_backup_bq_metadata.py` (654). Keep the number even though 06 is gone
  - The notebook cell for materializing a shortcut (643-647) and the capacity section (871-884)
- Owned files: those six scripts and `README.md` in `docs/tutorials/44-bigquery-to-fabric/`, and `validation/unit_tests/migration/test_tutorial_44_scripts.py`
- Must NOT touch: shared helper
- Depends on: 1
- Acceptance criteria: AC3 to AC9 for this tutorial. Each rule in the README's dialect tables has a test pair, including flipped `DATE_DIFF` arguments, nested calls, and a function name inside a string literal that must stay unchanged. An unknown function leaves a review marker. `APPROX_QUANTILES` is always marked for review. The egress total is computed from its inputs
- Pattern references: `41/01:950-1130` for sizing

### Item 6: Tutorial 45, SSAS, SSIS and SSRS (5 scripts, 1 step rewritten) [P]
- Deliverable:
  - `01_msbi_inventory.py` (274-320, 541-550): commands `inventory` and `wave-plan`; seven outputs at 287-293; the fixed seven-wave order
  - `02_create_copy_job.py` (383-395): Copy job definition and hourly schedule
  - `03_ssis_to_pipeline.py` (195-215, 580-590): `.dtsx` control flow to pipeline JSON, with precedence constraints as `dependsOn`; classifies each package Green, Yellow or Red by the README's definitions
  - `04_rdl_pixel_compare.py` (644-654, 935): renders both PDFs and compares page images; more than 1% different pixels fails. PDF rasterising needs a library, so load it lazily, choose one with a permissive licence, and name it in the prerequisites. The comparison itself works on plain pixel arrays, so the unit test needs no library
  - `04_export_ssrs_subscriptions.py` (659-661): JSON manifest; marks data-driven subscriptions
  - The subscriptions step (663-671)
- Owned files: those five scripts and `README.md` in `docs/tutorials/45-onprem-ssas-ssis-ssrs/`, and `validation/unit_tests/migration/test_tutorial_45_scripts.py`
- Must NOT touch: shared helper
- Depends on: 1
- Acceptance criteria: AC3 to AC9 for this tutorial. A sample `.dtsx` with a Script Task is Yellow, and one with a third-party component is Red and gets no pipeline. A file with a DOCTYPE is refused. The unsourced "about 60% auto-translated" (543) is removed. The generator row at 955 is removed
- Pattern references: `41/01:470-513` for walking nested activities

### Item 7: contract test, other tutorials, CI and changelog (last)
- Deliverable:
  - Contract tests in `tests/test_documentation_contracts.py`: AC2 through the checker's `find_commands`, and AC3 for Tutorials 41 to 45. These run on every PR already
  - Reference fixes outside 41 to 45:
    - `12-cicd-devops` 729: replace `validate_pipelines.py` with a JSON syntax check using `python -m json.tool`. Line 796: use `pytest validation/integration_tests/`
    - `39-mlops-end-to-end` 573-576: remove the load test command and the sentence about checking the script's options. Time repeated calls with a short inline snippet
    - `40-rag-production` 1181-1194: replace the missing script with a call that runs the evaluation notebook through the Fabric job API and waits for its status. The notebook raises an error on a regression, so the job fails. Change the paragraph below to match
    - `21-geoanalytics-arcgis` 420: say which file to upload first (`data_generation/generators/geo/casino_locations.py`) and where
    - `04-real-time-analytics` 814 and 963 need no change: the page tells the reader to create the file, and the checker allows that
    - `26-multi-source-streaming` 883 needs no change: it is a listing header
  - `run-tests.yml`: add `docs/tutorials/**/*.py` and `scripts/check_tutorial_commands.py` to the path filter, `tests/test_check_tutorial_commands.py` to the contract step, and the new code to both ruff steps
  - `CHANGELOG.md` entry under Unreleased, and the tutorial layout in `CLAUDE.md` if it needs a line about `_migration_common/`
- Owned files: `tests/test_documentation_contracts.py`, `.github/workflows/run-tests.yml`, `CHANGELOG.md`, `CLAUDE.md`, and `README.md` in `docs/tutorials/12-cicd-devops/`, `docs/tutorials/21-geoanalytics-arcgis/`, `docs/tutorials/39-mlops-end-to-end/` and `docs/tutorials/40-rag-production/`
- Must NOT touch: scripts from Items 1 to 6. A defect found there goes back to that item
- Depends on: 2, 3, 4, 5, 6
- Acceptance criteria: AC1, AC2, AC3 and AC10. Renaming one script locally makes the contract fail with its path and line; record that output as evidence. Ruff in CI covers the new scripts and still skips the three existing ones, which do not pass it today
- Pattern references: `tests/test_documentation_contracts.py:204-224`; `tests/test_check_internal_links.py:1-30`

## Owned files (all items)
- `docs/tutorials/_migration_common/**`
- `docs/tutorials/41-synapse-to-fabric/04_validation_suite.py`
- `docs/tutorials/41-synapse-to-fabric/05_backup_synapse_metadata.py`
- `docs/tutorials/41-synapse-to-fabric/README.md`
- `docs/tutorials/42-databricks-to-fabric/01_assessment.py`
- `docs/tutorials/42-databricks-to-fabric/02_notebook_migration.py`
- `docs/tutorials/42-databricks-to-fabric/03_workflow_migration.py`
- `docs/tutorials/42-databricks-to-fabric/04_dbsql_ddl_conversion.py`
- `docs/tutorials/42-databricks-to-fabric/05_unity_catalog_export.py`
- `docs/tutorials/42-databricks-to-fabric/06_validation_suite.py`
- `docs/tutorials/42-databricks-to-fabric/07_backup_databricks_metadata.py`
- `docs/tutorials/42-databricks-to-fabric/README.md`
- `docs/tutorials/43-redshift-to-fabric/**`
- `docs/tutorials/44-bigquery-to-fabric/**`
- `docs/tutorials/45-onprem-ssas-ssis-ssrs/**`
- `docs/tutorials/12-cicd-devops/README.md`
- `docs/tutorials/21-geoanalytics-arcgis/README.md`
- `docs/tutorials/39-mlops-end-to-end/README.md`
- `docs/tutorials/40-rag-production/README.md`
- `scripts/check_tutorial_commands.py`
- `tests/test_check_tutorial_commands.py`
- `tests/test_documentation_contracts.py`
- `validation/unit_tests/migration/test_migration_common.py`
- `validation/unit_tests/migration/test_tutorial_41_scripts.py`
- `validation/unit_tests/migration/test_tutorial_42_scripts.py`
- `validation/unit_tests/migration/test_tutorial_43_scripts.py`
- `validation/unit_tests/migration/test_tutorial_44_scripts.py`
- `validation/unit_tests/migration/test_tutorial_45_scripts.py`
- `.github/workflows/run-tests.yml`
- `CHANGELOG.md`
- `CLAUDE.md`

## Live smoke
None (clarification 8). `--apply` is tested with a stand-in client only.

## Validation gates
The commands in each group do not depend on each other, so run them at the same time.

Item 1:
- `uv run pytest validation/unit_tests/migration/test_migration_common.py -q`
- `uv run pytest tests/test_check_tutorial_commands.py --noconftest -q`
- `uv run ruff check docs/tutorials/_migration_common scripts/check_tutorial_commands.py tests/test_check_tutorial_commands.py validation/unit_tests/migration --config pyproject.toml`
- `uv run ruff format --check docs/tutorials/_migration_common scripts/check_tutorial_commands.py tests/test_check_tutorial_commands.py validation/unit_tests/migration`
- Snyk code scan on the new Python files; fix and rescan

Items 2 to 6, with `NN` as the tutorial number and `<new scripts>` as the item's own files:
- `uv run pytest validation/unit_tests/migration/test_tutorial_NN_scripts.py -q`
- `uv run python scripts/check_tutorial_commands.py docs/tutorials/NN-*`
- `uv run ruff check <new scripts> validation/unit_tests/migration --config pyproject.toml`
- `uv run ruff format --check <new scripts> validation/unit_tests/migration`
- `python ~/.claude/skills/human-voice/scripts/ai_tells.py docs/tutorials/NN-*/README.md`; fix what it reports in the lines you changed
- Snyk code scan on the new Python files; fix and rescan

Item 7 and the final branch:
- `powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast` (from a worktree, run the `config.ps1` commands instead)
- `uv run python scripts/check_tutorial_commands.py docs/tutorials`
- `uv run pytest tests/test_documentation_contracts.py tests/test_check_tutorial_commands.py tests/test_ci_workflow_contracts.py --noconftest -q`
- `uv run pytest validation/unit_tests/migration -q`
- `uv run python scripts/check_internal_links.py docs`
- `uv run --with-requirements requirements-docs.txt python -m mkdocs build --site-dir temp/site`

Baseline on 2026-12-22: `validation/unit_tests/migration` and `tests/test_documentation_contracts.py` together, 32 passed in 29 seconds.

**CI parity.** The contract step in `run-tests.yml` runs on every PR. The unit test job runs only when the path filter matches, which today ignores Python under `docs/tutorials`; Item 7 fixes that. CI tests Python 3.11 and 3.13. CI installs `requirements.txt` only, so a test that needs a vendor SDK fails there.

**Constants mirrored by hand.** Type maps, dialect rules, sizing tables, thresholds and wave labels appear in a script and in its README. Each lane checks that they agree. The complexity bands also exist in `41/01_assessment.py`; a test in Item 1 compares the two.

## Close-out checklist
- [x] The PR closes #280 and stays open for the operator to merge
- [x] The completion note lists each fact from "Confirm before encoding" with its URL, or says it was left as manual review
- [x] One follow-up issue covers the existing scripts: `41/01` switches to mock data without a warning when the workspace or resource group is missing (1374-1375); its capacity note claims no history was given when p95 is between 500 and 5000 ms (1007-1012); `41/02` drops the length from `binary(n)` (153, 693-704). Reproduce each before filing. The issue also covers their ruff failures
- [x] CI green, with the unit test job confirmed as run and not skipped

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed

## Execution state

| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 1 | merged | worktree-agent-a0f47113345249e2f | sonnet | 96+35 tests pass, ruff clean, Snyk 0 on the helper and 4 Low path-traversal on the checker CLI; d10c7e3, merge 54d4bfe9 | 2026-12-22 |
| 2 | merged | worktree-agent-addf328dcd573e15a | sonnet | 34 tests pass, checker and ruff clean, Snyk 0 on new scripts; merge f58d4137 | 2026-12-22 |
| 3 | merged | worktree-agent-af734b19d82ff8167 | sonnet | 41 tests pass, checker and ruff clean, Snyk 0 on new scripts; merge 4aca9e72 | 2026-12-22 |
| 4 | merged | worktree-agent-a97c4333099fbb3a8 | sonnet | 55 tests pass, checker and ruff clean, Snyk 1 Medium (schema names are validated and quoted); merge 30c9ef49 | 2026-12-22 |
| 5 | merged | worktree-agent-acdf17e2fdcd178c2 | sonnet | 99 tests pass, checker and ruff clean, Snyk 0; merge b5d12fda | 2026-12-22 |
| 6 | merged | worktree-agent-a1c9a681a95e67166 | sonnet | 48 tests pass, checker and ruff clean, Snyk 1 Medium (XML parser on Python before 3.11; DOCTYPE refused); merge 9c6243b3 | 2026-12-22 |
| 7 | merged | worktree-agent-a1003bbb42f3e8716 | sonnet | 77 contract tests pass, checker reports nothing missing, renaming 43/03_pipeline_copy.py fails the contract at README lines 445 and 831, Snyk 0; merge e335bda5 | 2026-12-22 |

Deltas found while running:

- Item 1: the checker also reports `39-mlops-end-to-end` line 408 (`validation/ml/test_validation_gates.py` does not exist). Item 7 fixes it with the other Tutorial 39 lines.
- Item 1: the checker cannot report `21-geoanalytics-arcgis` line 420 (a Lakehouse runtime path in `exec(open(...))`). Item 7 still fixes it by hand.
- Items 2 to 6: ruff rejects `# noqa: E402` after `sys.path.insert` (RUF100), so the scripts and the helper README leave it out.
- Item 4: the Redshift view translator passed unknown functions through unmarked; fixed on the item branch before merge (`NVL` becomes `COALESCE`, other unknown calls get a review line).
- Item 2: the backup kept storage keys set with `spark.conf.set` in notebook code; fixed on the item branch before merge.

## Completion note (filled at ship)
Shipped 2026-12-22 in PR #282, which stays open for the operator to merge. Item merges: 1 `54d4bfe9`, 4 `30c9ef49`, 3 `4aca9e72`, 5 `b5d12fda`, 6 `9c6243b3`, 2 `f58d4137`, 7 `e335bda5`. Nothing was descoped. Follow-up for the three existing scripts: #283.

The live paths have not been run against any source or against Fabric.

### Facts confirmed before encoding (read 2026-12-22)
- Fabric Warehouse supports `PERCENTILE_CONT`, `APPROX_COUNT_DISTINCT`, `DATETRUNC`, `STRING_AGG` and `HASHBYTES`: the "Applies to" line of each page under https://learn.microsoft.com/en-us/sql/t-sql/functions/ . Maximum decimal precision is 38: https://learn.microsoft.com/en-us/sql/t-sql/data-types/decimal-and-numeric-transact-sql
- `varchar(n)` counts bytes in Redshift and in Fabric: https://docs.aws.amazon.com/redshift/latest/dg/r_Character_types.html and https://learn.microsoft.com/en-us/sql/t-sql/data-types/char-and-varchar-transact-sql?view=fabric
- `SUPER` holds up to 16 MB and `HLLSKETCH` up to 24,580 bytes (AWS `r_SUPER_type`, `r_HLLSKTECH_type`). Neither has a direct Fabric type, so both are marked for manual review
- `BIGNUMERIC` has about 76.8 digits and scale 38: https://docs.cloud.google.com/bigquery/docs/reference/standard-sql/data-types . `JOBS_BY_PROJECT` columns: https://docs.cloud.google.com/bigquery/docs/information-schema-jobs
- Databricks SDK calls: https://github.com/databricks/databricks-sdk-py . `system.access.table_lineage`: https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/lineage
- SSRS REST API starts at SQL Server 2017: https://learn.microsoft.com/en-us/sql/reporting-services/developer/rest-api . v2.0 `/Subscriptions`: https://api.swaggerhub.com/apis/microsoft-rs/SSRS/2.0
- SQL Server versions at 45:383: mirroring covers 2016 to 2022 and 2025 (https://learn.microsoft.com/en-us/fabric/mirroring/sql-server). The claim that 2012 is too old for change tracking was wrong and is gone
- Get Warehouse returns `properties.connectionString` and `displayName`: https://learn.microsoft.com/en-us/rest/api/fabric/warehouse/items/get-warehouse

### Not confirmed
- Redshift: the shape of the Copy pipeline JSON, and the `oidvectortypes`, `format_type`, `stv_mv_info` and WLM queries
- BigQuery: the `google-cloud-bigquery` client calls, and whether `SELECT *` omits `_PARTITIONDATE`
- SSIS, SSAS and SSRS: Copy job type names for SQL Server and Warehouse, the schedule job type `Execute`, SSAS DMV column names, and whether Fabric accepts an inactive Script activity with no connection

### Snyk findings accepted by the operator on 2026-12-22
- 4 Low, path traversal, `scripts/check_tutorial_commands.py`: the tool opens the folder it is given
- 1 Medium, SQL injection, `43/01_assessment.py` `_set_search_path`: names are validated and quoted by `quote_identifier` first
- 1 Medium, XML parser on Python before 3.11, `45/03_ssis_to_pipeline.py` `parse_xml`: Python 3.11 is the minimum, and a DOCTYPE is refused
- 2 Low, hardcoded passwords, `test_tutorial_42_scripts.py` and `test_tutorial_43_scripts.py`: dummy values

### Deviations
- AC10 was reworded with the operator (see above). `mkdocs.yml` was outside the owned files; the operator approved one `not_in_nav` line for the helper folder.
- `scripts/ci_parity.py` does not exist in this repo or the kit. The new tests were run on Python 3.11 with only the contract step's packages instead.
- Tutorial 39 line 408 named a second missing file. The page now has the reader create it.
