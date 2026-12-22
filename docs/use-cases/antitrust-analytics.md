---
hero: assets/heroes/financial-services.svg
hero_alt: "Antitrust analytics — market concentration + M&A review"
type: feature
---
# Antitrust Analytics

> Leveraging Microsoft Fabric to analyze market concentration, merger activity, and cartel detection patterns using publicly available DOJ, FTC, and federal enforcement data.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy antitrust-analytics
    python -m scripts.demo_deploy validate antitrust-analytics
    python -m scripts.demo_deploy local-run antitrust-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Antitrust Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_doj_antitrust_metrics`, a report, and a published Data Agent. The report has four pages: Overview, Concentration, Why and Worklist.

> **Scope note: shipped versus illustrative.** The repository ships one Bronze, one Silver and one Gold notebook for DOJ data (`notebooks/bronze/18_bronze_doj.py`, `notebooks/silver/18_silver_doj.py`, `notebooks/gold/19_gold_doj_analytics.py`). They produce `gold_doj_antitrust_metrics`. The HHI-from-firm-shares, merger-pipeline stage tracking, bid-rigging, parallel-pricing, sentencing and cross-domain PySpark samples on this page are **proposed methodology**. They read and write illustrative table names such as `lh_gold.antitrust_hhi_concentration` that no notebook creates. Use them as sketches, and see [Table Inventory](#table-inventory) for what actually exists.

---

## Executive Summary

Antitrust enforcement is among the most data-intensive functions in federal law enforcement. The Department of Justice Antitrust Division and the Federal Trade Commission collectively review thousands of merger filings annually under the Hart-Scott-Rodino (HSR) Act, investigate price-fixing conspiracies, and monitor market concentration across every sector of the U.S. economy.

Historically, this analysis has been fragmented across agency systems, spreadsheets, and ad-hoc tools. A unified analytics platform on Microsoft Fabric enables:

- **Real-time market concentration monitoring** using the Herfindahl-Hirschman Index (HHI)
- **Merger review pipeline tracking** from HSR filing through final disposition
- **Cartel detection pattern recognition** across bid-rigging, price-fixing, and market allocation schemes
- **Cross-agency correlation** linking antitrust outcomes to small business lending (SBA), environmental compliance (EPA), and economic indicators

This use case demonstrates how the Supercharge Microsoft Fabric POC's medallion architecture, PySpark notebooks, and Power BI visualizations apply to antitrust analytics using real, publicly available data sources.

### Why Unify These Particular Sources

The antitrust domain is unusual in that its central questions are inherently cross-source. Market concentration means nothing without the market-share data to compute it; a merger's competitive effect depends on the HHI of the market it enters; a cartel leaves no trace except in the pattern of procurement bids; and the deterrent effect of enforcement only shows up when sentencing outcomes are read alongside the conduct they punished. No single federal feed answers any of these alone. The value of the lakehouse here is that it puts the enforcement actions, the merger filings, the market shares, the bid histories, and the sentencing records on one set of conformed dimensions — so a question like \"did challenge rates rise in the sectors where concentration was already climbing?\" becomes a join across Gold tables rather than a research project spanning five agencies. The sections that follow walk through how that unification is built: the sources and their cadences, the market-share and HHI computation, the merger pipeline, the cartel screens, and the operating model that keeps it current. Throughout, the emphasis is on the same principle as the other federal domains — do the conformance work once, in Silver, and let every downstream analysis inherit it — so a new question is a query, not a reconciliation project.

---

## Data Sources

### Primary Sources

| Source | Agency | URL | Data Available |
|--------|--------|-----|----------------|
| Antitrust Case Filings | DOJ | https://www.justice.gov/atr/antitrust-case-filings | Civil and criminal case index, filing dates, outcomes |
| HSR Filing Data | FTC/DOJ | https://catalog.data.gov | Premerger notification statistics, filing volumes |
| 2023 Merger Guidelines | FTC/DOJ | https://www.justice.gov/atr/2023-merger-guidelines | Current HHI thresholds and analytical framework |
| Competition Cases | FTC | https://www.ftc.gov/legal-library/browse/cases-proceedings | Enforcement actions, consent orders, merger challenges |
| Open Data Portal | DOJ | https://www.justice.gov/open/open-data | Cross-division datasets |

### Supporting Sources

| Source | Agency | URL | Use In Analytics |
|--------|--------|-----|------------------|
| FBI Crime Data Explorer | FBI | https://cde.ucr.cjis.gov | White-collar crime overlay |
| USSC Research | USSC | https://www.ussc.gov/research | Antitrust sentencing outcomes |
| BJS Statistics | DOJ | https://bjs.ojp.gov | Federal prosecution pipeline |
| USAspending | Treasury | https://www.usaspending.gov | Government contract concentration |
| SBA Lending Data | SBA | https://data.sba.gov | Small business lending by market |
| SEC EDGAR | SEC | https://www.sec.gov/search-filings | Public company filings, M&A disclosures |

---

## HHI Market Concentration Analysis

### Background

The Herfindahl-Hirschman Index (HHI) is the standard measure of market concentration used by the DOJ and FTC in merger review. It is calculated as the sum of the squares of market share percentages for all firms in a market.

```
HHI = Σ (market_share_i)²
```

Where `market_share_i` is the percentage market share of firm `i`.

### 2023 DOJ/FTC Merger Guidelines Thresholds

The revised Merger Guidelines published in December 2023 establish the following HHI thresholds:

| Classification | HHI Range | Enforcement Implication |
|----------------|-----------|------------------------|
| **Unconcentrated** | HHI < 1,500 | Mergers unlikely to raise concerns |
| **Moderately Concentrated** | 1,500 ≤ HHI ≤ 2,500 | Mergers increasing HHI by > 100 warrant scrutiny |
| **Highly Concentrated** | HHI > 2,500 | Mergers increasing HHI by > 100 presumed anticompetitive |

### Delta (Change in HHI) Thresholds

The delta (ΔHHI) measures the change in market concentration caused by a proposed merger:

```
ΔHHI = HHI_post_merger - HHI_pre_merger
```

Simplified calculation for a merger between firms with shares `a` and `b`:

```
ΔHHI = 2 × a × b
```

| Market Status | Delta Threshold | Presumption |
|---------------|-----------------|-------------|
| Moderately Concentrated (1,500–2,500) | ΔHHI > 200 | Presumptively anticompetitive |
| Highly Concentrated (> 2,500) | ΔHHI > 100 | Presumptively anticompetitive |

### Why the Squares Matter

The HHI's defining feature is the squaring, and the squaring is what makes it a concentration measure rather than a simple count. Summing shares would always give 100 regardless of how they are distributed; squaring weights large firms disproportionately, so a market with one 60% firm (HHI contribution 3,600) reads as far more concentrated than a market with six 10% firms (contribution 600) even though both have the same number of players. This is the property that makes HHI sensitive to the dominance that antitrust actually cares about — a single large firm exercises market power that a fragmented fringe does not, and the square captures that asymmetry mathematically.

The squaring also explains the elegant ΔHHI shortcut. Because the cross-terms dominate when two firms merge, the change in concentration from combining shares `a` and `b` is approximately `2 × a × b` — the merged entity's squared share exceeds the sum of the separate squared shares by exactly twice their product. This is why a merger between two mid-size firms in a concentrated market can trip the presumption threshold while a merger involving a tiny firm does not: the delta scales with the product of the combining shares, so size interacting with size is what moves the index.

### Thresholds as Screens, Not Verdicts

The 1,500/2,500 bands and the 100/200 delta triggers are screening thresholds, not legal conclusions. A merger that trips the >2,500/>100 presumption is presumed anticompetitive *as a matter of the enforcement screen*, which shifts the burden to the merging parties to rebut — but the presumption is rebuttable, and many mergers that trip it are ultimately cleared on efficiencies, failing-firm, or market-entry arguments. The dashboard surfaces the classification because it is the standard first-pass screen the agencies themselves apply; it is the beginning of the analysis, not the end. Presenting the HHI band without this caveat would overstate what the number settles.
| Any market | ΔHHI > 200 with post-merger HHI > 2,500 | Strong presumption; shifts burden to merging parties |

### PySpark: HHI Calculation

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # HHI Market Concentration Analysis
# MAGIC Bronze → Silver → Gold pipeline for HHI computation

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

# Read market share data from Silver layer
df_market = spark.read.table("lh_silver.antitrust_market_shares")

# Calculate HHI per market per year
df_hhi = (
    df_market
    .withColumn("share_squared", F.col("market_share_pct") ** 2)
    .groupBy("market_id", "naics_code", "market_name", "year")
    .agg(
        F.sum("share_squared").alias("hhi"),
        F.count("firm_id").alias("firm_count"),
        F.max("market_share_pct").alias("top_firm_share"),
        F.collect_list(
            F.struct("firm_name", "market_share_pct")
        ).alias("firms")
    )
)

# Classify concentration levels per 2023 Guidelines
df_hhi_classified = (
    df_hhi
    .withColumn(
        "concentration_level",
        F.when(F.col("hhi") < 1500, "Unconcentrated")
         .when(F.col("hhi") <= 2500, "Moderately Concentrated")
         .otherwise("Highly Concentrated")
    )
    .withColumn(
        "enforcement_flag",
        F.when(F.col("hhi") > 2500, True).otherwise(False)
    )
)

# Write to Gold layer
df_hhi_classified.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.antitrust_hhi_concentration"
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## HHI Year-over-Year Change

# COMMAND ----------

w = Window.partitionBy("market_id").orderBy("year")

df_hhi_delta = (
    df_hhi_classified
    .withColumn("hhi_prior_year", F.lag("hhi").over(w))
    .withColumn("hhi_delta", F.col("hhi") - F.col("hhi_prior_year"))
    .withColumn(
        "trend",
        F.when(F.col("hhi_delta") > 100, "Concentrating")
         .when(F.col("hhi_delta") < -100, "Deconcentrating")
         .otherwise("Stable")
    )
)

df_hhi_delta.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.antitrust_hhi_trends"
)
```

