---
name: demo-governance-automation
status: shipped
priority: P2
order: 2
depends_on: []
review: required
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-17
issues: [233, 232]
execution: session
started: 2026-12-17
branch: feat/demo-governance-automation
max_lanes: 3
allow_parallel: true
shipped: 2026-12-18
pr: 246
---

# PRP: Governance automation for the demos, governance state in the hub, and the DLP evidence

## Goal
PRP `fabric-governance-safe-sharing` (PR #231) automated tags, descriptions, roles and sensitivity labels for the demo workspaces, but left three steps manual: endorsement is printed as a portal step, the one DLP policy was created by hand, and the Demo Hub does not show a demo's governance state (#233). Its live DLP proof is also incomplete: the policy tip appeared on the lakehouses, but no Purview alert and no tip on the Direct Lake semantic model were seen (#232). This PRP adds a DLP tool that plans by default and can apply the demo policy through Security & Compliance PowerShell, confirms that endorsement has no supported API and keeps it as a checklist step, shows tags, label and shareability on each hub card, and settles the two open DLP results with live checks. The audience is the operator, who runs the demos, and the people the hub shows them to.

## Acceptance criteria
- [x] **AC1. DLP is plan-by-default code.** `python -m scripts.demo_deploy.dlp plan` prints the policy and rule it would create or change for the demo workspace and makes no network call; a test proves no socket is opened. `apply` needs an explicit flag, writes a rollback snapshot of the existing policy and rule first, and is idempotent: applied to the policy that exists today ("Demo - over-wide model detection (isolated workspace)"), it reports no change or only the differences it then makes. A `status` subcommand reads the policy, rule, alerts and audit records without changing anything.
- [x] **AC2. The tenant keeps one demo DLP policy.** After the live run, Purview has exactly one DLP policy created by this repo, scoped to the isolated workspace only, matching the plan.
- [x] **AC3. Endorsement is settled.** The completion note cites the Learn page read on or after 2026-12-17 that shows whether a supported API for promoting or certifying Fabric items exists. If none exists, `plan` and `apply` keep the portal checklist line and the docs say why. If one exists, `apply` uses it, with plan-by-default and a test.
- [x] **AC4. Hub cards show governance state.** Each demo card in the Demo Hub shows its tags, its sensitivity label and whether it is shareable, from `hub_catalog.py` output. A demo with no governance data shows nothing rather than a wrong value. Vitest and pytest cover the new fields, and `npm run lint`, `npm test` and `npm run build` pass in `demo-hub/`.
- [x] **AC5. The DLP evidence is settled.** The DLP row under "Live evidence" in `docs/use-cases/governance/public-health-safe-sharing.md` (line 132 on 2026-12-17) states what the checks found: whether a Purview alert and audit records now exist, and whether an import-mode copy of the semantic model gets a policy tip when the Direct Lake model does not. #232's checklist is ticked or each open box says why.
- [x] **AC6. Docs match the code.** The governance page and the module docstring of `scripts/demo_deploy/dlp.py` describe the DLP tool, its plan-only default and the endorsement decision.

## Clarifications (decided)
Answered by the operator on 2026-12-17.

| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Autonomy for Purview | plan-only Purview writes / allow writes / stop at PRs | **Writes allowed.** The orchestrator may create or change DLP policies and endorsements in the demo tenant. Code still plans by default; `apply` is the explicit path. |
| 2 | Capacity for the import-mode check | resume and pause / skip | **Resume and pause** (from the same autonomy answer). |
| 3 | Which DLP policies the tool manages | the one demo policy / any | **The one demo policy only** (decided by the orchestrator, following the governance PRP's decision that it is the only DLP policy allowed). The tool refuses to touch a policy it did not create. |
| 4 | Review | required / none | **Required** (decided by the orchestrator): Item 1 writes to a tenant's compliance configuration. |

### Out of scope
- Protection policies beyond reading what the PowerShell module supports; the completion note records it and a follow-up issue holds any plan.
- Tenant settings, and governance for demos other than those the deployer already governs.
- Publishing the public Pages version of the hub; only the operator's private hub copy is republished.

## Context manifest (curated codebase intelligence)

### Files that matter
- `scripts/demo_deploy/governance.py`: `GovernanceConfig` 105, `item_label` 124, `resolve` 159 (defaults, overrides, manifest). `plan` 698 prints the portal endorsement line at 805-807 and makes no calls. `apply` 974 writes the endorsement as a `portal` `StepResult` at 1095-1100. Steps: `_step_descriptions` 1106, `_step_tags` 1137, `_step_roles` 1185, `_step_label` 1255. `restore` 1404, `scan` 1619, `run_cli` 1652. `SNAPSHOT_DIR = temp/demo_deploy/state/governance` (76), `LOCAL_PATH = temp/governance.local.yaml` (75); label GUIDs and tag ids come from there or `DEMO_GOVERNANCE_LABEL_IDS`. Snapshots are written atomically and never overwritten (862).
- `scripts/demo_deploy/governance_defaults.yaml`: defaults (tags `synthetic-data`, `demo`; label "General \ Anyone (unrestricted)"; endorsement `promoted`) and per-id overrides.
- `scripts/demo_deploy/manifest.py`: `ENDORSEMENTS` 363, `parse_label` 417, `parse_endorsement` 426, `_parse_governance` 432 (`public_shareable`, roles, `lakehouse_label`); the hub flag at 146.
- `scripts/demo_deploy/__main__.py`: `--governance plan|apply` on deploy (494-497), `_governance_step` 308, the `governance` subparser (about 503-520), dispatch 629-641. **This PRP does not edit it**: `demo-data-depth-and-maps` owns it. The DLP tool is its own module entry point instead, like `scripts/demo_deploy/report_export.py`.
- `scripts/demo_deploy/hub_catalog.py`: `build_catalog` 74-109 reads `DeployState` and live items, not the manifest; `write_catalog` 112 writes `demo-hub/src/data/demo-catalog.json` (`DEFAULT_OUT` 21). Only `demo-catalog.example.json` is tracked; the live file is generated.
- `demo-hub/src/data/catalog.ts`: `CatalogWorkspace` 25-33 (name, id, url, description, kind, jumpstart, items). Cards render in `demo-hub/src/components/demo-ui.tsx` and `pages.tsx`. Specs: `demo-hub/src/data/catalog.spec.ts`, `demo-hub/src/components/demo-ui.spec.tsx`.
- `docs/use-cases/governance/public-health-safe-sharing.md`: the DLP row of "Live evidence (2026-12-14)" at 132; the controls table at 66-69; the banner at 11 lists what was not executed.

### Patterns to match
- Plan-by-default: `scripts/va_platform/_common.py:6` and 98-130 (an `Api` that prints `[dry-run] METHOD path`), `scripts/va_platform/governance.py:22-23` and 369 (`--apply` opt-in), `scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py` (empty `MUTATIONS` at 70; `--execute` refuses at 287).
- Snapshot before change, never overwrite: `scripts/demo_deploy/governance.py:862`.
- No-network test: `test_plan_makes_no_calls` at `tests/test_demo_deploy_governance.py:159`.
- Read-only Purview check (gitignored, so this is the pattern to copy, not a file to import): `Connect-IPPSSession -DisableWAM`, `Get-DlpCompliancePolicy`, `Get-DlpComplianceRule`, `Search-UnifiedAuditLog`.

### Conventions
- Code that can change a tenant plans by default and applies only with an explicit flag, after printing the plan.
- PowerShell runs from a `.ps1` file, not inline through Git Bash (Git Bash mangles `$` variables).
- Tests for the deployer run with bare `python -m pytest`, not `uv run`.

### Gotchas
- **Sign-in:** `Connect-IPPSSession` needs an interactive sign-in. The orchestrator starts it with `-DisableWAM` (browser flow) and asks the operator to complete only the sign-in; credentials stay with the operator. Batch every Purview call into one session.
- **DLP does not evaluate** a semantic model whose publish or refresh is started by a service principal, or whose owner is one (Learn, below). The import-mode copy must be owned and refreshed by the operator's user, like the Direct Lake model.
- Learn lists DirectQuery and live-connection models as unsupported and does not mention Direct Lake. The import-mode comparison is the test; do not claim a cause Learn does not state.
- The first Fabric DLP sync takes hours, and audit records can take hours to appear. A policy change in Item 4 may need a later recheck; record the time of each check.
- Default sensitivity labels are parents; use sublabels (memory `purview_tenant_labels_dlp`). The private-endpoint banner is not DLP.
- Rollback snapshots live only in `temp/demo_deploy/state/governance`, which implementer agents cannot see.
- The hub's generated `demo-catalog.json` is not tracked; tests use `demo-catalog.example.json`.
- 41 hub unit tests failed locally before this PRP, with and without the last change; the hub's CI job passes. Compare against `main`, not against zero.
- **Merging:** `main` has `enforce_admins` on and one required approval, and the operator authors the PRs. The orchestrator cannot lift that (auto mode refuses), so it asks the operator to run `! bash temp/merge-pr.sh <pr>` from the main clone (`E:/Repos/GitHub/MyDemoRepos/Suppercharge_Microsoft_Fabric`). The script refuses unless every check is green.
- `prp_index.py worktree` falls back to `origin/master`, which does not exist. First run `git branch feat/demo-governance-automation origin/main` and `git branch --unset-upstream feat/demo-governance-automation`, then rerun it.
- **Capacity:** `demo-data-depth-and-maps` also resumes the capacity. Never run two live deploys at once. If its Item 6 is running, do the import-mode check inside that window, or after it has paused the capacity.

### External references
- Endorsement, portal steps only: `https://learn.microsoft.com/fabric/fundamentals/endorsement-promote-certify`; certification enablement: `https://learn.microsoft.com/fabric/admin/endorsement-certification-enable`. Neither mentions a REST API (read 2026-12-17). Also check the Fabric REST API reference for an endorsement operation before closing AC3.
- `New-DlpCompliancePolicy` (`-PowerBIDlpLocation`, `-PowerBIDlpLocationException`, `-Mode`): `https://learn.microsoft.com/powershell/module/exchangepowershell/new-dlpcompliancepolicy?view=exchange-ps`. `Set-DlpCompliancePolicy`: `https://learn.microsoft.com/powershell/module/exchangepowershell/set-dlpcompliancepolicy?view=exchange-ps`. Rules: `New-DlpComplianceRule` in the same module.
- DLP for Fabric and Power BI, considerations and limitations (DirectQuery and live connection not evaluated; service principal publish or ownership not evaluated): `https://learn.microsoft.com/purview/dlp-powerbi-get-started`.

## Implementation blueprint

### Item 1: DLP tool [P]
- Deliverable: `scripts/demo_deploy/dlp.py` with `plan`, `apply` and `status` (`python -m scripts.demo_deploy.dlp ...`). The policy definition (name, workspace scope, sensitive info types, tip text, alert setting, no restriction) lives in one data structure that matches the live policy described on the evidence page. `plan` writes a `.ps1` under `temp/demo_deploy/dlp/` and prints it; `apply` refuses without `--apply`, snapshots the current policy and rule through a read-only `.ps1`, then runs the change script; `status` runs only `Get-*` and `Search-UnifiedAuditLog`. The tool refuses to change any policy whose name or comment does not mark it as created by this repo.
- Owned files (may edit): `scripts/demo_deploy/dlp.py` (new), `tests/test_demo_deploy_dlp.py` (new)
- Must NOT touch: `scripts/demo_deploy/__main__.py`, `scripts/demo_deploy/governance.py` (Item 2).
- Depends on: none
- Acceptance criteria: AC1 in tests (no socket for `plan`; `apply` refuses without the flag; the generated `.ps1` contains `-PowerBIDlpLocation` with the isolated workspace id and nothing tenant-wide; a foreign policy is refused); ruff and mypy clean.
- Pattern references: `scripts/va_platform/governance.py:22-23`, `tests/test_demo_deploy_governance.py:159`.

### Item 2: endorsement decision [P]
- Deliverable: confirm on Learn and the Fabric REST reference whether an endorsement API exists. If not, keep the checklist line and make its text name the reason and the Learn page. If one exists, add it as a governance step with plan-by-default and a test.
- Owned files (may edit): `scripts/demo_deploy/governance.py`, `tests/test_demo_deploy_governance.py`
- Must NOT touch: `__main__.py`, `dlp.py`.
- Depends on: none
- Acceptance criteria: AC3; the governance tests pass.
- Pattern references: `scripts/demo_deploy/governance.py:805-807`, `:1095-1100`.

### Item 3: governance state on hub cards [P]
- Deliverable: `build_catalog` adds `governance: {tags, label, shareable}` per workspace, from `governance.resolve` and the manifest's `public_shareable` (label read back live where `DeployState` has it). `catalog.ts` types it; `demo-ui.tsx` shows it on the card; the example JSON has it for at least one demo and lacks it for another.
- Owned files (may edit): `scripts/demo_deploy/hub_catalog.py`, `validation/unit_tests/demo_hub/test_hub_catalog.py`, `demo-hub/src/data/catalog.ts`, `demo-hub/src/data/catalog.spec.ts`, `demo-hub/src/data/demo-catalog.example.json`, `demo-hub/src/components/demo-ui.tsx`, `demo-hub/src/components/demo-ui.spec.tsx`
- Must NOT touch: `demo-hub/src/data/demos.ts` (owned by `demo-data-depth-and-maps`), `governance.py`.
- Depends on: none
- Acceptance criteria: AC4.
- Pattern references: `scripts/demo_deploy/hub_catalog.py:74-109`, `demo-hub/src/data/catalog.ts:25-33`.

### Item 4: live checks, evidence and docs (orchestrator)
- Deliverable: see Live smoke; then the docs.
- Owned files (may edit): `docs/use-cases/governance/public-health-safe-sharing.md`, `docs/best-practices/security/preventing-public-data-exposure.md`, the PRP file
- Must NOT touch: code (send a fix back to its item).
- Depends on: Items 1-3
- Acceptance criteria: AC2, AC5, AC6.
- Pattern references: the "Live evidence (2026-12-14)" table in the governance page.

## Owned files (all items)
- `scripts/demo_deploy/dlp.py`
- `tests/test_demo_deploy_dlp.py`
- `scripts/demo_deploy/governance.py`
- `tests/test_demo_deploy_governance.py`
- `scripts/demo_deploy/hub_catalog.py`
- `validation/unit_tests/demo_hub/test_hub_catalog.py`
- `demo-hub/src/data/catalog.ts`
- `demo-hub/src/data/catalog.spec.ts`
- `demo-hub/src/data/demo-catalog.example.json`
- `demo-hub/src/components/demo-ui.tsx`
- `demo-hub/src/components/demo-ui.spec.tsx`
- `docs/use-cases/governance/public-health-safe-sharing.md`
- `docs/best-practices/security/preventing-public-data-exposure.md`

`scripts/demo_deploy/README.md` (owned by `demo-data-depth-and-maps`) and `CHANGELOG.md` are deliberately left out, so the two PRPs can run in parallel. The CHANGELOG entry for this PRP is one line under Unreleased, added in the last commit before the PR is marked ready; if another PRP has added its entry by then, keep both.

## Live smoke
Required, for Item 4. The operator approved Purview writes and capacity resume and pause on 2026-12-17.

1. Start one Security & Compliance PowerShell session (`Connect-IPPSSession -DisableWAM`) and ask the operator to complete the sign-in. Run `python -m scripts.demo_deploy.dlp status` and record the policy, rule, alert count and audit record count, with the time.
2. Run `dlp plan`, then `dlp apply --apply`. Record the snapshot path and the reported differences (none expected). Run `status` again and confirm one repo-created policy, scoped to the isolated workspace (AC2).
3. If audit records exist but no alert does, run the isolated workspace's pipeline once (resume the capacity first, see step 4) and check `status` again after at least 30 minutes.
4. Resume the capacity (`capacity.get`, then resume; check `demo-data-depth-and-maps` is not deploying). In the isolated workspace, create an import-mode copy of the semantic model, owned and refreshed by the operator's user. Refresh it, wait for the policy tip for up to an hour, and record whether the import model and the Direct Lake model show a tip. Delete the import copy afterwards unless the evidence page needs it to stay.
5. Run `python -m scripts.demo_deploy.hub_catalog` (or the hub's catalog step) to regenerate the catalog, update the operator's private hub copy and publish it. If publishing needs `npx rayfin login`, ask the operator for that one step. Check a card in a browser.
6. Suspend the capacity through the ARM `suspend` action and confirm `Paused`.
7. Update the DLP row and the not-executed banner on the governance page, and tick #232's boxes.

## Validation gates
- `powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast`
- `python -m pytest tests/test_demo_deploy_*.py --noconftest -q`
- `uv run pytest validation/unit_tests/demo_hub -q`
- `uv run ruff check scripts/demo_deploy/ --config pyproject.toml`
- `uv run ruff format --check scripts/demo_deploy/`
- `cd demo-hub && npm ci && npm run lint && npm test && npm run build`
- `uv run mkdocs build`
- Snyk code scan on the changed Python and TypeScript files.
- Live: the Live smoke steps, with times recorded.

**CI parity.** `run-tests.yml` runs the `test_demo_deploy_*` glob, ruff and mypy over `scripts/demo_deploy/`. `demo-hub-ci.yml` runs lint, test and build. Neither runs PowerShell or Purview, so AC1's live half and AC2 are proven in the Evidence column.

## Close-out checklist
- [x] Capacity state `Paused` confirmed
- [x] Exactly one repo-created DLP policy in Purview, recorded with its scope
- [x] The import-mode copy deleted, or the reason it stays recorded
- [x] PR closes #233 and #232 (or #232 stays open with what is still pending)
- [ ] Follow-up issue for protection policies if the PowerShell module supports them

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed

## Execution state

| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 1 | merged | item-1 | sonnet | 541 deployer tests; independent review found 1 blocker, fixed in 4600e4f, confirmation pass CONFIRMED 2026-12-17 | 2026-12-17 |
| 2 | merged | item-2 | sonnet | no API: Update Item takes only displayName and description (Learn, read 2026-12-17); governance tests green; merged as 4e3f38e | 2026-12-17 |
| 3 | merged | item-3 | sonnet | 475 deployer, 69 hub pytest, 336 vitest, lint, build, mypy green; review APPROVE; merged as e77fca0; two non-blocking wording fixes go into the Item 1 rework | 2026-12-17 |
| 4 | merged | feat/demo-governance-automation | opus | status --audit 12-18: 4 DLPRuleMatch + 3 AlertTriggered, all on lakehouses; import copy deleted; page, #232 ticks, changelog; 260 tests; catalog governance for 17 workspaces in the private hub, published 12-18; capacity Paused | 2026-12-18 |

## Completion note (filled at ship)

Shipped 2026-12-18 in PR #246 (closes #233 and #232). Items 1-3 merged into the integration branch; Item 4 ran on it, from b477f84 to 95ed086.

### Evidence

- AC1: `dlp plan` makes no network call (socket test in `tests/test_demo_deploy_dlp.py`); `apply` needs `--apply`, writes a snapshot first, and on 2026-12-17 reported no change against the live policy. The snapshot is under `temp/demo_deploy/state/governance` on the operator's machine only.
- AC2: `dlp status` on 2026-12-17 and 2026-12-18 read one repo-created policy, "Demo - over-wide model detection (isolated workspace)", scoped to the isolated workspace only, with one rule.
- AC3: no supported API sets endorsement. Read 2026-12-17: the Items "Update Item" request body has only displayName and description (https://learn.microsoft.com/rest/api/fabric/core/items/update-item), and the endorsement article documents portal steps only (https://learn.microsoft.com/fabric/fundamentals/endorsement-promote-certify). Endorsement stays a checklist line in `governance.py`.
- AC4: hub cards show tags, sensitivity label and shareable state from `hub_catalog.py`; vitest, pytest, lint and build passed in Item 3 (336 vitest, 69 hub pytest).
- AC5: the DLP recheck row on the governance page. After a pipeline run on 2026-12-17, `status --audit` found 4 DLPRuleMatch and 3 AlertTriggered records, all on `lh_bronze`, `lh_silver` and `lh_gold`. Neither semantic model matched, including an import-mode copy owned and refreshed by the operator's user. The copy was deleted on 2026-12-18. #232's boxes are ticked with notes.
- AC6: the governance page and the `dlp.py` docstring describe the tool, plan-only default and endorsement decision.

### Deviations

- Item 4 changed `scripts/demo_deploy/dlp.py` and its test (the status run now names the matched item) to tell which items the DLP matches were on.
- The DLP alerts and policy tips were not opened in the Purview portal: the browser available here is signed in to a different tenant. The evidence is the audit records.

### Follow-ups

- #255: DLP matched the lakehouses but neither semantic model.
- #256: `dlp.py` plans a rewrite when a rule's AdvancedRule cannot be read (review finding, non-blocking).
- Protection policies: not checked whether the Security & Compliance module supports them, because that needs the operator's sign-in. No issue opened.

Private hub (live smoke step 5): `python -m scripts.demo_deploy catalog` read governance back for 18 of 19 deployed workspaces (tags only; no workspace has a sensitivity label yet). The 17 that match the private catalog got their governance block, the hub was synced with the public code and published with `rayfin up` on 2026-12-18 (status success). The card was not viewed in a browser: the hub's sign-in needs the operator's demo-tenant account. Capacity resumed for the publish and paused again (F8, Paused).
