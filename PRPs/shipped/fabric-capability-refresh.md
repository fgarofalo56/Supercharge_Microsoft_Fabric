---
name: fabric-capability-refresh
status: shipped
shipped: 2026-12-06
pr: 184
ac_not_met: [AC1]
priority: P1
order: 0
depends_on: []
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-11-19
started: 2026-12-04
branch: feat/fabric-capability-refresh
execution: session
max_lanes: 4
---

# PRP: Fabric capability audit, documentation refresh, and hands-on coverage

## Goal

Review all currently available Microsoft Fabric capabilities against this repository's project context, notes, feature pages, tutorials, use cases, demo scripts, notebooks, and deployed GitHub Pages site. Correct obsolete claims and refactor existing guidance before adding missing content. Deliver source-backed GA/public-preview coverage and grouped, reproducible demos with business use cases and step-by-step walkthroughs for practitioners, architects, and workshop participants. Establish a dated capability baseline instead of pretending a rapidly changing platform can be covered by an undated list. This document plans implementation; creating it does not authorize cloud changes or publication.

## Why

The checked-out and deployed release highlights both say `2026-09-15`, while the official release tracker includes November announcements. Existing docs describe Database Hub as Early Access and Copy Job as Preview; official release-tracker results identify Database Hub GA in November and Copy job CDC GA in September. Business Events guidance also needs a publisher/consumer-specific status reconciliation. Incorrect status, prerequisites, or example APIs lead to failed demos and incorrect deployment decisions. A page's `Status-Complete` badge describes neither product availability nor execution evidence.

## Acceptance criteria

- [ ] (AC1) A dated capability coverage matrix reconciles every leaf capability in the source universe defined below, including established capabilities, not only recent announcements. No unassigned or silently omitted GA/public-preview rows remain. *Not met: see Completion note.*
- [x] (AC2) Every row has an official URL and section, verification date, workload, GA/public-preview/roadmap status, source and published-page destinations, evidence of current coverage or a gap, assigned deliverable, and test-evidence classification. Conflicts are recorded and resolved or explicitly blocked, never guessed. *Evidence: `tests/test_fabric_capability_coverage.py` 25 passed (required keys, enums, blocked-needs-reason, paths/anchors); 338/338 official URLs HTTP 200 (Item 10A); conflict table in `docs/validation/fabric-capability-audit.md`; 10 unresolved conflicts are `blocked` rows naming both sources.*
- [x] (AC3) Every identified documentation gap is corrected in an existing canonical page or a new page. Roadmap/private-preview entries are isolated from available features and never advertised as runnable. *Evidence: every row has an `authoring_disposition` (437 demo bundle, 4 feature page, 4 no-demo-by-design, 10 blocked, 2 roadmap-isolated); coverage test enforces roadmap/private-preview -> action roadmap with null demo_group; Item 2 (88 pages) and Item 10E label alignment.*
- [x] (AC4) Every practical feature gap maps to a grouped runnable demo, a business use-case section, and a walkthrough. UI-only capabilities receive a portal walkthrough with expected observations; no unsupported automation is fabricated. Small enhancements may share a workflow but retain individual matrix rows and verification steps. *Evidence: coverage test checks demo_group dir + walkthrough path per row; Item 8 lane checks found 0 rows missing from their use case; invented interfaces removed (Item 8 evidence).*
- [x] (AC5) Every demo records prerequisites, region/SKU/license/tenant settings, authentication and permissions, deterministic synthetic inputs, setup, ordered execution, assertions/expected results, error recovery, cost bounds, and resource-specific cleanup. Local simulation and actual Fabric execution are visibly different. *Evidence: `tests/test_fabric_capability_demos.py` 244 passed (required headings, determinism, preflight refusal, dry-run, sockets blocked, not-executed label in first 60 lines).*
- [x] (AC6) Existing related notebooks and tutorials are updated rather than replaced gratuitously. Their links resolve and existing substantive use cases retain the 5,000-word depth contract. *Evidence: Item 7 (38 updated, 3 retained, none shrank >15%); `tests/test_documentation_contracts.py` 18 passed (smallest use case 5,741 words); link triage in the results page: 0 broken links introduced (3 pre-existing anchors on main).*
- [x] (AC7) Local fast gates, feature-contract tests, relevant Python lint, and the documentation build execute successfully. Existing baseline failures are reported separately and resolved before claiming a full-gate pass; no gate is weakened to manufacture success. *Evidence: full local gate 4/4 PASS (lint, typecheck in a CI-faithful Python 3.11 env, 307 tests, mkdocs build); baseline mypy blocker (124 errors + numpy-stub env failure) resolved without ignores, CI mypy now blocking; unit suite 1326 passed / 2 skipped; CI on PR #184 — see Completion note.*
- [x] (AC8) The source/site comparison records publication drift and a deploy-ready artifact. Publication occurs only after separate approval; a current deployment is not required to claim local authoring complete, and must not be claimed without deployment evidence. *Evidence: drift section of `docs/validation/fabric-capability-refresh-results.md` (live whats-new 2026-12-02 vs local 2026-12-05; new pages 404 live); deploy-ready artifact = mkdocs `site/` build; not deployed (operator decision 2026-12-05).*
- [x] (AC9) Cloud smoke tests execute only after separately approved sandbox, identity, budget, and resource scope. Unexecuted cloud demos are labeled `not executed in Fabric`, with precise prerequisites and manual checks; skipped execution is not a pass. *Evidence: no cloud tests run (operator decision 2026-12-05); demo tests enforce the label and the scope-file refusal of `cloud_smoke.py --execute`; results page lists all 32 groups as not executed.*
- [x] (AC10) Existing unrelated working-tree changes survive intact. No commit, push, issue creation, deployment, tenant setting change, or permission grant occurs merely because this PRP is executed. *Evidence: all work on the PRP worktree branch; commits per operator-approved lanes; push, PR #184 and issue #185 made on the operator's explicit 2026-12-06 request; no deployment, tenant or permission change.*

## Clarifications (decided)

| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Meaning of latest | 2026 year-to-date; six months; all current capabilities | All currently available Fabric capabilities, baseline dated 2026-11-19; execution rechecks sources and records its actual cutoff. |
| 2 | Release stages | GA + public preview; GA only; all announced | GA and public preview; roadmap separately. |
| 3 | Content depth | Every gap grouped into workflows; standalone triplet per feature; prioritized first wave | Cover every gap; group related enhancements into demos, use cases, and tutorials. |
| 4 | Comparison surface | Source + live site; source only; full navigation redesign | Repository plus deployed Pages site; targeted navigation integration, not a full redesign. |
| 5 | Execution evidence | Local + approved cloud; local only; mandatory live validation | Local checks plus separately approved cloud smoke tests; honest unexecuted labels are acceptable. |
| 6 | Gate setup | Configure and verify; propose only | Infer and configure supported gates, preserving required failures. Bootstrap approved separately and completed. |
| 7 | Priority | P1; P2; P0; P3 | P1. Order 100 = maximum existing backlog order 99 + 1. |
| 8 | Dependencies | None; Phase 14; publication milestone | None; preserve all existing changes and coordinate overlapping files. |

## Context manifest (curated codebase intelligence)

### Files that matter

| Citation | Why it matters |
|----------|----------------|
| `CLAUDE.md:1` and `CLAUDE.md:9` | Project overview/history and local validation claims; some inventory counts are historical. Append/correct facts without rewriting existing uncommitted maintenance work. |
| `.github/copilot-instructions.md:1` | Operational context, research-first rules, notebook conventions, and stale count claims; align with verified inventory, not model memory. |
| `mkdocs.yml:15` and `mkdocs.yml:30` | Live site URL and `docs_dir: docs`; committed `docs/` is the publication source. Navigation begins at line 218. |
| `.github/workflows/docs.yml:60` | Documentation dependencies come from `requirements-docs.txt`; CI explicitly does not copy legacy source trees into `docs/`. |
| `.github/workflows/docs.yml:136` | Existing build uses `mkdocs build`, not strict mode; legacy link checks are warnings/nonblocking. A successful build alone is insufficient link evidence. |
| `requirements-docs.txt:4` | MkDocs/theme/plugin requirements; do not migrate frameworks based on a plugin's warning message. |
| `docs/features/whats-new.md:19` | September 15 snapshot and monthly source links; compare against current release tracker, not just the last existing month. |
| `docs/features/database-hub.md:29` | Early Access notice conflicts with current official GA release evidence. Inspect the rest of this page for unsupported inventory/monitoring claims too. |
| `docs/features/copy-job-cdc.md:31` | Preview and watermark-oriented description; distinguish watermark incremental copy, change tracking, and log-based CDC rather than merely changing a badge. |
| `docs/features/real-time-intelligence.md:1153` | Business Events guidance calls the capability Preview; reconcile individual publisher/consumer capabilities, not the whole umbrella at once. |
| `docs/features/deltaflow-eventstreams.md:85` | Existing cross-feature streaming workflow; extend rather than duplicate it. |
| `notebooks/bronze/01_bronze_slot_telemetry.py:1` | Importable notebook format with MAGIC/COMMAND separators and Related Docs at line 17. |
| `notebooks/bronze/01_bronze_slot_telemetry.py:50` | Configuration, lakehouse namespace, deterministic input path, and explicit schema pattern. |
| `docs/tutorials/57-databricks-better-together/TEST_PLAN.md:18` | Ordered verification with concrete expected outputs; cloud steps are examples, not authority to execute against those resources. |
| `tests/test_documentation_contracts.py:13` | Exactly 18 substantive top-level use cases, each >=5,000 words. New workflows should map to these pages or use explicitly owned new subdirectories; never bypass the depth test. |
| `tests/test_documentation_contracts.py:23` | All root notebooks need valid Related Docs; at least 117 notebooks is a contract floor, not an exact inventory count. |
| `tests/test_documentation_contracts.py:141` | Tutorial 57 paths are canonical under `docs/`; do not revive legacy `tutorials/57-...` paths. |
| `pyproject.toml:26` | Ruff configuration and notebook exceptions; linting notebooks is not runtime validation. |
| `pyproject.toml:105` | pytest default testpaths omit top-level `tests/`; new feature contracts must be named explicitly in local gates and CI. |
| `.github/workflows/run-tests.yml:57` | Existing explicit documentation/path contract checks with `--noconftest`; default pytest discovery alone misses these. |
| `.github/workflows/run-tests.yml:101` | CI mypy target 3.11 and explicit package bases; do not add `MYPYPATH=data_generation`, which duplicates module discovery. |
| `.claude/hooks/config.ps1:140` | Configured lint/typecheck/tests/build assignments. Test command is a targeted documentation/path suite, not all tests. |
| `.claude/hooks/run-tests.ps1:1` | Thin child-process adapter to the global kit runner, fast/full selection and propagated exit code. Requires user-level kit installation on the executing machine. |

### Patterns to match

- Notebook: `notebooks/bronze/01_bronze_slot_telemetry.py:1-85` demonstrates headings, related-document targets, parameterized configuration, and schema. Do not copy its business assumptions into unrelated capabilities.
- Tutorial tests: `docs/tutorials/57-databricks-better-together/TEST_PLAN.md:18-88` demonstrates setup -> expected files -> row counts -> assertions. Supply similarly concrete evidence for new workflows.
- Contract tests: `tests/test_documentation_contracts.py:23-48` checks all matching files and fails on missing headings/destinations; use this style for nonempty capability inventories and artifact validation.
- Feature-page metadata: `docs/features/whats-new.md:1-27` demonstrates hero metadata, badges, dated source grounding. Add an explicit availability label distinct from authoring status.

### Conventions

Use existing naming and formatting: emoji tutorial headers, badges, Mermaid where a diagram explains the flow, relative internal links, typed Python, and Delta medallion tables. Use `lh_bronze`, `lh_silver`, and `lh_gold` where applicable, not indiscriminately for transactional demos. Fabric notebooks use supported runtime utilities (`mssparkutils` under current repo conventions), never `dbutils` or local `/tmp` checkpoints. Validate current official runtime guidance before adopting a renamed utility. Keep KQL/SQL/DAX definitions beside their workflow with language-tagged examples. Prefer existing synthetic domain data; never modify shipped sample CSVs to satisfy a demonstration.

### Gotchas and boundaries

