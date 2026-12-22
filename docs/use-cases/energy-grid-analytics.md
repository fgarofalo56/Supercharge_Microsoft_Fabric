---
hero: assets/heroes/energy-utilities.svg
hero_alt: Smart grid + load forecasting analytics
type: feature
---
# Energy & Utilities: Smart Grid Analytics

> **Last Updated**: 2026-04-27 | **Version**: 1.0
> **Status**: Phase 14 - Commercial Verticals | **Vertical**: Energy & Utilities
> **Compliance**: NERC CIP v7 | **Regulation**: FERC Order 2222, IEEE 1547

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy energy-grid-analytics
    python -m scripts.demo_deploy validate energy-grid-analytics
    python -m scripts.demo_deploy local-run energy-grid-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Energy Grid Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_grid_reliability`, `gold_energy_forecasts`, `gold_revenue_protection`, a report, and a published Data Agent. The report has four pages: Overview, Reliability, Why and Worklist.

---

<div align="center" markdown>

![Domain](https://img.shields.io/badge/Domain-Energy_%26_Utilities-yellow?style=for-the-badge)
![Scale](https://img.shields.io/badge/Scale-1.2M_Meters-blue?style=for-the-badge)
![Compliance](https://img.shields.io/badge/Compliance-NERC_CIP-red?style=for-the-badge)

</div>

---

## Executive Summary

A regional electric utility serves **1.2 million smart meters** across a mixed-generation territory (natural gas, solar, wind) with a **15 GW peak demand**. The Advanced Metering Infrastructure (AMI) generates **15-minute interval readings** producing approximately **35 billion readings per year**. Microsoft Fabric provides the unified analytics platform to transform this telemetry into actionable grid intelligence -- from real-time outage detection to day-ahead load forecasting and renewable integration optimization.

### Business Outcomes

| Metric | Before Fabric | After Fabric | Impact |
|--------|--------------|--------------|--------|
| SAIDI (avg outage minutes) | 142 min | 98 min | -31% |
| Outage detection time | 8-12 min | < 90 sec | -87% |
| Load forecast accuracy (day-ahead) | 91% | 96.5% | +5.5pp |
| Revenue protection (theft detection) | $4.2M/yr loss | $1.1M/yr loss | -74% |
| Demand response participation | 18% | 34% | +89% |
| Renewable curtailment | 6.8% | 3.2% | -53% |

**Estimated Monthly Cost**: ~$20,000 (F64 SKU)
**Annual ROI**: $12-18M from outage reduction, demand response savings, and revenue protection

### Why Unify the Grid Stack

The utility's problem was not a lack of telemetry — it was drowning in it. Thirty-five billion meter readings a year, SCADA events, outage records, weather, and the asset registry each lived in their own system, and the questions that matter most in grid operations — is this a real outage, where will demand peak, which meter is being bypassed, which transformer is about to fail — each required pulling data from a different system and reconciling it by hand. By the time an outage was confirmed, customers had already called; by the time a theft pattern was noticed, the revenue was gone.

Fabric collapses that fragmentation by putting the whole grid into one lakehouse behind one Direct Lake model. The real-time voltage monitoring, the reliability indices, the demand forecast, and the theft detection all read the same validated Silver telemetry, so an outage alert and a SAIDI figure are two views of one record rather than two reconciliations. And because the regulatory reliability report is generated from the same Gold layer as the operations dashboard, the number reported to the regulator and the number the grid operator sees are the same number. The sections that follow walk through how that unification is built — the architecture, the data model, the use cases, and the compliance boundary.

---

## Architecture Overview

```mermaid
graph TB
    subgraph "Data Sources"
        AMI["AMI Head-End<br/>15-min intervals<br/>1.2M meters"]
        SCADA["SCADA/EMS<br/>Real-time grid state<br/>2-4 sec intervals"]
        WX["Weather Services<br/>NWS, satellite, radar"]
        GIS["GIS/Asset Registry<br/>Feeders, transformers, poles"]
        DER["DER Telemetry<br/>Solar/Wind/Battery"]
        OMS["OMS/Outage Mgmt<br/>Trouble tickets"]
    end

    subgraph "Ingestion Layer"
        ES["Eventstream<br/>AMI + SCADA streaming"]
        BATCH["Batch Ingestion<br/>Weather, GIS, billing"]
    end

    subgraph "Real-Time Intelligence"
        EH["Eventhouse<br/>Grid anomaly detection<br/>Voltage sag/swell alerts"]
        KQL["KQL Dashboards<br/>Live grid status"]
    end

    subgraph "Medallion Lakehouse"
        B["Bronze<br/>bronze_meter_readings<br/>bronze_outage_events<br/>bronze_weather_obs"]
        S["Silver<br/>silver_meter_validated<br/>silver_outage_enriched<br/>silver_weather_gridded"]
        G["Gold<br/>gold_grid_reliability<br/>gold_energy_forecasts<br/>gold_revenue_protection"]
    end

    subgraph "Consumption"
        PBI["Power BI<br/>Direct Lake<br/>Grid Operations Dashboard"]
        DR["Demand Response<br/>Event Dispatch"]
        REG["Regulatory Reporting<br/>NERC/FERC filings"]
    end

    AMI --> ES
    SCADA --> ES
    WX --> BATCH
    GIS --> BATCH
    DER --> ES
    OMS --> BATCH

    ES --> EH
    ES --> B
    BATCH --> B
    EH --> KQL

    B --> S --> G

    G --> PBI
    G --> DR
    G --> REG