---

## Merger Review Pipeline

### Pipeline Stages

A merger subject to HSR notification follows this pipeline:

```
HSR Filing
  └── Initial Review (30 calendar days)
        ├── Early Termination (approved before 30 days)
        └── Second Request (extended investigation)
              └── Extended Review (variable, often 6-12 months)
                    ├── Approved (unconditional clearance)
                    ├── Approved with Conditions (consent decree / divestiture)
                    ├── Challenged (DOJ/FTC files suit)
                    │     ├── Blocked (court injunction)
                    │     └── Settlement (negotiated remedy)
                    └── Abandoned (parties withdraw)
```

### Why the Funnel Shape Matters

The pipeline is a funnel, and its shape is the analytical story. Most HSR filings clear in the initial 30-day window; a minority draw a Second Request, and a small fraction of those are ultimately challenged. The analytical value is in the *transition rates* between stages — what share of filings in a given sector draw a Second Request, what share of Second Requests convert to challenges, and how those rates shift across administrations and over time. A sector whose Second Request rate is climbing is one where enforcement scrutiny is intensifying, which is a leading indicator for any firm planning a deal in that space. The funnel also surfaces the abandoned-merger category, which is easy to overlook: a deal the parties withdraw after a Second Request is an enforcement outcome too, just one that never reaches a courtroom, and counting only litigated outcomes understates the deterrent effect of the review process.

