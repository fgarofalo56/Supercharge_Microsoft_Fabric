# 📡 Capability Refresh Intelligence 01: Eventstream Sources, Processing and Destinations

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Intelligence

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **[Intelligence](../index.md)** › **Eventstream Sources, Processing and Destinations**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud). Part B lists **portal steps** with expected observations taken from the official articles. 12 of 29 capabilities here are **public preview**; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

A plant streams temperature and vibration telemetry from 12 presses through four source styles. Operators want the hot readings filtered and windowed, enriched with the equipment reference table, routed to an Eventhouse and a Lakehouse, and alerted on. Synthetic inputs: 480 telemetry events (one deliberately unknown equipment id and a few declared-oversize messages), a reference table, a work-order CDC stream and a connector inventory.

Use-case page: [Manufacturing predictive maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `intel-eventstream-sources-azure-messaging` | Eventstream sources: Azure Event Hubs, IoT Hub, Service Bus, Event Grid (incl. MQTT via Event Grid) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources) |
| `intel-eventstream-sources-kafka-cloud-streams` | Eventstream sources: Apache Kafka, Confluent Cloud, Amazon MSK, Kinesis, Google Pub/Sub, Solace, Cribl, SAP Datasphere | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources) |
| `intel-eventstream-source-mqtt` | Eventstream MQTT connector (TLS, mTLS, custom CA, private network) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-mqtt) |
| `intel-eventstream-source-custom-endpoint` | Eventstream custom endpoint source (Kafka/AMQP clients, connection string) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-custom-app) |
| `intel-eventstream-source-database-cdc` | Eventstream database CDC sources (Azure SQL, SQL MI, SQL Server VM, PostgreSQL, MySQL, Cosmos DB, MongoDB) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources) |
| `intel-eventstream-source-oracle-cdc` | Eventstream Oracle Database CDC source | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-oracle-database-change-data-capture) |
| `intel-eventstream-source-fabric-capacity-events` | Real-Time Hub: Fabric capacity overview events (GA) and capacity operation events (preview) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-hub/explore-fabric-capacity-overview-events) |
| `intel-eventstream-source-workspace-identity-eventhubs` | Azure Event Hubs source with workspace identity authentication | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-azure-event-hubs) |
| `intel-eventstream-source-http-pagination` | Eventstream HTTP connector pagination | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-http) |
| `intel-eventstream-custom-connector` | Eventstream custom connector | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview) |
| `intel-eventstream-processing-no-code-operators` | Eventstream no-code operators: filter, manage fields, group-by windows, join, union, expand | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/process-events-using-event-processor-editor) |
| `intel-eventstream-processing-sql-operator` | Eventstream SQL operator (SQL code editor) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/process-events-using-sql-code-editor) |
| `intel-eventstream-processing-reference-data` | Eventstream reference data enrichment (join with reference source) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/enrich-events-with-reference-data) |
| `intel-eventstream-processing-multi-schema-inference` | Eventstream multiple-schema inferencing | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview) |
| `intel-eventstream-processing-deltaflow` | DeltaFlow transformation (analytics-ready CDC output) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/delta-flow-output-transformation) |
| `intel-eventstream-processing-large-messages` | Large Eventstream and Eventhouse messages | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview) |
| `intel-eventstream-destinations-core` | Eventstream destinations: Eventhouse (direct/pre-ingestion), Lakehouse, Activator, custom endpoint, derived stream | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-destinations) |
| `intel-eventstream-destination-spark-notebook` | Eventstream Spark Notebook destination | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-destination-spark-notebook) |
| `intel-eventstream-activator-rules-in-eventstream` | Activator rules authored inside Eventstream | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-destination-activator) |
| `intel-eventstream-private-network-connectors` | Eventstream streaming-connector VNet/on-premises support, custom CA, mTLS | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/streaming-connector-private-network-support-overview) |
| `intel-eventstream-workspace-private-link-monitoring` | Eventstream workspace Private Link, workspace monitoring, processing logs | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview) |
| `intel-rth-hub-streams-and-fabric-events` | Real-Time Hub: streams, data sources, Fabric events and Azure events | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-hub/real-time-hub-overview) |
| `intel-eventstream-source-azure-data-explorer` | Eventstream Azure Data Explorer source (ingest from an ADX table) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-azure-data-explorer-database) |
| `intel-eventstream-source-cribl` | Eventstream Cribl source (Cribl Stream via Kafka endpoint, SASL OAUTHBEARER or PLAIN) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-cribl) |
| `intel-eventstream-source-solace` | Eventstream Solace PubSub+ source (queue or topics, SMF tcps://) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-solace-pub-sub) |
| `intel-eventstream-source-sap-datasphere` | Eventstream SAP Datasphere source (Replication Flow to Kafka endpoint) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-sap-datasphere) |
| `intel-eventstream-source-azure-iot-operations` | Eventstream source from Azure IoT Operations (data flow to custom endpoint, Entra or SASL) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources) |
| `intel-eventstream-source-sample-and-weather` | Eventstream sample data (Bicycles, Yellow Taxi, Stock Market, Buses, S&P 500, Semantic Model Logs) and real-time weather sources | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources) |
| `intel-eventstream-source-capacity-operation-events` | Real-Time Hub: Fabric capacity operation events (granular per-operation CU events) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-fabric-capacity-operation-events) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | Your capacity region; preview features are not offered everywhere, so confirm each in the portal before starting. Business-event consumers must share the region of the Event Schema Set. |
| SKU | A Fabric capacity (or trial) with room for Eventstream and Eventhouse. Smallest F SKU your approver allows; several sources are external services you must already own. |
| License | Fabric license for each person; a trial capacity is acceptable for the scratch workspace. |
| Tenant settings | Ask the tenant admin which settings your capabilities need (names vary and change); this repo never changes tenant settings. |
| Permissions | Contributor or higher on the scratch workspace; connection permissions on any cloud connection a source uses; Member or higher for Cribl OAUTHBEARER. |

