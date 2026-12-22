---
hero: assets/heroes/compliance-fedramp.svg
hero_alt: DOJ analytics + criminal-justice metrics
type: feature
---
# Federal Justice Analytics

> End-to-end analytics across the federal criminal justice system — from crime reporting through prosecution, sentencing, and incarceration — using publicly available FBI, DOJ, USSC, and BOP data on Microsoft Fabric.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy federal-justice-analytics
    python -m scripts.demo_deploy validate federal-justice-analytics
    python -m scripts.demo_deploy local-run federal-justice-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Federal Justice Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_doj_crime_trends`, `gold_doj_sentencing_analytics`, `gold_doj_drug_enforcement`, a report, and a published Data Agent. The report has four pages: Overview, Why, Courts and Worklist.

---

## Executive Summary

The U.S. federal justice system generates vast amounts of structured data at every stage: crime reporting (FBI NIBRS), prosecution (DOJ), sentencing (USSC), and incarceration (BOP). Individually, each dataset tells a partial story. Unified on Microsoft Fabric's lakehouse architecture, these datasets enable a complete pipeline view — from offense to outcome — revealing patterns in enforcement priorities, sentencing consistency, and system-wide trends.

This use case demonstrates how to build that unified view using the Supercharge Microsoft Fabric POC's medallion architecture, PySpark transformations, and Power BI dashboards.

The value of unifying these particular sources is that each one answers only part of a question the others raise. Crime data shows what is reported; prosecution data shows what the system chose to pursue; sentencing data shows how it was punished; incarceration data shows the result. Read together on one set of conformed dimensions, they support the questions that actually matter to oversight and policy — where enforcement effort is concentrated, how consistently similar offenses are sentenced across districts, and how the funnel from arrest to incarceration narrows at each stage. Fabric's contribution is that all of this lives in one lakehouse, queried through one Direct Lake model, rather than as four disconnected spreadsheets.

---

## Analytics Domains

> **Scope note: shipped versus illustrative.** The repository ships one Bronze, one Silver and one Gold notebook for DOJ data (`notebooks/bronze/18_bronze_doj.py`, `notebooks/silver/18_silver_doj.py`, `notebooks/gold/19_gold_doj_analytics.py`). They write `gold_doj_crime_trends`, `gold_doj_sentencing_analytics` and `gold_doj_drug_enforcement` (plus the antitrust table covered on its own page). The PySpark samples in this section are **proposed methodology**: they read and write illustrative tables such as `lh_silver.fbi_nibrs_offenses` and `lh_gold.crime_rate_trends` that no notebook creates, and population-rate, prosecution-funnel, sentencing-departure and mandatory-minimum analyses go beyond the shipped Gold columns. See [Table Inventory by Layer and Grain](#table-inventory-by-layer-and-grain) for what exists.

### 1. Crime Analytics (FBI NIBRS)

The FBI's National Incident-Based Reporting System (NIBRS) replaced the legacy Summary Reporting System (SRS) as the national standard for crime data collection. NIBRS captures detailed information about each criminal incident including offense type, victim/offender demographics, location, property loss, and arrest data.

**Key Metrics:**
- Offense counts and rates per 100,000 population
- Clearance rates (percentage of offenses resolved by arrest)
- Offense type distribution and year-over-year trends
- Geographic patterns by state, MSA, and agency

#### PySpark: Crime Trend Analysis

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # FBI NIBRS Crime Trend Analysis

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

df_offenses = spark.read.table("lh_silver.fbi_nibrs_offenses")
df_population = spark.read.table("lh_silver.census_population")

# Offense rates per 100K population
df_rates = (
    df_offenses
    .groupBy("state_abbr", "year", "offense_category")
    .agg(F.count("incident_id").alias("offense_count"))
    .join(df_population, on=["state_abbr", "year"])
    .withColumn(
        "rate_per_100k",
        F.round(F.col("offense_count") / F.col("population") * 100000, 2)
    )
)

# Year-over-year change
w = Window.partitionBy("state_abbr", "offense_category").orderBy("year")
df_trends = (
    df_rates
    .withColumn("prior_rate", F.lag("rate_per_100k").over(w))
    .withColumn(
        "yoy_change_pct",
        F.round(
            (F.col("rate_per_100k") - F.col("prior_rate"))
            / F.col("prior_rate") * 100, 2
        )
    )
)

df_trends.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.crime_rate_trends"
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Clearance Rate Analysis

# COMMAND ----------

df_clearance = (
    df_offenses
    .groupBy("state_abbr", "year", "offense_category")
    .agg(
        F.count("incident_id").alias("total_offenses"),
        F.sum(
            F.when(F.col("cleared_flag") == True, 1).otherwise(0)
        ).alias("cleared_count")
    )
    .withColumn(
        "clearance_rate",
        F.round(F.col("cleared_count") / F.col("total_offenses") * 100, 2)
    )
)

df_clearance.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.crime_clearance_rates"
)
```

---

### 2. Prosecution Pipeline

The federal prosecution pipeline tracks cases from arrest through final disposition. By joining FBI arrest data, DOJ case management data, and USSC sentencing records, we can measure pipeline throughput and identify bottlenecks.

**Pipeline Stages:**

```
Arrest (FBI/Agency)
  └── Referral to U.S. Attorney
        ├── Declined (no prosecution)
        └── Filed
              ├── Dismissed
              └── Adjudicated
                    ├── Guilty Plea (~90% of convictions)
                    ├── Trial Conviction
                    └── Acquittal
                          └── Sentencing (USSC)
                                └── BOP Custody / Probation
```

#### PySpark: Prosecution Funnel

