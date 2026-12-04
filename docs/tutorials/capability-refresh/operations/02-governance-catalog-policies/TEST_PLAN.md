# 🧪 Test plan: Operations 02: Governance, catalog, policies, labels and connections

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Walkthrough:** [README](README.md) | **Rows:** 28

This plan keeps three kinds of evidence apart. Only section 1 is automated, and it is a local simulation.

## 1. Local deterministic validation

Local simulation only. Working directory: repository root. Runs offline, makes no network call, needs no Fabric tenant.

```bash
FABRIC_POC_HASH_SALT=demo python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/generate_sample_inputs.py --out temp/operations-02
python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/local_validation.py --inputs temp/operations-02
python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/preflight.py
python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py
```

Expected output and exit codes:

| Command | Expected |
|---|---|
| `generate_sample_inputs.py --out temp/operations-02` | `wrote N files (... bytes) to temp/operations-02`; exit 0; identical bytes on every run |
| `local_validation.py --inputs temp/operations-02` | first line `LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)`; 24 lines starting `PASS`; 4 lines starting `PORTAL`; `PASS  README mentions all 28 row ids`; last line `24/24 simulated rows checked, 4 portal-only rows, 0 failure(s)`; exit 0 |
| `preflight.py` with no `FABRIC*` or `AZURE*` variables | `PREFLIGHT FAILED (nothing was contacted):` followed by one line per missing variable; exit 2 |
| `cloud_smoke.py` (no flags) | `DRY RUN - not executed in Fabric. No network calls are made.` then the plan; exit 0 |

A failed assertion prints `FAIL <row-id>: <reason>` and exits 1.

## 2. Portal manual validation

Fabric portal, approved sandbox, lowest role that can perform each step. Tick each box only after observing the result; record `observed differently` or `not offered in this tenant` rather than skipping. Detailed steps and rollback are in the [README](README.md).

- [ ] **P-01** `ops-onelake-catalog-govern`: Governance Health and Recommended Actions appear (rolling out by region; the Admin portal remains where Govern is not yet shown). Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-02** `ops-onelake-catalog-explore`: Only items the signed-in user can access are listed. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-03** `ops-catalog-search-rest-api`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-04** `ops-domains-subdomains`: Workspaces are assigned to domains or subdomains; domain contributors need the workspace Admin role to assign a workspace. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-05** `ops-tags`: Applied tags appear on the item and in catalog search. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-06** `ops-endorsement`: Promoted succeeds. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-07** `ops-metadata-scanning`: When the tenant setting is off the scanner APIs return no data. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-08** `ops-domain-default-sensitivity-label`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-09** `ops-sensitivity-labels-default-mandatory`: Default labeling is partial for some item types; mandatory labeling blocks save without a label. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-10** `ops-dlp-restrict-access`: Portal-only. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-11** `ops-protection-policies`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-12** `ops-fabric-policies-core`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-13** `ops-fabric-policy-external-data-sharing`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-14** `ops-fabric-policy-item-creation`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-15** `ops-fabric-policy-workspace-settings`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-16** `ops-connection-authentication-allowlist`: Stage conflict: the feature article labels this preview and What's New lists GA (Sep 2026); treat as preview until the tenant shows otherwise. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-17** `ops-connection-tenant-allowlist`: Same stage conflict as the authentication allowlist. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-18** `ops-cloud-connection-admin-apis`: Stage conflict (preview per Data source management article; GA per What's New). Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-19** `ops-onelake-catalog-explore-govern-secure-overview`: Three tabs. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-20** `ops-lineage-view`: Item graph with one-step upstream sources. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-21** `ops-impact-analysis`: Lists downstream items; inaccessible downstream items are counted but not named. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-22** `ops-govern-admin-experiences`: Govern surfaces rolling out by region; the Admin portal stays during rollout. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-23** `ops-tenant-settings-framework`: Changes take up to 15 minutes; settings can apply to specific security groups. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-24** `ops-tenant-settings-fabric-feature-gates`: Preview features are gated by opt-in tenant settings. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-25** `ops-tenant-settings-information-protection-sharing`: Sensitivity labels, external data sharing and guest access are controlled here. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-26** `ops-tenant-settings-networking-encryption`: Tenant-level private link and encryption gates; workspace CMK needs 'Apply customer-managed keys'. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-27** `ops-tenant-settings-developer-api-identities`: Service principals calling Fabric public APIs need the setting enabled for their security group. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-28** `ops-tenant-settings-onelake-audit-monitoring`: Access to OneLake from external apps and audit settings live here. Outcome: ____ (observed / observed differently / not offered)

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
- `python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/preflight.py --scope-file <approved-scope.json>` exits 0.
- A signed-in identity with the lowest role needed to read (and, for changes, the exact role listed in the README).

Procedure: read-only first with `python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py --assess`; mutating steps only through `--execute --scope-file <approved-scope.json>` with the allowed actions and a rollback file named in the scope. Manual checks after the run: confirm the portal shows the expected state, confirm the rollback file exists, confirm the denied-access check above, and attach the output to the approval ticket (outputs contain ids but no secrets; review before sharing).

Result table (fill in when someone with approval executes it):

| Date | Executor | Scope ref | Outcome | Notes |
|---|---|---|---|---|
| (not executed) | | | | |
