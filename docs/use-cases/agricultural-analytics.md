---
hero: assets/heroes/energy-utilities.svg
hero_alt: Agricultural analytics on Fabric
type: feature
---
# Agricultural Analytics

> Leveraging Microsoft Fabric to analyze crop production trends, food safety recall patterns, SNAP benefit distribution, and Census of Agriculture data using publicly available USDA datasets.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy agricultural-analytics
    python -m scripts.demo_deploy validate agricultural-analytics
    python -m scripts.demo_deploy local-run agricultural-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Agricultural Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_usda_crop_summary`, `gold_usda_state_agriculture`, `gold_usda_food_safety_dashboard`, a report, and a published Data Agent. The report has four pages: Overview, Crops, Why and Worklist.

---

## Executive Summary

The United States Department of Agriculture (USDA) collects and publishes some of the most extensive agricultural data in the world. The National Agricultural Statistics Service (NASS) conducts the Census of Agriculture every five years and produces weekly, monthly, and annual estimates for hundreds of commodities across every U.S. county. The Food Safety and Inspection Service (FSIS) tracks meat, poultry, and egg product recalls with detailed classification data. The Food and Nutrition Service (FNS) administers the Supplemental Nutrition Assistance Program (SNAP), which served over 42 million Americans in 2023, publishing state-level participation and benefit data. Together these datasets represent the most comprehensive picture of U.S. agricultural production, food safety, and nutrition assistance available to the public.

Despite this wealth of data, cross-cutting analysis remains difficult because each USDA agency maintains its own data systems, schemas, and publication schedules. Microsoft Fabric's unified analytics platform consolidates crop production statistics, food safety recalls, SNAP participation data, and Census of Agriculture trends into a single lakehouse with medallion architecture. This enables:

- **Crop production trend analysis** using NASS QuickStats API data to track yield, acreage, and production for every commodity by state and county — identifying multi-year trends and anomalies
- **Food safety recall pattern detection** analyzing FSIS recall data by reason, severity class, species, and establishment to identify systemic risks in the food supply chain
- **SNAP benefit geographic distribution** mapping participation rates and average benefits per person to identify food insecurity hotspots and correlate with agricultural production regions
- **Census of Agriculture structural analysis** tracking the long-term evolution of U.S. farm size, operator demographics, and production concentration across census years

This use case demonstrates how the Supercharge Microsoft Fabric POC's PySpark notebooks, Delta Lake storage, and Power BI visualizations apply to agricultural analytics using real, publicly available data sources.

> **Scope note: shipped versus illustrative.** The repository ships a working Bronze/Silver/Gold pipeline for two USDA domains, crop production and food safety recalls (`notebooks/bronze/12_bronze_usda.py`, `notebooks/silver/12_silver_usda.py`, `notebooks/gold/12_gold_usda_analytics.py`). The SNAP, Census of Agriculture and cross-agency (EPA, NOAA) analyses on this page are **proposed methodology**. Their PySpark and DAX samples read and write illustrative table names, usually prefixed `example_`, that no notebook creates. Treat them as sketches of how the shipped pattern extends, and check column names against the real tables listed under [Table Inventory](#table-inventory) before running anything.

---

## Data Sources

### Primary Sources

| Source | Agency | URL | Data Available |
|--------|--------|-----|----------------|
| NASS QuickStats API | USDA-NASS | https://quickstats.nass.usda.gov/api | Crop production, yield, acreage, livestock, prices — 31M+ records across all U.S. commodities |
| FSIS Recall Case Archive | USDA-FSIS | https://www.fsis.usda.gov/recalls | Meat, poultry, and egg product recalls with classification, reason, and pounds recalled |
| SNAP Data Tables | USDA-FNS | https://www.fns.usda.gov/pd/supplemental-nutrition-assistance-program-snap | Monthly state-level participation, benefits issued, average benefit per person |
| Census of Agriculture | USDA-NASS | https://www.nass.usda.gov/AgCensus | Complete census of U.S. farms every 5 years — 2022 census covers 1.9M farms |
| NASS Cropland Data Layer | USDA-NASS | https://nassgeodata.gmu.edu/CropScape | Geospatial crop-specific land cover data at 30m resolution |

### Supporting Sources

| Source | Agency | URL | Use In Analytics |
|--------|--------|-----|------------------|
| NOAA Climate Data | NOAA | https://www.ncei.noaa.gov/cdo-web | Weather and climate conditions for crop yield correlation |
| EPA Watershed Data | EPA | https://www.epa.gov/waterdata | Agricultural runoff and water quality impact analysis |
| SBA Lending Data | SBA | https://data.sba.gov/dataset/7a-504-foia | Rural small business lending patterns in agricultural regions |
| ERS Food Environment Atlas | USDA-ERS | https://www.ers.usda.gov/data-products/food-environment-atlas | County-level food access, store availability, food assistance |
| ARMS Farm Financial Data | USDA-ERS | https://www.ers.usda.gov/data-products/arms-farm-financial-and-crop-production-practices | Farm income, expenses, and production practices survey |
| FAS Global Trade Data | USDA-FAS | https://apps.fas.usda.gov/gats/default.aspx | U.S. agricultural export/import data for trade analysis |

### Why These Sources, and Why Public Data Suffices

The source list is built entirely on publicly available federal data, and that is a deliberate scoping decision rather than a constraint to work around. The questions this use case answers — where are yields declining, which establishments are repeat food-safety offenders, where is food insecurity concentrated — are all questions the federal government itself answers using exactly these datasets. NASS QuickStats is the same system USDA's own economists query; the FSIS recall archive is the same record FSIS publishes for public accountability; the FNS SNAP tables are the same figures Congress uses to appropriate the program. Building the analysis on the public record means every conclusion is reproducible by anyone with an internet connection, auditable against the agency's own publications, and free of the data-use agreements, privacy review, and access controls that proprietary or restricted farm-level data would carry.

The split between primary and supporting sources reflects a division of analytical labor. The primary sources (NASS, FSIS, FNS, Census of Agriculture) are the *subject* of the analysis — they are what the use case is about. The supporting sources (NOAA, EPA, SBA, ERS) are the *context* — they exist to answer the cross-domain "why" questions that give the primary data its explanatory power. Keeping them distinct matters for governance: the primary sources define the medallion pipeline's core tables and refresh cadence, while the supporting sources are joined on demand for specific hypotheses. A reader who wants only the crop trends can ignore the supporting sources entirely; a reader who wants the runoff correlation knows exactly which additional dataset to pull. That separation is what keeps the core pipeline lean while leaving the door open to the cross-domain analysis that is the platform's real differentiator.

---

## Crop Production Trend Analysis

### Background

The NASS QuickStats API is the primary public interface to USDA's agricultural statistics. It provides access to over 31 million records spanning crop production, livestock inventories, prices received by farmers, and land use statistics. Data is available at national, state, county, and agricultural district levels, with temporal granularity ranging from weekly crop progress reports to annual production summaries. The API uses a structured query model with parameters for commodity, data item, geographic level, and year.

Analyzing crop production trends reveals the effects of agricultural technology adoption (precision agriculture, GMO varieties, irrigation expansion), climate variability, and policy changes (crop insurance subsidies, conservation reserve programs) on U.S. food production capacity. Corn and soybean yields, for example, have increased by roughly 1.5-2% annually over the past 50 years, but year-to-year variability driven by drought and flooding remains significant.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # USDA Crop Production Trend Analysis
# MAGIC Analyze crop yield, acreage, and production trends from NASS QuickStats data.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Load NASS crop production data from bronze layer
df_crops = spark.read.format("delta").load(
    "Tables/bronze_usda_crop_production"
)

# Focus on major field crops at state level
major_crops = ["CORN", "SOYBEANS", "WHEAT", "COTTON", "RICE"]

df_crop_trends = (
    df_crops
    .filter(F.col("commodity_desc").isin(major_crops))
    .filter(F.col("agg_level_desc") == "STATE")
    .filter(F.col("statisticcat_desc") == "YIELD")
    .filter(F.col("unit_desc").contains("BU / ACRE"))
    .filter(F.col("year").between(2000, 2025))
    .withColumn("value_numeric", F.col("value").cast("double"))
    .filter(F.col("value_numeric").isNotNull())
)

# Calculate state-level yield trends with moving averages
window_3yr = Window.partitionBy("state_name", "commodity_desc").orderBy("year").rowsBetween(-2, 0)
window_trend = Window.partitionBy("state_name", "commodity_desc").orderBy("year")

df_yield_analysis = (
    df_crop_trends
    .groupBy("year", "state_name", "commodity_desc")
    .agg(F.avg("value_numeric").alias("avg_yield_bu_acre"))
    .withColumn("moving_avg_3yr", F.round(F.avg("avg_yield_bu_acre").over(window_3yr), 2))
    .withColumn("yield_yoy_change", F.round(
        F.col("avg_yield_bu_acre") - F.lag("avg_yield_bu_acre").over(window_trend), 2
    ))
    .withColumn("yield_yoy_pct", F.round(
        F.col("yield_yoy_change") / F.lag("avg_yield_bu_acre").over(window_trend) * 100, 2
    ))
)

# Identify states with declining yield trends (potential climate stress)
df_declining_yields = (
    df_yield_analysis
    .filter(F.col("year") >= 2020)
    .groupBy("state_name", "commodity_desc")
    .agg(
        F.avg("yield_yoy_pct").alias("avg_annual_yield_change_pct"),
        F.min("avg_yield_bu_acre").alias("min_yield"),
        F.max("avg_yield_bu_acre").alias("max_yield")
    )
    .filter(F.col("avg_annual_yield_change_pct") < 0)
    .orderBy("avg_annual_yield_change_pct")
)

display(df_declining_yields)

# Write to silver layer
df_yield_analysis.write.format("delta").mode("overwrite").saveAsTable(
    "lh_silver.example_usda_crop_yield_trends"
)
```

