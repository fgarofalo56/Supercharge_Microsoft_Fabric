---
hero: assets/heroes/healthcare.svg
hero_alt: Tribal health analytics + IHS reporting
type: feature
---
# Tribal Health Analytics

> Leveraging Microsoft Fabric to analyze health disparities, chronic disease burden, and facility utilization across Indian Health Service regions using publicly available federal health data while respecting tribal data sovereignty.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy tribal-health-analytics
    python -m scripts.demo_deploy validate tribal-health-analytics
    python -m scripts.demo_deploy local-run tribal-health-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Tribal Health Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_tribal_community_kpis`, `gold_tribal_population_health`, `gold_tribal_patient_360`, a report, and a published Data Agent. The report has three pages: Overview, Why and Worklist.

> **Scope note: shipped versus illustrative.** The repository ships a working Bronze/Silver/Gold pipeline over **synthetic** tribal health encounter records (`notebooks/bronze/07_bronze_tribal_health.py`, `notebooks/silver/07_silver_tribal_health.py`, `notebooks/gold/07_gold_tribal_health_360.py`). It writes `gold_tribal_community_kpis`, `gold_tribal_population_health` and `gold_tribal_patient_360`. The public-aggregate analyses on this page (health disparity index, chronic disease trends, facility utilization benchmarking, SDOH composite and the cross-agency joins) are **proposed methodology**. Their PySpark and SQL samples read and write illustrative `example_` tables that no notebook creates. The aggregate-only principle below governs that methodology and any real-data use; the demo notebooks never touch real tribal records. See [Table Inventory](#table-inventory) for what exists.

---

## Executive Summary

American Indian and Alaska Native (AI/AN) communities experience persistent health disparities that rank among the most severe of any population group in the United States. Life expectancy for AI/AN individuals is 5.5 years less than the U.S. average, with disproportionately higher rates of diabetes, heart disease, substance use disorders, and suicide. The Indian Health Service (IHS), a federal agency within the Department of Health and Human Services, provides health care to approximately 2.6 million enrolled members of 574 federally recognized tribes across 12 administrative areas. Despite this mandate, IHS has historically operated with per-capita funding roughly 40% below the national average for health expenditures, creating resource allocation challenges that demand data-driven optimization.

Microsoft Fabric enables a unified analytics platform for tribal health intelligence by consolidating publicly available federal health datasets — IHS aggregate statistics, CDC disease surveillance, BRFSS behavioral risk factors, AHRQ hospital utilization, and CMS facility data — into a medallion lakehouse architecture. Critically, this use case operates exclusively on **publicly available, aggregate federal data** and does not access, store, or process tribally controlled health records. All tribal-specific data remains under tribal sovereignty. This approach demonstrates how:

- **Health disparity index calculation** quantifying gaps between AI/AN and national benchmarks across chronic disease, behavioral health, and access-to-care indicators
- **Chronic disease prevalence modeling** using CDC WONDER and BRFSS data to identify regional patterns in diabetes, cardiovascular disease, and substance use disorders
- **IHS facility utilization analysis** benchmarking service delivery against demand using publicly reported IHS workload data
- **Environmental health correlation** linking EPA environmental justice data and USDA food access metrics to health outcomes in AI/AN service areas

---

## Data Sovereignty & Compliance

### Tribal Data Sovereignty

**This use case adheres to the fundamental principle that tribes are sovereign nations with inherent authority over their data.** Tribal data sovereignty — the right of tribal nations to govern the collection, ownership, and application of their data — is recognized by federal policy, tribal law, and research ethics frameworks including the CARE Principles for Indigenous Data Governance (Collective Benefit, Authority to Control, Responsibility, Ethics).

**What this use case DOES:**
- Uses only publicly available, aggregate federal datasets published by IHS, CDC, CMS, and other federal agencies
- Analyzes data at the IHS Area or state level, never at the tribal or individual level
- Demonstrates analytical patterns that tribes could adapt with their own sovereign data
- Respects all data use agreements and terms of service for federal data sources

**What this use case DOES NOT do:**
- Access, store, or process real tribally controlled health records or real patient-level data. The shipped demo notebooks process synthetic encounter records only, with hashed patient identifiers
- Use IHS Electronic Health Record (EHR) data, which is subject to tribal consent
- Make claims about specific tribes, communities, or individuals
- Override tribal authority over health data governance

### Why Aggregate-Only Is a Design Principle, Not a Limitation

The decision to use only publicly available aggregate federal data is the most consequential architectural choice in this use case, and it is worth being explicit about why it is a feature rather than a compromise. Tribal data sovereignty is not a compliance checkbox to be routed around with enough de-identification; it is a recognition that AI/AN health data has been extracted from Native communities for generations without their consent or benefit, and that the corrective is tribal control over collection, ownership, and use. A demonstration that quietly pulled patient-level IHS records — even legally, even de-identified — would reproduce exactly the extractive pattern the sovereignty framework exists to end. The aggregate-only constraint is how this use case avoids that.

The constraint also turns out to be analytically honest. The questions this use case answers — where are the worst disparities, which areas have capacity gaps, which disease burdens are accelerating — are population-level questions, and population-level questions are correctly answered with population-level data. CDC WONDER mortality rates and BRFSS prevalence estimates are the same sources the federal government itself uses to allocate IHS funding; building the analysis on them means the conclusions are reproducible by anyone, auditable by the tribes concerned, and free of the consent and IRB overhead that patient-level work would carry. The patterns demonstrated here — disparity indexing, trend detection, capacity benchmarking — are deliberately portable: a tribe that *does* want to run them against its own sovereign data can lift the notebooks wholesale and point them at its own lakehouse, under its own governance, which is precisely the outcome the CARE principles are meant to produce.

### Regulatory Compliance Framework

| Regulation | Applicability | Implementation |
|------------|---------------|----------------|
| **HIPAA** (45 CFR Parts 160, 164) | All individually identifiable health information | Only aggregate, de-identified federal data used; no PHI |
| **42 CFR Part 2** | Substance use disorder treatment records | No SUD patient records accessed; only aggregate prevalence data from BRFSS |
| **Indian Self-Determination Act** (P.L. 93-638) | Tribal control of health programs | Analysis supports tribal decision-making without usurping tribal authority |
| **CARE Principles** | Indigenous data governance | Aggregate analysis designed to benefit tribal communities |
| **OMB Circular A-130** | Federal data management | Federal datasets used per their published terms of service |
| **FedRAMP** | Cloud security for federal data | Commercial Fabric is FedRAMP High authorized; Fabric in GCC High is under assessment (as of December 2026). See [Fabric in US Government clouds](../features/fabric-us-government.md) |

### Data Classification

All data in this use case is classified as **PUBLIC** or **CONTROLLED UNCLASSIFIED INFORMATION (CUI)** per federal data classification standards. No data classified as Protected Health Information (PHI), Personally Identifiable Information (PII), or tribally restricted information is used.

---

## Data Sources

### Primary Sources

| Source | Agency | URL | Data Available |
|--------|--------|-----|----------------|
| IHS Fact Sheets & Statistics | IHS/HHS | https://www.ihs.gov/newsroom/factsheets/quicklook/ | Aggregate IHS service population, funding, workload statistics |
| CDC WONDER | CDC | https://wonder.cdc.gov | Mortality data, natality, population estimates by race/ethnicity |
| BRFSS Annual Survey | CDC | https://www.cdc.gov/brfss/ | Behavioral risk factors, chronic disease prevalence by demographics |
| HCUP Statistical Briefs | AHRQ | https://hcup-us.ahrq.gov | Hospital utilization, costs, and outcomes data |
| CMS Provider Data | CMS | https://data.cms.gov | Medicare/Medicaid provider enrollment, quality measures |

### Supporting Sources

| Source | Agency | URL | Use In Analytics |
|--------|--------|-----|------------------|
| EJSCREEN | EPA | https://19january2025snapshot.epa.gov/ejscreen/ | Environmental justice indicators for AI/AN areas. EPA removed the live tool in February 2025; the link is EPA's archived snapshot |
| Food Access Research Atlas | USDA | https://www.ers.usda.gov/data-products/food-access-research-atlas/ | Food desert identification in tribal service areas |
| SDOH Data | HHS | https://health.gov/healthypeople | Social determinants of health framework and benchmarks |
| Area Health Resource Files | HRSA | https://data.hrsa.gov/topics/health-workforce/ahrf | Health workforce availability by county |
| National Vital Statistics | NCHS | https://www.cdc.gov/nchs/nvss/ | Birth and death registration statistics |
| SAMHSA NSDUH | SAMHSA | https://www.samhsa.gov/data/nsduh | Substance use and mental health prevalence data |

---

## Health Disparity Index Calculation

### Background

Health disparities between AI/AN populations and the general U.S. population are documented across virtually every health indicator tracked by the federal government. The IHS reports that AI/AN individuals die at higher rates than other Americans from chronic liver disease (368% higher), diabetes (177% higher), assault/homicide (82% higher), and intentional self-harm/suicide (60% higher). Quantifying these disparities as a composite index enables prioritized resource allocation and intervention targeting.

The Health Disparity Index (HDI) calculated here uses publicly available CDC WONDER mortality data and BRFSS prevalence data, comparing AI/AN age-adjusted rates to national benchmarks across multiple health domains.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Silver → Gold: Health Disparity Index Calculation
# MAGIC Calculates composite health disparity indices comparing AI/AN
# MAGIC age-adjusted rates to national benchmarks using CDC public data.
# MAGIC
# MAGIC **DATA NOTE:** This analysis uses ONLY publicly available aggregate
# MAGIC federal data. No tribal-specific or patient-level data is accessed.

# COMMAND ----------

from pyspark.sql import functions as F

# Read Silver CDC WONDER mortality data (age-adjusted rates)
df_mortality = spark.read.format("delta").load(
    "Tables/example_tribal_cdc_mortality_rates"
)

# Read Silver BRFSS prevalence data
df_brfss = spark.read.format("delta").load(
    "Tables/example_tribal_brfss_prevalence"
)

# Define health disparity domains and national benchmarks
# Source: CDC WONDER, age-adjusted rates per 100,000 (2020-2022)
national_benchmarks = {
    "all_cause_mortality": 835.4,
    "diabetes_mortality": 25.4,
    "chronic_liver_disease": 12.8,
    "heart_disease_mortality": 173.8,
    "suicide_mortality": 14.0,
    "unintentional_injury": 57.6,
}

# Calculate disparity ratios (AI/AN rate / national rate)
for condition, benchmark in national_benchmarks.items():
    df_mortality = df_mortality.withColumn(
        f"{condition}_disparity_ratio",
        F.when(
            F.col("race_ethnicity") == "American Indian or Alaska Native",
            F.col(f"{condition}_rate") / F.lit(benchmark)
        )
    )

# Aggregate to IHS Area level
disparity_cols = [f"{c}_disparity_ratio" for c in national_benchmarks.keys()]

df_hdi = (
    df_mortality
    .filter(F.col("race_ethnicity") == "American Indian or Alaska Native")
    .groupBy("ihs_area", "state", "reporting_year")
    .agg(
        *[F.avg(c).alias(c) for c in disparity_cols],
        F.count("*").alias("data_points"),
    )
    .withColumn(
        "composite_hdi",
        F.round(
            (F.col("all_cause_mortality_disparity_ratio") * 0.25 +
             F.col("diabetes_mortality_disparity_ratio") * 0.20 +
             F.col("heart_disease_mortality_disparity_ratio") * 0.15 +
             F.col("chronic_liver_disease_disparity_ratio") * 0.15 +
             F.col("suicide_mortality_disparity_ratio") * 0.15 +
             F.col("unintentional_injury_disparity_ratio") * 0.10),
            3
        )
    )
    .withColumn(
        "disparity_level",
        F.when(F.col("composite_hdi") >= 2.0, "SEVERE")
        .when(F.col("composite_hdi") >= 1.5, "SIGNIFICANT")
        .when(F.col("composite_hdi") >= 1.2, "MODERATE")
        .otherwise("NEAR_PARITY")
    )
)

df_hdi.write.format("delta").mode("overwrite").option(
    "overwriteSchema", "true"
).saveAsTable("lh_gold.example_tribal_health_disparity_index")

severe = df_hdi.filter(F.col("disparity_level") == "SEVERE").count()
print(f"IHS Area-years with SEVERE health disparities: {severe}")
```

