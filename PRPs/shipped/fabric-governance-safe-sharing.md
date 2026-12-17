---
name: fabric-governance-safe-sharing
status: shipped
priority: P1
order: 1
depends_on: []
review: required
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-14
started: 2026-12-14
shipped: 2026-12-15
pr: 231
branch: feat/fabric-governance-safe-sharing
execution: session
max_lanes: 4
---

# PRP: Fabric governance and safe public sharing

## Goal
Ship a governance program for this repo so that a federal audience can see, in docs and in working demos, how Microsoft Fabric keeps PII and protected data from being exposed through shared dashboards. Three things ship: (a) docs that explain the public-sharing exposure pattern and the Fabric controls that prevent it (tags, sensitivity labels, DLP, protection policies, OneLake security, tenant settings, embed-code review); (b) one dedicated demo, a synthetic federal health reporting scenario that contrasts an over-wide semantic model with a governed, aggregate-only one and includes a local "model exposure scanner"; (c) governance built into the demo deployer, so every deployed demo can carry tags, a sensitivity label, endorsement, descriptions and OneLake security roles. Everything that changes the tenant is plan-only by default and is applied live only after the operator approves the printed plan.

**The pattern being addressed** (Microsoft Learn, Publish to web): viewing a report shared with Publish to web needs no authentication, and "anyone can access the underlying data in your model even if your report does not display it". A hidden column is not a protected column. The safe design is to publish a model that physically contains only data cleared for the public, and to use tenant controls so nothing else can be published.

**Positioning (operator, 2026-12-14).** The headline claim is: *a tenant configured correctly, with classification, labels and policies in place, would have identified that a report's model held protected information before or when it was shared.* Microsoft Learn supports this: a Purview DLP policy evaluates a semantic model for sensitive info types on publish, republish and refresh, and can show a policy tip, raise an alert or restrict access. The framing is shared responsibility: the reports in this pattern already ran on Power BI, so the message is never "the product would have stopped it" but "the controls and the visibility exist, and here is how to configure and operate them". Every control is stated as one of **blocks**, **alerts** or **describes**; identification is not the same as blocking, and the docs say so.

## Acceptance criteria
- [x] **AC1 Exposure docs.** `docs/features/public-sharing-exposure-controls.md` exists and covers: the mechanism (whole model is queryable, hidden columns included), the Publish to web tenant setting and its three modes, embed-code review (OneLake catalog > Govern > Configurations > Embed codes), activity-log audit (`PublishToWebReport`, `UpdatedAdminFeatureSwitch` / `PublishToWeb`), secure Embed as the alternative, the summary-only model design, and a pre-publish checklist. Every claim links to a Microsoft Learn URL from External references.
- [x] **AC2 Tags and labels docs.** `docs/features/fabric-tags.md` and `docs/features/sensitivity-labels-information-protection.md` exist. The labels page covers default, mandatory and programmatic labeling, downstream inheritance, DLP for Fabric and protection policies, and states the licensing and the preview/GA status of each as verified on Learn on the day of writing.
- [x] **AC3 Positioning page.** `docs/best-practices/security/preventing-public-data-exposure.md` exists, is linked from `docs/best-practices/index.md`, and maps each exposure failure mode to the Fabric control that addresses it, with an honest "what Fabric does not do for you" section.
- [x] **AC4 Microsoft Learn only, no agency.** No file cites external reporting (checked with a pattern file kept in gitignored `temp/`, see Validation gates), and no new or changed file names a real agency, state or county as having had an exposure.
- [x] **AC5 Scanner.** `exposure_scanner.py` reads a directory of TMDL files and reports, per table and column: sensitive-name matches (configurable patterns), hidden columns, and detail-grain tables (a table with a person-level key). Given the over-wide fixture it exits non-zero and lists every planted column; given the governed fixture it exits 0. No network, no new dependency.
- [x] **AC6 Demo group.** Group `operations/09-safe-public-sharing` passes `tests/test_fabric_capability_demos.py` and `tests/test_fabric_capability_coverage.py` unchanged in their assertions (only data they read may change), with at least 33 groups counted.
- [x] **AC7 Manifest governance block.** `manifest.parse()` accepts an optional top-level `governance:` block and raises `ManifestError` on any unknown key inside it, on more than 10 tags, on a tag name over 40 characters, and on `public_shareable: true` combined with a role or column list that marks any model table as restricted.
- [x] **AC8 Plan by default.** `python -m scripts.demo_deploy governance plan <id>` prints every intended call and makes none (asserted with a socket block). `governance apply <id>` is the only mutating path, writes a snapshot of the prior state before its first write, and `governance restore <id> --snapshot <file>` returns tags, descriptions and OneLake roles to that snapshot. `deploy` prints the governance step in its plan and applies it only with `--governance apply`.
- [x] **AC9 Role merge is safe.** Applying OneLake roles never removes a role the tool did not create; a test proves a pre-existing foreign role survives apply and restore.
- [x] **AC10 Defaults for all demos.** Every one of the 50 existing use-case ids resolves to a complete governance config through `governance_defaults.yaml` without any edit to its own manifest; a parametrized test covers all ids.
- [x] **AC11 Pre-share gate.** For a use case with `public_shareable: true`, `governance plan` runs the scanner over the model the deployer would build and fails if the scanner fails.
- [x] **AC12 Health use case.** Use case `public-health-safe-sharing` deploys in dry-run with a governed model that contains only aggregate tables; its person-level table exists only in the lakehouse and is marked restricted. Counts below 11 are suppressed in the aggregate gold table, and a unit test asserts it.
- [x] **AC13 Live smoke.** After operator approval: governance is applied to the `public-health-safe-sharing` workspace, read back, restored, re-applied, and then rolled out to the other Demo Hub workspaces. Evidence (call counts, read-backs, what needed the portal) is in Execution state. Anything not executed is said so in the docs.
- [x] **AC14 Honest labels.** Every new walkthrough and feature page states what was simulated locally, what was executed in Fabric (updated after Item 5), which capabilities are preview, and which need Purview licensing.
- [x] **AC15 Site and counts.** New pages are in `mkdocs.yml` nav and `docs/features/index.md`; `uv run mkdocs build` passes; `CLAUDE.md` counts are re-taken, not incremented by hand.
- [x] **AC16 Security scan.** Snyk Code on all new first-party Python: 0 new issues.
- [x] **AC17 Control matrix.** The positioning page has a table of every control with a type column (blocks / alerts / describes), the licence it needs, and a Learn link. It lists the documented blockers of Publish to web (tenant setting off or scoped to a group; tenant-level Private Link with public access blocked; a model using row-level security; shared and certified semantic models) and states that Learn does not list a sensitivity label or tag as a blocker.
- [x] **AC18 No access log.** The exposure page states, with the Learn citation, that Publish to web access is not logged for auditing, so absence of evidence of access is not evidence of absence, and that this is why prevention matters more than detection here.
- [x] **AC19 Estate sweep.** `exposure_sweep.py` joins the list of Publish to web embed codes to semantic model schemas from the metadata scanning API and scores each published model with the scanner's patterns. It runs offline over fixture JSON in tests and has a read-only live mode. Its output names the limits: models never refreshed return no columns, and models with object-level security return no schema.
- [x] **AC20 Safe publishing path.** The docs describe how to publish to the public on purpose: a dedicated, clearly named public workspace, an aggregate-only data product, an approval step, and a plain statement that small-cell suppression reduces but does not remove re-identification risk and that disclosure avoidance is a statistical review, not a product feature.
- [x] **AC21 Internal paths.** The docs cover the same "hidden is not protected" problem inside the organization (Build permission, Analyze in Excel, export, Copilot and data agents) and name object-level security as the column control in a semantic model, with its limit (it applies to Viewers only). The governed demo model carries an object-level security role, and a test asserts the role is present in the generated TMDL.
- [x] **AC22 Government cloud table.** A table gives availability in commercial, GCC, GCC High and DoD for: Publish to web, sensitivity labels, DLP for Fabric and Power BI, protection policies, tags, domains, OneLake security, the Govern tab, metadata scanning. Each cell is from a Learn page fetched on the day of writing, with the date; a cell Learn does not answer says "not stated on Microsoft Learn", never a guess.
- [x] **AC23 Licensing tiers.** A table separates what works with a Fabric licence alone (tenant settings, domains, tags, endorsement, OneLake security, the Govern tab, metadata scanning) from what needs Purview licensing (sensitivity labels, DLP, protection policies), with Learn links.
- [x] **AC24 Process.** A public-release approval checklist and an incident runbook (find, take down, assess, notify, prevent) exist as one best-practices page, written so an agency privacy office could adopt them.
- [x] **AC25 Own surface.** The scanner is run over every TMDL model committed in this repo (a test, with an allow-list where a finding is an intended synthetic column, each entry with a reason) and, in the live smoke, the sweep is run over the Demo Hub workspaces. Findings are recorded and fixed or explained.
- [x] **AC26 Live detection proof.** After operator approval: the over-wide model is deployed with synthetic data to one isolated workspace, owned by a user identity (not a service principal), never published to web; one DLP policy scoped to only that workspace detects the planted sensitive info types; the policy tip or alert is captured as evidence. If the tenant lacks the Purview licensing, this AC is recorded as not met with the reason, and the walkthrough stays marked not executed.

