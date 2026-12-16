---
hero: assets/heroes/financial-services.svg
hero_alt: SBA lending portfolio analytics
type: feature
---
# Small Business Lending Analytics

> Leveraging Microsoft Fabric to analyze PPP loan distribution, detect lending fraud patterns, and monitor small business capital access using SBA, SAM.gov, and SBIR public data.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy small-business-lending-analytics
    python -m scripts.demo_deploy validate small-business-lending-analytics
    python -m scripts.demo_deploy local-run small-business-lending-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Small Business Lending Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_sba_loan_portfolio`, `gold_sba_economic_impact`, `gold_sba_lender_scorecard`, a report, and a published Data Agent. The report has four pages: Overview, Why, Lenders and Worklist.

> **Scope note: shipped versus illustrative.** The repository ships a working Bronze/Silver/Gold pipeline for SBA PPP and 7(a)/504 loans (`notebooks/bronze/13_bronze_sba.py`, `notebooks/silver/13_silver_sba.py`, `notebooks/gold/13_gold_sba_analytics.py`). PPP fraud scoring, SAM.gov entity resolution, lender-concentration HHI, charge-off vintage, SBIR/STTR analysis and the cross-agency joins on this page are **proposed methodology**. Their PySpark, SQL and DAX samples read and write illustrative `example_` tables that no notebook creates. See [Table Inventory](#table-inventory) for what exists.

---

## Executive Summary

Small business lending is a cornerstone of U.S. economic policy, with the Small Business Administration (SBA) facilitating over $40 billion annually in guaranteed loans through its 7(a), 504, and disaster lending programs. The Paycheck Protection Program (PPP) alone distributed $793 billion across 11.5 million loans during 2020-2021, creating one of the largest publicly available lending datasets in history. Yet despite this scale, fraud detection, lender performance monitoring, and equitable access analysis remain fragmented across disparate systems with limited cross-referencing capability.

Microsoft Fabric provides a unified analytics platform to consolidate SBA lending data, SAM.gov entity registrations, and SBIR/STTR innovation grant records into a single medallion architecture. Real-Time Intelligence enables streaming fraud detection on loan application velocity and structuring patterns, while Direct Lake connectivity delivers sub-second Power BI dashboards for congressional reporting and oversight. This use case demonstrates how the Supercharge Microsoft Fabric POC applies PySpark notebooks, Delta Lake, and KQL analytics to small business lending data from publicly available federal sources.

- **PPP fraud detection** using loan velocity analysis, duplicate entity matching, and structuring pattern recognition across 11.5 million loan records
- **7(a)/504 lending trend analysis** tracking approval rates, default rates, and lender concentration by geography and industry
- **SBIR/STTR innovation grant mapping** correlating R&D investment with small business growth and job creation
- **Lender performance scoring** comparing approval-to-default ratios, processing times, and borrower outcomes across 5,000+ participating lenders

### Why Unify the SBA Programs

The SBA's programs are administered separately and their data is published separately, but the businesses they serve are the same businesses. A firm might win an SBIR grant, take a 7(a) loan to scale, and draw a disaster loan after a hurricane — and whether that sequence represents a success story or a warning sign is only visible when the programs are read together. The fragmentation the summary describes is not just inconvenient; it makes whole categories of question unanswerable. Does innovation investment lead to capital access? Is a lender's PPP book riskier than its 7(a) book? Are lending deserts concentrated where CDFI presence is thin? Each spans programs, and each becomes a join across Gold tables once the data shares conformed dimensions. The sections that follow walk through how that unification is built — the sources and their cadences, the entity resolution that ties borrowers together, the fraud scoring, the concentration and vintage analysis, and the operating model that keeps it current.

---

## Data Sources

### Primary Sources

| Source | Agency | URL | Data Available |
|--------|--------|-----|----------------|
| PPP FOIA Data | SBA | https://data.sba.gov/dataset/ppp-foia | 11.5M loans: borrower, lender, amount, NAICS, jobs, forgiveness status |
| 7(a) & 504 Loan Data | SBA | https://data.sba.gov/dataset/7-a-504-foia | Active and historical guaranteed loans, approval amounts, charge-off status |
| SBIR/STTR Awards | SBA/NSF | https://www.sbir.gov/api | Innovation grants by agency, topic, award amount, awardee |
| SAM.gov Entity Data | GSA | https://sam.gov/content/entity-information | Business registrations, CAGE codes, NAICS codes, exclusions |
| SBA Disaster Loans | SBA | https://data.sba.gov/dataset/disaster-loan-data-foia | Disaster lending by event, geography, amount |

### Supporting Sources

| Source | Agency | URL | Use In Analytics |
|--------|--------|-----|------------------|
| USAspending Awards | Treasury | https://www.usaspending.gov/download_center/award_data_archive | Federal contract awards to cross-reference SBA borrowers |
| Census CBP Data | Census | https://www.census.gov/programs-surveys/cbp.html | Business establishment counts by geography and NAICS |
| BLS QCEW | DOL | https://www.bls.gov/qcew/ | Employment counts to validate job retention claims |
| FDIC BankFind | FDIC | https://www.fdic.gov/analysis/quarterly-banking-profile | Lender institution profiles and financial health |

### Why the Supporting Sources Matter

The supporting sources are what turn the primary lending data from descriptive into analytical. Census CBP provides the denominator — business establishments by geography and NAICS — without which a loan count is meaningless: 500 loans in a county with 5,000 businesses is very different penetration than 500 loans in a county with 500,000. BLS QCEW provides the employment baseline against which PPP job-retention claims can be validated — a borrower claiming 500 retained jobs in a zip code where QCEW shows 300 total employees is a data-quality flag. USAspending lets you cross-reference whether an SBA borrower is also a federal contractor, and FDIC BankFind provides the lender financial-health context that a charge-off rate alone cannot give. Each is a public federal source, and each joins through the conformed geography and entity dimensions. That is the recurring pattern across the whole domain: the primary feeds provide the records, the supporting feeds provide the denominators and validation baselines, and the conformed dimensions are what make the joins between them a query rather than a reconciliation project. That conformance is done once, in Silver, and every downstream analysis inherits it — so a new cross-program question is a query, not a research project — which is the whole point of the platform.
| DOJ Fraud Cases | DOJ | https://www.justice.gov/criminal-fraud | PPP fraud prosecution outcomes |
| Federal Reserve SLOOS | Fed | https://www.federalreserve.gov/data/sloos.htm | Senior Loan Officer Survey on lending standards |

---

## PPP Loan Distribution and Fraud Detection

### Background

The Paycheck Protection Program was the largest small business relief effort in U.S. history. The SBA's PPP FOIA dataset contains every loan approved, including borrower name, address, NAICS code, lender, loan amount, jobs reported, and forgiveness status. The Government Accountability Office (GAO) and the SBA Office of Inspector General have identified billions in potentially fraudulent claims, making this dataset a rich target for pattern-based fraud detection.

Common fraud patterns include: applications from businesses with no employees, multiple loans to the same entity or address, loans exceeding payroll-based eligibility, and rapid-fire applications through the same lender within minutes of portal opening.

### Why Pattern-Based Detection Fits PPP

PPP is a near-ideal target for pattern-based fraud detection because of how the program was run: it was stood up in days, disbursed hundreds of billions through thousands of lenders with minimal upfront verification, and prioritized speed over screening. That design choice — deliberate, given the emergency — meant fraud was not prevented at the door and had to be found in the data afterward. And because every loan is in one public dataset with consistent fields, the fingerprints are visible at scale: a legitimate small-business population has a smooth distribution of loan amounts, addresses, and job counts, while fraud shows up as statistical anomalies against that smooth background — a spike of loans just under the $150K detailed-review threshold, a cluster of loans from one address, a loan amount that implies a payroll the reported headcount cannot support.

The indicators are deliberately simple and interpretable rather than a black-box model, for two reasons. First, an explainable flag ("this loan is $4,999 under a review threshold and shares an address with six others") is actionable by a human reviewer in a way an opaque score is not. Second, the indicators map to the specific eligibility rules of the program — payroll-based caps, per-entity limits — so they encode domain knowledge about how PPP fraud actually worked rather than generic anomaly detection. The composite score weights them, but each component can be read and defended on its own.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # PPP Loan Distribution and Fraud Detection
# MAGIC Bronze-to-Silver transformation with fraud indicator scoring

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Load Bronze PPP data
df_ppp = spark.read.format("delta").load(
    "abfss://lh_bronze@onelake.dfs.fabric.microsoft.com/Tables/bronze_sba_ppp_loans"
)

# --- Fraud Indicator 1: Loan Amount Structuring ---
# Loans just below reporting thresholds ($150K boundary for detailed review)
df_structuring = df_ppp.withColumn(
    "structuring_flag",
    F.when(
        (F.col("loan_amount") >= 145000) & (F.col("loan_amount") < 150000), 1
    ).otherwise(0)
)

# --- Fraud Indicator 2: Velocity Analysis ---
# Multiple loans from same address within 24 hours
address_window = Window.partitionBy("borrower_address", "borrower_zip") \
    .orderBy("date_approved") \
    .rangeBetween(-86400, 86400)  # 24-hour window in seconds

df_velocity = df_structuring.withColumn(
    "same_address_loan_count",
    F.count("loan_number").over(address_window)
).withColumn(
    "velocity_flag",
    F.when(F.col("same_address_loan_count") > 2, 1).otherwise(0)
)

# --- Fraud Indicator 3: Jobs-to-Amount Ratio ---
# Flag loans where amount is disproportionate to reported employees
df_scored = df_velocity.withColumn(
    "amount_per_job",
    F.when(F.col("jobs_reported") > 0,
           F.col("loan_amount") / F.col("jobs_reported"))
    .otherwise(F.lit(None))
).withColumn(
    "ratio_flag",
    F.when(F.col("amount_per_job") > 125000, 1).otherwise(0)  # avg salary * 2.5x payroll multiplier
)

# --- Composite Fraud Risk Score ---
df_final = df_scored.withColumn(
    "fraud_risk_score",
    F.col("structuring_flag") + F.col("velocity_flag") + F.col("ratio_flag")
).withColumn(
    "fraud_risk_tier",
    F.when(F.col("fraud_risk_score") >= 3, "HIGH")
    .when(F.col("fraud_risk_score") == 2, "MEDIUM")
    .when(F.col("fraud_risk_score") == 1, "LOW")
    .otherwise("NONE")
)

# Write to Silver
df_final.write.format("delta").mode("overwrite").option(
    "overwriteSchema", "true"
).save("abfss://lh_silver@onelake.dfs.fabric.microsoft.com/Tables/example_sba_ppp_fraud_scored")

print(f"PPP loans scored: {df_final.count():,}")
print(f"HIGH risk: {df_final.filter(F.col('fraud_risk_tier') == 'HIGH').count():,}")
```

