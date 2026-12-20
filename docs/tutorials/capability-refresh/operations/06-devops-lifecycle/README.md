# 🛠️ Operations 06: Git, deployment pipelines, plans, variable libraries, fabric-cicd and APIs

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Rows covered:** 14 (7 public preview) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

A manufacturer's predictive-maintenance team promotes one set of notebooks, a pipeline and a lakehouse reference from dev to test to prod. The release manager wants the same artefacts to behave correctly in each environment (portability), with Git as the source of truth and no hand edits in prod. The synthetic fixture is 40 workspace items (some unsupported by Git), a variable library with dev, test and prod value sets, three pipeline stages with data-source rules, a three-group deployment plan, six changed files and two item definitions that still carry a dev lakehouse name.

Related use case: [Manufacturing Predictive Maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md). Related feature pages: [Git integration](../../../../features/git-integration.md); [Deployment pipelines](../../../../features/deployment-pipelines.md); [Variable libraries](../../../../features/variable-libraries.md); [Fabric REST APIs (Fabric Admin APIs are unconfirmed)](../../../../features/fabric-rest-apis.md); [User data functions](../../../../features/user-data-functions.md); [fabric-cicd deployment](../../../../best-practices/fabric-cicd-deployment.md).

## 📋 Capabilities covered