## Clarifications (decided)
| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Scope | Full program / docs + one demo / docs only | Full program (operator, 2026-12-14) |
| 2 | Live tenant changes | Build dry-run then ask / apply as I go / local only | Build dry-run, show the plan, apply only after approval (operator) |
| 3 | Sources | External reporting / Microsoft Learn only | Microsoft Learn only, no agency named (operator) |
| 4 | Demo scenario | Federal health / cross-agency / casino | Synthetic federal health (operator) |
| 5 | Priority | P1 next / P2 after backlog / P0 | P1, order 1 (operator) |
| 6 | Execution | Session reviewed 4 lanes / no review / 2 lanes | `session`, `review: required`, `max_lanes: 4` (operator) |
| 7 | Live smoke extent | One workspace then rest / new demo only / none | Health demo workspace first, verify and restore, then the other Demo Hub workspaces (operator) |
| 8 | How existing demos get governance | Edit all 50 manifests / central defaults file | Central `governance_defaults.yaml` with per-id overrides; avoids editing manifests owned by `use-case-report-upgrade` (author default) |
| 9 | Dry-run convention | Flag to dry-run / opt-in to apply | Plan is the default; `apply` is the explicit opt-in, matching `va_platform/governance.py` (author default) |
| 10 | Deploy the over-wide model live? | Yes for contrast / fixture only | Superseded by 13: deployed privately to one isolated workspace for the detection proof. Nothing is ever published to web |
| 11 | Endorsement | Automate / portal step | Portal checklist step unless a documented public API is found on Learn; no undocumented endpoints (author default) |
| 12 | Matrix `cutoff` (2026-12-05) blocks new rows | Back-date rows / raise cutoff | Raise `metadata.cutoff` to the real verification date; new rows carry their real `verified_on`; note in the audit page that earlier rows keep their own dates (author default) |
| 13 | Live proof of detection | Live isolated / walkthrough only / operator creates the policy | Live and isolated: over-wide model deployed privately plus one DLP policy scoped to that workspace, both in the approved change plan; falls back to walkthrough if Purview licensing is missing (operator, 2026-12-14) |
| 14 | Positioning | Product would have prevented it / shared responsibility | Shared responsibility, with the headline claim that a correctly configured tenant would have identified the protected data (operator) |
| 15 | Add the gaps raised in review | Add / leave out | Add all: control-type matrix, no-access-log point, estate sweep, safe publishing path, re-identification caveat, internal paths and object-level security, government cloud table, licensing tiers, process and runbook, own-surface scan (operator) |
| 16 | Hub profile `default` uses `usecases: all`, which would deploy the anti-pattern model | `hub: false` manifest key / separate folder / explicit id list | Optional top-level `hub: false` key, filtered in `hub.py`, with a test; `hub.py` joins Item 3's owned files (operator, 2026-12-14) |
| 17 | Identity used by the health scenario | Neutral program / keep the VA cohort naming | Neutral: the cohort code may be reused internally, but columns are `person_id` and the program is fictional; no VA or veteran wording in tables, manifests, notebooks or docs (operator, 2026-12-14) |
| 18 | Same-name foreign OneLake role | Replace by name (as `va_platform`) / refuse | Roles the tool creates carry a reserved name prefix; a foreign role is never replaced, and a name clash is an error. A preserved `DefaultReader` role can still expose restricted tables, and the docs say so (author default, approved with the plan) |
| 19 | AC7 (a public model may not contain a restricted table or column) conflicts with AC21 (the governed model carries an object-level security role) | Drop the role / weaken AC7 / split | Split: AC7 stays as written, because a public model must not need a role. AC21 is met by the role in the governed TMDL fixture and by the `model.py` generator tests; the docs say object-level security is an internal control. Confirmed (operator, 2026-12-14) |
| 20 | Small-cell rule | Suppress 1-10 / suppress below 11 | Suppress every count below 11, zero included, plus rates and complements that would reveal one. The current CMS LDS agreement bars cells "with a size of 1-10"; form CMS-R-0235L bars cells "less than 11" and percentages that reveal one. The demo takes the stricter reading (orchestrator, 2026-12-14) |

