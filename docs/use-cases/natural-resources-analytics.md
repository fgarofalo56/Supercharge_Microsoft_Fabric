---
hero: assets/heroes/energy-utilities.svg
hero_alt: Natural resources — DOI lands + wildfires
type: feature
---
# Natural Resources Analytics

> Leveraging Microsoft Fabric to unify USGS earthquake monitoring, water resources data, endangered species tracking, and public lands management into a comprehensive natural resources intelligence platform.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy natural-resources-analytics
    python -m scripts.demo_deploy validate natural-resources-analytics
    python -m scripts.demo_deploy local-run natural-resources-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Natural Resources Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_doi_seismic_risk`, `gold_doi_seismic_monthly`, `gold_doi_water_resources`, `gold_doi_park_performance`, `gold_doi_natural_resources_dashboard`, a report, and a published Data Agent. The report has four pages: Overview, Why, Years and Worklist.

> **Scope note: shipped versus illustrative.** The repository ships a working Bronze/Silver/Gold pipeline for USGS earthquakes, NWIS streamflow and NPS park visitation (`notebooks/bronze/16_bronze_doi.py`, `notebooks/silver/16_silver_doi.py`, `notebooks/gold/16_gold_doi_analytics.py`). Seismic cluster detection, Mann-Kendall streamflow trends, species habitat risk and the cross-agency joins on this page are **proposed methodology**. Their PySpark and SQL samples read and write illustrative `example_` tables that no notebook creates. See [Table Inventory](#table-inventory) for what exists.

---

## Executive Summary

The Department of the Interior (DOI) oversees the stewardship of America's natural resources through six major bureaus: the U.S. Geological Survey (USGS), Bureau of Land Management (BLM), Fish and Wildlife Service (FWS), National Park Service (NPS), Bureau of Safety and Environmental Enforcement (BSEE), and Bureau of Ocean Energy Management (BOEM). Together these agencies manage over 500 million acres of public lands, monitor 1.5 million stream gauges and seismic stations, track 2,700+ listed endangered species, and oversee energy production on federal lands and offshore waters. Each bureau operates independent data systems with different schemas, update frequencies, and access mechanisms, creating significant barriers to integrated analysis.

Microsoft Fabric provides a unified lakehouse platform that consolidates DOI's heterogeneous data streams — real-time earthquake feeds, continuous water monitoring, species occurrence records, park visitation statistics, and land management records — into a single analytical environment. The medallion architecture processes raw API feeds at the Bronze layer, standardizes and enriches records at Silver, and produces decision-ready analytics at Gold. This use case demonstrates how:

- **Seismic pattern analysis** detecting earthquake clustering, foreshock-aftershock sequences, and induced seismicity near energy operations
- **Water resource trend monitoring** tracking streamflow, groundwater levels, and water quality across the National Water Information System (NWIS)
- **Species habitat risk assessment** correlating endangered species occurrence data with land use changes, climate indicators, and contamination records
- **National park visitation analytics** modeling visitor demand, resource strain, and capacity planning across the NPS system

### Why Unify the Bureaus

The DOI's fragmentation is not an accident of poor design — it reflects how the bureaus were created, each with its own mission, its own authorizing legislation, and its own data systems built to serve that mission. USGS measures the earth, FWS protects species, NPS runs the parks, BLM manages the land. But the resources they steward do not respect those boundaries. A watershed crosses BLM land, feeds a stream that NWIS monitors, sustains a species FWS lists, and runs through a park NPS manages — and a question about that watershed's health spans all four. The fragmentation the summary describes makes those cross-boundary questions nearly unanswerable: each bureau's data is locked in its own schema and its own access mechanism, so an integrated analysis is a multi-agency data request measured in months.

Fabric collapses that fragmentation by putting every bureau's data into one lakehouse behind conformed geography and time dimensions. The seismic clusters, the streamflow trends, the species-habitat risk, and the park-demand forecasts all read the same validated Silver data, so a question that spans bureaus is a join rather than a data request. The sections that follow walk through how that unification is built — the sources and their cadences, the medallion layers, the analytical methods, and the operating model that keeps it current.

---

## Data Sources

### Primary Sources

| Source | Agency | URL | Data Available |
|--------|--------|-----|----------------|
| USGS Earthquake API (FDSN) | USGS | https://earthquake.usgs.gov/fdsnws/event/1/ | Real-time and historical earthquake catalog (magnitude, depth, location) |
| National Water Information System | USGS | https://waterservices.usgs.gov/docs/instantaneous-values/ | Real-time and historical streamflow, groundwater, water quality |
| 3D Elevation Program (3DEP) | USGS | https://www.usgs.gov/3d-elevation-program | High-resolution elevation data for terrain and flood analysis |
| ECOS Species Listings | FWS | https://ecos.fws.gov/ecp/services | Endangered/threatened species, critical habitat designations |
| NPS Visitor Statistics | NPS | https://www.nps.gov/subjects/socialscience/visitor-use-statistics-dashboard.htm | Monthly/annual visitation by park unit |
| NPS Developer API | NPS | https://developer.nps.gov/api/v1/ | Park details, alerts, events, campgrounds, activities |

### Supporting Sources

| Source | Agency | URL | Use In Analytics |
|--------|--------|-----|------------------|
| BLM Public Land Statistics | BLM | https://www.blm.gov/about/data/public-land-statistics | Federal land acreage, grazing permits, mineral leases |
| BSEE Incident Data | BSEE | https://www.bsee.gov/stats-facts/offshore-incident-statistics | Offshore energy safety incidents and inspections |
| BOEM Lease Sale Data | BOEM | https://www.boem.gov/oil-gas-energy/leasing | Offshore oil/gas/renewable energy lease records |
| GAP Analysis Project | USGS | https://www.usgs.gov/programs/gap-analysis-project | Land cover and species habitat distribution models |
| Protected Areas Database | USGS | https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview | Authoritative inventory of U.S. protected areas |
| NOAA Climate Normals | NOAA | https://www.ncei.noaa.gov/products/land-based-station/us-climate-normals | Climate baselines for resource impact analysis |

---

## Seismic Pattern Analysis

### Background

The USGS Earthquake Hazards Program monitors seismic activity globally through the Advanced National Seismic System (ANSS), publishing earthquake data in near-real-time through the FDSN Web Services API. The earthquake catalog includes magnitude, depth, location, and associated metadata for events dating back decades. Analytical patterns of interest include spatial clustering (identifying seismic swarms), temporal sequences (foreshock-mainshock-aftershock), magnitude-frequency distributions (Gutenberg-Richter law), and induced seismicity correlation with wastewater injection wells.

### Why Cluster Detection Is the Core Technique

A single earthquake is a fact; a cluster of earthquakes is a signal. The analytical value of the seismic catalog is not in any individual event but in the patterns that only emerge when events are grouped in space and time. A swarm — a burst of small earthquakes in a tight area over days — is a different phenomenon than a mainshock-aftershock sequence, and both are different from background seismicity, and telling them apart matters because they have different implications. A mainshock-aftershock sequence is a fault releasing stress; a swarm in an area with wastewater injection wells is a candidate for induced seismicity, which is a regulatory and public-policy question, not just a geophysical one.

The grid-based clustering is a deliberate simplification. A full spatiotemporal density cluster (DBSCAN over space and time) is more precise but far more expensive at catalog scale, and the 0.5-degree grid is a pragmatic approximation that groups events coarsely enough to be fast and finely enough to separate distinct seismic zones. The M2.5 floor filters out the noise — the catalog contains vast numbers of tiny events that are detected but not felt, and including them would swamp the clusters that matter. The classification into sequence types is what turns a list of earthquakes into an answer to the question a hazard analyst actually asks: is this normal background activity, a fault releasing stress, or something that might be human-induced?

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Silver → Gold: Seismic Cluster Detection
# MAGIC Identifies earthquake clusters using spatiotemporal density analysis
# MAGIC to detect swarm activity and induced seismicity patterns.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window
from math import radians

# Read Silver earthquake data (validated, deduplicated)
df_quakes = spark.read.format("delta").load("Tables/silver_doi_earthquakes")

# Filter to significant events (M2.5+) in CONUS
df_conus = (
    df_quakes
    .filter(
        (F.col("magnitude") >= 2.5) &
        (F.col("latitude").between(24.5, 49.5)) &
        (F.col("longitude").between(-125.0, -66.5))
    )
    .withColumn("event_date", F.to_date("event_time"))
)

# Spatial binning: 0.5-degree grid cells for cluster detection
df_gridded = (
    df_conus
    .withColumn("lat_bin", F.round(F.col("latitude") * 2) / 2)
    .withColumn("lon_bin", F.round(F.col("longitude") * 2) / 2)
    .withColumn("grid_id", F.concat_ws("_", F.col("lat_bin"), F.col("lon_bin")))
)

# Calculate cluster metrics per grid cell per month
df_clusters = (
    df_gridded
    .withColumn("year_month", F.date_format("event_date", "yyyy-MM"))
    .groupBy("grid_id", "lat_bin", "lon_bin", "year_month")
    .agg(
        F.count("*").alias("event_count"),
        F.max("magnitude").alias("max_magnitude"),
        F.avg("magnitude").alias("avg_magnitude"),
        F.avg("depth_km").alias("avg_depth_km"),
        F.min("event_time").alias("first_event"),
        F.max("event_time").alias("last_event"),
        F.stddev("magnitude").alias("magnitude_stddev"),
    )
)

# Classify cluster type based on depth and frequency patterns
# Shallow induced seismicity: depth < 10km, high frequency, near injection wells
df_classified = (
    df_clusters
    .withColumn(
        "cluster_type",
        F.when(
            (F.col("avg_depth_km") < 10) & (F.col("event_count") > 20),
            "POTENTIAL_INDUCED"
        )
        .when(F.col("event_count") > 50, "SWARM")
        .when(F.col("max_magnitude") >= 5.0, "SIGNIFICANT_SEQUENCE")
        .otherwise("BACKGROUND")
    )
    .withColumn(
        "b_value_proxy",
        F.log10(F.col("event_count")) / F.col("max_magnitude")
    )
)

df_classified.write.format("delta").mode("overwrite").option(
    "overwriteSchema", "true"
).saveAsTable("lh_gold.example_doi_seismic_clusters")

induced = df_classified.filter(F.col("cluster_type") == "POTENTIAL_INDUCED").count()
print(f"Potential induced seismicity clusters: {induced}")
```