### Pipeline Data Model

```
Bronze: raw_hsr_filings
  - filing_id, filing_date, acquirer, target, transaction_value,
    naics_code, agency_assigned (DOJ or FTC)

Silver: hsr_filings_cleansed
  - Standardized names, validated NAICS codes, deduplicated,
    enriched with market_id lookup

Gold: merger_review_pipeline
  - filing_id, stage, stage_entry_date, stage_exit_date,
    days_in_stage, outcome, remedy_type, divestitures
```

### PySpark: Merger Pipeline Analytics

```python
# COMMAND ----------

from pyspark.sql import functions as F

df_mergers = spark.read.table("lh_gold.merger_review_pipeline")

# Stage duration analysis
df_stage_stats = (
    df_mergers
    .groupBy("stage", "outcome")
    .agg(
        F.count("filing_id").alias("filing_count"),
        F.avg("days_in_stage").alias("avg_days"),
        F.percentile_approx("days_in_stage", 0.5).alias("median_days"),
        F.max("days_in_stage").alias("max_days")
    )
    .orderBy("stage", "outcome")
)

# Challenge rate by NAICS sector
df_challenge_rate = (
    df_mergers
    .filter(F.col("stage") == "Decision")
    .groupBy("naics_sector")
    .agg(
        F.count("filing_id").alias("total_reviews"),
        F.sum(
            F.when(F.col("outcome").isin("Challenged", "Blocked"), 1).otherwise(0)
        ).alias("challenged_count"),
    )
    .withColumn(
        "challenge_rate",
        F.round(F.col("challenged_count") / F.col("total_reviews") * 100, 2)
    )
    .orderBy(F.desc("challenge_rate"))
)

df_challenge_rate.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.antitrust_challenge_rates"
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Second Request Analysis
# MAGIC Second Requests are the "deep dive" investigations. Tracking their
# MAGIC frequency and outcomes reveals enforcement intensity trends.

# COMMAND ----------

df_second_requests = (
    df_mergers
    .filter(F.col("stage") == "Second Request")
    .withColumn("year", F.year("stage_entry_date"))
    .groupBy("year")
    .agg(
        F.count("filing_id").alias("second_requests_issued"),
        F.avg("days_in_stage").alias("avg_review_days"),
        F.sum(
            F.when(F.col("outcome") == "Abandoned", 1).otherwise(0)
        ).alias("abandoned_after_2r")
    )
    .orderBy("year")
)

df_second_requests.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.antitrust_second_request_trends"
)
```

---

## Cartel Detection Patterns

### Types of Antitrust Conspiracies

| Pattern | Description | Detection Signals |
|---------|-------------|-------------------|
| **Price Fixing** | Competitors agree to set prices | Parallel pricing, identical bid amounts, unusual price stability |
| **Bid Rigging** | Competitors coordinate bids on contracts | Rotating winners, complementary bidding, cover bids with consistent spreads |
| **Market Allocation** | Competitors divide territories or customers | Geographic exclusivity, customer non-compete, sudden market exits |
| **Group Boycott** | Competitors agree to exclude a rival | Coordinated refusal to deal, simultaneous contract terminations |

### Why Patterns, Not Records

Collusion is invisible in any single record — a winning bid looks identical whether it was won competitively or allocated by agreement. What betrays a cartel is the *pattern across many tenders*: who bid, who won, in what order, at what spread. Bid rotation only emerges when you sequence winners over time and notice the same firms taking turns; complementary bidding only emerges when you notice the same firms consistently submitting losing bids at a predictable margin above the winner. This is why the detection runs on the procurement bid history as a whole rather than on individual awards, and why the procurement feed — the one source with bidder-level detail across many tenders — is the only one that supports it.

The corollary is that these are statistical screens with a real false-positive rate. Legitimate markets produce rotation-like patterns when a few qualified firms genuinely alternate wins, and parallel pricing when competitors respond to the same input-cost shocks. The flags surface tenders and markets worth a human investigator's attention; they are a prioritization tool for enforcement resources, not a determination of unlawful conduct. The value is in narrowing a large procurement universe to a reviewable shortlist, not in proving anything about any single firm.

### Bid-Rigging Detection Analytics

