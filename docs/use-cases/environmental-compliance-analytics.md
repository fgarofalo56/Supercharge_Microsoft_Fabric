---
hero: assets/heroes/energy-utilities.svg
hero_alt: Environmental compliance + EPA AQI
type: feature
---
# Environmental Compliance Analytics

> Leveraging Microsoft Fabric to unify EPA air quality monitoring, toxic release tracking, enforcement compliance, and greenhouse gas reporting into a single analytical platform for environmental risk assessment and regulatory intelligence.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy environmental-compliance-analytics
    python -m scripts.demo_deploy validate environmental-compliance-analytics
    python -m scripts.demo_deploy local-run environmental-compliance-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Environmental Compliance Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_epa_air_quality_index`, `gold_epa_facility_risk`, `gold_epa_water_compliance`, `gold_epa_environmental_scorecard`, a report, and a published Data Agent. The report has four pages: Overview, Media, Why and Worklist.

> **Scope note: shipped versus illustrative.** The repository ships a working Bronze/Silver/Gold pipeline for EPA air quality, toxic releases and drinking water (`notebooks/bronze/15_bronze_epa.py`, `notebooks/silver/15_silver_epa.py`, `notebooks/gold/15_gold_epa_analytics.py`). ECHO enforcement scoring, GHGRP emissions intensity, census-tract environmental justice and the cross-agency (USDA, DOI, DOJ) joins on this page are **proposed methodology**. Their PySpark and SQL samples read and write illustrative `example_` tables that no notebook creates, and the column names in them are placeholders. Check [Table Inventory](#table-inventory) for what exists.

---

## Executive Summary

The U.S. Environmental Protection Agency (EPA) manages one of the most complex regulatory data ecosystems in the federal government. Air quality monitoring stations generate millions of hourly observations through the Air Quality System (AQS), while the Toxics Release Inventory (TRI) tracks billions of pounds of chemical releases from over 21,000 facilities annually. Enforcement compliance data in ECHO spans hundreds of thousands of regulated facilities under the Clean Air Act, Clean Water Act, and RCRA, and the Greenhouse Gas Reporting Program (GHGRP) captures emissions from facilities representing roughly 85% of U.S. greenhouse gas output. These datasets are currently siloed across separate EPA systems with incompatible schemas, inconsistent update schedules, and no unified analytical layer.

Microsoft Fabric transforms EPA environmental compliance analysis by providing a lakehouse architecture that unifies these disparate data streams into a single analytical platform. The medallion architecture enables raw ingestion of AQS sensor readings, TRI facility reports, ECHO compliance records, SDWIS water system violations, and GHGRP emissions data at the Bronze layer, cleansing and standardization at the Silver layer, and business-ready KPIs at the Gold layer. This use case demonstrates how:

- **Real-time Air Quality Index (AQI) calculation** from hourly pollutant readings across 4,000+ monitoring stations nationwide
- **Toxic release trend analysis** identifying facilities with increasing chemical discharge patterns over multi-year windows
- **Compliance violation scoring** that aggregates enforcement actions across all EPA programs into a unified facility risk profile
- **Emissions intensity benchmarking** normalizing greenhouse gas output by industry sector, revenue, and production volume

---

## Data Sources

### Primary Sources

| Source | Agency | URL | Data Available |
|--------|--------|-----|----------------|
| Air Quality System (AQS) API | EPA | https://aqs.epa.gov/data/api | Hourly/daily/annual criteria pollutant measurements from 4,000+ stations |
| Toxics Release Inventory (TRI) | EPA | https://enviro.epa.gov/triexplorer | Annual chemical release data from 21,000+ reporting facilities |
| ECHO Enforcement Data | EPA | https://echo.epa.gov | Compliance status, inspections, violations, and enforcement actions |
| Safe Drinking Water (SDWIS) | EPA | https://sdwis.epa.gov | Public water system violations, contaminant monitoring, health advisories |
| Greenhouse Gas Reporting (GHGRP) | EPA | https://ghgdata.epa.gov | Facility-level GHG emissions by gas type, industry, and methodology |

### Supporting Sources

| Source | Agency | URL | Use In Analytics |
|--------|--------|-----|------------------|
| NEI Emissions Inventory | EPA | https://www.epa.gov/air-emissions-inventories | Comprehensive emissions estimates by source category |
| Envirofacts API | EPA | https://enviro.epa.gov | Consolidated EPA facility data and cross-program linkage |
| EJSCREEN | EPA | https://www.epa.gov/ejscreen | Environmental justice demographic and environmental indicators |
| Census TIGER/Line | Census | https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html | Geographic boundary files for spatial analysis |
| NAICS Codes | Census | https://www.census.gov/naics | Industry classification for facility sector analysis |
| Energy Information (EIA) | DOE | https://www.eia.gov/opendata | Energy production and consumption for intensity normalization |

---

## Air Quality Index (AQI) Analytics

### Background

The Air Quality Index is the EPA's standardized measure for communicating daily air quality to the public. It translates pollutant concentrations for six criteria pollutants — PM2.5, PM10, Ozone, NO₂, SO₂, and CO — into a 0–500 scale using EPA-defined breakpoint tables. The AQS API provides hourly and daily summary data from monitoring stations operated by state, local, and tribal agencies under federal reference methods.

AQI calculation requires mapping raw pollutant concentrations to breakpoint ranges and applying the linear interpolation formula specified in 40 CFR Part 58, Appendix G. The composite AQI for a location is the maximum AQI across all measured pollutants.

### Proposed Calculation Procedure

An hourly observation, a daily AQI, and an AirNow NowCast are different products. Do not apply daily PM2.5 breakpoints directly to individual hourly readings. This procedure specifies the calculation contract rather than presenting an unvalidated implementation as a health-reporting tool.

1. Select the pollutant, measurement units, averaging duration, monitor identity, and reporting product. Preserve parameter occurrence codes where they distinguish collocated monitors. Coordinates alone do not identify an instrument.
2. Retrieve and version the applicable [EPA breakpoint reference](https://aqs.epa.gov/aqsweb/documents/codetables/aqi_breakpoints.html) and [Appendix G methodology](https://www.ecfr.gov/current/title-40/chapter-I/subchapter-C/part-58/appendix-Appendix%20G%20to%20Part%2058). State whether the analysis reproduces historically published indices or recalculates a consistent series using one selected method. Breakpoint revisions can make these different questions.
3. Validate quality flags, sampling duration, local reporting date, and units before aggregation. Apply completeness requirements for the selected product. Missing observations are not measured zero, and insufficiently observed periods must not receive a favorable category.
4. Construct the required pollutant-specific concentration statistic. Apply prescribed concentration truncation before selecting a breakpoint interval and prescribed index rounding after interpolation. Retain the original concentration and calculation input for reconciliation.
5. Interpolate within the applicable interval using its concentration and index endpoints. Explicitly handle invalid negative values, unmatched intervals, and concentrations beyond the published range. An inner join that silently discards unmatched readings is not an exception policy.
6. Combine eligible pollutant indices according to the reporting methodology. A maximum over monitored pollutants does not establish that unmonitored pollutants were harmless. Publish coverage and do not equate a county summary with individual exposure.
7. Reconcile independent calculations with an appropriate published EPA reference. Fixtures must include category boundaries, missing hours, collocated monitors, and revisions. Review discrepancies rather than changing expected answers until the calculation passes.

For an arithmetic-only exercise, suppose a synthetic interval maps concentrations 10 through 20 to index values 50 through 100. Concentration 14 maps to index 70. These are **invented teaching endpoints, not EPA breakpoints**. The calculation illustrates interpolation but does not validate observation selection, completeness, rounding, or health interpretation.

Store each accepted monitor-period-pollutant result with method version, source release, coverage indicator, and quality disposition. Derive curated daily geography summaries separately. This allows a reviewer to distinguish changes in observations, monitor coverage, and calculation method without overwriting evidence needed to reproduce an earlier publication.

---

## Toxic Release Inventory (TRI) Facility Analysis

### Background

The Toxics Release Inventory is a publicly available dataset mandated by the Emergency Planning and Community Right-to-Know Act (EPCRA) Section 313. Facilities in covered industry sectors (manufacturing, mining, electric utilities, and others) that manufacture, process, or otherwise use listed toxic chemicals above reporting thresholds must file annual TRI reports. The dataset captures on-site releases to air, water, and land, as well as off-site transfers for disposal, treatment, and recycling.

TRI analysis enables identification of facilities with increasing release trends, high-risk chemical usage patterns, and potential environmental justice concerns when overlaid with demographic data from EJSCREEN.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Silver → Gold: TRI Facility Release Trend Analysis
# MAGIC Identifies facilities with increasing toxic release patterns
# MAGIC over rolling 5-year windows for regulatory priority targeting.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Read Silver TRI data (cleansed, deduplicated)
df_tri = spark.read.format("delta").load("Tables/silver_epa_toxic_releases")

# Calculate facility-level annual release totals
df_facility_annual = (
    df_tri
    .groupBy("trifid", "facility_name", "state", "county",
             "naics_code", "reporting_year", "latitude", "longitude")
    .agg(
        F.sum("total_releases_lbs").alias("total_releases_lbs"),
        F.sum("fugitive_air_lbs").alias("fugitive_air_lbs"),
        F.sum("stack_air_lbs").alias("stack_air_lbs"),
        F.sum("water_discharge_lbs").alias("water_discharge_lbs"),
        F.sum("land_disposal_lbs").alias("land_disposal_lbs"),
        F.countDistinct("chemical_name").alias("distinct_chemicals"),
        F.collect_set("chemical_name").alias("chemicals_reported"),
    )
)

# Calculate 5-year rolling trend using linear regression slope
year_window = Window.partitionBy("trifid").orderBy("reporting_year")

df_trend = (
    df_facility_annual
    .withColumn("year_rank", F.row_number().over(year_window))
    .withColumn("releases_prev_year", F.lag("total_releases_lbs").over(year_window))
    .withColumn(
        "yoy_change_pct",
        F.when(
            F.col("releases_prev_year") > 0,
            ((F.col("total_releases_lbs") - F.col("releases_prev_year"))
             / F.col("releases_prev_year") * 100)
        ).otherwise(None)
    )
)

# Identify facilities with consistently increasing releases (3+ consecutive years)
increasing_window = Window.partitionBy("trifid").orderBy("reporting_year").rowsBetween(-2, 0)

df_flagged = (
    df_trend
    .withColumn("increasing_flag", F.when(F.col("yoy_change_pct") > 0, 1).otherwise(0))
    .withColumn("consecutive_increases", F.sum("increasing_flag").over(increasing_window))
    .withColumn(
        "risk_tier",
        F.when(F.col("consecutive_increases") >= 3, "HIGH")
        .when(F.col("consecutive_increases") == 2, "MEDIUM")
        .otherwise("LOW")
    )
)

# Write Gold aggregation
df_flagged.write.format("delta").mode("overwrite").option(
    "overwriteSchema", "true"
).saveAsTable("lh_gold.example_epa_tri_facility_trends")

high_risk = df_flagged.filter(F.col("risk_tier") == "HIGH").select("trifid").distinct().count()
print(f"High-risk facilities (3+ consecutive years increasing): {high_risk}")
```

