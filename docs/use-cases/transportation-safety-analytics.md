---
hero: assets/heroes/manufacturing.svg
hero_alt: DOT/FAA transportation safety analytics
type: feature
---
# Transportation Safety Analytics

> Leveraging Microsoft Fabric to analyze aviation incident patterns, airline on-time performance, and surface transportation crash data using publicly available DOT, FAA, NTSB, and NHTSA datasets.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy transportation-safety-analytics
    python -m scripts.demo_deploy validate transportation-safety-analytics
    python -m scripts.demo_deploy local-run transportation-safety-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Transportation Safety Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_dot_carrier_performance`, `gold_dot_safety_analytics`, `gold_dot_airport_metrics`, a report, and a published Data Agent. The report has four pages: Overview, Why, Safety and Worklist.

> **Scope note: shipped versus illustrative.** The repository ships a working Bronze/Silver/Gold pipeline for DOT/FAA aviation data: flight operations, safety incidents and airport traffic (`notebooks/bronze/08_bronze_dot_faa.py`, `notebooks/silver/08_silver_dot_faa.py`, `notebooks/gold/08_gold_dot_faa_analytics.py`). The ASRS narrative trends, FARS highway crash analytics, NTSB investigations and weather and emissions correlations on this page are **proposed methodology**. Their PySpark samples read and write illustrative `example_` tables that no notebook creates. See [Table Inventory](#table-inventory) for what exists.

---

## Executive Summary

Transportation safety oversight in the United States spans multiple agencies under the Department of Transportation umbrella. The Federal Aviation Administration (FAA) oversees aviation safety and airspace management, the National Transportation Safety Board (NTSB) investigates accidents across all transportation modes, the Bureau of Transportation Statistics (BTS) tracks airline operational performance, and the National Highway Traffic Safety Administration (NHTSA) maintains the most comprehensive motor vehicle crash fatality database in the world. Each agency publishes rich, publicly available datasets — yet cross-agency analysis remains rare because these systems were never designed to interoperate.

Microsoft Fabric's unified analytics platform eliminates this fragmentation by bringing aviation incident reports, airline delay data, crash fatality statistics, and weather observations into a single lakehouse with medallion architecture. The result is a transportation safety intelligence layer that enables:

- **Aviation incident trend analysis** correlating NASA ASRS voluntary reports with NTSB accident investigations to identify emerging risk patterns before they become fatal events
- **Airline operational reliability scoring** using BTS on-time performance data to rank carriers, routes, and airports by delay severity and cancellation rates
- **Surface transportation crash analytics** leveraging NHTSA FARS data to model fatality risk by geography, time of day, vehicle type, and contributing factors
- **Cross-modal safety correlation** linking aviation weather delays to surface crash spikes during the same storm systems, enabling coordinated safety response

This use case demonstrates how the Supercharge Microsoft Fabric POC's PySpark notebooks, Delta Lake storage, and Power BI visualizations apply to transportation safety analytics using real, publicly available data sources.

---

## Data Sources

### Primary Sources

| Source | Agency | URL | Data Available |
|--------|--------|-----|----------------|
| Aviation Safety Reporting System (ASRS) | NASA/FAA | https://asrs.arc.nasa.gov | Voluntary confidential incident reports from pilots, controllers, mechanics — 1.9M+ reports since 1976 |
| Airline On-Time Performance | BTS | https://transtats.bts.gov/Tables.asp?QO_VQ=EFD | Flight-level delay, cancellation, and diversion data for all U.S. carriers — 12M+ records/year |
| Fatality Analysis Reporting System (FARS) | NHTSA | https://crashstats.nhtsa.dot.gov/Api/Public/ViewApis | Census of all fatal motor vehicle crashes in the U.S. since 1975 — 30K-40K fatalities/year |
| NTSB Aviation Accident Database | NTSB | https://data.ntsb.gov/avdata | Investigated aviation accidents and incidents with probable cause determinations |
| FAA Accident & Incident Data | FAA | https://www.asias.faa.gov/pls/apex/f?p=100:1 | FAA-reported accidents, incidents, and enforcement actions |

### Supporting Sources

| Source | Agency | URL | Use In Analytics |
|--------|--------|-----|------------------|
| NOAA Integrated Surface Data | NOAA | https://www.ncei.noaa.gov/products/land-based-station/integrated-surface-database | Weather conditions at incident time/location for causal correlation |
| FAA Operations Network (OPSNET) | FAA | https://aspm.faa.gov/opsnet/sys/main.asp | Airport operations counts, delay causes by facility |
| BTS National Transportation Statistics | BTS | https://www.bts.gov/topics/national-transportation-statistics | Historical trend data across all modes |
| FHWA Highway Statistics | FHWA | https://www.fhwa.dot.gov/policyinformation/statistics.cfm | Vehicle miles traveled, road infrastructure context |
| EPA Air Quality System | EPA | https://aqs.epa.gov/aqsweb/airdata/download_files.html | Airport-area air quality for emissions analysis |
| GIS Transportation Data | BTS | https://data-usdot.opendata.arcgis.com | Geospatial layers for airports, roads, transit systems |

---

## Aviation Incident Trend Analysis

### Background

The NASA Aviation Safety Reporting System (ASRS) is the world's largest voluntary confidential safety reporting program. Pilots, air traffic controllers, flight attendants, and maintenance technicians submit reports describing safety-related events without fear of enforcement action. This dataset is uniquely valuable because it captures near-miss events and systemic hazards that never appear in accident databases. The ASRS database contains over 1.9 million reports since 1976, categorized by event type, contributing factors, aircraft type, and flight phase.

Analyzing ASRS report trends over time reveals shifts in the aviation safety landscape — from the rise of runway incursion reports in the 2000s to the recent increase in unmanned aircraft system (UAS) encounter reports.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Aviation Incident Trend Analysis
# MAGIC Analyze ASRS incident reports by category, severity, and temporal patterns.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Load ASRS incident data from bronze layer
df_asrs = spark.read.format("delta").load(
    "Tables/example_dot_asrs_incidents"
)

# Parse report date and extract temporal features
df_asrs_enriched = (
    df_asrs
    .withColumn("report_date", F.to_date("report_date_str", "yyyy-MM-dd"))
    .withColumn("report_year", F.year("report_date"))
    .withColumn("report_month", F.month("report_date"))
    .withColumn("report_quarter", F.quarter("report_date"))
    .filter(F.col("report_year") >= 2015)
)

# Aggregate incident counts by category and year
df_incident_trends = (
    df_asrs_enriched
    .groupBy("report_year", "event_type", "contributing_factor_primary")
    .agg(
        F.count("*").alias("incident_count"),
        F.countDistinct("report_id").alias("unique_reports"),
        F.countDistinct("aircraft_type").alias("aircraft_types_involved")
    )
    .orderBy("report_year", F.desc("incident_count"))
)

# Calculate year-over-year change using window functions
window_yoy = Window.partitionBy("event_type").orderBy("report_year")
df_incident_trends = df_incident_trends.withColumn(
    "yoy_change_pct",
    F.round(
        (F.col("incident_count") - F.lag("incident_count").over(window_yoy))
        / F.lag("incident_count").over(window_yoy) * 100, 2
    )
)

# Identify top emerging risk categories (fastest-growing incident types)
df_emerging_risks = (
    df_incident_trends
    .filter(F.col("report_year") == 2024)
    .filter(F.col("yoy_change_pct") > 10)
    .orderBy(F.desc("yoy_change_pct"))
    .limit(10)
)

display(df_emerging_risks)

# Write to silver layer
df_incident_trends.write.format("delta").mode("overwrite").saveAsTable(
    "lh_silver.example_dot_asrs_incident_trends"
)
```