## Context manifest (curated codebase intelligence)

### Files that matter
- `scripts/demo_deploy/__main__.py` — CLI (`main` at 366, parser 370-431), `plan()` at 75, `deploy()` at 114, `_deploy_items` at 151. The governance step goes after `report.deploy_report`.
- `scripts/demo_deploy/manifest.py` — `parse` at 335 ignores unknown top-level keys; `_parse_visual` (240) and `_parse_report` (287) show the strict-key style to copy. `list_ids` at 454.
- `scripts/demo_deploy/fabric.py` — `API` (24), `PBI_API` (25), `token()` (126), `_request` (143), `call` (165), `pbi` (384), `items` (258), `find` (265). All REST goes through here.
- `scripts/demo_deploy/model.py` — `build_tmdl` (154) builds TMDL in memory from manifest measures and live columns; `model_definition` (196). The pre-share gate scans this output.
- `scripts/demo_deploy/usecases/_schema.yaml` — documentation only, no code reads it; still update it.
- `scripts/va_platform/governance.py` — prior art for descriptions (`PATCH workspaces/{ws}/items/{id}`, 362), OneLake roles (`GET`/`PUT .../dataAccessRoles`, 232 and 273, with `?dryRun=true` pre-check at 275), tags (`GET admin/tags` 299, `POST admin/tags/bulkCreateTags` 312, `POST .../applyTags` 330), `merge_roles` (208). Tests: `validation/unit_tests/va/test_va_platform_governance.py`.
- `scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/` — template group. `cloud_smoke.py`: `MUTATIONS` 74, `PORTAL_STEPS` 76, `planned_lines` 84, `load_scope` 253, `execute` 290, `main` 296.
- `tests/test_fabric_capability_demos.py`, `tests/test_fabric_capability_coverage.py` — the contract the new group must meet.
- `docs/validation/fabric-capability-coverage.yaml` — matrix; enums at 17-57; `demo_group` registry block.
- `docs/features/fabric-policies-and-connection-governance.md:1-5` — feature page header style.
- `docs/tutorials/07-governance-purview/README.md` — label section at 643, stale "Period: Q4 2024" at 751.
- `data_generation/generators/base_generator.py` — `hash_value` 259 (salt required, 272-277), `mask_ssn` 286, `synthetic_ssn` 333.
- `data_generation/generators/va/_dims.py:166` — synthetic cohort, reusable internally for the health scenario (Clarification 17: output columns use `person_id`).

### Patterns to match
- Strict nested-key validation: `scripts/demo_deploy/manifest.py:240-300`.
- Plan-then-apply Api wrapper: `scripts/va_platform/_common.py:98-130` (prints `[dry-run] METHOD path`, returns `(0, {})`).
- Role merge that preserves foreign roles: `scripts/va_platform/governance.py:208-290`.
- CLI test style: `tests/test_demo_deploy_cli.py:17-27` (monkeypatch, capsys, `main([...])` exit codes).
- Manifest mutation tests expecting `ManifestError`: `tests/test_demo_deploy_manifest.py`.
- Capability group scripts and walkthrough: `operations/governance-catalog-policies/` and `docs/tutorials/capability-refresh/operations/02-governance-catalog-policies/{README,TEST_PLAN}.md`.
- Third-party disclaimer admonition (only if a non-Microsoft vendor is named): `docs/features/database-hub.md:25-26`.

### Conventions
- Capability group: `preflight.py`, `generate_sample_inputs.py` (run twice with `--out` must be byte-identical; no PII; needs `FABRIC_POC_HASH_SALT`), `local_validation.py --inputs` exits 0, `cloud_smoke.py` exits 0 with no args, `--execute` without `--scope-file` exits non-zero, `preflight.py` exits non-zero with no env.
- README headings (substring, case-insensitive): business use case, prerequisites, error recovery, cost bounds, cleanup, related. Body must mention: permission, expected, local simulation, portal. TEST_PLAN headings: local, portal, cloud smoke. Both pages show "not executed in Fabric" in the first 60 lines; the README says "preview" if any of its matrix rows is public-preview.
- Static checks on demo code: no `dbutils`, no `/tmp` path, no unbounded `while True`, no secret-shaped literal, any DELETE needs exact-id gating plus an opt-in flag.
- Matrix row: 17 keys, `execution_evidence: not-executed-in-fabric`, `published_urls` under `https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/`, official host from the allow-list; each `demo_group` slug must appear in `docs/validation/fabric-capability-ownership.md`; any `path:line` cited in `gap_detail` / `action_reason` must exist.
- Python: snake_case, type hints, dataclasses; ruff and mypy are blocking in CI for `scripts/demo_deploy/` and `scripts/demos/fabric-capability-refresh/`.
- Commits: Conventional Commits. Scratch in `temp/`.

