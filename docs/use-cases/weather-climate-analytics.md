---
hero: assets/heroes/energy-utilities.svg
hero_alt: Weather + NOAA climate analytics
type: feature
---
# Weather and Climate Analytics

> Leveraging Microsoft Fabric to analyze severe weather patterns, detect climate anomalies, and correlate meteorological events with cross-domain impacts using NOAA public observation and forecast data.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy weather-climate-analytics
    python -m scripts.demo_deploy validate weather-climate-analytics
    python -m scripts.demo_deploy local-run weather-climate-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Weather and Climate Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_noaa_weather_summary`, `gold_noaa_storm_impact`, `gold_noaa_climate_trends`, `gold_noaa_severe_weather_risk`, a report, and a published Data Agent. The report has four pages: Overview, Why, Climate and Worklist.

---

## Executive Summary

The National Oceanic and Atmospheric Administration (NOAA) operates the most comprehensive weather and climate observation network in the world, collecting billions of data points daily from 10,000+ surface stations, 900+ upper-air stations, 160 coastal tide gauges, and hundreds of ocean buoys. The Storm Events Database alone documents over 1.5 million severe weather events since 1950, including property damage estimates, fatalities, and narrative descriptions that are invaluable for pattern recognition and predictive modeling.

Despite this wealth of data, most analysis remains siloed: storm events in one system, climate normals in another, marine observations in a third. Microsoft Fabric unifies these streams through a medallion architecture with Real-Time Intelligence for live weather ingestion, PySpark for historical pattern analysis, and Direct Lake Power BI dashboards for emergency management and policy decision-making. This use case demonstrates how the Supercharge Microsoft Fabric POC applies streaming analytics, Delta Lake time-series optimization, and KQL real-time queries to publicly available NOAA weather and climate data.

- **Storm severity analysis** classifying 1.5M+ events by type, magnitude, economic damage, and fatality impact across 70+ years of records
- **Seasonal pattern detection** using rolling window statistics to identify shifting storm season boundaries and intensifying weather cycles
- **Climate anomaly monitoring** computing departure-from-normal metrics for temperature, precipitation, and sea level against 30-year climate normals
- **Coastal and marine observation** integrating tide gauge and buoy data for sea level trend analysis and coastal hazard early warning

> **Scope note — shipped vs. proposed.** This POC repository ships a working Bronze/Silver/Gold pipeline for three NOAA domains — weather observations, storm events, and station climate summaries — as `notebooks/bronze/14_bronze_noaa.py`, `notebooks/silver/14_silver_noaa.py`, and `notebooks/gold/14_gold_noaa_analytics.py`, backed by JSON Schema contracts in `data_generation/schemas/federal/` and Great Expectations suites in `validation/great_expectations/expectations/`. Tide-gauge (CO-OPS) and buoy (NDBC) ingestion is **schema-defined but not yet pipeline-implemented**: a data contract (`noaa_tide_data_suite.json`) and a downloader (`download_tide_data` in `data_generation/open_data/noaa_download.py`) exist, but there is no corresponding Bronze/Silver/Gold notebook. Sections below that describe seasonal-boundary detection, climate-anomaly-to-normals joins, sea-level trending, and coastal hazard scoring are **proposed methodology** illustrating how the shipped medallion pattern extends to those questions — they are written as worked conceptual procedures, not as descriptions of code currently in this repository. Each such section is labeled accordingly so readers can tell what they can run today from what they would need to build.

---

## Data Sources

### Primary Sources

| Source | Agency | URL | Data Available |
|--------|--------|-----|----------------|
| Weather API (Forecasts) | NOAA/NWS | https://api.weather.gov | Real-time forecasts, alerts, station observations |
| Storm Events Database | NOAA/NCEI | https://www.ncdc.noaa.gov/stormevents/ | 1.5M+ events: type, magnitude, damage, fatalities, narratives |
| Climate Data Online (CDO) | NOAA/NCEI | https://www.ncei.noaa.gov/cdo-web/ | Historical station data: temp, precip, snow, wind |
| Tides and Currents | NOAA/CO-OPS | https://tidesandcurrents.noaa.gov/api/ | Tide predictions, water levels, sea level trends |
| NDBC Buoy Data | NOAA/NDBC | https://www.ndbc.noaa.gov/data/ | Ocean buoy observations: waves, wind, temperature, pressure |

### Supporting Sources

| Source | Agency | URL | Use In Analytics |
|--------|--------|-----|------------------|
| U.S. Climate Normals | NOAA/NCEI | https://www.ncei.noaa.gov/products/land-based-station/us-climate-normals | 30-year baseline for anomaly detection |
| GHCN-Daily | NOAA/NCEI | https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily | Global daily observations for trend analysis |
| NEXRAD Radar | NOAA/NWS | https://www.ncdc.noaa.gov/nexradinv/ | Radar imagery archive for storm tracking |
| International Best Track (IBTrACS) | NOAA/NCEI | https://www.ncei.noaa.gov/products/international-best-track-archive | Global tropical cyclone track data |
| FEMA Disaster Declarations | FEMA | https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries | Federal disaster declarations for damage correlation |
| SHELDUS | CEMHS | https://cemhs.asu.edu/sheldus | County-level hazard loss data |

---

## Storm Severity Analysis

### Background

The NOAA Storm Events Database is the official record of significant weather events in the United States, maintained by the National Centers for Environmental Information (NCEI). Each record includes event type (tornado, hail, flash flood, hurricane, etc.), begin/end dates and locations, magnitude measures (EF scale for tornadoes, hail diameter, wind speed), property and crop damage estimates, and direct/indirect fatalities. The database extends from January 1950 for tornado records, with comprehensive multi-event coverage beginning in 1996.

Analyzing 70+ years of storm events reveals shifting severity distributions, geographic migration of storm corridors, and escalating damage costs that inform both emergency management resource allocation and insurance risk modeling.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Storm Severity Analysis
# MAGIC Bronze-to-Silver transformation with severity classification and damage normalization

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Load Bronze storm events
df_storms = spark.read.format("delta").load(
    "abfss://lh_bronze@onelake.dfs.fabric.microsoft.com/Tables/bronze_noaa_storm_events"
)

# --- Normalize Damage Values ---
# NOAA encodes damage as "25K", "1.5M", "500" etc.
def parse_damage_udf(value):
    """Convert NOAA damage notation to numeric."""
    if value is None or value == "":
        return 0.0
    value = str(value).strip().upper()
    multipliers = {"K": 1_000, "M": 1_000_000, "B": 1_000_000_000}
    for suffix, mult in multipliers.items():
        if value.endswith(suffix):
            return float(value[:-1]) * mult
    try:
        return float(value)
    except ValueError:
        return 0.0

parse_damage = F.udf(parse_damage_udf, "double")

df_normalized = df_storms.withColumn(
    "property_damage_amt", parse_damage(F.col("damage_property"))
).withColumn(
    "crop_damage_amt", parse_damage(F.col("damage_crops"))
).withColumn(
    "total_damage_amt",
    F.col("property_damage_amt") + F.col("crop_damage_amt")
).withColumn(
    "total_casualties",
    F.col("deaths_direct") + F.col("deaths_indirect")
    + F.col("injuries_direct") + F.col("injuries_indirect")
)

# --- Severity Classification ---
df_classified = df_normalized.withColumn(
    "severity_tier",
    F.when(
        (F.col("total_damage_amt") > 10_000_000) | (F.col("total_casualties") > 10),
        "CATASTROPHIC"
    ).when(
        (F.col("total_damage_amt") > 1_000_000) | (F.col("total_casualties") > 3),
        "SEVERE"
    ).when(
        (F.col("total_damage_amt") > 100_000) | (F.col("total_casualties") > 0),
        "SIGNIFICANT"
    ).otherwise("MINOR")
)

# --- Decadal Trend Analysis ---
df_trends = df_classified.withColumn(
    "event_year", F.year("begin_date")
).withColumn(
    "decade",
    (F.floor(F.col("event_year") / 10) * 10).cast("int")
)

decade_summary = df_trends.groupBy("decade", "event_type").agg(
    F.count("*").alias("event_count"),
    F.sum("total_damage_amt").alias("total_damage"),
    F.sum("deaths_direct").alias("total_fatalities"),
    F.avg("total_damage_amt").alias("avg_damage_per_event")
).orderBy("decade", F.desc("event_count"))

# Write to Silver
df_classified.write.format("delta").mode("overwrite").option(
    "overwriteSchema", "true"
).save("abfss://lh_silver@onelake.dfs.fabric.microsoft.com/Tables/example_noaa_storm_classified")

decade_summary.write.format("delta").mode("overwrite").save(
    "abfss://lh_gold@onelake.dfs.fabric.microsoft.com/Tables/example_noaa_storm_decadal_trends"
)

print(f"Storm events classified: {df_classified.count():,}")
print(f"CATASTROPHIC events: {df_classified.filter(F.col('severity_tier') == 'CATASTROPHIC').count():,}")
```