---

## Airline On-Time Performance Analysis

### Background

The Bureau of Transportation Statistics (BTS) collects on-time performance data from all U.S. air carriers with at least one percent of total domestic scheduled passenger revenue. This dataset covers every domestic flight operated by reporting carriers — approximately 12 million flight records per year. Each record includes scheduled and actual departure/arrival times, delay causes (carrier, weather, NAS, security, late aircraft), cancellation reasons, and diversion indicators.

This data enables granular analysis of airline reliability, airport congestion patterns, and the cascading effects of delays through hub-and-spoke networks. The five FAA-defined delay categories allow attribution of delay minutes to specific root causes.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Airline Delay Pattern Analysis
# MAGIC Analyze BTS on-time performance by carrier, airport, and delay cause.

# COMMAND ----------

from pyspark.sql import functions as F

# Load BTS on-time performance data
df_flights = spark.read.format("delta").load(
    "Tables/bronze_dot_flight_ops"
)

# Calculate delay metrics per carrier per month
df_carrier_performance = (
    df_flights
    .filter(F.col("year") >= 2020)
    .groupBy("year", "month", "reporting_airline", "reporting_airline_name")
    .agg(
        F.count("*").alias("total_flights"),
        F.sum(F.when(F.col("dep_del15") == 1, 1).otherwise(0)).alias("delayed_flights"),
        F.sum(F.when(F.col("cancelled") == 1, 1).otherwise(0)).alias("cancelled_flights"),
        F.sum(F.when(F.col("diverted") == 1, 1).otherwise(0)).alias("diverted_flights"),
        F.avg("arr_delay_minutes").alias("avg_arrival_delay_min"),
        F.sum("carrier_delay").alias("total_carrier_delay_min"),
        F.sum("weather_delay").alias("total_weather_delay_min"),
        F.sum("nas_delay").alias("total_nas_delay_min"),
        F.sum("security_delay").alias("total_security_delay_min"),
        F.sum("late_aircraft_delay").alias("total_late_aircraft_delay_min")
    )
)

# Compute on-time performance rate and reliability score
df_carrier_performance = (
    df_carrier_performance
    .withColumn(
        "on_time_pct",
        F.round((F.col("total_flights") - F.col("delayed_flights") - F.col("cancelled_flights"))
                / F.col("total_flights") * 100, 2)
    )
    .withColumn(
        "cancellation_rate_pct",
        F.round(F.col("cancelled_flights") / F.col("total_flights") * 100, 2)
    )
    .withColumn(
        "reliability_score",
        F.round(
            F.col("on_time_pct") * 0.6
            + (100 - F.col("cancellation_rate_pct")) * 0.3
            + F.least(F.lit(100), F.lit(100) - F.col("avg_arrival_delay_min")) * 0.1,
            2
        )
    )
)

# Airport congestion analysis — top 30 busiest airports
df_airport_delays = (
    df_flights
    .filter(F.col("year") == 2024)
    .groupBy("origin", "origin_city_name")
    .agg(
        F.count("*").alias("departures"),
        F.avg("dep_delay_minutes").alias("avg_dep_delay"),
        F.percentile_approx("dep_delay_minutes", 0.95).alias("p95_dep_delay"),
        F.sum(F.when(F.col("cancelled") == 1, 1).otherwise(0)).alias("cancellations")
    )
    .orderBy(F.desc("departures"))
    .limit(30)
)

