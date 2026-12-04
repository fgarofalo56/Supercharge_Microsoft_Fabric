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

    **Creates:** workspace `UC - Retail Demand Forecasting`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_retail_demand`, `gold_retail_customer_360`, a report, and a published Data Agent.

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
| `gold_promotion_lift` | Causal impact per promotion-SKU | Promo-SKU | Post-campaign |
| `gold_supply_chain_kpi` | Vendor fill rate, lead time, DC throughput | Vendor-day | Daily |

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
| Promotion response history | 20% | `gold_promotion_lift` |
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

`gold_retail_demand` is the forecasting fact at SKU-store-day grain: `date`, `store_id`, `sku`, `units_sold`, `revenue`, `on_promo_flag`, `weather_temp`, `weather_precip`, and the lagged/rolling features the model consumes. `gold_retail_customer_360` is at customer grain with `customer_id`, `recency_days`, `frequency`, `monetary_value`, `rfm_score`, `clv_estimate`, `segment`, and `next_best_offer_sku`. `gold_promotion_lift` is at promo-SKU grain with the causal-impact estimate and its confidence interval. `gold_supply_chain_kpi` is at vendor-day grain with fill rate, lead time, and DC throughput.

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

*Last Updated: 2026-04-27*
*Author: Frank Garofalo*
*Compliance Review: PCI-DSS v4.0 scope validated*