---

## Seasonal Pattern Detection

### Background

Severe weather in the United States follows well-established seasonal patterns: tornado season peaks from April through June in Tornado Alley, hurricane season runs June through November, and winter storms concentrate from December through March. However, climate research indicates these patterns are shifting — tornado activity is migrating eastward from the Great Plains, hurricane rapid intensification is becoming more frequent, and winter storm tracks are changing with the weakening polar vortex. Detecting these shifts in historical data is critical for updating emergency preparedness models and infrastructure resilience planning.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Seasonal Pattern Detection
# MAGIC Rolling window statistics to identify storm season boundary shifts

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Load Silver classified storms
df_storms = spark.read.format("delta").load(
    "abfss://lh_silver@onelake.dfs.fabric.microsoft.com/Tables/example_noaa_storm_classified"
)

# --- Monthly Event Distribution by Decade ---
df_monthly = df_storms.withColumn(
    "event_year", F.year("begin_date")
).withColumn(
    "event_month", F.month("begin_date")
).withColumn(
    "decade",
    (F.floor(F.col("event_year") / 10) * 10).cast("int")
)

# Focus on key severe weather types
severe_types = ["Tornado", "Hail", "Thunderstorm Wind", "Hurricane", "Flash Flood"]

df_seasonal = df_monthly.filter(
    F.col("event_type").isin(severe_types)
).groupBy("decade", "event_type", "event_month").agg(
    F.count("*").alias("event_count"),
    F.sum("total_damage_amt").alias("total_damage"),
    F.avg("total_damage_amt").alias("avg_damage")
)

# --- Season Boundary Detection ---
# Calculate the month containing the 10th and 90th percentile of events per type/decade
type_decade_window = Window.partitionBy("decade", "event_type").orderBy("event_month")

df_cumulative = df_seasonal.withColumn(
    "cumulative_events",
    F.sum("event_count").over(type_decade_window)
)

total_by_type_decade = df_seasonal.groupBy("decade", "event_type").agg(
    F.sum("event_count").alias("total_events")
)

df_percentile = df_cumulative.join(
    total_by_type_decade, ["decade", "event_type"]
).withColumn(
    "cumulative_pct",
    F.col("cumulative_events") / F.col("total_events")
)