```python
# COMMAND ----------

# MAGIC %md
# MAGIC # Bid-Rigging Pattern Detection
# MAGIC Identifies suspicious patterns in government contract bidding.

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.window import Window

df_bids = spark.read.table("lh_silver.government_contract_bids")

# Pattern 1: Rotating winners
# If a small group of firms take turns winning in a market, flag it
w_market = Window.partitionBy("market_id", "contract_category").orderBy("award_date")

df_winners = (
    df_bids
    .filter(F.col("is_winner") == True)
    .withColumn("prev_winner", F.lag("firm_id").over(w_market))
    .withColumn("prev_prev_winner", F.lag("firm_id", 2).over(w_market))
    .withColumn(
        "rotation_flag",
        F.when(
            (F.col("firm_id") == F.col("prev_prev_winner")) &
            (F.col("firm_id") != F.col("prev_winner")),
            True
        ).otherwise(False)
    )
)

# Pattern 2: Cover bids with consistent spreads
# If losing bids are always X% above the winner, that is suspicious
df_bid_spreads = (
    df_bids
    .join(
        df_bids.filter(F.col("is_winner") == True)
        .select(
            F.col("contract_id"),
            F.col("bid_amount").alias("winning_bid")
        ),
        on="contract_id"
    )
    .filter(F.col("is_winner") == False)
    .withColumn(
        "spread_pct",
        F.round(
            (F.col("bid_amount") - F.col("winning_bid"))
            / F.col("winning_bid") * 100, 2
        )
    )
)

# Flag markets where spread variance is suspiciously low
df_suspicious_markets = (
    df_bid_spreads
    .groupBy("market_id", "firm_id")
    .agg(
        F.avg("spread_pct").alias("avg_spread"),
        F.stddev("spread_pct").alias("spread_stddev"),
        F.count("contract_id").alias("bid_count")
    )
    .filter(
        (F.col("spread_stddev") < 1.0) &  # Very consistent spreads
        (F.col("bid_count") >= 5)           # Enough data points
    )
)

df_suspicious_markets.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.antitrust_bidrigging_flags"
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Price-Fixing Detection: Parallel Pricing

# COMMAND ----------

# Pattern 3: Parallel pricing — competitors change prices
# in lockstep within a narrow time window
df_prices = spark.read.table("lh_silver.market_prices")

w_firm = Window.partitionBy("firm_id", "product_category").orderBy("effective_date")

df_price_changes = (
    df_prices
    .withColumn("prev_price", F.lag("price").over(w_firm))
    .withColumn("price_change_pct", 
        F.round((F.col("price") - F.col("prev_price")) / F.col("prev_price") * 100, 2)
    )
    .filter(F.col("price_change_pct").isNotNull())
)

# Find instances where multiple firms changed prices by similar amounts
# within a short window
df_parallel = (
    df_price_changes.alias("a")
    .join(
        df_price_changes.alias("b"),
        (F.col("a.product_category") == F.col("b.product_category")) &
        (F.col("a.firm_id") != F.col("b.firm_id")) &
        (F.abs(F.datediff(F.col("a.effective_date"), F.col("b.effective_date"))) <= 7) &
        (F.abs(F.col("a.price_change_pct") - F.col("b.price_change_pct")) < 0.5)
    )
    .select(
        F.col("a.product_category"),
        F.col("a.firm_id").alias("firm_a"),
        F.col("b.firm_id").alias("firm_b"),
        F.col("a.effective_date").alias("date_a"),
        F.col("b.effective_date").alias("date_b"),
        F.col("a.price_change_pct").alias("change_a"),
        F.col("b.price_change_pct").alias("change_b")
    )
)

df_parallel.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.antitrust_parallel_pricing_flags"
)
```

---

## Penalty & Sentencing Analysis

### Criminal Antitrust Penalties

DOJ criminal antitrust cases carry significant penalties. Analysis of USSC sentencing data reveals patterns in enforcement outcomes.

### Why Penalty Trends Are the Deterrence Signal

The penalty analysis closes the loop the rest of the domain opens. Concentration monitoring and cartel detection identify conduct worth pursuing; the sentencing data shows what pursuit actually cost the offenders — and deterrence theory says that expected penalty, not the existence of a statute, is what changes behavior. A rising trend in criminal antitrust fines and individual sentences signals an enforcement posture with teeth; a flat or declining trend alongside rising detection flags would suggest enforcement is finding more but punishing less. Reading the penalty trends alongside the challenge rates from the merger pipeline gives the fullest picture of the enforcement climate: how often conduct is flagged, how often it is pursued, and how severely it is punished when it is. That three-part read is only possible because the sentencing records and the enforcement actions live in the same lakehouse on the same dimensions. It is the clearest example in the domain of why unification, not any single analysis, is the point.

```python
# COMMAND ----------

from pyspark.sql import functions as F

df_sentences = spark.read.table("lh_silver.ussc_antitrust_sentences")

# Penalty analysis by offense type
df_penalties = (
    df_sentences
    .groupBy("offense_type", "fiscal_year")
    .agg(
        F.count("case_id").alias("case_count"),
        F.sum("fine_amount").alias("total_fines"),
        F.avg("fine_amount").alias("avg_fine"),
        F.max("fine_amount").alias("max_fine"),
        F.avg("prison_months").alias("avg_prison_months"),
        F.sum(
            F.when(F.col("prison_months") > 0, 1).otherwise(0)
        ).alias("incarceration_count")
    )
    .withColumn(
        "incarceration_rate",
        F.round(F.col("incarceration_count") / F.col("case_count") * 100, 2)
    )
    .orderBy("fiscal_year", "offense_type")
)

df_penalties.write.format("delta").mode("overwrite").saveAsTable(
    "lh_gold.antitrust_penalty_trends"
)
```

---

## End-to-End Architecture

The antitrust pipeline follows the same medallion discipline as the other federal domains, but its analytical core is different: where most domains aggregate counts, antitrust computes *concentration* — the Herfindahl-Hirschman Index over defined markets — and detects *coordination* — bidding and pricing patterns that suggest collusion. Both depend on getting market definition and share computation right in Silver before any Gold analysis is meaningful.

### Source Systems