### Why a Composite Index, and Why These Weights

A composite index exists because no single disparity tells a decision-maker where to act. Chronic liver disease mortality runs 368% above the national rate; suicide runs 60% above. Both are urgent, but they are not the same magnitude of problem, and a program officer allocating a fixed prevention budget needs a single ranked list, not six separate ratios that each demand attention. The composite HDI collapses the six domain ratios into one number per IHS area so that areas can be ranked and the worst can be triaged first. That is the entire justification for compositing — it is a prioritization device, not a scientific measurement, and it should be read that way.

The weights are judgment, and the doc shows them explicitly for that reason. All-cause mortality carries the most weight (0.25) because it is the most complete signal — it captures everything the specific causes miss. Diabetes and heart disease follow because they are the largest *modifiable* burdens, the conditions where screening and treatment programs demonstrably move the number. Suicide and unintentional injury carry less weight not because they matter less to the families affected, but because they are smaller absolute contributors to the mortality gap and are addressed by different interventions (behavioral health, injury prevention) than the chronic-disease programs this index is meant to steer. A reader who disagrees with the weights can change them and recompute — the code is transparent — but the weights must be stated, because an unstated weighting is an unstated value judgment about which deaths count most.

The disparity thresholds (SEVERE at ≥2.0, SIGNIFICANT at ≥1.5) are calibrated so that SEVERE means "the average AI/AN person in this area dies of these causes at twice the national rate." That is a defensible line for escalation: at 2× the benchmark, the disparity is no longer a tail effect or a coding artifact but a structural gap that warrants a structural response.

