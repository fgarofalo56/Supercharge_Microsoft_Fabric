---
name: use-case-report-upgrade
status: shipped
priority: P2
order: 20
depends_on: []
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-13
started: 2026-12-15
shipped: 2026-12-16
pr: 236
ac_not_met: [AC1]
branch: feat/use-case-report-upgrade
issues: [181]
execution: session
max_lanes: 4
---

# PRP: Story-driven multi-page reports for the non-VA use cases

## Goal
Every non-VA use case gets a hand-written, multi-page report whose titles state what the data shows, using the report engine the VA flagships use. That is 22 manifests under `scripts/demo_deploy/usecases/` that have no `report:` block. Today `report.default_spec()` gives each of them three generic pages ("Key measures at a glance", "Explore: …", "Details: …") built from the manifest's `visual:` hints. These reports are what a customer sees first in a demo, and generic titles undersell the data. Issue #181.

## Acceptance criteria
- [ ] **AC1. Every in-scope manifest has a `report:` block** with 3-4 pages: an overview (KPI row, trend, a map where the data has a state or region column, a ranked bar), a "why" page (key influencers or a decomposition tree on a categorical target, plus a matrix), and a worklist (slicers plus a heat-formatted table). Scope is the 22 manifests without a `report:` key whose id does not start with `va-` (listed in Item 1).
- [x] **AC2. Titles are true.** Each title that states a finding ("X has the highest Y") is checked against the gold tables, by a DAX or SQL query recorded in `validation/report_titles/<id>.md` with the query and the value it returned. A title that the synthetic data can't support is rewritten as a neutral description.
- [x] **AC3. Measures exist and are tested.** Any measure the new pages need is added to the manifest's `measures:`, and `tests/test_demo_deploy_report.py::test_visuals_use_model_fields` (or an extension of it) passes for every manifest.
- [x] **AC4. Local gates pass.** `python -m pytest tests/test_demo_deploy_*.py --noconftest -q`, ruff and mypy over `scripts/demo_deploy/` are green.
- [x] **AC5. Live render.** Each use case's model and report are redeployed (`python -m scripts.demo_deploy deploy <id>`, which re-runs the pipeline; or a report-only path if Item 0 adds one). Every page is exported to PNG and reviewed, with no empty visual, no error tile and no clipped title. The PNGs go in `temp/report-review/<id>/`, which is not committed, and a per-use-case pass/fail table goes in the completion note.
- [x] **AC6. Docs.** `docs/use-cases/<id>.md` "Deploy this demo" blocks still describe the report correctly. Add one sentence naming the pages, and add a CHANGELOG line.

## Clarifications (decided)
| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Scope | non-VA only / also the 18 VA long-tail manifests without a report | **Non-VA only**, as #181 states. The VA long tail is a separate follow-up if wanted. |
| 2 | Execution | session / orchestrated | **session**, because AC5 is a live smoke on a billed capacity. |
| 3 | Capacity | F16 / scale to F64 for the redeploys | **F16, resumed only for the Item 5 window and paused after.** Confirmed at plan approval 2026-12-15; the operator owns resume, scale and pause. Changed 2026-12-15: the capacity is now an F8 and is resumed as F8; the operator delegated resume and pause to the session, and any scaling still needs a yes. |
| 4 | Redeploy path | full `deploy <id>` / new `report-only` subcommand | **Add `deploy <id> --report-only`** (Item 0), which pushes the model and report without re-running the pipeline when the gold tables already exist. That avoids about 20 min per use case. Confirmed at plan approval 2026-12-15. |

## Context manifest (curated codebase intelligence)

### Files that matter
- `scripts/demo_deploy/report.py` (863 lines): the PBIR builder.
  - `_build_one` (around :383-565): every visual type and its params. Types: `kpi_row`, `line`, `area`, `column`, `bar`, `stacked_column`, `ribbon`, `waterfall`, `funnel`, `donut`, `treemap`, `scatter`, `filled_map` and `map` (`azureMap`), `decomposition_tree`, `key_influencers`, `matrix`, `table` and `slicer`.
  - Params: `sort: asc|desc`, `top_n`, `color_scale`, `data_bars`, `small_multiples`.
  - `default_spec` (:658-760): the generic three pages that this PRP replaces for each manifest.
