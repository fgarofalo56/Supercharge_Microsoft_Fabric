# 📡 Capability Refresh Intelligence 04: Activator, Real-Time Dashboards, Maps and Anomaly Detection

> **Last Updated**: 2026-12-04 | **Version**: 1.0
> **Status**: 🚧 Authored, not executed in Fabric | **Bundle**: Intelligence

> **🏠 [Home](../../../../index.md)** › **📖 Capability refresh** › **[Intelligence](../index.md)** › **Activator, Real-Time Dashboards, Maps and Anomaly Detection**

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Nothing in this walkthrough has been run against a Fabric tenant. Part A is a **local simulation** (plain Python, no cloud). Part B lists **portal steps** with expected observations taken from the official articles. 6 of 15 capabilities here are **public preview**; each carries its own label below. A page badge or a passing local check is not evidence that a capability works in your tenant.

---

## 🎯 Business use case

A grid operator watches 5 transformers. Rules must fire once on a transition rather than on every reading, catch a transformer that goes silent, show the same numbers on a dashboard and a map, and flag unusual load without hand-set limits. Synthetic inputs: 580 per-minute readings with injected patterns (burst, sustained overload, drop, silence, step change), 5 fictional point locations plus a territory polygon, a dashboard definition and an ontology summary.

Use-case page: [Energy grid analytics](../../../../use-cases/energy-grid-analytics.md).

## 🏷️ Availability at a glance (verified 2026-12-04)

| Row id | Capability | Availability | Official source |
|--------|------------|--------------|-----------------|
| `intel-activator-core-rules-objects` | Activator: eventstream-based objects, properties, rules and notifications (email, Teams) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-introduction) |
| `intel-activator-stateful-conditions` | Activator stateful conditions (BECOMES, INCREASES, EXIT RANGE, heartbeat) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-rules-overview) |
| `intel-activator-fabric-item-actions` | Activator actions: pipelines, notebooks, Spark jobs, dataflows, UDFs, copy jobs | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-introduction) |
| `intel-activator-query-visibility-and-sources` | Activator query visibility (KQL/SQL) and Power BI report/Real-Time Dashboard alerts | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-get-data-power-bi) |
| `intel-activator-warehouse-sql-query-rules` | Activator rules on Fabric Data Warehouse SQL queries | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/set-alerts-warehouse-sql-query) |
| `intel-activator-rule-management-catalog-parameters` | Activator rule management hub, rules from catalog/workspace, parameter passing | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-introduction) |
| `intel-realtime-dashboard-core` | Real-Time Dashboards: tiles, parameters, live refresh, create from queryset/Copilot | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/dashboard-real-time-create) |
| `intel-realtime-dashboard-visuals-kpi-timeseries` | Real-Time Dashboard visuals: KPI (GA), richer visuals (GA), time series (preview), AI custom visual builder (preview) | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/dashboard-visuals-customize) |
| `intel-realtime-dashboard-ontology-source` | Ontology as Real-Time Dashboard source | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/dashboard-real-time-create) |
| `intel-maps-core-eventhouse-lakehouse-layers` | Fabric Maps: map item, lakehouse/eventhouse/ontology layers, data-driven styling, tilesets | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/map/about-maps) |
| `intel-maps-external-feature-services-oap` | Fabric Maps: external feature services (preview), maps in Real-Time Dashboards (preview), workspace OAP for Maps (preview), Activator alerts from maps | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/map/about-activator-alerts) |
| `intel-anomaly-detection-rti` | Anomaly detection in Real-Time Intelligence (no-code detector on Eventhouse tables) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/anomaly-detection) |
| `intel-anomaly-detection-set-alerts` | Set alerts from Anomaly Detector (Activator) | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/anomaly-detection) |
| `intel-rti-copilot-kql-dashboards` | Copilot for Real-Time Intelligence: NL to KQL, dashboard generation and exploration | **GA** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/copilot-real-time-intelligence) |
| `intel-eventstream-source-anomaly-events` | Eventstream Anomaly Detection events source | **Public preview** | [Learn](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-anomaly-events) |

Preview rows are labelled preview everywhere on this page. None is presented as generally available, and none is advertised as runnable until you confirm it in your own tenant.

## ✅ Prerequisites

