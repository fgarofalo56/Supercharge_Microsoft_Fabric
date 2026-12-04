# Test plan: Analytics 04 Materialized lake views: SQL/PySpark authoring and optimal refresh

> **Not executed in Fabric (as of 2026-12-04).** Sections 1 is run locally; sections 2 and 3 are plans.

## 1. Local deterministic validation (simulation, no Fabric)

Run from the repository root. Output is deterministic (seeded).

```bash
python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/generate_sample_inputs.py --out <out-dir>
python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/local_validation.py --inputs <out-dir>
```

Expected output of the first command:

```text
wrote initial=1000 changes=180 to <out-dir>
```

Expected output of the second command (exit code 0):

```text
LOCAL SIMULATION (not executed in Fabric)
PASS initial-view-rows: 980 rows (20 negative amounts dropped)
PASS incremental-equals-full-insert: mode=incremental touched=100 rows=1080 full_rows=1080
PASS incremental-equals-full-update: mode=incremental touched=50 rows=981 full_rows=981
PASS incremental-equals-full-delete: mode=incremental touched=30 rows=951 full_rows=951
PASS incremental-equals-full-mixed: mode=incremental touched=180 rows=1052 full_rows=1052
PASS incremental-touches-less: 180 change rows vs 1000 source rows
PASS schema-change-falls-back-to-full: mode=full touched=1070
PASS refresh-hint-key-unique: duplicate_keys=0 null_keys=0
PASS duplicate-key-detected: duplicate_keys=3 (3 injected)
PASS constraint-drop: dropped=20
PASS constraint-fail: constraint violated by 20 rows
PASS pyspark-authoring-full-only: requested optimal -> full
PASS refreshMlv-args: 'incremental' rejected; optimal/full accepted
ALL LOCAL CHECKS PASSED
```

Negative checks:

```bash
python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/preflight.py          # no config -> exit 1
python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/cloud_smoke.py        # dry run -> exit 0, no network
```

Expected preflight output (exit code 1):

```text
PREFLIGHT FAILED (no network calls were made):
  - missing FABRIC_WORKSPACE_ID
  - missing FABRIC_CAPACITY_SKU
  - missing FABRIC_REGION
  - missing FABRIC_DEMO_CONFIRMED
```

## 2. Portal manual validation checklist

Tick each box only after observing the stated number in a test workspace; record the date, tenant region and runtime.

- [ ] Workspace is on an F SKU or trial capacity in an approved, non-production workspace.
- [ ] `analytics-spark-materialized-lake-views-core` (GA): GA (SQL authoring). Run notebook cells 1 to 4; open Manage materialized lake views > Lineage. Expect: Initial MLV **980** rows (1,000 minus 20 invalid). After the mixed batch the MLV has **1,052** rows, equal to the recompute `SELECT ... WHERE amount >= 0` on the source. Incremental refresh needs CDF on all sources. The repo page `docs/features/materialized-lake-views.md` is stale (Preview label, watermark policy); this walkthrough follows the official article.
- [ ] `analytics-spark-mlv-optimal-refresh-updates-deletes` (Public preview): PREVIEW. Notebook cell 2 creates the view with `REFRESH_HINT pk UNIQUE (txn_id)`; cell 3 applies updates and deletes. Expect: Locally: the update cycle touches **50** rows and the delete cycle **30**, and each gives the same result as a full recompute; a duplicated key set is detected (3 injected); a source schema change forces a full refresh. In Fabric the same final count (1,052, 0 duplicates) is asserted. Needs CDF on sources and the dv auto-create setting.
- [ ] `analytics-spark-mlv-refresh-activity-event-driven` (Public preview): PREVIEW. Add a Refresh materialized lake view activity to a pipeline; add an event-driven trigger. Expect: Pipeline run succeeds and the MLV run details show the trigger source. Not scripted: no verified API in this pass.
- [ ] `analytics-spark-mlv-analytics-insights` (GA): Open the lakehouse MLV analytics and insights view after 3 refreshes. Expect: Refresh trend lists **3** runs with durations; recommendations panel renders. The existing feature page predates this capability.
- [ ] `analytics-spark-mlv-data-quality` (GA): Create the view with `CONSTRAINT amount_nonneg CHECK (amount >= 0) ON MISMATCH DROP`; repeat with `FAIL` on a copy. Expect: DROP mode keeps 980 of 1,000 rows (20 dropped); FAIL mode errors on the 20 violating rows. Deequ-based column checks are not exercised: their stage is not stated in the retrieved text.
- [ ] `analytics-spark-mlv-pyspark-authoring-notebookutils` (Public preview): PREVIEW. In a Spark 4.1 notebook call `notebookutils.lakehouse.refreshMlv('cage_txn_mlv', 'optimal')`, then with an unknown name. Expect: Call returns an operation handle and a run-details link; unknown name raises `MLV_SELECTED_NOT_FOUND`. Modes are `optimal` or `full` only. PySpark-authored MLVs always refresh fully. Use lineage and scheduled refresh for production.

## 3. Cloud smoke test (not executed in Fabric)

**Status: not executed in Fabric.** Do not run without all of the following.

Prerequisites:

- An approved workspace id, capacity id, approver and expiry date written to a scope file, with `approved_budget_usd` within the script's cap.
- `azure-identity` installed and an Entra identity with the workspace role the relevant REST docs require (see the doc URLs printed by the dry run).
- `python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/preflight.py --config <config.json>` exits 0.

Scope file shape (`<scope-file>`):

```json
{
  "workspace_id": "<workspace-guid>",
  "capacity_id": "<capacity-guid>",
  "approved_budget_usd": 10,
  "approved_by": "<approver>",
  "expires_on": "<YYYY-MM-DD>",
  "notebook_id": "<optional-imported-notebook-guid>"
}
```

Commands:

```bash
python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/cloud_smoke.py                                   # dry run (default)
python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/cloud_smoke.py --execute --scope-file <scope-file> --ledger <ledger-file>
python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/cloud_smoke.py --execute --cleanup --scope-file <scope-file> --ledger <ledger-file>
```

Manual checks after an executed run:

- [ ] The ledger lists only ids created by this run; each id exists in the portal before cleanup.
- [ ] Polling stayed within the script's bounds and the notebook job (if used) reported `Completed`.
- [ ] After `--cleanup` the listed ids no longer exist and no other item was removed.
- [ ] Portal row checks from section 2 were completed for the capabilities you claim.
