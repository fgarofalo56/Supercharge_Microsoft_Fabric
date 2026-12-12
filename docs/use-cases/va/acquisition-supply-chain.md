---
hero: assets/heroes/industries.svg
hero_alt: Acquisition and supply chain analytics for a federal healthcare organization
type: feature
---
# Acquisition and Supply Chain Analytics (VA Mission Showcase Long Tail)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. The vendors, purchase orders, facilities, categories and delivery dates in this demo are generated and invented; nothing here describes any real company, contract or purchase.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy va-acquisition-supply-chain
    python -m scripts.demo_deploy validate va-acquisition-supply-chain
    python -m scripts.demo_deploy local-run va-acquisition-supply-chain
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `VA - Enterprise`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks (NN 87), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_acq_spend_kpis`, `gold_va_acq_vendor_scorecard` and `gold_va_acq_state_supply`, a report, and a published Data Agent.

## Executive Summary

A health system buys everything from syringes to prosthetics to vehicles, and every one of those purchases can arrive late. The people who run acquisition and supply chain need to see spend, delivery performance and supplier concentration together. Spend alone says nothing about whether the goods showed up; on-time rate alone ignores whether the late vendor holds a tenth of the budget.

This showcase builds that picture on Microsoft Fabric with a fully synthetic dataset: 120 invented vendors, about 60,000 purchase orders across six categories and three contract vehicles over 36 months, with promised and delivered dates. A medallion pipeline produces three gold tables, a Direct Lake model carries four DAX measures, and a Data Agent answers plain-English questions about orders and vendors.

The story the data tells:

1. **A few vendors are chronically late.** Three weak vendors deliver late more than half the time, while the typical vendor is late about one order in ten.
2. **A mid-window disruption.** Medical-supply on-time delivery dips for about seven months and then recovers.
3. **Off-contract buying grows.** The open-market share of orders rises from about 12% to 30%, which matters because off-contract buying usually costs more and gets less oversight.
4. **Spend is concentrated.** A skewed vendor popularity means a small number of vendors hold a large share of spend.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Acquisition and supply chain (synthetic) |
| **Window** | FY24 through FY26, 36 months, pinned dates |
| **Volume** | 60,000 purchase orders (default), 120 invented vendors |
| **Categories** | Medical supplies, pharmaceuticals, IT equipment, facilities services, prosthetics, vehicles and equipment |
| **Contract vehicles** | Federal schedule, enterprise IDIQ, open market |
| **Fabric workloads** | Lakehouse, Spark notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Gold tables** | 3 |

---

## Business Context

An order has a lifecycle: it is placed, promised for a date, delivered, or left open or cancelled. A supply-chain office wants to know:

- **Spend** by month, category and contract vehicle, to see where the money goes and how much is off-contract.
- **On-time delivery**, the share of delivered orders that arrived on or before the promised date.
- **Vendor performance**, which vendors are slow and how much of the budget they hold.
- **Open orders and late orders by state**, to spot regions that wait longer for supplies.

The demo excludes cancelled orders from every rate so a cancellation never looks like a delivery or a delay.

---

## Architecture

```mermaid
flowchart LR
    GEN["Python generator<br/>va_acquisition (seeded)"] --> PQ["Parquet files<br/>Files/output/va_acquisition"]
    PQ --> B["Bronze notebook 87<br/>vendors, orders"]
    B --> S["Silver notebook 87<br/>typed dates, delay days,<br/>is_late"]
    S --> G["Gold notebook 87<br/>spend KPIs, vendor scorecard,<br/>state supply"]
    G --> SM["Direct Lake<br/>semantic model"]
    SM --> PBI["Power BI report"]
    G --> DA["Fabric Data Agent<br/>(lakehouse SQL)"]
