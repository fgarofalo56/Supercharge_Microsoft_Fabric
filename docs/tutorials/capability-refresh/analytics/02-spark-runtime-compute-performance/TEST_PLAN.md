# Test plan: Analytics 02 Spark Runtime 2.0, custom pools, drivers and performance measurement

> **Not executed in Fabric (as of 2026-12-04).** Sections 1 is run locally; sections 2 and 3 are plans.

## 1. Local deterministic validation (simulation, no Fabric)

Run from the repository root. Output is deterministic (seeded).

```bash
python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/generate_sample_inputs.py --out <out-dir>
python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/local_validation.py --inputs <out-dir>
```

Expected output of the first command:

```text
wrote {'meters': 500, 'jobs': 40} to <out-dir>
```

Expected output of the second command (exit code 0):

```text
LOCAL SIMULATION (not executed in Fabric)
PASS capacity-f64-vcores: base=128 burst=384
PASS custom-pool-peak: peak_vcores=8 (2 Small nodes x 4)
PASS custom-pool-cost-bound: <= 4.0 CU-hours per busy hour (upper bound, not a bill)
PASS pool-node-limit: 201 nodes rejected (limit 200)
PASS hc-session-packing: 12 notebooks / 5 per session = 3 sessions
PASS resource-profile-defaults: writeHeavy default; V-Order off
PASS scaledown-prereqs: valid=0 problems, invalid=3 problems
PASS maven-pom-gate: ok on 4.1/Full; 3 problems on 3.5/Quick/OAP
PASS benchmark-refuses-synthetic: synthetic runs -> no ratio
PASS benchmark-comparable-ratio: 3+3 comparable runs -> ratio 2.0 (harness arithmetic only)
PASS benchmark-refuses-row-mismatch: row counts differ -> no ratio
PASS job-queue-model: jobs=40 running_at_t0=14 queued=26 (burst=384 vCores)
PASS json-rows-parse: 500 JSON payloads parse (engine-independent result a NEE run must match)
ALL LOCAL CHECKS PASSED
```

Negative checks:

```bash
python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/preflight.py          # no config -> exit 1
python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/cloud_smoke.py        # dry run -> exit 0, no network
```

Expected preflight output (exit code 1):

```text
PREFLIGHT FAILED (no network calls were made):
  - missing FABRIC_WORKSPACE_ID
  - missing FABRIC_CAPACITY_SKU
  - missing FABRIC_REGION
  - missing FABRIC_DEMO_CONFIRMED
  - missing FABRIC_CUSTOM_POOLS_ENABLED
```

## 2. Portal manual validation checklist

Tick each box only after observing the stated number in a test workspace; record the date, tenant region and runtime.

