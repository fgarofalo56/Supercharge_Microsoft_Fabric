# ⚡ Analytics 02: Spark Runtime 2.0, custom pools, drivers and performance measurement

> **Last Updated**: 2026-12-04 | **Status**: Authoring-phase demo | **Maintainer**: Documentation Team

> **🏠 [Home](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/README.md)** > **📖 [Tutorials](../../../index.md)** > **[Capability Refresh: Analytics](../index.md)** > **⚡ 02**

<div align="center" markdown>

![Status](https://img.shields.io/badge/Fabric_execution-Not_executed_as_of_2026--12--04-red?style=for-the-badge)
![Rows](https://img.shields.io/badge/Capabilities-21_(9_preview)-blue?style=for-the-badge)
![Local](https://img.shields.io/badge/Local_simulation-pandas_only-lightgrey?style=for-the-badge)

</div>

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Every Fabric step in this walkthrough was written from official documentation and has **not** been run in a Fabric tenant. The scripts marked *local simulation* use pandas to model documented rules; they are **not** Fabric execution and prove nothing about the service. Preview capabilities are labelled and are not presented as production-ready. See [TEST_PLAN.md](TEST_PLAN.md) for the evidence plan.

---

## 🎯 Business use case

A synthetic energy-grid operator reads 500 meter readings (with a JSON payload column) and runs 40 mixed jobs. The platform team wants to know which Spark compute options to adopt (Runtime 2.0, native execution engine, custom and live pools, environments, high concurrency) and how to measure them honestly. This demo ships a measurement harness and refuses to print a speed-up ratio unless the runs are measured and comparable. No acceleration claim is made anywhere.

Use-case pages for the capabilities in this group:

- [`docs/use-cases/energy-grid-analytics.md`](../../../../use-cases/energy-grid-analytics.md)
- [`docs/use-cases/financial-fraud-detection.md`](../../../../use-cases/financial-fraud-detection.md)
- [`docs/use-cases/manufacturing-predictive-maintenance.md`](../../../../use-cases/manufacturing-predictive-maintenance.md)
- [`docs/use-cases/retail-demand-forecasting.md`](../../../../use-cases/retail-demand-forecasting.md)
- [`docs/use-cases/telecom-churn-network.md`](../../../../use-cases/telecom-churn-network.md)
- [`docs/use-cases/weather-climate-analytics.md`](../../../../use-cases/weather-climate-analytics.md)

Feature pages:

- [`docs/features/spark-compute-and-drivers.md`](../../../../features/spark-compute-and-drivers.md)
- [`docs/features/spark-environments-job-definitions.md`](../../../../features/spark-environments-job-definitions.md)
- [`docs/features/spark-job-definitions-deep-dive.md`](../../../../features/spark-job-definitions-deep-dive.md)
- [`docs/features/notebook-resources-environments.md`](../../../../features/notebook-resources-environments.md)

## 📋 Prerequisites

| Item | Requirement |
|---|---|
| Region | Any Fabric region where the capability is offered; confirm per row in the linked official article. |
| License / SKU | Fabric F SKU (F2 or larger) or a trial capacity. No Power BI Pro license is needed for the Spark and lakehouse steps. |
| Tenant / capacity settings | A capacity admin must enable **Customized workspace pools** in Spark Compute settings; the pool creator needs workspace Admin. Delegated live pool management (preview) needs the admin to enable delegation. |
| Permissions | Workspace Admin to create a custom pool; Member or Contributor for notebooks and environments. |
| Capacity | F64 gives 128 Spark vCores (384 with the 3x burst). The demo pool is 2 Small nodes (8 vCores, 4 CU). Custom Spark pools cost capacity only while busy; live pools hold hydrated capacity, so keep them off outside the timed window. |
| Local tooling | Python 3.11.5 or later with `pandas` (project dependencies). `azure-identity` only for `cloud_smoke.py --execute`. |
| Secrets | None in this repo. Authentication uses your own Entra sign-in; never paste tokens or keys into files or chat. |

## 🧭 Ordered steps

Run every command from the repository root unless a step says otherwise. Replace each `<placeholder>`.

| # | Where | Step | Command / action (working directory) | Expected |
|---|---|---|---|---|
| 1 | Local | Generate inputs (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/generate_sample_inputs.py --out <out-dir>` | Prints `meters: 500, jobs: 40`. |
| 2 | Local | Run the local simulation (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/local_validation.py --inputs <out-dir>` | 13 `PASS` lines then `ALL LOCAL CHECKS PASSED`, exit 0. |
| 3 | Local | Preflight (repo root; no network) | `FABRIC_CUSTOM_POOLS_ENABLED=yes python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/preflight.py --config <config.json>` | `preflight ok` or a list of missing settings (exit 1). |
| 4 | Portal | Upload data | `Lakehouse `<lakehouse-name>` > Files > `cr4a/spark/meter_readings.csv` from `<out-dir>`` | 500 data rows. |
| 5 | Portal | Create the demo pool | `Workspace settings > Data Engineering/Science > Spark settings > New pool `cr4a-demo-pool`, Memory optimized, Small, autoscale 1 to 2, dynamic executors 1 to 1` | Pool listed. Capacity cost starts only when sessions run. |
| 6 | Portal | Run the comparison notebook four times, twice per engine setting | `Import `scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/notebook_source.py`; set `spark.native.enabled` true or false in the environment before the session starts; run in a fresh session each time` | Each run prints a JSON record with `rows_out`; every record has the same `rows_out` (at most 12 feeder groups). |
| 7 | Local | Compare only measured runs | `Put your measured records into a copy of `benchmark_runs.json` (without the `synthetic` key) and call `compare_runs`` | Ratio printed only with 3 or more runs per side and equal `rows_out`; otherwise `None`. |
| 8 | Cloud (optional) | Dry-run the smoke plan (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/cloud_smoke.py` | Lists create and delete of the custom pool plus portal steps; no call. |

## 🧪 Capabilities, availability and verification

Each section lists the availability label (as of 2026-12-04), the restrictions recorded in the coverage matrix, a local check (simulation) where one exists, a portal/Fabric verification, and the expected observation as numbers.

### `analytics-spark-runtime-2-0`

**Fabric Runtime 2.0 (Spark 4.1, Delta 4.2, Python 3.13, Java 21, Scala 2.13)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/runtime-2-0>
- **Restrictions on record:** Default for new workspaces/environments; GA, end of support 2028-08-31; Runtime 1.3 EOSA (support ends 2026-09-30, LTS to 2027-03); SparkR deprecated; Scala artifacts not binary compatible
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** Environment > Runtime 2.0; in a notebook run `spark.version`.
- **Expected observation:** Version string starts with `4.1` (Spark 4.1; Delta 4.2, Python 3.13, Java 21, Scala 2.13 per the matrix). Runtime 1.3 end of support announced 2026-09-30 with LTS to 2027-03. Note: the repo page `docs/best-practices/spark-runtime-migration.md` still calls Runtime 2.0 a preview; that is a known stale statement.

### `analytics-spark-release-channels`

**Fabric runtime release channels (default vs early access)**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/release-channels>
- **Restrictions on record:** Preview. Early access channel does not use Starter Pool (must set spark.fabric.pools.skipStarterPools=true; custom pool only, slower session start); channel is immutable per Spark session; no extra cost; spark.computeConf.runtime.releaseChannel=earlyAccess|default set via environment or session config
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** PREVIEW. Set the early access channel for an environment; it requires `spark.fabric.pools.skipStarterPools=true` and a custom pool.
- **Expected observation:** Session starts on the custom pool (slower start); the channel cannot change inside a running session. No extra charge per the article.

### `analytics-spark-native-execution-engine`

**Native execution engine (Velox/Gluten) for Spark, Parquet/Delta, spark.native.enabled**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/native-execution-engine-overview>
- **Restrictions on record:** Runtime 1.3 and 2.0; operator fallback to JVM; Fabric Spark Advisor shows fallback alerts
- **Local simulation (not Fabric):** `benchmark-comparable-ratio`, `benchmark-refuses-synthetic`, `benchmark-refuses-row-mismatch` (harness arithmetic only)
- **Fabric / portal verification:** Run the comparison notebook with `spark.native.enabled` true and false (3 runs each).
- **Expected observation:** `rows_out` identical in all 6 runs. A ratio is computed only if all 6 runs are measured and comparable; this README does not state one.

### `analytics-spark-nee-udfs-complex-types`

**Native execution engine: Python/Scala UDFs and complex types**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/native-execution-engine-udf-complex-types>
- **Restrictions on record:** feature article path not retrieved
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** In a session with native execution on, run a query using a Python UDF and an array/struct column; open the Spark advisor.
- **Expected observation:** Result equals the result with native execution off; fallback alerts, if any, are listed. The retrieved sources did not give the full restriction list, so check the feature article.

### `analytics-spark-nee-json-acceleration`

**Native execution engine: JSON acceleration**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/fundamentals/whats-new>
- **Restrictions on record:** Preview per whats-new ('Native Execution Engine JSON acceleration (Preview)'). DOC CONFLICT: native-execution-engine-overview Limitations still says NEE 'doesn't accelerate queries against JSON and XML', and runtime-2-0 says 'Vectorized JSON parsing ... planned for future updates'; those articles pre-date the preview post. Treat as preview; verify behavior before demoing
- **Local simulation (not Fabric):** `json-rows-parse`
- **Fabric / portal verification:** PREVIEW, sources conflict. Parse `reading_json` with `from_json` with native execution on and off.
- **Expected observation:** **500** rows parse in both settings with equal results. Another overview article still says JSON is not accelerated, so no acceleration is claimed.

### `analytics-spark-efficient-scaledown`

**Efficient Scaledown for Spark jobs (shuffle to Azure Blob)**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/efficient-scaledown-remote-shuffle-manager>
- **Restrictions on record:** Preview per whats-new (the article itself carries no stage banner). Requires Native Execution Engine and Runtime 1.3+; remote shuffle store must be standard BlockBlobStorage with HNS disabled (no ADLS Gen2); not supported with Azure Private Link; decision layer is per-stage; spark.dynamicAllocation.preventShutdownExecutorWithCache=false can scale down executors holding cache; TPC-DS benchmark 54% less billed compute but longer runtime
- **Local simulation (not Fabric):** `scaledown-prereqs`
- **Fabric / portal verification:** PREVIEW. Configure the remote shuffle store per the article.
- **Expected observation:** Prerequisites hold: native execution on, Runtime 1.3 or later, BlockBlobStorage store with HNS disabled (no ADLS Gen2). The article lists further unsupported cases; read it before enabling.

### `analytics-spark-custom-live-pools`

**Custom live pools (scheduled pre-warmed Spark clusters, notebook sessions)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/custom-live-pools-overview>
- **Restrictions on record:** GA overall per the release tracker (Sept 2026); preview for Runtime 2.0 workloads only (source: https://learn.microsoft.com/fabric/data-engineering/runtime-2-0). The overview carries no stage banner. Notebook sessions only (interactive, scheduled, pipeline-triggered), Spark job definitions not supported; paid capacity only (no trial); starter pools not supported (needs a custom Spark pool); every pool needs a schedule; cannot be managed via environment public APIs or CI/CD; fall-back to on-demand (3-5 min) when all clusters busy
- **Local simulation (not Fabric):** `custom-pool-peak`, `custom-pool-cost-bound`
- **Fabric / portal verification:** Environment > Spark compute > custom live pool schedule with a Full-mode environment (notebook sessions only; Spark job definitions unsupported).
- **Expected observation:** Session start with a hydrated pool is documented as about 5 seconds; record your measured value. Idle hydrated capacity is billed to the capacity, so schedule a short window.

### `analytics-spark-delegated-live-pool-management`

**Delegated custom live pool management (Members configure via environments)**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/custom-live-pools-configure>
- **Restrictions on record:** Preview; admin must enable delegation
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** PREVIEW. Admin enables delegation; a Member configures the live pool through an environment.
- **Expected observation:** Member can edit the pool settings only after delegation is on; without it the option is absent.

### `analytics-spark-resource-profiles`

**Resource profiles (write-heavy, read-heavy Spark, read-heavy Power BI) per environment**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/resource-profiles-overview>
- **Restrictions on record:** Preview per whats-new (overview article carries no stage banner). Profiles readHeavyForPBI (V-Order on), readHeavyForSpark, writeHeavy (default for new workspaces, V-Order off) and custom; set spark.fabric.resourceProfile in an environment or at runtime (runtime wins); *AutoUpdate variants keep values current and do not change pool/node/autoscale settings
- **Local simulation (not Fabric):** `resource-profile-defaults`
- **Fabric / portal verification:** PREVIEW. Environment > Spark properties `spark.fabric.resourceProfile` set to `readHeavyForSpark`.
- **Expected observation:** `spark.conf.get('spark.fabric.resourceProfile')` returns the chosen profile; `writeHeavy` is the default for new workspaces (V-Order off).

### `analytics-spark-environments`

**Environments: libraries, Spark properties, runtime, resources, Git and deployment**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/create-and-use-environment>
- **Restrictions on record:** Environment resources folder not supported by deployment pipelines/public APIs
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** Create environment `<environment-name>`, set Runtime 2.0, publish, attach to the notebook.
- **Expected observation:** Notebook session reports the environment's runtime. The Resources folder is not supported by deployment pipelines or public APIs.

### `analytics-spark-environment-maven-libraries`

**Maven (pom.xml) library support in Environments**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/environment-manage-library>
- **Restrictions on record:** Preview per whats-new Preview table 'Maven support in Fabric Environment (Preview)'; pom.xml import only in Spark 4.0+ and Full publish mode; not supported in workspaces with Outbound Access Protection (upload JARs as custom libraries instead). Article text seen via Learn search chunk, not a full fetch
- **Local simulation (not Fabric):** `maven-pom-gate`
- **Fabric / portal verification:** PREVIEW. Upload `pom.xml` in the environment library page with Spark 4.x and Full publish mode.
- **Expected observation:** `commons-lang3 3.14.0` listed as an installed library. Not supported with outbound access protection (upload JARs instead).

### `analytics-spark-livy-api-high-concurrency`

**Fabric Livy API high-concurrency sessions**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/high-concurrency-livy>
- **Restrictions on record:** GA Sept 2026; isolated REPLs in shared sessions
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** Per the Livy article, start a high-concurrency Livy session from two clients.
- **Expected observation:** Both clients get isolated REPLs in one shared session. Endpoint and request shapes are not scripted here because they were not verified in this pass.

### `analytics-spark-drivers-jdbc-odbc-high-concurrency`

**JDBC and ODBC drivers high concurrency (Spark SQL from Java/Windows/Linux apps)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/fundamentals/whats-new>
- **Restrictions on record:** GA only for high-concurrency mode per what's-new; base ODBC driver is listed Preview (see separate row)
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** Connect a JDBC or ODBC client to the Livy endpoint in high-concurrency mode.
- **Expected observation:** `SELECT COUNT(*)` on a lakehouse table returns the expected count. GA applies to high-concurrency mode only.

### `analytics-spark-driver-adonet`

**Microsoft ADO.NET driver for Fabric Data Engineering (Spark SQL via Livy)**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/spark-adonet-driver>
- **Restrictions on record:** Preview base driver (what's-new), HC mode GA Sept 2026; .NET 8+; Entra ID auth
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** PREVIEW. .NET 8+ client, Entra ID auth, per the driver article.
- **Expected observation:** Same count query as above succeeds. Base driver is preview.

### `analytics-spark-driver-odbc`

**Microsoft ODBC driver for Fabric Data Engineering**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/fundamentals/whats-new>
- **Restrictions on record:** Preview; HC mode GA
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** PREVIEW. Install the Fabric Data Engineering ODBC driver, create a DSN.
- **Expected observation:** Same count query succeeds; the ODBC driver is preview, high concurrency mode is GA.

### `analytics-spark-connector-sql-databases`

**Spark connector for SQL databases (read and bulk write)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/fundamentals/whats-new>
- **Restrictions on record:** feature article path not retrieved
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** Read a small table from a Fabric SQL database and bulk-write it back in a notebook.
- **Expected observation:** Read count equals the SQL table count; written count equals the DataFrame count. The feature article was not retrieved, so the exact option names are not given here.

### `analytics-spark-jobinsight-library`

**JobInsight diagnostics library for completed Spark apps**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/job-insight-library>
- **Restrictions on record:** Preview
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** PREVIEW. In a notebook, use the JobInsight library on a completed run per its article.
- **Expected observation:** The library returns stage and task data for the finished application. API names are not repeated here (not verified).

### `analytics-spark-job-monitoring-concurrency`

**Spark job concurrency and queue monitoring (capacity-level)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/fundamentals/whats-new>
- **Restrictions on record:** feature article path not retrieved
- **Local simulation (not Fabric):** `job-queue-model`
- **Fabric / portal verification:** Monitoring hub / capacity monitoring while running 3 notebooks.
- **Expected observation:** Queued and running counts are visible; with burst 384 vCores the local model queues **26** of the 40 synthetic jobs (arithmetic, not a measurement).

### `analytics-spark-job-definitions`

**Spark job definitions (batch jobs, retries, Git, deployment)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/spark-job-definition>
- **Restrictions on record:** Not supported by custom live pools
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** Create a Spark job definition with retry 2 around a script that exits non-zero.
- **Expected observation:** Run history shows 3 attempts (1 plus 2 retries). Not supported by custom live pools.

### `analytics-spark-notebook-high-concurrency`

**Notebook and pipeline high concurrency mode (shared Spark sessions, spark.highConcurrency.max, session tags)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/high-concurrency-overview>
- **Restrictions on record:** No preview banner on high-concurrency-overview (full fetch) or the two configure articles (search chunks); sharing only within one user, same workspace, same default lakehouse and Spark compute config; default 5 notebooks per session, raise to 2-50 with spark.highConcurrency.max in the environment; pipeline notebooks grouped by session tag (5 per tag); only the initiating notebook is billed; custom pools start up to 36x faster
- **Local simulation (not Fabric):** `hc-session-packing`
- **Fabric / portal verification:** Enable high concurrency in workspace settings; start 6 notebooks with the same session tag, same lakehouse and same compute config.
- **Expected observation:** Default maximum is 5 notebooks per session, so **2** sessions (5 plus 1). Sharing is per user, workspace and default lakehouse.

### `analytics-spark-environment-library-publish-modes`

**Environments: Quick vs Full library publish modes, private feeds (Azure Artifact Feed, JFrog), library management APIs**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/environment-manage-library>
- **Restrictions on record:** Quick mode (about 5 s publish, installs at notebook session start; notebooks only, not Spark job definitions) vs Full mode (3-6 min snapshot, stable for pipelines; pairs with custom live pools); private feeds and custom .jar need Full mode; the 'Allow Code-First Artifacts like Notebooks to access this connection' option is labelled (Preview); search-chunk review only
- **Local simulation (not Fabric):** `maven-pom-gate` (mode gate only)
- **Fabric / portal verification:** Publish the same environment in Quick and then Full mode.
- **Expected observation:** Quick publish takes seconds and installs at session start (notebooks only); Full takes 3 to 6 minutes. Record your measured times; the documented figures are guidance.

## 🛠️ Error recovery

| Symptom | Recovery |
|---|---|
| `New pool` is greyed out | Customized workspace pools is disabled for the capacity; ask the capacity admin or use the starter pool. |
| Session start takes about 3 minutes | Expected for a custom pool without a live pool configuration; a custom live pool with a Full-mode environment is the documented fast path. |
| Native execution falls back | Check the Spark advisor for fallback alerts; fallback is per operator and the result must still match. |
| `rows_out` differs between settings | Stop. The runs are not comparable; fix the cause before recording any timing. |

## 💰 Cost bounds

Upper bound for the demo pool: 2 Small nodes = 8 vCores = 4 CU, so at most 4 CU-hours per busy hour (computed by `local_validation.py`; an estimate, not a bill). Run at most 4 notebook sessions of 10 minutes. Do not enable a live pool unless the approved budget covers its idle hydrated capacity. Cloud smoke budget cap: 50 USD in the scope file.

## 🧹 Cleanup

Delete only `cr4a-demo-pool` (record its pool id when created), the environment `<environment-name>` and the notebook `<notebook-name>`. The cloud smoke script writes the pool id to a ledger and `--execute --cleanup` deletes only that id. Turn off any live pool schedule you created.

## 🔗 Related

- [TEST_PLAN.md](TEST_PLAN.md) | [Bundle index](../index.md) | [`docs/features/spark-compute-and-drivers.md`](../../../../features/spark-compute-and-drivers.md), [`docs/features/spark-environments-job-definitions.md`](../../../../features/spark-environments-job-definitions.md)
- Scripts: `scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/` (preflight, generate_sample_inputs, local_validation, cloud_smoke, notebook_source)
- Matrix: [`docs/validation/fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