```

### Medallion Tables

| Layer | Table | Description |
|-------|-------|-------------|
| Bronze | `bronze_va_acq_vendors` | 120 invented vendors with category, small-business flag and state |
| Bronze | `bronze_va_acq_orders` | One row per order: vendor, facility, category, vehicle, dates, status, quantity, cost |
| Silver | `silver_va_acq_vendors` | Deduplicated, trimmed vendors |
| Silver | `silver_va_acq_orders` | Typed dates, `delay_days`, `is_late`, order month, fiscal year |
| Gold | `gold_va_acq_spend_kpis` | Orders, spend, delivered, late and open orders by month, category and vehicle |
| Gold | `gold_va_acq_vendor_scorecard` | One row per vendor with spend, on-time rate, spend share and rank |
| Gold | `gold_va_acq_state_supply` | Orders, spend, late and open orders by state, fiscal year and category |

---

## Implementation in Fabric

### Synthetic data generator

`data_generation/generators/va/acquisition_supply.py` registers under the key `va_acquisition`. Vendors supply the category they are assigned to, so an order never pairs a vendor with an unrelated product.

```bash
python data_generation/generate.py --dataset va_acquisition --records 60000 --seed 42
```

| Mechanism | How it is generated |
|-----------|---------------------|
| Vendor mix | A Pareto popularity weight per vendor within its category, so a few vendors are large |
| Lead time | A promised lead time by category, from 6 days for pharmaceuticals to 45 for vehicles |
| Lateness | A base probability of 10% per order, 55% for three weak vendors |
| Disruption | Medical-supply orders from months 14 to 20 get +30 points of late probability |
| Open market | Share rises linearly from 12% to 30% across the 36 months |
| Status | Orders whose delivery date falls after the window end are `Open`; 2% are `Cancelled` |

Open and cancelled orders have a null delivered date, which the silver notebook keeps as null so delay is only defined for delivered orders.

### Bronze notebook (`notebooks/bronze/87_va_acq.py`)

Reads both parquet files with their physical types, casts to the declared schema, checks natural keys and writes idempotent Delta tables.

### Silver notebook (`notebooks/silver/87_va_acq_cleansed.py`)

- Deduplicates vendors on `vendor_id` and orders on `order_id`.
- Parses the three dates and drops non-positive quantities and negative amounts.
- Adds `delay_days = datediff(delivered, promised)`, `is_late` for delivered orders, the order month and the fiscal year.

### Gold notebook (`notebooks/gold/87_va_acq_kpis.py`)

The cancelled orders are filtered out once and the same order frame feeds all three aggregates:

```python
ordr = spark.table("lh_silver.silver_va_acq_orders").filter(col("order_status") != "Cancelled")
delivered = col("order_status") == "Delivered"
late = col("is_late") == 1
```

On-time rate is delivered minus late, over delivered. The vendor scorecard computes `spend_share_pct` with a window over all vendors and `spend_rank` by spend. Every gold row carries `data_label = 'SYNTHETIC'`.

### Gold table reference

| Table | Grain | Important columns |
|-------|-------|-------------------|
| `gold_va_acq_spend_kpis` | month by category by vehicle | `month_start`, `category`, `contract_vehicle`, `orders`, `spend`, `delivered_orders`, `late_orders`, `open_orders`, `total_delay_days` |
| `gold_va_acq_vendor_scorecard` | vendor | `vendor_name`, `primary_category`, `spend`, `on_time_pct`, `avg_delay_days`, `spend_share_pct`, `spend_rank` |
| `gold_va_acq_state_supply` | state by fiscal year by category | `orders`, `spend`, `late_orders`, `open_orders` |

### DAX measures

| Measure | Definition |
|---------|-----------|
| Total Spend | `SUM(spend)` |
| Orders | `SUM(orders)` |
| On-Time Delivery Rate | Delivered minus late orders, divided by delivered orders |
| Open-Market Share | Spend on the open-market vehicle divided by total spend |

---

## Power BI Visualizations

| Visual | Fields | Insight |
|--------|--------|---------|
| Card row | Total Spend, Orders, On-Time Delivery Rate, Open-Market Share | Program headline |
| Line | `month_start` by `category`, On-Time Delivery Rate | The medical-supply dip |
| Stacked column | `month_start` by `contract_vehicle`, Total Spend | Open-market growth |
| Table | Vendor scorecard sorted by `on_time_pct` | Weak vendors |
| Filled map | `state` by `late_orders` | Regional pain |

---

## Data Agent Sample Questions

| Question | What the agent should do |
|----------|--------------------------|
| What is the on-time delivery rate by category? | Delivered minus late over delivered, by category |
| Which 10 vendors have the lowest on-time rate among vendors with at least 20 delivered orders? | Filter and order the vendor scorecard |
| How has open-market spend changed as a share of total spend by fiscal year? | Conditional sum by `fiscal_year` |
| How concentrated is spend in the top 10 vendors? | Sum `spend_share_pct` for rank 10 or better |
| Which states have the most open orders in medical supplies? | Group the state table |

Example SQL for the second question:

```sql
SELECT TOP 10 vendor_name, primary_category, delivered_orders, on_time_pct, avg_delay_days, spend
FROM gold_va_acq_vendor_scorecard
WHERE delivered_orders >= 20
ORDER BY on_time_pct ASC
```

---

## Demo Script (10 minutes)

1. **Frame it (1 min).** Say plainly that every vendor and order is synthetic.
2. **Show spend (2 min).** Spend by category and contract vehicle.
3. **Show delivery (3 min).** On-time rate by category and the medical-supply dip.
4. **Show vendors (2 min).** The scorecard and spend concentration.
5. **Ask the agent (2 min).** Ask for the ten slowest vendors with enough volume.

---

## Program Background (Public Sources)

This section gives general public context only. It is never used as data in this demo and makes no statement about any real vendor or contract.

Public Government Accountability Office and Inspector General reports have examined federal health-care acquisition, medical supply chain management, use of federal supply schedules and the oversight of off-contract purchases. Federal procurement spending is publicly reported through federal spending portals. The vendors, order volumes, delay rates and shares in this demo are invented to illustrate the analysis and do not reproduce any real figure. Readers who want facts should use official VA, Government Accountability Office and VA Office of Inspector General publications.

---

## Related Documentation

- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): layer contracts used by the three notebooks
- [Star Schema Data Modeling](../../best-practices/data-modeling-star-schema.md): grain and additivity choices
- [Direct Lake](../../features/direct-lake.md): the semantic model connectivity mode
- [Data Agents](../../features/data-agents.md): grounding and few-shot design for the agent
- [Testing Strategies](../../best-practices/testing-strategies.md): how the generator and contracts are tested
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
- [VA Mission Showcase index](index.md)
