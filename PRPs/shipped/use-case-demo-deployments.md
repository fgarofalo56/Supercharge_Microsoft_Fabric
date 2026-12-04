---
name: use-case-demo-deployments
status: shipped
shipped: 2026-12-01
pr: 168
started: 2026-12-01
branch: prp/use-case-demo-deployments
priority: P1
order: 1
depends_on: []
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-11-30
execution: session
max_lanes: 4
---

# PRP: Every use case deployable as a working Fabric demo

## Goal
Every use case on the docs site (`docs/use-cases/*.md`, 18 pages plus the casino core POC) becomes a **working, deployed Fabric demo** in the operator's demo tenant. Each one gets data, Bronze/Silver/Gold notebooks that actually run end to end, a Direct Lake semantic model, a Power BI report and a Fabric Data Agent, in its own workspace. All of it is reproducible from the repo with one command per use case. This matters now because the operator demos these to customers and a 2026-11-30 inventory found that almost no pipeline runs end to end. Notebook files exist for every layer, but generator outputs, bronze inputs and silver/gold table names drift at nearly every boundary. Nine industry generators aren't wired into `generate.py`, there's no `.py` → Fabric notebook converter, and no models, reports or agents exist.

## Acceptance criteria
- [x] **AC1 One-command deploy.** `python -m scripts.demo_deploy deploy <use-case-id>` creates (or reuses) workspace `UC - <Title>` on the demo capacity, deploys and runs the pipeline, and builds the model, report and agent. Run twice, it's idempotent: no duplicate items and no duplicated fact rows.
- [x] **AC2 Data runs end to end.** For each of the 19 targets (18 use cases + casino), the deploy's pipeline run reaches `Completed`, and every gold table the model binds has `COUNT(*) > 0` through the gold lakehouse SQL endpoint.
- [x] **AC3 Model.** Each workspace has a Direct Lake semantic model (Direct Lake on SQL, gold lakehouse) whose refresh is `Completed`. A per-use-case DAX smoke query in the use case's manifest returns ≥1 row.
- [x] **AC4 Report.** Each workspace has a Power BI report bound to that model. It has at least a KPI card row, one chart and one table, all using model measures, and it renders. A Power BI REST `GET reports/{id}` returns 200, and the report's dataset id equals the model id.
- [x] **AC5 Agent.** Each workspace has a **published** Fabric Data Agent over the gold lakehouse tables, with use-case-specific AI instructions and ≥3 few-shot SQL examples. `getDefinition` round-trips with all model tables selected.
- [x] **AC6 Static contract test (CI).** A new pytest asserts, for every use case: (a) every Delta table a silver or gold notebook reads is written by an upstream notebook in the same chain, and (b) every bronze `Files/...` input matches a file that `generate.py` emits for that use case's keys. It runs in the existing unit-test CI job and passes.
- [x] **AC7 Generators wired.** `python data_generation/generate.py --dataset <key>` works for every industry generator key used by the manifests. Today that means pharma, retail, energy, insurance, media, manufacturing, commercial healthcare, financial and telecom. Output names match the bronze contracts. Existing generator unit tests still pass.
- [x] **AC8 Docs.** Each use-case page gains a short "Deploy this demo" section with the command and what gets created, and dead notebook links are fixed (known: `agricultural-analytics.md:528-530`, `transportation-safety-analytics.md:506-507`). `mkdocs build` passes with no new warnings.
- [x] **AC9 Validation report.** `python -m scripts.demo_deploy validate --all` prints a table (use case | pipeline | gold rows | model refresh | DAX | report | agent), and every row is green. Commit the output to `validation/use_case_deploy_report.md`.
- [x] **AC10 Capacity hygiene.** At close-out, the demo capacity is back at **F16**, the operator's standing instruction.
- [x] **AC11 Demo Hub registration.** Every deployed use case shows up in the operator's **Fabric Demo Hub** (a Rayfin Fabric App; source on the operator machine at `temp/demo-apps/fabric-demo-hub`, gitignored). It gets a new left-nav section "Repo Use Cases", one card per use case, a status badge (Ready / Known gap), 3–5 talking points, ≥2 copyable sample questions that were actually run against its Data Agent, and deep-link buttons to its report, model, agent, lakehouse and workspace. The catalog is regenerated with `temp/demo-deploy-prior-art/build_catalog.py` (extend `SHOWCASE` to `UC - *` workspaces), and the hub is redeployed with `npx rayfin up --workspace-id <hub workspace id> --yes`. The workspace id lives in operator memory `healthcare_demo_workspaces.md`. Verified in a browser: the section renders and one deep link per use case opens the right item.

## Clarifications (decided)
| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | How to run the use-case program | PRP + fresh session / pilot 3 now / all in one session | **PRP, fresh session** (operator, 2026-11-30) |
| 2 | Where demos deploy | Operator demo tenant, one workspace per use case | **The operator's demo tenant and its dev Fabric capacity** (IDs in operator memory `azure_subscriptions.md` / `healthcare_demo_workspaces.md`, supplied at runtime through `DEMO_TENANT_ID` / `DEMO_CAPACITY_ID`), one `UC - <Title>` workspace each |
| 3 | Capacity during build | — | Scale to **F64** for the build (Direct Lake + Spark headroom), back to **F16** at close-out. Operator instruction: "scale sku down to 16 once done and everything is setup and working" |
| 4 | Fix broken notebooks vs rewrite | — | **Fix in place** (keep file names and numbering, minimal diffs). Rewrite only a notebook that can't be repaired, and record why in the completion note |
| 5 | Data source per use case | synthetic / open data | **Synthetic via `generate.py`** for deterministic, offline demos. Open-data downloads stay optional and aren't part of the ACs |
| 7 | Canonical bronze input naming (item 2) | — | Every generator file is `bronze_<domain>_<entity>.parquet`, uploaded to `lh_bronze` `Files/output/`. Casino keys keep `bronze_<name>.parquet`. The source of truth is `DATASET_OUTPUTS` in `data_generation/generators/dataset_catalog.py` (re-exported by `generate.py`). CLI: `generate.py --dataset k1,k2|all --count N` (alias `--records`). Contract-test xfail lifts automatically once `scripts/demo_deploy/usecases/<id>.yaml` exists (decided 2026-12-01) |
| 6 | Public docs | — | Use-case pages get the deploy section (AC8). Tenant IDs, workspace IDs and URLs **never** go in public docs |

## Context manifest (curated codebase intelligence)

Source: codebase-analyst inventory run 2026-11-30 against `origin/main` @ `06afc87`. Line numbers are from that commit, so re-verify before editing.