---

## Chronic Disease Prevalence Modeling

### Background

Diabetes affects AI/AN adults at 2.3 times the rate of non-Hispanic white adults, making it the most significant chronic disease disparity in Indian Country. The Behavioral Risk Factor Surveillance System (BRFSS), administered by the CDC, provides state-level prevalence estimates for diabetes, cardiovascular disease, obesity, smoking, and other chronic conditions by race and ethnicity. While BRFSS sample sizes for AI/AN populations are small in many states (requiring multi-year aggregation), the data enables regional pattern identification that supports IHS resource planning.

This analysis models chronic disease prevalence trends across IHS service areas, identifying regions with accelerating disease burden that may require expanded screening, treatment, and prevention programs.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Gold: Chronic Disease Prevalence Trends by IHS Area
# MAGIC Models multi-year chronic disease prevalence using BRFSS data
# MAGIC to identify accelerating disease burden in AI/AN service areas.
# MAGIC
# MAGIC **DATA NOTE:** BRFSS provides aggregate prevalence estimates.
# MAGIC No individual-level or tribal-specific records are accessed.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Read Silver BRFSS prevalence data (AI/AN filtered, multi-year pooled)
df_brfss = spark.read.format("delta").load(
    "Tables/example_tribal_brfss_prevalence"
)

# Focus on key chronic conditions
conditions = [
    "diabetes_prevalence_pct",
    "heart_disease_prevalence_pct",
    "obesity_prevalence_pct",
    "smoking_prevalence_pct",
    "heavy_drinking_prevalence_pct",
    "no_health_insurance_pct",
]

# Calculate 3-year rolling averages to smooth small sample effects
area_window = Window.partitionBy("ihs_area", "condition").orderBy("survey_year")
rolling_window = Window.partitionBy("ihs_area", "condition").orderBy("survey_year").rowsBetween(-2, 0)

# Unpivot conditions for trend analysis
df_unpivoted = df_brfss.selectExpr(
    "ihs_area", "state", "survey_year",
    "stack(6, "
    "'diabetes', diabetes_prevalence_pct, "
    "'heart_disease', heart_disease_prevalence_pct, "
    "'obesity', obesity_prevalence_pct, "
    "'smoking', smoking_prevalence_pct, "
    "'heavy_drinking', heavy_drinking_prevalence_pct, "
    "'uninsured', no_health_insurance_pct"
    ") as (condition, prevalence_pct)"
)

df_trends = (
    df_unpivoted
    .withColumn("rolling_avg_3yr", F.avg("prevalence_pct").over(rolling_window))
    .withColumn("prev_year_avg", F.lag("rolling_avg_3yr").over(area_window))
    .withColumn(
        "trend_direction",
        F.when(F.col("rolling_avg_3yr") > F.col("prev_year_avg") * 1.02, "INCREASING")
        .when(F.col("rolling_avg_3yr") < F.col("prev_year_avg") * 0.98, "DECREASING")
        .otherwise("STABLE")
    )
    .withColumn(
        "acceleration_flag",
        F.when(
            (F.col("trend_direction") == "INCREASING") &
            (F.col("prevalence_pct") > F.col("rolling_avg_3yr")),
            "ACCELERATING"
        ).otherwise("NORMAL")
    )
)

df_trends.write.format("delta").mode("overwrite").option(
    "overwriteSchema", "true"
).saveAsTable("lh_gold.example_tribal_chronic_disease_trends")