### Gotchas
1. `demo_deploy` must not import `va_platform` (the import direction is the other way, and `_common` hardcodes VA workspace names). Copy the logic into `scripts/demo_deploy/governance.py`; do not move or edit `va_platform`.
2. `apply_roles` style PUT replaces the whole role set. Always read first, merge, and keep foreign roles. The `?dryRun=true` pre-check depends on the API accepting it; treat a 4xx on the pre-check as "skip pre-check", not as success.
3. Sensitivity labels: the admin APIs need a Fabric administrator, the label must be in the caller's label policy, and the limit is 25 requests per hour (up to 2,000 items each). The deploy service principal is a capacity contributor, not a Fabric admin, so labels and tag creation are an operator-identity step. Batch all items into one request per label.
4. Label GUIDs and tag ids are tenant-specific. Read them from an untracked `temp/governance.local.yaml` or environment variables. Never commit a GUID (the hygiene grep in Validation gates checks).
5. Tags: up to 10 per item and per workspace, names up to 40 characters, tenant-level creation needs a Fabric admin. Tag icons can take hours to appear, so verify by API read-back, not by the portal.
6. Publish to web is not supported for a model that uses row-level security, so RLS is not the control for a public model. The public model must simply not contain restricted data.
7. Azure resource tags (`infra/cost-tags.json`) are not Fabric tags. Do not mix them in docs or code.
8. Scanner fixtures must live under the demo group, not `docs/reports/semantic-model/` (a push there triggers `deploy-fabric.yml`). Any directory walk must skip `site/` and `.claude/worktrees/`.
9. `run-tests.ps1 -Fast` does not run `tests/test_demo_deploy_*.py` or the capability tests. Run them explicitly (Validation gates). Use bare `python -m pytest` for demo_deploy tests; a live deploy under `uv run` fails at the model step (no pyodbc).
10. The tenant has Private Link: Fabric API calls from inside Spark fail. All governance calls run from the workstation.
11. Merging to `main` auto-publishes the Pages site for any change under `docs/**`, `mkdocs.yml` or `CHANGELOG.md`. Merging is the operator's call.
12. `prp_index.py worktree` hardcodes `origin/master`; pre-create `feat/fabric-governance-safe-sharing` from `origin/main`, `--unset-upstream`, rerun. Confirm with `git worktree list`.
13. `CLAUDE.md` says 455 matrix rows; the file has 457. Recount, do not add to the stale number.
14. `az` default subscription can switch mid-session; re-check before any live call.
15. DLP does not evaluate a semantic model when the publish or refresh is started by a service principal, or when the model owner is a service principal (Learn, DLP get started). The deployer runs as a service principal, so the detection-proof model must be published and owned by a user identity, and the docs must tell customers that service-principal-owned models are outside DLP evaluation.
16. DLP evaluation consumes capacity and is billed under the Purview billing model. Scope the policy to the one workspace.
17. DLP "restrict access" limits access for users; Learn does not say what it does to an existing anonymous embed code. Do not claim it closes a Publish to web link. Nothing in this PRP publishes to web to find out.
18. Object-level security applies to workspace Viewers only; Admin, Member and Contributor bypass it. Models with object-level security return no table or column metadata from the scanner API, so the estate sweep reports them as "schema unavailable", not as clean.
19. The scanner API returns table and column names only for models that have been refreshed or republished, and needs a Fabric administrator (or a service principal allowed by the admin API tenant setting). It needs no extra licence.
20. The Fabric GCC High page lists "Sensitivity label and share item" under governance and says items not listed are not available. Do not assume tags, domains or the Govern tab exist there; AC22 cells come from Learn or say "not stated".
21. Publish to web is greyed out tenant-wide when public internet access is blocked through tenant-level Private Link. This demo tenant has Private Link, so `--assess` may report the setting as unavailable; that is a valid finding, not an error.
22. Purview validates SSN number ranges, and this repo's 900-series synthetic SSNs are deliberately invalid, so the U.S. SSN type may not match them. The over-wide data therefore also carries the card industry's published test card numbers (they pass the checksum and belong to nobody) with a card type and expiry beside them. AC26 counts on the card-number type.
23. DLP also evaluates a lakehouse when its data changes, and the service principal exclusion is documented for semantic models only. The detection proof can therefore show a lakehouse match as well as a model match. Learn lists DirectQuery and live connection as unsupported and does not mention Direct Lake either way.
24. The deployer's model contains exactly the manifest's `gold_tables`, and the offline gate sees only columns the manifest names. A `public_shareable` use case must reference at least one column from every model table, or the gate fails closed with `unscannable-table`.

### External references
- Publish to web (mechanism warning, limitations): https://learn.microsoft.com/power-bi/collaborate-share/service-publish-to-web
- Publish to web tenant setting: https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing#publish-to-web
- Manage embed codes: https://learn.microsoft.com/fabric/admin/service-admin-portal-embed-codes
- Embed-code audit and review process: https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-tenant-administration#govern-the-power-bi-service
- Content creator security planning (dedicated public-publishing group): https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-security-content-creator-planning#create-and-publish-content
- Secure embed: https://learn.microsoft.com/power-bi/collaborate-share/service-embed-secure
- Get started with Fabric governance: https://learn.microsoft.com/fabric/governance/get-started-with-fabric-governance
- OneLake catalog Govern tab: https://learn.microsoft.com/fabric/governance/onelake-catalog-govern
- Tags overview, define, apply: https://learn.microsoft.com/fabric/governance/tags-overview , https://learn.microsoft.com/fabric/governance/tags-define , https://learn.microsoft.com/fabric/governance/tags-apply
- Tags REST: https://learn.microsoft.com/rest/api/fabric/admin/tags , https://learn.microsoft.com/rest/api/fabric/core/tags/apply-tags , https://learn.microsoft.com/rest/api/fabric/core/workspaces/apply-workspace-tags
- Information protection in Fabric (capability table, inheritance limits): https://learn.microsoft.com/fabric/governance/information-protection
- Set or remove labels by admin API (limits): https://learn.microsoft.com/fabric/governance/service-security-sensitivity-label-inheritance-set-remove-api ; https://learn.microsoft.com/rest/api/fabric/admin/labels/bulk-set-labels
- Enable labels, licensing: https://learn.microsoft.com/fabric/enterprise/powerbi/service-security-enable-data-sensitivity-labels
- Protection policies: https://learn.microsoft.com/fabric/governance/protection-policies-overview
- DLP for Fabric: https://learn.microsoft.com/fabric/governance/data-loss-prevention-configure
- Endorsement: https://learn.microsoft.com/fabric/fundamentals/endorsement-promote-certify
- OneLake security: https://learn.microsoft.com/fabric/onelake/security/get-started-onelake-security
- DLP for Fabric and Power BI (what is evaluated and when, actions, item types, service principal exclusion): https://learn.microsoft.com/purview/dlp-powerbi-get-started
- DLP walkthrough to adapt: https://learn.microsoft.com/purview/dlp-create-policy-powerbi-cc-numbers
- Respond to and monitor DLP matches: https://learn.microsoft.com/fabric/governance/data-loss-prevention-respond , https://learn.microsoft.com/fabric/governance/data-loss-prevention-monitor
- DLP planning for Power BI (sensitive info types): https://learn.microsoft.com/power-bi/guidance/powerbi-implementation-planning-data-loss-prevention
- Object-level security: https://learn.microsoft.com/fabric/security/service-admin-object-level-security
- Metadata scanning (limits, licensing): https://learn.microsoft.com/fabric/governance/metadata-scanning-run , https://learn.microsoft.com/fabric/governance/metadata-scanning-overview
- Power BI for US government (feature table for GCC, GCC High, DoD): https://learn.microsoft.com/fabric/enterprise/powerbi/service-government-us-overview#power-bi-feature-availability
- Fabric in GCC High (feature list, API endpoints): https://learn.microsoft.com/fabric/enterprise/us-government-community-cloud-high
- Sensitivity labels supported clouds: https://learn.microsoft.com/fabric/enterprise/powerbi/service-security-sensitivity-label-overview
- Private Link and Publish to web: https://learn.microsoft.com/fabric/security/security-private-links-overview