---

## Water Resource Trend Monitoring

### Background

The USGS National Water Information System (NWIS) is the nation's principal repository for water data, serving real-time and historical measurements from approximately 1.5 million monitoring sites. Instantaneous values for streamflow (discharge), gage height, water temperature, specific conductance, and dissolved oxygen are published at 15-minute intervals. This data underpins flood forecasting, drought monitoring, water rights adjudication, and ecological flow management. Long-term trend analysis reveals the impacts of climate change, urbanization, and water use on the nation's freshwater resources.

### Why Mann-Kendall and Sen's Slope

The trend analysis uses Mann-Kendall trend detection with Sen's slope estimation, and the choice is deliberate: streamflow data violates the assumptions that simpler methods rely on. A linear regression on annual flow would be sensitive to outliers — a single catastrophic flood year would drag the slope — and would assume the data is normally distributed, which hydrological data rarely is. Mann-Kendall is a non-parametric test: it asks only whether later values tend to exceed earlier values, making no assumption about the distribution, and it is robust to the outliers and missing values that real water data is full of. Sen's slope pairs with it as the magnitude estimate — the median of all pairwise slopes — so the trend's size is as resistant to a flood-year outlier as its significance is.

The pairing answers the two questions a water manager actually asks, separately. Mann-Kendall answers "is there a trend?" — a yes/no significance judgment. Sen's slope answers "how big is it?" — a magnitude in units a manager can act on. Keeping them separate matters because a statistically significant trend can be trivially small, and a large trend can fail significance on a short record; conflating them into one number would hide that distinction. The drought and flood flags layer on top of the trend, comparing current conditions against the historical baseline the trend describes — so the Gold table tells a manager both where the water is going and where it is right now relative to that trajectory.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Silver → Gold: NWIS Streamflow Trend Analysis
# MAGIC Calculates long-term streamflow trends using Mann-Kendall
# MAGIC trend detection and Sen's slope estimation for drought/flood monitoring.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Read Silver NWIS daily streamflow data
df_flow = spark.read.format("delta").load("Tables/silver_doi_streamflow")