```python
# COMMAND ----------

# MAGIC %md
# MAGIC # Federal Prosecution Pipeline Funnel

# COMMAND ----------

from pyspark.sql import functions as F

df_cases = spark.read.table("lh_silver.doj_federal_cases")

# Funnel metrics by fiscal year and district
df_funnel = (
    df_cases
    .groupBy("fiscal_year", "district")
    .agg(
        F.count("case_id").alias("total_referrals"),
        F.sum(F.when(F.col("status") == "Declined", 1).otherwise(0)).alias("declined"),
        F.sum(F.when(F.col("status") == "Filed", 1).otherwise(0)).alias("filed"),
        F.sum(F.when(F.col("status") == "Dismissed", 1).otherwise(0)).alias("dismissed"),
        F.sum(F.when(F.col("disposition") == "Guilty Plea", 1).otherwise(0)).alias("guilty_plea"),
        F.sum(F.when(F.col("disposition") == "Trial Conviction", 1).otherwise(0)).alias("trial_conviction"),
        F.sum(F.when(F.col("disposition") == "Acquittal", 1).otherwise(0)).alias("acquittal"),
    )
    .withColumn(
        "conviction_rate",
        F.round(
            (F.col("guilty_plea") + F.col("trial_conviction"))
            / (F.col("guilty_plea") + F.col("trial_conviction") + F.col("acquittal"))
            * 100, 2
        )
    )
    .withColumn(
        "declination_rate",
        F.round(F.col("declined") / F.col("total_referrals") * 100, 2)
    )
)

df_funnel.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.prosecution_pipeline_funnel"
)
```

---

### 3. Sentencing Disparity Analysis

The U.S. Sentencing Commission publishes detailed data on federal sentencing outcomes. Analyzing this data reveals patterns in sentencing consistency — or disparity — across districts, demographics, and offense types.

**Key Dimensions:**
- **Geographic:** Sentencing variation by federal judicial district
- **Offense type:** Drug trafficking, fraud, immigration, firearms, etc.
- **Departure patterns:** Within-guideline vs. above/below guideline sentences
- **Demographic factors:** Analysis of outcomes across different populations

#### PySpark: Sentencing Disparity

```python
# COMMAND ----------

# MAGIC %md
# MAGIC # Sentencing Disparity Analysis (USSC Data)

# COMMAND ----------

from pyspark.sql import functions as F

df_sentences = spark.read.table("lh_silver.ussc_individual_sentences")

# District-level sentencing variation for drug offenses
df_district_variation = (
    df_sentences
    .filter(F.col("primary_offense_category") == "Drug Trafficking")
    .groupBy("district", "fiscal_year")
    .agg(
        F.count("case_id").alias("case_count"),
        F.avg("prison_months").alias("avg_prison_months"),
        F.percentile_approx("prison_months", 0.5).alias("median_prison_months"),
        F.stddev("prison_months").alias("stddev_prison_months"),
        F.avg("guideline_min_months").alias("avg_guideline_min"),
        # Departure analysis
        F.sum(F.when(F.col("departure_type") == "Below", 1).otherwise(0)).alias("below_guideline"),
        F.sum(F.when(F.col("departure_type") == "Within", 1).otherwise(0)).alias("within_guideline"),
        F.sum(F.when(F.col("departure_type") == "Above", 1).otherwise(0)).alias("above_guideline"),
    )
    .withColumn(
        "below_guideline_rate",
        F.round(F.col("below_guideline") / F.col("case_count") * 100, 2)
    )
    .withColumn(
        "sentence_to_guideline_ratio",
        F.round(F.col("avg_prison_months") / F.col("avg_guideline_min"), 2)
    )
)

df_district_variation.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.sentencing_disparity_by_district"
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Departure Rate Trends

# COMMAND ----------

df_departure_trends = (
    df_sentences
    .groupBy("fiscal_year", "primary_offense_category", "departure_type")
    .agg(F.count("case_id").alias("case_count"))
    .withColumn(
        "total_in_category",
        F.sum("case_count").over(
            Window.partitionBy("fiscal_year", "primary_offense_category")
        )
    )
    .withColumn(
        "departure_pct",
        F.round(F.col("case_count") / F.col("total_in_category") * 100, 2)
    )
)

df_departure_trends.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.sentencing_departure_trends"
)
```

---

### 4. Drug Enforcement Trends

DEA seizure data and USSC drug sentencing data together reveal trends in federal drug enforcement — what substances are being targeted, where seizures are concentrated, and how sentences have shifted over time.

**Key Metrics:**
- Seizure volumes by drug type and region
- Estimated street values
- Sentencing trends by drug category
- Mandatory minimum application rates

#### PySpark: Drug Enforcement Analysis

```python
# COMMAND ----------

# MAGIC %md
# MAGIC # Drug Enforcement Trends

# COMMAND ----------

from pyspark.sql import functions as F

df_seizures = spark.read.table("lh_silver.dea_drug_seizures")

# Seizure trends by drug type
df_seizure_trends = (
    df_seizures
    .groupBy("fiscal_year", "drug_category", "region")
    .agg(
        F.count("seizure_id").alias("seizure_count"),
        F.sum("quantity_kg").alias("total_quantity_kg"),
        F.sum("estimated_value_usd").alias("total_street_value"),
        F.avg("quantity_kg").alias("avg_seizure_size_kg")
    )
    .orderBy("fiscal_year", "drug_category")
)

df_seizure_trends.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.drug_seizure_trends"
)

# COMMAND ----------

# Drug sentencing: mandatory minimum usage
df_drug_sentences = spark.read.table("lh_silver.ussc_individual_sentences").filter(
    F.col("primary_offense_category") == "Drug Trafficking"
)

df_mandatory_min = (
    df_drug_sentences
    .groupBy("fiscal_year", "drug_type")
    .agg(
        F.count("case_id").alias("total_cases"),
        F.sum(
            F.when(F.col("mandatory_minimum_applied") == True, 1).otherwise(0)
        ).alias("mandatory_min_count"),
        F.avg("prison_months").alias("avg_sentence_months")
    )
    .withColumn(
        "mandatory_min_rate",
        F.round(F.col("mandatory_min_count") / F.col("total_cases") * 100, 2)
    )
)

df_mandatory_min.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.drug_mandatory_minimum_trends"
)
```

---

!!! note "Deployment environment (US Government)"
    As of December 2026, eligible GCC organizations can run this use case in Commercial Fabric (FedRAMP High authorized; signed amendment required; GCC commitments such as data residency and personnel screening do not apply). Fabric in GCC High (US Gov Virginia and US Gov Texas, feature subset) is FedRAMP High under assessment. DoD impact levels are not announced. Choosing an environment is the customer's compliance determination; see [Fabric in US Government clouds](../features/fabric-us-government.md).
    CJIS-regulated data does not belong in Commercial Fabric for GCC, which is not designed to meet CJIS, DFARS or CMMC. Use Fabric in GCC High for that data.

## End-to-End Architecture

