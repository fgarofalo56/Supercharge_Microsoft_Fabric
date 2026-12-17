---
name: capability-matrix-followups
status: shipped
shipped: 2026-12-17
pr: 248
ac_not_met: [AC5]
priority: P2
order: 1
depends_on: []
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-17
issues: [235]
execution: session
started: 2026-12-17
branch: feat/capability-matrix-followups
max_lanes: 4
allow_parallel: true
---

# PRP: Capability matrix follow-ups from the 2026-12-15 walk

## Goal
The 2026-12-15 source-universe walk (PRP `capability-matrix-enumeration`, PR #234) left six loose ends, listed in issue #235. Five feature pages now contradict the matrix. 102 new rows have no demo and 79 have no repo page. 26 source conflicts are recorded but not decided. Seven `enumerated` sections still have unread sub-articles. The monthly feature-summary blogs were never read, because they return HTTP 403 to scripts. This PRP fixes the contradicting pages, decides every gap row, writes or extends pages for the five largest gap areas, reads what was left unread and settles the conflicts it can. The audience is anyone using the docs site to see what Fabric offers and where the repo covers it. Demo groups for gap rows are out of scope: the decision table names them and each becomes a follow-up issue.

## Acceptance criteria
- [x] **AC1. No page contradicts the matrix.** The lines listed under "Pages that contradict the matrix" are corrected, each against the Learn article the matrix row cites, read on or after 2026-12-17. A page whose text was already fixed (the Extensibility Toolkit) is left alone, and the completion note says so.
- [x] **AC2. Every gap row has a decision.** `docs/validation/fabric-capability-ownership.md` has a decision table covering all 102 rows without a demo and all 79 without a repo page. Each decision is `page` (with the path), `demo group` (with a follow-up issue number) or `none` (with a one-line reason). The 18 keyword-only `update` rows are checked against the page they point at, and each is confirmed or corrected.
- [x] **AC3. The five largest areas are covered.** API for GraphQL, Power BI Premium semantic-model features, Data Engineering notebook and Spark features, Eventhouse, and data agents each have a page that covers their gap rows, with an "Availability and Verification (2026-12-17)" section and a Learn link per capability. The matrix rows point at those pages (`source_pages`, `owner_item`, gap fields), and `counts` is recomputed.
- [x] **AC4. Conflicts are decided where the sources allow.** Every entry in `validation/capability-matrix-walk-2026-12-15/conflicts.yaml` has a `decision` field: the stage chosen and the source that settled it, or `open` with what would settle it. The four `unconfirmed` rows from #185 change only if a source now settles them.
- [ ] **AC5. Unread sources are read.** The seven `enumerated` sections with an `open` note about unread sub-articles have those sub-articles fetched. The 2026 monthly summary posts are read in a real browser. The `source_universe` entries are updated, and `Official monthly summaries` moves from `partial` to `enumerated`, or says exactly which posts are still unread and why.
- [x] **AC6. Gates pass and the site builds strictly.** The gates below pass, and `mkdocs build --strict` passes with every new page in nav.
- [x] **AC7. Follow-ups exist.** One GitHub issue per gap area that is marked `demo group`, plus one for any conflict left `open`. #235 closes when the PR merges.

## Clarifications (decided)
Answered by the operator on 2026-12-17.

| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Scope of #235 section 3 (102 rows without a demo, 79 without a page) | triage plus pages for the top five areas / triage only / cover every row | **Triage plus the top five areas.** A decision for every row, and pages for GraphQL, Premium semantic models, notebooks and Spark, Eventhouse and data agents. |
| 2 | How to read the blogs that return 403 to scripts | real browser / skip | **Real browser.** The orchestrator reads them with Claude in Chrome. |
| 3 | Autonomy | stop at PRs / hands-off | **Hands-off.** Merge when CI is green. Merging publishes the Pages site, which the operator accepts. The merge itself still needs the operator's one-line `!` command (see Gotchas). |
| 4 | Demo groups for gap rows | build here / follow-up issues | **Follow-up issues.** Decided by the orchestrator: a demo group touches `scripts/demos`, a walkthrough, a test plan and `local_validation.py`, which is a different kind of work. |

### Out of scope
- New demo groups under `scripts/demos/fabric-capability-refresh/`.
- Pages for gap areas outside the top five. Their rows get a decision but no page.
- The `Published GitHub Pages site` source section (excluded by the previous PRP's clarification 2) and the roadmap section (its clarification 1).

## Pages that contradict the matrix
Measured on `main` at 4c5e876. Recheck each line before editing.

| Page | Line | Says | Matrix row and stage |
|---|---|---|---|
| `docs/features/data-agents.md` | 36, section at 198, warning at 258 | Foundry Agent Service integration is public preview | `intel-data-agent-foundry-service`: deprecated ("Starting November 6, 2026, it won't be supported"), replaced by the Fabric IQ tool |
| `docs/features/data-agent-api.md` | 34, 62-64, 91 | Foundry tool is public preview | Same row |
| `docs/features/eventhouse-ingestion-and-security.md` | 36 | Azure Monitor mirror is public preview | `intel-eventhouse-azure-monitor-ingestion`: retired 2026-09-01 |
| `docs/features/eventhouse-ingestion-and-security.md` | 40 (42 records the discrepancy) | Eventhouse CMK is public preview | `ops-workspace-cmk-eventhouse`: ga; `ops-workspace-cmk-eventhouse-and-byok`: public-preview |
| `docs/features/database-hub.md` | 38, badge 14, section 103-105 | Query performance telemetry is GA | `dm-database-hub-telemetry-adx`: public-preview |
| `docs/best-practices/customer-managed-keys.md` | 49, 539 | Eventhouse CMK is preview | Split as above: Eventhouse CMK ga, BYOK-capacity workspaces preview |
| `docs/features/fabric-extensibility-toolkit.md` | 26 | Already says "availability unconfirmed" | No edit expected; confirm |

## Context manifest (curated codebase intelligence)

### Files that matter
- `docs/validation/fabric-capability-coverage.yaml` (13,562 lines, 561 rows: ga 305, public-preview 232, unconfirmed 15, deprecated 5, retired 3, roadmap 1). Enums at 1-43 (`authoring_disposition`: authored-demo-bundle, authored-feature-page, no-demo-by-design, blocked-no-demo, roadmap-isolated). `source_universe` at 44 (38 sections with `section`, `lane`, `status`, `read`, `open`). `dedup_rules` at 235, `exclusions` at 317, `counts` at 857, `capabilities` at 911. The 102 walk rows have `demo_group: null`, `walkthrough: null`, `owner_item: []`.
- `docs/validation/fabric-capability-ownership.md`: "Rows without an owning page (2026-12-15 walk)" at 768. No-page table at 772-788, 79 rows (Admin 7, Apps 3, Data Engineering 13, Data Factory 13, Data Science 6, Data Warehouse 4, Databases 3, IQ 1, Mirroring 2, OneLake 2, Power BI 9, RTI 12, Security 4). Keyword-only table at 790-819: 18 `update`, 4 `retain`, 1 `blocked`.
- `docs/validation/fabric-capability-audit.md`: has the "What this walk did not do" list naming the seven sections, and the recheck log with the `toc.json` technique.
- `validation/capability-matrix-walk-2026-12-15/conflicts.yaml`: a list of 26 entries with `lane`, `topic`, `sources` (`url`, `says`), `recommendation`. Database Hub stage at line 1, Mirroring Dremio/AWS Glue/Azure Monitor at 19, Copy job CDC for Azure SQL at 37. `rejected-corrections.yaml` and `lane{1..4}-patch.yaml`/`-sources.md` sit in the same folder.
- `tests/test_fabric_capability_coverage.py` (690 lines). Row schema at 48-66. Validators: `test_official_urls` 462, `test_verified_on_dates` 466, `test_referenced_paths_and_anchors_exist` 470 (checks `source_pages` paths and anchors), `test_demo_groups_and_walkthroughs` 474, `test_execution_evidence_is_not_a_cloud_claim` 479, `test_published_urls_use_site_base` 483, `test_ownership_mentions_every_demo_group` 495; negative tests from 535.
- `mkdocs.yml`: features nav at about 379-473 (GraphQL 382, Semantic Model Views 471). Lines 44-45 set `validation: omitted_files: warn`, so under `--strict` a page missing from nav fails the build.
- `CHANGELOG.md`: `## 🔮 [Unreleased]` at 36.

### Gap areas and the pages they extend
- **API for GraphQL:** `docs/features/api-for-graphql.md` (1,201 lines; "Complete" badge and Last Updated 2026-04-13 at 13 and 18; no Availability section). Keyword rows `analytics-graphql-api`, `-monitoring-logging`, `-custom-authorization-udf`. Extend.
- **Premium semantic models (7 rows):** onelake-integration, query-scale-out, large-semantic-model-storage-format, xmla-endpoint, automatic-aggregations, backup-restore, aas-migration. No page covers scale-out or backup/restore. New page `docs/features/semantic-model-premium-features.md`, linking to `direct-lake.md`, `composite-models.md`, `semantic-link.md`.
- **Notebooks and Spark (13 no-page rows):** `spark-compute-and-drivers.md` (121), `spark-environments-job-definitions.md` (356), `spark-job-definitions-deep-dive.md` (676), `notebook-resources-environments.md`, `notebook-agentic-tooling.md`. Extend; a new `docs/features/notebook-and-spark-features.md` is allowed for rows such as the T-SQL notebook and Synapse migration that fit none.
- **Eventhouse (8 rows):** capacity-planner-scheduler, onelake-availability, database-and-onelake-shortcuts, query-acceleration-onelake-shortcuts, hot-windows-cold-data, migrate-synapse-data-explorer, large-message-support, skills-for-fabric-kql. Extend `eventhouse-ingestion-and-security.md`; shortcuts and hot/cold storage may go in a new `docs/features/eventhouse-shortcuts-and-storage.md`.
- **Data agents (8 rows):** foundry-fabric-iq-tool, azure-ai-search-source, semantic-model-config-templates, agent-365-observability, build-with-ai-and-authoring-skill, copilot-user-feedback (no page), runtime-standard-and-preview and code-interpreter (keyword only). Extend `data-agents.md` and `data-agent-api.md`.

### Patterns to match
- Feature page front matter: `hero`, `hero_alt`, `type: feature` (`docs/features/api-for-graphql.md:1-5`), then an H1 with badges and a Last Updated line.
- Availability section: `## ✅ Availability and Verification (YYYY-MM-DD)` (`docs/features/data-agents.md:24`, `semantic-link.md:24`, `eventhouse-ingestion-and-security.md:28`). Then Overview, Setup or How It Works, Limitations, and a References table.
- A stage is quoted from the Learn article itself, with the URL and the date read. The walk's `lane*-sources.md` files show the citation style.

### Conventions
- Stage words match the matrix enum: GA, public preview, deprecated, retired, unconfirmed.
- When Learn articles disagree, the page says so and names both sources. It does not pick one silently (`docs/features/whats-new.md` does this).
- Prose follows the human-voice rules in the operator's global instructions: no em dashes, no filler, sentence-case headings. No lint enforces this, so the review does.
- Competitor naming follows the policy in memory `competitor_positioning_policy` (disclaimer and de-naming for any non-Microsoft vendor).

### Gotchas
- **Rows marked `ga` in lanes 1 and 2 rest on the absence of a preview label** (#235 section 6). Before writing a procedure for one of those rows, read its article. If the article now shows a stage, the page uses it and Item 7 updates the row.
- The Extensibility Toolkit line the issue cites is already gone. Do not reintroduce a stage.
- Under `--strict`, a new page that is not in nav fails the build. Lanes 1-6 do not own `mkdocs.yml`: they run the non-strict build, and Item 7 adds the nav entries and runs the strict one.
- Two branches that both append at the end of `tests/test_documentation_contracts.py` conflict. Insert above the last function.
- The issue says 459 rows; the matrix now has 561. Quote measured counts only.
- Merging a change under `docs/` publishes the Pages site automatically (`docs.yml`, about 30 minutes).
- Implementer agents cannot see the gitignored `temp/` folder. Findings that items share go under `validation/capability-matrix-walk-2026-12-17/`, which is tracked.
- **Merging:** `main` has `enforce_admins` on and one required approval, and the operator authors the PRs. The orchestrator cannot lift that (auto mode refuses), so it asks the operator to run `! bash temp/merge-pr.sh <pr>` from the main clone (`E:/Repos/GitHub/MyDemoRepos/Suppercharge_Microsoft_Fabric`). The script refuses unless every check is green.
- `prp_index.py worktree` falls back to `origin/master`, which does not exist. First run `git branch feat/capability-matrix-followups origin/main` and `git branch --unset-upstream feat/capability-matrix-followups`, then rerun it.

### External references
- Microsoft Learn is the authority for stages. Use the Microsoft Learn MCP tools (`microsoft_docs_search`, `microsoft_docs_fetch`). The `toc.json` technique in the audit's recheck log lists a section's sub-articles cheaply.
- Fabric blog: `https://blog.fabric.microsoft.com/` (2026 monthly feature summaries). Power BI blog: `https://powerbi.microsoft.com/blog/` (monthly updates). Both return 403 to scripts; the URLs already tried are in the `open` note of the `Official monthly summaries` section.
- Data agent Foundry retirement: the URL on matrix row `intel-data-agent-foundry-service`.

## Implementation blueprint

### Item 0: read what was left unread (orchestrator, with one agent) [P]
- Deliverable: (a) The orchestrator reads the 2026 monthly summary posts in Chrome and writes `validation/capability-matrix-walk-2026-12-17/monthly-summaries.md`, one line per announced capability with its stage, the post URL and the matching matrix row id or `new`. (b) An agent fetches the unread sub-articles of the seven sections and re-reads the sources for every conflict, and writes `validation/capability-matrix-walk-2026-12-17/recheck.yaml` with the per-row stage found, the URL, and a proposed decision for each conflict.
- Owned files (may edit): `validation/capability-matrix-walk-2026-12-17/**`
- Must NOT touch: the matrix, the ownership and audit pages, any `docs/` page.
- Depends on: none
- Acceptance criteria: every 2026 post is listed as read or as unreachable with the reason; all seven sections and all 26 conflicts appear in `recheck.yaml`.
- Pattern references: `validation/capability-matrix-walk-2026-12-15/lane*-sources.md`, `conflicts.yaml`.

### Item 1: data agents [P]
- Deliverable: fix the Foundry lines in both pages (deprecated, unsupported from 2026-11-06, replaced by the Fabric IQ tool, with migration guidance from Learn), and cover the six no-page rows and two keyword rows.
- Owned files (may edit): `docs/features/data-agents.md`, `docs/features/data-agent-api.md`
- Must NOT touch: `mkdocs.yml`, the matrix, the ownership page.
- Depends on: none
- Acceptance criteria: no line calls the Foundry integration preview or current; each of the eight rows has a section or table row with stage, date read and Learn URL; the gates pass (non-strict build).
- Pattern references: `docs/features/data-agents.md:24` (Availability section).

### Item 2: Eventhouse [P]
- Deliverable: fix lines 36 and 40 (Azure Monitor mirror retired 2026-09-01; Eventhouse CMK GA with BYOK preview split), and cover the eight Eventhouse rows, in the existing page or a new `eventhouse-shortcuts-and-storage.md`.
- Owned files (may edit): `docs/features/eventhouse-ingestion-and-security.md`, `docs/features/eventhouse-shortcuts-and-storage.md` (new, optional)
- Must NOT touch: `mkdocs.yml`, `docs/best-practices/customer-managed-keys.md` (Item 3).
- Depends on: none
- Acceptance criteria: as Item 1, for the eight rows.
- Pattern references: `docs/features/eventhouse-ingestion-and-security.md:28`.

### Item 3: Database Hub, CMK and Extensibility Toolkit [P]
- Deliverable: Database Hub query-performance telemetry shown as preview (line 38, the badge context at 14, section 103-105); the CMK best-practice page split into Eventhouse CMK GA and BYOK-capacity preview (lines 49, 539); the Extensibility Toolkit line confirmed.
- Owned files (may edit): `docs/features/database-hub.md`, `docs/best-practices/customer-managed-keys.md`, `docs/features/fabric-extensibility-toolkit.md`
- Must NOT touch: `mkdocs.yml`, the matrix.
- Depends on: none
- Acceptance criteria: each line in "Pages that contradict the matrix" for these files matches the matrix; the gates pass.
- Pattern references: `docs/features/whats-new.md` (how a disagreement between sources is shown).

### Item 4: API for GraphQL [P]
- Deliverable: replace the "Complete" badge and stale Last Updated, add the Availability section, and cover the three keyword rows (API, monitoring and logging, custom authorization UDF), each confirmed against its article.
- Owned files (may edit): `docs/features/api-for-graphql.md`
- Must NOT touch: `mkdocs.yml`.
- Depends on: none
- Acceptance criteria: the three rows have stage, date read and URL on the page; the gates pass.
- Pattern references: `docs/features/semantic-link.md:24`.

### Item 5: Premium semantic-model features (new page) [P]
- Deliverable: `docs/features/semantic-model-premium-features.md` covering the seven rows (OneLake integration, query scale-out, large storage format, XMLA endpoint, automatic aggregations, backup and restore, AAS migration), with links to the existing Direct Lake, composite-model and Semantic Link pages.
- Owned files (may edit): `docs/features/semantic-model-premium-features.md`
- Must NOT touch: `mkdocs.yml`, the existing semantic-model pages.
- Depends on: none
- Acceptance criteria: as Item 1, for the seven rows; front matter matches the pattern.
- Pattern references: `docs/features/api-for-graphql.md:1-5` (front matter), `docs/features/semantic-link.md:24`.

### Item 6: notebooks and Spark [P]
- Deliverable: the 13 Data Engineering no-page rows covered by extending the five existing Spark and notebook pages, plus `docs/features/notebook-and-spark-features.md` for rows that fit none of them.
- Owned files (may edit): `docs/features/spark-compute-and-drivers.md`, `docs/features/spark-environments-job-definitions.md`, `docs/features/spark-job-definitions-deep-dive.md`, `docs/features/notebook-resources-environments.md`, `docs/features/notebook-agentic-tooling.md`, `docs/features/notebook-and-spark-features.md` (new, optional)
- Must NOT touch: `mkdocs.yml`.
- Depends on: none
- Acceptance criteria: as Item 1, for the 13 rows.
- Pattern references: `docs/features/spark-compute-and-drivers.md`.

### Item 7: matrix, decision table, nav and changelog (sequenced last)
- Deliverable: apply Items 0-6 to the matrix (`source_pages`, `owner_item`, gap fields, `authoring_disposition`, stages that Item 0 or a lane changed, `counts`, `source_universe` status and `open` notes); write the decision table for all gap rows into the ownership page; add `decision` to every conflict; update the audit page and `whats-new.md`; add the new pages to nav; add one CHANGELOG line under Unreleased in the last commit (`CHANGELOG.md` is left out of the owned list so parallel PRPs do not collide; keep any other PRP's entry); open the follow-up issues (AC7).
- Owned files (may edit): `docs/validation/fabric-capability-coverage.yaml`, `docs/validation/fabric-capability-ownership.md`, `docs/validation/fabric-capability-audit.md`, `docs/features/whats-new.md`, `validation/capability-matrix-walk-2026-12-15/conflicts.yaml`, `mkdocs.yml`, `docs/features/index.md`
- Must NOT touch: the pages owned by Items 1-6 (send a fix back to that lane instead).
- Depends on: Items 0-6
- Acceptance criteria: AC2, AC3 (matrix side), AC4, AC5, AC6, AC7.
- Pattern references: the previous PRP `PRPs/shipped/capability-matrix-enumeration.md` (how rows were patched from lane files).

## Owned files (all items)
- `validation/capability-matrix-walk-2026-12-17/**`
- `validation/capability-matrix-walk-2026-12-15/conflicts.yaml`
- `docs/features/data-agents.md`
- `docs/features/data-agent-api.md`
- `docs/features/eventhouse-ingestion-and-security.md`
- `docs/features/eventhouse-shortcuts-and-storage.md`
- `docs/features/database-hub.md`
- `docs/features/fabric-extensibility-toolkit.md`
- `docs/best-practices/customer-managed-keys.md`
- `docs/features/api-for-graphql.md`
- `docs/features/semantic-model-premium-features.md`
- `docs/features/spark-compute-and-drivers.md`
- `docs/features/spark-environments-job-definitions.md`
- `docs/features/spark-job-definitions-deep-dive.md`
- `docs/features/notebook-resources-environments.md`
- `docs/features/notebook-agentic-tooling.md`
- `docs/features/notebook-and-spark-features.md`
- `docs/features/whats-new.md`
- `docs/features/index.md`
- `docs/validation/fabric-capability-coverage.yaml`
- `docs/validation/fabric-capability-ownership.md`
- `docs/validation/fabric-capability-audit.md`
- `mkdocs.yml`

## Live smoke
None. This PRP changes documentation and the matrix only. The browser reading in Item 0 is research and changes nothing in a tenant.

## Validation gates
- `powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast`
- `python -m pytest tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --noconftest -q`
- `python -m pytest tests/test_documentation_contracts.py tests/test_maintenance_contract.py --noconftest -q`
- Lanes 1-6: `uv run --with-requirements requirements-docs.txt python -m mkdocs build --site-dir temp/site`
- Item 7 and the final branch: `uv run --with-requirements requirements-docs.txt python -m mkdocs build --strict --site-dir temp/site`
- `python ~/.claude/skills/human-voice/scripts/ai_tells.py <page>` on every new or heavily changed page; fix what it reports.

**CI parity.** `run-tests.yml` runs the coverage, demo, documentation and maintenance contract tests. `docs.yml` builds the site on merge.

**Constants mirrored by hand.** Row stages appear in the matrix, on the feature page and in `whats-new.md`. Item 7 checks that all three agree for every row this PRP touched.

## Close-out checklist
- [x] `counts` in the matrix matches a recount
- [x] Every conflict has a `decision`
- [x] Follow-up issues opened (AC7) and linked in the completion note
- [x] PR closes #235
- [x] Strict mkdocs build passes on the final branch

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed

## Execution state

| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 0 | merged | item-0 | sonnet | 20 posts, 746 headings matched: 611 to rows, 13 new, 122 excluded; 4 months had no post; gate rerun on the merged files; merged as 7184d4a | 2026-12-17 |
| 1 | merged | item-1 | sonnet | 9 rows read on Learn 2026-12-17; 219 contract tests pass; docs build clean for both pages; merged as 99442aa | 2026-12-17 |
| 2 | merged | item-2 | sonnet | 11 rows read on Learn 2026-12-17; 219 contract tests pass; docs build clean except the nav entry Item 7 adds; merged as a7f89c4 | 2026-12-17 |
| 3 | merged | item-3-4 | sonnet | rows read on Learn 2026-12-17; 219 contract tests pass; docs build clean for the pages; merged as 173b53eb | 2026-12-17 |
| 4 | merged | item-3-4 | sonnet | rows read on Learn 2026-12-17; 219 contract tests pass; docs build clean for the pages; merged as 173b53eb | 2026-12-17 |
| 5 | merged | item-5 | sonnet | 7 rows read on Learn 2026-12-17; contract tests pass; merged as b6536f7 | 2026-12-17 |
| 6 | merged | item-6 | sonnet | 13 rows covered; contract tests pass; merged as 28b87c8 | 2026-12-17 |
| 7 | merged | item-7 | opus | 470 contract tests pass, mkdocs strict exit 0; merged 3369580 and 596e58f; issues #249-#253 | 2026-12-17 |

## Completion note (filled at ship)
Finished on 2026-12-17 in PR #248. Nothing was run in Fabric: this is authoring checked against Microsoft Learn.

The matrix went from 561 to 579 rows: 312 GA, 245 public preview, 12 unconfirmed, 6 deprecated, 3 retired and 1 roadmap. Seven rows changed stage.

| Row | Was | Now |
|---|---|---|
| `dm-copyjob-cdc-snowflake` | public preview | GA |
| `dm-copyjob-scd2` | public preview | GA |
| `dm-copyjob-custom-capture-names` | unconfirmed | GA |
| `analytics-lakehouse-maintenance-activity` | unconfirmed | GA |
| `intel-data-agent-topics-nl2sql-rows` | public preview | GA |
| `analytics-warehouse-scalar-udfs` | unconfirmed | public preview |
| `ops-capacity-metrics-on-demand-compute-pages` | GA | public preview |

The first four follow the Learn release tracker entry of September 2026 over feature articles that still say preview or not supported. Those articles were last edited before the entry. The pages state both facts.

Evidence per criterion:

- AC1: the lines in "Pages that contradict the matrix" were corrected by Items 1, 2 and 3. The new stages then made lines for 12 more rows wrong; those were corrected in 596e58f. Every stage cell in the 33 walkthrough tables was compared with the matrix: no mismatch. The Extensibility Toolkit page already had no stage, and only its wording was adjusted.
- AC2: 142 gap rows have a decision in `docs/validation/fabric-capability-ownership.md` (80 page, 13 demo group, 49 none). The 18 keyword-only rows have their own section there.
- AC3: API for GraphQL, data agents and Eventhouse were extended, and three pages are new: `eventhouse-shortcuts-and-storage.md`, `semantic-model-premium-features.md` and `notebook-and-spark-features.md`.
- AC4: all 40 entries in `conflicts.yaml` have a `decision`. 10 are `open` and tracked in #253.
- AC6: 470 contract tests pass and `mkdocs build --strict` exits 0 on the final branch.
- AC7: #249, #250, #251 and #252 are the planned demo groups; #253 holds the open conflicts.

Deviations:

- The page corrections for the changed stages were not in the plan. They touched 25 pages, most of them outside the items' owned files, in one extra lane.
- Five preview counts in the walkthrough summaries were stale and were corrected.
- The Fast gate script was not used; the contract tests were run directly.

### Acceptance criteria not met

- **AC5** (unread sources are read)
  - Measured: the unread Learn sub-articles were read. The 2026 monthly posts were opened in a browser, but only their headings were compared with the matrix: 20 posts, 746 headings. No post was found for Fabric May, October and December or for Power BI January.
  - Target: the posts are read.
  - Why: a stage or limit stated only in a post's body text was not seen. The `source_universe` entry says so.
  - Operator decision: none asked for separately. The PR description names the gap, so merging it accepts it.
  - Follow-up: #253.
