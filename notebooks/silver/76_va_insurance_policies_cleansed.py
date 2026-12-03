# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Life Insurance Cleansing
# MAGIC
# MAGIC Transforms Bronze SYNTHETIC tables into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate policies on `policy_id` and claims on `claim_id`
# MAGIC - Parse dates; derive `issue_year` and first-of-month `claim_month`
# MAGIC - Drop non-positive coverage and negative payment days
# MAGIC - Derive `is_in_force` from the policy status
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_insurance_policies`, `silver_va_insurance_claims`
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
    year,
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
# MAGIC ## Policies

# COMMAND ----------

df_pol = spark.table("lh_bronze.bronze_va_insurance_policies") \
    .filter(col("policy_id").isNotNull()) \
    .withColumn("issue_date", to_date("issue_date")) \
    .filter(col("issue_date").isNotNull()) \
    .filter((col("coverage_amount") > 0) & (col("monthly_premium") >= 0)) \
    .withColumn("product", trim(col("product"))) \
    .withColumn("issue_year", year("issue_date")) \
    .withColumn("is_in_force", col("policy_status") == "In Force")
target_table = "lh_silver.silver_va_insurance_policies"
write_silver(finish(dedupe(df_pol, ["policy_id"])), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Claims

# COMMAND ----------

df_clm = spark.table("lh_bronze.bronze_va_insurance_claims") \
    .filter(col("claim_id").isNotNull() & col("policy_id").isNotNull()) \
    .withColumn("claim_date", to_date("claim_date")) \
    .withColumn("paid_date", to_date("paid_date")) \
    .filter(col("claim_date").isNotNull()) \
    .filter(col("days_to_pay").isNull() | (col("days_to_pay") >= 0)) \
    .withColumn("claim_month", trunc("claim_date", "month"))
target_table = "lh_silver.silver_va_insurance_claims"
write_silver(finish(dedupe(df_clm, ["claim_id"])), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize

# COMMAND ----------

optimize_table("lh_silver.silver_va_insurance_policies", ["product"])
optimize_table("lh_silver.silver_va_insurance_claims", ["product"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to the Gold layer (notebook 76 in `notebooks/gold/`).