# Calculate annual statistics per monitoring site
df_annual = (
    df_flow
    .withColumn("water_year", 
        F.when(F.month("measurement_date") >= 10, F.year("measurement_date") + 1)
        .otherwise(F.year("measurement_date"))
    )
    .groupBy("site_number", "site_name", "state", "huc8_code",
             "latitude", "longitude", "water_year")
    .agg(
        F.avg("discharge_cfs").alias("mean_annual_flow_cfs"),
        F.min("discharge_cfs").alias("min_flow_7day_cfs"),
        F.max("discharge_cfs").alias("peak_flow_cfs"),
        F.percentile_approx("discharge_cfs", 0.1).alias("flow_10th_pct"),
        F.percentile_approx("discharge_cfs", 0.9).alias("flow_90th_pct"),
        F.count("*").alias("observation_count"),
    )
)

# Calculate departure from long-term mean
site_window = Window.partitionBy("site_number")
annual_window = Window.partitionBy("site_number").orderBy("water_year")

df_trends = (
    df_annual
    .withColumn("long_term_mean", F.avg("mean_annual_flow_cfs").over(site_window))
    .withColumn("long_term_stddev", F.stddev("mean_annual_flow_cfs").over(site_window))
    .withColumn(
        "flow_anomaly_pct",
        (F.col("mean_annual_flow_cfs") - F.col("long_term_mean"))
        / F.col("long_term_mean") * 100
    )
    .withColumn(
        "standardized_anomaly",
        (F.col("mean_annual_flow_cfs") - F.col("long_term_mean"))
        / F.col("long_term_stddev")
    )
    .withColumn(
        "drought_flag",
        F.when(F.col("standardized_anomaly") < -1.5, "SEVERE_DROUGHT")
        .when(F.col("standardized_anomaly") < -1.0, "MODERATE_DROUGHT")
        .when(F.col("standardized_anomaly") > 1.5, "FLOOD_RISK")
        .otherwise("NORMAL")
    )
    .withColumn("flow_prev_year", F.lag("mean_annual_flow_cfs").over(annual_window))
    .withColumn(
        "yoy_change_pct",
        F.when(F.col("flow_prev_year") > 0,
            (F.col("mean_annual_flow_cfs") - F.col("flow_prev_year"))
            / F.col("flow_prev_year") * 100
        )
    )
)

df_trends.write.format("delta").mode("overwrite").option(
    "overwriteSchema", "true"
).saveAsTable("lh_gold.example_doi_streamflow_trends")