### Per-use-case inventory (what's broken)
| Use case (id) | Generator → wired? | Notebooks B / S / G | Known breaks |
|---|---|---|---|
| federal-justice-analytics | `DOJGenerator` `data_generation/generators/federal/doj_generator.py:613`, **not wired** | `bronze/18_bronze_doj.py` / `silver/18_silver_doj.py` / `gold/19_gold_doj_analytics.py` | gold reads `silver_doj_crime_statistics, _federal_sentencing, _antitrust_cases, _drug_seizures` (`gold/19:96-99`); silver writes `_crime_stats, _federal_cases, _antitrust, _drug_enforcement` (`silver/18:95-98`). Bronze expects `Files/output/doj_*.parquet` (`bronze/18:56-59`) |
| antitrust-analytics | same DOJ (antitrust subset `doj_generator.py:243`) | same 18/18/19 | same as above; the doc has no notebook links |
| transportation-safety-analytics | `DOTFAAGenerator` `federal/dot_faa_generator.py:360`, wired `dot_faa` → `bronze_dot_flight_ops` (`generate.py:60-69`) | `bronze/08_bronze_dot_faa.py` / `silver/08_silver_dot_faa.py` / `gold/08_gold_dot_faa_analytics.py` | bronze reads `Files/landing/dot_faa/`, not generator output; targets lack the `lh_bronze.` prefix (`bronze/08:66-70`); dead doc links |
| agricultural-analytics | `USDAGenerator` `federal/usda_generator.py:212`, wired → `bronze_usda_crop_production` | `bronze/12_bronze_usda.py` / `silver/12_…` / `gold/12_…` | bronze expects `usda_crop_production.parquet` + `usda_food_safety.parquet` (`bronze/12:52-53`); no food-safety key |
| small-business-lending-analytics | `SBAGenerator` `federal/sba_generator.py:281`, wired → `bronze_sba_loans` | `bronze/13_…` / `silver/13_…` / `gold/13_…` | gold reads `silver_sba_lender_activity` (`gold/13:97`), never written; bronze expects `sba_ppp_loans` + `sba_7a_504_loans` |
| weather-climate-analytics | `NOAAGenerator` `federal/noaa_generator.py:294`, wired → `bronze_noaa_climate` | `bronze/14_…` / `silver/14_…` / `gold/14_…` (+ `ml/03`) | gold reads `silver_noaa_weather_observations`, `_station_metadata` (`gold/14:99,101`); silver writes `silver_noaa_weather`; `ml/03:101` reads a casino table |
| environmental-compliance-analytics | `EPAGenerator` `federal/epa_generator.py:280`, wired → `bronze_epa_air_quality` | `bronze/15_…` / `silver/15_…` / `gold/15_…` | gold reads `silver_epa_tri_releases, _water_systems, _water_violations`; silver writes `_toxic_releases, _water_quality`; bronze expects 3 files |
| natural-resources-analytics | `DOIGenerator` `federal/doi_generator.py:406`, wired → `bronze_doi_earthquakes` | `bronze/16_…` / `silver/16_…` / `gold/16_…` | gold reads `silver_doi_water_sites, _streamflow`; silver writes `silver_doi_water_data` |
| tribal-health-analytics | `TribalHealthcareGenerator` `federal/tribal_healthcare_generator.py:593`, wired | `bronze/07_bronze_tribal_health.py` / `silver/07_…` / `gold/07_gold_tribal_health_360.py` | bronze reads `Files/landing/tribal_health/`; duplicate gold `07_` numbering |
| commercial-healthcare-operations | `HospitalOperationsGenerator` `healthcare/hospital_operations_generator.py:147`, **not wired**; `__main__` only prints; hardcoded salt `:324` | `bronze/50_healthcare_admissions.py` / `silver/50_…` / `gold/50_healthcare_kpis.py` | no producer for `Files/landing/healthcare/` |
| pharma-clinical-trials | `TrialGenerator` `pharma/trial_generator.py:110`, **not wired** | `bronze/57_pharma_trials.py` / `silver/57_…` / `gold/57_…` | gold reads `silver_pharma_study_ae, _dm, _vs`; silver writes only `silver_pharma_study` |
| financial-fraud-detection | `TransactionGenerator` `financial/transaction_generator.py:56`, **not wired**; CLI `:235` | `bronze/51_…` / `silver/51_…` / `gold/51_financial_fraud_scoring.py` (+ `ml/02`) | bronze reads `Files/landing/financial/`; hardcoded abfss checkpoint `bronze/51:58` |
| insurance-claims-analytics | `InsuranceClaimsGenerator` `insurance/claims_generator.py:121`, **not wired** | `bronze/52_…` / `silver/52_…` / `gold/52_…` | chain consistent; no producer for `Files/landing/insurance/` |
| manufacturing-predictive-maintenance | `ManufacturingSensorGenerator` `manufacturing/sensor_generator.py:71`, **not wired** | `bronze/54_…` / `silver/54_…` / `gold/54_manufacturing_oee.py` | silver reads `bronze_manufacturing_work_orders` (`silver/54:45`), never written (`generate_work_orders` exists at `:243`) |
| energy-grid-analytics | `MeterReadingGenerator` `energy/meter_generator.py:50`, **not wired** | `bronze/55_…` / `silver/55_…` / `gold/55_…` | gold reads `bronze_energy_outage_events`, never written; malformed abfss `bronze/55:54` |
| retail-demand-forecasting | `RetailSalesGenerator` `retail/sales_generator.py:112`, **not wired** | `bronze/53_retail_pos.py` / `silver/53_…` / `gold/53_…` | silver reads `bronze_product_master`, `bronze_store_master`, never written; abfss `retail@` paths `bronze/53:191`, `silver/53:256`, `gold/53:303` |
| telecom-churn-network | `TelecomCDRGenerator` `telecom/cdr_generator.py:30`, CLI `:225`, **not wired** | `bronze/56_…` / `silver/56_…` / `gold/56_telecom_churn.py` | silver reads `bronze_telecom_cell_sites`, `_subscribers`, never written; malformed abfss `bronze/56:57` |
| media-audience-analytics | `MediaEventGenerator` `media/event_generator.py:68`, **not wired** | `bronze/58_…` / `silver/58_…` / `gold/58_…` | missing producer only (expects `Files/output/bronze_media_events.parquet`) |
| casino (core) | 6 casino keys `generate.py:224-262` → `bronze_{name}.parquet` | `bronze/01-06` / `silver/01-06` / `gold/00-08` | bronze writes `lh_bronze.bronze_x`, silver reads `lh_bronze.dbo.bronze_x` (`silver/01:96`); `powerbi/semantic-models/casino_analytics_model.tmdl:20-22` has placeholders and binds `fact_daily_slot_performance` (not produced); `ml/04:67`, `ml/05:64` read `fact_daily_slot_revenue` (not produced) |