The federal justice pipeline follows the same medallion discipline as every other domain in this POC: raw ingestion into Bronze, validated and standardised data in Silver, and business-ready aggregates in Gold. What distinguishes the justice workload is that four independent federal source systems (crime statistics, federal cases and sentencing, antitrust and drug enforcement) are ingested by one notebook per layer, so their shared conventions (state codes, district courts, fiscal years) are applied in one place.

### Source Systems

Four federal publishers are represented, each with its own cadence, format and access pattern. The shipped notebooks read the synthetic generator output or the open-data downloads for each.

| Domain in the notebooks | Real-world publisher | Format | Cadence | Access |
|-------------------------|----------------------|--------|---------|--------|
| Crime statistics | FBI Crime Data Explorer (UCR/NIBRS) | REST/JSON, bulk CSV | Annual, with monthly estimates | Public API key |
| Federal cases and sentencing | DOJ / EOUSA and the U.S. Sentencing Commission | CSV extracts, fixed-width | Annual (fiscal year) | Public download |
| Antitrust | DOJ Antitrust Division | CSV extracts | Ongoing | Public download |
| Drug enforcement | DEA | Reports and extracts | Annual | Public download |

The Bronze notebook reads each domain from `Files/output/bronze_doj_<domain>.parquet` (the generator output) and falls back to `Files/open_data/doj/<domain>/` (the open-data downloads). Because the Bronze tables are overwritten on every run, the raw publisher files are the system of record. Keep the source drops, since a finding such as a sentencing disparity can be challenged, and the ability to trace any Gold figure back to an untouched raw record is the audit trail.

Bureau of Prisons population snapshots and USSC individual-level records are not ingested by any notebook. The domain keeps one federal-cases table that includes sentencing fields, and the sections above that describe BOP-based analyses are **suggested extensions**.

### Medallion Flow

```
Generator parquet (Files/output) or open-data CSV (Files/open_data/doj)
        |  notebooks/bronze/18_bronze_doj.py
        v
BRONZE  lh_bronze.bronze_doj_*   <- schema applied, load metadata, overwrite (idempotent reruns)
        |  notebooks/silver/18_silver_doj.py
        v
SILVER  lh_silver.silver_doj_*   <- typed, validated, deduplicated, derived columns, quality score
        |  notebooks/gold/19_gold_doj_analytics.py
        v
GOLD    lh_gold.gold_doj_*       <- four KPI aggregate tables
        |
        v
Direct Lake semantic model  ->  Power BI dashboards
```

**Bronze** (`notebooks/bronze/18_bronze_doj.py`) reads each of the four domains with an explicit schema, adds load metadata (partitioned by `_bronze_load_date`) and writes `bronze_doj_crime_stats`, `bronze_doj_federal_cases`, `bronze_doj_antitrust` and `bronze_doj_drug_enforcement`. It overwrites, so a rerun produces the same result rather than duplicate rows.

**Silver** (`notebooks/silver/18_silver_doj.py`) does the conformance work: casting counts to integers and monetary fields to `DecimalType(18,2)`, validating NIBRS offense codes and federal district courts, standardising state abbreviations, deduplicating on `incident_id`, `case_id` and `seizure_id`, and deriving `arrest_rate`, `crime_severity`, `merger_presumption` and `concentration_level`. It writes `silver_doj_crime_stats`, `silver_doj_federal_cases`, `silver_doj_antitrust`, `silver_doj_drug_enforcement` and a `silver_doj_districts` reference table, each with a per-record data quality score.

**Gold** (`notebooks/gold/19_gold_doj_analytics.py`) builds four pre-aggregated KPI tables: crime trends by state, offense category and year; sentencing analytics by district court, offense category and fiscal year; antitrust metrics by industry and fiscal year; and drug enforcement by DEA region, drug type and fiscal year. They are flat tables designed for Direct Lake, not a star schema with conformed dimensions.

The through-line across all three layers is that conformance happens once, in Silver, and everything downstream inherits it. A new analyst asking a question about sentencing or crime never has to reconcile state-code conventions or district spellings, because that work is already done in one place. The fuller conformed-dimension design (a shared geography, offense taxonomy and date dimension) is a **suggested extension** that the Gold tables here would feed.

### Table Inventory by Layer and Grain

| Layer | Table | Grain | Description |
|-------|-------|-------|-------------|
| Bronze | `bronze_doj_crime_stats` | one row per incident | Raw crime incident records |
| Bronze | `bronze_doj_federal_cases` | one row per case | Raw federal sentencing and case records |
| Bronze | `bronze_doj_antitrust` | one row per case or merger review | Raw antitrust records |
| Bronze | `bronze_doj_drug_enforcement` | one row per seizure | Raw drug seizure records |
| Silver | `silver_doj_crime_stats` | one row per incident | Validated incidents with `arrest_rate` and `crime_severity` |
| Silver | `silver_doj_federal_cases` | one row per case | Deduplicated cases with validated district court and typed sentence fields |
| Silver | `silver_doj_antitrust` | one row per case or review | Cleansed antitrust records (see the [Antitrust](antitrust-analytics.md) page) |
| Silver | `silver_doj_drug_enforcement` | one row per seizure | Deduplicated seizures with typed quantities and values |
| Silver | `silver_doj_districts` | one row per district court | Federal district reference data |
| Gold | `gold_doj_crime_trends` | state x offense category x year | Incidents, victims, arrests, clearance and arrest rates, firearm involvement, year-over-year change, performance flags and `risk_tier` |
| Gold | `gold_doj_sentencing_analytics` | district court x offense category x fiscal year | Case counts, average and median sentence, guideline compliance (within, below, above), substantial assistance, plea and trial rates, fines and restitution |
| Gold | `gold_doj_antitrust_metrics` | industry x fiscal year | See the Antitrust page |
| Gold | `gold_doj_drug_enforcement` | DEA region x drug type x fiscal year | Seizures, quantity, street value, arrests, seizure mode percentages and `enforcement_tier` |

---

## Data Flow & Table Schemas

Each analytics domain flows through its own Silver table into its own Gold table. Cross-stage questions ("do districts with higher arrest rates also impose longer sentences?") are answered by joining Gold tables on shared keys such as state and year, or by adding the conformed dimensions described above.

### Crime Analytics