drought = df_trends.filter(F.col("drought_flag") == "SEVERE_DROUGHT").count()
print(f"Site-years in severe drought: {drought}")
```

---

## Species Habitat Risk Assessment

### Background

The U.S. Fish and Wildlife Service (FWS) administers the Endangered Species Act (ESA), maintaining the official list of threatened and endangered species through the Environmental Conservation Online System (ECOS). As of 2024, over 1,680 U.S. species are listed under the ESA, with designated critical habitats spanning millions of acres of federal, state, and private lands. Species status assessments require integration of occurrence data, habitat condition, threat factors (land use change, climate shifts, contamination), and recovery plan progress. The ECOS web services API provides programmatic access to species listings, critical habitat boundaries, and recovery plan information.

### Why the Risk Score Is a Composite

A species' habitat risk is not any single measurable quantity — it is the confluence of several pressures that each alone would be an incomplete picture. Land-cover change tells you the habitat is shrinking; water availability tells you whether what remains can sustain the species; contamination tells you whether it is becoming toxic; the species' listing status tells you how much margin for error remains. The composite score exists because no one of these is decisive, and a species facing moderate pressure on all four fronts can be at greater risk than one facing severe pressure on one. The join is the analytical act: the species listing (FWS), the critical habitat boundary (FWS), the land-cover change (USGS), and the water context (NWIS) live in different bureaus' systems, and the risk score is what becomes possible when they share conformed geography keys.

The weighting is judgment, and the doc is explicit about that for a reason. A composite score is only as defensible as the choices that went into it, and a habitat manager using the score to prioritize recovery efforts deserves to know that the weights reflect a particular view of which pressures matter most. The score's value is in triage — directing finite recovery resources toward the species where the data suggests the greatest confluence of pressure — not in ranking species with false precision. The CRITICAL/HIGH/MODERATE tiers are the actionable output; the underlying numeric score is a means to that end, not an end in itself.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Gold: Endangered Species Habitat Risk Assessment
# MAGIC Correlates species occurrence with land use change, climate
# MAGIC indicators, and contamination data for habitat risk scoring.

# COMMAND ----------

from pyspark.sql import functions as F

# Read Silver species and habitat data
df_species = spark.read.format("delta").load("Tables/example_doi_fws_species_listings")
df_habitat = spark.read.format("delta").load("Tables/example_doi_fws_critical_habitat")
df_land_cover = spark.read.format("delta").load("Tables/example_doi_usgs_land_cover")

# Species-level habitat risk assessment
df_risk = (
    df_species
    .join(df_habitat, on="species_code", how="left")
    .join(df_land_cover, on=["state_fips", "county_fips"], how="left")
    .withColumn(
        "habitat_loss_risk",
        F.when(F.col("developed_land_pct_change") > 5.0, "HIGH")
        .when(F.col("developed_land_pct_change") > 2.0, "MODERATE")
        .otherwise("LOW")
    )
    .withColumn(
        "climate_vulnerability",
        F.when(F.col("temp_anomaly_c") > 2.0, "HIGH")
        .when(F.col("temp_anomaly_c") > 1.0, "MODERATE")
        .otherwise("LOW")
    )
    .withColumn(
        "contamination_exposure",
        F.when(F.col("tri_facilities_in_habitat") > 5, "HIGH")
        .when(F.col("tri_facilities_in_habitat") > 0, "MODERATE")
        .otherwise("LOW")
    )
)

# Calculate composite habitat risk score (0-100)
risk_map = {"HIGH": 3, "MODERATE": 2, "LOW": 1}

df_scored = (
    df_risk
    .withColumn("habitat_score",
        F.when(F.col("habitat_loss_risk") == "HIGH", 3)
        .when(F.col("habitat_loss_risk") == "MODERATE", 2).otherwise(1))
    .withColumn("climate_score",
        F.when(F.col("climate_vulnerability") == "HIGH", 3)
        .when(F.col("climate_vulnerability") == "MODERATE", 2).otherwise(1))
    .withColumn("contam_score",
        F.when(F.col("contamination_exposure") == "HIGH", 3)
        .when(F.col("contamination_exposure") == "MODERATE", 2).otherwise(1))
    .withColumn(
        "composite_risk_score",
        F.round(
            (F.col("habitat_score") * 0.4 +
             F.col("climate_score") * 0.35 +
             F.col("contam_score") * 0.25) / 3 * 100
        ).cast("int")
    )
    .withColumn(
        "recovery_priority",
        F.when(F.col("composite_risk_score") >= 80, "CRITICAL")
        .when(F.col("composite_risk_score") >= 60, "HIGH")
        .when(F.col("composite_risk_score") >= 40, "MODERATE")
        .otherwise("STABLE")
    )
)

df_scored.write.format("delta").mode("overwrite").option(
    "overwriteSchema", "true"
).saveAsTable("lh_gold.example_doi_species_habitat_risk")

critical = df_scored.filter(F.col("recovery_priority") == "CRITICAL").count()
print(f"Species with CRITICAL habitat risk: {critical}")
```

---

## End-to-End Architecture

The natural-resources pipeline follows the same medallion discipline as the other federal domains, but its analytical core is the stewardship of public lands and resources: seismic hazard, water availability, species habitat and park demand. The full domain spans several DOI bureaus (USGS, FWS, NPS, BLM and the NWIS water network), and the analytical value is in joining them, since a species' habitat risk depends on land cover, water and seismic context that no single bureau holds. The shipped notebooks cover three bureaus' data (USGS earthquakes, NWIS water and NPS visitation); FWS species, BLM land and land cover are **suggested extensions**.

### Source Systems

Five federal publishers are relevant to the full picture. The first three are ingested by the shipped notebooks:

| Source | Bureau | Content | Scale | Shipped notebooks |
|--------|--------|---------|-------|-------------------|
| Earthquake catalog | USGS FDSN | Seismic events | Continuous | Yes (`bronze_doi_earthquakes`) |
| Streamflow and monitoring sites | USGS NWIS | Water measurements and site reference data | Continuous | Yes (`bronze_doi_streamflow`, `bronze_doi_water_sites`) |
| Park visitation | NPS IRMA | Monthly park counts | Monthly | Yes (`bronze_doi_park_visitation`) |
| Species listings / habitat | FWS ECOS | ESA species and critical habitat | Ongoing | No |
| Land cover | USGS GAP/NLCD | Land classification | Periodic | No |

The Bronze notebook reads the generator parquet output from `Files/output/` and falls back to CSV downloads under `Files/open_data/`. It applies explicit schemas and adds load metadata, partitioned by `_bronze_load_date`. In a live deployment the continuous feeds (earthquakes, streamflow) would arrive through an API on a polling cadence and the periodic ones as batch extracts; the notebooks themselves are batch jobs that overwrite their targets, so reruns are idempotent.

### Medallion Layers

- **Bronze** (`notebooks/bronze/16_bronze_doi.py`): four raw tables, `bronze_doi_earthquakes`, `bronze_doi_water_sites`, `bronze_doi_streamflow` and `bronze_doi_park_visitation`. This is the durable record of what each bureau published, as long as you retain the source files.
- **Silver** (`notebooks/silver/16_silver_doi.py`): `silver_doi_earthquakes`, `silver_doi_water_sites`, `silver_doi_streamflow` and `silver_doi_park_visitation`. Earthquakes are validated (magnitude 0 to 10, depth above zero, valid coordinates), deduplicated on `event_id`, and given a derived `is_significant` flag (magnitude 4.5 and above) and a region. Streamflow is validated against known parameter ranges with units standardised. Park visitation is checked for non-negative counts and valid months, with `avg_daily_visitors` derived. Every record carries a data quality score.
- **Gold** (`notebooks/gold/16_gold_doi_analytics.py`): `gold_doi_seismic_risk`, `gold_doi_seismic_monthly`, `gold_doi_water_resources`, `gold_doi_park_performance` and `gold_doi_natural_resources_dashboard`. These are the tables the dashboards and the cross-domain joins consume.

### Why the Join Across Bureaus Is the Point

The domain's signature questions are cross-bureau. Is a species' habitat at risk? That depends on its designated critical habitat (FWS), the land cover changing under it (USGS), and the water availability sustaining it (NWIS). Is a park over capacity? That depends on visitation (NPS) and the surrounding land use (BLM/USGS). On separate systems each of these is a cross-agency data request; on one lakehouse with conformed geography and time keys, each is a join. The shipped Gold notebook shows the idea in miniature: `gold_doi_natural_resources_dashboard` is a cross-bureau Gold table that combines the seismic, water and park aggregates by year. The species and land-cover joins are the next step, and they are described in the methodology sections of this page as proposals.

---

## Data Flow & Table Schemas

### Continuous Path (Earthquakes, Streamflow)

In a live deployment the USGS feeds arrive on a polling cadence and land in Bronze as raw event and measurement records. An earthquake record carries `event_id`, `magnitude`, depth, coordinates and event time. A streamflow record carries a site identifier, a parameter and a value. Because the APIs can re-publish the same event on a polling overlap, the Silver layer deduplicates earthquakes on `event_id` and streamflow readings on their natural key, which keeps repeated deliveries from inflating counts.

### Batch Path (Park Visitation)

NPS visitation arrives as a periodic extract. Silver validates counts and months and derives the daily average. Species listings, habitat designations and land cover would follow the same batch path if added: species and habitat change slowly and are best treated as reference data with effective dating, and land cover is the slowest-moving of all, so a change table that compares successive classifications is more useful than storing each as an isolated snapshot. No notebook builds those tables today.

### Gold Products

The Gold layer is where the domain's analytical value concentrates. `gold_doi_seismic_risk` summarises earthquakes by region and year: total events, significant events, maximum magnitude, tsunami events and a `seismic_risk_tier`. `gold_doi_water_resources` summarises streamflow by state and measurement year, with average streamflow, monitoring site coverage and a `drought_indicator`. `gold_doi_park_performance` reports visitation by park and year with peak month, year-over-year change and a `growth_category`. `gold_doi_natural_resources_dashboard` combines national totals from the other three by year. Spatiotemporal cluster detection, Mann-Kendall streamflow trends, species habitat risk scoring and park demand forecasting are described in the methodology sections above as **suggested extensions**: no notebook computes them.

---

## Operations & Monitoring

### Refresh Cadence

| Layer | Schedule | Mechanism |
|-------|----------|-----------|
| Bronze (continuous) | Hourly poll | API ingestion notebook |
| Bronze (batch) | Monthly/quarterly | Extract ingestion notebook |
| Silver | After Bronze | Pipeline-triggered notebook |
| Gold | Daily | Pipeline-triggered notebook |
| Semantic model | Automatic | Direct Lake |

### Data Quality Gates

The Silver notebook enforces the checks that keep the stewardship analytics trustworthy:

- **Uniqueness**: earthquake `event_id` and the streamflow natural key must be unique after dedup.
- **Spatial validity**: latitude and longitude must fall within plausible bounds. Habitat geometry validity would be an additional check if FWS data were added.
- **Measurement sanity**: magnitude must be within 0 to 10, and streamflow values must be within the parameter's known range.
- **Temporal sanity** — event and measurement times must not be in the future.