- `scripts/demo_deploy/manifest.py`:
  - `_parse_report` (:287-326) validates `report:`.
  - `MAX_REPORT_PAGES = 5` (:123).
  - `VisualSpec`, `PageSpec` and `ReportSpec` are dataclasses (:66-114).
- `scripts/demo_deploy/usecases/_schema.yaml`: the manifest schema. `report:` is optional.
- `scripts/demo_deploy/themes/`: `default` and `va` themes. Non-VA manifests use `theme: default`.
- `tests/test_demo_deploy_report.py`: the contract tests, including `test_all_manifests_load_and_build_default_or_spec`, `test_visuals_use_model_fields` and `test_page_validation`.

### Patterns to match
- `scripts/demo_deploy/usecases/va-disability-claims-backlog.yaml:83-117`: the reference `report:` block, with four pages (overview, why, decisions, worklist). Copy its shape: finding-style titles, a subtitle that names the data and says "(synthetic)", and a 12-column grid.
- The other nine VA flagship manifests with `report:` (`grep -l '^report:' scripts/demo_deploy/usecases/*.yaml`) show maps, key influencers and worklists over different data shapes.

### Conventions
- Titles state the finding, sized by `title_size` and `subtitle_size`. Keep them to one line.
- Gold tables and columns are referenced as `table.column`. Measures are referenced by name and must exist in `measures:`.
- Every page carries the synthetic-data footer. `footer_text` adds it automatically; don't hand-add one.

### Gotchas
- A title that claims "highest / lowest / peaked" must match the deployed synthetic data. Generators are seeded, but record counts are capped (`MAX_FACT_ROWS`), so check against the deployed gold tables, not against the generator code.
- `key_influencers` needs a categorical target with at least two values. `filled_map` needs a column `_is_state_column` recognises (`state`, `primary_state` or `*_state`).
- Ranked bars sort by the first measure unless `sort` is set. Date axes must not be value-sorted (`test_date_axis_column_is_not_value_sorted`).
- A live deploy under `uv run` fails at the model step because there's no pyodbc there. Use bare `python`, or `uv run --with pyodbc`.

### External references
- PBIR format: https://learn.microsoft.com/power-bi/developer/projects/projects-report
- Export a report page to a file (REST `ExportTo`): https://learn.microsoft.com/rest/api/power-bi/reports/export-to-file-in-group
  - A multi-page PNG export comes back as a `.zip` with one file per page. PNG also needs the tenant setting "Export reports as image files", which is off by default; check it before Item 5 and fall back to PDF if it's off.

## Implementation blueprint
Prep (orchestrator, approved 2026-12-15): `tests/test_demo_deploy_report.py` had no owner. The default-layout test now runs on a copy with `report=None`, the model-field check covers every manifest, and `test_visual_columns_filter_their_measures` rejects a visual whose column cannot filter its measure (it would repeat the grand total). No item edits this file. CI later showed the same casino dependency in `validation/unit_tests/va/test_workspace_collisions.py`; its helper now drops the `report` block (approved 2026-12-15).
Items 1-4 are parallel candidates [P]. Each owns a disjoint set of manifests.

### Item 0: `--report-only` redeploy and a page-export helper
- Deliverable:
  - `deploy <id> --report-only` updates the semantic model and report definitions for an existing workspace without running the pipeline.
  - `scripts/demo_deploy/report_export.py` exports every page of a deployed report to PNG through `ExportTo`. It is a dry run unless `--apply` is passed.
- Owned files: `scripts/demo_deploy/__main__.py`, `scripts/demo_deploy/report_export.py` (new), `tests/test_demo_deploy_cli.py`, `scripts/demo_deploy/README.md`.
- Must NOT touch: manifests.
- Depends on: none.
- Acceptance criteria: unit tests with mocked REST, and the README documents both commands.
- Pattern references: the `deploy_one` flow in `__main__.py` and the `f.pbi` helper in `fabric.py`.