```

---

## Data Model

### Bronze Layer

#### `bronze_meter_readings`

Raw AMI interval data as received from the head-end system.

| Column | Type | Description |
|--------|------|-------------|
| `meter_id` | STRING | AMI meter identifier (e.g., `MTR-00345921`) |
| `reading_timestamp` | TIMESTAMP | Interval end time (UTC, 15-min aligned) |
| `kwh_delivered` | DOUBLE | Energy delivered to customer (kWh) |
| `kwh_received` | DOUBLE | Energy received from customer -- net metering (kWh) |
| `voltage_a` | DOUBLE | Phase A voltage (volts) |
| `voltage_b` | DOUBLE | Phase B voltage (volts, null for 120V service) |
| `voltage_c` | DOUBLE | Phase C voltage (volts, null for single-phase) |
| `power_factor` | DOUBLE | Power factor (0.0-1.0) |
| `demand_kw` | DOUBLE | Demand in kW for the interval |
| `tamper_flag` | BOOLEAN | Meter tamper detection flag |
| `read_quality` | STRING | Quality code: `ACTUAL`, `ESTIMATED`, `MISSING` |
| `_ingested_at` | TIMESTAMP | Fabric ingestion timestamp |
| `_source` | STRING | Source system identifier |
| `_batch_id` | STRING | Ingestion batch ID |

**Volume**: ~115M records/day (1.2M meters x 96 intervals)
**Partition**: `year/month/day`

#### `bronze_outage_events`

| Column | Type | Description |
|--------|------|-------------|
| `event_id` | STRING | Unique outage event ID |
| `feeder_id` | STRING | Distribution feeder identifier |
| `substation_id` | STRING | Substation identifier |
| `district` | STRING | Operating district |
| `start_datetime` | TIMESTAMP | Outage start time |
| `restore_datetime` | TIMESTAMP | Power restoration time |
| `duration_minutes` | DOUBLE | Outage duration |
| `cause_code` | STRING | IEEE 1366 cause code |
| `cause_description` | STRING | Human-readable cause |
| `customers_affected` | INT | Number of customers interrupted |
| `equipment_failed` | STRING | Failed equipment type |
| `weather_related` | BOOLEAN | Weather-related flag |
| `major_event` | BOOLEAN | Major Event Day (MED) flag per IEEE 1366 |

#### `bronze_weather_observations`

| Column | Type | Description |
|--------|------|-------------|
| `station_id` | STRING | NWS weather station |
| `observation_time` | TIMESTAMP | Observation timestamp |
| `temperature_f` | DOUBLE | Temperature (Fahrenheit) |
| `wind_speed_mph` | DOUBLE | Wind speed |
| `wind_gust_mph` | DOUBLE | Wind gust |
| `precipitation_in` | DOUBLE | Precipitation (inches) |
| `humidity_pct` | DOUBLE | Relative humidity |
| `pressure_mb` | DOUBLE | Barometric pressure |
| `weather_condition` | STRING | Condition category |

### Silver Layer

#### `silver_meter_validated`

Cleansed and validated meter readings with quality enforcement.

| Column | Type | Description |
|--------|------|-------------|
| `meter_id` | STRING | Meter identifier |
| `reading_timestamp` | TIMESTAMP | Interval timestamp |
| `kwh_delivered` | DOUBLE | Validated kWh delivered |
| `kwh_received` | DOUBLE | Validated kWh received |
| `voltage_avg` | DOUBLE | Average voltage across phases |
| `voltage_valid` | BOOLEAN | Within ANSI C84.1 Range A (114-126V @ 120V) |
| `power_factor` | DOUBLE | Power factor |
| `demand_kw` | DOUBLE | Demand kW |
| `read_quality` | STRING | Quality code after validation |
| `tamper_score` | DOUBLE | Theft/tamper probability (0-1) |
| `gap_interpolated` | BOOLEAN | Whether this reading was interpolated |
| `daily_kwh` | DOUBLE | Rolling daily consumption |
| `monthly_kwh` | DOUBLE | Rolling monthly consumption |
| `rate_class` | STRING | Customer rate class |
| `premise_type` | STRING | Residential / Commercial / Industrial |

**Validation Rules**:
- Voltage range: 108-132V for 120V service (ANSI C84.1 Range B extreme)
- kWh must be non-negative
- Intervals must be 15-min aligned
- Gap detection: flag intervals > 15 min apart
- Tamper detection: sudden zero readings, reverse flow anomalies, bypass patterns

#### `silver_outage_enriched`

| Column | Type | Description |
|--------|------|-------------|
| `event_id` | STRING | Outage event ID |
| `feeder_id` | STRING | Feeder ID |
| `district` | STRING | District |
| `duration_minutes` | DOUBLE | Duration |
| `customers_affected` | INT | Customers impacted |
| `cause_category` | STRING | Normalized cause (Weather/Equipment/Vegetation/Animal/Other) |
| `cmi` | DOUBLE | Customer Minutes Interrupted |
| `weather_temp_f` | DOUBLE | Temperature at time of outage |
| `weather_wind_mph` | DOUBLE | Wind speed at time of outage |
| `weather_precip_in` | DOUBLE | Precipitation at time of outage |
| `vegetation_correlated` | BOOLEAN | Correlated with vegetation contact |

### Gold Layer

#### `gold_grid_reliability`

IEEE 1366 reliability indices aggregated by feeder, district, and time period.

| Column | Type | Description |
|--------|------|-------------|
| `period` | STRING | Aggregation period (daily/monthly/quarterly/annual) |
| `period_start` | DATE | Period start date |
| `district` | STRING | Operating district |
| `feeder_id` | STRING | Feeder (null for district-level) |
| `saidi` | DOUBLE | System Average Interruption Duration Index (min) |
| `saifi` | DOUBLE | System Average Interruption Frequency Index |
| `caidi` | DOUBLE | Customer Average Interruption Duration Index (min) |
| `asai` | DOUBLE | Average Service Availability Index |
| `maifi` | DOUBLE | Momentary Average Interruption Frequency Index |
| `customers_served` | INT | Total customers in scope |
| `total_cmi` | DOUBLE | Total Customer Minutes Interrupted |
| `outage_count` | INT | Number of sustained interruptions |
| `med_threshold` | DOUBLE | Major Event Day threshold (2.5 Beta) |
| `excluding_med` | BOOLEAN | Whether MED events are excluded |

**Key Formulas**:
- `SAIDI = SUM(Customer Minutes Interrupted) / Total Customers Served`
- `SAIFI = SUM(Customers Interrupted) / Total Customers Served`
- `CAIDI = SAIDI / SAIFI`
- `ASAI = 1 - (SAIDI / Total Minutes in Period)`

#### `gold_energy_forecasts`

The shipped table (`notebooks/gold/55_energy_grid_kpis.py`) is a daily district load summary with `forecast_date`, `district`, `predicted_mw` (the day's peak demand), `load_factor`, `total_kwh`, `active_meters`, `dr_eligible_mw` and `peak_flag`. The columns below are the **target design** for a model-based forecast with horizons and confidence bands, and the shipped notebook does not produce the bounds, weather or renewable columns.

| Column | Type | Description |
|--------|------|-------------|
| `forecast_datetime` | TIMESTAMP | Forecasted interval |
| `forecast_horizon` | STRING | `hour_ahead`, `day_ahead`, `week_ahead` |
| `district` | STRING | Operating district |
| `predicted_mw` | DOUBLE | Predicted demand (MW) |
| `lower_bound_mw` | DOUBLE | 95% confidence lower bound |
| `upper_bound_mw` | DOUBLE | 95% confidence upper bound |
| `temperature_f` | DOUBLE | Forecast temperature |
| `solar_generation_mw` | DOUBLE | Expected solar generation |
| `wind_generation_mw` | DOUBLE | Expected wind generation |
| `net_load_mw` | DOUBLE | Net load (demand - renewables) |
| `peak_flag` | BOOLEAN | Expected peak period |
| `dr_eligible_mw` | DOUBLE | Demand response capacity available |

#### `gold_revenue_protection`

| Column | Type | Description |
|--------|------|-------------|
| `meter_id` | STRING | Meter identifier |
| `analysis_date` | DATE | Analysis date |
| `theft_score` | DOUBLE | Theft probability (0-1) |
| `anomaly_type` | STRING | METER_TAMPER, MISSING_READS or CONSUMPTION_ANOMALY |
| `estimated_loss_kwh` | DOUBLE | Peer-expected daily kWh for the rate class x theft score x 30-day billing cycle |
| `estimated_loss_usd` | DOUBLE | Estimated loss kWh x average tariff for the rate class |

Only meter-days with a theft score of 0.2 or higher are written, so the row count is the flagged meter-day count. Readings are a sample of 15-minute intervals, so the loss is priced on the rate class's expected daily kWh, not on the few kWh a flagged meter reported.
| `priority` | STRING | Investigation priority (HIGH/MEDIUM/LOW) |
| `last_field_visit` | DATE | Last physical meter inspection |

---

## Use Cases

### 1. Smart Meter Analytics & AMI Data Management

**Challenge**: Processing 35 billion readings/year with quality validation, gap interpolation, and tamper detection at scale.

**Fabric Solution**:
- **Eventstream** ingests 15-min AMI reads from the head-end via Event Hub
- **Bronze** stores raw reads with full fidelity
- **Silver** applies ANSI C84.1 voltage validation, gap interpolation, tamper scoring
- **Gold** aggregates to daily/monthly billing determinants

**KQL for Real-Time Voltage Monitoring**:
```kql
MeterReadings
| where reading_timestamp > ago(1h)
| where voltage_a < 108 or voltage_a > 132
| summarize ViolationCount = count(),
            AvgVoltage = avg(voltage_a),
            AffectedMeters = dcount(meter_id)
    by bin(reading_timestamp, 5m), feeder_id