# Season start = first month crossing 10% cumulative, end = first crossing 90%
season_start = df_percentile.filter(
    F.col("cumulative_pct") >= 0.10
).groupBy("decade", "event_type").agg(
    F.min("event_month").alias("season_start_month")
)

season_end = df_percentile.filter(
    F.col("cumulative_pct") >= 0.90
).groupBy("decade", "event_type").agg(
    F.min("event_month").alias("season_end_month")
)

df_season_bounds = season_start.join(
    season_end, ["decade", "event_type"]
).withColumn(
    "season_length_months",
    F.col("season_end_month") - F.col("season_start_month") + 1
).orderBy("event_type", "decade")

# Write Gold
df_season_bounds.write.format("delta").mode("overwrite").save(
    "abfss://lh_gold@onelake.dfs.fabric.microsoft.com/Tables/example_noaa_season_boundaries"
)

print("Season boundary shifts by decade:")
df_season_bounds.show(30, truncate=False)
```

---

## Climate Anomaly Monitoring

### Background

NOAA publishes 30-year U.S. Climate Normals — baseline averages for temperature, precipitation, snowfall, and other variables computed over rolling 30-year periods (most recently 1991-2020). Comparing current observations against these normals produces anomaly values that are the foundation of climate monitoring. Sustained positive temperature anomalies, precipitation departures, and accelerating sea level rise measured at CO-OPS tide gauges are key indicators tracked by the National Climate Assessment.

The Fabric Eventhouse is ideal for this workload: streaming weather observations arrive via the weather.gov API, are compared against stored normals in real time using KQL, and anomaly alerts trigger through Fabric Activator when thresholds are exceeded.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Climate Anomaly Monitoring
# MAGIC Computing departure-from-normal metrics for temperature and precipitation

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Load observations and normals
df_obs = spark.read.format("delta").load(
    "abfss://lh_silver@onelake.dfs.fabric.microsoft.com/Tables/example_noaa_daily_observations"
)
df_normals = spark.read.format("delta").load(
    "abfss://lh_silver@onelake.dfs.fabric.microsoft.com/Tables/example_noaa_climate_normals"
)

# --- Temperature Anomaly ---
# Join daily observations with monthly normals by station and month
df_temp = df_obs.withColumn(
    "obs_month", F.month("observation_date")
).withColumn(
    "obs_year", F.year("observation_date")
)

df_anomaly = df_temp.join(
    df_normals,
    on=[
        df_temp.station_id == df_normals.station_id,
        df_temp.obs_month == df_normals.month
    ],
    how="inner"
).select(
    df_temp.station_id,
    df_temp.station_name,
    df_temp.state,
    df_temp.obs_year,
    df_temp.obs_month,
    df_temp.avg_temp_f,
    df_normals.normal_avg_temp_f,
    df_temp.total_precip_in,
    df_normals.normal_precip_in
)

# Compute departures
df_departures = df_anomaly.withColumn(
    "temp_anomaly_f",
    F.round(F.col("avg_temp_f") - F.col("normal_avg_temp_f"), 2)
).withColumn(
    "precip_anomaly_in",
    F.round(F.col("total_precip_in") - F.col("normal_precip_in"), 2)
).withColumn(
    "precip_pct_normal",
    F.round(F.col("total_precip_in") / F.col("normal_precip_in") * 100, 1)
)

# --- Annual State-Level Anomaly Summary ---
state_annual = df_departures.groupBy("state", "obs_year").agg(
    F.avg("temp_anomaly_f").alias("avg_temp_anomaly"),
    F.avg("precip_anomaly_in").alias("avg_precip_anomaly"),
    F.count("*").alias("observation_count"),
    F.sum(F.when(F.col("temp_anomaly_f") > 3.0, 1).otherwise(0)).alias("extreme_warm_months"),
    F.sum(F.when(F.col("temp_anomaly_f") < -3.0, 1).otherwise(0)).alias("extreme_cold_months")
).withColumn(
    "warming_trend",
    F.when(F.col("avg_temp_anomaly") > 2.0, "SIGNIFICANT_WARMING")
    .when(F.col("avg_temp_anomaly") > 0.5, "MODERATE_WARMING")
    .when(F.col("avg_temp_anomaly") < -0.5, "COOLING")
    .otherwise("NEAR_NORMAL")
)

# --- 10-Year Rolling Trend ---
year_window = Window.partitionBy("state").orderBy("obs_year") \
    .rowsBetween(-9, 0)

state_trend = state_annual.withColumn(
    "rolling_10yr_temp_anomaly",
    F.round(F.avg("avg_temp_anomaly").over(year_window), 2)
)

# Write Gold
state_trend.write.format("delta").mode("overwrite").save(
    "abfss://lh_gold@onelake.dfs.fabric.microsoft.com/Tables/example_noaa_climate_anomaly_trends"
)

print(f"State-year anomaly records: {state_trend.count():,}")
```

---

## Implementation in Fabric

### Table Inventory

The repository ships one Bronze, one Silver and one Gold notebook for NOAA. Together they write these tables, which the demo manifest loads into the three lakehouses.

