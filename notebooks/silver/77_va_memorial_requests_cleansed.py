# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Memorial Benefits Cleansing
# MAGIC
# MAGIC Transforms Bronze SYNTHETIC tables into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate targets on `request_type` and requests on `request_id`
# MAGIC - Parse request and decision dates; derive first-of-month `request_month`
# MAGIC - Drop negative durations and non-positive allowance amounts
# MAGIC - Recompute `within_target` against the target table
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_memorial_targets`, `silver_va_memorial_requests`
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
    col,
    current_timestamp,
    lit,
    row_number,
    to_date,
    trim,
    trunc,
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

def write_silver(df, target_table):
    # Full overwrite keeps reruns idempotent (deduplicated above).
    df.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true") \
        .saveAsTable(target_table)
    print(f"Wrote {spark.table(target_table).count():,} rows to {target_table}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Targets

# COMMAND ----------

df_tgt = spark.table("lh_bronze.bronze_va_memorial_targets") \
    .filter(col("request_type").isNotNull()) \
    .filter(col("target_days") > 0) \
    .withColumn("request_type", trim(col("request_type")))
target_table = "lh_silver.silver_va_memorial_targets"
write_silver(finish(dedupe(df_tgt, ["request_type"])), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Requests

# COMMAND ----------

df_tg = spark.table("lh_silver.silver_va_memorial_targets").select("request_type", "target_days")
df_req = spark.table("lh_bronze.bronze_va_memorial_requests") \
    .filter(col("request_id").isNotNull()) \
    .withColumn("request_date", to_date("request_date")) \
    .withColumn("decision_date", to_date("decision_date")) \
    .filter(col("request_date").isNotNull()) \
    .filter(col("days_to_complete").isNull() | (col("days_to_complete") >= 0)) \
    .filter(col("allowance_amount").isNull() | (col("allowance_amount") > 0)) \
    .withColumn("request_type", trim(col("request_type"))) \
    .withColumn("request_month", trunc("request_date", "month")) \
    .join(df_tg, "request_type", "left") \
    .withColumn("within_target", col("days_to_complete") <= col("target_days")) \
    .drop("target_days")
target_table = "lh_silver.silver_va_memorial_requests"
write_silver(finish(dedupe(df_req, ["request_id"])), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize

# COMMAND ----------

optimize_table("lh_silver.silver_va_memorial_requests", ["request_type"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to the Gold layer (notebook 77 in `notebooks/gold/`).