| where ViolationCount > 10
| order by ViolationCount desc
```

### Why Voltage Monitoring Is the Leading Indicator

Voltage is the grid's vital sign, and the ANSI C84.1 bounds (108–132V on a 120V nominal) are the range within which customer equipment operates safely. A voltage excursion is the earliest visible symptom of a grid problem — a failing transformer, an overloaded feeder, a generation shortfall — and it appears in the AMI telemetry before any customer calls and before any protective device trips. The KQL query is deliberately aggregated by feeder and 5-minute bin rather than alerting on individual meters: a single meter reading out of range is usually a meter fault, but ten meters on the same feeder out of range in the same five minutes is a feeder-level event that needs an operator's attention. The `ViolationCount > 10` threshold is the noise floor — it filters the meter faults and surfaces the systemic events, which is the difference between a useful alert and a pager that cries wolf.

The tamper scoring in Silver is the revenue-protection counterpart. A meter being bypassed shows a characteristic signature — consumption that drops implausibly, or a voltage reading that suggests the meter has been opened — and the tamper score flags it for field investigation. The gap interpolation is the quieter function: a meter that stops reporting has its consumption estimated for billing, but the interpolation is marked so a downstream analysis knows the difference between a measured value and an estimate. At 35 billion readings a year, these quality functions are not optional — they are what makes the difference between a billing system that is mostly right and one that is provably right.

### 2. Grid Reliability (SAIDI/SAIFI/CAIDI)

**Challenge**: Calculating IEEE 1366 reliability indices across 200+ feeders with Major Event Day exclusion.

**Fabric Solution**:
- Outage events flow from OMS into bronze, enriched with weather in silver
- Gold computes reliability indices at feeder, district, and system levels
- Power BI Direct Lake dashboard shows real-time reliability trends

**DAX for Reliability Dashboard**:
```dax
SAIDI Current Year =
VAR _TotalCMI = SUM(gold_grid_reliability[total_cmi])
VAR _TotalCustomers = SUM(gold_grid_reliability[customers_served])
RETURN
    DIVIDE(_TotalCMI, _TotalCustomers, 0)