### Files that matter
- `data_generation/generate.py` holds the generator CLI: casino `bronze_{name}` emit at `:224-262`, federal/analytics `_emit` at `:284`, parquet default `:98`, `--output ./output` `:91`, placeholder salt fallback `:210-212`.
- `notebooks/{bronze,silver,gold,ml}/*.py` use Databricks source format (`# Databricks notebook source`, `# COMMAND ----------`, `# MAGIC %md`). Parameters go through the `try: import notebookutils` / `getArgument` helper (`bronze/02:37-44`).
- `notebooks/utils/bronze_utils.py` is a shared helper that **nothing imports**; don't build on it unless you wire it in deliberately.
- `scripts/fabric-cicd-deploy.py` expects `notebooks/`, `lakehouses/`, `semantic-models/` and `pipelines/` at the root. Only `notebooks/` exists, and the raw `.py` files aren't Fabric item folders. It **can't** deploy these demos as-is. Leave it alone (out of scope) unless a deliberate item wires it.
- `scripts/validate_notebook_metadata.py` passes 117/117 today (substring `dbutils.` check).
- `validation/unit_tests/**` (per-domain generator tests) and `tests/test_documentation_contracts.py` (doc contracts).
- **Prior art that works (gitignored, on the operator's machine):** `temp/demo-deploy-prior-art/`
  - `fabapi.py` is a Fabric REST helper using the `az` CLI token, with `lro()` for long-running ops, `ensure_item`, `notebook_with_lakehouse()` (sets an ipynb default lakehouse) and `run_job`.
  - `deploy_cms.py` creates notebooks, a pipeline (TridentNotebook activities), a Direct Lake model (rewrites the `Sql.Database(...)` expression) and a report (rebinds `pbiModelDatabaseName`), then runs the pipeline and builds Data Agents.
  - `deploy_cms_wh.py` covers warehouse T-SQL via pyodbc + an access token, SPROC pipeline activities, and the lakehouse→warehouse Data Agent conversion plus publishing (draft→published copy + `publish_info.json`).
  - `deploy_fda.py` hand-authors a Direct Lake TMDL model (database/model/expressions/tables/relationships).
  - `validate.py` covers SQL counts, `POST …/refreshes`, polling, and DAX `executeQueries`.
  - `waitjob.sh` / `fab.sh` are curl helpers.
  - **Port these into the repo as `scripts/demo_deploy/`** rather than reinventing them. They're proven against this tenant.

### Patterns to match
- Notebook style: `notebooks/bronze/01_bronze_slot_telemetry.py` (the primary Bronze pattern per `CLAUDE.md`).
- Generator style: `data_generation/generators/base_generator.py` (inherit, `generate_record` / `generate_batch`).
- Fabric item definitions (proven): `temp/demo-deploy-prior-art/deploy_cms.py` (pipeline JSON, TMDL edits, PBIR rebind) and `deploy_fda.py` (TMDL from scratch).
- Data Agent definition: `Files/Config/data_agent.json`, `draft/stage_config.json` (`aiInstructions`), `draft/lakehouse-tables-<lh>/datasource.json` (`type: lakehouse_tables`, element tree `schema_grouping → lakehouse_tables.schema → table_grouping → lakehouse_tables.table → lakehouse_tables.column`), and `fewshots.json`. Publishing means copying draft → `published/` plus adding `Files/Config/publish_info.json`. A working example lives in the deployed CMS workspace (see Live smoke).

### Conventions
- Python: snake_case, type hints, PEP 8, ruff and mypy clean (`Makefile` `lint`, `typecheck`). Commits use Conventional Commits. Add a CHANGELOG line under Unreleased.
- Lakehouses: `lh_bronze`, `lh_silver`, `lh_gold`, created **without** schemas (the API default here). Notebooks use two-part `lh_x.table` names, so normalize the stray `lh_bronze.dbo.` three-part references to two-part.
- Table names: `[layer]_[domain]_…` (for example `bronze_usda_crop_production`).
- Salt: always set `FABRIC_POC_HASH_SALT` explicitly for generation. Never rely on the `generate.py:211` placeholder, and never commit a salt value.

### Gotchas
1. **Tenant-level Private Link is ON** (`AllowAccessOverPrivateLinks`). Spark notebooks **can't call the Fabric REST API** (403 `RequestDeniedByInboundPolicy`), and starter pools are unavailable, so each Spark session takes about 3–6 minutes to start. All orchestration (item creation, model, report, agent, refresh) must run **from the operator machine via REST** (prior art), never from a notebook. Notebooks may only touch OneLake and Spark.
2. **Getting data into the lakehouse**: generate locally, then upload to `lh_bronze` `Files/output/` through the OneLake DFS API (`https://onelake.dfs.fabric.microsoft.com/{ws}/{lhId}/Files/...`, an `az` token for `https://storage.azure.com/`, create → append → flush). Or have a bronze-generation notebook run the generator in Spark. Prefer the upload, since it's deterministic and avoids pip installs inside Spark.
3. **Converter needed**: Databricks `.py` → `.ipynb` (split on `# COMMAND ----------`, `# MAGIC %md` → markdown cell, `# MAGIC %sql` → sql magic) plus a default-lakehouse binding through `metadata.dependencies.lakehouse` (see `fabapi.notebook_with_lakehouse`). Silver notebooks need `lh_bronze` as a known lakehouse, and gold needs silver, so bind the default to the layer's own lakehouse and list the others in `known_lakehouses`. Cross-lakehouse two-part names work within one workspace.
4. **Direct Lake on SQL** expression: `Sql.Database("<sql endpoint connection string>", "<sql endpoint id>")`. Get both from `GET workspaces/{ws}/lakehouses/{id}` → `properties.sqlEndpointProperties`. **Refresh the SQL endpoint metadata** (`POST sqlEndpoints/{id}/refreshMetadata`) after the pipeline and before the model refresh, or tables may be missing.
5. **Data Agents** need the tenant setting `EnableAOAI` (ON) and a paid capacity (not trial). Create from definition with `POST workspaces/{ws}/dataAgents`. A datasource whose tables don't exist yet may fail, so create agents **after** the gold tables exist.
6. **Long-running ops**: item creates return 202 + `Location`; poll it, then fetch `…/result`. Pipeline runs use `POST items/{id}/jobs/instances?jobType=Pipeline`. Status lives at the returned job URL, and per-activity status at `POST datapipelines/pipelineruns/{jobId}/queryactivityruns`. Spark driver logs come from `GET notebooks/{id}/livySessions/{livyId}/applications/{appId}/logs?type=driver&fileName=stdout&isDownload=true` (output is buffered per cell).
7. **Direct Lake guardrails**: F16 allows 300M rows/table, 1,000 files/row groups. Synthetic volumes are far below that, but keep generator sizes moderate (≤10M fact rows) so demos are fast on F16 after scale-down.
8. **Fact idempotency**: SPROC-style `INSERT` without truncate duplicates on rerun. Notebooks should use `mode("overwrite")` for silver/gold so reruns are safe (AC1).
9. Malformed or hardcoded abfss paths (`bronze/51:58`, `bronze/53:191`, `silver/53:256`, `gold/53:303`, `bronze/55:54`, `bronze/56:57`): replace them with lakehouse-relative paths (`Files/checkpoints/...`).
10. `ml/*` notebooks aren't in the ACs; `ml/03`, `ml/04` and `ml/05` read non-existent casino tables. Leave them unless they're cheap to fix, and record the decision.
11. Don't commit tenant IDs, workspace IDs, capacity IDs or URLs. Read them from environment variables (`DEMO_TENANT_ID`, `DEMO_CAPACITY_ID`) with no defaults in code. The values live in operator memory (`azure_subscriptions.md`).
12. `scripts/demo_deploy` must not need secrets. It uses the operator's interactive `az login`. The tenant's deploy service principal has **no** Fabric API access, so don't use it.

### External references
- Fabric item definitions: https://learn.microsoft.com/rest/api/fabric/articles/item-management/definitions/notebook-definition, `…/semantic-model-definition`, `…/report-definition`, `…/data-pipeline-definition`, `…/data-agent-definition`
- Data Agent REST (create): https://learn.microsoft.com/rest/api/fabric/dataagent/items/create-data-agent
- Direct Lake guardrails table: https://learn.microsoft.com/fabric/fundamentals/direct-lake-overview#fabric-capacity-requirements
- OneLake DFS API: https://learn.microsoft.com/fabric/onelake/onelake-access-api
- Power BI executeQueries: https://learn.microsoft.com/rest/api/power-bi/datasets/execute-queries-in-group
- Job scheduler: https://learn.microsoft.com/rest/api/fabric/core/job-scheduler/run-on-demand-item-job

## Implementation blueprint

Wave 1: items 1 and 2 run in parallel. Wave 2: items 3–8 run in parallel, max 4 lanes at a time; the orchestrator sequences live deploys so ≤2 pipelines run on the capacity at once. Wave 3: item 9.

### Item 1 — `scripts/demo_deploy` toolkit + converter + manifest schema  [P]
- Deliverable: package `scripts/demo_deploy/` with:
  - `fabric.py` (ported from `fabapi.py`)
  - `convert.py` (Databricks `.py` → ipynb + lakehouse binding)
  - `onelake.py` (DFS upload)
  - `model.py` (generate Direct Lake TMDL from gold-table schemas read through `INFORMATION_SCHEMA.COLUMNS` on the SQL endpoint, plus manifest-declared measures and relationships)
  - `report.py` (minimal PBIR report from a template: card row + bar chart + table bound to the model)
  - `agent.py` (lakehouse Data Agent from manifest instructions and few-shots, published)
  - `__main__.py` with `deploy <id>` / `validate <id|--all>`
  - Manifest schema `scripts/demo_deploy/usecases/_schema.yaml` and one example manifest (`casino.yaml`). Each manifest declares: id, title, generator keys + record counts, upload map (generator file → `Files/output/...`), ordered notebooks per layer, gold tables for the model, measures, relationships, DAX smoke query, agent instructions and few-shots.
  - Pipeline: one DataPipeline with TridentNotebook activities chained B→S→G.
- Owned files: `scripts/demo_deploy/**`, `tests/test_demo_deploy_*.py`
- Must NOT touch: `notebooks/**`, `data_generation/**`, `scripts/fabric-cicd-deploy.py`
- Depends on: none
- Acceptance criteria: unit tests for `convert.py` (cell splitting, `%md`/`%sql` magics, lakehouse metadata), the manifest schema validation, TMDL generation (snapshot) and PBIR generation (valid JSON, `byConnection` rebinding). No network in unit tests. `--dry-run` prints the plan without calling Azure.
- Pattern references: `temp/demo-deploy-prior-art/*.py`, notebook style `notebooks/bronze/01_bronze_slot_telemetry.py`

### Item 2 — Wire generators + static chain contract test  [P]
- Deliverable: `generate.py` keys for every industry generator (pharma, retail incl. product/store masters, energy incl. outage events, insurance, media, manufacturing incl. work orders, commercial healthcare, financial, telecom incl. cell sites/subscribers, DOJ, plus USDA food safety / SBA 7a / NOAA stations / EPA multi-file where bronze expects them). Output file names follow what bronze reads after item 3–8 fixes; agree the canonical name `Files/output/bronze_<domain>_<entity>.parquet` and record it in this PRP's Clarifications when decided. Also `tests/test_use_case_contracts.py` (AC6): parse notebooks statically (regex over `saveAsTable`/`.save("Tables/…")`/`spark.table(`/`read.format("delta").load(`/`Files/output/...`) and the generate key → file map. It is marked **xfail per use case** until that use case's item lands, and the xfail is removed as each lands.
- Owned files: `data_generation/generate.py`, `data_generation/generators/**` (only to add `__main__` and output helpers, plus to remove the hardcoded salt at `healthcare/hospital_operations_generator.py:324`), `tests/test_use_case_contracts.py`, `validation/unit_tests/**` (new generator-key tests only)
- Must NOT touch: `notebooks/**`, `scripts/**`
- Depends on: none
- Acceptance criteria: AC7. Existing `pytest validation/unit_tests/ -q` stays green. The contract test runs and xfails are explicit per use case.
- Pattern references: `generate.py:224-284`, `base_generator.py`

### Item 3 — Casino core end to end  [P]
- Deliverable: fix the schema-name mix (`lh_bronze.dbo.` → two-part), make sure gold produces the facts the model needs, write `scripts/demo_deploy/usecases/casino.yaml`, deploy and validate. Replace or retire `powerbi/semantic-models/casino_analytics_model.tmdl` placeholders by pointing docs at the generated model; record which.
- Owned files: `notebooks/{silver,gold}/0[0-6]_*.py` (casino bronze moved to item 10 on 2026-12-01), `notebooks/gold/07_gold_player_slot_daily.py`, `notebooks/gold/08_gold_player_table_daily.py` (casino only; `*07_*tribal*` / `*08_*dot_faa*` belong to item 6. Glob gap resolved at plan approval 2026-12-01), `scripts/demo_deploy/usecases/casino.yaml`, `powerbi/semantic-models/**`
- Depends on: 1, 2
- Acceptance criteria: AC2–AC5 for casino; contract-test xfail removed for casino.

### Item 4 — Federal A: DOJ (justice + antitrust), SBA, USDA  [P]
- Owned files: `notebooks/*/1[2-3]_*usda*.py`, `notebooks/*/1[3]_*sba*.py`, `notebooks/*/1[89]_*doj*.py`, `scripts/demo_deploy/usecases/{federal-justice-analytics,antitrust-analytics,small-business-lending-analytics,agricultural-analytics}.yaml`
- Deliverable: fix the silver↔gold table names (pick one name set per chain and change the minority side), bronze inputs to the canonical generator files, manifests, deploy and validate. Antitrust may share the DOJ workspace's pipeline only if its model/report/agent are antitrust-specific; otherwise give it its own workspace.
- Depends on: 1, 2
- Acceptance criteria: AC2–AC5 for the 4 use cases; xfails removed.

### Item 5 — Federal B: NOAA, EPA, DOI  [P]
- Owned files: `notebooks/*/14_*noaa*.py`, `notebooks/*/15_*epa*.py`, `notebooks/*/16_*doi*.py`, `scripts/demo_deploy/usecases/{weather-climate-analytics,environmental-compliance-analytics,natural-resources-analytics}.yaml`
- Depends on: 1, 2
- Acceptance criteria: AC2–AC5 for the 3; xfails removed.

### Item 6 — Federal C + healthcare: DOT/FAA, Tribal Health, Commercial Healthcare, Pharma  [P]
- Owned files: `notebooks/*/08_*dot_faa*.py`, `notebooks/*/07_*tribal*.py`, `notebooks/*/50_*.py`, `notebooks/*/57_*.py`, `scripts/demo_deploy/usecases/{transportation-safety-analytics,tribal-health-analytics,commercial-healthcare-operations,pharma-clinical-trials}.yaml`
- Depends on: 1, 2
- Acceptance criteria: AC2–AC5 for the 4; xfails removed. Pharma silver must write `silver_pharma_study_ae/_dm/_vs` (or gold is changed to match).

### Item 7 — Financial + insurance + manufacturing + energy  [P]
- Owned files: `notebooks/*/5[1245]_*.py`, `scripts/demo_deploy/usecases/{financial-fraud-detection,insurance-claims-analytics,manufacturing-predictive-maintenance,energy-grid-analytics}.yaml`
- Depends on: 1, 2
- Acceptance criteria: AC2–AC5 for the 4; abfss paths fixed; xfails removed.

### Item 8 — Retail + telecom + media  [P]
- Owned files: `notebooks/*/5[368]_*.py`, `scripts/demo_deploy/usecases/{retail-demand-forecasting,telecom-churn-network,media-audience-analytics}.yaml`
- Depends on: 1, 2
- Acceptance criteria: AC2–AC5 for the 3; abfss paths fixed; xfails removed.

### Item 10 — Fix-forward: bronze parquet read-then-cast + generate PYTHONPATH + guard test  [added 2026-12-01]
- Why: the casino live shakedown (2026-12-01) got the toolkit through the workspace, lakehouses, generation, OneLake upload, notebooks and pipeline. The pipeline then failed in `bronze/01` with `[PARQUET_COLUMN_DATA_TYPE_MISMATCH] games_played: Expected int, actual INT64`. pandas writes int64/double/ISO-string columns, and `spark.read.schema(X).parquet(...)` refuses to narrow them. The same pattern is in casino bronze 01–06 and bronze 51–58. Separately, item 6 found that the toolkit's generate subprocess omits `PYTHONPATH`, so `healthcare` and `pharma` fail with `No module named 'data_generation'`.
- Deliverable: every use-case bronze notebook reads parquet with the file's own schema, then casts/selects to its declared schema (`conform`). The fix is in `scripts/demo_deploy/__main__.py`'s generate subprocess env. Add a static guard `tests/test_bronze_read_contract.py`: no use-case bronze notebook applies `.schema(...)` to a parquet read (CSV reads are allowed).
- Owned files: `notebooks/bronze/0[1-6]_*.py`, `notebooks/bronze/5[0-8]_*.py`, `notebooks/bronze/0[78]_*.py`, `notebooks/bronze/1[238]_*.py`, `scripts/demo_deploy/__main__.py`, `tests/test_bronze_read_contract.py`, `tests/test_demo_deploy_cli.py`
- Depends on: 4, 6, 7, 8 merged. Item 5 rework applies the same rule to 14–16 itself.

### Item 11 — Fix-forward: casino data fidelity + richer casino model  [added 2026-12-01]
- Why: item 3 found demo-visible gaps. The table-games generator emits `amount`, `drop_amount` and others, but not bronze 05's `bet_amount`/`win_amount`, so table money is null. Compliance `filing_status` is always null (the generator has `status`), so pending filings show 0. SAR `suspicious_activity_type`/`narrative` are never populated, so every SAR is flagged incomplete. Casino could also bind only 3 gold tables, because `tests/test_demo_deploy_{agent,model}.py` hardcode `casino.yaml` as their fixture.
- Deliverable: bronze 04/05 map the real generator columns onto the declared contract. Silver 03/06 and gold 02/04 then show real values. Decouple the two toolkit tests from `casino.yaml` (inline fixture manifest). Casino binds its dims (`gold/00`) with relationships, plus gold 02/04 if they run.
- Owned files: `notebooks/bronze/0[45]_*.py`, `notebooks/silver/0[36]_*.py`, `notebooks/gold/0[0-6]_*.py`, `scripts/demo_deploy/usecases/casino.yaml`, `tests/test_demo_deploy_agent.py`, `tests/test_demo_deploy_model.py`
- Depends on: 3, 10.

### Item 13 — Fix-forward: live failure batch 1  [added 2026-12-01]
- Live failures:
  - SBA bronze: `approval_amount` unresolved; the generator emits `loan_amount`.
  - USDA silver and DOT/FAA silver: `max() takes 1 positional argument`, because a pyspark star import shadows the builtin.
  - Retail silver: `COLUMN_ALREADY_EXISTS line_total`.
- Deliverable: fix those three, sweep all manifest notebooks for builtin shadowing, audit the SBA and retail chains against generator output, and add the guard `tests/test_notebook_python_pitfalls.py`.
- Owned files: every manifest-referenced notebook, `tests/test_notebook_python_pitfalls.py`.

### Item 14 — Local Fabric-notebook harness (Docker Spark 3.5 + Delta)  [added 2026-12-01, operator-approved]
- Why: every Spark-only bug cost a 15–25 minute F64 live cycle to find.
- Deliverable: `python -m scripts.demo_deploy local-run <id>` generates small data, then runs the manifest's bronze→silver→gold notebooks in order inside a pinned Spark 3.5 + Delta container (Fabric runtime 1.3 equivalent, Python 3.11). It uses stubbed `notebookutils`/`mssparkutils`, and `lh_bronze`/`lh_silver`/`lh_gold` as databases with each notebook's working dir set to its default lakehouse (so `Files/...` resolves). It reports the first failing cell with its traceback, plus gold row counts.
- Acceptance: it passes `financial-fraud-detection` (green live), and it reproduces retail's live `COLUMN_ALREADY_EXISTS line_total` on pre-item-13 code.
- Owned files: `scripts/demo_deploy/local_run.py`, `scripts/demo_deploy/local/**`, `scripts/demo_deploy/__main__.py` (subcommand only), `scripts/demo_deploy/README.md`, `tests/test_demo_deploy_local.py`.

### Item 9 — Docs, validation report, Demo Hub, capacity close-out
- Owned files: `docs/use-cases/*.md`, `docs/demo-resources.md` (add a "Repo use-case demos" section linking the deploy command), `validation/use_case_deploy_report.md`, `CHANGELOG.md`; plus the out-of-repo, operator-side hub source `temp/demo-apps/fabric-demo-hub/**` (gitignored, never committed)
- Depends on: 3–8
- Deliverable: AC8, AC9 and **AC11** (register every use case in the Fabric Demo Hub and redeploy it; see `src/data/demos.ts` for the card schema and `src/data/demo-catalog.json` for links). Run `validate --all` and commit its output. Scale the capacity to F16 (`az resource update --ids <capacity resource id> --set sku.name=F16`, with `MSYS_NO_PATHCONV=1` in Git Bash) and verify it reports `F16`/`Active` (AC10).

## Validation gates
- `PYTHONPATH=. python -m pytest validation/unit_tests/ tests/ -q` (the repo needs `PYTHONPATH=.`; set `FABRIC_POC_HASH_SALT` to any non-empty local value)
- `ruff check data_generation/ validation/ scripts/demo_deploy/` and `mypy data_generation/generators/ scripts/demo_deploy/`
- `python scripts/validate_notebook_metadata.py` (must stay 117/117 or more)
- `mkdocs build` (no new warnings; compare against main)
- Per deployed use case: `python -m scripts.demo_deploy validate <id>` (green row)

## Live smoke
Required, because this touches an external service. The **orchestrator** runs `deploy` + `validate` for each use case against the operator's demo tenant as the operator (`az login --tenant "$DEMO_TENANT_ID"`; values in operator memory). Budget: capacity at F64 during the run (pay-as-you-go), ≤2 concurrent pipelines, and the whole program ideally within one working day of wall clock. Lock: one deploy per workspace at a time. Reference workspaces already live from 2026-11-30 (don't modify them): "CMS Medicare Part D Demo", "CMS Medicare Part D Demo - Warehouse Gold", "FDA Drug Adverse Events Demo", and the `JS - *` Jumpstart workspaces. IDs are in operator memory `healthcare_demo_workspaces.md`.