display(df_airport_delays)

# Write to silver layer
df_carrier_performance.write.format("delta").mode("overwrite").saveAsTable(
    "lh_silver.example_dot_carrier_performance"
)
```

---

## Surface Transportation Crash Analytics

### Background

The Fatality Analysis Reporting System (FARS) is a nationwide census of all police-reported fatal motor vehicle crashes in the United States. Maintained by NHTSA since 1975, FARS contains data on over 1.8 million fatal crashes and 2 million fatalities. Every record includes crash circumstances (time, location, weather, road type), vehicle information (make, model, year, damage), and person-level data (age, sex, restraint use, alcohol involvement, injury severity).

FARS data reveals critical patterns: rural roads account for a disproportionate share of fatalities despite lower traffic volumes, alcohol-impaired driving fatalities spike on weekends and holidays, and pedestrian/cyclist fatalities have been rising steadily since 2009. Combining FARS with highway vehicle miles traveled (VMT) data from FHWA yields fatality rates that normalize for exposure.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # NHTSA FARS Crash Fatality Analytics
# MAGIC Analyze fatal crash patterns by geography, time, and contributing factors.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Load FARS accident-level data
df_crashes = spark.read.format("delta").load(
    "Tables/example_dot_fars_accidents"
)

# Load FARS person-level data for impairment and restraint analysis
df_persons = spark.read.format("delta").load(
    "Tables/example_dot_fars_persons"
)

# Crash severity and temporal analysis
df_crash_analysis = (
    df_crashes
    .filter(F.col("year") >= 2018)
    .withColumn("crash_hour", F.col("hour").cast("int"))
    .withColumn("is_weekend", F.when(
        F.dayofweek("crash_date").isin(1, 7), True
    ).otherwise(False))
    .withColumn("is_nighttime", F.when(
        (F.col("crash_hour") >= 20) | (F.col("crash_hour") <= 5), True
    ).otherwise(False))
    .groupBy("year", "state_name", "is_weekend", "is_nighttime")
    .agg(
        F.count("*").alias("fatal_crashes"),
        F.sum("fatals").alias("total_fatalities"),
        F.sum(F.when(F.col("drunk_dr") > 0, 1).otherwise(0)).alias("alcohol_involved_crashes"),
        F.avg("fatals").alias("avg_fatalities_per_crash")
    )
)

# Impairment analysis from person-level data
df_impairment = (
    df_persons
    .filter(F.col("year") >= 2018)
    .filter(F.col("per_typ") == 1)  # Drivers only
    .groupBy("year", "state_name")
    .agg(
        F.count("*").alias("total_drivers_in_fatal_crashes"),
        F.sum(F.when(F.col("drinking") == 1, 1).otherwise(0)).alias("drinking_drivers"),
        F.sum(F.when(F.col("drugs") == 1, 1).otherwise(0)).alias("drug_positive_drivers"),
        F.sum(F.when(F.col("rest_use").isin(0, 7, 8), 1).otherwise(0)).alias("unrestrained_drivers")
    )
    .withColumn(
        "impaired_driving_pct",
        F.round(F.col("drinking_drivers") / F.col("total_drivers_in_fatal_crashes") * 100, 2)
    )
)

# Fatality rate per 100M VMT by state (requires FHWA VMT join)
df_fatality_rates = (
    df_crash_analysis
    .groupBy("year", "state_name")
    .agg(F.sum("total_fatalities").alias("annual_fatalities"))
)

display(df_crash_analysis.orderBy("year", F.desc("total_fatalities")))

# Write to gold layer
df_crash_analysis.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.example_dot_crash_fatality_analysis"
)
df_impairment.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.example_dot_driver_impairment_analysis"
)
```

---

!!! note "Deployment environment (US Government)"
    As of December 2026, eligible GCC organizations can run this use case in Commercial Fabric (FedRAMP High authorized; signed amendment required; GCC commitments such as data residency and personnel screening do not apply). Fabric in GCC High (US Gov Virginia and US Gov Texas, feature subset) is FedRAMP High under assessment. DoD impact levels are not announced. Choosing an environment is the customer's compliance determination; see [Fabric in US Government clouds](../features/fabric-us-government.md).

## Analytical Design and Acceptance Criteria

### Decision Scope and Evidence Boundaries

Use this analysis to prioritize investigations, compare operational performance, and identify data quality problems. Do not interpret a dashboard rank as a determination that a carrier, airport, road, or driver is unsafe. Operational reliability and safety are different outcomes: a cancellation can be the correct safety decision in hazardous conditions. A composite that penalizes cancellations therefore measures a service outcome, not willingness or ability to operate safely. Keep safety findings and service-performance rankings on separate report pages with distinct definitions and accountable owners.

Start each investigation with a written decision question. An airport operations manager can ask whether winter departure disruption increased relative to comparable winter months after accounting for scheduled departures. A highway analyst can ask whether the fatality rate changed after accounting for vehicle miles traveled. Neither question is answered by finding that the raw event count rose. Document the intended action alongside the question: inspect a scheduling process, commission a corridor study, or review reporting coverage. This keeps an exploratory association from becoming an unsupported enforcement recommendation.

The snippets in this document are teaching sketches, not a validated transportation data product. Their field names assume a normalized input schema rather than guaranteeing compatibility with an agency download. The implementation inventory below is a proposed design, not evidence that every named notebook or table has been deployed. Map fields against the selected source release and implement the acceptance cases below before adopting an example. A successful Spark job establishes that a computation ran; it does not establish that the resulting statistic measures the intended outcome.

