---
hero: assets/heroes/manufacturing.svg
hero_alt: Predictive maintenance + OEE on factory telemetry
type: feature
---
# Manufacturing Predictive Maintenance & OEE Analytics

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy manufacturing-predictive-maintenance
    python -m scripts.demo_deploy validate manufacturing-predictive-maintenance
    python -m scripts.demo_deploy local-run manufacturing-predictive-maintenance
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Manufacturing Predictive Maintenance`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_manufacturing_oee`, `gold_maintenance_predictions`, a report, and a published Data Agent. The report has four pages: Overview, Why, Maintenance and Worklist.

## Use Case Overview

| Attribute | Detail |
|-----------|--------|
| **Industry** | Discrete Manufacturing |
| **Domain** | Predictive Maintenance, OEE, Quality Analytics |
| **Facility** | 200 CNC machines, 4 production lines, 24/7 operation |
| **Compliance** | IEC 62443 (Industrial Cybersecurity) |
| **Fabric SKU** | F64 (P1 equivalent) |
| **Estimated Cost** | ~$15,000/month |
| **ROI Driver** | Unplanned downtime reduction (avg $250K/hr cost) |

The $250K/hour downtime figure is the number that justifies the entire architecture. At that cost, the value of the system is not measured in dashboard polish but in hours of unplanned downtime converted into planned maintenance — and the conversion happens two ways. The daily prediction model converts it in advance, by flagging a degrading machine while there is still time to schedule the repair into a planned stop. The real-time Eventhouse path converts it in the moment, by catching an acute excursion early enough to shut down gracefully rather than seize catastrophically — and a graceful stop is cheaper than a seizure even when both halt the line, because a seized bearing takes the spindle with it. The whole two-clock design, the sensor-per-failure-mode layout, and the OEE loss accounting all trace back to making that one number smaller.

---

## Business Context

Modern discrete manufacturing plants generate massive volumes of sensor telemetry
from CNC machines, hydraulic presses, robotic arms, and conveyor systems. A single
CNC machine can produce 50-100 sensor readings per second across vibration,
temperature, spindle current, coolant pressure, and RPM channels.

**The problem:** Traditional time-based maintenance either replaces parts too early
(wasting capital) or too late (causing unplanned downtime at $250K/hour). Quality
defects traced to process parameter drift are caught only after production,
generating scrap and rework costs. Predictive maintenance replaces the calendar
with the machine's own condition as the trigger, so parts are changed when the
telemetry says they need changing — not before, and not after.

**The solution:** Microsoft Fabric unifies IoT ingestion, anomaly detection,
predictive modeling, and BI reporting in a single platform. Eventstream captures
sensor data from Azure IoT Hub in real time, Eventhouse runs KQL anomaly detection,
and the medallion lakehouse builds OEE dashboards and maintenance predictions.

### Key Metrics

| Metric | Current State | Target State | Impact |
|--------|--------------|--------------|--------|
| Unplanned downtime | 12% of shift time | < 3% | $4.5M/yr savings |
| OEE | 62% | > 82% | 32% throughput gain |
| Mean Time Between Failure | 380 hrs | > 900 hrs | 2.4x improvement |
| Quality defect rate | 2.8% | < 0.5% | $800K/yr scrap reduction |
| Energy per unit | 4.2 kWh | < 3.1 kWh | 26% energy savings |

---

## Architecture

### High-Level Data Flow

```
IoT Hub (MQTT/OPC-UA)
        |
        v
  Eventstream (real-time ingestion)
        |
        +------> Eventhouse (KQL anomaly detection, 30-sec latency)
        |
        v
  Bronze: bronze_manufacturing_sensors (raw telemetry, append-only)
        |
        v
  Silver: silver_manufacturing_health (1-min aggregations, anomaly flags)
        |
        v
  Gold: gold_manufacturing_oee (OEE per machine/shift)
        gold_maintenance_predictions (predictive scores + schedules)
        |
        v
  Power BI (Direct Lake) -- OEE Dashboard, Maintenance Calendar
        |
        v
  Digital Twin Builder (3D plant model, live sensor overlay)
```

### Component Details

| Component | Purpose | Fabric Item |
|-----------|---------|-------------|
| Azure IoT Hub | Device connectivity, MQTT/AMQP broker | External (Azure) |
| Eventstream | Real-time ingestion from IoT Hub | Eventstream |
| Eventhouse | Sub-minute anomaly detection via KQL | Eventhouse + KQL Queryset |
| Lakehouse | Medallion architecture (Bronze/Silver/Gold) | Lakehouse |
| Notebooks | Spark ETL + ML scoring | Notebook |
| Power BI | OEE dashboards, maintenance calendar | Report (Direct Lake) |
| Digital Twin | 3D facility visualization | Digital Twin Builder |
| Data Activator | Alert on anomaly thresholds | Reflex |

### Medallion Tables

| Layer | Table | Description | Grain |
|-------|-------|-------------|-------|
| Bronze | `bronze_manufacturing_sensors` | Raw sensor readings | Per reading (~100/sec/machine) |
| Silver | `silver_manufacturing_health` | 1-min aggregations + anomaly flags | Per sensor per machine per minute |
| Gold | `gold_manufacturing_oee` | OEE components per shift | Per machine per shift |
| Gold | `gold_maintenance_predictions` | Predictive maintenance scores | Per machine per day |

---

## Sensor Architecture

### Sensor Types per Machine

| Sensor | Unit | Normal Range | Warning | Critical |
|--------|------|-------------|---------|----------|
| Vibration | mm/s | 0.5 - 4.5 | 4.5 - 7.0 | > 7.0 |
| Temperature | C | 20 - 65 | 65 - 85 | > 85 |
| Spindle Current | A | 5 - 45 | 45 - 55 | > 55 |
| Coolant Pressure | bar | 3.0 - 8.0 | 2.0 - 3.0 or 8.0 - 10.0 | < 2.0 or > 10.0 |
| Spindle RPM | rpm | 500 - 12000 | N/A (setpoint-dependent) | Deviation > 5% |

### Machine Types

