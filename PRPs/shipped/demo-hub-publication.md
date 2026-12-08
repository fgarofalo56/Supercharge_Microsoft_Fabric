---
name: demo-hub-publication
status: shipped
priority: P1
order: 100
depends_on: [fabric-capability-refresh]
review: required
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-07
started: 2026-12-07
shipped: 2026-12-08
pr: 189
ac_not_met: [AC11]
execution: session
max_lanes: 4
branch: prp/demo-hub-publication
issues: [182]
---

# PRP: Demo Hub publication — push-button deploy + Pages walkthrough

> **Public repo.** This PRP names no customer, no meeting details, and no tenant, workspace, capacity, item or app IDs, and no `*.fabricapps.net` hosts. Live IDs stay in the gitignored hub folder (`temp/demo-apps/fabric-demo-hub/rayfin/.env`, `.deployments.json`) and in operator memory (`healthcare_demo_workspaces.md`, `azure_subscriptions.md`). Never copy them into commits, issues, PR bodies, workflow logs or docs. **No push of any branch that contains `demo-hub/**` until Item 2's hygiene test passes and the reviewer approves Items 2–3.**

## Goal
Ship the **Fabric Demo Hub** in this repo at `demo-hub/`. The hub is a Rayfin Fabric App that launches every demo, with deep links, status badges, talking points, copyable questions and live KPIs. Alongside it, ship a **push-button deployment into anyone's own Fabric tenant**:
- one local CLI command after `az login`;
- a `workflow_dispatch` GitHub Actions workflow in the user's fork that signs in with OIDC to their own service principal;
- a **Pages walkthrough** covering prerequisites, the run, verification, cost and pause guidance, and teardown.

First, as a quick win, the live hub's VA doc links move from the merged-and-gone `prp/va-mission-showcase` branch to the published Pages site, and the hub is republished.

## Why
- The hub is the front door to every demo.
- Today it lives only in a gitignored local folder, it hardcodes one tenant's workspace and item IDs, and nobody else can stand it up.
- `scripts/demo_deploy` is already on `main` and manifest-driven. What's missing is the record of what was deployed, the generated catalog, the hub-publish step, the CI path and the docs.
- Issue #182 recorded the scope and mechanism on 2026-12-04. `fabric-capability-refresh` (which also edits `mkdocs.yml` and `docs/**`) shipped on 2026-12-07 as PR #184, so this PRP is unblocked.

## Acceptance criteria
- [x] **AC1, VA hotfix.** In the live hub, every VA "Use-case doc" button opens `https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/va/<slug>/` and returns HTTP 200. All 14 slugs are checked by `curl`. The hub is republished, and the live page shows the new links.
- [x] **AC2, hub in the repo.**
  - `demo-hub/` holds the hub source as a fresh copy with no imported git history.
  - The private-content drop list is gone.
  - The `program-command-center`, `pbi-usage-adoption` and `veteran-access-explorer` cards sit in the Use cases section with no "Innovation" or "pilot" wording.
  - The uncommitted benefits-assistant edits (Fabric IQ question) are carried over.
- [x] **AC3, no tenant identifiers in the tree.**
  - `validation/unit_tests/demo_hub/test_hub_hygiene.py` passes in CI. It asserts zero non-placeholder GUIDs, zero `*.fabricapps.net` hosts, zero `ctid=` values and zero banned private terms in tracked `demo-hub/**` files.
  - `gitleaks detect` over full history is clean on the PR branch.
  - The CI secret-scan job is green.
- [x] **AC4, generated catalog.**
  - `python -m scripts.demo_deploy catalog` builds `demo-hub/src/data/demo-catalog.json` from the deployed-state record plus live REST listing.
  - Only workspaces recorded in that state appear: an allow-list, never a name-prefix sweep.
  - The generated file is gitignored. The hub builds and tests against the committed `demo-catalog.example.json`, which uses placeholder IDs.
  - Every deep link, tenant constant and `ctid` in the hub derives from the catalog.
- [x] **AC5, one command.**
  - `python -m scripts.demo_deploy hub up --capacity-id <id> [--prefix "<P> - "] [--profile smoke|default] [--with openfda]` runs preflight, then creates workspaces, deploys the profile's demos (CMS Part D and English Jumpstarts included in `default`), writes state, generates the catalog, renders `demo-hub/rayfin/rayfin.yml` with only the deployed connectors, builds the hub and runs `rayfin up`.
  - It prints the hosting URL and records it in state.
  - A second run is idempotent.
  - `hub down --prefix "<P> - "` deletes only the workspaces recorded in state that carry that prefix.
- [x] **AC6, openFDA is opt-in.** It is off unless `--with openfda` is passed. That flag prints an hours/storage/CU warning and asks for confirmation; `--yes` skips the prompt. Asserted by a test.
- [x] **AC7, Azure-dependent demos degrade.** Cards needing resources outside Fabric (Foundry agent, Azure AI Search, Document Intelligence) render as "Optional — needs Azure resources" with a doc link, and push-button never tries to create them.
- [x] **AC8, OIDC workflow.**
  - `.github/workflows/deploy-demo-hub.yml` (`workflow_dispatch`, `environment: demo-hub`, `azure/login@v3` with `id-token: write`) runs `hub up --non-interactive`.
  - It attempts `rayfin up` with `RAYFIN_TOKEN` from the OIDC session.
  - If the service refuses app-only tokens, the step ends `known-limitation`, the workflow uploads the built hub and catalog as a 1-day-retention artifact, and the job summary prints the user-run fallback command.
  - The live smoke records which outcome happened.
- [x] **AC9, hub CI.** A `demo-hub/**` path-filtered job runs `npm ci && npm run lint && npm test && npm run build` on Node 22 and is green. The pre-existing `main.spec` failure is fixed, not skipped.
- [x] **AC10, Pages walkthrough.**
  - It lives at `docs/demo-hub/` and is in nav under Get Started.
  - It covers prerequisites: capacity SKU and region (Fabric Apps preview regions); tenant settings ("Service principals can use Fabric APIs", "…can create workspaces, connections, and deployment pipelines", "Fabric Apps"); roles; the SP plus federated-credential subject format.
  - It also covers the local run, the GitHub Actions run, verification, cost/pause and teardown.
  - It lists user-identity-only item types and what push-button skips under an SP.
  - `uv run mkdocs build` shows no new warnings, and the doc-contract tests pass.
- [ ] **AC11, live smoke.**
  - With `--prefix "Hub Verify - " --profile smoke`, a clean set of workspaces on the dev capacity goes from zero to a working, separate hub through the local command and through one OIDC workflow run.
  - The hub renders, deep links open, and KPIs are live.
  - Teardown leaves zero `Hub Verify - *` workspaces.
  - The operator's existing production hub and demo workspaces are untouched (read-back).
- [x] **AC12, CI coverage of new code.** The new Python is in CI ruff and ruff format, and its tests live under `validation/unit_tests/demo_hub/` so CI collects them. Snyk Code reports 0 new issues on new Python and TS.