---

## 7(a) and 504 Lending Trend Analysis

### Background

The SBA 7(a) program is the agency's primary general-purpose loan guarantee, supporting up to $5 million per loan for working capital, equipment, and real estate. The 504 program provides long-term fixed-rate financing for major assets. Together they represent the steady-state backbone of SBA lending. Key analytical dimensions include approval rates by lender type (bank vs. CDFI vs. credit union), geographic distribution relative to business density, industry concentration by NAICS code, and charge-off (default) patterns over loan life.

### Why Lender Concentration Matters Here

Applying the HHI concentration math to small-business lending is borrowing a tool from antitrust for a different purpose: not to police a merger, but to measure access. A state where one or two lenders dominate SBA originations is a state where a small business's access to guaranteed capital depends on those lenders' appetite — and if they pull back, the whole state's small-business credit channel narrows at once. The lender-type breakdown (bank vs. CDFI vs. credit union) is the complementary view: CDFIs and credit unions specifically serve borrowers that conventional banks decline, so their share of a state's lending is a rough measure of how well the program reaches underserved borrowers. A state with high concentration *and* low CDFI share is doubly exposed — dependent on a few lenders, and those lenders not the ones focused on the hardest-to-serve borrowers.

### Why Vintage Analysis

Charge-off rates are computed by approval-year cohort — vintage — because a loan's default risk is largely set at origination, by the underwriting standards and economic conditions of the year it was made. Pooling all loans regardless of age would mix a seasoned 2015 cohort that has mostly survived with a green 2023 cohort that has not yet seasoned, and the blend would be uninterpretable. Vintage analysis separates them, so you can ask the questions that actually matter: is a particular lender's 2021 book deteriorating faster than its 2019 book did at the same age? Did a program year's looser underwriting produce a worse cohort? The vintage view is what turns a default rate from a single number into a trend you can act on.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # 7(a)/504 Lending Trend Analysis
# MAGIC Gold-layer aggregations for lender performance and geographic access

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Load Silver 7(a)/504 data
df_loans = spark.read.format("delta").load(
    "abfss://lh_silver@onelake.dfs.fabric.microsoft.com/Tables/silver_sba_7a_504_loans"
)