## CI parity
CI runs Python 3.11/3.12 on `ubuntu-latest`; locally it's Python 3.13. Unit and contract tests must not import pyspark (CI unit jobs don't install it for these paths) and must not hit the network. The docs e2e job is pinned to `ubuntu-24.04` (Playwright 1.58).
- Draft PR opened at first item merge: yes

## Constants mirroring ACs
| Constant (file) | AC | Test that asserts it |
|-----------------|----|----------------------|
| `MAX_FACT_ROWS = 10_000_000` (`scripts/demo_deploy/manifest.py`) | Gotcha 7 / AC2 sizing | `tests/test_demo_deploy_manifest.py::test_record_counts_within_cap` |
| `MIN_FEWSHOTS = 3` (`scripts/demo_deploy/agent.py`) | AC5 | `tests/test_demo_deploy_agent.py::test_min_fewshots` |
| `TARGET_SKU_AT_CLOSE = "F16"` (`scripts/demo_deploy/capacity.py`) | AC10 | `tests/test_demo_deploy_capacity.py::test_close_sku` |

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed (canonical bronze file naming is decided in item 2 and recorded here)
- [x] Owned files are glob-precise. Notebook globs by number prefix: **verify there's no overlap at plan approval**, especially gold `07_`/`08_` duplicates, which belong to items 6 and 3 respectively by domain name
- [x] No other live claim overlaps the owned files (run `prp_index.py next --json` at execute time)
- [x] The live smoke is decided
- [x] A constants-mirror test is listed for each numeric AC

