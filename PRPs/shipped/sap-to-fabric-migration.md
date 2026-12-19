---
name: sap-to-fabric-migration
status: shipped
priority: P1
order: 1
depends_on: []
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-18
started: 2026-12-18
shipped: 2026-12-18
pr: 258
branch: feat/sap-to-fabric-migration
issues: [257]
execution: session
max_lanes: 4
---

# PRP: SAP to Fabric migration guide and a deployable SAP demo

## Goal
The repo has no SAP migration guidance. SAP shows up only as a source in passing (`docs/features/mirroring.md`, `docs/features/copy-job-cdc.md`, the manufacturing and retail pages, six matrix rows). This PRP adds tutorial 58 and an SAP section in `docs/best-practices/migration-patterns.md`, for teams moving SAP ECC, S/4HANA, BW and HANA calculation-view analytics to Fabric. The primary pattern is rebuild: extract SAP tables into a Lakehouse, rebuild the calculation-view logic as gold tables and serve them through a Direct Lake model. The secondary pattern is a Fabric semantic model with DirectQuery to SAP HANA, for the interim or for coexistence, with its limits stated. The PRP also adds `sap-sales-finance-migration`, a deployable `demo_deploy` use case built like the existing ones. It has synthetic SAP-shaped sales and finance tables, bronze/silver/gold notebooks, a gold layer that rebuilds two calculation views (revenue with currency conversion, and a GL P&L over an account hierarchy), a report whose titles state measured findings, a Data Agent and a Demo Hub card, all redeployed and measured live. The tutorial and the demo are written for the people the demos are shown to, and for anyone planning an SAP analytics migration.

## Acceptance criteria
- [x] AC1 (tutorial). `docs/tutorials/58-sap-to-fabric/README.md` exists in the format of tutorial 56. It has the "Third-party references" `!!! info` box right after the H1, copied from `docs/tutorials/56-informatica-to-fabric/README.md:26` (title and body as written there). It covers ECC, S/4HANA (the ACDOCA universal journal in place of BKPF/BSEG), BW and HANA calculation views, and makes no claim of SAP expertise.
- [x] AC2 (mapping table). The tutorial has a HANA-object-to-Fabric table with one row each for graphical calculation views, SQL-script calculation views and table functions, attribute views, analytic views, level hierarchies, parent-child hierarchies, currency conversion, unit conversion, input parameters, variables, calculated and restricted columns, and analytic privileges. Each row has columns for HANA object, Fabric target (notebook, gold table, semantic-model measure, slicer, RLS and so on), "one to one?" (yes / partly / no) and what changes. Every row marked partly or no says why in a sentence.
- [x] AC3 (two patterns). The tutorial describes the rebuild pattern step by step against the demo's own notebooks and tables. It describes DirectQuery to SAP HANA as a portal checklist (the demo tenant has no HANA system), with the limits stated on https://learn.microsoft.com/power-bi/connect-data/desktop-directquery-sap-hana: one view per report in multidimensional mode, parent-child hierarchies not visible, variables not editable in the service, no calculated columns or relationships in multidimensional mode, and non-additive measures that can go wrong in relational mode.
- [x] AC4 (extraction paths). The tutorial has a table of SAP extraction paths into Fabric (SAP HANA, SAP Table, SAP BW Open Hub and SAP BW connectors in Dataflow Gen2, pipelines and Copy job; mirroring for SAP through SAP Datasphere; the SAP ABAP add-on for Copy job; Open Mirroring partners; Datasphere Premium Outbound to ADLS Gen2 with shortcuts). Each row gives its status as checked on Microsoft Learn during this PRP and its matrix row id. Where Learn gives no status, it says so. It mentions the SAP licensing note the Learn page cites (SAP Note 3255746 on ODP), with no legal reading of its own.
- [x] AC5 (best practice). `docs/best-practices/migration-patterns.md` has a "SAP Migration Pattern" section after the SAS section and before Snowflake (`:457`, `:501` today), plus an SAP row in the method table at `:306-316`. The section links to tutorial 58 instead of repeating it. Its related reading lists the four CSA-in-a-Box best-practice pages from #257 as general migration mechanics, and says CSA-in-a-Box has no SAP page.
- [x] AC6 (generator). Dataset key `sap_erp` writes ten bronze parquet files with SAP table and field names (see Item 1). The data has at least three company codes and three sales orgs across at least three currencies, at least 24 months of billing and GL history, and at least six material groups. The top material group's share of billed revenue is 40% or less. Each sales org bills in its own currency, and a `TCURR` rate table keeps SAP's inverted `GDATU` date. Seeded runs are deterministic. Every company, customer, plant and person name is invented, and `tests/test_demo_deploy_fictional_names.py` passes with no new `ALLOWED_TERMS` entry.
- [x] AC7 (gold correctness). `gold_sap_sales_revenue` converts each billing item to the target currency at the `TCURR` rate (type `M`) in force on its billing date. A unit test checks this against hand-computed values on a fixture that spans a rate change. `gold_sap_gl_pnl` rolls GL line items up the account hierarchy with the debit/credit sign (`SHKZG`), and a test shows every level's total equals the `BSEG` total for each company code and period. The target currency and rate type are notebook parameters, mirroring HANA input parameters.
- [x] AC8 (local demo). `FABRIC_POC_HASH_SALT=local python -m scripts.demo_deploy local-run sap-sales-finance-migration` passes. The report has three or four pages, and every page title in `validation/report_titles/sap-sales-finance-migration.md` states a finding with its value, measured on the local-run output. The Data Agent has at least four fewshots.
- [x] AC9 (use-case page). `docs/use-cases/sap-sales-finance-migration.md` has at least 5,000 words, carries the third-party box, and names only gold tables that exist. The count in `tests/test_documentation_contracts.py:17` moves from 18 to 19.
- [x] AC10 (matrix). `docs/validation/fabric-capability-coverage.yaml` has a row for every SAP path in AC4 and for DirectQuery to SAP HANA. The six existing SAP rows (Context manifest) are re-checked. Each new or changed row has `verified_on` set to the date checked and the Learn URL that states its status. Rows whose status Learn leaves open are `unconfirmed` with action `blocked`. `tests/test_fabric_capability_coverage.py` passes.
- [x] AC11 (live). The use case deploys on the demo capacity, `validate` passes, `report_export --apply` gives clean pages (no empty visual, no clipped slicer, every title still true on live data), and the Data Agent answers the hub question correctly. The Demo Hub card is in `demo-hub/src/data/demos.ts` and in the operator's private hub copy, which is published. The capacity ends `Paused`.
- [x] AC12 (prose). `python ~/.claude/skills/human-voice/scripts/ai_tells.py <file>` reports nothing to fix on the tutorial, the SAP section and the use-case page. The fixed third-party box text is the only exception.

