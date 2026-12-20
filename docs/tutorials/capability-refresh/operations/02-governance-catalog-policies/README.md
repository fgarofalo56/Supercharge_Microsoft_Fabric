# 🏛️ Operations 02: Governance, catalog, policies, labels and connections

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Rows covered:** 28 (9 public preview) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

A casino operator's compliance team must prove that CTR/SAR reporting items are owned, labelled, endorsed and kept inside the right domain, that unreviewed external data sharing is blocked by default, and that cloud connections only use approved authentication and trusted tenants. The synthetic estate has 60 items, 12 connections, three policy sets and a tenant-settings snapshot to drift-check.

Related use cases: [Commercial healthcare operations (matrix use case)](../../../../use-cases/commercial-healthcare-operations.md). Related feature pages: [OneLake catalog](../../../../features/onelake-catalog.md); [Fabric policies and connection governance](../../../../features/fabric-policies-and-connection-governance.md); [Tenant settings reference](../../../../features/tenant-settings-reference.md); [External data sharing (unconfirmed; never runnable here)](../../../../features/external-data-sharing.md); [Data governance deep dive](../../../../best-practices/data-governance-deep-dive.md).

## 📋 Capabilities covered

OneLake catalog Explore and Govern are GA (Govern rolls out by region). Fabric policies, the Catalog Search API, domain default sensitivity labels and Purview protection policies are public preview. The connection allowlists have a stage conflict between the feature article (preview) and What's New (GA): treat them as preview. External data sharing is unconfirmed and is never presented as runnable.