accelerating = df_trends.filter(F.col("acceleration_flag") == "ACCELERATING").count()
print(f"Condition-area-years with accelerating prevalence: {accelerating}")
```

### Why Rolling Averages, and Why the Acceleration Flag

BRFSS is a telephone survey, and its AI/AN subsample in any single state and year is small — sometimes a few hundred respondents. A prevalence estimate built on that few people has a wide confidence interval, and a single-year spike is as likely to be sampling noise as a real change in disease burden. The 3-year rolling average is the standard epidemiological answer: pooling three years of respondents triples the effective sample and smooths the noise, at the cost of blurring genuine year-over-year movement. That tradeoff is worth making here because the decision this analysis feeds — where to expand screening capacity — is a multi-year capital decision, not a weekly operational one. A planner does not need to know that prevalence ticked up last quarter; they need to know whether the trend over several years is rising, and the rolling average answers exactly that question.

The acceleration flag is the analytically important output, and it is deliberately conservative. A condition is flagged ACCELERATING only when the current year sits *above* an already-rising 3-year average — that is, when the trend is not just increasing but bending upward. This is the distinction that matters for resource timing: a steadily rising prevalence can be met with planned capacity growth, but an accelerating one means the plan you made two years ago is now too small, and the gap will widen faster than the budget cycle can react. The 2% threshold on the trend direction exists to suppress flag-flapping from trivial fluctuations; without it, a condition hovering at the boundary would oscillate between INCREASING and STABLE year to year, and the flag would lose credibility with the analysts who depend on it.

---

## IHS Facility Utilization Analysis

### Background

The Indian Health Service operates 24 hospitals, 50 health centers, and 28 health stations directly, with an additional 605 facilities operated by tribes and tribal organizations under the Indian Self-Determination and Education Assistance Act (P.L. 93-638). IHS publishes aggregate workload data including outpatient visits, inpatient days, dental visits, and community health contacts through its annual reports and fact sheets. Benchmarking these workload metrics against service population creates utilization rates that reveal where demand exceeds capacity, informing facility expansion and workforce recruitment priorities.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Gold: IHS Facility Utilization Benchmarking
# MAGIC Calculates facility utilization rates and identifies capacity
# MAGIC gaps using publicly available IHS workload statistics.
# MAGIC
# MAGIC **DATA NOTE:** Uses only aggregate IHS published workload data.
# MAGIC No facility-specific patient data or tribal records accessed.

# COMMAND ----------

from pyspark.sql import functions as F

# Read Silver IHS workload data (from published IHS fact sheets)
df_ihs = spark.read.format("delta").load(
    "Tables/example_tribal_ihs_workload"
)

# Read HRSA health workforce data for provider supply context
df_hrsa = spark.read.format("delta").load(
    "Tables/example_tribal_hrsa_workforce"
)

# Calculate utilization metrics per IHS Area
df_utilization = (
    df_ihs
    .groupBy("ihs_area", "fiscal_year")
    .agg(
        F.sum("user_population").alias("total_users"),
        F.sum("outpatient_visits").alias("total_op_visits"),
        F.sum("inpatient_days").alias("total_ip_days"),
        F.sum("dental_visits").alias("total_dental_visits"),
        F.sum("community_health_contacts").alias("total_ch_contacts"),
        F.sum("er_visits").alias("total_er_visits"),
        F.countDistinct("facility_id").alias("facility_count"),
    )
    .withColumn(
        "op_visits_per_user",
        F.round(F.col("total_op_visits") / F.col("total_users"), 2)
    )
    .withColumn(
        "dental_visits_per_user",
        F.round(F.col("total_dental_visits") / F.col("total_users"), 3)
    )
    .withColumn(
        "er_rate_per_1000",
        F.round(F.col("total_er_visits") / F.col("total_users") * 1000, 1)
    )
)

# Benchmark against national averages (AHRQ MEPS data)
# National avg outpatient visits: ~4.0/person/year
# National avg dental visits: ~0.44/person/year
# National avg ER visits: ~429 per 1,000
df_benchmarked = (
    df_utilization
    .withColumn("op_benchmark_ratio",
        F.round(F.col("op_visits_per_user") / 4.0, 2))
    .withColumn("dental_benchmark_ratio",
        F.round(F.col("dental_visits_per_user") / 0.44, 2))
    .withColumn("er_benchmark_ratio",
        F.round(F.col("er_rate_per_1000") / 429, 2))
    .withColumn(
        "capacity_assessment",
        F.when(
            (F.col("op_benchmark_ratio") < 0.7) &
            (F.col("er_benchmark_ratio") > 1.3),
            "CAPACITY_GAP"  # Low outpatient + high ER = access problem
        )
        .when(F.col("op_benchmark_ratio") < 0.7, "UNDERSERVED")
        .when(F.col("er_benchmark_ratio") > 1.5, "ER_OVERRELIANCE")
        .otherwise("ADEQUATE")
    )
)

df_benchmarked.write.format("delta").mode("overwrite").option(
    "overwriteSchema", "true"
).saveAsTable("lh_gold.example_tribal_facility_utilization")

gaps = df_benchmarked.filter(F.col("capacity_assessment") == "CAPACITY_GAP").count()
print(f"IHS Area-years with capacity gaps: {gaps}")
```

### Why the Capacity-Gap Signal Is a Combination, Not a Single Metric

The capacity assessment is the most decision-relevant output in this section, and it is deliberately a *combination* of two ratios rather than either one alone. Low outpatient utilization by itself is ambiguous — it could mean the population is underserved, or it could mean the population is healthy, or it could mean they are getting care elsewhere. High ER utilization by itself is equally ambiguous — it could reflect an access problem, or a genuinely sicker population, or a trauma-heavy service area. But low outpatient *and* high ER together is a specific and well-documented signature: people who cannot get timely primary care defer problems until they become emergencies, then present to the ED. That combination is what health-services researchers call the "ambulatory-care-sensitive" pattern, and it is the strongest signal available from aggregate data that a capacity gap — not a demand shortfall — is the binding constraint.

The thresholds (outpatient below 0.7× national, ER above 1.3× national) are set asymmetrically on purpose. The outpatient bar is below parity because the question is not "is this area average" but "is this area meaningfully behind"; 0.7 is the point at which the shortfall is large enough to be structural rather than statistical. The ER bar is above parity because ER overreliance is the *consequence* that confirms the access story. An area that trips both is flagged CAPACITY_GAP and routed to the top of the facility-expansion and workforce-recruitment list — which is the entire point of the exercise. The other categories (UNDERSERVED, ER_OVERRELIANCE) are real but lower-confidence signals, and keeping them distinct prevents a single ambiguous reading from triggering a capital commitment it cannot support.

---

!!! note "Deployment environment (US Government)"
    As of December 2026, eligible GCC organizations can run this use case in Commercial Fabric (FedRAMP High authorized; signed amendment required; GCC commitments such as data residency and personnel screening do not apply). Fabric in GCC High (US Gov Virginia and US Gov Texas, feature subset) is FedRAMP High under assessment. DoD impact levels are not announced. Choosing an environment is the customer's compliance determination; see [Fabric in US Government clouds](../features/fabric-us-government.md).

## Implementation in Fabric

### Table Inventory

The repository ships one Bronze, one Silver and one Gold notebook for tribal health. They process **synthetic encounter-level records** produced by the data generator (`generate.py --dataset tribal_health`), with patient identifiers hashed and a HIPAA consent flag verified at ingestion. This is different from the public aggregate sources used in the methodology sections above, which describe how real CDC, BRFSS and IHS aggregates would be analysed. Nothing in the shipped pipeline reads real tribal records.

