# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: AI Functions for Compliance Analysis
# MAGIC
# MAGIC **Notebook:** `17_gold_ai_functions_compliance`
# MAGIC **Layer:** Gold (Analytics)
# MAGIC **Source:** Silver compliance tables, federal report tables
# MAGIC **Target:** `gold_compliance_ai_analysis`
# MAGIC
# MAGIC ## Overview
# MAGIC This notebook uses the **T-SQL AI functions (public preview)** of Fabric Data Warehouse and
# MAGIC the SQL analytics endpoint to perform **sentiment analysis**, **text classification**,
# MAGIC **entity extraction** and **translation** on synthetic compliance narratives and federal
# MAGIC report text.
# MAGIC
# MAGIC The functions call a Fabric-hosted model from inside the Warehouse engine and are billed
# MAGIC against the Copilot and AI capacity meter. They need no separate model deployment, but they
# MAGIC do need the tenant switch for Copilot and Azure OpenAI features, a paid F2+ (or P) capacity
# MAGIC and a supported region (cross-geo processing may need enabling).
# MAGIC
# MAGIC > **Status and validation (reconciled 2026-12-04, matrix row `analytics-warehouse-ai-functions`).**
# MAGIC > Warehouse AI functions are **public preview** per
# MAGIC > [Use AI functions in Fabric Data Warehouse](https://learn.microsoft.com/fabric/data-warehouse/ai-functions).
# MAGIC > **Not executed in Fabric.** The SQL below was aligned to the documented function names
# MAGIC > (`AI_ANALYZE_SENTIMENT`, `AI_CLASSIFY`, `AI_EXTRACT`, `AI_TRANSLATE`); earlier revisions used
# MAGIC > `ai.sentiment()`, `ai.detect_language()` and a confidence argument that are **not documented**
# MAGIC > and were removed. Validate schema, label sets and counts, never exact generated text. Commercial-cloud
# MAGIC > documentation does not establish availability in GCC, GCC High or FedRAMP boundaries.
# MAGIC
# MAGIC ### Notebook AI functions (alternative, row `intel-ds-ai-functions-notebooks`)
# MAGIC The notebook flavour (`df["col"].ai.<function>()` in pandas, or the PySpark equivalent; e.g. `ai.classify`, `ai.extract`, `ai.translate`) is a
# MAGIC separate feature family: see [AI Functions overview](https://learn.microsoft.com/fabric/data-science/ai-functions/overview).
# MAGIC - **Status conflict (unresolved):** that article carries no stage banner, but the Copilot and AI feature-state
# MAGIC   page lists AI functions as Preview. Treat it as **preview-labelled until Microsoft reconciles the two**.
# MAGIC - **Runtime 2.0 (Spark 4.1):** pandas AI functions need the temporary `nest_asyncio` workaround described on Learn.
# MAGIC - Runnable, budget-capped example: `scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/notebook_source.py`.
# MAGIC
# MAGIC ## Output Tables:
# MAGIC - **gold_compliance_ai_analysis** - Enriched compliance filings with sentiment, category, entities, and risk score
# MAGIC
# MAGIC ## AI Functions Used:
# MAGIC | Function | Purpose |
# MAGIC |----------|---------|
# MAGIC | `AI_ANALYZE_SENTIMENT(text)` | Label narrative sentiment: `positive`, `negative`, `mixed` or `neutral` |
# MAGIC | `AI_CLASSIFY(text, label1, label2, ...)` | Categorize filing type from free text |
# MAGIC | `AI_EXTRACT(text, name1, name2, ...)` | Pull structured entities (JSON) from unstructured reports |
# MAGIC | `AI_TRANSLATE(text, lang_code)` | Translate text to English (`en`); no language-detection function is documented |

# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC - `docs/best-practices/data-modeling-star-schema.md`
# MAGIC - `docs/best-practices/sql-audit-logs-compliance.md`
# MAGIC - `docs/features/ai-copilot-configuration.md`
# MAGIC - `docs/features/warehouse-ai-functions.md`
# MAGIC - `docs/features/ai-functions-and-synapseml.md`
# MAGIC - `docs/tutorials/capability-refresh/intelligence/07-data-science-ai-functions/README.md`
# MAGIC
# COMMAND ----------

