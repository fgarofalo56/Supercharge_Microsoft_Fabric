# 🧪 Operations 06 test plan: Git, deployment pipelines, plans, variable libraries, fabric-cicd and APIs

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

Three kinds of evidence are kept apart on purpose: **(1)** local deterministic validation (a simulation), **(2)** portal manual validation, **(3)** a cloud smoke test that has **not** been executed. A pass in (1) is never a pass in (2) or (3).

---

## 1. Local deterministic validation

Working directory: repository root. `<out-dir>` below is `temp/operations-06` (git-ignored scratch). Python 3.11.5+; no extra packages.

### 1.1 Generate inputs

```bash
FABRIC_POC_HASH_SALT=demo python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/generate_sample_inputs.py --out <out-dir>
```

Expected (exit 0):

```text
wrote 6 data files and manifest.json to <out-dir>
```

### 1.2 Run the local assertions

```bash
python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/local_validation.py --inputs <out-dir>
```

Expected (exit 0):

```text
LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)
PASS   ops-git-integration-core
PASS   ops-git-supported-items-preview
PASS   ops-branch-workspaces
PORTAL ops-branch-workspace-admin-profile
PORTAL ops-create-workspace-relation-api
PASS   ops-file-level-git-commit
PASS   ops-deployment-pipelines
PASS   ops-deployment-plans
PORTAL ops-deployment-pipelines-warehouse-scripts
PASS   ops-variable-libraries
PORTAL ops-fabric-cicd
PORTAL ops-fabric-cli
PORTAL ops-fabric-rest-apis
PASS   ops-udf-deployment-plan-action
PASS   README mentions every row id
15/15 local checks passed
```

### 1.3 Preflight fails cleanly with no configuration

With no `FABRIC_*` or `AZURE_*` variables set:

```bash
python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/preflight.py
```

Expected (exit 2, no traceback, no network):

```text
PREFLIGHT FAILED (nothing was contacted):
  - missing environment variable FABRIC_TENANT_ID
  - missing environment variable FABRIC_WORKSPACE_ID
  - missing environment variable FABRIC_CAPACITY_ID
  - missing environment variable FABRIC_POC_HASH_SALT
  - missing environment variable FABRIC_GIT_PROVIDER
See the README prerequisites section for each variable.
```

### 1.4 Cloud smoke dry-run makes no network call

```bash
python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/cloud_smoke.py
```

Expected (exit 0):

```text
DRY RUN - not executed in Fabric. No network calls are made. Planned operations:
  [REST read-only] GET /v1/workspaces/<workspace-id>/items  <- List items in the approved workspace  (doc: https://learn.microsoft.com/rest/api/fabric/core/items/list-items)
  [REST read-only] GET /v1/workspaces/<workspace-id>/git/connection  <- Get Git connection  (doc: https://learn.microsoft.com/rest/api/fabric/core/git/get-connection)
  [REST read-only] GET /v1/workspaces/<workspace-id>/git/status  <- Get Git status (long running operation)  (doc: https://learn.microsoft.com/rest/api/fabric/core/git/get-status)
  [REST read-only] GET /v1/deploymentPipelines  <- List deployment pipelines  (doc: https://learn.microsoft.com/rest/api/fabric/core/deployment-pipelines/list-deployment-pipelines)
  [PORTAL] Connect the workspace to Git, branch out, compare and commit selected files in the Source control panel
  [PORTAL] Create the deployment pipeline, rules, and the deployment plan (preview) in the portal; run a deployment only after separate approval
  [PORTAL] Create the variable library and value sets, and switch the active value set in the portal
  [PORTAL] fabric-cicd, Fabric CLI, Create Workspace Relation API and any admin API are not called here; Fabric Admin APIs are UNCONFIRMED
```

### 1.5 Determinism

Run 1.1 twice into two folders with the same salt and compare (`diff -r <out-dir-a> <out-dir-b>`): expected no differences. Changing the salt changes only the hashed identifier values.