## Implementation blueprint

### Item 1 — Exposure scanner and `safe-public-sharing` demo group  [P]
- Deliverable: group `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/` with the four required scripts, `exposure_scanner.py`, two TMDL fixtures (`fixtures/over_wide/`, `fixtures/governed/`) describing a synthetic health reporting model, and `sample_inputs/README.md`. Walkthrough `docs/tutorials/capability-refresh/operations/09-safe-public-sharing/{README,TEST_PLAN}.md`. Matrix rows for Publish to web / embed-code governance and the pre-publish model review, registered under the new `demo_group`. `cloud_smoke.py --assess` is read-only: it reads the Publish to web tenant setting and lists embed codes where the caller is allowed, and reports "needs admin" otherwise. `MUTATIONS` stays empty. Also `exposure_sweep.py` (AC19): joins embed codes to scanner API schemas and scores them with the scanner; offline over fixture JSON by default, read-only live mode behind `--assess --admin`. The governed fixture carries an object-level security role. A test runs the scanner over every committed TMDL model in the repo with a reasoned allow-list (AC25).
- Owned files (may edit): `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/**`, `scripts/demos/fabric-capability-refresh/operations/README.md`, `docs/tutorials/capability-refresh/operations/09-safe-public-sharing/**`, `docs/tutorials/capability-refresh/operations/index.md`, `docs/validation/fabric-capability-coverage.yaml`, `docs/validation/fabric-capability-ownership.md`, `docs/validation/fabric-capability-audit.md`, `tests/test_demo_deploy_exposure_scanner.py`.
- Must NOT touch: `scripts/demo_deploy/**`, `mkdocs.yml`, `docs/features/**`, `docs/reports/semantic-model/**`, the two capability contract tests.
- Depends on: none.
- Acceptance criteria: AC5, AC6, AC19, AC25 (repo half); the walkthrough meets AC14; Clarification 12 applied to the matrix.
- Scanner interface (fixed before Wave 1): `exposure_scanner.py` in the demo group exposes `scan(tmdl_files: dict[str, str]) -> ScanResult` with `.ok: bool` and `.findings`. `governance.py` loads it by file path; the demo group never imports `scripts.demo_deploy`.
- Pattern references: `operations/governance-catalog-policies/` (all four scripts), walkthrough `02-governance-catalog-policies`, Conventions, Gotchas 6-8.

### Item 2 — Governance docs  [P]
- Deliverable: `docs/features/public-sharing-exposure-controls.md`, `docs/features/fabric-tags.md`, `docs/features/sensitivity-labels-information-protection.md`, `docs/best-practices/security/preventing-public-data-exposure.md`; an "Export and sharing" expansion in `docs/features/tenant-settings-reference.md`; a link from `docs/best-practices/security/onelake-defense-in-depth.md:60`; refresh of tutorial 07 (label section, remove the stale period footer, point to the new pages). Verify each capability's status on Learn on the day of writing and record the date on the page. The positioning page leads with the headline claim and shared-responsibility framing and holds the control matrix (AC17), the licensing tiers (AC23) and the internal-paths section (AC21). The exposure page holds the no-access-log point (AC18) and the safe publishing path (AC20). The labels page holds the government cloud table (AC22) and the DLP detection walkthrough, including the service principal exclusion. A fifth page, `docs/best-practices/security/public-release-approval-and-incident-runbook.md`, covers AC24.
- Owned files (may edit): the five new pages, `docs/features/tenant-settings-reference.md`, `docs/best-practices/security/onelake-defense-in-depth.md`, `docs/best-practices/index.md`, `docs/tutorials/07-governance-purview/README.md`.
- Must NOT touch: `mkdocs.yml`, `docs/features/index.md`, `docs/features/whats-new.md`, `docs/validation/**`, any code.
- Depends on: none.
- Acceptance criteria: AC1, AC2, AC3, AC4, AC14, AC17, AC18, AC20, AC21 (docs half), AC22, AC23, AC24.
- Pattern references: feature header `docs/features/fabric-policies-and-connection-governance.md:1-5`; External references; Gotchas 5-7.