`silver_doj_crime_stats` carries state, offense category, reporting year, victim and offender counts, weapon involvement, `arrest_made`, `case_cleared` and a derived `crime_severity`. The Gold `gold_doj_crime_trends` aggregates these by `state_code`, `offense_category` and `reporting_year`, derives `clearance_rate`, `arrest_rate`, `firearm_involvement_pct` and `high_severity_rate`, and adds the prior-year incident count and `yoy_change`. Rates per 100,000 population would need a population table, which the shipped pipeline does not include.

### Prosecution Pipeline

`silver_doj_federal_cases` carries one row per case with district court, offense category, fiscal year and disposition fields such as `plea_type` and `trial_outcome`. The shipped Gold table summarises these as plea and trial rates within `gold_doj_sentencing_analytics`. A funnel that reshapes each case into one row per stage reached (filed, declined or prosecuted, convicted, sentenced) is a **suggested extension**, and the PySpark sample earlier on this page sketches it.

### Sentencing Disparity

`gold_doj_sentencing_analytics` compares `avg_sentence_months` and the guideline range (`avg_guideline_min`, `avg_guideline_max`) within `district_court` x `offense_category` x `fiscal_year`, and reports `within_guidelines_pct`, `below_guidelines_pct`, `above_guidelines_pct`, `substantial_assistance_pct`, `plea_rate` and `trial_rate`. That is enough to compare districts descriptively. A formal disparity model that controls for offense level and criminal history would need those columns carried through Silver.

### Drug Enforcement

`silver_doj_drug_enforcement` holds typed seizure records, and `gold_doj_drug_enforcement` aggregates them by `dea_region`, `drug_type` and `fiscal_year`: seizure count, quantity in kilograms, estimated street value, arrests, the land, maritime and air shares of seizures, `arrests_per_seizure` and an `enforcement_tier`. Mandatory-minimum usage rates are not computed by any notebook.

---

## OneLake Layout & Security

### Folder Structure

```
Files/
  output/
    bronze_doj_crime_stats.parquet          <- generator output
    bronze_doj_federal_cases.parquet
    bronze_doj_antitrust.parquet
    bronze_doj_drug_enforcement.parquet
  open_data/
    doj/
      crime_stats/                          <- open-data CSV fallback
      federal_cases/
      antitrust/
      drug_enforcement/
```

Tables live in the three lakehouses (`lh_bronze`, `lh_silver`, `lh_gold`) rather than as files, so the only unmanaged-file surface is the two source folders above. The shipped notebooks have no quarantine path: records that fail validation in Silver are flagged and scored rather than moved aside. A quarantine zone for rejected records is a **suggested extension**.

### Security & Criminal-Justice Data Handling

Although every source here is *public* data, the sentencing and incident records describe individuals, so the POC treats them with CJIS-adjacent care:

- **Workspace identity**: all data movement runs under the Fabric workspace identity (see `infra/modules/security/workspace-identity.bicep`), not a user principal, so access is attributable and revocable in one place.
- **Identifier hashing**: the synthetic generators hash direct identifiers with SHA-256 using a salt from the `FABRIC_POC_HASH_SALT` environment variable, and a missing salt fails loudly rather than falling back to a default. The DOJ notebooks themselves do not re-hash identifiers.
- **OneLake security**: Gold tables are the only layer that should be exposed to report consumers; Bronze and Silver are restricted to the data-engineering group via OneLake data-access roles (see `docs/features/onelake-security.md`). This is configuration you apply, not something the notebooks do.
- **Aggregation before publication**: the Gold tables are aggregates by state, district, offense category and year, so no dashboard built on them can drill through to a single person.

---

## Direct Lake Semantic Model

The Power BI dashboards query a **Direct Lake** semantic model over the Gold lakehouse: no import refresh and no DirectQuery translation. The model reads the Delta files in OneLake directly, which is why the dashboards stay fast on an F64 capacity.

### Model Shape

The demo manifest (`scripts/demo_deploy/usecases/federal-justice-analytics.yaml`) builds the model over three flat Gold tables, `gold_doj_crime_trends`, `gold_doj_sentencing_analytics` and `gold_doj_drug_enforcement`, with measures such as Total Incidents, Total Arrests, Sentenced Cases and Drug Street Value. Each table is already aggregated at the grain shown in the inventory, so there are no relationships to maintain.

```
gold_doj_crime_trends          (state x offense category x year)
gold_doj_sentencing_analytics  (district x offense category x fiscal year)
gold_doj_drug_enforcement      (DEA region x drug type x fiscal year)
```

A star schema with conformed date, geography and offense-category dimensions is a **suggested extension**. It would let one slicer filter all three tables, and it is the natural next step if you add the cross-domain joins described later on this page.

Because the model is Direct Lake on OneLake, it can mix these Gold tables with tables from other domains. If the model ever hits an unsupported type or guardrail, it falls back to DirectQuery. The troubleshooting note in `docs/features/direct-lake.md` covers how to detect that with a `StorageMode` check in DAX Studio (`StorageMode = 3` for Direct Lake tables).

---

## Capacity & Performance

The justice workload is analytically read-heavy but ingest-light: a few annual source drops, then sustained interactive querying against the Gold tables. That profile shapes how it sits on the F64 capacity.

### Ingestion

The Bronze and Silver notebooks are batch jobs that run on the source cadence, which is annual for most of these federal extracts. None of them is large by Spark standards, so ingestion completes in minutes on the default starter pool. There is no streaming component; if a real-time crime feed were ever added, it would land through an Eventstream into an Eventhouse rather than through this batch path (see `docs/features/real-time-intelligence.md`).

### Query

The sustained load is the Direct Lake semantic model serving the dashboards. Two things keep it fast:

- **Gold aggregations do the work.** Clearance rates, sentencing guideline compliance and drug enforcement totals are pre-aggregated in the Gold tables, so every visual reads a small aggregated table rather than scanning incident-level data.
- **Table layout.** The Gold tables are small, so a single-year filter is cheap. If you add incident-level facts, write them V-ordered and partitioned by fiscal year; see `docs/best-practices/v-order-tuning-deep-dive.md` and `docs/best-practices/partition-strategy-decision-tree.md`.

### Capacity Footprint

