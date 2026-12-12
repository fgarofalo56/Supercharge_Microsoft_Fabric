---
name: demo-hub-followups
status: shipped
shipped: 2026-12-10
pr: 208
ac_not_met: [AC4, AC5, AC7]
started: 2026-12-09
branch: feat/demo-hub-followups
priority: P1
order: 100
depends_on: [demo-hub-publication]
review: none
orchestrator_model: opus
implementer_model: sonnet
created: 2026-12-09
issues: [197, 198, 199]
execution: session
max_lanes: 1
---

# PRP: Demo Hub follow-ups (CI coverage, least-privilege SP, AC11 OIDC smoke)

## Goal
Close the three loose ends the shipped [`demo-hub-publication`](../shipped/demo-hub-publication.md) PRP left open, so that someone who forks the repo gets a push-button path that is tested in CI, runs with least privilege, and is proven green end to end:

- **#198, CI coverage.** The eight `tests/test_demo_deploy_*.py` files never run in CI, and mypy does not cover `scripts/demo_deploy/`.
- **#197, least privilege.** The deploy service principal (SP) is a capacity **admin** on the dev capacity, because that is the only role ARM can grant. Downgrade it to capacity **contributor**.
- **#199, AC11.** No OIDC run has exited 0 yet, and nobody has looked at the SP-published hub in a browser. Run one `deploy-demo-hub.yml` dispatch to green, render the hub, then tear it down.

Why now: AC11 is the parent PRP's only unmet criterion (`ac_not_met: [AC11]`), and an over-privileged SP is a standing security debt on a public repo.