## Clarifications (decided)
| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Scope | (from #182) | Public-safe set only: `demo_deploy` use cases (incl. `va-*`), VA showcase, CMS/openFDA healthcare, tutorials, English Jumpstarts via `fabric-jumpstart`. Private-brief demos excluded. Decided in #182. |
| 2 | Mechanism | (from #182) | CLI after `az login` plus `workflow_dispatch`/OIDC. Every Fabric REST/T-SQL call runs client-side, never from Spark (tenant-level Private Link). Decided in #182. |
| 3 | VA link target and timing | Pages URL now / Pages URL after move / blob/main now | **Pages URL, hotfix now (Item 0)**, independent of the repo move. |
| 4 | Where the hub lives | `demo-hub/` / `apps/fabric-demo-hub/` / `scripts/demo_deploy/hub/` | **`demo-hub/`**, top-level, following the `azure-functions/` precedent. Fresh scrubbed copy: the local history holds tenant IDs and private content. |
| 5 | Azure-dependent demos | Fabric-only, cards degrade / provision Azure too / exclude | **Fabric-only.** Azure-dependent cards show "Optional — needs Azure resources". |
| 6 | Priority, mode, live verification | P1 session full live / P1 CLI-only live / P0 | **P1, session, full live smoke**: `Hub Verify - *` workspaces plus one OIDC workflow run from this repo, then teardown. `review: required` (public-repo scrub). |
| 7 | Innovation-tagged public demos (`program-command-center`, `pbi-usage-adoption`, `veteran-access-explorer`) | Keep and retag / drop | **Keep and retag** into Use cases; strip Innovation/pilot wording. |
| 8 | Healthcare demos in push-button | CMS default + openFDA opt-in / both opt-in / openFDA doc-only | **CMS default, openFDA opt-in** (`--with openfda`, with warning). |
| 9 | Rayfin publish under an SP (unproven: Learn says SP login unsupported; the CLI accepts `RAYFIN_TOKEN`) | Try SP + documented fallback / always user-run / block on SP | **Try SP, documented fallback.** The workflow tries a `RAYFIN_TOKEN` publish. On refusal it records `known-limitation`, uploads an artifact, and prints a one-line user-run command. |
| 10 | Does the repo hub replace the operator's production hub? | (confirmed at plan approval 2026-12-07) | **No.** The live smoke publishes a *separate* hub in `Hub Verify - Hub`. The operator's production hub stays the private, gitignored copy (it keeps private demos), and only Item 0 touches it. Separate Fabric App items avoid Rayfin identity takeover. |
| 11 | Profiles | (confirmed at plan approval 2026-12-07) | `smoke` (≈3 use cases + 1 VA + CMS + 1 Jumpstart: proves the mechanism quickly), `default` (all `demo_deploy` manifests + CMS + English Jumpstarts), openFDA only via `--with`. Lists live in `scripts/demo_deploy/hub_profiles.yaml`. |
| 12 | Item 0 republish while the dev capacity is paused (2026-12-07) | defer to Item 8 / resume now and pause / resume and leave on | **Defer to the Item 8 capacity window.** The VA-link fix is committed in the local hub; only `rayfin up` waits. |
| 13 | OIDC live run vs. `workflow_dispatch` needing the workflow on the default branch (delta found 2026-12-07: `gh workflow view` returns 404 "not found on the default branch") | local smoke -> merge -> OIDC / land workflow on main first / descope OIDC | **Local smoke -> merge -> OIDC run.** Item 8 runs the local `Hub Verify - ` smoke and teardown, then the operator merges #189 (enforce_admins script, ask first), then the OIDC dispatch from `main` with prefix `Hub Verify CI - ` runs as post-merge verification, then teardown and close. |
| 14 | Capacity handling for Item 8 | resume and pause after / resume and leave on / operator resumes | **Orchestrator resumes** the dev capacity (`az fabric capacity resume`), runs the Item 0 republish, local smoke and teardown, then **pauses it again**. It resumes at F64. `hub up` itself never scales. |
| 15 | Run Item 8 in the long execute session or a fresh one | fresh `/prp:prp-resume` / continue | **Fresh session via `/prp:prp-resume`.** Everything needed is in this file and `temp/demo-hub/` (incl. `add-federated-cred.ps1`). |

## Context manifest (curated codebase intelligence)

Legend: **H** = `temp/demo-apps/fabric-demo-hub` (gitignored; its own local git; ignore `node_modules/`, `dist/`). **P** = `temp/demo-deploy-prior-art` (gitignored). Line numbers were verified on 2026-12-07 against `origin/main` 2db1c77 and the local hub HEAD `146668e`, which has uncommitted edits.

### Files that matter
- `H/src/data/demos.ts` holds the curated demo cards and section list.
  - `VA_DOCS_BASE` at :110 (branch URL, old misspelled repo name). `vaDoc()` builds `${base}${slug}.md`.
  - Prescriber Explorer app host constant at :95.
  - Hardcoded deep links with workspace/item GUIDs and `ctid` at :251 and :253.
  - Innovation section at :1796-1801. `liveKpis` type `"pilot" | "va"` at :76.
  - Uncommitted benefits-assistant edits at :1347-1359.
- `H/src/data/scripts.ts` holds the presenter scripts. Uncommitted edit near :195.
- `H/src/data/demo-catalog.json` is the generated catalog: tenant at :2, about 1,389 GUID-bearing lines. It also contains the private pilot workspace at :3883-3964.
- `H/src/data/catalog.ts` loads the JSON (`findWorkspace`, `totalItems`).
- `H/src/data/va-items.ts` is a generated VA item inventory with 40 GUID lines. Derive it from the catalog instead.
- `H/src/data/marketplace.ts` has the `TENANT` constant at :6, the `ctid` suffix at :7, and URL builders at :69-71.
- `H/rayfin/rayfin.yml`:
  - `allowedRedirectUris` at :13 includes the live host.
  - The cms, pilot and va connector IDs are at :29-30, :40-41 and :52-53.
  - `H/rayfin/connectors/{cms,va}/schema.ts` are clean, with no IDs.
- `H/package.json`: `predev`/`prebuild` run `rayfin env --framework vite`; `build:fabric` is `tsc -b && vite build`. `H/AGENTS.md:25` says to invoke `npx rayfin`; `H/README.md:27` uses `npx rayfin up --workspace-uri`. Node 22 is required.
- Gitignored secret-bearing local files must never be copied: `H/rayfin/.env`, `H/.env.local`, `H/rayfin/.deployments.json`, `H/rayfin/.lockfile.json`, `H/.schema/`.
- `P/build_catalog.py` is the catalog generator to replace.
  - It sweeps by name prefix (`JS - `, `UC - `, `Demo - `, `VA - `) plus a SHOWCASE list, and has a tenant GUID at :13.
  - It reuses Jumpstart metadata from the previous output.
  - Output shape: `{tenant, workspaces:[{name,id,url,kind,jumpstart,items:[{type,name,id,url}]}]}`; `link()` builds `ctid` deep links from a `ROUTE` map.
- `P/deploy_cms.py` and `P/deploy_cms_wh.py` replicate the public third-party `fabric-samples-healthcare` CMS installer from outside Spark: `<cms_dir> <ws> build|agents`. `deploy_cms_wh.py:39` shells out to `az` for a SQL token.
- `P/deploy_fda.py` is the openFDA installer. Its build step starts a multi-hour pipeline over about 400 GB. `:33` shells out to `az` for the SQL token.
- `P/install_jumpstarts.py` sets `FABRIC_JUMPSTART_TOKEN_CREDENTIAL=AzureCliCredential` at :11 and hardcodes a capacity GUID at :16. `P/js_rmtree_patch.py` works around read-only git pack files on Windows.
- `P/fabapi.py` is the prior-art REST helper. Port nothing from it that `scripts/demo_deploy/fabric.py` already does.
- `scripts/demo_deploy/__main__.py` defines the `SCRATCH`/lock constants, writes the lock at :322, starts `main` at :329, builds argparse at :334-343 and dispatches at :361-374.
- `scripts/demo_deploy/fabric.py`:
  - client-side REST: `az_json` :30, `token` :39, `call` :72;
  - idempotent helpers: `ensure_workspace` :146 (capacity assign :155), `ensure_item` :178, `ensure_lakehouse` :213, `lakehouse_sql_endpoint` :218.
- `scripts/demo_deploy/manifest.py`: constants at :18-22; `load`/`list_ids`/`load_all` at :449-476; `check_workspace_collisions` at :500.
- `scripts/demo_deploy/capacity.py` covers the capacity resource env var and the F16 close/F64 build SKUs. `hub up` must **not** scale capacity.
- `scripts/demo_deploy/README.md` (157 lines) and `scripts/demo_deploy/usecases/_schema.yaml`.
- `tests/test_demo_deploy_*.py`: 8 files, **run by no CI job**.
- `.github/workflows/deploy-fabric.yml` is the OIDC pattern to copy: `id-token: write` at :45-46, `environment:` at :103, `azure/login@v3` with client-id, tenant-id and subscription-id secrets at :120-124. `deploy-infra.yml:28-29,:71-72` has the same pattern.
- `.github/workflows/run-tests.yml`:
  - explicit `tests/` list at :62-66, including `tests/test_ci_workflow_contracts.py`, which may assert workflow shape (read it before adding workflows);
  - ruff and ruff format path lists at :94-97;
  - mypy at :109 covers only `data_generation/generators/`.
- `.github/workflows/docs.yml:153-156` runs a non-strict `mkdocs build` and has no `demo-hub/**` path filter. `.gitleaks.toml:8-18` holds exact allowlists only.
- `mkdocs.yml`: Get Started nav at :227-240; `site_url` at :15.
- `CHANGELOG.md:36` has the `## Unreleased` heading (Keep-a-Changelog, hand-edited; no release-please).
- `PRPs/shipped/va-mission-showcase.md` shows the public-repo hygiene note (:22), the Item 0 preflight (:231-245), and the live smoke, CI parity and constants-mirroring sections (:538-570). `PRPs/shipped/use-case-demo-deployments.md` shows per-item owned files (:129-212).

### Patterns to match
- `scripts/demo_deploy/fabric.py:1-6`, docstring contract: tokens come from `az`, IDs from env or args, and nothing secret or tenant-specific is printed.
- `fabric.py:146` and `:178` show idempotent find-or-create. Every new deploy step uses them.
- `__main__.py:334-374` shows subcommand registration plus the dry-run and validate-table style. `hub` and `catalog` follow it.
- `deploy-fabric.yml:45-46,103,120-124` is the OIDC job shape.
- `P/build_catalog.py` `link()`/`ROUTE` deep-link construction: reuse the route table, not the selection logic.
- `PRPs/shipped/va-mission-showcase.md:501-570` shows the gates, live smoke and constants-mirror layout.
- Do **not** copy the prior-art Spark-side patterns `P/lane_sim_patch.py:37`, `P/lane_demo_streams.py` or `P/payer_local_runner.py:1-5` (notebookutils shim), nor `P/payer_dash_check.py` (credential-shaped line).

### Conventions
- Python: `from __future__ import annotations`, type hints, snake_case, `REPO_ROOT`-relative paths, scratch under `temp/`. Run ruff on **repo-relative** paths: absolute paths skip per-file ignores and give false F401 errors.
- Hub: Vitest with jsdom (`H/vitest.config.ts`), 23 `*.spec.*` files, ESLint flat config. `H/AGENTS.md:14-16` says hub unit tests are optional locally; CI runs them here.
- Workspace naming follows the `demo_deploy` manifests (`UC - …`, `VA - …`, `JS - …`). `--prefix` prepends to the manifest name and never rewrites the manifest file.
- Conventional Commits; CHANGELOG under `## Unreleased`.
- New tests go in `validation/unit_tests/demo_hub/` (CI's pytest `testpaths`), not `tests/` (only explicit files run there).

### Gotchas
1. No CI job runs `tests/test_demo_deploy_*.py`, and no gate lints or type-checks `scripts/demo_deploy`. Item 6 adds the new modules to the CI ruff lists.
2. `-Fast` (`.claude/hooks/config.ps1:155`) runs only the doc contracts, sample-data paths and GX connector contracts. Feature gates must be run explicitly (see Validation gates).
3. `core.hooksPath` is unset in this clone, so `.githooks/` is inactive locally. CI secret-scan is the real backstop; run `gitleaks detect` by hand before any push.
4. `rayfin up` targeting: always pass `--workspace-id`. An untargeted non-interactive run silently creates a new workspace.
   - `rayfin up --json` returns `deployment.hostingUrl`; read it from there and never construct it.
   - After the static deploy the CLI **rewrites `rayfin.yml`** (it adds the hosting origin to `allowedRedirectUris`). That is why `rayfin.yml` is rendered from a tracked `rayfin/rayfin.template.yml` and is itself gitignored.
5. `rayfin.yml` `${VAR}` interpolation fails on an unset variable with no default, so render only the connectors whose models were deployed. The hub UI must hide KPI strips whose connector is absent. `fabric-semanticmodel` connectors are delegated (on-behalf-of): each viewer needs access to the model.
6. Rayfin identity takeover: a user `rayfin up` on an app the SP deployed takes the app away from the SP, and `--allow-takeover` is needed to reverse it. Document this; never pass `--allow-takeover` by default.
7. On Linux runners Rayfin needs `RAYFIN_ENCRYPTION_FALLBACK_ENABLED=true` (no keychain). The packaged guide says `--output json`, but the CLI flag is `--json`.
8. Fabric REST POST with no body returns 411: send `{}`.
9. A live `demo_deploy` deploy under `uv run` fails at the model step (no pyodbc). Run live deploys with bare `python`.
10. User-identity-only item types cannot be created under an SP: MirroredDatabase, MirroredAzureDatabricksCatalog, Reflex/Activator, MLModel, MLExperiment, Digital Twin Builder, Dashboard, Datamart. Under an SP, `hub up` records them as `skipped: user-identity-only` in state, and the card shows a manual step.
11. Creating a workspace as an SP needs the tenant setting "Service principals can create workspaces, connections, and deployment pipelines", which is **off by default**. Preflight probes it and fails with the setting name.
12. `P/build_catalog.py` run as-is would sweep the private pilot workspace (prefix `Demo - `). The allow-list-from-state design prevents that, and a test asserts it.
13. `fabric-jumpstart` has no CLI, only the Python API (`jumpstart.list()`, `jumpstart.install(id, workspace_id=, item_prefix=, unattended=True, …)`). `FABRIC_JUMPSTART_TOKEN_CREDENTIAL` accepts only `AzureCliCredential`, `DefaultAzureCredential`, `ManagedIdentityCredential` and `EnvironmentCredential`. `install_jumpstarts.py` used `update_existing=` and `debug=`, which the public README doesn't document: verify against the pinned version.
14. Hub tests have one pre-existing `main.spec` failure (VA PRP evidence). Item 2 must fix it, because CI blocks on it.
15. Agent worktrees lack the gitignored `.claude/hooks/`: copy `config.ps1` and `run-tests.ps1` in. `prp_index.py worktree` falls back only to `origin/master`, so pre-create `prp/demo-hub-publication` from `origin/main` and run `--unset-upstream` first.
16. Merging into `main`: enforce_admins plus 1 required approval, and the operator authors the PR. Merging uses the operator-run script that lifts enforce_admins in an EXIT trap. Ask every time.
17. GitHub artifacts on a public fork can be downloaded by any signed-in user. Keep artifact retention at 1 day, upload them only on the fallback path, and say so in the walkthrough.

### External references
- Fabric Apps CLI: https://learn.microsoft.com/en-us/fabric/apps/cli-reference, section "Sign in and sign out › rayfin login". It says `--service-principal` is not currently supported (dated 2026-09-25).
- Packaged Rayfin guide (in `H/node_modules/@microsoft/rayfin-guide/assets/docs/`):
  - `app-backend/deploy.md`, sections "Non-interactive login" and "Prepare Fabric capacity";
  - `cli/environment-variables.md` (`RAYFIN_TOKEN`, `RAYFIN_WORKSPACE_ID`, `RAYFIN_ENCRYPTION_FALLBACK_ENABLED`);
  - `cli/env-interpolation.md`;
  - `cli/connectors/category-b-function-bridge.md`.
- Fabric Apps deploy limits (zip ≤100 MB, Edit to deploy, "Run and interact" to view): https://learn.microsoft.com/en-us/fabric/apps/deploy-app
- Fabric Apps tenant setting: https://learn.microsoft.com/en-us/fabric/apps/overview, section "Tenant admin settings". Preview region gaps: https://learn.microsoft.com/en-us/fabric/admin/region-availability
- Service-principal support:
  - https://learn.microsoft.com/en-us/rest/api/fabric/articles/identity-support ("Service principal tenant setting");
  - https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-developer (SP create workspaces);
  - https://learn.microsoft.com/en-us/rest/api/fabric/articles/item-management/item-management-overview ("Item types API support");
  - https://learn.microsoft.com/en-us/rest/api/fabric/core/workspaces/assign-to-capacity;
  - https://learn.microsoft.com/en-us/rest/api/fabric/dataagent/items/create-data-agent.
- Federated credentials, GitHub subjects (`repo:<org>/<repo>:environment:<name>`): https://learn.microsoft.com/en-us/entra/workload-id/workload-identity-federation-create-trust ("GitHub Actions example"). `azure/login@v3` (`allow-no-subscriptions`): https://github.com/Azure/login
- `fabric-jumpstart` 0.1.12 (MIT, Python 3.10–3.13): https://pypi.org/project/fabric-jumpstart/ and https://github.com/microsoft/fabric-jumpstart (`src/fabric_jumpstart/fabric_jumpstart/utils.py` holds the credential rules). Public catalog: https://jumpstart.fabric.microsoft.com/
- CMS/openFDA source: the public third-party `fabric-samples-healthcare` repo that `P/deploy_cms.py:1` and `P/deploy_fda.py:1` cite. Pin a commit SHA in code; never vendor the repo.

## Implementation blueprint

### Item 0 — VA link hotfix + republish the production hub  [P] (orchestrator, live)
- **Deliverable:**
  - In the hub's local git, commit the two uncommitted benefits-assistant edits.
  - Set `VA_DOCS_BASE` to `https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/use-cases/va/` and make `vaDoc(slug)` return `${base}${slug}/`.
  - Run `npm run lint && npm test && npm run build`, and `curl` all 14 VA links.
  - The operator runs `npx rayfin login`, then `npx rayfin up` against the production hub's recorded workspace.
  - Verify the live page in the browser.
- **Owned files:** `temp/demo-apps/fabric-demo-hub/src/data/demos.ts`, `temp/demo-apps/fabric-demo-hub/src/data/scripts.ts` (local-only git; nothing in this repo).
- **Must NOT touch:** anything tracked in this repo; any other hub file.
- **Depends on:** none.
- **Acceptance criteria:** AC1. Hub test count is no worse than the baseline (1 pre-existing `main.spec` failure). Evidence: curl table plus a live screenshot note.
- **Pattern references:** `H/src/data/demos.ts:110`; VA slug list (all 14 match `docs/use-cases/va/*.md` on main).

### Item 1 — Deployed-state record, prefix support, catalog generator  [P]
- **Deliverable:**
  - **`scripts/demo_deploy/state.py`:** a JSON state file, default `temp/demo_deploy/state/<prefix-slug>.json`, overridable with `--state`. API: `load(path)`, `record_workspace(name, id, kind, source)`, `record_item(ws_name, type, name, id)`, `record_skip(ws_name, name, reason)`, `record_app(hosting_url, item_id, workspace_id)`, `save()`. Writes are atomic.
  - **Deploy wiring:** `deploy()` in `__main__.py` records every workspace and item it ensures.
  - **`--prefix`:** prepends to manifest workspace names in memory, with no manifest edits. `check_workspace_collisions` honors it.
  - **`scripts/demo_deploy/hub_catalog.py` and the `catalog` subcommand:** reads state, lists items live through `fabric.call`, and builds deep links with the ported `ROUTE` table. The tenant comes from the token's `tid` claim. Output follows the existing catalog shape. Jumpstart metadata comes from state, never from a previous output. Only workspaces in state are included.
- **Owned files:** `scripts/demo_deploy/state.py` (new), `scripts/demo_deploy/hub_catalog.py` (new), `scripts/demo_deploy/__main__.py`, `scripts/demo_deploy/manifest.py`, `validation/unit_tests/demo_hub/__init__.py`, `validation/unit_tests/demo_hub/test_state.py`, `validation/unit_tests/demo_hub/test_hub_catalog.py`, `validation/unit_tests/demo_hub/conftest.py`.
- **Must NOT touch:** `scripts/demo_deploy/fabric.py` (read-only; a needed helper goes in `hub_catalog.py`), `usecases/*.yaml`, `demo-hub/**`.
- **Depends on:** none.
- **Acceptance criteria:**
  - AC4 (generator side).
  - Tests with mocked `fabric.call` prove four things: a workspace absent from state is never emitted (pilot-sweep regression); prefix round-trip; idempotent re-record; deep-link format per item type.
  - Existing `tests/test_demo_deploy_*.py` still pass.
- **Pattern references:** `fabric.py:146,178`, `__main__.py:334-374`, `P/build_catalog.py` `link()`/`ROUTE`.

### Item 2 — Import the hub into `demo-hub/` (scrubbed)  (review: required)
- **Deliverable:**
  - **Copy:** fresh copy from hub HEAD after Item 0, excluding `node_modules/`, `dist/`, `.env*`, `rayfin/.env`, `rayfin/.deployments.json`, `rayfin/.lockfile.json`, `.schema/` and `.git/`.
  - **Drop private content:**
    - `demos.ts:1149-1190` (pilot storyline) and `:1796-1801` (Innovation section);
    - `pilot-sources.ts`, `components/pilot.tsx`, `pilot.spec.tsx`, `queries/pilot/`, `rayfin/connectors/pilot/`;
    - the pilot wiring in `pages.tsx:27,265-277,353`, `showcase.tsx:31,199-202`, `journeys.ts:22,29-37`, `lib/connectors.ts` (~40-57) and `App.tsx:48`;
    - narrow `liveKpis` to `"va"` (plus `"cms"` if used).
  - **Retag** the three Innovation-tagged public demos into Use cases and strip the pilot phrase at `demos.ts:1199`.
  - **Replace** `demo-catalog.json` with a committed `demo-catalog.example.json` that uses placeholder IDs (`00000000-0000-0000-0000-0000000000NN`). Gitignore `demo-hub/src/data/demo-catalog.json`. A `prebuild` step copies the example when the generated file is missing.
  - **Move** `rayfin/rayfin.yml` to a tracked `rayfin/rayfin.template.yml` with `${…}` connector placeholders and localhost-only redirect URIs. Gitignore the rendered `rayfin/rayfin.yml`.
  - **Fix** the `main.spec` failure.
  - **Add** `validation/unit_tests/demo_hub/test_hub_hygiene.py`. It scans tracked `demo-hub/**` and fails on any of:
    - a GUID that is not a placeholder;
    - `fabricapps.net`;
    - a `ctid=` value;
    - a banned-term list kept in the test (neutral terms only, e.g. "Appointment Reminder", "pilot-storyline", "Innovation Program").
  - **Gitignore** `demo-hub/node_modules/` and `demo-hub/dist/`.
- **Owned files:** `demo-hub/**`, `.gitignore`, `validation/unit_tests/demo_hub/test_hub_hygiene.py`.
- **Must NOT touch:** `temp/demo-apps/**` (read-only source), `scripts/**`.
- **Depends on:** Item 0.
- **Acceptance criteria:** AC2, AC3. `npm ci && npm run lint && npm test && npm run build` pass in `demo-hub/` against the example catalog. The reviewer approves before any push.
- **Pattern references:** drop list above; `PRPs/shipped/va-mission-showcase.md:22` (hygiene note).

### Item 3 — Catalog-driven hub data layer  (review: required)
- **Deliverable:**
  - **Catalog-derived values:** every deep link, tenant constant and `ctid` comes from the catalog. Add `itemLink(workspaceName, itemName)` and `workspaceLink(name)` helpers in `demo-hub/src/data/catalog.ts`.
  - **Rewrites:** `demos.ts:251,253` and `marketplace.ts:6-7,69-71` use the helpers, and `va-items.ts` is derived from the catalog.
  - **Card status:** a card whose items are absent from the catalog renders "Not deployed in this tenant" with its doc link.
  - **Azure-dependent cards:** rendered as "Optional — needs Azure resources" (AC7). They include `va-benefits` assistant, claims Document Intelligence and similar cards; tag them `requires: azure`.
  - **Prescriber Explorer:** the host constant (`demos.ts:95`) becomes an optional catalog entry.
  - **KPI strips** hide when their connector is not configured (gotcha 5).
- **Owned files:** `demo-hub/src/data/**`, `demo-hub/src/lib/**`, `demo-hub/src/components/**`, `demo-hub/src/**/*.spec.*`.
- **Must NOT touch:** `demo-hub/rayfin/**`, `demo-hub/package.json`, `scripts/**`.
- **Depends on:** Item 1 (catalog shape), Item 2.
- **Acceptance criteria:**
  - AC4 (hub side) and AC7.
  - Vitest covers three cases: a card's absent item renders "Not deployed"; a `requires: azure` card renders the optional badge; the link helpers build URLs from the catalog tenant only.
  - The hygiene test is still green.
- **Pattern references:** `H/src/data/catalog.ts`, `P/build_catalog.py` `ROUTE`.

### Item 4 — Healthcare + Jumpstart deployers
- **Deliverable:**
  - **`scripts/demo_deploy/extras/` with `cms.py`, `openfda.py`, `jumpstarts.py`.** These port `P/deploy_cms.py` + `deploy_cms_wh.py`, `P/deploy_fda.py` and `P/install_jumpstarts.py` onto `fabric.py` helpers.
  - **Tokens:** use `fabric.token(...)` for the SQL resource instead of shelling out to `az`.
  - **Sample source:** fetch the third-party sample repo at a pinned SHA into `temp/demo_deploy/cache/`.
  - **Jumpstarts:** `FABRIC_JUMPSTART_TOKEN_CREDENTIAL=AzureCliCredential`, with the Windows read-only rmtree workaround applied in a guarded way. The English filter is an explicit allow-list.
  - **State:** every step records into state (Item 1 API) and runs client-side only.
  - **openFDA build:** requires `confirm_long_running=True`.
  - **Dependency:** add `fabric-jumpstart` as an optional dependency group `demo-hub` in `pyproject.toml` and update `uv.lock`.
- **Owned files:** `scripts/demo_deploy/extras/**` (new), `pyproject.toml`, `uv.lock`, `validation/unit_tests/demo_hub/test_extras.py`.
- **Must NOT touch:** `scripts/demo_deploy/{__main__,manifest,fabric,state,hub_catalog}.py`, `demo-hub/**`.
- **Depends on:** Item 1.
- **Acceptance criteria:**
  - AC6 at the module level: openFDA refuses without confirmation.
  - Mocked tests prove three things: no notebookutils/Spark-side Fabric API call exists; no `subprocess` `az` token call exists; the Jumpstart allow-list is English-only.
  - Snyk Code: 0 new issues.
- **Pattern references:** `P/deploy_cms.py`, `P/deploy_fda.py`, `P/install_jumpstarts.py:11`, `fabric.py:146,178,213,218`.

### Item 5 — `hub up` / `hub down` / `hub status` orchestration
- **Deliverable:**
  - **`scripts/demo_deploy/hub.py` and the `hub` subcommand group, plus `scripts/demo_deploy/hub_profiles.yaml`** (`smoke`, `default`; openFDA only via `--with openfda`).
  - **`up` steps:**
    1. **Preflight:** `az` signed in; Fabric token; capacity reachable; SP-create-workspace probe that names the tenant setting on failure; Node 22 and `npx rayfin` present.
    2. Ensure workspaces under `--prefix`, then deploy the profile's manifests and extras.
    3. **Under an SP**, record user-only item types as skipped (gotcha 10).
    4. **Catalog and connectors:** write the catalog, then render `demo-hub/rayfin/rayfin.yml` from the template using only deployed connectors, plus `rayfin/.env`.
    5. **Publish:** `npm ci && npm run build:fabric`, then `npx rayfin up --workspace-id <hub ws> --yes --json`. When `--non-interactive` is set, use `RAYFIN_TOKEN` and `RAYFIN_ENCRYPTION_FALLBACK_ENABLED=true`.
    6. Parse `hostingUrl` into state and print it.
    7. **On a Rayfin auth refusal in SP mode:** exit status `known-limitation` (a distinct exit code) and print the fallback command.
  - **`down`:** deletes only the workspaces in state whose names start with the prefix. It refuses an empty prefix. Interactive confirmation unless `--yes`.
  - **`status`:** state plus live presence.
- **Owned files:** `scripts/demo_deploy/hub.py` (new), `scripts/demo_deploy/hub_profiles.yaml` (new), `scripts/demo_deploy/__main__.py`, `validation/unit_tests/demo_hub/test_hub_cli.py`.
- **Must NOT touch:** `demo-hub/src/**`, `scripts/demo_deploy/extras/**`, `fabric.py`.
- **Depends on:** Items 1, 3, 4.
- **Acceptance criteria:**
  - AC5 and AC6 at the CLI level.
  - Tests check five things with mocks: dry-run plan output; `down` prefix guard (refuses an empty prefix and never touches unrecorded workspaces); connector rendering omits undeployed models; `known-limitation` exit path; the capacity is never scaled.
- **Pattern references:** `__main__.py:322-374` (lock, argparse, dispatch), `capacity.py` (read-only reference; don't call scale).

### Item 6 — GitHub workflows + CI coverage  (review: required)
- **Deliverable:**
  - **`.github/workflows/deploy-demo-hub.yml`:**
    - trigger and auth: `workflow_dispatch`, `environment: demo-hub`, `permissions: id-token: write, contents: read`, `azure/login@v3` with `allow-no-subscriptions: true`;
    - inputs: `capacity_id`, `prefix`, `profile`, `with_openfda`, `publish_hub`;
    - runs on Python 3.11 + Node 22: `hub up --non-interactive`, with `RAYFIN_TOKEN` from `az account get-access-token --resource https://api.fabric.microsoft.com` (masked);
    - on the `known-limitation` exit it uploads the hub `dist/` + catalog as a 1-day artifact and writes the fallback to the job summary;
    - it never echoes IDs to logs beyond the masked token.
  - **`.github/workflows/demo-hub-ci.yml`:** path filter `demo-hub/**`; Node 22; `npm ci && npm run lint && npm test && npm run build`.
  - **`run-tests.yml`:** add `scripts/demo_deploy/` to the ruff check and format lists, and fix any lint they surface in the files this PRP owns (pre-existing issues elsewhere in `scripts/demo_deploy` are fixed only if trivial; otherwise record them as a follow-up).
  - Update `tests/test_ci_workflow_contracts.py` if its contract requires it.
- **Owned files:** `.github/workflows/deploy-demo-hub.yml` (new), `.github/workflows/demo-hub-ci.yml` (new), `.github/workflows/run-tests.yml`, `tests/test_ci_workflow_contracts.py`, `scripts/demo_deploy/**/*.py` (lint-only fixes).
- **Must NOT touch:** `deploy-fabric.yml`, `docs.yml`, `secret-scan.yml`, `.gitleaks.toml` (an allowlist change needs operator approval).
- **Depends on:** Item 5.
- **Acceptance criteria:** AC8 (shape; the live outcome is in Item 8), AC9, AC12. `uvx --from actionlint-py actionlint .github/workflows/deploy-demo-hub.yml .github/workflows/demo-hub-ci.yml` is clean. The workflow-contract test passes.
- **Pattern references:** `deploy-fabric.yml:45-46,103,120-124`; `run-tests.yml:94-97`.

### Item 7 — Pages walkthrough + docs
- **Deliverable:** `docs/demo-hub/` with:
  - `index.md`: what you get, architecture mermaid, and what is skipped or optional;
  - `prerequisites.md`: capacity SKU and Fabric Apps regions; the three tenant settings; roles; SP creation; the federated credential subject `repo:<you>/<fork>:environment:demo-hub`; GitHub environment secrets;
  - `deploy-local.md`, `deploy-github-actions.md` (including the fallback and takeover note), `verify.md`, `cost-and-teardown.md` (pause the capacity, `hub down`, openFDA cost warning).
  
  Also: nav entry under Get Started in `mkdocs.yml`; a hub section in `scripts/demo_deploy/README.md`; `demo-hub/README.md`; a link from `README.md`; and a CHANGELOG line under Unreleased.
- **Owned files:** `docs/demo-hub/**` (new), `mkdocs.yml`, `scripts/demo_deploy/README.md`, `demo-hub/README.md`, `README.md`, `CHANGELOG.md`.
- **Must NOT touch:** `docs/use-cases/**`, other nav sections.
- **Depends on:** Items 5, 6. It may be drafted after Item 5 and finalized after Item 6.
- **Acceptance criteria:** AC10. Every command in the docs matches `--help` output, which a docs check verifies by running `python -m scripts.demo_deploy hub up --help`. Doc-contract tests pass.
- **Pattern references:** `mkdocs.yml:227-240`; existing tutorial style (emoji headers, mermaid, verification steps).

### Item 8 — Live smoke, hygiene sweep, close-out  (orchestrator, live)
- **Deliverable:**
  1. **Local run:** `python -m scripts.demo_deploy hub up --capacity-id <dev> --prefix "Hub Verify - " --profile smoke` as the operator identity, with bare `python`.
  2. **Verify:** the catalog holds only `Hub Verify - *` workspaces; the hub renders; deep links open; KPI strips are live; openFDA is absent.
  3. **OIDC prep (operator):** run `temp/demo-hub/add-federated-cred.ps1`, which Claude writes; it adds the federated credential for `environment:demo-hub` to the existing deploy SP, plus the GitHub environment secrets. The operator also confirms the SP is in the tenant-setting security groups.
  4. **OIDC run:** dispatch the workflow (prefix `Hub Verify CI - `) and record the Rayfin SP outcome (AC8).
  5. **Teardown:** `hub down` for both prefixes, then read back zero workspaces.
  6. **Production read-back:** the operator's production hub and the `VA - *`/`UC - *` workspaces are unchanged.
  7. **Hygiene sweep:** `gitleaks detect` over full history, the hygiene test, the GUID count on the diff, and Snyk.
  8. **PR and issue:** PR body with evidence; comment on #182.
- **Owned files:** `PRPs/active/demo-hub-publication.md` (Execution state, Completion note), `temp/demo-hub/**` (gitignored evidence and scripts).
- **Must NOT touch:** code (fixes go back to the owning item).
- **Depends on:** Items 2–7.
- **Acceptance criteria:** AC11, AC8 (live), AC3 (final).
- **Pattern references:** `PRPs/shipped/va-mission-showcase.md:538-553` (live smoke).

### Parallelization map
| Wave | Items | Notes |
|------|-------|-------|
| A | **0** (orchestrator, live) ∥ **1** | No shared files. |
| B | **2** (after 0) ∥ **4** (after 1) | 2 owns `demo-hub/**` and `.gitignore`; 4 owns `extras/**` and `pyproject`. |
| C | **3** (after 1+2) | Reviewer pass on 2+3 here, **before any push**. |
| D | **5** (after 1, 3, 4) | 5 and 1 share `__main__.py`: sequenced. |
| E | **6** (after 5) ∥ **7** draft | 7 finalizes after 6. |
| F | **8** | Live; one Spark-heavy deploy at a time. |

## Owned files (all items)
- `temp/demo-apps/fabric-demo-hub/src/data/demos.ts`, `temp/demo-apps/fabric-demo-hub/src/data/scripts.ts` (Item 0; untracked local repo)
- `scripts/demo_deploy/state.py`, `scripts/demo_deploy/hub_catalog.py`, `scripts/demo_deploy/hub.py`, `scripts/demo_deploy/hub_profiles.yaml`, `scripts/demo_deploy/__main__.py`, `scripts/demo_deploy/manifest.py`, `scripts/demo_deploy/extras/**`, `scripts/demo_deploy/**/*.py` (Item 6 lint-only), `scripts/demo_deploy/README.md`
- `validation/unit_tests/demo_hub/**`
- `demo-hub/**`
- `.gitignore`, `pyproject.toml`, `uv.lock`
- `.github/workflows/deploy-demo-hub.yml`, `.github/workflows/demo-hub-ci.yml`, `.github/workflows/run-tests.yml`, `tests/test_ci_workflow_contracts.py`
- `docs/demo-hub/**`, `mkdocs.yml`, `README.md`, `CHANGELOG.md`
- `PRPs/active/demo-hub-publication.md`, `temp/demo-hub/**`

## Validation gates
Run from the repo root of the `prp/demo-hub-publication` worktree, in bash. Forward slashes are deliberate.

```bash
# Repo fast gate (lint + doc contracts)
powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast

# New + existing toolkit tests
uv run pytest validation/unit_tests/demo_hub -q
uv run pytest tests/test_demo_deploy_manifest.py tests/test_demo_deploy_cli.py tests/test_ci_workflow_contracts.py tests/test_documentation_contracts.py --noconftest -q
uv run ruff check scripts/demo_deploy/ validation/unit_tests/demo_hub/
uv run ruff format --check scripts/demo_deploy/ validation/unit_tests/demo_hub/

# Hub (example catalog; no tenant needed)
(cd demo-hub && npm ci && npm run lint && npm test && npm run build)

# Workflows
uvx --from actionlint-py actionlint .github/workflows/deploy-demo-hub.yml .github/workflows/demo-hub-ci.yml

# Docs
uv run mkdocs build
python -m scripts.demo_deploy hub up --help

# Hygiene: prints counts only, never matches
git diff origin/main...HEAD -- demo-hub | grep -E '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}' | grep -vc '00000000-0000-0000-0000-'   # expect 0
git grep -c 'fabricapps\.net' -- demo-hub ':!demo-hub/README.md' | wc -l   # expect 0
gitleaks detect --source . --log-opts="origin/main..HEAD" --no-banner --redact   # expect no leaks

# Live (Item 8; az login to the demo tenant; bare python, not uv run)
python -m scripts.demo_deploy hub up --capacity-id "$DEV_CAPACITY_ID" --prefix "Hub Verify - " --profile smoke
python -m scripts.demo_deploy hub status --prefix "Hub Verify - "
python -m scripts.demo_deploy hub down --prefix "Hub Verify - " --yes
```
Snyk Code (MCP `snyk_code_scan`) on all new Python under `scripts/demo_deploy/` and the TS changed in `demo-hub/src/`: 0 new issues.

## Live smoke
**Required.** This PRP republishes the production hub (Item 0), deploys to Fabric, publishes a second Fabric App, and runs an OIDC workflow.
- **Orchestrator** (REST plus the browser it owns):
  - Item 0: curl and browser check of the VA links;
  - Item 8: local `hub up` smoke, catalog allow-list check, hub render, deep links, live KPIs, the OIDC dispatch and its outcome, teardown read-back, and the production read-back.
- **Operator:**
  - `npx rayfin login` for Item 0 and the Item 8 local publish, plus MFA;
  - runs `temp/demo-hub/add-federated-cred.ps1` and adds the GitHub environment secrets;
  - confirms the SP's membership in the tenant-setting groups;
  - runs the enforce_admins merge script at merge time (ask every time).
- **Budget:** existing dev capacity only, never scaled by `hub up`. The `smoke` profile only. openFDA is never run live in this PRP. Fabric App zip ≤100 MB.
- **Locks:** one Spark-heavy deploy at a time; `VA - *`, `UC - *` and the production hub are read-only except for Item 0's republish.

## CI parity
- CI runs `validation/unit_tests/` (now including `demo_hub/`) under Python 3.11 with uv, ruff on the extended path list, the mkdocs build (non-strict), the new `demo-hub-ci.yml` (Node 22), and secret-scan with gitleaks over full history.
- `tests/test_demo_deploy_*.py` remain local-only (pre-existing gap; follow-up issue).
- Live steps and `deploy-demo-hub.yml` are dispatch-only and never run on PRs.
- Draft PR at the first item merge: **only after** Item 2 + Item 3 reviewer approval and a clean local `gitleaks detect`. Before that, commits stay local.

## Constants mirroring ACs
| Constant (file) | AC | Test that asserts it |
|-----------------|----|----------------------|
| Catalog includes only workspaces present in state (`hub_catalog.py`) | AC4 | `test_hub_catalog.py::test_unrecorded_workspace_excluded` |
| Placeholder GUID prefix `00000000-0000-0000-0000-` is the only GUID form in `demo-hub/**` | AC3 | `test_hub_hygiene.py` |
| Banned private terms list (neutral wording) | AC2, AC3 | `test_hub_hygiene.py` |
| openFDA off by default; requires `--with openfda` + confirm | AC6 | `test_extras.py`, `test_hub_cli.py` |
| `hub down` refuses empty prefix; touches only state-recorded workspaces | AC5 | `test_hub_cli.py` |
| `known-limitation` distinct exit code | AC8 | `test_hub_cli.py` |
| `hub up` never calls capacity scale | AC5, Live smoke budget | `test_hub_cli.py` |
| Artifact retention 1 day, upload only on fallback | AC8, gotcha 17 | `tests/test_ci_workflow_contracts.py` (or actionlint-backed assertion) |
| Node 22 in hub CI | AC9 | `demo-hub-ci.yml` + `test_ci_workflow_contracts.py` |

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed (Clarifications 10–11 are stated defaults for confirmation at plan approval)
- [x] Owned files are glob-precise (they feed the overlap check)
- [x] No live claim overlaps the owned files (`next --json --session s-ceb4fd`: no claims)
- [x] The live smoke is decided
- [x] A constants-mirror test is listed for each numeric/guard AC

## Execution state
| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 0 | merged | (local hub git) | opus | VA links -> Pages committed in local hub (5bde2f1); vitest 309 pass / 1 pre-existing main.spec fail (baseline); build ok; also touched va.spec.tsx assertion (.md -> Pages URL). Republished (s-dee3bb): capacity resumed, `rayfin up --workspace-id <recorded> --json` status success. Live browser read of all 18 VA demo pages: 14 unique Pages slugs, 0 old-branch/blob links; 14/14 curl 200 (temp/demo-hub/item0-curl-live.txt). | 2026-12-07 |
| 1 | merged | worktree-agent-a5257a6d70eae5ee3 | sonnet | baf96d8 -> merge f50cd32; demo_hub 10 pass, demo_deploy 106 pass, validation/unit_tests 1337 pass / 1 skip, ruff clean, 0 real GUIDs | 2026-12-07 |
| 2 | merged | worktree-agent-aeec456b05ea58f87 (removed) | sonnet | APPROVED after 1 rework (Haiku CONFIRMED: 0 dashless in tree+history, pre-scrub commits not ancestors; pre-scrub branches/worktrees deleted). Reviewer (opus) CHANGES REQUIRED: 3 real Ontology item GUIDs as dash-less 32-hex suffixes in demo-catalog.example.json (7 lines). Rework (orchestrator): placeholders, hygiene rule `non-placeholder dashless GUID` + self-test, connector-config placeholder-prefix fix; Items 2+3 SQUASHED to 503e110 on af07022 so no pre-scrub blob is in to-be-pushed history (old merges acfd8fd/681e42c dropped, local only). Verified: vitest 313 pass/1 skip, build ok, demo_hub pytest 24 pass; history origin/main..HEAD dashless 0, dashed 1 (public-sample TMDL lineageTag in b499d01, removed in d6c26f0; not a tenant id), gitleaks clean. Earlier: lib/ ignore negation, main.spec fixed (npm overrides) | 2026-12-07 |
| 3 | merged | worktree-agent-ad45ce7a44d6df6d0 (removed) | sonnet | Squashed with Item 2 into 503e110 (see row 2). ac1064b content + spec fixes; requires:"azure" on benefits-assistant, claims DI, databricks zero-copy (Clar. 5); KPI strips hidden on placeholder ids | 2026-12-07 |
| 4 | merged | worktree-agent-acdca4c49f19e1fce | sonnet | b499d01+d6c26f0+f9dbe68 (orchestrator Snyk tar-slip fix) -> merge af07022; demo_hub 22 pass, demo_deploy cli/manifest 25 pass, ruff clean, uv lock --check ok, 0 real GUIDs, Snyk extras/ 0 issues; samples pinned b06c0ab, fabric-jumpstart 0.1.12, 21-ID English allow-list. Item 1 Snyk: 2 Low CWE-23 on operator-supplied --state path accepted (slug path is sanitized); 11 others pre-existing in local/runner.py. 1st dispatch of Items 2+4 spawned in nested hub repo (orchestrator cwd error), no changes, relaunched. | 2026-12-07 |
| 5 | merged | worktree-agent-ac3900eddcdd0ba89 | sonnet | 76d6ba6 cherry-picked as 358d7c0 (branch was cut from pre-scrub tip; cherry-pick keeps leak out); demo_hub 41 pass (17 hub CLI), demo_deploy 28 pass, ruff clean, smoke dry-run 12-step plan ok, Snyk 0 new; EXIT_KNOWN_LIMITATION=3 | 2026-12-07 |
| 6 | merged | worktree-agent-a2a528e626aeae936 | sonnet | 54af930 + orchestrator fix 005bf55 (pip install -r requirements.txt: generators run locally); actionlint clean (2 new files), workflow contracts 7 pass, ruff check+format scripts/demo_deploy/ validation/ clean (format-only fixes in 7 files), demo_hub 41 pass, demo_deploy 106 pass. Reviewer (opus) APPROVED -> merge 20bd8df. Reviewer follow-up fixed forward in 891a8d7 (failed deploy step outranks known-limitation exit; +1 test) | 2026-12-07 |
| 7 | merged | worktree-agent-ac8c7762f0561da04 | sonnet | 7cb0a6d -> merge 64b8386; 6 pages under docs/demo-hub/ + Get Started nav; mkdocs warnings 2 before / 2 after (0 demo-hub); doc+maintenance+workflow contracts 192 pass; every documented CLI flag matches --help (1 checker false positive: rayfin --yes); 0 GUIDs. Pre-push: validation/unit_tests 1369 pass/1 skip; demo_hub 42 pass on py3.10 and 3.13; gitleaks origin/main..HEAD clean | 2026-12-07 |
| 8 | merged | fix/demo-hub-odbc-install (#196, c625991) | opus | LOCAL SMOKE PASSED (s-dee3bb; capacity resumed F64, paused again after). Run 1 `hub up --prefix "Hub Verify - " --profile smoke`: exit 0; 4 use cases pipeline+refresh Completed, DAX smoke 1 row each; CMS items + pipeline Completed (30 min); Jumpstart installed; catalog 7 ws / 55 items, all prefixed, no openFDA; hub published as a separate app. DEFECT found live: hub matched cards to unprefixed names, so every card read "Not deployed", 0 deep links (45/45 pages). Fixed c16603e+a9b2a27 (catalog `prefix`, prefix-aware findWorkspace + VA items, UTF-8 subprocess decode, local-interpreter doc), reviewer (opus) APPROVED, merge 31fde62; vitest 316 pass/1 skip, demo_hub pytest 43 pass, Snyk 0 new. Run 2 (same prefix): exit 0, same 7 ws ids, 0 duplicate items (idempotent). Browser: 67 demo pages, 36 deep links -> 5 ws all in catalog (hash match), 1 tenant, 0 placeholder; 8 demos deployed, 3 Azure-optional; live VA KPIs (4,619 pending / 979 backlog). `hub down`: 7 deleted, read-back 0 Hub Verify; other 72 ws and VA/UC 25 ws / 390 items hash-identical before/after; production hub item present. gitleaks origin/main..HEAD clean, 0 non-placeholder GUIDs. Local-run note: needs `uv run --group demo-hub --with pyodbc` (or pip pyodbc + fabric-jumpstart); doc fixed. OIDC SMOKE (2026-12-08, `Hub Verify CI - `, smoke profile, from fix/demo-hub-odbc-install): #189 merged 8df277f; public-log hardening #195 merged 0477f88 (capacity id -> env secret, ci_mask on every recorded id/host). Six dispatches surfaced and fixed, in order: gpg needs --batch (7c55781); repo uses GitHub immutable OIDC subjects -> AADSTS700213 (credential re-created from the API prefix; doc 4cf50eb); SP outside the tenant-setting group -> HTTP 401 (operator-approved add to the group); SP had no capacity role -> 'capacity not found' (operator-approved capacity admin; doc 1cb2c50); azure/login assertion expires in minutes -> token fetches failed after use case 1 (OIDC re-login, 51ec8b4, 4 tests). Run 6 (48112692587): preflight ok as SP; 4 use cases pipeline+refresh Completed; CMS deployed; Jumpstart installed; catalog 7 ws / 47 items; **hub published under the service principal (AC8: published, not known-limitation)**; exit 1 only because the post-refresh DAX smoke returned 401 PowerBINotAuthorizedException on all 4 models: documented limit, executeQueries does not support SPs on SSO-enabled models (Direct Lake default). Log scan: capacity/tenant/client ids, 7 CI ws ids, all CI item ids, hub host and 32-hex: 0 hits. Teardown: operator-approved admin add + delete of the 7 CI ws; admin read-back 0; production 72 ws and VA/UC 25 ws / 390 items hash-identical; capacity paused. Because the DAX smoke raised, run 6 also skipped each use case's report and data agent. Operator decision: under an SP, report the DAX smoke as skipped and continue (`model.smoke_dax`, 4 tests, doc), with no OIDC rerun. SP grants: keep the tenant-setting group membership; capacity admin -> contributor (#197). #196 merged c625991 (operator script; enforce_admins restored). AC11 OIDC half partly met -> #199. | 2026-12-08 |

## Completion note (filled at ship)

**Shipped 2026-12-08** (sessions s-a149be and s-dee3bb).

### PRs and merge commits

| PR | What it carried | Merge commit |
|----|-----------------|--------------|
| #189 | Items 1-7, plus the Item 8 prefix-lookup fix | 8df277f |
| #195 | Public-log hardening: capacity id from an environment secret, `ci_mask` on every recorded id and on the hub host | 0477f88 |
| #196 | OIDC-path fixes: gpg `--batch`, OIDC re-login, DAX smoke skipped under an SP, subject and SP-role docs | c625991 |

Item 0 was a republish of the production hub from the operator's local hub repo; it has no commit in this repo.

### AC evidence

| AC | Met | Evidence |
|----|-----|----------|
| AC1 | yes | Row 0: republished, 14/14 VA Pages slugs return curl 200, 0 old links on the live pages |
| AC2 | yes | Rows 2-3: fresh copy squashed to 503e110, scrubbed, cards re-homed |
| AC3 | yes | `test_hub_hygiene.py` collected by CI Unit Tests (green on #196); gitleaks clean origin/main..HEAD; secret-scan green on main c625991 |
| AC4 | yes | Rows 1 and 3; the live catalog held 7 recorded workspaces, all prefixed, allow-list only |
| AC5 | yes | Row 8 local runs: run 1 exit 0, run 2 idempotent (same ids, 0 duplicate items), `hub down` read back 0 |
| AC6 | yes | `test_hub_cli.py::test_openfda_absent_by_default_and_refused_noninteractive`, `test_openfda_typed_confirmation`, `test_extras.py::test_openfda_build_refuses_without_confirmation` |
| AC7 | yes | Row 3 `requires: "azure"`; browser check: 3 Azure-optional cards, never deployed |
| AC8 | yes | Run 6 (48112692587): **hub published under the service principal**, so the known-limitation path was not needed |
| AC9 | yes | `demo-hub-ci.yml` green (for example 219965e); main.spec fixed in Item 2 |
| AC10 | yes | Row 7; the subject and SP-role sections were corrected in #196 after the live run |
| AC11 | partly | Local half met; the OIDC half is below |
| AC12 | yes | `run-tests.yml` ruff covers `scripts/demo_deploy/` and `validation/`; tests under `validation/unit_tests/demo_hub/` (52); Snyk 0 new on changed files |

### Acceptance criteria not met

- **AC11, live smoke (OIDC half).**
  - **Measured:** OIDC run 6 deployed every demo and published a separate hub under the SP, but exited 1 because the post-refresh DAX smoke returned 401. That is the documented executeQueries limit for SPs on SSO / Direct Lake models. The SP-published hub was not rendered in a browser.
  - **Target:** one OIDC workflow run from zero to a working, rendered hub, with zero `Hub Verify - *` workspaces after teardown and production unchanged.
  - **Met parts:** teardown read back 0, production was hash-identical, and the log scan found 0 leaked ids or hosts.
  - **Operator decision, 2026-12-08:** fix forward in #196, so the DAX smoke is reported as skipped under an SP and the use case continues. No OIDC rerun now, to save capacity time.
  - **Follow-up:** #199.

### Deviations from the blueprint

- Item 8's live OIDC smoke surfaced six defects. Each was fixed forward in a small PR rather than inside Item 8's branch:
  - a public-log leak, fixed before the first dispatch (#195);
  - gpg needing `--batch`;
  - GitHub's immutable OIDC subject format;
  - the SP outside the tenant-setting group (operator granted);
  - the SP with no capacity role (operator made it capacity admin);
  - OIDC assertion expiry mid-run.
- The prefix-aware catalog lookup was not in the blueprint. The local smoke found it, every card read "Not deployed", and it was fixed in #189.
- The DAX smoke behaves differently under an SP: it is skipped, not fatal. Decided 2026-12-08.
- The deploy SP is a capacity **admin**, not a contributor. Contributor can be granted only in the portal, and the portal hides a paused capacity. Tracked in #197.

### Descoped

- None. openFDA was never run live, as Clarification 8 planned.

### Follow-ups

- #197: downgrade the SP to capacity contributor.
- #198: run `tests/test_demo_deploy_*.py` in CI, and mypy over `scripts/demo_deploy`.
- #199: rerun the OIDC smoke to green and render the SP-published hub.
- #190: the Playwright keno test, which already failed on main before this PRP.

## Close-out checklist
- [x] AC table: each AC met or not met, with the decision for every not-met one
- [x] Rayfin SP outcome recorded (published via SP, or known-limitation + fallback verified)
- [x] CI green, with evidence (required `CI Gate` green on #189, #195 and #196; the only red check is the pre-existing Playwright test, #190)
- [x] `Hub Verify*` workspaces read back as zero; production hub unchanged
- [ ] Claim released; worktrees removed (`/prp:prp-cleanup`)
- [x] CHANGELOG line under Unreleased
- [x] Follow-up issue: `tests/test_demo_deploy_*.py` in CI; mypy over `scripts/demo_deploy` (#198)
- [ ] #182 closed with a link to the walkthrough