## Clarifications (decided)
| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Target patterns (#257) | rebuild only / DirectQuery only / both | Both, rebuild first; DirectQuery to HANA is the interim or coexistence pattern (operator, 2026-12-18, in #257) |
| 2 | Demo form (#257) | docs only / portal walkthrough / deployable use case | Deployable `demo_deploy` use case like the existing ones, redeployed and measured live (operator, in #257) |
| 3 | Where the docs go | tutorial 58 + section in migration-patterns.md / tutorial 58 + new best-practice page / tutorial only | Tutorial 58 + section (operator, 2026-12-18) |
| 4 | Gold scope | sales calc view only / sales + GL hierarchy / + billing-to-cash | Sales view with currency conversion + GL P&L over an account hierarchy (operator, 2026-12-18) |
| 5 | Live run | hands-off as on 12-17 / stop before capacity resume / local only | Hands-off as on 2026-12-17: resume capacity, deploy, live-check, publish the private hub, pause. The operator runs only the merge script and any login prompt (operator, 2026-12-18) |
| 6 | Priority and mode | P1 session / P2 session / P1 orchestrated | P1, session, `max_lanes: 4` (operator, 2026-12-18) |
| 7 | Tutorial number and slug | (default) | `58-sap-to-fabric`, the next free number |
| 8 | Use-case id, dataset key, notebook number | (default) | `sap-sales-finance-migration`, key `sap_erp`, notebooks `91_*` (90 is the highest number in use; 91 is free in all three layers) |
| 9 | SAP table shapes | (default) | ECC shapes (`VBAK`, `VBAP`, `VBRK`, `VBRP`, `MARA`, `KNA1`, `BKPF`, `BSEG`, `TCURR`) as #257 lists them. The tutorial explains `ACDOCA` for S/4HANA. |
| 10 | Review | (default) | `none`. Nothing here is hard to reverse, and the live check is the gate. |

### Out of scope
- A HANA system, a live DirectQuery connection, or any SAP connector run against a real SAP system. The demo tenant has none.
- Build-your-own Azure patterns (ADF SAP CDC, Synapse). These belong in CSA-in-a-Box.
- A capability-refresh demo group for SAP connectors. Matrix rows that would need one use `no-demo-by-design` or `blocked`.

## Context manifest (curated codebase intelligence)

### Files that matter
- `scripts/demo_deploy/usecases/_schema.yaml`: manifest keys, enforced strictly by `scripts/demo_deploy/manifest.py`.
- `scripts/demo_deploy/usecases/retail-demand-forecasting.yaml` and `manufacturing-predictive-maintenance.yaml`: the closest models (one generator key, one notebook per layer, a 4-page report with slicers at grid height 2).
- `scripts/demo_deploy/__main__.py:57-68`: generator command line; passes `--days` when the manifest sets `history_days`.
- `data_generation/generate.py:82-106` (`--days`, `--dataset`, `--records`) and `:315-336` (key lookup in `BUILDERS`).
- `data_generation/generators/dataset_catalog.py`: `DATASET_STEMS` (`:19`), `DEFAULT_COUNTS` (`:119`), `DATASET_OUTPUTS` (`:166`, derived).
- `data_generation/generators/dataset_builders.py:51-64` (`build_retail`, several frames from one generator) and `BUILDERS` (`:403-417`).
- `data_generation/generators/base_generator.py`: `BaseGenerator` (seed, start/end date, `generate_record`, `generate`) and `hash_value` (HMAC with `FABRIC_POC_HASH_SALT`; raises with no salt).
- `notebooks/bronze/53_retail_pos.py`, `notebooks/gold/53_retail_demand_forecast.py:139-142`: the notebook shape and Delta write.
- `scripts/demo_deploy/agent.py:14` (`MIN_FEWSHOTS = 3`), `tests/test_demo_deploy_manifest.py:89-92` (demo-pack manifests need 4).
- `demo-hub/src/data/demos.ts:1017-1040` (retail card) and `:1755-1758` (hand-kept list of `uc-*` cards in the use-cases group).
- `validation/report_titles/README.md` and `validation/report_titles/retail-demand-forecasting.md`: the evidence format.
- `docs/use-cases/retail-demand-forecasting.md`, `docs/use-cases/index.md:175`: use-case page and card.
- `docs/tutorials/56-informatica-to-fabric/README.md`: tutorial format (emoji H1 line 1, breadcrumb line 2, status line 3, badges 5-12, third-party box line 26).
- `docs/best-practices/migration-patterns.md:38` (box with the correct title), `:306-316` (method table), `:457` (SAS section), `:501` (Snowflake section).
- `docs/validation/fabric-capability-coverage.yaml` and `tests/test_fabric_capability_coverage.py:48-68` (required keys), `:216-241` (action rules), `:335-375` (paths), `:410` (ownership mentions).
- Existing SAP matrix rows: `dm-copyjob-cdc-sap-datasphere` (`:1032`), `dm-copyjob-auto-partitioning` (`:1192`), `dm-mirror-sap-datasphere` (`:2373`), `intel-eventstream-sources-kafka-cloud-streams` (`:6232`), `intel-eventstream-source-sap-datasphere` (`:8492`), `dm-copyjob-sap-abap-addon` (`:13730`, added 2026-12-17 for #235).
- Existing SAP prose to link, not repeat: `docs/features/mirroring.md:386-395,643-670`, `docs/features/copy-job-cdc.md:383,456`, `docs/features/vnet-data-gateway.md:293` (HANA port 30015), `docs/tutorials/23-shir-data-gateways/README.md:375-385`.
- `mkdocs.yml:543-547` (tutorial nav, 56 and 57) and `:693-730` (use-case nav); `docs/tutorials/index.md:450-456` (tutorial card) and `:5` (says "55 hands-on guides", stale).

### Patterns to match
- Builder that returns several bronze frames: `data_generation/generators/dataset_builders.py:51-64`.
- Use-case contract entry: `tests/test_use_case_contracts.py:165-171` (`_uc(id, keys, bronze, silver, gold)`); count assertion `:553-555`.
- Bronze/silver/gold notebook: `notebooks/{bronze,silver,gold}/53_retail_*.py`. `# Databricks notebook source` header, `# MAGIC` markdown cells, `# COMMAND ----------` separators, `SOURCE_PATH = "Files/output/bronze_....parquet"`, `lh_bronze.<table>` targets, `.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(...)`.
- Report block: `scripts/demo_deploy/usecases/retail-demand-forecasting.yaml` (pages, grids, `{type: slicer, ..., grid: [x, y, w, 2]}`).
- Live smoke: `PRPs/shipped/demo-data-depth-and-maps.md:301-313`.
- Third-party box: `docs/tutorials/56-informatica-to-fabric/README.md:26` (do not copy `migration-patterns.md:1370`, which has the wrong dash).

### Conventions
- Table names `[layer]_[domain]_...`: `bronze_sap_vbak`, `silver_sap_billing_item`, `gold_sap_sales_revenue`.
- SAP table and field names are product schema and stay as SAP spells them (`VBELN`, `MATKL`, `VKORG`, `HKONT`). Bronze keeps them uppercase as extracted. Silver renames to snake_case with the SAP name noted in a comment or column description, which is the mapping a migration team does.
- Commits follow Conventional Commits. CHANGELOG gets one line under `## [Unreleased]` / `### Added`, in the last commit.
- Every notebook has a `# MAGIC ## Related Docs` heading that links to docs that exist (`tests/test_documentation_contracts.py:90-117`). Until tutorial 58 merges, point it at `docs/best-practices/migration-patterns.md`. Item 6 adds the tutorial link.
- Prose follows `~/.claude/rules/human-voice.md`: no em dashes in body text, plain words, no promotional framing. The fixed third-party box is the one exception.
- English only. Fabric-only targets.

### Gotchas
- `tests/test_documentation_contracts.py:13-20` counts use-case pages (18 now), and each needs at least 5,000 words. `:68-86` fails if a page names a gold table that no notebook or manifest has.
- `tests/test_use_case_contracts.py` is a hand-kept table. Add the SAP entry and move `:553-555` from 19 to 20.
- `tests/test_demo_deploy_fictional_names.py` scans `data_generation`, `notebooks`, `scripts/demo_deploy`, `demo-hub/src`, `docs` and `validation`, and checks Tier-2 words against generator constants. Invented names only. An SAP table name is not on its list, and a real company name in a sample customer list fails it.
- `TCURR.GDATU` is stored inverted (`99999999 - YYYYMMDD` as a string), and `UKURS` can be negative for indirect quotation. Generate both the way SAP stores them, and convert in silver. This is the kind of detail the tutorial's "what changes" column is for. A wrong conversion here gives plausible but wrong gold numbers, so AC7's test is load-bearing.
- `BSEG.SHKZG` is `S` (debit) or `H` (credit). P&L sign handling has to follow it, or revenue and expense totals flip.
- Raw `ZORDER BY` is forbidden in manifest notebooks (`tests/test_maintenance_contract.py:38`). Use `optimize_table`.
- `manifest.py:692-730` rejects table, notebook-stem or upload-target collisions in a workspace.
- `MAX_FACT_ROWS` is 10,000,000 (`tests/test_demo_deploy_manifest.py:41`). Size the demo well under it: about 40,000 billing items and about 120,000 GL lines for 24 months is plenty.
- Profile the local-run gold tables before writing the `report:` block. Reports written from code alone came out thin in #236.
- `key_influencers` shows a placeholder image when it finds nothing. Only use it if the data has a real driver, and check it on the live render.
- A finding title stays neutral where the leader is within about 5% of the runner-up (`validation/report_titles/README.md:9-11`).
- Live deploys run on system `python` (has `pyodbc`), not `uv run`. In Git Bash, export `MSYS_NO_PATHCONV=1 MSYS2_ENV_CONV_EXCL='*'` before capacity calls, and do not run `prp_index.py` in that same shell.
- The Data Agent is asked through its MCP endpoint `/v1/mcp/workspaces/{ws}/dataagents/{id}/agent`. The Assistants API returns 410.
- The `implementer` agent works in its own worktree and cannot see gitignored `temp/`. Nothing in Items 1-5 needs `temp/`.
- In the private hub copy, build with `npx tsc -b && npx vite build`, because `npm run build` runs `rayfin env`.

### External references
- Extract SAP data to Microsoft Fabric: https://learn.microsoft.com/azure/sap/workloads/extract-sap-data (updated 2026-11-29). It lists the SAP HANA, SAP Table, SAP BW and BW Open Hub paths, Datasphere Premium Outbound with shortcuts, Open Mirroring partners, and SAP Note 3255746. On 2026-12-18 it labelled none of these GA or preview.
- Connector overview: https://learn.microsoft.com/fabric/data-factory/connector-overview (updated 2026-11-25). SAP HANA is a source for Dataflow Gen2, pipeline and Copy job. SAP Table and SAP BW Open Hub are sources for pipeline and Copy job. SAP BW Application/Message Server is a source for Dataflow Gen2. No rows for Datasphere, HANA Cloud or ODP.
- Mirroring overview: https://learn.microsoft.com/fabric/mirroring/overview (updated 2026-12-02). Row "SAP" with an SAP Datasphere tutorial, and no preview marker.
- DirectQuery to SAP HANA: https://learn.microsoft.com/power-bi/connect-data/desktop-directquery-sap-hana (updated 2025-11-11). Multidimensional versus relational behaviour, variables, hierarchies, unsupported objects.
- Fabric release plan for status checks: https://learn.microsoft.com/fabric/release-plan/data-factory
- CSA-in-a-Box related reading (general mechanics, no SAP page): https://fgarofalo56.github.io/csa-inabox/migrations/aws-to-azure/best-practices/, https://fgarofalo56.github.io/csa-inabox/migrations/oracle-to-azure/best-practices/, https://fgarofalo56.github.io/csa-inabox/migrations/db2-to-azure-sql/best-practices/, https://fgarofalo56.github.io/csa-inabox/migrations/gcp-to-azure/best-practices/

## Implementation blueprint

Merge order: Items 1, 4 and 5 run in parallel from the start. Item 2 starts once Item 1 merges. Item 3 can be written alongside Item 2, but it merges after Item 2 because its doc contract checks gold tables that Item 2 creates. Item 6 is the orchestrator's integration and live run.

### Item 1: `sap_erp` generator and dataset registration [P]
- Deliverable: package `data_generation/generators/sap/` with a `SapErpGenerator` (inherits `BaseGenerator`) and a `build_sap_erp` builder that returns ten frames:
  - `bronze_sap_t001` (company codes: `BUKRS`, `BUTXT`, `WAERS`, `LAND1`; at least three, in at least three currencies, for example USD, EUR and GBP)
  - `bronze_sap_tvko` (sales orgs: `VKORG`, `VTEXT`, `BUKRS`)
  - `bronze_sap_mara` (`MATNR` as 18-character zero-padded strings, `MTART`, `MATKL`, `MEINS`, `MAKTX`; at least six material groups)
  - `bronze_sap_kna1` (`KUNNR` 10-character zero-padded, `NAME1` invented, `LAND1`, `ORT01`)
  - `bronze_sap_vbak` and `bronze_sap_vbap` (order header and items: `VBELN`, `AUDAT`, `VKORG`, `VTWEG`, `SPART`, `KUNNR`, `NETWR`, `WAERK`; `POSNR`, `MATNR`, `KWMENG`, `NETWR`)
  - `bronze_sap_vbrk` and `bronze_sap_vbrp` (billing header and items: `VBELN`, `FKART`, `FKDAT`, `VKORG`, `KUNAG`, `NETWR`, `WAERK`; `POSNR`, `MATNR`, `FKIMG`, `NETWR`, `AUBEL`, `AUPOS`), billing 0 to 30 days after the order
  - `bronze_sap_bkpf` and `bronze_sap_bseg` (GL header and lines: `BUKRS`, `BELNR`, `GJAHR`, `BLART`, `BUDAT`, `WAERS`; `BUZEI`, `HKONT`, `SHKZG`, `DMBTR`, `WRBTR`). Revenue postings line up with billing. Cost-of-sales and operating-expense postings make a believable margin, and every document balances to zero.
  - `bronze_sap_tcurr` (`KURST` = `M`, `FCURR`, `TCURR`, inverted `GDATU`, `UKURS`, `FFACT`, `TFACT`), monthly rates with real movement
  - `bronze_sap_gl_hierarchy` (a financial-statement-version style tree: `node_id`, `parent_node_id`, `node_text`, `HKONT` on the leaves, three levels such as P&L > Gross margin > Revenue)

  Add the stems to `DATASET_STEMS`, a default count to `DEFAULT_COUNTS`, and the builder to `BUILDERS`.
- Owned files (may edit): `data_generation/generators/sap/__init__.py`, `data_generation/generators/sap/erp_generator.py`, `data_generation/generators/dataset_catalog.py`, `data_generation/generators/dataset_builders.py`, `validation/unit_tests/sap/__init__.py`, `validation/unit_tests/sap/test_sap_erp_generator.py`
- Must NOT touch: any notebook, manifest or test outside `validation/unit_tests/sap/`.
- Depends on: none
- Acceptance criteria: AC6. Tests cover the ten frames and their columns, seed determinism, the spread targets, `GDATU` inversion, `VBRP.AUBEL` matching a `VBAK` order, every `BKPF` document balancing, and every `HKONT` in `BSEG` having a hierarchy leaf. `uv run pytest validation/unit_tests/sap -q`, ruff and mypy on the package are clean. `python data_generation/generate.py --dataset sap_erp --records 2000 --days 730 --output temp/sap_probe` writes ten files.
- Pattern references: `data_generation/generators/dataset_builders.py:51-64`, `data_generation/generators/retail/sales_generator.py`, `data_generation/generators/base_generator.py`.

### Item 2: notebooks, manifest, report and evidence
- Deliverable:
  - `notebooks/bronze/91_sap_erp_extract.py` loads the ten parquet files as-is into `lh_bronze.bronze_sap_*`, keeping SAP names and adding load metadata.
  - `notebooks/silver/91_sap_erp_conformed.py` builds `silver_sap_billing_item` (VBRK+VBRP+MARA+TVKO, typed dates, snake_case names), `silver_sap_order_item`, `silver_sap_gl_line` (BKPF+BSEG with a signed amount from `SHKZG`) and `silver_sap_fx_rate` (`GDATU` turned back into a valid-from date, indirect quotes resolved, and valid-to derived).
  - `notebooks/gold/91_sap_calc_views.py` has a parameter cell with `TARGET_CURRENCY = "USD"` and `RATE_TYPE = "M"`. It builds `gold_sap_sales_revenue` (month x sales org x company code x material group x customer country: billed net in document currency and in target currency, ordered net in target currency, quantity, billing documents) and `gold_sap_gl_pnl` (month x company code x hierarchy level 1/2/3 x account: signed amount in local and target currency).
  - `scripts/demo_deploy/usecases/sap-sales-finance-migration.yaml` with generator `sap_erp`, `history_days` of at least 730, uploads, measures, relationships, `dax_smoke`, an agent with at least four fewshots, `hub`, `governance` and a 3-4 page `report:` block (for example: revenue by sales org and material group; currency effect, document versus target currency over time; P&L by hierarchy as a matrix with drill-down; order intake versus billing). Titles are written from profiled local-run data.
  - `validation/report_titles/sap-sales-finance-migration.md` with each title's query and measured local value.
  - The `_uc(...)` entry in `tests/test_use_case_contracts.py`, with the count moved to 20.
- Owned files (may edit): `notebooks/bronze/91_sap_erp_extract.py`, `notebooks/silver/91_sap_erp_conformed.py`, `notebooks/gold/91_sap_calc_views.py`, `scripts/demo_deploy/usecases/sap-sales-finance-migration.yaml`, `validation/report_titles/sap-sales-finance-migration.md`, `tests/test_use_case_contracts.py`, `validation/unit_tests/sap/test_sap_calc_views.py`
- Must NOT touch: the generator package (send a fix back to Item 1's lane or raise it with the orchestrator), `demos.ts`, docs, `mkdocs.yml`.
- Depends on: Item 1
- Acceptance criteria: AC7 and AC8. `test_sap_calc_views.py` checks the conversion and roll-up logic. Factor the pure transformation logic so pandas or local Spark can test it, and keep the notebooks importable the way the other notebooks are. `local-run` passes and its measured values are in the Evidence column. All `tests/test_demo_deploy_*.py` and `tests/test_use_case_contracts.py` pass.
- Pattern references: `notebooks/{bronze,silver,gold}/53_retail_*.py`, `scripts/demo_deploy/usecases/retail-demand-forecasting.yaml`, `validation/report_titles/retail-demand-forecasting.md`, `tests/test_use_case_contracts.py:165-171`.

### Item 3: use-case page [P with Item 2; merges after Item 2]
- Deliverable: `docs/use-cases/sap-sales-finance-migration.md`, at least 5,000 words, in the format of `docs/use-cases/retail-demand-forecasting.md`, with the third-party box after the H1. It covers the business problem, the data model (SAP tables to silver to gold, table by table), the two rebuilt calculation views and how each HANA construct maps (input parameters to the parameter cell, the currency-conversion node to `silver_sap_fx_rate` plus the join, the hierarchy to level columns and a matrix drill-down), the report pages, the Data Agent questions and how to deploy. Use the gold table and column names fixed in Item 2. The card in `docs/use-cases/index.md`. The count in `tests/test_documentation_contracts.py:17` moves to 19.
- Owned files (may edit): `docs/use-cases/sap-sales-finance-migration.md`, `docs/use-cases/index.md`, `tests/test_documentation_contracts.py`
- Must NOT touch: `mkdocs.yml` (Item 6), notebooks, manifest.
- Depends on: Item 2 for merge (gold table names exist); writing can start with Item 2.
- Acceptance criteria: AC9 and AC12. `uv run pytest tests/test_documentation_contracts.py --noconftest -q` passes once rebased on Item 2.
- Pattern references: `docs/use-cases/retail-demand-forecasting.md`, `docs/use-cases/index.md:175`.

### Item 4: tutorial 58 and the SAP section in migration-patterns [P]
- Deliverable: `docs/tutorials/58-sap-to-fabric/README.md` per AC1-AC4. Suggested parts: what moves and what does not; assessment (inventory of calculation views, BW queries, extractors and reports, with a sizing checklist); the extraction-path table; the HANA-object mapping table; the rebuild walkthrough against the demo (link `docs/use-cases/sap-sales-finance-migration.md` and the `91_*` notebooks by path); DirectQuery to HANA as an interim pattern (gateway, portal checklist, limits); validation and cutover (reconcile gold to the SAP source, which covers currency, sign and hierarchy, then run in parallel and cut over by report); related reading. Also the "SAP Migration Pattern" section and the method-table row in `docs/best-practices/migration-patterns.md` (AC5).
- Owned files (may edit): `docs/tutorials/58-sap-to-fabric/README.md`, `docs/best-practices/migration-patterns.md`
- Must NOT touch: `mkdocs.yml`, `docs/tutorials/index.md` (Item 6), feature pages (link to them, do not edit them).
- Depends on: none. Item 5's row ids can be filled in by Item 6 if Item 5 has not merged.
- Acceptance criteria: AC1-AC5 and AC12. `uv run mkdocs build` passes with no new warning from these files.
- Pattern references: `docs/tutorials/56-informatica-to-fabric/README.md`, `docs/best-practices/migration-patterns.md:318-376` (Oracle section shape), `:457-500` (SAS).

### Item 5: coverage-matrix rows for SAP paths [P]
- Deliverable: check each SAP path in AC4, and DirectQuery to SAP HANA, on Microsoft Learn and the Fabric release plan. Add or update rows in `docs/validation/fabric-capability-coverage.yaml`, re-check the six existing SAP rows, and record every change in `docs/validation/fabric-capability-audit.md`. Set `use_case` to `docs/use-cases/sap-sales-finance-migration.md` only once Item 3 has merged; before that use the `new:` prefix the schema allows. Use `no-demo-by-design` with a reason where no demo group applies. Put the row ids and statuses in the Evidence column for Item 4.
- Owned files (may edit): `docs/validation/fabric-capability-coverage.yaml`, `docs/validation/fabric-capability-audit.md`, `docs/validation/fabric-capability-ownership.md`
- Must NOT touch: feature pages, `docs/features/whats-new.md` (open a follow-up issue if a status there is now wrong).
- Depends on: none
- Acceptance criteria: AC10. `uv run pytest tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --noconftest -q` passes.
- Pattern references: row `dm-copyjob-sap-abap-addon` (`fabric-capability-coverage.yaml:13730`) and the 2026-12-17 audit entries for #235.

### Item 6: integration, hub card and live run (orchestrator)
- Deliverable: nav entries (`mkdocs.yml` tutorial 58 after `:543-547`, use case in `:693-730`), the tutorial card in `docs/tutorials/index.md` plus a recount of the stale "55" at `:5`, the notebooks' `Related Docs` link to tutorial 58, the hub card in `demo-hub/src/data/demos.ts` (card plus the `:1755-1758` group list, guide URL `.../use-cases/sap-sales-finance-migration/`), the matrix ids in tutorial 58 if Item 4 left placeholders, one CHANGELOG line, then the Live smoke below, then the measured values in `validation/report_titles/sap-sales-finance-migration.md` and the hub answer.
- Owned files (may edit): `mkdocs.yml`, `docs/tutorials/index.md`, `demo-hub/src/data/demos.ts`, `CHANGELOG.md`, `validation/report_titles/sap-sales-finance-migration.md`, `scripts/demo_deploy/usecases/sap-sales-finance-migration.yaml` (titles only, after live measurement), `docs/tutorials/58-sap-to-fabric/README.md` (row ids only), `notebooks/{bronze,silver,gold}/91_*.py` (Related Docs cell only), this PRP file
- Must NOT touch: generator logic, gold logic (send fixes back to a lane).
- Depends on: Items 1-5
- Acceptance criteria: AC11, plus every validation gate green on the integrated branch.
- Pattern references: Item 6 and Live smoke in `PRPs/shipped/demo-data-depth-and-maps.md`.

## Owned files (all items)
- `data_generation/generators/sap/__init__.py`
- `data_generation/generators/sap/erp_generator.py`
- `data_generation/generators/dataset_catalog.py`
- `data_generation/generators/dataset_builders.py`
- `validation/unit_tests/sap/__init__.py`
- `validation/unit_tests/sap/test_sap_erp_generator.py`
- `validation/unit_tests/sap/test_sap_calc_views.py`
- `notebooks/bronze/91_sap_erp_extract.py`
- `notebooks/silver/91_sap_erp_conformed.py`
- `notebooks/gold/91_sap_calc_views.py`
- `scripts/demo_deploy/usecases/sap-sales-finance-migration.yaml`
- `validation/report_titles/sap-sales-finance-migration.md`
- `tests/test_use_case_contracts.py`
- `tests/test_documentation_contracts.py`
- `docs/use-cases/sap-sales-finance-migration.md`
- `docs/use-cases/index.md`
- `docs/tutorials/58-sap-to-fabric/README.md`
- `docs/best-practices/migration-patterns.md`
- `docs/validation/fabric-capability-coverage.yaml`
- `docs/validation/fabric-capability-audit.md`
- `docs/validation/fabric-capability-ownership.md`
- `mkdocs.yml`
- `docs/tutorials/index.md`
- `demo-hub/src/data/demos.ts`
- `CHANGELOG.md`

## Live smoke
Required, for Item 6. The operator approved the same hands-off terms as on 2026-12-17 (Clarification 5). Batch any question before resuming, because the capacity bills while it waits.

1. Source `temp/use-case-demo-deployments/demo_env.sh` (sets tenant, capacity and salt without printing them). Read the capacity state and SKU with `capacity.get`, then resume it. Leave the SKU alone unless a pipeline cannot run, and record any change.
2. `PYTHONPATH=. python -m scripts.demo_deploy deploy sap-sales-finance-migration` on system `python`, not `--report-only`.
3. `python -m scripts.demo_deploy validate sap-sales-finance-migration`. Measure the AC6 spread targets and the AC7 reconciliation (GL hierarchy totals equal `BSEG` totals per company code) on the live gold tables, and record them.
4. Re-run every query in `validation/report_titles/sap-sales-finance-migration.md` against live gold. Fix any title the live data does not support and redeploy with `--report-only`.
5. `python -m scripts.demo_deploy.report_export sap-sales-finance-migration --apply`, then review every page: no empty visual, slicers not clipped, matrix drill-down works, titles true.
6. Ask the Data Agent the hub question from `demos.ts` through the MCP endpoint, plus two of its fewshot questions. Record the answers and read them in full.
7. Add the card to the operator's private hub copy (`temp/demo-apps/fabric-demo-hub`), build it with `npx tsc -b && npx vite build`, and publish with `npx rayfin up --workspace-id <hub ws> --yes`. If it asks for `npx rayfin login`, ask the operator for that one step. Check the card in a browser.
8. Suspend the capacity through the ARM `suspend` action and confirm `Paused`.

If a deploy fails partway, keep the capacity running only while the fix is in progress. There is no per-use-case teardown command (`hub down` deletes every state-recorded workspace of a prefix, so do not use it here). Rollback means deleting the one new workspace through the Fabric REST API after asking the operator. No existing demo is touched.

## Validation gates
- `powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast`
- `uv run pytest validation/unit_tests/sap -q` (with `FABRIC_POC_HASH_SALT` set to any local value)
- `uv run pytest validation/unit_tests -q` (same salt)
- `python -m pytest tests/test_demo_deploy_*.py --noconftest -q`
- `uv run pytest tests/test_use_case_contracts.py tests/test_documentation_contracts.py tests/test_maintenance_contract.py --noconftest -q`
- `uv run pytest tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --noconftest -q`
- `uv run ruff check data_generation/ validation/ scripts/demo_deploy/ notebooks/ --config pyproject.toml`
- `uv run ruff format --check data_generation/ validation/ scripts/demo_deploy/`
- `uv run mypy --python-version 3.11 data_generation/generators/ --ignore-missing-imports --namespace-packages --explicit-package-bases`
- `uv run mkdocs build`
- `FABRIC_POC_HASH_SALT=local python -m scripts.demo_deploy local-run sap-sales-finance-migration` (needs Docker)
- `python ~/.claude/skills/human-voice/scripts/ai_tells.py docs/tutorials/58-sap-to-fabric/README.md` (and the use-case page)
- Snyk code scan on the new Python files.
- Live: Live smoke steps 3-6.

**CI parity.** `run-tests.yml` runs the `test_demo_deploy_*` glob, `validation/unit_tests`, ruff and mypy. The capability tests and doc contracts run explicitly in CI. `local-run` and the live steps do not run in CI, so their output goes in the Evidence column.

**Constants mirrored by hand.** Material groups, sales orgs, company codes, currencies and hierarchy node ids appear in the generator and may be repeated in the manifest's slicers, the agent's fewshots, the use-case page and the tutorial. The lane that changes one tells the orchestrator, who checks the rest before the live run.

## Close-out checklist
- [x] Capacity state `Paused` confirmed
- [x] PR closes #257
- [x] Completion note lists each SAP path's status as checked, with the date
- [ ] Private hub published and checked in a browser (published 2026-12-18; not viewed: sign-in needs the operator's demo-tenant account)
- [x] Follow-up issue for anything descoped, and for any `whats-new.md` status found wrong

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed

### Deltas agreed during execution (2026-12-18)
- Item 1 writes twelve bronze files, not ten. The PRP lists twelve tables (t001, tvko, mara, kna1, vbak, vbap, vbrk, vbrp, bkpf, bseg, tcurr, gl_hierarchy), so AC6's "ten" is read as twelve.
- Merge order is 1, 5, 2, 3, 4. Item 4 links the use-case page and the `91_*` notebooks, so it merges after Items 2 and 3 to keep every push green.
- The orchestrator checked SAP statuses once (the Learn MCP server was down, so a fetch agent read the pages) and handed them to Items 4 and 5 with pre-assigned row ids. Rule: a stage counts only where a Learn page states it. A missing "(preview)" marker is not read as GA. Existing rows keep their recorded stage unless something contradicts it.
- Item 6 also aligned the use-case page's Data Agent questions with the manifest fewshots (orchestrator integration fix).
- Item 6 changed one visual spec in the manifest, beyond "titles only" (operator, 2026-12-18): the P&L matrix rows start at `level2_text` and the company columns are gone, because the live page opened collapsed to one row with columns running past the edge.
- The first live deploy failed at the model step because the first SQL endpoint sync missed `gold_sap_sales_revenue`; a later sync returned all three tables and the redeploy passed. The retry fix is outside this PRP's files and is follow-up #259 (operator, 2026-12-18).
- Item 5 writes `use_case` on new rows with the `new:` prefix. Item 6 points them at `docs/use-cases/sap-sales-finance-migration.md` after Item 3 merges, so Item 6 gains `docs/validation/fabric-capability-coverage.yaml` (`use_case` fields only).

## Execution state

| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 1 | merged | worktree-agent-a31cdc1387f8666d5 | sonnet | cb93c1f merged 70c40bc; sap tests 14 passed, unit_tests 1585 passed, ruff clean; mypy 3.11 not runnable locally (numpy 2.5.2 stubs), CI gate. Probe: top group ZPUMPS 27%, 25 months, 39,271 VBRP, 125,034 BSEG | 2026-12-18 |
| 2 | merged | worktree-agent-ae5d832f90ece3d87 | sonnet | f711eb5 merged fced732; sap tests 25 passed, demo_deploy 561, contracts 280; local-run PASSED (count 40000: top group ZPUMPS 26.97%, P&L recon max diff 0.00 at L1-3, FX effect -4.45M USD, op profit 69.2M on 404.8M) | 2026-12-18 |
| 3 | merged | worktree-agent-a4763d9b86f389913 | sonnet | e17ca12 merged 453d5db; 7,243 words, ai_tells clean, doc contracts 23/24 (only gold-table check, needs Item 2); agent questions to reconcile with Item 2 fewshots | 2026-12-18 |
| 4 | merged | worktree-agent-a5bbaf99229a79972 | sonnet | b1b0113 merged 6844d6b; lane: doc contracts 194 passed, ai_tells clean, mkdocs warns only on use-case link (merges after 3) | 2026-12-18 |
| 5 | merged | worktree-agent-aded09888cfd73b5f | sonnet | 5e8cc93 merged 552c6cb; capability tests 276 passed on branch, 300 passed after merge; 587 rows (8 new: 3 ga, 5 unconfirmed/blocked) | 2026-12-18 |
| 6 | merged | feat/sap-to-fabric-migration | opus | Integration in 0bdd22b. 18:34 failure was an SQL endpoint sync race (re-sync: all 3 tables Success, 14 cols), follow-up #259. Capacity resumed 20:56 EST (F8), redeploy passed; validate all OK (1,304 gold rows). Live = local on every title query; AC6 4/4/4/25 months/7 groups, top 26.97%; AC7 L1/L2/L3 100/200/600 cells, 0 unmatched, max diff ~1e-8. Agent (MCP) 3/3 correct. P&L matrix fixed (level2 rows, no columns), --report-only redeploy, 4 pages reviewed clean. Hub card in demos.ts + private hub (local bee5157), rayfin up exit 0; NOT viewed in browser (sign-in needs operator's demo-tenant account). Capacity Paused 21:48 EST (F8). Evidence in validation/report_titles | 2026-12-18 |

## Completion note (filled at ship)

Shipped 2026-12-18 in PR #258 (closes #257). Item merges: 70c40bc (1, generator), 552c6cb (5, matrix rows), fced732 (2, notebooks, manifest, report), 453d5db (3, use-case page), 6844d6b (4, tutorial 58 and the SAP migration pattern). Integration and live run: 0bdd22b, aebd97b, plus the example-catalog entry for the hub card.

Acceptance evidence: AC1-AC5 in `docs/tutorials/58-sap-to-fabric/README.md` (third-party box at :26, ACDOCA at :65, mapping table from :122, DirectQuery limits at :213-218, extraction table at :96-108 with matrix row ids, SAP Note 3255746 at :112) and `docs/best-practices/migration-patterns.md` (method row :314, section :502 between SAS :458 and Snowflake :540, CSA-in-a-Box note :533). AC6-AC7: `validation/unit_tests/sap` plus the fictional-names test, 40 passed, with spread and reconciliation re-measured live. AC8: Item 2 local-run, 4 report pages, 5 fewshots. AC9: 7,279 words, contract count 19. AC10: capability coverage and doc contracts, 49 passed. AC11: `validation/report_titles/sap-sales-finance-migration.md`, "Live check". AC12: the use-case page and the SAP section scan clean. The tutorial's only hits are its tutorial-56 header (emoji H1 and bold metadata line, which AC1 requires) and the fixed third-party box.

SAP paths as checked on Microsoft Learn on 2026-12-18 (tutorial 58 extraction table):
- SAP HANA connector, Dataflow Gen2: GA. Pipeline Copy and Copy job: no status stated.
- SAP BW Application Server and Message Server, Dataflow Gen2: GA.
- SAP Table, SAP BW Open Hub: no status stated.
- Mirroring for SAP through SAP Datasphere: no status stated on its page; the matrix keeps GA from earlier sources.
- Copy job from SAP Datasphere Outbound (CDC): no status stated; the matrix records GA.
- Copy job with the SAP ABAP add-on: no status stated; the matrix records public preview (June 2026 Fabric feature summary).
- Open Mirroring partners for SAP: partner products, no Fabric status.
- SAP Datasphere Premium Outbound to ADLS Gen2 with shortcuts: no status stated.
- DirectQuery to SAP HANA in a semantic model: the connector is GA.

Deviations: twelve bronze tables instead of ten (AC6, agreed in Deltas); merge order 1, 5, 2, 3, 4; the P&L matrix spec change beyond "titles only" (operator, 2026-12-18); the hub card also needed a placeholder workspace in `demo-hub/src/data/demo-catalog.example.json`, because Demo Hub CI resolves every card against that file.

Descoped: none. Not done: the private hub card was published but not viewed in a browser, because the hub's sign-in needs the operator's demo-tenant account. Follow-ups: #259 (retry the SQL endpoint sync when a gold table has no columns). No `whats-new.md` status was reported wrong by Item 5.
