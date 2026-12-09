# 🧪 Test plan: Operations 04: Private links, outbound access protection, managed endpoints and keys

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Walkthrough:** [README](README.md) | **Rows:** 22

This plan keeps three kinds of evidence apart. Only section 1 is automated, and it is a local simulation.

## 1. Local deterministic validation

Local simulation only. Working directory: repository root. Runs offline, makes no network call, needs no Fabric tenant.

```bash
FABRIC_POC_HASH_SALT=demo python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/generate_sample_inputs.py --out temp/operations-04
python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/local_validation.py --inputs temp/operations-04
python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/preflight.py
python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/cloud_smoke.py
```

Expected output and exit codes:

| Command | Expected |
|---|---|
| `generate_sample_inputs.py --out temp/operations-04` | `wrote N files (... bytes) to temp/operations-04`; exit 0; identical bytes on every run |
| `local_validation.py --inputs temp/operations-04` | first line `LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)`; 20 lines starting `PASS`; 2 lines starting `PORTAL`; `PASS  README mentions all 22 row ids`; last line `20/20 simulated rows checked, 2 portal-only rows, 0 failure(s)`; exit 0 |
| `preflight.py` with no `FABRIC*` or `AZURE*` variables | `PREFLIGHT FAILED (nothing was contacted):` followed by one line per missing variable; exit 2 |
| `cloud_smoke.py` (no flags) | `DRY RUN - not executed in Fabric. No network calls are made.` then the plan; exit 0 |

A failed assertion prints `FAIL <row-id>: <reason>` and exits 1.

## 2. Portal manual validation

Fabric portal, approved sandbox, lowest role that can perform each step. Tick each box only after observing the result; record `observed differently` or `not offered in this tenant` rather than skipping. Detailed steps and rollback are in the [README](README.md).

- [ ] **P-01** `ops-tenant-private-link`: With Block Public Internet Access on and no private link, public access is refused; with a tenant private link, clients on the private network reach Fabric. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-02** `ops-workspace-private-link`: F SKU only (not P or trial). Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-03** `ops-workspace-inbound-access-protection`: The inbound rule has defaultAction Allow or Deny. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-04** `ops-cross-tenant-workspace-private-link`: Cross-tenant connections over workspace-level private links need an approved private endpoint connection in the target tenant. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-05** `ops-workspace-ip-firewall`: Stage unconfirmed. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-06** `ops-outbound-access-protection-core`: After it applies, outbound public connections from the workspace are blocked unless a data connection rule, gateway or managed private endpoint allows them. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-07** `ops-oap-data-connection-rules`: With the default Deny, only listed endpoint patterns (wildcards allowed), workspaces and gateways are reachable. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-08** `ops-oap-list-networking-policies-admin-api`: GA (Sep 2026). Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-09** `ops-oap-realtime-intelligence`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-10** `ops-oap-agents`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-11** `ops-oap-mirrored-catalogs-snowflake`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-12** `ops-oap-data-science`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-13** `ops-managed-private-endpoints`: An endpoint is usable only when provisioning is Succeeded and the target resource owner has Approved the connection. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-14** `ops-managed-private-endpoints-eventstream`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-15** `ops-trusted-workspace-access`: F SKU only. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-16** `ops-workspace-identity`: Any workspace except My workspace can have a workspace identity; not supported in GCC High. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-17** `ops-workspace-customer-managed-keys`: Statuses: Disabled, Active, EnableInProgress, DisableInProgress, Failed. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-18** `ops-workspace-cmk-apis`: GA (Aug 2026). Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-19** `ops-conditional-access`: Configured in Microsoft Entra, not Fabric; one policy governs Fabric access. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-20** `ops-security-feature-availability-matrix`: Each item type has its own GA or preview status for private links, OAP and managed endpoints; check before every change. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-21** `ops-eventhouse-outbound-access-protection`: GA. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-22** `ops-eventhouse-workspace-private-link`: GA. Outcome: ____ (observed / observed differently / not offered)

**Denied-access check (required).** Repeat the read in at least one row as a user who lacks the minimal role for this group and confirm the denial:

- [ ] A user without the required role is denied or does not see the setting (expected: portal hides the page or returns access denied; API returns HTTP 403).
- [ ] The denied user did NOT gain access by any workaround (no permission was granted to make the test pass).

**Rollback check.**

- [ ] Every administrative change you made was rolled back using its README rollback line, and the restored value was confirmed in the portal.
- [ ] Only resources whose ids you recorded were deleted.

## 3. Cloud smoke test

**Not executed in Fabric (as of 2026-12-04).** No result is recorded for this section.

Prerequisites before anyone runs it:

- An approved sandbox workspace and capacity, plus written approval (who, when, ticket) and a cost ceiling.
- `python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/preflight.py --scope-file <approved-scope.json>` exits 0.
- A signed-in identity with the lowest role needed to read (and, for changes, the exact role listed in the README).

Procedure: read-only first with `python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/cloud_smoke.py --assess`; mutating steps only through `--execute --scope-file <approved-scope.json>` with the allowed actions and a rollback file named in the scope. Manual checks after the run: confirm the portal shows the expected state, confirm the rollback file exists, confirm the denied-access check above, and attach the output to the approval ticket (outputs contain ids but no secrets; review before sharing).

Result table (fill in when someone with approval executes it):

| Date | Executor | Scope ref | Outcome | Notes |
|---|---|---|---|---|
| (not executed) | | | | |