## Execution state
| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 1 | merged | worktree-agent-ad28949365103ac36 | sonnet | orchestrator re-run: pytest 473 passed/1 skipped; ruff clean; mypy clean (11 files); `deploy casino --dry-run` OK. ff-merge 6c96338. Snyk not run (CLI unauthenticated). Live paths unverified until Wave 2 | 2026-12-01 |
| 2 | merged | worktree-agent-acf95896691ac55fd | sonnet | orchestrator re-run after merge: pytest 625 passed / 25 xfailed / 11 xpassed / 3 errors. The 3 errors are pre-existing: `test_gx_local_integration` errors identically in the full suite at baseline 6c96338 (it skips when run alone). ruff clean. mypy shows the 73 pre-existing errors, none new. CLI spot-check of energy+media emits the canonical files. Merge a5de154 | 2026-12-01 |
| 3 | merged | worktree-agent-ac18b98cb273471bb | sonnet | Two-part names everywhere; overwrite; 6 silver bugs fixed (undefined/missing columns). Manifest uses gold 01/03/05. The placeholder TMDL is retired, replaced by a README (no references found). Orchestrator re-run: 679 passed / 6 xfailed / 3 pre-existing GX errors; metadata PASSED; md cells unchanged. Merge 1e2b8e0. Data-fidelity gaps → item 11 | 2026-12-01 |
| 4 | merged | worktree-agent-a52c29f1585399d8f | sonnet | static gates re-run by orchestrator (see item 8 row). Merge b03eeec | 2026-12-01 |
| 5 | merged | worktree-agent-a21de1540032ee4ee (rework); first pass worktree-agent-a37cc76b01cab385c rejected, branch kept unmerged | sonnet | The first pass compact-rewrote all 9 notebooks (−6,899 lines); the operator chose a rework. Rework: +1178/−720, every md cell kept (+1–3 for new domains), read-then-cast bronze, 5 latent Spark bugs fixed. Orchestrator re-run: guard+contract 105 passed; full suite 688 passed / 0 xfailed / 3 pre-existing GX errors; metadata PASSED. Merge c79cdb6 | 2026-12-01 |
| 6 | merged | worktree-agent-a1f2b57ff11503fef | sonnet | static gates re-run by orchestrator (see item 8 row). Merge 9b6b63a | 2026-12-01 |
| 7 | merged | worktree-agent-a88f85678e0c88362 | sonnet | orchestrator re-run: contract 51 passed (4 ids real-pass); full suite 633 passed / 3 pre-existing GX errors; notebook metadata PASSED; no abfss; 4 dry-runs rc=0; no out-of-ownership files. Merge 86756fc. AC2–5 await live deploy | 2026-12-01 |
| 8 | merged | worktree-agent-a5a0140114d8987d8 | sonnet | orchestrator re-run after serial merges 4→6→8: contract 73 passed / 6 xfailed (NOAA/EPA/DOI only); full suite 655 passed / 3 pre-existing GX errors; notebook metadata PASSED; all manifests dry-run OK; abfss only in out-of-scope 19_variable_library_demo. Merge bc2202a | 2026-12-01 |
| 9 | merged | 9a: worktree-agent-ad703b794bbfecb26 | sonnet | 9a (docs) MERGED 4345917: a "Deploy this demo" admonition on all 19 targets (casino's on use-cases/index.md), dead bronze links fixed, stale gold names corrected, CHANGELOG line; mkdocs shows no new warnings vs the pre-edit build; doc contracts 13 passed; no IDs. Deferred: the `docs/demo-resources.md` section (that file arrives with open PR #167). Remaining 9b: validation report, Demo Hub, F16. LIVE 16:17: **ALL 19 deployed end to end** (deploy rc=0 for each: pipeline Completed, model refresh Completed, DAX ≥1 row, report, agent). EPA/DOI/telecom deployed via worker D, and casino/retail via worker F. A duplicate worker E had collided with D on NOAA (E's EPA job was cancelled via REST). Worker F is now doing the AC1 second deploys (tribal → commercial-healthcare → pharma). 9b HUB DONE (AC11): build_catalog.py extended to `UC - *` workspaces (26→45, 289→494 items), 19 cards in a "Repo Use Cases" section (18 Ready, 1 Known gap = manufacturing OEE ~0.001 → item 17), 57 real agent questions asked (transcript in temp/use-case-demo-deployments/hub/agent_answers.md), `npm run build` OK, `rayfin up` OK. Orchestrator verification: verify_links.py shows all 19 × {report, agent, model, lh_gold, workspace} = live ids; browser (Chrome, SSO) shows the section rendering, and casino Report deep link opens casino_report rendering KPI cards + chart + table. Hub `npm test`: 193 pass / 1 fail (`main.spec.tsx` "applies late translations"; not checked against the pre-change baseline; hub is out-of-repo). AC1 second deploys: all 4 rc=0 with bronze == generated (see item 17). FINAL: `validate --all` 19/19 green on every column → `validation/use_case_deploy_report.md` (f0ac4aa, no IDs). Hub redeployed with all 19 Ready (17:02). AC10: capacity scaled to F16; ARM `az resource show` = F16 / Active / Succeeded (Resource Graph lags) | 2026-12-01 |
| 17 | merged | worktree-agent-a8f6974e5709aa7b5 | sonnet | Manufacturing redeployed live 17:00 (rc=0); the agent now answers OEE 0.933–0.937 by machine type; hub card flipped to Ready and hub redeployed 17:02 (all 19 Ready). AC1 LIVE PROOF: second deploys rc=0 for tribal, commercial-healthcare, pharma and manufacturing; bronze rows == generated rows after the rerun (5,000/5,000; 5,000 admissions/5,000; 7,000/7,000; 21,000/21,000), so no duplication (`temp/use-case-demo-deployments/ac1_check.py`). Note: commercial-healthcare generates claims+staffing files that the manifest never uploads (harmless; follow-up). Two bugs in gold/54 OEE: availability was divided by 480 planned minutes instead of observed minutes, and performance was stuck at the 0.3 floor (null stddev). Local `--rerun` PASSED; OEE mean per machine type 0.94 (was 0.001); 0–1 ratios. Merge b82f84e. DEVIATION (operator-approved): `.github/workflows/test-docs.yml` pinned to ubuntu-24.04 (6ef935b), because ubuntu-latest=26.04 breaks the Playwright 1.58 install; it was PR #168's only red check | 2026-12-01 |
| 11 | merged | worktree-agent-af46f5a727c975ea4 | sonnet | Bronze 04/05 map generator columns onto the contract (pandas simulation: table money non-null, 24 pending filings, SARs 30/30 complete). Casino binds 7 tables + 5 relationships (date→date keys, dim_date 2020–2030). Toolkit tests use an inline fixture. Orchestrator re-run: 688 passed / 3 pre-existing GX errors; ruff clean; metadata PASSED. Merge 54ea50e | 2026-12-01 |
| 16 | merged | worktree-agent-a527e908133c9c9e2 | sonnet | AC1 idempotency. The casino live redeploy failed because bronze/01 APPENDED with partitionBy onto a stale table. Bronze appends became overwrite+overwriteSchema; all overwrites carry overwriteSchema; the guard bans appends (allowlist: tribal HIPAA audit log, silver/02 SCD2 insert). Harness `--rerun` simulates a stale layout. Orchestrator re-run: 1061 passed / 3 pre-existing GX errors; ruff+mypy clean; metadata PASSED; `local-run --rerun` PASSED for casino (19 stale tables, identical gold counts) and DOJ (13). Merge 544e4f0. LIVE (2026-12-01 14:40): 13 deployed (+SBA, DOT/FAA); retail's orphaned pipeline Completed (needs redeploy for model/report/agent). Worker E: NOAA/EPA/DOI/telecom. Worker F: casino, retail, then 2nd deploys of tribal/commercial-healthcare/pharma (AC1). Results in `temp/use-case-demo-deployments/live/summary.txt` in the PRP worktree | 2026-12-01 |
| 15 | merged | worktree-agent-a89b8f99d1c8fd76c | sonnet | telecom bronze `credentials.getCurrentUser` → static audit label. Local sweep on ed5c072+47bf4a0 was 18/19 PASS; telecom now passes locally too (orchestrator re-run: gold 100/1,027/3). Merge e2e1e0f. Live: pharma deployed (8 green) | 2026-12-01 |
| 13 | merged | worktree-agent-ae94613bb8851a993 | sonnet | SBA `approval_amount`→`loan_amount`; `builtins.max` in silver 08/12/13; retail duplicate `line_total` dropped; guard `test_notebook_python_pitfalls.py` (AST shadowed-builtin check + ruff F821). Orchestrator re-run: 906 passed / 3 pre-existing GX errors; metadata PASSED. Merge ed5c072. Redeploys pending | 2026-12-01 |
| 14 | merged | worktree-agent-a939283d0da6e79ed | sonnet | `local-run`: python 3.11 + openjdk17 + pyspark 3.5.3 + delta-spark 3.2.1, `--network none`. Acceptance: financial PASSED in 40s (gold 2,000/58/31); retail reproduces the live COLUMN_ALREADY_EXISTS; SBA reproduces approval_amount, both pre-item-13. Orchestrator re-run: 915 passed / 3 pre-existing GX errors; ruff+mypy clean. Merge 47bf4a0 | 2026-12-01 |
| 12 | merged | worktree-agent-a266c3dee6abebcc1 | sonnet | Fix-forward from the live DOJ failure: gold/19 failed in OPTIMIZE with `DELTA_ZORDERING_ON_PARTITION_COLUMN fiscal_year` (bronze and silver had succeeded). 58 OPTIMIZE sites in 24 manifest notebooks now go through a notebook-local `optimize_table()` that drops partition columns and never fails the run; guard `tests/test_maintenance_contract.py`. Orchestrator re-run: 761 passed / 3 pre-existing GX errors; metadata PASSED. Merge c564ada. Live so far: financial-fraud-detection and insurance-claims-analytics deployed end to end (pipeline Completed, model Completed, DAX ≥1 row, report, agent) | 2026-12-01 |
| 10 | merged | worktree-agent-aea798ea7bf7c1e50 | sonnet | Read-then-cast added to bronze 01, 51–56 and 58; generate PYTHONPATH fixed; guard test added. Orchestrator re-run: 679 passed / 6 xfailed / 3 pre-existing GX errors; ruff and mypy clean; metadata PASSED; md cells kept (+1 each). Merge 1a8791b. Toolkit model/report/agent stages proven live on a scratch workspace: refresh Completed, DAX returns rows, report GET 200 with dataset==model, agent getDefinition round-trip | 2026-12-01 |

