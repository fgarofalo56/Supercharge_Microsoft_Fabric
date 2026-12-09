# 🧪 Test Plan: Capability Refresh Intelligence 02 (business-events)

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (6): `intel-eventstream-schema-registry`, `intel-business-events-publish-eventstream`, `intel-business-events-consume-eventstream`, `intel-business-events-core-and-eventhouse-retention`, `intel-business-events-publish-notebook-udf`, `intel-business-events-publish-activator`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `python scripts/demos/fabric-capability-refresh/intelligence/business-events/generate_sample_inputs.py --out temp/business-events` | `wrote ...` lines, exit 0 |
| 2 | `python scripts/demos/fabric-capability-refresh/intelligence/business-events/local_validation.py` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/intelligence/business-events/local_validation.py --inputs temp/business-events` | same result from the pre-generated files |
| 4 | `python scripts/demos/fabric-capability-refresh/intelligence/business-events/preflight.py` | `PREFLIGHT FAILED`, exit 2 |
| 5 | `python scripts/demos/fabric-capability-refresh/intelligence/business-events/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 2 on 2026-12-04 (seed default):

```text
LOCAL SIMULATION - nothing here ran in Fabric
-- PUBLISH side (no consumer involved)
PASS  publish: 3 schema violations + 1 unknown type rejected
PASS  publish: accepted + rejected == batch size
PASS  publish: all four publisher kinds represented
PASS  publish: unknown event type is never put on the bus
-- CONSUME side (pre-seeded fixture, no publisher run)
PASS  consume: eventstream consumer gets every fixture event
PASS  consume: activator consumer gets only MaintenanceThresholdBreached
PASS  consume: consumer in another region gets nothing
PASS  consume: events from the fixture all validate
-- RECONCILE publish -> bus -> consume
PASS  reconcile: eventstream consumer == published
PASS  reconcile: activator consumer == published MaintenanceThresholdBreached
-- retention, call shape, preview publisher
PASS  retention window keeps all events of a one-day demo
PASS  notebook call uses documented API and parameter order
PASS  the non-existent notification publish API appears nowhere in this group
PASS  activator (preview) publisher is counted separately from GA publishers
PASS  coverage map equals the matrix row ids for the group
PASS  coverage map has all 6 row ids
PASS  README mentions every row id
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note.

- [ ] `intel-eventstream-schema-registry` (GA): Local: three schema violations and one unknown type are rejected. Portal: the schema set lists both event types. Verify: Local `PASS  publish: 3 schema violations + 1 unknown type rejected`.
- [ ] `intel-business-events-publish-eventstream` (GA): Local: accepted + rejected equals batch size and nothing unknown is on the bus. Portal: the valid event is stored, the invalid one is rejected. Verify: Local `PASS  publish: accepted + rejected == batch size`; portal shows one stored event.
- [ ] `intel-business-events-consume-eventstream` (GA): Local: the eventstream consumer reads every fixture event; a consumer in another region reads none. Portal: the event appears in Data preview. Verify: Local `PASS  consume: consumer in another region gets nothing`.
- [ ] `intel-business-events-core-and-eventhouse-retention` (GA): Local: a one-day demo keeps every event (the 30-day value is illustrative only). Portal: events are queryable. Verify: A KQL count on the stored events equals the number you published.
- [ ] `intel-business-events-publish-notebook-udf` (GA): Local: the call text has the documented parameter order and dataVersion v1. Portal: events appear in the stream. Verify: Local `PASS  notebook call uses documented API and parameter order`; portal event count increases by one per call.
- [ ] `intel-business-events-publish-activator` (Public preview): Local: activator publisher is counted separately from the GA publishers. Portal: a rule firing yields one business event. Verify: Local `PASS  activator (preview) publisher is counted separately`.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with Member or Admin on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/intelligence/business-events/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/business-events/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: The cloud smoke test is READ-ONLY (list items in the approved workspace). Event Schema Sets and business events have no REST operation used here. Publish from a notebook, UDF, Eventstream or Activator in the portal, and consume in a separate step. The two are tested **independently**: publishing needs no consumer, and consuming uses an event you published earlier or a seeded one.

Manual checks after the run: the workspace contains no item whose name starts with `smk-` and your run id; the cost shown for the capacity for the period stays within the scope budget; every portal-only capability has its observation recorded in Section 2.