---

## Enforcement Compliance Violation Scoring

### Background

The EPA's Enforcement and Compliance History Online (ECHO) system integrates compliance data from the Clean Air Act (CAA), Clean Water Act (CWA), Resource Conservation and Recovery Act (RCRA), and Safe Drinking Water Act (SDWA). Each regulated facility has compliance status indicators, inspection histories, and enforcement action records. Synthesizing these across programs into a unified compliance risk score enables prioritized resource allocation for inspectors and enforcement attorneys.

The composite scoring model weights violation severity, recency, frequency, and responsiveness to produce a 0–100 risk score per facility.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Gold: Multi-Program Compliance Risk Scoring
# MAGIC Calculates a composite 0-100 compliance risk score per facility
# MAGIC across CAA, CWA, RCRA, and SDWA enforcement programs.

# COMMAND ----------

from pyspark.sql import functions as F

# Read Silver ECHO compliance data
df_echo = spark.read.format("delta").load("Tables/example_epa_echo_compliance")

# Define severity weights by violation type
severity_weights = {
    "HPV": 10.0,   # High Priority Violation (CAA)
    "SNC": 10.0,   # Significant Non-Compliance (CWA)
    "SNY": 8.0,    # Significant Non-Complier (RCRA)
    "SV":  6.0,    # Serious Violator (SDWA)
    "V":   3.0,    # Violation
    "N":   0.0,    # No Violation
}