### Items 1-4: author `report:` blocks [P]
- Item 1: agricultural-analytics, antitrust-analytics, casino, commercial-healthcare-operations, energy-grid-analytics, environmental-compliance-analytics.
- Item 2: federal-justice-analytics, financial-fraud-detection, insurance-claims-analytics, manufacturing-predictive-maintenance, media-audience-analytics, natural-resources-analytics.
- Item 3: pbi-usage-adoption, pharma-clinical-trials, program-command-center, retail-demand-forecasting, small-business-lending-analytics, telecom-churn-network.
- Item 4: transportation-safety-analytics, tribal-health-analytics, veteran-access-explorer, weather-climate-analytics.
- Owned files: the listed `scripts/demo_deploy/usecases/<id>.yaml` files. `validation/report_titles/<id>.md` is created in Item 5, once the data is live.
- Must NOT touch: `report.py`, notebooks, generators, other manifests.
- Depends on: none for authoring. Title wording is finalised in Item 5.
- Acceptance criteria: AC1 and AC3 for the owned manifests, with local gates green. Titles start neutral ("Backlog by center") and become findings only after Item 5 checks them.
- Pattern references: `va-disability-claims-backlog.yaml:83-117`.

#### Authoring rules for Items 1-4
1. **Verify every column in the code.** The parser checks only that a column's table is in `gold_tables`, not that the column exists, so a typo surfaces only as a broken visual in Fabric. Open the manifest's gold notebooks and confirm each `table.column` is written to that table. Check new measure expressions the same way.
2. **Pages:** 3-4, named `overview`, `why` and `worklist`, plus at most one extra between them. `theme: default`.
   - `overview`: a `kpi_row` (3-4 measures, grid `[0, 0, 12, 2]`), a trend over a date column, a ranked `bar`, and a `filled_map` only if a reachable column is named `state`, `primary_state` or `*_state` and holds US states. With only a region, use a bar. If the data has no date column, use another chart and say so in the report-back.
   - `why`: `key_influencers` (categorical target with at least two values) or `decomposition_tree`, plus a `matrix` with `color_scale`.
   - `worklist`: 1-3 `dropdown` slicers (height 1) over a `table` with `color_scale`, at a grain somebody could act on.
3. **Don't use** `small_multiples`, `data_bars` or slicer `style: tile`. `report.py` ignores them with a warning. `top_n` works only on bar, column, line, area, stacked_column and ribbon. `donut`, `treemap`, `waterfall` and `funnel` take one measure.
4. **Grid:** boxes on a page must not overlap. Charts are at least 4 rows high; trees and key influencers at least 5 columns by 5 rows.
5. **Measures must be right, not just present.** Ratios are `DIVIDE` of sums, not averages of row percentages. Don't sum snapshot or already-averaged columns over time. A column can only slice a measure whose table it filters (same table, or the one side of a relationship); `test_visual_columns_filter_their_measures` enforces this. Add measures under `measures:`; don't rename or change existing ones, and don't add relationships.
6. **Titles are neutral for now:** "Net win by zone", not "X leads". No visual title or page title may claim highest, lowest, peaked, rising or a number. Page titles at most 80 characters, subtitles at most 115. The overview subtitle ends with "(synthetic)".
7. **No personal identifiers** (names, SSN, contact details) in any visual. Surrogate ids are fine.
8. Add the `report:` block at the end of the file and leave everything else unchanged, apart from new measures. One-line flow style per visual, as in the pattern reference.

### Item 5: live check, titles and render review (operator window)
- Deliverable: deploy each use case with `--report-only` (or a full deploy where gold tables are missing). Run each finding query, record it in `validation/report_titles/<id>.md`, turn titles into verified findings, then export and review the PNGs.
- Owned files: `validation/report_titles/*.md`, title strings in the 22 manifests, `docs/use-cases/*.md` (one sentence each), `CHANGELOG.md`.
- Depends on: Items 0-4.
- Acceptance criteria: AC2, AC5, AC6. The capacity is paused at the end.
- Run order: the operator resumes the F16 capacity; `validate --all` shows which workspaces and gold tables exist; `deploy <id> --report-only` per use case; `report_export <id> --apply`; review the pages; check and reword titles; redeploy the reworded ones; the operator pauses the capacity. Use bare `python`, because `uv run` has no pyodbc.