| Item | Requirement |
|------|-------------|
| Region | Your capacity region; preview features are not offered everywhere, so confirm each in the portal before starting. Business-event consumers must share the region of the Event Schema Set. |
| SKU | A Fabric capacity (or trial). Maps need their tenant settings (including Azure Maps); anomaly detection is preview and billed; Copilot rows need Copilot tenant settings. |
| License | Fabric license for each person; a trial capacity is acceptable for the scratch workspace. |
| Tenant settings | Ask the tenant admin which settings your capabilities need (names vary and change); this repo never changes tenant settings. |
| Permissions | Contributor or higher on the workspace; permission to the Eventhouse or Warehouse the rule reads; an email address you own for notifications. |

Tools (local): Python 3.10 or 3.11 with the project dependencies (`pyyaml`, `pandas`, `azure-identity`; `azure-eventhub` is imported only if you extend `--execute`). Run every command from the **repository root** (the folder that contains `scripts/` and `docs/`).

---

## 🧪 Part A: Local simulation (NOT Fabric)

Everything in Part A is a teaching model on synthetic data. A pass here means the logic of the demo is sound; it says nothing about the service.

**Step A1. Generate deterministic inputs.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/generate_sample_inputs.py --out <out-dir>
```

Expected: one `wrote ...` line per file (transformer_readings.csv (580), substations.geojson, dashboard_def.json, ontology_entities.json); running it twice gives byte-identical files (seeded). `<out-dir>` is any scratch folder, for example `temp/activator-dashboards-maps`.

**Step A2. Run the local validation.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/local_validation.py
```

Expected: every line starts with `PASS`, the last line is `OK: 0 failing check(s)`, exit code 0. A `FAIL` line names the check; fix the cause, never the expected value.

