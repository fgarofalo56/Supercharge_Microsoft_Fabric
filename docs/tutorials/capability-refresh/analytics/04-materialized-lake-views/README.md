# 🏔️ Analytics 04: Materialized lake views: SQL/PySpark authoring and optimal refresh

> **Last Updated**: 2026-12-04 | **Status**: Authoring-phase demo | **Maintainer**: Documentation Team

> **🏠 [Home](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/README.md)** > **📖 [Tutorials](../../../index.md)** > **[Capability Refresh: Analytics](../index.md)** > **🏔️ 04**

<div align="center" markdown>

![Status](https://img.shields.io/badge/Fabric_execution-Not_executed_as_of_2026--12--04-red?style=for-the-badge)
![Rows](https://img.shields.io/badge/Capabilities-6_(3_preview)-blue?style=for-the-badge)
![Local](https://img.shields.io/badge/Local_simulation-pandas_only-lightgrey?style=for-the-badge)

</div>

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Every Fabric step in this walkthrough was written from official documentation and has **not** been run in a Fabric tenant. The scripts marked *local simulation* use pandas to model documented rules; they are **not** Fabric execution and prove nothing about the service. Preview capabilities are labelled and are not presented as production-ready. See [TEST_PLAN.md](TEST_PLAN.md) for the evidence plan.

---

## 🎯 Business use case

A synthetic casino cage ledger (`silver.cage_txn`, 1,000 rows including 20 invalid negative amounts) receives 100 inserts, 50 updates and 30 deletes. A gold materialized lake view keeps valid transactions with a computed fee. The question: does an optimal (incremental) refresh give exactly the same rows as a full recompute, and what happens on a schema change or a bad key? The expected numbers are asserted locally (pandas) and again in the Fabric notebook.

Use-case pages for the capabilities in this group:

- [`docs/use-cases/financial-fraud-detection.md`](../../../../use-cases/financial-fraud-detection.md)

Feature pages:

- [`docs/features/materialized-lake-views.md`](../../../../features/materialized-lake-views.md)

## 📋 Prerequisites

| Item | Requirement |
|---|---|
| Region | Any Fabric region where the capability is offered; confirm per row in the linked official article. |
| License / SKU | Fabric F SKU (F2 or larger) or a trial capacity. No Power BI Pro license is needed for the Spark and lakehouse steps. |
| Tenant settings | Fabric items enabled; lakehouse with **schemas enabled** (required for MLVs); Runtime 2.0 / Spark 4.1 for `notebookutils.lakehouse.refreshMlv`. |
| Permissions | Workspace Contributor or higher on the lakehouse; Delta Change Data Feed must be enabled on every source table you want refreshed incrementally. |
| Capacity | F2 or larger. Refreshes run on Spark and consume capacity; keep sources at the 1,000-row demo size. |
| Local tooling | Python 3.11.5 or later with `pandas` (project dependencies). `azure-identity` only for `cloud_smoke.py --execute`. |
| Secrets | None in this repo. Authentication uses your own Entra sign-in; never paste tokens or keys into files or chat. |

## 🧭 Ordered steps

Run every command from the repository root unless a step says otherwise. Replace each `<placeholder>`.

| # | Where | Step | Command / action (working directory) | Expected |
|---|---|---|---|---|
| 1 | Local | Generate inputs (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/generate_sample_inputs.py --out <out-dir>` | Prints `wrote initial=1000 changes=180`. |
| 2 | Local | Run the local simulation (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/local_validation.py --inputs <out-dir>` | 13 `PASS` lines, including `incremental-equals-full-mixed: mode=incremental touched=180 rows=1052 full_rows=1052`, then `ALL LOCAL CHECKS PASSED`, exit 0. |
| 3 | Local | Preflight (repo root; no network) | `python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/preflight.py --config <config.json>` | `preflight ok` or missing settings (exit 1). |
| 4 | Portal | Create a schema-enabled lakehouse and upload files | `Lakehouse `<lakehouse-name>` > Files > `cr4a/mlv/initial.csv` and `cr4a/mlv/changes.csv` from `<out-dir>`` | Two files; 1,000 and 180 data rows. |
| 5 | Portal | Import and run the notebook | `Import `scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/notebook_source.py`, attach `<lakehouse-name>`, run cells 1 to 3, wait for the refresh run to finish, run cells 4 and 5 as needed` | Initial MLV 980 rows; after refresh 1,052 rows and 0 duplicate keys. |
| 6 | Portal | Row sections below | `Follow each row's verification` | Observations as listed. |
| 7 | Cloud (optional) | Dry-run the smoke plan (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/cloud_smoke.py` | Prints create lakehouse, optional notebook run, delete lakehouse; no call. |

## 🧪 Capabilities, availability and verification

Each section lists the availability label (as of 2026-12-04), the restrictions recorded in the coverage matrix, a local check (simulation) where one exists, a portal/Fabric verification, and the expected observation as numbers.

### `analytics-spark-materialized-lake-views-core`

**Materialized lake views (SQL authoring, dependencies, optimal refresh, lineage)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/overview-materialized-lake-view>
- **Restrictions on record:** GA Sept 2026; schema-enabled lakehouse required; incremental refresh needs Delta CDF on all sources; PySpark authoring is Preview and always full refresh
- **Local simulation (not Fabric):** `initial-view-rows`, `incremental-equals-full-insert`, `incremental-equals-full-update`, `incremental-equals-full-delete`, `incremental-equals-full-mixed`
- **Fabric / portal verification:** GA (SQL authoring). Run notebook cells 1 to 4; open Manage materialized lake views > Lineage.
- **Expected observation:** Initial MLV **980** rows (1,000 minus 20 invalid). After the mixed batch the MLV has **1,052** rows, equal to the recompute `SELECT ... WHERE amount >= 0` on the source. Incremental refresh needs CDF on all sources. The repo page `docs/features/materialized-lake-views.md` is stale (Preview label, watermark policy); this walkthrough follows the official article.

### `analytics-spark-mlv-optimal-refresh-updates-deletes`

**Materialized lake views: optimal refresh for updates/deletes (REFRESH_HINT)**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/optimal-refresh-handling-deletes-updates>
- **Restrictions on record:** Preview; needs CDF on sources and spark.materialized.lake.views.dv.auto.create.enabled=true; uniqueness not validated
- **Local simulation (not Fabric):** `incremental-equals-full-update`, `incremental-equals-full-delete`, `refresh-hint-key-unique`, `duplicate-key-detected`, `schema-change-falls-back-to-full`
- **Fabric / portal verification:** PREVIEW. Notebook cell 2 creates the view with `REFRESH_HINT pk UNIQUE (txn_id)`; cell 3 applies updates and deletes.
- **Expected observation:** Locally: the update cycle touches **50** rows and the delete cycle **30**, and each gives the same result as a full recompute; a duplicated key set is detected (3 injected); a source schema change forces a full refresh. In Fabric the same final count (1,052, 0 duplicates) is asserted. Needs CDF on sources and the dv auto-create setting.

### `analytics-spark-mlv-refresh-activity-event-driven`

**Materialized lake views: refresh activity in pipelines and event-driven refresh**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-factory/refresh-materialized-lake-view-activity>
- **Restrictions on record:** Preview
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** PREVIEW. Add a Refresh materialized lake view activity to a pipeline; add an event-driven trigger.
- **Expected observation:** Pipeline run succeeds and the MLV run details show the trigger source. Not scripted: no verified API in this pass.

### `analytics-spark-mlv-analytics-insights`

**Materialized lake views: analytics and insights (refresh trends, recommendations)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/fundamentals/whats-new>
- **Restrictions on record:** GA
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** Open the lakehouse MLV analytics and insights view after 3 refreshes.
- **Expected observation:** Refresh trend lists **3** runs with durations; recommendations panel renders. The existing feature page predates this capability.

### `analytics-spark-mlv-data-quality`

**Materialized lake views: data quality constraints and Deequ column-level checks**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/data-quality>
- **Restrictions on record:** Constraint syntax (CHECK ... ON MISMATCH DROP) shown in overview; Deequ suite status not stated in retrieved text
- **Local simulation (not Fabric):** `constraint-drop`, `constraint-fail`
- **Fabric / portal verification:** Create the view with `CONSTRAINT amount_nonneg CHECK (amount >= 0) ON MISMATCH DROP`; repeat with `FAIL` on a copy.
- **Expected observation:** DROP mode keeps 980 of 1,000 rows (20 dropped); FAIL mode errors on the 20 violating rows. Deequ-based column checks are not exercised: their stage is not stated in the retrieved text.

### `analytics-spark-mlv-pyspark-authoring-notebookutils`

**Materialized lake views: PySpark authoring and notebookutils.lakehouse.refreshMlv**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/materialized-lake-views-notebook-utility>
- **Restrictions on record:** Preview; PySpark MLVs full refresh only
- **Local simulation (not Fabric):** `pyspark-authoring-full-only`, `refreshMlv-args`
- **Fabric / portal verification:** PREVIEW. In a Spark 4.1 notebook call `notebookutils.lakehouse.refreshMlv('cage_txn_mlv', 'optimal')`, then with an unknown name.
- **Expected observation:** Call returns an operation handle and a run-details link; unknown name raises `MLV_SELECTED_NOT_FOUND`. Modes are `optimal` or `full` only. PySpark-authored MLVs always refresh fully. Use lineage and scheduled refresh for production.

## 🛠️ Error recovery

| Symptom | Recovery |
|---|---|
| `MLV_SELECTED_NOT_FOUND` | The view name passed to `refreshMlv` does not exist in the attached lakehouse; use the unqualified view name that you created. |
| Refresh does full work instead of incremental | Source schema changed between refreshes, CDF is not enabled on every source, or deletion vectors config is missing (`spark.materialized.lake.views.dv.auto.create.enabled=true`). |
| Duplicate rows after refresh | The `REFRESH_HINT UNIQUE` key is not unique; Fabric does not validate it. Run the duplicate and NULL checks from the article and fix the key. |
| `refreshMlv` returns immediately | It is asynchronous; wait for the run details page before asserting counts. |

## 💰 Cost bounds

Spark sessions only (starter pool); each refresh on 1,000 rows is seconds of capacity. Cap the session at 30 minutes. Cloud smoke budget cap: 25 USD in the scope file.

## 🧹 Cleanup

Drop only the view `gold.cage_txn_mlv` and table `silver.cage_txn` created by the notebook (cell 5), and delete lakehouse `<lakehouse-name>` by its recorded item id. The cloud smoke ledger records the lakehouse id it created; `--execute --cleanup` deletes only that id.

## 🔗 Related

- [TEST_PLAN.md](TEST_PLAN.md) | [Bundle index](../index.md) | [`docs/features/materialized-lake-views.md`](../../../../features/materialized-lake-views.md)
- Scripts: `scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/` (preflight, generate_sample_inputs, local_validation, cloud_smoke, notebook_source)
- Matrix: [`docs/validation/fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