- This checkout is dirty on `docs/use-case-depth`, baseline HEAD `251389d`. Existing changes include prompt deletions, generators, tests, navigation, CI, compliance, and PRP renames. Before editing an overlapping file, inspect its current content and diff and preserve existing intent; never reset/stash/clean the checkout. Ignore all `temp/` worktree copies and `.claude/worktrees/`.
- Legacy context says tutorials live at the root, while the current publication workflow uses committed `docs/` without a copy step. Resolve each actual path before editing. Do not recreate a copy-based publishing pipeline.
- The file listing obtained during planning includes 66 `docs/features/*.md` files including indexes/snapshots; this is not a count of distinct capabilities. A single feature page can describe many leaf capabilities. No exhaustive current capability inventory was completed during PRP creation.
- Full official release-page fetch was truncated (147,106 characters); only returned sections were observed. Item 1 must enumerate narrower workload sources, not treat this fetch as complete.
- Cloud identity IDs in persistent notes are not authorization. Never use the existing Tutorial 57 deployment or production-like resources by default. Require separate approved sandbox scope.
- Preview/GA can differ by subfeature, connector, cloud, region, tenant, or SKU. Commercial documentation does not establish GCC/FedRAMP availability. Do not infer compliance certification from a demo.
- Preserve the third-party good-faith comparison notice wherever non-Microsoft vendors are named, as demonstrated by Tutorial 57's test plan and Database Hub page. Avoid unsupported comparative claims.
- PII hashing uses `FABRIC_POC_HASH_SALT`; no real secrets or patient/player identifiers in fixtures or reports. Keep existing compliance constants unchanged unless a separately researched correction is approved.
- Current fast lint covers `data_generation/` and `validation/`, not every new demo directory. Item 9 must extend coverage to the new owned artifacts, using notebook-specific configuration as needed, without removing old targets.
- `.claude/` hooks may be ignored by Git. Verify tracked distribution before treating these local gates as available in a clean clone; do not force-add ignored files without approval. The global kit is also a prerequisite, not a repository dependency that magically exists in CI.

### External references

Planning evidence was retrieved on 2026-11-19 using Microsoft Docs search/fetch and the public site. Revalidate at execution cutoff. Official feature documentation supplies procedure/prerequisites; monthly announcements supply chronology; roadmap dates alone do not prove availability.

| URL and sections | Use |
|------------------|-----|
| https://learn.microsoft.com/fabric/fundamentals/microsoft-fabric-overview#components-of-microsoft-fabric and `#capabilities-of-fabric` | Define the workload/shared-services source universe; include established capabilities and Microsoft 365/industry integration, not only What's New. |
| https://learn.microsoft.com/fabric/fundamentals/whats-new#generally-available-features and `#features-currently-in-preview` | Current release-stage seed evidence; enumerate in workload-sized queries to avoid truncation. |
| https://roadmap.fabric.microsoft.com/ | Future/private-preview tracking only; reconcile shipped items with current feature documentation. |
| https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update | Power BI updates, whose release inventory is separate from Fabric's tracker. Include report authoring, semantic models, distribution, accessibility, and service capabilities. |
| https://learn.microsoft.com/fabric/database/hub/overview | Database Hub scope, availability, supported estates, prerequisites; correct Early Access claims. |
| https://learn.microsoft.com/fabric/database/horizondb/overview | HorizonDB preview seed; verify region/identity/network/API constraints before adding examples. |
| https://learn.microsoft.com/fabric/data-factory/cdc-copy-job | Copy job CDC, supported sources and limitations; distinguish it from watermark copy. |
| https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms and https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms-upgrade | Mapping Data Flow transformation/migration procedures, limitations, networking, pricing. |
| https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-destination-business-events and https://learn.microsoft.com/fabric/real-time-hub/add-source-business-events | Separate publishing and consumption status/procedures; official tracker reports GA in November. |
| https://learn.microsoft.com/fabric/enterprise/surge-protection#workspace-level-surge-protection | Actual administrative surge controls; retries in a firewall sample do not constitute coverage. |
| https://learn.microsoft.com/fabric/data-engineering/custom-live-pools-overview and https://learn.microsoft.com/fabric/data-engineering/high-concurrency-livy | Spark operational updates; validate capacity/cost implications before live tests. |
| https://learn.microsoft.com/fabric/iq/get-started-with-fabric-iq | IQ capability split: ontology, graph, planning, data agent, operations agent, integrations. Do not collapse their statuses into one badge. |
| https://learn.microsoft.com/fabric/iq/connectors/microsoft-365-copilot-overview | Microsoft 365 governed analytics integration; reconcile existing conversational-analytics preview guidance. |
| https://learn.microsoft.com/fabric/data-engineering/notebook-source-control-deployment | Notebook portability and lakehouse binding; verify deployment behaviors per item. |
| https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/features/whats-new/ | Observed deployed September 15 snapshot; evidence of freshness gap, not proof of global source/site equality. |

## Implementation blueprint

### Shared deliverable contracts

**Coverage matrix:** Create `docs/validation/fabric-capability-coverage.yaml` as a finite, reviewable dataset, plus a human-readable audit page. This is evidence/content, not another task manager. Each row includes `id`, `title`, `workload`, `availability`, `verified_on`, `official_url`, `official_section`, `restrictions`, `source_pages`, `published_urls`, `gap`, `action`, `owner_item`, `demo_group`, `use_case`, `walkthrough`, and `execution_evidence`. Use explicit empty lists/reasons for capabilities that cannot have code, never a silently blank row. `action` is update/add/retain/roadmap/blocked; `retain` needs observed evidence. `blocked` must name the unavailable prerequisite or conflicting evidence. At authoring completion, a practical GA/public-preview gap may not be silently deferred; only live execution may remain pending under the approved labeling policy.

**Source universe:** Enumerate the current Learn workload landing pages and their capability-level articles: Data Factory/connectors/migration; Data Engineering/lakehouse/Spark; Data Warehouse/SQL endpoint; Databases/mirroring (each supported source and engine); Real-Time Intelligence/Activator/maps; Data Science/AI; IQ/ontology/graph/planning; Power BI/semantic models/reporting; OneLake/catalog/governance/security; administration/capacity/networking/monitoring; REST APIs/CI-CD/extensibility; Fabric Apps and Industry Solutions when present in the current product documentation. Record included source sections and deduplication rules. Check current release tracker and relevant official monthly summaries for new leaves. Treat minor UI changes as enhancement rows grouped by parent workflow; do not enumerate every API method as a distinct product feature. Explain exclusions (e.g. third-party workload marketplace products), not hidden scope cuts.

