# Test plan: Analytics 09: Warehouse security, OPENROWSET and search

!!! warning "Not executed in Fabric (as of 2026-12-19)"
    The portal steps were not executed in Fabric. The local steps run a **simulation** in plain Python. The OneLake OPENROWSET part (P-02) is in **public preview**.

> **Bundle:** [Analytics](../index.md) | **Walkthrough:** [README](README.md) | **Rows:** 3

This plan keeps three kinds of evidence apart. Only section 1 is automated, and it is a local simulation.

## 1. Local deterministic validation

Local simulation only. Working directory: repository root. Runs offline, makes no network call, needs no Fabric tenant.

```bash
python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/generate_sample_inputs.py --out temp/analytics-09
python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/local_validation.py --inputs temp/analytics-09
python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/preflight.py
python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/cloud_smoke.py
```

| Command | Expected |
|---|---|
| `generate_sample_inputs.py --out temp/analytics-09` | `wrote 7 files (... bytes) to temp/analytics-09`; exit 0; identical bytes on every run |
| `local_validation.py --inputs temp/analytics-09` | first line `LOCAL SIMULATION - not executed in Fabric (as of 2026-12-19)`; section 2 starts with `[PREVIEW] Reading files from OneLake storage with OPENROWSET is in public preview.`; 3 lines starting `PASS`; `PASS  README mentions all 3 row ids`; last line `3/3 simulated rows checked, 0 portal-only rows, 0 failure(s)`; exit 0 |
| `preflight.py` with no `FABRIC*` variables | `PREFLIGHT FAILED (nothing was contacted):` and one line per missing variable; exit 2 |
| `cloud_smoke.py` (no flags) | `DRY RUN - not executed in Fabric. No network calls are made.` and the plan; exit 0 |
| `cloud_smoke.py --execute` | `ERROR: --execute requires --scope-file.`; exit 2 |

What the simulation asserts: the masks equal the six documented examples; the two analysts see different rows and different masked values; the Msg 230 text appears for `SELECT *` and for an explicit column list; both leaks show; sample inference gives `int` for `store_code` and the third file fails; the `WITH` schema reads all 14 rows; the fused order changes between default weights and `[2, 1]`; every constant in the rule modules equals the fixture.

A failed assertion prints `FAIL <row-id>: <reason>` and exits 1.

## 2. Portal manual validation

Fabric portal, approved sandbox, lowest role that can perform each step. Tick each box only after observing the result, and record `observed differently` or `not offered in this tenant` rather than skipping. Steps are in the [README](README.md).

- [ ] **P-01** `analytics-warehouse-granular-security`: two analysts see different rows; masks match the Learn examples; an analyst without a grant on `CardNumber` gets Msg 230 on `SELECT *`; the divide-by-zero query and the range query leak as described. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-02** `analytics-warehouse-openrowset-onelake` (**public preview**): OPENROWSET reads the three files from a lakehouse `Files` folder; record the estimated types and what happens to the file with the extra column; the `WITH` query returns all rows. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-03** `dm-cosmosdb-search-vector-fulltext-hybrid`: the three queries run; the order under `[2, 1]` differs from the default; record the stage shown on the hybrid search page that day. Outcome: ____ (observed / observed differently / not offered)

**Denied-access check (required).**

- [ ] A Viewer with no SELECT grant on the table is denied.
- [ ] The analyst without a grant on `CardNumber` did not get access by any workaround, and no grant was added to make the test pass.

**Rollback check.**

- [ ] The security policy, function, mapping table, sandbox table, uploaded files and sandbox container were removed.

## 3. Cloud smoke test

**Not executed in Fabric (as of 2026-12-19).** The script has no network call and no mutating operation. No result table is filled in for this section.

Prerequisites before anyone runs the portal steps: written approval (who, when, ticket) and `preflight.py` exiting 0.

Result table (fill in when someone with approval runs the portal steps):

| Date | Executor | Scope ref | Outcome | Notes |
|---|---|---|---|---|
| (not executed) | | | | |
