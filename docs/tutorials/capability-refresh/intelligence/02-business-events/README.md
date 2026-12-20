# 📡 Capability Refresh Intelligence 02: Business Events: Publish and Consume Independently

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Intelligence

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **[Intelligence](../index.md)** › **Business Events: Publish and Consume Independently**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud). Part B lists **portal steps** with expected observations taken from the official articles. 1 of 6 capabilities here are **public preview**; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

A plant wants maintenance facts such as `MaintenanceThresholdBreached` and `WorkOrderClosed` to be first-class events. Teams that publish them (a notebook, a user data function, an eventstream, an Activator rule) must be testable without any consumer, and consumers (an eventstream, Activator) must be testable without any publisher. Synthetic inputs: a schema set with two event types, a 60-event publish batch with 4 deliberate defects, a pre-seeded 40-event bus fixture and three consumers (one in the wrong region).

Use-case page: [Manufacturing predictive maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `intel-eventstream-schema-registry` | Event Schema Registry / Event Schema Sets | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-hub/business-events/business-events-overview) |
| `intel-business-events-publish-eventstream` | Business Events: publish from Eventstream (destination) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-hub/business-events/business-events-event-stream-publisher) |
| `intel-business-events-consume-eventstream` | Business Events: consume in Eventstream via Real-Time Hub (source) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-hub/add-source-business-events) |
| `intel-business-events-core-and-eventhouse-retention` | Business Events core: definition, Event Schema Set, default Eventhouse retention, KQL/dashboard over events | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-hub/business-events/business-events-overview) |
| `intel-business-events-publish-notebook-udf` | Business Events: publish from notebooks and User Data Functions | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-hub/business-events/business-events-overview) |
| `intel-business-events-publish-activator` | Business Events: publish from Activator rules | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-introduction) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | Your capacity region; preview features are not offered everywhere, so confirm each in the portal before starting. Business-event consumers must share the region of the Event Schema Set. |
| SKU | A Fabric capacity (or trial). Business events core and Eventstream publish are GA; Activator as a publisher is preview. |
| License | Fabric license for each person; a trial capacity is acceptable for the scratch workspace. |
| Tenant settings | Ask the tenant admin which settings your capabilities need (names vary and change); this repo never changes tenant settings. |
| Permissions | Contributor or higher on the workspace; the Publish permission on the business event through a data access role for every publishing identity; consumers must be in the same region as the Event Schema Set. |

Tools (local): Python 3.11.5 or later with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; `azure-eventhub` is imported only if you extend `--execute`). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data. A pass here means the logic of the demo is sound; it says nothing about the service.