| Layer | Table | Source | Description |
|-------|-------|--------|-------------|
| Bronze | `bronze_noaa_weather` | NOAA surface observations | Raw observations in long format (one `parameter` and `value` pair per row) |
| Bronze | `bronze_noaa_storm_events` | NCEI Storm Events | Raw storm event records with damage and casualty fields |
| Bronze | `bronze_noaa_stations` | NOAA | Station reference data |
| Bronze | `bronze_noaa_climate` | GHCN-Daily | Station-level climate summaries |
| Silver | `silver_noaa_weather` | `bronze_noaa_weather` | Observations pivoted to wide station-day rows, imperial values converted to metric, with range checks on temperature, humidity and pressure |
| Silver | `silver_noaa_storm_events` | `bronze_noaa_storm_events` | Storm events with damage parsed from K/M/B suffixes, derived `duration_hours`, `total_casualties` and `total_damage` |
| Silver | `silver_noaa_climate` | `bronze_noaa_climate` | Station climate summaries with completeness scoring |
| Silver | `silver_noaa_stations` | `bronze_noaa_stations` | Deduplicated station reference data |
| Gold | `gold_noaa_weather_summary` | `silver_noaa_weather`, stations | Daily station-level temperature, precipitation, humidity and wind KPIs with extreme-event counts and a `weather_severity` |
| Gold | `gold_noaa_storm_impact` | `silver_noaa_storm_events` | Storm deaths, injuries and damage by state, year and event type, with 5-year rolling averages and deadliest and costliest event types |
| Gold | `gold_noaa_climate_trends` | `silver_noaa_weather` | Annual station-level temperature, precipitation and degree-day metrics with a `trend_direction` (WARMING, COOLING or STABLE) |
| Gold | `gold_noaa_severe_weather_risk` | storm events and weather | County-level composite `risk_score`, ranks and `risk_tier` |

Tide-gauge, buoy, climate-normals and sea-level data are not ingested by any notebook. The seasonal-boundary detection, anomaly-to-normals, sea-level trend and coastal hazard sections on this page are **suggested extensions**, as the scope note near the top explains. Their samples read and write illustrative `example_` tables.

### Notebook Sequence

1. `notebooks/bronze/14_bronze_noaa.py`: ingest weather observations, storm events, station reference data and climate data (generator parquet with a CSV fallback) into the four Bronze tables, overwriting on each run.
2. `notebooks/silver/14_silver_noaa.py`: pivot long-format observations to wide rows and convert units, validate temperature, humidity, pressure and coordinates, standardise condition codes, parse storm damage, derive duration and casualties, deduplicate stations and score data quality.
3. `notebooks/gold/14_gold_noaa_analytics.py`: four sections (weather summary, storm impact, climate trends and severe weather risk), each writing one Gold table.

---

## Power BI Visualizations

### Recommended Visuals

| Page | Visual Type | Table and columns | Purpose |
|------|-------------|-------------------|---------|
| Storm Overview | Filled Map | `gold_noaa_storm_impact`: `state`, `total_events` | Geographic density of severe weather events by state |
| Storm Overview | Stacked Area | `gold_noaa_storm_impact`: `event_year`, `event_type`, `total_events` | Event count trends by type |
| Storm Detail | Scatter Plot | `gold_noaa_storm_impact`: `total_damage_usd`, `total_casualties` | Damage against casualties by state, year and event type |
| Storm Detail | Bar chart | `gold_noaa_storm_impact`: `deadliest_event_type`, `costliest_event_type` | Which hazards dominate each state |
| Climate Trends | Line Chart | `gold_noaa_climate_trends`: `obs_year`, `annual_avg_temp`, `rolling_3yr_avg_temp` | Temperature trend with smoothing |
| Climate Trends | Small Multiples | `gold_noaa_climate_trends`: `trend_direction` by station | Warming, cooling and stable stations |
| Daily Weather | Line + column | `gold_noaa_weather_summary`: `date`, `avg_temp`, `total_precip` | Daily temperature and precipitation |
| Risk | Matrix | `gold_noaa_severe_weather_risk`: `county_name`, `risk_score`, `risk_tier` | Counties ranked by composite severe weather risk |

Season-shift heatmaps, diverging anomaly bars and sea-level maps would need the suggested-extension tables.

### DAX Measures

The first four measures are defined in the demo manifest. The rest use real columns of the Gold tables.

```dax
Avg Temperature F = AVERAGE(gold_noaa_weather_summary[avg_temp])

Total Precipitation In = SUM(gold_noaa_weather_summary[total_precip])

Storm Events = SUM(gold_noaa_storm_impact[total_events])

Total Storm Damage = SUM(gold_noaa_storm_impact[total_damage_usd])
```

```dax
// Casualty Count: deaths plus injuries across the storm impact table
Storm Casualties = SUM(gold_noaa_storm_impact[total_casualties])

// Average damage per storm event, recomputed from totals so it is correct at any grain
Avg Damage per Event =
DIVIDE(
    SUM(gold_noaa_storm_impact[total_damage_usd]),
    SUM(gold_noaa_storm_impact[total_events]),
    BLANK()
)

// Warming Station Share: stations whose 3-year average rose by more than 0.5 degrees
Warming Station Share =
DIVIDE(
    CALCULATE(
        DISTINCTCOUNT(gold_noaa_climate_trends[station_id]),
        gold_noaa_climate_trends[trend_direction] = "WARMING"
    ),
    DISTINCTCOUNT(gold_noaa_climate_trends[station_id]),
    0
)

// Critical-risk counties
Critical Risk Counties =
CALCULATE(
    DISTINCTCOUNT(gold_noaa_severe_weather_risk[county_fips]),
    gold_noaa_severe_weather_risk[risk_tier] = "CRITICAL"
)
```

---

## Cross-Domain Analysis

### Hypothesis 1: NOAA Severe Weather x DOT/FAA Aviation Disruption

**Hypothesis:** Counties with increasing tornado and thunderstorm frequency (NOAA Storm Events) correlate with rising flight cancellation and delay rates at nearby airports, enabling predictive scheduling models.

