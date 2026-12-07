# 🧪 Test plan: Operations 03: OneLake data security and access control

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Walkthrough:** [README](README.md) | **Rows:** 7

This plan keeps three kinds of evidence apart. Only section 1 is automated, and it is a local simulation.

## 1. Local deterministic validation

Local simulation only. Working directory: repository root. Runs offline, makes no network call, needs no Fabric tenant.

```bash
FABRIC_POC_HASH_SALT=demo python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/generate_sample_inputs.py --out temp/operations-03
python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/local_validation.py --inputs temp/operations-03
python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/preflight.py
python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/cloud_smoke.py
```

Expected output and exit codes:

| Command | Expected |
|---|---|
| `generate_sample_inputs.py --out temp/operations-03` | `wrote N files (... bytes) to temp/operations-03`; exit 0; identical bytes on every run |
| `local_validation.py --inputs temp/operations-03` | first line `LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)`; 7 lines starting `PASS`; 0 lines starting `PORTAL`; `PASS  README mentions all 7 row ids`; last line `7/7 simulated rows checked, 0 portal-only rows, 0 failure(s)`; exit 0 |
| `preflight.py` with no `FABRIC*` or `AZURE*` variables | `PREFLIGHT FAILED (nothing was contacted):` followed by one line per missing variable; exit 2 |
| `cloud_smoke.py` (no flags) | `DRY RUN - not executed in Fabric. No network calls are made.` then the plan; exit 0 |

A failed assertion prints `FAIL <row-id>: <reason>` and exits 1.

## 2. Portal manual validation

Fabric portal, approved sandbox, lowest role that can perform each step. Tick each box only after observing the result; record `observed differently` or `not offered in this tenant` rather than skipping. Detailed steps and rollback are in the [README](README.md).

- [ ] **P-01** `ops-onelake-security-data-access-roles`: Roles are GA. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-02** `ops-onelake-security-rls-cls`: RLS and CLS are GA and apply to Delta Parquet tables (or virtualised Iceberg). Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-03** `ops-onelake-security-sql-endpoint-modes`: User identity mode evaluates the caller's own roles. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-04** `ops-onelake-security-authorized-third-party-engines`: Preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-05** `ops-workspace-roles`: Admin and Member can edit OneLake security; Contributor can write data but cannot edit security; Viewer cannot read OneLake data unless a OneLake security role grants it. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-06** `ops-item-permissions-and-sharing`: Share grants Read by default (metadata only): no SQL data and no OneLake data. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-07** `ops-onelake-catalog-secure-tab`: Admin and Member see all roles in the workspace. Outcome: ____ (observed / observed differently / not offered)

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
- `python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/preflight.py --scope-file <approved-scope.json>` exits 0.
- A signed-in identity with the lowest role needed to read (and, for changes, the exact role listed in the README).

Procedure: read-only first with `python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/cloud_smoke.py --assess`; mutating steps only through `--execute --scope-file <approved-scope.json>` with the allowed actions and a rollback file named in the scope. Manual checks after the run: confirm the portal shows the expected state, confirm the rollback file exists, confirm the denied-access check above, and attach the output to the approval ticket (outputs contain ids but no secrets; review before sharing).

Result table (fill in when someone with approval executes it):

| Date | Executor | Scope ref | Outcome | Notes |
|---|---|---|---|---|
| (not executed) | | | | |
