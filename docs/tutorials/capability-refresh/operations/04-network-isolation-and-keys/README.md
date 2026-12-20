# 🌐 Operations 04: Private links, outbound access protection, managed endpoints and keys

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Rows covered:** 22 (5 public preview, 1 unconfirmed) | **Verified against official docs:** 2026-12-04 | **Execution evidence:** not-executed-in-fabric

---

## 🎯 Business use case

A tribal health claims workspace holds synthetic claims data and must be reachable only from the clinic's network, must not send data to the public internet except to one approved SQL server pattern and one approved reporting workspace, and its keys must be under the organisation's control. A research sandbox must have no outbound access at all.

Related use cases: [Tribal health analytics (matrix use case)](../../../../use-cases/tribal-health-analytics.md). Related feature pages: [Network isolation, OAP and keys](../../../../features/network-isolation-oap-and-keys.md); [Workspace IP firewall (networking only)](../../../../features/workspace-ip-firewall.md); [Network security best practices](../../../../best-practices/network-security.md); [Outbound access protection](../../../../best-practices/outbound-access-protection.md); [Customer-managed keys](../../../../best-practices/customer-managed-keys.md).

## 📋 Capabilities covered

Tenant and workspace private links, outbound access protection (core), data connection rules, managed private endpoints, trusted workspace access, workspace identity, customer-managed keys and their APIs and the admin List Networking Communication Policies API are GA. The workspace IP firewall and OAP for Eventstream, Activator, agents, mirrored catalogs, Snowflake database items and Data Science items are public preview. Customer-managed keys are not supported on trial capacities.