On F64 this domain is a minor tenant. The Direct Lake model holds no imported copy of the data, so the memory footprint is the column segments paged in for active queries, and the compute cost is the on-demand query work. The one thing to watch is **fallback to DirectQuery**: if a visual pushes the model past a Direct Lake guardrail, queries start hitting the lakehouse SQL endpoint and both latency and capacity consumption rise. The `StorageMode` check described above is the early-warning signal.

---

## Operations & Monitoring

### Pipeline Runs

Each layer notebook prints its row counts and quality summary as it runs, and the optional pipeline execution log (see `notebooks/utils/pipeline_execution_log_setup.py`) can record batch ID, row counts and duration. A failed Bronze batch (for example, a publisher changing a column type) shows up as a schema error in the notebook run, so a bad source drop does not silently propagate. The shipped notebooks do not write rejected records to a quarantine path.

### Data Quality

The Silver layer is where quality gates live. The notebook validates and scores each record, and the Great Expectations suites in `validation/great_expectations/` can be run against the tables as a separate check. For the justice domain the meaningful checks are:

- **Uniqueness** on each source's natural key (`incident_id`, `case_id`, `seizure_id`), which Silver enforces by deduplication.
- **Reference validity**: every federal district court must be valid, which Silver checks against its list of 94 districts.
- **Range checks** on analytic fields such as non-negative `sentence_months` and valid NIBRS offense codes.

Treat a failing suite as a blocker for the Gold run, so a conformance break (a new offense code the Silver validation does not know, say) is caught before it reaches a dashboard.

### Refresh Cadence

Because the model is Direct Lake, there is no dataset refresh to schedule — the dashboards reflect new Gold data as soon as the Gold notebook commits it. The operational schedule is therefore just the medallion pipeline itself: land the source drop, run Bronze → Silver → Gold, confirm the quality gates passed. The annual federal releases make this a predictable, calendar-driven rhythm rather than a continuous one.

---

## Deployment & Walkthrough

### Prerequisites

- A Fabric workspace on an F64 capacity with the three medallion lakehouses (`lh_bronze`, `lh_silver`, `lh_gold`) provisioned — see `infra/main.bicep` and `docs/best-practices/07-lakehouse-setup.md`.
- The workspace identity configured with access to the source folders (`infra/modules/security/workspace-identity.bicep`).
- `FABRIC_POC_HASH_SALT` set in the environment for identifier hashing.
- Source data staged under `Files/output/` (the synthetic generator parquet files) or `Files/open_data/doj/` (the real federal downloads).

### Synthetic vs. Real Data

Like every federal domain in this POC, the justice pipeline is **dual-mode**. The generator in `data_generation/generators/` produces synthetic incidents, federal cases, antitrust records and drug seizures for a self-contained demo. The scripts under `data_generation/open_data/` pull the real public datasets defined in `data_generation/config/federal_datasets.yaml`. The Bronze notebook reads the generator output first and falls back to the open-data folders, so the medallion notebooks run unchanged against either. Check `federal_datasets.yaml` before writing a new fetcher; the real-source definitions are already there.

### Running the Pipeline

1. **Stage the data**: run the generator or the open-data download so the raw files are under `Files/output/` or `Files/open_data/doj/`.
2. **Bronze**: run `notebooks/bronze/18_bronze_doj.py`. Confirm the run printed the expected row counts for all four domains.
3. **Silver**: run `notebooks/silver/18_silver_doj.py`. Review the quality summary, and run the Great Expectations suites if you use them.
4. **Gold**: run `notebooks/gold/19_gold_doj_analytics.py`. Confirm the four `gold_doj_*` tables are populated.
5. **Semantic model** — point the Direct Lake model at `lh_gold` (or let it pick up the new tables automatically) and open the dashboards.

### Verifying the Result

- The clearance-rate visual should match a hand-check of `cleared_incidents` divided by `total_incidents` in `gold_doj_crime_trends` for one state, offense category and year.
- In `gold_doj_sentencing_analytics`, `within_guidelines_count + below_guidelines_count + above_guidelines_count` should not exceed `total_cases` for any row. A larger sum indicates a bug in the guideline comparison.
- In DAX Studio, `SELECT [Name], [StorageMode] FROM $SYSTEM.TMSCHEMA_TABLES WHERE [StorageMode] <> 0` should show `StorageMode = 3` for every Gold table, confirming Direct Lake rather than a DirectQuery fallback.

---

## Troubleshooting

Common failure modes for this domain and where to look first.

### Bronze batch fails on schema enforcement

**Symptom:** `18_bronze_doj.py` throws an analysis exception or reads far fewer rows than the source file holds.
**Cause:** a publisher changed the extract format — USSC fixed-width layouts and FBI CDE CSV column sets both shift between releases.
**Fix:** diff the new source file's header against the schema in the Bronze notebook, update the explicit schema, and re-run.

### Silver quality gate fails on referential integrity

**Symptom:** the Silver notebook flags many records as invalid, or the Great Expectations suite fails on a `district_court` or offense code.
**Cause:** a new district or offense code appeared in the source that the validation lists in the Silver notebook do not know.
**Fix:** add the new code to the validation lists in `18_silver_doj.py`, then re-run Silver and Gold. This is the check working as intended: it caught a conformance break before it reached a dashboard.

### Dashboard is suddenly slow

**Symptom:** visuals that were instant now take seconds.
**Cause:** the Direct Lake model has fallen back to DirectQuery, usually because a visual pushed past a guardrail or an unsupported type crept into a Gold table.
**Fix:** run the `StorageMode` check in DAX Studio; any table reporting a mode other than 3 is the culprit. See `docs/features/direct-lake.md` for the guardrail list.

### Cross-domain join returns no rows

**Symptom:** the antitrust/SBA cross-domain analysis comes back empty.
**Cause:** the join keys (geography + year) aren't conformed to the same granularity across domains — one side at county FIPS, the other at state.
**Fix:** aggregate both sides to the same grain (state and fiscal year) before joining, and confirm both use the same fiscal-versus-calendar year convention. A shared geography and date dimension (the suggested extension above) makes this systematic.

---

## Governance & Compliance

### Data Classification

Every source in this domain is public federal data, so nothing here is classified or subject to FedRAMP handling. The sensitivity is not the data's origin but its content: incident and sentencing records describe individuals, which is why the generators hash identifiers and the Gold tables are published only at aggregate grain. In Purview terms, tag the Bronze and Silver tables as containing personal data; the Gold tables, being aggregates, are not.