### Source Contracts and Revision Handling

Create a source manifest for each acquisition. Include the publisher, dataset product, release identifier, retrieval timestamp, publication date when available, reporting period, source URL, file checksum, and record count. Preserve downloaded source files alongside parsed Delta records so a parser correction does not require guessing what an agency published previously. Retain original categorical codes and strings in Bronze. Silver owns type conversion, codebook mapping, record selection, and duplicate resolution, with rejected records counted and available for diagnosis. A failed parse must not silently become a missing observation.

Do not collapse publication time into event time. An accident can occur in one year, enter an initial release later, and receive a revised investigation finding afterward. A historical report needs an explicit choice between an as-published view and a latest-revised view. The first supports reproducing an earlier decision; the second supports current analysis. Record which view each report uses. When a source replaces a release, ingest the replacement as a new acquisition and rebuild affected outputs rather than silently changing the evidence behind an exported chart.

ASRS submissions, investigated accidents, scheduled flights, and fatal crashes are different observation units. Preserve that distinction in names and metadata. One ASRS submission is not necessarily one independently observed incident, and a voluntary reporting program is not a census of aviation hazards. Several people can describe the same event; some events receive no submission. Similarly, FARS describes fatal crashes under its inclusion criteria, not all road incidents. Its person records describe people involved in those crashes, not a representative sample of all drivers on the road.

Inspect geographic and temporal coverage before calculating a trend. An incomplete latest year must not be compared with a complete preceding year without a matched-period restriction. A carrier entering or leaving the reporting population can change aggregate reliability even if every continuing carrier performs identically. Publish a coverage table containing expected periods, received periods, eligible entities, excluded records, and unresolved fields. Use this table as a publication gate, not as an appendix consulted only after someone questions a result. Identify source revisions separately from changes in underlying transportation activity.

### Aviation Reports: Reporting Activity Is Not Hazard Frequency

An increase in ASRS submissions can reflect hazard occurrence, reporting awareness, participation, classification practice, or the mix of flight operations. Present report counts as reporting activity unless a defensible exposure denominator and stable reporting process support a stronger interpretation. Dividing voluntary reports by departures provides contextual normalization, but does not turn the result into a measured incident probability. Reports and departures must cover compatible operations, locations, and periods even for that limited comparison. Explain any mismatch rather than presenting a precise rate with an unsuitable denominator.

The aggregation grain must match the year-over-year window. The earlier sketch groups by year, event type, and primary contributing factor. A window partitioned only by event type can compare two contributing factors within the same year instead of consecutive years for the same series. Partition by both classification fields, then ensure each partition has at most one row per year. If the intended output is a category-level trend, aggregate away the factor before applying the window. A convenient expression should not accidentally determine the analytical question.

Missing years require an explicit calendar join. A lag returns the preceding row, which can be several years earlier when records are absent. Distinguish an observed zero from unavailable coverage; filling every missing year with zero creates artificial declines and rebounds. Calculate a one-year percentage change only when the preceding calendar year is present and its denominator is positive. Show the absolute count change beside the percentage, and identify comparisons that are not computable rather than replacing them with a plausible-looking zero. Preserve the coverage flag through the semantic model.

Consider a hypothetical category rising from two reports to four while another rises from two hundred to two hundred forty. The first grows by one hundred percent but adds only two submissions; the second grows by twenty percent and adds forty. Neither is automatically the greater safety priority. Review event severity, exposure, narrative themes, coverage, and uncertainty. A ten-percent growth screen is an illustrative triage threshold, not an agency standard. Choose thresholds with the safety reviewer and test their sensitivity before turning the screen into a recurring worklist.

Keep narrative analysis auditable. Retain the source report identifier, classification version, and reviewer explanation for any merged theme. A keyword such as runway does not distinguish an incursion from a routine location reference. Manually review positive and negative classifications and record disagreement. Do not attempt to reverse anonymization or link public narrative details to individual reporters. If a theme needs investigation, route aggregate evidence and source references through the appropriate safety review process rather than identifying a person from contextual clues. Public availability does not eliminate reidentification concerns.

### Airline Reliability: Define the Flight Population First

Choose a primary reliability definition before implementing a percentage. Arrival punctuality requires arrival status and an arrival-delay threshold; a departure-delay flag measures a different outcome. The earlier carrier sketch uses a departure flag, so its output must not be presented as the percentage arriving on time. The later DAX sketch counts carrier-month rows above a threshold, which is another distinct metric. Neither measures official arrival on-time performance. Build flight-level status counts first, then publish a ratio whose numerator and denominator are stated next to the visual.

Separate two views. The scheduled-service view divides on-time completed flights by scheduled eligible flights, showing disruption including cancellations. The completed-flight view divides on-time completed flights by eligible completed flights with a usable arrival outcome. Report cancellation, diversion, and unknown-outcome counts separately. Decide how diversions are treated using the selected source product's definitions; do not assume all diverted flights have the same arrival-data semantics. Keep source exclusions and status precedence consistent across numerator and denominator. A flight must not enter two mutually exclusive status categories through overlapping flags.

For a worked acceptance example, suppose one hundred scheduled eligible flights include seventy on-time completions, twenty late completions, five cancellations, three diversions, and two unresolved outcomes. Under a mutually exclusive classification excluding diversions from the completed-flight view, the scheduled-service percentage is seventy percent and completed-flight punctuality is seventy divided by ninety, approximately seventy-seven point eight percent. Unknown outcomes remain visible rather than being counted as on time. This example defines a local measurement contract, not a replacement for the publisher's methodology. Its value is that reviewers can calculate the expected answer independently.

