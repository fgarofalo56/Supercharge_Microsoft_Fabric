# 🧪 Test Plan: Capability Refresh Intelligence 04 (activator-dashboards-maps)

> **Last Updated**: 2026-12-04 | **Walkthrough**: [README](README.md)

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Section 1 runs locally and is deterministic. Section 2 is a manual portal checklist. Section 3 describes a cloud smoke test that has **not** been executed.

Row ids covered (15): `intel-activator-core-rules-objects`, `intel-activator-stateful-conditions`, `intel-activator-fabric-item-actions`, `intel-activator-query-visibility-and-sources`, `intel-activator-warehouse-sql-query-rules`, `intel-activator-rule-management-catalog-parameters`, `intel-realtime-dashboard-core`, `intel-realtime-dashboard-visuals-kpi-timeseries`, `intel-realtime-dashboard-ontology-source`, `intel-maps-core-eventhouse-lakehouse-layers`, `intel-maps-external-feature-services-oap`, `intel-anomaly-detection-rti`, `intel-anomaly-detection-set-alerts`, `intel-rti-copilot-kql-dashboards`, `intel-eventstream-source-anomaly-events`.

## 1. Local deterministic validation

Working directory: repository root. No credentials, no network.

| Step | Command | Expected |
|------|---------|----------|
| 1 | `python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/generate_sample_inputs.py --out temp/activator-dashboards-maps` | `wrote ...` lines, exit 0 |
| 2 | `python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/local_validation.py` | all `PASS`, ends `OK: 0 failing check(s)`, exit 0 |
| 3 | `python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/local_validation.py --inputs temp/activator-dashboards-maps` | same result from the pre-generated files |
| 4 | `python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/preflight.py` | `PREFLIGHT FAILED`, exit 2 |
| 5 | `python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/cloud_smoke.py` | `[DRY-RUN]` plan, exit 0, no network |

Captured output of step 2 on 2026-12-04 (seed default):

```text
LOCAL SIMULATION - nothing here ran in Fabric
-- Activator rules (stateful, deterministic stream)
PASS  threshold >90: TX-02 fires on each of 5 readings
PASS  BECOMES >90: fires once at the transition, not on every reading
PASS  INCREASES by >=10: four step-ups
PASS  EXIT RANGE 40-85: fires once per departure
PASS  heartbeat: silent TX-04 detected once, at minute 69
PASS  3 readings >85 within 5 minutes: TX-01 at 32 and TX-02 at 52, once each
-- Warehouse SQL query rule (sqlite3 stand-in)
PASS  scheduled query rule returns only TX-02
PASS  query-shaped source and event-shaped source agree on who breached
-- Real-Time Dashboard tiles
PASS  KPI tile (parameter TX-02) equals sqlite max
PASS  time-series tile: 24 five-minute bins, peak bin is 50
PASS  changing the parameter changes the KPI
PASS  dashboard definition has a KPI and a time-series tile bound to the parameter
-- Map layers
PASS  GeoJSON is a FeatureCollection with 5 points and 1 polygon
PASS  coordinates are valid lon/lat
PASS  point-in-polygon: only TX-05 is outside the territory
PASS  nearest asset to TX-02 is TX-01
PASS  only eventhouse-layer features can carry Activator alerts in this model
-- Anomaly detection and alert hand-off
PASS  z-score detector flags TX-02 at minute 50 and nothing before minute 30
PASS  no false positives on the quiet device TX-04 before its gap
PASS  anomaly events stream reconciles with alerts (count and order-free)
-- Ontology source and coverage
PASS  ontology entity counts match the transformer fleet
PASS  coverage map equals the matrix row ids for the group
PASS  coverage map has all 15 row ids
PASS  README mentions every row id
OK: 0 failing check(s)
```

## 2. Portal manual validation

Tick each item only after you observed it. Record the date, tenant (not the tenant id in git) and a note.