## Acceptance criteria
- [x] **AC1 (#198, tests in CI).** `run-tests.yml` runs `python -m pytest tests/test_demo_deploy_*.py --noconftest -q` on every PR, in the `changes` job. `tests/test_ci_workflow_contracts.py` asserts that the command is present.
- [x] **AC2 (#198, mypy in CI).** `run-tests.yml` runs mypy over `scripts/demo_deploy/` as a separate, blocking step in `lint-and-typecheck`. The step uses the same flags as the generators step. The two existing errors (`extras/cms.py:287` arg-type, `__main__.py:325` no-any-return) are fixed in code, with no `# type: ignore`, no new `[[tool.mypy.overrides]]` and no `ignore_errors`. A contract test asserts that the step exists.
- [x] **AC3 (#198, path filter).** The `changes` job's `python` filter includes `scripts/demo_deploy/**` and `tests/test_demo_deploy_*.py`, so a PR that touches only demo_deploy still runs lint and type checking. A contract test asserts both entries.
- [ ] **AC4 (#197, contributor).** The deploy SP is listed under the dev capacity's **Contributor permissions**, and `az fabric capacity show ... --query administration.members` no longer contains the SP's object id. Every human admin that was present before is still present (compared against a before snapshot, by count and a hash of the sorted members).
- [ ] **AC5 (#197, preflight still passes).** Run as the SP with contributor only, preflight prints `preflight ok`, measured in the AC6 OIDC run. **If it fails**, follow Clarification 3: restore admin, document the measured limitation and keep #197 open.
- [x] **AC6 (#199, green OIDC run).** One `deploy-demo-hub.yml` dispatch from `main` with prefix `Hub Verify CI - `, `profile=smoke`, `with_openfda=false` and `publish_hub=true` exits 0 with outcome `ok`. Its log shows `DAX smoke skipped: executeQueries does not support service principals on SSO-enabled (Direct Lake) models` for each use case, and each use case's report and data agent exist (read back via REST).
- [ ] **AC7 (#199, render).** After the operator is added as a viewer on `Hub Verify CI - Hub` through the admin API, the hub opens in the browser. Cards render, at least one deep link per deployed use case opens a workspace in the catalog, and KPI strips load live values (not placeholders).
- [x] **AC8 (#199, public log hygiene).** A scan of the run log finds 0 hits for the capacity id, tenant id, client id, the 7 CI workspace ids, the CI item ids, the hub host and any non-placeholder 32-hex GUID. The scan script prints counts only.
- [x] **AC9 (#199, teardown).** All `Hub Verify CI - *` workspaces are deleted, and an admin read-back returns 0. The production hub and the `VA - *` / `UC - *` workspaces hash the same before and after (`temp/demo-hub/ws_snapshot.py`). The capacity ends **paused**.
- [x] **AC10 (docs).** `docs/demo-hub/prerequisites.md` states the measured outcome: contributor is enough (with the portal step) or not (with the evidence). `CHANGELOG.md` `[Unreleased]` records the CI coverage and the least-privilege change.

## Clarifications (decided)
| # | Question | Options offered | Decision |
|---|----------|-----------------|----------|
| 1 | Priority | P1 / P2 / P3 | **P1**: closes the parent PRP's unmet AC11 and an over-privileged SP. It is the only real backlog item (2026-12-09). |
| 2 | Who does the #197 portal step (Capacity settings -> Contributor permissions)? | Claude via Chrome / operator by hand | **Claude via Chrome.** The operator signs in to the tenant that owns the capacity, plus MFA, only if prompted. Credentials stay with the operator. |
| 3 | What if preflight fails as a contributor-only SP? | Restore admin + document / stop and ask / skip #199 | **Restore admin and document.** Put the SP back as capacity admin so the #199 run still happens in the same capacity window. Record the measured limitation in `prerequisites.md` and this PRP. Leave #197 open with the evidence. |
| 4 | Review pass | none / required | **none.** The code diff is small (CI list, 2 mypy fixes, contract tests). Each live step is operator-approved, and AC8's log scan is the public-repo safeguard. |
| 5 | Order of the live steps (stated default) | #197 then #199 in one window / separate windows | **One capacity window, #197 first**, so the AC6 run is also the AC5 proof that contributor is enough. The dispatch runs after Item 1 is merged to `main`, so the live run exercises the final code. |
| 6 | Execution mode (stated by rule) | session / orchestrated / factory | **session**, `max_lanes: 1`. This PRP has a live smoke and changes the capacity's role list, which is hard to reverse, so the rule requires `session`. The items run in sequence (see the parallelization note). |

## Context manifest (curated codebase intelligence)

### Files that matter
- `.github/workflows/run-tests.yml`:
  - `:40-55`: the `changes` job's `dorny/paths-filter` `python` filter. It includes neither `scripts/demo_deploy/**` nor `tests/test_demo_deploy_*`.
  - `:57-70`: the "Validate repository paths and README sample" step. It installs `pytest pandas numpy PyYAML faker tqdm`, then runs the named `tests/` files with `--noconftest -q` (lines 65, 66, 70).
  - `:72-76`: `lint-and-typecheck` runs only when `needs.changes.outputs.python == 'true'`.
  - `:87-91`: installs `requirements.txt`, ruff and mypy.
  - `:93-97`: ruff check and format already cover `scripts/demo_deploy/` (clean today: 23 files formatted).
  - `:98-109`: the mypy step, with the comment block about `MYPYPATH`. Command: `python -m mypy --python-version 3.11 data_generation/generators/ --ignore-missing-imports --namespace-packages --explicit-package-bases`.
  - `:589`: `ci-gate.needs`.
- `tests/test_ci_workflow_contracts.py`:
  - `:10-17`: `load_workflow` (handles YAML 1.1 `on` -> `True`);
  - `:20-24`: `ci-gate.needs` must equal every job except `ci-gate` and `test-summary`;
  - `:99-106`: `capacity_id` must not be a dispatch input;
  - `:109-122`: asserts on a step's `run` string (the pattern to copy).
- `tests/test_demo_deploy_{agent,capacity,cli,convert,local,manifest,model,report}.py`: 106 tests. They import only the stdlib, `yaml`, `pytest` and `scripts.demo_deploy`. `model.py:51-53,82` imports pyodbc lazily, so no `demo-hub` uv group is needed (`pyproject.toml:155-158` is for `extras/` only).
- `scripts/demo_deploy/extras/cms.py:287`: mypy arg-type error (`str | None` passed where `str` is expected).
- `scripts/demo_deploy/__main__.py:325`: mypy no-any-return in a `bool` function.
- `pyproject.toml:76-94`: `[tool.mypy]`. Its `[[tool.mypy.overrides]]` module names match nothing (mypy notes this). Leave them alone; this PRP is not the place to change them.
- `scripts/demo_deploy/hub.py:153-172`: preflight calls `f.call("GET", "capacities")`. A non-2xx gives `capacity list failed: HTTP {status}` (:169). A missing id gives `capacity not found or not visible to this identity` (:172). `:177` gives `service principal cannot create workspaces`.
- `scripts/demo_deploy/model.py:233-262`: `SP_DAX_SKIP` plus `smoke_dax`. On a 401 with an SP token it returns the skip text. `__main__.py:197` prints `  DAX smoke {...}`.
- `scripts/demo_deploy/state.py:23-33`: `ci_mask`, a no-op unless `GITHUB_ACTIONS == "true"`.
- `scripts/demo_deploy/hub.py:506-518`: `run_down`, which refuses an empty prefix and deletes only the state-recorded workspaces that match the prefix. CI state lives on the runner, so CI workspaces are torn down through the admin API (see Item 3).
- `.github/workflows/deploy-demo-hub.yml`:
  - `:21-43`: inputs `prefix`, `profile`, `with_openfda`, `publish_hub`;
  - `:57`: `environment: demo-hub`;
  - `:109-112`: the env mapping;
  - `:126-128`: `hub up ... --non-interactive --yes`;
  - `:134-135`: exit 3 maps to `known-limitation`;
  - `:144`: the publish step runs only if outcome is `ok` and `publish_hub` is set.
- `docs/demo-hub/prerequisites.md:26-31`: roles. Line 28 is the local user role. Line 31 is the CI SP capacity role: the portal contributor path, or `az fabric capacity update --administration` (which replaces the whole list).
- `docs/demo-hub/deploy-github-actions.md` and `docs/demo-hub/verify.md` are where a verified-run note belongs, if one is needed. `site/` is build output; never edit it.
- `temp/demo-hub/ws_snapshot.py`: the operator-local before/after snapshot (`az rest` GET, prints counts and hashes only). `temp/demo-hub/add-federated-cred.ps1` is the earlier OIDC prep and is not needed again.
- `.claude/hooks/config.ps1`:
  - `:155`: `$TestCmd`, three contract files under `uv run pytest`;
  - `:149`: `$TypecheckCmd`, generators only;
  - `:143`: `$LintAllCmd`, excludes demo_deploy.
- `CHANGELOG.md:36`: `## 🔮 [Unreleased]`. Hand-maintained, Keep-a-Changelog style, no release-please.

### Patterns to match
- `run-tests.yml:62-66`: add a line under "Validate repository paths and README sample", written the same way (`python -m pytest <files> --noconftest -q`).
- `run-tests.yml:104-109`: add a **new** step after it, "Run mypy on demo_deploy", with the same flags and target `scripts/demo_deploy/`, plus a short comment saying it is blocking (#198).
- `tests/test_ci_workflow_contracts.py:109-122`: new tests find the step by `name`, then assert on its `run` string. One test per AC (AC1, AC2, AC3).
- mypy fixes: narrow types explicitly (an `if x is None: raise ...` or a typed default for `cms.py:287`; `bool(...)` or a typed local for `__main__.py:325`). Match the surrounding error style (`RuntimeError` with a one-line message).

### Conventions
- Conventional Commits (`ci:`, `fix:`, `docs:`). Every commit ends with the Co-Authored-By trailer.
- Top-level `tests/` sits outside the pytest `testpaths`, so every file is named explicitly in CI.
- Public repo: no tenant, capacity, client, workspace or item ids, and no hub host, in any committed file or log. Placeholders use the `00000000-0000-0000-0000-` prefix.

### Gotchas
1. **Use `python -m pytest`, not `uv run pytest`,** for `tests/test_demo_deploy_*`. `uv run pytest` fails at collection with `ModuleNotFoundError: No module named 'scripts'`, because only `python -m` puts the cwd on `sys.path`. CI already uses `python -m pytest`.
2. **Don't add a new CI job** for the tests. Use a new *line or step* in an existing job: a new job would also have to join `ci-gate.needs` (`test_ci_workflow_contracts.py:20-24`).
3. **Keep the generators mypy command unchanged.** The comment at `run-tests.yml:98-103` explains that `MYPYPATH` and `--explicit-package-bases` interact badly ("Source file found twice"). Before pushing, check the new step locally with the *exact CI flags*: `python -m mypy --python-version 3.11 scripts/demo_deploy/ --ignore-missing-imports --namespace-packages --explicit-package-bases`.
4. **`--administration` replaces the whole admin list.** Snapshot the members first (count plus hash), then rebuild the list without the SP and with every human admin, then read it back.
5. **The Fabric admin portal does not list a paused capacity,** and it shows only the signed-in tenant's capacities. Resume the capacity first, and sign in to the tenant that owns it.
6. **The SP owns the CI workspaces,** so the operator can't see them. Use the Power BI admin API to add the operator (viewer for the render, admin for the delete), then delete. All of this is operator-approved, as in the parent PRP's run 6.
7. **The OIDC assertion expires within minutes.** This was fixed by the re-login in 51ec8b4. If token errors come back after use case 1, look there first.
8. **A live deploy under `uv run` fails at the model step (no pyodbc).** This matters only if a local fallback run is needed: use bare `python`.
9. **Capacity cost.** It resumes at F64 and bills while running. Pause it at the end of the window, even when a step failed.

### External references
- Fabric capacity contributor permissions (portal): https://learn.microsoft.com/en-us/fabric/admin/capacity-settings ("Contributor permissions" under the capacity's settings)
- `az fabric capacity` (resume / suspend / update / show): https://learn.microsoft.com/en-us/cli/azure/fabric/capacity
- Power BI admin, add a user to a workspace as admin: https://learn.microsoft.com/en-us/rest/api/power-bi/admin/groups-add-user-as-admin
- Fabric core, delete a workspace: https://learn.microsoft.com/en-us/rest/api/fabric/core/workspaces/delete-workspace
- Service principal support and the `executeQueries` limit on SSO / Direct Lake models: https://learn.microsoft.com/en-us/rest/api/power-bi/datasets/execute-queries ("Limitations")
- SP tenant settings: https://learn.microsoft.com/en-us/fabric/admin/service-admin-portal-developer

## Implementation blueprint
Parallelization: **none.** Item 1 is code and could run alone, but Items 2 and 3 share one capacity window and Item 3 dispatches from `main` after Item 1 merges. Running Item 1 alongside a running capacity would only bill idle F64 time. Order: 1 -> merge to `main` -> 2 -> 3, with 2 and 3 back to back in one window.

### Item 1 — CI: demo_deploy tests and blocking mypy (#198)
- **Deliverable:**
  - `run-tests.yml` runs the 8 demo_deploy test files in the `changes` job (AC1).
  - A new blocking mypy step covers `scripts/demo_deploy/` (AC2).
  - The path filter is extended (AC3).
  - The 2 mypy errors are fixed in code.
  - Contract tests cover all three.
  - A CHANGELOG line is added.
- **Owned files (may edit):**
  - `.github/workflows/run-tests.yml`
  - `tests/test_ci_workflow_contracts.py`
  - `scripts/demo_deploy/extras/cms.py`
  - `scripts/demo_deploy/__main__.py`
  - `CHANGELOG.md`
- **Must NOT touch:**
  - `pyproject.toml` (no mypy overrides or ignores)
  - the existing generators mypy command
  - `.claude/hooks/config.ps1`
  - `.github/workflows/deploy-demo-hub.yml`
  - `docs/**`
- **Depends on:** none.
- **Acceptance criteria:**
  - AC1, AC2 and AC3 are met.
  - `python -m mypy --python-version 3.11 scripts/demo_deploy/ --ignore-missing-imports --namespace-packages --explicit-package-bases` reports 0 errors.
  - `python -m pytest tests/test_demo_deploy_*.py tests/test_ci_workflow_contracts.py --noconftest -q` passes (106 demo_deploy tests plus the contracts).
  - ruff check and format are clean on the touched files.
  - `uvx --from actionlint-py actionlint .github/workflows/run-tests.yml` is clean.
  - Snyk Code reports 0 new issues on the two `.py` files.
  - The PR's CI is green, and the run log shows the new test line and the new mypy step executing.
- **Pattern references:** `run-tests.yml:62-66`, `:104-109`; `tests/test_ci_workflow_contracts.py:10-17`, `:109-122`; Gotchas 1-3.

### Item 2 — Downgrade the deploy SP to capacity contributor (#197)  (orchestrator, live)
- **Deliverable:** the SP is a capacity contributor, not an admin (AC4), with before and after evidence and the doc updated (AC10, prerequisites part).
- **Owned files (may edit):**
  - `docs/demo-hub/prerequisites.md`
  - `temp/demo-hub/*` (operator-local, gitignored, never committed)
  - this PRP's Execution state
- **Must NOT touch:**
  - `scripts/**`
  - `.github/**`
  - any capacity setting other than the contributor and admin lists
  - the capacity SKU (never scale)
- **Depends on:** Item 1 merged to `main` (for the window, not the code).
- **Steps:**
  1. Ask the operator before resuming. Then `az fabric capacity resume`, and wait until the state is `Active`.
  2. Snapshot `administration.members` (count plus a sha256 of the sorted list, printed; values never echoed into the conversation or a log). Snapshot the workspaces with `temp/demo-hub/ws_snapshot.py`.
  3. In Claude in Chrome, open Fabric admin portal -> Capacity settings -> Fabric Capacity -> the dev capacity -> **Contributor permissions**, and add the deploy SP. The operator signs in if prompted. Read the list back.
  4. Ask the operator, then run `az fabric capacity update ... --administration "{members:[<every human admin from the snapshot>]}"`. The admin UPNs come from the operator-local snapshot file and are never pasted into the conversation.
  5. Read back the members. The SP is absent, the human count equals the snapshot count minus 1, and the hash matches the expected list.
- **Acceptance criteria:**
  - AC4 is met.
  - AC5 is met through Item 3's run, or Clarification 3's fallback is applied and recorded.
  - `prerequisites.md:31` states the measured outcome. On success, contributor is "the verified least-privilege role" with the portal steps, and the admin `az` route stays as the alternative with its replaces-the-list warning.
- **Pattern references:** the #197 issue steps; Gotchas 4-5; parent PRP Clarification 14 (the orchestrator resumes and pauses).

### Item 3 — Green OIDC smoke, hub render, teardown (#199, AC11)  (orchestrator, live)
- **Deliverable:** one green OIDC run (AC6), the SP-published hub rendered (AC7), a clean log scan (AC8), teardown read back to zero with production unchanged and the capacity paused (AC9), and the docs and CHANGELOG lines (AC10).
- **Owned files (may edit):**
  - `docs/demo-hub/deploy-github-actions.md`
  - `docs/demo-hub/verify.md`
  - `CHANGELOG.md`
  - `temp/demo-hub/*` (operator-local)
  - this PRP's Execution state
- **Must NOT touch:**
  - `scripts/**` and `.github/**` (a defect found live is fixed forward in a separate small PR, as the parent PRP did, and not edited inside this item)
  - the production hub
  - `VA - *` / `UC - *` workspaces
- **Depends on:** Item 2, in the same capacity window.
- **Steps:**
  1. Dispatch `deploy-demo-hub.yml` from `main` with `prefix="Hub Verify CI - "`, `profile=smoke`, `with_openfda=false`, `publish_hub=true`. Wait for it once with a bounded timeout (no polling loop).
  2. Check AC6: exit 0, outcome `ok`, `preflight ok` (which is AC5), the `DAX smoke skipped: ...` line per use case, and the report and data agent read back via REST.
  3. Download the run log to `temp/demo-hub/`, then run the AC8 scan, which prints counts only.
  4. Ask the operator, then add the operator as a viewer on `Hub Verify CI - Hub` through the admin API. Open the hub in Claude in Chrome and check AC7: cards, deep links into catalog workspaces, live KPIs.
  5. Ask the operator, then add the operator as an admin on each `Hub Verify CI - *` workspace through the admin API, delete each one, and read back 0. Re-run `ws_snapshot.py` and compare it to Item 2's snapshot (AC9).
  6. `az fabric capacity suspend` and read back `Paused`. This step **runs even if an earlier step failed.**
  7. Record the evidence in Execution state. Close #197 if AC5 passed (otherwise comment the evidence and leave it open), close #199, and comment the evidence on each issue.
- **Acceptance criteria:** AC6-AC10 are met, and the parent PRP's AC11 OIDC half is met.
- **Pattern references:** the parent PRP's Execution state row 8 (run 6 evidence format, log scan, teardown); Gotchas 6-9.

## Owned files (all items)
- `.github/workflows/run-tests.yml`
- `tests/test_ci_workflow_contracts.py`
- `scripts/demo_deploy/extras/cms.py`
- `scripts/demo_deploy/__main__.py`
- `docs/demo-hub/prerequisites.md`
- `docs/demo-hub/deploy-github-actions.md`
- `docs/demo-hub/verify.md`
- `CHANGELOG.md`
- `PRPs/backlog/demo-hub-followups.md`

## Validation gates
```bash
# Default fast gate
powershell -NoProfile -ExecutionPolicy Bypass -File .claude/hooks/run-tests.ps1 -Fast

# Item 1 (python -m, NOT uv run: see Gotcha 1)
python -m pytest tests/test_demo_deploy_*.py tests/test_ci_workflow_contracts.py --noconftest -q
python -m mypy --python-version 3.11 scripts/demo_deploy/ --ignore-missing-imports --namespace-packages --explicit-package-bases   # expect: Success: no issues found
python -m mypy --python-version 3.11 data_generation/generators/ --ignore-missing-imports --namespace-packages --explicit-package-bases   # unchanged, still 0
uv run ruff check scripts/demo_deploy/ tests/test_ci_workflow_contracts.py
uv run ruff format --check scripts/demo_deploy/ tests/test_ci_workflow_contracts.py
uvx --from actionlint-py actionlint .github/workflows/run-tests.yml

# Docs
uv run mkdocs build

# Hygiene: prints counts only, never matches
git diff origin/main...HEAD | grep -E '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}' | grep -vc '00000000-0000-0000-0000-'   # expect 0
gitleaks detect --source . --log-opts="origin/main..HEAD" --no-banner --redact   # expect no leaks

# Live (Items 2-3; az login to the demo tenant; every resume, role change, admin add and delete is asked first)
az fabric capacity resume --resource-group "$RG" --capacity-name "$CAP"
gh workflow run deploy-demo-hub.yml --ref main -f prefix="Hub Verify CI - " -f profile=smoke -f with_openfda=false -f publish_hub=true
az fabric capacity suspend --resource-group "$RG" --capacity-name "$CAP"
```
Snyk Code (MCP `snyk_code_scan`) on `scripts/demo_deploy/extras/cms.py` and `scripts/demo_deploy/__main__.py`: 0 new issues.

## Live smoke
**Required.** This PRP changes the capacity's role lists, runs an OIDC deploy, publishes a separate Fabric App, and tears it down.
- **Orchestrator** (az CLI, REST and the Chrome tab it owns):
  - capacity resume and suspend;
  - role snapshots and read-backs;
  - the portal contributor add;
  - the dispatch and its outcome;
  - REST read-back of reports and agents;
  - the log scan;
  - the hub render (cards, deep links, KPIs);
  - the admin-API viewer add, the admin add and delete, and the read-backs;
  - the before and after production hash.
- **Operator:**
  - sign-in plus MFA in the portal, if prompted;
  - a yes before each of: the capacity resume, the `--administration` update, the admin-API adds, and the workspace deletes.
- **Budget:** the existing dev capacity only, never scaled. One capacity window. The `smoke` profile only. openFDA is never run. If AC6 fails, at most one more dispatch after a fix-forward PR merges; a third attempt needs the operator's yes.
- **Locks:** one Spark-heavy deploy at a time. The production hub and the `VA - *` / `UC - *` workspaces are read-only.

## CI parity
- After Item 1, CI runs `tests/test_demo_deploy_*.py` on every PR (the `changes` job is unconditional) and mypy over `scripts/demo_deploy/` whenever the `python` filter matches, which now includes demo_deploy.
- The local fast gate (`config.ps1` `$TestCmd`) still excludes the demo_deploy tests, because it uses `uv run pytest` (Gotcha 1). That is out of scope here and noted for a follow-up if it matters.
- `deploy-demo-hub.yml` is dispatch-only and never runs on PRs.
- Draft PR at the first commit of Item 1. Items 2-3 produce only doc commits, on a small follow-up PR or the same branch before it merges.

## Constants mirroring ACs
| Constant (file) | AC | Test that asserts it |
|-----------------|----|----------------------|
| `tests/test_demo_deploy_*.py` run in the `changes` job (`run-tests.yml`) | AC1 | `test_ci_workflow_contracts.py::test_demo_deploy_tests_run_in_ci` |
| A blocking mypy step over `scripts/demo_deploy/` with the generators' flags (`run-tests.yml`) | AC2 | `test_ci_workflow_contracts.py::test_mypy_covers_demo_deploy` |
| The `python` path filter includes `scripts/demo_deploy/**` and `tests/test_demo_deploy_*.py` | AC3 | `test_ci_workflow_contracts.py::test_python_filter_covers_demo_deploy` |
| `ci-gate.needs` still equals every job (no new job added) | AC1 (Gotcha 2) | `test_ci_workflow_contracts.py::test_ci_gate_covers_all_validation_jobs` (existing) |
| `capacity_id` is not a dispatch input | AC8 | `test_ci_workflow_contracts.py:99-106` (existing) |

## Close-out checklist
- [ ] Every AC is ticked with evidence, or deferred with a reason.
- [ ] #198 is closed by Item 1's PR. #199 is closed with run evidence. #197 is closed, or left open with evidence if Clarification 3 applied.
- [ ] Capacity read back `Paused`. `Hub Verify CI - *` read back 0. Production hash unchanged.
- [ ] The parent PRP's AC11 is noted as met in this PRP's Completion note. The shipped parent file is not edited.
- [ ] `prp_index.py build` and `check` are clean, and the PRP is moved to `shipped/` with `shipped:` and `pr:`.

## Definition of Ready check
- [x] Every item has owned files declared
- [x] Every item has acceptance criteria and pattern references
- [x] Gates are executable commands, not intentions
- [x] All clarification questions are decided, not guessed (5 and 6 are stated defaults, by rule)
- [x] Owned files are glob-precise (they feed the overlap check)
- [x] No live claim overlaps the owned files (`next --json --session s-c4d523`: no claims)
- [x] The live smoke is decided
- [x] A constants-mirror test is listed for each guard AC

## Execution state
| Item | Status | Branch | Model | Evidence | Updated |
|------|--------|--------|-------|----------|---------|
| 1 | merged | feat/demo-hub-followups-item1 | sonnet | 6168e8f ff-merged. pytest demo_deploy+contracts 116 passed; mypy demo_deploy 0 (22 files); ruff check+format clean; actionlint 0 on edits (13 pre-existing SC notes at :627); Snyk 0 new (13 pre-existing in runner.py/__main__.py, untouched lines); GUID 0; gitleaks clean. Generators mypy 1 error (va/health_access.py:56) pre-existing locally on base, numpy 2.5.4 stubs; CI decides | 2026-12-09 |
| 2 | descoped | feat/demo-hub-followups | opus | AC4 met, then AC5 FAILED, so Clarification 3 was applied. Capacity resumed 13:09Z. The portal picker cannot resolve SPs, so an SP-only group `fabric-dev-capacity-contributors` was added as contributor (read back). Admin list went 2 -> 1 (SP absent, hash 3721dd33 = expected). OIDC run 48588192545 (main@3694b5c) exited 1 with `preflight failed: capacity not found or not visible to this identity`, about 3h after the grant. 0 workspaces were created (ws hash unchanged). Log scan: 0 tenant/cap/client hits; the 14 GUIDs are all GitHub runner temp/worker ids. Admin restored (members 2, hash 54b7c7fd = before). prerequisites.md documents the measured limit; #197 stays open Descoped (operator, 2026-12-10, Clarification 3). Docs merged in PR #208 | 2026-12-10 |
| 3 | merged | feat/demo-hub-followups | opus | Run 2 48590910658 (main@3694b5c, 16:17-17:54Z) succeeded: `preflight ok (identity: service principal)`, 4 UCs each with `model refresh: Completed` + the DAX-skip line, CMS + jumpstart extras, catalog 7 ws / 55 items, hub published. **AC6** met: PBI/Fabric admin read-back shows 1 report + 1 dataset + 1 DataAgent per UC. **AC8** met: 0 hits for cap/tenant/client, 7 ws, 57 items, hub host; the 14 GUIDs are all runner setup/checkout. **AC7** mostly met: operator added as Viewer, consent accepted ("don't ask again" off); cards and journeys render; VA KPI strip live (4,619 / 979 / 21.2% / 55,381 / 143.2); the Open-workspace deep link opened the CI VA workspace (operator confirmed). CMS strip NOT live: first no access (fixed by the admin add), then `Invalid object name 'dbo.cms_provider_drug_costs_star'`, because `hub up` starts cms_pipeline without waiting -> follow-up. **AC9** met: 7 CI ws deleted, admin read-back 0, production snapshot identical on all 6 fields; capacity Paused 18:41Z. Docs: verify.md (SSO access, consent, CMS pipeline) + CHANGELOG Merged in PR #208 (e01c96e); #199 closed by it, #209 opened | 2026-12-10 |

## Completion note (filled at ship)
Shipped 2026-12-10.

**PRs:**
- #202 (Item 1, merge `3694b5c`) closed #198.
- #208 (Items 2 and 3 docs, merge `e01c96e`) closed #199.
- This close-out is a separate small PR.

**Live window:** the capacity was resumed at 13:09Z and paused at 18:41Z (read back `Paused`).

### Evidence for ticked criteria
- **AC1-AC3:** see PR #202 run 48465252730. Detect Changes ran `python -m pytest tests/test_demo_deploy_*.py` (106 passed). "Run mypy on demo_deploy" reported `Success: no issues found in 22 source files`. The three contract tests are in `tests/test_ci_workflow_contracts.py`.
- **AC6:** OIDC run 48590910658 from `main` succeeded.
  - It printed `preflight ok (identity: service principal)`, plus the DAX-skip line for each of the 4 use cases.
  - Fabric and PBI admin read-back: 1 report, 1 dataset and 1 DataAgent per use case.
- **AC8:** the log scan found 0 hits for the capacity, tenant and client ids, 7 workspace ids, 57 item ids and the hub host, and 0 dashless 32-hex values. The 14 dashed GUIDs are all GitHub runner worker and temp ids (Set up job and checkout steps).
- **AC9:** all 7 `Hub Verify CI - *` workspaces were deleted and the admin read-back shows 0. The `ws_snapshot.py` before and after are identical on all 6 fields, and the capacity is Paused.
- **AC10:** `docs/demo-hub/prerequisites.md` has the "Capacity contributor was not enough" warning. `CHANGELOG.md` `[Unreleased]` has the #198 line and the #199/#197 line.

### Deviations
- **Portal step.** The portal's Contributor permissions picker cannot resolve service principals. With the operator's decision, an SP-only security group was created and granted contributor instead. The operator chose to keep the group for later #197 tests.
- **OIDC dispatches.** Run 1 (48588192545) failed at preflight under contributor only. Clarification 3 was applied, and run 2 was the budgeted second attempt.
- **Render permissions.** The operator was added as Admin on the CI workspaces before the render (it was approved for teardown) so the KPI strips could be tested. The hub's app consent was accepted with "Don't ask again" unticked.
- **Waiting cost.** The capacity stayed active through long operator-question waits.

### Descoped
- **Item 2's goal (SP as contributor-only)** was descoped by the operator on 2026-12-10 under Clarification 3. The SP is capacity admin again, and the admin list hash equals the before snapshot.

### Acceptance criteria not met
- **AC4.**
  - Measured: the SP cannot be listed directly under Contributor permissions (the picker resolves only users and groups). An SP-only group was listed and the SP was removed from admins (members 2 -> 1, hash = expected). That was reverted under Clarification 3 after AC5 failed.
  - Target: the SP is a contributor and not an admin.
  - Decision: operator, 2026-12-10, ship with follow-up.
  - Follow-up: #197.
- **AC5.**
  - Measured: run 48588192545 failed with `preflight failed: capacity not found or not visible to this identity`, about 3h after the group contributor grant.
  - Target: `preflight ok` with contributor only.
  - Decision: operator, 2026-12-10, restore admin and document (Clarification 3).
  - Follow-up: #197.
- **AC7.**
  - Measured: cards and journeys render, the VA KPI strip is live, and the Open-workspace deep link opened the CI VA workspace (operator confirmed). The CMS KPI strip did not load: `Invalid object name 'dbo.cms_provider_drug_costs_star'`, because `hub up` starts `cms_pipeline` without waiting.
  - Target: all KPI strips load live values.
  - Decision: operator, 2026-12-10, ship with follow-up.
  - Follow-up: #209.

### CI override
- **What:** PR #208's only failing check is `test` (Test Documentation (Playwright)), the keno $600 assertion on `features/user-data-functions/`.
- **Why it's pre-existing:** it fails on `main` too (3694b5c, cd9b5b7) and is tracked in #190.
- **Decision:** the operator overrode it on 2026-12-10. Every other check passed or was skipped.

**Parent PRP:** the OIDC half of `demo-hub-publication` AC11 is met by run 48590910658, and the shipped parent file is not edited.