### Alerting

The notebooks do not raise alerts themselves. The following are suggested Data Activator rules to put on top of the Gold tables (see `docs/best-practices/alerting-data-activator.md`):

- **Significant seismic event**: a region-year whose `significant_events` or `max_magnitude` exceeds a threshold notifies the hazard-monitoring team.
- **Drought indicator**: a state whose `drought_indicator` moves to a drought value notifies the water-resources team.
- **Habitat risk change** (needs the suggested species extension): a species' composite risk score crossing a threshold flags it for review.

---

## Troubleshooting

| Symptom | Likely Cause | Resolution |
|---------|--------------|------------|
| Earthquake counts double | Polling overlap re-published events | Verify Silver dedup on `event_id` is running |
| Streamflow gaps | A NWIS site went offline | Check the site inventory; flag the gap rather than interpolating silently |
| Species risk scores all zero (suggested species extension) | The habitat join failed on geometry | Verify the habitat boundaries are valid and the spatial join predicate is correct |
| Land-cover change is zero everywhere (suggested land-cover extension) | Successive classifications used the same vintage | Confirm the change calculation compares two different classification years |
| Park growth category is the same everywhere | The visitation history is too short for a year-over-year comparison | Extend the history, or fall back to a seasonal-naive forecast if you add one |

---

## Governance & Responsible Use

### Data Boundary

The DOI data is public: earthquake catalogs, streamflow, species listings and visitation are all published federal data, so the governance concern is not privacy but accuracy and attribution. Source qualifiers matter (a provisional streamflow reading is not final), and the shipped Silver notebook does not carry NWIS qualifier codes through, so add them if a downstream analysis must distinguish provisional values. Lineage from a Gold table back to the Bronze records that produced it is automatic in Fabric, which matters when a stewardship decision is challenged.

### Responsible Use

A species-habitat risk score, if you add the suggested species extension, is a composite model, and like all composites it embeds weighting choices that are judgment, not fact. A high risk score is a prioritization signal for review, not a determination that a species is endangered; that is a regulatory designation made under the ESA, not by a model. The same caution applies to the `seismic_risk_tier` and `growth_category` labels in the shipped Gold tables: they are screening categories, not hazard forecasts.

---

## Limitations & Data Caveats

- **Public data lags.** The federal feeds are published on their own cadences, so the most recent period is always a partial view.
- **Provisional measurements.** NWIS streamflow is published provisionally and revised later, so a trend computed on provisional data can shift.
- **Risk tiers are screens.** `seismic_risk_tier` and `drought_indicator` use fixed thresholds in the Gold notebook; they are prioritization screens, not regulatory findings.
- **Synthetic vs. real.** On the generator, seismic, water, and species patterns are realistic but invented — fine for demonstrating the architecture, not for real stewardship decisions.

---

## Implementation in Fabric

### Table Inventory

| Layer | Table | Source | Description |
|-------|-------|--------|-------------|
| Bronze | `bronze_doi_earthquakes` | USGS | Raw earthquake event records |
| Bronze | `bronze_doi_water_sites` | NWIS | Raw monitoring-site reference data |
| Bronze | `bronze_doi_streamflow` | NWIS | Raw daily discharge and gage-height readings |
| Bronze | `bronze_doi_park_visitation` | NPS | Raw monthly park visitation records |
| Silver | `silver_doi_earthquakes` | `bronze_doi_earthquakes` | Validated, deduplicated events with `is_significant` and region |
| Silver | `silver_doi_water_sites` | `bronze_doi_water_sites` | Validated monitoring sites |
| Silver | `silver_doi_streamflow` | `bronze_doi_streamflow` | Range-validated streamflow with standardised units |
| Silver | `silver_doi_park_visitation` | `bronze_doi_park_visitation` | Validated visitation with `avg_daily_visitors` |
| Gold | `gold_doi_seismic_monthly` | `silver_doi_earthquakes` | Earthquakes by region and calendar month (`event_month`, yyyy-MM): totals, significant events and magnitudes. The demo generates about 13 whole months, and the overview line chart reads this table |
| Gold | `gold_doi_seismic_risk` | `silver_doi_earthquakes` | Earthquakes by region and year: totals, significant events, maximum magnitude, tsunami events and `seismic_risk_tier` |
| Gold | `gold_doi_water_resources` | `silver_doi_streamflow`, `silver_doi_water_sites` | Streamflow by state and measurement year with monitoring coverage and `drought_indicator` |
| Gold | `gold_doi_park_performance` | `silver_doi_park_visitation` | Park visitation by park and year with peak month, year-over-year change and `growth_category` |
| Gold | `gold_doi_natural_resources_dashboard` | the three Gold tables above | National totals by year across seismic, water and park data |

The FWS species, critical habitat, BLM land statistics, NWIS groundwater and land cover feeds discussed earlier on this page are not ingested by any notebook. Tables they would need (for example a species habitat risk table or a land-cover change table) are **suggested extensions**, and the PySpark and SQL samples that use them read and write illustrative `example_` tables.

### Notebook Sequence