```sql
-- Weather impact on aviation operations
SELECT
    n.state,
    n.event_type,
    n.event_year,
    n.event_count AS severe_weather_events,
    f.total_delays,
    f.total_cancellations,
    f.avg_delay_minutes,
    CORR(n.event_count, f.total_cancellations)
        OVER (PARTITION BY n.state) AS weather_cancellation_correlation
FROM example_noaa_storm_decadal_trends n
JOIN gold_dot_airport_metrics f
    ON n.state = f.state
    AND n.event_year = f.year
WHERE n.event_type IN ('Tornado', 'Thunderstorm Wind', 'Hail', 'Hurricane')
ORDER BY weather_cancellation_correlation DESC
```

### Hypothesis 2: NOAA Climate Anomaly x USDA Crop Yield Impact

**Hypothesis:** States with sustained temperature anomalies exceeding +2F and precipitation departures below 75% of normal show statistically significant crop yield reductions in the following growing season, validating climate-agricultural linkage models.

```python
# Cross-domain: Climate anomaly impact on crop production
df_climate = spark.read.format("delta").load(
    "abfss://lh_gold@onelake.dfs.fabric.microsoft.com/Tables/example_noaa_climate_anomaly_trends"
)
df_crops = spark.read.format("delta").load(
    "abfss://lh_gold@onelake.dfs.fabric.microsoft.com/Tables/example_usda_crop_production"
)

# Join climate anomalies with crop yields (lagged 1 year for growing season impact)
df_impact = df_climate.join(
    df_crops,
    on=[
        df_climate.state == df_crops.state_alpha,
        df_climate.obs_year == df_crops.year - 1  # Prior year climate affects next harvest
    ],
    how="inner"
).select(
    df_climate.state,
    df_climate.obs_year.alias("climate_year"),
    "avg_temp_anomaly",
    "avg_precip_anomaly",
    "warming_trend",
    "commodity_desc",
    "yield_per_acre",
    "production_value"
)

# Identify climate-stressed crop outcomes
df_stressed = df_impact.filter(
    (F.col("avg_temp_anomaly") > 2.0) | (F.col("avg_precip_anomaly") < -1.5)
).withColumn(
    "climate_stress_type",
    F.when(
        (F.col("avg_temp_anomaly") > 2.0) & (F.col("avg_precip_anomaly") < -1.5),
        "HOT_DRY"
    ).when(F.col("avg_temp_anomaly") > 2.0, "HOT")
    .otherwise("DRY")
)

df_stressed.groupBy("climate_stress_type", "commodity_desc").agg(
    F.avg("yield_per_acre").alias("avg_stressed_yield"),
    F.count("*").alias("sample_size")
).orderBy("commodity_desc", "climate_stress_type").show(30)
```

### Hypothesis 3: NOAA Coastal Storm Surge x DOI Coastal Land Management

**Hypothesis:** DOI-managed coastal lands (national wildlife refuges, national seashores) experiencing accelerating sea level rise (>3mm/year at nearby tide gauges) and increasing storm surge frequency face compounding habitat loss that should prioritize managed retreat strategies.

```sql
-- Coastal risk: Sea level trends at DOI-managed coastal sites
SELECT
    t.station_name,
    t.state,
    t.sea_level_trend_mm_yr,
    t.trend_confidence_interval,
    s.storm_surge_events_last_decade,
    s.max_surge_ft,
    d.site_name AS doi_managed_site,
    d.site_type,
    d.acreage,
    CASE
        WHEN t.sea_level_trend_mm_yr > 5.0 AND s.storm_surge_events_last_decade > 10
        THEN 'CRITICAL_RISK'
        WHEN t.sea_level_trend_mm_yr > 3.0 OR s.storm_surge_events_last_decade > 5
        THEN 'ELEVATED_RISK'
        ELSE 'MONITOR'
    END AS coastal_risk_tier
FROM example_noaa_sea_level_trends t
JOIN example_noaa_storm_surge_summary s
    ON t.state = s.state
JOIN example_doi_managed_lands d
    ON t.state = d.state
    AND d.site_type IN ('National Wildlife Refuge', 'National Seashore')
ORDER BY t.sea_level_trend_mm_yr DESC
```

---

## Methodology and Release Acceptance

### Distinguish Observations, Forecasts, and Warnings

Define the analytical product before combining NOAA records. Historical observations describe measurements, forecasts describe expectations issued at a particular time, and warnings communicate an agency's assessment requiring attention. These records have different clocks and responsibilities. Revised historical observations support retrospective research, but they do not reconstruct exactly what an operator knew during an emergency. Keep the three products separately identifiable throughout ingestion, transformation, and reporting. This demonstration is not an official warning service or a substitute for emergency management procedures.

Start with a specific decision and geography. A county planner might examine which months contain the largest share of documented flash floods. A utility scheduler might compare tomorrow's forecast temperature with the value eventually observed at selected stations. Write down the action supported, acceptable source age, owner of interpretation, and minimum evidence required. A historical dashboard should not become an operational dependency merely because it refreshes frequently. Alert delivery, outage handling, and after-hours ownership require their own acceptance process and named operators.

The earlier snippets are unvalidated design sketches rather than deployment instructions. Their storage addresses require real workspace and item identifiers, their proposed tables require implementation, and their analytical shortcuts require the controls below. Interpreting missing damage as zero, comparing incomplete decades, averaging unweighted station anomalies, joining coastal sites only by state, and imposing a universal one-year crop lag are not suitable production defaults. Use these procedures to establish testable contracts before adapting an example to a deployed notebook. Do not treat successful execution as analytical approval.

### Acquisition Contracts and Observation Identity

