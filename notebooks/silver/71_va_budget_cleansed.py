# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Budget Execution Cleansing
# MAGIC
# MAGIC Transforms the SYNTHETIC appropriation, transaction and award Bronze tables into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate on each natural key (latest ingestion wins); parse dates
# MAGIC - Drop negative obligations/outlays and non-positive awards
# MAGIC - Keep one row per account / program activity / object class / month
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_budget_appropriations`, `silver_va_budget_transactions`, `silver_va_budget_awards`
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


def delta_writer(df):
    # Full overwrite keeps reruns idempotent (deduplicated above).
    return df.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Appropriations

# COMMAND ----------

df_ap = spark.table("lh_bronze.bronze_va_budget_appropriations") \
    .filter(col("account_id").isNotNull() & col("fiscal_year").isNotNull()) \
    .filter(col("enacted_budget") > 0)
delta_writer(finish(dedupe(df_ap, ["account_id", "fiscal_year"]))).saveAsTable("lh_silver.silver_va_budget_appropriations")
print(f"Wrote {spark.table('lh_silver.silver_va_budget_appropriations').count():,} appropriation rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Transactions (monthly obligations and outlays)

# COMMAND ----------

df_tx = spark.table("lh_bronze.bronze_va_budget_transactions") \
    .filter(col("account_id").isNotNull() & col("period_month").isNotNull()) \
    .withColumn("period_month", to_date("period_month")) \
    .filter((col("obligations") >= 0) & (col("outlays") >= 0))
delta_writer(
    finish(dedupe(df_tx, ["account_id", "program_activity", "object_class_code", "period_month"]))
).saveAsTable("lh_silver.silver_va_budget_transactions")
print(f"Wrote {spark.table('lh_silver.silver_va_budget_transactions').count():,} transaction rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Awards

# COMMAND ----------

df_aw = spark.table("lh_bronze.bronze_va_budget_awards") \
    .filter(col("award_id").isNotNull()) \
    .withColumn("action_date", to_date("action_date")) \
    .filter(col("obligated_amount") > 0)
delta_writer(finish(dedupe(df_aw, ["award_id"]))).saveAsTable("lh_silver.silver_va_budget_awards")
print(f"Wrote {spark.table('lh_silver.silver_va_budget_awards').count():,} awards")

# COMMAND ----------

optimize_table("lh_silver.silver_va_budget_transactions", ["account_id"])
optimize_table("lh_silver.silver_va_budget_awards", ["account_id"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 71 in `notebooks/gold/`).
