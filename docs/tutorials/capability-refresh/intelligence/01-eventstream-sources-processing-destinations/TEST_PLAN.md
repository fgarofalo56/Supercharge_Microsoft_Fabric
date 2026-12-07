# 🧪 Test Plan: Capability Refresh Intelligence 01 (eventstream-sources-processing-destinations)

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (29): `intel-eventstream-sources-azure-messaging`, `intel-eventstream-sources-kafka-cloud-streams`, `intel-eventstream-source-mqtt`, `intel-eventstream-source-custom-endpoint`, `intel-eventstream-source-database-cdc`, `intel-eventstream-source-oracle-cdc`, `intel-eventstream-source-fabric-capacity-events`, `intel-eventstream-source-workspace-identity-eventhubs`, `intel-eventstream-source-http-pagination`, `intel-eventstream-custom-connector`, `intel-eventstream-processing-no-code-operators`, `intel-eventstream-processing-sql-operator`, `intel-eventstream-processing-reference-data`, `intel-eventstream-processing-multi-schema-inference`, `intel-eventstream-processing-deltaflow`, `intel-eventstream-processing-large-messages`, `intel-eventstream-destinations-core`, `intel-eventstream-destination-spark-notebook`, `intel-eventstream-activator-rules-in-eventstream`, `intel-eventstream-private-network-connectors`, `intel-eventstream-workspace-private-link-monitoring`, `intel-rth-hub-streams-and-fabric-events`, `intel-eventstream-source-azure-data-explorer`, `intel-eventstream-source-cribl`, `intel-eventstream-source-solace`, `intel-eventstream-source-sap-datasphere`, `intel-eventstream-source-azure-iot-operations`, `intel-eventstream-source-sample-and-weather`, `intel-eventstream-source-capacity-operation-events`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/generate_sample_inputs.py --out temp/eventstream-sources-processing-destinations` | `wrote ...` lines, exit 0 |
| 2 | `python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/local_validation.py` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/local_validation.py --inputs temp/eventstream-sources-processing-destinations` | same result from the pre-generated files |
| 4 | `python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/preflight.py` | `PREFLIGHT FAILED`, exit 2 |
| 5 | `python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 2 on 2026-12-04 (seed default):

```text
LOCAL SIMULATION - nothing here ran in Fabric
PASS  every event validates against the JSON schema
PASS  a corrupted event is rejected by the validator
PASS  event ids are unique
PASS  all 4 source styles present and counts reconcile
PASS  filter operator: hot events found
PASS  manage fields: rename + derive keeps row count
PASS  tumbling 1-minute window: pure Python equals pandas
PASS  SQL operator model equals the filter+count result
PASS  reference join: unknown equipment flagged exactly (EQ-099)
PASS  reference join: enriched rows carry line and criticality
PASS  multi-schema inference: two shapes (v1 without, v2 with vibration)
PASS  DeltaFlow-style flatten: delete removes WO-008, WO-002 closed
PASS  large-message flag finds the oversize events
PASS  destination routing: eventhouse receives all, lakehouse excludes large
PASS  Activator-style rule alerts on transitions, fewer than raw hot events
PASS  connector availability labels match the coverage matrix
PASS  coverage map equals the matrix row ids for the group
PASS  coverage map has all 29 row ids
PASS  README mentions every row id
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note.

