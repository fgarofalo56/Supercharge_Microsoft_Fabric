# 🧪 Data movement 01 test plan: Copy job: full, watermark and log-based CDC

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

Three kinds of evidence are kept apart on purpose: **(1)** local deterministic validation (a simulation), **(2)** portal manual validation, **(3)** a cloud smoke test that has **not** been executed. A pass in (1) is never a pass in (2) or (3).

---

## 1. Local deterministic validation

Working directory: repository root. `<out-dir>` below is `temp/data-movement-01` (git-ignored scratch). Python 3.10+; no extra packages.

### 1.1 Generate inputs

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/generate_sample_inputs.py --out temp/data-movement-01
```

Expected output (exit 0):

```text
wrote temp/data-movement-01/orders_t0.csv
wrote temp/data-movement-01/changes_t1.csv
wrote temp/data-movement-01/changes_t2.csv
wrote temp/data-movement-01/manifest.json
wrote temp/data-movement-01/connector_capabilities.json
```

### 1.2 Check the golden counts

```bash
diff temp/data-movement-01/manifest.json scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/sample_inputs/expected_counts.json
```

Expected: no output, exit 0. Counts are independent of the salt; hashed identifiers differ per salt.

### 1.3 Run the local assertions

```bash
python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/local_validation.py --inputs temp/data-movement-01
```

Expected output (exit 0):

```text
LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)
PASS  dm-copyjob-full-and-watermark
PASS  dm-copyjob-cdc-azure-sql-sqlserver
PASS  dm-copyjob-cdc-oracle
PASS  dm-copyjob-cdc-snowflake
PASS  dm-copyjob-cdc-bigquery
PASS  dm-copyjob-cdc-sap-datasphere
PASS  dm-copyjob-scd2
PASS  dm-copyjob-audit-columns
PASS  dm-copyjob-custom-staging
PASS  dm-copyjob-destination-cdf
PASS  dm-copyjob-workspace-monitoring
PASS  dm-copyjob-auto-partitioning
PASS  dm-copyjob-eventstream-integration
PASS  dm-copyjob-lakehouse-upsert
PASS  dm-copyjob-connectors-multifolder-sharepoint-pg
PASS  dm-copyjob-operations-schedules-gateway-cicd
16/16 local assertions passed
```

### 1.4 Preflight fails cleanly with no configuration

```bash
python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/preflight.py
```

Expected output (exit 2, stderr, no traceback, no network):

```text
PREFLIGHT FAILED (nothing was contacted):
  - missing environment variable FABRIC_TENANT_ID
  - missing environment variable FABRIC_WORKSPACE_ID
  - missing environment variable FABRIC_CAPACITY_ID
  - missing environment variable FABRIC_POC_HASH_SALT
  - missing environment variable FABRIC_SOURCE_CONNECTION_ID
  - missing environment variable FABRIC_DESTINATION_LAKEHOUSE_ID
