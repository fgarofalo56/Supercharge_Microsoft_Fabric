# 🛠️ Operations 07: Extensibility toolkit and user data functions

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Rows covered:** 3 (1 public preview) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

Maintenance engineers submit equipment notes from a pipeline. The data team wants one validated place for the rules (200 character descriptions, positive model ids) instead of copies in every notebook, so they publish a user data function; a tenant admin separately decides which partner workloads each workspace may add. The synthetic fixture is 60 function calls (about 70 percent valid, the rest too long, a bad model id or oversize) and three fictional workloads at different stages.

Related use case: [Manufacturing Predictive Maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md). Related feature pages: [User data functions](../../../../features/user-data-functions.md); [Fabric Extensibility Toolkit and Workload Hub (toolkit availability is unconfirmed)](../../../../features/fabric-extensibility-toolkit.md).

## 📋 Capabilities covered

| Row id | Capability | Availability (2026-12-04) | Official article |
|---|---|---|---|
| `ops-workload-hub` | Workload Hub (tenant/capacity/workspace availability of partner workloads) | GA | [Learn](https://learn.microsoft.com/fabric/extensibility-toolkit/consume-workloads) |
| `ops-user-data-functions-core` | User data functions (Python, publish, invoke from pipelines/notebooks/Activator/REST) | GA | [Learn](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/user-data-functions-overview) |
| `ops-workload-hub-workspace-assignment` | Workload Hub: workspace-level workload assignment | Public preview | [Learn](https://learn.microsoft.com/fabric/admin/service-admin-portal-additional-workloads) |

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | A Fabric capacity (F2 or larger, or a trial) in a region where user data functions are offered. They are not available in GCC High. |
| Region | Any commercial region where your capacity runs; availability of preview items and of user data functions varies by region and is not assumed. Confirm in the portal before relying on a row. |
| License | Fabric capacity license; the signed-in user needs a Fabric (Free) license plus access on that capacity. |
| Tenant settings | The tenant setting **Workspace admins can add and remove additional workloads (preview)** for workspace-level assignment. This demo reads it and never changes it without a separate approval. |
| Minimal role / permissions | Workspace Contributor or higher to create the function (the creator is its owner and the only editor); workspace **Admin** to add a workload to a workspace; a Fabric administrator for read-only review of workload availability. |
| Authentication for cloud_smoke | `DefaultAzureCredential` with your own signed-in identity (Azure CLI sign-in or equivalent). No secrets in files, flags or this repository. |
| Local tools | Python 3.11.5+ and the repository dependencies (`uv sync`); `azure-identity` is imported only under `--execute`. No new packages. |

Environment variables checked by `preflight.py` (names only, never values): `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_CAPACITY_ID`, `FABRIC_POC_HASH_SALT`. Ids must be GUIDs; `FABRIC_POC_HASH_SALT` is any non-secret demo value.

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

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/operations-07`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in the [sample-input recipe](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/local_validation.py --inputs <out-dir>
```

Expected: each row id prints `PASS` or `PORTAL` (portal-only rows carry at most a structural check), the README check passes, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<sandbox-workspace>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing.

### P-01. Workload Hub (tenant/capacity/workspace availability of partner workloads) (`ops-workload-hub`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/extensibility-toolkit/consume-workloads)). **Execution:** not executed in Fabric.

**Documented restrictions:** Admin controls availability; workload preview/GA flags

**Steps (portal, manual):**

1. As a user, open the **Workload Hub** and browse the workloads offered; note each one's preview or GA flag.
2. As a Fabric administrator (read-only), review how availability is controlled at tenant, capacity and workspace level in the admin portal.

**Expected observations:** Workloads that are enabled for your tenant and capacity are listed with their stage flag. The Fabric Extensibility Toolkit that builds custom workloads is UNCONFIRMED in this repository; this section only consumes workloads and never builds one.

**Role-negative check (expected denial):** A non-administrator cannot change workload availability.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-workload-hub`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. User data functions (Python, publish, invoke from pipelines/notebooks/Activator/REST) (`ops-user-data-functions-core`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/data-engineering/user-data-functions/user-data-functions-overview)). **Execution:** not executed in Fabric.

**Documented restrictions:** Owner-only edit; 2 min publish cooldown; unavailable in some regions; no service principal/workspace identity connections; 4 MB payload, 240 s timeout; not in GCC High; Python 3.11 run

**Feature pages:** [user-data-functions](../../../../features/user-data-functions.md)

**Steps (portal, manual):**

1. Create a user data function item `<udf-name>` in `<sandbox-workspace>` (you become its owner).
2. Paste the function below (documented `fn.UserDataFunctions` / `@udf.function` model; no connection is bound) and publish. Wait out the 2-minute publish cooldown before republishing.

```python
import fabric.functions as fn

udf = fn.UserDataFunctions()


@udf.function()
def validate_equipment_note(productDescription: str, productModelId: int) -> str:
    if len(productDescription) > 200:
        raise fn.UserThrownError("Descriptions have a 200 character limit.", {"Description": productDescription})
    if productModelId <= 0:
        raise fn.UserThrownError("productModelId must be positive.", {"productModelId": productModelId})
    return "accepted"
```
3. Test it in the portal with a 150-character description (expect `accepted`), a 250-character description and `productModelId = -1` (expect the thrown error).
4. Invoke it once from a pipeline activity or notebook.

**Expected observations:** Valid input returns `accepted`; invalid input surfaces the `UserThrownError` message. Limits to keep in mind: owner-only edit, 4 MB payload, 240 second timeout, Python 3.11 runtime, unavailable in some regions and in GCC High, no service principal or workspace identity connections.

**Role-negative check (expected denial):** A second user who is not the owner cannot edit the function (invoke is allowed with the right workspace role).

!!! warning "Admin change: separately approved"
    **Scope:** One function item in the sandbox workspace.

    **Expected result:** A published function that pipelines and notebooks can call.

    **Rollback:** Delete only the function item by its recorded id.

    **Cost / availability limits:** GA. Executions consume capacity; the test uses a handful of calls.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-user-data-functions-core`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. Workload Hub: workspace-level workload assignment (`ops-workload-hub-workspace-assignment`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/service-admin-portal-additional-workloads)). **Execution:** not executed in Fabric.

**Documented restrictions:** Tenant setting 'Workspace admins can add and remove additional workloads (preview)'; capacity/tenant-level assignment has no preview label; workload data and tokens go to the publisher; sensitivity labels and protection not applied to workload items

**Steps (portal, manual):**

1. Read-only check: a Fabric admin confirms whether the tenant setting **Workspace admins can add and remove additional workloads (preview)** is enabled. Enabling it is a separate approved admin change; record the previous value.
2. As workspace admin, add one approved workload to `<sandbox-workspace>` from the Workload Hub, using synthetic data only.

**Expected observations:** The workload is available in that workspace. Per the Learn article, workload data and tokens (including name and email) go to the publisher, and sensitivity labels and protection (including encryption) are not applied to workload items, so never use real data. Local simulation shows that with the preview setting off, workspace-level assignment of a preview workload is blocked while capacity-level GA assignment has no preview label.

**Role-negative check (expected denial):** A workspace Member who is not an admin cannot add a workload.

!!! warning "Admin change: separately approved"
    **Scope:** One workload added to `<sandbox-workspace>`; tenant setting change only if separately approved.

    **Expected result:** The partner workload runs in that workspace.

    **Rollback:** Remove the workload from the workspace; restore the tenant setting to its recorded previous value.

    **Cost / availability limits:** Public preview at workspace level; the publisher receives data and tokens.

**Verification:** local: run Step A2 and expect `PASS` or `PORTAL` for `ops-workload-hub-workspace-assignment`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (approved scope only)

!!! danger "Requires separate written approval"
    `cloud_smoke.py --execute` refuses to run without `--scope-file` naming the approved workspace, capacity and budget. Never use an existing deployment (for example the Tutorial 57 workspace) as the target.

1. Create the resources in Part B by hand in the approved sandbox and record each item id.
2. Write `<scope.json>` with `approved_by`, `approval_ref`, `workspace_id`, `capacity_id`, `budget_usd` and an empty `allow_actions` list (the script implements no mutating call).
3. Run the preflight with the scope file, then the read-only calls. Working directory: repository root.

```bash
FABRIC_TENANT_ID=<tenant-id> FABRIC_WORKSPACE_ID=<workspace-id> FABRIC_CAPACITY_ID=<capacity-id> FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/cloud_smoke.py --execute --scope-file <scope.json>
```

Only the endpoints in the dry-run output are used; each is cited to its Learn page in the script. Polling is capped (10 polls) and retries are capped at 3. Everything that changes state is a portal step in Part B. Fabric Admin APIs are unconfirmed and are not called.

## 🛠️ Error recovery

| Symptom | What to do |
|---|---|
| Republish fails right after a publish | A 2-minute publish cooldown applies; wait and retry once. |
| Call returns an error for large input | The documented payload limit is 4 MB and the timeout 240 seconds; shrink the input. |
| Workload is not listed | It is not enabled for your tenant or capacity; ask the administrator (read-only) and record 'not offered'. |
| Function item type is missing | The capability is unavailable in some regions; record it and stop. |

## 💰 Cost bounds

A handful of function calls and one workload; costs are negligible but nonzero. Delete the function when done. Suggested ceiling in the scope file: US$2.

## 🧹 Cleanup

Delete only the user data function item (recorded id) and remove the workload you added from the sandbox workspace; restore any tenant setting to its recorded previous value.

Local cleanup: delete your `<out-dir>`; nothing else is created on disk. `sample_inputs/generated/` is git-ignored.

<a id="sample-inputs"></a>

## 🔗 Related

- [Test plan](TEST_PLAN.md)
- [Operations bundle index](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/`
- Sample-input recipe: `scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/sample_inputs/README.md`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml) (rows listed above)