**Demo bundle:** For each workload group, create or reuse code plus `README.md`, `TEST_PLAN.md`, sample-input recipe, and use-case/feature links. Separate local deterministic validation, portal manual validation, and cloud smoke-test evidence. Every command has a working directory and explicit placeholders. Cloud operations must fail preflight on missing authorization/config, default to assessment/dry-run where supported, bound polling/retries, and never delete by wildcard. Unsupported REST operations get UI steps, not invented APIs. Search official code samples before writing Microsoft-related demo code.

**Ownership:** Only Item 2 edits existing feature pages, Item 7 edits existing root notebooks/tutorials, and Item 8 edits existing use-case pages. New bundles owned by Items 3-6 are disjoint. Items 1 and 10 serialize matrix changes; workers submit evidence to their own bundles, not concurrent matrix writes. No item may edit another item's files or the current PRP except the orchestrator's execution-state updates. Item 1 assigns exact new filenames/tutorial locations before parallel dispatch, within the ownership boundaries below. Where it discovers an existing canonical artifact, leave edits for Item 7 rather than copying it. Resolve shared paths before dispatch, not after conflicts.

### Item 1 — Freeze source universe, gap inventory, and ownership
- Deliverable: Dated exhaustive-in-scope source/repository/site comparison, capability matrix, and artifact ownership map. Fetch all current workload sections in bounded queries; inspect full affected pages and templates. Record source/site mismatches and status evidence. Inventory all actual docs, scripts, notebooks, samples, tutorials, and use-case destinations, excluding worktrees. Use HEAD and dirty diffs as separate baselines.
- Owned files (may edit): `docs/validation/fabric-capability-coverage.yaml`, `docs/validation/fabric-capability-audit.md`, `docs/validation/fabric-capability-ownership.md` (new).
- Must NOT touch: Product docs/code, navigation, CI, existing reports, any unrelated dirty changes.
- Depends on: none.
- Acceptance criteria: Every source-universe section is accounted for; each capability has evidence/disposition/owner; no title-only inference of existing coverage; exact paths for new bundles and reused artifacts recorded; roadmap separate; unresolved official conflicts explicitly identified; no dispatch with overlapping owned paths.
- Pattern references: `docs/features/whats-new.md:23-27`, `tests/test_documentation_contracts.py:23-48`, `mkdocs.yml:15-30`.

### Item 2 — Correct and complete canonical feature guidance
- Deliverable: Reconcile all existing feature docs and add missing feature guidance from Item 1, including GA/preview distinctions, operational restrictions, migration/deprecation notes, and links reserved for workflow bundles. Seed corrections: Database Hub Early Access, Copy job CDC semantics/status, Business Events publisher vs consumer, IQ integrations. Audit the body and examples, not just badges.
- Owned files (may edit): `docs/features/*.md`, new workload-specific feature subdirectories assigned by Item 1; exclude `docs/features/index.md` and `docs/features/whats-new.md` (Item 10).
- Must NOT touch: Root notebooks/tutorials, use cases, matrix, navigation, scripts, infrastructure, unrelated docs.
- Depends on: Item 1.
- Acceptance criteria: Every assigned gap has corrected/additional source-backed guidance and limitations; public preview visible; no invented interfaces; legacy dates are historical or updated accurately; links to new bundles have assigned destinations.
- Pattern references: `docs/features/whats-new.md:1-27`, `docs/features/database-hub.md:29`, `docs/features/copy-job-cdc.md:31`.

### Item 3 — Data movement and operational-database workflows [P]
- Deliverable: Grouped demos and walkthroughs for Data Factory, connectors, mapping-flow migration, Copy job CDC, supported mirroring sources, transactional engines/Database Hub, and Apps integration gaps identified by Item 1. Include insert/update/delete and schema-change verification where supported, lag/recovery checks, and synthetic operational-domain use cases. Assess engine-specific previews, including HorizonDB, without assuming regional availability.
- Owned files (may edit): New `docs/tutorials/capability-refresh/data-movement/**`, `scripts/demos/fabric-capability-refresh/data-movement/**`; exact filenames assigned by Item 1. Reuse existing code read-only.
- Must NOT touch: Other new bundles, existing feature/use-case pages, root notebooks/tutorials, matrix, CI, navigation, real database resources.
- Depends on: Item 1.
- Acceptance criteria: All assigned practical gaps have individual matrix-to-demo mappings and assertions; supported source/CDC distinction documented; migration assessment precedes changes; no tenant/cloud action without later approval; each code or UI workflow satisfies shared bundle contract.
- Pattern references: `docs/tutorials/57-databricks-better-together/TEST_PLAN.md:18-88`, `docs/features/copy-job-cdc.md:31`.

### Item 4 — Lakehouse, warehouse, Spark, and semantic-model workflows [P]
- Deliverable: Grouped OneLake/lakehouse/SQL endpoint/Spark/warehouse/Power BI workflows covering all assigned gaps, including portability, materialized views, query capabilities, Direct Lake, semantic-model/report distribution enhancements, and capacity-conscious performance demonstrations. Distinguish engine behavior and show testable numerical/row-count results rather than claiming acceleration from configuration alone.
- Owned files (may edit): New `docs/tutorials/capability-refresh/analytics/**`, `scripts/demos/fabric-capability-refresh/analytics/**`.
- Must NOT touch: Other bundles, existing notebooks/features/use cases, infrastructure, matrix/navigation, production semantic models.
- Depends on: Item 1.
- Acceptance criteria: Assigned capabilities map to walkthroughs and reproducible inputs; model permissions and fallback modes are explicit; no benchmark claims without measured comparable runs; new notebook-source scripts use valid Related Docs and current runtime constraints.
- Pattern references: `notebooks/bronze/01_bronze_slot_telemetry.py:1-85`, `tests/test_documentation_contracts.py:23-48`.

