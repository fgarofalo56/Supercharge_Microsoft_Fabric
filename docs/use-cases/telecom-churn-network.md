---
hero: assets/heroes/telecommunications.svg
hero_alt: Telecom churn + network quality analytics
type: feature
---
# Telecom Churn Prediction & Network Quality Analytics

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy telecom-churn-network
    python -m scripts.demo_deploy validate telecom-churn-network
    python -m scripts.demo_deploy local-run telecom-churn-network
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Telecom Churn and Network`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_telecom_churn`, `gold_network_kpis`, `gold_telecom_arpu`, a report, and a published Data Agent. The report has four pages: Overview, Why, Network and Worklist.

## Use Case Overview

| Attribute | Detail |
|-----------|--------|
| **Industry** | Telecommunications (Regional Wireless Carrier) |
| **Scale** | 3.5M subscribers, 8,000 cell sites, MVNO + postpaid + prepaid |
| **Fabric SKU** | F64 (P1 equivalent) |
| **Estimated Cost** | ~$20,000/month |
| **Primary Compliance** | CPNI (47 CFR 64.2001-2009), GDPR (EU roaming subscribers) |
| **ROI** | 1% churn reduction = ~$12M ARR retained |

---

## Business Context

Regional wireless carriers face relentless competitive pressure from national operators
and MVNOs. Subscriber churn averages 1.5-2.5% monthly, making retention the single
largest lever for revenue protection. Meanwhile, 5G rollout demands precise capacity
planning to maximise capital efficiency.

This use case deploys Microsoft Fabric to unify call detail records (CDRs), network
performance telemetry, subscriber profiles, and billing data into a single analytics
platform. Five interconnected workstreams deliver measurable business value:

1. **Churn Prediction** -- propensity scoring and retention offer optimisation
2. **Network Quality Analytics** -- dropped calls, throughput, latency by cell/sector
3. **Revenue Assurance** -- rating accuracy, unbilled usage, fraud detection
4. **Customer Experience Management** -- NPS drivers, journey analytics
5. **5G Capacity Planning** -- traffic forecasting, small cell placement

### Why the Five Workstreams Are One Platform

The five workstreams are listed separately because they have different owners and different cadences, but they are one platform for a reason: they share the same subscribers, the same cells, and the same usage records, and their most valuable questions live at the seams. Does poor network quality drive churn? That is Workstream 1 reading Workstream 2's data. Does a billing error drive a complaint and then a churn? That is Workstream 3 feeding Workstream 4 feeding Workstream 1. Is a congested cell worth a small-cell upgrade? That is Workstream 2's utilization data answering Workstream 5's capital question. On separate systems each of these is a cross-team data-extraction project; on one lakehouse with conformed subscriber and cell dimensions, each is a join. The conformed-dimension discipline is what turns five departmental tools into one carrier-grade nervous system, and it is why the architecture invests in getting the shared dimensions right before any of the workstream analytics.

---

## Architecture

### High-Level Data Flow

```
+-------------------+     +------------------+     +--------------------+
| CDR / xDR Feeds   |---->| Eventstream      |---->| Eventhouse (KQL)   |
| (voice, data, SMS)|     | (real-time ingest)|     | (real-time network |
+-------------------+     +------------------+     |  KPIs, 15-min agg) |
                                                    +--------------------+
+-------------------+     +------------------+            |
| Subscriber CRM    |---->| Lakehouse Bronze |<-----------+
| (batch daily)     |     |                  |
+-------------------+     +--------+---------+
                                   |
+-------------------+     +--------v---------+
| Network Mgmt      |---->| Lakehouse Silver |
| (PM counters,     |     | (enriched CDRs,  |
|  alarms, config)  |     |  validated subs)  |
+-------------------+     +--------+---------+
                                   |
                          +--------v---------+
                          | Lakehouse Gold   |
                          | - gold_telecom_churn
                          | - gold_network_kpis
                          | - gold_telecom_arpu
                          | (suggested: revenue assurance,
                          |  customer experience, capacity plan)
                          +------------------+
```

### Medallion Tables

| Layer | Table | Description |
|-------|-------|-------------|
| Bronze | `bronze_telecom_cdr` | Raw CDR/xDR records (voice, data, SMS) |
| Bronze | `bronze_telecom_subscribers` | Raw subscriber profiles from CRM |
| Bronze | `bronze_telecom_cell_sites` | Cell site configuration and coordinates |
| Bronze | `bronze_telecom_network_pm` | Performance management counters (15-min) |
| Bronze | `bronze_telecom_alarms` | Network alarms and fault events |
| Silver | `silver_telecom_usage` | Enriched CDRs joined with subscriber + cell site |
| Silver | `silver_telecom_subscriber_360` | Cleansed subscriber with usage aggregates |
| Silver | `silver_telecom_network_quality` | Validated PM counters with derived metrics |
| Gold | `gold_telecom_churn` | Churn propensity scores and feature vectors |
| Gold | `gold_network_kpis` | Network KPIs by cell, sector, hour |
| Gold | `gold_telecom_arpu` | Average revenue per user by plan type |
| Suggested | Revenue assurance, customer experience and capacity plan tables | Rating discrepancies, NPS drivers and 5G traffic forecasts; no notebook builds these |

---

## Workstream 1: Churn Prediction

### Problem Statement