# --- Lender Concentration Index ---
# Calculate HHI by state to detect lending monopolies
lender_state = df_loans.groupBy("borrower_state", "lender_name").agg(
    F.sum("gross_approval").alias("total_approved"),
    F.count("*").alias("loan_count")
)

state_totals = lender_state.groupBy("borrower_state").agg(
    F.sum("total_approved").alias("state_total")
)

df_hhi = lender_state.join(state_totals, "borrower_state").withColumn(
    "market_share_pct",
    (F.col("total_approved") / F.col("state_total")) * 100
).withColumn(
    "share_squared",
    F.pow(F.col("market_share_pct"), 2)
)

state_hhi = df_hhi.groupBy("borrower_state").agg(
    F.sum("share_squared").alias("lending_hhi"),
    F.countDistinct("lender_name").alias("active_lenders"),
    F.sum("total_approved").alias("total_volume")
).withColumn(
    "concentration_tier",
    F.when(F.col("lending_hhi") > 2500, "HIGHLY_CONCENTRATED")
    .when(F.col("lending_hhi") > 1500, "MODERATELY_CONCENTRATED")
    .otherwise("COMPETITIVE")
)

# --- Charge-Off Analysis by Vintage ---
df_chargeoff = df_loans.withColumn(
    "approval_year", F.year("approval_date")
).groupBy("approval_year", "program").agg(
    F.count("*").alias("total_loans"),
    F.sum(F.when(F.col("loan_status") == "CHGOFF", 1).otherwise(0)).alias("charged_off"),
    F.sum("gross_approval").alias("total_approved"),
    F.sum(F.when(F.col("loan_status") == "CHGOFF", F.col("gross_charge_off_amount"))
          .otherwise(0)).alias("total_chargeoff_amount")
).withColumn(
    "chargeoff_rate",
    F.round(F.col("charged_off") / F.col("total_loans") * 100, 2)
).withColumn(
    "loss_severity",
    F.round(F.col("total_chargeoff_amount") / F.col("total_approved") * 100, 2)
)

# Write Gold tables
state_hhi.write.format("delta").mode("overwrite").save(
    "abfss://lh_gold@onelake.dfs.fabric.microsoft.com/Tables/example_sba_lending_concentration"
)
df_chargeoff.write.format("delta").mode("overwrite").save(
    "abfss://lh_gold@onelake.dfs.fabric.microsoft.com/Tables/example_sba_chargeoff_vintage"
)

print(f"States analyzed: {state_hhi.count()}")
print(f"Vintage cohorts: {df_chargeoff.count()}")
```

---

## SBIR/STTR Innovation Grant Analysis

### Background

The Small Business Innovation Research (SBIR) and Small Business Technology Transfer (STTR) programs represent $4+ billion in annual federal R&D investment directed to small businesses. Eleven federal agencies participate, with the Department of Defense, NIH, NSF, and DOE as the largest funders. The sbir.gov API provides structured award data including topic areas, award phases (Phase I feasibility, Phase II development, Phase III commercialization), and awardee details. Analyzing these grants alongside SBA lending data reveals whether innovation investment correlates with subsequent capital access and business growth.

### Why the SBIR-to-Lending Join Is the Point

The SBIR analysis is the clearest example in the domain of a question no single dataset can answer. SBIR data alone tells you who got R&D grants; lending data alone tells you who got loans. The policy question — does federal innovation investment help small businesses access follow-on capital and grow? — only exists in the join between them. The matching is done on normalized company name plus ZIP, which is deliberately fuzzy: the same firm appears as "Acme LLC" in one feed and "Acme, L.L.C." in the other, and an exact-match join would miss most of the real connections. The phase structure (I feasibility, II development, III commercialization) gives the analysis its longitudinal shape — the hypothesis is that Phase III awardees, having demonstrated commercialization, should access larger subsequent loans than Phase I awardees, and the pipeline table tests exactly that.

The caveat worth stating is selection: SBIR awardees are not a random sample of small businesses — they are firms already sophisticated enough to win a federal R&D competition — so a correlation between SBIR awards and later lending is partly a measure of that selection, not purely of the grant's effect. The analysis surfaces the correlation; establishing causation would need a comparison group of similar non-awardees, which the public data does not cleanly provide.

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # SBIR/STTR Innovation Grant Analytics
# MAGIC Correlating R&D grants with lending outcomes and job creation

# COMMAND ----------

from pyspark.sql import functions as F

# Load SBIR awards and SBA lending data
df_sbir = spark.read.format("delta").load(
    "abfss://lh_silver@onelake.dfs.fabric.microsoft.com/Tables/example_sba_sbir_awards"
)
df_loans = spark.read.format("delta").load(
    "abfss://lh_silver@onelake.dfs.fabric.microsoft.com/Tables/silver_sba_7a_504_loans"
)

# --- SBIR Award Distribution by Agency and Phase ---
agency_phase = df_sbir.groupBy("agency", "phase").agg(
    F.count("*").alias("award_count"),
    F.sum("award_amount").alias("total_funding"),
    F.avg("award_amount").alias("avg_award"),
    F.countDistinct("company_name").alias("unique_awardees")
).withColumn(
    "commercialization_ratio",
    F.when(F.col("phase") == "Phase III",
           F.col("award_count")).otherwise(0)
)

# --- Innovation-to-Lending Pipeline ---
# Match SBIR awardees to SBA loan recipients by fuzzy name + zip
df_sbir_entities = df_sbir.select(
    F.upper(F.trim("company_name")).alias("entity_name"),
    F.col("zip").alias("entity_zip"),
    F.col("award_amount").alias("sbir_total"),
    F.col("phase").alias("sbir_phase"),
    F.col("award_year")
).distinct()

df_loan_entities = df_loans.select(
    F.upper(F.trim("borrower_name")).alias("entity_name"),
    F.col("borrower_zip").alias("entity_zip"),
    F.col("gross_approval").alias("loan_amount"),
    F.year("approval_date").alias("loan_year")
).distinct()

# Exact match on normalized name + zip
df_pipeline = df_sbir_entities.join(
    df_loan_entities,
    on=["entity_name", "entity_zip"],
    how="inner"
).filter(
    F.col("loan_year") >= F.col("award_year")  # Loan came after SBIR award
).withColumn(
    "years_to_lending",
    F.col("loan_year") - F.col("award_year")
)

pipeline_stats = df_pipeline.groupBy("sbir_phase").agg(
    F.count("*").alias("matched_entities"),
    F.avg("years_to_lending").alias("avg_years_to_loan"),
    F.avg("loan_amount").alias("avg_subsequent_loan"),
    F.avg("sbir_total").alias("avg_sbir_award")
)

# Write Gold
pipeline_stats.write.format("delta").mode("overwrite").save(
    "abfss://lh_gold@onelake.dfs.fabric.microsoft.com/Tables/example_sba_sbir_lending_pipeline"
)

print(f"SBIR awardees matched to SBA loans: {df_pipeline.count():,}")
```

