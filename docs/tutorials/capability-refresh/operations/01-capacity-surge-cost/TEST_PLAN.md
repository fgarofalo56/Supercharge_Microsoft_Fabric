# 🧪 Test plan: Operations 01: Capacity, surge protection, autoscale billing and cost

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

> **Bundle:** [Operations](../index.md) | **Walkthrough:** [README](README.md) | **Rows:** 17

This plan keeps three kinds of evidence apart. Only section 1 is automated, and it is a local simulation.

## 1. Local deterministic validation

Local simulation only. Working directory: repository root. Runs offline, makes no network call, needs no Fabric tenant.

```bash
FABRIC_POC_HASH_SALT=demo python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/generate_sample_inputs.py --out temp/operations-01
python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/local_validation.py --inputs temp/operations-01
python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/preflight.py
python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/cloud_smoke.py
```

Expected output and exit codes:

| Command | Expected |
|---|---|
| `generate_sample_inputs.py --out temp/operations-01` | `wrote N files (... bytes) to temp/operations-01`; exit 0; identical bytes on every run |
| `local_validation.py --inputs temp/operations-01` | first line `LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)`; 11 lines starting `PASS`; 6 lines starting `PORTAL`; `PASS  README mentions all 17 row ids`; last line `11/11 simulated rows checked, 6 portal-only rows, 0 failure(s)`; exit 0 |
| `preflight.py` with no `FABRIC*` or `AZURE*` variables | `PREFLIGHT FAILED (nothing was contacted):` followed by one line per missing variable; exit 2 |
| `cloud_smoke.py` (no flags) | `DRY RUN - not executed in Fabric. No network calls are made.` then the plan; exit 0 |

A failed assertion prints `FAIL <row-id>: <reason>` and exits 1.

## 2. Portal manual validation

Fabric portal, approved sandbox, lowest role that can perform each step. Tick each box only after observing the result; record `observed differently` or `not offered in this tenant` rather than skipping. Detailed steps and rollback are in the [README](README.md).

- [ ] **P-01** `ops-surge-workspace-level`: The rule is listed under the capacity. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-02** `ops-surge-workspace-states-block-unblock`: Role-negative: the non-capacity-admin cannot open Capacity settings or change availability (the page or action is not offered / access is denied). Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-03** `ops-surge-protection-capacity-level`: At or above the rejection threshold, new background operations are rejected (in-progress jobs keep running); they are accepted again only after the 24-hour background percentage falls below the recovery threshold. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-04** `ops-surge-notifications`: Banner option on. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-05** `ops-surge-metrics-app-workspace-blocked-details`: A table of blocked workspaces for the last 14 days with block start, end and consumption. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-06** `ops-capacity-metrics-app`: Compute shows utilisation, background and interactive rejection charts; the default report is GA (app v3.0). Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-07** `ops-chargeback-app`: Cost is allocated by workspace and item. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-08** `ops-sku-estimator`: A suggested F SKU range. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-09** `ops-autoscale-billing-spark`: Spark jobs draw from the on-demand pool up to the cap instead of the capacity. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-10** `ops-on-demand-billing-f0`: Not offered on trial capacities. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-11** `ops-capacity-management-govern`: Details page lists SKU, region, id, admins and workspaces, including surge protection and monitoring status per workspace. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-12** `ops-capacity-metrics-preview-report`: Redesigned Health, Compute and Storage pages appear beside the GA default report; label any finding as preview. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-13** `ops-capacity-metrics-on-demand-compute-pages`: The pages track a 24-hour rolling window and are meaningful only when on-demand billing (preview) is enabled; otherwise they are empty. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-14** `ops-capacity-alert-templates`: An alert (Activator rule) is created from the template. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-15** `ops-capacity-skus-and-licenses`: F SKUs run F2 (2 CU) up to F8192 (8192 CU); P SKUs apply only to existing EA customers and are being retired. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-16** `ops-fabric-region-availability`: Some regions are Power BI only; do not assume a Fabric workload is offered in a region. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-17** `ops-fabric-trial`: A 60-day trial capacity. Outcome: ____ (observed / observed differently / not offered)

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
- `python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/preflight.py --scope-file <approved-scope.json>` exits 0.
- A signed-in identity with the lowest role needed to read (and, for changes, the exact role listed in the README).

Procedure: read-only first with `python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/cloud_smoke.py --assess`; mutating steps only through `--execute --scope-file <approved-scope.json>` with the allowed actions and a rollback file named in the scope. Manual checks after the run: confirm the portal shows the expected state, confirm the rollback file exists, confirm the denied-access check above, and attach the output to the approval ticket (outputs contain ids but no secrets; review before sharing).

Result table (fill in when someone with approval executes it):

| Date | Executor | Scope ref | Outcome | Notes |
|---|---|---|---|---|
| (not executed) | | | | |