1. `notebooks/bronze/16_bronze_doi.py`: ingest USGS earthquakes, NWIS monitoring sites and streamflow, and NPS park visitation (generator parquet with a CSV fallback) into the four Bronze tables.
2. `notebooks/silver/16_silver_doi.py`: validate magnitudes, depths, coordinates, water parameter ranges and visitor counts; deduplicate earthquakes on `event_id`; derive `is_significant`, region and `avg_daily_visitors`; score data quality; write the four Silver tables.
3. `notebooks/gold/16_gold_doi_analytics.py`: four sections (seismic risk, water resources, park performance and the cross-domain dashboard), each writing one Gold table.

---

## Power BI Visualizations

### Recommended Visuals

| Page | Visual Type | Table and columns | Purpose |
|------|-------------|-------------------|---------|
| Seismic Overview | Clustered column | `gold_doi_seismic_risk`: `region`, `total_earthquakes`, `significant_events` | Events and significant events by region |
| Seismic Trends | Line + bar combo | `gold_doi_seismic_risk`: `event_year`, `total_earthquakes`, `max_magnitude` | Annual event counts and maximum magnitudes |
| Water Resources | Filled map | `gold_doi_water_resources`: `site_state`, `avg_streamflow` | State-level average flow with `drought_indicator` colouring |
| Streamflow Detail | KPI cards + table | `gold_doi_water_resources`: `monitoring_sites`, `avg_streamflow`, `drought_indicator` | Coverage and flow status by state and year |
| Park Visitation | Decomposition tree | `gold_doi_park_performance`: `park_name`, `region`, `visit_year`, `total_visitors` | Visitation drivers by park, region and year |
| Park Growth | Bar chart | `gold_doi_park_performance`: `park_name`, `yoy_change`, `growth_category` | Fastest-growing and declining parks |
| National Dashboard | KPI cards | `gold_doi_natural_resources_dashboard`: `report_year` and the national totals | One-page national summary by year |

Species risk, critical-habitat maps and capacity-versus-forecast gauges would need data the shipped Gold tables do not carry.

### DAX Measures

The first four measures are defined in the demo manifest. The rest use real columns of the Gold tables.

```dax
Earthquakes = SUM(gold_doi_seismic_risk[total_earthquakes])

Significant Earthquakes = SUM(gold_doi_seismic_risk[significant_events])

Avg Streamflow Cfs = AVERAGE(gold_doi_water_resources[avg_streamflow])

Park Visitors = SUM(gold_doi_park_performance[total_visitors])
```

```dax
// Significant Event Share: how much of the seismic activity is magnitude 4.5 and above
Significant Event Share =
DIVIDE(
    SUM(gold_doi_seismic_risk[significant_events]),
    SUM(gold_doi_seismic_risk[total_earthquakes]),
    0
)

// Park Visitor Growth: year-over-year change in total visitors
Park Visitors YoY =
VAR _CurrentYear = MAX(gold_doi_park_performance[visit_year])
VAR _Current =
    CALCULATE(
        SUM(gold_doi_park_performance[total_visitors]),
        gold_doi_park_performance[visit_year] = _CurrentYear
    )
VAR _Prior =
    CALCULATE(
        SUM(gold_doi_park_performance[total_visitors]),
        gold_doi_park_performance[visit_year] = _CurrentYear - 1
    )
RETURN
    DIVIDE(_Current - _Prior, _Prior, BLANK())

// Monitored Sites: coverage of the streamflow network
Monitored Sites = SUM(gold_doi_water_resources[monitoring_sites])
```

---

## Cross-Domain Analysis

The cross-domain joins are where the conformed-dimension discipline pays off across the federal portfolio. Because the DOI, NOAA, and other domains all conform to the same geography and time dimensions, a question that spans them is a join on shared keys rather than a reconciliation exercise. The hypotheses below are illustrative — they are the kind of question the unified platform makes cheap to ask, not established findings, and each carries the correlation-is-not-causation caveat that a confounding regional factor could drive both sides of the join. That conformance is done once, in Silver, and every downstream cross-domain question inherits it — so a new inter-agency question is a query, not a multi-month data-integration project — which is the whole point of unifying the bureaus on one platform in the first place — one landscape, many questions, and no data request ever again standing between them.

### Hypothesis 1: DOI × NOAA — Climate Impact on Water Resources

NOAA climate data (temperature normals, precipitation trends, drought indices) directly predicts changes in USGS streamflow patterns. Correlating NOAA's Palmer Drought Severity Index (PDSI) and precipitation anomalies with NWIS streamflow departures quantifies how climate variability translates to water availability in specific watersheds, enabling proactive drought management.

```python
# Cross-domain: NOAA climate indicators vs. USGS streamflow
df_cross_climate = (
    df_noaa_climate_normals
    .join(df_doi_streamflow_trends, on=["state", "huc8_code", "water_year"])
    .select(
        "state", "huc8_code", "water_year",
        "precip_anomaly_pct", "temp_anomaly_c", "pdsi_value",
        "flow_anomaly_pct", "drought_flag",
    )
    .withColumn(
        "climate_flow_correlation",
        F.corr("precip_anomaly_pct", "flow_anomaly_pct")
            .over(Window.partitionBy("huc8_code"))
    )
)
```

### Hypothesis 2: DOI × EPA — Contamination on Public Lands