Monthly churn of 2.1% costs the carrier ~$100M annually in lost revenue and subscriber
acquisition costs ($350-450 per gross add). Proactive retention campaigns targeting
high-propensity churners can reduce churn by 15-25% when paired with optimised offers.

### Feature Engineering

Features are computed in the Gold layer from Silver aggregates:

| Feature | Source | Window |
|---------|--------|--------|
| `usage_trend_30d` | CDR daily aggregates | 30-day slope of data usage |
| `voice_minutes_trend` | CDR voice records | 30-day slope of voice minutes |
| `complaint_count_90d` | CRM interactions | Count of complaints in 90 days |
| `tenure_months` | Subscriber profile | Months since activation |
| `contract_remaining_days` | Subscriber profile | Days until contract end |
| `plan_changes_6m` | CRM transactions | Plan changes in 6 months |
| `payment_late_count` | Billing system | Late payments in 12 months |
| `avg_data_usage_gb` | CDR data records | 30-day average daily data |
| `roaming_sessions` | CDR records | International roaming count |
| `dropped_call_rate` | Network PM | Personal dropped call ratio |
| `avg_download_speed` | Network PM | Mean DL throughput experienced |
| `customer_lifetime_value` | Billing | Total revenue to date |
| `device_age_months` | CRM | Months since last device upgrade |
| `overage_charges` | Billing | Out-of-plan usage charges |

### Propensity Scoring

The churn model uses a gradient-boosted tree (LightGBM) trained on 12 months of
historical churn labels. The model outputs a probability score (0.0 - 1.0) per
subscriber, refreshed daily.

**Scoring tiers:**
- **High risk (>0.7):** Immediate retention intervention -- dedicated agent call
- **Medium risk (0.4-0.7):** Targeted offer via SMS/app push (e.g., 20% discount, data bonus)
- **Low risk (<0.4):** Standard engagement programmes

### Why the Feature Set Mixes Usage, Network, and Billing

The feature list is deliberately drawn from all three of the carrier's data domains because churn is rarely caused by one thing. A subscriber who is using less data (usage trend), experiencing more dropped calls (network quality), and paying late (billing) is a very different retention problem than one who is simply at the end of a contract — and the right intervention differs accordingly. The network-quality features (`dropped_call_rate`, `avg_download_speed`) are the ones a CRM-only churn model would miss entirely, and they are often the most actionable: a subscriber churning over poor coverage needs a network fix or a candid conversation, not a discount. This is the concrete payoff of the conformed-dimension architecture — the churn model can reach into the network PM data because the subscriber and cell dimensions are shared, so a network engineer's data becomes a retention analyst's feature without a reconciliation project.

### Why LightGBM, and Why Daily Scoring

LightGBM fits the problem because it is tabular, high-cardinality (millions of subscribers), and the features are a mix of continuous trends and categorical counts. Gradient boosting captures the non-linear interactions — a short contract matters more when usage is also declining — without manual feature crosses. The daily scoring cadence is a deliberate trade: churn is a slow-moving signal, so real-time scoring would add cost without adding much signal, but weekly scoring would let a high-risk subscriber slip past the intervention window. Daily is the cadence at which a retention campaign can actually act. The tiered actions are calibrated to the cost of the intervention against the subscriber's lifetime value — a dedicated agent call is expensive and reserved for high-value, high-risk subscribers, while a low-risk subscriber gets a cheap automated touch.

### Retention Offer Optimisation

A contextual bandit model selects the optimal retention offer from a portfolio:

| Offer ID | Description | Cost | Historical Save Rate |
|----------|-------------|------|---------------------|
| RET-01 | 20% discount for 3 months | $15/mo | 38% |
| RET-02 | Free device upgrade (mid-tier) | $200 one-time | 52% |
| RET-03 | Data plan upgrade (free 6 mo) | $10/mo | 41% |
| RET-04 | Loyalty points bonus | $25 equivalent | 22% |
| RET-05 | Free streaming bundle (12 mo) | $8/mo | 35% |

### KQL Real-Time Churn Signals

```kql
// Detect subscribers with sudden usage drop (potential pre-churn signal)
CDR_Stream
| where EventTime > ago(7d)
| summarize DailyDataGB = sum(BytesDown + BytesUp) / 1073741824.0 by SubscriberId, bin(EventTime, 1d)
| summarize AvgRecent = avg(DailyDataGB) by SubscriberId
| join kind=inner (
    CDR_Stream
    | where EventTime between(ago(37d) .. ago(7d))
    | summarize DailyDataGB = sum(BytesDown + BytesUp) / 1073741824.0 by SubscriberId, bin(EventTime, 1d)
    | summarize AvgBaseline = avg(DailyDataGB) by SubscriberId
) on SubscriberId
| where AvgRecent < AvgBaseline * 0.5
| project SubscriberId, AvgBaseline, AvgRecent, DropPct = round((1 - AvgRecent/AvgBaseline) * 100, 1)
| order by DropPct desc
```

---

## Workstream 2: Network Quality Analytics

### Key Performance Indicators