| Layer | Table | Source | Description |
|-------|-------|--------|-------------|
| Bronze | `bronze_tribal_health_encounters` | Synthetic IHS-style encounters | Raw encounter records, written after PHI-masking and consent checks (`hipaa_consent` must be true), overwritten on each run |
| Silver | `silver_tribal_health_encounters` | `bronze_tribal_health_encounters` | Encounters with verified PHI masking, FHIR Encounter resource mapping, ICD-10 validation and enrichment, deduplication on patient, date and ICD-10 code, and standardised facility, service unit and area office names |
| Gold | `gold_tribal_patient_360` | `silver_tribal_health_encounters` | One row per hashed patient: encounter counts by type, diagnoses and medications, chronic condition flags and a `care_complexity` level |
| Gold | `gold_tribal_population_health` | `silver_tribal_health_encounters` | Per service unit: diabetes, behavioral health, emergency department, immunization, substance use and telehealth rates |
| Gold | `gold_tribal_community_kpis` | `silver_tribal_health_encounters` | Per IHS area office: patients, encounters, facilities, providers, chronic disease prevalence, telehealth, referral, follow-up and uninsured rates |

The public aggregate sources described on this page (CDC WONDER mortality, BRFSS prevalence, IHS workload fact sheets, CMS providers, HRSA workforce, EPA EJSCREEN and USDA food access) are not ingested by any notebook. The disparity index, chronic disease trend, facility utilization benchmarking and SDOH composite are **suggested extensions**, and their samples read and write illustrative `example_` tables.

### Notebook Sequence

1. `notebooks/bronze/07_bronze_tribal_health.py`: ingest synthetic encounter records from `Files/output/bronze_tribal_health_encounters.parquet`, verify PHI masking and consent before ingestion, and write an audit trail.
2. `notebooks/silver/07_silver_tribal_health.py`: verify masking (hashed `patient_id`, no raw SSN or date of birth), map to FHIR Encounter, validate ICD-10 codes, deduplicate and standardise facility and area office names.
3. `notebooks/gold/07_gold_tribal_health_360.py`: write the three Gold tables above.

### Why Multi-Year Pooling Would Live in Silver, Not Gold

This section describes the design for the suggested BRFSS extension. No notebook pools survey years today, and `example_tribal_brfss_prevalence` below is an illustrative name.

The BRFSS pooling step belongs in the Silver layer, and the placement encodes a data-quality principle worth naming. Pooling multiple survey years to reach an adequate AI/AN sample is a *cleaning and validity* operation: it changes the statistical reliability of the estimate, not its business meaning. Silver is where raw data becomes trustworthy data, so that is where pooling belongs. If it were deferred to Gold, every downstream consumer would have to know that the single-year prevalence figures were unreliable and re-implement the pooling themselves; some would, some would not, and the same question would get different answers depending on which analyst asked it. By pooling once, in Silver, every Gold table and every Power BI visual built on `example_tribal_brfss_prevalence` would inherit the same adequate sample, and the small-numbers problem is solved in one place.

This is the general medallion discipline applied to a domain-specific hazard. Bronze preserves the raw single-year records exactly as published, so nothing is lost and the unpooled data remains available for any analysis that genuinely needs annual resolution. Silver applies the transformation that makes the data safe to use. Gold consumes only the safe version. The layering is what makes it possible to say, of any number in a dashboard, "this estimate is based on an adequate sample" without re-deriving that fact each time. For a population whose small subsamples are the central data-quality challenge, that is the difference between an analysis people can act on and one they have to caveat every time they present it.

---

## Power BI Visualizations

### Recommended Visuals

| Page | Visual Type | Table and columns | Purpose |
|------|-------------|-------------------|---------|
| Community Overview | KPI cards + bar chart | `gold_tribal_community_kpis`: `area_office_std`, `total_patients`, `total_encounters` | Patients and encounters by IHS area office |
| Chronic Disease | Clustered bar | `gold_tribal_community_kpis`: `diabetes_prevalence_pct`, `behavioral_health_pct`, `substance_use_pct` | Chronic disease burden by area office |
| Access and Coverage | Table with conditional formatting | `gold_tribal_community_kpis`: `uninsured_rate_pct`, `referral_rate_pct`, `follow_up_rate_pct` | Areas with coverage or follow-up gaps highlighted |
| Service Unit Profile | Bar chart | `gold_tribal_population_health`: `service_unit_std`, `ed_visit_rate`, `diabetes_prevalence_rate` | Service unit comparison |
| Telehealth | Line or column chart | `gold_tribal_population_health`: `telehealth_adoption_rate`, `telehealth_encounters` | Telehealth adoption by service unit |
| Care Complexity | Donut chart | `gold_tribal_patient_360`: `care_complexity`, patient count | Distribution of patients by care complexity (aggregate only) |

A disparity-index radar, a benchmark bullet chart and a social determinants decomposition tree would need the suggested-extension tables.

### DAX Measures

The first four measures are defined in the demo manifest. The rest use real columns of the Gold tables.

```dax
Total Patients = SUM(gold_tribal_community_kpis[total_patients])

Total Encounters = SUM(gold_tribal_community_kpis[total_encounters])

// Patient-weighted diabetes prevalence across area offices
Diabetes Prevalence Pct =
DIVIDE(
    SUMX(
        gold_tribal_community_kpis,
        gold_tribal_community_kpis[diabetes_prevalence_pct] * gold_tribal_community_kpis[total_patients]
    ),
    SUM(gold_tribal_community_kpis[total_patients])
)

Telehealth Encounters = SUM(gold_tribal_population_health[telehealth_encounters])
```

```dax
// Patient-weighted uninsured rate across area offices
Uninsured Rate Pct =
DIVIDE(
    SUMX(
        gold_tribal_community_kpis,
        gold_tribal_community_kpis[uninsured_rate_pct] * gold_tribal_community_kpis[total_patients]
    ),
    SUM(gold_tribal_community_kpis[total_patients]),
    BLANK()
)

// ED Reliance: emergency encounters as a share of all encounters, by service unit
ED Encounter Share =
DIVIDE(
    SUM(gold_tribal_population_health[ed_encounters]),
    SUM(gold_tribal_population_health[total_encounters]),
    BLANK()
)

// Patients with high care complexity (aggregate count only; never expose patient rows)
High Complexity Patients =
CALCULATE(
    COUNTROWS(gold_tribal_patient_360),
    gold_tribal_patient_360[care_complexity] = "High"
)
```

The Gold notebook assigns `care_complexity` from the chronic condition count: High for three or more, Medium for two, Low for one and Routine for none.

---

## Cross-Domain Analysis

### Why Cross-Domain, and Why the Caution Matters