### Item 5 — Streaming, AI, IQ, and industry workflows [P]
- Deliverable: Grouped RTI/Eventstream/Eventhouse/Business Events/Activator/maps and Data Science/Copilot/data-agent/IQ/graph/ontology/planning/industry-solution workflows for assigned gaps. Use synthetic equipment, operational, or public-sector scenarios. AI validation checks grounding/permissions and expected schema or bounded metrics, not exact nondeterministic answer strings. Feature availability and license dependencies are per subfeature.
- Owned files (may edit): New `docs/tutorials/capability-refresh/intelligence/**`, `scripts/demos/fabric-capability-refresh/intelligence/**`.
- Must NOT touch: Existing RAG/agent/backend implementations, other bundles, feature/use-case pages, root notebooks/tutorials, matrix/navigation, cloud AI endpoints.
- Depends on: Item 1.
- Acceptance criteria: Each practical assigned feature has executable or UI verification; simulations labeled; business-event publishing/consumption tested independently; AI external/model calls opt-in with budget bounds and no PII; current official sample/API references retained in bundle.
- Pattern references: `docs/features/deltaflow-eventstreams.md:85`, `docs/features/real-time-intelligence.md:1153`, `docs/tutorials/57-databricks-better-together/TEST_PLAN.md:18-88`.

### Item 6 — Governance, operations, and developer lifecycle workflows [P]
- Deliverable: Grouped catalog/security/sharing/networking/capacity/monitoring/REST/CI-CD/extensibility workflows for assigned gaps. Include read-only posture assessment, workspace-level surge protection walkthrough, role-negative tests, deployment portability, preview constraints, and exact minimal-permission prerequisites. Keep networking retry code separate from capacity-administration coverage.
- Owned files (may edit): New `docs/tutorials/capability-refresh/operations/**`, `scripts/demos/fabric-capability-refresh/operations/**`.
- Must NOT touch: Other bundles, existing infra/IaC/deployment scripts, feature/use-case pages, root notebooks/tutorials, matrix/navigation, tenant settings, permission assignments.
- Depends on: Item 1.
- Acceptance criteria: Read-only assessment default; no changes during import/preflight/local test; each administrative change has separately approved scope, rollback, expected result, and cost/availability limits; all assigned gaps have guidance and per-feature evidence.
- Pattern references: `docs/tutorials/57-databricks-better-together/TEST_PLAN.md:18-88`, `.github/workflows/run-tests.yml:101`.

### Item 7 — Reconcile existing executable assets and tutorials
- Deliverable: Update existing canonical tutorials and root notebooks that Item 1 identified, incorporating grouped enhancements without duplicate forks. Correct old paths, unsupported calls, prerequisites, expected outputs, and Related Docs. Where existing deployment/generator changes are necessary, propose the smallest patch and inspect current diff first; do not use this item as permission for broad infrastructure changes.
- Owned files (may edit): Existing `docs/tutorials/**` excluding new `capability-refresh/**`, existing `notebooks/**`, and existing tutorial-local scripts explicitly enumerated in Item 1 ownership map.
- Must NOT touch: New bundles, existing `scripts/` deployment utilities, `infra/`, `data_generation/`, feature/use-case pages, matrix/navigation, unrelated working-tree changes.
- Depends on: Items 1, 2, 3, 4, 5, 6.
- Acceptance criteria: Every affected existing artifact has a resolved update/retain decision; local code/path checks pass; preexisting sample contracts retained; runtime claims backed by evidence or labeled unexecuted; no stale code copied into new bundles.
- Pattern references: `tests/test_documentation_contracts.py:23-48`, `tests/test_documentation_contracts.py:141-159`, `notebooks/bronze/01_bronze_slot_telemetry.py:1-85`.

### Item 8 — Integrate business use cases and operational guidance
- Deliverable: Map every new practical capability into existing business use cases and best-practice/runbook guidance; add workflow-specific subpages only where an existing page cannot serve it. Preserve substantive depth and link business value -> prerequisites -> runnable assets -> verification. Treat security/compliance as controls and caveats, not certification claims.
- Owned files (may edit): `docs/use-cases/**`, `docs/best-practices/**`, `docs/runbooks/**`, `docs/poc-agenda/**`, excluding index pages reserved for Item 10. Exact affected files come from Item 1.
- Must NOT touch: New demo/tutorial bundles, existing notebooks, feature pages, matrix, navigation, compliance constants/sample data, unrelated changes in shared docs.
- Depends on: Items 1, 2, 3, 4, 5, 6, 7.
- Acceptance criteria: Every practical gap maps to at least one use-case section with outcome and walkthrough link; current 18 top-level use cases retain >=5,000 words; additions do not weaken depth/coverage tests; runbooks retain triggers, response, verification, rollback, escalation.
- Pattern references: `tests/test_documentation_contracts.py:13-21`, `tests/test_documentation_contracts.py:50-78`.

### Item 9 — Coverage, demo safety, and publication contracts
- Deliverable: Executable tests for matrix schema/completeness, nonempty inventories, path/link destinations, bundle required sections, demo local fixtures and zero-cloud defaults, preview labels, and unsafe side effects; extend gate/CI coverage to new targets. Resolve reproducible baseline tooling blockers without dropping required gates.
- Owned files (may edit): New `tests/test_fabric_capability_coverage.py`, `tests/test_fabric_capability_demos.py`; `.claude/hooks/config.ps1`, `.claude/hooks/run-tests.ps1`, `.github/workflows/run-tests.yml`, `.github/workflows/docs.yml`; `tests/test_documentation_contracts.py` only for additive coverage/legitimate new-page count handling; environment constraints in `pyproject.toml`, `requirements-dev.txt`, `requirements-docs.txt`, `uv.lock` only when evidenced necessary for baseline compatibility.
- Must NOT touch: Demo/product implementation, feature/use-case pages, matrix contents, infrastructure, unrelated CI modifications. Do not disable strict markers/security checks, declare failed gates optional, or suppress project type errors.
- Depends on: Items 1-8.
- Acceptance criteria: Missing/duplicate row, missing bundle/path, empty input, unsupported label, or accidental cloud call makes tests fail; new tests execute explicitly in CI and fast gate; representative local happy/error cases pass; Python lint covers all new code; baseline mypy/environment failure has a recorded resolution and full checks executed. Keep full unit suite in CI; fast means targeted, not no-op.
- Pattern references: `.github/workflows/run-tests.yml:57`, `tests/test_documentation_contracts.py:23-48`, `pyproject.toml:105`, `.claude/hooks/config.ps1:140`.