### 1.6 Local evidence table

| Check | Result recorded at authoring time (2026-12-04) |
|---|---|
| 1.1 generate | exit 0 |
| 1.2 local assertions | exit 0 |
| 1.3 preflight (no config) | exit 2 |
| 1.4 cloud dry-run | exit 0 |

---

## 2. Portal manual validation

Tenant-side checklist. Every box is **unticked** at authoring time. Use the README Part B section with the same number. Tick a box only after you personally observed the expected result; write the observation next to it. Complete the role-negative checks with a second, lower-privileged account.

- [ ] **P-01** `ops-git-integration-core` (GA): Git integration (Azure DevOps, GitHub, GitHub Enterprise; workspace-level sync) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-02** `ops-git-supported-items-preview` (Public preview): Git/deployment support for preview item types (ML experiments/models, paginated report, plan, Airflow, mirrored Snowflake, digital twin builder, anomaly detection, operations agent, semantic model v2). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-03** `ops-branch-workspaces` (GA): Branch workspaces and selective branching (branch out, related branches, switch branch) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-04** `ops-branch-workspace-admin-profile` (Public preview): Branch workspace admin profiles. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-05** `ops-create-workspace-relation-api` (Public preview): Create Workspace Relation API (branch workspace automation). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-06** `ops-file-level-git-commit` (Public preview): File-level Git commit (compare and commit selected files). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-07** `ops-deployment-pipelines` (GA): Deployment pipelines (stages, rules, compare, API) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-08** `ops-deployment-plans` (Public preview): Deployment plans (ordered groups, pre/post-deploy actions) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-09** `ops-deployment-pipelines-warehouse-scripts` (Public preview): Pre-/post-deployment scripts for Fabric Data Warehouse. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-10** `ops-variable-libraries` (GA): Variable libraries (variables, value sets, active set per workspace, item reference types). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-11** `ops-fabric-cicd` (GA): fabric-cicd Python library (publish, parameterisation, orphan cleanup; bulk publish experimental) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-12** `ops-fabric-cli` (GA): Fabric CLI (fab; ms-fabric-cli; fab deploy). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-13** `ops-fabric-rest-apis` (GA): Fabric public REST APIs (core, items, bulk import/export definitions, LRO) + role-negative. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-14** `ops-udf-deployment-plan-action` (Public preview): UDF as deployment-plan action / variable library consumer. Result: ______ (observed as expected / differently / not offered)

---

## 3. Cloud smoke test (not executed in Fabric)

!!! danger "Not executed in Fabric"
    No cloud smoke test has been run. Skipping it is not a pass.

**Precise prerequisites**

- A separately approved sandbox workspace and capacity, with a written budget ceiling, recorded in a scope file (`approved_by`, `approval_ref`, `workspace_id`, `capacity_id`, `budget_usd`, empty `allow_actions`).
- The approved scope must say that the run is read-only; any state-changing step (README Part B change blocks) needs its own written approval, rollback and limits, and is performed by hand.
- Environment variables from README Prerequisites and a signed-in identity that `DefaultAzureCredential` can use.
- Nothing in the run may change a tenant setting or a permission.

**Command (only after approval)**

```bash
python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/cloud_smoke.py --execute --scope-file <scope.json>
```

Behavior: documented GET/list calls only; bounded polling (10) and retries (3); no deletion and no wildcard of any kind.

**Manual checks after the run**

- The HTTP statuses printed are 2xx for every call, or the failure is recorded verbatim.
- Each portal-only row has an outcome recorded in section 2.
- Every setting you turned on is turned off again and every created item id is deleted or logged.
- The capacity metrics app shows no job still running.

**Evidence to attach:** the console output, the scope file with ids redacted, and a screenshot or query result per checked row. Until then every row stays `not-executed-in-fabric`.

---

## Related

- [Walkthrough README](README.md)
- [Operations bundle index](../index.md)