**Questions from Items 1-4 that only live data answers**
- Key influencers need at least two target values: SBA and weather `risk_tier`, retail `clv_tier`, transportation `performance_tier`, tribal `care_complexity`, agricultural `performance_flag` (many nulls).
- Maps assume US state names or codes: casino `gold_player_360.state`, `gold_epa_facility_risk.state`, `gold_insurance_loss_ratios.state`, `gold_sba_loan_portfolio.state`, `gold_doi_park_performance.state`, `gold_va_facility_dim.state`, `gold_noaa_storm_impact.state`. Casino may include territories.
- Possible thin visuals: the transportation on-time matrix may have one year column; the telecom and other row-level worklists show only the first rows until a slicer is set.
- Readability: manufacturing `recommended_action` values are long; `dim_date.month_name` sorts alphabetically in the casino slicer; weather `county_name` holds FIPS codes.
- Wording: tribal ED and diabetes rates count a patient once per service unit, so don't state them as population rates. Agricultural production value and the energy `predicted_mw` peak need care in any finding title.
- Follow-up, not in this PRP: `_is_state_column` in `model.py` doesn't accept `state_code` or `state_name`, so federal justice, transportation and agricultural have bars instead of maps.

## Validation gates
- `python -m pytest tests/test_demo_deploy_*.py --noconftest -q`
- `python -m pytest validation/unit_tests -q` (about 2 minutes; holds the measure and column name-collision check that Power BI enforces, and the workspace-collision tests that build on `casino.yaml`)
- `uv run ruff check scripts/demo_deploy && uv run ruff format --check scripts/demo_deploy`
- `uv run python -m mypy --python-version 3.11 scripts/demo_deploy/ --ignore-missing-imports --namespace-packages --explicit-package-bases`
- Live (Item 5): `python -m scripts.demo_deploy validate <id>` is green for each id, plus the PNG review table.

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed. Clarifications 3 and 4 were confirmed at plan approval on 2026-12-15 (Items 0-4 as parallel Sonnet lanes, at most 4 at once).

## Execution state

| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 0 | merged | worktree-agent-acda9d4b3b305be9b | sonnet | 440 tests, ruff, mypy green; merge 29d8de2, cleanup fix 5355087; Snyk: 4 findings in the new file reviewed, no fix needed | 2026-12-15 |
| 1 | merged | worktree-agent-a9b61459a2b78db67 | sonnet | merge b827dab, 446 tests; columns, DAX literals and slicers checked against the notebooks | 2026-12-15 |
| 2 | merged | worktree-agent-a74883ded4c66eeca | sonnet | merge 50ce8ce, 452 tests; same checks | 2026-12-15 |
| 3 | merged | worktree-agent-a46835df8b03dd9e0 | sonnet | merge 4763255, 458 tests; same checks; visit-compliance weighting fixed after merge | 2026-12-15 |
| 4 | merged | worktree-agent-a7366d9d5946bec58 | sonnet | merge b64daab, 462 tests; same checks; tip c7b8f47 | 2026-12-15 |
| 5 | merged | feat/use-case-report-upgrade | opus | 22/22 deployed, exported, reviewed and `validate` green; evidence in `validation/report_titles/`; capacity paused | 2026-12-16 |

## Completion note (filled at ship)
Live check on 2026-12-15 and 2026-12-16 in the demo tenant, on an F8 capacity that was resumed for the window and paused afterwards (state `Paused` confirmed). `validate` was green for all 22 use cases. Every page was exported to PNG and reviewed: no error tiles, no empty charts, no clipped titles.