### Why Moving Averages, and Why Yield Rather Than Production

The analysis tracks *yield* (bushels per acre) rather than total production, and that choice is what makes the trend interpretable. Total production conflates two things — how much land was planted and how well each acre performed — and acreage swings with prices, policy, and prevented-planting years in ways that have nothing to do with the underlying question of agricultural productivity. Yield isolates the per-acre signal, which is where technology adoption and climate stress actually show up. A state can plant fewer acres and produce less corn while its yield per acre quietly rises; only the yield series tells you whether the *practice* of farming is improving.

The 3-year moving average exists for the same reason it does in any noisy annual series: a single year's yield is dominated by that year's weather, and weather is not the trend. Corn yield in a drought year can fall 20% below the trend line and recover fully the next; treating that dip as a decline in productivity would be a category error. The moving average separates the secular improvement (the roughly 1.5–2% annual gain from better seed, precision agriculture, and agronomy) from the interannual noise (drought, flood, heat). The declining-yield screen then looks at the *average year-over-year change since 2020* rather than any single year, which is the correct way to ask "is this state's productivity trend bending downward" — a question about the slope of the trend, not the level of any point on it. That distinction is what makes the output a credible early-warning indicator for climate stress rather than a restatement of which states had a bad harvest last year.

---

## Food Safety Recall Pattern Analysis

### Background

The USDA Food Safety and Inspection Service (FSIS) is responsible for the safety of the nation's commercial supply of meat, poultry, and processed egg products. When a product is found to be adulterated or misbranded, FSIS works with the producing establishment to initiate a recall. Recalls are classified into three severity levels: Class I (reasonable probability of serious health consequences or death), Class II (remote probability of adverse health consequences), and Class III (will not cause adverse health consequences). Common recall reasons include undeclared allergens, Listeria monocytogenes contamination, Salmonella contamination, E. coli O157:H7, and foreign material contamination.

