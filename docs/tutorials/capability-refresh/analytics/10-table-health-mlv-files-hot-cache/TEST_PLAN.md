# Test plan: Analytics 10: Table health, file-based materialized lake views and smart hot cache

!!! warning "Not executed in Fabric (as of 2026-12-19)"
    The portal steps were not executed in Fabric. The local steps are a simulation in plain Python. File-based materialized lake views and smart hot cache are public preview.

> **Bundle:** [Analytics](../index.md) | **Walkthrough:** [README](README.md) | **Rows:** 3

Only section 1 is automated, and it is a local simulation.

## 1. Local deterministic validation

Working directory: repository root. Offline, no tenant needed.

```bash
python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/generate_sample_inputs.py --out temp/analytics-10
python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/local_validation.py --inputs temp/analytics-10
python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/preflight.py
python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/cloud_smoke.py
```

| Command | Expected |
|---|---|
| `generate_sample_inputs.py --out temp/analytics-10` | `wrote 6 files (... bytes)`; exit 0; identical bytes on every run |
| `local_validation.py --inputs temp/analytics-10` | first line `LOCAL SIMULATION - not executed in Fabric (as of 2026-12-19)`; three `PASS` lines for the row ids; the sections for the file-based view and smart hot cache start with a `PUBLIC PREVIEW` label; `PASS  README mentions all 3 row ids`; last line `3/3 simulated rows checked, 0 portal-only rows, 0 failure(s)`; exit 0 |
| `preflight.py` with no `FABRIC*` or `AZURE*` variables | `PREFLIGHT FAILED (nothing was contacted):` and one line per missing variable; exit 2 |
| `cloud_smoke.py` | `DRY RUN - not executed in Fabric. No network calls are made.` then the plan; exit 0 |

What the simulation asserts: the action for codes 0 to 4 and the empty table, unchanged when counts are blanked; `APPEND_ONLY` reads only the added file; `FULL` reads the whole folder; `MIRROR` drops rows of a removed file; `DYNAMIC` writes NULL; `FIXED` rejects drift; P95 and the clamp for five cases; six rejected policies; the refusal to simulate three cases Learn does not describe.

## 2. Portal manual validation

Fabric portal, sandbox, lowest role that works. Tick a box only after observing the result; write `observed differently` or `not offered in this tenant` instead of skipping. Steps are in the [README](README.md).

- [ ] **P-01** `analytics-lakehouse-table-health-check` (GA): the procedure returns one row for a Lakehouse table and the action for the code matches the Learn table. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-02** `analytics-spark-mlv-file-data-ingestion` (public preview): a view over a CSV folder reads only the new file on refresh under `APPEND_ONLY`, and the `__filepath__` column shows it. Outcome: ____ (observed / observed differently / not offered)
- [ ] **P-03** `intel-eventhouse-smart-query-acceleration` (public preview): with `MinHot` and `MaxHot` set and `Hot` left out, `Hot` starts at `MinHot` and then moves inside the range. Outcome: ____ (observed / observed differently / not offered)

Denied-access check:

- [ ] A user without VIEW DEFINITION on the table is denied when running the procedure.
- [ ] The denied user did not gain access by any workaround.

Rollback check:

- [ ] The sandbox view is dropped, its files are removed and the query acceleration policy is back to the recorded value.

## 3. Cloud smoke test

Not executed in Fabric. `cloud_smoke.py` has no mutating operation and makes no call; `--execute` refuses. No result table is filled in.

Before anyone runs the manual steps it lists: written approval (who, when, ticket) and `preflight.py` exiting 0.

| Date | Executor | Scope ref | Outcome | Notes |
|---|---|---|---|---|
| (not executed) | | | | |