Tools (local): Python 3.11.5 or later with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; `azure-eventhub` is imported only if you extend `--execute`). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data. A pass here means the logic of the demo is sound; it says nothing about the service.

**Step A1. Generate deterministic inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file (telemetry.jsonl (480), reference_equipment.csv (11), cdc_changes.jsonl (13), connectors.json (17), telemetry_schema.json); running it twice gives byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/eventstream-sources-processing-destinations`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/local_validation.py
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, exit code 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned REST calls each with its documentation link, the portal-only steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test creates ONE empty Eventstream named `smk-eventstream-<run-id>` (Create Item API, long-running), resolves its id by exact name, reads it back and deletes only that id. Every source, operator and destination is portal-only.

To run the cloud smoke test you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script polls with a bounded timeout, retries only 429/503 and deletes only the id it created.

### Portal and query reference

The code below runs **in Fabric only** (a KQL queryset, dashboard or notebook). It is not executed by anything in this repository.

```kusto
// Real-Time Intelligence portal: run in a KQL queryset on your scratch Eventhouse.
// Mirrors the SQL operator and the group-by window used in the local simulation.
.create-or-alter function with (folder = "Demo") HotReadings(thresholdC: real) {
    Telemetry
    | where Ts > ago(1h) and TempC > thresholdC
    | summarize Hot = count(), AvgTemp = avg(TempC) by EquipmentId, bin(Ts, 1m)
}
HotReadings(70.0) | order by Hot desc | take 20
```

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `intel-eventstream-sources-azure-messaging`: Eventstream sources: Azure Event Hubs, IoT Hub, Service Bus, Event Grid (incl. MQTT via Event Grid)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources))
- **Mode**: Local simulation + portal
- **Restrictions**: Extended-features mode and workspace identity auth for Event Hubs: see separate rows; Azure Data Explorer source is (preview). Per-connector stage from the full sources index fetched 2026-12-04: Azure Event Hubs, Event Grid, Service Bus, IoT Hub unlabelled (GA); Azure Data Explorer (preview) and Anomaly Detection events (preview) have their own rows
- **Feature page**: [real-time-hub.md](../../../../features/real-time-hub.md)
- **Do**: In the Eventstream editor choose Add source, then Azure Event Hubs (and, where you have them, IoT Hub, Service Bus, Event Grid). Point it at a scratch namespace you own. The local part counts events per source tag.
- **Expect**: Local: 4 source tags, counts reconcile to the total. Portal: the source node turns healthy and Data preview shows events.
- **Verify**: Local `PASS  all 4 source styles present and counts reconcile`; portal Data preview row count above 0.

#### `intel-eventstream-sources-kafka-cloud-streams`: Eventstream sources: Apache Kafka, Confluent Cloud, Amazon MSK, Kinesis, Google Pub/Sub, Solace, Cribl, SAP Datasphere

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources))
- **Mode**: Local simulation + portal
- **Restrictions**: Per-connector status can vary; Cribl/SAP Datasphere/Solace not individually status-verified in this lane. Index fetch 2026-12-04: Apache Kafka, Confluent Cloud, Amazon MSK, Amazon Kinesis Data Streams and Google Cloud Pub/Sub all unlabelled (GA)
- **Feature page**: [real-time-hub.md](../../../../features/real-time-hub.md), [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Add a Kafka-protocol source (Apache Kafka, Confluent Cloud, Amazon MSK, Kinesis, Google Pub/Sub) only if you already run that service. Otherwise record `not tested` in the TEST_PLAN.
- **Expect**: Portal: connection created, Data preview shows records. Per-connector status can differ, so confirm each connector's own page.
- **Verify**: Same local source-count check; portal Data preview shows the producing topic's records.

#### `intel-eventstream-source-mqtt`: Eventstream MQTT connector (TLS, mTLS, custom CA, private network)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-mqtt))
- **Mode**: Local simulation + portal
- **Restrictions**: Older sources-list entry still labels MQTT (preview); whats-new August 2026 GA row is newer and more specific. Full fetch of add-source-mqtt: no banner; broker URL ssl://, wss:// or tcp://; single topic; MQTT V3 or V5; mTLS certificates must be PEM in Azure Key Vault. Re-check 2026-12-04: add-manage-eventstream-sources index still labels it "MQTT (preview)" (stale vs August 2026 whats-new GA row)
- **Feature page**: see Related below
- **Do**: Add the MQTT source with TLS (and mTLS or a custom CA if your broker needs it). Use a broker you own; a private broker needs the streaming connector virtual network or on-premises support.
- **Expect**: Portal: the source connects and messages from the test topic appear in Data preview.
- **Verify**: Local source-tag check; portal Data preview shows a message you published to the topic.

#### `intel-eventstream-source-custom-endpoint`: Eventstream custom endpoint source (Kafka/AMQP clients, connection string)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-custom-app))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: see Related below
- **Do**: Add a Custom endpoint source, copy its connection details, and send the generated telemetry with a Kafka or AMQP client (or the `azure-eventhub` SDK). Never paste the connection string into a file in this repo.
- **Expect**: Portal: Data preview shows your test events within seconds.
- **Verify**: Event count in Data preview equals the number of events you sent.

#### `intel-eventstream-source-database-cdc`: Eventstream database CDC sources (Azure SQL, SQL MI, SQL Server VM, PostgreSQL, MySQL, Cosmos DB, MongoDB)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources))
- **Mode**: Local simulation + portal
- **Restrictions**: Oracle Database CDC is separate (preview); verify each connector's own status page before demoing. Index fetch 2026-12-04: Azure SQL DB, SQL MI, SQL Server on VM, PostgreSQL, MySQL, Cosmos DB and MongoDB CDC unlabelled (GA); Oracle is (preview); DeltaFlow is (Preview) on SQL/PostgreSQL/SQL MI/SQL VM sources
- **Feature page**: [real-time-hub.md](../../../../features/real-time-hub.md), [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Add a database CDC source (Azure SQL, SQL Managed Instance, SQL Server on VM, PostgreSQL, MySQL, Cosmos DB where offered) on a scratch database. Locally the work-order change stream is flattened.
- **Expect**: Local: inserts, updates and a delete flatten to 7 current rows. Portal: initial snapshot then change events appear.
- **Verify**: Local `PASS  DeltaFlow-style flatten`; portal row for a changed key shows the new value.

#### `intel-eventstream-source-oracle-cdc`: Eventstream Oracle Database CDC source

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-oracle-database-change-data-capture))
- **Mode**: Portal (manual)
- **Restrictions**: Requires reachable Oracle source; networking via streaming connector VNet/on-prem support.
- **Feature page**: see Related below
- **Do**: Preview. Needs a reachable Oracle database. Add the Oracle CDC source through the streaming connector virtual network or on-premises support. Skip and record `not tested` if you have no Oracle source.
- **Expect**: Portal: change events for a changed Oracle row appear in Data preview.
- **Verify**: A row you changed in Oracle shows up as an event; record the date and preview label.

#### `intel-eventstream-source-fabric-capacity-events`: Real-Time Hub: Fabric capacity overview events (GA) and capacity operation events (preview)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-hub/explore-fabric-capacity-overview-events))
- **Mode**: Portal (manual)
- **Restrictions**: Split: Capacity Overview Events GA (August 2026); Capacity Operation Events public-preview. Row availability is the GA half; operation events tracked in notes.
- **Feature page**: [real-time-hub.md](../../../../features/real-time-hub.md)
- **Do**: In Real-Time hub open Fabric events and subscribe to capacity overview events (GA part). Capacity operation events are a separate preview row.
- **Expect**: Portal: the event type appears and a stream can be created from it.
- **Verify**: A capacity overview event is visible in Data preview for your capacity.

#### `intel-eventstream-source-workspace-identity-eventhubs`: Azure Event Hubs source with workspace identity authentication

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-azure-event-hubs))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Feature page**: see Related below
- **Do**: Preview. Add an Event Hubs source and choose workspace identity authentication; grant the workspace identity the Event Hubs receiver role on the namespace first.
- **Expect**: Portal: the connection test succeeds without any stored key.
- **Verify**: Data preview shows events; no key or SAS string was entered.

#### `intel-eventstream-source-http-pagination`: Eventstream HTTP connector pagination

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-http))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Feature page**: see Related below
- **Do**: Preview. Add the HTTP source against a public, no-auth test API that paginates, and configure the pagination option.
- **Expect**: Portal: more than one page of records arrives.
- **Verify**: Record count in Data preview exceeds the first page size.

#### `intel-eventstream-custom-connector`: Eventstream custom connector

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Feature page**: see Related below
- **Do**: Preview. Only with an approved custom connector you built; otherwise record `not tested`.
- **Expect**: Portal: the custom connector appears as a source option.
- **Verify**: Source node healthy; record connector name and date.

#### `intel-eventstream-processing-no-code-operators`: Eventstream no-code operators: filter, manage fields, group-by windows, join, union, expand

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/process-events-using-event-processor-editor))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Add Filter (TempC greater than 70), Manage fields (rename, derive) and Group by (1-minute tumbling window) operators between the source and a destination.
- **Expect**: Local: pure Python and pandas window averages are equal. Portal: operator previews show the filtered rows and window averages.
- **Verify**: Local `PASS  tumbling 1-minute window: pure Python equals pandas`; portal preview matches a spot check.

#### `intel-eventstream-processing-sql-operator`: Eventstream SQL operator (SQL code editor)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/process-events-using-sql-code-editor))
- **Mode**: Local simulation + portal
- **Restrictions**: Learn page carries no preview banner in observed excerpt; no explicit GA statement found. Artifact names with _ or . incompatible. Full fetch confirms no banner. Limits: cannot be combined with other built-in operators in one path, cannot chain SQL operators, needs new destination nodes; multiple SELECT...INTO outputs, WITH CTE fan-out and TIMESTAMP BY event time are supported
- **Feature page**: [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Add the SQL operator and enter a `SELECT ... FROM <eventstream-name> GROUP BY ...` query. Avoid `_` and `.` in artifact names.
- **Expect**: Local: sqlite3 result equals the filter+count. Portal: the SQL operator preview returns the same grouped counts.
- **Verify**: Local `PASS  SQL operator model equals the filter+count result`.

#### `intel-eventstream-processing-reference-data`: Eventstream reference data enrichment (join with reference source)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/enrich-events-with-reference-data))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: see Related below
- **Do**: Preview. Add a reference data source and join it to the stream on EquipmentId.
- **Expect**: Local: EQ-099 has no reference row and is flagged. Portal: enriched columns appear; unmatched rows follow the join type you chose.
- **Verify**: Local `PASS  reference join: unknown equipment flagged exactly`.

#### `intel-eventstream-processing-multi-schema-inference`: Eventstream multiple-schema inferencing

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: see Related below
- **Do**: Preview. Send both the v1 shape (no vibration) and the v2 shape (with vibration) to the same eventstream and turn on multiple-schema inferencing.
- **Expect**: Local: two shapes detected. Portal: both schemas are listed for the stream.
- **Verify**: Local `PASS  multi-schema inference`.

#### `intel-eventstream-processing-deltaflow`: DeltaFlow transformation (analytics-ready CDC output)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/delta-flow-output-transformation))
- **Mode**: Local simulation + portal
- **Restrictions**: Applies to Azure SQL, PostgreSQL, SQL Server VM, SQL MI CDC sources; auto-creates Eventhouse tables.
- **Feature page**: [deltaflow-eventstreams.md](../../../../features/deltaflow-eventstreams.md)
- **Do**: Preview. On a supported CDC source (Azure SQL, PostgreSQL, SQL Server VM, SQL MI) add the DeltaFlow transformation and an Eventhouse destination; tables are created automatically.
- **Expect**: Local: the flattened table has 7 rows. Portal: analytics-ready tables appear in the Eventhouse.
- **Verify**: Local `PASS  DeltaFlow-style flatten`; portal table row count equals source row count.

#### `intel-eventstream-processing-large-messages`: Large Eventstream and Eventhouse messages

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: see Related below
- **Do**: Preview. Send one event larger than your normal size through a stream that has the large-message option on. Use the documented limit, not the demo's.
- **Expect**: Local: events declared oversize are flagged (demo threshold only). Portal: the large event is accepted or rejected as documented.
- **Verify**: Local `PASS  large-message flag`; portal event arrives at the Eventhouse.

#### `intel-eventstream-destinations-core`: Eventstream destinations: Eventhouse (direct/pre-ingestion), Lakehouse, Activator, custom endpoint, derived stream

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-destinations))
- **Mode**: Local simulation + portal
- **Restrictions**: Destinations index (full fetch 2026-12-04): Custom endpoint, Eventhouse (direct ingestion or event processing), Lakehouse, Derived stream, Activator unlabelled (GA); Spark Notebook (Preview) has its own row. Limit: 11 combined sources+destinations only when using custom endpoint source and custom endpoint/direct-ingestion Eventhouse destinations
- **Feature page**: [real-time-hub.md](../../../../features/real-time-hub.md), [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Add Eventhouse (direct ingestion or after event processing), Lakehouse and a derived stream as destinations.
- **Expect**: Local: counts reconcile across destinations. Portal: each destination node shows data flowing and its table row count grows.
- **Verify**: Local `PASS  destination routing`; portal row counts equal events sent minus filtered.

#### `intel-eventstream-destination-spark-notebook`: Eventstream Spark Notebook destination

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-destination-spark-notebook))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Feature page**: see Related below
- **Do**: Preview. Add the Spark Notebook destination and pick a notebook in the same workspace.
- **Expect**: Portal: the notebook runs on arriving data.
- **Verify**: The notebook run history shows a run per trigger; record the date.

#### `intel-eventstream-activator-rules-in-eventstream`: Activator rules authored inside Eventstream

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-destination-activator))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: [data-activator.md](../../../../features/data-activator.md)
- **Do**: Add an Activator destination and create a rule on TempC above 70 for each EquipmentId.
- **Expect**: Local: rule alerts on transitions, fewer than raw hot events. Portal: the rule history lists alerts.
- **Verify**: Local `PASS  Activator-style rule alerts on transitions`.

#### `intel-eventstream-private-network-connectors`: Eventstream streaming-connector VNet/on-premises support, custom CA, mTLS

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/streaming-connector-private-network-support-overview))
- **Mode**: Portal (manual)
- **Restrictions**: Source list is per connector; confirm each.
- **Feature page**: see Related below
- **Do**: Admin-assisted. Create a streaming connector virtual network or on-premises connector and use it on a source. Never change network settings from this repo.
- **Expect**: Portal: a source behind a private network connects.
- **Verify**: Source healthy; keep the network change ticket id out of git.

#### `intel-eventstream-workspace-private-link-monitoring`: Eventstream workspace Private Link, workspace monitoring, processing logs

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview))
- **Mode**: Portal (manual)
- **Restrictions**: Three separate preview rows; group as one operational demo.
- **Feature page**: see Related below
- **Do**: Preview, three separate rows. With a workspace that already has Private Link, confirm eventstream behaviour, workspace monitoring and processing logs.
- **Expect**: Portal: monitoring logs for the eventstream appear.
- **Verify**: A query on the monitoring database returns eventstream log rows.

#### `intel-rth-hub-streams-and-fabric-events`: Real-Time Hub: streams, data sources, Fabric events and Azure events

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-hub/real-time-hub-overview))
- **Mode**: Portal (manual)
- **Restrictions**: none observed
- **Feature page**: [real-time-hub.md](../../../../features/real-time-hub.md)
- **Do**: Open Real-Time hub. Browse All data streams, Data sources and Fabric events; open one stream and its details.
- **Expect**: Portal: streams you created appear and Fabric events can be subscribed.
- **Verify**: Your eventstream's stream is listed with its schema.

#### `intel-eventstream-source-azure-data-explorer`: Eventstream Azure Data Explorer source (ingest from an ADX table)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-azure-data-explorer-database))
- **Mode**: Portal (manual)
- **Restrictions**: Index label (preview) fetched 2026-12-04; needs an ADX database and table.
- **Feature page**: see Related below
- **Do**: Preview. Needs an ADX database and table. Add the ADX source and select the table.
- **Expect**: Portal: rows from the ADX table arrive.
- **Verify**: Data preview row count matches an `ADX | count` check.

#### `intel-eventstream-source-cribl`: Eventstream Cribl source (Cribl Stream via Kafka endpoint, SASL OAUTHBEARER or PLAIN)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-cribl))
- **Mode**: Portal (manual)
- **Restrictions**: No CI/CD: Git integration and deployment pipelines unsupported for an eventstream containing this source; OAUTHBEARER needs Member or higher and a service principal as workspace Contributor.
- **Feature page**: [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Third-party. Only if you run Cribl Stream: send to the eventstream's Kafka endpoint with SASL OAUTHBEARER (Member or higher). No CI/CD for an eventstream that contains this source.
- **Expect**: Portal: Cribl events appear in Data preview.
- **Verify**: Event count matches the Cribl output count.

#### `intel-eventstream-source-solace`: Eventstream Solace PubSub+ source (queue or topics, SMF tcps://)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-solace-pub-sub))
- **Mode**: Portal (manual)
- **Restrictions**: Broker must be public or reached through connector virtual network injection; TLS only with CA in the trusted list; queue or comma-separated topics plus Message VPN name.
- **Feature page**: [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Third-party. Only with a Solace PubSub+ broker that is public or reachable by connector VNet injection. Queue or topics, SMF `tcps://`.
- **Expect**: Portal: messages from the queue or topics appear.
- **Verify**: Message count matches the broker's delivered count.