| Type | Count | Sensors/Machine | Readings/sec | Daily Volume |
|------|-------|-----------------|-------------|--------------|
| CNC Mill | 120 | 5 | 10 | 51.8M |
| Hydraulic Press | 30 | 5 | 5 | 6.5M |
| Robotic Arm | 30 | 5 | 20 | 25.9M |
| Conveyor | 20 | 3 | 2 | 1.7M |
| **Total** | **200** | — | — | **~86M/day** |

### Degradation Patterns

Predictive maintenance relies on detecting gradual degradation before catastrophic
failure. The data generator models realistic failure modes:

1. **Bearing Wear (CNC):** Vibration increases linearly 0.02 mm/s per day over
   30-60 days, then exponentially in final 5 days before seizure.
2. **Thermal Degradation:** Temperature baseline drifts +0.5C/week when coolant
   system degrades.
3. **Current Draw Increase:** Worn tooling causes 2-5% current increase per week.
4. **Pressure Loss:** Hydraulic seal degradation shows slow pressure drop.

### Why Degradation Patterns Drive the Design

These four patterns are the reason the architecture keeps both a minute-level Silver aggregate and a daily Gold prediction. Bearing wear and thermal degradation are *slow* — a 0.02 mm/s/day vibration creep is invisible in any single reading and only emerges as a trend over weeks, which is exactly what the daily prediction model is for. But the final exponential phase before seizure is *fast* — the last five days accelerate, and the last hours are where the Eventhouse sub-minute path earns its keep. A system with only the daily model would catch the wear but miss the seizure; a system with only the real-time path would catch the seizure but give no warning to schedule around. The degradation physics is what forces the two-clock design described under Real-Time Anomaly Detection.

The patterns also explain the sensor selection. Each failure mode has a leading indicator in a specific sensor — vibration for bearings, temperature for coolant, current for tooling, pressure for seals — so the five-sensor-per-machine layout is not arbitrary coverage but one sensor aimed at each dominant failure mode. A machine class with a different failure physics would need a different sensor mix, which is why the sensor-to-machine mapping is reference data in Silver rather than hardcoded.

---

## Real-Time Anomaly Detection (Eventhouse)

### KQL Anomaly Query

```kql
// Detect vibration anomalies using series decomposition
let lookback = 1h;
SensorTelemetry
| where timestamp > ago(lookback)
| where sensor_type == "vibration"
| summarize avg_vibration = avg(value) by machine_id, bin(timestamp, 1m)
| order by machine_id, timestamp asc
| summarize ts = make_list(timestamp), vals = make_list(avg_vibration) by machine_id
| extend anomalies = series_decompose_anomalies(vals, 1.5)
| mv-expand ts to typeof(datetime), vals to typeof(double), anomalies to typeof(int)
| where anomalies == 1
| project machine_id, timestamp = ts, vibration = vals, anomaly_score = anomalies
```

### KQL OEE Real-Time View

```kql
// Real-time OEE calculation per production line
let shift_start = bin(now(), 8h);
MachineEvents
| where timestamp > shift_start
| summarize
    planned_time = 480,  // 8-hour shift in minutes
    run_time = countif(state == "running"),
    total_parts = sum(parts_produced),
    good_parts = sum(good_parts),
    ideal_cycle = avg(ideal_cycle_time_sec)
    by production_line
| extend
    availability = toreal(run_time) / planned_time,
    performance = (toreal(total_parts) * ideal_cycle / 60) / run_time,
    quality = toreal(good_parts) / total_parts
| extend oee = availability * performance * quality
| project production_line, availability, performance, quality, oee
```

### Why Series Decomposition

The anomaly query uses `series_decompose_anomalies` rather than a static threshold because machine telemetry is strongly seasonal within a shift — vibration rises predictably during warm-up, load changes, and speed transitions, so a fixed threshold either floods during normal transients or misses real faults during quiet periods. Seasonal decomposition separates the baseline trend and the recurring pattern from the residual, and flags anomalies in the residual — the part of the signal that is *not* explained by normal operation. The 1.5 threshold is the sensitivity knob: lower catches more, at the cost of more false positives. The right setting is found empirically per machine class, which is why the post-maintenance re-baselining note in Troubleshooting matters — a serviced machine's "normal" has changed, and the decomposition has to relearn it.

### Two Clocks, Two Questions

The architecture deliberately runs two anomaly paths at two cadences, and conflating them is the most common misunderstanding of the design. The Eventhouse KQL path answers "is something wrong *right now*?" in under a minute — it is the operational tripwire that pages a technician. The daily Gold prediction path answers "which machine should I service *next week*?" from the accumulated health trend — it is the planning signal that schedules a work order. A bearing fault shows up in both, but at different stages: the daily model sees the slow degradation trend weeks out, the real-time path sees the acute excursion when it crosses into abnormal. Neither substitutes for the other, and the maintenance calendar is where they meet.

---

## OEE Calculation

**OEE = Availability x Performance x Quality**

### Component Definitions

| Component | Formula | Inputs |
|-----------|---------|--------|
| **Availability** | Run Time / Planned Production Time | Downtime events, shift schedule |
| **Performance** | (Ideal Cycle Time x Total Parts) / Run Time | Parts count, cycle time standard |
| **Quality** | Good Parts / Total Parts | Defect count, rework count |

### OEE Benchmarks

| Level | OEE | Interpretation |
|-------|-----|----------------|
| World-class | >= 85% | Top-quartile discrete manufacturing |
| Good | 70-84% | Room for improvement, competitive |
| Average | 55-69% | Typical, significant loss opportunity |
| Poor | < 55% | Major losses in availability/performance/quality |

### Why OEE Is the Unifying Metric

OEE earns its place as the headline metric because it is multiplicative, and the multiplication is the point. A machine can be available all shift and still produce nothing if it runs slowly or makes scrap — so no single component tells the story, and a high average across the three can hide a machine that is excellent at two and failing at the third. Because OEE multiplies them, a machine at 90% availability, 90% performance, and 90% quality scores 73%, not 90% — which correctly signals that three "good" numbers compound into a mediocre result. That compounding is what makes the 85% world-class bar genuinely hard: it requires all three components to be strong at once.

The other reason OEE matters here is that it is the bridge between the plant floor and the business. A reliability engineer thinks in vibration spectra; a plant manager thinks in units per shift; a CFO thinks in cost per unit. OEE is the one number all three can read, and because it is computed in the Gold layer from the same conformed health data everything else uses, the three audiences are looking at the same truth rather than three reconciliations of it.