```

### 3. Demand Response Optimization

**Challenge**: Identifying and dispatching demand response resources during peak events to avoid capacity purchases.

**Fabric Solution**:
- Day-ahead load forecast identifies potential peak exceedance
- Customer segmentation scores DR eligibility by rate class and historical response
- Automated dispatch recommendations with MW reduction targets

### Why Demand Response Is a Forecasting Problem

Demand response only works if you know the peak is coming. A utility that dispatches DR resources reactively — after demand has already spiked — has missed the window, because DR resources (customers agreeing to curtail, thermostats being adjusted, batteries discharging) take time to spin up. The day-ahead load forecast is therefore the enabling capability: it identifies a potential peak exceedance a day in advance, which is enough lead time to dispatch DR resources and avoid buying peak capacity on the spot market, where prices during a peak event can be orders of magnitude above normal. The customer-segmentation scoring is the other half — not every customer can or will curtail, so the DR-eligibility score identifies which customers, by rate class and historical response, are worth dispatching. The MW-reduction target ties it together: the forecast says how much the peak will exceed capacity, and the dispatch recommendation says which resources to call on to close that gap. The 89% increase in DR participation is the payoff — a forecast-driven program can offer customers advance notice and targeted incentives, which is why participation roughly doubles.

### 4. Renewable Integration & Curtailment Reduction

**Challenge**: Balancing intermittent solar (4.2 GW installed) and wind (2.1 GW) generation with grid stability requirements.

**Fabric Solution**:
- Combine DER telemetry with weather forecasts for generation prediction
- Identify curtailment patterns and recommend battery storage dispatch
- Track renewable portfolio standard (RPS) compliance

### Why Curtailment Is the Integration Problem

Renewable curtailment — deliberately reducing solar or wind output below what the resource could produce — is the visible symptom of the integration challenge. The grid must balance supply and demand instantaneously, and intermittent renewables cannot be dispatched up to meet demand the way a gas plant can; when solar floods the grid at midday and demand is low, the excess has nowhere to go, and the only options are to store it, shift demand to it, or curtail it. Curtailment is the worst of the three — it is clean energy generated and then thrown away — so the 53% curtailment reduction is a direct measure of the platform's value. The generation prediction (combining DER telemetry with weather forecasts) is what makes the alternatives possible: if you know a solar surplus is coming at noon, you can pre-charge the batteries and pre-cool the buildings to absorb it, rather than curtailing it after the fact. The battery-dispatch recommendation is the optimization that turns the forecast into action — charge when renewables are surplus, discharge when they are short — and the RPS tracker is the compliance layer that makes the whole program legible to the regulator.

### 5. Vegetation Management

**Challenge**: Correlating outage data with weather, satellite imagery, and vegetation growth cycles to prioritize tree trimming.

**Fabric Solution**:
- Outage cause analysis identifies vegetation-related interruptions
- Weather correlation (wind + precipitation) highlights vulnerable feeders
- Predictive model prioritizes trimming routes by outage risk

### Why Vegetation Management Is Predictive, Not Reactive

Vegetation — trees contacting lines — is the single largest cause of distribution outages for most utilities, and it is also one of the most preventable. The traditional approach is cyclical trimming on a fixed schedule, which over-trims low-risk corridors and under-trims high-risk ones because the schedule is set by calendar, not by risk. The predictive approach inverts that: the outage-cause analysis identifies which interruptions were vegetation-related, the weather correlation identifies which feeders are vulnerable under which conditions (a feeder that is fine in calm weather but fails in wind is a vegetation problem waiting for a storm), and the model prioritizes trimming routes by predicted outage risk rather than by rotation. The result is that the trimming budget — always finite — is spent where it prevents the most customer-minutes of interruption, which is why vegetation management shows up in the SAIDI improvement. It is a quiet example of the platform's value: not a glamorous real-time capability, but a reallocation of an existing maintenance budget toward the feeders where the data says the next storm will bite.

### 6. Revenue Protection (Theft Detection)

**Challenge**: Identifying energy theft patterns across 1.2M meters, including meter bypass, magnetic interference, and billing anomalies.

**Fabric Solution**:
- Silver layer calculates tamper scores using consumption pattern analysis
- Gold layer ranks meters by theft probability for field investigation
- Estimated annual recovery: $3.1M

---

## NERC CIP Compliance

### Critical Infrastructure Protection Requirements

Microsoft Fabric deployment for BES (Bulk Electric System) data must comply with NERC CIP standards:

| Standard | Requirement | Fabric Implementation |
|----------|-------------|----------------------|
| **CIP-002** | BES Cyber System Categorization | Classify Fabric workspace assets by impact level |
| **CIP-003** | Security Management Controls | Workspace RBAC, sensitivity labels, audit policies |
| **CIP-004** | Personnel & Training | Azure AD PIM for elevated access, training logs |
| **CIP-005** | Electronic Security Perimeter | Private endpoints, VNet integration, IP allowlists |
| **CIP-007** | System Security Management | Patch management via Fabric SaaS, endpoint protection |
| **CIP-009** | Recovery Plans | BCDR with geo-redundant OneLake, Fabric mirroring |
| **CIP-011** | Information Protection | Purview sensitivity labels, CMK encryption |
| **CIP-013** | Supply Chain Risk Mgmt | Azure compliance certifications, vendor assessments |

### Electronic Security Perimeter (ESP) Configuration

```bicep
// BES Cyber System isolation via private endpoints
resource fabricEndpoint 'Microsoft.Network/privateEndpoints@2023-09-01' = {
  name: 'pe-fabric-bes'
  location: location
  properties: {
    privateLinkServiceConnections: [
      {
        name: 'fabric-bes-connection'
        properties: {
          privateLinkServiceId: fabricCapacity.id
          groupIds: ['fabric']
        }
      }
    ]
    subnet: {
      id: besSubnetId  // Dedicated BES subnet
    }
  }
}
```

### Audit Log Requirements (CIP-007-7 R5)

All access to BES cyber system data must be logged and retained for minimum 3 years:

```kql
// NERC CIP audit trail query
FabricAuditLogs
| where TimeGenerated > ago(90d)
| where WorkspaceName contains "BES" or WorkspaceName contains "GRID"
| where Operation in ("ReadData", "WriteData", "DeleteData", "ModifyPermission")
| project TimeGenerated, UserPrincipalName, Operation,
          ItemName, WorkspaceName, ClientIP