**Step A1. Generate deterministic inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/business-events/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file (event_schema_set.json, publish_batch.jsonl (60), bus_fixture.jsonl (40), consumers.json (3)); running it twice gives byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/business-events`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/business-events/local_validation.py
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, exit code 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/business-events/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/business-events/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned REST calls each with its documentation link, the portal-only steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test is READ-ONLY (list items in the approved workspace). Event Schema Sets and business events have no REST operation used here. Publish from a notebook, UDF, Eventstream or Activator in the portal, and consume in a separate step. The two are tested **independently**: publishing needs no consumer, and consuming uses an event you published earlier or a seeded one.

To run the cloud smoke test you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/business-events/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/business-events/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script polls with a bounded timeout, retries only 429/503 and deletes only the id it created.

### Portal and query reference

The code below runs **in Fabric only** (a KQL queryset, dashboard or notebook). It is not executed by anything in this repository.

```kusto
// Portal: confirm business events landed in the default Eventhouse (table name varies; read it from the item).
<business-events-table>
| where eventTypeName == "WorkOrderClosed"
| summarize Published = count() by bin(ingestion_time(), 5m)
```

Notebook publisher (Fabric notebook only; documented at [notebookutils business events](https://learn.microsoft.com/fabric/data-engineering/notebookutils/notebookutils-business-events) and [publish business events](https://learn.microsoft.com/fabric/real-time-hub/publish-business-events)):

```python
# RUNS IN A FABRIC NOTEBOOK ONLY. Not executed in this repository.
notebookutils.businessEvents.publish(
    eventSchemaSetWorkspace="<workspace-name>",
    eventSchemaSet="ess-maintenance-demo",
    eventTypeName="WorkOrderClosed",
    eventData={"workOrderId": "WO-9999", "equipmentId": "EQ-001", "durationMin": 30},
    dataVersion="v1",
)
```

A user data function publishes with `FabricBusinessEventsClient.PublishEvent()`; the Activator publish action is preview. Use only these documented routes. After any publish step, verify through the API verification steps in the official publish article, then run the consume test as a separate step.

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `intel-eventstream-schema-registry`: Event Schema Registry / Event Schema Sets

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-hub/business-events/business-events-overview))
- **Mode**: Local simulation + portal
- **Restrictions**: Business-event consumers must be in same region as Event Schema Set; publishing across regions supported.
- **Feature page**: [real-time-hub.md](../../../../features/real-time-hub.md), [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Create an Event Schema Set in the workspace with the two event types in `event_schema_set.json`. Keep the schema set and its consumers in one region.
- **Expect**: Local: three schema violations and one unknown type are rejected. Portal: the schema set lists both event types.
- **Verify**: Local `PASS  publish: 3 schema violations + 1 unknown type rejected`.

#### `intel-business-events-publish-eventstream`: Business Events: publish from Eventstream (destination)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-hub/business-events/business-events-event-stream-publisher))
- **Mode**: Local simulation + portal
- **Restrictions**: Publishing across regions supported; consumer must be in same region as Event Schema Set; private link on source workspace can affect cross-workspace use.
- **Feature page**: [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: PUBLISH test. In an eventstream add a business-event destination bound to the schema set and send a valid and an invalid event. No consumer is attached for this test.
- **Expect**: Local: accepted + rejected equals batch size and nothing unknown is on the bus. Portal: the valid event is stored, the invalid one is rejected.
- **Verify**: Local `PASS  publish: accepted + rejected == batch size`; portal shows one stored event.

#### `intel-business-events-consume-eventstream`: Business Events: consume in Eventstream via Real-Time Hub (source)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-hub/add-source-business-events))
- **Mode**: Local simulation + portal
- **Restrictions**: Consumer item must be in same region as Event Schema Set; events consumed together only if in same Event Schema Set.
- **Feature page**: see Related below
- **Do**: CONSUME test. In a second eventstream add the business events source from Real-Time hub for the same schema set. Seed the stream with one event you published earlier, not a live publisher.
- **Expect**: Local: the eventstream consumer reads every fixture event; a consumer in another region reads none. Portal: the event appears in Data preview.
- **Verify**: Local `PASS  consume: consumer in another region gets nothing`.

#### `intel-business-events-core-and-eventhouse-retention`: Business Events core: definition, Event Schema Set, default Eventhouse retention, KQL/dashboard over events

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-hub/business-events/business-events-overview))
- **Mode**: Local simulation + portal
- **Restrictions**: Workspace private links can affect cross-workspace publishing/consumption.
- **Feature page**: [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Open the default Eventhouse that stores business events and query the stored events. Check its retention policy.
- **Expect**: Local: a one-day demo keeps every event (the 30-day value is illustrative only). Portal: events are queryable.
- **Verify**: A KQL count on the stored events equals the number you published.

#### `intel-business-events-publish-notebook-udf`: Business Events: publish from notebooks and User Data Functions

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-hub/business-events/business-events-overview))
- **Mode**: Local simulation + portal
- **Restrictions**: Publisher status per item type: confirm in Item 2; overview lists Notebook and UDF as publishers without preview label.
- **Feature page**: [real-time-intelligence.md](../../../../features/real-time-intelligence.md), [user-data-functions.md](../../../../features/user-data-functions.md)
- **Do**: PUBLISH test from a Fabric notebook with the documented call, then from a User Data Function with FabricBusinessEventsClient.PublishEvent(). The identity needs the Publish permission through a data access role.
- **Expect**: Local: the call text has the documented parameter order and dataVersion v1. Portal: events appear in the stream.
- **Verify**: Local `PASS  notebook call uses documented API and parameter order`; portal event count increases by one per call.

#### `intel-business-events-publish-activator`: Business Events: publish from Activator rules

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-introduction))
- **Mode**: Local simulation + portal
- **Restrictions**: Preview while Business Events and Eventstream publish are GA.
- **Feature page**: [data-activator.md](../../../../features/data-activator.md)
- **Do**: Preview. In an Activator rule add the Publish business event action. This is the preview publisher; the others are GA.
- **Expect**: Local: activator publisher is counted separately from the GA publishers. Portal: a rule firing yields one business event.
- **Verify**: Local `PASS  activator (preview) publisher is counted separately`.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| Publish fails with an authorization error | Grant the Publish permission through a data access role to the identity that runs the notebook or function. |
| Consumer sees nothing | Check the region (consumer and Event Schema Set must match) and that events are in the same Event Schema Set. |
| Cross-workspace delivery fails | Workspace private links can block cross-workspace publishing and consumption; test inside one workspace first. |
| Event is rejected | Compare the payload to the event type schema; the local simulation shows the same rejection. |

## 💰 Cost bounds

Local simulation costs nothing. Business events are stored in a default Eventhouse, which consumes capacity while it ingests and is queried. Publish tens of events, not thousands; remove the eventstreams when finished. Stay inside `budget_usd_max` (50 or less).

## 🧹 Cleanup

Remove only resource ids you created and wrote down (keep a run log in `temp/`, never in git). Never delete by wildcard or name pattern.

- Local: delete the `--out` folder.
- Delete the Event Schema Set you created, by id, after removing the consumers that reference it.
- Delete the publishing and consuming eventstreams, the Activator rule and the notebook or user data function you created, by id.
- Do not delete the default Eventhouse that stores business events unless you created the workspace for this demo; record its id before removing anything.

## 🔗 Related

- [Real-Time Intelligence (business events)](../../../../features/real-time-intelligence.md)
- [Real-Time hub](../../../../features/real-time-hub.md)
- [User data functions](../../../../features/user-data-functions.md)
- [Data Activator](../../../../features/data-activator.md)
- [Use case: Manufacturing predictive maintenance](../../../../use-cases/manufacturing-predictive-maintenance.md)
- [Test plan for this demo](TEST_PLAN.md)
- [Intelligence bundle](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/intelligence/business-events/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `business-events`)