Aggregate counts before calculating rates. If one carrier-month has nine on-time flights out of ten and another has ten out of one hundred, the combined result is nineteen out of one hundred ten, approximately seventeen point three percent. Averaging ninety percent and ten percent produces fifty percent, giving a small month the same influence as a large one. Apply the same discipline to delay averages by preserving a delay sum and eligible observation count. Percentiles cannot be combined by averaging monthly percentiles; recompute them from eligible detail or a documented mergeable approximation.

A composite score adds a policy choice on top of these measurements. The illustrative sixty/thirty/ten weights are not validated coefficients. Delay minutes are not inherently on the same scale as percentages, and the existing sketch does not bound negative results for very long delays. Before using a score, define a bounded transformation, missing-component behavior, minimum coverage, and agreed weights. Publish component metrics beside the score and compare rankings under alternative weights. If small weight changes reverse a decision, present the components rather than a definitive league table.

### Highway Outcomes: Preserve Denominators and Join Grain

Separate crash counts, fatality counts, vehicle counts, and person counts. A crash with two vehicles and four people remains one crash. Joining raw vehicle and person tables independently to the crash table can multiply records and inflate fatalities. Define keys using the release codebook, including year where identifiers repeat across releases. Aggregate each child table to the crash key before joining crash-level features, or retain separate person and vehicle fact tables. Test that the crash fact remains unique after enrichment and that fatalities do not increase merely because attributes were joined.

Unknown categorical codes are not ordinary numerical values. An unknown hour must not become a nighttime observation because its code exceeds twenty. Validate hours against the permitted clock range before classifying them, retaining an unknown-time category. Interpret restraint, alcohol, and drug fields using the relevant year's documentation; code meanings and collection completeness can vary. A missing test is not a negative test. A recorded-drinking proportion among drivers in fatal crashes is not impaired-driving prevalence among all drivers, nor is it interchangeable with an official alcohol-impaired fatality estimate.

The earlier variable named `df_fatality_rates` only totals fatalities; it does not yet join exposure or calculate a rate. Align annual fatalities with the appropriate annual vehicle-miles-traveled estimate, verify units, and calculate fatalities divided by miles multiplied by one hundred million. If a state has three hundred fatalities over thirty billion miles, the illustrative rate is one fatality per one hundred million miles. Store the denominator release and revision status alongside the numerator so subsequent FHWA revisions can be reconciled. Make the exposure unit part of the schema contract.

An annual statewide denominator cannot support every report filter. Filtering fatalities to nighttime or a road type while retaining all statewide miles produces a share of statewide exposure, not a nighttime or road-type-specific fatality rate. Disable unsupported slices or label results precisely until matching exposure exists. Missing or zero exposure should produce an unavailable rate and a quality flag, not zero fatalities per mile. At small geographic scales, accompany rates with counts and uncertainty assessments so a single event does not masquerade as a stable ranking.

### Cross-Domain Studies: Match Place, Time, and Exposure

The cross-domain sketches below describe hypotheses, not validated studies. The weather sketch mixes monthly storm counts with annual fatalities and contains an ambiguous year condition. Repeating an annual outcome across twelve monthly observations exaggerates the effective sample and cannot estimate a monthly response. Start from a common grain such as state-month, verify uniqueness on both sides, and join on explicit common keys. The carrier-month table lacks airport or state detail, so it cannot establish a local aviation-weather relationship without a compatible flight or airport-level source.

Build a complete geographic-period panel before attaching weather features. Otherwise an inner join can exclude quiet periods with no storm record and retain only exposed observations. Distinguish no recorded storm from missing coverage. Associate observations using a documented location rule and time window, keeping local time, UTC, and daylight-saving transitions explicit. A report published after an event is not a feature available for a forecast issued before that event. Record event time and availability time when evaluating predictive performance. Count unmatched locations and time periods before interpreting any association.

The airport-emissions sketch joins only on year, pairing airports with unrelated counties. Replace that design with an airport-to-monitor crosswalk containing distance, monitor identity, active dates, and the spatial selection rule. Compare plausible matching radii and inspect unmatched airports. Consider wind, season, road traffic, industry, and monitor coverage before attributing a pollutant pattern to airport operations. A county mean is contextual evidence; it does not measure an airport's isolated emissions contribution. Never interpret a broad geographic association as a quantified source-apportionment result or sufficient grounds for enforcement.

During severe weather, exposure also changes: people cancel trips, flights are grounded, and road use falls. A lower crash count can coexist with a higher risk per trip. Analyze counts and compatible exposure separately, documenting unavailable denominators. Inspect outliers and seasonal structure before fitting a model. For predictive evaluation, hold out later periods and, where appropriate, entire locations. Randomly splitting repeated observations from the same storm across training and testing creates an unrealistically easy evaluation. Compare models with a seasonal baseline before attributing improvement to complex features.

### Publication Gates and Operational Handoff

Treat these acceptance scenarios as requirements to implement against fixtures and source extracts, not tests already executed by this document. Replay a source release and confirm curated business-key counts do not grow. Add two people to one crash and confirm crash and fatality totals remain unchanged. Supply an unknown hour and confirm it stays outside day and night counts. Remove a prior calendar year and confirm year-over-year growth becomes unavailable. Give a state missing exposure and confirm that its rate is blank with an explanation rather than zero.