Analyzing recall patterns over time reveals systemic weaknesses in the food production system. Undeclared allergens have become the leading cause of food recalls, surpassing pathogen contamination — reflecting both improved allergen testing capabilities and persistent labeling control failures at processing facilities.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # FSIS Food Safety Recall Pattern Detection
# MAGIC Analyze recall frequency, severity, reason, and establishment patterns.

# COMMAND ----------

from pyspark.sql import functions as F

# Load FSIS recall data
df_recalls = spark.read.format("delta").load(
    "Tables/bronze_usda_food_safety"
)

# Parse and enrich recall records
df_recalls_enriched = (
    df_recalls
    .withColumn("recall_date", F.to_date("recall_date_str", "yyyy-MM-dd"))
    .withColumn("recall_year", F.year("recall_date"))
    .withColumn("recall_month", F.month("recall_date"))
    .withColumn("pounds_recalled_num", F.col("pounds_recalled").cast("double"))
    .filter(F.col("recall_year") >= 2015)
)

# Recall trends by reason and classification
df_recall_trends = (
    df_recalls_enriched
    .groupBy("recall_year", "recall_classification", "reason_for_recall")
    .agg(
        F.count("*").alias("recall_count"),
        F.sum("pounds_recalled_num").alias("total_pounds_recalled"),
        F.countDistinct("establishment_name").alias("unique_establishments"),
        F.avg("pounds_recalled_num").alias("avg_pounds_per_recall")
    )
    .orderBy("recall_year", F.desc("recall_count"))
)

# Identify repeat offender establishments
df_repeat_establishments = (
    df_recalls_enriched
    .groupBy("establishment_name", "establishment_number", "state")
    .agg(
        F.count("*").alias("total_recalls"),
        F.sum(F.when(F.col("recall_classification") == "Class I", 1).otherwise(0)).alias("class_i_recalls"),
        F.sum("pounds_recalled_num").alias("total_pounds_recalled"),
        F.min("recall_date").alias("first_recall"),
        F.max("recall_date").alias("latest_recall"),
        F.collect_set("reason_for_recall").alias("recall_reasons")
    )
    .filter(F.col("total_recalls") >= 3)
    .orderBy(F.desc("total_recalls"))
)

# Allergen vs. pathogen recall ratio over time
df_allergen_vs_pathogen = (
    df_recalls_enriched
    .withColumn("recall_category", F.when(
        F.col("reason_for_recall").contains("allergen") | F.col("reason_for_recall").contains("undeclared"),
        "Undeclared Allergen"
    ).when(
        F.col("reason_for_recall").rlike("(?i)salmonella|listeria|e\\.\\s*coli|clostridium"),
        "Pathogen Contamination"
    ).otherwise("Other"))
    .groupBy("recall_year", "recall_category")
    .agg(F.count("*").alias("recall_count"))
)

display(df_allergen_vs_pathogen)

# Write to silver layer
df_recall_trends.write.format("delta").mode("overwrite").saveAsTable(
    "lh_silver.example_usda_fsis_recall_trends"
)
df_repeat_establishments.write.format("delta").mode("overwrite").saveAsTable(
    "lh_silver.example_usda_fsis_repeat_establishments"
)
```

### Why Repeat Offenders, and Why the Allergen/Pathogen Split

The repeat-establishment screen is the most actionable output in this section, and the threshold of three recalls is doing real work. A single recall is often bad luck — a supplier substitution, a labeling printer fault, a one-off contamination event. A second recall at the same establishment starts to look like a process problem. A third is a pattern, and a pattern is what regulators can act on: it indicates a systemic failure in that facility's hazard controls rather than a series of unrelated accidents. The screen exists because FSIS inspection resources are finite, and the establishments most worth a targeted audit are the ones whose history says their controls are not working. Counting Class I recalls separately matters because severity is not interchangeable — an establishment with three Class III labeling recalls has a different problem than one with three Class I pathogen recalls, and the response should differ accordingly.

The allergen-versus-pathogen split tracks a genuine structural shift in the food-safety system. Undeclared allergens have overtaken pathogen contamination as the leading recall cause, and the two failure modes point to completely different fixes. Pathogen recalls are a *process-control* problem — cook temperatures, sanitation, microbial testing — addressed through HACCP verification. Allergen recalls are overwhelmingly a *labeling and formulation-control* problem — the wrong label on the line, an ingredient change not propagated to the packaging — addressed through change management and label verification. Tracking them separately is what lets a regulator or a QA director see which system is failing; a single combined "recall rate" would hide the fact that the industry has gotten better at killing pathogens while getting worse at declaring allergens, which is the actual story in the data.

---

## SNAP Benefit Distribution Analysis

### Background

The Supplemental Nutrition Assistance Program (SNAP) is the largest federal nutrition assistance program, providing benefits to low-income individuals and families to purchase food. In fiscal year 2023, SNAP served an average of 42.1 million persons per month with total benefits of approximately $113 billion. USDA's Food and Nutrition Service publishes monthly state-level participation counts, total benefits issued, and average benefit per person. This data enables analysis of food insecurity patterns across the country and their relationship to agricultural production, economic conditions, and policy changes.

SNAP participation is highly counter-cyclical — enrollment rises during economic downturns and falls during expansions. The COVID-19 pandemic drove SNAP enrollment from 36 million to over 42 million, accompanied by emergency benefit increases. Analyzing SNAP distribution patterns alongside agricultural production data reveals the paradox of food insecurity in America's most productive farming states.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # SNAP Benefit Distribution Geographic Analysis
# MAGIC Analyze SNAP participation and benefits by state with food insecurity indicators.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Load SNAP participation data
df_snap = spark.read.format("delta").load(
    "Tables/example_usda_snap_participation"
)

# Load state population estimates for per-capita analysis
df_population = spark.read.format("delta").load(
    "Tables/example_census_state_population"
)

# Monthly SNAP analysis by state
df_snap_analysis = (
    df_snap
    .filter(F.col("fiscal_year") >= 2018)
    .withColumn("avg_persons_num", F.col("avg_participation_persons").cast("double"))
    .withColumn("total_benefits_num", F.col("total_benefits_issued").cast("double"))
    .withColumn("avg_benefit_per_person",
        F.round(F.col("total_benefits_num") / F.col("avg_persons_num"), 2)
    )
)

# State-level annual aggregation with per-capita participation rate
df_state_snap = (
    df_snap_analysis
    .groupBy("fiscal_year", "state_name")
    .agg(
        F.avg("avg_persons_num").alias("avg_monthly_participants"),
        F.sum("total_benefits_num").alias("annual_benefits_issued"),
        F.avg("avg_benefit_per_person").alias("avg_monthly_benefit_per_person")
    )
    .join(
        df_population.select("year", "state_name", "population"),
        (F.col("fiscal_year") == F.col("year")) & (df_snap_analysis["state_name"] == df_population["state_name"]),
        "left"
    )
    .withColumn("participation_rate_pct",
        F.round(F.col("avg_monthly_participants") / F.col("population") * 100, 2)
    )
)

# Identify food insecurity hotspots (high participation rate states)
df_food_insecurity = (
    df_state_snap
    .filter(F.col("fiscal_year") == 2023)
    .orderBy(F.desc("participation_rate_pct"))
)

# Trend analysis — participation change since pre-pandemic baseline
window_trend = Window.partitionBy("state_name").orderBy("fiscal_year")
df_snap_trends = (
    df_state_snap
    .withColumn("participation_change_pct", F.round(
        (F.col("avg_monthly_participants") - F.first("avg_monthly_participants").over(
            Window.partitionBy("state_name").orderBy("fiscal_year").rowsBetween(Window.unboundedPreceding, Window.unboundedPreceding)
        )) / F.first("avg_monthly_participants").over(
            Window.partitionBy("state_name").orderBy("fiscal_year").rowsBetween(Window.unboundedPreceding, Window.unboundedPreceding)
        ) * 100, 2
    ))
)

display(df_food_insecurity)

# Write to gold layer
df_state_snap.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.example_usda_snap_state_analysis"
)
```