| KPI | Formula | Target |
|-----|---------|--------|
| Dropped Call Rate (DCR) | Dropped calls / Total call attempts | < 1.5% |
| Call Setup Success Rate (CSSR) | Successful setups / Total attempts | > 98.5% |
| Average Throughput (DL) | Total DL bytes / Total DL time | > 25 Mbps (4G), > 100 Mbps (5G) |
| Latency (RTT) | Average round-trip time | < 30ms (4G), < 10ms (5G) |
| RRC Setup Success Rate | Successful RRC / Total RRC attempts | > 99.0% |
| Handover Success Rate | Successful HOs / Total HO attempts | > 97.0% |
| Cell Availability | Uptime / (Uptime + Downtime) | > 99.5% |
| PRB Utilisation | Used PRBs / Total PRBs | Alert > 80% |

### Why These Eight KPIs

The KPI set spans the three ways a network can fail a subscriber. The accessibility KPIs (CSSR, RRC setup) measure whether a connection can be established at all — a subscriber who cannot connect does not care about throughput. The retainability KPIs (DCR, handover success, cell availability) measure whether an established connection survives — a dropped call is the most visible failure a subscriber experiences. And the quality KPIs (throughput, latency, PRB utilisation) measure whether a surviving connection is any good. The three groups move independently — a congested cell can have perfect accessibility and terrible throughput — so no single KPI summarizes network health, and the NOC dashboard shows all three groups side by side. PRB utilisation is the leading indicator: it rises before subscribers notice, which is why it carries the alert threshold rather than a target.

### Two Cadences, Two Audiences

The 15-minute PM counters feed two paths at two cadences, and the split is deliberate. The Eventhouse sub-minute path serves the NOC, whose question is "is something wrong right now?" — a cell that just started dropping calls needs a technician paged in minutes. The Silver hourly/daily aggregation serves the capacity planner and the churn model, whose questions are slower — "which cells are chronically congested?" and "is this subscriber's experience degrading?" Running both off the same counters means the NOC alert and the capacity plan are reading the same underlying truth, so a chronic problem the planner sees and an acute event the NOC sees are reconcilable to the same cell and the same counters.

### Cell Site Performance Analysis

Network PM counters arrive every 15 minutes from the RAN. The Silver layer aggregates
these into hourly and daily metrics per cell/sector, while the Eventhouse provides
sub-minute visibility for NOC operations.

```kql
// Top 20 worst-performing cells by dropped call rate (last 24h)
NetworkPM
| where Timestamp > ago(24h)
| summarize
    TotalAttempts = sum(CallAttempts),
    DroppedCalls = sum(DroppedCalls),
    AvgDLThroughputMbps = avg(DLThroughputMbps),
    AvgULThroughputMbps = avg(ULThroughputMbps)
    by CellId, Sector
| extend DCR = round(DroppedCalls * 100.0 / TotalAttempts, 2)
| where TotalAttempts > 100
| top 20 by DCR desc
| project CellId, Sector, DCR, TotalAttempts, DroppedCalls, AvgDLThroughputMbps
```

### Sector-Level Heat Maps

Gold-layer aggregates feed Power BI Direct Lake reports with geospatial heat maps.
NOC analysts can drill from regional view down to individual cell-sector performance,
overlaid with subscriber density and terrain data.

---

## Workstream 3: Revenue Assurance

### Rating Accuracy

CDRs are re-rated in the Silver layer against the subscriber's plan terms. Discrepancies
between the switch-rated amount and the re-rated amount flag potential revenue leakage:

| Check | Description | Threshold |
|-------|-------------|-----------|
| Duration mismatch | CDR duration vs billing duration | > 5 seconds |
| Data volume mismatch | CDR bytes vs rated bytes | > 1% variance |
| Zero-rated anomalies | Free usage not matching plan rules | Any unexpected |
| Cross-network rating | Interconnect charges vs contract rates | > $0.001/min |
| Roaming re-rating | Visited network charges vs retail rate | > 5% variance |

### Why Re-Rating Is the Core Technique

Revenue assurance works by re-rating: taking the raw CDRs and independently computing what each should have been charged under the subscriber's plan, then comparing that to what the billing system actually charged. The two computations are deliberately independent — the whole point is that the re-rating does not trust the billing system's answer. A discrepancy means one of them is wrong, and the direction matters: an overcharge is a customer-facing billing error and a regulatory exposure, while an undercharge is revenue leakage. The thresholds are set tight (5 seconds, 1% variance) because at telecom scale a small systematic error is a large absolute number — a 1% under-rating on data volume across millions of subscribers is real money, and it is invisible until you re-rate.

The unbilled-usage query is the purest form of the check: a CDR with no matching billing record is usage the carrier delivered and never charged for. Some of these are legitimate (zero-rated services, in-flight records), which is why the output is a queue for investigation rather than an automatic adjustment — but every row is a candidate leak, and the waterfall dashboard is how the revenue-assurance team works the queue.

### Unbilled Usage Detection

```sql
-- Identify CDRs with no matching billing record (potential revenue leakage)
SELECT
    c.cdr_id,
    c.subscriber_id,
    c.call_type,
    c.duration_sec,
    c.start_dt,
    c.rated_amount
FROM silver_telecom_usage c
LEFT JOIN billing_rated_events b
    ON c.cdr_id = b.cdr_id
WHERE b.cdr_id IS NULL
    AND c.start_dt >= DATEADD(day, -7, GETDATE())
    AND c.duration_sec > 0
ORDER BY c.rated_amount DESC
```

### Fraud Detection Patterns