Test report behavior as well as tables. The unequal carrier-month example must produce a ratio of summed flight counts. A cancellation-only selection must not yield perfect punctuality through missing arrival values. An airport without a matched monitor must remain distinguishable from one with low observed pollution. A corrected annual release must update the latest-revised view while preserving reproducibility of the earlier publication. Record expected values, actual results, source versions, and the person approving each exception. A checklist without recorded evidence is not a completed acceptance test.

Use the existing medallion design to separate responsibilities: preserve acquisition evidence in Bronze, validate and conform in Silver, and publish decision-specific aggregates in Gold. Some legacy inventory names place aggregates in Silver; names alone do not establish validation or layer suitability. Agree the intended contract before deployment and avoid another competing definition of a shared metric. Expose curated Gold outputs through the approved semantic model, with eligible populations, coverage, and exclusions documented. Direct Lake is a consumption choice, not a substitute for quality checks or semantic reconciliation.

Assign a data owner, technical operator, and analytical reviewer. On acquisition failure, retain the last accepted publication with a stale-data indicator rather than replacing it with a partial month. On codebook changes, stop affected transformations and review unmapped values. On a statistical alert, attach the count, denominator, comparison period, and source lineage to the review request. The human reviewer decides whether investigation is warranted; the pipeline records that decision without implying that an automated signal established causation, individual fault, or regulatory noncompliance. Retain the decision and its supporting release identifiers together.

## Implementation in Fabric

### Table Inventory

The repository ships one Bronze, one Silver and one Gold notebook for DOT/FAA aviation data. Together they write these tables, which the demo manifest loads into the three lakehouses.

| Layer | Table | Source | Description |
|-------|-------|--------|-------------|
| Bronze | `bronze_dot_flight_ops` | BTS | Flight-level operation records: carrier, route, delays by cause, cancellations and diversions |
| Bronze | `bronze_dot_safety` | FAA / ASRS | Safety incident reports with severity and type |
| Bronze | `bronze_dot_traffic_stats` | FAA | Airport traffic statistics: passengers, operations and cargo |
| Silver | `silver_dot_flight_performance` | `bronze_dot_flight_ops` | Validated flights with IATA/ICAO airport codes, delay categories (on-time, delayed, severely delayed), standardised carrier names and FAA region |
| Silver | `silver_dot_safety_enriched` | `bronze_dot_safety`, flights | Safety incidents enriched and correlated with flight context, with data quality scores |
| Gold | `gold_dot_carrier_performance` | `silver_dot_flight_performance` | Monthly carrier performance: on-time, cancellation and diversion rates, delays by cause and a `performance_tier` |
| Gold | `gold_dot_safety_analytics` | `silver_dot_safety_enriched` | Monthly incidents by severity and type, incident rate per 100,000 departures, bird strikes and a `severity_trend` |
| Gold | `gold_dot_airport_metrics` | traffic stats, flights, safety | Airport passengers, operations, on-time rate and safety incidents with ranks and an `airport_size_tier` |

The Gold notebook also builds route-level and FAA-region delay summaries in memory, but only the three tables above are written. ASRS narrative trends, FARS highway crash data, NTSB investigations, OPSNET and the weather correlation described on this page are not ingested by any notebook. They are **suggested extensions**, and their samples read and write illustrative `example_` tables.

### Notebook Sequence

1. `notebooks/bronze/08_bronze_dot_faa.py`: ingest flight operations, safety incidents and airport traffic statistics from generator parquet (`Files/output/bronze_dot_*.parquet`) into the three Bronze tables, overwriting on each run.
2. `notebooks/silver/08_silver_dot_faa.py`: validate airport codes, categorise delays, standardise carrier names, correlate flights with safety incidents, enrich with FAA region, score data quality and write `silver_dot_flight_performance` and `silver_dot_safety_enriched`.
3. `notebooks/gold/08_gold_dot_faa_analytics.py`: three sections (carrier performance, safety analytics and airport metrics), each writing one Gold table.

---

## Power BI Visualizations

### Recommended Visuals

| Page | Visual Type | Table and columns | Purpose |
|------|-------------|-------------------|---------|
| Aviation Safety Overview | Line chart + bar overlay | `gold_dot_safety_analytics`: `incident_period`, `total_incidents`, `critical_incidents` | Incident volume and severity over time |
| Aviation Safety Overview | Stacked column | `gold_dot_safety_analytics`: `bird_strikes`, `runway_incursions`, `turbulence_events`, `mechanical_failures` | Relative frequency of incident types |
| Airline Performance | Heatmap matrix | `gold_dot_carrier_performance`: `carrier_name_std` x `report_period`, `on_time_rate` | Compare carrier reliability seasonally |
| Airline Performance | Scatter plot | `gold_dot_carrier_performance`: `avg_arrival_delay_min` against `cancellation_rate` | Identify worst-performing carriers |
| Airport Operations | Bar chart | `gold_dot_airport_metrics`: `airport_name`, `total_operations`, `airport_otp_rate` | Busiest airports and their on-time rate |
| Airport Operations | Stacked bar | `gold_dot_carrier_performance`: `carrier_delays`, `weather_delays`, `nas_delays`, `security_delays`, `late_aircraft_delays` | Attribution of delay causes |

Highway safety visuals (fatality rate per 100 million vehicle miles, impairment trends) and cross-modal weather correlation need the suggested-extension tables.

### DAX Measures

The first four measures are defined in the demo manifest. The rest use real columns of the Gold tables.

```dax
Total Flights = SUM(gold_dot_carrier_performance[total_flights])

On-Time Rate =
DIVIDE(
    SUM(gold_dot_carrier_performance[on_time_flights]),
    SUM(gold_dot_carrier_performance[total_flights])
)

Cancelled Flights = SUM(gold_dot_carrier_performance[cancelled_flights])

Total Safety Incidents = SUM(gold_dot_safety_analytics[total_incidents])
```