# Calculate component scores
df_scored = (
    df_echo
    .withColumn(
        "severity_score",
        F.when(F.col("compliance_status") == "HPV", 10.0)
        .when(F.col("compliance_status") == "SNC", 10.0)
        .when(F.col("compliance_status") == "SNY", 8.0)
        .when(F.col("compliance_status") == "SV", 6.0)
        .when(F.col("compliance_status") == "V", 3.0)
        .otherwise(0.0)
    )
    .withColumn(
        "recency_weight",
        F.when(F.datediff(F.current_date(), F.col("violation_date")) <= 365, 1.0)
        .when(F.datediff(F.current_date(), F.col("violation_date")) <= 730, 0.7)
        .when(F.datediff(F.current_date(), F.col("violation_date")) <= 1095, 0.4)
        .otherwise(0.2)
    )
    .withColumn("weighted_severity", F.col("severity_score") * F.col("recency_weight"))
)

# Aggregate to facility level
df_facility_risk = (
    df_scored
    .groupBy("registry_id", "facility_name", "state", "city",
             "zip_code", "latitude", "longitude")
    .agg(
        F.sum("weighted_severity").alias("raw_risk_score"),
        F.count("*").alias("total_violations"),
        F.countDistinct("program_code").alias("programs_violated"),
        F.max("violation_date").alias("most_recent_violation"),
        F.sum(F.when(F.col("compliance_status").isin("HPV", "SNC"), 1).otherwise(0))
            .alias("high_priority_count"),
    )
    .withColumn(
        "composite_risk_score",
        F.least(
            F.lit(100),
            F.round(
                F.col("raw_risk_score") +
                (F.col("programs_violated") * 5) +
                (F.col("high_priority_count") * 3)
            )
        ).cast("int")
    )
    .withColumn(
        "risk_category",
        F.when(F.col("composite_risk_score") >= 75, "CRITICAL")
        .when(F.col("composite_risk_score") >= 50, "HIGH")
        .when(F.col("composite_risk_score") >= 25, "MODERATE")
        .otherwise("LOW")
    )
)

df_facility_risk.write.format("delta").mode("overwrite").option(
    "overwriteSchema", "true"
).saveAsTable("lh_gold.example_epa_compliance_risk")