| Row id | Capability | Availability (2026-12-04) | Official source |
|---|---|---|---|
| `ops-tenant-private-link` | Tenant-level Private Link and Block Public Internet Access | GA | [Learn](https://learn.microsoft.com/fabric/security/security-private-links-overview) |
| `ops-workspace-private-link` | Workspace-level private links (inbound; private link service per workspace) | GA | [Learn](https://learn.microsoft.com/fabric/security/security-workspace-level-private-links-overview) |
| `ops-workspace-inbound-access-protection` | Workspace inbound access protection / communication policy API (deny public access) | GA | [Learn](https://learn.microsoft.com/fabric/security/security-workspace-enable-inbound-access-protection) |
| `ops-cross-tenant-workspace-private-link` | Cross-tenant connections using workspace-level private links | GA | [Learn](https://learn.microsoft.com/fabric/security/security-cross-tenant-communication) |
| `ops-workspace-ip-firewall` | Workspace IP firewall rules and inbound trusted resource instances | Unconfirmed | [Learn](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-set-up) |
| `ops-outbound-access-protection-core` | Workspace outbound access protection (block outbound public access; Git toggle) | GA | [Learn](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview) |
| `ops-oap-data-connection-rules` | OAP data connection rules (connectors, gateways, Git access) | GA | [Learn](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-allow-list-connector) |
| `ops-oap-list-networking-policies-admin-api` | Admin API: List Networking Communication Policies | GA | [Learn](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview#tenant-admin-api-for-workspace-network-policies) |
| `ops-oap-realtime-intelligence` | OAP for Eventstream and Activator (Real-Time Intelligence items other than Eventhouse) | Public preview | [Learn](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-eventstream) |
| `ops-oap-agents` | OAP for Data Agent and Operations agent | Public preview | [Learn](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-data-agent) |
| `ops-oap-mirrored-catalogs-snowflake` | OAP for mirrored catalogs and Snowflake database items | Public preview | [Learn](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-mirrored-catalogs-snowflake-database) |
| `ops-oap-data-science` | OAP for Data Science items (ML experiments/models) | Public preview | [Learn](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-data-science) |
| `ops-managed-private-endpoints` | Managed private endpoints (Spark/lakehouse/notebooks, on-premises via Private Link Service, REST API) | GA | [Learn](https://learn.microsoft.com/fabric/security/security-managed-private-endpoints-overview) |
| `ops-managed-private-endpoints-eventstream` | Managed private endpoints for Eventstream | Public preview | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/set-up-private-endpoint) |
| `ops-trusted-workspace-access` | Trusted workspace access to firewalled ADLS Gen2 (workspace identity) | GA | [Learn](https://learn.microsoft.com/fabric/security/security-trusted-workspace-access) |
| `ops-workspace-identity` | Workspace identity (Fabric identity for workspace) | GA | [Learn](https://learn.microsoft.com/fabric/admin/fabric-identities-manage) |
| `ops-workspace-customer-managed-keys` | Customer-managed keys for Fabric workspaces (Key Vault / Managed HSM / EKM) | GA | [Learn](https://learn.microsoft.com/fabric/security/workspace-customer-managed-keys) |
| `ops-workspace-cmk-apis` | Workspace customer-managed key APIs (assign/get/reset encryption) | GA | [Learn](https://learn.microsoft.com/rest/api/fabric/core/workspaces/assign-workspace-encryption) |
| `ops-conditional-access` | Conditional Access for Fabric (Microsoft Entra) | GA | [Learn](https://learn.microsoft.com/fabric/security/security-conditional-access) |
| `ops-security-feature-availability-matrix` | Security feature availability by item type (private links, CMK, OAP) | GA | [Learn](https://learn.microsoft.com/fabric/security/security-feature-availability) |
| `ops-eventhouse-outbound-access-protection` | Eventhouse outbound access protection | GA | [Learn](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview) |
| `ops-eventhouse-workspace-private-link` | Eventhouse workspace Private Link | GA | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/set-up-tenant-workspace-private-links) |

Preview rows must be labelled preview in any result you record. Nothing here is advertised as runnable in your tenant until you have confirmed it there.

## ✅ Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | A paid Fabric F SKU (F2 or larger) in a sandbox. Workspace private links, trusted workspace access and CMK do not work on trial capacities. |
| Region | Any region where your capacity runs; private link and managed endpoint support varies by item type, check the security availability matrix. |
| License | Fabric capacity license; each signed-in user needs a Fabric (Free) license plus access on the capacity. |
| Tenant settings | Read-only by default. This demo never changes a tenant setting during import, preflight or local tests; any tenant-setting change needs its own approved scope, a recorded value and a rollback (see Part B). |
| Permissions | Exact minimal roles are listed in the next table; grant nothing during this demo. Sign in with the lowest role that can perform each step. |
| Local tools | Python 3.11.5+, repository dependencies installed (`uv sync`). No new packages. |

**Exact minimal roles** (use the lowest role that works; this demo grants none):

| Role | Needed for |
|---|---|
| Workspace admin | Read and set the workspace communication policy, IP firewall, managed private endpoints, outbound rules and CMK (with Key Vault rights). |
| Fabric admin | Tenant networking settings and the admin List Networking Communication Policies API (Tenant.Read.All). |
| Azure Key Vault / network roles | Key Vault administrator for the CMK key; Network Contributor for private endpoints (outside Fabric). |
| Non-admin (negative test) | A user without workspace admin must be denied the policy read/write (HTTP 403 expected). |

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

**Step A1: generate synthetic inputs.** Working directory: repository root. `<out-dir>` is any scratch folder; the repo's `temp/` is git-ignored, for example `temp/operations-04`.

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/generate_sample_inputs.py --out <out-dir>
```

Expected: the files listed in [sample inputs](#sample-inputs) are written and the command exits 0. Output is identical on every run for the same salt.

**Step A2: run the local assertions.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/local_validation.py --inputs <out-dir>
```

Expected: every simulated row id prints `PASS`, portal-only rows print `PORTAL`, the README check passes, and the exit code is 0. A failure prints `FAIL <row-id>: <reason>` and exits 1.

**Step A3: preflight.** Working directory: repository root. With nothing configured this must fail cleanly (exit 2, no traceback, no network):

```bash
python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/preflight.py
```

**Step A4: dry-run the cloud plan.** Prints the planned (read-only) operations and makes no network call:

```bash
python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/cloud_smoke.py
```

---

## 🌐 Part B: Fabric portal walkthrough (manual, not executed)

Start from an approved sandbox workspace `<workspace-name>` on capacity `<capacity-name>`. Record an outcome for every row: *observed as expected*, *observed differently* (describe), or *not offered in this tenant*. Do not substitute another feature for one that is missing. Record the prior value before any change so you can roll it back.

### P-01. Tenant-level Private Link and Block Public Internet Access (`ops-tenant-private-link`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/security-private-links-overview)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin.

**Documented restrictions:** Fabric admin tenant settings (Azure Private Links, Block Public Internet Access); 10-20 min to apply; some items unsupported when blocked; remap requires removal

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Admin portal > Tenant settings > Advanced networking: record Azure Private Links and Block Public Internet Access.

**Expected observations:** With Block Public Internet Access on and no private link, public access is refused; with a tenant private link, clients on the private network reach Fabric. Enabling it affects every user: do not change it without separate approval.

**Rollback:** Restore the recorded values (changes take time to propagate; plan an outage window).

**Verification:** local: run Step A2 and expect `PASS  ops-tenant-private-link`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. Workspace-level private links (inbound; private link service per workspace) (`ops-workspace-private-link`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/security-workspace-level-private-links-overview)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin; Azure permissions for the private link service; tenant setting enabled.

**Documented restrictions:** F SKU only (no P/trial); tenant setting 'Configure workspace-level inbound network rules'; Microsoft.Fabric RP re-register; 30 min to apply; one PLS per workspace; extensibility workloads blocked under Private Link; not in GCC High

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Read-only: `cloud_smoke.py --assess` reads the workspace communication policy. Portal: workspace settings > Inbound networking.

**Expected observations:** F SKU only (not P or trial). Public access from outside the private network is denied once the workspace rule is Deny. Not available through the workspace-specific FQDN when the client lacks the private endpoint.

**Rollback:** Set the workspace public access rule back to the recorded value, then remove only the private endpoint you created.

**Verification:** local: run Step A2 and expect `PASS  ops-workspace-private-link`. Portal: tick **P-02** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-03. Workspace inbound access protection / communication policy API (deny public access) (`ops-workspace-inbound-access-protection`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/security-workspace-enable-inbound-access-protection)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Tenant setting required; communication policy API (PUT networking/communicationPolicy)

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Read the current policy (GET communication policy). Role-negative: call it as a user without workspace admin.

**Expected observations:** The inbound rule has defaultAction Allow or Deny. IMPORTANT per the API reference: a PUT that omits defaultAction defaults to Allow, so every PUT body must state it. A non-admin is denied.

**Rollback:** PUT the previous policy that cloud_smoke saved to the rollback file (both inbound and outbound stated explicitly).

**Verification:** local: run Step A2 and expect `PASS  ops-workspace-inbound-access-protection`. Portal: tick **P-03** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-04. Cross-tenant connections using workspace-level private links (`ops-cross-tenant-workspace-private-link`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/security-cross-tenant-communication)). **Execution:** not executed in Fabric. **Minimum role:** Admin in both tenants.

**Documented restrictions:** Microsoft.Fabric RP in both tenants

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Review only: the Microsoft.Fabric resource provider must be registered in both tenants. Not exercised without a second tenant.

**Expected observations:** Cross-tenant connections over workspace-level private links need an approved private endpoint connection in the target tenant. Not simulated locally.

**Rollback:** Reject or remove only the private endpoint connection you created.

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-cross-tenant-workspace-private-link`. Portal: tick **P-04** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-05. Workspace IP firewall rules and inbound trusted resource instances (`ops-workspace-ip-firewall`)

**Availability:** Unconfirmed (no stage label found in current Learn text), verified 2026-12-05 ([official article](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-set-up)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Stage unconfirmed: the workspace firewall setup article (updated 2026-02-12), the inbound access protection article and the tenant settings index describe workspace IP firewall rules with no preview or GA label, and the release tracker has no entry; the earlier '(preview)' reading came from a tenant-setting label that no longer appears. 'Allow inbound trusted resources' is labelled preview.

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Stage unconfirmed. Needs the tenant setting 'Configure workspace-level IP firewall rules'. Read: GET `.../networking/communicationpolicy/inbound/firewall`.
2. Only with approved scope: add one rule `<rule-name>` for `<office-cidr>` (documented range or CIDR form) and keep public access rule Deny only if your own address is included.

**Expected observations:** Stage unconfirmed. Requests from an address inside a rule are admitted; outside it they are refused when the inbound rule is Deny. You can lock yourself out: always include your own egress address.

**Rollback:** Remove the rule you added (PUT the saved prior rule list), restore the public access rule from the rollback file.

**Verification:** local: run Step A2 and expect `PASS  ops-workspace-ip-firewall`. Portal: tick **P-05** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-06. Workspace outbound access protection (block outbound public access; Git toggle) (`ops-outbound-access-protection-core`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Admin role; 15 min to apply; allow-list via managed private endpoints (Data Engineering/OneLake) or data connection rules (Data Factory, mirrored DBs); turning tenant setting off disables OAP everywhere; not in GCC High

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Workspace settings > Network Security > Outbound access protection: record the toggle.
2. Only with approved scope: set Block outbound public access On (up to 15 minutes to apply).

**Expected observations:** After it applies, outbound public connections from the workspace are blocked unless a data connection rule, gateway or managed private endpoint allows them. Git integration is blocked by default unless allowed.

**Rollback:** Toggle Block outbound public access back to the recorded value (rollback file holds the prior policy).

**Verification:** local: run Step A2 and expect `PASS  ops-outbound-access-protection-core`. Portal: tick **P-06** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-07. OAP data connection rules (connectors, gateways, Git access) (`ops-oap-data-connection-rules`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-allow-list-connector)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Data Factory, mirrored databases, mirrored catalogs/Snowflake database items (latter preview)

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Network Security > Data connection rules: record rules (connection types, allowed endpoints or workspaces, gateways, Git).

**Expected observations:** With the default Deny, only listed endpoint patterns (wildcards allowed), workspaces and gateways are reachable. The simulation evaluates the same rule shapes the admin API returns.

**Rollback:** Remove only the rule you added.

**Verification:** local: run Step A2 and expect `PASS  ops-oap-data-connection-rules`. Portal: tick **P-07** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-08. Admin API: List Networking Communication Policies (`ops-oap-list-networking-policies-admin-api`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview#tenant-admin-api-for-workspace-network-policies)). **Execution:** not executed in Fabric. **Minimum role:** Fabric admin or service principal; Tenant.Read.All.

**Documented restrictions:** Tenant.Read.All; Fabric admin or service principal

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Read-only: `cloud_smoke.py --assess --admin` calls the admin list endpoint with the inbound/outbound Deny filter.

**Expected observations:** GA (Sep 2026). A paged tenant-wide list of workspace policies. Role-negative: a non-admin gets InsufficientPrivileges. The simulation filters a synthetic response.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: run Step A2 and expect `PASS  ops-oap-list-networking-policies-admin-api`. Portal: tick **P-08** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-09. OAP for Eventstream and Activator (Real-Time Intelligence items other than Eventhouse) (`ops-oap-realtime-intelligence`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-eventstream)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Eventstream article is titled '(preview)'; same-workspace destinations only; cross-workspace and external destinations blocked; Event Hubs ingestion unaffected; Activator has its own OAP article; Eventhouse OAP split into its own GA row

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Review how outbound access protection applies to Eventstream and Activator in the same workspace (read-only).

**Expected observations:** Preview. Eventstream and Activator honour the workspace outbound rules; label results preview.

**Rollback:** Not changed by this demo.

**Verification:** local: run Step A2 and expect `PASS  ops-oap-realtime-intelligence`. Portal: tick **P-09** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-10. OAP for Data Agent and Operations agent (`ops-oap-agents`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-data-agent)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Operations agent is GA but OAP support preview; Power Automate and cross-workspace actions blocked; data agent cannot publish to Copilot with OAP

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Review OAP support for Data Agent and Operations agent (the Operations agent itself is GA; OAP support is preview).

**Expected observations:** Preview. Agents inside an OAP workspace reach only allowed endpoints.

**Rollback:** Not changed by this demo.

**Verification:** local: run Step A2 and expect `PASS  ops-oap-agents`. Portal: tick **P-10** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-11. OAP for mirrored catalogs and Snowflake database items (`ops-oap-mirrored-catalogs-snowflake`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-mirrored-catalogs-snowflake-database)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Requires data connection rule for the catalog connection

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. For a mirrored catalog or Snowflake item, confirm a data connection rule exists for the connection (read-only).

**Expected observations:** Preview. Without a data connection rule for the catalog connection, refresh fails once OAP is on.

**Rollback:** Remove only a rule you created.

**Verification:** local: run Step A2 and expect `PASS  ops-oap-mirrored-catalogs-snowflake`. Portal: tick **P-11** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-12. OAP for Data Science items (ML experiments/models) (`ops-oap-data-science`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-data-science)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** No extra config; notebook code governed by Data Engineering OAP

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Confirm ML experiment/model items work in an OAP workspace (no extra configuration); notebook code is governed by the Data Engineering rules.

**Expected observations:** Preview. ML experiments and models need no extra OAP setup.

**Rollback:** Not changed by this demo.

**Verification:** local: run Step A2 and expect `PASS  ops-oap-data-science`. Portal: tick **P-12** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-13. Managed private endpoints (Spark/lakehouse/notebooks, on-premises via Private Link Service, REST API) (`ops-managed-private-endpoints`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/security-managed-private-endpoints-overview)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Fabric capacities incl. trial; Microsoft.Network RP; data source admin approval; FQDN creation via portal not supported (API supports targetFQDNs); custom pools required; Eventstream MPE preview

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Workspace settings > Network security > Managed private endpoints: list endpoints and their connection state (Pending, Approved, Rejected, Disconnected).

**Expected observations:** An endpoint is usable only when provisioning is Succeeded and the target resource owner has Approved the connection. Microsoft.Network must be registered. Works on Fabric capacities including trial.

**Rollback:** Delete only the managed private endpoint you created (exact name), then ask the target owner to remove the pending connection.

**Verification:** local: run Step A2 and expect `PASS  ops-managed-private-endpoints`. Portal: tick **P-13** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-14. Managed private endpoints for Eventstream (`ops-managed-private-endpoints-eventstream`)

**Availability:** Public preview, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/set-up-private-endpoint)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Preview

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Preview. Review the Eventstream managed private endpoint option (read-only).

**Expected observations:** Preview. Eventstream can reach private sources through a managed endpoint once approved.

**Rollback:** Delete only an endpoint you created.

**Verification:** local: run Step A2 and expect `PASS  ops-managed-private-endpoints-eventstream`. Portal: tick **P-14** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-15. Trusted workspace access to firewalled ADLS Gen2 (workspace identity) (`ops-trusted-workspace-access`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/security-trusted-workspace-access)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin; Storage account owner.

**Documented restrictions:** F SKU only; shortcuts/pipelines/semantic models/COPY/AzCopy only (not Spark - use MPE); pre-Oct 10 2023 shortcuts unsupported; not cross-tenant

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Read-only: confirm the storage account resource instance rule lists the workspace (portal: storage account > Networking).

**Expected observations:** F SKU only. With the storage firewall closed, access works only for the listed workspace identity; others are denied (role-negative).

**Rollback:** Remove the resource instance rule you added.

**Verification:** local: run Step A2 and expect `PASS  ops-trusted-workspace-access`. Portal: tick **P-15** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-16. Workspace identity (Fabric identity for workspace) (`ops-workspace-identity`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/admin/fabric-identities-manage)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Not supported in GCC High; any workspace except My workspace; workspace admin creates; trusted workspace access requires a purchased F SKU; not supported in B2B/cross-tenant; default cap 10,000 identities per tenant (tenant setting); administered under Govern > Configurations > Fabric identities

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Workspace settings > Workspace identity: record whether one exists.

**Expected observations:** Any workspace except My workspace can have a workspace identity; not supported in GCC High. It is a managed identity used for trusted workspace access and shortcuts.

**Rollback:** Delete only the identity you created; this breaks anything that relied on it.

**Verification:** local: run Step A2 and expect `PASS  ops-workspace-identity`. Portal: tick **P-16** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-17. Customer-managed keys for Fabric workspaces (Key Vault / Managed HSM / EKM) (`ops-workspace-customer-managed-keys`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/workspace-customer-managed-keys)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin; Key Vault admin; tenant setting 'Apply customer-managed keys'.

**Documented restrictions:** Tenant setting 'Apply customer-managed keys'; F SKU only (no trial); versionless RSA keys; soft-delete + purge protection; not supported in GCC High; Spark temp data, library, pipeline/copy metadata, ML metadata not protected; unsupported items block enabling

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Workspace settings > Encryption: record status. Read-only: GET workspace encryption.
2. Only with approved scope, on a paid F SKU (trial is not supported): enable with key identifier `<key-uri>`.

**Expected observations:** Statuses: Disabled, Active, EnableInProgress, DisableInProgress, Failed. Revoking the key makes workspace read and write calls fail within about 60 minutes; some Spark and metadata data is not covered by CMK. Do not run on a workspace with business data.

**Rollback:** Disable Apply customer-managed keys (cannot disable while item encryption is in progress). Never delete the key while data is protected by it.

**Verification:** local: run Step A2 and expect `PASS  ops-workspace-customer-managed-keys`. Portal: tick **P-17** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-18. Workspace customer-managed key APIs (assign/get/reset encryption) (`ops-workspace-cmk-apis`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/rest/api/fabric/core/workspaces/assign-workspace-encryption)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Workspace admin; tenant admin List Workspaces for status; audit ops ApplyWorkspaceEncryption/DisableWorkspaceEncryption

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Read-only: `cloud_smoke.py --assess` calls Get Workspace Encryption. The assign and reset APIs are not called by this demo.

**Expected observations:** GA (Aug 2026). The response has encryptionDetail with keyIdentifier and encryptionStatus; EnableInProgress responses carry a Retry-After header. Viewer role or higher can read it.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: run Step A2 and expect `PASS  ops-workspace-cmk-apis`. Portal: tick **P-18** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-19. Conditional Access for Fabric (Microsoft Entra) (`ops-conditional-access`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/security-conditional-access)). **Execution:** not executed in Fabric. **Minimum role:** Entra Conditional Access admin.

**Documented restrictions:** Configured in Microsoft Entra, not Fabric; one common policy should target Power BI Service, Azure Data Explorer, Azure SQL Database, Azure Storage, Azure Cosmos DB; continuous access evaluation (CAE) session control not supported; workload-identity CA policies covering all service principals break trusted workspace access

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Entra admin center > Conditional Access: review (read-only) the policy that targets the Power BI service / Fabric.

**Expected observations:** Configured in Microsoft Entra, not Fabric; one policy governs Fabric access. Not simulated locally; do not change policies for this demo.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: not simulated; Step A2 prints `PORTAL ops-conditional-access`. Portal: tick **P-19** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-20. Security feature availability by item type (private links, CMK, OAP) (`ops-security-feature-availability-matrix`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/security-feature-availability)). **Execution:** not executed in Fabric. **Minimum role:** None (documentation).

**Documented restrictions:** Per-item GA/preview; check before every networking demo

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Compare the Learn security feature availability matrix with the generated item matrix before any networking change.

**Expected observations:** Each item type has its own GA or preview status for private links, OAP and managed endpoints; check before every change.

**Rollback:** no administrative change is made by this row, so there is nothing to roll back.

**Verification:** local: run Step A2 and expect `PASS  ops-security-feature-availability-matrix`. Portal: tick **P-20** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-21. Eventhouse outbound access protection (`ops-eventhouse-outbound-access-protection`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Blocks outbound traffic by default and permits approved destinations through data connection rules; Eventhouse-specific article not fetched

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Review Eventhouse outbound access protection (read-only).

**Expected observations:** GA. Outbound traffic is blocked by default and permitted only to approved destinations.

**Rollback:** Not changed by this demo.

**Verification:** local: run Step A2 and expect `PASS  ops-eventhouse-outbound-access-protection`. Portal: tick **P-21** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-22. Eventhouse workspace Private Link (`ops-eventhouse-workspace-private-link`)

**Availability:** GA, verified 2026-12-04 ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/set-up-tenant-workspace-private-links)). **Execution:** not executed in Fabric. **Minimum role:** Workspace admin.

**Documented restrictions:** Secures supported ingestion, querying, monitoring and reuse in private-link-enabled workspaces; underlying article not fetched

**Steps:** (Fabric portal in a browser unless a command is shown)

1. Review Eventhouse behaviour under a workspace private link (read-only).

**Expected observations:** GA. Supported ingestion, query and monitoring paths use the private link.

**Rollback:** Not changed by this demo.

**Verification:** local: run Step A2 and expect `PASS  ops-eventhouse-workspace-private-link`. Portal: tick **P-22** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

---

## ☁️ Part C: Cloud smoke test (read-only by default)

Not executed in Fabric. Working directory: repository root.

1. `python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/preflight.py` exits 0 only when `FABRIC_TENANT_ID`, `FABRIC_WORKSPACE_ID`, `FABRIC_POC_HASH_SALT` are set and valid.
2. Default (no network): `python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/cloud_smoke.py` prints the plan.
3. Read-only assessment, needing a signed-in identity (DefaultAzureCredential) and the lowest role that can read: `python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/cloud_smoke.py --assess` (add `--admin` only if you are a Fabric admin). A `403` for a caller without the role is the expected role-negative result.
4. Changes: `python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/cloud_smoke.py --execute --scope-file <approved-scope.json>`. The scope file must name the approved workspace, the allowed actions and a rollback file. The only mutating operation is the documented Set Network Communication Policy call; the prior policy is written to `rollback_file` first and `--restore` puts it back.

Scope file shape: `{"approved_by": "<name>", "approval_ref": "<ticket-or-email>", "workspace_id": "<workspace-guid>", "budget_usd": 0, "allow_actions": [], "rollback_file": "temp/operations-04-rollback.json"}`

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

Network policy rows cost no capacity. Private endpoints, Key Vault and Private Link have Azure charges (hourly endpoint plus data processed); set the budget in your scope file and delete only the endpoints you created. Outbound protection and IP firewall changes can lock you out: always keep a rollback file. Local simulation is free.

### Cleanup

Clean up only resources whose exact ids you recorded when you created them. Never delete by wildcard, name pattern or "everything in the workspace". Undo each administrative change with its rollback line in Part B, in reverse order, and delete the rollback file only after confirming the restored state in the portal.

---

## 📦 Sample inputs

See `scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/sample_inputs/README.md` for the recipe (the file lives next to the scripts).

## 🔗 Related

- [Operations bundle index](../index.md) | [Test plan](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
