# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Claims Document Intelligence Cleansing
# MAGIC
# MAGIC Transforms the SYNTHETIC claim-form ground truth and the long-shape field extraction into typed Silver tables, pivots the extraction to one wide row per document and scores every field against the ground truth.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate ground truth on `doc_id` and extraction on (`doc_id`, `field_name`); parse dates
# MAGIC - Normalise extracted values (trim, collapse whitespace, case-fold) and flag low-confidence fields
# MAGIC - Pivot extraction long to wide per document, join the ground truth
# MAGIC - Compute per-field match flags (normalised exact match) and a human-review flag
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_claimsdi_ground_truth`, `silver_va_claimsdi_extracted_long`, `silver_va_claimsdi_doc_compare`
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC
# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration

# COMMAND ----------

import os
from datetime import datetime

from pyspark.sql.functions import (
    coalesce,
    col,
    current_timestamp,
    lit,
    lower,
    max as spark_max,
    regexp_replace,
    row_number,
    to_date,
    trim,
    when,
)
from pyspark.sql.window import Window


def _get_arg(name: str, default=None):
    """Read a notebook parameter from Fabric/Synapse runtime, env var, or default."""
    try:
        import notebookutils
        return notebookutils.notebook.getArgument(name, default)
    except Exception:
        try:
            import mssparkutils
            return mssparkutils.notebook.getArgument(name, default)
        except Exception:
            return os.environ.get(name.upper(), default)


batch_id = _get_arg("batch_id", datetime.now().strftime("%Y%m%d_%H%M%S"))
LOW_CONFIDENCE = 0.80  # below this a field goes to the human-review queue
FIELDS = [
    "claim_id", "veteran_name", "file_number", "claim_type", "date_received",
    "conditions_claimed", "service_branch", "service_era", "processing_center",
    "signature_date",
]
T_GT = "lh_silver.silver_va_claimsdi_ground_truth"
T_LONG = "lh_silver.silver_va_claimsdi_extracted_long"
T_CMP = "lh_silver.silver_va_claimsdi_doc_compare"
print(f"Processing batch: {batch_id}")

# COMMAND ----------

# MAGIC %md
# MAGIC Maintenance helper: `optimize_table` compacts a Delta table and Z-orders only on non-partition columns (Delta rejects Z-ordering on partition columns), and never fails the pipeline.

# COMMAND ----------

def optimize_table(table: str, zorder_cols: list[str] | None = None) -> None:
    """OPTIMIZE a Delta table; Z-order only on non-partition columns (Delta forbids partition columns)."""
    try:
        parts = set(spark.sql(f"DESCRIBE DETAIL {table}").first()["partitionColumns"] or [])
        cols = [c for c in (zorder_cols or []) if c not in parts]
        spark.sql(f"OPTIMIZE {table}" + (f" ZORDER BY ({', '.join(cols)})" if cols else ""))
    except Exception as exc:  # maintenance must never fail the pipeline
        print(f"OPTIMIZE skipped for {table}: {exc}")


def dedupe(df, keys):
    """Keep the latest ingestion per natural key."""
    w = Window.partitionBy(*keys).orderBy(col("_bronze_ingested_at").desc())
    return df.withColumn("_rn", row_number().over(w)).filter(col("_rn") == 1).drop("_rn")


def finish(df):
    return df \
        .withColumn("_silver_timestamp", current_timestamp()) \
        .withColumn("_batch_id", lit(batch_id)) \
        .drop("_bronze_ingested_at", "_bronze_source_file", "_bronze_batch_id", "_bronze_load_date")


def delta_writer(df):
    # Full overwrite keeps reruns idempotent (deduplicated above).
    return df.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true")


def norm(c):
    """Scoring normalisation: collapse whitespace, trim, case-fold."""
    return lower(trim(regexp_replace(c.cast("string"), r"\s+", " ")))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Ground Truth

# COMMAND ----------

df_gt = spark.table("lh_bronze.bronze_va_claimsdi_ground_truth") \
    .filter(col("doc_id").isNotNull()) \
    .withColumn("date_received", to_date("date_received")) \
    .withColumn("signature_date", to_date("signature_date"))
delta_writer(finish(dedupe(df_gt, ["doc_id"]))).saveAsTable(T_GT)
print(f"Wrote {spark.table(T_GT).count():,} rows to {T_GT}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Extracted fields (long, normalised)

# COMMAND ----------

df_ex = spark.table("lh_bronze.bronze_va_claimsdi_extracted") \
    .filter(col("doc_id").isNotNull() & col("field_name").isNotNull()) \
    .filter(col("confidence").between(0, 1)) \
    .withColumn("value_norm", norm(col("value"))) \
    .withColumn("low_confidence", (col("confidence") < LOW_CONFIDENCE).cast("int"))
delta_writer(finish(dedupe(df_ex, ["doc_id", "field_name"]))).saveAsTable(T_LONG)
print(f"Wrote {spark.table(T_LONG).count():,} rows to {T_LONG}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Per-document comparison (wide)

# COMMAND ----------

long_df = spark.table(T_LONG)
wide = long_df.groupBy("doc_id").agg(
    *[spark_max(when(col("field_name") == f, col("value_norm"))).alias(f"{f}_ext") for f in FIELDS],
    *[spark_max(when(col("field_name") == f, col("confidence"))).alias(f"{f}_conf") for f in FIELDS],
)

truth = spark.table(T_GT)
cmp_df = truth.join(wide, "doc_id", "left")
for f in FIELDS:
    cmp_df = cmp_df.withColumn(f"{f}_truth", norm(col(f))) \
        .withColumn(f"{f}_match", coalesce((col(f"{f}_ext") == col(f"{f}_truth")).cast("int"), lit(0))) \
        .withColumn(f"{f}_low", (coalesce(col(f"{f}_conf"), lit(0.0)) < LOW_CONFIDENCE).cast("int"))

match_cols = [col(f"{f}_match") for f in FIELDS]
low_cols = [col(f"{f}_low") for f in FIELDS]
cmp_df = cmp_df \
    .withColumn("fields_correct", sum(match_cols)) \
    .withColumn("low_conf_fields", sum(low_cols)) \
    .withColumn("needs_review", (sum(low_cols) > 0).cast("int"))
delta_writer(finish(cmp_df)).saveAsTable(T_CMP)
print(f"Wrote {spark.table(T_CMP).count():,} rows to {T_CMP}")

# COMMAND ----------

optimize_table(T_LONG, ["doc_id"])
optimize_table(T_CMP, ["doc_id"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 62 in `notebooks/gold/`).