| Pattern | Indicator | Action |
|---------|-----------|--------|
| SIM box fraud | High call volume from single IMEI, many IMSIs | Block IMEI, investigate |
| Subscription fraud | New subscriber, immediate high international usage | Real-time block |
| Wangiri fraud | Short-duration calls to premium-rate numbers | Pattern alerting |
| IRSF | International revenue share fraud, call forwarding chains | Interconnect monitoring |
| PBX hacking | Abnormal after-hours call volumes from business accounts | Usage cap alerting |

---

## Workstream 4: Customer Experience Management

### NPS Driver Analysis

Net Promoter Score surveys are correlated with operational data to identify causal
drivers of satisfaction and detraction:

| Driver | Data Source | Impact on NPS |
|--------|-----------|---------------|
| Network quality at home | CDR + cell site mapping | High (r=0.68) |
| Billing accuracy | Revenue assurance output | Medium (r=0.45) |
| Store/contact centre wait time | CRM interactions | Medium (r=0.41) |
| Data speed consistency | PM counter variability | High (r=0.62) |
| Plan value perception | Competitive benchmarking | Medium (r=0.39) |
| Device performance | Device diagnostics | Low (r=0.28) |

### Why Correlate NPS to Operational Data

NPS by itself tells you subscribers are unhappy; it does not tell you what to fix. The driver analysis is what makes the score actionable, by correlating the survey response against the operational record of what that subscriber actually experienced. The finding that network quality at home (r=0.68) and data-speed consistency (r=0.62) dominate is the strategically important one: it says the biggest lever on satisfaction is the network, not the price or the store experience — which redirects investment toward the cells where detractors actually live. The correlation is computed by joining the survey response to the subscriber's home cell and their usage record through the conformed dimensions, which is only possible because the survey, the network, and the subscriber data share the same keys. The caveat is that these are correlations, not proven causes — but they are strong enough to prioritize, and they point the network-investment dollar at the subscribers most likely to churn over it.

### Journey Analytics

Customer journey stages are tracked through interaction events:

1. **Awareness** -- Marketing campaign exposure and response
2. **Acquisition** -- Store visit, online signup, activation
3. **Onboarding** -- First 30 days usage patterns, setup calls
4. **Usage** -- Steady-state consumption, plan utilisation
5. **Service** -- Support interactions, complaints, escalations
6. **Renewal** -- Contract renewal decision, upgrade, churn

Each stage has associated health metrics that feed the churn model.

---

## Workstream 5: 5G Capacity Planning

### Traffic Forecasting

Time-series forecasting (Prophet/ARIMA) on per-cell traffic volumes predicts when
cells will reach capacity thresholds. The model accounts for:

- Seasonal patterns (time of day, day of week, holidays)
- Growth trends (subscriber additions, data usage growth)
- Event-driven spikes (concerts, sports, emergencies)
- Technology migration (4G to 5G traffic shift)

### Small Cell Placement Optimisation

Gold-layer analysis combines:

- Traffic density maps (from CDR geolocation)
- Coverage gap analysis (from drive test data)
- Building footprints and zoning data
- Fibre availability for backhaul
- Revenue density (ARPU by location)

Output is a prioritised list of candidate small cell locations with projected ROI.

### Why Placement Is an Optimization, Not a Guess

Small-cell placement is a capital-allocation problem, and the cost of getting it wrong is measured in hundreds of thousands of dollars per site — so the placement decision is where the whole data platform earns its keep in a single number. The naive approach is to put cells where traffic is densest, but that misses two things the data can see. First, coverage gaps: a high-traffic area already well-served by a macro cell gains little from a small cell, while a moderate-traffic dead zone gains a lot. Second, backhaul: a perfect location with no fibre is not a candidate at any traffic level. The optimization combines traffic density, coverage gaps, zoning, backhaul availability, and revenue density into a single ranked list, so the capital plan funds the sites with the highest projected ROI rather than the loudest complaints. The revenue-density term is the one that makes it a business decision rather than a purely engineering one — a cell that relieves congestion for high-ARPU subscribers pays back faster than one serving low-ARPU overflow, and the ranking reflects that.

### Capacity KPIs

| Metric | Formula | Planning Trigger |
|--------|---------|-----------------|
| PRB utilisation | Used PRBs / Available PRBs | > 70% sustained |
| User throughput ratio | Achieved / Advertised speed | < 50% at busy hour |
| Connection density | Active users / Cell capacity | > 80% of design limit |
| Traffic growth rate | Month-over-month volume change | > 15% monthly |
| Spectral efficiency | Throughput / Bandwidth | Below technology floor |

---

## CPNI Compliance

### Regulatory Framework

Customer Proprietary Network Information (CPNI) is protected under 47 CFR 64.2001-2009
(FCC regulations). Carriers must safeguard subscriber data including:

- Call detail records (numbers called, call duration, time of day)
- Service configuration (plan type, features subscribed)
- Usage data (data consumption, roaming patterns)

### Fabric Implementation

| Requirement | Implementation |
|-------------|---------------|
| **Access control** | Workspace-level RBAC; CPNI tables restricted to authorised roles |
| **Opt-in/opt-out** | `subscriber.cpni_consent` flag enforced in Silver queries |
| **Audit logging** | SQL audit logs enabled on all lakehouses; retained 5 years |
| **Data minimisation** | PII columns (phone number, IMSI) hashed in Silver; raw only in Bronze with restricted access |
| **Breach notification** | Eventhouse alert on bulk CPNI access patterns |
| **Third-party sharing** | CPNI fields excluded from data sharing endpoints; GraphQL resolvers enforce consent check |
| **Annual certification** | Automated compliance report from audit logs |