- [ ] `intel-eventstream-sources-azure-messaging` (GA): Local: 4 source tags, counts reconcile to the total. Portal: the source node turns healthy and Data preview shows events. Verify: Local `PASS  all 4 source styles present and counts reconcile`; portal Data preview row count above 0.
- [ ] `intel-eventstream-sources-kafka-cloud-streams` (GA): Portal: connection created, Data preview shows records. Per-connector status can differ, so confirm each connector's own page. Verify: Same local source-count check; portal Data preview shows the producing topic's records.
- [ ] `intel-eventstream-source-mqtt` (GA): Portal: the source connects and messages from the test topic appear in Data preview. Verify: Local source-tag check; portal Data preview shows a message you published to the topic.
- [ ] `intel-eventstream-source-custom-endpoint` (GA): Portal: Data preview shows your test events within seconds. Verify: Event count in Data preview equals the number of events you sent.
- [ ] `intel-eventstream-source-database-cdc` (GA): Local: inserts, updates and a delete flatten to 7 current rows. Portal: initial snapshot then change events appear. Verify: Local `PASS  DeltaFlow-style flatten`; portal row for a changed key shows the new value.
- [ ] `intel-eventstream-source-oracle-cdc` (Public preview): Portal: change events for a changed Oracle row appear in Data preview. Verify: A row you changed in Oracle shows up as an event; record the date and preview label.
- [ ] `intel-eventstream-source-fabric-capacity-events` (GA): Portal: the event type appears and a stream can be created from it. Verify: A capacity overview event is visible in Data preview for your capacity.
- [ ] `intel-eventstream-source-workspace-identity-eventhubs` (Public preview): Portal: the connection test succeeds without any stored key. Verify: Data preview shows events; no key or SAS string was entered.
- [ ] `intel-eventstream-source-http-pagination` (Public preview): Portal: more than one page of records arrives. Verify: Record count in Data preview exceeds the first page size.
- [ ] `intel-eventstream-custom-connector` (Public preview): Portal: the custom connector appears as a source option. Verify: Source node healthy; record connector name and date.
- [ ] `intel-eventstream-processing-no-code-operators` (GA): Local: pure Python and pandas window averages are equal. Portal: operator previews show the filtered rows and window averages. Verify: Local `PASS  tumbling 1-minute window: pure Python equals pandas`; portal preview matches a spot check.
- [ ] `intel-eventstream-processing-sql-operator` (GA): Local: sqlite3 result equals the filter+count. Portal: the SQL operator preview returns the same grouped counts. Verify: Local `PASS  SQL operator model equals the filter+count result`.
- [ ] `intel-eventstream-processing-reference-data` (Public preview): Local: EQ-099 has no reference row and is flagged. Portal: enriched columns appear; unmatched rows follow the join type you chose. Verify: Local `PASS  reference join: unknown equipment flagged exactly`.
- [ ] `intel-eventstream-processing-multi-schema-inference` (Public preview): Local: two shapes detected. Portal: both schemas are listed for the stream. Verify: Local `PASS  multi-schema inference`.
- [ ] `intel-eventstream-processing-deltaflow` (Public preview): Local: the flattened table has 7 rows. Portal: analytics-ready tables appear in the Eventhouse. Verify: Local `PASS  DeltaFlow-style flatten`; portal table row count equals source row count.
- [ ] `intel-eventstream-processing-large-messages` (Public preview): Local: events declared oversize are flagged (demo threshold only). Portal: the large event is accepted or rejected as documented. Verify: Local `PASS  large-message flag`; portal event arrives at the Eventhouse.
- [ ] `intel-eventstream-destinations-core` (GA): Local: counts reconcile across destinations. Portal: each destination node shows data flowing and its table row count grows. Verify: Local `PASS  destination routing`; portal row counts equal events sent minus filtered.
- [ ] `intel-eventstream-destination-spark-notebook` (Public preview): Portal: the notebook runs on arriving data. Verify: The notebook run history shows a run per trigger; record the date.
- [ ] `intel-eventstream-activator-rules-in-eventstream` (GA): Local: rule alerts on transitions, fewer than raw hot events. Portal: the rule history lists alerts. Verify: Local `PASS  Activator-style rule alerts on transitions`.
- [ ] `intel-eventstream-private-network-connectors` (GA): Portal: a source behind a private network connects. Verify: Source healthy; keep the network change ticket id out of git.
- [ ] `intel-eventstream-workspace-private-link-monitoring` (Public preview): Portal: monitoring logs for the eventstream appear. Verify: A query on the monitoring database returns eventstream log rows.
- [ ] `intel-rth-hub-streams-and-fabric-events` (GA): Portal: streams you created appear and Fabric events can be subscribed. Verify: Your eventstream's stream is listed with its schema.
- [ ] `intel-eventstream-source-azure-data-explorer` (Public preview): Portal: rows from the ADX table arrive. Verify: Data preview row count matches an `ADX | count` check.
- [ ] `intel-eventstream-source-cribl` (GA): Portal: Cribl events appear in Data preview. Verify: Event count matches the Cribl output count.
- [ ] `intel-eventstream-source-solace` (GA): Portal: messages from the queue or topics appear. Verify: Message count matches the broker's delivered count.
- [ ] `intel-eventstream-source-sap-datasphere` (GA): Portal: replicated rows arrive through the Kafka endpoint. Verify: Row count matches the Replication Flow.
- [ ] `intel-eventstream-source-azure-iot-operations` (GA): Portal: device messages arrive. Verify: Data preview shows messages from the data flow.
- [ ] `intel-eventstream-source-sample-and-weather` (GA): Portal: Data preview shows rows within a minute. Verify: Preview shows rows and the schema.
- [ ] `intel-eventstream-source-capacity-operation-events` (Public preview): Portal: operation-level events arrive. Verify: A capacity operation event is visible in Data preview.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with Member or Admin on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: The cloud smoke test creates ONE empty Eventstream named `smk-eventstream-<run-id>` (Create Item API, long-running), resolves its id by exact name, reads it back and deletes only that id. Every source, operator and destination is portal-only.

Manual checks after the run: the workspace contains no item whose name starts with `smk-` and your run id; the cost shown for the capacity for the period stays within the scope budget; every portal-only capability has its observation recorded in Section 2.