critical = df_facility_risk.filter(F.col("risk_category") == "CRITICAL").count()
print(f"Critical-risk facilities: {critical}")
```

---

## Analytical Contracts and Review Workflow

### Separate Screening from Regulatory Findings

This use case supports investigation planning, not automated enforcement. A facility with a large reported release is not necessarily violating a permit; a facility with no reported violation is not necessarily free of environmental harm. Reporting obligations, inspections, permit conditions, and measurement coverage differ across programs. Keep the source's regulatory status alongside any derived screening indicator, and label the latter as a project-defined prioritization measure. Never replace an authoritative status with a score simply because a common numeric scale is easier to map.

Define the decision before joining datasets. An air-quality analyst deciding where to inspect monitor coverage needs station completeness and geographic representation. An inspector planning visits needs current program status, unresolved issues, and jurisdiction. A community analyst studying burden needs demographic uncertainty, exposure pathways, and accessible explanations. These audiences can share validated records while requiring different Gold products. A single facility league table cannot satisfy all three purposes without hiding material differences in evidence and responsibility.

The inventories below describe a **proposed implementation sequence**, not a guarantee that every named artifact ships in this repository. The examples require source-specific adapters, dimensional tables, and validation before deployment. In particular, the TRI example counts positive changes over observed rows rather than estimating the five-year regression mentioned in its comments. Its tiers are illustrative labels, not validated toxicity categories. The enforcement example is also an uncalibrated heuristic; the safeguards in this section are requirements for replacing that sketch with an operational product.

### Source Releases, Revisions, and Acquisition Evidence

Capture a manifest for every acquisition: endpoint or download URL, extraction parameters, reporting period, acquisition timestamp, file checksum, schema version, and returned row count. Record both reporting year and publication vintage. A revised TRI filing for an earlier reporting year belongs to that earlier year analytically, even when it arrives in the current ingestion batch. Treating ingestion year as reporting year can create a fictitious release spike and conceal the historical correction that actually occurred.

Preserve raw source material and append-only Bronze Delta records with batch metadata. Build a selected-current interpretation in Silver using documented revision precedence. Retain enough history to reproduce both the latest assessment and a previously published report. Do not choose the largest reported value, latest local file modification time, or arbitrary first row as the winning revision. Each shortcut can select a different filing for reasons unrelated to the source's revision rules. Unresolved conflicts belong in an exception queue.

Schedule each source according to its publication behavior rather than presenting every dataset as real time. Annual releases, periodically refreshed compliance extracts, and monitor observations have different completeness and latency characteristics. A dashboard must show reporting period and acquisition freshness separately. If an endpoint fails halfway through pagination, retain the last accepted publication and mark it stale. Successful processing of the first page is not evidence that the whole release was acquired; compare page totals, expected files, and source control totals before promotion.

### Facility Identity Is a Versioned Relationship

Model program identifiers separately from physical facilities, corporate owners, and regulated units. A registry identifier can help connect records across systems, but each relationship still needs its source and effective dates. A change in corporate ownership does not imply a new physical emission source, while several permits at one address do not necessarily describe a single regulated activity. Preserve these distinctions in dimensions and relationship tables instead of flattening all identifiers into one supposedly universal facility key.

Use authoritative crosswalks where available, then route unresolved matches for review. A similar name and nearby coordinates can generate a candidate, not a confirmed identity. Store match method, reviewer, and validity period. Report unmatched coverage rather than dropping unmatched facilities. If only well-documented large facilities match successfully, an apparently comprehensive cross-program comparison can systematically exclude smaller facilities or jurisdictions with incomplete identifiers. Match coverage is part of analytical quality, not just an engineering diagnostic.

Before each join, assert the intended cardinality. Suppose one facility has four chemical reports and three enforcement records for a year. Joining raw records creates twelve rows and repeats each release three times. Instead, aggregate chemical quantities to facility-year grain and enforcement events to the same grain independently, then join those summaries. Check that facility counts and release totals reconcile before and after the join. Where a many-to-many relationship is intentional, specify allocation rules and verify conservation of the allocated quantities.

### TRI Quantities and Trend Interpretation

Keep chemical, reporting year, medium, disposal category, and original unit available through Silver. Convert quantities only when source definitions permit conversion and record the conversion applied. Release mass is not interchangeable with toxicity, dose, or exposure. Adding masses across chemicals produces a mass inventory, not a health-risk ranking. Toxicity weighting needs a documented method and suitable toxicity information, and must still explain the transport and exposure assumptions that separate an emitted quantity from human contact.

Distinguish on-site releases from off-site transfers and explain which categories enter each total. Do not sum a published total and all its components into a larger total. Treat absent filings, withdrawn reports, suppressed values, and reported zero as separate states. A facility dropping out of the reporting universe can create an apparent improvement without a demonstrated emissions reduction. Present a balanced-panel trend for comparable reporters alongside an all-reporters total, with entrants, exits, and revisions quantified separately.

A consecutive-increase rule must use calendar adjacency. Releases of 100, 120, and 150 pounds in 2020, 2022, and 2023 show increases between observed filings, but not three consecutive annual increases. Three annual increases require four adjacent annual observations. Build a reporting-year spine, check eligibility and missing years, and only then evaluate changes. A five-year regression is a different statistic; specify minimum coverage, actual year values, uncertainty, and handling of anomalous revisions rather than calling a lag calculation a regression.

For a worked comparison, one facility reports 100 pounds followed by 120 pounds: an increase of 20 pounds or 20 percent. Another reports 1,000 followed by 1,050: an increase of 50 pounds or 5 percent. Ranking percentages prioritizes the first; ranking mass changes prioritizes the second. Neither establishes relative health impact. Show both measures, chemical composition, reporting completeness, and permit context so a reviewer can choose a defensible investigation question rather than inheriting an unexplained sorting rule.

### Enforcement Scoring and the Eligible Population

Define a unique event key and assessment date before assigning severity or recency weights. Repeated snapshots of one unresolved violation should not become new violations on every refresh. Future-dated events, unknown statuses, missing dates, and withdrawn records require explicit dispositions. The example's default severity of zero must not become the production treatment of unfamiliar codes: unknown is not compliant. Likewise, a missing date must not quietly receive the oldest recency weight. Preserve completeness indicators and block unsupported scores.

Calculate program counts from programs with qualifying violations, not every program represented. Otherwise a compliant facility regulated under several programs receives a positive score merely for being present. Include eligible facilities without violations when publishing a violation rate; an event-only dataset cannot supply that denominator. The displayed SNC measure mixes high-priority statuses across programs and is only an illustrative flagged-facility share, not an official Significant Non-Compliance rate. A production SNC measure needs the specific program definition and eligible universe.

Consider an assessment population of 200 eligible facilities, of which 12 have the selected program-specific status. The rate is 6 percent. If the extract contains only 30 facilities with any enforcement record, using that denominator produces 40 percent, answering a different question. Store numerator and denominator counts together, publish the assessment date, and document exclusions. For a missing denominator return unavailable, not zero. A zero rate asserts that an observed population has no qualifying cases; missing data cannot support that assertion.

Treat scoring weights and thresholds as governed configuration with an owner and version. Validate whether the score helps allocate review capacity, not merely whether it spreads facilities across colorful categories. Have inspectors review sampled high, medium, low, and unscored cases. Track false prioritizations, missed issues, and coverage. If evaluating future enforcement outcomes, split by assessment time and acknowledge inspection-selection bias: facilities investigated more often have more opportunities for violations to be recorded. Enforcement labels are not an unbiased census of environmental harm.

### Spatial Burden and Cross-Domain Evidence

A bounding box selects candidates; it does not prove that a point lies inside a land parcel. Use a reviewed coordinate reference system and actual point-in-polygon operation for final classification. Define treatment of boundary points, inaccurate coordinates, overlapping jurisdictions, and facilities spanning parcels. Retain the boundary version. Location near public land or a community indicates proximity; proving contamination or assigning remediation responsibility requires evidence beyond geometry, such as pathways, sampling, permit obligations, and an agency determination.

County boundaries are often unsuitable for water questions. Agricultural activity upstream can affect water systems downstream in another county, while facilities in one county can occupy different watersheds. Start with a hydrologic hypothesis, identify catchment and service-area relationships, then align fertilizer measures, land use, sampling dates, and water outcomes. SDWIS violations are regulatory events, not automatically nitrate samples. The source must contain the measurement the hypothesis requires. Do not fabricate concentration fields or treat every violation type as a chemical exceedance.

The cross-domain snippets require redesign before execution: joining crops and violations only by county can multiply records and mix years; weighted sums of fertilizer tons, livestock counts, and violations combine incompatible units; bounding-box aliases need real inputs and spatial validation; and the prosecution example assumes case linkage fields and dated snapshots not produced by the score. Replace assumptions with explicit contracts. If linkage is unavailable, narrow the analysis instead of implying that source systems share identifiers.

For burden summaries, preserve demographic vintage and uncertainty and the availability of each environmental indicator. Do not substitute zero when an indicator is missing, because that rewards places with poor monitoring. Show contributing components and allow source drill-through. Percentiles depend on the reference population: state and national percentiles are not interchangeable. Freeze the comparison universe for each release, label it, and avoid presenting a composite screening score as an individual diagnosis or an official legal designation.

### Emissions Intensity and Dashboard Semantics

An intensity ratio requires numerator and denominator with matching organizational scope and period. Facility emissions divided by parent-company global revenue can look precise while being meaningless. Public emissions data do not guarantee facility revenue or physical output. Use a documented denominator, disclose external data needs, and keep absolute emissions visible. Explain output measures for sector comparisons rather than ranking fundamentally different production processes on one revenue-normalized scale without qualification.

Suppose comparable facilities emit 100 and 900 units while producing 10 and 300 units of output. Individual intensities are 10 and 3. Combined intensity is 1,000 divided by 310, approximately 3.226, not their unweighted average of 6.5. Calculate totals from additive components at the selected scope. Return unavailable for invalid denominators and test rollups across years, facilities, and ownership changes. If using revenue, document currency, nominal versus constant prices, and the recognition period for both emissions and revenue.

Population-weighted AQI is an analytical summary, not an official replacement for an area's AQI. A nonlinear index average can obscure a severe local reading. Ensure one eligible geography-date value before weighting; otherwise areas with more monitors or complete dates receive unintended extra weight. Show maximum observed index, coverage, and distributions beside the summary. Report filters must retain consistent date and pollutant scope, and tooltips must explain whether values are observed, modeled, aggregated, or unavailable.

### Acceptance, Publication, and Recovery

Build a reviewed fixture before scaling. Include duplicate delivery, a revised filing, multiple permits, an unknown compliance code, missing monitor hours, mismatched units, a withdrawn event, a boundary point, zero denominator, and unmatched facility. Record expected counts, keys, totals, flags, and publication eligibility. Repeat acquisition and verify that the current analytical result is unchanged while the audit records the retry. This separates idempotent interpretation from append-only evidence retention and gives a reviewer concrete expected behavior for failures.

Set gates for acquisition completeness, key uniqueness, unit validity, calendar coverage, join conservation, and reference reconciliation. Exceptions need an owner and rationale. Do not promote solely because a notebook completed without an exception. Persist a release identifier linking Bronze batches, Silver versions, Gold outputs, method configuration, and report validation. Follow existing [medallion guidance](../best-practices/medallion-architecture-deep-dive.md) rather than inventing a second publication workflow. Test a historical revision end to end so the report changes only for affected periods and dependent aggregates.

Assign an operator for acquisition failures, a steward for identity exceptions, and an analyst for interpretation. Retain the last accepted report during failed refreshes, expose its age, and publish corrections explaining affected metrics. Exercise restoration using retained sources and pinned transformations. Access controls, lineage, and Direct Lake support the workflow but do not validate environmental interpretation. Approval should attest to executed tests and remaining limitations, not blanket regulatory compliance. Include source availability and licensing review before distributing any additional third-party contextual dataset.

## Implementation in Fabric

### Table Inventory

The repository ships one Bronze, one Silver and one Gold notebook for EPA. Together they write these tables, which the demo manifest (`scripts/demo_deploy/usecases/environmental-compliance-analytics.yaml`) loads into the three lakehouses.

| Layer | Table | Source | Description |
|-------|-------|--------|-------------|
| Bronze | `bronze_epa_air_quality` | AQS | Raw air quality measurement records (AQI and criteria pollutant concentrations) |
| Bronze | `bronze_epa_toxic_releases` | TRI | Raw annual toxic release reports by facility and chemical |
| Bronze | `bronze_epa_water_quality` | SDWIS | Raw water quality sample records |
| Bronze | `bronze_epa_water_systems` | SDWIS | Public water system reference data |
| Bronze | `bronze_epa_water_violations` | SDWIS | Raw drinking water violation records |
| Silver | `silver_epa_air_quality` | `bronze_epa_air_quality` | AQI validated to 0-500 with category mapping, standard parameter names and state codes normalised to USPS abbreviations |
| Silver | `silver_epa_toxic_releases` | `bronze_epa_toxic_releases` | Releases with CAS number validation, chemical name standardisation and a check that the total equals the sum of the media releases. The generator emits no NAICS code, so this notebook gives each facility one of six industries (chemical, petroleum and coal, primary metals, utilities, food, paper) by a hash of its TRI id, and fills `industry_sector` from it |
| Silver | `silver_epa_water_quality` | `bronze_epa_water_quality` | Contaminant and MCL validation for water samples |
| Silver | `silver_epa_water_systems` | `bronze_epa_water_systems` | Validated public water system reference data |
| Silver | `silver_epa_water_violations` | `bronze_epa_water_violations` | Validated violation records |
| Gold | `gold_epa_air_quality_index` | `silver_epa_air_quality` | Daily county-level AQI with peak AQI, dominant pollutant, per-pollutant AQI, exceedance flag and 30-day rolling average |
| Gold | `gold_epa_facility_risk` | `silver_epa_toxic_releases` | One row per TRI facility: release totals, chemical and carcinogen counts, air, water and land percentages, year-over-year trend, release rank and a HIGH, MEDIUM or LOW `risk_tier` |
| Gold | `gold_epa_water_compliance` | `silver_epa_water_systems`, `silver_epa_water_violations` | Public water system violation counts and rates, critical violations, `compliance_score` and `compliance_tier`. The score subtracts for violations and for headroom: a system whose peak sample sits above 20% of its limit loses up to 80 points, so systems without a violation still fall into different tiers |
| Gold | `gold_epa_environmental_scorecard` | the three Gold sections above | State and year `environmental_health_index` and `health_tier` combining AQI, toxic releases and water violation rate |

ECHO enforcement records, GHGRP greenhouse gas reports, AQS monitor metadata and census-tract environmental justice indices are not ingested by any notebook. The methodology sections above that rely on them are **suggested extensions**, and the PySpark and SQL samples in them read illustrative `example_` tables.

### Notebook Sequence

1. `notebooks/bronze/15_bronze_epa.py` reads the generator parquet output (with a CSV fallback under `Files/open_data/`) for five EPA domains and writes the five Bronze tables above, overwriting on each run so reruns are idempotent.
2. `notebooks/silver/15_silver_epa.py` normalises state codes so air, TRI and water data join on one key, validates AQI ranges, parameter names, CAS numbers, release totals and water violations, scores data quality per record and writes the five Silver tables.
3. `notebooks/gold/15_gold_epa_analytics.py` runs four sections: air quality index, facility risk (TRI), water compliance and the cross-domain environmental scorecard. Each writes one Gold table.

---

## Power BI Visualizations

### Recommended Visuals

| Page | Visual | Table | Purpose |
|------|--------|-------|---------|
| Air Quality Overview | Azure Map with heat layer | `gold_epa_air_quality_index` | Geographic AQI distribution by state and county with colour-coded `aqi_category` |
| Air Quality Trends | Line chart + slicer | `gold_epa_air_quality_index` | Daily AQI and `rolling_30day_avg_aqi` by state with a `dominant_pollutant` filter |
| TRI Facility Dashboard | Scatter plot (bubble) | `gold_epa_facility_risk` | `total_releases_lbs` against `chemical_count`, coloured by `risk_tier` |
| TRI Media Breakdown | 100% stacked bar | `gold_epa_facility_risk` | `air_pct`, `water_pct` and `land_pct` of releases by state |
| Facility Risk Table | Table with conditional formatting | `gold_epa_facility_risk` | Facilities ranked by `release_rank` with `yoy_trend_direction` |
| Water Compliance | Clustered bar chart | `gold_epa_water_compliance` | `compliance_score` by `compliance_tier` and state |
| State Scorecard | KPI cards + table | `gold_epa_environmental_scorecard` | `environmental_health_index` and `health_tier` by state and year |

An emissions-intensity benchmark and a census-tract environmental justice overlay would need GHGRP and tract-level data that the shipped pipeline does not ingest. They are suggested extensions, not recommended visuals for the current model.

### DAX Measures

The first four measures are defined in the demo manifest. The rest are additions that use real columns of the Gold tables.

```dax
Avg Daily AQI = AVERAGE(gold_epa_air_quality_index[daily_aqi])

