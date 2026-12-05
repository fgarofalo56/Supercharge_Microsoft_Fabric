# 🏞️ Analytics 01: Lakehouse schemas, shortcut transformations, delegation and maintenance

> **Last Updated**: 2026-12-04 | **Status**: Authoring-phase demo | **Maintainer**: Documentation Team

> **🏠 [Home](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/README.md)** > **📖 [Tutorials](../../../index.md)** > **[Capability Refresh: Analytics](../index.md)** > **🏞️ 01**

<div align="center" markdown>

![Status](https://img.shields.io/badge/Fabric_execution-Not_executed_as_of_2026--12--04-red?style=for-the-badge)
![Rows](https://img.shields.io/badge/Capabilities-14_(4_preview)-blue?style=for-the-badge)
![Local](https://img.shields.io/badge/Local_simulation-pandas_only-lightgrey?style=for-the-badge)

</div>

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Every Fabric step in this walkthrough was written from official documentation and has **not** been run in a Fabric tenant. The scripts marked *local simulation* use pandas to model documented rules; they are **not** Fabric execution and prove nothing about the service. Preview capabilities are labelled and are not presented as production-ready. See [TEST_PLAN.md](TEST_PLAN.md) for the evidence plan.

---

## 🎯 Business use case

A synthetic casino floor lands slot telemetry as three daily CSV files (1,200 rows), nested JSON events, a spreadsheet export and free-text maintenance notes. The data team wants schema-qualified tables (`floor.slot_events`), no-code shortcut transformations into Delta, and housekeeping (OPTIMIZE, liquid clustering, deletion vectors) without breaking downstream queries. Everything is synthetic: slot ids like `SLOT-0007`, no patron data.

Use-case pages for the capabilities in this group:

- [`docs/use-cases/agricultural-analytics.md`](../../../../use-cases/agricultural-analytics.md)
- [`docs/use-cases/commercial-healthcare-operations.md`](../../../../use-cases/commercial-healthcare-operations.md)
- [`docs/use-cases/energy-grid-analytics.md`](../../../../use-cases/energy-grid-analytics.md)
- [`docs/use-cases/financial-fraud-detection.md`](../../../../use-cases/financial-fraud-detection.md)
- [`docs/use-cases/insurance-claims-analytics.md`](../../../../use-cases/insurance-claims-analytics.md)
- [`docs/use-cases/manufacturing-predictive-maintenance.md`](../../../../use-cases/manufacturing-predictive-maintenance.md)
- [`docs/use-cases/retail-demand-forecasting.md`](../../../../use-cases/retail-demand-forecasting.md)
- [`docs/use-cases/small-business-lending-analytics.md`](../../../../use-cases/small-business-lending-analytics.md)

Feature pages:

- [`docs/features/lakehouse-schemas-transformations-maintenance.md`](../../../../features/lakehouse-schemas-transformations-maintenance.md)
- [`docs/features/onelake-shortcuts-s3-gcs-dataverse.md`](../../../../features/onelake-shortcuts-s3-gcs-dataverse.md)
- [`docs/features/spark-environments-job-definitions.md`](../../../../features/spark-environments-job-definitions.md)

## 📋 Prerequisites

| Item | Requirement |
|---|---|
| Region | Any Fabric region where the capability is offered; confirm per row in the linked official article. AI shortcut transformations follow the Azure Language region list. |
| License / SKU | Fabric F SKU (F2 or larger) or a trial capacity. No Power BI Pro license is needed for the Spark and lakehouse steps. |
| Tenant settings | Users can create Fabric items; OneLake shortcuts allowed; for delegated cross-tenant shortcuts the admin controls in the OneLake shortcut security article; AI transformations need the Azure Language-backed AI setting enabled for the tenant (see the AI transformations article). |
| Permissions | Workspace Contributor or higher to create a lakehouse, schemas, shortcuts and run notebooks. Admin is only needed for tenant settings. Delegated shortcuts additionally need access to the shortcut target. |
| Capacity | Small: this demo runs on an F2 for the file sizes used. Spark sessions use the starter pool; no custom pool is created. |
| Local tooling | Python 3.10 or 3.11 with `pandas` (project dependencies). `azure-identity` only for `cloud_smoke.py --execute`. |
| Secrets | None in this repo. Authentication uses your own Entra sign-in; never paste tokens or keys into files or chat. |

## 🧭 Ordered steps

Run every command from the repository root unless a step says otherwise. Replace each `<placeholder>`.

| # | Where | Step | Command / action (working directory) | Expected |
|---|---|---|---|---|
| 1 | Local | Generate inputs (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/generate_sample_inputs.py --out <out-dir>` | Prints `csv_rows: 1200, json_events: 50, sheets: 27`. |
| 2 | Local | Run the local simulation (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/local_validation.py --inputs <out-dir>` | 15 `PASS` lines then `ALL LOCAL CHECKS PASSED`, exit 0. This is a pandas model, not Fabric. |
| 3 | Local | Preflight (repo root; no network) | `python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/preflight.py --config <config.json>` | `preflight ok` and exit 0, or one line per missing setting and exit 1. |
| 4 | Portal | Create the lakehouse | `Workspace `<workspace-name>` > New item > Lakehouse `<lakehouse-name>` with **Lakehouse schemas** checked` | Explorer shows `dbo` under Tables. |
| 5 | Portal | Upload inputs | `Lakehouse > Files > upload `<out-dir>/csv/slots_day1.csv`, `slots_day2.csv`, `slots_day3.csv` to `cr4a/lakehouse/csv/`; put `zz_bad_schema.csv` in `cr4a/lakehouse/csv_bad/`` | Three files, 400 rows each. |
| 6 | Portal | Import and run the notebook | `Import `scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/notebook_source.py`, attach `<lakehouse-name>`, Run all` | All asserts pass; no exception. |
| 7 | Portal | Row sections below | `Follow each row's portal verification` | Counts match the numbers listed per row. |
| 8 | Cloud (optional) | Dry-run the smoke plan (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/cloud_smoke.py` | Prints planned REST operations; makes no call. |

## 🧪 Capabilities, availability and verification

Each section lists the availability label (as of 2026-12-04), the restrictions recorded in the coverage matrix, a local check (simulation) where one exists, a portal/Fabric verification, and the expected observation as numbers.

### `analytics-lakehouse-schemas`

**Lakehouse schemas (schema-enabled lakehouse, four-part names, schema shortcuts)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/lakehouse-schemas>
- **Restrictions on record:** Schemas on by default in portal, off by default via REST (enableSchemas); no in-place migration of existing lakehouses; schema-enabled lakehouse cannot be workspace-shared directly
- **Local simulation (not Fabric):** `schemas-four-part-name`, `schemas-explicit-schema`
- **Fabric / portal verification:** Create the lakehouse with schemas checked; in Explorer add schema `floor`; run notebook section 1.
- **Expected observation:** `dbo` present and not renameable; `floor.slot_events` has **1,200** rows. A REST create without `enableSchemas: true` yields a lakehouse without schemas. A schema-enabled lakehouse cannot be shared directly at workspace level (use shortcuts).

### `analytics-lakehouse-table-shortcut-structured-transformations`

**Shortcut transformations: CSV, Parquet, JSON to Delta (table shortcut)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/onelake/shortcuts/transformations>
- **Restrictions on record:** Lakehouse items only; polls every 2 minutes; identical schemas required; no MERGE/DELETE on target; JSON flattened 5 levels
- **Local simulation (not Fabric):** `shortcut-csv-rows`, `shortcut-csv-schema-mismatch`, `shortcut-json-flatten-depth`
- **Fabric / portal verification:** Tables > New shortcut transformation over `cr4a/lakehouse/csv/` (CSV to Delta). Do not point it at `csv_bad/`.
- **Expected observation:** Target Delta table reaches **1,200** rows within a few polling cycles (about 2 minutes each). Files must share one schema; MERGE/DELETE on the target are not allowed. JSON is flattened to 5 levels (the local model shows 1 serialized deep value per event).

### `analytics-lakehouse-shortcut-transformations-excel`

**Shortcut transformations: Excel (.xlsx/.xls) to Delta, table and schema shortcut**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/onelake/shortcuts/transformations>
- **Restrictions on record:** Preview; reads from A1; no skip-rows; leading zeros lost; sensitivity-labelled workbooks unsupported; >25 sheets skipped; schema shortcut needs schema-enabled lakehouse
- **Local simulation (not Fabric):** none (portal-only; no honest local model); `excel-sheet-limit` and `excel-leading-zero-lost` model the documented limits only
- **Fabric / portal verification:** PREVIEW. Create a small workbook with a text cell `007`; add an Excel shortcut transformation.
- **Expected observation:** Leading zero is lost (`7`); sheets beyond 25 are skipped; read starts at A1; sensitivity-labelled workbooks are unsupported. Record what you observe; this is preview behaviour.

### `analytics-lakehouse-shortcut-transformations-ai`

**Shortcut transformations: AI-powered (summarize, translate, sentiment, PII, entities) on .txt**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/onelake/shortcuts/transformations-ai>
- **Restrictions on record:** Preview; .txt only; region list follows Azure Language in Foundry Tools; subfolder option cannot be disabled once enabled
- **Local simulation (not Fabric):** `ai-transform-txt-only` (rule-based file filter, NOT the AI service)
- **Fabric / portal verification:** PREVIEW. Upload the 5 `note_*.txt` files; add an AI transformation (for example summarize) on that folder.
- **Expected observation:** Exactly **5** files processed; `note_ignored.csv` is not (`.txt` only). The subfolder option cannot be disabled once enabled. Region follows the Azure Language list. AI output text is not asserted (non-deterministic).

### `analytics-lakehouse-delegated-onelake-shortcuts`

**Delegated OneLake shortcuts (org account / service principal / workspace identity, cross-tenant)**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/onelake/onelake-shortcut-security>
- **Restrictions on record:** Preview per whats-new. Same-tenant OneLake shortcuts are passthrough by default and delegated only if chosen at creation (switching needs delete and recreate); cross-tenant OneLake shortcuts are delegated-only (organizational account or service principal in the producer tenant, producer grants Viewer plus a OneLake security Read role); consumer sees the intersection of consumer and delegated-identity security; RLS only on the producer side, CLS on both
- **Local simulation (not Fabric):** `delegated-shortcut-access`
- **Fabric / portal verification:** PREVIEW. Create a OneLake shortcut choosing delegated authentication; test with a second user who lacks access to the target.
- **Expected observation:** Second user reads through the delegated shortcut and is denied through a passthrough shortcut. Switching mode requires delete and recreate. Cross-tenant shortcuts are delegated-only.

### `analytics-lakehouse-load-to-tables`

**Load to Delta tables (lakehouse visual load of CSV/Parquet files)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/load-to-tables>
- **Restrictions on record:** none observed
- **Local simulation (not Fabric):** `load-to-tables-rowcount`
- **Fabric / portal verification:** Files > `cr4a/lakehouse/csv/slots_day1.csv` > Load to tables > new table `slots_day1`.
- **Expected observation:** Table `slots_day1` shows **400** rows.

### `analytics-lakehouse-explorer-query-explorer`

**Lakehouse Query Explorer (Spark SQL in Lakehouse explorer)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/lakehouse-query-explorer>
- **Restrictions on record:** GA per whats-new July 2026 (article carries no stage banner). Spark SQL only (no PySpark/Scala/R), supports SELECT/DML/DDL on the lakehouse Livy endpoint; queries and tabs are not persisted, no query history, no materialized lake view creation, no scheduling
- **Local simulation (not Fabric):** `query-explorer-aggregate`
- **Fabric / portal verification:** Open Query Explorer and run `SELECT zone, ROUND(SUM(coin_in),2) AS coin_in FROM floor.slot_events GROUP BY zone`.
- **Expected observation:** **4** rows (`bar-top`, `high-limit`, `non-smoking`, `penny`). Spark SQL only; the query tab is not persisted and there is no history.

### `analytics-lakehouse-maintenance-activity`

**Lakehouse maintenance pipeline activity (OPTIMIZE / VACUUM)**

- **Availability:** Unconfirmed
- **Official:** <https://learn.microsoft.com/fabric/data-factory/lakehouse-maintenance-activity>
- **Restrictions on record:** Stage unconfirmed (2026-12-05): the release tracker (Sept 2026) says GA and the activity article has no banner, but data-engineering/lakehouse-table-maintenance still says "Lakehouse Maintenance activity (Preview)" (source: https://learn.microsoft.com/fabric/data-factory/lakehouse-maintenance-activity). Known issues in the article: does not support lakehouses with schemas enabled yet; does not support workspaces with Private Link enabled; runs synchronously. DOC CONFLICT: data-engineering/lakehouse-table-maintenance still calls it 'Lakehouse Maintenance activity (Preview)' in three places
- **Local simulation (not Fabric):** `maintenance-compaction` (file-count model only)
- **Fabric / portal verification:** In a pipeline add the Lakehouse maintenance activity against the non-schema lakehouse `<maintenance-lakehouse-name>` (OPTIMIZE then VACUUM).
- **Expected observation:** Activity succeeds synchronously and the row count is unchanged. The article lists unsupported cases (schema-enabled lakehouses, Private Link); a conflicting data-engineering article exists, so record the version you tested.

### `analytics-lakehouse-delta-table-optimization-vorder`

**Delta table maintenance: OPTIMIZE, V-Order, optimize write, auto compaction, deletion vectors**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/delta-optimization-and-v-order>
- **Restrictions on record:** V-Order and Optimize Write off by default for workspaces created after April 2025 on Runtime 1.3; Runtime 2.0 Optimize Write UNSET; deletion vectors default in Runtime 2.0 (kernel guide)
- **Local simulation (not Fabric):** `maintenance-compaction`
- **Fabric / portal verification:** Spark: `OPTIMIZE floor.slot_events` then `DESCRIBE DETAIL floor.slot_events`.
- **Expected observation:** Row count stays **1,200**; `numFiles` after is less than or equal to before. V-Order and Optimize Write are off by default for workspaces created after April 2025 on Runtime 1.3; record the session defaults you see.

### `analytics-lakehouse-delta-column-mapping`

**Delta column mapping (name/id) for rename and drop column**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/delta-lake-column-mapping>
- **Restrictions on record:** Protocol upgrade irreversible (writer 5, reader 2); id mode only at create
- **Local simulation (not Fabric):** `column-mapping-rename`
- **Fabric / portal verification:** Notebook section 2 (column mapping mode `name`, then rename).
- **Expected observation:** `floor.slot_mapped` keeps **1,200** rows after renaming `coin_in` to `wager_total`. The protocol upgrade (writer 5, reader 2) is irreversible; use a throwaway table.

### `analytics-spark-python-notebooks`

**Python notebooks (pure Python kernel, DuckDB/Polars, delta-rs, T-SQL via notebookutils)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/using-python-experience-on-notebook>
- **Restrictions on record:** No distributed execution; delta-rs/DuckDB/Polars cannot write deletion vectors; Python kernel lifecycle separate from Spark runtime; GA/preview label for kernel feature not stated in retrieved text
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** New Python notebook (pure Python kernel); read `floor.slot_events` with DuckDB, Polars or delta-rs.
- **Expected observation:** Count is **1,200**; no Spark session is started. Those engines cannot write deletion vectors. The GA/preview label of the kernel feature is not stated in the retrieved text, so treat the label as unconfirmed.

### `analytics-spark-connection-in-notebook`

**Fabric Connection inside notebook (create/manage data source connections)**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/fabric-connection-with-notebook>
- **Restrictions on record:** Preview
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** PREVIEW. Per the article, create a Fabric Connection from the notebook and list it.
- **Expected observation:** A connection object is created and visible in Manage connections. No data source credentials are put in code or in this repo.

### `analytics-lakehouse-liquid-clustering`

**Liquid clustering for Delta tables (CLUSTER BY, incremental clustering and auto reclustering on Runtime 2.0)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/liquid-clustering>
- **Restrictions on record:** No stage banner (full fetch) and not in whats-new Preview table. Runtime 1.3 (Delta 3.2) full Z-Cube rewrite causes write amplification (avoid auto compaction there); incremental clustering, clusteringQuality() and complex-type keys need Runtime 2.0; incompatible with partitioning and Z-Order; 1-4 columns
- **Local simulation (not Fabric):** `liquid-clustering-skipping-model` (a files-that-may-match model, not a timing)
- **Fabric / portal verification:** Notebook section 2: `CREATE TABLE ... CLUSTER BY (slot_id)` then `OPTIMIZE`; `DESCRIBE DETAIL floor.slot_clustered`.
- **Expected observation:** `clusteringColumns` lists `slot_id`; row count **1,200**. No performance claim is made.

### `analytics-lakehouse-deletion-vectors-adaptive-file-size`

**Delta write-path controls: deletion vectors, adaptive target file size, auto compaction, optimize write, fast optimize**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/delta-lake-deletion-vectors>
- **Restrictions on record:** No stage banners (full fetches of delta-lake-deletion-vectors and tune-file-size). Deletion vectors and adaptive target file size are on by default from Runtime 2.0 (Delta 4.1); deletion vectors need Delta reader v3/writer v7 so older readers fail; OPTIMIZE purges files with >5% rows in deletion vectors; adaptive size scales 128 MB to 1 GB; file-level compaction targets default on in Runtime 2.0
- **Local simulation (not Fabric):** `deletion-vectors`
- **Fabric / portal verification:** Notebook section 2: `DELETE FROM floor.slot_clustered WHERE zone = 'bar-top'`.
- **Expected observation:** Remaining rows = 1,200 minus the number of `bar-top` rows in `floor.slot_events` (asserted in the notebook). On Runtime 2.0 deletion vectors are on by default; Runtime 1.3 needs the table property set.

## 🛠️ Error recovery

| Symptom | Recovery |
|---|---|
| `Lakehouse schemas` box missing or lakehouse created through REST without `enableSchemas` | Create a new schema-enabled lakehouse; there is no in-place migration of an existing lakehouse. |
| Notebook cannot find `Files/cr4a/...` | Check you uploaded to the attached lakehouse and used the exact folder names above. |
| Maintenance activity fails on this lakehouse | The article lists schema-enabled lakehouses and Private Link workspaces as unsupported; run it against a second, non-schema lakehouse. |
| Shortcut transformation target is empty | The service polls on an interval (about 2 minutes per the article); wait up to 5 minutes, then check the shortcut's run status. |

## 💰 Cost bounds

Starter pool sessions only. Keep each notebook session under 30 minutes and stop it afterwards. AI transformations bill the AI service per file; limit to the 5 note files. No custom or live pools are used in this group.

## 🧹 Cleanup

Delete only the objects you created: lakehouse `<lakehouse-name>` (and `<maintenance-lakehouse-name>`), the shortcuts named `cr4a-*`, and the pipeline `<pipeline-name>`. Record their item ids when you create them; never delete by name pattern. The cloud smoke script records created ids in a ledger and `--execute --cleanup` deletes only those.

## 🔗 Related

- [TEST_PLAN.md](TEST_PLAN.md) | [Bundle index](../index.md) | [`docs/features/lakehouse-schemas-transformations-maintenance.md`](../../../../features/lakehouse-schemas-transformations-maintenance.md), [`docs/features/onelake-shortcuts-s3-gcs-dataverse.md`](../../../../features/onelake-shortcuts-s3-gcs-dataverse.md)
- Scripts: `scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/` (preflight, generate_sample_inputs, local_validation, cloud_smoke, notebook_source)
- Matrix: [`docs/validation/fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