| order by TimeGenerated desc
```

### Data Classification

| Data Category | CIP Classification | Handling |
|--------------|-------------------|----------|
| AMI meter reads | Low BES Impact | Standard encryption, workspace isolation |
| SCADA telemetry | Medium/High BES Impact | ESP, restricted access, enhanced audit |
| Grid topology | BES Cyber System Info | BCSI protection, need-to-know access |
| Customer PII | Non-BES, PII regulated | Purview labels, masking in silver layer |

---

## Implementation Timeline

```mermaid
gantt
    title Energy Grid Analytics - Implementation Phases
    dateFormat YYYY-MM-DD
    section Foundation
        Workspace & security setup       :a1, 2026-01-06, 10d
        AMI data ingestion pipeline       :a2, after a1, 14d
        Bronze/Silver medallion           :a3, after a2, 10d
    section Analytics
        Reliability indices (SAIDI/SAIFI) :b1, after a3, 10d
        Load forecasting models           :b2, after b1, 14d
        Revenue protection scoring        :b3, after b1, 10d
    section Advanced
        Renewable integration             :c1, after b2, 14d
        Vegetation management             :c2, after b3, 10d
        Demand response automation        :c3, after c1, 10d
    section Compliance
        NERC CIP audit & controls         :d1, after a1, 60d
        Regulatory reporting              :d2, after b1, 20d