# ---------------------------------------------------------------------------
# Fabric/local compatibility shim
# ---------------------------------------------------------------------------
import os

try:
    import notebookutils  # Fabric runtime
    def _get_arg(name, default=None):
        try:
            return notebookutils.notebook.getArgument(name, default)
        except Exception:
            return os.environ.get(name.upper(), default)
    def _notebook_exit(status: str) -> None:
        notebookutils.notebook.exit(status)
except ImportError:
    try:
        import mssparkutils  # legacy Synapse/Fabric runtime
        def _get_arg(name, default=None):
            try:
                return mssparkutils.notebook.getArgument(name, default)
            except Exception:
                return os.environ.get(name.upper(), default)
        def _notebook_exit(status: str) -> None:
            mssparkutils.notebook.exit(status)
    except ImportError:
        def _get_arg(name, default=None):
            return os.environ.get(name.upper(), default)
        def _notebook_exit(status: str) -> None:
            raise SystemExit(status)


# MAGIC %md
# MAGIC ## Configuration

# COMMAND ----------

from datetime import datetime

from delta.tables import DeltaTable
from pyspark.sql.functions import (
    col,
    count,
    current_timestamp,
    lit,
    round,
    sum,
    when,
)

# Parameters
batch_id = (
    _get_arg("batch_id", datetime.now().strftime("%Y%m%d_%H%M%S"))
)

# Warehouse SQL endpoint connection
# The T-SQL AI_* functions run in Fabric Data Warehouse / the SQL analytics endpoint, not in Spark.
# The JDBC URL is configured at the workspace level; retrieve via Fabric APIs or widget.
# NOTE: the JDBC + service-principal read pattern below is retained from the original notebook and
# was not re-verified or executed in Fabric; confirm the supported Spark-to-Warehouse connector
# and authentication for your tenant before relying on it.
WAREHOUSE_JDBC_URL = (
    _get_arg("warehouse_jdbc_url", "jdbc:sqlserver://<your-warehouse>.datawarehouse.fabric.microsoft.com:1433")
)

# Source tables (Silver)
SOURCE_COMPLIANCE_FILINGS = "lh_silver.silver_compliance_validated"
SOURCE_USDA_INSPECTIONS = "lh_silver.silver_usda_crop_production"
SOURCE_EPA_VIOLATIONS = "lh_silver.silver_epa_toxic_releases"
SOURCE_DOI_CORRESPONDENCE = "lh_silver.silver_doi_earthquakes"

# Target table (Gold)
TARGET_AI_ANALYSIS = "lh_gold.gold_compliance_ai_analysis"

# Safety cap: AI functions bill capacity per call. Keep small until you have approval for volume.
MAX_ROWS = int(_get_arg("max_rows", "500"))

print(f"Processing batch: {batch_id}")
print(f"Warehouse endpoint: {WAREHOUSE_JDBC_URL[:60]}...")
print(f"Sources:")
print(f"  - {SOURCE_COMPLIANCE_FILINGS}")
print(f"  - {SOURCE_USDA_INSPECTIONS}")
print(f"  - {SOURCE_EPA_VIOLATIONS}")
print(f"  - {SOURCE_DOI_CORRESPONDENCE}")
print(f"Target: {TARGET_AI_ANALYSIS}")

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## SECTION 1: Sentiment Analysis on Compliance Narratives
# MAGIC
# MAGIC Use `AI_ANALYZE_SENTIMENT()` to analyze the urgency and tone of CTR/SAR narrative fields.
# MAGIC Compliance officers write free-text narratives describing suspicious activity; sentiment
# MAGIC scoring helps prioritize review queues by surfacing high-urgency filings first.

# COMMAND ----------

# Read compliance filings with narrative text
df_filings = spark.table(SOURCE_COMPLIANCE_FILINGS) \
    .filter(col("narrative_text").isNotNull()) \
    .filter(col("narrative_text") != "")

filing_count = df_filings.count()
print(f"Compliance filings with narratives: {filing_count:,}")

