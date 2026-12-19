# Test plan: Operations 10: Recovery windows

!!! warning "Not executed in Fabric (rules read 2026-12-19)"
    Nothing in this plan was executed in Fabric. The local steps run a simulation in plain Python over one fixture file. No cloud smoke test ran, and no result is recorded for one.

> Bundle: [Operations](../index.md) | Walkthrough: [README](README.md) | Rows: 4

This plan keeps three kinds of evidence apart. Only section 1 is automated, and it is a local simulation.

## 1. Local deterministic validation

Local simulation only. Working directory: repository root. Runs offline, makes no network call, needs no Fabric tenant.

```bash
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/generate_sample_inputs.py --out temp/operations-10
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/local_validation.py --inputs temp/operations-10
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/recovery_windows.py
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/preflight.py
python scripts/demos/fabric-capability-refresh/operations/recovery-windows/cloud_smoke.py
```

Expected output and exit codes:

| Command | Expected |
|---|---|
| `generate_sample_inputs.py --out temp/operations-10` | `wrote 2 files (... bytes) to temp/operations-10`; exit 0; identical bytes on every run |
| `local_validation.py --inputs temp/operations-10` | first line `LOCAL SIMULATION - not executed in Fabric (rules read 2026-12-19)`; 4 lines starting `PASS` for the row ids; `PASS  README mentions all 4 row ids`; `PASS  README states the limits, the boundary and the label`; last line `4/4 simulated rows checked, 0 portal-only rows, 0 failure(s)`; exit 0 |
| `recovery_windows.py` | the incident time, "now", a status legend, a table of 37 rows and the rules used; exit 0; identical output on every run |
| `preflight.py` with no `FABRIC*` or `AZURE*` variables | `PREFLIGHT FAILED (nothing was contacted):` and one line per missing variable; exit 2 |
| `cloud_smoke.py` (no flags) | `DRY RUN - not executed in Fabric. No network calls are made.` then the plan; exit 0 |
| `cloud_smoke.py --execute` | `ERROR: --execute requires --scope-file.`; exit 2 |

A failed assertion prints `FAIL <row-id>: <reason>` and exits 1.

The assertions cover these cases, each from the one fixture:

| Group of cases | Asserted result |
|---|---|
| SQL restore point 1 hour inside and outside 1, 7 and 35 days | inside `yes` with `1h 0m left`; outside `no` with `1h 0m ago` |
| SQL restore point before the first log backup | `no` |
| Deleted SQL database | `unknown`, with both article statements in the text |
| Mirror: all three conditions; two of three (three variants); threshold equal; SQL Server 2025 default; SQL Server 2025 enabled | `yes`, `no`, `no`, `no`, `yes` |
| Workspace 1 hour inside and outside 7 and 90 days, and My workspace 30 days | inside `yes`; outside `no` |
| Workspace setting shortened (30 to 7) and lengthened (30 to 60) | `no`; `yes` with 50 days left |
| Item 1 hour inside and outside 3 and 90 days | inside `yes`; outside `no` |
| Item: unsupported type, setting off, Viewer, name conflict by recycle bin and by REST | `no`, `no`, `blocked`, `yes`, `blocked` |
| Exact boundary on every window row | `not documented` |

## 2. Portal manual validation

Fabric portal, approved sandbox, lowest role that can perform each step. Tick each box only after observing the result. Record `observed differently` or `not offered in this tenant` rather than skipping. Detailed steps are in the [README](README.md).

- [ ] P-01 `dm-sqldb-backup-restore`: the restore points in the database settings match the retention setting, and a restore creates a new database in the same workspace without overwriting the original. Outcome: ____ (observed / observed differently / not offered)
- [ ] P-02 `dm-mirror-automatic-reseed`: on a source database, `log_reuse_wait_desc` and log use can be read and compared with the three reseed conditions. Outcome: ____ (observed / observed differently / not offered)
- [ ] P-03 `ops-workspace-retention-recovery`: a deleted workspace shows the status Deleted, and the remaining period matches the current setting minus the days since deletion. Outcome: ____ (observed / observed differently / not offered)
- [ ] P-04 `ops-item-recovery-recycle-bin`: a deleted test item appears in the recycle bin and can be restored; a name conflict renames it in the portal. Outcome: ____ (observed / observed differently / not offered)

Denied-access check (required). Repeat a restore as a user without the needed role:

- [ ] A Viewer cannot recover an item, and a user who is not a tenant admin cannot restore a workspace (expected: the control is missing or the call returns access denied).
- [ ] The denied user did not gain access by any workaround (no permission was granted to make the test pass).

Rollback check.

- [ ] No retention setting was changed, and every database or item created for the test was removed by hand with approval.

## 3. Cloud smoke test

Not executed in Fabric (rules read 2026-12-19). The script has no network call and no mutating step. No result table is filled in for this section.

Prerequisites before anyone runs the read-only T-SQL it lists:

- Written approval (who, when, ticket), because the checks read a source database.
- `python scripts/demos/fabric-capability-refresh/operations/recovery-windows/preflight.py` exits 0.

Procedure: run `cloud_smoke.py`, then run the two listed T-SQL statements by hand in a sandbox. There is no mutating step; `--execute` refuses.

Result table (fill in when someone with approval executes it):

| Date | Executor | Scope ref | Outcome | Notes |
|---|---|---|---|---|
| (not executed) | | | | |