```dax
// Cancellation Rate recomputed from counts so it is correct at any grain
Cancellation Rate =
DIVIDE(
    SUM(gold_dot_carrier_performance[cancelled_flights]),
    SUM(gold_dot_carrier_performance[total_flights]),
    0
)

// Delay-cause share: weather delays as a share of all delays by cause
Weather Delay Share =
DIVIDE(
    SUM(gold_dot_carrier_performance[weather_delays]),
    SUM(gold_dot_carrier_performance[carrier_delays])
        + SUM(gold_dot_carrier_performance[weather_delays])
        + SUM(gold_dot_carrier_performance[nas_delays])
        + SUM(gold_dot_carrier_performance[security_delays])
        + SUM(gold_dot_carrier_performance[late_aircraft_delays]),
    0
)

// Critical incident share
Critical Incident Share =
DIVIDE(
    SUM(gold_dot_safety_analytics[critical_incidents]),
    SUM(gold_dot_safety_analytics[total_incidents]),
    0
)

// Bird strikes across all airports in context
Bird Strikes = SUM(gold_dot_airport_metrics[bird_strikes])
```

```dax
// Carrier Reliability Score: a weighted composite of on-time and cancellation rates.
// This is an illustrative weighting, not one computed by the Gold notebook.
Carrier Reliability Score =
VAR _ontime = DIVIDE(SUM(gold_dot_carrier_performance[on_time_flights]), SUM(gold_dot_carrier_performance[total_flights]), 0) * 100
VAR _cancel = [Cancellation Rate] * 100
VAR _delay = AVERAGE(gold_dot_carrier_performance[avg_arrival_delay_min])
RETURN
    ROUND(_ontime * 0.6 + (100 - _cancel) * 0.3 + MAX(0, 100 - _delay) * 0.1, 2)
```

---

## Cross-Domain Analysis

### Hypothesis 1: Weather Events Drive Correlated Aviation and Highway Safety Degradation

Severe weather systems simultaneously impact aviation operations (delays, diversions) and highway safety (increased crash fatality rates). By joining NOAA weather event data with BTS delay records and FARS crash data on date and geography, we can quantify the amplification effect of weather on multi-modal transportation risk.

```python
# Cross-domain: DOT × NOAA weather impact correlation
df_weather_events = spark.read.format("delta").load("Tables/bronze_noaa_storm_events")
df_flight_delays = spark.read.format("delta").load("Tables/example_dot_carrier_performance")
df_fatal_crashes = spark.read.format("delta").load("Tables/example_dot_crash_fatality_analysis")

# Join on date and state to correlate weather severity with safety outcomes
df_weather_safety = (
    df_weather_events
    .filter(F.col("event_type").isin("Winter Storm", "Thunderstorm", "Fog", "Ice Storm"))
    .groupBy("year", "month", "state")
    .agg(
        F.count("*").alias("severe_weather_events"),
        F.sum("deaths_direct").alias("weather_direct_deaths")
    )
    .join(
        df_fatal_crashes.groupBy("year", "state_name")
        .agg(F.sum("total_fatalities").alias("highway_fatalities")),
        (F.col("year") == F.col("year")) & (F.col("state") == F.col("state_name")),
        "inner"
    )
)

# Calculate correlation coefficient
correlation = df_weather_safety.stat.corr("severe_weather_events", "highway_fatalities")
print(f"Weather-Highway Fatality Correlation: {correlation:.4f}")
```

### Hypothesis 2: Transportation Emissions Correlate with Airport-Area Air Quality Degradation

Airports with higher operations volumes contribute to localized air quality issues. By joining FAA OPSNET airport operations counts with EPA Air Quality System (AQS) monitoring data for monitors near major airports, we can assess whether aviation activity correlates with elevated PM2.5, NOx, and ozone levels.

```python
# Cross-domain: DOT × EPA airport emissions impact
df_airport_ops = spark.read.format("delta").load("Tables/example_dot_faa_opsnet")
df_air_quality = spark.read.format("delta").load("Tables/bronze_epa_air_quality")

# Join airport operations with nearby air quality monitors
df_airport_emissions = (
    df_airport_ops
    .groupBy("year", "facility_id", "facility_name")
    .agg(F.sum("total_operations").alias("annual_operations"))
    .join(
        df_air_quality
        .filter(F.col("parameter_name") == "PM2.5 - Local Conditions")
        .groupBy("year", "county_name", "state_name")
        .agg(F.avg("arithmetic_mean").alias("avg_pm25")),
        on="year",
        how="inner"
    )
)
```

### Hypothesis 3: Airline Delay Cascades Impact Regional Economic Activity

Chronic airline delays at hub airports may correlate with reduced business travel efficiency and measurable economic effects. By joining BTS delay data with SBA lending activity and BEA regional GDP data, we can explore whether markets served by unreliable air service show different economic indicators.

---


---

## Fabric capability refresh (verified 2026-12-04)

This section adds the Fabric capabilities from the 2026-12-04 capability refresh that apply to crash analytics. It is **authored but not executed in Fabric**: the walkthrough pairs a local simulation on synthetic data with portal steps whose expected observations come from Microsoft Learn. Preview features are labelled preview. Crash data can contain personal details, so examples use synthetic records only.

### Outcome: Let safety analysts correct and annotate crash records, and let the public see a safe view

