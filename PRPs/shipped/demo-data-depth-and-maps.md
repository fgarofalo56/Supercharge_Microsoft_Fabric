---
name: demo-data-depth-and-maps
status: shipped
priority: P1
order: 1
depends_on: []
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-17
issues: [239, 238, 242]
execution: session
started: 2026-12-17
branch: feat/demo-data-depth-and-maps
max_lanes: 4
allow_parallel: true
shipped: 2026-12-18
pr: 247
---

# PRP: Demo data with enough history and spread, state maps, and invented weather stations

## Goal
The live review for #236 found that ten of the 22 use-case overviews have no trend line and several demos have almost nothing to explore. Insurance has one accident quarter. Antitrust, federal justice and small business lending have one year. Transportation has two months. In casino, 9,999 of 10,000 players share one churn status. Fraud decisions are almost all "approved". Media sessions are all zero. Environmental sectors are empty. Energy losses add up to about $6 (#239). Six reports also have a US state column but show bars instead of a map (#238), and the weather demo still puts invented readings on real airport stations (#242). This PRP gives the affected demos enough periods and spread to analyse, puts state maps on the six reports, renames the weather stations, and redeploys and re-measures the live demos. The audience is the people the demos are shown to, through the reports, the Data Agents and the Demo Hub.

## Acceptance criteria
- [x] **AC1. Each demo has enough history.** Every demo in the target table has at least the stated number of periods at its trend grain in its gold tables, measured live after redeploy. Its overview has a trend visual on that grain.
- [x] **AC2. Main categories are spread out.** For each field in the target table, the top value holds at most 70% of rows and the field has at least three distinct values, unless the table records a different bound and why. Energy estimated loss is a plausible dollar total (at least $10,000 across flagged meter-days).
- [x] **AC3. The cause is recorded per demo.** The completion note says, per demo, whether the thin data came from the 30-day default window, the generator's distribution, a gold notebook threshold or how dates were assigned, with the file and line that was changed.
- [x] **AC4. State columns are recognised.** `_is_state_column` accepts `state_code` and `state_name`, and a unit test covers both plus a negative case.
- [x] **AC5. Six reports have a map or a recorded reason.** casino, veteran-access-explorer, small-business-lending-analytics, federal-justice-analytics, transportation-safety-analytics and agricultural-analytics each have a filled map that shows only the 50 states and DC, with the territory rows (PR, GU, VI, AS, MP, FM, PW, MH and similar) in a bar or table beside it. A report whose data has no usable state column records the reason in the completion note.
- [x] **AC6. The weather stations are invented.** `noaa_generator.py` emits only invented station names and identifiers that pass the same checks Item 0 of `fictional-demo-entities` used. The `noaa_generator.py` entry in `ALLOWED` and the Seattle-Tacoma entry in `ALLOWED_TERMS` are removed from `tests/test_demo_deploy_fictional_names.py`, and the guard passes.
- [x] **AC7. The pipelines still run.** `local-run` passes for every changed use case.
- [x] **AC8. The live demos are redeployed and re-measured.** Every changed use case is deployed and `validate` is green. Each query in `validation/report_titles/<id>.md` is run again and its values replaced, and every title that states a finding is still true. Every exported report page has been reviewed for empty visuals, flat trends and clipped labels. The Demo Hub answers in `demo-hub/src/data/demos.ts` for these demos hold values from the new deployment. The capacity is paused at the end.

### Target table
Measured on the deployed gold tables in the #236 review. "Trend grain" is the grain of the overview's trend visual. Lanes may change a bound with a recorded reason.

| Use case | Now | Trend target | Spread target |
|---|---|---|---|
| insurance-claims-analytics | one accident quarter | at least 8 quarters | |
| antitrust-analytics | one year | at least 3 years | |
| federal-justice-analytics | one year | at least 3 years | |
| small-business-lending-analytics | one year | at least 3 approval years | |
| transportation-safety-analytics | two months | at least 12 months | |
| casino | | (has a trend) | churn status; preferred game: Slots at most 90% with at least three values (changed 2026-12-18: the synthetic floor, like a real one, is mostly slot play, and gold picks the channel with more gaming days) |
| financial-fraud-detection | | (has a trend) | decision: "approved" at most 90%, every other decision present |
| media-audience-analytics | sessions all 0 | at least 6 months | viewer segment; total sessions above 0 |
| environmental-compliance-analytics | | at least 6 months | `industry_sector` filled; water-system rating |
| energy-grid-analytics | | (has a trend) | estimated loss total |
| commercial-healthcare-operations | no trend | at least 6 months | |
| natural-resources-analytics | no trend | at least 6 months | |
| pharma-clinical-trials | no trend | at least 6 months | |
| veteran-access-explorer | no trend | at least 6 months | |

## Clarifications (decided)
Answered by the operator on 2026-12-17.

| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Weather stations (#242) | rename to invented / keep real | **Rename to invented.** Redeploy, new evidence, and remove the two test exceptions. |
| 2 | Territories on maps (#238) | states-only map with territories beside it / plot territories too / keep bars for the three with territory codes | **States-only map, territories beside it.** The filled map shows the 50 states and DC; territory rows go in a bar or table next to it, so nothing is hidden. |
| 3 | Autonomy | stop at PRs / hands-off | **Hands-off.** Resume the capacity for the redeploys and pause it afterwards; merge when CI is green. The merge itself needs the operator's one-line `!` command (see Gotchas). |
| 4 | How to get more history | longer window for all demos / per-demo window / change generators only | **Per-demo window** (decided by the orchestrator). A manifest key passes `--days` to the generator, so a demo whose data is fine keeps its current window and its evidence. |

### Out of scope
- Demos not in the target table or the map list.
- New visuals beyond the trend, the map and the territory bar or table.
- Changing which demos the Demo Hub lists.

## Context manifest (curated codebase intelligence)

### Files that matter
- `scripts/demo_deploy/__main__.py:55-66` `generate_commands` builds `python data_generation/generate.py --output <dir> --dataset <key> --records <n>` (or `<flag> <n>` for casino) and passes no `--days`.
- `data_generation/generate.py:103` `--days` defaults to 30. Lines 231-232 set `end_date = now()` and `start_date = end_date - timedelta(days=args.days)`, and 256, 337, 358 and 383 pass them to the generators. **The 30-day window is the most likely cause of the one-quarter, one-year and two-month demos.** Verify per demo: some generators derive their own year or quarter fields (for example `reporting_year` in `doj_generator.py:661` and `report_year` in `dot_faa_generator.py:407`).
- `data_generation/generators/base_generator.py:53` defaults the window to the last 30 days when no dates are passed.
- `scripts/demo_deploy/manifest.py`: the manifest parser. `generators` entries are `{key, records, flag}`. A new key (`history_days`) goes here, with a test in `tests/test_demo_deploy_manifest.py`.
- `scripts/demo_deploy/model.py:116-119` `_is_state_column` (accepts `state`, `primary_state`, `*_state`). Lines 135-136 add `dataCategory: StateOrProvince`. `_table_tmdl` builds the table.
- `scripts/demo_deploy/report.py:490-493` maps `filled_map`/`map` to `azureMap`. Line 235 maps `bar` to `clusteredBarChart`, and line 433 checks whether a bar fits the data. `scripts/demo_deploy/manifest.py:188` binds `filled_map` to location `c` and value `m`.
- Use-case manifests in `scripts/demo_deploy/usecases/<id>.yaml`. The visual for each slot is chosen by `type:` in the `report:` block; nothing is automatic. State visuals today: `agricultural-analytics.yaml:73` and `:82` (`state_name`), `veteran-access-explorer.yaml:73` and `:80` (`state`), `small-business-lending-analytics.yaml:72` (`state`), `federal-justice-analytics.yaml:74`. Casino and transportation have no state visual now; find their state column in the gold tables first.
- Generators and notebooks per use case (generator key, then files):

| Use case | Key, records | Generator | Notebooks (bronze, silver, gold) |
|---|---|---|---|
| insurance-claims-analytics | insurance, 5000 | `generators/insurance/claims_generator.py` (186: claim dates from `start_date - 365 days`) | `52_insurance_claims`, `52_insurance_validated`, `52_insurance_predictions` |
| antitrust-analytics | doj, 2000 | `generators/federal/doj_generator.py` | `18_bronze_doj`, `18_silver_doj`, `19_gold_doj_analytics` |
| federal-justice-analytics | doj, (see manifest) | same as antitrust | same as antitrust |
| small-business-lending-analytics | sba, 2000 | `generators/federal/sba_generator.py` | `13_bronze_sba`, `13_silver_sba`, `13_gold_sba_analytics` |
| transportation-safety-analytics | dot_faa, 5000 | `generators/federal/dot_faa_generator.py` | `08_bronze_dot_faa`, `08_silver_dot_faa`, `08_gold_dot_faa_analytics` |
| casino | six keys, flags `--slots` etc. | `player_generator.py` (25 `PREFERRED_GAMES`, 181 the choice), `financial_generator.py` and others | `notebooks/{bronze,silver,gold}/0*_*.py`; churn and segment in `gold/02_gold_player_360.py` |
| financial-fraud-detection | financial, 20000 | `generators/financial/transaction_generator.py` | `51_financial_transactions`, `51_financial_enriched`, `51_financial_fraud_scoring` |
| media-audience-analytics | media, 50000 | `generators/media/event_generator.py` (148: start minus 365 days) | `58_media_events`, `58_media_sessions`, `58_media_recommendations` |
| environmental-compliance-analytics | epa, 10000 | `generators/federal/epa_generator.py` | `15_bronze_epa`, `15_silver_epa`, `15_gold_epa_analytics` |
| energy-grid-analytics | energy, 20000 | `generators/energy/meter_generator.py` | `55_energy_meters`, `55_energy_validated`, `55_energy_grid_kpis` |
| commercial-healthcare-operations | healthcare, 5000 | `generators/healthcare/hospital_operations_generator.py` | `50_healthcare_admissions`, `50_healthcare_cleansed`, `50_healthcare_kpis` |
| natural-resources-analytics | doi, 5000 | `generators/federal/doi_generator.py` | `16_bronze_doi`, `16_silver_doi`, `16_gold_doi_analytics` |
| pharma-clinical-trials | pharma, 1000 | `generators/pharma/trial_generator.py` | `57_pharma_trials`, `57_pharma_validated`, `57_pharma_outcomes` |
| veteran-access-explorer | va_access, 1 | `generators/va/health_access.py` (confirm via `data_generation/generate.py`) | `61_va_access`, `61_va_access_cleansed`, `61_va_access_kpis` |
| weather-climate-analytics | noaa, 20000 | `generators/federal/noaa_generator.py` (30-97 `STATIONS` keyed by ICAO code; KSEA at 74-79; `station_name` at 444) | `14_bronze_noaa`, `14_silver_noaa`, `14_gold_noaa_analytics` |
| agricultural-analytics | (map only) | `generators/federal/usda_generator.py` | `12_*_usda*` |

  All generator paths are under `data_generation/`; notebooks are `notebooks/<layer>/<name>.py`.
- Evidence: `validation/report_titles/<id>.md` for every use case above, and `validation/report_titles/README.md` (titles stay neutral when the leader is within about 5% of the runner-up).
- `tests/test_demo_deploy_fictional_names.py`: the guard and its `ALLOWED` and `ALLOWED_TERMS` exceptions.
- `demo-hub/src/data/demos.ts`: static Data Agent answers per demo, including the weather answer that starts with Seattle-Tacoma at 58.77 °F.
- Use-case docs in `docs/use-cases/<id>.md`. Edit one only where it states a date range, period count or value this PRP changes.

### Patterns to match
- The previous two PRPs did this workflow end to end: `PRPs/shipped/use-case-report-upgrade.md` (report manifests, evidence, page review) and `PRPs/shipped/fictional-demo-entities.md` (generator changes, the name check, the guard test, live redeploy and hub answers). Copy their Live smoke and evidence steps.
- Manifest visual line: `scripts/demo_deploy/usecases/small-business-lending-analytics.yaml:72` (`{type: bar, title, x, y, top_n, grid}`).
- Model test style: `tests/test_demo_deploy_model.py`.

### Conventions
- Titles state a finding only if the data supports it; otherwise neutral (`validation/report_titles/README.md`).
- Every invented name passes the check used in `fictional-demo-entities` Item 0 (no real airport, station or organization with that name or code).
- Generators take `seed`, `start_date`, `end_date` and use `self.rng`. Keep seeds deterministic.

### Gotchas
- **Live deploys use bare `python`, not `uv run`**: `uv run` has no `pyodbc`, so the model step fails.
- Git Bash mangles `/absolute` paths; prefix `MSYS_NO_PATHCONV=1`.
- `capacity.py` has get, resume and scale, and no pause. `close_out` scales to F16, so do not call it. Suspend through the ARM `suspend` action with the full capacity resource id, and confirm `Paused`. The default `az` subscription can change mid-session.
- **Dates move on every live deploy** because the window ends at `now()`. Re-measure every evidence value; never relabel an old number.
- `test_real_deploy_requires_salt` fails while a live deploy holds the lock. It is not a regression.
- `local-run` needs Docker. Casino needs `--count 3000` (Docker memory).
- Implementer agents cannot see the gitignored `temp/` folder. Everything they need is in this file.
- Demo Hub answers are static text. Check LF or CRLF with `file` before committing `demos.ts`.
- Constants are mirrored by hand: notebooks cannot import the generator package in Fabric, so a value list in a generator (station names, categories) may be repeated in a silver or gold notebook. Change both, and keep the generator-to-notebook match test from `fictional-demo-entities` passing.
- Several gold notebooks serve more than one use case (`19_gold_doj_analytics` serves antitrust and federal justice). One lane owns each such notebook.
- **Merging:** `main` has `enforce_admins` on and one required approval, and the operator authors the PRs. The orchestrator cannot lift that (auto mode refuses), so it asks the operator to run `! bash temp/merge-pr.sh <pr>` from the main clone (`E:/Repos/GitHub/MyDemoRepos/Suppercharge_Microsoft_Fabric`). The script refuses unless every check is green.
- `prp_index.py worktree` falls back to `origin/master`, which does not exist. First run `git branch feat/demo-data-depth-and-maps origin/main` and `git branch --unset-upstream feat/demo-data-depth-and-maps`, then rerun it.
- Merging a change under `docs/` publishes the Pages site.

### External references
- Azure Maps visual in Power BI, filled map layer and location matching: `https://learn.microsoft.com/azure/azure-maps/power-bi-visual-filled-map`.
- Fabric capacity suspend: `https://learn.microsoft.com/rest/api/microsoftfabric/fabric-capacities/suspend`.

## Implementation blueprint

### Item 1: deployer plumbing (history window, state recogniser, states-only map)
- Deliverable: (a) an optional per-generator or per-use-case manifest key `history_days` that `generate_commands` passes as `--days`; absent means today's behaviour. (b) `_is_state_column` accepts `state_code` and `state_name`. (c) A way for a `filled_map` visual to show only the 50 states and DC (for example a `states_only: true` option that adds a visual-level filter), and a documented way to add the territory bar beside it.
- Owned files (may edit): `scripts/demo_deploy/__main__.py`, `scripts/demo_deploy/manifest.py`, `scripts/demo_deploy/model.py`, `scripts/demo_deploy/report.py`, `scripts/demo_deploy/README.md`, `tests/test_demo_deploy_manifest.py`, `tests/test_demo_deploy_model.py`, `tests/test_demo_deploy_report.py`, `tests/test_demo_deploy_cli.py`
- Must NOT touch: any use-case manifest, generator or notebook.
- Depends on: none
- Acceptance criteria: AC4; tests show `history_days` reaches the command line and is absent when unset; a `states_only` map emits the filter in the report JSON; `python -m pytest tests/test_demo_deploy_*.py --noconftest -q` passes.
- Pattern references: `scripts/demo_deploy/__main__.py:55-66`, `scripts/demo_deploy/model.py:116-136`, `scripts/demo_deploy/report.py:490`.

### Item 2: casino and financial fraud [P after Item 1]
- Deliverable: churn status and preferred game spread in casino; fraud decisions spread in financial fraud; a states-only map with territories beside it on the casino report if a usable state column exists. Find the cause first (generator weights or gold thresholds).
- Owned files (may edit): `data_generation/generators/player_generator.py`, `data_generation/generators/financial_generator.py`, `data_generation/generators/financial/transaction_generator.py`, `notebooks/gold/02_gold_player_360.py`, `notebooks/{bronze,silver,gold}/51_*.py`, `scripts/demo_deploy/usecases/casino.yaml`, `scripts/demo_deploy/usecases/financial-fraud-detection.yaml`, `docs/use-cases/financial-fraud-detection.md`, generator tests for these files under `validation/unit_tests/`
- Must NOT touch: other casino notebooks unless the cause is there (then record it and ask the orchestrator), `demos.ts`, evidence files.
- Depends on: Item 1
- Acceptance criteria: AC2 and AC5 for these demos, measured on `local-run` output; AC7.
- Pattern references: `data_generation/generators/player_generator.py:25`, `:181`.

### Item 3: justice, antitrust and small business lending [P after Item 1]
- Deliverable: at least three years of data for the three demos; states-only maps with territories beside them on federal justice and small business lending.
- Owned files (may edit): `data_generation/generators/federal/doj_generator.py`, `data_generation/generators/federal/sba_generator.py`, `notebooks/{bronze,silver}/18_*_doj.py`, `notebooks/gold/19_gold_doj_analytics.py`, `notebooks/{bronze,silver,gold}/13_*_sba*.py`, `scripts/demo_deploy/usecases/antitrust-analytics.yaml`, `scripts/demo_deploy/usecases/federal-justice-analytics.yaml`, `scripts/demo_deploy/usecases/small-business-lending-analytics.yaml`, `docs/use-cases/{antitrust-analytics,federal-justice-analytics,small-business-lending-analytics}.md`, their generator tests
- Must NOT touch: `demos.ts`, evidence files.
- Depends on: Item 1
- Acceptance criteria: AC1, AC5 and AC7 for these demos.
- Pattern references: `scripts/demo_deploy/usecases/small-business-lending-analytics.yaml:72`.

### Item 4: transportation, agriculture, environment, natural resources and weather [P after Item 1]
- Deliverable: twelve months for transportation; sector and rating spread and six months for environmental; six months for natural resources; states-only maps on transportation and agriculture; the weather stations renamed to invented names and identifiers (keep coordinates or move them, but no real station name or ICAO code), with the two guard exceptions removed.
- Owned files (may edit): `data_generation/generators/federal/{dot_faa_generator,usda_generator,epa_generator,doi_generator,noaa_generator}.py`, `notebooks/{bronze,silver,gold}/08_*_dot_faa*.py`, `notebooks/{bronze,silver,gold}/12_*_usda*.py`, `notebooks/{bronze,silver,gold}/15_*_epa*.py`, `notebooks/{bronze,silver,gold}/16_*_doi*.py`, `notebooks/{bronze,silver,gold}/14_*_noaa*.py`, `scripts/demo_deploy/usecases/{transportation-safety-analytics,agricultural-analytics,environmental-compliance-analytics,natural-resources-analytics,weather-climate-analytics}.yaml`, `docs/use-cases/{transportation-safety-analytics,agricultural-analytics,environmental-compliance-analytics,natural-resources-analytics,weather-climate-analytics}.md`, `tests/test_demo_deploy_fictional_names.py`, their generator tests
- Must NOT touch: `demos.ts`, evidence files.
- Depends on: Item 1
- Acceptance criteria: AC1, AC2, AC5, AC6 and AC7 for these demos.
- Pattern references: `PRPs/shipped/fictional-demo-entities.md` (name table and the Item 0 check), `data_generation/generators/federal/noaa_generator.py:30-97`.

### Item 5: industry verticals and veteran access [P after Item 1]
- Deliverable: insurance with at least eight quarters; media with sessions above zero, spread segments and six months; energy with a plausible loss total; six months for commercial healthcare, pharma and veteran access; a states-only map with territories beside it on veteran access.
- Owned files (may edit): `data_generation/generators/insurance/claims_generator.py`, `data_generation/generators/media/event_generator.py`, `data_generation/generators/energy/meter_generator.py`, `data_generation/generators/healthcare/hospital_operations_generator.py`, `data_generation/generators/pharma/trial_generator.py`, `data_generation/generators/va/health_access.py`, `notebooks/{bronze,silver,gold}/5{0,2,5,7,8}_*.py`, `notebooks/{bronze,silver,gold}/61_va_access*.py`, `scripts/demo_deploy/usecases/{insurance-claims-analytics,media-audience-analytics,energy-grid-analytics,commercial-healthcare-operations,pharma-clinical-trials,veteran-access-explorer}.yaml`, the matching `docs/use-cases/*.md` and `docs/use-cases/va/` page for veteran access, their generator tests
- Must NOT touch: `demos.ts`, evidence files.
- Depends on: Item 1
- Acceptance criteria: AC1, AC2, AC5 and AC7 for these demos.
- Pattern references: `data_generation/generators/media/event_generator.py:148`, `data_generation/generators/insurance/claims_generator.py:186`.

### Item 6: live redeploy, evidence and hub (orchestrator)
- Deliverable: see Live smoke. Then one CHANGELOG line under Unreleased in the last commit (`CHANGELOG.md` is left out of the owned list so parallel PRPs do not collide; keep any other PRP's entry).
- Owned files (may edit): `validation/report_titles/*.md`, `demo-hub/src/data/demos.ts`, any use-case manifest for a title the data no longer supports (after Items 2-5 merge), the PRP file
- Must NOT touch: generators and notebooks (send a fix back to the lane).
- Depends on: Items 1-5
- Acceptance criteria: AC1, AC2 and AC5 measured live; AC8.
- Pattern references: Item 6 and Live smoke in `PRPs/shipped/fictional-demo-entities.md`.

## Owned files (all items)
- `scripts/demo_deploy/__main__.py`
- `scripts/demo_deploy/manifest.py`
- `scripts/demo_deploy/model.py`
- `scripts/demo_deploy/report.py`
- `scripts/demo_deploy/README.md`
- `scripts/demo_deploy/usecases/casino.yaml`
- `scripts/demo_deploy/usecases/financial-fraud-detection.yaml`
- `scripts/demo_deploy/usecases/antitrust-analytics.yaml`
- `scripts/demo_deploy/usecases/federal-justice-analytics.yaml`
- `scripts/demo_deploy/usecases/small-business-lending-analytics.yaml`
- `scripts/demo_deploy/usecases/transportation-safety-analytics.yaml`
- `scripts/demo_deploy/usecases/agricultural-analytics.yaml`
- `scripts/demo_deploy/usecases/environmental-compliance-analytics.yaml`
- `scripts/demo_deploy/usecases/natural-resources-analytics.yaml`
- `scripts/demo_deploy/usecases/weather-climate-analytics.yaml`
- `scripts/demo_deploy/usecases/insurance-claims-analytics.yaml`
- `scripts/demo_deploy/usecases/media-audience-analytics.yaml`
- `scripts/demo_deploy/usecases/energy-grid-analytics.yaml`
- `scripts/demo_deploy/usecases/commercial-healthcare-operations.yaml`
- `scripts/demo_deploy/usecases/pharma-clinical-trials.yaml`
- `scripts/demo_deploy/usecases/veteran-access-explorer.yaml`
- `data_generation/generators/player_generator.py`
- `data_generation/generators/financial_generator.py`
- `data_generation/generators/financial/transaction_generator.py`
- `data_generation/generators/federal/doj_generator.py`
- `data_generation/generators/federal/sba_generator.py`
- `data_generation/generators/federal/dot_faa_generator.py`
- `data_generation/generators/federal/usda_generator.py`
- `data_generation/generators/federal/epa_generator.py`
- `data_generation/generators/federal/doi_generator.py`
- `data_generation/generators/federal/noaa_generator.py`
- `data_generation/generators/insurance/claims_generator.py`
- `data_generation/generators/media/event_generator.py`
- `data_generation/generators/energy/meter_generator.py`
- `data_generation/generators/healthcare/hospital_operations_generator.py`
- `data_generation/generators/pharma/trial_generator.py`
- `data_generation/generators/va/health_access.py`
- `notebooks/gold/02_gold_player_360.py`
- `notebooks/bronze/51_financial_transactions.py`
- `notebooks/silver/51_financial_enriched.py`
- `notebooks/gold/51_financial_fraud_scoring.py`
- `notebooks/bronze/18_bronze_doj.py`
- `notebooks/silver/18_silver_doj.py`
- `notebooks/gold/19_gold_doj_analytics.py`
- `notebooks/bronze/13_bronze_sba.py`
- `notebooks/silver/13_silver_sba.py`
- `notebooks/gold/13_gold_sba_analytics.py`
- `notebooks/bronze/08_bronze_dot_faa.py`
- `notebooks/silver/08_silver_dot_faa.py`
- `notebooks/gold/08_gold_dot_faa_analytics.py`
- `notebooks/bronze/12_bronze_usda.py`
- `notebooks/silver/12_silver_usda.py`
- `notebooks/gold/12_gold_usda_analytics.py`
- `notebooks/bronze/15_bronze_epa.py`
- `notebooks/silver/15_silver_epa.py`
- `notebooks/gold/15_gold_epa_analytics.py`
- `notebooks/bronze/16_bronze_doi.py`
- `notebooks/silver/16_silver_doi.py`
- `notebooks/gold/16_gold_doi_analytics.py`
- `notebooks/bronze/14_bronze_noaa.py`
- `notebooks/silver/14_silver_noaa.py`
- `notebooks/gold/14_gold_noaa_analytics.py`
- `notebooks/bronze/50_healthcare_admissions.py`
- `notebooks/silver/50_healthcare_cleansed.py`
- `notebooks/gold/50_healthcare_kpis.py`
- `notebooks/bronze/52_insurance_claims.py`
- `notebooks/silver/52_insurance_validated.py`
- `notebooks/gold/52_insurance_predictions.py`
- `notebooks/bronze/55_energy_meters.py`
- `notebooks/silver/55_energy_validated.py`
- `notebooks/gold/55_energy_grid_kpis.py`
- `notebooks/bronze/57_pharma_trials.py`
- `notebooks/silver/57_pharma_validated.py`
- `notebooks/gold/57_pharma_outcomes.py`
- `notebooks/bronze/58_media_events.py`
- `notebooks/silver/58_media_sessions.py`
- `notebooks/gold/58_media_recommendations.py`
- `notebooks/bronze/61_va_access.py`
- `notebooks/silver/61_va_access_cleansed.py`
- `notebooks/gold/61_va_access_kpis.py`
- `docs/use-cases/agricultural-analytics.md`
- `docs/use-cases/antitrust-analytics.md`
- `docs/use-cases/commercial-healthcare-operations.md`
- `docs/use-cases/energy-grid-analytics.md`
- `docs/use-cases/environmental-compliance-analytics.md`
- `docs/use-cases/federal-justice-analytics.md`
- `docs/use-cases/financial-fraud-detection.md`
- `docs/use-cases/insurance-claims-analytics.md`
- `docs/use-cases/media-audience-analytics.md`
- `docs/use-cases/natural-resources-analytics.md`
- `docs/use-cases/pharma-clinical-trials.md`
- `docs/use-cases/small-business-lending-analytics.md`
- `docs/use-cases/transportation-safety-analytics.md`
- `docs/use-cases/weather-climate-analytics.md`
- `docs/use-cases/va/**`
- `tests/test_demo_deploy_manifest.py`
- `tests/test_demo_deploy_model.py`
- `tests/test_demo_deploy_report.py`
- `tests/test_demo_deploy_cli.py`
- `tests/test_demo_deploy_fictional_names.py`
- `validation/unit_tests/test_generators.py`
- `validation/unit_tests/test_dataset_keys.py`
- `validation/unit_tests/federal/**`
- `validation/unit_tests/financial/**`
- `validation/unit_tests/insurance/**`
- `validation/unit_tests/media/**`
- `validation/unit_tests/energy/**`
- `validation/unit_tests/healthcare/**`
- `validation/unit_tests/pharma/**`
- `validation/unit_tests/va/**`
- `validation/report_titles/*.md`
- `demo-hub/src/data/demos.ts`

## Live smoke
Required, for Item 6. The operator approved resuming and pausing the capacity for this window on 2026-12-17. Batch any question before resuming, because the capacity bills while it waits.

1. Read the capacity state and SKU with `capacity.get`, then resume it. Leave the SKU alone; if it is too small to run a pipeline, scale only as far as needed and record it.
2. Deploy one use case at a time: `python -m scripts.demo_deploy deploy <id>`, without `--report-only`, because that skips the data. Start with a small one (antitrust-analytics) to prove the `history_days` path. Leave casino for last, because it has the longest notebook chain.
3. After each deploy, run `python -m scripts.demo_deploy validate <id>`. Measure the target-table values in gold (periods at the trend grain, top-value share and distinct count for each spread field) and record them in the Evidence column.
4. Re-run every query in `validation/report_titles/<id>.md` and replace its values. Correct a title the data no longer supports and redeploy it with `--report-only`.
5. Run `python -m scripts.demo_deploy.report_export <id> --apply` and review every page: trend lines present and not flat, maps showing only states with the territory visual beside them, no empty visuals, no clipped labels.
6. Ask each changed demo's Data Agent its hub question from `demos.ts` (through the agent's MCP endpoint; the Assistants API is retired) and record the new answers, including the weather answer with the invented station.
7. Update the operator's private hub copy with the same answers and publish it. If publishing needs `npx rayfin login`, ask the operator to run that one step. Check the page in a browser.
8. Suspend the capacity through the ARM `suspend` action and confirm the state is `Paused`.

If a deploy fails partway, leave the capacity running only while the fix is in progress. To roll back, deploy the same use case from `main`.

## Validation gates
- `powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast`
- `python -m pytest tests/test_demo_deploy_*.py --noconftest -q`
- `uv run pytest validation/unit_tests -q` (set `FABRIC_POC_HASH_SALT` to any local value)
- `uv run ruff check data_generation/ validation/ scripts/demo_deploy/ --config pyproject.toml`
- `uv run ruff format --check data_generation/ validation/ scripts/demo_deploy/`
- `uv run mypy --python-version 3.11 data_generation/generators/ --ignore-missing-imports --namespace-packages --explicit-package-bases`
- `uv run mkdocs build`
- `FABRIC_POC_HASH_SALT=local python -m scripts.demo_deploy local-run <id>` for each changed use case (casino with `--count 3000`). It needs Docker. Record the measured target values from the output.
- Snyk code scan on the changed Python files.
- Live: `python -m scripts.demo_deploy validate <id>` for each changed use case, plus the page review.

**CI parity.** `run-tests.yml` runs the `test_demo_deploy_*` glob, `validation/unit_tests`, ruff and mypy. It does not run `local-run`, so AC7 is proven locally and its output goes in the Evidence column.

**Constants mirrored by hand.** Station names and category lists may exist in both a generator and a notebook. The lane that changes one changes both.

## Close-out checklist
- [x] Capacity state `Paused` confirmed
- [x] The guard test has no NOAA exception left
- [x] PR closes #238, #239 and #242
- [x] Completion note has the per-demo cause (AC3) and any changed bound from the target table
- [x] Follow-up issue for any demo left thin, with the reason

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed

## Execution state

| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 1 | merged | item-1 | sonnet | 489 deployer tests, ruff, mypy green; c85d7ad merged as 98e85bb | 2026-12-17 |
| 2 | merged | item-2 | sonnet | casino churn 5 values, top 64.2% at 3,000 players; fraud 81.7/10.0/8.3 approve/step-up/decline; local-run passed (casino gold rerun after a Docker memory error); merged as c20aaed | 2026-12-17 |
| 3 | merged | item-3 | sonnet | local-run passed for all 3; 4 years each; federal tests 134, deployer tests 489 pass; ruff clean; mypy same one error as main; merged as d36e476 | 2026-12-17 |
| 4 | merged | item-4 | sonnet | local-run passed for all 5; 13 months in transportation and natural resources; 18 invented stations; 491 deployer and 1,900 pytest pass, 1 Bicep test fails on files this branch does not touch; merged as db3b405 | 2026-12-17 |
| 5 | merged | item-5 | sonnet | local-run passed for all 6; media sessions 0 to 812 and 4 segments; energy loss priced on peer daily kWh; ruff clean; merged as 24f8a96; live check of neutral titles in Item 6 | 2026-12-17 |
| 6 | merged | feat/demo-data-depth-and-maps | opus | all 16 use cases deploy, validate and export green 12-17/18; evidence re-measured; hub answers refreshed; CI fix 46799ea; private hub published 12-18; capacity Paused | 2026-12-18 |

## Completion note (filled at ship)

Shipped 2026-12-18 in PR #247 (closes #239, #238, #242). Items 1-5 merged into the integration branch as 98e85bb, c20aaed, d36e476, db3b405 and 24f8a96. Item 6 ran on the integration branch itself: live redeploys on 2026-12-17 and 2026-12-18, evidence commits from 8e1afdb to 46799ea.

### Live measurements (Item 6)

Every changed use case passed `deploy`, `validate` and `report_export --apply`. Values are from the deployed gold tables and models.

| Use case | Trend periods | Spread |
|---|---|---|
| antitrust-analytics | 4 fiscal years | |
| federal-justice-analytics | 4 years | PR 18 in the territories bar |
| small-business-lending-analytics | 4 approval years | lender tiers 10 STANDARD, 7 PREFERRED, 3 WATCH |
| transportation-safety-analytics | 13 months | |
| natural-resources-analytics | 13 months | International leads earthquakes (2,066) |
| agricultural-analytics | (report only) | states-only map |
| commercial-healthcare-operations | 8 months | high-risk share by disposition: Rehab 13.6%, SNF 12.1%, LTAC 9.9%, Home 3% |
| pharma-clinical-trials | 8 months | Phase III 394 vs Phase II 379 |
| media-audience-analytics | 8 months | sessions 17,032; dormant 61.3% of 4 segments |
| energy-grid-analytics | (has a trend) | estimated loss $19,810 |
| financial-fraud-detection | (has a trend) | APPROVE 82.4%, STEP_UP 10.2%, DECLINE 7.4% |
| casino | 31 days | churn: Active 67.0% of 5 values; preferred game: Slots 87.7%, Tables 6.8%, Mixed 5.5% (bound changed to 90%, see the target table) |
| veteran-access-explorer | 8 months | access score 48.75 to 48.99 (stable, labelled synthetic) |
| environmental-compliance-analytics | 426 days of AQI | 6 industry sectors 16-17% each; water compliance tier top value 58.3% of 4 |
| insurance-claims-analytics | 10 accident quarters | |
| weather (NOAA) | | 18 invented stations live |

### Cause per demo (AC3)

- Antitrust, federal justice, SBA lending, insurance, transportation, natural resources, environment, healthcare, pharma, media and VA access: the 30-day default window. Each manifest now sets `history_days` (1095, 880, 425 or 210), read in `scripts/demo_deploy/manifest.py`. DOJ also starts a multi-year window on 1 January (`doj_generator.py:641`) so no year is a stub.
- Healthcare, insurance and pharma also had no month or quarter column to trend on: `gold/50_healthcare_kpis.py` adds `admit_month`, `gold/52_insurance_predictions.py` adds `accident_quarter_start`, `gold/57_pharma_outcomes.py` a monthly table. Natural resources gets a monthly seismic table in `gold/16_gold_doi_analytics.py`.
- Casino churn: the gold recency bands (14/30/60/90 days) were wider than the 30-day activity feed (`gold/02_gold_player_360.py:379`). Player ids were random over a million (`player_generator.py:108`), so under 1% matched activity; they are now sequential.
- Fraud decisions: the gold thresholds 0.50/0.85 needed four signals at once (`gold/51_financial_fraud_scoring.py:67`, now 0.30/0.50).
- Media sessions: `Column + Column` on strings returned NULL in `silver/58_media_sessions.py:141`, so every session id was null and the count 0. Segments were flat because the generator picked viewers uniformly (`media/event_generator.py:92`).
- Environment: the generator emits no NAICS code, so `industry_sector` was null (`silver/15_silver_epa.py:214` assigns one of six by a hash of the TRI id); water tiers now use the peak result against its limit (`silver/15_silver_epa.py:870`).
- Energy: the loss was priced on the few kWh a flagged meter reported (`gold/55_energy_grid_kpis.py:245`, now the rate class's peer-expected daily kWh).
- Transportation state map: bronze set `state_code` to null (`bronze/08_bronze_dot_faa.py:284`, now `origin_state`).
- SBA lender tiers: every lender had the same default mix (`sba_generator.py:213`, now a per-lender default factor).

### Deviations

- The casino preferred-game bound is at most 90% Slots, not 70%: a casino floor is mostly slot play, and gold picks the channel with more gaming days. Recorded in the target table.
- The lending tier chart was retitled "Half the lenders are STANDARD" after the tiers spread.
- `tests/test_demo_deploy_fictional_names.py` got one `ALLOWED_TERMS` entry: the real Kayenta VA Clinic in the VA access evidence. The VA demo keeps real facility names from the public list and labels every metric synthetic.
- The VA access trend has 8 months but varies only between 48.75 and 48.99. The title does not claim a change, and the hub answer says it is stable.

### Not done or not checked

- The full pytest run on this branch has one failure, `test_bicep_validation.py::test_resources_have_tags_parameter`, which predates this branch (#230) and touches no file here.
- Agriculture shows Mississippi and Oklahoma at the top of some state rankings; production value ranks them above Iowa; the cause is not investigated (follow-up #254).

Private hub: synced with the public hub (merge 50836b2 in the operator's local copy) and published with `rayfin up` on 2026-12-18 (status success). The page was not viewed in a browser: its sign-in needs the operator's demo-tenant account. Capacity resumed for the publish and paused again (F8, Paused).