### Loss Accounting

The real value of computing OEE in the lakehouse rather than reading it off a machine HMI is that the components can be decomposed into a loss tree. Availability losses split into planned versus unplanned downtime; performance losses split into minor stops versus slow cycles; quality losses split into startup rejects versus steady-state defects. Each leaf of that tree is a different corrective action — a changeover-reduction program, a maintenance intervention, a process-parameter adjustment — so the decomposition is what turns a number into a decision. The Gold OEE table carries the component detail, not just the composite, precisely so the loss tree can be drilled.

---

## Quality Defect Prediction

Process parameters correlate with downstream quality defects. The gold layer
computes feature vectors from silver aggregations and scores them against a
trained model:

| Feature | Source | Correlation to Defects |
|---------|--------|----------------------|
| Vibration stddev (1-min) | silver_manufacturing_health | 0.72 |
| Temperature max delta | silver_manufacturing_health | 0.65 |
| Current coefficient of variation | silver_manufacturing_health | 0.58 |
| RPM deviation from setpoint | silver_manufacturing_health | 0.61 |
| Time since last maintenance | work_orders | 0.54 |

When the composite defect probability exceeds 0.7, the system triggers a
Data Activator alert to the quality team and recommends parameter adjustment.

---

## Energy Optimization

Energy consumption per unit produced is tracked at the machine and line level:

```
Energy per Unit = Total kWh consumed / Good Parts Produced
```

The gold layer aggregates energy consumption from current and voltage sensors,
correlates with production output, and identifies:

- **Idle energy waste:** Machines consuming power during unplanned stops
- **Peak demand spikes:** Suboptimal scheduling causing demand charges
- **Efficiency degradation:** Worn tooling requiring more energy per cut

### Optimization Strategies

1. **Load balancing:** Distribute jobs to minimize peak demand across lines
2. **Idle shutdown:** Auto-standby after 10 minutes of no production

### Why Energy per Unit, Not Just kWh

Tracking raw kWh tells you what the plant spent; tracking energy *per good unit* tells you whether it spent it well. The distinction matters because the two can move in opposite directions — a machine running worn tooling draws more current per cut and produces more scrap, so its total kWh might look flat while its energy-per-good-unit climbs steeply. That metric is also where energy optimization stops being a facilities concern and becomes a production one: the same current-draw signal that flags worn tooling for maintenance (a 2–5% weekly increase, per the degradation patterns) is the signal that energy efficiency is degrading. One sensor, two readings of the same physics — which is why the energy features come from the same Silver health aggregations as the maintenance model rather than from a separate metering system.

### Demand Charges Are the Real Target

For most industrial tariffs the expensive part is not total consumption but the peak-demand charge — the highest 15-minute draw in the billing period sets a charge that applies all month. That is why load balancing is listed first among the strategies: shaving a single coincident peak across lines can be worth more than a year of idle-shutdown savings. The lakehouse makes this visible by aligning the per-line demand curves on a common time axis, so the scheduler can see that Line 1 and Line 3 both spike at 10:15 and stagger them. This is a scheduling insight, not an equipment one, and it only emerges when the energy data is joined to the production schedule in Gold.
3. **Tool change scheduling:** Replace tools before energy efficiency drops >15%

---

## Digital Twin Integration

This use case integrates with the Digital Twin Builder feature documented in
[docs/features/digital-twin-builder.md](../features/digital-twin-builder.md).

### Twin Model Structure

```
Manufacturing Plant (root)
  +-- Production Line 1
  |     +-- CNC-001 (live sensors: vibration, temp, current, pressure, rpm)
  |     +-- CNC-002
  |     +-- ...
  +-- Production Line 2
  |     +-- Press-001
  |     +-- Robot-001
  +-- Utility Systems
        +-- Coolant System
        +-- Compressed Air
        +-- Electrical Distribution
```

### Twin Capabilities

| Capability | Description |
|------------|-------------|
| Live sensor overlay | Real-time values displayed on 3D machine models |
| Heatmap visualization | Temperature/vibration intensity across plant floor |
| What-if simulation | Model impact of taking machine offline for maintenance |
| Historical playback | Replay sensor data around failure events |

### Why a Twin, Not Just a Dashboard

The digital twin earns its place alongside the Power BI dashboards rather than instead of them because they answer spatial questions a chart cannot. A dashboard tells you CNC-004's vibration is elevated; the twin shows you that CNC-004 sits between two heat sources on Line 1, which reframes the reading entirely. The heatmap overlay turns a table of per-machine temperatures into a floor-wide thermal picture where a failing HVAC zone is visible as a gradient, not as a set of unrelated high readings. The what-if simulation is the operational payoff: before taking a machine offline for the maintenance the prediction model recommended, the twin models the throughput impact on the line — so the planner schedules the intervention at the moment it costs the least production, not just the moment the risk crosses a threshold.

### Twin and Lakehouse Sharing One Truth

The twin is not a separate data silo with its own copy of the sensor feed — it reads the same Eventhouse hot path and the same Gold health data the dashboards do. That matters because the failure mode of most twin implementations is divergence: the 3D model drifts from the analytical record until the two tell different stories. Here there is one pipeline and one set of conformed dimensions, so the machine a technician taps on in the twin is the same `machine_id` the OEE dashboard and the maintenance calendar are reporting on. The twin is a visualization and simulation surface over the medallion data, not a parallel system.

---

## IEC 62443 Compliance

IEC 62443 defines cybersecurity requirements for Industrial Automation and Control
Systems (IACS). This architecture enforces the following controls:

### Network Segmentation (Zones & Conduits)

```
Zone 0: Safety Systems (isolated, air-gapped)
Zone 1: OT Network (PLCs, sensors, SCADA)
         |
    [Industrial DMZ - Conduit]
         |
Zone 2: IT Network (IoT Hub, Fabric, BI)
         |
Zone 3: Enterprise / Internet
```

| Control | Implementation |
|---------|---------------|
| **Zone separation** | OT and IT on separate VLANs with firewall rules |
| **Conduit security** | Industrial DMZ hosts IoT Edge gateway; no direct OT-to-cloud |
| **Protocol restriction** | Only MQTT/OPC-UA from OT to DMZ; AMQP from DMZ to IoT Hub |
| **Authentication** | X.509 certificates per device; no shared keys |
| **Data diode** | Sensor data flows one-way (OT -> IT); no commands from cloud to OT |