### Lineage

Because the whole flow runs inside Fabric, end-to-end lineage is captured automatically: source file, Bronze table, Silver table, Gold table, semantic model, report. That lineage is the answer to the question a justice analyst will eventually be asked, "where did this number come from?" The lineage utilities in `notebooks/utils/lineage_utils.py` supplement the built-in tracking with explicit batch-level provenance.

### Retention

The Bronze tables are overwritten on each run, so the raw source files are the long-term record: retain them. Bronze and Silver tables are Delta, so time travel covers recent history and VACUUM policy governs how far back that reaches. There is no deletion requirement for this public data, but the GDPR cascading-delete pattern in `notebooks/silver/41_gdpr_cascading_delete.py` is the template if an individual-erasure obligation ever applied to a non-public variant.

### Responsible Use

Sentencing-disparity and clearance-rate analysis can inform policy, and descriptive aggregates are easy to misread. Two guardrails are worth stating plainly: disparity figures are descriptive associations, not evidence of individual bias, and any comparison should be read alongside the case counts (`total_cases`) behind it, since small-cell rates are noisy. The responsible-AI framing in `docs/best-practices/responsible-ai-framework.md` applies to any model trained on this data.

---

## Limitations & Data Caveats

The public federal sources are authoritative but not complete, and the gaps matter for interpretation:

- **NIBRS coverage is not universal.** Participation has historically been partial, so national offense totals are estimates weighted by coverage, not counts. Year-over-year comparisons across the SRS→NIBRS transition are especially sensitive to which agencies reported in each year.
- **Federal ≠ all crime.** DOJ, USSC, and BOP cover the federal system only. The vast majority of criminal justice is state and local, so these datasets describe federal enforcement priorities, not the national crime picture.
- **Sentencing records lag.** USSC data is released annually and describes closed cases, so the most recent fiscal year is always a partial view.
- **Synthetic data is illustrative.** When the pipeline runs on the generator rather than the real downloads, the distributions are realistic but invented — fine for demonstrating the architecture, not for drawing any real-world conclusion.

These caveats belong on the dashboard itself, not just in this doc: a clearance-rate trend that crosses the NIBRS transition, or a sentencing comparison that mixes federal and an implied national baseline, will mislead a reader who doesn't know the coverage story.

---

## Extending the Use Case

Natural next steps build on the Silver standardisation:

- **Recidivism linkage** — BOP release data joined back to sentencing records would support outcome analysis, though it requires a non-public data-sharing agreement and would move the domain out of the public-data posture described above.
- **Real-time alerting** — a live incident feed landing through an Eventstream into an Eventhouse would turn the annual batch picture into an operational one; the KQL and Data Activator patterns in `docs/features/real-time-intelligence.md` and `docs/best-practices/alerting-data-activator.md` are the starting point.
- **Copilot grounding** — the Gold tables and this doc are exactly the kind of content the repo's Copilot Chat grounds on, so a well-formed Gold layer here directly improves natural-language answers about federal justice trends.
- **Cross-domain enrichment**: adding shared geography and date dimensions, then joining the Gold tables against the SBA, USDA and antitrust domains, opens economic-context questions: do lending deserts correlate with enforcement intensity?

Each extension reuses the same medallion notebooks. The architecture is designed so adding a source or a domain is an increment, not a rebuild. That is the payoff for doing the standardisation once, in Silver, and checking it with quality gates.

---

## Implementation in Fabric

### Table Inventory