#### `intel-eventstream-source-sap-datasphere`: Eventstream SAP Datasphere source (Replication Flow to Kafka endpoint)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-sap-datasphere))
- **Mode**: Portal (manual)
- **Restrictions**: Needs SAP Datasphere with Premium Outbound Integration; target object name must equal the eventstream topic; Delete All Before Loading must be off; SASL_SSL PLAIN.
- **Feature page**: see Related below
- **Do**: Third-party. Needs SAP Datasphere with Premium Outbound Integration. The replication target object name must equal the eventstream topic.
- **Expect**: Portal: replicated rows arrive through the Kafka endpoint.
- **Verify**: Row count matches the Replication Flow.

#### `intel-eventstream-source-azure-iot-operations`: Eventstream source from Azure IoT Operations (data flow to custom endpoint, Entra or SASL)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources))
- **Mode**: Portal (manual)
- **Restrictions**: Configured on the Azure IoT Operations side through a data flow endpoint targeting the eventstream custom endpoint.
- **Feature page**: see Related below
- **Do**: Configure an Azure IoT Operations data flow whose endpoint targets the eventstream custom endpoint. Needs an IoT Operations instance.
- **Expect**: Portal: device messages arrive.
- **Verify**: Data preview shows messages from the data flow.

#### `intel-eventstream-source-sample-and-weather`: Eventstream sample data (Bicycles, Yellow Taxi, Stock Market, Buses, S&P 500, Semantic Model Logs) and real-time weather sources

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources))
- **Mode**: Portal (manual)
- **Restrictions**: Sample sources are the no-prerequisite way to demo streaming without a producer.
- **Feature page**: see Related below
- **Do**: Add a sample data source (Bicycles, Yellow Taxi, Stock Market, Buses and others). This is the no-producer way to see an eventstream work first.
- **Expect**: Portal: Data preview shows rows within a minute.
- **Verify**: Preview shows rows and the schema.

