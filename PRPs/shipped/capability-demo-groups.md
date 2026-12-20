---
name: capability-demo-groups
status: shipped
priority: P2
order: 1
depends_on: [sap-to-fabric-migration]
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-19
started: 2026-12-19
shipped: 2026-12-19
pr: 260
branch: feat/capability-demo-groups
issues: [249, 250, 251, 252]
execution: session
max_lanes: 4
---

# PRP: Four capability-refresh demo groups (#249 to #252)

## Goal
The decision table in `docs/validation/fabric-capability-ownership.md` marks 13 matrix rows as `demo group`: a local simulation would teach something a page cannot. Issues #249 to #252 split them into four groups. This PRP builds the four groups, each with sample inputs, a local simulation, a preflight check, a dry-run cloud script, a walkthrough and a test plan, and then points the matrix and the docs site at them. They are for readers of the docs site who want to see how a rule behaves before they touch a tenant: which event fires a trigger, what a masked column looks like, what can still be recovered after an incident, and which tables need OPTIMIZE. Nothing runs in Fabric.

## Acceptance criteria
- [x] **AC1 (#249).** Group `data-movement/event-triggers-schema-checks` has a fixture with at least one match, one near miss and one malformed event for each of the three rule types (pipeline trigger, Activator rule, schema-aware eventstream). For every event the simulation prints the rule that fired, or none, and the reason.
- [x] **AC2 (#250).** Group `analytics/warehouse-security-openrowset-search` runs one query as two users and shows different rows and different masked values. A third case shows the column-level security error. The OPENROWSET part reads files whose schema drifts. The search part prints vector, full-text and fused ranks side by side.
- [x] **AC3 (#251).** Group `operations/recovery-windows` drives all four calculations from one timeline fixture. Cases just inside and just outside each limit are asserted. Every limit is cited to its Learn article and the date read.
- [x] **AC4 (#252).** Group `analytics/table-health-mlv-files-hot-cache` decides the action for a healthy table, a table with many small files and a table with many deleted rows. The file ingestion part picks up a new file without reading old ones again, and the output shows which files were read. The hot cache part shows the Hot period chosen between MinHot and MaxHot.
- [x] **AC5 (documented or assumed).** In each group, every simulated rule is either cited to a Learn URL with the date read or printed and listed as a demo assumption. No assumption is presented as Fabric behaviour. The walkthrough has a "What Microsoft Learn does not say" table.
- [x] **AC6 (preview labels).** The preview label is on the schema-aware eventstream, OneLake OPENROWSET, file-based materialized lake view and smart hot cache parts, next to the part itself and not only in the page banner.
- [x] **AC7 (matrix).** The 13 rows have `demo_group`, `walkthrough` and `authoring_disposition: authored-demo-bundle`. `metadata.counts` equals a recount, and a contract test now fails when it does not. The decision table points at the groups.
- [x] **AC8 (site).** The eight new pages are in nav, the four bundle index pages show recounted numbers, and `mkdocs build --strict` passes.
- [x] **AC9 (gates).** Both capability contract files pass, ruff check and format pass on the demo code, and no script contacts a network by default.

## Clarifications (decided)
Questions 1 to 4 were answered by the operator on 2026-12-19. The rest were decided in the interview from repo convention and stated to the operator.

| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Run the groups live in Fabric? | local only / one group live / all four live | **Local only.** The capacity stays paused; pages keep the "not executed in Fabric" label. |
| 2 | When may it start, given open PR #258 edits the same shared files? | after #258 merges / now from main | **After #258 merges.** |
| 3 | Autonomy | stop at a ready PR / hands-off through merge | **Stop at a ready PR** with CI green. The operator merges. |
| 4 | Settings | P2 session 4 lanes / 2 lanes / P1 / with review | **P2, session, 4 lanes, review none.** |
| 5 | Which bundle holds each group? | by first or majority row | #249 data-movement, #250 analytics, #251 operations, #252 analytics. A group may hold rows with another bundle's prefix; the contract test checks the walkthrough path, not the row id. |
| 6 | Separate feature pages for the 13 rows? | yes / no | **No.** The walkthrough is the page. |
| 7 | What to do where Learn is silent on a rule the simulation needs | guess / leave out / label | **Label it as a demo assumption** (AC5), or leave the case out where the blueprint says so. |

### Out of scope
- Any live run, tenant setting or capacity change.
- New pages under `docs/features/`, and edits to existing feature or best-practice pages.
- `docs/validation/fabric-capability-refresh-results.md`. It is the dated 2026-12-05 report, so its "32 groups" stays.
- The open stage conflicts in #253.

## Context manifest (curated codebase intelligence)

### Files that matter
- `scripts/demos/fabric-capability-refresh/<bundle>/<group>/`: demo code. **Code directories have no number prefix.**
- `docs/tutorials/capability-refresh/<bundle>/<NN>-<group>/`: `README.md` and `TEST_PLAN.md`. Only these carry the number. The slug after `NN-` must equal the code directory name.
- `tests/test_fabric_capability_demos.py` (792 lines): structure, headings, determinism, preflight, dry run, static safety.
- `tests/test_fabric_capability_coverage.py` (690 lines): matrix schema. `validate_demo_groups` at 335, ownership mention at 412.
- `docs/validation/fabric-capability-coverage.yaml`: `metadata.cutoff` at 7, `metadata.counts` at 858, `capabilities` at 913. 587 rows, of which 437 have a demo group, in 33 groups.
- `docs/validation/fabric-capability-ownership.md`: one `### NN \`group\`` section per group (newest at 584) and the decision table from 774.
- `mkdocs.yml:569-674`: capability-refresh nav.

### Patterns to match
- **Copy `operations/safe-public-sharing`.** It is the newest group (PR #231) and the cleanest shape:
  - `generate_sample_inputs.py`: one `--out` argument, seeded, standard library, writes `manifest.json` with a SHA-256 per file (122-129).
  - `local_validation.py`: `--inputs`; exit 2 when inputs are missing, else 0 or 1; prints "LOCAL SIMULATION - not executed in Fabric" (162) and PASS / FAIL / PORTAL per row id; asserts the walkthrough mentions every row id (178-188); finds the repo from `__file__`.
  - `preflight.py`: required environment names at 31, optional `--scope-file`, exit 2 with "PREFLIGHT FAILED (nothing was contacted)".
  - `cloud_smoke.py`: no arguments prints the plan and exits 0; `--assess` is read-only GETs with `azure.identity` imported lazily (120-127); `--execute` needs `--scope-file` and then refuses, because `MUTATIONS` is empty (277-284).
  - `exposure_scanner.py`: the rule logic lives in its own module, which `local_validation.py` imports. Do the same: rules in a module, assertions in `local_validation.py`.
  - `fixtures/` is committed; `sample_inputs/generated/` is git-ignored; `sample_inputs/README.md` holds the recipe.
- **Walkthrough headings**, from `docs/tutorials/capability-refresh/operations/09-safe-public-sharing/README.md`: Business use case; Capabilities covered; Prerequisites; How this walkthrough is organised; Part A: Local simulation; Part B: Fabric portal walkthrough with one `P-NN` section per row id; Part C: Cloud smoke test; Error recovery; Cost bounds; Cleanup; Sample inputs; Related. `TEST_PLAN.md`: Local deterministic validation; Portal manual validation; Cloud smoke test.
- **Ownership section**, from `docs/validation/fabric-capability-ownership.md:584-601`: "Added <date> by PRP ...", row and preview counts, one line per file, then the row ids.
- **Matrix row with a demo**: `ops-publish-to-web-embed-code-governance`, about line 11482.

### Conventions
- Python 3.10 compatible, standard library only for these groups. ASCII source. `encoding="utf-8"` on every read and write, fixed line endings on generated files.
- Synthetic data only: no real names, no PII. Use fictional entities as the other demos do.
- Pages follow the human-voice rules: no em dashes, sentence-case headings, plain verbs.
- Stage words match the matrix enum. Where Learn states no stage, the page gives the source the matrix row's `gap_detail` names (for example a monthly feature summary).

### Gotchas
- **`depends_on` is not enough on its own.** The SAP PRP is already marked `shipped` on its own branch, so `prp_index.py` run from that branch reports this PRP as eligible while PR #258 is still open. Before claiming, check that `gh pr view 258 --json state` says `MERGED`, then start from `origin/main`.
- `prp_index.py worktree` falls back to `origin/master`, which does not exist. Run `git branch feat/capability-demo-groups origin/main` and `git branch --unset-upstream feat/capability-demo-groups` first. If it prints "(reused)", confirm with `git worktree list` that the directory is a real worktree.
- This PRP file may still be uncommitted when execution starts. Commit it on the feature branch first.
- The demo test runs every script with the working directory set to a temp folder, sockets blocked, and every `FABRIC_*`, `DEMO_*` and `AZURE_*` variable stripped. Resolve paths from `__file__`.
- The generator runs twice and both trees must be byte-identical, manifest included. No timestamps and no `datetime.now()`: the incident time in Item 3 is a fixture value.
- "not executed in Fabric" must appear within the first 60 lines of both pages. A heading lower down does not count.
- Static checks reject `while True` with no bound, `/tmp` string literals, `dbutils`, `fnmatch`/`glob` selection near deletes, a `"DELETE"` string passed as a call argument, keyword or dict value, and a string of 12 or more characters without spaces assigned to a name containing secret, password, key or token. For SQL verbs, use a list or a comparison.
- The README of a group with any `public-preview` row must contain the word "preview". Groups 1, 2 and 4 have one; group 3 has none.
- A lane passes both contract files before the matrix changes, because the preview and ownership checks read the matrix. Each lane therefore checks AC6 by hand.
- `metadata.counts` says 579 rows and the file has 587: the SAP PRP added 8 rows and updated only the audit page. No test caught it. Item 5 adds that test.
- `verified_on` may not be later than `metadata.cutoff`. Moving the first means moving the second.
- Merging a change under `docs/` publishes the Pages site. That is why the PRP stops at a ready PR.
- Implementer agents cannot see the git-ignored `temp/` folder.

### Documented rules the simulations encode
Read on Microsoft Learn on 2026-12-19 by fetching the public pages; the Learn connector was down. **The lane re-reads its own articles before coding, and cites the date it read them.** If an article now says something else, the article wins and the lane reports it to the orchestrator. URLs are relative to `https://learn.microsoft.com/fabric/` unless given in full.

**Group 1: events**
| Rule | Source |
|---|---|
| Pipelines can be triggered "from file events, job events, and workspace events". Sources are OneLake events and Azure Blob events. The trigger is saved as an Activator item. | `data-factory/pipeline-runs` |
| The filter works on the Subject field: folder name, file name, file type and container. | same |
| Trigger parameters such as `@pipeline()?.TriggerEvent?.FileName` come from Subject and Topic, and are null on manual runs. | same |
| Activator templates: file or folder created or deleted (Lakehouse, Warehouse, KQL database, SQL database, mirrored database); run failed, succeeded or a specific event (pipeline, Spark job, notebook), for example `Microsoft.Fabric.JobEvents.ItemJobFailed`. | `real-time-intelligence/data-activator/create-manage-rules-onelake` |
| The rule must be in the same region as the event source. | same |
| Schema-aware is chosen when the eventstream is created. Events use CloudEvents, and the `ce-type` header names the registered type. | `real-time-intelligence/event-streams/schema-aware-eventstreams-overview`, `real-time-intelligence/schema-sets/use-event-schemas` |
| Once a source has schemas, every event must conform to one of them. "Nonconforming events are dropped, and validation errors appear in the eventstream runtime logs". A source without schemas stays untyped and flows through. | same |

Learn does not say: begins-with or ends-with operators on Subject, the full list of event types, Activator filter fields, or the schema language.

**Group 2: warehouse security, OPENROWSET, search**
| Rule | Source |
|---|---|
| Row-level security has filter predicates only. It applies to SELECT, UPDATE and DELETE, and to dbo. A user can INSERT rows they cannot then see. | `data-warehouse/row-level-security` |
| A crafted query (`1/(SALARY-100000)`) can leak a filtered value through a divide-by-zero error. | same |
| A missing column grant raises Msg 230, also on `SELECT *`. The column is not silently left out. | `data-warehouse/column-level-security` |
| Masks: `default()` gives `XXXX` for strings, 0 for numbers and 1900-01-01 for dates; `email()` gives `aXXX@XXXX.com`; `random(a,b)` is numeric only; `partial(1,"XXXXXXX",0)` turns `555.123.1234` into `5XXXXXXX`. | `data-warehouse/dynamic-data-masking` |
| Administrators, Members, Contributors and holders of UNMASK or CONTROL see clear values. A range filter on a masked column still confirms the value. | same |
| OPENROWSET reads Parquet, CSV and JSONL. Column types are estimated from a sample, and an unrepresentative sample gives unexpected types. `WITH` sets them explicitly. CSV needs `HEADER_ROW` for names. Reading OneLake paths is preview. | `data-warehouse/browse-file-content-with-openrowset` |
| Full-text search is GA and scores with BM25. `VECTORDISTANCE` supports cosine, dot product and euclidean. | `database/cosmos-db/full-text-indexing`, `database/cosmos-db/index-vector-data` |
| `ORDER BY RANK RRF(VECTORDISTANCE(...), FULLTEXTSCORE(...), [2, 1])`: weights go last. RRF works only in ORDER BY RANK and cannot be projected. | `database/cosmos-db/hybrid-search`, `https://learn.microsoft.com/cosmos-db/query/rrf` |

Learn does not say: the OPENROWSET sample size, which files are sampled, what happens to missing or extra columns across files, or the RRF formula, its constant and the default weights. The hybrid search page showed no stage label when fetched, but a search index lists its title with "(Preview)". The lane settles this by opening the article.

**Group 3: recovery windows**
| Rule | Source |
|---|---|
| SQL database backups: 7 days by default, settable from 1 to 35. Full backup weekly, differential every 12 hours, log about every 10 minutes. | `database/sql/backup` |
| Restore creates a new database in the same workspace and never overwrites. It works only from a live database, and needs the first log backup to exist. | `database/sql/restore` |
| Automatic reseed needs all three: log use over the threshold (70 percent by default), log reuse wait `REPLICATION`, and `is_data_lake_replication_enabled = 1`. | `mirroring/azure-sql-database-automatic-reseed` |
| Reseed is always on for Azure SQL Database and SQL Managed Instance. On SQL Server 2025 it is **off by default** and enabled with `sys.sp_change_feed_configure_parameters`. | same, and `mirroring/sql-server-configure-automatic-reseed` |
| During a reseed the mirrored item stays readable but gets no incremental changes until the new snapshot lands. | same |
| Workspace retention: 7 days by default, 7 to 90. My workspace is fixed at 30. Remaining days = current retention period minus days since deletion, so shortening the period applies to workspaces already deleted, with no grace period. | `admin/workspace-retention`, `admin/retention-recovery` |
| Item recovery: on by default with 3 days, 3 to 90. Contributor and above recover; only an Admin deletes permanently. Share permissions are not restored. A name conflict returns 409. Unsupported item types are lost at once. | `admin/item-recovery` |

Learn does not say: whether the last day of any window is inclusive, what changing the item retention does to items already deleted, or what happens to soft-deleted items when their workspace is deleted. The backup article also says that a deleted database keeps its backups, while the restore limitation allows only live databases. The page states both and does not pick one.

**Group 4: table health, file-based views, hot cache**
| Rule | Source |
|---|---|
| `sys.sp_get_table_health_metrics @table_name` returns one row for a Lakehouse table through the SQL analytics endpoint (not a Warehouse table). Needs VIEW DEFINITION. | `https://learn.microsoft.com/sql/relational-databases/system-stored-procedures/sp-get-table-health-metrics-transact-sql?view=fabric` |
| `PotentialAnomalyType`: 0 none; 1 invalid file statistics; 2 many deleted rows; 3 many small files; 4 no recent checkpoint. Only the most severe is returned. OPTIMIZE is the action for 2 and 3, and runs in Spark or a pipeline. | same |
| Output also has `PhysicalRowCount`, `DeletedRowCount`, `FileCount`, `DeletedBitmapCount`, `FileSizeInBytes` and histograms. Guidance: about 2 million rows and 1.2 GB per file. | same |
| `CREATE MATERIALIZED LAKE VIEW ... USING OneLake_Files OPTIONS ('format'='csv'\|'parquet', 'path'='abfss://...')`, with `schema_mode` and `refresh_mode` in TBLPROPERTIES. | `data-engineering/materialized-lake-views/create-materialized-lake-view` |
| `APPEND_ONLY` adds rows from new files. `FULL` reprocesses the folder. `MIRROR` follows additions and deletions. A single file is always `FULL`. | same |
| `DYNAMIC` (default) adds new columns and writes NULL where a file lacks one. `FIXED` pins the schema and rejects drift. | same |
| Smart hot cache sets Hot once a day to the P95 query lookback of the previous seven days, held between MinHot and MaxHot. Both are required and must differ; MinHot is at least one day. | `https://learn.microsoft.com/kusto/management/smart-hot-cache?view=microsoft-fabric` |
| With no query signal, profile `Performance` keeps the current Hot and `Cost` falls back to MinHot. | same |

Learn does not say: the thresholds behind "many" small files or deleted rows, the severity order, the default `refresh_mode`, what `APPEND_ONLY` does with a file that was overwritten, or the percentile method.

### Pages to link, not repeat
- Group 1: `data-movement/06-pipelines-orchestration-gateways`, `intelligence/02-business-events` (schema sets), `intelligence/04-activator-dashboards-maps`, `docs/features/data-factory-pipeline-orchestration.md`.
- Group 2: `operations/03-onelake-data-security`. State the difference: OneLake security hides a column, warehouse column-level security raises an error. Also `docs/features/cosmos-db-in-fabric.md`, and `docs/features/rag-patterns-deep-dive.md:410` for RRF.
- Group 3: `analytics/06-warehouse-development-recovery` (dropped warehouse), `operations/08-resilience-and-government-clouds`, `docs/best-practices/disaster-recovery-bcdr.md:910-939`.
- Group 4: `analytics/04-materialized-lake-views`, `docs/features/eventhouse-shortcuts-and-storage.md`.

## Implementation blueprint
Items 1 to 4 share no files and run in parallel. Each lane owns exactly two directories. Item 5 owns every shared file and runs last.

**Common to Items 1 to 4**
- Deliverable: the four scripts, a rule module, `fixtures/` where useful and `sample_inputs/README.md`; plus the walkthrough `README.md` and `TEST_PLAN.md`.
- Must NOT touch: anything outside the two owned directories. In particular the matrix, `mkdocs.yml`, the index pages, the bundle READMEs and `tests/`.
- Common acceptance: AC5, AC6 and the lane gates pass. `cloud_smoke.py` has no mutating operation.
- Report to the orchestrator: the date each article was read, any stage or limit that differs from this PRP, and the assumptions made.
- Pattern references: "Patterns to match" above.

### Item 1: event triggers and schema checks (#249) [P]
- Deliverable: `event_rules.py` with three engines (pipeline trigger, Activator rule, schema-aware eventstream) over a file of CloudEvents-shaped JSON lines. Output per event: engine, rule or none, outcome (fired, not fired, accepted, dropped, untyped pass-through, malformed) and reason. The eventstream part also shows accepted events routed to a destination by schema.
- Near misses to include: right folder with the wrong file type; a succeeded job against a "failed" rule; a source in another region; a conforming `ce-type` with one field of the wrong type. A malformed event lacks a required CloudEvents attribute.
- Demo assumptions to label: exact prefix and suffix matching on Subject; the JSON shape used for the schemas.
- Owned files (may edit): `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/**`, `docs/tutorials/capability-refresh/data-movement/09-event-triggers-schema-checks/**`
- Must NOT touch: see the common block.
- Depends on: none
- Acceptance criteria: AC1, and `local_validation.py` asserts the outcome and the reason for every fixture event.
- Pattern references: the common block.

### Item 2: warehouse security, OPENROWSET and search (#250) [P]
- Deliverable: three modules or one with three parts.
  - Security: one table, one query, two analysts with different regions and grants, and an Admin. Show the filtered rows, the masked values and the Msg 230 text for the column without a grant. Include the two documented leaks (divide by zero, range filter) as a warning with output.
  - OPENROWSET: a set of CSV or JSONL files where a later file adds a column and changes a type. Infer from a sample, show the wrong type, then show the fix with an explicit `WITH` schema. The walkthrough prints the matching T-SQL.
  - Search: about ten short documents with small fixed vectors. Print one table with vector rank, full-text rank and fused rank, then again with weights `[2, 1]`, and show at least one document whose position changes.
- Demo assumptions to label: the sample size and what happens across drifting files; BM25 parameters; the RRF constant (use 60, the value in the original RRF paper, and say Learn gives none); the `random()` output (assert only that it is in range).
- Owned files (may edit): `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/**`, `docs/tutorials/capability-refresh/analytics/09-warehouse-security-openrowset-search/**`
- Must NOT touch: see the common block.
- Depends on: none
- Acceptance criteria: AC2. The mask outputs equal the documented examples. The stage of hybrid and vector search is settled from the article or reported as unstated.
- Pattern references: the common block.

### Item 3: recovery windows (#251) [P]
- Deliverable: `recovery_windows.py` with four calculators driven by one `fixtures/incident_timeline.json`: the incident time, "now", and the events and settings for a SQL database, a mirror, a collaborative workspace, a My workspace and several items. Output: one table that says, per asset, recoverable or not, until when, by whom, how, and what is lost.
- Cases: each limit just inside and just outside (SQL 1, 7 and 35 days; workspace 7 and 90; My workspace 30; item 3 and 90); restore point before the first log backup; shortened workspace retention that expires an already deleted workspace; an unsupported item type; a name conflict; reseed with two of the three conditions; reseed on SQL Server 2025 with the default setting.
- Demo assumption to label: a window ends when the remaining time reaches zero. Put cases one hour either side of the limit. Print the exact boundary as "not documented".
- Owned files (may edit): `scripts/demos/fabric-capability-refresh/operations/recovery-windows/**`, `docs/tutorials/capability-refresh/operations/10-recovery-windows/**`
- Must NOT touch: see the common block.
- Depends on: none
- Acceptance criteria: AC3. The page shows both statements about backups of a deleted SQL database.
- Pattern references: the common block.

### Item 4: table health, file-based views and hot cache (#252) [P]
- Deliverable:
  - Health: rows shaped like the procedure's documented output for a healthy table, one with many small files and one with many deleted rows. The decision reads `PotentialAnomalyType`; the counts and histogram explain it. Also cover types 1 and 4.
  - File ingestion: a folder of CSV and Parquet-shaped inputs (CSV only on disk, since the code is standard library only) with a ledger of files already read. Add a file and refresh under `APPEND_ONLY`, `FULL` and `MIRROR`, printing the files read each time. Show `DYNAMIC` filling NULLs and `FIXED` rejecting drift.
  - Hot cache: seven days of query lookbacks, with the P95, the clamp to MinHot and MaxHot, and the no-signal result for both profiles. Reject equal or missing bounds.
- Demo assumptions to label: the counts in the sample health rows; the percentile method (nearest rank). An overwritten file under `APPEND_ONLY` is left out of the simulation and listed as not documented.
- Owned files (may edit): `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/**`, `docs/tutorials/capability-refresh/analytics/10-table-health-mlv-files-hot-cache/**`
- Must NOT touch: see the common block.
- Depends on: none
- Acceptance criteria: AC4. The page says the procedure covers Lakehouse tables through the SQL analytics endpoint, not Warehouse tables.
- Pattern references: the common block.

### Item 5: matrix, decision table, nav and changelog (sequenced last)
- Deliverable:
  1. The 13 matrix rows: `demo_group` (the bare slug), `walkthrough`, `authoring_disposition: authored-demo-bundle`, `owner_item`, `action_reason`, and a dated `gap_detail` note that names this PRP. Extend the header's `owner_item_note`, which today names only two PRPs. Correct `restrictions` from the lanes' reading (SQL backup 1 to 35 days, SQL Server 2025 reseed off by default). Move `verified_on` and `cutoff` together where an article was re-read. Change a stage only if an article states a different one.
  2. `metadata.counts` recomputed by script, and a new test in `tests/test_fabric_capability_coverage.py` that compares it with a recount, with a negative case in the style of the tests from 535 on.
  3. The ownership page: four group sections, and the 13 decision rows pointing at the walkthroughs. The audit page: a dated "Counts now" block.
  4. `mkdocs.yml`: one Walkthrough and one Test Plan entry per group.
  5. The four bundle index pages recounted from the matrix, and the code READMEs of the three changed bundles.
  6. `CLAUDE.md` lines 28, 39 and 256, `README.md` line 574 ("561 rows"), and one line in `CHANGELOG.md` under Unreleased.
- Numbers expected, to be confirmed by the recount: 37 groups; 450 rows with a demo; `no-demo-by-design` 57; 587 rows in total. Rows per bundle (preview): analytics 125 (53), data-movement 105 (52), operations 110 (35), intelligence 110 (51).
- Index figures already stale before this PRP: analytics 01 says 14 (measured 13) and the analytics total 120 (119); operations 04 says 22 (21); intelligence 03, 05 and 07 say 10, 12 and 12 (9, 11 and 11) and its total 113 (110).
- Owned files (may edit): `docs/validation/fabric-capability-coverage.yaml`, `docs/validation/fabric-capability-ownership.md`, `docs/validation/fabric-capability-audit.md`, `tests/test_fabric_capability_coverage.py`, `mkdocs.yml`, `docs/tutorials/capability-refresh/{analytics,data-movement,intelligence,operations}/index.md`, `scripts/demos/fabric-capability-refresh/{analytics,data-movement,operations}/README.md`, `CLAUDE.md`, `README.md`, `CHANGELOG.md`
- Must NOT touch: the directories owned by Items 1 to 4. Send a fix back to that lane.
- Depends on: Items 1, 2, 3 and 4
- Acceptance criteria: AC7, AC8, AC9.
- Pattern references: merge `7b07bb3` (PR #231) for every shared file a new group touches; `docs/validation/fabric-capability-ownership.md:584-601`.

## Owned files (all items)
- `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/**`
- `docs/tutorials/capability-refresh/data-movement/09-event-triggers-schema-checks/**`
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/**`
- `docs/tutorials/capability-refresh/analytics/09-warehouse-security-openrowset-search/**`
- `scripts/demos/fabric-capability-refresh/operations/recovery-windows/**`
- `docs/tutorials/capability-refresh/operations/10-recovery-windows/**`
- `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/**`
- `docs/tutorials/capability-refresh/analytics/10-table-health-mlv-files-hot-cache/**`
- `docs/validation/fabric-capability-coverage.yaml`
- `docs/validation/fabric-capability-ownership.md`
- `docs/validation/fabric-capability-audit.md`
- `docs/tutorials/capability-refresh/analytics/index.md`
- `docs/tutorials/capability-refresh/data-movement/index.md`
- `docs/tutorials/capability-refresh/intelligence/index.md`
- `docs/tutorials/capability-refresh/operations/index.md`
- `scripts/demos/fabric-capability-refresh/analytics/README.md`
- `scripts/demos/fabric-capability-refresh/data-movement/README.md`
- `scripts/demos/fabric-capability-refresh/operations/README.md`
- `tests/test_fabric_capability_coverage.py`
- `mkdocs.yml`
- `CLAUDE.md`
- `README.md`
- `CHANGELOG.md`

## Live smoke
None (clarification 1). `cloud_smoke.py` is checked only in its default dry run. The capacity stays paused.

## Validation gates
Lanes (Items 1 to 4), with `<group>` as the bare slug:
- `uv run pytest tests/test_fabric_capability_demos.py --noconftest -q -k "<group> or structure"`
- `uv run ruff check scripts/demos/fabric-capability-refresh/ --config pyproject.toml`
- `uv run ruff format --check scripts/demos/fabric-capability-refresh/`
- `python ~/.claude/skills/human-voice/scripts/ai_tells.py <page>` on both pages; fix what it reports
- Snyk code scan on the new Python files; fix and rescan

Item 5 and the final branch:
- `powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast`
- `uv run pytest tests/test_fabric_capability_coverage.py --noconftest -q`
- `uv run pytest tests/test_fabric_capability_demos.py --noconftest -q`
- `uv run pytest tests/test_documentation_contracts.py tests/test_maintenance_contract.py --noconftest -q`
- `uv run ruff check scripts/demos/fabric-capability-refresh/ tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --config pyproject.toml`
- `uv run ruff format --check scripts/demos/fabric-capability-refresh/ tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py`
- `uv run --with-requirements requirements-docs.txt python -m mkdocs build --strict --site-dir temp/site`

These gates are independent, so run them at the same time. Baseline on 2026-12-19: both capability files together, 276 passed in 54 seconds.

**CI parity.** `run-tests.yml` runs both capability files (73-75) and blocks on ruff check and format over the demo code (98-102). Mypy does not cover the demos. `docs.yml` builds without `--strict`, so the strict build is a local gate only.

**Constants mirrored by hand.** Retention limits, mask outputs and the Hot rules appear in the rule module, the fixture and the walkthrough. Each lane checks that all three agree. Stages appear in the matrix and on the walkthrough; Item 5 checks those.

## Close-out checklist
- [x] `metadata.counts` equals a recount, and the new test proves it
- [x] PR closes #249, #250, #251 and #252
- [x] The completion note lists every demo assumption and every stage Learn does not state
- [x] A follow-up issue for any existing page found wrong (for example the recovery limits in `disaster-recovery-bcdr.md`), since those pages are out of scope
- [x] The PR is ready with CI green and left for the operator to merge

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed

## Execution state

| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 1 | merged | worktree-agent-a2c0c9b893310d25d | sonnet | 9 passed, ruff clean, Snyk 0; a79f1b7, merge 1225308 | 2026-12-19 |
| 2 | merged | worktree-agent-ad5e33df0a313bf7e | sonnet | 9 passed, ruff clean, Snyk 0 after quoting CSV; aac55a94, merge f006c54e | 2026-12-19 |
| 3 | merged | worktree-agent-a61f89effd6b99df6 | sonnet | 9 passed, ruff clean, Snyk 0 after quoting CSV; b394db93, merge ed875a13 | 2026-12-19 |
| 4 | merged | worktree-agent-a6c1df89572bcce7b | sonnet | 9 passed, ruff clean, Snyk 0 after quoting CSV; dd4609d8, merge ea4fb701 | 2026-12-19 |
| 5 | merged | worktree-agent-a3df05555f9767e9b | sonnet | coverage 27, demos 279, contracts 197 passed; ruff and strict mkdocs clean; 74ebd03e, merge 092bc632 | 2026-12-19 |

## Completion note (filled at ship)

Built 2026-12-19. PR #260, closes #249, #250, #251 and #252. Nothing ran in Fabric and the capacity stayed paused.

Merges into `feat/capability-demo-groups`: item 1 `1225308`, item 2 `f006c54e`, item 3 `ed875a13`, item 4 `ea4fb701`, item 5 `092bc632`.

### Evidence for the acceptance criteria

| Criterion | Evidence |
|---|---|
| AC1 | `local_validation.py` asserts outcome and reason for 18 events: a match, near misses and a malformed event for each of the three engines |
| AC2 | Same query as two analysts and an Admin, Msg 230 on `SELECT *`, three drifting CSV files read with and without `WITH`, ranks side by side for default and `[2, 1]` weights |
| AC3 | 37 rows from one timeline fixture; 1 hour inside and outside each limit asserted; rules L1 to L17 carry the Learn URL and the date read |
| AC4 | Six health cases, files read printed for each refresh mode, Hot chosen for five policies and six rejected |
| AC5 | Each walkthrough has the "What Microsoft Learn does not say" table, and each simulation's assumptions are labelled |
| AC6 | Label checked by hand at each preview part in the README, TEST_PLAN and simulation output |
| AC7 | 13 rows updated; separate recount of `metadata.counts` found no mismatch; `test_counts_equal_a_recount` reports 6 problems on the old matrix and none on the new one |
| AC8 | 37 groups and 450 rows with a demo; `mkdocs build --strict` exit 0 |
| AC9 | Coverage 27 passed, demos 279 passed, contracts 197 passed, ruff check and format clean; the demo tests run with sockets blocked |

### Where Learn differs from this PRP

The pages follow Learn.

- Reseed: the articles give 70 percent log use as an example. They do not call it a default.
- Item recovery: on a name conflict the recycle bin restores and renames the item. Only the REST API returns 409.
- Table health: OPTIMIZE is also an action for anomaly types 1 and 4.
- OPENROWSET: the `WITH` example on Learn has `AS data` twice. The page uses one alias and says so.

### Stages Learn does not state

- Vector and hybrid search in Cosmos DB: no stage on the articles or the RRF reference. Full-text search is stated as GA.
- Table health procedure and file-based materialized lake views: the stage comes from the July and November 2026 feature summaries.
- Pipeline event triggers and Activator rules for OneLake items: no label on the articles for the parts used.

### Demo assumptions

- Events: exact prefix and suffix match on Subject; the event types used; how FileName and FolderName are cut; the job event payload; required attributes taken from the CloudEvents specification; `ce-type` read as `type`; the schema shape; extra fields accepted; the destination for each schema.
- Security: a crafted expression runs before the row filter; the divide-by-zero wording; the Msg 230 line number; `random()` is seeded and only its range is asserted.
- OPENROWSET: the sample is the first 5 rows of the first file; the inferred types; extra columns are not returned; missing columns read as NULL; the conversion error wording.
- Search: BM25 k1 1.2 and b 0.75; word tokens with no stemming; RRF is weight / (60 + rank) with equal default weights; documents with no match rank last.
- Recovery: a window ends when the remaining time reaches zero; elapsed time is exact; the reseed threshold is a fixture value; restore points older than retention are not offered; a deleted SQL database is reported as unknown; a closed window means the data is gone; log backups are about 10 minutes apart.
- Table health, files and hot cache: the sample counts; 1.2 GB read as 1.2 GiB; the ledger of files read; `MIRROR` reads only added files; `FIXED` rejects the whole refresh; P95 pools seven days and uses nearest rank; only the `d.hh:mm:ss` format.

### Deviations

- `run-tests.ps1 -Fast` was not run. It resolves the project folder from its own location, so it would have checked `main` and not this branch. The test command from `config.ps1` ran on the branch instead: 44 passed. CI ran lint and type checks.
- `tests/test_maintenance_contract.py` needs `PYTHONPATH=.` with `--noconftest`. The gate line in this PRP leaves that out.
- Snyk reported four medium CSV findings in three generators (CWE-1236). The fields are now quoted and the rescans are clean.
- Left out of the simulations, and stated on the pages: classified events, table-level reseed, Parquet files and the single-file `FULL` rule.

No existing page was found wrong, so there is no follow-up issue. Descoped: nothing.
