# Test plan: Analytics 01 Lakehouse schemas, shortcut transformations, delegation and maintenance

> **Not executed in Fabric (as of 2026-12-04).** Sections 1 is run locally; sections 2 and 3 are plans.

## 1. Local deterministic validation (simulation, no Fabric)

Run from the repository root. Output is deterministic (seeded).

```bash
python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/generate_sample_inputs.py --out <out-dir>
python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/local_validation.py --inputs <out-dir>
```

Expected output of the first command:

```text
wrote {'csv_rows': 1200, 'json_events': 50, 'sheets': 27} to <out-dir>
```

Expected output of the second command (exit code 0):

```text
LOCAL SIMULATION (not executed in Fabric)
PASS schemas-four-part-name: wsCasino.lhSlots.dbo.slot_events
PASS schemas-explicit-schema: floor schema honoured
PASS shortcut-csv-rows: 1200 rows from 3 identical-schema files
PASS shortcut-csv-schema-mismatch: rejected=['zz_bad_schema.csv']
PASS load-to-tables-rowcount: table rows equal file rows
PASS shortcut-json-flatten-depth: events=50 serialized_deep_values=1
PASS excel-sheet-limit: read_rows=25 skipped_sheets=2
PASS excel-leading-zero-lost: '007' -> 7 (numeric coercion)
PASS ai-transform-txt-only: txt_selected=5 of 6 (rule-based file filter; NOT the AI service)
PASS delegated-shortcut-access: delegated uses the creator identity; passthrough uses the caller
PASS maintenance-compaction: 30 files -> 3 files, rows 1200
PASS deletion-vectors: live_rows=1100 data_files_rewritten=0
PASS column-mapping-rename: rename keeps data
PASS liquid-clustering-skipping-model: files_that_may_match before=12 after=1 of 12 (model, not a timing)
PASS query-explorer-aggregate: zones=4 (Spark SQL GROUP BY equivalent)
ALL LOCAL CHECKS PASSED
```

Negative checks:

```bash
python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/preflight.py          # no config -> exit 1
python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/cloud_smoke.py        # dry run -> exit 0, no network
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
- [ ] `analytics-lakehouse-schemas` (GA): Create the lakehouse with schemas checked; in Explorer add schema `floor`; run notebook section 1. Expect: `dbo` present and not renameable; `floor.slot_events` has **1,200** rows. A REST create without `enableSchemas: true` yields a lakehouse without schemas. A schema-enabled lakehouse cannot be shared directly at workspace level (use shortcuts).
- [ ] `analytics-lakehouse-table-shortcut-structured-transformations` (GA): Tables > New shortcut transformation over `cr4a/lakehouse/csv/` (CSV to Delta). Do not point it at `csv_bad/`. Expect: Target Delta table reaches **1,200** rows within a few polling cycles (about 2 minutes each). Files must share one schema; MERGE/DELETE on the target are not allowed. JSON is flattened to 5 levels (the local model shows 1 serialized deep value per event).
- [ ] `analytics-lakehouse-shortcut-transformations-excel` (Public preview): PREVIEW. Create a small workbook with a text cell `007`; add an Excel shortcut transformation. Expect: Leading zero is lost (`7`); sheets beyond 25 are skipped; read starts at A1; sensitivity-labelled workbooks are unsupported. Record what you observe; this is preview behaviour.
- [ ] `analytics-lakehouse-shortcut-transformations-ai` (Public preview): PREVIEW. Upload the 5 `note_*.txt` files; add an AI transformation (for example summarize) on that folder. Expect: Exactly **5** files processed; `note_ignored.csv` is not (`.txt` only). The subfolder option cannot be disabled once enabled. Region follows the Azure Language list. AI output text is not asserted (non-deterministic).
- [ ] `analytics-lakehouse-delegated-onelake-shortcuts` (Public preview): PREVIEW. Create a OneLake shortcut choosing delegated authentication; test with a second user who lacks access to the target. Expect: Second user reads through the delegated shortcut and is denied through a passthrough shortcut. Switching mode requires delete and recreate. Cross-tenant shortcuts are delegated-only.
- [ ] `analytics-lakehouse-load-to-tables` (GA): Files > `cr4a/lakehouse/csv/slots_day1.csv` > Load to tables > new table `slots_day1`. Expect: Table `slots_day1` shows **400** rows.
- [ ] `analytics-lakehouse-explorer-query-explorer` (GA): Open Query Explorer and run `SELECT zone, ROUND(SUM(coin_in),2) AS coin_in FROM floor.slot_events GROUP BY zone`. Expect: **4** rows (`bar-top`, `high-limit`, `non-smoking`, `penny`). Spark SQL only; the query tab is not persisted and there is no history.
- [ ] `analytics-lakehouse-maintenance-activity` (Unconfirmed): In a pipeline add the Lakehouse maintenance activity against the non-schema lakehouse `<maintenance-lakehouse-name>` (OPTIMIZE then VACUUM). Expect: Activity succeeds synchronously and the row count is unchanged. The article lists unsupported cases (schema-enabled lakehouses, Private Link); a conflicting data-engineering article exists, so record the version you tested.
- [ ] `analytics-lakehouse-delta-table-optimization-vorder` (GA): Spark: `OPTIMIZE floor.slot_events` then `DESCRIBE DETAIL floor.slot_events`. Expect: Row count stays **1,200**; `numFiles` after is less than or equal to before. V-Order and Optimize Write are off by default for workspaces created after April 2025 on Runtime 1.3; record the session defaults you see.
- [ ] `analytics-lakehouse-delta-column-mapping` (GA): Notebook section 2 (column mapping mode `name`, then rename). Expect: `floor.slot_mapped` keeps **1,200** rows after renaming `coin_in` to `wager_total`. The protocol upgrade (writer 5, reader 2) is irreversible; use a throwaway table.
- [ ] `analytics-spark-python-notebooks` (GA): New Python notebook (pure Python kernel); read `floor.slot_events` with DuckDB, Polars or delta-rs. Expect: Count is **1,200**; no Spark session is started. Those engines cannot write deletion vectors. The GA/preview label of the kernel feature is not stated in the retrieved text, so treat the label as unconfirmed.
- [ ] `analytics-spark-connection-in-notebook` (Public preview): PREVIEW. Per the article, create a Fabric Connection from the notebook and list it. Expect: A connection object is created and visible in Manage connections. No data source credentials are put in code or in this repo.
- [ ] `analytics-lakehouse-liquid-clustering` (GA): Notebook section 2: `CREATE TABLE ... CLUSTER BY (slot_id)` then `OPTIMIZE`; `DESCRIBE DETAIL floor.slot_clustered`. Expect: `clusteringColumns` lists `slot_id`; row count **1,200**. No performance claim is made.
- [ ] `analytics-lakehouse-deletion-vectors-adaptive-file-size` (GA): Notebook section 2: `DELETE FROM floor.slot_clustered WHERE zone = 'bar-top'`. Expect: Remaining rows = 1,200 minus the number of `bar-top` rows in `floor.slot_events` (asserted in the notebook). On Runtime 2.0 deletion vectors are on by default; Runtime 1.3 needs the table property set.

## 3. Cloud smoke test (not executed in Fabric)

**Status: not executed in Fabric.** Do not run without all of the following.

Prerequisites:

- An approved workspace id, capacity id, approver and expiry date written to a scope file, with `approved_budget_usd` within the script's cap.
- `azure-identity` installed and an Entra identity with the workspace role the relevant REST docs require (see the doc URLs printed by the dry run).
- `python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/preflight.py --config <config.json>` exits 0.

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
python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/cloud_smoke.py                                   # dry run (default)
python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/cloud_smoke.py --execute --scope-file <scope-file> --ledger <ledger-file>
python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/cloud_smoke.py --execute --cleanup --scope-file <scope-file> --ledger <ledger-file>
```

Manual checks after an executed run:

- [ ] The ledger lists only ids created by this run; each id exists in the portal before cleanup.
- [ ] Polling stayed within the script's bounds and the notebook job (if used) reported `Completed`.
- [ ] After `--cleanup` the listed ids no longer exist and no other item was removed.
- [ ] Portal row checks from section 2 were completed for the capabilities you claim.
