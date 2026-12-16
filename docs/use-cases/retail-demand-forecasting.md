---
hero: assets/heroes/retail-cpg.svg
hero_alt: Retail demand forecasting with AutoML
type: feature
---
# 🛒 Retail & CPG: Demand Forecasting and Customer Analytics on Microsoft Fabric

> **Industry:** Retail / Consumer Packaged Goods
> **Compliance:** PCI-DSS v4.0
> **Fabric SKU:** F64 (P1 equivalent)
> **Estimated Cost:** ~$22,000/month

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy retail-demand-forecasting
    python -m scripts.demo_deploy validate retail-demand-forecasting
    python -m scripts.demo_deploy local-run retail-demand-forecasting
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Retail Demand Forecasting`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_retail_demand`, `gold_retail_customer_360`, a report, and a published Data Agent. The report has four pages: Overview, Why, Customers and Worklist.

![Status](https://img.shields.io/badge/status-production-green)
![PCI-DSS](https://img.shields.io/badge/compliance-PCI--DSS%20v4.0-blue)
![Fabric](https://img.shields.io/badge/platform-Microsoft%20Fabric-purple)

---

## Executive Summary

A mid-market omnichannel retailer with **450 stores**, **$2.8B annual revenue**, and **12 million loyalty members** leverages Microsoft Fabric to unify point-of-sale streams, demand forecasting, inventory optimization, and customer analytics into a single lakehouse platform. The solution replaces a patchwork of legacy data warehouses, standalone forecasting tools, and siloed CRM systems with a cohesive medallion architecture powered by Delta Lake, Eventstream, and Direct Lake.

### Key Business Outcomes

| Metric | Before Fabric | After Fabric | Impact |
|--------|---------------|--------------|--------|
| Forecast accuracy (WMAPE) | 38% | 18% | -20pp |
| Stockout rate | 8.2% | 3.1% | -62% |
| Markdown waste | $42M/yr | $28M/yr | -$14M |
| Promotion ROI visibility | Manual, 2 weeks | Automated, next-day | 10x faster |
| Customer 360 refresh | Weekly batch | Near-real-time | Continuous |
| Time-to-insight for merchants | 3–5 days | < 4 hours | 18x faster |

**Estimated annual ROI:** $18–24M from markdown reduction, stockout avoidance, and promotion optimization.

### Why Fabric, and Why Now

The retailer's problem was not a shortage of data — it was that the data lived in five systems that could not talk to each other fast enough to matter. POS transactions sat in one warehouse, e-commerce orders in another, loyalty events in a CRM, inventory in the ERP, and the demand forecast ran overnight in a standalone tool against a day-old extract. By the time a merchant saw that a promotion was driving unexpected demand, the affected stores were already out of stock.

Fabric collapses that latency by putting every one of those sources into a single lakehouse behind a single Direct Lake model. The POS stream lands in the same place the forecast reads from, so the forecast is always against current data. The Eventhouse holds the real-time inventory position, so a store associate and the e-commerce platform see the same number. And because the whole thing is one capacity, the marginal cost of adding a new source or a new dashboard is an increment, not a new integration project. The sections that follow walk through how that unification is built — the streams and lakehouse layers, the forecasting and customer models, the compliance boundary, and the operating model that keeps it running.

---

## 1. Business Context

### 1.1 Company Profile

| Attribute | Value |
|-----------|-------|
| Revenue | $2.8B annually |
| Stores | 450 (big-box, express, online) |
| SKUs | 85,000 active |
| Daily POS transactions | ~4.2M |
| Loyalty members | 12M |
| Regions | 6 US regions |
| Distribution centers | 8 |

### 1.2 Pain Points

1. **Fragmented demand signals** — POS, e-commerce, loyalty, and weather data live in separate systems with no unified view.
2. **Forecast lag** — Legacy batch forecasting runs weekly; merchants need daily SKU-store-level predictions for replenishment.
3. **Markdown inefficiency** — Without granular sell-through curves, buyers mark down too early or too late, eroding margin.
4. **Customer blindness** — CRM captures transactions but lacks real-time behavioral signals; next-best-offer models are stale.
5. **Promotion black box** — Marketing spends $180M/yr on promotions with limited incrementality measurement.
6. **Supply chain opacity** — No consolidated view of vendor lead times, fill rates, or DC throughput.

### 1.3 Compliance Requirements (PCI-DSS v4.0)

| Requirement | Implementation |
|-------------|----------------|
| **Req 3.4** — Render PAN unreadable | Tokenize card numbers at POS ingestion; only token + last-4 stored |
| **Req 3.5** — Protect cryptographic keys | Azure Key Vault with HSM-backed keys |
| **Req 7.1** — Limit access by business need | Fabric workspace RBAC; row-level security on gold tables |
| **Req 8.3** — MFA for admin access | Entra ID Conditional Access enforced |
| **Req 10.2** — Audit logging | Fabric audit logs → Eventhouse for real-time alerting |
| **Req 12.3** — Risk assessment | Quarterly PCI scope review documented |

> **Critical rule:** No Primary Account Number (PAN) enters the analytics lakehouse. All card data is tokenized at the edge (POS terminal or payment gateway) before streaming to Fabric.

---

## 2. Solution Architecture

### 2.1 High-Level Data Flow

```mermaid
graph LR
    subgraph Sources
        POS[POS Terminals<br/>450 stores]
        ECOM[E-Commerce<br/>Platform]
        LOYALTY[Loyalty<br/>Platform]
        SUPPLY[Supply Chain<br/>ERP]
        WEATHER[Weather<br/>API]
    end

    subgraph Fabric
        ES[Eventstream]
        EH[Eventhouse<br/>Real-Time Inventory]
        BRZ[Bronze<br/>Lakehouse]
        SLV[Silver<br/>Lakehouse]
        GLD[Gold<br/>Lakehouse]
        ML[ML Model<br/>Endpoints]
        PBI[Power BI<br/>Direct Lake]
    end

    POS -->|Tokenized POS| ES
    ECOM -->|Orders| ES
    LOYALTY -->|Events| ES
    SUPPLY -->|Batch/daily| BRZ
    WEATHER -->|API pull| BRZ

    ES --> EH
    ES --> BRZ
    BRZ --> SLV
    SLV --> GLD
    GLD --> ML
    ML --> GLD
    GLD --> PBI
    EH --> PBI
```

### 2.2 Eventstream Configuration

| Stream | Source | Volume | Retention |
|--------|--------|--------|-----------|
| `es-pos-transactions` | POS via Event Hub | ~50K events/min peak | 7 days |
| `es-ecommerce-orders` | Webhook → Event Hub | ~2K events/min | 7 days |
| `es-loyalty-events` | CDC from loyalty DB | ~500 events/min | 3 days |

### 2.3 Eventhouse (Real-Time Inventory)

The Eventhouse provides sub-second inventory position queries for store associates and the e-commerce platform:

```kql
// Real-time inventory position by store-SKU
InventoryEvents
| where EventTime > ago(1h)
| summarize
    LastQtyOnHand = arg_max(EventTime, QtyOnHand),
    TotalSold = sumif(Qty, EventType == "SALE"),
    TotalReceived = sumif(Qty, EventType == "RECEIPT")
    by StoreId, SKU
| extend AvailableToPromise = LastQtyOnHand - TotalSold + TotalReceived
| where AvailableToPromise < 10
| order by AvailableToPromise asc
```

### 2.4 Medallion Lakehouse Layers

#### Bronze (`lh_bronze`)

| Table | Source | Grain | Volume |
|-------|--------|-------|--------|
| `bronze_pos_transactions` | POS Eventstream | 1 row per line item | ~4.2M/day |
| `bronze_ecommerce_orders` | E-commerce webhook | 1 row per order line | ~120K/day |
| `bronze_loyalty_events` | Loyalty CDC | 1 row per event | ~500K/day |
| `bronze_product_master` | ERP batch | 1 row per SKU | 85K (full refresh weekly) |
| `bronze_store_master` | ERP batch | 1 row per store | 450 (full refresh weekly) |
| `bronze_weather_daily` | Weather API | 1 row per store-day | 450/day |

#### Silver (`lh_silver`)

| Table | Logic | Grain |
|-------|-------|-------|
| `silver_retail_sales` | Deduplicated, validated, enriched with product/store dims | 1 row per txn line |
| `silver_customer_profile` | Merged loyalty + POS, PII masked | 1 row per customer |
| `silver_inventory_daily` | End-of-day snapshot from Eventhouse | 1 row per store-SKU-day |

#### Gold (`lh_gold`)

| Table | Logic | Grain | Refresh |
|-------|-------|-------|---------|
| `gold_retail_demand` | Daily aggregated sales + forecast features | SKU-store-day | Daily |
| `gold_retail_customer_360` | RFM scores, CLV, segments, next-best-offer | Customer | Daily |
| Promotion lift (suggested extension, not built) | Causal impact per promotion-SKU | Promo-SKU | Post-campaign |
| Supply chain KPIs (suggested extension, not built) | Vendor fill rate, lead time, DC throughput | Vendor-day | Daily |

---

## 3. Demand Forecasting

### 3.1 Feature Engineering

The demand model operates at **SKU × Store × Day** granularity (~38M combinations for active items):

| Feature Category | Examples |
|-----------------|----------|
| **Lag features** | sales_lag_1d, sales_lag_7d, sales_lag_28d |
| **Rolling stats** | sales_ma_7d, sales_ma_28d, sales_std_7d |
| **Seasonal indices** | day_of_week_idx, week_of_year_idx, holiday_flag |
| **Price signals** | current_price, discount_pct, competitor_price_ratio |
| **Promotion flags** | is_promoted, promo_type, promo_week_number |
| **Weather** | temp_max, precip_flag, severe_weather_flag |
| **Store attributes** | store_format, region, sqft, traffic_index |

### 3.2 Model Architecture

```
Daily sales (SKU-Store-Day)
    ├── Base forecast: LightGBM ensemble (7/14/28-day horizons)
    ├── Seasonal adjustment: Fourier terms + holiday calendar
    ├── Promotion uplift: Separate causal model (Double ML)
    └── Safety stock: Quantile regression (P95) for inventory planning
```

- **Training cadence:** Weekly retrain on 2 years of history
- **Serving:** Batch scoring via Fabric ML Model Endpoints; results written to `gold_retail_demand`
- **Evaluation:** WMAPE < 20% target; monitored via Power BI dashboard

### 3.2A Feature Engineering Detail

The forecast quality lives or dies on the features, and most of them are computed in the Gold layer rather than in the model itself. The lag and rolling features (`sales_lag_7d`, `sales_ma_28d`) are window functions over `silver_retail_sales` partitioned by store-SKU and ordered by date — computing them in Spark at Gold-build time means the model consumes a flat, point-in-time-correct feature row rather than recomputing windows at inference. The seasonal indices come from a holiday calendar joined on `dim_date`, and the weather features join the daily store-level feed on `store_id` + `date`. The promotion flags are the most fragile: they depend on the promo calendar being loaded before the Gold build, so a missing promo feed shows up as a forecast that systematically under-predicts promoted SKUs.

### 3.2B Model Selection Rationale

LightGBM is the base forecaster because the problem is tabular, high-cardinality (85K SKUs × 450 stores), and benefits from gradient boosting's handling of the mixed categorical and continuous features. The separate Double ML promotion-uplift model exists because a single demand model conflates the promotion effect with baseline demand — separating them lets the merchant ask "what would this SKU have sold without the promo?" which is the question promotion ROI actually turns on. Quantile regression at P95 for safety stock is a deliberate choice to optimize for the cost asymmetry of stockouts versus overstock: the cost of being short is higher than the cost of holding buffer, so the model targets the upper quantile rather than the median.

### 3.3 Inventory Optimization

The forecast feeds downstream inventory decisions:

| Metric | Formula | Use |
|--------|---------|-----|
| **Safety stock** | `z_score × σ_demand × √lead_time` | Buffer against uncertainty |
| **Reorder point** | `avg_daily_demand × lead_time + safety_stock` | Trigger replenishment |
| **Economic order qty** | `√(2 × demand × order_cost / holding_cost)` | Optimal order size |
| **Markdown timing** | Sell-through curve < 60% at week 6 → markdown | Margin protection |

---

## 4. Customer 360 & Loyalty Analytics

### 4.1 RFM Scoring

```python
# RFM calculation in gold layer
rfm = (
    silver_sales
    .groupBy("customer_id")
    .agg(
        datediff(current_date(), max("txn_date")).alias("recency_days"),
        countDistinct("txn_id").alias("frequency"),
        sum("line_total").alias("monetary")
    )
)

# Score 1-5 using quintiles
for metric in ["recency_days", "frequency", "monetary"]:
    rfm = rfm.withColumn(
        f"{metric}_score",
        ntile(5).over(Window.orderBy(col(metric)))
    )
```

### 4.2 Customer Lifetime Value (CLV)

- **Model:** BG/NBD for purchase frequency × Gamma-Gamma for monetary value
- **Horizon:** 12-month forward-looking CLV
- **Segments:** Platinum (top 5%), Gold (5–20%), Silver (20–50%), Bronze (50–80%), At-Risk (bottom 20%)

### 4.2A Why BG/NBD × Gamma-Gamma

CLV is modeled rather than averaged because a simple historical average systematically undervalues customers who joined recently and overvalues lapsed big spenders. The BG/NBD model estimates the probability a customer is still "alive" (will purchase again) from their recency and frequency, and the Gamma-Gamma model estimates their expected per-transaction value — multiplied together over a 12-month horizon, they give a forward-looking CLV that a trailing average cannot. The combination is the standard for non-contractual retail settings where there is no subscription to observe churn directly; "churn" has to be inferred from a gap in purchasing, which is exactly what BG/NBD formalizes.

### 4.2B Segment Actionability

The five segments exist to drive different treatments, not just to label customers. Platinum customers get early access and concierge service; Gold get targeted upsell; Silver get cross-category nudges; Bronze get promotion-driven reactivation; At-Risk get win-back offers before they lapse entirely. The segment assignment is recomputed daily in the Gold build, so a customer who crosses a threshold moves segment the next day and the next-best-offer reflects it. The segments are deliberately coarse — five, not fifty — because a segment that merchandising cannot act on differently is analytical decoration.

### 4.3 Next-Best-Offer

| Signal | Weight | Source |
|--------|--------|--------|
| Purchase history (category affinity) | 40% | `silver_retail_sales` |
| CLV tier | 20% | `gold_retail_customer_360` |
| Promotion response history | 20% | Suggested promotion-lift table (not built) |
| Seasonal relevance | 10% | Calendar |
| Inventory position | 10% | `silver_inventory_daily` |

---

## 5. Promotion Lift Measurement

### 5.1 Methodology

Each promotion is evaluated for **true incrementality** using causal inference:

1. **Test vs. Control:** Matched-store design (propensity score matching)
2. **Causal Impact:** Bayesian structural time-series model
3. **Cannibalization:** Cross-elasticity matrix within category
4. **Halo effect:** Basket analysis for promoted vs. non-promoted items in same trip

### 5.2 Promotion KPIs

| KPI | Definition |
|-----|-----------|
| **Incremental units** | Units sold above baseline forecast |
| **Lift %** | (Promo sales − baseline) / baseline × 100 |
| **Cost per incremental unit** | Total promo cost / incremental units |
| **Margin impact** | Incremental revenue − (discount cost + cannibalization) |
| **Payback period** | Days until promoted SKU returns to baseline velocity |

### 5.1 Promotion Measurement Method

Promotion lift is measured causally rather than by naive before/after comparison, because a promoted SKU's sales would have changed anyway with season and trend. The Double ML model estimates the counterfactual — what the SKU would have sold unpromoted — from the non-promoted stores and weeks, and the lift is the difference between actual and counterfactual. The confidence interval matters as much as the point estimate: a promotion with a +15% lift and a ±14% interval is a coin flip, and the dashboard surfaces that rather than presenting the point estimate as fact. This is the difference between knowing a promotion worked and hoping it did.

---

## 6. Supply Chain Visibility

### 6.1 Vendor Scorecard

| Metric | Target | Source |
|--------|--------|--------|
| Fill rate | ≥ 97% | PO receipts vs. orders |
| On-time delivery | ≥ 95% | Receipt date vs. requested date |
| Lead time variability | CV < 0.15 | Historical lead time distribution |
| Quality defect rate | < 0.5% | Returns tagged as defective |

### 6.1A Vendor Scorecard Method

The vendor scorecard turns the supply-chain KPIs into a single comparable measure per vendor, because a vendor who is cheap but unreliable is not actually cheap once stockouts are priced in. Fill rate and on-time delivery are the primary axes; lead-time variability is the hidden one — a vendor with a 10-day average lead time and high variance is harder to plan around than one with a 12-day average and low variance, because safety stock scales with the variability, not the mean. The scorecard weights these into a composite that feeds the vendor-review meeting, and the trend over time is what matters: a vendor whose fill rate is declining quarter over quarter is a problem before they miss the 97% target, not after.

### 6.2 Distribution Center Throughput

```kql
// DC throughput monitoring
DCOperations
| where Timestamp > ago(24h)
| summarize
    UnitsReceived = sumif(Units, OperationType == "INBOUND"),
    UnitsShipped = sumif(Units, OperationType == "OUTBOUND"),
    AvgPickTime = avg(PickDurationMinutes)
    by DCId, bin(Timestamp, 1h)
| extend Utilization = round(100.0 * UnitsShipped / Capacity, 1)
```

---

## 7. Power BI Dashboards

### 7.1 Dashboard Suite

| Dashboard | Audience | Refresh | Connection |
|-----------|----------|---------|------------|
| **Demand Command Center** | Merchandising VPs | Every 15 min | Direct Lake |
| **Store Inventory Pulse** | Store managers | Real-time | Eventhouse + Direct Lake |
| **Customer Insights** | Marketing | Daily | Direct Lake |
| **Promotion Effectiveness** | Category managers | Post-campaign | Direct Lake |
| **Supply Chain Ops** | Supply chain team | Hourly | Direct Lake |

### 7.1A Dashboard Design Principles

The suite is organized by audience and decision cadence, not by data source. The Demand Command Center answers the merchandising VP's morning question — "what sold, what's forecast, where am I short?" — on a 15-minute refresh. The Store Inventory Pulse is the operational one: real-time, on the Eventhouse, built for a store manager walking the floor with a phone. The others run daily or post-campaign because their decisions are not time-critical. Splitting by audience keeps each dashboard to a handful of visuals that load fast on Direct Lake, rather than one monolithic report that tries to serve everyone and serves no one well. The refresh column is the contract: a dashboard that promises real-time and delivers hourly erodes trust faster than one that never promised it.

### 7.2 Row-Level Security

```dax
// RLS filter: Regional managers see only their region
[Region] = USERPRINCIPALNAME_REGION_LOOKUP()

// Store managers see only their store
[StoreId] = LOOKUPVALUE(
    StoreAccess[StoreId],
    StoreAccess[UserPrincipalName], USERPRINCIPALNAME()
)
```

---

## 8. PCI-DSS Implementation Details

### 8.1 Tokenization Flow

```
POS Terminal → Payment Gateway (tokenizes PAN) → Event Hub → Fabric
                                                      ↓
                                              Only token + last4
                                              enter the lakehouse
```

### 8.2 Data Classification

| Field | Classification | Handling |
|-------|---------------|----------|
| `card_token` | Sensitive | Stored, never reversed in Fabric |
| `card_last4` | Internal | Display only, masked in exports |
| `loyalty_id` | Internal | Pseudonymized in gold layer |
| `customer_name` | PII | Hashed in silver, excluded from gold |
| `email` | PII | Hashed in silver, excluded from gold |
| `txn_amount` | Business | Available for analytics |

### 8.3 Audit Trail

All access to PCI-scoped tables is logged via Fabric audit logs routed to Eventhouse:

```kql
FabricAuditLogs
| where Timestamp > ago(24h)
| where TableName has "pos" or TableName has "card"
| summarize AccessCount = count() by UserId, TableName, Operation
| where AccessCount > 100
| order by AccessCount desc
```

---

## 9. Cost Model

### 9.1 Monthly Fabric Cost Breakdown

| Component | Configuration | Est. Cost/Month |
|-----------|--------------|-----------------|
| Fabric F64 capacity | Shared with other workloads | $8,200 |
| Eventstream (POS + e-com) | ~50K events/min peak | $3,100 |
| Eventhouse | 500GB hot, 30-day retention | $2,800 |
| OneLake storage | ~12TB Delta Lake | $1,400 |
| ML Model Endpoints | 2 endpoints, auto-scale | $2,200 |
| Power BI Premium per-user | 25 report builders | $2,500 |
| Azure Key Vault (HSM) | Tokenization keys | $400 |
| Monitoring & logging | Eventhouse audit | $600 |
| **Total** | | **~$21,200** |

### 9.2 ROI Calculation

| Benefit | Annual Value |
|---------|-------------|
| Markdown reduction (33%) | $14.0M |
| Stockout avoidance (62% reduction) | $5.2M |
| Promotion optimization (15% efficiency gain) | $2.7M |
| Labor savings (analyst productivity) | $1.1M |
| **Total annual benefit** | **$23.0M** |
| **Total annual cost** | **$254K** |
| **Net ROI** | **~90:1** |

### 9.3 Reading the ROI Honestly

A 90:1 ratio deserves skepticism, and the honest reading is that the ratio is real but the precision is not. The benefit figures are estimates built on the before/after metrics in the Executive Summary, and each carries its own uncertainty — markdown reduction assumes the forecast accuracy gain holds across seasons, stockout avoidance assumes the real-time inventory position stays reliable, and promotion optimization assumes the causal model's counterfactuals are right. The cost side is firmer: the F64 capacity is a fixed, known spend. The right way to present this to a CFO is not "90:1" but "even if the benefits are off by half, the platform pays for itself many times over" — which is true, and more defensible than the point estimate.

---

## 10. Implementation Roadmap

| Phase | Duration | Deliverables |
|-------|----------|-------------|
| **Phase 1:** Foundation | 4 weeks | Eventstream ingestion, bronze layer, store/product dims |
| **Phase 2:** Silver + Gold | 3 weeks | Cleansed sales, customer profiles, daily aggregates |
| **Phase 3:** Forecasting | 4 weeks | Feature engineering, LightGBM training, batch scoring |
| **Phase 4:** Customer 360 | 3 weeks | RFM, CLV, segmentation, next-best-offer |
| **Phase 5:** Dashboards | 2 weeks | 5 Power BI dashboards with RLS |
| **Phase 6:** Promotion analytics | 3 weeks | Causal impact framework, cannibalization model |
| **Phase 7:** Supply chain | 2 weeks | Vendor scorecard, DC throughput monitoring |

**Total:** ~21 weeks (5 months) from kickoff to production. The phases are sequenced so each delivers standalone value — the Bronze foundation and dashboards are useful before the forecasting model exists, so the program is never in a state where nothing works until everything does.

---

## 10A. Data Flow & Table Schemas

The retail pipeline is the most latency-varied in the POC: sub-second inventory events through the Eventhouse, minute-level POS and e-commerce streams, and daily batch for the ERP masters. Each cadence lands differently, and the Silver layer is where they reconcile.

### Stream Path (POS, E-commerce, Loyalty)

POS, e-commerce, and loyalty events arrive through Eventstreams into both the Eventhouse (for real-time inventory) and the Bronze lakehouse (for the durable record). The Bronze tables are append-only with `event_id`, `event_time`, `store_id`, `sku`, `qty`, and a `batch_id` / `ingestion_timestamp` pair. Because streams can deliver duplicates on retry, the Silver `silver_retail_sales` table deduplicates on `event_id` and validates that `store_id` and `sku` resolve against the current masters before the row is accepted.

### Batch Path (ERP Masters, Weather)

Product and store masters arrive as weekly full-refresh batch files from the ERP and land in `bronze_product_master` and `bronze_store_master`. Because these are full refreshes, Silver treats them as slowly-changing reference data — `silver_customer_profile` and the conformed product/store dimensions track effective-dated attributes so a product re-categorization doesn't rewrite history. The weather feed lands daily per store and joins to sales on `store_id` + `date` as a demand-forecasting feature.

### Gold Schemas

`gold_retail_demand` is the forecasting fact at SKU-store-day grain: `date`, `store_id`, `sku`, `units_sold`, `revenue`, `on_promo_flag`, `weather_temp`, `weather_precip`, and the lagged/rolling features the model consumes. `gold_retail_customer_360` is at customer grain with `customer_id`, `recency_days`, `frequency`, `monetary_value`, `rfm_score`, `clv_estimate`, `segment`, and `next_best_offer_sku`. A promotion-lift table at promo-SKU grain (causal-impact estimate and its confidence interval) and a supply-chain table at vendor-day grain (fill rate, lead time, DC throughput) are **suggested extensions** that no notebook builds. The column lists above are the target design; check the shipped notebook `notebooks/gold/53_retail_demand_forecast.py` for the columns it actually writes.

### Reconciliation Point

The critical join is between the real-time Eventhouse inventory position and the daily `silver_inventory_daily` snapshot. The Eventhouse is authoritative intra-day; the Silver snapshot is the end-of-day record the Gold supply-chain KPIs are built from. A nightly reconciliation compares the last Eventhouse position against the snapshot and flags any store-SKU where they diverge beyond a tolerance — the usual cause is a missed receipt event, and the flag routes to the supply-chain ops queue.

---

## 10B. Operations & Monitoring

### Pipeline Runs

Stream ingestion is continuous; the medallion notebooks run on a schedule. Each run logs batch ID, row counts, dedup rejects, and duration to the pipeline execution log (`notebooks/utils/pipeline_execution_log_setup.py`). The stream-to-Bronze path is monitored for lag — if the Eventstream-to-lakehouse landing falls behind, real-time inventory and the durable record drift apart.

### Data Quality

Silver quality gates (Great Expectations suites in `validation/great_expectations/`) enforce:

- **Uniqueness** on `event_id` in `silver_retail_sales` (stream dedup).
- **Referential integrity** — every `store_id` and `sku` resolves to the conformed dimensions.
- **Range checks** — `qty` and `revenue` non-negative, `event_time` within the expected window, RFM scores within 1–5.

A failed gate blocks the Gold build, so a conformance break (a new store not yet in the master, say) is caught before it reaches a forecast.

### Refresh Cadence

The Direct Lake model means no dataset refresh — dashboards reflect new Gold data as soon as the Gold notebook commits. The operational rhythm is: continuous stream landing, hourly Silver incremental, daily Gold build and forecast retrain. The weekly ERP master refresh is the one long-pole dependency; a missed master refresh shows up as referential-integrity failures in the next Silver run.

---

## 10C. Troubleshooting

### Forecast accuracy suddenly degrades

**Symptom:** demand-forecast error jumps across many SKUs at once.
**Cause:** usually a feature problem, not a model problem — a missing weather feed, a promotion flag not set, or a master-data change that re-mapped SKUs.
**Fix:** check the `gold_retail_demand` feature columns for nulls or distribution shifts in the affected window before retraining. The drift-detection pattern in `notebooks/ml/05_drift_detection.py` automates this.

### Real-time inventory diverges from the daily snapshot

**Symptom:** the reconciliation flags store-SKUs where Eventhouse and `silver_inventory_daily` disagree.
**Cause:** a missed or duplicated receipt/sale event, or stream lag during a peak.
**Fix:** query the Eventhouse for the affected store-SKU's event history around the divergence; a gap in `RECEIPT` events is the usual culprit. Reconcile from the source POS/ERP if the event is genuinely lost.

### Dashboard slow after a new visual

**Symptom:** a previously fast report slows after adding a visual.
**Cause:** Direct Lake fallback to DirectQuery from a guardrail or unsupported type.
**Fix:** `StorageMode` check in DAX Studio — anything other than 3 is the culprit. See `docs/features/direct-lake.md`.

### PCI scope question on a new field

**Symptom:** uncertainty about whether a new customer field can land in the lakehouse.
**Cause:** cardholder-adjacent data must stay tokenized; PAN never persists.
**Fix:** follow the tokenization pattern in Section 8 — card data is tokenized at the edge and only the token lands. When in doubt, hash with the `FABRIC_POC_HASH_SALT` pattern rather than storing raw.

---

## 10D. Governance & Compliance

### Data Classification

Retail mixes public-ish operational data (inventory, supply chain) with regulated customer data (loyalty, payment-adjacent). The PCI-DSS boundary is the sharp edge: cardholder data is tokenized at the edge and never persists as PAN, so the lakehouse stays out of PCI scope for card data. Loyalty and customer-360 data is personal data — Bronze and Silver tables carrying it are tagged in Purview, and `silver_customer_profile` masks PII before it persists.

### Lineage

End-to-end lineage is automatic: Eventstream/landing → Bronze → Silver → Gold → Direct Lake model → report. For a demand forecast, that lineage answers "why did the model predict this?" back to the specific sales and weather records that drove the feature values.

### Retention

Streams retain 3–7 days in the Eventstream/Eventhouse for real-time recovery; the durable record is the Bronze lakehouse, retained indefinitely. Gold KPI tables are rebuilt on each cycle. Customer data subject to erasure requests follows the cascading-delete pattern in `notebooks/silver/41_gdpr_cascading_delete.py`.

---

## 10E. Capacity & Performance

Retail is the heaviest tenant on the F64 capacity because it combines continuous streaming with large interactive queries. The capacity plan has to account for both at once.

### Streaming Load

The Eventstreams and Eventhouse carry the continuous load — ~50K POS events per minute at peak. The Eventhouse is sized for sub-second inventory queries over the trailing window; the lakehouse landing is the durable sink. The capacity cost is steady-state and predictable, driven by event volume rather than query concurrency.

### Query Load

The interactive load is the Direct Lake model over the Gold star schema. Demand dashboards read the pre-aggregated `gold_retail_demand` and KPI tables, so the default view is cheap; the expense is drill-through into the full sales fact. Two things keep it fast:

- **Aggregation-first design.** Most visuals hit small aggregated tables; the big facts are for drill-through only.
- **Partitioning and V-order.** Gold facts are partitioned by date and written with V-order, so a single-day or single-week dashboard reads only the relevant Delta files. See `docs/best-practices/v-order-tuning-deep-dive.md` and `docs/best-practices/partition-strategy-decision-tree.md`.

### Capacity Footprint

Direct Lake holds no imported copy, so memory is the column segments paged in for active queries. The watch-items are DirectQuery fallback (a visual pushing past a guardrail) and concurrent-peak query load during business hours. The cost model in Section 9 and `docs/best-practices/capacity-planning-cost-optimization.md` cover the F64 sizing in detail.

---

## 10F. Deployment & Walkthrough

### Prerequisites

- Fabric workspace on F64 with `lh_bronze`, `lh_silver`, `lh_gold` and an Eventhouse provisioned (`infra/main.bicep`, `docs/best-practices/07-lakehouse-setup.md`).
- Eventstreams configured for POS, e-commerce, and loyalty sources.
- `FABRIC_POC_HASH_SALT` set for PII hashing.
- The retail generator (`data_generation/generators/`) or a live source feeding the streams.

### Running the Pipeline

1. **Start the streams** — POS, e-commerce, and loyalty events flowing into the Eventhouse and Bronze.
2. **Bronze** — `53_retail_pos.py` lands the durable record; confirm row counts and an empty quarantine.
3. **Silver** — `53_retail_cleansed.py` dedups and enriches; confirm the Great Expectations suite passed.
4. **Gold** — `53_retail_demand_forecast.py` builds the demand fact, RFM/CLV, and forecast features.
5. **Model** — train/score the demand forecast and write predictions back to Gold.
6. **Dashboards** — the Direct Lake model picks up the new Gold tables; open the demand and customer-360 reports.

### Verifying the Result

- The demand forecast visual should track actuals within the expected error band for a held-out week.
- The customer-360 RFM distribution should be roughly uniform across the 1–5 quintiles by construction.
- The real-time inventory KQL query should return sub-second over the trailing hour.
- DAX Studio `StorageMode = 3` on every Gold table confirms Direct Lake, not a DirectQuery fallback.

---

## 10G. Limitations & Data Caveats

- **Synthetic vs. live.** On the generator, sales distributions and promotion effects are realistic but invented — good for demonstrating the architecture, not for real assortment decisions.
- **Forecast ceiling.** Demand forecasting at SKU-store-day grain is noisy for slow movers; the model is most reliable on high-velocity SKUs and aggregates.
- **Promotion lift is associational.** The causal-impact estimate assumes no unmeasured confounders; a true A/B read requires a controlled holdout the synthetic data approximates.
- **Real-time inventory is eventually consistent.** The Eventhouse position is authoritative intra-day but can diverge from the ERP during stream lag; the nightly reconciliation is the control, not a guarantee.

---

## 10H. Extending the Use Case

- **Real-time replenishment** — the Eventhouse inventory position already supports sub-second queries; wiring it to Data Activator would trigger replenishment alerts when available-to-promise crosses a threshold, turning the dashboard into an operational control.
- **Personalization at the edge** — `gold_retail_customer_360`'s next-best-offer is computed in batch; serving it through a low-latency endpoint would put it in front of the e-commerce session in real time.
- **Cross-domain enrichment** — the weather feature is already a demand driver; joining the conformed geography dimension against the energy and agriculture domains would support regional assortment and staffing questions.
- **Copilot grounding** — the Gold demand and customer tables are prime grounding content for the repo's Copilot Chat, so a well-formed Gold layer here directly improves natural-language answers about retail performance.

Each extension reuses the existing streams, medallion notebooks, and conformed dimensions — adding a capability is an increment on the architecture, not a rebuild.

---

## 11. Notebooks Reference

| Notebook | Layer | Purpose |
|----------|-------|---------|
| `53_retail_pos.py` | Bronze | Ingest POS transactions |
| `53_retail_cleansed.py` | Silver | Deduplicate, validate, enrich |
| `53_retail_demand_forecast.py` | Gold | Demand features, RFM, CLV |

---

## 12. Related Resources

- [Tutorial 49: Retail/CPG End-to-End](../tutorials/49-retail-cpg/README.md)
- [Direct Lake Best Practices](../features/direct-lake.md)
- [Medallion Architecture Deep Dive](../best-practices/medallion-architecture-deep-dive.md)
- [PCI-DSS Tokenization Patterns](../best-practices/network-security.md)
- [Capacity Planning](../best-practices/capacity-planning-cost-optimization.md)
- [Real-Time Intelligence](../features/real-time-intelligence.md)

---

## 13. Fabric capability refresh (verified 2026-12-04)

This section adds the newly covered Fabric capabilities to the demand forecasting scenario: how store, e-commerce and supplier data reach OneLake, how it is modeled and served, and how forecasts are built and scored. It extends sections 2, 3, 6 and 10 and does not replace them. Every walkthrough linked here is **authored but not executed in Fabric** (as of 2026-12-04): a local simulation on synthetic data plus portal steps with expected observations. Availability labels follow the most specific Microsoft Learn article on that date. Where sources conflict, the conflict is stated.

!!! info "Third-party references: publicly sourced, good-faith comparison"
    This section names non-Microsoft products and services (Oracle, Snowflake, Google BigQuery, SAP Datasphere, Azure Databricks) only where a Fabric capability connects to them. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing and features change often; verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

### 13.1 Keep the point-of-sale and order tables current without re-reading everything

**Business outcome.** The demand features in section 3 need yesterday's sales, returns and inventory movements in Bronze every morning, at a cost the capacity budget can carry. The choice is between three different change-detection methods, and they are not interchangeable.

| Method | How it detects change | What it misses | Where it applies |
|---|---|---|---|
| Full copy | Reads the whole table | Nothing, but cost grows with table size | Small dimensions such as stores and products |
| Watermark incremental copy | Compares an incremental column (ROWVERSION, datetime, date, integer, or a string read as datetime) with the last run, then appends or merges | **Deletes in the source**: deleted orders stay in the destination as ghost rows until you reset to a full copy | Large fact tables with a reliable modified column; PostgreSQL is full and watermark only |
| Change capture (CDC and source change tracking) | Reads the source's own change records: SQL CDC for Azure SQL DB, Azure SQL MI and SQL Server; Oracle redo logs through LogMiner; Snowflake table change tracking; BigQuery change history | Net changes only (a row updated twice between runs appears once, in its final state) | Order and inventory tables that must reflect deletes and updates |

If you select both CDC-enabled and non-CDC tables in one Copy job, **all** tables fall back to watermark copy, so keep them in separate jobs. A failed run does not lose data: the job resumes from the end of the last successful run, and you can reset incremental copy back to a full copy for the whole job or per table. The "truncate destination before the first load" option clears the destination again if you later reset to full copy, so enable it deliberately.

**Prerequisites.** A Data Factory-enabled workspace on an F SKU; for CDC, the source engine configured for it (CDC enabled for SQL; archive log mode, supplemental logging and a LogMiner-privileged user for Oracle; change tracking for Snowflake; change history for BigQuery). Retention at the source must exceed the schedule interval, otherwise changes are lost: archived redo logs for Oracle, the table's data retention period for Snowflake (0 to 90 days), the time travel window for BigQuery (2 to 7 days, 7 by default).

**Walkthrough.** [Copy job: full, watermark and log-based CDC](../tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md). Feature reference: [Copy job CDC](../features/copy-job-cdc.md). Method guidance: [incremental refresh and CDC](../best-practices/incremental-refresh-cdc.md).

**How to verify.** In the local simulation the first run reads 200 orders, the watermark run reads only the 50 newer rows (30 updated keys plus 20 inserts) and the 10 deleted orders remain as ghosts; the CDC run ends at 210 rows with the deletes and inserts applied and doubly-updated orders showing only their final state; adding a non-CDC table makes deletes stop being captured. In the portal, compare the destination row count with the source after each run.

<details><summary>Coverage rows (traceability)</summary>

`dm-copyjob-full-and-watermark`, `dm-copyjob-cdc-azure-sql-sqlserver`, `dm-copyjob-connectors-multifolder-sharepoint-pg`

</details>

### 13.2 Bring in ERP, cloud warehouse and supplier feeds

**Business outcome.** Supply chain visibility (section 6) depends on purchase orders and shipment status that live outside the store databases.

| Source | Mechanism | Status (2026-12-04) | Caveats |
|---|---|---|---|
| Oracle | Log-based CDC through LogMiner | Public preview (the Learn tutorial title reads "(Preview)"; the release tracker lists initial-load improvements as GA, and the specific article wins) | SCD Type 2 is not supported for Oracle CDC. Needs ARCHIVELOG mode, supplemental logging and a dedicated least-privilege user. |
| Snowflake | Read-only CDC from table change tracking | Public preview (the Learn tutorial title says "(Preview)"; the release notes list read-only Snowflake CDC as GA, and the specific article wins) | Follow the preview label when planning. Third-party product. |
| Google BigQuery | CDC from change history | Public preview per the dedicated tutorial title; the matrix follows the title | The tutorial title prevails over the inference. Third-party product. |
| SAP via SAP Datasphere Outbound | Replication flow (Group Delta = None, Parquet, load type Initial and Delta) | GA | Needs SAP Datasphere Premium Outbound licensing, which is outside Fabric. Sources: ADLS Gen2, S3, GCS. |
| SQL Server, Azure SQL DB, Azure SQL MI custom capture instance names | Choose the capture instance under Advanced settings, Read settings | **Unconfirmed**: sources conflict | The CDC article's known-limitations list says only the default capture instance is supported; the Azure SQL tutorial note and the release notes say custom names are supported. No runnable steps until Microsoft corrects one article. |

**Walkthrough.** [Copy job walkthrough](../tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md), steps for each source. For SAP, stop before the replication flow unless you hold the licensing.

**How to verify.** Where a source offers CDC, the destination reaches the same 210-row state as the SQL source in the simulation. Absence of the option in the portal is a valid, recordable outcome.

<details><summary>Coverage rows (traceability)</summary>

`dm-copyjob-cdc-oracle`, `dm-copyjob-cdc-snowflake`, `dm-copyjob-cdc-bigquery`, `dm-copyjob-cdc-sap-datasphere`, `dm-copyjob-custom-capture-names`

</details>

### 13.3 Price and assortment history, auditable loads and operational visibility

**Business outcome.** Promotion lift (section 5) needs to know which price or assortment attributes were in force on each date, and merchandising needs to trust and monitor the loads.

- **SCD Type 2 write method (public preview).** Adds `Valid_From`, `Valid_To` and `Is_Current` columns; deletes become soft deletes. Not for Oracle CDC sources or user-created destination schemas. The CDC article says preview while the release notes list it as generally available; follow the article banner.
- **Audit columns (GA).** Append extraction time, source file path, workspace, job and run IDs, incremental window bounds and custom values to each loaded row.
- **Custom staging database and schema (GA)** for CDC and SCD2 loads. The stage comes from the release notes; the dedicated article was not re-fetched.
- **Change data feed on destination tables (GA).** Applies only to Lakehouse tables Copy job creates, and Fabric cannot detect automatically whether CDF is already enabled.
- **Workspace monitoring for Copy job (GA).** Requires workspace monitoring to be enabled; with it off, no run records exist.
- **Auto-partitioning (public preview).** Watermark copy only, on the connectors the article lists, for very large fact tables.
- **Copy job and Eventstream integration (public preview)** and **Lakehouse connector upsert (public preview)**. Do not assume the service propagates a new source column such as an added sales channel; record whether it appears.
- **Operations (GA).** Multiple schedules, event triggers through the pipeline Copy job activity, on-premises or virtual network gateway hosting, Git and CI/CD, and Variable library. Schedules are the largest cost risk, so disable every schedule when finished.

**Walkthrough.** [Copy job walkthrough](../tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md).

**How to verify.** SCD2 shows 250 rows in the simulation (210 current, 40 closed: 30 updated keys plus 10 soft-deleted); the change data feed shows 20 inserts, 30 update pre-image and post-image pairs and 10 deletes between two table versions; run records appear with matching rows read and written; staging files appear in your staging location and must be deleted at the end.

<details><summary>Coverage rows (traceability)</summary>

`dm-copyjob-scd2`, `dm-copyjob-audit-columns`, `dm-copyjob-custom-staging`, `dm-copyjob-destination-cdf`, `dm-copyjob-workspace-monitoring`, `dm-copyjob-auto-partitioning`, `dm-copyjob-eventstream-integration`, `dm-copyjob-lakehouse-upsert`, `dm-copyjob-operations-schedules-gateway-cicd`

</details>

### 13.4 Model and develop the demand lakehouse

**Business outcome.** Keep the retail medallion layers organised, portable between workspaces and cheap to run.

- **Lakehouse schemas (GA).** On by default in the portal but off by default through REST (`enableSchemas`); no in-place migration of an existing lakehouse; a schema-enabled lakehouse cannot be workspace-shared. See [lakehouse schemas, transformations and maintenance](../features/lakehouse-schemas-transformations-maintenance.md).
- **Lakehouse Query Explorer (GA)** for Spark SQL against the lakehouse Livy endpoint, and **Python notebooks (GA)** with DuckDB, Polars and delta-rs. Those engines cannot write deletion vectors.
- **Notebook portability.** Lakehouse auto-binding in Git and deployment pipelines (public preview, off by default); the notebook Resources folder in Git (GA label not stated; 50 MB commit limit); lakehouse Git integration and deployment pipelines (GA core metadata; tables, Spark views and Files are never tracked) and its OneLake data access role tracking (public preview). Deployment creates an empty same-name lakehouse when no mapping exists.
- **Agentic tooling and the data engineering agent (public preview).** Approve cost and sandbox scope before any live run.
- **Spark compute.** Custom live pools (GA; notebook sessions only, not on trial capacity, every pool needs a schedule, not manageable through environment public APIs or CI/CD; falls back to on-demand startup of 3 to 5 minutes when all clusters are busy) and delegated management of those pools (public preview).

**Walkthroughs.** [Lakehouse schemas, shortcuts and maintenance](../tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md), [Spark runtime and compute](../tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md) and [Notebook portability and authoring](../tutorials/capability-refresh/analytics/03-notebook-portability-authoring/README.md).

**How to verify.** Create a schema-enabled lakehouse and read a table by four-part name; deploy a notebook through a pipeline and confirm binding (deployment rules override auto-binding); check that a scheduled live pool shortens notebook start-up compared with a cold start, recording both times.

<details><summary>Coverage rows (traceability)</summary>

`analytics-lakehouse-schemas`, `analytics-lakehouse-explorer-query-explorer`, `analytics-spark-python-notebooks`, `analytics-spark-notebook-lakehouse-auto-binding`, `analytics-spark-notebook-resources-in-git`, `analytics-spark-lakehouse-git-deployment-pipelines`, `analytics-spark-lakehouse-git-dar-tracking`, `analytics-spark-notebook-agentic-tooling`, `analytics-spark-data-engineering-agent`, `analytics-spark-custom-live-pools`, `analytics-spark-delegated-live-pool-management`

</details>

### 13.5 Serve the forecast to planners from the warehouse and SQL endpoint

**Business outcome.** Planners query forecasts and sell-through in T-SQL and expect the SQL analytics endpoint to reflect the latest load.

- **Warehouse T-SQL enhancements: QUALIFY and expanded grouping (public preview).** The release notes say preview; the T-SQL surface-area article lists them differently and the QUALIFY reference shows no banner, so treat the preview label as provisional. Handy for "top-N SKUs per store per week".
- **SQL analytics endpoint metadata sync V2 (GA, November 2026)** and **Delta checkpoint V2 support (GA).** Multi-part checkpoints and id-mode column mapping must be addressed before the upgrade, and the upgrade is a maintenance activity.
- **Delta column mapping (name mode) on the endpoint (public preview)** and the **Refresh SQL analytics endpoint pipeline activity (public preview)**, which belongs at the end of the load pipeline.

**Walkthroughs.** [Warehouse development and recovery](../tutorials/capability-refresh/analytics/06-warehouse-development-recovery/README.md) and [Warehouse performance and SQL endpoint](../tutorials/capability-refresh/analytics/07-warehouse-performance-sql-endpoint/README.md). Feature reference: [Warehouse T-SQL enhancements](../features/warehouse-t-sql-enhancements.md).

**How to verify.** Run a QUALIFY query and the equivalent subquery on the same data and compare results; after a load, confirm the endpoint row count matches the lakehouse before and after the refresh activity.

<details><summary>Coverage rows (traceability)</summary>

`analytics-warehouse-tsql-enhancements-qualify`, `analytics-sqlep-metadata-sync-v2`, `analytics-sqlep-delta-checkpoint-v2`, `analytics-sqlep-delta-column-mapping`, `analytics-sqlep-refresh-activity`

</details>

### 13.6 Semantic models and reports for merchandising (section 7)

**Business outcome.** Merchandising dashboards on Direct Lake, with the modeling and source-control practices that keep several analysts out of each other's way.

- **Direct Lake on OneLake (GA)**: no SQL endpoint dependency and no DirectQuery fallback, Fabric capacity only, no gateways, and OneLake security replaces SQL endpoint security. **Direct Lake on SQL analytics endpoints (GA)** keeps the fallback behavior and a single Fabric source. See [Direct Lake](../features/direct-lake.md).
- **Composite models (GA).** Direct Lake on SQL cannot be composite; Direct Lake on OneLake can combine with Import in web modeling.
- **Public preview:** M parameters with deployment-pipeline parameter rules, Direct Lake in Power BI Desktop and PBIP remote modeling, calculated columns and tables, approximate distinct count, string indexing and full-text search (some items are "coming soon"), semantic views (a managed read-only model), AI auto-description in the OneLake catalog, and web modeling Copilot with the settings pane.
- **GA:** TMDL view in Desktop (web is preview; TMDL scripts are not saved unless you live-edit a PBIP), and Power BI Projects with PBIR as the default format.

**Walkthrough.** [Semantic models, Direct Lake and reports](../tutorials/capability-refresh/analytics/08-semantic-models-direct-lake-reports/README.md).

**How to verify.** Open the model, confirm which Direct Lake flavor it uses and that no fallback occurs on a representative query, and record every preview feature you used as preview.

<details><summary>Coverage rows (traceability)</summary>

`analytics-pbi-direct-lake-on-onelake`, `analytics-pbi-direct-lake-on-sql-fallback`, `analytics-pbi-direct-lake-m-parameters-pipelines`, `analytics-pbi-direct-lake-pbip-remote-modeling`, `analytics-pbi-direct-lake-calculated-columns-tables`, `analytics-pbi-tmdl-view`, `analytics-pbi-semantic-views`, `analytics-pbi-semantic-model-auto-description`, `analytics-pbi-composite-models`, `analytics-pbi-approx-distinct-string-index-fulltext`, `analytics-pbi-web-modeling-copilot-settings-pane`, `analytics-pbi-pbip-pbir-default-ga`

</details>

### 13.7 Build, register and score the forecasts (section 3)

**Business outcome.** Track forecast experiments, register the winner, score the portfolio in batch and optionally expose it for real-time what-ifs.

- **GA:** MLflow experiments and autologging; the model registry with batch scoring through Spark `PREDICT` (Spark-mode AutoML models lack schema logging, so load them through MLflow); AutoML with flaml and the low-code interface (lower-confidence GA: no explicit stage statement); AI functions in notebooks (classify, extract, summarize, translate, embed, similarity, generate a response; Runtime 2.0 on Spark 4.1 needs a temporary `nest_asyncio` workaround for pandas, and Learn's copilot feature-state page still lists AI functions as preview, so re-check before badging); semantic link; SynapseML (Learn recommends AI functions as the simplest path); and RAG patterns (vector indexes are GA for SQL database in Fabric, not Eventhouse).
- **Public preview:** ML model endpoints for real-time scoring (flavors Keras, LightGBM, Sklearn and XGBoost; no tensor or schema-less models; up to five active versions; billed at 5 CU-seconds per node-second, up to 3 nodes; tenant switch required), calling endpoints from Dataflow Gen2 (service principal with Contributor), and AI functions multimodal input.

**Walkthrough.** [Data science and AI functions](../tutorials/capability-refresh/intelligence/07-data-science-ai-functions/README.md). Feature references: [AutoML and model endpoints](../features/automl-model-endpoints.md), [AI functions and SynapseML](../features/ai-functions-and-synapseml.md) and [Semantic link](../features/semantic-link.md).

**How to verify.** The best experiment run is the one with the lowest error and all metrics finite; the scoring input has exactly the model signature's columns and the output keeps the row count; AutoML finishes inside its time budget; an endpoint accepts only supported flavors and a principal without Contributor is refused.

<details><summary>Coverage rows (traceability)</summary>

`intel-ds-mlflow-experiments`, `intel-ds-ml-model-registry-batch-scoring`, `intel-ds-automl-low-code`, `intel-ds-ml-model-endpoints`, `intel-ds-ml-endpoint-dataflow-gen2`, `intel-ds-ai-functions-notebooks`, `intel-ds-ai-functions-multimodal`, `intel-ds-semantic-link`, `intel-ds-synapseml`, `intel-ds-rag-vector-patterns`

</details>

### 13.8 Read-only access to a supplier's Databricks catalog

**Business outcome.** A supplier or an internal data platform team already publishes sell-in data through Azure Databricks Unity Catalog; Fabric can read it without copying. OneLake catalog federation in Azure Databricks is **public preview** and involves a third-party product, so verify against the vendor's current documentation. The existing [tutorial 57](../tutorials/57-databricks-better-together/README.md) is a read-only deployment reference and is never re-run by default.

<details><summary>Coverage rows (traceability)</summary>

`analytics-onelake-databricks-catalog-federation`

</details>

---

*Last Updated: 2026-04-27*
*Author: Frank Garofalo*
*Compliance Review: PCI-DSS v4.0 scope validated*
