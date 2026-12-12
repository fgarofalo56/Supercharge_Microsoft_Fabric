---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Materialized Lake Views - Pre-Computed Analytics Acceleration
type: feature
---
# 🏔️ Materialized Lake Views - Pre-Computed Analytics Acceleration

<div align="center" markdown>

**Accelerate Analytics with Pre-Computed Delta Lake Views**

![Category](https://img.shields.io/badge/Category-Data_Engineering-purple?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.1.0

---

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability. Materialized lake views (MLVs) are **GA** as a feature; individual capabilities carry their own stage:

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| Materialized lake views, Spark SQL authoring, data quality constraints, lineage | **GA** (What's new, Sept 2026; the overview carries no preview banner) | Matrix records a schema-enabled lakehouse as required; confirm in the Get started article before use | [What are materialized lake views?](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/overview-materialized-lake-view) |
| **Optimal refresh** (no refresh, incremental, full) | **GA** | Incremental needs Delta **change data feed** on all sources and supported SQL constructs; PySpark definitions and non-Delta sources always refresh fully | [Optimal refresh](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/refresh-materialized-lake-view) |
| **Refresh hints** for deletes and updates (`REFRESH_HINT ... UNIQUE`) | **Public preview** | CDF on all sources; `spark.materialized.lake.views.dv.auto.create.enabled=true`; uniqueness is not validated | [Refresh hints (preview)](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/optimal-refresh-handling-deletes-updates) |
| **PySpark authoring** and **notebook utilities** (`refreshMlv`) | **Public preview** | PySpark MLVs full refresh only; notebook utilities need Spark 4.1 | [Notebook utilities (preview)](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/materialized-lake-views-notebook-utility) |
| **Refresh Materialized Lake View pipeline activity** and event-driven refresh | **Public preview** per What's new ("Materialized Lake View refresh features"); the activity article has no stage banner, so the sources do not contradict | Refreshes all MLVs in the lakehouse; no service principal or workspace identity | [Refresh MLV activity](https://learn.microsoft.com/fabric/data-factory/refresh-materialized-lake-view-activity) |
| **Analytics and Insights** tabs for MLV runs | **GA** (What's new, July 2026) | Backed by `_mlv_system` tables (`sys_run_metrics`, `sys_node_metrics`, `sys_error_metrics`); do not alter that schema | [Overview: trends and insights](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/overview-materialized-lake-view) |

!!! danger "Corrections made on 2026-12-04"
    1. The page previously said MLVs were Preview with "GA expected H2 2026". MLVs are GA.
    2. The `SET REFRESH_POLICY = INCREMENTAL` with `WATERMARK_COLUMN` and `LOOKBACK_PERIOD` description was **wrong and is removed**: no official article documents it. Incremental refresh is based on Delta CDF plus refresh hints.
    3. Invented APIs removed: `ALTER MATERIALIZED VIEW ... REFRESH`, `SET REFRESH_SCHEDULE`, `from fabric.lakehouse import MaterializedView`, and the "query router" that rewrites queries. The correct statement is `CREATE MATERIALIZED LAKE VIEW` (Spark SQL).
    4. Unsourced benchmark, CU-cost and capacity-minimum tables were removed.

Commercial documentation does not establish availability in GCC, GCC High or FedRAMP boundaries; the GCC High article does not list materialized lake views.

**Walkthrough:** [Hands-on walkthrough](../tutorials/capability-refresh/analytics/04-materialized-lake-views/README.md) (created by a later lane).

## 🎯 Overview

Materialized Lake Views (**GA**; PySpark authoring and some refresh features are still preview, see the availability section) enable fast, efficient querying of OneLake data by persisting pre-computed query results as Delta tables. Rather than re-executing expensive aggregations, joins, and transformations at query time, materialized views store the results and serve them directly — dramatically reducing latency for dashboards, KPI surfaces, and analytical workloads.

### Key Capabilities

| Capability | Description |
|-----------|-------------|
| **Pre-Computed Results** | Aggregations, joins, and filters are computed once and stored as Delta tables in OneLake |
| **Materialized Result** | The view definition is stored and its result is persisted as a managed Delta table in the lakehouse; it can be queried like any lakehouse table through any Fabric engine |
| **Optimal Refresh** | Fabric chooses incremental, full or no refresh per run (incremental needs Delta change data feed on the sources) |
| **Dependency-Aware Orchestration** | Fabric tracks dependencies between materialized lake views, orders refreshes, and supports scheduled refresh, a pipeline activity and a notebook utility |
| **Direct Lake Compatible** | Materialized views integrate natively with Direct Lake mode for Power BI semantic models |
| **Delta Lake Format** | Underlying storage uses Delta format, preserving ACID guarantees, time travel, and schema evolution |

### When to Use Materialized Views

```
✅ Use when:                              ❌ Avoid when:
─────────────────────────────────────      ─────────────────────────────────────
• Dashboards query the same                • Source data changes every second
  aggregations repeatedly                    (use Eventhouse/KQL instead)
• Complex joins across 3+ tables           • Result set is larger than the
  cause slow report load times               source tables
• KPI calculations involve                 • Schema changes frequently and
  window functions or heavy math             unpredictably
• Multiple reports share the               • Data freshness requirement is
  same base aggregations                     sub-minute
```

### How Materialized Views Fit in the Fabric Stack

```mermaid
flowchart TB
    subgraph Sources["💾 Source Delta Tables"]
        BRZ["🥉 Bronze<br/>Raw Ingestion"]
        SLV["🥈 Silver<br/>Cleansed & Validated"]
        GLD["🥇 Gold<br/>Business Aggregations"]
    end

    subgraph MVLayer["🏔️ Materialized View Layer"]
        MVD["View Definition<br/>(SQL + Refresh Policy)"]
        MVR["Pre-Computed Results<br/>(Delta Table in OneLake)"]
        MVS["Refresh Scheduler<br/>(Pipeline or Event)"]
    end

    subgraph Consumers["👤 Consumers"]
        PBI["📊 Power BI<br/>Direct Lake"]
        NB["📓 Notebooks<br/>PySpark / SQL"]
        IQ["🧠 Fabric IQ<br/>Natural Language"]
        API["🔌 SQL Endpoint<br/>External Tools"]
    end

    BRZ --> SLV --> GLD
    GLD --> MVD
    SLV --> MVD
    MVD --> MVR
    MVS --> MVR
    MVR --> Consumers

    style Sources fill:#2471A3,stroke:#1A5276,color:#fff
    style MVLayer fill:#6C3483,stroke:#4A235A,color:#fff
    style Consumers fill:#27AE60,stroke:#1E8449,color:#fff
```

---

## 🏗️ Architecture

A materialized lake view is declarative: you write a Spark SQL query, and Fabric handles execution, storage and refresh. The result persists as a Delta table in your lakehouse; downstream consumers query it directly without re-running the transformation. Fabric tracks dependencies between views (including across lakehouses) and runs refreshes in dependency order.

```mermaid
flowchart LR
    SQL["Spark SQL definition<br/>CREATE MATERIALIZED LAKE VIEW"] --> FAB["Fabric: dependency tracking,<br/>optimal refresh, data quality"]
    FAB --> TBL["Managed Delta table<br/>in the lakehouse"]
    TBL --> Q["Any Fabric engine<br/>(Spark, SQL analytics endpoint, Direct Lake)"]
```

!!! warning "Corrected 2026-12-04"
    Earlier versions of this page described a "query router" that transparently rewrites queries to a matching view and a freshness-based fallback. **No official article describes that behaviour.** A materialized lake view behaves like a table that you query by name. Reference it explicitly in downstream queries and semantic models.

### Where views are created

Views are authored with Spark SQL (in a notebook or the lakehouse editor) or, in preview, PySpark. They are not created through T-SQL on the SQL analytics endpoint; the endpoint can read the resulting Delta table like other lakehouse tables.

---

## ⚙️ Creating Materialized Views

### Basic Syntax

Materialized lake views are created with the Spark SQL `CREATE MATERIALIZED LAKE VIEW` statement (notebook or lakehouse editor; see the [Spark SQL reference](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/create-materialized-lake-view)):

```sql
CREATE MATERIALIZED LAKE VIEW mv_view_name
AS
SELECT
    column1,
    column2,
    AGG_FUNCTION(column3) AS alias
FROM source_table
WHERE filter_condition
GROUP BY column1, column2;
```

### Column Selection and Projections

Select only the columns needed for downstream consumption. Narrower views materialize faster and consume less storage:

```sql
-- Good: Targeted projection with necessary aggregations
CREATE MATERIALIZED LAKE VIEW mv_daily_slot_summary
AS
SELECT
    gaming_date,
    machine_id,
    denomination,
    floor_zone,
    SUM(coin_in) AS total_coin_in,
    SUM(coin_out) AS total_coin_out,
    AVG(hold_pct) AS avg_hold_pct,
    COUNT(DISTINCT session_id) AS session_count,
    MAX(jackpot_amount) AS max_jackpot
FROM silver_slot_performance
GROUP BY gaming_date, machine_id, denomination, floor_zone;
```

### Aggregation Patterns

Materialized views support the full range of SQL aggregation functions:

| Function | Example | Use Case |
|----------|---------|----------|
| `SUM()` | `SUM(coin_in)` | Revenue totals |
| `AVG()` | `AVG(hold_pct)` | Average hold percentages |
| `COUNT()` | `COUNT(DISTINCT player_id)` | Unique player counts |
| `MIN()` / `MAX()` | `MAX(transaction_amount)` | Threshold detection |
| `PERCENTILE_CONT()` | `PERCENTILE_CONT(0.95)` | P95 latency calculations |
| `STDDEV()` | `STDDEV(daily_revenue)` | Volatility analysis |

### Join-Based Views

Create materialized views that pre-join multiple tables:

```sql
-- Pre-join machine details with performance data
CREATE MATERIALIZED LAKE VIEW mv_machine_performance_detail
AS
SELECT
    p.gaming_date,
    p.machine_id,
    m.game_title,
    m.manufacturer,
    m.denomination,
    l.floor_name,
    l.zone_name,
    l.property_name,
    SUM(p.coin_in) AS total_coin_in,
    SUM(p.coin_out) AS total_coin_out,
    ROUND((SUM(p.coin_in) - SUM(p.coin_out)) / NULLIF(SUM(p.coin_in), 0) * 100, 2)
        AS hold_pct,
    COUNT(DISTINCT p.session_id) AS sessions
FROM silver_slot_performance p
INNER JOIN dim_machine m ON p.machine_id = m.machine_id
INNER JOIN dim_location l ON m.location_id = l.location_id
GROUP BY
    p.gaming_date, p.machine_id, m.game_title, m.manufacturer,
    m.denomination, l.floor_name, l.zone_name, l.property_name;
```

### Window Function Views

For complex analytics that involve window functions, materialized views eliminate repeated computation:

```sql
-- Pre-compute rolling averages and rankings
CREATE MATERIALIZED LAKE VIEW mv_machine_rankings
AS
SELECT
    gaming_date,
    machine_id,
    denomination,
    daily_revenue,
    AVG(daily_revenue) OVER (
        PARTITION BY machine_id
        ORDER BY gaming_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    ) AS rolling_7day_avg,
    RANK() OVER (
        PARTITION BY gaming_date, denomination
        ORDER BY daily_revenue DESC
    ) AS daily_rank
FROM gold_slot_daily_revenue;
```

---

## 🔄 Refresh Strategies

Fabric determines the refresh strategy per run (**optimal refresh**): no refresh when no new Delta commits are detected on the sources, incremental when only changed data needs processing, or full when the change cannot be processed incrementally.

### Refresh Mode Comparison

| Strategy | When Fabric uses it | Requirements |
|----------|---------------------|--------------|
| **No refresh** | No new Delta commits on any source | Delta sources |
| **Incremental** | Append-only changes, or deletes and updates with a refresh hint, and only supported SQL constructs | **Change data feed (CDF) enabled on every source table or view**, Spark SQL definition |
| **Full** | Unsupported expressions, changes that cannot be processed incrementally, small sources, non-Delta sources, PySpark definitions, or when optimal refresh is turned off | None |

The earlier "watermark column" mechanism (`SET REFRESH_POLICY = INCREMENTAL WITH (WATERMARK_COLUMN ..., LOOKBACK_PERIOD ...)`) **is not part of any official Fabric documentation** and was removed on 2026-12-04. Optimal refresh is based on Delta change data feed plus refresh hints. Source: [Optimal refresh for materialized lake views](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/refresh-materialized-lake-view).

### Enable incremental refresh (CDF)

```sql
ALTER TABLE bronze.orders SET TBLPROPERTIES (delta.enableChangeDataFeed = true);
```

or set `TBLPROPERTIES (delta.enableChangeDataFeed=true)` in the `CREATE OR REPLACE MATERIALIZED LAKE VIEW` statement. In the portal, select **Activate CDF** on the lineage banner. Optimal refresh is on by default; toggle it under the lakehouse **Materialized lake views > Manage > Optimal refresh**.

### Deletes and updates: refresh hints (preview)

Non-append changes can be handled incrementally only when the view declares row identity with a `REFRESH_HINT ... UNIQUE (...)` clause. Set `spark.materialized.lake.views.dv.auto.create.enabled` to `true` first. Fabric does **not** validate uniqueness; wrong keys can silently corrupt results. This capability is **public preview**.

```sql
CREATE OR REPLACE MATERIALIZED LAKE VIEW gold.customer_360
(
    REFRESH_HINT pk UNIQUE (customer_id)
)
PARTITIONED BY (region)
AS
SELECT c.customer_id, c.name, c.email, c.region, o.last_order_date, o.total_orders
FROM silver.customers c
INNER JOIN silver.order_summary o ON c.customer_id = o.customer_id;
```

Source: [refresh hints for deletes and updates (preview)](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/optimal-refresh-handling-deletes-updates). A schema change between refreshes forces a full refresh.

### Constructs that keep incremental refresh

Supported: deterministic expressions, `WHERE`, inner, outer (with the caveats in the article), semi and anti joins, `CROSS JOIN`, `ORDER BY`, `UNION ALL`, CTEs, and `GROUP BY` with `SUM`, `MIN`, `MAX` and `COUNT` (no `DISTINCT`); other aggregates need partitioned sources and the partition column in `GROUP BY`. Not supported: window functions, `DISTINCT`, non-deterministic functions such as `current_timestamp()`. Unsupported constructs do not prevent creation; Fabric simply refreshes fully.

### Run a refresh

```sql
REFRESH MATERIALIZED LAKE VIEW [workspace.lakehouse.schema].MLV_Identifier FULL
```

- **Scheduled refresh and lineage:** use the lakehouse **Materialized lake views** experience (portal) to schedule refreshes of all views or a selected subset; Fabric orders dependent views.
- **Pipeline:** the **Refresh Materialized Lake View** activity ([article](https://learn.microsoft.com/fabric/data-factory/refresh-materialized-lake-view-activity)). It refreshes **all** views in the selected lakehouse (no single-view selection yet) and does not support service principal or workspace identity authentication. What's new lists "Materialized Lake View refresh features" in preview; the activity article carries no stage banner.
- **Notebook (preview, Spark 4.1):** `notebookutils.lakehouse.refreshMlv(name, refreshMode="optimal" | "full")` returns an operation handle and is meant for development and ad hoc runs; use scheduled lineage-aware refresh for production ([notebook utilities](https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/materialized-lake-views-notebook-utility)).

### Cost

You are billed for the compute used during refresh; optimal refresh adds no fee. The earlier CU-per-refresh table on this page was an unsourced illustration and was removed. Measure your own refreshes in the Capacity Metrics app.

---

## 📊 Performance Benefits

Precomputing aggregations and joins can reduce repeated work for consumers that query the same results. **No measured benchmark is claimed on this page.** An earlier version showed a speed-up table and a "Direct Lake report page load" table with no reproducible source; both were removed on 2026-12-04. Measure your own workload before and after, using the same capacity, data and queries, and record the method with the result.

### When Materialized Views Provide the Most Benefit

| Scenario | Benefit Level | Explanation |
|----------|--------------|-------------|
| Heavy aggregations over large fact tables | 🟢 **High** | Pre-computed sums, averages, counts avoid full scans |
| Multi-table joins (3+ tables) | 🟢 **High** | Pre-joined results eliminate shuffle operations |
| Window functions (rankings, rolling averages) | 🟢 **High** | Window computations are expensive; pre-computing saves significantly |
| Simple point lookups | 🟡 **Low** | Direct table queries are already fast for filtered lookups |
| Full table exports | 🔴 **None** | Materialized views don't help when you need all rows |

---

## 🎰 Casino KPI Views

Casino operations teams need rapid access to floor performance, player analytics, and compliance summaries. These materialized views pre-compute the most frequently accessed KPIs.

### Slot Machine Performance (Hourly / Daily)

```sql
-- Hourly slot performance materialized view
CREATE MATERIALIZED LAKE VIEW mv_hourly_slot_performance
AS
SELECT
    DATE_TRUNC('hour', event_timestamp) AS hour_bucket,
    machine_id,
    denomination,
    floor_zone,
    SUM(coin_in) AS coin_in,
    SUM(coin_out) AS coin_out,
    ROUND((SUM(coin_in) - SUM(coin_out)) / NULLIF(SUM(coin_in), 0) * 100, 2)
        AS hold_pct,
    COUNT(DISTINCT player_id) AS unique_players,
    COUNT(*) AS total_spins,
    SUM(CASE WHEN is_jackpot = TRUE THEN 1 ELSE 0 END) AS jackpot_count,
    SUM(jackpot_amount) AS total_jackpots
FROM silver_slot_telemetry
WHERE event_timestamp >= date_sub(current_date(), 30)  -- non-deterministic: forces full refresh
GROUP BY
    DATE_TRUNC('hour', event_timestamp),
    machine_id, denomination, floor_zone;

-- Schedule the refresh in the lakehouse Materialized lake views experience (portal) or a pipeline activity.
```

### Revenue by Zone / Floor / Property

```sql
-- Revenue summary at multiple geographic granularities
CREATE MATERIALIZED LAKE VIEW mv_revenue_by_geography
AS
SELECT
    gaming_date,
    property_name,
    floor_name,
    zone_name,
    SUM(coin_in) AS total_coin_in,
    SUM(coin_out) AS total_coin_out,
    SUM(coin_in) - SUM(coin_out) AS net_revenue,
    COUNT(DISTINCT machine_id) AS active_machines,
    COUNT(DISTINCT player_id) AS unique_players,
    SUM(coin_in) / NULLIF(COUNT(DISTINCT machine_id), 0) AS revenue_per_machine,
    SUM(coin_in) / NULLIF(COUNT(DISTINCT player_id), 0) AS revenue_per_player
FROM gold_slot_performance g
INNER JOIN dim_location l ON g.location_id = l.location_id
GROUP BY gaming_date, property_name, floor_name, zone_name;
```

### Compliance Summary View

```sql
-- Pre-computed compliance filing summary for officers
CREATE MATERIALIZED LAKE VIEW mv_compliance_summary
AS
SELECT
    filing_date,
    filing_type,                          -- CTR, SAR, W-2G
    property_name,
    COUNT(*) AS filing_count,
    SUM(transaction_amount) AS total_amount,
    COUNT(DISTINCT player_id) AS unique_players,
    SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
    SUM(CASE WHEN status = 'Filed' THEN 1 ELSE 0 END) AS filed_count,
    SUM(CASE WHEN status = 'Flagged' THEN 1 ELSE 0 END) AS flagged_count,
    AVG(DATEDIFF(HOUR, event_timestamp, filing_timestamp)) AS avg_filing_hours
FROM silver_compliance_filings f
INNER JOIN dim_property p ON f.property_id = p.property_id
GROUP BY filing_date, filing_type, property_name;
```

> 💡 **Tip**: The compliance summary view is critical for NIGC MICS audit readiness. Compliance officers can verify CTR filing completeness (all transactions ≥ $10,000 filed within 15 days) and SAR pattern detection status in sub-second response times.

---

## 🏛️ Federal Dashboard Views

Federal agency dashboards require aggregations across large datasets that span years of historical records. Materialized views make these cross-temporal queries interactive.

### USDA — Crop Production Quarterly Summary

```sql
CREATE MATERIALIZED LAKE VIEW mv_usda_crop_quarterly
AS
SELECT
    year,
    quarter,
    state_name,
    commodity_name,
    SUM(production_value) AS total_production,
    AVG(yield_per_acre) AS avg_yield,
    SUM(acres_harvested) AS total_acres_harvested,
    SUM(acres_planted) AS total_acres_planted,
    ROUND(SUM(acres_harvested) * 1.0 / NULLIF(SUM(acres_planted), 0) * 100, 1)
        AS harvest_efficiency_pct,
    RANK() OVER (
        PARTITION BY year, quarter, commodity_name
        ORDER BY SUM(production_value) DESC
    ) AS state_rank
FROM silver_usda_crop_production
GROUP BY year, quarter, state_name, commodity_name;
```

### NOAA — Weather Station Network Status

```sql
CREATE MATERIALIZED LAKE VIEW mv_noaa_station_status
AS
SELECT
    DATE_TRUNC('day', observation_date) AS status_date,
    station_id,
    station_name,
    state,
    station_type,
    COUNT(*) AS observation_count,
    SUM(CASE WHEN quality_flag = 'PASS' THEN 1 ELSE 0 END) AS passed_observations,
    ROUND(
        SUM(CASE WHEN quality_flag = 'PASS' THEN 1 ELSE 0 END) * 100.0
        / NULLIF(COUNT(*), 0), 1
    ) AS quality_pass_rate,
    MAX(observation_date) AS last_observation,
    CASE
        WHEN MAX(observation_date) >= current_timestamp() - INTERVAL 6 HOURS THEN 'Online'
        WHEN MAX(observation_date) >= current_timestamp() - INTERVAL 1 DAY THEN 'Delayed'
        ELSE 'Offline'
    END AS station_status
FROM silver_noaa_observations
WHERE observation_date >= date_sub(current_date(), 90)
GROUP BY
    DATE_TRUNC('day', observation_date),
    station_id, station_name, state, station_type;
```

### EPA — Compliance Scores by Facility

```sql
CREATE MATERIALIZED LAKE VIEW mv_epa_facility_compliance
AS
SELECT
    reporting_year,
    facility_id,
    facility_name,
    state,
    industry_sector,
    SUM(total_release_lbs) AS total_releases_lbs,
    COUNT(DISTINCT chemical_name) AS unique_chemicals,
    SUM(CASE WHEN release_medium = 'Air' THEN total_release_lbs ELSE 0 END)
        AS air_releases,
    SUM(CASE WHEN release_medium = 'Water' THEN total_release_lbs ELSE 0 END)
        AS water_releases,
    SUM(CASE WHEN release_medium = 'Land' THEN total_release_lbs ELSE 0 END)
        AS land_releases,
    CASE
        WHEN SUM(total_release_lbs) <= 1000 THEN 'Low Risk'
        WHEN SUM(total_release_lbs) <= 50000 THEN 'Moderate Risk'
        ELSE 'High Risk'
    END AS risk_category,
    LAG(SUM(total_release_lbs)) OVER (
        PARTITION BY facility_id ORDER BY reporting_year
    ) AS prev_year_releases
FROM silver_epa_tri_releases
GROUP BY reporting_year, facility_id, facility_name, state, industry_sector;
```

### Cross-Agency Reporting View

```sql
-- Unified view for executive cross-agency dashboards
CREATE MATERIALIZED LAKE VIEW mv_cross_agency_summary
AS
SELECT reporting_period, agency, metric_name, metric_value, unit
FROM (
    SELECT year AS reporting_period, 'USDA' AS agency,
           'Total Crop Production' AS metric_name,
           SUM(production_value) AS metric_value, 'units' AS unit
    FROM gold_usda_crop_summary GROUP BY year
    UNION ALL
    SELECT reporting_year, 'EPA',
           'Total Toxic Releases',
           SUM(total_release_lbs), 'lbs'
    FROM gold_epa_release_summary GROUP BY reporting_year
    UNION ALL
    SELECT year, 'NOAA',
           'Severe Weather Events',
           COUNT(*), 'events'
    FROM gold_noaa_storm_summary WHERE severity >= 3 GROUP BY year
    UNION ALL
    SELECT fiscal_year, 'SBA',
           'Total Loan Approvals',
           SUM(approved_amount), 'USD'
    FROM gold_sba_loan_summary GROUP BY fiscal_year
    UNION ALL
    SELECT fiscal_year, 'DOI',
           'Managed Acreage',
           SUM(total_acres), 'acres'
    FROM gold_doi_land_summary GROUP BY fiscal_year
) combined;
```

---

## 🔌 Direct Lake Integration

Materialized views integrate seamlessly with Power BI's Direct Lake connectivity mode, delivering the best of both worlds: pre-computed performance with live connection simplicity.

### How It Works

```mermaid
flowchart LR
    subgraph Lakehouse["💾 Lakehouse"]
        SRC["Source Tables<br/>(500M+ rows)"]
        MV["Materialized View<br/>(Pre-Aggregated)"]
    end

    subgraph DirectLake["🔗 Direct Lake"]
        SM["Semantic Model<br/>(Points to MV)"]
        COL["Columnar Cache<br/>(In-Memory)"]
    end

    subgraph PowerBI["📊 Power BI"]
        RPT["Report Visuals"]
        DAX["DAX Queries"]
    end

    SRC --> |"Refresh"| MV
    MV --> |"Direct Lake"| SM
    SM --> COL
    COL --> RPT
    DAX --> COL

    style Lakehouse fill:#2471A3,stroke:#1A5276,color:#fff
    style DirectLake fill:#6C3483,stroke:#4A235A,color:#fff
    style PowerBI fill:#E67E22,stroke:#CA6F1E,color:#fff
```

### Configuration Steps

1. **Create the materialized lake view** with Spark SQL in the lakehouse (see [Creating Views](#creating-materialized-views))
2. **Open the semantic model** in Power BI Desktop or the Fabric web experience
3. **Add the materialized view** as a table source — it appears alongside regular Lakehouse tables in the model view
4. **Build measures** on top of the materialized view columns, which are already pre-aggregated
5. **Publish** the semantic model — Direct Lake reads from the materialized Delta files

### Performance Impact on Semantic Models

No measured numbers are claimed. A semantic model that points at a small, pre-aggregated materialized lake view reads fewer Delta files than one that points at the detail table, but validate the effect with your own measurements and see [Direct Lake](direct-lake.md) for the guardrails per mode.

### Semantic Model Best Practices with MVs

| Practice | Description |
|----------|-------------|
| **Use MVs for fact tables** | Point Direct Lake at materialized views for large fact tables; keep dimension tables as direct references |
| **Match granularity** | Ensure the MV granularity matches your report's lowest drill level |
| **Separate MVs per report** | Create purpose-built MVs rather than one monolithic view |
| **Monitor framing** | Check Direct Lake framing events in Capacity Metrics to ensure MV-backed tables stay in-memory |

---

## ⚠️ Limitations

### Stage and Feature Limitations

| Limitation | Details |
|-----------|---------|
| **PySpark authoring** | **Public preview**; always full refresh; supports data quality constraints, table properties and scheduled refresh |
| **Refresh hints for deletes and updates** | **Public preview**; uniqueness is not validated |
| **Notebook utilities** | **Public preview**; Spark 4.1 only |
| **Incremental refresh** | Needs CDF on all sources and a supported SQL definition; non-Delta sources always refresh fully |
| **Refresh activity** | Refreshes all views in the lakehouse; no service principal or workspace identity support |
| **Capacity and object limits** | The earlier F64 minimum, 50-views-per-lakehouse and 10-billion-row limits were not found in official articles and were removed; check the current limits article before relying on any |

### Operational Limitations

| Limitation | Workaround |
|-----------|-----------|
| **Schema changes** | A source schema change between refreshes forces a full refresh |
| **Refresh failures** | Review run history in the lakehouse **Recent runs**, **Analytics** and **Insights** tabs; do not alter the `_mlv_system` schema |
| **No Real-Time** | Materialized views are batch-oriented; for sub-second freshness, use Eventhouse with KQL |
| **CU Consumption** | Each refresh consumes Fabric Capacity Units; schedule refreshes during off-peak hours |

### Refresh Cost Considerations

> ⚠️ **Important**: Materialized view refreshes consume Fabric Capacity Units (CUs). Over-aggressive refresh schedules on large views can consume significant capacity. Use the Capacity Metrics app to monitor CU usage and adjust refresh frequency accordingly.

```
Recommended Refresh Cadence by Use Case:
────────────────────────────────────────
Executive Dashboard (daily KPIs)    → Daily at 5:00 AM
Floor Manager Dashboard (hourly)    → Every 1 hour during business hours
Compliance Summary                  → Every 4 hours
Federal Quarterly Reports           → Weekly (with on-demand for month-end)
Ad-Hoc Analytics                    → On-demand only
```

---

## 📚 References

| Resource | URL |
|----------|-----|
| Microsoft Fabric Lakehouse Overview | https://learn.microsoft.com/fabric/data-engineering/lakehouse-overview |
| Delta Lake Table Optimization | https://learn.microsoft.com/fabric/data-engineering/delta-optimization-and-v-order |
| Direct Lake Mode | https://learn.microsoft.com/fabric/fundamentals/direct-lake-overview |
| Fabric Capacity Metrics | https://learn.microsoft.com/fabric/enterprise/metrics-app |
| SQL Analytics Endpoint | https://learn.microsoft.com/fabric/data-engineering/lakehouse-sql-analytics-endpoint |
| Data Pipeline Orchestration | https://learn.microsoft.com/fabric/data-factory/data-factory-overview |

---

## 🔗 Related Documents

- [Real-Time Intelligence](real-time-intelligence.md) — For sub-second freshness requirements, use Eventhouse + KQL
- [Fabric IQ](fabric-iq.md) — Materialized views improve Fabric IQ query confidence and speed
- [AI Copilot Configuration](ai-copilot-configuration.md) — Copilot leverages materialized views for faster responses
- [Data Mesh Enterprise Patterns](data-mesh-enterprise-patterns.md) — Cross-domain materialized views in mesh architectures
- [Architecture](../architecture.md) — System architecture overview

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Data Engineering, BI Team, Performance
> - **Classification**: Internal
> - **Next Review**: 2026-06-13