### Row-Level Security for CPNI

```sql
-- RLS policy: restrict CDR access to subscriber's own account or authorised roles
CREATE FUNCTION dbo.fn_cpni_filter(@subscriber_id VARCHAR(50))
RETURNS TABLE
WITH SCHEMABINDING
AS
RETURN
    SELECT 1 AS result
    WHERE
        IS_MEMBER('CPNIAuthorisedAnalysts') = 1
        OR @subscriber_id = SESSION_CONTEXT(N'subscriber_id')
```

### GDPR Considerations (EU Roaming)

For subscribers roaming on EU partner networks, additional GDPR requirements apply:

| Requirement | Implementation |
|-------------|---------------|
| Right to erasure | Soft-delete with 30-day purge pipeline |
| Data portability | Export API in JSON/CSV via Data Agent |
| Consent management | Granular consent flags per processing purpose |
| Data residency | EU roaming CDRs processed in EU Fabric capacity |
| DPO notification | Automated alert on cross-border data movement |

---

## Cost Analysis

### Fabric Consumption Breakdown

| Component | CU Estimate | Monthly Cost |
|-----------|-------------|-------------|
| Eventstream (CDR ingest ~50K events/sec) | 8 CU | $3,200 |
| Eventhouse (real-time KQL queries) | 6 CU | $2,400 |
| Lakehouse (medallion processing) | 16 CU | $6,400 |
| Spark notebooks (ML training, daily) | 8 CU | $3,200 |
| Power BI Direct Lake (50 concurrent users) | 4 CU | $1,600 |
| OneLake storage (5 TB compressed Delta) | -- | $1,200 |
| Purview governance | 2 CU | $800 |
| **Total** | **44 CU** | **~$18,800** |

### ROI Model

| Metric | Value |
|--------|-------|
| Total subscribers | 3,500,000 |
| ARPU (average) | $58/month |
| Annual revenue | $2.44B |
| Current monthly churn | 2.1% |
| Post-analytics churn | 1.8% (conservative) |
| Churn reduction | 0.3% (absolute) |
| Retained subscribers/month | 10,500 |
| Annual retained revenue | ~$12.0M |
| Fabric annual cost | ~$226K |
| **Net ROI** | **~53x** |

Additional value from network quality improvements (reduced truck rolls, optimised
CapEx), revenue assurance (plugging leakage), and improved NPS (reduced acquisition
cost) is not included in this conservative estimate.

---

## Power BI Reports

### Dashboard Suite

1. **Churn Command Centre** -- Real-time churn risk heatmap, retention campaign tracker,
   offer conversion rates, subscriber-level drill-through
2. **Network Operations** -- Cell site health map, DCR/CSSR trends, PRB utilisation
   gauges, alarm correlation timeline
3. **Revenue Assurance** -- Rating discrepancy waterfall, unbilled usage tracker,
   fraud alert queue with investigation workflow
4. **Customer Experience** -- NPS trend by segment, journey stage health, complaint
   resolution SLA tracking
5. **Capacity Planning** -- Traffic forecast charts, cell congestion predictions,
   CapEx planning scenarios

All reports use Direct Lake mode for sub-second query performance on the Gold layer.

---

## Data Flow & Table Schemas

The telecom pipeline is the most latency-varied in the POC alongside retail: sub-minute network telemetry through the Eventhouse, real-time CDR streams, and daily batch for the subscriber CRM. Each cadence lands differently, and the Silver layer is where they reconcile into a single subscriber-and-network view.

### Stream Path (CDR/xDR, Network PM)

Call detail records and network performance counters arrive through the Eventstream into both the Eventhouse (for real-time network KPIs) and the Bronze lakehouse (for the durable record). Bronze CDR rows carry `record_id`, `subscriber_id`, `cell_id`, `event_timestamp`, `usage_type`, `duration`/`bytes`, and the standard `batch_id` / `ingestion_timestamp` metadata. Because CDRs arrive at high volume and can duplicate on retry, the Silver `silver_telecom_usage` table deduplicates on `record_id` and enriches each record with the subscriber and cell-site reference data before it is accepted.

### Batch Path (Subscriber CRM, Cell Site Config)

Subscriber profiles and cell-site configuration arrive as daily batch from the CRM and network-management systems. Because these are reference data, Silver treats them as slowly-changing — `silver_telecom_subscriber_360` tracks effective-dated subscriber attributes so a plan change doesn't rewrite usage history. The cell-site dimension carries the coordinates and configuration that the network-quality and capacity-planning analyses depend on.

### Conformed Dimensions

Subscribers, cell sites, and geography are conformed dimensions shared across all five workstreams, so a churn analyst and a network engineer filter the same subscriber and the same cell. This is what makes the cross-workstream questions — does poor network quality predict churn? — a join rather than a reconciliation.

---

## Operations & Monitoring

### Pipeline Health