Five federal publishers are relevant to the full antitrust picture, spanning enforcement, merger review, sentencing, and procurement. Only the first, DOJ Antitrust Division case and merger data, is ingested by the shipped notebooks (from generator output, with a CSV fallback). The rest are the sources a fuller build would add:

| Source | Publisher | Content | Cadence |
|--------|-----------|---------|---------|
| Antitrust case filings | DOJ Antitrust Division | Enforcement actions, case dispositions | Ongoing |
| HSR premerger notifications | FTC / DOJ | Merger filings, waiting-period outcomes | Ongoing |
| FTC enforcement actions | FTC | Consumer-protection and competition cases | Ongoing |
| Antitrust sentencing | USSC | Individual and organizational antitrust sentences | Annual |
| Contract bid data | USAspending | Federal procurement awards and bidders | Ongoing |

In the shipped pipeline the generator parquet files are read from `Files/output/` by the Bronze notebook, which applies schema enforcement and metadata columns (`_bronze_load_date`, a batch identifier) on the way into `lh_bronze`. The procurement bid data would be the largest source and the only one that supports the cartel-detection patterns, since collusion leaves its fingerprint in the pattern of who bids and who wins, not in any single record.

### Medallion Flow

**Bronze** (`notebooks/bronze/18_bronze_doj.py`) ingests four DOJ domains into raw Delta tables with schema enforcement and `_bronze_*` metadata columns. The antitrust domain lands in `bronze_doj_antitrust`, a record-grain table of cases and merger reviews. The notebook writes in overwrite mode, so reruns are idempotent. The other three domains (crime statistics, federal cases and drug enforcement) are covered on the [Federal Justice](federal-justice-analytics.md) page.

**Silver** (`notebooks/silver/18_silver_doj.py`) does the conformance work. For antitrust that means type casting, deduplication by case identifier, validation of the fields the concentration analysis depends on, and the derived columns `merger_presumption` and `concentration_level`, written to `silver_doj_antitrust` together with a per-record data quality score. Market definition (the NAICS code or product-market boundary) is carried on each record, so the Gold layer inherits one consistent industry taxonomy.

**Gold** (`notebooks/gold/19_gold_doj_analytics.py`) builds the antitrust product, `gold_doj_antitrust_metrics`, one row per industry sector, industry name and fiscal year. It carries case counts by type (merger review, criminal, civil), challenged or blocked mergers, consent decrees, average post-merger HHI and HHI delta, the count of highly concentrated reviews, total penalties, second requests and cartel case counts (price fixing and bid rigging). The notebook also derives `challenge_rate`, `consent_decree_rate`, `second_request_rate`, `highly_concentrated_pct`, `performance_flags` and a `market_risk_tier` of COMPETITIVE, MODERATELY_CONCENTRATED or HIGHLY_CONCENTRATED. This is the table the Power BI model queries through Direct Lake.

Two things on this page go beyond what the notebooks implement, and they are labelled as such wherever they appear. First, firm-level market shares and an HHI computed from them: the shipped pipeline carries a pre-computed `hhi_post_merger` and `hhi_delta` on each merger record and averages them, rather than squaring firm shares. Second, bid-rigging and parallel-pricing screens over procurement data: the shipped Gold table only counts cases already classified as price fixing or bid rigging. Both are **suggested extensions**, described in the methodology sections above.

---

## Data Flow & Table Schemas

The analytical spine of the shipped domain is the progression from raw case and merger records to a cleansed Silver table to one Gold metrics table by industry and year.

### Market Concentration in the Shipped Pipeline

The Gold notebook groups merger reviews by industry and fiscal year and averages the record-level `hhi_post_merger` and `hhi_delta`. It counts a review as highly concentrated when the post-merger HHI is above 2,500 and assigns `market_risk_tier` from the average: above 2,500 is HIGHLY_CONCENTRATED, above 1,800 is MODERATELY_CONCENTRATED, and anything else is COMPETITIVE. The notebook's 1,800 boundary differs from the 1,500 boundary in the thresholds table earlier on this page, so treat `market_risk_tier` as the demo's own screening rule rather than a statement of the Guidelines. The dashboard reads the pre-computed classification rather than recomputing it.

### Suggested Extension: Firm-Level Market Shares and HHI

A fuller design would add a Silver table of firm-level revenue or contract shares within each defined market (a NAICS code or product-market boundary in a geography and period), at firm x market x period grain, and compute HHI by squaring and summing those shares. Getting this right is the hard part: share denominators depend on the market definition, and a market defined too broadly dilutes concentration while one defined too narrowly inflates it. No notebook in this repository builds that table. The PySpark sample earlier on this page shows the calculation against an illustrative `lh_silver.antitrust_market_shares` table.

### Suggested Extension: Cartel Detection

The cartel patterns would operate on procurement bid data, which this repository does not ingest. A bid-rigging screen would look for the structural signatures of collusion (complementary bidding, bid rotation, bid suppression) in the pattern of who bid and who won across tenders. A parallel-pricing screen would look for suspiciously synchronised price movements across supposed competitors. Both would be statistical screens that surface candidates for human review, not determinations of guilt. What ships today is the count of cases already classified as price fixing or bid rigging (`price_fixing_cases` and `bid_rigging_cases` in `gold_doj_antitrust_metrics`).

---

## Operations & Monitoring

### Pipeline Health