**Business outcome.** A State DOT safety analyst reviews a flagged crash cluster, corrects a mislocated record or records a review disposition from inside the report, and a separate public-facing view shows only aggregated, de-identified results. Writes are audited and the source of truth stays governed.

- **Translytical task flows (GA)** let a report action call a User Data Function that writes back to a Fabric data store. The Cosmos DB variant article still says public preview, so label that variant preview. Give the function the minimum permissions and validate every input in the function, never only in the report.
- **Scheduled user data functions (preview)** run a function on a schedule, which suits a nightly reconciliation of analyst corrections against the crash fact table.
- **Fabric Apps (public preview)** with the Rayfin SDK provide a backend for a small review application: functions, connectors and file storage (lakehouse reads go through the SQL endpoint; warehouse and SQL database support read and write). It needs the Fabric Apps tenant setting and a capacity or Pro workspace, and Fabric single sign-on applies only after deployment. **Anonymous data access** (preview) needs a tenant setting plus data-model roles, so use it only for the aggregated public view and review the roles before enabling it. Do not expose person-level crash fields anonymously.

**Walkthrough:** [Capability refresh 08: apps and write-back](../tutorials/capability-refresh/data-movement/08-apps-writeback/README.md). Feature pages: [Fabric Apps](../features/fabric-apps.md), [Translytical task flows](../features/translytical-task-flows.md), [User data functions](../features/user-data-functions.md).

**Prerequisites summary.** Capacity or Pro workspace; Fabric Apps and anonymous-access tenant settings enabled by an admin; User Data Function owner permissions (owner-only edit, with a short publish cooldown); a region where user data functions are available.

**Verify.** A write-back changes exactly the intended row and nothing else, an unauthorized user is refused, the scheduled function's run history shows the expected outcome, and an anonymous caller can read the aggregate view but receives a denial for person-level tables. Check schema and permissions, not exact messages.

**Coverage rows:** `dm-apps-rayfin-backend`, `dm-apps-functions-connectors-storage`, `dm-apps-anonymous-access`, `dm-translytical-task-flows`, `dm-udf-scheduled`.

## Microsoft Published Resources

| Resource | URL | Relevance |
|----------|-----|-----------|
| Azure IoT Reference Architecture | https://learn.microsoft.com/en-us/azure/architecture/reference-architectures/iot | Reference pattern for real-time transportation telemetry ingestion via Fabric Eventstreams |
| Microsoft Fabric Security White Paper | https://learn.microsoft.com/en-us/fabric/security/security-overview | Security framework for handling PII in crash victim data and confidential ASRS reports |
| Cloud-Scale Analytics with Microsoft Fabric | https://learn.microsoft.com/en-us/fabric/get-started/microsoft-fabric-overview | Architecture guidance for building enterprise-scale transportation analytics |
| Power BI Embedded Analytics White Paper | https://learn.microsoft.com/en-us/power-bi/developer/embedded/embedded-analytics-power-bi | Embedding transportation safety dashboards in agency portals and public-facing sites |
| Medallion Architecture in Fabric | https://learn.microsoft.com/en-us/fabric/onelake/onelake-medallion-lakehouse-architecture | Best practice for Bronze/Silver/Gold layering of transportation safety data |
| Azure for Government Documentation | https://learn.microsoft.com/en-us/azure/azure-government/documentation-government-overview-wwps | FedRAMP compliance requirements for DOT/FAA data processing in government cloud |

---

## Published References

| Reference | URL | Description |
|-----------|-----|-------------|
| NASA ASRS Database Online | https://asrs.arc.nasa.gov/search/database.html | Searchable database of 1.9M+ voluntary aviation safety reports |
| BTS Airline On-Time Statistics | https://transtats.bts.gov/OT_Delay/OT_DelayCause1.asp | Monthly reporting of flight delays by cause for all U.S. carriers |
| NHTSA FARS Encyclopedia | https://www-fars.nhtsa.dot.gov/Main/index.aspx | Interactive query tool for fatal crash data 1994-present |
| NHTSA FARS API | https://crashstats.nhtsa.dot.gov/Api/Public/ViewApis | RESTful API access to FARS data products |
| NTSB Aviation Accident Database | https://data.ntsb.gov/avdata | Downloadable aviation accident investigation data |
| BTS TranStats | https://transtats.bts.gov | Portal for all Bureau of Transportation Statistics datasets |
| FAA ASIAS (Aviation Safety Information Analysis and Sharing) | https://www.asias.faa.gov | FAA's safety data integration and analysis system |
| FHWA Highway Statistics Series | https://www.fhwa.dot.gov/policyinformation/statistics.cfm | Annual vehicle miles traveled and road infrastructure data |

---

## Related Documentation

- [Federal Justice Analytics](federal-justice-analytics.md) — DOJ law enforcement analytics patterns
- [Antitrust Analytics](antitrust-analytics.md) — DOJ market concentration and enforcement analysis
- [NOAA Weather Notebooks](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/notebooks/bronze/14_bronze_noaa.py) — Weather data ingestion for cross-domain correlation
- [EPA Air Quality Notebooks](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/notebooks/bronze/15_bronze_epa.py) — Air quality data for emissions analysis
- [Medallion Architecture Deep Dive](../best-practices/medallion-architecture-deep-dive.md) — Bronze/Silver/Gold layering patterns
- [Real-Time Intelligence](../features/real-time-intelligence.md) — Eventstream patterns for streaming transportation telemetry
- [Network Security Best Practices](../best-practices/network-security.md) — Securing PII in crash victim data

---

*Last Updated: 2026-04-23*