## Close-out checklist
- [x] AC table: each AC met or not met, with the decision for every not-met one (all 11 met; see the completion note)
- [x] CI green, with evidence (13/13 check-runs success on PR head 36b98fa)
- [x] Claim released
- [x] Worktrees removed
- [x] CHANGELOG line (added in item 9a, 4345917)
- [x] TOOL_REGISTRY entry (n/a)
- [x] Kit deploy needed? (no)
- [x] Capacity scaled to F16 and verified (AC10)

## Completion note (filled at ship)

**Shipped 2026-12-01.** PR #168 merged into `main` as merge commit `5859cd6`. Integration merges: 6c96338 (1), a5de154 (2), 86756fc (7), b03eeec (4), 9b6b63a (6), bc2202a (8), 1a8791b (10), 1e2b8e0 (3), c79cdb6 (5 rework), 54ea50e (11), c564ada (12), ed5c072 (13), 47bf4a0 (14), e2e1e0f (15), 544e4f0 (16), 4345917 (9a), b82f84e (17); validation report f0ac4aa.

**Evidence per acceptance criterion:**
- AC1: `deploy <id>` rc=0 for all 19 use cases. Second deploys of tribal, commercial-healthcare, pharma and manufacturing were rc=0 with bronze rows == generated rows (`validation/use_case_deploy_report.md` § Idempotency). Local `--rerun` over a stale layout gave identical gold counts.
- AC2–AC5: `validate --all`, 19/19 green on pipeline, gold rows, model refresh, DAX, report and agent (`validation/use_case_deploy_report.md`). Report rendering was checked visually in the browser for casino (KPI cards, chart and table all populated); the other 18 were verified through the API (GET 200, bound to the model) and their model refreshes.
- AC6: `tests/test_use_case_contracts.py` runs in the unit-test CI job; 0 xfails remain.
- AC7: `generate.py --dataset <key>` covers all 23 keys (`DATASET_OUTPUTS`); the generator unit tests pass.
- AC8: a "Deploy this demo" block on all 19 targets and the dead links fixed (4345917); mkdocs shows no new warnings compared with the pre-edit build.
- AC9: `validation/use_case_deploy_report.md` (f0ac4aa).
- AC10: ARM `az resource show` reports F16 / Active / Succeeded (2026-12-01).
- AC11: Demo Hub "Repo Use Cases" section with 19 cards, all Ready. 57 real agent questions were asked and 2–3 verified per card. `verify_links.py` matched all 19 × {report, agent, model, lh_gold, workspace} to live ids. Browser check: the section renders and the casino report deep link opens and renders.

