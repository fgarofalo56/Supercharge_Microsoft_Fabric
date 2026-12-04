# 05: Test Plan, OneLake Open Formats: Iceberg/Delta Virtualization, Table APIs and External-Engine Interop

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is a simulation of documented rules. Sections 2 and 3 are unexecuted procedures; no result below is evidence of Fabric behaviour until you record it.

Walkthrough: [README.md](README.md)

## 1. Local deterministic validation

Run from the repository root. Working directory: `<repo-root>`.

- [ ] `export FABRIC_POC_HASH_SALT=<any-local-string>`
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/preflight.py` -> exit 0, prints `PREFLIGHT OK for onelake-open-formats-interop (no network calls were made)`.
- [ ] With the salt unset, `python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/preflight.py` -> exit 1 and prints `PREFLIGHT FAILED` naming `FABRIC_POC_HASH_SALT`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/generate_sample_inputs.py --out scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/sample_inputs/generated` -> exit 0, `wrote 5 files to <out> (100861 bytes, seed=5)`.
- [ ] Re-run the generator with `--out <second-dir>`; `manifest.json` is byte-identical (seeded, deterministic).
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/local_validation.py` -> exit 0; 23 `PASS`, 0 `FAIL`; last line `LOCAL VALIDATION OK (simulation only; not executed in Fabric)`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/cloud_smoke.py` (default dry run) -> exit 0; prints `DRY RUN (no network calls)`.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/cloud_smoke.py --execute` -> exit 2 and prints that `--scope-file` is required.
- [ ] Fixtures under `sample_inputs/generated/` stay under 200 KB in total.

Selected expected output:

```text
PASS meter_readings has 2000 rows (got 2000)
INFO early-deletion candidates in fixture: 23
PASS 12,000 files -> 3 iterative reads
LOCAL VALIDATION OK (simulation only; not executed in Fabric)
```

## 2. Portal manual validation

Record the observed value next to each box. A preview item must be labelled preview in anything you publish. *Docs only* rows have nothing to tick except confirming the label.

- [ ] `analytics-onelake-iceberg-delta-virtualization` (GA, Local+Portal): Local: the eligibility checks in `local_validation.py` (5,200-commit table rejected, deletion-vector table gets V3). Portal: open the table folder with View files or OneLake file explorer and look for a `metadata` directory next to `_delta_log`, then read the conversion log. Expect: `bronze_energy_meter_readings` has 2,000 rows; `metadata` appears within about 2 minutes of the last commit; the conversion log shows no `USER` or `SYSTEM` error.
- [ ] `analytics-onelake-table-apis-iceberg-rest` (GA, Portal): From an Iceberg client, request the catalog config, then list namespaces and tables for `warehouse=<workspace-id>/<item-id>` (token for the `https://storage.azure.com/.default` audience). Expect: Namespace `dbo` (default schema for a lakehouse without schemas) lists `bronze_energy_meter_readings`; the table schema has the 4 columns of the CSV.
- [ ] `analytics-onelake-table-read-api` (Public preview, Docs only unless the tenant is approved for preview): Only on an approved preview tenant: read the table and count Arrow rows. Never put a token in a command or file. Expect: Arrow row count equals 2,000. A second read after 60 minutes needs a new session.
- [ ] `analytics-onelake-storage-tiers-lifecycle` (GA, Local+Portal): Local: boundary checks (29 days flagged, 30 not; 89 flagged, 90 not) and the fixture's early-deletion candidates. Portal: add one rule scoped to a test folder you created, then check the next day. Expect: Local prints 23 early-deletion candidates out of 60 simulated files. Portal: the rule is saved; tier changes appear after the next daily run, not immediately.
- [ ] `analytics-onelake-item-size-reporting` (GA, Local+Portal): Local: the iterative-read arithmetic. Portal: refresh the report once and note the CU use in the Capacity Metrics app (do not extrapolate). Expect: Local: 12,000 files -> 3 reads, 4,999 -> 1, 5,001 -> 2. Portal: a second refresh within 8 hours returns the cached result.
- [ ] `analytics-onelake-shortcuts-core` (GA, Local+Portal): Local: a 5-hop chain passes and a 7-hop chain fails. Portal: create one internal shortcut from a second lakehouse to the table folder and query it. Expect: The shortcut table returns 2,000 rows, identical to the source; the shortcut is listed in cleanup by the name you recorded.
- [ ] `analytics-onelake-access-file-explorer-adls-apis` (GA, Portal): Open the lakehouse in OneLake file explorer and browse `Tables/bronze_energy_meter_readings`; optionally list the same folder with an ADLS Gen2 client using your own Entra identity. Expect: Both views show `_delta_log` and (after virtualization) `metadata`.

## 3. Cloud smoke test (not executed in Fabric)

**Status: not executed in Fabric (as of 2026-12-04).** No result exists. Do not mark any box until a human has run it in an approved tenant.

Prerequisites:

- [ ] A written approval naming the workspace, the Fabric capacity and a budget cap; recorded in a scope JSON file (`workspace_id`, `capacity_name`, `budget_usd`, `approved_by`, `lakehouse_display_name`).
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/preflight.py --scope-file <path-to-scope.json>` exits 0.
- [ ] Signed in with an identity that has the minimal permissions in the README (Azure CLI, Visual Studio Code or a managed identity); no secret on the command line.

Approved-scope run (only after the approval above):

- [ ] `python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/cloud_smoke.py` first, and review the planned operations.
- [ ] `python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/cloud_smoke.py --execute --scope-file <path-to-scope.json>` -> exit 0 or a clear stop message; polling is bounded (`--max-polls`, default 20).
- [ ] Open `temp/fabric-capability-refresh/item4b/created_resources.json` (the state file) and confirm it lists every id created.

Manual checks after the smoke run:

- [ ] The resources created exist in the approved workspace only.
- [ ] Capacity usage in the Capacity Metrics app stays within the approved budget.
- [ ] Cleanup done by recorded id (README cleanup section); nothing deleted by wildcard.

Evidence to attach when it is eventually run: tenant, region, SKU, date, scope file name (not its secrets), outputs, and any deviation from the README expectations.