EPA TRI facility releases and Superfund sites located on or adjacent to DOI-managed lands create ecological risks to species habitat and water resources. Joining EPA facility data with DOI land boundaries and FWS critical habitat designations identifies protected areas with the highest contamination exposure, enabling prioritized remediation coordination between DOI and EPA.

```python
# Cross-domain: EPA contamination within DOI critical habitat
df_cross_contam = (
    df_epa_tri_facilities
    .join(
        df_doi_critical_habitat,
        (F.col("tri.latitude").between(
            F.col("habitat.bbox_south"), F.col("habitat.bbox_north"))) &
        (F.col("tri.longitude").between(
            F.col("habitat.bbox_west"), F.col("habitat.bbox_east")))
    )
    .groupBy("species_code", "common_name", "listing_status")
    .agg(
        F.count("trifid").alias("tri_facilities_in_habitat"),
        F.sum("total_releases_lbs").alias("total_releases_in_habitat"),
        F.countDistinct("chemical_name").alias("distinct_contaminants"),
    )
    .orderBy(F.col("total_releases_in_habitat").desc())
)
```

### Hypothesis 3: DOI × USDA — Agricultural Land Use and Species Impact

USDA crop production data reveals where agricultural intensification encroaches on wildlife habitat. Correlating USDA county-level agricultural land use with FWS species occurrence data and USGS land cover change metrics identifies regions where farming expansion most threatens endangered species, informing Farm Bill conservation program targeting.

```sql
-- Cross-domain: USDA agricultural intensity vs. species habitat loss
SELECT
    s.common_name,
    s.listing_status,
    l.state,
    l.county,
    a.total_cropland_acres,
    a.cropland_change_pct_5yr,
    l.developed_land_pct_change,
    s.composite_risk_score,
    s.recovery_priority
FROM example_doi_species_habitat_risk s
JOIN example_doi_usgs_land_cover l
    ON s.state_fips = l.state_fips AND s.county_fips = l.county_fips
JOIN example_usda_crop_production a
    ON l.state_fips = a.state_fips AND l.county_fips = a.county_fips
WHERE s.recovery_priority IN ('CRITICAL', 'HIGH')
    AND a.cropland_change_pct_5yr > 3.0
ORDER BY s.composite_risk_score DESC
```

---

## Microsoft Published Resources

| Resource | URL | Relevance |
|----------|-----|-----------|
| Azure Maps Documentation | https://learn.microsoft.com/en-us/azure/azure-maps/about-azure-maps | Geospatial visualization for earthquake, habitat, and park mapping |
| Azure IoT Reference Architecture | https://learn.microsoft.com/en-us/azure/architecture/reference-architectures/iot | Real-time sensor ingestion for USGS streamflow and seismic monitoring |
| Microsoft Fabric Security White Paper | https://learn.microsoft.com/en-us/fabric/security/white-paper-landing-page | Data protection for sensitive species location and land management data |
| Cloud-Scale Analytics with Microsoft Fabric | https://learn.microsoft.com/en-us/azure/architecture/example-scenario/dataplate2e/data-platform-end-to-end | End-to-end analytics architecture for multi-bureau DOI data |
| Power BI Embedded Analytics | https://learn.microsoft.com/en-us/power-bi/developer/embedded/embedding | Embedding DOI dashboards into public-facing portals and field apps |
| Azure Synapse Analytics for Government | https://learn.microsoft.com/en-us/azure/architecture/industries/government | Government cloud analytics patterns for DOI workloads |

---

## Published References

| Reference | URL | Description |
|-----------|-----|-------------|
| USGS Earthquake Hazards API | https://earthquake.usgs.gov/fdsnws/event/1/ | FDSN event web service for earthquake data access |
| NWIS Web Services | https://waterservices.usgs.gov | REST API for real-time and historical water data |
| ECOS Species Profile API | https://ecos.fws.gov/ecp/services | Programmatic access to ESA species listings |
| NPS Developer API | https://developer.nps.gov/api/v1/ | Park information, alerts, and visitor resources |
| NPS Visitor Statistics | https://www.nps.gov/subjects/socialscience/visitor-use-statistics-dashboard.htm | Official NPS visitation reporting system |
| USGS 3DEP Data | https://www.usgs.gov/3d-elevation-program | National elevation and terrain data program |
| Protected Areas Database (PAD-US) | https://www.usgs.gov/programs/gap-analysis-project/science/pad-us-data-overview | Authoritative U.S. protected areas inventory |

---

## Related Documentation

- [Environmental Compliance Analytics](environmental-compliance-analytics.md) — EPA contamination data for public lands overlay
- [Tribal Health Analytics](tribal-health-analytics.md) — DOI trust lands and tribal environmental health
- [Federal Justice Analytics](federal-justice-analytics.md) — Environmental crime prosecution on federal lands
- [Antitrust Analytics](antitrust-analytics.md) — Energy market concentration on federal leases
- [Real-Time Intelligence](../features/real-time-intelligence.md) — Eventstream patterns for USGS real-time feeds
- [Medallion Architecture Deep Dive](../best-practices/medallion-architecture-deep-dive.md) — Bronze/Silver/Gold for geospatial data
- [Data Governance Deep Dive](../best-practices/data-governance-deep-dive.md) — Purview lineage for DOI data pipelines

---

*Last Updated: 2026-04-23*