### Item 3 — Governance in the demo deployer  [P]
- Deliverable: `scripts/demo_deploy/governance.py` (dataclass config, resolve defaults plus overrides, plan, apply with snapshot, restore, read-back; tags, descriptions, OneLake roles, sensitivity label via the admin API, endorsement as a printed portal step per Clarification 11); `scripts/demo_deploy/governance_defaults.yaml`; strict `governance:` parsing in `manifest.py`; `governance plan|apply|restore|scan` subcommand and `--governance plan|apply` on `deploy` in `__main__.py`; a copy of the scanner is not made, `governance.py` loads the scanner by file path from the demo group.
- Also: optional top-level `hub: false` manifest key and the matching filter in `hub.py:load_profile` (Clarification 16), with a test.
- Also: `model.py` emits an object-level security role into the generated TMDL when the `governance:` block lists restricted model columns or tables (AC21), with a test in `tests/test_demo_deploy_model.py`.
- Owned files (may edit): `scripts/demo_deploy/hub.py`, `scripts/demo_deploy/governance.py`, `scripts/demo_deploy/governance_defaults.yaml`, `scripts/demo_deploy/manifest.py`, `scripts/demo_deploy/model.py`, `tests/test_demo_deploy_model.py`, `scripts/demo_deploy/__main__.py`, `scripts/demo_deploy/usecases/_schema.yaml`, `scripts/demo_deploy/README.md`, `tests/test_demo_deploy_governance.py`, `tests/test_demo_deploy_manifest.py`, `tests/test_demo_deploy_cli.py`.
- Must NOT touch: any existing `usecases/<id>.yaml`, `scripts/va_platform/**`, `hub_catalog.py`.
- Depends on: none (AC11 wiring needs Item 1's scanner interface: agree the function signature `scan(tmdl_files: dict[str, str]) -> ScanResult` before starting; integration is verified in Item 4).
- Acceptance criteria: AC7, AC8, AC9, AC10, AC21 (code half); ruff and mypy clean.
- Pattern references: `manifest.py:240-300`; `va_platform/_common.py:98-130`; `va_platform/governance.py:208-362`; `tests/test_demo_deploy_cli.py:17-27`; Gotchas 1-5.

### Item 4 — `public-health-safe-sharing` use case
- Deliverable: a generator for synthetic health reporting data (cohort code reused internally, neutral `person_id` naming per Clarification 17; 900-series identifiers; salted hashes), bronze/silver/gold notebooks, and `scripts/demo_deploy/usecases/public-health-safe-sharing.yaml` with an explicit `governance:` block (`public_shareable: true` on the aggregate model, restricted person-level table, column-hidden role, tags, label name). Gold aggregate applies small-cell suppression (counts below 11; confirm the threshold against the CMS cell-size suppression policy and cite it in the notebook). Verifies AC11 end to end in dry-run. A second manifest, `public-health-overwide-antipattern.yaml`, builds the over-wide model from the same data for the detection proof: `public_shareable: false`, a description that says it is a deliberate anti-pattern, and `hub: false` so `hub up` never deploys it.
- Owned files (may edit): `scripts/demo_deploy/usecases/public-health-overwide-antipattern.yaml`, `data_generation/generators/va/public_health_reporting.py` (or the nearest fitting generator directory), its unit test under `validation/unit_tests/`, `notebooks/bronze/*public_health*`, `notebooks/silver/*public_health*`, `notebooks/gold/*public_health*`, `scripts/demo_deploy/usecases/public-health-safe-sharing.yaml`, `docs/use-cases/governance/public-health-safe-sharing.md`.
- Must NOT touch: other use-case manifests, `scripts/demo_deploy/*.py`.
- Depends on: Items 1 and 3.
- Acceptance criteria: AC11, AC12; `python -m scripts.demo_deploy deploy public-health-safe-sharing --dry-run` and `governance plan public-health-safe-sharing` both exit 0 and the plan lists the restricted table, roles, tags and label.
- Pattern references: an existing `va-*` manifest and its generator; `notebooks/bronze/01_bronze_slot_telemetry.py`; `base_generator.py:259-345`.

### Item 5 — Site integration and counts
- Deliverable: `mkdocs.yml` nav entries (features near 456, security best practices near 335-349, operations group 09 after 666), rows in `docs/features/index.md`, an entry in `docs/features/whats-new.md`, `CHANGELOG.md`, recounted numbers in `CLAUDE.md` and `README.md`, and a governance section in `docs/demo-hub/` describing plan/apply/restore.
- Owned files (may edit): `mkdocs.yml`, `docs/features/index.md`, `docs/features/whats-new.md`, `CHANGELOG.md`, `CLAUDE.md`, `README.md`, `docs/demo-hub/*.md`.
- Must NOT touch: code.
- Depends on: Items 1-4.
- Acceptance criteria: AC15; `uv run mkdocs build` passes; documentation contract tests pass.
- Pattern references: `mkdocs.yml:369-467, 557-666`; `docs/features/index.md:389-421`.

### Item 6 — Operator-approved live smoke and rollout
- Deliverable: run in this order, stopping where marked.
  1. Deploy `public-health-safe-sharing` to a new workspace (normal deploy, no governance).
  2. Produce `temp/governance-plan.md`: the exact calls for that workspace and for every other Demo Hub workspace, grouped by identity needed (service principal versus Fabric admin), plus the portal-only steps. **STOP: ask the operator to approve this plan.**
  3. Apply to the health workspace. Read back tags, descriptions, roles and label by API.
  4. `governance restore` from the snapshot; read back; re-apply.
  5. **STOP: ask the operator before rollout.** Apply to the remaining Demo Hub workspaces; read back each.
  5a. Estate sweep (read-only, Fabric administrator identity): run `exposure_sweep.py --assess --admin` over the Demo Hub workspaces; record findings (AC25).
  5b. Detection proof (AC26; in the plan approved at step 2). Check Purview licensing first; if missing, record and skip. Otherwise: deploy `public-health-overwide-antipattern` to its own isolated workspace; the operator takes ownership of the model and refreshes it (Gotcha 15); create one DLP policy scoped to that workspace for the planted sensitive info types, with policy tip and alert actions; capture the detection. **STOP: ask the operator whether to keep or remove the policy and the workspace.**
  6. Record evidence; update the "executed in Fabric" statements in the walkthrough and feature pages to match exactly what ran.
- Owned files (may edit): `docs/tutorials/capability-refresh/operations/09-safe-public-sharing/README.md`, `docs/features/public-sharing-exposure-controls.md`, `docs/demo-hub/*.md`, this PRP's Execution state.
- Must NOT touch: tenant settings (Publish to web, information protection) — read-only; protection policies are documented, not created; the only DLP policy is the one in step 5b, scoped to the isolated workspace; nothing is published to web.
- Depends on: Items 1, 3, 4, 5.
- Acceptance criteria: AC13, AC14, AC25 (live half), AC26.
- Pattern references: `PRPs/shipped/demo-hub-followups.md` Live smoke and Execution state evidence format; Gotchas 2-5, 10, 14.

## Owned files (all items)
- `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/**`
- `scripts/demos/fabric-capability-refresh/operations/README.md`
- `docs/tutorials/capability-refresh/operations/09-safe-public-sharing/**`
- `docs/tutorials/capability-refresh/operations/index.md`
- `docs/validation/fabric-capability-coverage.yaml`
- `docs/validation/fabric-capability-ownership.md`
- `docs/validation/fabric-capability-audit.md`
- `tests/test_demo_deploy_exposure_scanner.py`
- `docs/features/public-sharing-exposure-controls.md`
- `docs/features/fabric-tags.md`
- `docs/features/sensitivity-labels-information-protection.md`
- `docs/features/tenant-settings-reference.md`
- `docs/features/index.md`
- `docs/features/whats-new.md`
- `docs/best-practices/security/preventing-public-data-exposure.md`
- `docs/best-practices/security/onelake-defense-in-depth.md`
- `docs/best-practices/index.md`
- `docs/tutorials/07-governance-purview/README.md`
- `scripts/demo_deploy/hub.py`
- `scripts/demo_deploy/governance.py`
- `scripts/demo_deploy/governance_defaults.yaml`
- `scripts/demo_deploy/manifest.py`
- `scripts/demo_deploy/__main__.py`
- `scripts/demo_deploy/usecases/_schema.yaml`
- `scripts/demo_deploy/usecases/public-health-safe-sharing.yaml`
- `scripts/demo_deploy/usecases/public-health-overwide-antipattern.yaml`
- `scripts/demo_deploy/model.py`
- `tests/test_demo_deploy_model.py`
- `docs/best-practices/security/public-release-approval-and-incident-runbook.md`
- `scripts/demo_deploy/README.md`
- `tests/test_demo_deploy_governance.py`
- `tests/test_demo_deploy_manifest.py`
- `tests/test_demo_deploy_cli.py`
- `data_generation/generators/va/public_health_reporting.py`
- `validation/unit_tests/va/test_public_health_reporting.py`
- `notebooks/bronze/*public_health*`
- `notebooks/silver/*public_health*`
- `notebooks/gold/*public_health*`
- `docs/use-cases/governance/public-health-safe-sharing.md`
- `docs/demo-hub/*.md`
- `mkdocs.yml`
- `CHANGELOG.md`
- `CLAUDE.md`
- `README.md`
- `PRPs/active/fabric-governance-safe-sharing.md`

## Validation gates
```bash
# Default fast gate
powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast

# Items 1, 3, 4 (bare python for demo_deploy tests: Gotcha 9)
python -m pytest tests/test_demo_deploy_*.py --noconftest -q
uv run pytest tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --noconftest -q
uv run pytest tests/test_documentation_contracts.py tests/test_maintenance_contract.py tests/test_use_case_contracts.py --noconftest -q
# Also after Item 3: va_platform calls demo_deploy.model (needs FABRIC_POC_HASH_SALT set to any test value)
python -m pytest validation/unit_tests/va validation/unit_tests/demo_hub -q
python -m mypy --python-version 3.11 scripts/demo_deploy/ --ignore-missing-imports --namespace-packages --explicit-package-bases
uv run ruff check scripts/demo_deploy/ scripts/demos/fabric-capability-refresh/ tests/test_demo_deploy_exposure_scanner.py tests/test_demo_deploy_governance.py
uv run ruff format --check scripts/demo_deploy/ scripts/demos/fabric-capability-refresh/

# Dry-run behaviour
python -m scripts.demo_deploy deploy public-health-safe-sharing --dry-run
python -m scripts.demo_deploy governance plan public-health-safe-sharing
python -m scripts.demo_deploy governance plan casino

# Docs
uv run mkdocs build

# AC4 and hygiene: both expect no output / 0
grep -rniE -f temp/fabric-governance-safe-sharing/ac4-pattern.txt docs scripts tests data_generation notebooks PRPs CHANGELOG.md README.md
git diff origin/main...HEAD | grep -E '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}' | grep -vc '00000000-0000-0000-0000-'
gitleaks detect --source . --log-opts="origin/main..HEAD" --no-banner --redact
```
Snyk Code (MCP `snyk_code_scan`) on `scripts/demo_deploy/governance.py`, `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/`, and the new generator: 0 new issues.

## Live smoke
**Required** (Item 6). It changes item metadata, OneLake roles and labels in the demo tenant.
- **Orchestrator:** the deploy of the health use case; `governance plan`, `apply`, `restore`; API read-backs; the read-only `--assess` of the Publish to web setting and embed codes; evidence capture.
- **Operator:** sign-in and MFA if prompted; any step that needs a Fabric administrator identity (tenant tag creation, label assignment) run from a ready-made `temp/*.ps1`; endorsement in the portal if no API exists; a yes at each STOP in Item 6.
- **Budget:** the existing capacity at its current size, never scaled. One Spark-heavy deploy at a time. Label API: at most 4 requests in the whole smoke (limit is 25 per hour).
- **Detection proof:** one isolated workspace, synthetic data only, one DLP policy scoped to that workspace, created only after the plan is approved; the operator decides at the end whether both stay.
- **Never:** enable or change the Publish to web tenant setting; create a Publish to web embed code; create a protection policy, or any DLP policy other than the one scoped to the isolated workspace; add the over-wide model to a hub profile; delete a workspace or a tag that this PRP did not create.
- **Locks:** `VA - *` and other non-hub workspaces are read-only until the rollout STOP is approved.

## CI parity
- CI (`run-tests.yml`) already runs `tests/test_demo_deploy_*.py`, both capability contract tests, ruff over `scripts/demo_deploy/` and the demo bundles, and mypy over `scripts/demo_deploy/`. Top-level `tests/` is not in pytest `testpaths`, so the scanner tests are named `tests/test_demo_deploy_exposure_scanner.py`: the existing glob picks them up and no workflow edit is needed.
- The local fast gate does not run these; the explicit commands above do.
- `docs.yml` publishes on merge to `main`; `deploy-fabric.yml` also triggers on `notebooks/**`, so merging Item 4's notebooks runs it once in its default dry-run mode (it deploys nothing). Do not touch `docs/reports/semantic-model/**` (Gotcha 8).
- `scripts/ci_parity.py` does not exist in this repo: compare Node and Python versions by hand.
- Draft PR at the first merged item.

## Constants mirroring ACs
| Constant (file) | AC | Test that asserts it |
|-----------------|----|----------------------|
| Max 10 tags, 40-character tag names (`governance.py`) | AC7 | `test_demo_deploy_governance.py::test_tag_limits` |
| Allowed `governance:` keys (`manifest.py`) | AC7 | `test_demo_deploy_manifest.py` mutation cases |
| Small-cell threshold 11 (gold notebook and generator test) | AC12 | `test_public_health_reporting.py::test_small_cells_suppressed` |
| Sensitive-name patterns (`exposure_scanner.py`) | AC5 | `test_demo_deploy_exposure_scanner.py::test_fixtures` |
| Plan makes zero network calls | AC8 | `test_demo_deploy_governance.py::test_plan_makes_no_calls` |
| All 50 ids resolve a config | AC10 | `test_demo_deploy_governance.py::test_defaults_cover_every_use_case` |

## Close-out checklist
- [x] Every AC is ticked with evidence, or deferred with a reason.
- [x] Docs state exactly what ran in Fabric and what did not.
- [x] No GUID, token or tenant id is in the diff.
- [x] `temp/governance-plan.md` approval and each STOP answer are recorded in Execution state.
- [x] Follow-up issues opened for anything deferred (endorsement API, DLP and protection-policy automation, hub catalog showing governance badges).
- [x] `prp_index.py build` and `check` are clean, and the PRP is moved to `shipped/` with `shipped:` and `pr:`.

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed (8-12 are stated author defaults)
- [x] Owned files are glob-precise (they feed the overlap check)
- [x] The live smoke is decided

## Execution state
| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 1 | merged | worktree-agent-a57dacafb14160b35 | sonnet | 113 scanner (3.11 + 3.13) + 300 contract tests; rework confirmed by replaying the findings; merged f6e8ee3 | 2026-12-14 |
| 2 | merged | worktree-agent-a747c44ac65f8b30a | sonnet | review approved; 191 doc tests; mkdocs build clean; merged 2188016 | 2026-12-14 |
| 3 | merged | worktree-agent-ab2facd0a51e9371f | sonnet | 236 + 270 tests, mypy, ruff pass; review rework confirmed; merged d250d82 | 2026-12-14 |
| 4 | merged | worktree-agent-a047cf7a600174423 | sonnet | 819 + 1428 tests; governed model passes the gate, over-wide fails it; review blocker (matrix title) fixed with a test; merged 44d1dde | 2026-12-14 |
| 5 | merged | worktree-agent-a789919e87a4fe64a | sonnet | strict mkdocs build and 194 doc tests pass; two review blockers (missing link, stale count) fixed; merged 6442daa | 2026-12-14 |
| 6 | merged | feat/fabric-governance-safe-sharing | opus | STOP 1 (2026-12-14): stages A and B approved. Stage A done live: deploy, 6 tags created, apply (descriptions, tags, 1 role, label on 4 items, all read back), restore equals the prior state except labels (documented), re-apply equals the first apply, DefaultReader kept. Found and fixed: a parent label as default; the model label and tags on a lakehouse with person-level data (live label corrected with approval). STOP 2: rollout approved for the 22 single-demo workspaces (descriptions and tags only; VA and labels left out) and DONE: 22 of 22 read back, 4 tagged items each, 0 labels, 0 VA items touched, one snapshot per workspace. Stage B: over-wide model deployed (user-owned, one member), one DLP policy created for that workspace only (card number medium confidence, SSN medium; tip and alert). Sweep live: 0 embed codes; what-if over 37 demo reports: 2 exposed (over-wide; va-population-health-synthea patient_id, synthetic), 9 clean (incl. governed), 26 schema unavailable. Docs updated with a single live-evidence table (merged ab170a5). STOP 3 (2026-12-14): the DLP policy still showed "Sync in progress" after ~1 h with 0 rules triggered; operator chose to pause the capacity and retry next session (paused 2026-12-15T00:33Z). DLP RESULT (2026-12-15): policy shows Sync completed; capacity resumed 18:14Z, model refreshed as the user 18:16Z, capacity paused again 18:25Z (F8, never scaled). Policy tip "Sensitive info detected" on lh_bronze, lh_silver and lh_gold; lh_gold details name Credit Card Number with the custom tip. No tip on the semantic model after ~10 min and no alert in DLP > Alerts. FINAL STOP answered: KEEP the policy and the isolated workspace. Operator also approved turning on tenant auditing and one alert retest: "Start recording user and admin activity" clicked in Purview > Audit ~18:40Z, but the portal could not read the status. RETEST: Exchange Online reads auditing as on. Capacity resumed 19:45Z, isolated pipeline and refresh completed 19:59Z, 15 min allowed, paused 20:14Z (F8). Same tips on the three lakehouses, no model tip, 0 alerts. Rule checked: enabled, distribution success, alert on every match. The audit log search ran and returned 0 records of any kind. Follow-up #232 | 2026-12-15 |

## Completion note
**Shipped 2026-12-15.** PR #231, branch `feat/fabric-governance-safe-sharing`. Item merges: f6e8ee3, 2188016, d250d82, 44d1dde, 6442daa, ab170a5.

### Evidence at close (2026-12-15)
- All gates rerun on the final branch: 362 deployer, 276 capability, 273 documentation and 881 VA and hub tests passed (2 skipped). mypy, ruff, gitleaks, both dry-run plans and the AC4 search are clean.
- **AC16:** Snyk Code reports nothing in the new Python files. The 13 findings in `scripts/demo_deploy/` and 1 in `claims_forms.py` are on lines already on `main`.
- **AC13:** the rollout covered the 22 single-demo workspaces, with descriptions and tags only. The operator left out labels and the shared-lakehouse workspaces at STOP 2.
- **AC26:** met by the policy tip, which named Credit Card Number on `lh_gold`. The SSN type was not reported there, as expected for 900-series values.

### Deviations
- The default label was a parent label, and the model's label and tags also landed on the lakehouse. Both were found by the live run and fixed.
- The over-wide model was refreshed through the API as the signed-in user, not in the portal.
- Tenant auditing was requested from the Purview portal, with the operator's approval. Whether it was already on is not known.

### Kept by operator decision (2026-12-15)
The DLP policy and the isolated workspace stay, for live demonstrations. The capacity is paused.

### Follow-ups
- #232: no Purview alert and no tip on the semantic model.
- #233: endorsement, DLP and protection-policy automation, and governance state in the hub catalog.