The tables for this domain are the DOJ tables listed under [Table Inventory by Layer and Grain](#table-inventory-by-layer-and-grain). The three that matter for the federal justice demo are:

| Layer | Table | Source | Description |
|-------|-------|--------|-------------|
| Gold | `gold_doj_crime_trends` | `silver_doj_crime_stats` | Incidents, arrests, clearance and arrest rates, firearm share and year-over-year change by state, offense category and year |
| Gold | `gold_doj_sentencing_analytics` | `silver_doj_federal_cases` | Sentence length, guideline compliance, plea and trial rates, fines and restitution by district, offense category and fiscal year |
| Gold | `gold_doj_drug_enforcement` | `silver_doj_drug_enforcement` | Seizures, quantity, street value, arrests and seizure mode shares by DEA region, drug type and fiscal year |

### Notebook Sequence

```
notebooks/bronze/18_bronze_doj.py        -> Ingest crime, federal case, antitrust and drug data
notebooks/silver/18_silver_doj.py        -> Cleanse, validate and derive columns for all four domains
notebooks/gold/19_gold_doj_analytics.py  -> Build the four gold_doj_* tables
```

Run them in that order. The Gold notebook has four sections: crime trends, federal sentencing, antitrust enforcement and drug enforcement. A separate FBI NIBRS ingest, a BOP population ingest and a prosecution funnel notebook do not exist; they are **suggested extensions** if you want to cover those analyses.

---

## Power BI Visualizations

### Recommended Visuals

| Visual | Type | Table and columns | Purpose |
|--------|------|-------------------|---------|
| **Crime Map** | Filled map | `gold_doj_crime_trends`: `state_code`, `total_incidents` | Geographic distribution of incidents by state |
| **Clearance Rate Comparison** | Clustered bar | `gold_doj_crime_trends`: `offense_category`, `clearance_rate` | Clearance rates by offense category |
| **Crime Trend** | Line chart | `gold_doj_crime_trends`: `reporting_year`, `total_incidents`, `yoy_change` | Incident volume and change over time |
| **Guideline Compliance** | 100% stacked bar | `gold_doj_sentencing_analytics`: `within_guidelines_pct`, `below_guidelines_pct`, `above_guidelines_pct` | Below, within and above guideline sentences by district |
| **Plea and Trial Rates** | Clustered column | `gold_doj_sentencing_analytics`: `plea_rate`, `trial_rate` | Resolution mix by offense category |
| **Sentence Length by District** | Bar chart | `gold_doj_sentencing_analytics`: `district_court`, `avg_sentence_months` | District comparison of average sentence |
| **Drug Seizure Treemap** | Treemap | `gold_doj_drug_enforcement`: `drug_type`, `dea_region`, `total_quantity_kg` | Seizure volume by drug type and region |
| **Street Value Trend** | Line chart | `gold_doj_drug_enforcement`: `fiscal_year`, `total_street_value` | Estimated street value over time |

A prosecution funnel and a mandatory-minimum trend would need stage-level case data and mandatory-minimum flags that the shipped Gold tables do not carry.

### DAX Measures

The first four measures are defined in the demo manifest. The remaining measures use real columns of the Gold tables.

```dax
Total Incidents = SUM(gold_doj_crime_trends[total_incidents])

Total Arrests = SUM(gold_doj_crime_trends[total_arrests])

Sentenced Cases = SUM(gold_doj_sentencing_analytics[total_cases])

Drug Street Value = SUM(gold_doj_drug_enforcement[total_street_value])
```

```dax
// Clearance Rate recomputed from counts so it is correct at any grain
Clearance Rate =
DIVIDE(
    SUM(gold_doj_crime_trends[cleared_incidents]),
    SUM(gold_doj_crime_trends[total_incidents]),
    0
)

// Below-Guideline Rate: share of sentences below the guideline range
Below Guideline Rate =
DIVIDE(
    SUM(gold_doj_sentencing_analytics[below_guidelines_count]),
    SUM(gold_doj_sentencing_analytics[total_cases]),
    0
)

// Guilty Plea Rate: share of cases resolved by a guilty plea
Guilty Plea Rate =
DIVIDE(
    SUM(gold_doj_sentencing_analytics[guilty_plea_count]),
    SUM(gold_doj_sentencing_analytics[total_cases]),
    0
)
```

---

## Fabric Capability Refresh (verified 2026-12-04)

This section maps the 2026 Fabric security, resilience and government-cloud capabilities onto the justice-analytics story above. Everything here is **authored guidance that was not executed in Fabric**, grounded in the Microsoft Learn articles named in each group and in the [capability coverage matrix](../validation/fabric-capability-coverage.yaml). The data in this use case is public, so these controls demonstrate patterns you would apply to genuinely sensitive justice records; they are controls and caveats, not a certification or an authorization to hold regulated data.

### Group 1: One rulebook for who may see which cases, rows and columns

**Business outcome.** A sentencing analyst, a research partner and a program auditor all query the same `gold_doj_sentencing_analytics` table, but the analyst sees district-level rows only for the districts assigned to them, the research partner sees de-identified columns, and the auditor sees everything. Defining that once, where the data lives, keeps Spark notebooks, the SQL analytics endpoint and the Direct Lake model consistent instead of re-implementing it in three places.

**What to use (status).**

| Control | Status | Notes that change the design |
|---|---|---|
| OneLake security data access roles (Read or ReadWrite scoped to tables, folders, schemas) | GA | Created by workspace Admin or Member; roles apply to Viewer and read-only users, while Admin, Member and Contributor are not restricted by them; a lakehouse supports Read and ReadWrite, mirrored databases and catalogs Read |
| Row-level and column-level security inside a role | GA | Only on Delta Parquet or virtualised Iceberg tables; roles combine as a union (SQL endpoint CLS intersects); a `SELECT *` over a table with hidden columns errors on the SQL endpoint and semantic model, so publish views or explicit column lists |
| SQL analytics endpoint security modes | GA | User identity mode enforces OneLake roles and ignores SQL `GRANT/REVOKE`; delegated mode uses SQL-native security and blocks shortcuts whose source has OneLake RLS/CLS; the item owner cannot be a service principal |
| Authorized third-party engines | **Public preview** | The engine must register as an authorized engine; unauthorized engines are blocked from RLS/CLS tables. Label any demo of this as preview |

**Prerequisites.** A Fabric workspace on the use case's F64 capacity; a schema-enabled lakehouse (non-schema lakehouses cannot preview RLS/CLS-secured tables); Entra security groups for the three personas (analyst, partner, auditor) rather than named users; workspace Admin or Member to author roles. Tenant settings and license needs are covered in [Administration, licensing and permissions](../features/administration-licensing-and-permissions.md).

**Runnable asset.** [OneLake data security walkthrough](../tutorials/capability-refresh/operations/03-onelake-data-security/README.md) (with its [test plan](../tutorials/capability-refresh/operations/03-onelake-data-security/TEST_PLAN.md)) and the canonical [OneLake security](../features/onelake-security.md) page. For the layered model see [OneLake security in context](../best-practices/security/onelake-defense-in-depth.md).

**How to verify (including the role-negative check).**

1. As a persona in the analyst role, count rows in `gold_doj_sentencing_analytics` from a notebook and from the SQL analytics endpoint; both must return only the assigned districts.
2. As the partner persona, confirm the hidden columns are absent in Spark and that `SELECT *` on the SQL endpoint fails rather than silently dropping them.
3. **Negative:** as a user in no data access role who holds only Viewer, confirm the table returns nothing through OneLake, then confirm a workspace Contributor test account is **not** restricted (so nobody mistakes roles for a control over elevated workspace roles).
4. Switch the endpoint to delegated mode on a copy and confirm that a shortcut to an RLS-protected source is refused, which proves the mode choice matters.

**Coverage rows:** `ops-onelake-security-data-access-roles`, `ops-onelake-security-rls-cls`, `ops-onelake-security-sql-endpoint-modes`, `ops-onelake-security-authorized-third-party-engines`.

### Group 2: Surviving a regional outage for case-trend reporting

**Business outcome.** The annual crime-trend and sentencing reports are statutory-style deliverables that should be recoverable if the home region has a disaster. OneLake geo-replication through the capacity disaster-recovery setting gives a replicated copy of lakehouse data, with a clear cost and a clear limit on how fast the setting can be changed.

**Prerequisites and caveats.**

- It is a **capacity setting**: turn on the disaster recovery switch on the capacity settings page, where the region has a supported Azure pair. After you change it you must wait **30 days** before changing it again, and replication can take a while to begin; check the **OneLake Geo-replication** column for each workspace.
- It consumes extra storage and transactions billed as **BCDR Storage** and **BCDR Operations**; watch them in the Capacity Metrics app.
- Power BI BCDR is always supported regardless of the switch. KQL databases and querysets that sit outside OneLake need their own approach, and in regions without a Fabric-supported pair the capacity itself may be unusable even though the data is replicated.

**Runnable asset.** [Resilience and government clouds walkthrough](../tutorials/capability-refresh/operations/08-resilience-and-government-clouds/README.md), [Disaster recovery and BCDR](../best-practices/disaster-recovery-bcdr.md) and [Disaster recovery execution](../runbooks/disaster-recovery-execution.md).

**How to verify.** Read-only first: record the capacity's disaster-recovery setting and each workspace's geo-replication status. Do not toggle the setting as a test; the 30-day lock makes a trial change costly. Confirm the BCDR meters appear in the Metrics app after the next billing window.

**Coverage rows:** `ops-onelake-dr-geo-replication`.

### Group 3: Choosing the right cloud for justice data

**Business outcome.** The same medallion design can be hosted in commercial Fabric (including for GCC organizations) or in Fabric for GCC High, but the item list, controls and compliance posture are not the same, and the choice is made by the data's regulatory category rather than by convenience.

**What Microsoft Learn states (as of the 2026-11-30 GCC High article).**

- **GCC High** is available only in US Gov Virginia and US Gov Texas, requires an eligibility intake, has no free licenses or trials (a Power BI Pro license is required to create items, plus a Fabric capacity for other workloads), and uses its own sign-in and API endpoints. Lakehouse, SQL analytics endpoint, notebooks, Spark job definitions, environments, pipelines, Dataflow Gen2, copy jobs, warehouses, SQL database, mirrored Azure SQL Database, Real-Time Intelligence items, deployment pipelines and variable libraries are listed. **Not supported:** customer-managed keys, outbound access protection, workspace identity, workspace monitoring, workspace-level private link, user data functions, Fabric IQ items and most mirroring sources; shortcuts are limited to Azure Blob Storage and ADLS Gen2, and tenant-level private link is supported. Microsoft states that FedRAMP High authorization for GCC High is **under assessment**.
- **Commercial Fabric for GCC customers** keeps Power BI in GCC and runs Fabric workloads in the commercial cloud under a signed amendment. Learn describes the commercial Fabric service as FedRAMP High authorized but states that **GCC commitments (data residency, personnel screening) do not apply**, that Microsoft does not represent it meets GCC, GCC High or DoD requirements, that data can leave the GCC environment, and that you must decide whether use complies with your obligations. CJIS, DFARS and CMMC are not covered there.

**Design consequence for this use case.** The public datasets here can run in commercial Fabric. Records subject to CJIS or similar requirements belong in GCC High, where the controls this page recommends elsewhere (customer-managed keys, workspace identity, outbound access protection) are **not available**, so compensating controls and an explicit risk acceptance are needed. Commercial documentation does not establish that any 2026 feature is available in GCC or FedRAMP boundaries; verify each capability against the GCC High article before promising it.

**Runnable asset.** [Resilience and government clouds walkthrough](../tutorials/capability-refresh/operations/08-resilience-and-government-clouds/README.md) and [Microsoft Fabric for US Government](../features/fabric-us-government.md).

**How to verify.** Treat this as a read-only assessment: list the items and controls your design needs and tick each against the current GCC High table, then record the gaps and the approving official's decision. No tenant action is required.

**Coverage rows:** `ops-fabric-gcc-high-restrictions`, `ops-fabric-gcc-commercial`.

---

## Published References

### Primary Data Sources

- **FBI Crime Data Explorer (CDE)** — NIBRS data, offense statistics, law enforcement data
  https://cde.ucr.cjis.gov

- **DOJ Open Data Portal** — Federal case data, grants, and agency statistics
  https://www.justice.gov/open/open-data

- **U.S. Sentencing Commission Research** — Individual sentencing datafiles, annual reports, guideline manuals
  https://www.ussc.gov/research

- **Bureau of Justice Statistics (BJS)** — Victimization, corrections, courts, law enforcement statistics
  https://bjs.ojp.gov

- **Bureau of Prisons (BOP) Statistics** — Inmate population, demographics, facility data
  https://www.bop.gov/about/statistics/

- **DEA Data and Statistics** — Drug seizure data, national threat assessments
  https://www.dea.gov/resources/data-and-statistics

### Research & Academic Sources

- **ICPSR National Archive of Criminal Justice Data (NACJD)**
  https://www.icpsr.umich.edu/web/pages/NACJD/index.html

- **Vera Institute of Justice — Incarceration Trends**
  https://github.com/vera-institute/incarceration-trends

- **DOJ Antitrust Case Filings** (for white-collar crime cross-reference)
  https://www.justice.gov/atr/antitrust-case-filings

---

## Microsoft Published Resources

The following Microsoft-published white papers and reference architectures support building federal justice analytics on Azure and Microsoft Fabric:

- **Azure for Government — Justice & Public Safety** — Azure Government capabilities for law enforcement and justice agencies
  https://learn.microsoft.com/en-us/azure/azure-government/documentation-government-overview-jps

- **The Future of Public Safety and Justice** — Microsoft e-book on digital transformation in public safety
  https://info.microsoft.com/ww-landing-the-future-of-public-safety-and-justice.html

- **Microsoft Fabric Security White Paper** — Data protection and governance for sensitive criminal justice data
  https://learn.microsoft.com/en-us/fabric/security/white-paper-landing-page

- **Medallion Lakehouse Architecture in Fabric** — Official guidance for the Bronze/Silver/Gold pattern
  https://learn.microsoft.com/en-us/fabric/onelake/onelake-medallion-lakehouse-architecture

- **Real-Time Fraud Detection with Azure Stream Analytics** — Applicable pattern for real-time crime alert systems
  https://learn.microsoft.com/en-us/azure/stream-analytics/stream-analytics-real-time-fraud-detection

- **Azure Synapse Analytics Security White Paper** — Security architecture patterns for analytics workloads
  https://learn.microsoft.com/en-us/azure/synapse-analytics/guidance/security-white-paper-introduction

- **Cloud-Scale Analytics (Cloud Adoption Framework)** — Enterprise data governance and data mesh patterns
  https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/scenarios/cloud-scale-analytics/

---

## Related Documentation

- [Antitrust Analytics](antitrust-analytics.md)
- [Use Cases Index](index.md)
- [Published References Catalog](references/README.md)
- [Medallion Architecture Deep Dive](../best-practices/medallion-architecture-deep-dive.md)

---

*Last Updated: 2026-04-23*