For every extraction, retain request parameters, acquisition time, source publication or revision time when available, checksum, record count, schema version, and reporting period. Keep credentials outside manifests. Record pagination and extraction completeness so an interrupted download cannot be mistaken for a complete quiet-weather interval. When a provider revises past records, preserve both the acquired version and the rule selecting the current accepted interpretation. Reprocessing a source release should reproduce the same analytical records without doubling events or losing the acquisition audit trail.

Define keys from the source's documented grain. A station observation commonly needs station, variable, observation time, and relevant method or product identifiers; station and calendar date alone are insufficient for hourly records. Storm event identifiers and episode identifiers represent different groupings. An episode may contain multiple event records, and those records may have dependent location or fatality records. Document each relationship before joining. Preserve unmatched records for review instead of dropping them through an inner join and reporting a deceptively clean result.

Keep observation time, forecast issue time, valid time, ingestion time, and publication vintage distinct. Store normalized timestamps together with the original representation and its documented zone. Daily climate summaries may follow source observation conventions rather than midnight-to-midnight UTC. Do not silently reassign those summaries to a different date. Include daylight-saving transitions, ambiguous local times, and year boundaries in fixtures, especially when combining daily totals with hourly forecasts or reporting months. Record any unavoidable temporal approximation in the resulting data product.

Publish acquisition coverage separately from observations. Identify expected intervals, returned intervals, rejected records, source outages, and periods intentionally excluded. A row with no storm reports is not automatically a verified zero-event period. An absent measurement does not prove an instrument observed calm conditions. Analysts need to see whether a gap means no recorded event, unavailable source data, failed acquisition, or a quality exclusion. These distinctions must survive aggregation into dashboard coverage indicators instead of being collapsed into a single empty cell.

### Damage, Casualties, and Historical Comparisons

Parse damage values with explicit dispositions: valid amount, reported zero, missing, and invalid encoding. A malformed suffix must produce a reviewable exception rather than zero, and blanks must remain unknown unless source documentation explicitly defines them otherwise. Test ordinary numeric strings, supported multipliers, whitespace, decimals, unexpected characters, and overflow. Preserve the original field beside the parsed amount. For currency comparisons, record whether values are nominal or adjusted and identify the deflator, reference year, and method used. Reject incompatible currencies rather than adding them.

An illustrative fixture can contain property damage of 25K, crop damage of 1.5M, and another event with missing damage. The first event's known combined damage is 1,525,000 in source currency units. The missing event contributes neither a fabricated zero nor an invented estimate. Publish known damage total, number of events with complete damage information, and total event count together. If one component is missing, label a sum of known components as partial rather than presenting it as complete total loss.

Keep deaths and injuries separate from financial loss, and retain direct and indirect classifications where supplied. Summing casualties can be useful for a clearly named workload measure, but it is not a universally accepted severity standard. The example tiers above are project-defined screening rules, not NOAA classifications. Document thresholds, boundary behavior, missing-input handling, and intended action. Unknown financial loss should not automatically produce a reassuring minor classification because numerical inputs became zero. Show the evidence supporting each assigned tier to the reviewer.

Historical comparisons require a coverage design. Changes in event reporting, detection technology, population, built assets, and valuation affect observed counts and losses. Compare like categories over periods with suitable reporting coverage, show complete years separately from partial years, and preserve fixed geography where possible. Increased documented storms do not alone establish increased meteorological frequency. Increased nominal damage does not alone establish increased physical intensity. Explain these alternatives beside trend charts rather than hiding them in a footnote, and retain the comparable-period selection as configuration.

### Seasonal Boundaries and Complete Calendars

Build a complete calendar for each geography and event category before calculating seasonal distributions. Mark unavailable periods as unavailable; insert zero counts only when the reporting contract supports interpreting absence as zero. A cumulative distribution over returned rows can otherwise hide missing months. Publish usable years and events behind each estimate. Do not compare a complete historical decade with a recent decade containing only a few years without explicitly changing the comparison design. Annualized counts still require comparable reporting coverage and event definitions.

Define the season's year origin. Calendar months work for some event types but split winter across December and January. Choose a documented seasonal year for winter analysis and map it consistently to reporting labels. The first month crossing ten percent and the first crossing ninety percent of cumulative events describe concentration within the chosen year, not physical onset and termination. Changing the origin can substantially change those values. Report sensitivity before declaring a season has shifted, and distinguish a descriptive boundary from an operational warning threshold.

For a calendar fixture, suppose monthly counts in seasonal order are 0, 1, 1, 3, 4, 1, followed by six zeros. Ten events give cumulative shares of zero, ten, twenty, fifty, ninety, and one hundred percent. Under a first-crossing convention, the second month is the ten-percent boundary and the fifth the ninety-percent boundary. Specify equality behavior. If a month is unavailable rather than zero, reject or explicitly qualify the estimate. This fixture also checks that empty but covered months survive the calendar join.

Quantify uncertainty using a method appropriate to the sampling structure. Resampling whole years or storm episodes can preserve dependence better than pretending every record is independent. Compare alternative thresholds and report event counts alongside intervals. A one-month difference with broad uncertainty is weaker evidence than a stable shift repeated across comparable periods. Sparse regions may need larger geographic or temporal groups, but aggregation must be transparent rather than selected after inspecting which choice produces the strongest signal. Keep exploratory and confirmatory analyses distinguishable.

### Climate Normals and Anomaly Aggregation