AQI Exceedance Days = SUM(gold_epa_air_quality_index[exceedance_day])

Total Toxic Releases Lbs = SUM(gold_epa_facility_risk[total_releases_lbs])

Water Violations = SUM(gold_epa_water_compliance[violation_count])
```

```dax
// AQI weighted by the number of measurements behind each county-day.
// This is an analytical summary, not an official AQI.
Measurement-Weighted AQI =
DIVIDE(
    SUMX(
        gold_epa_air_quality_index,
        gold_epa_air_quality_index[daily_aqi] * gold_epa_air_quality_index[measurement_count]
    ),
    SUM(gold_epa_air_quality_index[measurement_count]),
    BLANK()
)
```

```dax
// Share of TRI facilities in the HIGH risk tier
High Risk Facility Share =
DIVIDE(
    CALCULATE(COUNTROWS(gold_epa_facility_risk), gold_epa_facility_risk[risk_tier] = "HIGH"),
    COUNTROWS(gold_epa_facility_risk),
    0
)
```

```dax
// Releases from carcinogenic chemicals as a share of all releases
Carcinogen Release Share =
DIVIDE(
    SUM(gold_epa_facility_risk[carcinogen_releases_lbs]),
    SUM(gold_epa_facility_risk[total_releases_lbs]),
    BLANK()
)
```

```dax
// Average environmental health index for the latest report year in context
Latest Environmental Health Index =
CALCULATE(
    AVERAGE(gold_epa_environmental_scorecard[environmental_health_index]),
    gold_epa_environmental_scorecard[report_year]
        = MAX(gold_epa_environmental_scorecard[report_year])
)
```

---

## Cross-Domain Analysis

### Hypothesis 1: EPA × USDA — Agricultural Runoff and Water Quality

Agricultural operations are a leading source of nonpoint source water pollution. Correlating USDA crop production data (fertilizer application rates, livestock density) with EPA water quality violations from SDWIS and Clean Water Act enforcement in ECHO can identify agricultural regions where farming intensity predicts downstream water quality degradation.

```python
# Cross-domain: USDA crop intensity vs. EPA water violations by county
df_cross_ag = (
    df_usda_crop_production
    .join(df_epa_water_violations, on=["state_fips", "county_fips"])
    .groupBy("state", "county", "reporting_year")
    .agg(
        F.sum("total_fertilizer_tons").alias("fertilizer_intensity"),
        F.sum("livestock_head_count").alias("livestock_density"),
        F.count("violation_id").alias("water_violations"),
        F.avg("nitrate_concentration_mg_l").alias("avg_nitrate_level"),
    )
    .withColumn(
        "runoff_risk_score",
        (F.col("fertilizer_intensity") * 0.4) +
        (F.col("livestock_density") * 0.3) +
        (F.col("water_violations") * 0.3)
    )
)
```

### Hypothesis 2: EPA × DOI — Contamination on Federal Public Lands

The Department of the Interior manages over 500 million acres of public lands. EPA Superfund sites, TRI facilities, and abandoned mine lands on or adjacent to DOI-managed properties create environmental remediation obligations that span both agencies. Overlaying EPA facility data with DOI land boundary data from BLM and NPS identifies contamination hotspots on federal lands requiring interagency coordination.

```python
# Cross-domain: EPA contaminated facilities on DOI-managed lands
from pyspark.sql import functions as F