| Use case | Pages | Deploy, export, validate | Page review |
|---|---|---|---|
| agricultural-analytics | 4 | pass | pass |
| antitrust-analytics | 4 | pass | pass |
| casino | 4 | pass | pass |
| commercial-healthcare-operations | 4 | pass | pass |
| energy-grid-analytics | 4 | pass | pass |
| environmental-compliance-analytics | 4 | pass | pass |
| federal-justice-analytics | 4 | pass | pass |
| financial-fraud-detection | 4 | pass | pass |
| insurance-claims-analytics | 4 | pass | pass |
| manufacturing-predictive-maintenance | 4 | pass | pass |
| media-audience-analytics | 4 | pass | pass |
| natural-resources-analytics | 4 | pass | pass |
| pbi-usage-adoption | 3 | pass | pass |
| pharma-clinical-trials | 4 | pass | pass |
| program-command-center | 3 | pass | pass |
| retail-demand-forecasting | 4 | pass | pass |
| small-business-lending-analytics | 4 | pass | pass |
| telecom-churn-network | 4 | pass | pass |
| transportation-safety-analytics | 4 | pass | pass |
| tribal-health-analytics | 3 | pass | pass |
| veteran-access-explorer | 3 | pass | pass |
| weather-climate-analytics | 4 | pass | pass |

**What the live data changed**
- About 60 visuals were flagged because they plotted a single value, an empty column or a category holding almost every row. Most were replaced with fields that vary; the rest were false alarms or an honest split.
- Worklist slicers needed two grid rows; at one row the dropdown was clipped.
- Titles that ranked a real state, payer, lending program, vendor or manufacturer on synthetic data were made neutral, even where the data supported them.
- `Machines At Risk` (score above 60) is blank in the current data. It was left as defined, and `Machines To Monitor` (above 40) was added for the report.

### Acceptance criteria not met

- **AC1** (a `report:` block with 3-4 pages, including an overview with a trend and a map where the data has a state or region column)
  - Measured: 22 of 22 manifests have 3-4 pages, a KPI row, a ranked chart, a "why" page and a worklist. 12 of 22 overviews have a trend line. 4 reports have a map (environmental, insurance, natural resources, weather), and 6 with a state column do not.
  - Target: a trend on every overview, and a map wherever the data has a state or region column.
  - Why: casino, small business lending and veteran access include territory codes that plot around the world. Federal justice, transportation and agricultural use `state_code` or `state_name`, which the model does not tag as states. The overviews without a trend have too few dated periods, or no date on the headline table. Region-only data uses bars, as the authoring rules say.
  - Operator decision: close-out approved on 2026-12-16, after the missing maps and the thin data were reported.
  - Follow-up: #238 (maps) and #239 (data variation).

### Evidence for the criteria that are met

- **AC2:** `validation/report_titles/<id>.md` for all 22. A check found all 271 page and chart titles that carry a query in those files.
- **AC3 and AC4:** 462 demo-deploy tests and 1,525 unit tests pass, with ruff and mypy clean; CI is green on the PR.
- **AC5:** the table above. The pages were exported to `temp/report-review/`, which is not committed.
- **AC6:** 19 docs pages name the report pages, and the changelog has an entry. `pbi-usage-adoption`, `program-command-center` and `veteran-access-explorer` have no page under `docs/use-cases/`, so there was nothing to update.

### Deviations from the blueprint

- `tests/test_demo_deploy_report.py` and one helper in `validation/unit_tests/va/test_workspace_collisions.py` had no owner in the plan. Both were changed with the operator's approval.
- The capacity had become an F8, so the live check ran on F8 instead of F16, with approval.
- Item 5 also changed visuals and measures, not just title strings, because the live data could not support some of them.
- Decomposition trees export collapsed to their first bar. They expand on click in the service; that interaction was not tested.
- Nothing was descoped.

**Follow-ups (not done here)**
- #238: recognise `state_code` and `state_name` in `model.py`, and decide how maps should handle territories.
- #239: several demo datasets have almost no variation (for example one accident quarter in insurance, an empty industry sector in environmental, and an estimated loss of about $6 in total in energy).
- #237: the small business lending and transportation data puts invented default rates, risk tiers, on-time rates and incident counts against real bank, airline and airport names. The titles are neutral, but the tables and charts still show them.
- No issue yet: `test_real_deploy_requires_salt` uses the real deploy lock file, so it fails while a live deploy is running.