- [ ] `intel-activator-core-rules-objects` (GA): Local: TX-02 fires on each of 5 readings. Portal: the rule history lists alerts for TX-02 only. Verify: Local `PASS  threshold >90`.
- [ ] `intel-activator-stateful-conditions` (GA): Local: BECOMES fires once, 4 step-ups, 3 departures, one heartbeat at minute 69, 2 bursts. Portal: the rule history matches those counts for the replayed data. Verify: Local `PASS  BECOMES`, `INCREASES`, `EXIT RANGE`, `heartbeat`, `3 readings >85` lines.
- [ ] `intel-activator-fabric-item-actions` (GA): Portal: the item run starts when the rule fires. Verify: The run history of the target item shows one run per alert.
- [ ] `intel-activator-query-visibility-and-sources` (GA): Local: query-shaped and event-shaped sources agree on who breached. Portal: both rules name TX-02. Verify: Local `PASS  query-shaped source and event-shaped source agree`.
- [ ] `intel-activator-warehouse-sql-query-rules` (Public preview): Local: the sqlite3 stand-in returns only TX-02. Portal: the scheduled rule fires for TX-02. Verify: Local `PASS  scheduled query rule returns only TX-02`.
- [ ] `intel-activator-rule-management-catalog-parameters` (Public preview): Portal: rules are listed centrally and a parameter changes the threshold. Verify: Change the parameter and watch the alert count change; record the date.
- [ ] `intel-realtime-dashboard-core` (GA): Local: changing the parameter changes the KPI. Portal: the tiles follow the parameter. Verify: Local `PASS  changing the parameter changes the KPI`.
- [ ] `intel-realtime-dashboard-visuals-kpi-timeseries` (GA): Local: KPI equals sqlite max and the series has 24 five-minute bins. Portal: tiles show 95 and a peak at the 50 minute bin. Verify: Local `PASS  KPI tile` and `time-series tile` lines.
- [ ] `intel-realtime-dashboard-ontology-source` (Public preview): Portal: a tile renders from ontology entities. Verify: Entity count on the tile equals the ontology's Transformer count (5).
- [ ] `intel-maps-core-eventhouse-lakehouse-layers` (GA): Local: 5 points and 1 polygon, only TX-05 outside the territory. Portal: the layers render and TX-05 is outside. Verify: Local `PASS  point-in-polygon: only TX-05 is outside the territory`.
- [ ] `intel-maps-external-feature-services-oap` (Public preview): Portal: the layer renders or is blocked by OAP as configured. Activator alerts work only on Eventhouse layers. Verify: Record whether the layer rendered; leave OAP unchanged.
- [ ] `intel-anomaly-detection-rti` (Public preview): Local: the rolling z-score flags TX-02 at minute 50 and nothing before minute 30. Portal: the detector marks the overload window. Verify: Local `PASS  z-score detector flags TX-02 at minute 50`.
- [ ] `intel-anomaly-detection-set-alerts` (Public preview): Local: anomaly events reconcile with alerts. Portal: an anomaly produces one Activator alert. Verify: Local `PASS  anomaly events stream reconciles with alerts`.
- [ ] `intel-rti-copilot-kql-dashboards` (GA): Portal: Copilot returns KQL you can run and edit. Verify: The generated KQL returns TX-02 as the highest load (95); check it yourself.
- [ ] `intel-eventstream-source-anomaly-events` (Public preview): Local: anomaly events form a stream with one record per detection. Portal: events arrive in Data preview. Verify: Local `PASS  anomaly events stream reconciles with alerts`.

## 3. Cloud smoke test: not executed in Fabric

**Status: not executed in Fabric.** No result in this repository comes from a Fabric run.

Prerequisites:

1. An approved scratch workspace and capacity, named in a scope file (`workspace_id`, `capacity_id`, `budget_usd_max` of 50 or less, `approved_by`, `expires_utc`). Approval comes from the capacity owner, not from this repo.
2. `FABRIC_WORKSPACE_ID` equal to the scope file's workspace, and `DEMO_RUN_ID` (4-12 lowercase letters or digits).
3. `az login` (or another credential `azure-identity` `DefaultAzureCredential` can use) for an identity with Member or Admin on that workspace.

Procedure (from the repository root):

```bash
python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Expected: The cloud smoke test is READ-ONLY (list items in the approved workspace). Activator rules, Real-Time dashboards, maps and anomaly detectors are portal-only; no REST operation is used for them here.

Manual checks after the run: the workspace contains no item whose name starts with `smk-` and your run id; the cost shown for the capacity for the period stays within the scope budget; every portal-only capability has its observation recorded in Section 2.