df_cross_lands = (
    df_epa_tri_facilities
    .join(
        df_doi_land_boundaries,
        (F.col("tri.latitude").between(F.col("land.lat_min"), F.col("land.lat_max"))) &
        (F.col("tri.longitude").between(F.col("land.lon_min"), F.col("land.lon_max")))
    )
    .groupBy("land_unit_name", "managing_bureau", "state")
    .agg(
        F.count("trifid").alias("tri_facilities_on_land"),
        F.sum("total_releases_lbs").alias("total_releases_on_land"),
        F.countDistinct("chemical_name").alias("distinct_chemicals"),
    )
    .orderBy(F.col("total_releases_on_land").desc())
)
```

### Hypothesis 3: EPA × DOJ — Environmental Crime Prosecution Outcomes

EPA enforcement referrals to the DOJ for criminal prosecution represent the most severe environmental violations. Linking EPA referral data from ECHO with DOJ case outcomes and USSC sentencing data reveals patterns in prosecution success rates, sentencing severity, and the deterrent effect of criminal enforcement on future facility compliance.

```sql
-- Cross-domain: EPA enforcement referrals to DOJ prosecution outcomes
SELECT
    e.facility_name,
    e.state,
    e.referral_date,
    j.case_number,
    j.disposition,
    j.sentence_months,
    j.fine_amount,
    post_compliance.composite_risk_score AS post_prosecution_risk
