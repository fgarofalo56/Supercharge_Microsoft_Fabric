# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Disability Claims Cleansing
# MAGIC
# MAGIC Transforms Bronze tables into typed, deduplicated Silver tables. All data is synthetic.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate centers on `center_id` and claims on `claim_id`
# MAGIC - Parse `received_date` / `completed_date` to DATE; `days_to_complete = -1` becomes NULL
# MAGIC - Flag `is_completed`; derive `received_month` and fiscal years (Oct start)
# MAGIC - Drop claims that close before they are received
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_claims_centers`, `silver_va_claims_claims`
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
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
    add_months,
    year,
    concat,
    lpad,
    datediff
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
# MAGIC ## Processing Centers
# COMMAND ----------

df_ctr = spark.table("lh_bronze.bronze_va_claims_centers") \
    .filter(col("center_id").isNotNull()) \
    .withColumn("center_name", trim(col("center_name")))
write_silver(finish(dedupe(df_ctr, ["center_id"])), "lh_silver.silver_va_claims_centers")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Claims
# MAGIC
# MAGIC Parse dates, turn the generator's `-1` sentinel into NULL, flag completed claims and derive the fiscal year (October start) of receipt and of completion.
# COMMAND ----------

def fiscal_year(date_col):
    return concat(lit("FY"), lpad((year(add_months(date_col, 3)) % 100).cast("string"), 2, "0"))


df_clm = spark.table("lh_bronze.bronze_va_claims_claims") \
    .filter(col("claim_id").isNotNull() & col("center_id").isNotNull()) \
    .withColumn("received_date", to_date("received_date")) \
    .withColumn("completed_date", to_date("completed_date")) \
    .filter(col("received_date").isNotNull()) \
    .withColumn("days_to_complete", when(col("days_to_complete") >= 0, col("days_to_complete"))) \
    .withColumn("is_completed", col("completed_date").isNotNull()) \
    .withColumn("received_month", trunc("received_date", "month")) \
    .withColumn("received_fiscal_year", fiscal_year(col("received_date"))) \
    .withColumn("completed_fiscal_year", fiscal_year(col("completed_date")))
# A completed claim must close on or after the day it was received.
df_clm = df_clm.filter(col("completed_date").isNull() | (datediff("completed_date", "received_date") >= 0))
write_silver(finish(dedupe(df_clm, ["claim_id"])), "lh_silver.silver_va_claims_claims")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize
# COMMAND ----------

optimize_table("lh_silver.silver_va_claims_claims", ["center_id"])
print("Silver tables optimized")

SILVER_TABLES = ['lh_silver.silver_va_claims_centers', 'lh_silver.silver_va_claims_claims']
for target in SILVER_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 63 in `notebooks/gold/`).