### Why Per-Capita Rates, and Why the Counter-Cyclical Baseline

SNAP participation is analyzed as a rate per hundred residents rather than a raw headcount, and the normalization is what makes states comparable. California will always have more SNAP participants than Wyoming in absolute terms simply because it has more people; that tells a policymaker nothing. The participation rate — participants as a share of state population — is the figure that reveals where food insecurity is actually concentrated, and it is the figure that produces the central finding of this analysis: that some of the nation's most agriculturally productive states also have some of its highest SNAP participation rates. That paradox is invisible in raw counts and unmistakable in rates, which is why the rate is the primary output and the headcount is context.

The trend is measured against a pre-pandemic baseline because SNAP is counter-cyclical, and failing to account for that turns every economic fluctuation into a false signal. Enrollment rose from 36 million to over 42 million during COVID not because food insecurity suddenly worsened by a sixth, but because the program is *designed* to expand during downturns — that is its function as an automatic stabilizer. Comparing 2023 participation to 2019 participation, rather than to the pandemic peak, separates the durable change in food insecurity from the emergency response. A state whose participation remains elevated after the emergency allotments ended is showing a real, persistent increase in need; a state whose participation returned to baseline experienced a temporary shock. The baseline choice is what distinguishes those two, and it is the difference between a trend that informs policy and one that merely describes a pandemic.

---

!!! note "Deployment environment (US Government)"
    As of December 2026, eligible GCC organizations can run this use case in Commercial Fabric (FedRAMP High authorized; signed amendment required; GCC commitments such as data residency and personnel screening do not apply). Fabric in GCC High (US Gov Virginia and US Gov Texas, feature subset) is FedRAMP High under assessment. DoD impact levels are not announced. Choosing an environment is the customer's compliance determination; see [Fabric in US Government clouds](../features/fabric-us-government.md).

## Implementation in Fabric

### Table Inventory

The repository ships one Bronze, one Silver and one Gold notebook for USDA. Together they write the tables below. These are the tables the demo deployment (`scripts/demo_deploy/usecases/agricultural-analytics.yaml`) loads into `lh_bronze`, `lh_silver` and `lh_gold`.

| Layer | Table | Source | Description |
|-------|-------|--------|-------------|
| Bronze | `bronze_usda_crop_production` | NASS QuickStats | Raw crop production, yield, acreage and price records by commodity, state and county, appended with `_bronze_*` load metadata |
| Bronze | `bronze_usda_food_safety` | FSIS | Raw food safety recall records with recall class, product type, reason and pounds recalled |
| Silver | `silver_usda_crop_production` | `bronze_usda_crop_production` | Schema-enforced crop rows with state and county FIPS validation, commodity and statistic-category validation, standardised names, deduplication on a composite key and a 0-100 data quality score |
| Silver | `silver_usda_food_safety` | `bronze_usda_food_safety` | Recall rows with validated recall class and product type, standardised status values, deduplication on `recall_number` and a data quality score |
| Gold | `gold_usda_crop_summary` | `silver_usda_crop_production` | One row per commodity, year, state and aggregation level: production, yield, area planted and harvested, price received, year-over-year change, commodity rank and a performance flag |
| Gold | `gold_usda_state_agriculture` | `silver_usda_crop_production` | State-level profile per year: commodities grown, production volume and value, dominant commodity and a crop diversity index |
| Gold | `gold_usda_food_safety_dashboard` | `silver_usda_food_safety` | Recalls by year and quarter, recall class and product type: counts, pounds, risk-level counts, a severity-weighted score, rolling 12-month trends and a trend direction |
| Gold | `gold_usda_executive_summary` | both Silver tables | Annual cross-domain view combining crop records with recall activity, including a food safety index and the top commodities and recall reasons |

