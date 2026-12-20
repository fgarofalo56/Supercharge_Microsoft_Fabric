# Data movement 09: Event triggers and schema checks

!!! warning "Not executed in Fabric (as of 2026-12-19)"
    Nothing here ran in a Fabric tenant. Part A is a **simulation** in plain Python over fictional events. The rules it applies are either cited to Microsoft Learn or listed as demo assumptions below. A result in Part A tells you what this demo's rules do, not what Fabric does. Part B and Part C are manual and unverified.

> **Bundle:** [Data movement](../index.md) | **Rows covered:** 3 (1 public preview) | **Verified against official docs:** 2026-12-19 | **Execution evidence:** not-executed-in-fabric

---

## Business use case

A fictional claims office receives files and events from three places. A storage account drops CSV files into a landing container. Pipeline runs for the nightly load succeed or fail. A claims application sends claim events to an eventstream. The team wants to know, before touching a tenant, which of these events starts a pipeline, which raises an alert, and which are dropped by a schema check, and why.

Each event in the fixture goes to one of three engines and comes back with an outcome and a reason. Every engine gets a match, near misses and a malformed event. Near misses are the useful part: a file with the right folder and the wrong type, a succeeded job against a rule for failed jobs, a failed job in another region, and a claim event with one field of the wrong type.

Related pages: [pipeline orchestration and gateways](../06-pipelines-orchestration-gateways/README.md), [business events and schema sets](../../intelligence/02-business-events/README.md), [Activator dashboards and maps](../../intelligence/04-activator-dashboards-maps/README.md) and the [pipeline orchestration feature page](../../../../features/data-factory-pipeline-orchestration.md). This page does not repeat them.

## Capabilities covered

| Row id | Capability | Availability (2026-12-19) | Official source |
|---|---|---|---|
| `dm-pipelines-event-triggers` | Pipeline event triggers (file, job and workspace events) | GA | [Learn](https://learn.microsoft.com/fabric/data-factory/pipeline-runs) |
| `intel-activator-onelake-item-rules` | Activator rules for OneLake items: file events and run-status templates | GA | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/create-manage-rules-onelake) |
| `intel-eventstream-schema-aware-eventstreams` | Schema-aware eventstreams (**preview**) | Public preview | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/schema-aware-eventstreams-overview) |

The pipeline article and the Activator article carry no stage label for the parts used here. On the pipeline article only interval-based schedules and run conditions are marked preview, and the demo does not use them. The stage in the matrix is the stage on the schema-aware article, which says the feature is in preview and can change before general availability.

## Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | None for Part A. Part B needs a capacity that runs pipelines and has Activator and eventstreams. |
| Region | The event consumer (Activator or eventstream) must be in the same region as the event source for job and OneLake events. |
| License | None for the local steps. |
| Tenant settings | Read only. This demo changes none. |
| Permissions | Part A needs none. In Part B use the lowest workspace role that can create a pipeline trigger, an Activator rule or an eventstream, and grant nothing to make a step work. |
| Local tools | Python 3.11.5+. Standard library only. |

## How this walkthrough is organised

1. **Part A (local simulation, runs on your laptop).** Generate the fixture, run all 18 events through the three engines, read the table.
2. **Part B (Fabric portal, manual).** One section per matrix row (`P-01` to `P-03`) with steps, expected observations, and a rollback. Not executed in Fabric.
3. **Part C (cloud smoke test).** A dry run that prints a plan. It has no mutating operation.

**Approval rule.** `cloud_smoke.py` makes no call and changes nothing. `--execute` needs `--scope-file` and then refuses, because `MUTATIONS` is empty.

---

## Part A: Local simulation (no Fabric, no network)

!!! note "Simulation, not Fabric"
    The engines in `event_rules.py` are written for this demo. Passing here means the demo rules behave as written.