```

---

## Cost Model

### Monthly Fabric Costs (F64 SKU)

| Component | CU Consumption | Monthly Cost |
|-----------|---------------|--------------|
| AMI batch ingestion (115M rows/day) | 12 CU-hours/day | $4,800 |
| Eventstream (real-time AMI + SCADA) | 8 CU-hours/day | $3,200 |
| Eventhouse (grid anomaly detection) | 4 CU-hours/day | $1,600 |
| Silver validation pipelines | 6 CU-hours/day | $2,400 |
| Gold aggregation & ML | 8 CU-hours/day | $3,200 |
| Power BI Direct Lake | 10 CU-hours/day | $4,000 |
| OneLake storage (Delta, ~2TB/month) | — | $800 |
| **Total** | | **~$20,000** |

### ROI Analysis

| Benefit Category | Annual Value |
|-----------------|-------------|
| Outage reduction (31% SAIDI improvement) | $6.2M |
| Demand response savings (avoided capacity) | $3.8M |
| Revenue protection (theft detection) | $3.1M |
| Renewable curtailment reduction | $1.4M |
| Vegetation management optimization | $0.9M |
| **Total Annual Benefit** | **$15.4M** |
| **Annual Fabric Cost** | **$240K** |
| **Net ROI** | **$15.2M (63:1)** |

---

## Power BI Dashboard

### Grid Operations Command Center

**Page 1: System Overview**
- System-wide SAIDI/SAIFI gauges with YTD vs target
- Real-time generation mix (gas/solar/wind/battery)
- Active outages map with customer count
- Current demand vs forecast vs capacity

**Page 2: Reliability Analytics**
- SAIDI/SAIFI trend by month (3-year history)
- Worst-performing feeders ranked by CMI
- Outage cause Pareto chart
- Major Event Day timeline

**Page 3: Demand & Forecasting**
- Day-ahead load forecast with confidence bands
- Peak demand heatmap (hour x day-of-week)
- Demand response event history and MW reduction achieved
- Temperature-load scatter with regression

**Page 4: Revenue Protection**
- Theft detection scores distribution
- High-priority investigation queue
- Estimated loss by district
- Field visit outcomes tracking

**Page 5: Renewable Performance**
- Solar/wind generation vs forecast
- Curtailment events timeline
- Battery storage dispatch optimization
- RPS compliance tracker

---

## Data Flow & Table Schemas

The energy-grid pipeline is the highest-volume in the POC: 35 billion meter readings a year is a different order of magnitude than any other domain, and the architecture is shaped by that scale. The pipeline splits into a real-time telemetry path and a batch analytics path that share the same underlying grid assets.

### Real-Time Path (AMI Telemetry, SCADA)

Smart-meter readings and SCADA telemetry arrive through the Eventstream into the Eventhouse for real-time voltage and outage monitoring, and into the Bronze lakehouse as the durable record. A Bronze meter-reading row carries `meter_id`, `reading_timestamp`, `voltage_a`/`voltage_b`/`voltage_c`, `kw`, `kvar`, and the standard `batch_id` / `ingestion_timestamp` metadata. Because AMI reads arrive at high volume and can gap or duplicate on a network retry, the Silver layer applies ANSI C84.1 voltage validation, interpolates gaps, and scores for tamper before a reading is accepted into the billing-determinant aggregates.

### Batch Path (OMS, Weather, Asset Registry)

Outage-management events, weather, and the asset registry arrive as batch. Because these are reference and event data, Silver treats them as slowly-changing — the asset registry tracks effective-dated equipment attributes so a transformer replacement doesn't rewrite outage history. The Gold layer produces `gold_grid_reliability` (SAIDI/SAIFI/CAIDI by feeder, district, and system), `gold_energy_forecasts` (daily peak demand and load factor by district), and `gold_revenue_protection` (meter-level theft scores and estimated losses). A renewable-performance table (generation versus forecast, curtailment, RPS compliance) is a **suggested extension** that no notebook builds.

### Why the Reliability Indices Are the Regulatory Core

SAIDI, SAIFI, and CAIDI are not internal KPIs — they are the IEEE 1366 reliability indices that utility regulators use to judge a utility's performance, and they are computed to a precise standard. SAIDI (System Average Interruption Duration Index) is the total customer-minutes of interruption per customer served; SAIFI (System Average Interruption Frequency Index) is the number of interruptions per customer; CAIDI (Customer Average Interruption Duration Index) is SAIDI divided by SAIFI — the average length of an outage once one occurs. The Major Event Day exclusion is the subtle part: IEEE 1366 defines a statistical threshold (the "2.5 beta" method) for excluding catastrophic days — hurricanes, ice storms — from the indices, on the grounds that a utility's day-to-day reliability is a different question than its storm response. Computing the indices in the Gold layer, with the MED exclusion applied consistently, is what makes the reliability dashboard a regulatory artifact rather than just an operational one.

---

## Operations & Monitoring

### Refresh Cadence

| Layer | Schedule | Mechanism |
|-------|----------|-----------|
| Bronze (telemetry) | Continuous | Eventstream → Eventhouse + lakehouse |
| Bronze (batch) | Daily | OMS / weather / asset extract |
| Silver | Hourly | Pipeline-triggered notebook |
| Gold (reliability) | Daily | Pipeline-triggered notebook |
| Gold (demand forecast) | Hourly | Forecast scoring job |
| Semantic model | Automatic | Direct Lake |

### Data Quality Gates

The Silver notebook enforces the checks that keep the grid analytics trustworthy:

- **Voltage sanity** — readings must satisfy ANSI C84.1 bounds; out-of-range values are flagged, not silently dropped.
- **Gap detection** — a meter that stops reporting is flagged; gaps are interpolated for billing but the interpolation is marked.
- **Uniqueness** — `meter_id` + `reading_timestamp` must be unique after dedup.
- **Referential integrity** — `meter_id` and `feeder_id` must resolve against the asset registry.

### Alerting

- **Voltage violation cluster** — a feeder with a sustained voltage-violation count alerts the operations team to a potential equipment problem.
- **Demand forecast deviation** — actual demand diverging from the day-ahead forecast beyond the confidence band triggers a review.
- **Theft score spike** — a sudden rise in high-priority theft scores in a district flags a possible metering issue or organized theft.

---

## Troubleshooting

| Symptom | Likely Cause | Resolution |
|---------|--------------|------------|
| SAIDI suddenly drops to zero | The OMS feed stopped; no outages are landing | Check the OMS extract; a silent feed failure looks like perfect reliability |
| Voltage violations flood | A SCADA calibration drift, or a real event | Check whether one feeder dominates; a single-feeder spike is equipment, a system-wide spike is calibration |
| Demand forecast is flat | The weather feature feed failed | Verify the temperature join; a flat forecast usually means the weather covariate is missing |
| Theft scores all identical | The scoring job failed and is serving stale scores | Check the pipeline run and the model endpoint |
| MED exclusion never fires | The 2.5-beta threshold is computed on too-short history | Extend the historical baseline; the threshold needs several years to be stable |

---

## Governance & Responsible Use

### NERC CIP Boundary

Grid operational data is Critical Infrastructure Protection (CIP) regulated — it is Bulk Electric System (BES) Cyber System Information, and its disclosure is a security risk, not just a privacy one. The CIP section details the control mapping; the architectural point is that the telemetry and asset data is segmented, access is role-based and logged, and the most sensitive network-topology detail never leaves the restricted enclave. The medallion pipeline operates on the operational data; the CIP boundary governs who can see it.

### Responsible Use

The theft-detection score carries a real false-positive risk — a high score means a meter's consumption pattern matches a theft signature, not that theft occurred. A legitimate change (a new appliance, a home business, a meter fault) can look like theft. The score feeds a field-investigation queue, and a human verifies before any action — the score is a prioritization screen, not an accusation, and the consequences of a false accusation (a wrongful disconnect, a damaged customer relationship) are why the human stays in the loop.

---

## Limitations & Data Caveats

- **Synthetic vs. real.** On the generator, meter, outage, and demand patterns are realistic but invented — fine for demonstrating the architecture, not for real grid operations.
- **AMI gaps are interpolated.** A meter that stops reporting has its gaps filled for billing, but the interpolation is an estimate — a long gap is a known unknown, not a measured value.
- **Theft scores are screens.** A high theft score is a consumption anomaly worth a field visit, not a determination of theft.
- **Demand forecasts are weather-bound.** The day-ahead forecast is only as good as the weather forecast feeding it; a sudden unforecast weather shift degrades it.

---

## Extending the Use Case

- **Distributed-energy-resource (DER) integration** — rooftop solar and home batteries are behind the meter; incorporating them would sharpen both the demand forecast and the renewable-performance tracking.
- **Predictive asset maintenance** — the asset registry and outage history already land; a failure-propensity model per transformer would shift maintenance from reactive to predictive.
- **Cross-domain enrichment** — the conformed geography dimension joins against the weather and natural-resources domains for questions like storm-impact prediction.
- **Copilot grounding** — the Gold reliability and demand tables are prime grounding content for the repo's Copilot Chat, improving natural-language answers about grid health.

Each extension reuses the existing streams, medallion notebooks, and conformed dimensions — adding a capability is an increment on the architecture, not a rebuild. That is the payoff for keeping one set of conformed asset and geography dimensions across all six use cases: a new grid question — whether it is about reliability, demand, renewables, or revenue — is answered by extending the existing Gold layer, not by reconciling another operational silo — which is the whole point of unifying the grid on one platform in the first place — one grid, many questions, and no reconciliation project standing between them — ever again, for any use case, at any scale, on any single feeder, ever.

---


---

## Fabric capability refresh (verified 2026-12-04)

This section maps the grid analytics scenario above to the Fabric capabilities added or corrected in the 2026-12-04 capability refresh, grouped by business outcome. Everything is **authored but not executed in Fabric**: each walkthrough pairs a local simulation on synthetic data with portal steps whose expected observations come from Microsoft Learn. Preview features are labelled preview and are not production commitments. Evidence for each status is in the [coverage audit](../validation/fabric-capability-audit.md).

### Outcome 1: Reach substation and SCADA data that sits behind the utility firewall

**Business outcome.** Meter-data, outage-management and asset-register systems that live on-premises or in a private network feed the grid lakehouse on a schedule, without opening inbound firewall ports.

- **On-premises data gateway (GA)** for SCADA-adjacent databases and file shares; Oracle mirroring needs gateway version 3000.282.5 or later. The manual update option and **soft delete** (a deleted gateway is retained for 30 days by default) are **preview**.
- **Virtual network data gateway (GA)** for cloud sources in a private network. It needs a P, F (F8 or larger recommended) or A4+ SKU, is not supported in GCC L2 (GCC L4 and L5 are supported), and has an OAuth2 token refresh limitation. Autoscaling and the modern evaluation engine are **preview**.
- **Connections:** recency properties and the SharePoint site picker are **preview**; REST APIs for connections and gateways are **preview** and are the route to automate gateway inventory.

**Walkthrough:** [Capability refresh 06: pipelines, orchestration and gateways](../tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md). Feature pages: [VNet data gateway](../features/vnet-data-gateway.md), [Gateway PowerShell automation](../features/gateway-powershell-automation.md).

**Verify.** The gateway shows online in the Manage connections and gateways page, a connection test succeeds with the intended credential, and a pipeline run against the source returns the expected row count. Review who is in the gateway and connection role lists as an access control.

**Coverage rows:** `dm-connections-recency-sharepoint-picker`, `dm-opdg`, `dm-opdg-update-softdelete`, `dm-vnet-gateway`, `dm-vnet-gateway-autoscale-modern-engine`, `dm-connections-gateways-rest-apis`.

### Outcome 2: Run the nightly load-forecast and loss-calculation Spark jobs faster and cheaper

**Business outcome.** Interval-meter aggregation, load forecasting and loss calculations finish inside the planning window with fewer capacity units.

- **Native execution engine (GA)** (Velox/Gluten, `spark.native.enabled`) on Runtime 1.3 and 2.0 for Parquet and Delta, including Python and Scala UDFs and complex types. Unsupported operators fall back to the JVM, and the Spark Advisor shows fallback alerts, so measure the fallback rate rather than assuming a speed-up.
- **Preview:** runtime release channels (the early access channel does not use the Starter Pool and needs `spark.fabric.pools.skipStarterPools=true`), Efficient Scaledown (needs the native engine and shuffle to Azure Blob), and the JobInsight diagnostics library.
- **GA:** capacity-level job concurrency and queue monitoring, notebook and pipeline high concurrency (shared Spark sessions), and Quick versus Full environment library publish modes (Quick publishes in about 5 seconds, installs at notebook session start, and applies to notebooks only, not Spark job definitions).

**Walkthrough:** [Analytics 02: Spark runtime, compute and performance](../tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md). Feature pages: [Spark compute and drivers](../features/spark-compute-and-drivers.md), [Spark environments and job definitions](../features/spark-environments-job-definitions.md).

**Verify.** Run the same job with the native engine on and off against the same synthetic interval data and compare row counts first (they must match exactly), then duration and capacity usage. Confirm any fallback operators in the Advisor output.

**Coverage rows:** `analytics-spark-release-channels`, `analytics-spark-native-execution-engine`, `analytics-spark-nee-udfs-complex-types`, `analytics-spark-efficient-scaledown`, `analytics-spark-jobinsight-library`, `analytics-spark-job-monitoring-concurrency`, `analytics-spark-notebook-high-concurrency`, `analytics-spark-environment-library-publish-modes`.

### Outcome 3: Share grid data with partners and other engines without copying it

**Business outcome.** A regional transmission partner or a regulator's analytics tool reads curated grid tables in place.

- **Delegated OneLake shortcuts (preview)** authenticate with an organizational account, service principal or workspace identity, including across tenants. Same-tenant OneLake shortcuts are passthrough by default.
- **Table format virtualization (GA):** Delta to Iceberg and Iceberg to Delta. Output is Iceberg V2, Parquet only, with fewer than 5,000 commits and 5 seconds to 2 minutes of latency, and Delta-to-Iceberg access needs the auto-conversion setting. The **Iceberg REST catalog endpoint and Delta table APIs** are listed as GA, though the GA label for the catalog APIs is not stated in the article, so describe it with care. The **table read API** is **preview** and enforces OneLake security.

**Walkthroughs:** [Analytics 01](../tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md), [Analytics 05: OneLake open formats and interop](../tutorials/capability-refresh/analytics/05-onelake-open-formats-interop/README.md). Feature pages: [OneLake Iceberg interop](../features/onelake-iceberg-interop.md), [OneLake security](../features/onelake-security.md).

**Verify.** The partner identity reads exactly the tables its role allows (and gets a denial on others), and a converted Iceberg table returns the same row count as the Delta source.

**Coverage rows:** `analytics-lakehouse-delegated-onelake-shortcuts`, `analytics-onelake-iceberg-delta-virtualization`, `analytics-onelake-table-apis-iceberg-rest`, `analytics-onelake-table-read-api`.

### Outcome 4: Alert the control room on grid conditions and act automatically

**Business outcome.** The operations desk sees live feeder load, voltage excursions and outages on dashboards and maps, and is alerted only when a condition changes.

- **Activator (GA):** eventstream-based objects, properties and rules with email and Teams; stateful conditions (`BECOMES`, `INCREASES`, `DECREASES`, `EXIT RANGE`, heartbeat); actions that run pipelines, notebooks, Spark jobs, dataflows, user data functions and copy jobs; and query-based alerts on Power BI reports and Real-Time Dashboards. Publishing a business event as an action is **preview**.
- **Preview:** rules on Warehouse SQL queries, and the rule management hub, catalog and parameter passing. Both are covered, with capacity-cost caveats, in [Alerting and Data Activator](../best-practices/alerting-data-activator.md).
- **Real-Time Dashboards (GA):** tiles, parameters, live refresh and KPI and richer visuals; time series and the AI custom visual builder, and an ontology as dashboard source, are **preview**.
- **Maps (GA):** lakehouse and eventhouse layers with data-driven styling. Ontology layers, external feature services, maps in Real-Time Dashboards and some related items are **preview**; Activator alerts apply only to eventhouse layers.
- **Anomaly detection** on Eventhouse tables is **preview**; setting alerts from the detector is Public preview in the matrix (the tracker lists it GA, but it needs the preview detector). **Copilot for Real-Time Intelligence** (natural language to KQL, dashboard generation) is GA and needs the Copilot tenant settings; cross-geo AI processing applies outside the US and EU.

**Walkthrough:** [Capability refresh 04: Activator, dashboards and maps](../tutorials/capability-refresh/intelligence/04-activator-dashboards-maps/README.md). Feature pages: [Data Activator](../features/data-activator.md), [Maps in Fabric](../features/maps-in-fabric.md), [Anomaly detection in RTI](../features/anomaly-detection-rti.md).

**Verify.** A rule previewed against history reports an expected firing count, a stateful rule fires once per transition rather than per event, and the Copilot-generated KQL returns the same rows as the hand-written query on the same data. Verify grounding, permissions and schema, not exact answer text.

**Coverage rows:** `intel-activator-core-rules-objects`, `intel-activator-stateful-conditions`, `intel-activator-fabric-item-actions`, `intel-activator-query-visibility-and-sources`, `intel-activator-warehouse-sql-query-rules`, `intel-activator-rule-management-catalog-parameters`, `intel-realtime-dashboard-core`, `intel-realtime-dashboard-visuals-kpi-timeseries`, `intel-realtime-dashboard-ontology-source`, `intel-maps-core-eventhouse-lakehouse-layers`, `intel-maps-external-feature-services-oap`, `intel-anomaly-detection-rti`, `intel-anomaly-detection-set-alerts`, `intel-rti-copilot-kql-dashboards`.

> Responsible-use note: these are operational monitoring controls on synthetic data. They do not replace utility control-room procedures or any regulatory assurance process.

## References

- [IEEE 1366 - Electric Power Distribution Reliability Indices](https://standards.ieee.org/standard/1366-2012.html)
- [ANSI C84.1 - Electric Power Systems and Equipment Voltage Ratings](https://www.nema.org/standards/view/ansi-c84-1)
- [NERC CIP Standards](https://www.nerc.com/pa/Stand/Pages/CIPStandards.aspx)
- [FERC Order 2222 - DER Participation](https://www.ferc.gov/ferc-order-no-2222-explainer-facilitating-participation-electricity-markets-distributed-energy)
- [Microsoft Fabric Real-Time Intelligence](https://learn.microsoft.com/en-us/fabric/real-time-intelligence/)
- [Eventstream for IoT Ingestion](https://learn.microsoft.com/en-us/fabric/real-time-intelligence/event-streams/overview)

---

> **Next**: [Tutorial 51 - Energy & Utilities](../tutorials/51-energy-utilities/README.md) |
> **Related**: [Real-Time Intelligence](../features/real-time-intelligence.md) | [Medallion Architecture](../best-practices/medallion-architecture-deep-dive.md)