Treat a climate normal as a versioned reference product. Match station or approved spatial unit, variable, units, calendar period, and baseline period before calculating departure. A thirty-year normal is not interchangeable with the average of observations that happened to load successfully. Preserve the normal's identifier and completeness rules alongside anomalies. If the baseline changes, publish a new method version and explain whether history was recomputed. Otherwise a reporting discontinuity can masquerade as physical change and confuse users comparing successive dashboard exports.

Distinguish absolute departure from percentage of normal. If illustrative monthly precipitation is 60 millimeters and its matched normal is 80 millimeters, departure is minus 20 millimeters and percentage of normal is 75 percent. These are different measures with different units. A zero or unavailable normal requires an undefined ratio; do not replace it with zero percent. For temperature, specify Celsius or Fahrenheit differences, and avoid confusing absolute temperatures with temperature differences during conversion. Include both kinds of conversions in implementation tests.

Apply source scaling and quality flags before aggregation. A numeric field stored in tenths of a degree is not already degrees, and a sentinel for missing precipitation is not physically negative rainfall. Require a minimum valid-observation policy for the selected product. Report completeness separately from anomaly. A monthly average calculated from two unusually hot days is not comparable with a full month merely because both have the same column name. Retain exclusion reasons so analysts can distinguish missing instruments from rejected measurements.

Spatial aggregation needs defensible weighting. An unweighted station mean overrepresents dense monitoring areas and changes when stations open or close. Choose fixed stations, area weights, gridded products, or another documented design. Include station relocation, instrument changes, elevation, and urban influences in interpretation. Conduct sensitivity checks using stable station subsets. The goal is not removing inconvenient observations but distinguishing environmental signals from measurement-network changes. Show coverage and weighting on maps, especially where interpolated values could otherwise appear indistinguishable from direct measurements.

### Forecast Evaluation Without Future Information

Store every forecast issue as an immutable analytical version with valid time and lead time. A forecast retrieved after the target hour may incorporate information unavailable when the decision occurred. Backtests must select the issue available before the cutoff, not the latest forecast for that valid time. Retain the selection rule and ingestion evidence. Where historical forecast vintages were not archived, state that limitation rather than implying a hindsight comparison measures operational skill. Later corrections may improve historical truth without changing what was originally forecast.

Choose metrics for the forecast product. For continuous temperature predictions, report bias and absolute error with sample counts and coverage. For event probabilities, evaluate calibration and a proper scoring rule against a defined observed event. For threshold alerts, report false alarms, missed events, and lead time rather than accuracy alone. A rare-event predictor always saying no can have high accuracy and no operational value. Compare with a relevant baseline, such as persistence or seasonal climatology, using identical eligible records and cutoffs.

Separate training, tuning, and evaluation chronologically and by meaningful event groups. Do not place observations from one storm episode into both training and evaluation and call the estimate independent. Preserve an untouched evaluation period and report performance by season, geography, lead time, and severity group. Aggregate performance can conceal failures where response capacity is most constrained. Choose thresholds with operational owners using named costs of misses and false alarms, not only the best statistical score. Record the threshold decision before evaluating the final holdout.

### Coastal Measurements and Cross-Domain Evidence

For tide gauges, preserve station, water-level product, units, vertical datum, time zone, and quality status. Observed water level, predicted tide, and their residual are distinct measures. Align observations and predictions to the same datum and time before subtraction; a datum mismatch can create false surge. Buoy wave height is not interchangeable with coastal water level. Keep processes separate until their analytical relationship and spatial representation have been defined and reviewed. Document interpolation gaps rather than treating distant observations as simultaneous measurements.

A local sea-level trend needs an adequate record, uncertainty estimate, and interpretation of relative versus absolute change. Land motion and station history matter. A trend above three millimeters per year does not establish acceleration; acceleration requires analysis of changing rate. Neither a threshold exceedance nor a nearby gauge trend independently establishes habitat loss or a managed-retreat decision. Such decisions require site-specific ecological, elevation, infrastructure, legal, and community evidence beyond this demonstration. Reports should describe screening evidence without prescribing unsupported land-management actions.

Replace state-only coastal matching with a reviewed site-to-gauge relationship. Record distance, coastal setting, representativeness rationale, effective dates, and uncertainty. Multiple gauges per site require an aggregation rule; multiple sites per gauge must not multiply observations in regional totals. Test join cardinality and conservation of counts. A state association can support exploratory discovery, but label it as such rather than presenting it as a refuge's exposure estimate. Preserve unmatched sites so areas without representative gauges remain visible as coverage gaps.

For agriculture, align exposure with crop, growing region, planting and harvest calendar, irrigation, and outcome year. A universal prior-year lag is not justified because both tables contain a year column. For aviation, align weather with airport location and operational windows before adjusting for traffic exposure. Annual state correlations can prioritize investigation but cannot attribute individual cancellations or yield losses to storms. Predefine alternative explanations, eligible populations, and the distinction between association and causal inference. If the necessary data are unavailable, narrow the question rather than claiming attribution.

### Release Gates and Recovery Evidence

Before publication, execute fixtures for duplicate acquisition, revised events, missing damage, invalid units, incomplete months, zero normals, year-crossing seasons, forecast issue selection, and datum mismatches. Each fixture needs expected keys, counts, values, and exclusion reasons. Reconcile selected locations and periods with authoritative summaries using matching definitions and vintages. A successful notebook run proves execution finished, not analytical correctness. Record reviewer decisions for permitted exceptions and prevent silent overrides. A failed reconciliation should block the affected publication instead of merely creating an unattended log entry.

Version source manifests, baselines, quality policies, and report releases together. During failed acquisition or transformation, retain the last accepted publication with a freshness indicator rather than substituting partial data. Exercise a source outage, delayed interval, and historical correction through the publication workflow. Check historical reporting and operational alerting separately, including delivery acknowledgment and recovery ownership. Documentation checks can validate text structure and references; they cannot certify forecasting skill, emergency readiness, or a deployed warning service. Record those operating limitations alongside the release evidence.