The three hypotheses below share a single analytical move: join a tribal health outcome against a *different* federal domain — food access, environmental burden, land geography — to test whether a social or environmental determinant explains the health disparity. This is where the unified platform earns its keep. Each of these datasets lives in a different agency, in a different format, at a different geographic grain; the reason these questions are rarely asked is not that they are uninteresting but that assembling the data to ask them has historically been a research project in itself. With USDA, EPA, DOI, and HHS data already conformed into the same lakehouse, the join is a notebook cell, and the question becomes cheap enough to ask routinely rather than once a decade.

The caution is the ecological fallacy, and it is not optional. These analyses correlate *area-level* exposures with *area-level* outcomes — a tract's food-desert percentage against a county's diabetes prevalence. A correlation at that grain does not establish that the individuals without food access are the same individuals with diabetes, and it does not establish causation in either direction. What it does establish is a *prioritized hypothesis*: an area where high food insecurity and high diabetes prevalence coincide is a place where a food-sovereignty or nutrition intervention is worth a closer, possibly individual-level, look. That is the correct epistemic status of these outputs — they are screening tools that tell a program officer where to point the next, deeper investigation, not evidence that an intervention will work. The doc labels them "hypotheses" rather than "findings" for exactly this reason, and any downstream use should preserve that framing. It is also why these joins are run on aggregate public data only: the ecological grain is the correct grain for a screening question, and attempting them at finer resolution would require the patient-level tribal data this use case has deliberately chosen not to touch.

### Hypothesis 1: Tribal Health × USDA — Food Access and Diabetes Prevalence

Food deserts — areas with limited access to affordable, nutritious food — disproportionately overlap with tribal lands. The USDA Food Access Research Atlas identifies low-access census tracts, and correlating these with BRFSS diabetes prevalence data in AI/AN populations can quantify the relationship between food access and the diabetes epidemic in Indian Country, supporting arguments for expanded nutrition programs and food sovereignty initiatives.

```python
# Cross-domain: USDA food access vs. diabetes prevalence in AI/AN areas
df_cross_food = (
    df_usda_food_access
    .filter(F.col("tract_overlaps_tribal_area") == True)
    .join(df_tribal_chronic_disease, on=["state", "county_fips"])
    .filter(F.col("condition") == "diabetes")
    .groupBy("ihs_area", "state")
    .agg(
        F.avg("low_access_pct").alias("avg_food_desert_pct"),
        F.avg("prevalence_pct").alias("avg_diabetes_prevalence"),
        F.count("*").alias("tracts_analyzed"),
    )
    .withColumn(
        "food_diabetes_correlation",
        F.corr("avg_food_desert_pct", "avg_diabetes_prevalence")
            .over(Window.partitionBy(F.lit(1)))
    )
)
```

### Hypothesis 2: Tribal Health × EPA — Environmental Justice and Health Outcomes

EPA's EJSCREEN environmental justice screening tool identifies communities with disproportionate environmental burdens. AI/AN communities near Superfund sites, TRI facilities, and areas with poor air or water quality may experience elevated rates of cancer, respiratory disease, and developmental health conditions. Correlating EPA environmental indicators with tribal health disparities strengthens the evidence base for environmental remediation prioritization.

```python
# Cross-domain: EPA environmental burden vs. tribal health disparities
df_cross_ej = (
    df_epa_ejscreen
    .filter(F.col("pct_aian") > 0.10)  # Tracts with >10% AI/AN population
    .join(df_tribal_health_disparity, on=["state_fips", "county_fips"])
    .select(
        "state", "county", "ihs_area",
        "pm25_score", "ozone_score", "lead_paint_score",
        "superfund_proximity_score", "rmp_proximity_score",
        "composite_hdi", "disparity_level",
    )
    .withColumn(
        "environmental_health_risk",
        F.when(
            (F.col("superfund_proximity_score") > 80) &
            (F.col("composite_hdi") >= 1.5),
            "HIGH_RISK_OVERLAP"
        ).otherwise("STANDARD")
    )
)
```

### Hypothesis 3: Tribal Health × DOI — Federal Trust Lands and Health Infrastructure

The Department of the Interior holds approximately 56 million acres in trust for tribal nations. The geographic distribution and remoteness of trust lands directly affects health care access — many IHS and tribal facilities serve populations spread across vast, rural geographies. Correlating DOI trust land data with IHS facility locations and HRSA health workforce data identifies service deserts where the combination of geography, workforce shortage, and population need is most acute.

```sql
-- Cross-domain: DOI trust land remoteness vs. health access
SELECT
    t.ihs_area,
    t.state,
    l.trust_land_acres,
    l.avg_distance_to_nearest_hospital_miles,
    w.primary_care_physicians_per_100k,
    u.op_visits_per_user,
    u.er_rate_per_1000,
    u.capacity_assessment,
    h.composite_hdi
FROM example_tribal_facility_utilization u
JOIN example_tribal_health_disparity_index h
    ON u.ihs_area = h.ihs_area AND u.fiscal_year = h.reporting_year
JOIN example_doi_trust_lands l
    ON u.ihs_area = l.ihs_area
JOIN example_tribal_hrsa_workforce w
    ON u.ihs_area = w.ihs_area
WHERE u.capacity_assessment IN ('CAPACITY_GAP', 'UNDERSERVED')
ORDER BY h.composite_hdi DESC
```

---

## Fabric Capability Refresh (verified 2026-12-04)

The use case above is built on public aggregate data, and its governing principle is respect for tribal data sovereignty. If a tribe, an IHS service unit or a partner health program later contributes **its own record-level data under a data sharing agreement**, the platform must be able to prove where that data can travel, who can read it and who holds the keys. This section maps the 2026 Fabric network-isolation, outbound-protection, key-management and access-control capabilities onto that need. All guidance is **authored from Microsoft Learn and the [coverage matrix](../validation/fabric-capability-coverage.yaml) and was not executed in Fabric**; the controls below are safeguards that support an agreement and a risk assessment, not a HIPAA, 42 CFR Part 2 or sovereignty certification. Preview items are marked and should not be presented as production controls.

Hands-on walkthroughs: [Network isolation and keys](../tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md) and [OneLake data security](../tutorials/capability-refresh/operations/03-onelake-data-security/README.md). Canonical page: [Network isolation, OAP and keys](../features/network-isolation-oap-and-keys.md). Before any demo, check the per-item [security feature availability matrix](https://learn.microsoft.com/fabric/security/security-feature-availability), because private link, CMK and OAP support differ by item type.

### Group 1: Reach the data only from approved networks

**Business outcome.** Clinical-informatics staff reach the Tribal Health workspace from the health program's network (or a partner tribe's, by agreement) and not from the public internet.