---

## End-to-End Architecture

The SBA lending pipeline follows the same medallion discipline as the other federal domains, but its analytical core is access to capital: who gets loans, from which lenders, in which places, and for the PPP data which loans show the statistical fingerprints of fraud. The full domain spans four SBA programs (PPP, 7(a)/504, SBIR/STTR, disaster lending) plus the SAM.gov entity registry. The shipped notebooks cover PPP and 7(a)/504 loans; SBIR/STTR, disaster lending and SAM.gov are **suggested extensions**.

### Source Systems

Five federal publishers are relevant to the full picture. The first two are ingested by the shipped notebooks:

| Source | Publisher | Content | Scale | Shipped notebooks |
|--------|-----------|---------|-------|-------------------|
| PPP loan data | SBA FOIA | Paycheck Protection Program loans | ~11.5M records in the real file | Yes (`bronze_sba_ppp_loans`) |
| 7(a)/504 loan data | SBA FOIA | Guaranteed small-business loans | Ongoing | Yes (`bronze_sba_7a_504_loans`) |
| SBIR/STTR awards | sbir.gov API | Innovation R&D grants | Ongoing | No |
| Disaster loans | SBA FOIA | Disaster-assistance lending | Event-driven | No |
| Entity registry | SAM.gov | Business registrations and exclusions | Ongoing | No |

The Bronze notebook reads the generator parquet output from `Files/output/` and falls back to CSV downloads under `Files/open_data/sba/`, applies explicit schemas and adds load metadata, partitioned by `_bronze_load_date`. The PPP file is the largest in the real data and is the one that supports a fraud-detection analysis, since PPP fraud left statistical fingerprints in the loan records themselves. The SAM.gov entity registry would be the connective tissue in a fuller build, since it validates that a borrower is a real, non-excluded business and maps it to a NAICS industry code.

### Medallion Flow

**Bronze** (`notebooks/bronze/13_bronze_sba.py`) ingests the two loan programs into `bronze_sba_ppp_loans` and `bronze_sba_7a_504_loans`. Both are loan-grain tables, appended with load metadata.

**Silver** (`notebooks/silver/13_silver_sba.py`) does the conformance work and writes `silver_sba_ppp_loans` and `silver_sba_7a_504_loans`. It casts `loan_amount` and `forgiveness_amount` to `DecimalType(18,2)` and `jobs_retained` to an integer, validates NAICS codes (2 to 6 digits) and loan status against known values, standardises state abbreviations and business type, deduplicates by `loan_id`, derives `forgiveness_rate` (forgiveness amount divided by loan amount) and scores data quality per record. The shipped Silver notebook does not compute a PPP fraud score.

**Gold** (`notebooks/gold/13_gold_sba_analytics.py`) builds three analytical products: `gold_sba_loan_portfolio` (loans by state, NAICS sector, approval year and program), `gold_sba_economic_impact` (state-level lending volume, jobs supported and growth) and `gold_sba_lender_scorecard` (per-lender origination volume, portfolio default rate, forgiveness success and a tier). These are the tables the Power BI dashboards query through Direct Lake.

---

## Data Flow & Table Schemas

The analytical spine is the progression from raw loans to validated, standardised records to portfolio, impact and lender aggregations.

### Entity Resolution (Suggested Extension)

A SAM.gov validation step would be what makes fraud screening trustworthy. A Silver entity table would deduplicate the registry and map each business to a NAICS code and an exclusion status, and every loan would be validated against it: a PPP loan to an entity that SAM.gov lists as excluded, or that does not resolve to a real registration, is a fraud indicator in itself. No notebook in this repository ingests SAM.gov, so the shipped pipeline validates NAICS codes by format only.

### Fraud Scoring (Suggested Extension)

A PPP fraud score would be a composite of indicators computed over the cleansed loan record: velocity (multiple loans from one address in a short window), jobs-to-amount ratio (a loan disproportionate to the reported employee count), and entity-resolution failures. The PySpark sample earlier on this page sketches it. The score would be a screen, not a finding. What ships today is the loan-level default and forgiveness information in `gold_sba_loan_portfolio` (`default_rate`, `forgiveness_rate`, a `risk_tier` and `performance_flags`, including a `HIGH_RISK_SECTOR` flag).

### Concentration and Performance

