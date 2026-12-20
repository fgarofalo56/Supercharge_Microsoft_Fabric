# 🗄️ Capability Refresh 07: Operational Databases: SQL Database, Cosmos DB, HorizonDB and Database Hub

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Data movement

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **Data movement** › **Operational Databases**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud). Part B lists **portal steps** with expected observations taken from the official articles. 8 of 13 capabilities here are **public preview**; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

A plant keeps equipment telemetry in an operational database, wants to find similar past maintenance notes by vector similarity, streams row changes to analytics and reviews its database estate in one place. The synthetic inputs are 240 telemetry rows for 10 equipment ids, 40 note embeddings (8 dimensions) with one planted nearest neighbour, 29 change events (24 unique, 5 duplicates, shuffled), a 28-resource database estate and a 70-row query statistics file.

Use-case page: [Manufacturing predictive maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `dm-migration-assistant-sql-database` | Migration Assistant to SQL database (DACPAC validation) | **GA** | [Learn](https://learn.microsoft.com/fabric/database/sql/migration-assistant) |
| `dm-sqldb-core` | SQL database in Fabric | **GA** | [Learn](https://learn.microsoft.com/fabric/database/sql/overview) |
| `dm-sqldb-vector-indexes` | Vector indexes and vector search in SQL database in Fabric | **GA** | [Learn](https://learn.microsoft.com/sql/t-sql/statements/create-vector-index-transact-sql?view=fabric-sqldb) |
| `dm-sqldb-change-event-streaming` | Change event streaming from SQL database in Fabric | **Public preview** | [Learn](https://learn.microsoft.com/sql/relational-databases/track-changes/change-event-streaming/overview?view=fabric-sqldb) |
| `dm-sqldb-data-virtualization` | SQL database data virtualization (OneLake files via T-SQL) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/database/sql/data-virtualization) |
| `dm-sqldb-max-vcores-skills-privatelinks` | SQL database: max vCores limit, SQL database skills, workspace private links | **Public preview** | [Learn](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| `dm-cosmosdb-in-fabric` | Cosmos DB in Microsoft Fabric | **GA** | [Learn](https://learn.microsoft.com/fabric/database/cosmos-db/overview) |
| `dm-horizondb-core` | Fabric HorizonDB (managed PostgreSQL) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/database/horizondb/overview) |
| `dm-horizondb-mirroring-federation-copyjob` | HorizonDB federated analytics: mirroring to OneLake, pg_fabric_fdw federation, Copy job loading | **Public preview** | [Learn](https://learn.microsoft.com/fabric/database/horizondb/federated-analytics-overview) |
| `dm-database-hub` | Database Hub | **GA** | [Learn](https://learn.microsoft.com/fabric/database/hub/overview) |
| `dm-database-hub-agents` | Database Agents (Database Hub) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/database/hub/database-agents) |
| `dm-database-hub-telemetry-adx` | Database Hub query performance telemetry (ADX-compatible endpoint, Microsoft SQL only) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/database/hub/microsoft-sql-query-performance-monitoring-telemetry) |
| `dm-horizondb-ai-extensions` | HorizonDB AI extensions (vector, pg_diskann, pg_textsearch, azure_ai) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/database/horizondb/use-case-ai-application) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | Your capacity region for SQL database. Cosmos DB in Fabric is NOT available in India West, Qatar Central, UAE Central, Austria East, Chile Central and South Central US. HorizonDB region availability is NOT assumed here: confirm in the portal. |
| SKU | An F SKU capacity for SQL database and Cosmos DB. Database Hub itself needs a free license and no capacity. |
| License | Free license for Database Hub; Fabric license for the rest. |
| Tenant settings | SQL database is enabled by default. HorizonDB needs a preview-enabled workspace and capacity. Register the resource provider for Database Hub engines. |
| Permissions | Workspace Admin or Member to create a SQL database; Reader on subscriptions for Database Hub; only the creating Entra user can connect to HorizonDB. |

Tools (local): Python 3.11.5 or later with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; the simulation itself uses only the standard library). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data. A pass here means the logic of the demo is sound; it says nothing about the service.

**Step A1. Generate deterministic inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file; running it twice produces byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/operational-databases-hub`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/local_validation.py
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, and the exit code is 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. This is the intended behaviour with no configuration. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned REST calls each with its documentation link, the portal-only steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test creates ONE SQL database named `smk-operational-<run-id>` (documented `sqldatabases` endpoint), resolves its id by exact name with a bounded poll, verifies it with Get Item and deletes that exact id. Cosmos DB, HorizonDB and Database Hub steps are portal-only; HorizonDB is never created by script.

To run the cloud smoke test you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script polls with a bounded timeout, retries only 429/503 and deletes only the id it created.

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `dm-migration-assistant-sql-database`: Migration Assistant to SQL database (DACPAC validation)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/database/sql/migration-assistant))
- **Mode**: Local simulation
- **Restrictions**: Validate DACPAC before provisioning
- **Do**: Run the local validate-then-provision ordering. In the portal, validate a synthetic DACPAC with the Migration Assistant before creating the target database.
- **Expect**: Locally: validation precedes provisioning and 2 stand-in objects are flagged. In the portal: the assistant reports findings before provisioning.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-sqldb-core`: SQL database in Fabric

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/database/sql/overview))
- **Mode**: Portal (manual)
- **Restrictions**: Workspace-level private links: preview
- **Do**: Create a SQL database in the scratch workspace from New item (or via the cloud smoke test after approval), connect, create one table and insert the synthetic telemetry rows.
- **Expect**: The database appears with its SQL analytics endpoint and OneLake replica. Delete only the database id you created.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-sqldb-vector-indexes`: Vector indexes and vector search in SQL database in Fabric

- **Availability**: GA ([official article](https://learn.microsoft.com/sql/t-sql/statements/create-vector-index-transact-sql?view=fabric-sqldb))
- **Mode**: Local simulation
- **Restrictions**: none observed
- **Do**: Run the local nearest-neighbour check. In the portal, create a vector index per the T-SQL reference on a table of synthetic embeddings.
- **Expect**: Locally: the planted note N-017 is top-1. In the portal: a vector search returns the same planted row; the local brute-force version is a stand-in, not an index.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-sqldb-change-event-streaming`: Change event streaming from SQL database in Fabric

- **Availability**: Public preview ([official article](https://learn.microsoft.com/sql/relational-databases/track-changes/change-event-streaming/overview?view=fabric-sqldb))
- **Mode**: Local simulation
- **Restrictions**: Publishes CloudEvents to Eventstream or Event Hubs
- **Do**: Run the local idempotent consumer. In the portal, enable change event streaming (preview) to an Eventstream or Event Hubs destination.
- **Expect**: Locally: 5 duplicate deliveries ignored and last write per key wins. In the portal: CloudEvents arrive at the destination.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-sqldb-data-virtualization`: SQL database data virtualization (OneLake files via T-SQL)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/database/sql/data-virtualization))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Do**: Query OneLake files through T-SQL with data virtualization (preview) on the synthetic CSV you upload.
- **Expect**: A query over the file returns its rows.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-sqldb-max-vcores-skills-privatelinks`: SQL database: max vCores limit, SQL database skills, workspace private links

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/fundamentals/whats-new))
- **Mode**: Portal (manual)
- **Restrictions**: Private links: workspace-level preview only
- **Do**: Review the max vCores setting, SQL database skills and workspace-level private links (preview).
- **Expect**: Settings are visible; do not enable private links on a shared workspace.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-cosmosdb-in-fabric`: Cosmos DB in Microsoft Fabric

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/database/cosmos-db/overview))
- **Mode**: Portal (manual)
- **Restrictions**: No CMK, no Private Link, no stored procs/triggers/UDFs, 25 containers; autoscale only; not in India West, Qatar Central, UAE Central, Austria East, Chile Central, South Central US. No preview label in overview/FAQ/limitations, but no GA entry in the current tracker either: stage inferred from banner absence (moderate confidence)
- **Do**: Check the documented region exclusions first, then create a Cosmos DB database in Fabric and load a few synthetic documents.
- **Expect**: The database is created, with no CMK or Private Link, and a 25 container cap. The stage is inferred from banner absence (moderate confidence).
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-horizondb-core`: Fabric HorizonDB (managed PostgreSQL)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/database/horizondb/overview))
- **Mode**: Local simulation
- **Restrictions**: Preview-enabled workspace, capacity, region; only creating Entra user can connect; no superuser; portal-only creation (no assumed REST)
- **Do**: Run the local config check, then (only if preview is enabled for you) create HorizonDB in the portal. Region availability is NOT assumed.
- **Expect**: Locally: region and capacity stay `<unconfirmed>` placeholders and creation is portal-only. In the portal: record the region you were offered; only the creating Entra user can connect and there is no superuser.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-horizondb-mirroring-federation-copyjob`: HorizonDB federated analytics: mirroring to OneLake, pg_fabric_fdw federation, Copy job loading

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/database/horizondb/federated-analytics-overview))
- **Mode**: Portal (manual)
- **Restrictions**: Foreign tables read-only; preview limits
- **Do**: Review mirroring to OneLake, pg_fabric_fdw federation (read-only foreign tables) and Copy job loading from HorizonDB (preview).
- **Expect**: Only possible if HorizonDB exists in your tenant; record the preview limits you hit.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-database-hub`: Database Hub

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/database/hub/overview))
- **Mode**: Local simulation
- **Restrictions**: Free license, no capacity needed; Reader on subscriptions; resource provider registration; NOT supported: Cosmos DB in Fabric, mirrored databases, Fabric Data Warehouse. Conflict: SQL database in Fabric overview still says Database Hub is "currently a preview feature"; hub article and whats-new Nov 2026 are more specific and newer
- **Do**: Run the local estate inventory. In the portal, open Database Hub and review the estate (free license, no capacity needed).
- **Expect**: Locally: 16 of 28 resources are hub-eligible; Cosmos DB in Fabric, mirrored databases and Fabric Data Warehouse are excluded. In the portal: resources of supported engines appear after provider registration.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-database-hub-agents`: Database Agents (Database Hub)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/database/hub/database-agents))
- **Mode**: Portal (manual)
- **Restrictions**: PostgreSQL support coming soon; limited preview via VS Code
- **Do**: Try Database Agents (preview) on Azure SQL Database; PostgreSQL is a limited preview in VS Code.
- **Expect**: The agent returns manual responses only; record the preview limits.
- **Verify**: record the portal observation (screenshot or text) in your run notes; there is no local check for this row.

#### `dm-database-hub-telemetry-adx`: Database Hub query performance telemetry (ADX-compatible endpoint, Microsoft SQL only)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/database/hub/microsoft-sql-query-performance-monitoring-telemetry)); the article is titled "Query performance monitoring telemetry (preview)" (read 2026-12-15)
- **Mode**: Local simulation
- **Restrictions**: Azure SQL DB needs Enable Performance Monitoring; Elastic Pools, MI, Fabric SQL DB lack Performance page
- **Do**: Run the local p95 aggregation. In the portal, open the query performance telemetry (ADX-compatible endpoint, Microsoft SQL only).
- **Expect**: Locally: p95 per query hash lies within the observed range. In the portal: Azure SQL Database needs Enable Performance Monitoring; elastic pools, managed instance and Fabric SQL DB lack the Performance page.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

#### `dm-horizondb-ai-extensions`: HorizonDB AI extensions (vector, pg_diskann, pg_textsearch, azure_ai)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/database/horizondb/use-case-ai-application))
- **Mode**: Local simulation
- **Restrictions**: Public preview; only the database creator Entra identity can connect; extension set varies by preview environment; extension presence does not guarantee a model endpoint
- **Do**: Run the local extension check. In the portal, list installed extensions on a HorizonDB instance you already have (vector, pg_diskann, pg_textsearch, azure_ai).
- **Expect**: An extension being present does not mean a model endpoint exists; the set varies by preview environment.
- **Verify**: run `local_validation.py` and see the matching PASS lines (Step A2), then record the portal observation in your run notes.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| SQL database not visible after create | The create API does not return a status; the script polls the item list for the exact name up to `--max-poll-seconds`. Check the portal before retrying so you do not create a second one. |
| Region not offered for Cosmos DB or HorizonDB | Pick another region or skip; record the outcome. Do not assume availability. |
| Performance page missing in Database Hub | Azure SQL Database needs Enable Performance Monitoring; elastic pools, managed instance and Fabric SQL DB do not have the page. |

## 💰 Cost bounds

SQL database consumes capacity while active; keep the smoke test under one hour and let the script delete it. Cosmos DB in Fabric is autoscale only and HorizonDB is preview: do not create either unless the approved scope names them. Smoke `budget_usd_max` must be 50 or less.

## 🧹 Cleanup

Remove only resource ids you created and wrote down. Never delete by wildcard or name pattern.

- Local: delete the `--out` folder.
- Smoke test: the printed SQL database item id is the only thing it deletes, after a display-name prefix check.
- Cosmos DB and HorizonDB: delete only the items you created in the portal, recorded by name and id. Cosmos DB has no CMK or Private Link, so there is nothing else to unwind.
- Change event streaming destination (Eventstream or Event Hubs): remove only the destination you created for this demo.

## 🔗 Related

- [SQL database in Fabric](../../../../features/fabric-sql-database.md)
- [Cosmos DB in Fabric](../../../../features/cosmos-db-in-fabric.md)
- [Fabric HorizonDB](../../../../features/horizondb.md)
- [Database Hub](../../../../features/database-hub.md)
- [Mirroring (feature)](../../../../features/mirroring.md)
- [Use case: Manufacturing predictive maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md)
- [Test plan for this demo](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `operational-databases-hub`)