### Secure Ingestion Path

```
Sensor --> PLC --> OPC-UA Server --> IoT Edge (DMZ) --> IoT Hub --> Eventstream
                                         |
                                   [TLS 1.2+, X.509]
```

### Security Levels

| SL | Zone | Description |
|----|------|-------------|
| SL 1 | Zone 1 (OT) | Protection against casual violation |
| SL 2 | DMZ | Protection against intentional violation with low resources |
| SL 3 | Zone 2 (IT/Fabric) | Protection against intentional violation with moderate resources |

### Fabric-Specific Controls

| Control | Fabric Feature |
|---------|---------------|
| Data encryption at rest | OneLake encryption (Microsoft-managed or CMK) |
| Data encryption in transit | TLS 1.2+ enforced |
| Access control | Workspace roles + row-level security |
| Audit logging | SQL Audit Logs, Workspace Monitoring |
| Network isolation | Private endpoints + Outbound Access Protection |
| Sensitivity labels | Auto-applied to manufacturing data (Confidential) |

---

## Cost Analysis

### Monthly Fabric Costs (~$15,000)

| Component | Cost | Notes |
|-----------|------|-------|
| F64 Capacity (Fabric) | $8,200 | Shared across all workloads |
| Eventhouse (hot storage) | $2,800 | 30-day retention, ~86M records/day |
| OneLake storage | $1,500 | Delta tables, ~2.5 TB/month growth |
| Power BI Premium | $1,200 | Included in F64 |
| Data Activator | $800 | Alert rules for anomaly triggers |
| IoT Hub (S2) | $500 | External Azure cost |
| **Total** | **~$15,000** | |

### ROI Calculation

| Benefit | Annual Value |
|---------|-------------|
| Unplanned downtime reduction (12% -> 3%) | $4,500,000 |
| Quality defect reduction (2.8% -> 0.5%) | $800,000 |
| Energy optimization (26% reduction) | $350,000 |
| Maintenance parts savings (predictive vs preventive) | $200,000 |
| **Total annual benefit** | **$5,850,000** |
| **Annual Fabric + Azure cost** | **$186,000** |
| **Net ROI** | **31:1** |

---

## Implementation Roadmap

### Phase 1: Foundation (Weeks 1-2)

- Deploy IoT Hub and configure device provisioning (X.509)
- Set up Eventstream ingestion from IoT Hub
- Create bronze notebook (`54_manufacturing_sensors.py`)
- Deploy Eventhouse with 30-day retention

### Phase 2: Analytics (Weeks 3-4)

- Build silver aggregation notebook (`54_manufacturing_aggregated.py`)
- Implement KQL anomaly detection queries
- Create gold OEE notebook (`54_manufacturing_oee.py`)
- Build Power BI OEE dashboard (Direct Lake)

### Phase 3: Intelligence (Weeks 5-6)

- Train predictive maintenance model (survival analysis)
- Implement quality defect prediction scoring
- Configure Data Activator alerts
- Deploy Digital Twin with live sensor overlay

### Phase 4: Optimization (Weeks 7-8)

- Energy optimization reporting
- Maintenance calendar integration
- Stakeholder training
- Production go-live

---

## Data Flow & Table Schemas

The manufacturing pipeline is the most sensor-dense in the POC: continuous high-frequency telemetry from the plant floor, aggregated into health metrics, then into shift-level OEE and daily maintenance predictions. The latency budget is tight — a developing bearing fault has to surface in under a minute to be actionable.

### Stream Path (Sensor Telemetry)

Sensor readings arrive through IoT Hub into the Eventstream at roughly 100 readings per second per machine, then split: the Eventhouse holds the hot path for sub-minute KQL anomaly detection, and the Bronze lakehouse holds the durable append-only record. Bronze rows carry `machine_id`, `sensor_id`, `reading_timestamp`, `value`, `unit`, and the standard `batch_id` / `ingestion_timestamp` metadata. Because telemetry at this rate is too fine-grained to query directly for trends, the Silver layer aggregates to one-minute windows per sensor per machine — mean, min, max, and standard deviation per window — and attaches the anomaly flags the Eventhouse computed.

### Aggregation Path (Health → OEE → Predictions)

The Silver `silver_manufacturing_health` table is the pivot point: it is fine enough to catch a developing fault and coarse enough to query a shift at a glance. Gold builds two products on top of it. `gold_manufacturing_oee` rolls the minute-level health up to shift grain and computes the three OEE components — availability, performance, quality — per machine per shift. `gold_maintenance_predictions` scores each machine daily from the health trend and produces a ranked maintenance schedule. The grain progression — reading → minute → shift/day — is deliberate: each layer answers a different decision-maker's question at the cadence they act on it.

### Conformed Dimensions

Machines, lines, and plants are conformed dimensions shared across the OEE and prediction facts, so a plant manager and a reliability engineer filter the same hierarchy. The sensor-to-machine mapping is reference data maintained in Silver; a sensor re-assignment is an effective-dated change, not a rewrite of history.

---

## Operations & Monitoring

### Pipeline Health

The medallion notebooks log each run — row counts, duration, quarantine counts — to the pipeline execution log (see `notebooks/utils/pipeline_execution_log_setup.py`). For a streaming-adjacent workload the health signal that matters most is **lag**: if the Eventstream-to-Bronze landing falls behind, the durable record and the real-time position diverge, and the lag metric is the early warning. A failed Silver aggregation shows up as a schema-enforcement error with rejected readings preserved in quarantine for inspection.

### Data Quality

The Silver layer carries the quality gates, backed by the Great Expectations suites in `validation/great_expectations/`. For sensor telemetry the meaningful checks are:

- **Range checks** on readings — a temperature or vibration value outside the sensor's physical range is a sensor fault, not a data point.
- **Continuity** — a machine that stops reporting mid-shift is itself an event worth flagging, distinct from a machine reporting anomalous values.
- **Referential integrity** — every `machine_id` and `sensor_id` must resolve against the conformed dimensions.