- [ ] Workspace is on an F SKU or trial capacity in an approved, non-production workspace.
- [ ] `analytics-spark-runtime-2-0` (GA): Environment > Runtime 2.0; in a notebook run `spark.version`. Expect: Version string starts with `4.1` (Spark 4.1; Delta 4.2, Python 3.13, Java 21, Scala 2.13 per the matrix). Runtime 1.3 end of support announced 2026-09-30 with LTS to 2027-03. Note: the repo page `docs/best-practices/spark-runtime-migration.md` still calls Runtime 2.0 a preview; that is a known stale statement.
- [ ] `analytics-spark-release-channels` (Public preview): PREVIEW. Set the early access channel for an environment; it requires `spark.fabric.pools.skipStarterPools=true` and a custom pool. Expect: Session starts on the custom pool (slower start); the channel cannot change inside a running session. No extra charge per the article.
- [ ] `analytics-spark-native-execution-engine` (GA): Run the comparison notebook with `spark.native.enabled` true and false (3 runs each). Expect: `rows_out` identical in all 6 runs. A ratio is computed only if all 6 runs are measured and comparable; this README does not state one.
- [ ] `analytics-spark-nee-udfs-complex-types` (GA): In a session with native execution on, run a query using a Python UDF and an array/struct column; open the Spark advisor. Expect: Result equals the result with native execution off; fallback alerts, if any, are listed. The retrieved sources did not give the full restriction list, so check the feature article.
- [ ] `analytics-spark-nee-json-acceleration` (Public preview): PREVIEW, sources conflict. Parse `reading_json` with `from_json` with native execution on and off. Expect: **500** rows parse in both settings with equal results. Another overview article still says JSON is not accelerated, so no acceleration is claimed.
- [ ] `analytics-spark-efficient-scaledown` (Public preview): PREVIEW. Configure the remote shuffle store per the article. Expect: Prerequisites hold: native execution on, Runtime 1.3 or later, BlockBlobStorage store with HNS disabled (no ADLS Gen2). The article lists further unsupported cases; read it before enabling.
- [ ] `analytics-spark-custom-live-pools` (GA; preview on Runtime 2.0 workloads): Environment > Spark compute > custom live pool schedule with a Full-mode environment (notebook sessions only; Spark job definitions unsupported). Expect: Session start with a hydrated pool is documented as about 5 seconds; record your measured value. Idle hydrated capacity is billed to the capacity, so schedule a short window.
- [ ] `analytics-spark-delegated-live-pool-management` (Public preview): PREVIEW. Admin enables delegation; a Member configures the live pool through an environment. Expect: Member can edit the pool settings only after delegation is on; without it the option is absent.
- [ ] `analytics-spark-resource-profiles` (Public preview): PREVIEW. Environment > Spark properties `spark.fabric.resourceProfile` set to `readHeavyForSpark`. Expect: `spark.conf.get('spark.fabric.resourceProfile')` returns the chosen profile; `writeHeavy` is the default for new workspaces (V-Order off).
- [ ] `analytics-spark-environments` (GA): Create environment `<environment-name>`, set Runtime 2.0, publish, attach to the notebook. Expect: Notebook session reports the environment's runtime. The Resources folder is not supported by deployment pipelines or public APIs.
- [ ] `analytics-spark-environment-maven-libraries` (Public preview): PREVIEW. Upload `pom.xml` in the environment library page with Spark 4.x and Full publish mode. Expect: `commons-lang3 3.14.0` listed as an installed library. Not supported with outbound access protection (upload JARs instead).
- [ ] `analytics-spark-livy-api-high-concurrency` (GA): Per the Livy article, start a high-concurrency Livy session from two clients. Expect: Both clients get isolated REPLs in one shared session. Endpoint and request shapes are not scripted here because they were not verified in this pass.
- [ ] `analytics-spark-drivers-jdbc-odbc-high-concurrency` (GA): Connect a JDBC or ODBC client to the Livy endpoint in high-concurrency mode. Expect: `SELECT COUNT(*)` on a lakehouse table returns the expected count. GA applies to high-concurrency mode only.
- [ ] `analytics-spark-driver-adonet` (Public preview): PREVIEW. .NET 8+ client, Entra ID auth, per the driver article. Expect: Same count query as above succeeds. Base driver is preview.
- [ ] `analytics-spark-driver-odbc` (Public preview): PREVIEW. Install the Fabric Data Engineering ODBC driver, create a DSN. Expect: Same count query succeeds; the ODBC driver is preview, high concurrency mode is GA.
- [ ] `analytics-spark-connector-sql-databases` (GA): Read a small table from a Fabric SQL database and bulk-write it back in a notebook. Expect: Read count equals the SQL table count; written count equals the DataFrame count. The feature article was not retrieved, so the exact option names are not given here.
- [ ] `analytics-spark-jobinsight-library` (Public preview): PREVIEW. In a notebook, use the JobInsight library on a completed run per its article. Expect: The library returns stage and task data for the finished application. API names are not repeated here (not verified).
- [ ] `analytics-spark-job-monitoring-concurrency` (GA): Monitoring hub / capacity monitoring while running 3 notebooks. Expect: Queued and running counts are visible; with burst 384 vCores the local model queues **26** of the 40 synthetic jobs (arithmetic, not a measurement).
- [ ] `analytics-spark-job-definitions` (GA): Create a Spark job definition with retry 2 around a script that exits non-zero. Expect: Run history shows 3 attempts (1 plus 2 retries). Not supported by custom live pools.
- [ ] `analytics-spark-notebook-high-concurrency` (GA): Enable high concurrency in workspace settings; start 6 notebooks with the same session tag, same lakehouse and same compute config. Expect: Default maximum is 5 notebooks per session, so **2** sessions (5 plus 1). Sharing is per user, workspace and default lakehouse.
- [ ] `analytics-spark-environment-library-publish-modes` (GA): Publish the same environment in Quick and then Full mode. Expect: Quick publish takes seconds and installs at session start (notebooks only); Full takes 3 to 6 minutes. Record your measured times; the documented figures are guidance.

## 3. Cloud smoke test (not executed in Fabric)

**Status: not executed in Fabric.** Do not run without all of the following.

Prerequisites:

- An approved workspace id, capacity id, approver and expiry date written to a scope file, with `approved_budget_usd` within the script's cap.
- `azure-identity` installed and an Entra identity with the workspace role the relevant REST docs require (see the doc URLs printed by the dry run).
- `python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/preflight.py --config <config.json>` exits 0.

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
python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/cloud_smoke.py                                   # dry run (default)
python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/cloud_smoke.py --execute --scope-file <scope-file> --ledger <ledger-file>
python scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/cloud_smoke.py --execute --cleanup --scope-file <scope-file> --ledger <ledger-file>
```

Manual checks after an executed run:

- [ ] The ledger lists only ids created by this run; each id exists in the portal before cleanup.
- [ ] Polling stayed within the script's bounds and the notebook job (if used) reported `Completed`.
- [ ] After `--cleanup` the listed ids no longer exist and no other item was removed.
- [ ] Portal row checks from section 2 were completed for the capabilities you claim.