The SNAP, Census of Agriculture, Cropland Data Layer and weather-correlation analyses described later on this page are not implemented by any notebook in this repository. The bronze, silver and gold names those sections would need are not in the table above on purpose: see the scope note under [Data Sources](#data-sources).

### Notebook Sequence

The pipeline is three notebooks, run in order. Each one handles both USDA domains (crop production and food safety) in separate sections.

1. `notebooks/bronze/12_bronze_usda.py` reads the generator parquet output (`Files/output/bronze_usda_crop_production.parquet` and `bronze_usda_food_safety.parquet`), falls back to CSV open-data downloads under `Files/open_data/usda/`, applies the declared schemas, runs bronze quality checks, adds load metadata and appends to `bronze_usda_crop_production` and `bronze_usda_food_safety`, partitioned by `_bronze_load_date`.
2. `notebooks/silver/12_silver_usda.py` builds `silver_usda_crop_production` (type casting, null handling and field coalescing, FIPS and commodity validation, standardisation, deduplication, quality score) and `silver_usda_food_safety` (recall class and product-type validation, status standardisation, deduplication, quality score), then prints a quality summary for each.
3. `notebooks/gold/12_gold_usda_analytics.py` writes the four Gold tables above and optimises them for Direct Lake. The crop summary pivots NASS statistic categories into columns before computing year-over-year change and ranking; the food safety dashboard adds the severity-weighted score `(high_risk * 3 + medium_risk * 2 + low_risk * 1) / total_recalls` and a rolling 12-month window.

### Why the Executive Summary Is the Only Cross-Domain Gold Table

`gold_usda_executive_summary` is the only Gold table in this pipeline that joins the two Silver domains, and both its layer placement and its inputs are deliberate. It lives in Gold because an annual view that sets crop output beside recall activity is a *business answer*, not a cleaned dataset. Putting it in Gold signals that it is an endpoint, consumed by dashboards and reports, not an intermediate that other pipelines should build on.

It reads the *Silver* tables rather than the Bronze raw records for a reason that goes to the heart of the medallion discipline. The Silver crop table has already been validated against FIPS codes and known commodities, cast to numeric types and deduplicated. Reading Bronze instead would force the Gold notebook to re-implement all of that cleaning, and any discrepancy between its version and the canonical Silver version would produce two different answers to the same question. By consuming Silver, the executive summary inherits the validated data that everything else uses, so the crop totals it reports are computed on the same numbers as `gold_usda_crop_summary`. That consistency is the entire point: when two Gold tables are built from the same Silver table, they cannot disagree about the underlying data, and the analyst never has to reconcile them.

A true weather-versus-yield correlation table, joining NOAA observations to crop yields, would follow the same rule. It would be a **suggested extension**: no notebook in the repository builds it today, and the NOAA Silver tables it would read are described on the [Weather and Climate](weather-climate-analytics.md) page.

---

## Power BI Visualizations

### Recommended Visuals

| Page | Visual Type | Data | Purpose |
|------|-------------|------|---------|
| Crop Production Overview | Line chart (multi-series) | Yield trends by commodity over 20 years | Track long-term productivity gains by crop |
| Crop Production Overview | Choropleth map | Corn yield by state (latest year) | Geographic distribution of crop productivity |
| Food Safety Dashboard | Stacked bar chart | Recalls by year and classification | Trend in recall severity over time |
| Food Safety Dashboard | Treemap | Recall reasons by frequency | Identify dominant recall categories |
| Food Safety Dashboard | Table (conditional formatting) | Repeat offender establishments | Highlight high-risk facilities |
| SNAP Analysis | Filled map | Participation rate by state | Geographic food insecurity patterns |
| SNAP Analysis | Combo chart (bar + line) | Participation vs. unemployment rate | Demonstrate SNAP counter-cyclicality |
| Farm Structure | Grouped bar chart | Farm count by size class across census years | Consolidation trend visualization |
| Cross-Domain | Scatter plot | Crop yield anomaly vs. weather deviation | Weather-crop yield relationship |

### Why These Visuals Match Their Questions

Each visual type is chosen to match the shape of the question it answers, and the mapping is not arbitrary. The crop-production line chart is multi-series because the analytical question is *comparative trend* — is corn's productivity gain outpacing wheat's, and where do they diverge? A line chart is the only common visual that shows slope and inflection cleanly across decades. The choropleth and filled maps appear wherever the question is *geographic* — where is productivity concentrated, where is food insecurity worst — because the spatial pattern is the finding, and a table of state values would force the reader to reconstruct a map in their head. The SNAP combo chart (participation bars against an unemployment line) exists specifically to make the counter-cyclical relationship visible: the two series moving in opposite directions is the entire point, and overlaying them is the most direct way to show it.

The repeat-offender table uses conditional formatting rather than a chart because the output is a *worklist*, not a trend. A regulator does not need to see the distribution of recall counts; they need a ranked list of specific establishments to audit, with the worst highlighted. A chart would obscure the names; a formatted table surfaces them. The cross-domain scatter plot is the one visual that honestly represents a correlation — each point is a county or a state-year, and the eye can judge the strength of the relationship and spot the outliers that a single correlation coefficient would hide. Choosing the scatter over a summary statistic is a small act of analytical honesty: it shows the reader the data behind the number, including the spread that the coefficient alone would conceal from an uncritical reader scanning for a single, tidy, quotable headline number.

### DAX Measures

The yield and severity measures use real Gold tables. The SNAP and allergen measures read illustrative `example_` tables that no notebook builds.

```dax
// Average Yield Trend — 3-year moving average over gold_usda_crop_summary
Avg Yield 3yr Moving =
VAR _current_year = SELECTEDVALUE('gold_usda_crop_summary'[year])
VAR _commodity = SELECTEDVALUE('gold_usda_crop_summary'[commodity])
VAR _state = SELECTEDVALUE('gold_usda_crop_summary'[state_name])
RETURN
    CALCULATE(
        AVERAGE('gold_usda_crop_summary'[avg_yield]),
        FILTER(
            ALL('gold_usda_crop_summary'),
            'gold_usda_crop_summary'[commodity] = _commodity
            && 'gold_usda_crop_summary'[state_name] = _state
            && 'gold_usda_crop_summary'[agg_level_desc] = "STATE"
            && 'gold_usda_crop_summary'[year] >= _current_year - 2
            && 'gold_usda_crop_summary'[year] <= _current_year
        )
    )
```

```dax
// SNAP Participation Rate — percentage of state population receiving SNAP benefits
SNAP Participation Rate =
DIVIDE(
    SUM('example_usda_snap_state_analysis'[avg_monthly_participants]),
    SUM('example_usda_snap_state_analysis'[population]),
    0
)
```

```dax
// Recall Severity Index — weighted score emphasising HIGH-risk recalls.
// Mirrors the weighting the Gold notebook applies in severity_weighted_score.
Recall Severity Index =
SUM('gold_usda_food_safety_dashboard'[high_risk_count]) * 3
    + SUM('gold_usda_food_safety_dashboard'[medium_risk_count]) * 2
    + SUM('gold_usda_food_safety_dashboard'[low_risk_count]) * 1
```

```dax
// Allergen Recall Proportion — share of total recalls caused by undeclared allergens
Allergen Recall Proportion =
DIVIDE(
    CALCULATE(
        COUNTROWS('example_usda_fsis_recall_trends'),
        CONTAINSSTRING('example_usda_fsis_recall_trends'[reason_for_recall], "allergen")
    ),
    COUNTROWS('example_usda_fsis_recall_trends'),
    0
)
```

---

## Cross-Domain Analysis

### Why Cross-Domain, and Why Correlation Is the Right Starting Point

The three hypotheses below each join USDA agricultural data against a different federal domain — EPA water quality, NOAA climate, SBA lending — to test whether an outcome in one system is explained by a driver in another. This is the analytical payoff of the unified platform. These datasets are collected by different agencies, published at different geographic grains, and updated on different cadences; the reason the questions are rarely asked is not that they are unimportant but that assembling the data to ask them has historically been a research project. With USDA, EPA, NOAA, and SBA data already conformed into the same lakehouse, the join is a notebook cell, and a question that used to take a graduate student a semester becomes an afternoon's work.

The method is correlation, and it is worth being precise about what that does and does not establish. A county-level correlation between fertilizer intensity and downstream nitrate does not prove that a specific farm polluted a specific waterway — the grain is too coarse, and confounders (urban runoff, septic systems, atmospheric deposition) are uncontrolled. What it establishes is a *prioritized hypothesis*: a county where high agricultural intensity and high nitrate coincide is a place where a targeted, possibly field-level, investigation is worth the cost. That is the correct epistemic status of these outputs — they are screening tools that tell a program officer where to point the next, deeper study, not evidence sufficient to assign blame or justify enforcement. The doc labels them "hypotheses" rather than "findings" for exactly this reason, and the weather-yield correlation carries the additional caveat that even a strong PDSI-yield relationship is associational until a causal model controls for the agronomic adaptations (irrigation, varietal choice, planting date shifts) that farmers make in response to drought.

### Hypothesis 1: Agricultural Runoff Correlates with Downstream Water Quality Degradation (USDA x EPA)

Counties with the highest fertilizer application rates (derived from NASS crop production intensity) may show elevated nitrate and phosphorus levels in EPA water quality monitoring data. By joining NASS county-level crop acreage data with EPA STORET water quality measurements from downstream monitoring stations, we can quantify the correlation between agricultural intensity and waterway impairment.

```python
# Cross-domain: USDA × EPA agricultural runoff analysis
df_crop_acreage = spark.read.format("delta").load("Tables/bronze_usda_crop_production")
df_water_quality = spark.read.format("delta").load("Tables/bronze_epa_water_quality")

# Calculate agricultural intensity per county (acres planted / total land area)
df_ag_intensity = (
    df_crop_acreage
    .filter(F.col("statisticcat_desc") == "AREA PLANTED")
    .filter(F.col("agg_level_desc") == "COUNTY")
    .groupBy("year", "state_name", "county_name", "state_fips_code", "county_code")
    .agg(F.sum("value_numeric").alias("total_acres_planted"))
)

# Join with EPA water quality for downstream nitrate measurements
df_runoff_correlation = (
    df_ag_intensity
    .join(
        df_water_quality
        .filter(F.col("parameter_name") == "Nitrate")
        .groupBy("year", "county_name", "state_name")
        .agg(F.avg("result_value").alias("avg_nitrate_mg_l")),
        on=["year", "state_name", "county_name"],
        how="inner"
    )
)

correlation = df_runoff_correlation.stat.corr("total_acres_planted", "avg_nitrate_mg_l")
print(f"Agricultural Intensity-Nitrate Correlation: {correlation:.4f}")
```

### Hypothesis 2: Weather Anomalies Predict Crop Yield Shortfalls (USDA x NOAA)

Drought conditions (measured by NOAA's Palmer Drought Severity Index) and excessive precipitation events during critical growing season windows should show strong negative correlation with crop yields. By joining NASS yield data with NOAA climate division data on state/year, we can build predictive models for yield shortfalls and quantify the yield impact per unit of drought severity.

```python
# Cross-domain: USDA × NOAA weather-crop yield correlation
df_yields = spark.read.format("delta").load("Tables/example_usda_crop_yield_trends")
df_drought = spark.read.format("delta").load("Tables/example_noaa_drought_index")

# Join crop yields with growing season (Apr-Sep) drought severity
df_weather_yield = (
    df_yields
    .filter(F.col("commodity_desc") == "CORN")
    .join(
        df_drought
        .filter(F.col("month").between(4, 9))
        .groupBy("year", "state_name")
        .agg(F.avg("pdsi").alias("growing_season_avg_pdsi")),
        on=["year", "state_name"],
        how="inner"
    )
)

# Quantify yield impact per unit PDSI change
correlation = df_weather_yield.stat.corr("growing_season_avg_pdsi", "avg_yield_bu_acre")
print(f"PDSI-Corn Yield Correlation: {correlation:.4f}")
```

### Hypothesis 3: SNAP Participation Inversely Correlates with Small Business Lending in Rural Counties (USDA x SBA)

Rural counties with higher SNAP participation rates may show lower SBA loan approval rates and volumes, reflecting broader economic distress that simultaneously drives food assistance demand and constrains small business access to capital. By joining SNAP participation data with SBA 7(a) and 504 loan data by county, we can test whether food insecurity and small business credit access are structurally linked.

---

## Fabric capability refresh (verified 2026-12-04)

This section adds the newly covered lakehouse and OneLake capabilities to the agricultural scenario, where USDA data arrives as files (CSV, Parquet, JSON) from public downloads and partner drops and is consumed as Delta tables. It is a proposed design on public or synthetic data: nothing here was executed in Fabric, and status labels come from Microsoft Learn and the release tracker as of 2026-12-04.

!!! info "Third-party references - publicly sourced, good-faith comparison"
    This section names non-Microsoft storage services (Amazon S3, Google Cloud Storage and S3-compatible stores) only as shortcut sources. That information is drawn from Microsoft's publicly available documentation and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric perspective and does not claim authority over any third-party product; verify against the vendor's current documentation.

### 1. Land crop and survey files as Delta tables without writing a pipeline

**Outcome.** NASS crop-production and survey files arrive weekly as CSV, Parquet or JSON. Analysts want a queryable table the day a file lands, not after a pipeline is built and scheduled.

- **Shortcut transformations (GA)** convert CSV, Parquet and JSON files behind a table shortcut into Delta tables. Restrictions: lakehouse items only, polling every 2 minutes, identical schemas across the files, no `MERGE` or `DELETE` on the target table, and JSON is flattened up to 5 levels deep. Excel and AI-powered transformations are separate and in preview (see the lakehouse feature page).
- **Load to Tables (GA)** is the visual one-off alternative for files already in the lakehouse: select a CSV or Parquet file or folder and load it into a Delta table without code. Use it for one-time loads such as a historical backfill, and shortcut transformations for continuously arriving files.

**Prerequisites.** A lakehouse, write permission on it, and a consistent file schema per folder. **Walkthrough.** [Lakehouse schemas, shortcuts and maintenance](../tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md); canonical page [Lakehouse schemas, transformations and maintenance](../features/lakehouse-schemas-transformations-maintenance.md). **Verify.** Drop a second synthetic file into the folder and confirm the table row count grows by the file's row count within a few polling cycles; confirm a file with a changed schema is flagged rather than silently merged.

Coverage rows: `analytics-lakehouse-table-shortcut-structured-transformations`, `analytics-lakehouse-load-to-tables`.

### 2. Keep long-run table scans fast and files healthy

**Outcome.** Twenty years of yield history and daily weather-linked observations must stay fast to filter by state, commodity and year.

- **Liquid clustering (GA)** replaces partitioning and Z-Order with 1 to 4 clustering columns. Incremental clustering, `clusteringQuality()` and complex-type keys need Runtime 2.0. On Runtime 1.3 a clustering run rewrites the whole Z-Cube and causes write amplification, so avoid auto compaction there. It is incompatible with partitioning and Z-Order on the same table. The repository previously labelled this feature preview; Learn shows no stage banner.
- **Delta write-path controls (GA)**: deletion vectors and adaptive target file size are on by default from Runtime 2.0 (adaptive size scales between 128 MB and 1 GB), and `OPTIMIZE` rewrites files with more than 5 percent of rows in deletion vectors. Deletion vectors need Delta reader 3 and writer 7, so older readers fail on those tables. Auto compaction, optimize write and fast optimize are the other knobs.

Do not quote a speed-up factor from the configuration alone. The walkthrough measures before and after row counts and elapsed time on comparable runs.

**Walkthrough.** [Lakehouse schemas, shortcuts and maintenance](../tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md); guidance in [Medallion architecture deep dive](../best-practices/medallion-architecture-deep-dive.md) and [Spark runtime migration](../best-practices/spark-runtime-migration.md). **Verify.** `clusteringQuality()` improves after incremental clustering on Runtime 2.0; a filter query on the clustering column reads fewer files than before.

Coverage rows: `analytics-lakehouse-liquid-clustering`, `analytics-lakehouse-deletion-vectors-adaptive-file-size`.

### 3. Share and reach data across clouds and tools without copying it

**Outcome.** Weather, soil and satellite-derived layers live in other storage accounts and clouds. Shortcuts present them in the lakehouse in place, and the OneLake access paths let existing tools read the results.

- **OneLake shortcuts (GA)** reference OneLake items (lakehouse, warehouse, SQL database, mirrored items, KQL database, semantic models), Amazon S3 and S3-compatible stores, ADLS Gen2, Blob, Dataverse, Google Cloud Storage, Iceberg tables, OneDrive and SharePoint, and on-premises sources through a gateway. Limits: 100,000 shortcuts per item, 100 unique connections per item, 10 shortcuts per path and 5 shortcut-to-shortcut hops. Shortcut caching (a workspace setting, 1 to 28 days) applies to GCS, S3, S3-compatible and gateway shortcuts and skips files over 1 GB. Direct Lake over SQL and delegated T-SQL use the item owner's identity, not the caller's, so review who owns the item. The earlier feature page described a roughly one-hour metadata cache and no data caching by default; the documented control is the workspace caching setting.
- **OneLake access paths (GA).** The OneLake file explorer for Windows (validated on Windows 10 and 11) syncs placeholder files and edits back to OneLake, and ADLS Gen2 and Blob APIs and SDKs address the workspace as the container and the item as a folder, so existing tools work against the lakehouse.
- **Storage tiers and lifecycle management (GA).** Hot, cool and cold tiers, with a 30-day minimum for cool and 90 days for cold (early deletion fees apply). One lifecycle policy per workspace with up to 10 rules, evaluated about daily and taking up to 24 hours to apply; block blobs only; a workspace admin creates it. Reads from cool and cold tiers consume more capacity (Learn's F64 example: a 1 TB read costs about 4 percent of daily capacity from cool and 12 percent from cold), so tier only data that is rarely read, such as archived survey vintages.
- **Item-size reporting (GA).** A workspace storage report that separates visible, hidden system and soft-deleted data. Refreshing it scans the workspace and consumes capacity units, results are cached for 8 hours, and it needs a workspace admin, so schedule it rather than refreshing casually.

**Prerequisites.** Source credentials stored in connections, a workspace admin for lifecycle and size reporting, and an agreed owner for any shortcut that Direct Lake will use. **Walkthrough.** [OneLake open formats and interop](../tutorials/capability-refresh/analytics/05-onelake-open-formats-interop/README.md); canonical pages [OneLake shortcuts](../features/onelake-shortcuts-s3-gcs-dataverse.md) and [OneLake storage tiers and reporting](../features/onelake-storage-tiers-and-reporting.md). **Verify.** A row added at the source is visible through the shortcut; the lifecycle rule moves a test blob only after its age threshold; the size report matches the workspace's expected volume.

Coverage rows: `analytics-onelake-shortcuts-core`, `analytics-onelake-access-file-explorer-adls-apis`, `analytics-onelake-storage-tiers-lifecycle`, `analytics-onelake-item-size-reporting`.

---

## Microsoft Published Resources

| Resource | URL | Relevance |
|----------|-----|-----------|
| Azure for Government Documentation | https://learn.microsoft.com/en-us/azure/azure-government/documentation-government-overview-wwps | FedRAMP and government compliance requirements for processing USDA data |
| Medallion Architecture in Fabric | https://learn.microsoft.com/en-us/fabric/onelake/onelake-medallion-lakehouse-architecture | Bronze/Silver/Gold layering pattern applied to agricultural data pipelines |
| Microsoft Fabric Security White Paper | https://learn.microsoft.com/en-us/fabric/security/security-overview | Data protection framework for PII in SNAP benefit recipient analysis |
| Power BI Best Practices for Large Datasets | https://learn.microsoft.com/en-us/power-bi/guidance/star-schema | Star schema design for agricultural production dimension modeling |
| Cloud-Scale Analytics with Microsoft Fabric | https://learn.microsoft.com/en-us/fabric/get-started/microsoft-fabric-overview | Architecture guidance for building enterprise-scale agricultural analytics |
| Data Warehouse in Microsoft Fabric | https://learn.microsoft.com/en-us/fabric/data-warehouse/data-warehousing | Warehouse patterns for high-volume NASS QuickStats data (31M+ records) |

---

## Published References

| Reference | URL | Description |
|-----------|-----|-------------|
| NASS QuickStats API Documentation | https://quickstats.nass.usda.gov/api | API specification for querying USDA crop, livestock, and economic statistics |
| NASS QuickStats Web Interface | https://quickstats.nass.usda.gov | Interactive query tool for all NASS statistical data |
| FSIS Recalls and Public Health Alerts | https://www.fsis.usda.gov/recalls | Complete archive of USDA meat, poultry, and egg product recalls |
| SNAP Data Tables | https://www.fns.usda.gov/pd/supplemental-nutrition-assistance-program-snap | Monthly national and state-level SNAP participation and benefit data |
| 2022 Census of Agriculture | https://www.nass.usda.gov/AgCensus | Complete census of 1.9M U.S. farms — demographics, production, economics |
| NASS CropScape Cropland Data Layer | https://nassgeodata.gmu.edu/CropScape | Geospatial crop-type classification imagery at 30m resolution |
| ERS Food Environment Atlas | https://www.ers.usda.gov/data-products/food-environment-atlas | County-level food access, food assistance, and health indicators |
| USDA Open Data Catalog | https://www.usda.gov/about-usda/reports-and-data/data/usda-open-data-catalog | Centralized catalog of all USDA publicly available datasets |

---

## Related Documentation

- [Federal Justice Analytics](federal-justice-analytics.md) — DOJ enforcement analytics patterns
- [Antitrust Analytics](antitrust-analytics.md) — DOJ market concentration and enforcement analysis
- [Transportation Safety Analytics](transportation-safety-analytics.md) — DOT/FAA safety analytics for cross-domain weather correlation
- [NOAA Weather Notebooks](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/notebooks/bronze/14_bronze_noaa.py) — Weather data for crop yield correlation
- [EPA Air Quality Notebooks](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/notebooks/bronze/15_bronze_epa.py) — Environmental data for runoff analysis
- [SBA Lending Notebooks](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/notebooks/bronze/13_bronze_sba.py) — Small business lending data for rural economy analysis
- [Medallion Architecture Deep Dive](../best-practices/medallion-architecture-deep-dive.md) — Bronze/Silver/Gold layering patterns
- [Data Sharing and Federation](../best-practices/data-sharing-federation.md) — Cross-agency data sharing patterns

---

*Last Updated: 2026-04-23*