| Row id | Capability | Availability (2026-12-04) | Official article |
|---|---|---|---|
| `ops-git-integration-core` | Git integration (Azure DevOps, GitHub, GitHub Enterprise; workspace-level sync) | GA | [Learn](https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration) |
| `ops-git-supported-items-preview` | Git/deployment support for preview item types (ML experiments/models, paginated report, plan, Airflow, mirrored Snowflake, digital twin builder, anomaly detection, operations agent, semantic model v2) | Public preview | [Learn](https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration) |
| `ops-branch-workspaces` | Branch workspaces and selective branching (branch out, related branches, switch branch) | GA | [Learn](https://learn.microsoft.com/fabric/cicd/git-integration/branched-workspace) |
| `ops-branch-workspace-admin-profile` | Branch workspace admin profiles | Public preview | [Learn](https://learn.microsoft.com/fabric/cicd/git-integration/branch-workspace-admin-profile) |
| `ops-create-workspace-relation-api` | Create Workspace Relation API (branch workspace automation) | Public preview | [Learn](https://learn.microsoft.com/rest/api/fabric/core/git/create-workspace-relation) |
| `ops-file-level-git-commit` | File-level Git commit (compare and commit selected files) | Public preview | [Learn](https://learn.microsoft.com/fabric/cicd/git-integration/granular-compare) |
| `ops-deployment-pipelines` | Deployment pipelines (stages, rules, compare, API) | GA | [Learn](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/intro-to-deployment-pipelines) |
| `ops-deployment-plans` | Deployment plans (ordered groups, pre/post-deploy actions) | Public preview | [Learn](https://learn.microsoft.com/fabric/cicd/deployment-plan/deployment-plan-overview) |
| `ops-deployment-pipelines-warehouse-scripts` | Pre-/post-deployment scripts for Fabric Data Warehouse | Public preview | [Learn](https://learn.microsoft.com/fabric/data-warehouse/deployment-scripts) |
| `ops-variable-libraries` | Variable libraries (variables, value sets, active set per workspace, item reference types) | GA | [Learn](https://learn.microsoft.com/fabric/cicd/variable-library/variable-library-overview) |
| `ops-fabric-cicd` | fabric-cicd Python library (publish, parameterisation, orphan cleanup; bulk publish experimental) | GA | [Learn](https://learn.microsoft.com/fabric/cicd/manage-deployment) |
| `ops-fabric-cli` | Fabric CLI (fab; ms-fabric-cli; fab deploy) | GA | [Learn](https://learn.microsoft.com/rest/api/fabric/articles/fabric-command-line-interface) |
| `ops-fabric-rest-apis` | Fabric public REST APIs (core, items, bulk import/export definitions, LRO) | GA | [Learn](https://learn.microsoft.com/rest/api/fabric/articles/) |
| `ops-udf-deployment-plan-action` | UDF as deployment-plan action / variable library consumer | Public preview | [Learn](https://learn.microsoft.com/fabric/cicd/deployment-plan/deployment-plan-actions) |

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | A Fabric capacity (F2 or larger, or a trial) hosting three throw-away stage workspaces, plus a throw-away private repository in Azure DevOps or GitHub. |
| Region | Any commercial region where your capacity runs; availability of preview items and of user data functions varies by region and is not assumed. Confirm in the portal before relying on a row. |
| License | Fabric capacity license; the signed-in user needs a Fabric (Free) license plus access on that capacity. |
| Tenant settings | Git integration tenant settings; the setting **Users can create deployment plan (preview) items** for deployment plans. This demo checks them read-only and never changes them without a separate approval. |
| Minimal role / permissions | Workspace **Contributor** or higher on the sandbox workspaces for Git, branching and deployment; Admin on a workspace to connect Git; access to the deployment pipeline; a Fabric administrator only for read-only tenant-setting checks. Git provider access uses your own signed-in credentials and never appears in a script. |
| Authentication for cloud_smoke | `DefaultAzureCredential` with your own signed-in identity (Azure CLI sign-in or equivalent). No secrets in files, flags or this repository. |
| Local tools | Python 3.11.5+ and the repository dependencies (`uv sync`); `azure-identity` is imported only under `--execute`. No new packages. |

Environment variables checked by `preflight.py` (names only, never values): `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_CAPACITY_ID`, `FABRIC_POC_HASH_SALT`, `FABRIC_GIT_PROVIDER` (`AzureDevOps` or `GitHub`). Ids must be GUIDs; `FABRIC_POC_HASH_SALT` is any non-secret demo value.

!!! note "Safety defaults"
    Import, preflight and the local tests change nothing: no tenant setting, no permission, no cloud call. `cloud_smoke.py` is a dry run by default and, with `--execute`, issues only documented read-only GET calls. It implements no mutating call, so there is nothing to roll back from the script. Every state-changing step below is a manual portal step with its own approved scope, rollback, expected result and cost or availability limits.

## 🧭 How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Deterministic synthetic inputs and Python assertions. Proves expected-result invariants only.
2. **Part B (Fabric portal, manual).** One section per matrix row with steps, expected observations, any role-negative check, and for every state-changing step a scope, rollback and limits block. Not executed.
3. **Part C (cloud smoke test, approved scope only).** Dry-run by default; read-only calls only.

---

## 💻 Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    Everything in Part A models what the portal run *should* produce, using documented rules. A pass here is not evidence that Fabric behaves this way.

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/operations-06`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in the [sample-input recipe](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/local_validation.py --inputs <out-dir>
```

Expected: each row id prints `PASS` or `PORTAL` (portal-only rows carry at most a structural check), the README check passes, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<sandbox-workspace>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing.

### P-01. Git integration (Azure DevOps, GitHub, GitHub Enterprise; workspace-level sync) (`ops-git-integration-core`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration)). **Execution:** not executed in Fabric.

**Documented restrictions:** Cloud-only providers; unsupported items ignored; Git admin tenant setting; OAP blocks Git unless 'Allow Git integration'

**Feature pages:** [git-integration](../../../../features/git-integration.md)

**Steps (portal, manual):**

1. Read-only check: confirm with a Fabric admin that the Git tenant settings are enabled and that outbound access protection (if used) allows Git integration. Do not change either from here.
2. Create a throw-away private repository `<repo>` (Azure DevOps or GitHub) with branch `<main-branch>`. Never use a repository that holds real code.
3. In sandbox workspace `<sandbox-workspace>`, open workspace settings > **Git integration** and connect to `<repo>`, branch `<main-branch>`, folder `<folder>`. Commit the workspace items.
4. Edit a notebook, then check the Source control panel shows the change.

**Expected observations:** The workspace shows as connected and synced; unsupported items are ignored by the sync. The read-only API `GET /v1/workspaces/<workspace-id>/git/connection` returns the provider, branch and sync head; `git/status` lists the edited notebook as a workspace change.

**Role-negative check (expected denial):** A workspace Viewer cannot connect the workspace to Git, and `git/status` called by an identity with no Contributor role returns an authorization error.

!!! warning "Admin change: separately approved"
    **Scope:** Connect `<sandbox-workspace>` to `<repo>` only.

    **Expected result:** Items are serialized into the repository folder.

    **Rollback:** Disconnect the workspace in workspace settings > Git integration, then delete only the throw-away repository you created.

    **Cost / availability limits:** GA. Cloud-only providers. Git credentials belong to the signed-in user; never paste tokens into scripts or this repository.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-git-integration-core`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. Git/deployment support for preview item types (ML experiments/models, paginated report, plan, Airflow, mirrored Snowflake, digital twin builder, anomaly detection, operations agent, semantic model v2) (`ops-git-supported-items-preview`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration)). **Execution:** not executed in Fabric.

**Documented restrictions:** Preview per the supported-items list: ML experiments, ML models, Mirrored Snowflake, Airflow, Operations Agent, Digital twin builder, Anomaly detection, Paginated report, Plan, Semantic model (some variants), Deployment plan, Fabric policies, Workspace monitoring, Ontology, Healthcare and HealthCare Cohort industry solutions; Git providers: Azure DevOps and GitHub/GitHub Enterprise (cloud only); unsupported items are ignored, not deleted

**Steps (portal, manual):**

1. In the connected sandbox workspace, create one item of a preview-supported type from the Learn supported-items list (for example an ML experiment) and one of an unsupported type.
2. Open the Source control panel and attempt to commit both.

**Expected observations:** The preview-type item appears in the commit list; the unsupported item does not. Record the type and the stage the article shows, because preview lists change.

**Note:** The matrix lists the preview types; the list is truncated there, so the local simulation checks a subset of eight documented names.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-git-supported-items-preview`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. Branch workspaces and selective branching (branch out, related branches, switch branch) (`ops-branch-workspaces`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/cicd/git-integration/branched-workspace)). **Execution:** not executed in Fabric.

**Documented restrictions:** Needs Git integration enabled, capacity, Contributor+; selective branching GA Sep 2026; items not in Git may be lost branching to existing workspace; settings not copied

**Steps (portal, manual):**

1. In the connected workspace, choose **Branch out** and select only two items (selective branching), creating a new branch workspace `<branch-workspace>` and a new branch `<branch-name>`.
2. Inspect `<branch-workspace>` and its workspace settings; then switch branch once from the branch workspace.
3. Do not branch into an existing workspace that holds items not in Git: the Learn article warns they may be lost.

**Expected observations:** Only the selected items exist in the branch workspace; workspace settings were not copied. The audit log later shows `GitSwitchedBranch` and `CreatedWorkspaceRelation` operations.

**Role-negative check (expected denial):** A workspace Viewer cannot branch out (Contributor or higher is required).

!!! warning "Admin change: separately approved"
    **Scope:** One new branch workspace and one new branch.

    **Expected result:** A branch workspace linked to the new branch.

    **Rollback:** Delete only `<branch-workspace>` (recorded id) and the branch `<branch-name>` in the throw-away repository.

    **Cost / availability limits:** GA (selective branching GA September 2026). Uses capacity while items run; keep the item set tiny.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-branch-workspaces`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-04. Branch workspace admin profiles (`ops-branch-workspace-admin-profile`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/cicd/git-integration/branch-workspace-admin-profile)). **Execution:** not executed in Fabric.

**Documented restrictions:** Preview

**Steps (portal, manual):**

1. Open the Learn article linked above and locate the admin profile setting for branch workspaces in the portal.
2. Review the profile options only; do not apply a profile to production workspaces.

**Expected observations:** You record whether the setting is offered in your tenant and what it controls. Public preview: details may change.

**Note:** Marked portal-only: no script or local model of this preview exists in this bundle.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-branch-workspace-admin-profile`. Portal: tick **P-04** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-05. Create Workspace Relation API (branch workspace automation) (`ops-create-workspace-relation-api`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/rest/api/fabric/core/git/create-workspace-relation)). **Execution:** not executed in Fabric.

**Documented restrictions:** Preview API

**Steps (portal, manual):**

1. Read the Learn page linked above. It is a preview REST API for branch-workspace automation.
2. This bundle does NOT call it: `cloud_smoke.py` contains no mutating call. Use the portal Branch out flow from the previous section instead.

**Expected observations:** `cloud_smoke.py` (dry run) lists no `workspace relation` operation. Calling this API later requires its own approved scope, recorded rollback and a written decision that a preview API is acceptable.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-create-workspace-relation-api`. Portal: tick **P-05** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-06. File-level Git commit (compare and commit selected files) (`ops-file-level-git-commit`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/cicd/git-integration/granular-compare)). **Execution:** not executed in Fabric.

**Documented restrictions:** Supported items only

**Steps (portal, manual):**

1. In the Source control panel of the connected workspace, change two items, then open the compare view and select only some files (granular compare). Commit only the selected files.

**Expected observations:** Only selected files are in the new commit; the unselected changes remain uncommitted. Local simulation asserts the selected and unselected sets are disjoint.

**Note:** Public preview, supported items only.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-file-level-git-commit`. Portal: tick **P-06** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-07. Deployment pipelines (stages, rules, compare, API) (`ops-deployment-pipelines`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/intro-to-deployment-pipelines)). **Execution:** not executed in Fabric.

**Documented restrictions:** Fabric capacity; max 300 items per deployment; semantic models need enhanced metadata (since Feb 12 2026); PBIR reports unsupported; GCC members

**Feature pages:** [deployment-pipelines](../../../../features/deployment-pipelines.md)

**Steps (portal, manual):**

1. Create a deployment pipeline `<pipeline-name>` with Development, Test and Production stages and assign three throw-away workspaces `<ws-dev>`, `<ws-test>`, `<ws-prod>` (record their ids).
2. Add a data source rule on Test and Production that points the notebook's lakehouse reference at that stage's lakehouse.
3. Deploy Development to Test, then use the compare view, then deploy Test to Production.
4. Read-only API check: `GET /v1/deploymentPipelines` lists the pipeline.

**Expected observations:** Each deployment moves one stage forward. The rule changes the data source in the target stage only. Over 300 items in one deployment is refused; PBIR reports are unsupported and semantic models need enhanced metadata (per the matrix). Local simulation reproduces stage order and the item limit.

**Role-negative check (expected denial):** A user with no access to the pipeline does not see it in the list API result.

!!! warning "Admin change: separately approved"
    **Scope:** One pipeline and three sandbox workspaces you created.

    **Expected result:** Items are copied between the stage workspaces.

    **Rollback:** Unassign the three workspaces, delete the pipeline id you recorded, then delete only the three workspaces by recorded id.

    **Cost / availability limits:** GA; needs Fabric capacity. Keep deployments to a handful of items.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-deployment-pipelines`. Portal: tick **P-07** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-08. Deployment plans (ordered groups, pre/post-deploy actions) (`ops-deployment-plans`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/cicd/deployment-plan/deployment-plan-overview)). **Execution:** not executed in Fabric.

**Documented restrictions:** Tenant setting 'Users can create deployment plan (preview) items'; Contributor+; fabric-cicd does not support plans; actions: Notebook, Pipeline, Dataflow Gen2, Copy job, UDF; no rollback; 1 plan per operation

**Feature pages:** [day3-bi-governance-mirroring](../../../../poc-agenda/day3-bi-governance-mirroring.md)

**Steps (portal, manual):**

1. Read-only check: a Fabric admin confirms the tenant setting **Users can create deployment plan (preview) items** is enabled. Enabling it is a separate approved admin change.
2. As Contributor or higher, create a deployment plan item with two ordered groups and one post-deploy action (a Notebook or Pipeline action).
3. Run the plan once for one operation (a plan covers one operation at a time).

**Expected observations:** Groups run in dependency order and actions run before/after their group. There is no automatic rollback; rollback is manual (restore the previous commit and redeploy). fabric-cicd does not support deployment plans.

**Role-negative check (expected denial):** A Viewer cannot create or run a plan.

!!! warning "Admin change: separately approved"
    **Scope:** One plan item in the sandbox. The tenant setting change, if needed, is a separate Fabric-admin approval with its previous value recorded.

    **Expected result:** Items are deployed in the plan's order.

    **Rollback:** Manual: redeploy the previous Git commit; delete only the plan item by recorded id; restore the tenant setting to its recorded value.

    **Cost / availability limits:** Public preview; no rollback feature; one plan per operation.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-deployment-plans`. Portal: tick **P-08** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-09. Pre-/post-deployment scripts for Fabric Data Warehouse (`ops-deployment-pipelines-warehouse-scripts`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-warehouse/deployment-scripts)). **Execution:** not executed in Fabric.

**Documented restrictions:** Preview; Git needs latest source-control experience

**Steps (portal, manual):**

1. In a sandbox warehouse that uses the latest source-control experience, add one pre-deployment and one post-deployment script following the Learn article.
2. Deploy through the pipeline and check the order in the warehouse.

**Expected observations:** The pre script runs before the schema change and the post script after it. Local simulation asserts pre scripts precede post scripts only.

**Note:** Public preview. Rollback is a compensating script you write yourself.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-deployment-pipelines-warehouse-scripts`. Portal: tick **P-09** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-10. Variable libraries (variables, value sets, active set per workspace, item reference types) (`ops-variable-libraries`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/cicd/variable-library/variable-library-overview)). **Execution:** not executed in Fabric.

**Documented restrictions:** 1,000 variables/value sets per library; notebookutils read-only, same workspace, no service principal; active value set not in Git

**Feature pages:** [variable-libraries](../../../../features/variable-libraries.md)

**Steps (portal, manual):**

1. Create a variable library `<library-name>` with variables `lakehouse_name`, `batch_size`, `schema_version`, `alert_threshold_pct` and value sets `dev`, `test`, `prod`.
2. In each stage workspace set the active value set to the matching name, then read the values from a notebook with `notebookutils` (read-only, same workspace; service principals are not supported).
3. Commit the library to Git, then check whether the active value set came back after a round trip.

**Expected observations:** Each stage resolves its own value; the unoverridden variable is identical everywhere; the active value set is not stored in Git, so it must be set again after a fresh sync. Local simulation reproduces the substitution and agrees with the deployment rules.

**Note:** Limit: 1,000 variables / value sets per library.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-variable-libraries`. Portal: tick **P-10** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-11. fabric-cicd Python library (publish, parameterisation, orphan cleanup; bulk publish experimental) (`ops-fabric-cicd`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/cicd/manage-deployment)). **Execution:** not executed in Fabric.

**Documented restrictions:** Python 3.9-3.13; no deployment-plan support; bulk publish needs experimental flags

**Feature pages:** [fabric-cicd-deployment](../../../../best-practices/fabric-cicd-deployment.md)

**Steps (portal, manual):**

1. Install fabric-cicd in a throw-away virtual environment (Python 3.9 to 3.13), following the Learn article. This repository's existing `scripts/fabric-cicd-deploy.py` is read-only reference here: do not run or edit it for this demo.
2. Publish a small folder of items to `<ws-test>` only after a written scope approval. Orphan clean-up deletes items; run it only with an explicit approved list.

**Expected observations:** Items from the folder exist in `<ws-test>`; parameterization replaces the dev lakehouse name with the test one (the local simulation shows an illustrative find-and-replace, not fabric-cicd's own parameter file). fabric-cicd does not support deployment plans.

**Role-negative check (expected denial):** An identity without Contributor on `<ws-test>` is refused.

!!! warning "Admin change: separately approved"
    **Scope:** Publish to `<ws-test>` only; orphan clean-up disabled unless separately approved with the exact item ids.

    **Expected result:** Items are created or updated in `<ws-test>`.

    **Rollback:** Delete only the created item ids recorded after publishing.

    **Cost / availability limits:** GA. Bulk publish needs experimental flags: do not use them in this demo. See the [fabric-cicd best practice](../../../../best-practices/fabric-cicd-deployment.md).

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-fabric-cicd`. Portal: tick **P-11** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-12. Fabric CLI (fab; ms-fabric-cli; fab deploy) (`ops-fabric-cli`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/rest/api/fabric/articles/fabric-command-line-interface)). **Execution:** not executed in Fabric.

**Documented restrictions:** Python 3.10+; service principal/managed identity auth; fab deploy wraps fabric-cicd

**Feature pages:** [data-agents](../../../../features/data-agents.md)

**Steps (portal, manual):**

1. Install the Fabric CLI (`ms-fabric-cli`, Python 3.10 or later) in a throw-away environment and sign in with your own identity (or a service principal / managed identity you were given).
2. Run a read-only listing of the sandbox workspace (check the exact command with `fab --help`). `fab deploy` wraps fabric-cicd and is a mutation: out of scope unless separately approved.

**Expected observations:** The listing shows the sandbox workspace's items and nothing is changed. Command names were not executed here; verify them against the Learn article.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-fabric-cli`. Portal: tick **P-12** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-13. Fabric public REST APIs (core, items, bulk import/export definitions, LRO) (`ops-fabric-rest-apis`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/rest/api/fabric/articles/)). **Execution:** not executed in Fabric.

**Documented restrictions:** Per-item-type API support and service-principal support varies; bulk import/export item definitions 'preview' in eventstream article

**Feature pages:** [fabric-rest-apis](../../../../features/fabric-rest-apis.md)

**Steps (portal, manual):**

1. Dry run from the repository root: `python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/cloud_smoke.py` and read the planned operations.
2. After a written scope approval, run `--execute --scope-file <scope.json>`. Only GET calls run: list items, Git connection, Git status (a long-running operation, polled at most 10 times) and list deployment pipelines.
3. Repeat the Git connection call with an identity that has no access to the workspace.

**Expected observations:** HTTP 200 for each documented call (202 then an operation state for Git status). The no-access identity gets an error status. Fabric Admin APIs are UNCONFIRMED and are never called; per-item-type support varies, and bulk import and export of item definitions is preview.

**Role-negative check (expected denial):** The no-access identity gets an authorization or not-found error, not data.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-fabric-rest-apis`. Portal: tick **P-13** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-14. UDF as deployment-plan action / variable library consumer (`ops-udf-deployment-plan-action`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/cicd/deployment-plan/deployment-plan-actions)). **Execution:** not executed in Fabric.

**Documented restrictions:** Deployment plans preview; 512 KB return truncation

**Steps (portal, manual):**

1. Prerequisite: a published user data function (see bundle [07](../07-extensibility-and-udf/README.md)) and a deployment plan (previous sections).
2. Add the function as an action in the plan and run the plan.

**Expected observations:** The action runs and returns a value; return values over 512 KB are truncated (the local simulation computes the truncation). Public preview, because deployment plans are preview.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-udf-deployment-plan-action`. Portal: tick **P-14** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (approved scope only)

!!! danger "Requires separate written approval"
    `cloud_smoke.py --execute` refuses to run without `--scope-file` naming the approved workspace, capacity and budget. Never use an existing deployment (for example the Tutorial 57 workspace) as the target.

1. Create the resources in Part B by hand in the approved sandbox and record each item id.
2. Write `<scope.json>` with `approved_by`, `approval_ref`, `workspace_id`, `capacity_id`, `budget_usd` and an empty `allow_actions` list (the script implements no mutating call).
3. Run the preflight with the scope file, then the read-only calls. Working directory: repository root.

```bash
FABRIC_TENANT_ID=<tenant-id> FABRIC_WORKSPACE_ID=<workspace-id> FABRIC_CAPACITY_ID=<capacity-id> FABRIC_POC_HASH_SALT=<demo-salt> FABRIC_GIT_PROVIDER=<AzureDevOps|GitHub> python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/cloud_smoke.py --execute --scope-file <scope.json>
```

Only the endpoints in the dry-run output are used; each is cited to its Learn page in the script. Polling is capped (10 polls) and retries are capped at 3. Everything that changes state is a portal step in Part B. Fabric Admin APIs are unconfirmed and are not called.

## 🛠️ Error recovery

| Symptom | What to do |
|---|---|
| `git/status` returns `WorkspaceNotConnectedToGit` | Connect the workspace first (README Git section); the call is read-only and safe to repeat. |
| `git/status` returns 202 | It is a long-running operation. The script polls the operation at most 10 times, 15 seconds apart, then stops. |
| A deployment is refused for size or item type | Reduce to 300 items or fewer; PBIR reports are unsupported and semantic models need enhanced metadata. |
| Active value set is empty after a Git sync | Expected: the active value set is not stored in Git. Set it again per workspace. |
| A preview item or action is missing | Record 'not offered in tenant' and stop that section. |

## 💰 Cost bounds

Three small workspaces and a handful of items. Delete the stage workspaces the same day (see Cleanup). A deployment copies items and runs them against capacity; avoid scheduling anything. Suggested ceiling in the scope file: US$10 for a full pass; the read-only API calls are free of extra charge beyond throttling.

## 🧹 Cleanup

Disconnect the workspace from Git; delete only the branch workspace, the three stage workspaces, the pipeline, the plan, the variable library and the repository whose ids you recorded. Do not delete by name pattern. Restore any tenant setting to its recorded previous value. Orphan clean-up in fabric-cicd is never run by default.

Local cleanup: delete your `<out-dir>`; nothing else is created on disk. `sample_inputs/generated/` is git-ignored.

<a id="sample-inputs"></a>

## 🔗 Related

- [Test plan](TEST_PLAN.md)
- [Operations bundle index](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/`
- Sample-input recipe: `scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/sample_inputs/README.md`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml) (rows listed above)