`gold_sba_loan_portfolio` groups loans by `state`, `naics_sector`, `approval_year` and `program_type`, with `default_rate`, `forgiveness_rate`, `avg_jobs_per_loan`, `unique_lenders` and `charged_off_loans`. `gold_sba_economic_impact` adds `yoy_growth`, `state_lending_rank` and a `growth_category` by state and year. `gold_sba_lender_scorecard` ranks lenders by volume and quality (`volume_rank`, `quality_rank`) and assigns a `lender_tier`. A lender-concentration HHI by state (the same math as the antitrust domain) and a charge-off analysis by approval-year vintage are **suggested extensions**: the data to support them is in Silver, but no Gold notebook computes them.

---

## Operations & Monitoring

### Pipeline Health

The medallion notebooks print row counts and quality summaries as they run, and the optional pipeline execution log (`notebooks/utils/pipeline_execution_log_setup.py`) can record batch ID, row counts and duration. The SBA feeds are a mix of ongoing (7(a)/504) and event-driven (disaster lending spikes after a declared disaster) sources, so the operational rhythm is mostly calendar-driven with surges. A failed Bronze batch, for example a FOIA extract changing a column layout, surfaces as a schema error in the notebook run. The shipped notebooks do not write rejected records to a quarantine path.

### Data Quality

The Silver layer carries the quality gates, and the Great Expectations suites can be run against the tables as a separate check. For SBA lending the meaningful checks are:

- **Entity resolution** (suggested SAM.gov extension): every borrower must resolve against the SAM registry or be flagged.
- **NAICS validity**: every loan's industry code must be 2 to 6 digits, which the shipped Silver notebook enforces.
- **Amount sanity**: loan amounts must be positive and within program limits (PPP and 7(a) have statutory caps), and the notebook casts them to `DecimalType(18,2)`.
- **Status and state validity**: loan status must be one of the known values and the state must be a valid abbreviation.

Treat a failing check as a blocker for the Gold run, so a conformance break (a new loan status that is not in the validation list) is caught before it reaches a portfolio or scorecard table.

### Refresh Cadence

Because the model is Direct Lake, there is no dataset refresh to schedule — the dashboards reflect new Gold data as soon as the Gold notebooks commit it. The operational schedule is the medallion pipeline itself, run on the cadence of the ongoing feeds, with the disaster-lending path activated on event.

---

## Troubleshooting

### Entity resolution rate drops (suggested SAM.gov extension)

**Symptom:** an unusual share of loans fail SAM.gov validation in a Silver run.
**Cause:** the SAM registry extract is stale, or a borrower-name normalization change broke the matching.
**Fix:** confirm the SAM feed is current; a resolution-rate drop is usually a data-currency issue, not a surge in fraudulent borrowers. Check the normalization logic if the SAM data is current.

### Fraud scores saturated or empty (suggested fraud-scoring extension)

**Symptom:** nearly all PPP loans score high, or nearly none do.
**Cause:** a fraud-indicator feature has collapsed — usually the address-velocity or jobs-to-amount join stopped resolving.
**Fix:** check the Silver feature columns for a field that stopped populating; a flat feature produces a flat score.

### Dashboard suddenly slow

**Symptom:** portfolio or scorecard visuals that were instant now take seconds.
**Cause:** the Direct Lake model has fallen back to DirectQuery.
**Fix:** run the `StorageMode` check in DAX Studio; any table not reporting mode 3 is the culprit. See `docs/features/direct-lake.md`.

---

## Governance & Compliance

### Data Classification

The SBA loan and SAM data are public federal records (released under FOIA), so nothing here is classified. The sensitivity is that PPP loan records name individual businesses and their owners, and the fraud scores make assertions about them — so the fraud-scored tables are treated as sensitive analytical work product even though they derive from public data. A fraud score is a statistical screen, and presenting it as a determination about a named business would be both unfair and legally fraught.

### Lineage

End-to-end lineage is automatic: landing file → Bronze → Silver → Gold → Direct Lake model → report. For a fraud flag or a concentration figure, that lineage resolves back to the specific loan and entity records that produced it.

### Responsible Use