See the README prerequisites section for each variable.
```

### 1.5 Cloud smoke dry-run makes no network call

```bash
python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/cloud_smoke.py
```

Expected output (exit 0):

```text
DRY RUN - not executed in Fabric. No network calls are made. Planned operations:
  [REST read-only] GET /v1/workspaces/<workspace-id>/copyJobs/<item-id>  <- Get copy job  (doc: https://learn.microsoft.com/fabric/data-factory/copy-job-rest-api-capabilities#get-copy-job)
  [REST needs allow_actions: run_copy_job] POST /v1/workspaces/<workspace-id>/items/<item-id>/jobs/instances?jobType=Execute  <- Run copy job on demand  (doc: https://learn.microsoft.com/fabric/data-factory/copy-job-rest-api-capabilities#run-on-demand-copy-job)
  [REST needs --confirm-delete] DELETE /v1/workspaces/<workspace-id>/copyJobs/<item-id>  <- Delete copy job  (doc: https://learn.microsoft.com/fabric/data-factory/copy-job-rest-api-capabilities#delete-copy-job)
  [PORTAL] Enable CDC on the source and create the CDC / SCD2 / audit-column / staging / partitioning / eventstream settings in the Copy job UI (no documented REST surface was verified for these options)
  [PORTAL] Read the Copy job run history in the Copy job panel and Monitoring hub; query workspace monitoring for run records
  [PORTAL] Disable schedules and delete only the created items listed in your scope file
```

### 1.6 Determinism

Run 1.1 twice into two folders with the same salt and compare (`diff -r <out-dir-a> <out-dir-b>`): expected no differences. Changing the salt changes only the hashed identifier columns.

### 1.7 Local evidence table

| Check | Result recorded at authoring time (2026-12-04) |
|---|---|
| 1.1 generate | exit 0 |
| 1.3 local assertions | exit 0 |
| 1.4 preflight (no config) | exit 2 |
| 1.5 cloud dry-run | exit 0 |

---

## 2. Portal manual validation

Tenant-side checklist. Every box is **unticked** at authoring time. Use the README Part B section with the same number. Tick a box only after you personally observed the expected result; write the observation next to it.

- [ ] **P-01** `dm-copyjob-full-and-watermark` (GA): Full copy and watermark incremental copy. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-02** `dm-copyjob-cdc-azure-sql-sqlserver` (GA): Log-based CDC from Azure SQL / SQL Server. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-03** `dm-copyjob-cdc-oracle` (Public preview): Log-based CDC from Oracle. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-04** `dm-copyjob-cdc-snowflake` (Public preview): Log-based CDC from Snowflake (third-party source). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-05** `dm-copyjob-cdc-bigquery` (Public preview): Log-based CDC from Google BigQuery (third-party source). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-06** `dm-copyjob-cdc-sap-datasphere` (GA): Log-based CDC from SAP Datasphere (third-party source). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-07** `dm-copyjob-scd2` (Public preview): SCD Type 2 write method (preview). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-08** `dm-copyjob-audit-columns` (GA): Audit columns. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-09** `dm-copyjob-custom-staging` (GA): Custom staging storage. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-10** `dm-copyjob-destination-cdf` (GA): Delta change data feed on destination tables. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-11** `dm-copyjob-workspace-monitoring` (GA): Workspace monitoring for Copy job runs. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-12** `dm-copyjob-auto-partitioning` (Public preview): Auto-partitioning for watermark copy (preview). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-13** `dm-copyjob-eventstream-integration` (Public preview): Copy job and Eventstream integration (preview). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-14** `dm-copyjob-lakehouse-upsert` (Public preview): Lakehouse destination upsert (preview). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-15** `dm-copyjob-connectors-multifolder-sharepoint-pg` (GA): Connectors: multi-folder, SharePoint and PostgreSQL. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-16** `dm-copyjob-operations-schedules-gateway-cicd` (GA): Operations: schedules, gateways, CI/CD and pipeline activity. Result: ______ (observed as expected / differently / not offered)

---

## 3. Cloud smoke test (not executed in Fabric)

!!! danger "Not executed in Fabric"
    No cloud smoke test has been run. Skipping it is not a pass.

**Precise prerequisites**

- A separately approved sandbox workspace and capacity, with a written budget ceiling, recorded in a scope file (`approved_by`, `approval_ref`, `workspace_id`, `capacity_id`, `budget_usd`).
- Resources created by hand in that workspace (README Part B); their ids listed in the scope file's `resources` and `created_item_ids`.
- Environment variables from README Prerequisites, and a signed-in identity that `DefaultAzureCredential` can use.
- A throw-away source system; never a production or existing demo resource.

**Command (only after approval)**

```bash
python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/cloud_smoke.py --execute --scope-file <scope.json>
```

Behavior: read-only status calls by default; state-changing calls need a flag in the scope file's `allow_actions`; deletion needs `--confirm-delete` and exact ids from `created_item_ids`.

**Manual checks after the run**

- The HTTP statuses printed are 2xx for every call, or the failure is recorded verbatim.
- Row counts or table counts in the destination match the README expected observations for the sections you built.
- No item exists in the workspace that is not in `created_item_ids` after cleanup.
- The capacity metrics app shows no job still running; any schedules are disabled.

**Evidence to attach:** the console output, the scope file with ids redacted, and a screenshot or query result per checked row. Until then every row stays `not-executed-in-fabric`.

---

## Related

- [Walkthrough README](README.md)
- [Data movement bundle index](../index.md)
