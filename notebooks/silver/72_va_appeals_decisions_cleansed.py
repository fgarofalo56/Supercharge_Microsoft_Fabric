# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Decision Reviews and Appeals Cleansing
# MAGIC
# MAGIC Transforms Bronze SYNTHETIC tables into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate decisions on `appeal_id` and inventory on month and lane
# MAGIC - Parse received and decision dates; derive first-of-month `received_month`
# MAGIC - Drop negative durations
# MAGIC - Recompute `status` from whether a decision date exists
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_appeals_decisions`, `silver_va_appeals_inventory`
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
# MAGIC ## Decisions

# COMMAND ----------

df_dec = spark.table("lh_bronze.bronze_va_appeals_decisions") \
    .filter(col("appeal_id").isNotNull()) \
    .withColumn("received_date", to_date("received_date")) \
    .withColumn("decision_date", to_date("decision_date")) \
    .filter(col("received_date").isNotNull()) \
    .filter(col("days_to_decision").isNull() | (col("days_to_decision") >= 0)) \
    .withColumn("lane", trim(col("lane"))) \
    .withColumn("received_month", trunc("received_date", "month")) \
    .withColumn("status", when(col("decision_date").isNull(), lit("Pending")).otherwise(lit("Decided")))
target_table = "lh_silver.silver_va_appeals_decisions"
write_silver(finish(dedupe(df_dec, ["appeal_id"])), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Pending Inventory

# COMMAND ----------

df_inv = spark.table("lh_bronze.bronze_va_appeals_inventory") \
    .filter(col("snapshot_month").isNotNull() & col("lane").isNotNull()) \
    .withColumn("snapshot_month", to_date("snapshot_month")) \
    .filter(col("pending_count") >= 0)
target_table = "lh_silver.silver_va_appeals_inventory"
write_silver(finish(dedupe(df_inv, ["snapshot_month", "lane"])), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize

# COMMAND ----------

optimize_table("lh_silver.silver_va_appeals_decisions", ["lane"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to the Gold layer (notebook 72 in `notebooks/gold/`).