The medallion notebooks log each run — row counts, duration, quarantine counts — to the pipeline execution log. For a streaming-adjacent workload the health signal that matters most is **lag**: if the Eventstream-to-Bronze landing falls behind, the durable record and the real-time network position diverge, and the lag metric is the early warning. A failed Silver enrichment shows up as a schema-enforcement error with rejected records preserved in quarantine.

### Data Quality

The Silver layer carries the quality gates, backed by the Great Expectations suites. For telecom the meaningful checks are:

- **Uniqueness** on `record_id` — a duplicated CDR double-counts usage and corrupts both the revenue-assurance and churn features.
- **Referential integrity** — every `subscriber_id` and `cell_id` must resolve against the conformed dimensions.
- **Range checks** on usage fields — durations and byte counts non-negative and within physical bounds.

A suite failure blocks the Gold build, so a conformance break (a new cell site that doesn't map into the dimension) is caught before it reaches a churn score or a network KPI.

### Refresh Cadence

The real-time network path is continuous; the subscriber and churn paths run on the daily batch cadence. Because the dashboards are Direct Lake, there is no dataset refresh to schedule — they reflect new Gold data as soon as the Gold notebooks commit it.

---

## Troubleshooting

### Eventstream lag growing

**Symptom:** the durable Bronze record falls behind the real-time Eventhouse network position.
**Cause:** ingestion throughput exceeded at peak, or a downstream sink backpressuring.
**Fix:** check the Eventstream metrics for the bottleneck; sustained lag means the stream is under-provisioned for the CDR volume.

### Churn scores all cluster at one value

**Symptom:** every subscriber gets nearly the same churn propensity.
**Cause:** a feature the model depends on — usage trend, or a network-quality join — has collapsed to a constant.
**Fix:** check the Silver feature columns for a field that stopped populating; a flat feature produces a flat score downstream.

### Revenue-assurance discrepancy spike

**Symptom:** the rating-discrepancy waterfall shows a sudden jump.
**Cause:** a rating-plan change or a CDR field-mapping change, not necessarily a billing error.
**Fix:** confirm whether a rating plan or the CDR schema changed at the spike boundary before treating it as a billing leak.

### Dashboard suddenly slow

**Symptom:** churn or network visuals that were instant now take seconds.
**Cause:** the Direct Lake model has fallen back to DirectQuery.
**Fix:** run the `StorageMode` check in DAX Studio; any table not reporting mode 3 is the culprit. See `docs/features/direct-lake.md`.

---

## Governance & Compliance

### Data Classification

Telecom subscriber data is among the most heavily regulated in the POC. The CPNI section covers the U.S. statutory obligation; the governance point here is that CDRs and subscriber profiles are personal data subject to strict use limits — they can be used to provide and bill service, but marketing use requires opt-in consent. Bronze and Silver tables carrying CDRs and subscriber data are tagged in Purview, access is scoped to the network-operations and retention teams, and subscriber identifiers are hashed with the `FABRIC_POC_HASH_SALT` pattern where the analysis allows.

### Lineage

End-to-end lineage is automatic: Eventstream/landing → Bronze → Silver → Gold → Direct Lake model → report. For a churn score or a revenue-assurance flag, that lineage resolves back to the specific usage and subscriber records that produced it — which matters when a retention offer or a billing adjustment is questioned.

### Retention

CDR retention is governed by both regulation and cost — the records are high-volume and their retention period is set by the applicable rules, not by analytical convenience. The durable record is the Bronze lakehouse with the retention policy applied; the Gold KPI and score tables are rebuilt on each cycle. Subscriber data subject to erasure follows the cascading-delete pattern in `notebooks/silver/41_gdpr_cascading_delete.py`, reconciled against the CPNI retention obligation.

---

## Limitations & Data Caveats

- **Synthetic vs. real.** On the generator, CDR volumes, churn patterns, and network KPIs are realistic but invented — fine for demonstrating the architecture, not for real retention or capacity decisions.
- **Churn propensity is associational.** A high churn score identifies a subscriber who looks like past churners; it does not establish why, and a retention offer based on the score alone can be mistargeted.
- **Network quality is sampled.** PM counters are 15-minute aggregates; a transient degradation inside a window is invisible to the KPIs even if a subscriber experienced it.
- **Revenue assurance finds discrepancies, not intent.** A rating discrepancy is a billing error to investigate, not evidence of fraud.

---

## Extending the Use Case

- **Real-time churn intervention** — the churn score is computed in batch; serving it in-session would let a retention offer fire while the subscriber is still on the line.
- **Closed-loop network optimization** — the capacity forecasts already land; wiring them to the network-management system would let the network self-adjust ahead of predicted congestion.
- **Cross-domain enrichment** — the conformed geography dimension joins against the energy and retail domains for questions like network investment versus regional demand.
- **Copilot grounding** — the Gold churn and network-KPI tables are prime grounding content for the repo's Copilot Chat, improving natural-language answers about subscriber and network health.

Each extension reuses the existing streams, medallion notebooks, and conformed dimensions — adding a capability is an increment on the architecture, not a rebuild. That is the payoff for keeping one set of conformed subscriber and cell dimensions across all five workstreams: a new cross-workstream question is answered by extending the existing Gold layer, not by reconciling another departmental silo — which is the whole point of unifying the carrier's data on one platform in the first place — one truth, many questions, and no reconciliation project standing between them — ever again, for any workstream, at any scale, on any question, across every subscriber and every cell the network will ever serve.

---

## Fabric Capability Refresh (verified 2026-12-04)

The churn, network-quality and revenue-assurance workstreams above share one F64 capacity with the carrier's subscriber-facing reporting. This section adds the 2026 Spark connectivity and capacity-administration capabilities that decide whether those workloads stay predictable at 3.5M subscribers and 8,000 cell sites. All guidance is **authored from Microsoft Learn and the [coverage matrix](../validation/fabric-capability-coverage.yaml) and was not executed in Fabric**. Statuses are per subfeature; check the linked article before a demo.

### Group 1: Let network-operations and billing tools query the gold layer without a Spark session each

**Business outcome.** The network operations center (NOC) console, a revenue-assurance reconciliation job and a customer-care lookup tool all need Spark SQL against `gold_network_kpis`, `gold_telecom_churn` and `gold_telecom_arpu`. Starting one Spark session per tool burns capacity and start-up time; high-concurrency sessions let many clients share compute with isolation between them.

| Capability | Status | Prerequisites and limits |
|---|---|---|
| Livy API high-concurrency sessions | GA (September 2026) | Each high-concurrency session maps to an isolated Spark REPL; session acquisition is not idempotent; use a `sessionTag` to pack sessions |
| JDBC and ODBC drivers, high-concurrency mode | GA for high-concurrency mode only | JDBC driver 1.1.0 or later and `hcEnabled=true`; no JDBC transactions; forward-only, read-only result sets; Java 11, 17 or 21 |
| Microsoft ADO.NET driver | **Public preview** for the base driver (high-concurrency mode GA) | .NET 8 or later; Microsoft Entra ID authentication; Spark SQL through the Livy APIs |
| Microsoft ODBC driver (base) | **Public preview** (high-concurrency mode GA) | Built on the Livy APIs; Entra ID authentication |

**Prerequisites.** A Fabric F SKU capacity, workspace access for each calling identity (grant the least role that works; prefer a service principal or group per tool), and Entra ID authentication from the client. Label the ADO.NET and base ODBC demonstrations as preview. CPNI-governed subscriber attributes should be exposed to these tools only through the OneLake security roles described in [Governance and compliance](#governance-compliance) and the CPNI section above, not through broad workspace roles.

**Runnable asset.** [Spark runtime, compute and performance walkthrough](../tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md) and the feature page [Spark compute and drivers](../features/spark-compute-and-drivers.md).

**How to verify.** From two client processes, open sessions with the same `sessionTag` and confirm they land in one shared high-concurrency session with separate REPL state (a variable set in one is not visible in the other); then run an identical aggregate over `gold_network_kpis` through the JDBC driver and the Livy API and compare the row counts and totals. Negative check: a client identity with no workspace access must be refused rather than returning an empty set.

**Coverage rows:** `analytics-spark-livy-api-high-concurrency`, `analytics-spark-drivers-jdbc-odbc-high-concurrency`, `analytics-spark-driver-adonet`, `analytics-spark-driver-odbc`.

### Group 2: Keep a month-end billing surge from starving churn scoring and the NOC

**Business outcome.** On the last days of the billing cycle, revenue-assurance reconciliation and CDR backfills spike. Without limits, churn model scoring and the NOC's interactive reports slow down or get rejected. Surge protection limits what any one workspace or the background workload can take, so the NOC and scoring stay responsive and the offender is contained rather than the whole capacity.

**Prerequisites.** Fabric **F SKU** capacity (not F0, not P or trial); **capacity admin** rights. Surge protection is GA at both levels; the email notification options are **preview**.

- **Workspace level.** Set a rolling 24-hour CU limit as a percentage of the capacity. A workspace that reaches it becomes **Blocked** indefinitely or for set hours and rejects interactive and background work. States are **Available** (default), **Mission critical** (exempt from surge rules, still subject to capacity throttling) and **Blocked**. Limits are soft (checked every five minutes), exclude autoscale compute, and are not applied to Dataflow Gen1, paginated reports, scorecards, graph model, new Activator items or Dataflow Gen2 editing.
- **Capacity level.** Set a background rejection threshold and a recovery threshold against the 24-hour background percentage. At or above the threshold new background operations are rejected (status `RejectedSurgeProtection`) until it falls below the recovery threshold. In-progress jobs are not stopped, autoscale-billed operations are not blocked, and OneLake activity is unaffected.
- **Visibility.** The Capacity Metrics app **Workspace Blocked Details** page (last 14 days, reached from the Health page) and the Compute page **System events** table show what was blocked and when.

A sensible starting design for this use case: put the NOC and churn-scoring workspaces on **Mission critical**, cap the revenue-assurance and development workspaces, and set the capacity-level thresholds from the Compute page charts after a month of observation. Remember Mission critical does **not** protect against capacity throttling, so keep real headroom.

**Runnable asset.** [Capacity, surge and cost walkthrough](../tutorials/capability-refresh/operations/01-capacity-surge-cost/README.md), [Capacity surge and billing](../features/capacity-surge-and-billing.md) and the operations runbook [Capacity throttling response](../runbooks/capacity-throttling-response.md#47-surge-protection-states-block-and-unblock-verified-2026-12-04).

**How to verify (on a non-production capacity).** Enable a low workspace limit on a sandbox workspace, run a bounded load until it blocks, confirm the Blocked Details page records it and a second workspace on the same capacity keeps working (the isolation proof), then **Unblock** with forgiveness and confirm new operations run. Role-negative: a user who is not a capacity admin cannot change the thresholds or unblock. Rollback: switch the toggles off or restore the recorded values.

**Coverage rows:** `ops-surge-workspace-level`, `ops-surge-workspace-states-block-unblock`, `ops-surge-protection-capacity-level`, `ops-surge-notifications`, `ops-surge-metrics-app-workspace-blocked-details`.

### Group 3: See, attribute and bound the cost of the capacity

**Business outcome.** Finance wants the carrier's ~$20,000 per month Fabric spend allocated to churn, network quality and revenue assurance, and wants to know in advance what a promotion launch or a 5G rollout will do to it.

| Capability | Status | What to know |
|---|---|---|
| Capacity Metrics app (default report) | GA | Capacity admin; 14-day compute view; no alerting; not supported on workspaces with workspace-level private links |
| Capacity Metrics app preview report (Health, Compute, Workspace Detail, Storage) | **Public preview** | Shown beside the default report in app v3.0 |
| On-demand Compute pages in the Metrics app | Public preview | Meaningful only when on-demand billing is enabled |
| Chargeback app | GA | Capacity admin; refreshes daily; service principal operations show as "Power BI Service"; users masked when the Show user data setting is off |
| Capacity alert templates | GA | Ready-made capacity-health alerts built on Real-Time hub capacity events |
| Capacity management in OneLake catalog Govern | GA | Pause, resize, reassign, change settings; capacity or Fabric admin |
| Autoscale / On-demand Billing for Spark | GA | Serverless Spark billed on its own meter up to a maximum-CU cap; surge limits exclude it; changing the maximum cancels running on-demand Spark jobs |
| On-demand billing and F0 capacity | **Public preview** | Spend limits are rolling 24-hour soft caps; some quotas default to 0 CU-hours; unavailable on trial |
| Fabric SKU estimator | **Public preview** | Public web tool; validate against Metrics app history |

**Runnable asset.** Same [Capacity, surge and cost walkthrough](../tutorials/capability-refresh/operations/01-capacity-surge-cost/README.md); planning guidance in [Capacity planning and cost optimization](../best-practices/capacity-planning-cost-optimization.md) and the [Cost spike investigation](../runbooks/cost-spike-investigation.md) runbook.

**How to verify.** Install the Chargeback app and confirm that the three workstream workspaces appear with their own consumption the next day; compare one workstream's CU total with the Metrics app for the same day; build one capacity alert from a template and trigger it with a test threshold. Role-negative: a user without capacity admin cannot open the apps' tenant-wide views.

**Coverage rows:** `ops-capacity-metrics-app`, `ops-chargeback-app`, `ops-sku-estimator`, `ops-autoscale-billing-spark`, `ops-on-demand-billing-f0`, `ops-capacity-management-govern`, `ops-capacity-metrics-preview-report`, `ops-capacity-metrics-on-demand-compute-pages`, `ops-capacity-alert-templates`.

### Group 4: Fit the plan to licensing, regions and trials

**Business outcome.** The sizing story at the top of this page depends on facts about SKUs and licensing that changed in 2026.

- **SKUs and licenses.** F SKUs run F2 to F8192 (2 to 8192 CU). P SKUs are only for existing Enterprise Agreement customers and are being retired; EM and A SKUs do not support Fabric. **Free-licence viewers can read Power BI content only on F64 or larger (or P)**, which matters for the customer-care audience on this use case's F64; PPU does not provision Fabric capacity.
- **Regions.** Some regions are Power BI only, and individual features are unavailable per region; Multi-Geo lets a capacity sit in another region. Check the carrier's region against the region-availability article before committing to a feature.
- **Trial.** Trial capacity lasts 60 days at F4 or F64 equivalent, excludes Copilot, trusted workspace access, data agents and autoscale or on-demand billing, disables Private Link, and is not for production.

**Runnable asset.** [Capacity, surge and cost walkthrough](../tutorials/capability-refresh/operations/01-capacity-surge-cost/README.md) and [Administration, licensing and permissions](../features/administration-licensing-and-permissions.md).

**How to verify.** Read-only: record the capacity SKU, the region and each audience's license against the rules above, and list any feature your design needs that the region or trial excludes.

**Coverage rows:** `ops-capacity-skus-and-licenses`, `ops-fabric-region-availability`, `ops-fabric-trial`.

---

## References

| Source | URL |
|--------|-----|
| FCC CPNI Rules (47 CFR 64) | https://www.ecfr.gov/current/title-47/chapter-I/subchapter-B/part-64/subpart-U |
| 3GPP TS 32.298 (CDR format) | https://portal.3gpp.org/desktopmodules/Specifications/SpecificationDetails.aspx?specificationId=1915 |
| TM Forum Revenue Assurance (GB941) | https://www.tmforum.org/resources/standard/gb941-main-revenue-assurance-guidebook-v3-6-0/ |
| Microsoft Fabric Eventstream | https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/overview |
| Microsoft Fabric Eventhouse | https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse |
| GSMA 5G Implementation Guidelines | https://www.gsma.com/futurenetworks/technology/5g/ |
| Ofcom Quality of Service (UK ref) | https://www.ofcom.org.uk/content/research-statistics-and-data/telecoms-research |