A suite failure blocks the Gold build, so a conformance break (a new sensor type that doesn't map into the health schema) is caught before it reaches the OEE dashboard.

### Refresh Cadence

The real-time path is continuous; the batch path runs on the shift and daily cadence. Because the OEE dashboard is Direct Lake, there is no dataset refresh to schedule — it reflects new Gold data as soon as the Gold notebook commits it. The operational rhythm is: monitor stream lag continuously, run the Silver aggregation on the minute cadence, run Gold on the shift boundary, and score maintenance predictions daily.

---

## Troubleshooting

### Eventstream lag growing

**Symptom:** the durable Bronze record falls behind the real-time Eventhouse position.
**Cause:** ingestion throughput exceeded at peak, or a downstream sink is backpressuring.
**Fix:** check the Eventstream metrics for the bottleneck; the durable record will catch up once the peak passes, but sustained lag means the stream is under-provisioned for the machine count.

### Anomaly flood after a maintenance event

**Symptom:** a machine flags continuous anomalies right after servicing.
**Cause:** the baseline the anomaly detector learned no longer matches the serviced machine's behavior.
**Fix:** this is expected — the detector needs to re-baseline. Suppress alerts for a defined settling window after a maintenance event rather than tuning the threshold globally.

### OEE dashboard suddenly slow

**Symptom:** visuals that were instant now take seconds.
**Cause:** the Direct Lake model has fallen back to DirectQuery, usually from a guardrail or an unsupported type in a Gold table.
**Fix:** run the `StorageMode` check in DAX Studio; any table not reporting mode 3 is the culprit. See `docs/features/direct-lake.md`.

### Prediction scores all identical

**Symptom:** every machine gets the same maintenance score.
**Cause:** the health-feature join produced a constant — usually a missing sensor feed collapsing a feature to a default.
**Fix:** check the Silver health table for a sensor that stopped reporting; a continuity gap upstream propagates to a flat prediction downstream.

---

## Governance & Compliance

### Data Classification

Manufacturing telemetry is operational data, not personal data, so the regulatory posture is lighter than the customer-facing domains — but it is commercially sensitive. OEE and maintenance data reveal production capacity and reliability, which is competitive information. The IEC 62443 section covers the OT-security boundary; the governance point here is that plant-floor data is tagged in Purview as confidential operational data, and access is scoped to the operations and reliability teams.

### Lineage

End-to-end lineage is automatic: IoT Hub → Eventstream → Bronze → Silver → Gold → Direct Lake model → report, plus the Digital Twin overlay. For a maintenance decision, that lineage answers "why was this machine flagged?" back to the specific sensor readings that drove the score — which matters when the flag is the basis for taking a machine offline.

### Retention

Raw telemetry is high-volume, so retention is tiered: the Eventhouse holds the hot window for real-time detection, Bronze retains the durable record per the retention policy, and the Silver minute-level aggregations are the long-term analytical record. Gold OEE and prediction tables are rebuilt on each cycle. There is no personal-data erasure obligation in this domain.

---

## Limitations & Data Caveats

- **Synthetic telemetry.** On the generator, sensor distributions and failure signatures are realistic but invented — good for demonstrating the architecture, not for tuning a real maintenance threshold.
- **Anomaly detection is not diagnosis.** The Eventhouse flags that a machine is behaving unusually; it does not say why. A flagged bearing and a flagged misalignment can look identical in vibration until a reliability engineer interprets the spectrum.
- **OEE is only as good as the reason codes.** The quality component depends on operators tagging defects correctly; a line that under-reports defects shows an inflated OEE.
- **Prediction horizon.** Daily maintenance scoring catches developing faults days out, not minutes — the sub-minute Eventhouse path and the daily prediction path answer different questions and are not interchangeable.

---

## Extending the Use Case

- **Prescriptive maintenance** — the current model ranks machines by failure risk; extending it to recommend the specific intervention (and parts to stage) moves from predictive to prescriptive.
- **Spare-parts optimization** — joining the maintenance predictions to inventory would let the system pre-position parts for predicted failures, cutting mean-time-to-repair.
- **Energy-demand response** — the energy-optimization data already lands; wiring it to a demand-response signal would let the plant shed load at peak pricing.
- **Cross-domain enrichment** — the conformed plant/geography dimensions join against the energy and supply-chain domains for questions like energy-cost-per-unit across plants.

Each extension reuses the existing streams, medallion notebooks, and conformed dimensions — adding a capability is an increment on the architecture, not a rebuild. That is the payoff for keeping one pipeline and one set of conformed dimensions across the dashboards, the twin, and the prediction models: a new question is answered by extending the existing data, not by standing up a parallel system.

---

## Notebooks

| Notebook | Layer | Purpose |
|----------|-------|---------|
| `54_manufacturing_sensors.py` | Bronze | Raw sensor ingestion |
| `54_manufacturing_aggregated.py` | Silver | 1-min aggregation + anomaly flags |
| `54_manufacturing_oee.py` | Gold | OEE + maintenance predictions |

---

## Data Generator

The synthetic data generator (`data_generation/generators/manufacturing/sensor_generator.py`)
produces realistic sensor telemetry with configurable degradation patterns.

```python
from data_generation.generators.manufacturing.sensor_generator import ManufacturingSensorGenerator

gen = ManufacturingSensorGenerator(seed=42, num_machines=200)
sensors_df = gen.generate(num_records=10000)
```

---


---

## Fabric capability refresh (verified 2026-12-04)

This section ties the plant scenario above to the Fabric capabilities that were added or corrected in the 2026-12-04 capability refresh. It is grouped by business outcome. Each group gives the outcome, the prerequisites and preview status, the runnable walkthrough, and how to verify. Everything here is **authored but not executed in Fabric**: the walkthroughs contain a local simulation on synthetic data and portal steps with expected observations taken from Microsoft Learn. A passing local check is not evidence that a capability works in your tenant. Preview features are labelled preview and should not be put in front of an operations team as production commitments. The evidence behind each status is in the [audit](../validation/fabric-capability-audit.md).

### Outcome 1: Keep the maintenance system of record in a managed operational database

**Business outcome.** The maintenance planner's work orders, equipment registry and technician notes live in a transactional store that analytics can read without a nightly extract. Planners find "the last time this spindle sounded like this" by similarity search over past maintenance notes, and the plant reviews its whole database estate, including query performance, in one place.

- **SQL database in Fabric (GA)** for the work-order and equipment tables. The Migration Assistant validates a DACPAC before you provision, which is the safe first step when moving an existing CMMS schema. Vector indexes and vector search in SQL database are GA, so note-similarity search can stay beside the transactional rows. Change event streaming (publishes CloudEvents to Eventstream or Event Hubs) and data virtualization of OneLake files through T-SQL are **public preview**, as are the max vCores setting, SQL database skills and workspace-level private links.
- **Cosmos DB in Fabric (GA)** for schemaless equipment-event documents. Know the limits before you choose it: no customer-managed keys, no Private Link, no stored procedures, triggers or UDFs, a container cap, autoscale only, and it is not available in every region (the walkthrough lists the excluded regions).
- **Fabric HorizonDB (public preview)** for a managed PostgreSQL operational store. In the current preview only the Entra user who created the database can connect, there is no superuser, and region availability must be confirmed in the portal. Mirroring to OneLake, `pg_fabric_fdw` federation (read-only foreign tables) and Copy job loading are preview too.
- **HorizonDB AI extensions (public preview): an operational PostgreSQL plus AI retrieval scenario.** Keep maintenance procedures and past repair notes as chunks with their source version, embedding model, creation time and access group next to the application data, and retrieve a small candidate set by vector or text search before applying relational authorization filters. The preview can include `vector`, `pg_diskann`, `pg_textsearch` and `azure_ai`; check `pg_extension` for what is actually installed, because an extension being present does not guarantee a model endpoint, region, quota or billing option. Use synthetic, non-sensitive notes in a dedicated test workspace, and treat vector similarity as relevance, not authorization.
- **Database Hub (GA)** gives one view over the estate with a free license and no capacity, but requires Reader on the subscriptions and resource provider registration. Query performance telemetry through the ADX-compatible endpoint is GA for Microsoft SQL engines only (Azure SQL Database needs Performance Monitoring enabled; elastic pools, managed instances and Fabric SQL database lack the Performance page). Database agents are **preview** and PostgreSQL support is described as coming soon.

**Walkthrough:** [Capability refresh 07: operational databases](../tutorials/capability-refresh/data-movement/07-operational-databases-hub/README.md). Feature pages: [SQL database](../features/fabric-sql-database.md), [Cosmos DB in Fabric](../features/cosmos-db-in-fabric.md), [HorizonDB](../features/horizondb.md), [Database Hub](../features/database-hub.md).

**Verify.** Locally, the walkthrough's Part A checks the planted nearest neighbour among 40 note embeddings, de-duplicates 29 change events to 24, and flags the slow queries in a 70-row statistics file. In Fabric, verify by schema and permission, not by exact text: the vector index exists on the table, a similarity query returns the expected equipment ids, a change-event consumer receives events, and the estate view lists the expected engines.

**Coverage rows:** `dm-migration-assistant-sql-database`, `dm-sqldb-core`, `dm-sqldb-vector-indexes`, `dm-sqldb-change-event-streaming`, `dm-sqldb-data-virtualization`, `dm-sqldb-max-vcores-skills-privatelinks`, `dm-cosmosdb-in-fabric`, `dm-horizondb-core`, `dm-horizondb-mirroring-federation-copyjob`, `dm-database-hub`, `dm-database-hub-agents`, `dm-database-hub-telemetry-adx`, `dm-horizondb-ai-extensions`.

### Outcome 2: Stream plant telemetry in from any OT source and shape it in flight

**Business outcome.** Line controllers, historians and gateways publish telemetry that is routed, filtered and enriched on its way to the analytics store, so a vibration spike reaches the maintenance team in seconds rather than at the next batch.

- **Sources.** Azure Event Hubs, IoT Hub, Service Bus and Event Grid, Kafka-compatible and cloud streams, the custom endpoint, database change data capture, Azure IoT Operations, MQTT (with TLS, mTLS and custom CA; GA in What's new, though the sources index still shows an older preview label), Cribl, Solace and SAP Datasphere are GA. **Preview:** Oracle CDC, workspace identity for Event Hubs, HTTP connector pagination, the custom connector, Azure Data Explorer as a source, and Fabric capacity operation events. Per-connector networking differs, so confirm each source's page before a plant demo, and note that an eventstream containing a Cribl source cannot use Git integration or deployment pipelines.
- **Processing.** No-code operators and the SQL operator are GA. Reference-data enrichment (join a stream to an equipment-master reference), multiple-schema inferencing, DeltaFlow (analytics-ready CDC output into Eventhouse) and large-message support are **preview**.
- **Destinations and operations.** Eventhouse, lakehouse, Activator and custom endpoints are GA; the Spark notebook destination is **preview**. Streaming connector virtual network and on-premises support is GA; workspace Private Link and monitoring for Eventstream are **preview**. Real-Time Hub lists streams and Fabric and Azure events (GA).
- The sample-data sources (bicycles, taxi, stock, buses and others) are the no-producer way to rehearse the demo.

**Walkthrough:** [Capability refresh 01: Eventstream sources, processing and destinations](../tutorials/capability-refresh/intelligence/01-eventstream-sources-processing-destinations/README.md). Feature pages: [Eventstream connectors and processing](../features/eventstream-connectors-and-processing.md), [Real-Time Hub](../features/real-time-hub.md), [DeltaFlow](../features/deltaflow-eventstreams.md).

**Verify.** Event counts at the destination match the source after de-duplication, the event schema inferred for each source is the expected one, and an enrichment join yields the equipment name for known ids and a defined null or reject path for unknown ids.

**Coverage rows:** `intel-eventstream-sources-azure-messaging`, `intel-eventstream-sources-kafka-cloud-streams`, `intel-eventstream-source-mqtt`, `intel-eventstream-source-custom-endpoint`, `intel-eventstream-source-database-cdc`, `intel-eventstream-source-oracle-cdc`, `intel-eventstream-source-fabric-capacity-events`, `intel-eventstream-source-workspace-identity-eventhubs`, `intel-eventstream-source-http-pagination`, `intel-eventstream-custom-connector`, `intel-eventstream-processing-no-code-operators`, `intel-eventstream-processing-sql-operator`, `intel-eventstream-processing-reference-data`, `intel-eventstream-processing-multi-schema-inference`, `intel-eventstream-processing-deltaflow`, `intel-eventstream-processing-large-messages`, `intel-eventstream-destinations-core`, `intel-eventstream-destination-spark-notebook`, `intel-eventstream-activator-rules-in-eventstream`, `intel-eventstream-private-network-connectors`, `intel-eventstream-workspace-private-link-monitoring`, `intel-rth-hub-streams-and-fabric-events`, `intel-eventstream-source-azure-data-explorer`, `intel-eventstream-source-cribl`, `intel-eventstream-source-solace`, `intel-eventstream-source-sap-datasphere`, `intel-eventstream-source-azure-iot-operations`, `intel-eventstream-source-sample-and-weather`, `intel-eventstream-source-capacity-operation-events`.

### Outcome 3: Publish a business event when a machine crosses a limit

**Business outcome.** "Bearing temperature limit exceeded" is a named, schema-checked event that scheduling, spares and quality systems all subscribe to, instead of each system polling the telemetry table.

- Business Events are defined in an Event Schema Set; the default Eventhouse retention applies, and the schema registry is GA. You can publish from an Eventstream destination or from a notebook or User Data Function, and consume through Real-Time Hub in an Eventstream. Publishing from an **Activator rule** is **preview**.
- In a Python 3.12 or PySpark notebook, publish with `notebookutils.businessEvents.publish(eventSchemaSetWorkspace, eventSchemaSet, eventTypeName, eventData, dataVersion="v1")`; it returns `True` and raises an exception when publishing fails. Publishing across regions is supported, but the consumer must be in the same region as the Event Schema Set and workspace private links can interfere. See the [notebookutils business events reference](https://learn.microsoft.com/fabric/data-engineering/notebookutils/notebookutils-business-events).
- The anomaly-detection events source for Eventstream is **preview**, because the Real-Time Intelligence anomaly detector is preview. The remote operations agent MCP server is **preview**.

**Walkthrough:** [Capability refresh 02: Business Events](../tutorials/capability-refresh/intelligence/02-business-events/README.md); anomaly source: [Capability refresh 04: Activator, dashboards and maps](../tutorials/capability-refresh/intelligence/04-activator-dashboards-maps/README.md); MCP server: [Capability refresh 08: Copilot, MCP and industry](../tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/README.md). Feature pages: [Anomaly detection in RTI](../features/anomaly-detection-rti.md), [Operations agent](../features/operations-agent.md).

**Verify.** The published event validates against the schema, a consumer receives it exactly as many times as it was published (design consumers to be idempotent), and a payload that breaks the schema is rejected rather than silently accepted.

**Coverage rows:** `intel-eventstream-schema-registry`, `intel-business-events-publish-eventstream`, `intel-business-events-consume-eventstream`, `intel-business-events-core-and-eventhouse-retention`, `intel-business-events-publish-notebook-udf`, `intel-business-events-publish-activator`, `intel-eventstream-source-anomaly-events`, `intel-mcp-operations-agent-server`.

### Outcome 4: Operate and secure the telemetry Eventhouse

**Business outcome.** The Eventhouse that holds sensor history is monitored, governed and searchable, including a "find similar failures" capability over embedded maintenance text.

- **GA:** KQL database core (tables, functions, materialized views, update policies, retention), update policies over accelerated shortcuts (also listed as preview in What's new, so label cautiously), the entity diagram, the Eventhouse endpoint for lakehouse and warehouse (read-only; status not explicit in the excerpt, verify before demo), and outbound access protection and workspace Private Link. **Customer-managed keys for Eventhouse are preview per their own article** even where the matrix groups them with the GA security row; see [Customer-managed keys](../best-practices/customer-managed-keys.md).
- **Preview:** continuous ingestion from Azure Storage, Azure Monitor ingestion (assessment only), and the OpenAI plugins.
- **Vector search (GA).** Store embeddings in a `Vector16`-encoded column and rank with `series_cosine_similarity()`; Eventhouse vector search has **no approximate-nearest-neighbour index**, so it is an exact scan and cost grows with table size. Generate embeddings with the KQL plugin `ai_embeddings(text, connectionString)`, which requires an Azure OpenAI deployment, a callout policy and a managed identity, or with `slm_embeddings_fl()` (Python plugin plus small-language-model artifacts in a lakehouse).

**Walkthrough:** [Capability refresh 03: Eventhouse operations and security](../tutorials/capability-refresh/intelligence/03-eventhouse-operations-security/README.md). Feature pages: [Eventhouse ingestion and security](../features/eventhouse-ingestion-and-security.md), [Eventhouse vector database](../features/eventhouse-vector-database.md).

**Verify.** The planted most-similar note ranks first; the callout policy lists only the approved endpoint; an update policy produces the expected derived rows from a backfilled source.

**Coverage rows:** `analytics-lakehouse-update-policies-accelerated-shortcuts`, `intel-eventhouse-kql-database-core`, `intel-eventhouse-update-policies-accelerated-shortcuts`, `intel-eventhouse-continuous-ingestion-azure-storage`, `intel-eventhouse-entity-diagram`, `intel-eventhouse-security-opp-cmk-private-link`, `intel-eventhouse-endpoint-lakehouse-warehouse`, `intel-eventhouse-vector-search`, `intel-eventhouse-openai-plugins`.

### Outcome 5: Make historian analytics cheaper and faster

**Business outcome.** Nightly roll-ups of years of sensor data finish inside the maintenance window and dashboards stay responsive.

- **Lakehouse maintenance.** The maintenance pipeline activity (OPTIMIZE and VACUUM) is GA but does not yet support schema-enabled lakehouses. V-Order and Optimize Write are off by default for workspaces created after April 2025 on Runtime 1.3, so set them deliberately.
- **Spark.** Runtime 2.0 (Spark 4.1, Delta 4.2, Python 3.13) is GA and the default for new workspaces; environments and Spark job definitions are GA; resource profiles and Maven (`pom.xml`) libraries are **preview**.
- **Warehouse.** Result set caching, distributed bitmap filters, usage-based estimations and custom SQL pools with the classifier are GA; data clustering and Monitor for Fabric Data Warehouse (Query Insights) are **preview**.

**Walkthroughs:** [Analytics 01](../tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md), [Analytics 02](../tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md), [Analytics 07](../tutorials/capability-refresh/analytics/07-warehouse-performance-sql-endpoint/README.md). Feature pages: [Spark environments](../features/spark-environments-job-definitions.md), [Warehouse performance](../features/warehouse-performance-features.md).

**Verify.** Compare file counts and query durations before and after a maintenance run on a copy, and confirm warehouse repeat queries are served from cache by checking query insights rather than by timing alone.

**Coverage rows:** `analytics-lakehouse-maintenance-activity`, `analytics-lakehouse-delta-table-optimization-vorder`, `analytics-spark-runtime-2-0`, `analytics-spark-resource-profiles`, `analytics-spark-environments`, `analytics-spark-environment-maven-libraries`, `analytics-spark-job-definitions`, `analytics-warehouse-data-clustering`, `analytics-warehouse-result-set-caching`, `analytics-warehouse-distributed-bitmap-filters`, `analytics-warehouse-usage-based-estimations`, `analytics-warehouse-sql-pool-classifier`, `analytics-warehouse-monitor-query-insights`.

### Outcome 6: Prepare features and enrich maintenance text with AI

**Business outcome.** Reliability engineers shape sensor features visually and classify free-text technician notes without building a model service.

- **Data Wrangler (GA)** generates reusable pandas or Spark code from visual steps; custom code operations support pandas only.
- **Foundry Tools in Fabric (preview)** exposes prebuilt Azure OpenAI and Text Analytics models, billed on the Copilot and AI meter. Check the cross-geo AI tenant setting before sending any note text.

**Walkthrough:** [Capability refresh 07: data science and AI functions](../tutorials/capability-refresh/intelligence/07-data-science-ai-functions/README.md). Feature page: [AI Functions and SynapseML](../features/ai-functions-and-synapseml.md).

**Verify.** AI checks verify grounding, permissions and schema (the response cites the input note, the caller had access, the output columns match the contract), not exact answer strings. Use synthetic notes with no employee names or other personal data.

**Coverage rows:** `intel-ds-data-wrangler`, `intel-ds-foundry-tools-prebuilt-ai`.

### Outcome 7: Promote predictive-maintenance assets safely from development to production

**Business outcome.** A change to a failure-prediction pipeline is reviewed in Git, tested in a branch workspace and promoted with the same configuration shape in every stage.

- **GA:** Git integration, branch workspaces and selective branching, deployment pipelines, variable libraries, fabric-cicd, Fabric CLI, the public REST APIs, user data functions, and the Workload Hub.
- **Preview:** Git and deployment support for preview item types (ML experiments and models among them), branch workspace admin profiles, the Create Workspace Relation API, file-level Git commit, deployment plans, warehouse pre- and post-deployment scripts, a UDF as a deployment-plan action, and workspace-level workload assignment.
- **Unconfirmed, blocked from demos:** the Terraform provider (open source, outside the Microsoft Fabric support policy; sources conflict on its stage), the umbrella Fabric Admin APIs (per-API stages vary) and the Extensibility Toolkit (the overview carries no stage banner; blocked under tenant or workspace Private Link). The Extensibility Toolkit item CRUD notification API and scheduler are **roadmap** ("currently under development") and not runnable.

**Walkthroughs:** [Operations 06: DevOps lifecycle](../tutorials/capability-refresh/operations/06-devops-lifecycle/README.md), [Operations 07: extensibility and UDF](../tutorials/capability-refresh/operations/07-extensibility-and-udf/README.md). Feature pages: [Git integration](../features/git-integration.md), [Deployment pipelines](../features/deployment-pipelines.md), [Variable libraries](../features/variable-libraries.md), [Fabric extensibility toolkit](../features/fabric-extensibility-toolkit.md), [Roadmap watch list](../features/roadmap-watchlist.md). For model-release guidance see [MLOps for Fabric production](../best-practices/mlops-fabric-production.md).

**Verify.** A deployment produces identical item sets and different variable values per stage, a rollback re-pins the previous version, and the preview and roadmap items are absent from any promised production scope.

**Coverage rows:** `ops-git-integration-core`, `ops-git-supported-items-preview`, `ops-branch-workspaces`, `ops-branch-workspace-admin-profile`, `ops-create-workspace-relation-api`, `ops-file-level-git-commit`, `ops-deployment-pipelines`, `ops-deployment-plans`, `ops-deployment-pipelines-warehouse-scripts`, `ops-variable-libraries`, `ops-fabric-cicd`, `ops-fabric-cli`, `ops-fabric-rest-apis`, `ops-udf-deployment-plan-action`, `ops-workload-hub`, `ops-user-data-functions-core`, `ops-workload-hub-workspace-assignment`, `ops-terraform-provider`, `ops-fabric-admin-apis`, `ops-extensibility-toolkit`, `ops-extensibility-crud-scheduler`.

## References

- [Digital Twin Builder](../features/digital-twin-builder.md)
- [Real-Time Intelligence](../features/real-time-intelligence.md)
- [Eventhouse Vector Database](../features/eventhouse-vector-database.md)
- [Network Security Best Practices](../best-practices/network-security.md)
- [Monitoring & Observability](../best-practices/monitoring-observability.md)
- [IEC 62443 Standard](https://www.iec.ch/cyber-security)
- [Azure IoT Hub Documentation](https://learn.microsoft.com/azure/iot-hub/)
- [OEE Foundation](https://www.oee.com/)

---

## Glossary

| Term | Definition |
|------|-----------|
| **OEE** | Overall Equipment Effectiveness -- composite metric of availability, performance, quality |
| **MTBF** | Mean Time Between Failures |
| **MTTR** | Mean Time To Repair |
| **OPC-UA** | Open Platform Communications Unified Architecture -- industrial interoperability standard |
| **MQTT** | Message Queuing Telemetry Transport -- lightweight IoT messaging protocol |
| **PLC** | Programmable Logic Controller |
| **SCADA** | Supervisory Control and Data Acquisition |
| **OT** | Operational Technology (factory floor systems) |
| **IT** | Information Technology (enterprise systems) |
| **DMZ** | Demilitarized Zone (network buffer between OT and IT) |
| **IEC 62443** | International standard for industrial cybersecurity |
| **CNC** | Computer Numerical Control (precision machining) |