**Step A1: generate the inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/generate_sample_inputs.py --out <out-dir>
```

Expected: `events.jsonl`, `rules.json` and `manifest.json` are written, identical on every run. No environment variable is needed.

**Step A2: run the local assertions.**

```bash
python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/local_validation.py --inputs <out-dir>
```

Expected: first line `LOCAL SIMULATION - not executed in Fabric (as of 2026-12-19)`, one line per event, `PASS` for the three row ids, `PASS  README mentions all 3 row ids and every rule constant`, exit 0. The script checks the outcome and the reason of all 18 events.

**Step A3: preflight and dry run.** Preflight exits 2 when nothing is configured. The smoke script prints its plan.

```bash
python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/preflight.py
python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/cloud_smoke.py
```

### The events and the rules

An event is a JSON object with the CloudEvents attributes `specversion`, `id`, `source`, `type` and `data`. Learn says only that events use the CloudEvents format and lists the top-level properties of a storage event. The demo treats the four attributes `specversion`, `id`, `source` and `type` as required, which is the CloudEvents specification and not a Learn statement. An event that lacks one is `malformed` and no rule looks at it.

#### Pipeline trigger (`PT-RULE-1`)

The rule listens for `Microsoft.Storage.BlobCreated`, in container `landing`, under the folder prefix `claims/`, for files ending in `.csv`.

| Case | Event | Outcome | Reason |
|---|---|---|---|
| PT-01 | created `landing/claims/2026/jan.csv` | fired | type, container, folder and file type match; FileName=jan.csv FolderName=claims/2026 |
| PT-02 | created `landing/claims/2026/jan.json` | not fired | file type .json is not .csv |
| PT-03 | created `archive/claims/2026/jan.csv` | not fired | container archive is not landing |
| PT-04 | `Microsoft.Storage.BlobDeleted` for the same file | not fired | event type Microsoft.Storage.BlobDeleted is not Microsoft.Storage.BlobCreated |
| PT-05 | no `type` attribute | malformed | missing required CloudEvents attribute: type |

#### Activator rule (`AR-RULE-1`)

The rule is the "process fails" template for one pipeline: event `Microsoft.Fabric.JobEvents.ItemJobFailed`, item `00000000-0000-0000-0000-0000000000a1`, consumer region `westus2`.

| Case | Event | Outcome | Reason |
|---|---|---|---|
| AR-01 | failed job, same item, `westus2` | fired | event type, region and item match |
| AR-02 | succeeded job (`ItemJobSucceeded`) | not fired | event type is not ItemJobFailed |
| AR-03 | failed job, source in `eastus2` | not fired | event source region eastus2 is not the rule region westus2; cross-region event configuration is not supported |
| AR-04 | failed job, another item | not fired | event is for a different item than the rule item |
| AR-05 | no `id` attribute | malformed | missing required CloudEvents attribute: id |

#### Schema-aware eventstream (preview)

!!! warning "Preview"
    Schema-aware eventstreams are in **public preview** and can change before general availability. You choose the schema-aware experience when you create an eventstream; an existing eventstream cannot be switched.

The source `/sources/claims-app` is associated with the schema set `claims-set`, which holds two schemas: `northwind.claims.ClaimSubmitted.v1` (`claimId` string, `amount` number, optional `currency` string) routed to `Eventhouse eh-claims`, and `northwind.claims.ClaimAdjusted.v1` (`claimId` string, `delta` number) routed to `Lakehouse lh-adjustments`. Another source has no schema set.

| Case | Event | Outcome | Reason |
|---|---|---|---|
| SE-01 | ClaimSubmitted, fields correct | accepted, to `Eventhouse eh-claims` | event conforms to ClaimSubmitted |
| SE-02 | ClaimAdjusted, fields correct | accepted, to `Lakehouse lh-adjustments` | event conforms to ClaimAdjusted |
| SE-03 | ClaimSubmitted with `amount` as text | dropped | field amount is string, schema says number |
| SE-04 | a type that is not in the set | dropped | ce-type northwind.claims.ClaimVoided.v1 is not one of the schemas in claims-set |
| SE-05 | ClaimSubmitted without `amount` | dropped | required field amount is missing |
| SE-06 | ClaimSubmitted with an extra field | accepted, to `Eventhouse eh-claims` | event conforms to ClaimSubmitted |
| SE-07 | event from the source with no schema set | untyped pass-through | source has no schema set, so the event stays untyped and flows through |
| SE-08 | no `type` attribute | malformed | missing required CloudEvents attribute: type |

### What Microsoft Learn says, and what this demo assumes

The overview also describes classified events, a third category beside schematized and untyped events. The demo does not simulate them.

Learn was read on 2026-12-19. The first table lists the rules the simulation takes from Learn. The second lists what Learn does not say, and what the demo does in its place.

| Rule in the simulation | Source |
|---|---|
| Pipelines can be triggered from file events, job events and workspace events. The filter works on the Subject field: folder name, file name, file type and container. | [Pipeline runs](https://learn.microsoft.com/fabric/data-factory/pipeline-runs) |
| `Microsoft.Storage.BlobCreated` is an example event type, and the Subject has the form `/blobServices/default/containers/<container>/blobs/<path>`. | same, event property table |
| Trigger parameters such as `@pipeline()?.TriggerEvent?.FileName` come from the Subject and Topic fields and are null on a manual run. | same |
| The failed-process template uses the Job events source and the event `Microsoft.Fabric.JobEvents.ItemJobFailed` for one item. | [Activator rules for OneLake items](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/create-manage-rules-onelake) |
| The event consumer must be in the same region as the event source. Cross-region event configuration is not supported for this event group. | same |
| Once a source is associated with an event schema set, every event must conform to one of the schemas. Nonconforming events are dropped and the errors appear in the eventstream runtime logs. A source without a schema set stays untyped and flows through. | [Use schemas in eventstreams](https://learn.microsoft.com/fabric/real-time-intelligence/schema-sets/use-event-schemas) |
| Schematized events use CloudEvents, and the `ce-type` header identifies the registered type. | same, and the [overview (preview)](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/schema-aware-eventstreams-overview) |

#### What Microsoft Learn does not say

| Topic | What the demo does | Status |
|---|---|---|
| Operators on the Subject filter | Exact prefix match on the folder, exact suffix match on the file type, exact match on the container | Demo assumption |
| The full list of event types | Uses `BlobCreated`, `BlobDeleted`, `ItemJobFailed` and `ItemJobSucceeded` only | Demo assumption |
| How `FileName` and `FolderName` are cut from the Subject | The last path segment is the file name, the rest is the folder | Demo assumption |
| The payload of a job event | Item id in `data.itemId`, region in `data.sourceRegion` | Demo assumption |
| Required attributes of an event | `specversion`, `id`, `source`, `type`, taken from the CloudEvents specification | Demo assumption |
| What the service does with an event that has no `type` | Reports it as malformed and evaluates no rule | Demo assumption |
| Whether the `ce-type` header is the CloudEvents `type` attribute | Treated as the same value | Demo assumption |
| The schema language | A small JSON shape: field name, type, required | Demo assumption |
| Extra fields in a conforming event | Accepted without checking | Demo assumption |
| Which destination each schema reaches | Chosen in the demo | Demo assumption |
| What happens to an event whose type is in no schema | Dropped, because Learn says every event must conform to one of the associated schemas | Reading of Learn, not a quoted rule |

---

## Part B: Fabric portal walkthrough (manual, not executed)

### P-01. Pipeline event triggers (`dm-pipelines-event-triggers`)

**Availability:** GA, verified 2026-12-19 ([official article](https://learn.microsoft.com/fabric/data-factory/pipeline-runs)). **Execution:** not executed in Fabric. **Minimum role:** one that can edit the pipeline and create an Activator item in the workspace.

**Steps:**

1. Open a test pipeline and select **Trigger** on the Home ribbon.
2. In the **Set alert** panel choose OneLake events or Azure Blob events and pick the source. An eventstream item is created in the workspace for Azure Blob events.
3. Choose the event types and filter the Subject by container, folder and file type as in `PT-RULE-1`.
4. Name the trigger (it is saved as a Reflex item) and create it.
5. Drop one matching file and one file with the wrong type, and compare with PT-01 and PT-02.

**Expected observations:** a run for the matching file only. In the pipeline, `@pipeline()?.TriggerEvent?.FileName` has a value for the triggered run and is null for a manual run.

**Rollback:** delete the trigger from **Triggers > View triggers**, or delete the Reflex item, and remove the test files.

**Verification:** local, `PASS  dm-pipelines-event-triggers`. Portal: tick **P-01** in the [test plan](TEST_PLAN.md#2-portal-manual-validation).

### P-02. Activator rules for OneLake items (`intel-activator-onelake-item-rules`)

**Availability:** GA, verified 2026-12-19 ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/create-manage-rules-onelake)). **Execution:** not executed in Fabric. **Minimum role:** one that can create rules on the item and an Activator item.

**Steps:**

1. Hover over a test pipeline in OneLake, select **...** and then **Create and manage rules**.
2. Select **Add rule** and the template for a failed process. Check that the source is Job events and the event is `Microsoft.Fabric.JobEvents.ItemJobFailed`.
3. Set an action you can see, such as an email to yourself, and save the rule to an Activator item.
4. Make the pipeline fail once and succeed once.

**Expected observations:** an alert for the failed run only (AR-01 and AR-02). The rule must be in the same region as the item. If it is not, the portal does not support the configuration (AR-03).

**Rollback:** stop the rule with its toggle, then delete it from the **Rules** pane.

**Verification:** local, `PASS  intel-activator-onelake-item-rules`. Portal: tick **P-02**.

### P-03. Schema-aware eventstreams, preview (`intel-eventstream-schema-aware-eventstreams`)

**Preview.** This row is in public preview as of 2026-12-19 ([overview](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/schema-aware-eventstreams-overview)). Behaviour can change before general availability. **Execution:** not executed in Fabric. **Minimum role:** one that can create an eventstream and an event schema set.

**Steps:**

1. Create a **new** eventstream and select the schema-aware option. It cannot be turned on for an existing eventstream.
2. Register the two schemas in an event schema set. Associate a supported source, such as a custom app, with the set.
3. Send one conforming event, one with a wrong field type and one with an unregistered `ce-type`.
4. Open the source node, then **Runtime logs**, and filter for schema validation errors.
5. Pick a supported destination (Eventhouse, Lakehouse, custom endpoint or derived stream) and choose the schema in the **Input schema** list.

**Expected observations:** the conforming event reaches the destination, the other two do not, and the runtime logs show validation errors for them (SE-01, SE-03, SE-04). A source with no schema set keeps flowing as untyped events (SE-07). The portal's exact message text is not given on Learn, so record what you see.

**Rollback:** delete the eventstream and the schema set you created.

**Verification:** local, `PASS  intel-eventstream-schema-aware-eventstreams (preview)`. Portal: tick **P-03**.

---

## Part C: Cloud smoke test

Not executed in Fabric. Working directory: repository root.

1. `python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/preflight.py` exits 0 only when `FABRIC_TENANT_ID` and `FABRIC_WORKSPACE_ID` are set to GUIDs.
2. `python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/cloud_smoke.py` prints the plan and exits 0. It contacts nothing.
3. `--execute` needs `--scope-file` and then refuses. There is no mutating operation.

### Error recovery

| Symptom | Likely cause | Recovery |
|---|---|---|
| `PREFLIGHT FAILED` | Missing or malformed variable | Set the named variable; ids must be GUIDs. Nothing was contacted. |
| `local_validation.py` exits 2 | Inputs not generated | Run Step A1 first. |
| `FAIL PT-02: reason ...` | The fixture or `event_rules.py` changed without `EXPECTED` | Update the three together. |
| The trigger does not fire in the portal | Subject filter does not match, or the event source is another type | Compare the Subject with the filter; check the event types you selected. |
| The rule is rejected | Source and consumer in different regions | Move the Activator item to the region of the source. |
| Events vanish in a schema-aware eventstream | They do not conform to a schema of the source | Read the runtime logs of the source node. |

### Cost bounds

The simulation is free and makes no call. A portal run uses capacity for a short pipeline run, one Activator item and one eventstream. Stop the rule and delete the eventstream when done.

### Cleanup

Nothing is created in Fabric by the scripts. Delete the local `<out-dir>`. Remove any trigger, rule, eventstream, schema set and test file you created in Part B.

---

## Sample inputs

See `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/sample_inputs/README.md` for the recipe. The committed fixture is `fixtures/events.jsonl`.

## Related

- [Data movement bundle index](../index.md) | [Test plan](TEST_PLAN.md)
- Scripts: `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