| Control | Status | Prerequisites and limits |
|---|---|---|
| Tenant-level Private Link and Block Public Internet Access | GA | Fabric admin tenant settings (Azure Private Links, Block Public Internet Access); about 10-20 minutes to apply; some scenarios are unsupported and blocked when public access is blocked; the Azure private link service uses type `Microsoft.PowerBI/privateLinkServicesForPowerBI` with target sub-resource `Tenant` |
| Workspace-level private link (inbound) | GA | F SKU only; tenant setting *Configure workspace-level inbound network rules*; re-register the `Microsoft.Fabric` resource provider; about 30 minutes to apply; one private link service per workspace using type `Microsoft.Fabric/privateLinkServicesForFabric` with sub-resource `workspace`; extensibility workloads are blocked; not available in GCC High |
| Workspace inbound access protection (deny public access) | GA | Tenant setting required; set through the communication policy API |
| Cross-tenant workspace private link | GA | `Microsoft.Fabric` resource provider registered in **both** tenants; the route for a partner tribe's tenant |
| Workspace IP firewall rules and inbound trusted resource instances | **Stage unconfirmed** | Current Learn text carries no stage label for the IP firewall (the inbound trusted resources setting is labelled preview); keep a private-link or break-glass path; do not make it the only control |
| Eventhouse workspace private link | GA per matrix | Covers supported ingestion, querying and monitoring in a private-link workspace; the underlying article was not fetched when the matrix was built |
| Conditional Access | GA | Configured in Microsoft Entra, not Fabric; target Power BI Service, Azure Data Explorer, Azure SQL Database, Azure Storage and Azure Cosmos DB with one common policy; continuous access evaluation session control is not supported |

**How to verify (read-only first, role-negative).** From an address on the approved network, open the workspace and read `gold_tribal_community_kpis`; from a public address the same request must be refused. For the workspace IP firewall (preview), repeat from an allowed and a disallowed address and label the result preview. Check that each item type you use appears as supported in the availability matrix. Rollback: restore the saved inbound policy and keep an admin path available before you change it.

**Coverage rows:** `ops-tenant-private-link`, `ops-workspace-private-link`, `ops-workspace-inbound-access-protection`, `ops-cross-tenant-workspace-private-link`, `ops-workspace-ip-firewall`, `ops-eventhouse-workspace-private-link`, `ops-conditional-access`, `ops-security-feature-availability-matrix`.

### Group 2: Keep the data from leaving, even by an authorized user's mistake

**Business outcome.** A notebook author with legitimate access should not be able to send tribal data to an unapproved storage account, web endpoint or partner tenant. Outbound access protection (OAP) makes the workspace default-deny for outbound connections and lets administrators allow only approved destinations.

| Scope | Allow-list mechanism | Status | Key limits |
|---|---|---|---|
| Workspace OAP core (block outbound public access, Git toggle) | Communication policy | GA | Admin role; F SKU; takes up to 15 minutes; not in GCC High; turning the tenant setting off disables OAP everywhere |
| Data connection rules (connectors, gateways, Git access) | Cloud and gateway connection rules | GA | Data Factory and mirrored databases; the portal cannot edit them while private links are enabled, so use the REST API |
| Managed private endpoints (Spark, lakehouse, notebooks, OneLake shortcuts) | Managed private endpoints | GA | Needs custom pools; data source admin approves each endpoint; Eventstream managed private endpoints are **preview** |
| Eventhouse OAP | Data connection rules | GA per matrix | Eventhouse-specific article not fetched at matrix time |
| Eventstream and Activator | Data connection rules | **Public preview** | Same-workspace destinations only; cross-workspace and external destinations blocked |
| Data agent and Operations agent | Data connection rules | **Public preview** | Operations agent is GA but its OAP support is preview; Power Automate and cross-workspace actions blocked; a data agent cannot publish to Copilot with OAP |
| Mirrored catalogs and Snowflake database items | Data connection rules | **Public preview** | Needs a rule for the catalog connection |
| Data Science (ML experiments and models) | None needed | **Public preview** | Notebook code stays under Data Engineering OAP |
| Admin posture API: List Networking Communication Policies | Tenant admin API | GA | `Tenant.Read.All`; Fabric admin or service principal |

**Runnable asset.** [Network isolation and keys walkthrough](../tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md) (read-only posture assessment by default) and the best-practice page [Outbound access protection](../best-practices/outbound-access-protection.md), which includes the rollout, verification and rollback checklist.

**How to verify (including the negative test).** Export the workspace's communication policy and confirm outbound is `Deny`; from a notebook or pipeline in the protected workspace connect to an approved destination (succeeds) and to a synthetic destination that is not allowed (fails). For the preview item types, repeat and label the result preview. Rollback: PUT the saved policy back and allow 15 minutes. A workspace with unsupported items cannot enable OAP, so inventory items first.

**Coverage rows:** `ops-outbound-access-protection-core`, `ops-oap-data-connection-rules`, `ops-oap-list-networking-policies-admin-api`, `ops-oap-realtime-intelligence`, `ops-oap-agents`, `ops-oap-mirrored-catalogs-snowflake`, `ops-oap-data-science`, `ops-managed-private-endpoints`, `ops-managed-private-endpoints-eventstream`, `ops-eventhouse-outbound-access-protection`.

### Group 3: Reach a firewalled data steward's storage, and hold the keys

**Business outcome.** A partner health program keeps its data in a firewalled ADLS Gen2 account and wants Fabric to read it without opening the firewall to the internet, and wants the program, not Microsoft, to control the encryption key for the workspace that holds the data.