# Execute sentiment analysis via Warehouse SQL endpoint.
# AI_ANALYZE_SENTIMENT returns a label: positive | negative | mixed | neutral (not a numeric score).
# Default error mode returns NULL for rows the model cannot process; NULLs map to UNSCORED below.
# Call the function once per row (subquery) because each call is a billed model request.
sentiment_sql = f"""
    SELECT
        filing_id,
        filing_type,
        narrative_text,
        sentiment_label,
        CASE sentiment_label
            WHEN 'negative' THEN 'HIGH_URGENCY'
            WHEN 'mixed'    THEN 'MEDIUM_URGENCY'
            WHEN 'neutral'  THEN 'STANDARD'
            WHEN 'positive' THEN 'LOW_URGENCY'
            ELSE 'UNSCORED'
        END AS urgency_level
    FROM (
        SELECT TOP ({MAX_ROWS})
            filing_id,
            filing_type,
            narrative_text,
            AI_ANALYZE_SENTIMENT(narrative_text) AS sentiment_label
        FROM silver_compliance_validated
        WHERE narrative_text IS NOT NULL
            AND narrative_text <> ''
    ) AS scored
"""

# PySpark wrapper: Execute through Warehouse JDBC and load results
df_sentiment = (
    spark.read.format("jdbc")
    .option("url", WAREHOUSE_JDBC_URL)
    .option("query", sentiment_sql)
    .option("authentication", "ActiveDirectoryServicePrincipal")
    .load()
)

print(f"Sentiment analysis complete: {df_sentiment.count():,} filings scored")
df_sentiment.groupBy("urgency_level").agg(
    count("*").alias("filing_count"),
    round(
        count("*") / lit(filing_count) * 100, 1
    ).alias("pct_of_total"),
).show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## SECTION 2: Text Classification for Filing Types
# MAGIC
# MAGIC Use `AI_CLASSIFY()` to automatically categorize compliance documents into filing types
# MAGIC (CTR, SAR, W-2G, Internal Audit). This is valuable for unclassified or mis-classified
# MAGIC filings in the intake queue.

# COMMAND ----------

# AI_CLASSIFY(text, label1, label2, ...) returns the best-matching label (NULL on failure by default).
# The documented function returns no confidence value, so none is requested here.
classification_sql = f"""
    SELECT
        filing_id,
        filing_type         AS original_type,
        narrative_text,
        ai_classified_type
    FROM (
        SELECT TOP ({MAX_ROWS})
            filing_id,
            filing_type,
            narrative_text,
            AI_CLASSIFY(
                narrative_text,
                'Currency Transaction Report (CTR)',
                'Suspicious Activity Report (SAR)',
                'W-2G Gambling Winnings',
                'Internal Compliance Audit',
                'Anti-Money Laundering Review'
            ) AS ai_classified_type
        FROM silver_compliance_validated
        WHERE narrative_text IS NOT NULL
            AND narrative_text <> ''
    ) AS classified
"""

df_classified = (
    spark.read.format("jdbc")
    .option("url", WAREHOUSE_JDBC_URL)
    .option("query", classification_sql)
    .option("authentication", "ActiveDirectoryServicePrincipal")
    .load()
)

# Identify mismatches between original filing type and AI classification
df_mismatches = df_classified.filter(
    col("original_type") != col("ai_classified_type")
)