| Row id | Capability | Availability (2026-12-04) | Official source |
|---|---|---|---|
| `ops-onelake-catalog-govern` | OneLake catalog Govern experience (Governance Health, Recommended actions, Govern report, Configurations) | GA | [Learn](https://learn.microsoft.com/fabric/governance/onelake-catalog-govern) |
| `ops-onelake-catalog-explore` | OneLake catalog Explore tab (browse, filter, item details, Catalog Search REST API) | GA | [Learn](https://learn.microsoft.com/fabric/governance/onelake-catalog-explore) |
| `ops-catalog-search-rest-api` | Catalog Search REST API | Public preview | [Learn](https://learn.microsoft.com/rest/api/fabric/core/catalog/search) |
| `ops-domains-subdomains` | Domains and subdomains (default domain, delegated settings) | GA | [Learn](https://learn.microsoft.com/fabric/governance/domains) |
| `ops-tags` | Tags (admin-defined, applied to items, searchable in catalog) | GA | [Learn](https://learn.microsoft.com/fabric/governance/tags-overview) |
| `ops-endorsement` | Endorsement (Promoted, Certified, Master data) | GA | [Learn](https://learn.microsoft.com/fabric/governance/endorsement-overview) |
| `ops-metadata-scanning` | Metadata scanning (scanner APIs) and cross-tenant sharing discovery | GA | [Learn](https://learn.microsoft.com/fabric/governance/metadata-scanning-overview) |
| `ops-domain-default-sensitivity-label` | Domain-level default sensitivity labels | Public preview | [Learn](https://learn.microsoft.com/fabric/governance/domain-default-sensitivity-label) |
| `ops-sensitivity-labels-default-mandatory` | Sensitivity labels in Fabric: default and mandatory label policy | GA | [Learn](https://learn.microsoft.com/fabric/governance/information-protection) |
| `ops-dlp-restrict-access` | Purview DLP for Fabric: restrict access action | GA | [Learn](https://learn.microsoft.com/fabric/governance/data-loss-prevention-overview) |
| `ops-protection-policies` | Purview protection policies for Fabric (label-based access control) | Public preview | [Learn](https://learn.microsoft.com/fabric/governance/protection-policies-overview) |
| `ops-fabric-policies-core` | Microsoft Fabric policies (policy sets, scopes, activation, audit) | Public preview | [Learn](https://learn.microsoft.com/fabric/governance/fabric-policies-overview) |
| `ops-fabric-policy-external-data-sharing` | Fabric policy: Allow external data sharing (tenant scope) | Public preview | [Learn](https://learn.microsoft.com/fabric/governance/fabric-policies-external-data-sharing) |
| `ops-fabric-policy-item-creation` | Fabric policy: Allow item creation (capacity scope) | Public preview | [Learn](https://learn.microsoft.com/fabric/governance/fabric-policies-item-creation) |
| `ops-fabric-policy-workspace-settings` | Fabric policy: Allow workspace settings editing (tenant scope) | Public preview | [Learn](https://learn.microsoft.com/fabric/governance/fabric-policies-edit-workspace-settings) |
| `ops-connection-authentication-allowlist` | Connection authentication allowlist | Public preview (the feature article says preview; the What's New GA entry does not override it) | [Learn](https://aka.ms/fabric-authentication-allowlist) |
| `ops-connection-tenant-allowlist` | Connection tenant allowlist (trusted Entra tenants for cloud connections) | Public preview (the feature article says preview; the What's New GA entry does not override it) | [Learn](https://aka.ms/fabric-tenant-allowlist) |
| `ops-cloud-connection-admin-apis` | Cloud connection Admin APIs (inventory, orphaned connections) | Stage conflict (preview per feature article, GA per What's New) | [Learn](https://aka.ms/fabric-connection-admin-apis) |
| `ops-onelake-catalog-explore-govern-secure-overview` | OneLake catalog: Explore, Govern and Secure experiences (Teams, Excel, Copilot Studio embedding) | GA | [Learn](https://learn.microsoft.com/fabric/governance/onelake-catalog-overview) |
| `ops-lineage-view` | Lineage view (workspace item graph and one-step upstream sources) | GA | [Learn](https://learn.microsoft.com/fabric/governance/lineage) |
| `ops-impact-analysis` | Impact analysis (downstream items and Notify contacts) | GA | [Learn](https://learn.microsoft.com/fabric/governance/impact-analysis) |
| `ops-govern-admin-experiences` | Admin experiences surfaced in Govern (Capacities, Workspaces, Configurations, Azure connections, Workloads, Fabric identities, Branding, Organizational themes) | GA | [Learn](https://learn.microsoft.com/fabric/governance/onelake-catalog-govern) |
| `ops-tenant-settings-framework` | Tenant settings framework (Govern > Configurations > Tenant settings, security-group scoping, 15 min propagation) | GA | [Learn](https://learn.microsoft.com/fabric/admin/about-tenant-settings) |
| `ops-tenant-settings-fabric-feature-gates` | Tenant settings: Microsoft Fabric feature enablement (preview gates, Copilot and Azure OpenAI, Additional workloads, Azure AI) | GA | [Learn](https://learn.microsoft.com/fabric/admin/tenant-settings-index) |
| `ops-tenant-settings-information-protection-sharing` | Tenant settings: Information protection, Export and sharing, Discovery | GA | [Learn](https://learn.microsoft.com/fabric/admin/tenant-settings-index) |
| `ops-tenant-settings-networking-encryption` | Tenant settings: Advanced networking and Encryption | GA | [Learn](https://learn.microsoft.com/fabric/admin/tenant-settings-index) |
| `ops-tenant-settings-developer-api-identities` | Tenant settings: Developer, Admin API and Git integration areas | GA | [Learn](https://learn.microsoft.com/fabric/admin/tenant-settings-index) |
| `ops-tenant-settings-onelake-audit-monitoring` | Tenant settings: OneLake, Audit and usage, Domain management | GA | [Learn](https://learn.microsoft.com/fabric/admin/tenant-settings-index) |

Preview rows must be labelled preview in any result you record. Nothing here is advertised as runnable in your tenant until you have confirmed it there.

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | A Fabric capacity (F2 or larger or trial) in a sandbox. Fabric policies are not supported in capacity regions West Europe, North Europe and West US. |
| Region | Govern is rolling out by region; the Admin portal remains where it is not yet shown. |
| License | Fabric capacity license; each signed-in user needs a Fabric (Free) license plus access on the capacity. |
| Tenant settings | Read-only by default. This demo never changes a tenant setting during import, preflight or local tests; any tenant-setting change needs its own approved scope, a recorded value and a rollback (see Part B). |
| Permissions | Exact minimal roles are listed in the next table; grant nothing during this demo. Sign in with the lowest role that can perform each step. |
| Local tools | Python 3.11.5+, repository dependencies installed (`uv sync`). No new packages. |

**Exact minimal roles** (use the lowest role that works; this demo grants none):

| Role | Needed for |
|---|---|
| Fabric admin | Tenant settings, domains, tags, tenant-scope policy activation, connection allowlists, admin APIs (Tenant.Read.All). |
| Capacity admin | Capacity-scope policy activation (item creation policy). |
| Workspace admin / Contributor | Endorse (Promoted) and tag items in a sandbox workspace you own. |
| Purview admin | Label policies, DLP and protection policies (read-only here). |

Environment variables checked by `preflight.py` (names only, never values): `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_POC_HASH_SALT`. Ids must be GUIDs; `FABRIC_POC_HASH_SALT` is any non-secret demo value.

## 🧭 How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Deterministic synthetic inputs and Python assertions. Proves expected-result invariants only.
2. **Part B (Fabric portal, manual).** One section per matrix row with steps, expected observations, a role-negative check where relevant and a rollback for every administrative change. Not executed.
3. **Part C (cloud smoke test, read-only by default).** Any change needs a separately approved scope and a recorded rollback.

**Approval rule for administrative changes.** Before any step that changes a setting, write down: the approved scope (workspace, capacity, who approved, ticket), the prior value, the expected result, the rollback, and the cost or availability limit. A change without all five is not run. Nothing in import, preflight or local tests changes a tenant setting or grants a permission.

---

## 💻 Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    Everything in Part A models what the portal run *should* produce. A pass here is not evidence that Fabric behaves this way.

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/operations-02`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in [sample inputs](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/local_validation.py --inputs <out-dir>
```

Expected: every simulated row id prints `PASS`, portal-only rows print `PORTAL`, the README check passes, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned (read-only) operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<workspace-name>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing. Record the prior value before any change so you can roll it back.

### P-01. OneLake catalog Govern experience (Governance Health, Recommended actions, Govern report, Configurations) (`ops-onelake-catalog-govern`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/onelake-catalog-govern)). **Execution:** not executed in Fabric. **Minimum role:** Any user (own scope); Fabric admin for tenant view.

**Documented restrictions:** Rolling out by region (Admin portal remains during rollout); not available when Private Link is active; no cross-tenant or guest users; estate insights come from Admin Monitoring storage refreshed daily (up to 1 day stale); subitems such as tables excluded; users of the admin monitoring workspace need Pro unless on a capacity; admin/domain/capacity admins see different entries

**Steps:** (Fabric portal in a browser unless a command is shown)

1. OneLake catalog > Govern. Record Governance Health and Recommended Actions for `<workspace-name>`.

**Expected observations:** Governance Health and Recommended Actions appear (rolling out by region; the Admin portal remains where Govern is not yet shown). The simulation computes a completeness score over synthetic items so you can compare the shape.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: run Step A2 and expect `PASS  ops-onelake-catalog-govern`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. OneLake catalog Explore tab (browse, filter, item details, Catalog Search REST API) (`ops-onelake-catalog-explore`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/onelake-catalog-explore)). **Execution:** not executed in Fabric. **Minimum role:** Any user.

**Documented restrictions:** Shows only items user can access; catalog embedded in Teams/Excel/Copilot Studio

**Steps:** (Fabric portal in a browser unless a command is shown)

1. OneLake catalog > Explore: browse, filter by type, domain and endorsement, open item details.

**Expected observations:** Only items the signed-in user can access are listed. Role-negative: a user with no access to `<workspace-name>` sees none of its items.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: run Step A2 and expect `PASS  ops-onelake-catalog-explore`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. Catalog Search REST API (`ops-catalog-search-rest-api`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/rest/api/fabric/core/catalog/search)). **Execution:** not executed in Fabric. **Minimum role:** Delegated scope Catalog.Read.All.

**Documented restrictions:** Preview; Catalog.Read.All delegated scope; returns only entries with Read or higher control-plane permission; 50 calls/min API limit (500/min unified platform quota); pageSize 1-1000; metadata discovery only; users, service principals and managed identities supported

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Read-only: `cloud_smoke.py --assess` posts a search to the catalog endpoint (preview). Or run the same query from your own tool.

**Expected observations:** Preview. A paged result (continuationToken) of items the caller can access. Calling without the Catalog.Read.All scope is denied (role-negative).

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: run Step A2 and expect `PASS  ops-catalog-search-rest-api`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-04. Domains and subdomains (default domain, delegated settings) (`ops-domains-subdomains`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/domains)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin / domain admin.

**Documented restrictions:** Fabric/domain admin; domain contributors need workspace admin to assign

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Admin portal > Domains: review `<domain-name>`, its subdomains, default domain and delegated settings (read-only).

**Expected observations:** Workspaces are assigned to domains or subdomains; domain contributors need the workspace Admin role to assign a workspace. The simulation checks every synthetic item resolves to a domain.

**Rollback:** If you created a throw-away domain under approval, delete only that domain id.

**Verification:** local: run Step A2 and expect `PASS  ops-domains-subdomains`. Portal: tick **P-04** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-05. Tags (admin-defined, applied to items, searchable in catalog) (`ops-tags`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/tags-overview)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin defines tags.

**Documented restrictions:** Fabric admin defines tags; workspace tags in repo are Bicep resource tags (different concept - verify)

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Admin portal > Tags: review defined tags; on one throw-away item apply a tag (Item settings > Tags).

**Expected observations:** Applied tags appear on the item and in catalog search. A tag that was never defined cannot be applied (the simulation flags undefined tags).

**Rollback:** Remove the tag from the item you tagged; delete the tag only if you created it.

**Verification:** local: run Step A2 and expect `PASS  ops-tags`. Portal: tick **P-05** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-06. Endorsement (Promoted, Certified, Master data) (`ops-endorsement`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/endorsement-overview)). **Execution:** not executed in Fabric. **Minimum role:** Workspace Contributor+ to promote; authorised reviewer to certify.

**Documented restrictions:** Certification/master data need admin-authorised reviewers; delegable to domains; not for Power BI dashboards

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Item settings > Endorsement on a throw-away item: Promoted. Attempt Certified as a normal user.

**Expected observations:** Promoted succeeds. Role-negative: Certified or Master data is refused unless you are an admin-authorised reviewer.

**Rollback:** Set the item back to None.

**Verification:** local: run Step A2 and expect `PASS  ops-endorsement`. Portal: tick **P-06** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-07. Metadata scanning (scanner APIs) and cross-tenant sharing discovery (`ops-metadata-scanning`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/metadata-scanning-overview)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Tenant admin setting required

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Admin portal > tenant settings: confirm the metadata scanning (enhanced admin API) settings are off or on as recorded. Calling the scanner APIs is out of scope for this demo.

**Expected observations:** When the tenant setting is off the scanner APIs return no data. The simulation shows the gate: scan output is empty unless the setting is on.

**Rollback:** Restore the tenant setting you recorded (Fabric admin only; changes take up to 15 minutes).

**Verification:** local: run Step A2 and expect `PASS  ops-metadata-scanning`. Portal: tick **P-07** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-08. Domain-level default sensitivity labels (`ops-domain-default-sensitivity-label`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/domain-default-sensitivity-label)). **Execution:** not executed in Fabric. **Minimum role:** Domain admin; tenant setting 'Domain admins can set default sensitivity labels'.

**Documented restrictions:** Tenant setting 'Domain admins can set default sensitivity labels for their domains (preview)'; Deployment pipelines and Git not supported; needs Purview Information Protection

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Domain settings > Default sensitivity label: record current value for `<domain-name>`.

**Expected observations:** Preview. New items in the domain inherit the default label; existing items are unchanged. The simulation applies the default only to items without a label.

**Rollback:** Clear the default label (restore the recorded value).

**Verification:** local: run Step A2 and expect `PASS  ops-domain-default-sensitivity-label`. Portal: tick **P-08** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-09. Sensitivity labels in Fabric: default and mandatory label policy (`ops-sensitivity-labels-default-mandatory`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/information-protection)). **Execution:** not executed in Fabric. **Minimum role:** Purview label admin; Fabric admin for the tenant setting.

**Documented restrictions:** Purview licensing; default labeling partial for non-Power BI items; mandatory labeling Power BI only

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Read-only: confirm the label policy has default and mandatory settings for Fabric items in the Purview portal.

**Expected observations:** Default labeling is partial for some item types; mandatory labeling blocks save without a label. The simulation counts unlabeled items before and after the policy.

**Rollback:** Restore the label policy (Purview admin) if you changed it under approval.

**Verification:** local: run Step A2 and expect `PASS  ops-sensitivity-labels-default-mandatory`. Portal: tick **P-09** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-10. Purview DLP for Fabric: restrict access action (`ops-dlp-restrict-access`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/data-loss-prevention-overview)). **Execution:** not executed in Fabric. **Minimum role:** Purview DLP admin.

**Documented restrictions:** Purview licensing/permissions; policy scope rules

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Purview portal > Data loss prevention: review (read-only) an existing Fabric DLP policy with the Restrict access action.

**Expected observations:** Portal-only. The restrict-access action blocks access for non-owners of items with a matching label; takes effect after policy sync. Not simulated locally.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-dlp-restrict-access`. Portal: tick **P-10** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-11. Purview protection policies for Fabric (label-based access control) (`ops-protection-policies`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/protection-policies-overview)). **Execution:** not executed in Fabric. **Minimum role:** Purview admin; Microsoft 365 E3/E5 label licensing.

**Documented restrictions:** Preview per the Purview portal page name 'Protection policies (preview)' (protection-policies-create) and Purview article 'Get started with protection policies (preview)'; the Fabric overview article itself carries no stage banner. Needs M365 E3/E5 label licence, a label scoped to Files & other data assets with Control access, tenant setting 'Allow users to apply sensitivity labels for content'; max 50 policies and 100 users/groups per policy; no guest users; no Git/deployment pipeline integration; up to 24 h to take effect; native Fabric items plus Power BI semantic models only; Azure SQL Database no longer supported by Purview protection policies (July 2026)

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Purview portal > Protection policies: read-only review.

**Expected observations:** Preview. Label-based access control for Fabric; up to 24 hours to take effect; no guest users. Not simulated locally.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-protection-policies`. Portal: tick **P-11** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-12. Microsoft Fabric policies (policy sets, scopes, activation, audit) (`ops-fabric-policies-core`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/fabric-policies-overview)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin (tenant scope) or Capacity admin (capacity scope).

**Documented restrictions:** Policies tenant setting; policy set stored in a workspace on a Fabric capacity; not supported in capacity regions West Europe, North Europe, West US; one active policy per scope; changes take up to 15 min; Git can store but not activate; no CU cost

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Governance > Policies center: record the active policy per scope and open one policy set read-only.

**Expected observations:** Preview. Evaluation order: no rules means the policy default applies; rules with no match block; a match allows. Only one policy set is active per scope and activation is a separate step. The simulation reproduces this order.

**Rollback:** Deactivate only the policy set you activated (recorded item id); delete only a policy set you created.

**Verification:** local: run Step A2 and expect `PASS  ops-fabric-policies-core`. Portal: tick **P-12** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-13. Fabric policy: Allow external data sharing (tenant scope) (`ops-fabric-policy-external-data-sharing`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/fabric-policies-external-data-sharing)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Tenant admin to activate; default Block all

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Policies > Allow external data sharing: record the default (Block all).

**Expected observations:** Preview. Default is Block all. An allow rule that matches the requester permits external data sharing; unmatched requests are blocked. Tenant scope.

**Rollback:** Deactivate the policy set or restore the recorded default.

**Verification:** local: run Step A2 and expect `PASS  ops-fabric-policy-external-data-sharing`. Portal: tick **P-13** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-14. Fabric policy: Allow item creation (capacity scope) (`ops-fabric-policy-item-creation`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/fabric-policies-item-creation)). **Execution:** not executed in Fabric. **Minimum role:** Capacity admin.

**Documented restrictions:** Capacity admin to activate; default Allow all item types

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Policies > Allow item creation (capacity scope): record the default (Allow all item types).

**Expected observations:** Preview. With the default, any item type may be created; after activating a rule set only matching item types are allowed.

**Rollback:** Deactivate the policy set you activated.

**Verification:** local: run Step A2 and expect `PASS  ops-fabric-policy-item-creation`. Portal: tick **P-14** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-15. Fabric policy: Allow workspace settings editing (tenant scope) (`ops-fabric-policy-workspace-settings`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/fabric-policies-edit-workspace-settings)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Tenant admin to activate

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Policies > Allow workspace settings editing (tenant scope): record the state.

**Expected observations:** Preview. Controls who may edit workspace settings once a rule set is active; a non-matching admin is blocked.

**Rollback:** Deactivate the policy set you activated.

**Verification:** local: run Step A2 and expect `PASS  ops-fabric-policy-workspace-settings`. Portal: tick **P-15** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-16. Connection authentication allowlist (`ops-connection-authentication-allowlist`)

**Availability:** Public preview per the feature article (the What's New GA entry does not override it), verified 2026-12-05 ([official article](https://aka.ms/fabric-authentication-allowlist)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Tenant admin; short link resolves to Learn article (follow before authoring)

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Admin portal > Data connection policies > Connection authentication allowlist: record the allowed authentication types.

**Expected observations:** Public preview: the feature article labels this preview (What's New lists GA, Sep 2026; the specific article wins). A cloud connection using a disallowed auth type cannot be created or used. Tenant-wide.

**Rollback:** Restore the recorded allowlist.

**Verification:** local: run Step A2 and expect `PASS  ops-connection-authentication-allowlist`. Portal: tick **P-16** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-17. Connection tenant allowlist (trusted Entra tenants for cloud connections) (`ops-connection-tenant-allowlist`)

**Availability:** Public preview per the feature article (the What's New GA entry does not override it), verified 2026-12-05 ([official article](https://aka.ms/fabric-tenant-allowlist)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Tenant admin

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Admin portal > Data connection policies > Connection tenant allowlist: record the trusted tenant ids (max 100, GUIDs only).

**Expected observations:** Same stage conflict as the authentication allowlist. Connections to tenants not on the list are blocked.

**Rollback:** Restore the recorded list.

**Verification:** local: run Step A2 and expect `PASS  ops-connection-tenant-allowlist`. Portal: tick **P-17** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-18. Cloud connection Admin APIs (inventory, orphaned connections) (`ops-cloud-connection-admin-apis`)

**Availability:** Stage conflict: preview per the feature article, GA per What's New; treat as preview, verified 2026-12-04 ([official article](https://aka.ms/fabric-connection-admin-apis)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin or service principal with Tenant.Read.All.

**Documented restrictions:** Tenant admin / service principal with admin API access

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Read-only: list cloud connections with the admin API from your own tool (not implemented in cloud_smoke because the path was not verified here) or review Manage connections and gateways.

**Expected observations:** Stage conflict (preview per Data source management article; GA per What's New). The inventory flags orphaned connections (no owner or no consumer); the simulation does the same over synthetic connections.

**Rollback:** Delete only connections you created, by exact id.

**Verification:** local: run Step A2 and expect `PASS  ops-cloud-connection-admin-apis`. Portal: tick **P-18** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-19. OneLake catalog: Explore, Govern and Secure experiences (Teams, Excel, Copilot Studio embedding) (`ops-onelake-catalog-explore-govern-secure-overview`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/onelake-catalog-overview)). **Execution:** not executed in Fabric. **Minimum role:** Any user; Admin/Member for Secure.

**Documented restrictions:** Three tabs: Explore, Govern, Secure; embedded in Teams, Excel and Copilot Studio; Catalog Search REST API (preview) for programmatic discovery

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Open the three catalog tabs Explore, Govern and Secure and record which are shown for your role.

**Expected observations:** Three tabs. Secure requires the Admin or Member role in a workspace to show its data. Not simulated locally.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-onelake-catalog-explore-govern-secure-overview`. Portal: tick **P-19** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-20. Lineage view (workspace item graph and one-step upstream sources) (`ops-lineage-view`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/lineage)). **Execution:** not executed in Fabric. **Minimum role:** Any workspace role (Viewer sees fewer details).

**Documented restrictions:** Any workspace role can open it; Viewers do not see data sources; downstream items in other workspaces are not shown (use impact analysis); semantic model to dataflow lineage only guaranteed via the Dataflows connector

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Workspace > Lineage view: open the graph for `<workspace-name>`.

**Expected observations:** Item graph with one-step upstream sources. Viewers do not see everything. The simulation computes one-step upstream for synthetic edges.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: run Step A2 and expect `PASS  ops-lineage-view`. Portal: tick **P-20** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-21. Impact analysis (downstream items and Notify contacts) (`ops-impact-analysis`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/impact-analysis)). **Execution:** not executed in Fabric. **Minimum role:** Write permission on the item.

**Documented restrictions:** Needs write permission on the item; inaccessible downstream items listed as Limited access; Notify contacts emails the contact lists of impacted workspaces

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Item > Impact analysis: list downstream items and, only if approved, use Notify contacts.

**Expected observations:** Lists downstream items; inaccessible downstream items are counted but not named. Role-negative: without write permission the option is unavailable. The simulation computes the downstream closure.

**Rollback:** Notifications cannot be recalled; do not notify without approval.

**Verification:** local: run Step A2 and expect `PASS  ops-impact-analysis`. Portal: tick **P-21** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-22. Admin experiences surfaced in Govern (Capacities, Workspaces, Configurations, Azure connections, Workloads, Fabric identities, Branding, Organizational themes) (`ops-govern-admin-experiences`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/governance/onelake-catalog-govern)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Rolling out by region; Admin portal stays during rollout; Quick access cards: Admin monitoring workspace, Manage users, Audit logs

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Govern > Capacities, Workspaces, Domains: compare with the Admin portal pages for `<tenant>`.

**Expected observations:** Govern surfaces rolling out by region; the Admin portal stays during rollout. Not simulated locally.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-govern-admin-experiences`. Portal: tick **P-22** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-23. Tenant settings framework (Govern > Configurations > Tenant settings, security-group scoping, 15 min propagation) (`ops-tenant-settings-framework`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/about-tenant-settings)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Fabric admin role; changes take up to 15 minutes; many settings scope to security groups; settings gate features but are not a security boundary; individual settings carry their own preview labels. Excluded by rule: every individual switch is not a row, only areas below

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Admin portal > Tenant settings: read-only export (screenshot or the admin API). Compare to `tenant_settings_snapshot.json` shape.

**Expected observations:** Changes take up to 15 minutes; settings can apply to specific security groups. The simulation reports drift between an expected and an observed synthetic snapshot.

**Rollback:** This demo changes no tenant setting. If you change one under separate approval, restore the recorded value.

**Verification:** local: run Step A2 and expect `PASS  ops-tenant-settings-framework`. Portal: tick **P-23** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-24. Tenant settings: Microsoft Fabric feature enablement (preview gates, Copilot and Azure OpenAI, Additional workloads, Azure AI) (`ops-tenant-settings-fabric-feature-gates`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/tenant-settings-index)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Contains the opt-in gates for preview features, e.g. mirrored catalog items (preview), Fabric App items (preview), Event Schema Sets (preview), anomaly detection (preview), workspace monitoring (preview); additional-workload settings include a preview setting for workspace-level add/remove

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Tenant settings > Microsoft Fabric section: record the preview gates relevant to `<capability>`.

**Expected observations:** Preview features are gated by opt-in tenant settings. Drift check per category in the simulation.

**Rollback:** Restore the recorded value if changed under separate approval.

**Verification:** local: run Step A2 and expect `PASS  ops-tenant-settings-fabric-feature-gates`. Portal: tick **P-24** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-25. Tenant settings: Information protection, Export and sharing, Discovery (`ops-tenant-settings-information-protection-sharing`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/tenant-settings-index)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Sensitivity labels, external data sharing, guest access and invitation settings; protection policies require the label setting

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Tenant settings > Information protection, Export and sharing, Guest access: record values.

**Expected observations:** Sensitivity labels, external data sharing and guest access are controlled here. Drift check in the simulation.

**Rollback:** Restore the recorded value if changed under separate approval.

**Verification:** local: run Step A2 and expect `PASS  ops-tenant-settings-information-protection-sharing`. Portal: tick **P-25** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-26. Tenant settings: Advanced networking and Encryption (`ops-tenant-settings-networking-encryption`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/tenant-settings-index)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Tenant-level Private Link, Block Public Internet Access, workspace inbound/outbound network rules, workspace IP firewall rules and trusted resource instances; Encryption area for CMK

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Tenant settings > Advanced networking and Encryption: record values (Private Link, Block Public Internet Access, customer-managed keys).

**Expected observations:** Tenant-level private link and encryption gates; workspace CMK needs 'Apply customer-managed keys'. Drift check in the simulation.

**Rollback:** Restore the recorded value if changed under separate approval.

**Verification:** local: run Step A2 and expect `PASS  ops-tenant-settings-networking-encryption`. Portal: tick **P-26** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-27. Tenant settings: Developer, Admin API and Git integration areas (`ops-tenant-settings-developer-api-identities`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/tenant-settings-index)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Service principals calling Fabric public APIs and creating workspaces/connections/pipelines; maximum Fabric identities (default 10,000); admin API metadata enrichment; Git integration admin settings

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Tenant settings > Developer, Admin API and Git integration: record values (service principals may call Fabric APIs).

**Expected observations:** Service principals calling Fabric public APIs need the setting enabled for their security group. Drift check in the simulation.

**Rollback:** Restore the recorded value if changed under separate approval.

**Verification:** local: run Step A2 and expect `PASS  ops-tenant-settings-developer-api-identities`. Portal: tick **P-27** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-28. Tenant settings: OneLake, Audit and usage, Domain management (`ops-tenant-settings-onelake-audit-monitoring`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/tenant-settings-index)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Access to OneLake from apps external to Fabric (needed for shortcuts with OneLake security), OneLake diagnostics identifiers, workspace monitoring (preview) opt-in, Capacity Metrics user data, domain workspace-assignment override (preview)

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Tenant settings > OneLake, Audit and usage, Domain management: record values.

**Expected observations:** Access to OneLake from external apps and audit settings live here. Drift check in the simulation.

**Rollback:** Restore the recorded value if changed under separate approval.

**Verification:** local: run Step A2 and expect `PASS  ops-tenant-settings-onelake-audit-monitoring`. Portal: tick **P-28** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (read-only by default)

Not executed in Fabric. Working directory: repository root.

1. `python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/preflight.py` exits 0 only when `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_POC_HASH_SALT` are set and valid.
2. Default (no network): `python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py` prints the plan.
3. Read-only assessment, needing a signed-in identity (DefaultAzureCredential) and the lowest role that can read: `python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py --assess` (add `--admin` only if you are a Fabric admin). A `403` for a caller without the role is the expected role-negative result.
4. Changes: `python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py --execute --scope-file <approved-scope.json>`. The scope file must name the approved workspace, the allowed actions and a rollback file. This group has no verified mutating REST operation, so `--execute` only refuses with portal guidance.

Scope file shape: `{"approved_by": "<name>", "approval_ref": "<ticket-or-email>", "workspace_id": "<workspace-guid>", "budget_usd": 0, "allow_actions": [], "rollback_file": "temp/operations-02-rollback.json"}`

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

Governance rows consume no extra capacity. Policy sets cost no CU. Tenant-setting changes can take up to 15 minutes and affect every user: this demo makes none. Local simulation is free.

### Cleanup

Clean up only resources whose exact ids you recorded when you created them. Never delete by wildcard, name pattern or "everything in the workspace". Undo each administrative change with its rollback line in Part B, in reverse order, and delete the rollback file only after confirming the restored state in the portal.

---

## 📦 Sample inputs

See `scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/sample_inputs/README.md` for the recipe (the file lives next to the scripts).

## 🔗 Related

- [Operations bundle index](../index.md) | [Test plan](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
