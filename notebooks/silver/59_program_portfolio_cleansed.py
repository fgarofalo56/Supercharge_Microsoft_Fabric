# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Program Portfolio Cleansing
# MAGIC
# MAGIC Transforms Bronze program portfolio tables into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Parse date strings to DATE (`usage_date`, `start_date`, `budget_month`)
# MAGIC - Drop rows with null keys and negative cost / CU / budget values
# MAGIC - Standardize provider and stage text
# MAGIC - Deduplicate on the natural key (latest ingestion wins)
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_program_intake`, `silver_program_cloud_cost`, `silver_program_fabric_usage`, `silver_program_budget`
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


def write_silver(df, target):
    # Full overwrite keeps reruns idempotent (deduplicated above).
    df.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true") \
        .saveAsTable(target)
    print(f"Wrote {spark.table(target).count():,} rows to {target}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Program Intake

# COMMAND ----------

df_intake = spark.table("lh_bronze.bronze_program_intake") \
    .filter(col("program_id").isNotNull()) \
    .withColumn("name", trim(col("name"))) \
    .withColumn("stage", trim(col("stage"))) \
    .withColumn("primary_cloud", trim(upper(col("primary_cloud")))) \
    .withColumn("start_date", to_date("start_date"))
write_silver(finish(dedupe(df_intake, ["program_id"])), "lh_silver.silver_program_intake")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cloud Cost

# COMMAND ----------

df_cost = spark.table("lh_bronze.bronze_program_cloud_cost") \
    .filter(col("program_id").isNotNull() & col("usage_date").isNotNull()) \
    .withColumn("usage_date", to_date("usage_date")) \
    .withColumn("provider", trim(upper(col("provider")))) \
    .filter(col("cost_usd") >= 0)
write_silver(
    finish(dedupe(df_cost, ["usage_date", "program_id", "provider", "service"])),
    "lh_silver.silver_program_cloud_cost",
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Fabric Usage

# COMMAND ----------

df_fab = spark.table("lh_bronze.bronze_program_fabric_usage") \
    .filter(col("program_id").isNotNull() & col("usage_date").isNotNull()) \
    .withColumn("usage_date", to_date("usage_date")) \
    .filter(col("cu_seconds") >= 0)
write_silver(
    finish(dedupe(df_fab, ["usage_date", "workspace_id", "program_id"])),
    "lh_silver.silver_program_fabric_usage",
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Budget

# COMMAND ----------

df_bud = spark.table("lh_bronze.bronze_program_budget") \
    .filter(col("program_id").isNotNull() & col("budget_month").isNotNull()) \
    .withColumn("budget_month", to_date("budget_month")) \
    .filter(col("budget_usd") >= 0)
write_silver(finish(dedupe(df_bud, ["program_id", "budget_month"])), "lh_silver.silver_program_budget")

# COMMAND ----------

optimize_table("lh_silver.silver_program_cloud_cost", ["program_id"])
optimize_table("lh_silver.silver_program_fabric_usage", ["program_id"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 59 in `notebooks/gold/`).