**Deviations (all recorded in the Execution state):**
- Fix-forward items 10–17 were added mid-flight, driven by live failures and the local harness: parquet type narrowing, ZORDER on partition columns, a shadowed builtin `max`, a nonexistent `getCurrentUser`, bronze append idempotency, OEE scaling, casino data fidelity.
- Item 14 added a Docker Spark harness (`local-run`, `--rerun`). Operator-approved.
- Item 5 was reworked after its first pass compact-rewrote 9 notebooks. The operator chose to preserve the narrative.
- Bronze writes were converted from append to overwrite+overwriteSchema (AC1). The allowlisted exceptions are the tribal HIPAA audit log and the silver/02 SCD2 insert.
- `.github/workflows/test-docs.yml` is pinned to ubuntu-24.04, because ubuntu-latest=26.04 breaks the Playwright 1.58 install. Operator-approved; outside owned files.
- **Merge override:** branch protection requires 1 approving review with `enforce_admins` on. The operator explicitly authorised (2026-12-01) temporarily disabling `enforce_admins`, an admin merge, and immediate restoration. Verified before=true, during=false, after=true.

**Descoped or deferred, with follow-ups:**
- #170: illustrative notebook names in the use-case pages.
- #171: the GX test-isolation errors (pre-existing on main).
- #172: data-fidelity nits (casino gold/08 sign, unused healthcare files, non-demo bronze schema reads, ml/03–05).
- #173: the `docs/demo-resources.md` section, after #167.
- The hub's own `npm test` has 1 failing translation test, not checked against the pre-change baseline. The hub is out-of-repo, so it's tracked in the private operator notes for the hub-redesign work.