The medallion notebooks log each run — row counts, duration, quarantine counts — to the pipeline execution log. The feeds are ongoing rather than annual, so the operational rhythm is more continuous than the justice domain: a stalled HSR or case-filing feed shows up as a gap in the expected record cadence. A failed Bronze batch (a publisher changing a column layout) surfaces as a schema-enforcement error with rejected records preserved in quarantine.

### Data Quality

The Silver layer carries the quality gates, backed by the Great Expectations suites. For antitrust the meaningful checks are:

- **NAICS validity** on the HSR filings — an invalid industry code breaks the market-share attribution.
- **Share consistency** (for the suggested firm-level extension) — firm shares within a market must sum to 1 (within rounding) before the HHI is computed. The shipped notebooks do not compute firm shares, so they do not enforce this.
- **Referential integrity** — every market code in a fact must resolve against the conformed market taxonomy.

A suite failure blocks the Gold build, so a conformance break (a new NAICS code that doesn't map into the market taxonomy) is caught before it reaches a concentration dashboard.

### Refresh Cadence

Because the model is Direct Lake, there is no dataset refresh to schedule — the dashboards reflect new Gold data as soon as the Gold notebooks commit it. The operational schedule is the medallion pipeline itself, run on the cadence of the ongoing feeds.

---

## Troubleshooting

### HHI sums don't reconcile

**Symptom:** HHI values look wrong or shares don't sum to 1 within a market.
**Cause:** the market-share attribution is off — usually a firm attributed to the wrong market, or a market boundary defined inconsistently across periods.
**Fix:** in the shipped pipeline the HHI values are record-level columns, so check `hhi_post_merger` and `hhi_delta` on `silver_doj_antitrust` for the affected industry. If you add a firm-level market-share table (the suggested extension above), add a share-consistency check there, since shares within a market must sum to 1. Confirm the industry taxonomy is conformed across the periods being compared.

### Cartel flags all fire or none fire

**Symptom:** the bid-rigging or parallel-pricing flags are saturated or empty.
**Cause:** (for the suggested screening extension, since the shipped Gold table only counts classified cartel cases) the detection thresholds are mis-tuned for the procurement data's density — too few bids per tender and the pattern statistics are unreliable.
**Fix:** filter to tenders with enough bidders for the pattern to be meaningful; a tender with two bidders cannot exhibit bid rotation. The flags are screens, so the threshold should be set to surface a reviewable volume, not to maximize detections.

### Dashboard suddenly slow

**Symptom:** concentration or pipeline visuals that were instant now take seconds.
**Cause:** the Direct Lake model has fallen back to DirectQuery.
**Fix:** run the `StorageMode` check in DAX Studio; any table not reporting mode 3 is the culprit. See `docs/features/direct-lake.md`.

---

## Governance & Compliance

### Data Classification

The enforcement, merger, sentencing, and procurement sources are all public federal data, so nothing here is classified. The sensitivity is analytical rather than custodial: concentration and cartel-detection outputs can inform enforcement interest in specific firms or markets, so the Gold flag tables are treated as sensitive analytical work product even though they are derived from public data. Access to the flag tables is scoped accordingly.

### Lineage

End-to-end lineage is automatic: landing file → Bronze → Silver → Gold → Direct Lake model → report. For a concentration figure or a cartel flag, that lineage resolves back to the specific filings and bid records that produced it — which matters when an analytical output is the basis for further scrutiny.

### Responsible Use

The cartel-detection flags are statistical screens over public procurement data, and they carry a real risk of false positives — parallel pricing can reflect a competitive market responding to common cost shocks, not collusion. The flags surface candidates for expert review; they are not evidence. Any dashboard presenting them should carry that caveat, and the responsible-AI framing in `docs/best-practices/responsible-ai-framework.md` applies to any model trained on this data.

---

## Limitations & Data Caveats

- **Market definition drives everything.** HHI and concentration figures are only as meaningful as the market boundaries they are computed over, and reasonable analysts define markets differently. The conformed taxonomy makes the choice consistent, not necessarily correct.
- **Public procurement is a partial window.** The bid data covers federal procurement; collusion in private markets leaves no trace here.
- **Flags are screens, not findings.** A bid-rigging or parallel-pricing flag is a statistical anomaly worth reviewing, not a determination of unlawful conduct.
- **Synthetic vs. real.** On the generator, filing and bid patterns are realistic but invented — fine for demonstrating the architecture, not for drawing any real enforcement conclusion.
- **Enforcement data reflects enforcement priorities.** The case and sentencing records show what the agencies chose to pursue, which is a function of staffing, leadership, and policy as much as of underlying conduct — so a rise in enforcement actions is not, by itself, evidence of a rise in anticompetitive behavior.

---

## Implementation in Fabric

### Table Inventory

The antitrust domain shares its three notebooks with the other DOJ domains (see the [Federal Justice](federal-justice-analytics.md) page). The tables that matter for antitrust are:

| Layer | Table | Source | Description |
|-------|-------|--------|-------------|
| Bronze | `bronze_doj_antitrust` | DOJ Antitrust Division case and merger data | Raw antitrust case and merger-review records, overwritten on each run |
| Silver | `silver_doj_antitrust` | `bronze_doj_antitrust` | Cleansed, deduplicated records with typed monetary fields, `merger_presumption`, `concentration_level` and a data quality score |
| Gold | `gold_doj_antitrust_metrics` | `silver_doj_antitrust` | Case counts by type, challenged or blocked mergers, consent decrees, average post-merger HHI and delta, penalties, second requests, cartel case counts, derived rates and `market_risk_tier`, by industry and fiscal year |

The same Bronze, Silver and Gold notebooks also write the crime, federal case and drug enforcement tables, for example `bronze_doj_crime_stats`, `silver_doj_federal_cases` and `gold_doj_drug_enforcement`. HSR filings, FTC enforcement, USSC antitrust sentences and procurement bid data are discussed in the methodology sections above as **suggested extensions**. No notebook ingests them.

### Notebook Sequence

```
notebooks/bronze/18_bronze_doj.py        -> Ingest DOJ crime, federal case, antitrust and drug data
notebooks/silver/18_silver_doj.py        -> Cleanse, validate and derive merger_presumption / concentration_level
notebooks/gold/19_gold_doj_analytics.py  -> Build gold_doj_antitrust_metrics (plus the three other DOJ Gold tables)
```

Run them in that order. The Gold notebook's antitrust section (SECTION 3) groups by industry sector, industry name and fiscal year, computes challenge, consent decree and second request rates against merger reviews, and writes the table partitioned by `fiscal_year`.

If you extend the pipeline with HSR filings, firm-level market shares or procurement bids, add them as new notebooks that follow the same Bronze, Silver, Gold split rather than folding them into the DOJ notebooks.

---

## Power BI Visualizations

### Recommended Visuals

All visuals below read `gold_doj_antitrust_metrics`. Visuals that would need data the shipped pipeline does not produce are listed separately.

| Visual | Type | Columns | Purpose |
|--------|------|---------|---------|
| **Concentration Scatter** | Scatter chart | `merger_reviews`, `avg_hhi_post`, `market_risk_tier`, `industry_name` | X: merger reviews, Y: average post-merger HHI, colour: risk tier |
| **HHI Trend Lines** | Line chart | `fiscal_year`, `avg_hhi_post`, `industry_sector` | Post-merger HHI over time per sector with reference lines at 1,500 and 2,500 |
| **Merger Funnel** | Funnel chart | `merger_reviews`, `second_request_count`, `challenged_blocked_count` | Reviews, then second requests, then challenged or blocked mergers |
| **Challenge Rate Bar** | Bar chart | `industry_name`, `challenge_rate` | Challenge rate by industry, sorted descending |
| **Penalty Waterfall** | Waterfall chart | `fiscal_year`, `total_penalties` | Total penalties by year showing growth and decline contributions |
| **Cartel Case Matrix** | Matrix | `industry_name`, `price_fixing_cases`, `bid_rigging_cases` | Cartel cases by industry, with colour intensity by count |

A regional HHI map and a firm-by-market bid-rigging heat map would need geography and firm-level bid data that the shipped Gold table does not carry. Treat them as suggested extensions.

### DAX Measures

These measures read the real columns of `gold_doj_antitrust_metrics`. The first four also exist in the demo manifest `scripts/demo_deploy/usecases/antitrust-analytics.yaml`; the rest are additions you can create in the Direct Lake model.

```dax
// Total Antitrust Cases (in the manifest)
Total Antitrust Cases = SUM(gold_doj_antitrust_metrics[total_cases])

// Merger Reviews (in the manifest)
Merger Reviews = SUM(gold_doj_antitrust_metrics[merger_reviews])

// Challenged or Blocked Mergers (in the manifest)
Challenged or Blocked Mergers = SUM(gold_doj_antitrust_metrics[challenged_blocked_count])

// Total Penalties (in the manifest)
Total Penalties = SUM(gold_doj_antitrust_metrics[total_penalties])

// Challenge Rate: recomputed from counts so it stays correct at any grain
Challenge Rate =
DIVIDE([Challenged or Blocked Mergers], [Merger Reviews], 0)

// Average post-merger HHI, weighted by the number of merger reviews
Avg HHI Post =
DIVIDE(
    SUMX(
        gold_doj_antitrust_metrics,
        gold_doj_antitrust_metrics[avg_hhi_post] * gold_doj_antitrust_metrics[merger_reviews]
    ),
    [Merger Reviews],
    BLANK()
)

// HHI Classification, using the bands from the thresholds table on this page
HHI Classification =
SWITCH(
    TRUE(),
    ISBLANK([Avg HHI Post]), BLANK(),
    [Avg HHI Post] < 1500, "Unconcentrated",
    [Avg HHI Post] <= 2500, "Moderately Concentrated",
    "Highly Concentrated"
)

// YoY change in weighted post-merger HHI
HHI Delta YoY =
VAR CurrentHHI = [Avg HHI Post]
VAR PriorHHI =
    CALCULATE(
        [Avg HHI Post],
        FILTER(
            ALL(gold_doj_antitrust_metrics[fiscal_year]),
            gold_doj_antitrust_metrics[fiscal_year] = MAX(gold_doj_antitrust_metrics[fiscal_year]) - 1
        )
    )
RETURN
    CurrentHHI - PriorHHI
```

The HHI Classification measure uses the 1,500 and 2,500 bands from this page, which differ from the 1,800 boundary the Gold notebook uses for `market_risk_tier`. Pick one convention for your report and say which.

---

## Cross-Domain Analysis

The cross-domain joins are where the conformed-dimension discipline pays off. Because the antitrust, SBA, and other federal domains all conform to the same geography and time dimensions, a question that spans them is a join on shared keys rather than a reconciliation exercise. The hypotheses below are illustrative — they are the kind of question the unified platform makes cheap to ask, not established findings.

### Antitrust × SBA Small Business Lending

**Hypothesis:** Market consolidation (rising HHI) in a region correlates with reduced small business loan origination.

The economic intuition is that concentrated markets are harder for new entrants to crack, so consolidation should show up as fewer and smaller small-business loans in the affected geography. The join runs on `state_fips` + `year` through the conformed geography dimension, which is what makes it a one-line join rather than a FIPS-convention reconciliation. The caveat worth stating: correlation here is not causation — consolidation and lending deserts could both be downstream of a third factor like regional economic decline — so the cross-domain view generates hypotheses for investigation rather than confirming them.

```python
# COMMAND ----------

# Join antitrust HHI data with SBA lending data by geography and year
df_hhi = spark.read.table("lh_gold.antitrust_hhi_concentration")
df_sba = spark.read.table("lh_gold.sba_loan_origination_by_region")

df_cross = (
    df_hhi
    .join(df_sba, on=["state_fips", "year"], how="inner")
    .select(
        "state_fips", "year", "market_name",
        "hhi", "concentration_level",
        "total_loans", "total_loan_amount", "avg_loan_size"
    )
)

# Correlation analysis
from pyspark.ml.stat import Correlation
from pyspark.ml.feature import VectorAssembler

assembler = VectorAssembler(
    inputCols=["hhi", "total_loans", "total_loan_amount"],
    outputCol="features"
)
df_vector = assembler.transform(df_cross)
correlation_matrix = Correlation.corr(df_vector, "features").head()[0]
print("HHI vs Loan Count correlation:", correlation_matrix.toArray()[0][1])
```

### Antitrust × EPA Compliance

**Hypothesis:** Industries with monopolistic market structures (HHI > 2,500) show different environmental compliance patterns than competitive markets.

```python
# COMMAND ----------

df_hhi = spark.read.table("lh_gold.antitrust_hhi_concentration")
df_epa = spark.read.table("lh_gold.epa_enforcement_by_naics")

df_cross_epa = (
    df_hhi
    .join(df_epa, on=["naics_code", "year"], how="inner")
    .groupBy("concentration_level")
    .agg(
        F.avg("violation_count").alias("avg_violations"),
        F.avg("penalty_amount").alias("avg_penalty"),
        F.avg("compliance_rate").alias("avg_compliance_rate")
    )
)

df_cross_epa.show()
```

---

## Published References

### Primary Regulatory Sources

- **2023 Merger Guidelines** — U.S. Department of Justice & Federal Trade Commission (December 2023)
  https://www.justice.gov/atr/2023-merger-guidelines

- **DOJ Antitrust Case Filings Index**
  https://www.justice.gov/atr/antitrust-case-filings

- **FTC Competition Enforcement Cases**
  https://www.ftc.gov/legal-library/browse/cases-proceedings

- **HSR Filing Statistics** — Hart-Scott-Rodino Annual Reports
  https://www.ftc.gov/policy/reports/annual-competition-reports

### Data Sources

- **DOJ Open Data Portal**
  https://www.justice.gov/open/open-data

- **FBI Crime Data Explorer (CDE)**
  https://cde.ucr.cjis.gov

- **U.S. Sentencing Commission Research**
  https://www.ussc.gov/research

- **Bureau of Justice Statistics (BJS)**
  https://bjs.ojp.gov

- **Data.gov Federal Datasets**
  https://catalog.data.gov

- **USAspending.gov**
  https://www.usaspending.gov

### Academic & Research

- **ICPSR National Archive of Criminal Justice Data (NACJD)**
  https://www.icpsr.umich.edu/web/pages/NACJD/index.html

- **Vera Institute of Justice — Incarceration Trends**
  https://github.com/vera-institute/incarceration-trends

- **DEA Data and Statistics**
  https://www.dea.gov/resources/data-and-statistics

- **Bureau of Prisons (BOP) Statistics**
  https://www.bop.gov/about/statistics/

---

## Microsoft Published Resources

The following Microsoft-published white papers and reference architectures provide foundational guidance for building antitrust analytics on Azure and Microsoft Fabric:

- **Microsoft Fabric Security White Paper** — End-to-end security architecture for protecting sensitive enforcement data
  https://learn.microsoft.com/en-us/fabric/security/white-paper-landing-page

- **Medallion Lakehouse Architecture in Fabric** — Official Bronze/Silver/Gold pattern guidance used in this POC
  https://learn.microsoft.com/en-us/fabric/onelake/onelake-medallion-lakehouse-architecture

- **Cloud-Scale Analytics (Cloud Adoption Framework)** — Enterprise data platform patterns including data mesh and governance
  https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/scenarios/cloud-scale-analytics/

- **Real-Time Fraud Detection with Azure Stream Analytics** — Pattern applicable to cartel bid-rigging detection
  https://learn.microsoft.com/en-us/azure/stream-analytics/stream-analytics-real-time-fraud-detection

- **Advanced Analytics with Power BI** — Predictive analytics and DAX patterns for enforcement trend analysis
  https://info.microsoft.com/advanced-analytics-with-power-bi.html?Is=Website

- **Power BI White Papers** — Complete collection including security, dataflows, and deployment guidance
  https://learn.microsoft.com/en-us/power-bi/guidance/whitepapers

---

## Related Documentation

- [Federal Justice Analytics](federal-justice-analytics.md)
- [Use Cases Index](index.md)
- [Published References Catalog](references/README.md)
- [Medallion Architecture Deep Dive](../best-practices/medallion-architecture-deep-dive.md)
- [Data Governance](../best-practices/data-governance-deep-dive.md)

---

*Last Updated: 2026-04-23*