**Step A3. Confirm preflight refuses an unconfigured run.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/preflight.py
```

Expected: `PREFLIGHT FAILED` with a bullet per missing item and exit code 2. No network call is made.

**Step A4. See the cloud plan without running it.** Working directory: repository root.

```bash
python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/cloud_smoke.py
```

Expected: `[DRY-RUN]`, the planned REST calls each with its documentation link, the portal-only steps, and exit code 0. Nothing is sent.

---

## ☁️ Part B: Fabric and portal steps (not executed)

The cloud smoke test is READ-ONLY (list items in the approved workspace). Activator rules, Real-Time dashboards, maps and anomaly detectors are portal-only; no REST operation is used for them here.

To run the cloud smoke test you need an approved scope. Create a scope file **outside the repository** (it names your own ids and must not be committed):

```json
{"workspace_id": "<workspace-guid>", "capacity_id": "<capacity-guid>", "budget_usd_max": 20, "approved_by": "<approver-role>", "expires_utc": "<ISO-8601 time>"}
```

Then, from the repository root, after setting `FABRIC_WORKSPACE_ID=<workspace-guid>` and `DEMO_RUN_ID=<run-id>`:

```bash
python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/preflight.py --scope-file <scope-file>
python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/cloud_smoke.py --execute --scope-file <scope-file> --run-id <run-id>
```

Do this only with explicit approval for that workspace, capacity and budget. The script polls with a bounded timeout, retries only 429/503 and deletes only the id it created.

### Portal and query reference

The code below runs **in Fabric only** (a KQL queryset, dashboard or notebook). It is not executed by anything in this repository.

```kusto
// Real-Time dashboard tiles (parameter: _TransformerId, default TX-02). Same logic as dashboard_def.json.
Readings | where TransformerId == _TransformerId | summarize MaxLoad = max(LoadPct)
Readings | where TransformerId == _TransformerId | summarize AvgLoad = avg(LoadPct) by bin(Minute, 5)
// Anomaly view (portal): decompose-based detection on the same series.
Readings | where TransformerId == _TransformerId
| make-series Load = avg(LoadPct) on Minute step 1 by TransformerId
| extend (Flag, Score, Baseline) = series_decompose_anomalies(Load, 3.0)
```

### Per-capability steps

Each section states the mode, what to do, what you should observe and how to verify. Where a portal screen is not described in the official article the step says so: record what you see instead of trusting this page.

#### `intel-activator-core-rules-objects`: Activator: eventstream-based objects, properties, rules and notifications (email, Teams)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-introduction))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: [data-activator.md](../../../../features/data-activator.md)
- **Do**: Create an Activator on the Eventhouse query or eventstream, define the object TransformerId, a property LoadPct and a rule LoadPct above 90 with an email notification to yourself.
- **Expect**: Local: TX-02 fires on each of 5 readings. Portal: the rule history lists alerts for TX-02 only.
- **Verify**: Local `PASS  threshold >90`.

#### `intel-activator-stateful-conditions`: Activator stateful conditions (BECOMES, INCREASES, EXIT RANGE, heartbeat)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-rules-overview))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: [data-activator.md](../../../../features/data-activator.md)
- **Do**: Create rules BECOMES above 90, INCREASES by 10, EXIT RANGE 40 to 85, no-data (heartbeat) after 10 minutes and a count rule (3 in 5 minutes).
- **Expect**: Local: BECOMES fires once, 4 step-ups, 3 departures, one heartbeat at minute 69, 2 bursts. Portal: the rule history matches those counts for the replayed data.
- **Verify**: Local `PASS  BECOMES`, `INCREASES`, `EXIT RANGE`, `heartbeat`, `3 readings >85` lines.

#### `intel-activator-fabric-item-actions`: Activator actions: pipelines, notebooks, Spark jobs, dataflows, UDFs, copy jobs

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-introduction))
- **Mode**: Portal (manual)
- **Restrictions**: Publish business event action is preview.
- **Feature page**: [data-activator.md](../../../../features/data-activator.md)
- **Do**: Add an action that runs a Fabric item (pipeline, notebook, Spark job, dataflow or UDF) to a rule. The Publish business event action is preview.
- **Expect**: Portal: the item run starts when the rule fires.
- **Verify**: The run history of the target item shows one run per alert.

#### `intel-activator-query-visibility-and-sources`: Activator query visibility (KQL/SQL) and Power BI report/Real-Time Dashboard alerts

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-get-data-power-bi))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: [data-activator.md](../../../../features/data-activator.md)
- **Do**: Compare a rule on a KQL or SQL query with a rule on the event stream and with a Power BI or Real-Time Dashboard source.
- **Expect**: Local: query-shaped and event-shaped sources agree on who breached. Portal: both rules name TX-02.
- **Verify**: Local `PASS  query-shaped source and event-shaped source agree`.

#### `intel-activator-warehouse-sql-query-rules`: Activator rules on Fabric Data Warehouse SQL queries

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/set-alerts-warehouse-sql-query))
- **Mode**: Local simulation + portal
- **Restrictions**: Scheduled query rules consume capacity; see activator-query-frequency.
- **Feature page**: see Related below
- **Do**: Preview. Create a rule on a Fabric Data Warehouse SQL query on a schedule. Scheduled query rules consume capacity, so use the longest interval you can tolerate.
- **Expect**: Local: the sqlite3 stand-in returns only TX-02. Portal: the scheduled rule fires for TX-02.
- **Verify**: Local `PASS  scheduled query rule returns only TX-02`.

#### `intel-activator-rule-management-catalog-parameters`: Activator rule management hub, rules from catalog/workspace, parameter passing

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-introduction))
- **Mode**: Portal (manual)
- **Restrictions**: Grouped enhancement row (three preview items).
- **Feature page**: see Related below
- **Do**: Preview. Use the rule management hub, create a rule from the catalog or workspace and use rule parameters.
- **Expect**: Portal: rules are listed centrally and a parameter changes the threshold.
- **Verify**: Change the parameter and watch the alert count change; record the date.

#### `intel-realtime-dashboard-core`: Real-Time Dashboards: tiles, parameters, live refresh, create from queryset/Copilot

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/dashboard-real-time-create))
- **Mode**: Local simulation + portal
- **Restrictions**: none observed
- **Feature page**: [real-time-hub.md](../../../../features/real-time-hub.md), [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Create a Real-Time dashboard on the Eventhouse, add the TransformerId parameter and the two tiles from the KQL block, set auto refresh.
- **Expect**: Local: changing the parameter changes the KPI. Portal: the tiles follow the parameter.
- **Verify**: Local `PASS  changing the parameter changes the KPI`.

#### `intel-realtime-dashboard-visuals-kpi-timeseries`: Real-Time Dashboard visuals: KPI (GA), richer visuals (GA), time series (preview), AI custom visual builder (preview)

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/dashboard-visuals-customize))
- **Mode**: Local simulation + portal
- **Restrictions**: Split by visual: KPI GA; richer visuals GA; Time Series Visualization and AI custom visual builder public-preview. Grouped; availability shown is the GA half.
- **Feature page**: see Related below
- **Do**: Add a KPI tile (GA) and a time series chart. The Time Series Visualization and the AI custom visual builder are preview; label them as such.
- **Expect**: Local: KPI equals sqlite max and the series has 24 five-minute bins. Portal: tiles show 95 and a peak at the 50 minute bin.
- **Verify**: Local `PASS  KPI tile` and `time-series tile` lines.

#### `intel-realtime-dashboard-ontology-source`: Ontology as Real-Time Dashboard source

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/dashboard-real-time-create))
- **Mode**: Portal (manual)
- **Restrictions**: Requires ontology (preview) item.
- **Feature page**: see Related below
- **Do**: Preview. Needs an ontology (preview) item. Add it as a dashboard source and bind a tile.
- **Expect**: Portal: a tile renders from ontology entities.
- **Verify**: Entity count on the tile equals the ontology's Transformer count (5).

#### `intel-maps-core-eventhouse-lakehouse-layers`: Fabric Maps: map item, lakehouse/eventhouse/ontology layers, data-driven styling, tilesets

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/map/about-maps))
- **Mode**: Local simulation + portal
- **Restrictions**: RTI tutorial intro still mentions enabling maps preview setting (stale boilerplate vs newer whats-new GA rows). Tenant settings: Azure Maps services. Full fetch of about-fabric-maps: no stage banner; also covers imagery layers (Azure Maps basemap, COG in OneLake, external WMS/WMTS) and CU meters MapProcessing 11 CU-hours and MapServices 0.025 per transaction; external feature services tracked on the preview row
- **Feature page**: [maps-in-fabric.md](../../../../features/maps-in-fabric.md), [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Create a Map item and add an Eventhouse layer of transformer points and a Lakehouse layer for the service territory polygon. Tenant settings for Maps and Azure Maps apply.
- **Expect**: Local: 5 points and 1 polygon, only TX-05 outside the territory. Portal: the layers render and TX-05 is outside.
- **Verify**: Local `PASS  point-in-polygon: only TX-05 is outside the territory`.

#### `intel-maps-external-feature-services-oap`: Fabric Maps: external feature services (preview), maps in Real-Time Dashboards (preview), workspace OAP for Maps (preview), Activator alerts from maps

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/map/about-activator-alerts))
- **Mode**: Portal (manual)
- **Restrictions**: Grouped enhancement row; Activator alerts only for eventhouse layers.
- **Feature page**: see Related below
- **Do**: Preview. Add an external feature service layer; with outbound access protection on, it needs an approved connection.
- **Expect**: Portal: the layer renders or is blocked by OAP as configured. Activator alerts work only on Eventhouse layers.
- **Verify**: Record whether the layer rendered; leave OAP unchanged.

#### `intel-anomaly-detection-rti`: Anomaly detection in Real-Time Intelligence (no-code detector on Eventhouse tables)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/anomaly-detection))
- **Mode**: Local simulation + portal
- **Restrictions**: Billing started December 2025 per whats-new note; the tracker lists set alerts from Anomaly Detector as GA (Aug 2026), but it needs the preview detector, so the matrix treats it as Public preview (source: https://learn.microsoft.com/fabric/real-time-intelligence/anomaly-detection).
- **Feature page**: [anomaly-detection-rti.md](../../../../features/anomaly-detection-rti.md)
- **Do**: Preview. Create an Anomaly Detector on the Eventhouse table for LoadPct per TransformerId. Billing for it started December 2025.
- **Expect**: Local: the rolling z-score flags TX-02 at minute 50 and nothing before minute 30. Portal: the detector marks the overload window.
- **Verify**: Local `PASS  z-score detector flags TX-02 at minute 50`.

#### `intel-anomaly-detection-set-alerts`: Set alerts from Anomaly Detector (Activator)

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/anomaly-detection))
- **Mode**: Local simulation + portal
- **Restrictions**: The tracker lists the alert action as GA (Aug 2026), but it runs only on the preview detector (article titled "(Preview)"), so it is treated as preview.
- **Feature page**: [anomaly-detection-rti.md](../../../../features/anomaly-detection-rti.md)
- **Do**: From the Anomaly Detector use Set alerts to send anomalies to Activator. Treat the alert action as preview, like the detector.
- **Expect**: Local: anomaly events reconcile with alerts. Portal: an anomaly produces one Activator alert.
- **Verify**: Local `PASS  anomaly events stream reconciles with alerts`.

#### `intel-rti-copilot-kql-dashboards`: Copilot for Real-Time Intelligence: NL to KQL, dashboard generation and exploration

- **Availability**: GA ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/copilot-real-time-intelligence))
- **Mode**: Portal (manual)
- **Restrictions**: Requires Copilot tenant settings; cross-geo AI processing outside US/EU. Individual AI-feature status per aka.ms/fabric/copilot-ai-feature-status. copilot-ai-feature-state (full fetch 2026-12-04) lists KQL queryset and Real-Time dashboard Copilot as GA although one link text still reads "(preview)"
- **Feature page**: [real-time-intelligence.md](../../../../features/real-time-intelligence.md)
- **Do**: Needs the Copilot tenant settings (cross-geo processing applies outside the US and EU). Ask Copilot for a KQL query for the highest LoadPct per transformer and for a dashboard.
- **Expect**: Portal: Copilot returns KQL you can run and edit.
- **Verify**: The generated KQL returns TX-02 as the highest load (95); check it yourself.

#### `intel-eventstream-source-anomaly-events`: Eventstream Anomaly Detection events source

- **Availability**: Public preview ([official article](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-source-anomaly-events))
- **Mode**: Local simulation + portal
- **Restrictions**: Index label (preview); depends on the RTI anomaly detector (preview).
- **Feature page**: see Related below
- **Do**: Preview. Use the Anomaly Detection events source in an eventstream so detections flow downstream.
- **Expect**: Local: anomaly events form a stream with one record per detection. Portal: events arrive in Data preview.
- **Verify**: Local `PASS  anomaly events stream reconciles with alerts`.

---

## 🧯 Error recovery

| Symptom | What to do |
|---------|------------|
| A rule fires on every reading | Use BECOMES (a transition) instead of a plain threshold; the local simulation shows the difference. |
| Heartbeat never fires | The rule needs an object that has reported at least once; replay a silent period after a normal one. |
| Map layer is empty | Check the tenant settings and that the layer has latitude and longitude columns. |
| Anomaly detector flags nothing | It needs enough history; replay at least the 20 minutes before the spike. |

## 💰 Cost bounds

Local simulation costs nothing. Activator rules and scheduled warehouse query rules consume capacity continuously while enabled; anomaly detection is billed. Replay the 120-minute fixture once, then disable every rule. Stay inside `budget_usd_max` (50 or less).

## 🧹 Cleanup

Remove only resource ids you created and wrote down (keep a run log in `temp/`, never in git). Never delete by wildcard or name pattern.

- Local: delete the `--out` folder.
- Disable, then delete the Activator item and its rules, by id.
- Delete the Real-Time dashboard, the Map and the Anomaly Detector you created, by id.
- Delete the scratch Eventhouse or Warehouse that held the fixture, by id; do not touch shared items.

## 🔗 Related

- [Data Activator](../../../../features/data-activator.md)
- [Maps in Fabric](../../../../features/maps-in-fabric.md)
- [Anomaly detection in RTI](../../../../features/anomaly-detection-rti.md)
- [Real-Time Intelligence](../../../../features/real-time-intelligence.md)
- [Real-Time hub](../../../../features/real-time-hub.md)
- [Use case: Energy grid analytics](../../../../use-cases/energy-grid-analytics.md)
- [Test plan for this demo](TEST_PLAN.md)
- [Intelligence bundle](../index.md)
- Scripts: `scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/`
- Matrix: `docs/validation/fabric-capability-coverage.yaml` (group `activator-dashboards-maps`)
