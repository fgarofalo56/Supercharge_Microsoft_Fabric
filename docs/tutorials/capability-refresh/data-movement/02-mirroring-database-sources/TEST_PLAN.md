# 🧪 Data movement 02 test plan: Mirroring: database sources, extended capabilities and change feed

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

Three kinds of evidence are kept apart on purpose: **(1)** local deterministic validation (a simulation), **(2)** portal manual validation, **(3)** a cloud smoke test that has **not** been executed. A pass in (1) is never a pass in (2) or (3).

---

## 1. Local deterministic validation

Working directory: repository root. `<out-dir>` below is `temp/data-movement-02` (git-ignored scratch). Python 3.11.5+; no extra packages.

### 1.1 Generate inputs

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/generate_sample_inputs.py --out temp/data-movement-02
```

Expected output (exit 0):

```text
wrote temp/data-movement-02/snapshot.csv
wrote temp/data-movement-02/feed.csv
wrote temp/data-movement-02/tables.json
wrote temp/data-movement-02/views.json
wrote temp/data-movement-02/roles.json
wrote temp/data-movement-02/manifest.json
```

### 1.2 Check the golden counts

```bash
diff temp/data-movement-02/manifest.json scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/sample_inputs/expected_counts.json
```

Expected: no output, exit 0. Counts are independent of the salt; hashed identifiers differ per salt.

### 1.3 Run the local assertions

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/local_validation.py --inputs temp/data-movement-02
```

Expected output (exit 0):

```text
LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)
PASS  dm-mirror-azure-sql-db
PASS  dm-mirror-azure-sql-mi
PASS  dm-mirror-sql-server-2016-2022
PASS  dm-mirror-sql-server-2025
PASS  dm-mirror-cosmos-db
PASS  dm-mirror-snowflake
PASS  dm-mirror-postgresql
PASS  dm-mirror-mysql
PASS  dm-mirror-oracle
PASS  dm-mirror-sap-datasphere
PASS  dm-mirror-bigquery
PASS  dm-mirror-sharepoint-list
PASS  dm-mirror-fabric-sql-database
PASS  dm-mirror-delta-cdf
PASS  dm-mirror-views-snowflake
PASS  dm-mirror-snowflake-security-roles
PASS  dm-mirror-change-feed-eventstream
PASS  dm-mirror-snowflake-iceberg-storage-integration
18/18 local assertions passed
```

### 1.4 Preflight fails cleanly with no configuration

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/preflight.py
```

Expected output (exit 2, stderr, no traceback, no network):

```text
PREFLIGHT FAILED (nothing was contacted):
  - missing environment variable FABRIC_TENANT_ID
  - missing environment variable FABRIC_WORKSPACE_ID
  - missing environment variable FABRIC_CAPACITY_ID
  - missing environment variable FABRIC_POC_HASH_SALT
  - missing environment variable FABRIC_SOURCE_CONNECTION_ID
See the README prerequisites section for each variable.
```

### 1.5 Cloud smoke dry-run makes no network call

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/cloud_smoke.py
```

Expected output (exit 0):

```text
DRY RUN - not executed in Fabric. No network calls are made. Planned operations:
  [REST read-only] POST /v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>/getMirroringStatus  <- Get mirroring status (poll until Running)  (doc: https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#get-mirroring-status)
  [REST read-only] POST /v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>/getTablesMirroringStatus  <- Get tables mirroring status  (doc: https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#get-tables-mirroring-status)
  [REST needs allow_actions: start_mirroring] POST /v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>/startMirroring  <- Start mirroring  (doc: https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#start-mirroring)
  [REST needs --confirm-delete] POST /v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>/stopMirroring  <- Stop mirroring  (doc: https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#stop-mirroring)
  [REST needs --confirm-delete] DELETE /v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>  <- Delete mirrored database  (doc: https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#delete-mirrored-database)
  [PORTAL] Create the mirrored item and connection in the portal (creating a mirror via REST needs source-specific definitions and managed-identity setup that this demo does not automate)
  [PORTAL] Extended capabilities (change data feed, views), Snowflake security roles, Iceberg storage integration and the Eventstream change-feed source are configured in the portal only
  [PORTAL] Inspect **Monitor replication** and the mirrored database logs for status, lag and errors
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

- [ ] **P-01** `dm-mirror-azure-sql-db` (GA): Azure SQL Database. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-02** `dm-mirror-azure-sql-mi` (GA): Azure SQL Managed Instance. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-03** `dm-mirror-sql-server-2016-2022` (GA): SQL Server 2016-2022. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-04** `dm-mirror-sql-server-2025` (GA): SQL Server 2025. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-05** `dm-mirror-cosmos-db` (GA): Azure Cosmos DB (NoSQL API). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-06** `dm-mirror-snowflake` (GA): Snowflake (third-party source). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-07** `dm-mirror-postgresql` (GA): Azure Database for PostgreSQL. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-08** `dm-mirror-mysql` (Public preview): Azure Database for MySQL (preview). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-09** `dm-mirror-oracle` (GA): Oracle (third-party source). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-10** `dm-mirror-sap-datasphere` (GA): SAP Datasphere (third-party source). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-11** `dm-mirror-bigquery` (GA): Google BigQuery (third-party source). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-12** `dm-mirror-sharepoint-list` (GA): SharePoint lists (database and metadata mirroring). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-13** `dm-mirror-fabric-sql-database` (GA): SQL database in Fabric (built-in mirroring). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-14** `dm-mirror-delta-cdf` (GA): Delta change data feed on mirrored tables (extended capabilities). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-15** `dm-mirror-views-snowflake` (GA): Mirroring Snowflake views and materialized views. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-16** `dm-mirror-snowflake-security-roles` (Public preview): Snowflake security roles in mirroring (preview). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-17** `dm-mirror-change-feed-eventstream` (Public preview): Mirrored database change feed to Eventstream (preview). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-18** `dm-mirror-snowflake-iceberg-storage-integration` (GA): Snowflake Iceberg tables with a storage integration. Result: ______ (observed as expected / differently / not offered)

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
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/cloud_smoke.py --execute --scope-file <scope.json>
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