total_classified = df_classified.count()
mismatch_count = df_mismatches.count()
print(f"Total classified: {total_classified:,}")
print(f"Classification mismatches: {mismatch_count:,} ({mismatch_count / max(total_classified, 1) * 100:.1f}%)")
print("\nMismatch samples (original vs AI-classified):")
df_mismatches.select(
    "filing_id", "original_type", "ai_classified_type"
).show(10, truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## SECTION 3: Entity Extraction from Federal Reports
# MAGIC
# MAGIC Use `AI_EXTRACT()` to pull structured entities from free-text federal reports.
# MAGIC This converts unstructured narrative data into queryable fields for downstream analytics.
# MAGIC
# MAGIC **Applicable sources:**
# MAGIC - USDA inspection reports (agency, program, findings, amounts)
# MAGIC - EPA violation narratives (facility, chemical, quantity, violation type)
# MAGIC
# MAGIC `AI_EXTRACT(text, name1, name2, ...)` takes each entity name as a separate argument and returns a
# MAGIC JSON string of properties. Parse it with `from_json` or `OPENJSON` downstream; review values before
# MAGIC any regulatory use (generated output is a review aid, not evidence).

# COMMAND ----------

# --- USDA Inspection Report Entity Extraction ---
usda_extraction_sql = f"""
    SELECT TOP ({MAX_ROWS})
        report_id,
        report_text,
        AI_EXTRACT(
            report_text,
            'agency', 'program_name', 'inspection_type', 'finding_severity',
            'corrective_action', 'dollar_amount', 'inspection_date'
        ) AS extracted_entities
    FROM silver_usda_crop_production
    WHERE report_text IS NOT NULL
        AND LEN(report_text) > 50
"""

df_usda_entities = (
    spark.read.format("jdbc")
    .option("url", WAREHOUSE_JDBC_URL)
    .option("query", usda_extraction_sql)
    .option("authentication", "ActiveDirectoryServicePrincipal")
    .load()
)

print(f"USDA reports processed for entity extraction: {df_usda_entities.count():,}")

# --- EPA Violation Narrative Entity Extraction ---
epa_extraction_sql = f"""
    SELECT TOP ({MAX_ROWS})
        release_id,
        violation_narrative,
        AI_EXTRACT(
            violation_narrative,
            'facility_name', 'chemical_name', 'release_quantity_lbs', 'release_medium',
            'violation_type', 'enforcement_action', 'penalty_amount'
        ) AS extracted_entities
    FROM silver_epa_toxic_releases
    WHERE violation_narrative IS NOT NULL
        AND LEN(violation_narrative) > 50
"""

df_epa_entities = (
    spark.read.format("jdbc")
    .option("url", WAREHOUSE_JDBC_URL)
    .option("query", epa_extraction_sql)
    .option("authentication", "ActiveDirectoryServicePrincipal")
    .load()
)

print(f"EPA violations processed for entity extraction: {df_epa_entities.count():,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## SECTION 4: Translation
# MAGIC
# MAGIC Federal agencies handle correspondence in multiple languages:
# MAGIC - **DOI**: Tribal language documents, multilingual public comments
# MAGIC - **EPA**: Border community environmental reports (English/Spanish)
# MAGIC
# MAGIC Use `AI_TRANSLATE(text, 'en')` to normalize text to English for consistent downstream analytics.
# MAGIC Supported target languages per Learn: `de`, `en`, `fr`, `it`, `es`, `el`, `pl`, `sv`, `fi`, `cs`.
# MAGIC The documented function set has **no language-detection function**, so a translated row is flagged
# MAGIC when the translated text differs from the original. This translates every selected row (a billed
# MAGIC call each); pre-filter with a non-AI rule such as a source-language column if you have one.

# COMMAND ----------

# Translate DOI correspondence to English and flag rows whose text changed.
language_sql = f"""
    SELECT
        correspondence_id,
        original_text,
        english_text,
        CASE
            WHEN english_text IS NOT NULL AND english_text <> original_text THEN 1
            ELSE 0
        END AS was_translated
    FROM (
        SELECT TOP ({MAX_ROWS})
            correspondence_id,
            original_text,
            AI_TRANSLATE(original_text, 'en') AS english_text
        FROM silver_doi_earthquakes
        WHERE original_text IS NOT NULL
            AND LEN(original_text) > 20
    ) AS translated
"""

df_translated = (
    spark.read.format("jdbc")
    .option("url", WAREHOUSE_JDBC_URL)
    .option("query", language_sql)
    .option("authentication", "ActiveDirectoryServicePrincipal")
    .load()
)

total_docs = df_translated.count()
translated_count = df_translated.filter(col("was_translated") == 1).count()
print(f"Total correspondence processed: {total_docs:,}")
print(f"Documents translated to English: {translated_count:,}")

# Show translation outcome distribution
print("\nTranslation outcome:")
df_translated.groupBy("was_translated").agg(
    count("*").alias("document_count")
).orderBy(col("document_count").desc()).show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## SECTION 5: Compliance Risk Scoring
# MAGIC
# MAGIC Combine AI function outputs into a composite risk score for each compliance filing.
# MAGIC The risk score is a weighted combination of:
# MAGIC - **Sentiment urgency** (40%) - `negative` > `mixed` > `neutral` > `positive`; NULL (model failure) scores as unscored
# MAGIC - **Classification outcome** (20%) - A NULL classification (model failure) raises review risk
# MAGIC - **Type mismatch** (20%) - AI label differs from the filed type
# MAGIC - **Base factor** (20% x 20) - Constant weight for all compliance filings
# MAGIC
# MAGIC The weights are illustrative POC heuristics, not a validated or regulator-endorsed risk model. The documented
# MAGIC `AI_CLASSIFY` returns no confidence value, so the earlier confidence-based component was replaced.

# COMMAND ----------

# Join sentiment + classification results on filing_id
df_risk_base = df_sentiment.alias("s").join(
    df_classified.alias("c"),
    col("s.filing_id") == col("c.filing_id"),
    "inner"
).select(
    col("s.filing_id"),
    col("s.filing_type"),
    col("s.narrative_text"),
    col("s.sentiment_label"),
    col("s.urgency_level"),
    col("c.ai_classified_type"),
)

# Calculate composite risk score (0-100)
df_risk_scored = df_risk_base \
    .withColumn("sentiment_risk",
        # Map the sentiment label to 0-100 risk (negative = highest risk)
        when(col("sentiment_label") == "negative", lit(100))
        .when(col("sentiment_label") == "mixed", lit(60))
        .when(col("sentiment_label") == "neutral", lit(25))
        .when(col("sentiment_label") == "positive", lit(10))
        .otherwise(lit(50))  # NULL = model returned no label; queue for manual review
    ) \
    .withColumn("classification_risk",
        # No AI label (NULL on error) = higher review risk
        when(col("ai_classified_type").isNull(), lit(80))
        .otherwise(lit(10))
    ) \
    .withColumn("mismatch_risk",
        # Mismatch between original and AI type = risk signal
        when(col("ai_classified_type").isNull(), lit(0))
        .when(col("filing_type") != col("ai_classified_type"), lit(70))
        .otherwise(lit(0))
    ) \
    .withColumn("composite_risk_score",
        round(
            col("sentiment_risk") * 0.4
            + col("classification_risk") * 0.2
            + col("mismatch_risk") * 0.2
            + lit(20) * 0.2,  # Base risk factor for all compliance filings
            1
        )
    ) \
    .withColumn("risk_tier",
        when(col("composite_risk_score") >= 70, lit("CRITICAL"))
        .when(col("composite_risk_score") >= 50, lit("HIGH"))
        .when(col("composite_risk_score") >= 30, lit("MEDIUM"))
        .otherwise(lit("LOW"))
    ) \
    .withColumn("_gold_timestamp", current_timestamp()) \
    .withColumn("_batch_id", lit(batch_id)) \
    .withColumn("_ai_model_version", lit("fabric-warehouse-ai-functions-preview")) \
    .withColumn("_analysis_date", current_timestamp())

# Write to Gold table (Delta MERGE - incremental)
try:
    if spark.catalog.tableExists(TARGET_AI_ANALYSIS):
        deltaTable = DeltaTable.forName(spark, TARGET_AI_ANALYSIS)
        deltaTable.alias("target").merge(
            df_risk_scored.alias("source"),
            "target.filing_id = source.filing_id"
        ).whenMatchedUpdateAll(
        ).whenNotMatchedInsertAll(
        ).execute()
    else:
        df_risk_scored.write.format("delta") \
            .mode("overwrite") \
            .option("overwriteSchema", "true") \
            .saveAsTable(TARGET_AI_ANALYSIS)

    written_count = spark.table(TARGET_AI_ANALYSIS).count()
    print(f"Merged {written_count:,} records into {TARGET_AI_ANALYSIS}")
except Exception as e:
    print(f"ERROR writing AI analysis (batch_id={batch_id}): {e}")
    raise

# COMMAND ----------

# MAGIC %md
# MAGIC ---
# MAGIC ## Validation & Summary

# COMMAND ----------

# --- Analysis Statistics ---
print("=" * 70)
print("AI FUNCTIONS COMPLIANCE ANALYSIS - VALIDATION SUMMARY")
print("=" * 70)

df_result = spark.table(TARGET_AI_ANALYSIS)
total_records = df_result.count()

# Risk tier distribution
print("\nRisk Tier Distribution:")
df_result.groupBy("risk_tier").agg(
    count("*").alias("filing_count"),
    round(count("*") / lit(total_records) * 100, 1).alias("pct"),
).orderBy(col("filing_count").desc()).show(truncate=False)

# Urgency level distribution
print("Urgency Level Distribution:")
df_result.groupBy("urgency_level").agg(
    count("*").alias("filing_count"),
).orderBy(col("filing_count").desc()).show(truncate=False)

# Classification mismatch summary
mismatch_total = df_result.filter(
    col("filing_type") != col("ai_classified_type")
).count()
print(f"Classification mismatches: {mismatch_total:,} of {total_records:,} "
      f"({mismatch_total / max(total_records, 1) * 100:.1f}%)")

# Sentiment score statistics
print("\nSentiment Label Statistics:")
df_result.select(
    round(
        sum(when(col("sentiment_label") == "negative", 1).otherwise(0)) / lit(total_records) * 100, 1
    ).alias("pct_negative"),
    round(
        sum(when(col("sentiment_label").isin("neutral", "positive"), 1).otherwise(0)) / lit(total_records) * 100, 1
    ).alias("pct_neutral_positive"),
).show(truncate=False)

# --- Cost Tracking Note ---
print("-" * 70)
print("AI METER CONSUMPTION NOTE")
print("-" * 70)
print(f"  Total AI function calls (estimated):")
print(f"    - AI_ANALYZE_SENTIMENT: {df_sentiment.count():,} calls")
print(f"    - AI_CLASSIFY:          {total_classified:,} calls")
print(f"    - AI_EXTRACT (USDA):    {df_usda_entities.count():,} calls")
print(f"    - AI_EXTRACT (EPA):     {df_epa_entities.count():,} calls")
print(f"    - AI_TRANSLATE:         {total_docs:,} calls")
print(f"  Monitor consumption in the Fabric Capacity Metrics app (Copilot and AI usage).")
print(f"  Billing: AI function calls consume capacity units from your Fabric capacity (preview feature).")

# --- Final Summary ---
print("\n" + "=" * 70)
print("FINAL STATUS")
print("=" * 70)
print(f"  Records analyzed:     {total_records:,}")
print(f"  Critical risk tier:   {df_result.filter(col('risk_tier') == 'CRITICAL').count():,}")
print(f"  High risk tier:       {df_result.filter(col('risk_tier') == 'HIGH').count():,}")
print(f"  Misclassifications:   {mismatch_total:,}")
print(f"  Batch ID:             {batch_id}")
print("=" * 70)

# MAGIC %md
# MAGIC ## Gold Layer Output Summary
# MAGIC
# MAGIC | Table | Description | Key Columns |
# MAGIC |-------|-------------|-------------|
# MAGIC | gold_compliance_ai_analysis | AI-enriched compliance filings with risk scoring | sentiment_label, urgency_level, ai_classified_type, composite_risk_score, risk_tier |
# MAGIC
# MAGIC **AI Functions Used:** `AI_ANALYZE_SENTIMENT()`, `AI_CLASSIFY()`, `AI_EXTRACT()`, `AI_TRANSLATE()` (Warehouse T-SQL, public preview)
# MAGIC
# MAGIC **Schema change:** earlier revisions wrote `sentiment_score` and `classification_confidence`; both were removed
# MAGIC because the documented functions return neither. If `lh_gold.gold_compliance_ai_analysis` already exists from an
# MAGIC older run, drop it first so the MERGE does not hit a schema mismatch.
# MAGIC
# MAGIC **Cost Note:** AI function calls consume Fabric capacity. Monitor usage in the Capacity Metrics app. Not executed in Fabric.
# MAGIC
# MAGIC **Dashboard Ready:** Output table is optimized for Power BI Direct Lake connectivity.