- **Workspace identity (GA).** An automatically managed service principal Fabric creates for a workspace (workspace admin; any workspace except My workspace; no workspace role by default). It is used for connection authentication and for trusted workspace access. It is **not supported in GCC High or for cross-tenant B2B**, has a default cap of 10,000 identities per tenant, and cannot be restored once deleted.
- **Trusted workspace access (GA, F SKU only).** The firewalled storage account trusts the workspace through a resource instance rule created with an ARM template or PowerShell. It works for shortcuts, pipelines, `COPY`, semantic models and AzCopy, **not Spark** (use managed private endpoints), not across tenants, and not for shortcuts created before October 10, 2023.
- **Customer-managed keys for workspaces (GA).** Tenant setting *Apply customer-managed keys*; F SKU only (no trial); versionless RSA keys in Key Vault or Managed HSM (soft delete and purge protection on); not supported in GCC High. Spark temporary data, attached libraries, pipeline and copy-job metadata, ML metadata and policy-set items are **not** protected, and workspaces with unsupported items cannot enable it. Revoking the key makes workspace reads and writes fail within about 60 minutes. The assign, get and reset encryption APIs and the audit operations `ApplyWorkspaceEncryption` and `DisableWorkspaceEncryption` support automation and review.
- **Eventhouse CMK and CMK in BYOK-capacity workspaces.** Listed as **preview** and recorded as `unconfirmed` in the matrix; do not present these as production controls.

**Runnable asset.** [Network isolation and keys walkthrough](../tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md), [Identity and RBAC patterns](../best-practices/identity-rbac-patterns.md) and [Customer-managed keys](../best-practices/customer-managed-keys.md).

**How to verify.** For trusted workspace access, create a shortcut to the firewalled account and read one row, then confirm a workspace **without** a resource instance rule is refused. For CMK, read the encryption status (Active, Enable in progress or Failed) and review the audit entry; do not revoke a production key as a test. Rollback: delete the resource instance rule; for CMK, disable it only through the documented path while no encryption is in progress.

**Coverage rows:** `ops-trusted-workspace-access`, `ops-workspace-identity`, `ops-workspace-customer-managed-keys`, `ops-workspace-cmk-apis`, `ops-workspace-cmk-eventhouse-and-byok`.

### Group 4: Decide who inside the program may see which tables

**Business outcome.** Within the program, an epidemiologist, a clinic manager and a partner liaison need different views of `gold_tribal_population_health` and `gold_tribal_patient_360`, and the data steward must be able to audit those grants quickly.

- **Workspace roles (GA).** Admin, Member, Contributor and Viewer can be assigned to users, groups, Microsoft 365 groups, distribution lists and service principals; the highest role wins. A Viewer reads through the SQL endpoint (ReadData) but not OneLake files (ReadAll) unless OneLake security grants it.
- **Item permissions and sharing (GA).** Fabric evaluates three levels (Entra, Fabric, data). Sharing grants Read by default (metadata only); ReadData, ReadAll and Write gate SQL and OneLake data; compute-engine permissions and OneLake security are evaluated in order, and cross-tenant shares need explicit OneLake permissions.
- **OneLake catalog Secure tab (GA).** Admins and Members can bulk-manage workspace role assignments and create, edit and delete OneLake security roles across items; Contributors and Viewers see only their own access.

**Runnable asset.** [OneLake data security walkthrough](../tutorials/capability-refresh/operations/03-onelake-data-security/README.md) and [OneLake security in context](../best-practices/security/onelake-defense-in-depth.md).

**How to verify (role-negative).** Create three test groups and confirm each persona can read only the intended table; confirm a user with Read-only sharing sees metadata but not data; confirm the steward can list every grant from the Secure tab.

**Coverage rows:** `ops-workspace-roles`, `ops-item-permissions-and-sharing`, `ops-onelake-catalog-secure-tab`.

---

## Microsoft Published Resources

| Resource | URL | Relevance |
|----------|-----|-----------|
| Azure Health Data Services | https://learn.microsoft.com/en-us/azure/healthcare-apis/healthcare-apis-overview | FHIR-compliant health data platform for interoperability |
| HIPAA Compliance on Azure | https://learn.microsoft.com/en-us/azure/compliance/offerings/offering-hipaa-us | HIPAA implementation guidance for health data workloads |
| Microsoft Fabric Security White Paper | https://learn.microsoft.com/en-us/fabric/security/white-paper-landing-page | Data protection for sensitive health analytics |
| Cloud-Scale Analytics with Microsoft Fabric | https://learn.microsoft.com/en-us/azure/architecture/example-scenario/dataplate2e/data-platform-end-to-end | End-to-end analytics architecture for health data |
| Power BI for Healthcare | https://learn.microsoft.com/en-us/power-bi/guidance/whitepaper-powerbi-enterprise-deployment | Enterprise BI deployment for health system dashboards |
| Azure Government Compliance | https://learn.microsoft.com/en-us/azure/azure-government/documentation-government-overview-itar | Government cloud compliance for federal health data |

---

## Published References

| Reference | URL | Description |
|-----------|-----|-------------|
| IHS Fact Sheets | https://www.ihs.gov/newsroom/factsheets/quicklook/ | Official IHS statistics on service population and health outcomes |
| IHS Disparities Report | https://www.ihs.gov/newsroom/factsheets/disparities/ | IHS-published health disparity data for AI/AN populations |
| CDC WONDER Documentation | https://wonder.cdc.gov/wonder/help/main.html | Mortality and population data query system documentation |
| BRFSS Annual Survey Data | https://www.cdc.gov/brfss/annual_data/annual_data.htm | Behavioral Risk Factor Surveillance System methodology |
| AHRQ HCUP Overview | https://hcup-us.ahrq.gov/overview.jsp | Healthcare Cost and Utilization Project data overview |
| CMS Data Portal | https://data.cms.gov | Centers for Medicare & Medicaid Services open data |
| CARE Principles for Indigenous Data | https://www.gida-global.org/care-principles-copy | CARE Principles for Indigenous Data Governance |
| Tribal Self-Governance | https://www.tribalselfgov.org | Resources on tribal self-determination in health care |

---

## Related Documentation

- [Environmental Compliance Analytics](environmental-compliance-analytics.md) — EPA environmental justice data for tribal lands overlay
- [Natural Resources Analytics](natural-resources-analytics.md) — DOI trust land management and resource data
- [Federal Justice Analytics](federal-justice-analytics.md) — Federal enforcement patterns affecting tribal communities
- [Data Governance Deep Dive](../best-practices/data-governance-deep-dive.md) — Purview governance for sensitive health data
- [Network Security](../best-practices/network-security.md) — Network isolation for health data workloads
- [Identity & RBAC Patterns](../best-practices/identity-rbac-patterns.md) — Row-level security for multi-agency access
- [OneLake Security](../features/onelake-security.md) — Data protection patterns for compliance-sensitive workloads

---

*Last Updated: 2026-04-23*