The PPP fraud scores carry a real false-positive risk — a high score means a loan matches a statistical pattern associated with fraud, not that fraud occurred. Legitimate businesses can match the patterns (a home-based business shares an address with its owner; a startup's loan is large relative to its headcount). The scores surface candidates for review; they are not accusations. The responsible-AI framing in `docs/best-practices/responsible-ai-framework.md` applies to any model trained on this data.

---

## Limitations & Data Caveats

- **Public FOIA data lags.** The SBA extracts are released on the FOIA cadence, so the most recent period is always a partial view.
- **Fraud scores are screens, not findings.** A high PPP fraud score is a statistical anomaly worth review, not a determination of fraud.
- **Charge-off vintage confounds cohort with economy.** A high default rate for a 2020-vintage cohort reflects the pandemic economy as much as the underwriting — read vintage trends alongside the macro context.
- **Synthetic vs. real.** On the generator, loan and entity patterns are realistic but invented — fine for demonstrating the architecture, not for drawing any real lending conclusion.

---

## Implementation in Fabric

### Table Inventory

| Layer | Table | Source | Description |
|-------|-------|--------|-------------|
| Bronze | `bronze_sba_ppp_loans` | PPP FOIA | Raw PPP loan records |
| Bronze | `bronze_sba_7a_504_loans` | 7(a)/504 FOIA | Raw SBA guaranteed loan records |
| Silver | `silver_sba_ppp_loans` | `bronze_sba_ppp_loans` | Typed, validated, deduplicated PPP loans with `forgiveness_rate` and a data quality score |
| Silver | `silver_sba_7a_504_loans` | `bronze_sba_7a_504_loans` | Validated 7(a) and 504 loans with known statuses and program types |
| Gold | `gold_sba_loan_portfolio` | both Silver tables | Loans by state, NAICS sector, approval year and program: amounts, jobs retained, forgiveness, default rate, `performance_flags` and `risk_tier` |
| Gold | `gold_sba_economic_impact` | both Silver tables | Lending volume, jobs supported, year-over-year growth, state rank and `growth_category` by state and year |
| Gold | `gold_sba_lender_scorecard` | both Silver tables | Per-lender origination volume, portfolio default rate, forgiveness success, ranks and `lender_tier` |

SBIR/STTR awards, SBA disaster loans and the SAM.gov entity registry are not ingested by any notebook. The PPP fraud scoring, lender-concentration HHI, charge-off vintage and SBIR-to-lending analyses on this page are **suggested extensions**, and their samples read and write illustrative `example_` tables.

### Notebook Sequence

1. `notebooks/bronze/13_bronze_sba.py`: ingest PPP and 7(a)/504 loan data (generator parquet with a CSV fallback) into the two Bronze tables.
2. `notebooks/silver/13_silver_sba.py`: two parts, PPP loans and 7(a)/504 loans. Cast types, validate NAICS codes, loan status and state, deduplicate by `loan_id`, derive `forgiveness_rate` and score data quality.
3. `notebooks/gold/13_gold_sba_analytics.py`: three sections (loan portfolio, economic impact and lender scorecard), each writing one Gold table.

---

## Power BI Visualizations

### Recommended Visuals

| Page | Visual Type | Table and columns | Purpose |
|------|-------------|-------------------|---------|
| Portfolio Overview | Filled Map | `gold_sba_loan_portfolio`: `state`, `total_amount` | Lending volume by state |
| Portfolio Overview | Stacked Bar | `gold_sba_loan_portfolio`: `naics_sector`, `risk_tier`, `total_loans` | Risk tier mix by NAICS sector |
| Portfolio Detail | Scatter Plot | `gold_sba_loan_portfolio`: `avg_loan_size`, `avg_jobs_per_loan`, `risk_tier` | Loan size against jobs per loan |
| Portfolio Trends | Line Chart | `gold_sba_loan_portfolio`: `approval_year`, `default_rate`, `program_type` | Default rate by approval year and program |
| Economic Impact | Clustered Bar | `gold_sba_economic_impact`: `state`, `jobs_supported`, `yoy_growth` | States by jobs supported and growth |
| Lender Scorecard | KPI Cards + Table | `gold_sba_lender_scorecard`: `lender_name`, `portfolio_default_rate`, `lender_tier` | Top lenders ranked by volume and quality |

A PPP fraud density map, lending HHI chart and SBIR-to-loan Sankey would need the suggested-extension tables.

### DAX Measures

The first four measures are defined in the demo manifest. The rest use real columns of the Gold tables.

```dax
Total Loans = SUM(gold_sba_loan_portfolio[total_loans])

Total Loan Amount = SUM(gold_sba_loan_portfolio[total_amount])

Jobs Retained = SUM(gold_sba_loan_portfolio[total_jobs_retained])

Charged Off Loans = SUM(gold_sba_loan_portfolio[charged_off_loans])
```

```dax
// Default Rate recomputed from counts so it is correct at any grain
Default Rate Pct =
DIVIDE(
    SUM(gold_sba_loan_portfolio[defaulted_loans]),
    SUM(gold_sba_loan_portfolio[total_loans]),
    0
) * 100

// Forgiveness Rate: forgiven loans as a share of all loans in context
Forgiveness Rate Pct =
DIVIDE(
    SUM(gold_sba_loan_portfolio[forgiven_loans]),
    SUM(gold_sba_loan_portfolio[total_loans]),
    0
) * 100

// Jobs per Million Dollars Lent
Jobs per Million =
DIVIDE(
    SUM(gold_sba_loan_portfolio[total_jobs_retained]),
    SUM(gold_sba_loan_portfolio[total_amount]) / 1000000,
    BLANK()
)

// Preferred Lenders: lenders in the best tier
Preferred Lenders =
CALCULATE(
    DISTINCTCOUNT(gold_sba_lender_scorecard[lender_id]),
    gold_sba_lender_scorecard[lender_tier] = "PREFERRED"
)
```

The Gold notebook assigns `lender_tier` as PREFERRED (default rate under 5% with at least 100 loans), STANDARD (under 10%), WATCH (under 20%) or RESTRICTED.

---

## Cross-Domain Analysis

The cross-domain joins are where the conformed-dimension discipline pays off across the federal portfolio. Because the SBA, antitrust, and agricultural domains all conform to the same geography and time dimensions, a question that spans them is a join on shared keys rather than a reconciliation exercise. The hypotheses below are illustrative — they are the kind of question the unified platform makes cheap to ask, not established findings, and each carries the correlation-is-not-causation caveat that a confounding regional factor could drive both sides.

### Hypothesis 1: SBA Lending Concentration x DOJ Antitrust Market HHI

**Hypothesis:** States with high market concentration (DOJ antitrust HHI > 2,500) in key industries show correspondingly concentrated SBA lending, suggesting that monopolistic markets also restrict small business capital access.

```sql
-- Cross-reference SBA lending HHI with DOJ market concentration
SELECT
    sba.borrower_state,
    sba.lending_hhi,
    sba.concentration_tier AS lending_concentration,
    doj.industry_hhi,
    doj.concentration_tier AS market_concentration,
    CASE
        WHEN sba.lending_hhi > 2500 AND doj.industry_hhi > 2500
        THEN 'DUAL_CONCENTRATED'
        ELSE 'DIVERGENT'
    END AS concentration_alignment
FROM example_sba_lending_concentration sba
JOIN example_doj_market_hhi doj
    ON sba.borrower_state = doj.state
WHERE sba.lending_hhi > 1500 OR doj.industry_hhi > 1500
ORDER BY sba.lending_hhi DESC
```

### Hypothesis 2: SBA Rural Lending x USDA Agricultural Economics

**Hypothesis:** Counties with high USDA crop production value but low SBA 7(a) loan volume represent underserved agricultural communities where small businesses lack capital access despite strong economic fundamentals.

```python
# Cross-domain: SBA lending deserts in high-value agricultural counties
df_usda = spark.read.format("delta").load(
    "abfss://lh_gold@onelake.dfs.fabric.microsoft.com/Tables/example_usda_crop_production"
)
df_sba = spark.read.format("delta").load(
    "abfss://lh_gold@onelake.dfs.fabric.microsoft.com/Tables/example_sba_lending_concentration"
)

df_rural_gap = df_usda.join(
    df_sba,
    df_usda.state_alpha == df_sba.borrower_state,
    "left"
).withColumn(
    "lending_gap_score",
    F.col("crop_value_millions") / F.coalesce(F.col("total_volume"), F.lit(1))
).filter(
    F.col("lending_gap_score") > 2.0  # High ag value, low lending
).orderBy(F.desc("lending_gap_score"))

df_rural_gap.select(
    "state_alpha", "crop_value_millions", "total_volume",
    "active_lenders", "lending_gap_score"
).show(20)
```

### Hypothesis 3: PPP Fraud Density x BOP Incarceration Rates

**Hypothesis:** Metropolitan areas with higher federal incarceration rates for financial crimes (BOP data) subsequently show higher PPP fraud risk scores, suggesting geographic clustering of financial fraud expertise.

```sql
-- PPP fraud density vs federal financial crime incarceration
SELECT
    ppp.borrower_state,
    ppp.fraud_high_count,
    ppp.fraud_rate_pct,
    bop.financial_crime_inmates,
    bop.financial_crime_rate_per_100k,
    CORR(ppp.fraud_rate_pct, bop.financial_crime_rate_per_100k)
        OVER () AS correlation_coefficient
FROM example_sba_ppp_fraud_summary ppp
JOIN example_bop_incarceration_by_offense bop
    ON ppp.borrower_state = bop.state
ORDER BY ppp.fraud_rate_pct DESC
```

---

## Fabric capability refresh (verified 2026-12-04)

This section adds the newly covered Fabric capabilities to the SBA lending analytics scenario, centered on **Dataflow Gen2** for the loan, entity and award files that analysts clean by hand today. It extends the Implementation in Fabric section and does not replace it. Every walkthrough linked here is **authored but not executed in Fabric** (as of 2026-12-04): a local simulation on a synthetic 412-row loan file plus portal steps with expected observations. Availability labels follow the most specific Microsoft Learn article on that date. Compliance language is about controls and caveats, not certification.

!!! info "Third-party references: publicly sourced, good-faith comparison"
    This section names Snowflake only as a Dataflow Gen2 destination. That information is drawn from the vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, that vendor. Capabilities, pricing and features change often; verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

### Clean and load PPP, 7(a) and 504 files in a repeatable way

**Business outcome.** Analysts reconcile PPP FOIA extracts, 7(a) and 504 lending files and SAM.gov entities. The fraud and trend analyses above are only as good as the cleaning step, so the cleaning must be repeatable, reviewable and restartable.

- **Dataflow Gen2 (GA)** for Power Query transformations, destinations and incremental refresh. **Dataflow Gen2 with CI/CD is the default (GA):** creation of classic (non-CI/CD) dataflows was removed in April 2026, existing classic items keep working, and Gen1 migration is by export and import of a PQT, copy and paste, or Save As.
- **Destinations (GA).** Excel workbook and Snowflake were added; choose Append or Replace per destination. Append twice duplicates rows by design; use Replace for idempotent reruns.
- **Optimized copy to lakehouse (GA).** Staged-data options change the engine path and duration, not the output rows.
- **Partitioned compute (public preview)** splits refresh work, for example by state; compare duration rather than drawing conclusions from small files.

**Prerequisites.** Fabric capacity F2 or larger (or trial) in a sandbox workspace, Contributor or higher, and Dataflow Gen2 (CI/CD) as the item type. Preview features are not assumed to be available in every region; confirm in the portal.

**Walkthrough.** [Dataflow Gen2 authoring, diagnostics and AI-assisted authoring](../tutorials/capability-refresh/data-movement/04-dataflow-gen2-authoring/README.md). Feature reference: [Dataflow Gen2](../features/dataflow-gen2.md). Tuning guidance: [Dataflows best practices](../best-practices/06-dataflows.md).

**How to verify.** The loans table holds between 393 and 400 rows for the synthetic file (distinct loans minus rows with unparseable amounts), six states in the aggregate and no padded state values; Append doubles rows after a rerun while Replace leaves them unchanged; partitioned output equals unpartitioned output.

<details><summary>Coverage rows (traceability)</summary>

`dm-dataflow-gen2-core`, `dm-dataflow-cicd-default-save-as`, `dm-dataflow-new-destinations`, `dm-dataflow-optimized-lakehouse-copy`, `dm-dataflow-partitioned-compute`

</details>

### Reuse logic across lender analyses and parameterize the fiscal-year loads

**Business outcome.** Several analysts apply the same state, NAICS and loan-status cleaning to different fiscal years and regions. Reuse and parameters replace copy-and-paste.

- **My queries (GA)** keep a personal reusable query available from any dataflow. **Shared queries (public preview)** share a query with colleagues while the author keeps ownership. Both come from an `aka.ms` link that was not independently fetched, so confirm the feature names in the product; never share queries that contain real connection details.
- **Dynamic destination expressions and dynamic warehouse schema (public preview)** build a table name such as `Loans_2026_mountain_west` from fiscal-year and region parameters.
- **Public APIs and public parameter values for refresh (public preview).** Dataflow with CI/CD support only. Use a Microsoft Entra user token, because service principals are unsupported; a destination cannot be authored through the definition API; and Learn lists a current limitation where Run APIs return success but the refresh never completes, so run refreshes from the portal and use the API only to create, read, update and delete.
- **Authoring enhancements (public preview):** advanced edit for destination queries, data visuals, offset transform, custom sort, recent data, send email and query-result backup. These are UI-only.

**Walkthrough.** [Dataflow Gen2 authoring](../tutorials/capability-refresh/data-movement/04-dataflow-gen2-authoring/README.md).

**How to verify.** The dynamically named table appears in the chosen schema; the definition created through the Items API round-trips unchanged; a parameter override beats the default in the refresh you start from the portal.

<details><summary>Coverage rows (traceability)</summary>

`dm-dataflow-my-queries`, `dm-dataflow-shared-queries`, `dm-dataflow-destination-expressions-schema`, `dm-dataflow-public-api-parameters`, `dm-dataflow-authoring-enhancements`

</details>

### Know why a refresh was slow or failed

**Business outcome.** When an end-of-month lending refresh is late, the team needs per-step evidence rather than a rerun.

- **Diagnostics download (GA)** exports the refresh diagnostics from the refresh history; compare the real column names you see with the synthetic `diagnostics.csv`.
- **Refresh details in the Monitoring hub (public preview)** show per-query and per-activity detail for a run.

**Walkthrough.** [Dataflow Gen2 authoring](../tutorials/capability-refresh/data-movement/04-dataflow-gen2-authoring/README.md). Operational response: [pipeline failure triage](../runbooks/pipeline-failure-triage.md).

**How to verify.** A diagnostics file downloads for one refresh and its per-step durations account for the run; the Monitoring hub detail view lists the same queries.

<details><summary>Coverage rows (traceability)</summary>

`dm-dataflow-diagnostics-download`, `dm-dataflow-monitoring-hub-details`

</details>

### Flag and classify with the AI prompt transform

**Business outcome.** Label free-text business descriptions or loan purposes into a small fixed set (for example `very-large` or `standard` by amount band, or a purpose category) during cleaning.

The **AI prompt transform is public preview** and Dataflow Gen2 (CI/CD) only. It is billed as Fabric AI Functions (operation name AI Functions), the VNet data gateway is not supported, a cloud connection is created automatically on first use and privacy levels are required for other sources. The local check uses a deterministic stand-in, explicitly not AI Functions, only to prove a 50-row sample cap and an output contract. Do not use model output as a fraud determination: the PPP fraud methods above remain rule and statistics based, and a person reviews every flag.

**Walkthrough.** [Dataflow Gen2 authoring](../tutorials/capability-refresh/data-movement/04-dataflow-gen2-authoring/README.md). Feature reference: [Dataflow Gen2 AI prompt transform](../features/dataflow-gen2-ai-prompt-transform.md).

**How to verify.** A new label column appears for the 50-row sample and billing shows under Fabric AI Functions; record the preview label and review the labels by hand.

<details><summary>Coverage rows (traceability)</summary>

`dm-dataflow-ai-prompt-transform`

</details>

### Land workbooks and bulk files into OneLake and the warehouse

**Business outcome.** SBA field offices and lenders send Excel workbooks and large flat files; they should reach Delta tables or the warehouse without a manual import.

- **Shortcut transformations: Excel (public preview).** Converts `.xlsx` and `.xls` to Delta. It reads from cell A1 with no skip-rows, loses leading zeros (so ZIP codes and NAICS codes need care), does not support sensitivity-labelled workbooks and skips sheets beyond 25 in a workbook.
- **COPY INTO with workspace identity (GA)** loads files into the warehouse authenticating with the workspace identity.
- **Warehouse Bulk Copy API (public preview)** for SqlBulkCopy and bcp.

**Walkthroughs.** [Lakehouse schemas, shortcuts and maintenance](../tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md) and [Warehouse development and recovery](../tutorials/capability-refresh/analytics/06-warehouse-development-recovery/README.md).

**How to verify.** Compare an ID column's leading zeros before and after the Excel transformation and record the loss; confirm the COPY INTO row count equals the file's and record the Bulk Copy API result as preview.

<details><summary>Coverage rows (traceability)</summary>

`analytics-lakehouse-shortcut-transformations-excel`, `analytics-warehouse-copy-into-workspace-identity`, `analytics-warehouse-bulk-copy-api`

</details>

---

## Microsoft Published Resources

| Resource | URL | Relevance |
|----------|-----|-----------|
| Real-Time Fraud Detection with Stream Analytics | https://learn.microsoft.com/azure/stream-analytics/stream-analytics-real-time-fraud-detection | Architecture pattern for streaming fraud indicator scoring |
| Microsoft Fabric Security White Paper | https://learn.microsoft.com/fabric/security/security-overview | Row-level security for lender-specific views, workspace permissions |
| Cloud-Scale Analytics with Microsoft Fabric | https://learn.microsoft.com/fabric/get-started/microsoft-fabric-overview | Unified analytics platform for consolidating SBA data sources |
| Power BI Embedded Analytics | https://learn.microsoft.com/power-bi/developer/embedded/embedded-analytics-power-bi | Embedding lending dashboards in congressional reporting portals |
| Delta Lake in Microsoft Fabric | https://learn.microsoft.com/fabric/data-engineering/lakehouse-and-delta-tables | Time-travel and versioning for audit trail on fraud scoring changes |
| Microsoft Purview Data Governance | https://learn.microsoft.com/purview/purview-overview | Data lineage and classification for PII in lending records |

---

## Published References

| Reference | Source | URL |
|-----------|--------|-----|
| PPP FOIA Full Dataset | SBA | https://data.sba.gov/dataset/ppp-foia |
| 7(a) and 504 Loan Data | SBA | https://data.sba.gov/dataset/7-a-504-foia |
| SBIR Award Data API | SBA | https://www.sbir.gov/api |
| SAM.gov Entity Information | GSA | https://sam.gov/content/entity-information |
| PPP Fraud Oversight Reports | SBA OIG | https://www.sba.gov/about-sba/oversight-advocacy/office-inspector-general |
| GAO PPP Fraud Reports | GAO | https://www.gao.gov/products/gao-22-105051 |
| SBA Lending Statistics | SBA | https://www.sba.gov/about-sba/sba-performance/open-government/digital-sba/open-data/open-data-sources |

---

## Related Documentation

- [Antitrust Analytics](antitrust-analytics.md) - DOJ market concentration analysis (cross-domain with SBA lending HHI)
- [Federal Justice Analytics](federal-justice-analytics.md) - DOJ/BOP data for fraud prosecution correlation
- [Best Practices: Medallion Architecture](../best-practices/medallion-architecture-deep-dive.md) - Bronze/Silver/Gold patterns used in lending pipelines
- [Best Practices: Real-Time Intelligence](../features/real-time-intelligence.md) - Streaming fraud detection architecture
- [Best Practices: Data Sharing & Federation](../best-practices/data-sharing-federation.md) - Cross-agency data federation patterns
- [Tutorial 25: SBA Bronze Ingestion](../tutorials/33-sba-small-business/README.md) - Step-by-step SBA data loading

---

*Last Updated: 2026-04-23*
