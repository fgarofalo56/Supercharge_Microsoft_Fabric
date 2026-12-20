# 🔐 Operations 03: OneLake data security and access control

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Rows covered:** 7 (1 public preview) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

A federal justice analytics lakehouse holds a synthetic `cases` table. District analysts must see only their district, the informant code column must be hidden from everyone except the auditor, an outsider with workspace Viewer access must see nothing, and SQL users on a delegated endpoint must not bypass the policy.

Related use cases: [Federal justice analytics (matrix use case)](../../../../use-cases/federal-justice-analytics.md); [Tribal health analytics (roles and secure-tab rows)](../../../../use-cases/tribal-health-analytics.md). Related feature pages: [OneLake security](../../../../features/onelake-security.md); [OneLake catalog (Secure tab)](../../../../features/onelake-catalog.md); [Administration, licensing and permissions](../../../../features/administration-licensing-and-permissions.md).

## 📋 Capabilities covered

Data access roles, RLS and CLS are GA and apply to Delta Parquet tables (CLS hides columns rather than masking them; a ReadWrite role cannot carry RLS or CLS). SQL analytics endpoint modes are GA. Authorized third-party engines are public preview.

| Row id | Capability | Availability (2026-12-04) | Official source |
|---|---|---|---|
| `ops-onelake-security-data-access-roles` | OneLake security: data access roles (Read/ReadWrite on tables, folders, schemas) | GA | [Learn](https://learn.microsoft.com/fabric/onelake/security/get-started-security) |
| `ops-onelake-security-rls-cls` | OneLake security: row-level and column-level security on Delta/Iceberg tables | GA | [Learn](https://learn.microsoft.com/fabric/onelake/security/table-column-row-security) |
| `ops-onelake-security-sql-endpoint-modes` | OneLake security for SQL analytics endpoints: user identity mode vs delegated mode | GA | [Learn](https://learn.microsoft.com/fabric/onelake/security/sql-analytics-endpoint-onelake-security) |
| `ops-onelake-security-authorized-third-party-engines` | OneLake security: authorized third-party engines | Public preview | [Learn](https://learn.microsoft.com/fabric/onelake/security/onelake-security-integrations-overview) |
| `ops-workspace-roles` | Workspace roles (Admin, Member, Contributor, Viewer; service principals) | GA | [Learn](https://learn.microsoft.com/fabric/fundamentals/roles-workspaces) |
| `ops-item-permissions-and-sharing` | Item permissions, sharing and the three-level permission model (Entra, Fabric, data) | GA | [Learn](https://learn.microsoft.com/fabric/security/permission-model) |
| `ops-onelake-catalog-secure-tab` | OneLake catalog Secure tab (workspace roles and OneLake security roles across items) | GA | [Learn](https://learn.microsoft.com/fabric/governance/secure-your-data) |

Preview rows must be labelled preview in any result you record. Nothing here is advertised as runnable in your tenant until you have confirmed it there.

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | A Fabric capacity (F2 or larger or trial) hosting a lakehouse you own. |
| Region | Any region where your capacity runs. |
| License | Fabric capacity license; each signed-in user needs a Fabric (Free) license plus access on the capacity. |
| Tenant settings | Read-only by default. This demo never changes a tenant setting during import, preflight or local tests; any tenant-setting change needs its own approved scope, a recorded value and a rollback (see Part B). |
| Permissions | Exact minimal roles are listed in the next table; grant nothing during this demo. Sign in with the lowest role that can perform each step. |
| Local tools | Python 3.11.5+, repository dependencies installed (`uv sync`). No new packages. |

**Exact minimal roles** (use the lowest role that works; this demo grants none):

| Role | Needed for |
|---|---|
| Workspace Admin or Member | Create and edit OneLake security roles (or Write/Reshare on the item). |
| Viewer (in role) | Positive test: sees only the rows and columns the role grants. |
| Viewer (outside every role) | Role-negative test: must see zero rows and zero columns. |
| Contributor | Can write data but cannot edit OneLake security. |

Environment variables checked by `preflight.py` (names only, never values): `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_POC_HASH_SALT`, `FABRIC_ITEM_ID`. Ids must be GUIDs; `FABRIC_POC_HASH_SALT` is any non-secret demo value.

## 🧭 How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Deterministic synthetic inputs and Python assertions. Proves expected-result invariants only.
2. **Part B (Fabric portal, manual).** One section per matrix row with steps, expected observations, a role-negative check where relevant and a rollback for every administrative change. Not executed.
3. **Part C (cloud smoke test, read-only by default).** Any change needs a separately approved scope and a recorded rollback.

**Approval rule for administrative changes.** Before any step that changes a setting, write down: the approved scope (workspace, capacity, who approved, ticket), the prior value, the expected result, the rollback, and the cost or availability limit. A change without all five is not run. Nothing in import, preflight or local tests changes a tenant setting or grants a permission.

---

## 💻 Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    Everything in Part A models what the portal run *should* produce. A pass here is not evidence that Fabric behaves this way.

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/operations-03`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in [sample inputs](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/local_validation.py --inputs <out-dir>
```

Expected: every simulated row id prints `PASS`, portal-only rows print `PORTAL`, the README check passes, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned (read-only) operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<workspace-name>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing. Record the prior value before any change so you can roll it back.

### P-01. OneLake security: data access roles (Read/ReadWrite on tables, folders, schemas) (`ops-onelake-security-data-access-roles`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/onelake/security/get-started-security)). **Execution:** not executed in Fabric. **Minimum role:** Workspace Admin or Member (or Write/Reshare on the item).

**Documented restrictions:** Admin/Member create roles; roles apply to Viewer/Read users; Admin/Member/Contributor not restricted; Lakehouse (Read, ReadWrite), mirrored DB/catalog (Read)

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Lakehouse `<lakehouse-name>` > Manage OneLake security: record existing roles. Read-only alternative: `cloud_smoke.py --assess` lists roles through the documented API (`/items/{id}/dataAccessRoles`).
2. Only with approved scope: create role `<role-name>` with Read on table `<table-name>` and add a Viewer test group `<viewer-group>`.
3. Role-negative: as a Viewer who is NOT in the role, query the table (SQL analytics endpoint or OneLake explorer).

**Expected observations:** Roles are GA. Role creation and membership take effect as soon as saved. The non-member Viewer is denied (no rows, no table metadata). Roles apply to Viewer and users with Read; Admin, Member and Contributor already have access, so adding them to a role changes nothing.

**Rollback:** Delete only role `<role-name>` (it is the only role you created) with Delete in Manage OneLake security, or the Delete Data Access Role API for that exact name. Never replace the full role set.

**Verification:** local: run Step A2 and expect `PASS  ops-onelake-security-data-access-roles`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. OneLake security: row-level and column-level security on Delta/Iceberg tables (`ops-onelake-security-rls-cls`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/onelake/security/table-column-row-security)). **Execution:** not executed in Fabric. **Minimum role:** Workspace Admin or Member.

**Documented restrictions:** CLS/RLS only on Delta Parquet or virtualised Iceberg; SQL endpoint/semantic model error on select * with hidden columns; roles combine as union (SQL endpoint CLS intersects)

**Steps:** (Fabric portal in a browser unless a command is shown)

1. In role `<role-name>` add a row constraint such as `district = 'D01'` and a column constraint listing the visible columns of `<table-name>`.
2. Query as a member of the role, then as a Viewer outside every role.

**Expected observations:** RLS and CLS are GA and apply to Delta Parquet tables (or virtualised Iceberg). Column-level security HIDES columns: they are absent from the result rather than masked. A role with ReadWrite cannot carry RLS or CLS constraints. The user outside every role sees zero rows and zero columns.

**Rollback:** Remove the row and column constraints from your role, or delete the role.

**Verification:** local: run Step A2 and expect `PASS  ops-onelake-security-rls-cls`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. OneLake security for SQL analytics endpoints: user identity mode vs delegated mode (`ops-onelake-security-sql-endpoint-modes`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/onelake/security/sql-analytics-endpoint-onelake-security)). **Execution:** not executed in Fabric. **Minimum role:** Workspace Admin or Member.

**Documented restrictions:** Delegated mode blocks shortcuts whose source has OneLake RLS/CLS; item owner cannot be a service principal; OLS_ roles auto-synced; DDM not supported in user identity mode

**Steps:** (Fabric portal in a browser unless a command is shown)

1. SQL analytics endpoint settings > OneLake security: record the mode (user identity or delegated).
2. Only with approved scope: switch the mode, then run the same query as the Viewer test user.

**Expected observations:** User identity mode evaluates the caller's own roles. Delegated mode evaluates under the item owner's identity and ReadData grants SQL access; it blocks shortcuts whose source has OneLake security. The simulation shows both outcomes for the same principal.

**Rollback:** Switch the mode back to the recorded value.

**Verification:** local: run Step A2 and expect `PASS  ops-onelake-security-sql-endpoint-modes`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-04. OneLake security: authorized third-party engines (`ops-onelake-security-authorized-third-party-engines`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/onelake/security/onelake-security-integrations-overview)). **Execution:** not executed in Fabric. **Minimum role:** Workspace Admin; engine registration.

**Documented restrictions:** Engine must register as authorized engine; unauthorised engines are blocked from RLS/CLS tables

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Review (read-only) the OneLake security integrations article and the list of authorized engines for your tenant.

**Expected observations:** Preview. An engine must register as an authorized engine to retrieve policies and enforce RLS and CLS; an unregistered engine is denied the protected data. The simulation covers this decision.

**Rollback:** Remove only an authorized-engine registration you created.

**Verification:** local: run Step A2 and expect `PASS  ops-onelake-security-authorized-third-party-engines`. Portal: tick **P-04** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-05. Workspace roles (Admin, Member, Contributor, Viewer; service principals) (`ops-workspace-roles`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/fundamentals/roles-workspaces)). **Execution:** not executed in Fabric. **Minimum role:** Workspace Admin to assign.

**Documented restrictions:** Roles assigned to users, groups, M365 groups, distribution lists and service principals; highest role wins; Viewer reads via SQL endpoint (ReadData) but not OneLake (ReadAll) unless OneLake security grants it; business-event data governed by data access roles, not workspace roles

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Workspace settings > Manage access: record roles. Compare Admin, Member, Contributor and Viewer capabilities with the generated role table.

**Expected observations:** Admin and Member can edit OneLake security; Contributor can write data but cannot edit security; Viewer cannot read OneLake data unless a OneLake security role grants it. Role-negative: a Viewer cannot create a role.

**Rollback:** If you added a test user under approval, remove only that assignment.

**Verification:** local: run Step A2 and expect `PASS  ops-workspace-roles`. Portal: tick **P-05** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-06. Item permissions, sharing and the three-level permission model (Entra, Fabric, data) (`ops-item-permissions-and-sharing`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/permission-model)). **Execution:** not executed in Fabric. **Minimum role:** Item owner or Reshare permission.

**Documented restrictions:** Share grants Read by default (metadata only); ReadData/ReadAll/Write gate SQL and OneLake data; compute-engine permissions (SQL endpoint, semantic model) and OneLake security evaluated in order; cross-tenant shares need explicit OneLake permissions

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Share a throw-away item with `<test-user>` with Read only.

**Expected observations:** Share grants Read by default (metadata only): no SQL data and no OneLake data. ReadData opens SQL only in delegated mode; ReadAll reads OneLake data through the DefaultReader role.

**Rollback:** Remove the share (Manage permissions) for `<test-user>` on that item only.

**Verification:** local: run Step A2 and expect `PASS  ops-item-permissions-and-sharing`. Portal: tick **P-06** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-07. OneLake catalog Secure tab (workspace roles and OneLake security roles across items) (`ops-onelake-catalog-secure-tab`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/secure-your-data)). **Execution:** not executed in Fabric. **Minimum role:** Workspace Admin or Member.

**Documented restrictions:** Admin or Member role required per workspace to see data; Contributors/Viewers see only their own access; bulk add/manage workspace role assignments; create, edit, delete OneLake security roles; only OneLake security roles supported (no other role type)

**Steps:** (Fabric portal in a browser unless a command is shown)

1. OneLake catalog > Secure > View security roles for `<workspace-name>`.

**Expected observations:** Admin and Member see all roles in the workspace. Contributors and Viewers only see information about their own access (role-negative).

**Rollback:** Roles created from this tab: delete only the exact role you created.

**Verification:** local: run Step A2 and expect `PASS  ops-onelake-catalog-secure-tab`. Portal: tick **P-07** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (read-only by default)

Not executed in Fabric. Working directory: repository root.

1. `python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/preflight.py` exits 0 only when `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_POC_HASH_SALT`, `FABRIC_ITEM_ID` are set and valid.
2. Default (no network): `python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/cloud_smoke.py` prints the plan.
3. Read-only assessment, needing a signed-in identity (DefaultAzureCredential) and the lowest role that can read: `python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/cloud_smoke.py --assess` (add `--admin` only if you are a Fabric admin). A `403` for a caller without the role is the expected role-negative result.
4. Changes: `python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/cloud_smoke.py --execute --scope-file <approved-scope.json>`. The scope file must name the approved workspace, the allowed actions and a rollback file. This group has no verified mutating call that is safe to automate (a full role-set replace would delete other roles), so `--execute` only refuses with portal guidance.

Scope file shape: `{"approved_by": "<name>", "approval_ref": "<ticket-or-email>", "workspace_id": "<workspace-guid>", "budget_usd": 0, "allow_actions": [], "rollback_file": "temp/operations-03-rollback.json"}`

### Error recovery

| Symptom | Likely cause | Recovery |
|---|---|---|
| `PREFLIGHT FAILED` | Missing or malformed variable | Set the named variable; ids must be GUIDs. Nothing was contacted. |
| HTTP 401 | Not signed in or wrong tenant | `az login --tenant <tenant-id>`, then rerun `--assess`. |
| HTTP 403 | Caller lacks the minimal role | Expected for the role-negative check. Otherwise ask the owner for the role; do not self-grant. |
| HTTP 404 | Wrong workspace or item id, or feature not offered | Re-check the ids; record `not offered in this tenant`. |
| HTTP 429 / 5xx | Throttling or a service error | The script honours Retry-After within its bounded retries; wait and rerun, never loop. |
| Portal page missing | Feature rolling out or preview not enabled | Record it as not offered; do not substitute. |

### Cost bounds

OneLake security rows consume negligible capacity (a few small queries). Local simulation is free. Role creation takes effect on save, so do not add real users to test roles.

### Cleanup

Clean up only resources whose exact ids you recorded when you created them. Never delete by wildcard, name pattern or "everything in the workspace". Undo each administrative change with its rollback line in Part B, in reverse order, and delete the rollback file only after confirming the restored state in the portal.

---

## 📦 Sample inputs

See `scripts/demos/fabric-capability-refresh/operations/onelake-data-security/sample_inputs/README.md` for the recipe (the file lives next to the scripts).

## 🔗 Related

- [Operations bundle index](../index.md) | [Test plan](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/operations/onelake-data-security/`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