## Fabric capability refresh (verified 2026-12-04)

This section records one Spark capability that matters to the weather and climate scenario, because NOAA station observations and storm-event records are frequently delivered as JSON. It is a proposed design: nothing here was executed in Fabric, and the status below is deliberately labelled unconfirmed where Microsoft's own pages disagree.

### Native Execution Engine JSON acceleration (public preview, unconfirmed behaviour)

**Outcome.** If JSON parsing is accelerated, the Bronze step that reads raw NOAA JSON responses and the Silver step that flattens them could run faster at the same capacity. For a pipeline that re-reads years of station observations, parse time is a visible share of the run.

**Why this is marked unconfirmed.** The release tracker lists "Native Execution Engine JSON acceleration" as a **preview** feature. Two Microsoft Learn pages say otherwise or are silent: the Native Execution Engine overview still lists, under limitations, that the engine "doesn't accelerate queries against JSON and XML", and the Runtime 2.0 article says vectorized JSON parsing is "planned for future updates". Both articles pre-date the preview announcement, so the most likely reading is that the preview supersedes them, but that has not been confirmed in the documentation. Until the pages agree, treat JSON acceleration as a preview whose behaviour you must verify yourself, and do not quote a speed-up for it. The conflict is recorded in the capability matrix rather than resolved here.

**Prerequisites.** The Native Execution Engine runs on Runtime 1.3 and Runtime 2.0. It is enabled at the environment level or per session (`spark.native.enabled`). Operators the engine cannot run fall back to the JVM, and the Fabric Spark Advisor shows fallback alerts, so a query that appears to benefit may in fact be falling back. Preview features carry no production service level; use a non-production workspace and synthetic or public-domain NOAA samples only. Related NEE capabilities such as user-defined functions and complex types are covered on the [Spark compute and drivers](../features/spark-compute-and-drivers.md) page.

**Walkthrough.** [Spark runtime, compute and performance](../tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md). The walkthrough compares two comparable runs of the same JSON read, with and without the engine, and records row counts and elapsed time instead of claiming acceleration from configuration alone.

**How to verify.**

1. Run the same JSON parse and flatten twice on identical sample data, once with `spark.native.enabled` off and once on, and confirm the output row counts and a checksum are identical.
2. Compare elapsed time over several repetitions; a difference inside run-to-run noise is not acceleration.
3. Open the Spark Advisor or the query plan and check whether the JSON scan ran natively or fell back.
4. Record the result with the runtime version, because the answer can change between runtimes.

Coverage rows: `analytics-spark-nee-json-acceleration`.

---

## Microsoft Published Resources

| Resource | URL | Relevance |
|----------|-----|-----------|
| Real-Time Intelligence in Microsoft Fabric | https://learn.microsoft.com/fabric/real-time-intelligence/overview | Streaming weather observation ingestion and KQL anomaly detection |
| Medallion Architecture in Fabric | https://learn.microsoft.com/fabric/onelake/onelake-medallion-lakehouse-architecture | Bronze/Silver/Gold pattern for weather data pipeline |
| Azure IoT Hub Reference Architecture | https://learn.microsoft.com/azure/architecture/reference-architectures/iot | Sensor data ingestion pattern applicable to weather stations |
| Stream Analytics Windowing Functions | https://learn.microsoft.com/azure/stream-analytics/stream-analytics-window-functions | Tumbling/sliding windows for seasonal pattern detection |
| Power BI Map Visualizations | https://learn.microsoft.com/power-bi/visuals/power-bi-map-tips-and-tricks | Geographic storm density and climate anomaly mapping |
| Microsoft Fabric Activator | https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-introduction | Alert triggering when anomaly thresholds are exceeded |

---

## Published References

| Reference | Source | URL |
|-----------|--------|-----|
| Storm Events Database | NOAA/NCEI | https://www.ncdc.noaa.gov/stormevents/ |
| Climate Data Online | NOAA/NCEI | https://www.ncei.noaa.gov/cdo-web/ |
| U.S. Climate Normals (1991-2020) | NOAA/NCEI | https://www.ncei.noaa.gov/products/land-based-station/us-climate-normals |
| CO-OPS Tides and Currents API | NOAA | https://tidesandcurrents.noaa.gov/api/ |
| NDBC Observation Data | NOAA | https://www.ndbc.noaa.gov/data/ |
| Weather.gov API Documentation | NWS | https://www.weather.gov/documentation/services-web-api |
| Sea Level Trends | NOAA/CO-OPS | https://tidesandcurrents.noaa.gov/trends-and-extremes/ |

---

## Related Documentation

- [Antitrust Analytics](antitrust-analytics.md) - DOJ market concentration (cross-reference with weather-driven economic disruption)
- [Federal Justice Analytics](federal-justice-analytics.md) - Federal enforcement patterns
- [Best Practices: Real-Time Intelligence](../features/real-time-intelligence.md) - Streaming architecture for weather observation ingestion
- [Best Practices: Medallion Architecture](../best-practices/medallion-architecture-deep-dive.md) - Bronze/Silver/Gold patterns for time-series weather data
- [Best Practices: Monitoring & Observability](../best-practices/monitoring-observability.md) - Alerting on climate anomaly thresholds
- [Tutorial 27: NOAA Bronze Ingestion](../tutorials/34-noaa-weather-climate/README.md) - Step-by-step NOAA data loading

---

*Last Updated: 2026-04-23*