### Item 10 — Integrate navigation, dated release context, and evidence
- Deliverable: Updated indexes/release highlights/project context; final reconciled matrix and audit report; built site artifact plus publication-drift report. Recheck feature status at the recorded cutoff and every matrix destination. Offer separate approval for publication and cloud tests; if declined/unavailable, leave explicit not-executed/not-published evidence rather than fabricate success.
- Owned files (may edit): `mkdocs.yml`; `docs/features/index.md`, `docs/features/whats-new.md`; relevant `docs/**/index.md` pages reserved above; `CLAUDE.md`, `.github/copilot-instructions.md`, root `README.md`; the three audit/matrix/ownership files from Item 1; new `docs/validation/fabric-capability-refresh-results.md`. Changelog changes follow existing release automation rules, not manual version edits.
- Must NOT touch: Product implementations, demos, tests/CI, infrastructure, historical reports or unrelated dirty changes. Publication and cloud actions remain separately approved.
- Depends on: Items 1-9.
- Acceptance criteria: Every matrix row has final authoring disposition and execution classification; navigation and artifact paths resolve; zero newly introduced missing internal links/anchors on changed pages; full local evidence reported truthfully; source/site drift distinguishes historical live content from local changes; monthly recheck procedure names specific sources and update/test commands; no claim of published or cloud-validated work without corresponding evidence.
- Pattern references: `mkdocs.yml:15-30`, `.github/workflows/docs.yml:60`, `.github/workflows/docs.yml:136`, `docs/features/whats-new.md:19`.

### Parallelization map

`1 -> {2, 3[P], 4[P], 5[P], 6[P]} -> 7 -> 8 -> 9 -> 10`

Items 3-6 share no writable paths and have no edges between them. Item 2 may run alongside them with its own exclusive feature-page ownership. Item 7 serializes edits to reused notebooks/tutorials; Item 8 handles cross-workload business pages; Item 10 alone integrates shared indexes/matrix. This is intra-PRP parallel work, not permission for multiple active PRPs.

## Validation gates

Run from the repository root. Prerequisites: PowerShell 5.1+, Python/uv/dev dependencies, `requirements-docs.txt` tooling, and the user-level orchestration runner installed at `~/.claude/hooks/verify-gates.ps1`. An absent runner fails with exit 2; do not replace it with a stub.

```bash
# Exact per-item gate contract; adapter delegates lint + tests to the global kit.
powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast

# Existing feature/path baseline; also required explicitly in CI.
uv run pytest tests/test_documentation_contracts.py tests/test_sample_data_paths.py tests/test_gx_connector_contracts.py --noconftest -q

# After Item 9 creates these files; missing/no tests is a failure, not a skip.
uv run pytest tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --noconftest -q

# Existing lint plus new owned code after files are created.
uv run ruff check data_generation/ validation/ --config pyproject.toml
uv run ruff check scripts/demos/fabric-capability-refresh/ tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --config pyproject.toml

# Full local kit gate, including type-check and documentation build.
powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1
uv run mkdocs build

# Existing full project suite remains in CI; run targeted domain tests for changed code.
uv run pytest

# PRP metadata/index consistency.
PRP_INDEX="$HOME/.claude/kits/orchestrated-prp/prp_index.py"; [ -f "$PRP_INDEX" ] || PRP_INDEX="kits/orchestrated-prp/global/prp_index.py"
python -S -E "$PRP_INDEX" build --root .
python -S -E "$PRP_INDEX" check --root .
```

Manual/local rendered QA: inspect each changed/new page, badge, navigation entry, code block, Mermaid diagram, tutorial next/previous links, and sample download. Resolve every matrix-linked internal file and anchor from its actual page location; CI's warning-only checks cannot establish this by themselves. Build logs must distinguish baseline warnings from new errors. Do not run `--strict` as a substitute for triaging legacy baseline warnings.

Cloud verification, if separately authorized: record approved sandbox/region/capacity/license/principal and budget before executing a bundle's TEST_PLAN; verify happy path and denied-access path, record sanitized outputs/assertions and timestamp, then clean up only created resource IDs after approval. If authorization is absent, local tests mock/block cloud calls and the results page explicitly lists each unexecuted cloud workflow. These conditions are runtime authorization prerequisites, not unresolved scope questions.

### Observed planning validation and known blockers

- Bootstrap completed with exit 0; initial index check reported `OK: 3 PRPs, index current`.
- Exact fast adapter command ran successfully on 2026-11-19: lint PASS; targeted tests 38 passed; 2 gates run, 0 optional skips, exit 0.
- Baseline mypy command failed with exit 2 before project checking: `.venv/Lib/site-packages/numpy/__init__.pyi:737: error: Type statement is only supported in Python 3.12 and greater [syntax]`. Current local interpreter is 3.13.15; command targets CI Python 3.11. Reproduce in a compatible environment; do not retarget CI or ignore errors merely to turn green. Item 9 owns a minimal evidenced environment fix.
- Initial `uv run mkdocs build` timed out at 60 seconds. The background retry subsequently reported `Documentation built in 62.71 seconds`. This validates the existing site build, not future feature deliverables; the tree received planning/gate edits while it ran. Plugin warnings recommending a framework migration are not task instructions.
- Feature-specific tests and artifacts above are planned deliverables, not currently passing checks. No full unit-suite or cloud execution was performed as part of PRP creation.

## Definition of Ready check

- [x] Every item has owned files declared; Item 1 assigns exact new leaf paths within exclusive directory boundaries before worker dispatch.
- [x] Every item has measurable acceptance criteria and concrete pattern references.
- [x] Gates are executable commands, not intentions; existing fast command executed successfully. Future feature checks identify the item creating their files. Full-check baseline failures are retained and have a named owner.
- [x] All scope/priority/dependency/availability/validation questions are decided and recorded, not guessed.

Readiness caveat: This broad audit is planned, not already completed. The finite capability enumeration and exact leaf artifact map are Item 1 outputs; exhaustive one-pass platform implementation cannot be guaranteed from the seed evidence alone. Full local type-check evidence remains outstanding; the existing documentation build completed in 62.71 seconds. Do not call the entire implementation or full gate green merely because PRP index checks pass.

## Execution state

| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 1 | merged | feat/fabric-capability-refresh | sonnet | Pass 1 487729a (370 rows) + gap-fill pass (operator-approved): 455 rows, 7 unconfirmed/blocked, 15 sections enumerated / 20 partial / roadmap not enumerated; 96/96 published URLs HTTP 200; assemble.py validation PASS; fast gate PASS (lint, 33 tests). Local only, not pushed. Generator: worktree temp/fabric-capability-refresh/item1/assemble.py (gitignored; lane YAMLs there are the inputs; do NOT rerun _gen_*.py) | 2026-12-04 |
| 2 | merged | feat/fabric-capability-refresh | sonnet | 4 page-partitioned lanes merged: ops 74a5368, dm a41f888, intel 9e7c350, analytics 0cbb3ff; jargon fix 522f8cd. 88 pages (27 new). Fast gate PASS after each merge; lanes' mkdocs builds exit 0 (only walkthrough forward-link + not-in-nav warnings). Matrix corrections + domain-content follow-up queued in worktree temp/fabric-capability-refresh/matrix-corrections.md for Item 10 | 2026-12-04 |
| 3 | merged | feat/fabric-capability-refresh | sonnet | 05-08 1741b95, 01-04 38829cd, lint fix-forward after merge. 8/8 groups PASS orchestrator verify (generate, local_validation, preflight non-zero w/o config, cloud_smoke dry-run with sockets blocked); ruff clean; fast gate PASS. Snyk NOT run (MCP unauthenticated) | 2026-12-04 |
| 4 | merged | feat/fabric-capability-refresh | sonnet | 01-04 81caba1, 05-08 55f3f7d, fix-forward 0669d8b (--inputs alias, generated-input gitignore). 8/8 groups PASS orchestrator verify; ruff clean; fast gate PASS. Snyk NOT run (MCP unauthenticated) | 2026-12-04 |
| 5 | merged | feat/fabric-capability-refresh | sonnet | 01-04 8099de1, 05-08 merged (fast gate PASS; noqa churn f26efa0/9cd6f84 net no-op). 8/8 groups PASS orchestrator verify; ruff clean in-repo. Snyk NOT run (MCP unauthenticated) | 2026-12-04 |
| 6 | merged | feat/fabric-capability-refresh | sonnet | 01-04 f0194d8, 05-08 8509774. Items 2-6 integration check at 8509774: 32/32 demo groups PASS orchestrator verify (generate, local_validation, preflight non-zero w/o config, cloud_smoke dry-run with sockets blocked); ruff clean (demos + data_generation + validation); fast gate PASS (lint, 33 tests); mkdocs build exit 0, 0 warnings on new/changed pages (3 baseline: plugin notice, not-in-nav for Item 10, pre-existing disaster-recovery anchor). Follow-ups (operator-approved): domain-scenario restore on 4 ops feature pages 8932820; Snyk remediation 675e75d. Orchestrator Snyk rescan of scripts/demos/fabric-capability-refresh: 58 -> 0 issues; 32/32 groups still PASS; fast gate PASS | 2026-12-04 |
| 7 | merged | feat/fabric-capability-refresh | sonnet | 4 operator-approved lanes merged: B analytics+ops 93a0641, A dm f63bc73, C intel tutorials 1060e4d, D intel notebooks ecf5e93. 38 files updated, 3 retained (teradata utils, 2 cicd ps1, 02_schema_conversion.py); no file shrank >15%. Fast gate PASS after each merge (38 passed); mkdocs exit 0, 3 warnings (baseline 4), none on Item 7 files. Ruff on lane-D notebooks: 7 pre-existing errors identical on base (outside lint targets, Item 9). Snyk: 0 introduced (9 pre-existing Low/Medium in untouched code/tutorial-41 CLIs). Learn MCP unavailable to lanes C/D; orchestrator curl spot-check confirmed ai_embeddings and warehouse AI_* signatures. Conflicts + follow-ups (model stages, /Shared experiment names -> Item 8; matrix URL 404s, stage conflicts -> Item 10; stale copilot code_manifest.json, out of scope) in worktree temp/fabric-capability-refresh/item7-ledger.md. Not executed in Fabric | 2026-12-04 |
| 8 | merged | feat/fabric-capability-refresh | sonnet | 4 operator-approved lanes merged: 3 db/RTI/AI 16622e3, 1 pipelines/CDC ce97c52, 2 migration/analytics/BI 3cf8d93, 4 ops/security 0e447e4. 43 files (14 use cases, 21 BP, 7 runbooks, POC day3); every assigned matrix row covered on its use case (lane script checks, 0 missing); all 18 use cases >=5000 words (smallest 5741). Removed only invented interfaces (watermark reset, backoffMultiplier, OAP cmdlets/Bicep, cross-workspace warehouse restore, 1-min RPO, CDC-on-mirroring instruction); OAP page -31% lines but +35% words, domain sections kept. Fast gate PASS after each merge (38 passed); mkdocs exit 0, 3 warnings (baseline). Orchestrator Learn curl checks: businessEvents.publish signature, capacity overage 25%/3x, fn_get_audit_file_v2. Conflicts for Item 10 + follow-ups (fabric-cicd-deploy.py Pipeline vs DataPipeline, out of scope) in worktree temp/fabric-capability-refresh/item8-ledger.md. Not executed in Fabric | 2026-12-04 |
| 9 | merged | feat/fabric-capability-refresh | sonnet | 4 operator-approved lanes merged: A coverage tests 8fc4b2a (25 tests), C mypy 3f386fc (124 -> 0 errors at 3.11, no ignores; unit suite 1326 passed/2 skipped; seeded generator output byte-identical except NOAA weather/storm, nondeterministic on base too), B demo-safety tests 70ddfdf (244 tests: structure, headings, not-executed labels, deterministic inputs, preflight non-zero, dry-run zero exit, sockets blocked, AST unsafe-delete/poll/secret checks; delete rule accepts exact id from scope, ledger or same-run create + opt-in), D CI 2f530e6 (mypy blocking, new contract step in `changes` job, path filters, ruff check+format cover demos + new tests; docs.yml unchanged, docs/** already covered). Orchestrator: matrix fix 4f1a6b4 (stale fabric-iq.md:1007 citation, the only real violation); operator-approved ruff format of 109 demo files 53c98fb (format only, one noqa restored). Local gate config (.claude/hooks/config.ps1, gitignored, NOT committed): lint + tests extended to new targets; typecheck now `uv run --isolated --no-project --python 3.11 --with-requirements requirements.txt` + CI mypy/stub specs (fixes 3.13 numpy-stub exit 2 without retargeting). Full local gate PASS 4/4 (lint, typecheck, 307 tests, mkdocs build). New tests also pass in a CI-minimal 3.11 env (269 passed). CI contract tests 5 passed. Snyk: 0 issues in new/changed files (10 pre-existing in untouched files). Not pushed; CI not yet run | 2026-12-05 |
| 10 | merged | feat/fabric-capability-refresh | sonnet | Operator-approved lanes merged: C release context 4d71202 (whats-new cutoff 2026-12-05, counts in CLAUDE.md/copilot/README corrected by counting), B nav 234018a (about 105 not-in-nav pages -> 0), A+E dfc3705 (A: 457 rows, about 18 stage conflicts resolved with sources, 10 blocked/unconfirmed, 338/338 official URLs 200, 2 404s fixed; E, operator-approved alignment lane: status labels on about 39 pages + whats-new aligned to matrix, label lines only, 88+/83-; Custom Live Pools GA with preview on Runtime 2.0 per operator), D results page 9071f9e (docs/validation/fabric-capability-refresh-results.md), counts sync 18a81e1. Full local gate PASS 4/4 (lint, typecheck 3.11, 307 tests, mkdocs build; only baseline MkDocs 2.0 banner warning). Unit suite 1326 passed/2 skipped. Link triage: 3 broken anchors, all pre-existing on main (tutorial 07:923, faq.md -> security.md x2), none introduced. Drift: live site whats-new 2026-12-02 v1.1.0 vs local 2026-12-05 v1.2.0; live database-hub still Early Access; new pages 404 live (expected). Operator decision 2026-12-05: NOT pushed, no PR, not deployed, no cloud smoke tests (all 32 groups not executed in Fabric). Not re-verified: Terraform, Extensibility Toolkit, scalar UDF, external data sharing conflicts; BYOK half of Eventhouse CMK; Snowflake 1000-table cap | 2026-12-05 |

## Completion note (filled at ship)

**Shipped 2026-12-06** (matrix cutoff 2026-12-05). PR #184 (`feat/fabric-capability-refresh` -> `main`), opened at the operator's explicit request on 2026-12-06. CI was green on head `b0c19ff`: all 15 check runs succeeded, including the now-blocking mypy step (Lint & Type Check), the new capability-contract step, Integration Tests and both Gitleaks scans. The PR is not yet merged; merging is the operator's call.

**Commits.** Per-item merge commits are in the Execution state table. Close-out commits:
- `18a81e1`: matrix count sync.
- `e7b746a`: `.gitleaks.toml`, with two exact false-positive allowlist entries (a fake test-fixture key and `duplicate_keys=N` output lines).
- `b0c19ff`: notebook cross-reference fix plus the CHANGELOG `[Unreleased]` entry.

**Coverage.**
- 457 rows: 248 GA, 191 public-preview, 10 unconfirmed (all `blocked`, each naming its conflicting sources), 4 deprecated, 2 retired, 2 roadmap.
- Dispositions: 437 authored demo bundle, 4 authored feature page, 4 no-demo-by-design, 10 blocked, 2 roadmap-isolated.
- 32 demo groups in 4 bundles. All rows are `not-executed-in-fabric`.

**Baseline-gate resolution.**
- The 124 pre-existing mypy errors are fixed with no ignores, and the `continue-on-error` flag on the CI mypy step is removed.
- The local numpy-stub failure (Python 3.13 venv) is resolved by running typecheck in a separate Python 3.11 env, configured in the gitignored `.claude/hooks/config.ps1`. CI was not retargeted.

**Deviations, with reasons.**
- *Item 9 ownership, operator-approved:* fixed mypy errors in `data_generation/generators/**` and ran `ruff format` over 109 demo files, because lane D extended CI's format check to the demo code.
- *Item 10:* added an operator-approved alignment lane (10E) that edited status-label lines on about 39 pages owned by already-merged items, so the pages agree with the reconciled matrix.
- *Custom Live Pools:* GA, with preview on Runtime 2.0 (operator decision, 2026-12-05).
- *Item 9 demo-test delete rule:* accepts an exact-id delete behind an opt-in, where the id comes from the scope file, a ledger or an item created in the same run. That satisfies "never delete by wildcard".
- *First CI run:* exposed an integration-test failure that the local gate does not cover. Item 7 had added a notebook pointer, which made the textual dependency check report a cycle (`01_ml_player_churn_prediction` <-> `04_mlops_model_registry`). It was fixed in `b0c19ff` without changing the test.
- *Local gate config:* `.claude/hooks/config.ps1` is gitignored and was not force-added, so its typecheck and test wiring exists only on the authoring machine. CI carries the equivalent steps.

**Publication and cloud (operator decision, 2026-12-05).**
- GitHub Pages not deployed. The live site still shows the pre-refresh content; the drift is recorded in `docs/validation/fabric-capability-refresh-results.md`.
- No cloud smoke tests were run, so all 32 groups are labelled not executed in Fabric.

**Descoped:** nothing.

**Follow-ups.**
- #185: source-universe enumeration (AC1).
- 3 broken anchors that were already on `main` (`docs/tutorials/07-governance-purview/README.md:923`, and two links from `docs/faq.md` into `security.md`).
- The local gate does not run `validation/integration_tests/`.
- `tests/test_maintenance_contract.py` needs `PYTHONPATH=.` to collect.
- The NOAA weather and storm generators are nondeterministic on base.
- `scripts/fabric-cicd-deploy.py` uses `Pipeline` where `DataPipeline` is expected (from Item 8, out of scope).

### Acceptance criteria not met

- **AC1** (every leaf capability in the source universe is reconciled).
  - *Measured:* 457 rows and none are unassigned (enforced by the coverage test), but the source universe itself is only partly enumerated. Of 38 sections, 15 are enumerated, 2 are enumerated with a qualifier, 20 are partial, and 1 (the roadmap) is not enumerated.
  - *Target:* every in-scope section walked to its leaf articles.
  - *Operator decision (2026-12-04):* the Item 1 gap-fill pass was approved with partial sections recorded honestly rather than claimed as complete.
  - *Follow-up:* issue #185.