FROM example_epa_compliance_risk e
JOIN example_doj_criminal_cases j
    ON e.registry_id = j.epa_registry_id
LEFT JOIN example_epa_compliance_risk post_compliance
    ON e.registry_id = post_compliance.registry_id
    AND post_compliance.assessment_year = YEAR(j.disposition_date) + 1
WHERE j.division = 'ENRD'  -- Environment and Natural Resources Division
ORDER BY j.fine_amount DESC
```

---

## Microsoft Published Resources

| Resource | URL | Relevance |
|----------|-----|-----------|
| Microsoft Cloud for Sustainability | https://learn.microsoft.com/en-us/industry/sustainability/overview | Sustainability data modeling patterns applicable to EPA emissions analytics |
| Azure Well-Architected Framework – Security | https://learn.microsoft.com/en-us/azure/well-architected/security/ | Security patterns for protecting sensitive environmental enforcement data |
| Cloud-Scale Analytics with Microsoft Fabric | https://learn.microsoft.com/en-us/azure/architecture/solution-ideas/articles/analytics-end-to-end | End-to-end analytics architecture reference for multi-source environmental data |
| Power BI Deployment and Governance White Paper | https://learn.microsoft.com/en-us/power-bi/guidance/whitepaper-powerbi-enterprise-deployment | Enterprise BI deployment patterns for multi-agency dashboards |
| Azure IoT Reference Architecture | https://learn.microsoft.com/en-us/azure/architecture/reference-architectures/iot | IoT sensor ingestion patterns applicable to AQS real-time monitoring |
| Microsoft Fabric Security White Paper | https://learn.microsoft.com/en-us/fabric/security/white-paper-landing-page | Data protection for sensitive enforcement and compliance data |

---

## Published References

| Reference | URL | Description |
|-----------|-----|-------------|
| EPA AQS API Documentation | https://aqs.epa.gov/aqsweb/documents/data_api.html | Complete API reference for Air Quality System data access |
| TRI National Analysis | https://www.epa.gov/trinationalanalysis | EPA's annual analysis of TRI trends and findings |
| ECHO Data Downloads | https://echo.epa.gov/tools/data-downloads | Bulk compliance and enforcement data files |
| EJSCREEN Technical Documentation | https://www.epa.gov/ejscreen/technical-information-about-ejscreen | Methodology for environmental justice screening |
| GHGRP Data Publication | https://www.epa.gov/ghgreporting/data-sets | Greenhouse Gas Reporting Program public datasets |
| EPA AQI Breakpoint Tables | https://aqs.epa.gov/aqsweb/documents/codetables/aqi_breakpoints.html | Official AQI calculation breakpoints and methodology |
| 40 CFR Part 58 Appendix G | https://www.ecfr.gov/current/title-40/chapter-I/subchapter-C/part-58/appendix-Appendix%20G%20to%20Part%2058 | Federal regulation defining AQI uniform index |

---

## Related Documentation

- [Federal Justice Analytics](federal-justice-analytics.md) — DOJ enforcement data for environmental crime prosecution analysis
- [Antitrust Analytics](antitrust-analytics.md) — Cross-reference for corporate environmental violation patterns
- [Natural Resources Analytics](natural-resources-analytics.md) — DOI land management and contamination overlay
- [Tribal Health Analytics](tribal-health-analytics.md) — Environmental justice and health disparities on tribal lands
- [Data Governance Deep Dive](../best-practices/data-governance-deep-dive.md) — Purview lineage for EPA data pipelines
- [Real-Time Intelligence](../features/real-time-intelligence.md) — Eventstream patterns for AQS sensor data ingestion
- [Medallion Architecture Deep Dive](../best-practices/medallion-architecture-deep-dive.md) — Bronze/Silver/Gold patterns for environmental data

---

*Last Updated: 2026-04-23*
