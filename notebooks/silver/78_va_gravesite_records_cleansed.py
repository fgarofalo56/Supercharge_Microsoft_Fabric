# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Gravesite Locator Cleansing
# MAGIC
# MAGIC Transforms Bronze SYNTHETIC tables into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate records on `gravesite_id` and searches on `search_id`
# MAGIC - Parse search dates; derive first-of-month `search_month`
# MAGIC - Drop impossible interment years and negative result counts
# MAGIC - Recompute `found` from `results_count`
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_gravesite_records`, `silver_va_gravesite_searches`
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
    upper,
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
# MAGIC ## Gravesite Records

# COMMAND ----------

df_rec = spark.table("lh_bronze.bronze_va_gravesite_records") \
    .filter(col("gravesite_id").isNotNull() & col("cemetery_id").isNotNull()) \
    .filter(col("interment_year").between(1900, 2026)) \
    .withColumn("cemetery_name", trim(col("cemetery_name"))) \
    .withColumn("state", trim(upper(col("state"))))
target_table = "lh_silver.silver_va_gravesite_records"
write_silver(finish(dedupe(df_rec, ["gravesite_id"])), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Locator Searches

# COMMAND ----------

df_src = spark.table("lh_bronze.bronze_va_gravesite_searches") \
    .filter(col("search_id").isNotNull()) \
    .withColumn("search_date", to_date("search_date")) \
    .filter(col("search_date").isNotNull()) \
    .filter(col("results_count") >= 0) \
    .withColumn("channel", trim(col("channel"))) \
    .withColumn("state", trim(upper(col("state")))) \
    .withColumn("search_month", trunc("search_date", "month")) \
    .withColumn("found", col("results_count") > 0)
target_table = "lh_silver.silver_va_gravesite_searches"
write_silver(finish(dedupe(df_src, ["search_id"])), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize

# COMMAND ----------

optimize_table("lh_silver.silver_va_gravesite_searches", ["cemetery_id"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to the Gold layer (notebook 78 in `notebooks/gold/`).