#### `intel-eventstream-source-capacity-operation-events`: Real-Time Hub: Fabric capacity operation events (granular per-operation CU events)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-fabric-capacity-operation-events))
- **Mode**: Portal (manual)
- **Restrictions**: Index label (preview); the sibling capacity overview events are GA (separate row).
- **Feature page**: [real-time-hub.md](../../../../features/real-time-hub.md)
- **Do**: Preview. In Real-Time hub subscribe to Fabric capacity operation events (granular, per operation).
- **Expect**: Portal: operation-level events arrive.
- **Verify**: A capacity operation event is visible in Data preview.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| Source shows a warning and no data | Check the connection test first, then the network path; for DirectIngestion destinations the property set must match the mode (connection name and mapping rule), or the destination stays in Warning and ingests nothing. |
| SQL operator rejects the query | Remove `_` or `.` from artifact names used in the query. |
| Third-party connector missing | Record `not tested`; do not substitute another vendor. |
| Preview option not visible | The preview may be off for your tenant or region; record it as not available. |

## 💰 Cost bounds

Local simulation costs nothing. An eventstream with an active source and destination consumes capacity while it runs, and an Eventhouse consumes capacity while queried or ingesting. Use the sample-data source, run the checks for minutes, then stop or delete the eventstream. Leave Eventhouse minimum consumption at its default of 0. Stay inside `budget_usd_max` (50 or less).

## 🧹 Cleanup

Remove only resource ids you created and wrote down (keep a run log in `temp/`, never in git). Never delete by wildcard or name pattern.

- Local: delete the `--out` folder.
- Delete the eventstream you created, by id (the cloud smoke test records `smk-eventstream-<run-id>`).
- Delete the Eventhouse and Lakehouse you created for destinations, by id.
- Delete any Activator item and rule you added, by id; stop external producers (brokers, Cribl, SAP replication) and remove the connections you created.
- Never remove a shared connection or a Real-Time hub item you did not create.

## 🔗 Related

- [Real-Time hub](../../../../features/real-time-hub.md)
- [Eventstream connectors and processing](../../../../features/eventstream-connectors-and-processing.md)
- [DeltaFlow eventstreams](../../../../features/deltaflow-eventstreams.md)
- [Real-Time Intelligence](../../../../features/real-time-intelligence.md)
- [Data Activator](../../../../features/data-activator.md)
- [Use case: Manufacturing predictive maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md)
- [Test plan for this demo](TEST_PLAN.md)
- [Intelligence bundle](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `eventstream-sources-processing-destinations`)
