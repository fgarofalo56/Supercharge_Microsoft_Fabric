# 🧪 Data movement 03 test plan: Mirroring: catalogs, open mirroring and platform sources

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing on this page has been run against a Fabric tenant. The local steps run a **simulation** in plain Python; the portal steps and the cloud smoke test are **manual** and unverified until someone with an approved sandbox executes them and records the result.

Three kinds of evidence are kept apart on purpose: **(1)** local deterministic validation (a simulation), **(2)** portal manual validation, **(3)** a cloud smoke test that has **not** been executed. A pass in (1) is never a pass in (2) or (3).

---

## 1. Local deterministic validation

Working directory: repository root. `<out-dir>` below is `temp/data-movement-03` (git-ignored scratch). Python 3.11.5+; no extra packages.

### 1.1 Generate inputs

```bash
FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/generate_sample_inputs.py --out temp/data-movement-03
```

Expected output (exit 0):

```text
wrote temp/data-movement-03/catalog_tree.json
wrote temp/data-movement-03/catalog_events.json
wrote temp/data-movement-03/landing_zone/Transactions/_metadata.json
wrote temp/data-movement-03/landing_zone/Transactions/00000000000000000001.csv
wrote temp/data-movement-03/landing_zone/Transactions/00000000000000000002.csv
wrote temp/data-movement-03/landing_zone/Transactions/00000000000000000003.csv
wrote temp/data-movement-03/monitor_logs.csv
wrote temp/data-movement-03/manifest.json
```

### 1.2 Check the golden counts

```bash
diff temp/data-movement-03/manifest.json scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/sample_inputs/expected_counts.json
```

Expected: no output, exit 0. Counts are independent of the salt; hashed identifiers differ per salt.

### 1.3 Run the local assertions

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/local_validation.py --inputs temp/data-movement-03
```

Expected output (exit 0):

```text
LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)
PASS  dm-mirror-databricks-catalog
PASS  dm-mirror-open-mirroring
PASS  dm-mirror-dremio-catalog
PASS  dm-mirror-aws-glue
PASS  dm-mirror-google-lakehouse-catalog
PASS  dm-mirror-azure-monitor
6/6 local assertions passed
```

### 1.4 Preflight fails cleanly with no configuration

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/preflight.py
```

Expected output (exit 2, stderr, no traceback, no network):

```text
PREFLIGHT FAILED (nothing was contacted):
  - missing environment variable FABRIC_TENANT_ID
  - missing environment variable FABRIC_WORKSPACE_ID
  - missing environment variable FABRIC_CAPACITY_ID
  - missing environment variable FABRIC_POC_HASH_SALT
  - missing environment variable FABRIC_CATALOG_CONNECTION_ID
See the README prerequisites section for each variable.
```

### 1.5 Cloud smoke dry-run makes no network call

```bash
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/cloud_smoke.py
```

Expected output (exit 0):

```text
DRY RUN - not executed in Fabric. No network calls are made. Planned operations:
  [REST read-only] POST /v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>/getMirroringStatus  <- Get mirroring status (open mirroring; poll until Running)  (doc: https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#get-mirroring-status)
  [REST read-only] POST /v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>/getTablesMirroringStatus  <- Get tables mirroring status (open mirroring)  (doc: https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#get-tables-mirroring-status)
  [REST needs --confirm-delete] POST /v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>/stopMirroring  <- Stop mirroring (open mirroring)  (doc: https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#stop-mirroring)
  [REST needs --confirm-delete] DELETE /v1/workspaces/<workspace-id>/mirroredDatabases/<item-id>  <- Delete mirrored database (open mirroring)  (doc: https://learn.microsoft.com/fabric/mirroring/mirrored-database-rest-api#delete-mirrored-database)
  [PORTAL] Mirrored catalogs (Azure Databricks, AWS Glue, Dremio, Google lakehouse) are created and managed in the portal; the mirroring REST API does not apply to Azure Databricks mirrors and no REST surface was verified for the other catalog sources
  [PORTAL] Upload landing-zone files to OneLake (`Files/LandingZone/<table>/`) with the OneLake file explorer, Azure Storage Explorer or an ADLS-compatible client; this demo does not automate the upload
  [PORTAL] Azure Monitor mirroring is preview with no verified API; follow the portal steps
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

- [ ] **P-01** `dm-mirror-databricks-catalog` (GA): Azure Databricks Unity Catalog mirroring (metadata only). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-02** `dm-mirror-open-mirroring` (GA): Open mirroring landing zone. Result: ______ (observed as expected / differently / not offered)
- [ ] **P-03** `dm-mirror-dremio-catalog` (Public preview): Dremio catalog mirroring (preview, third-party). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-04** `dm-mirror-aws-glue` (Public preview): AWS Glue catalog mirroring (preview, third-party). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-05** `dm-mirror-google-lakehouse-catalog` (Public preview): Google lakehouse catalog mirroring (preview, third-party). Result: ______ (observed as expected / differently / not offered)
- [ ] **P-06** `dm-mirror-azure-monitor` (Public preview): Azure Monitor mirroring (preview). Result: ______ (observed as expected / differently / not offered)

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
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/preflight.py --scope-file <scope.json>
python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/cloud_smoke.py --execute --scope-file <scope.json>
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
