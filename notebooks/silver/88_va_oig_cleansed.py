# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: OIG Improper Payments Cleansing
# MAGIC
# MAGIC Transforms Bronze tables into typed, deduplicated Silver tables. All data is synthetic.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate payments on `payment_id` and reviews on `review_id`
# MAGIC - Parse payment and review dates; drop negative amounts and invalid improper flags
# MAGIC - Derive the fiscal year and fiscal quarter start (Oct start) for payments
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_oig_payments`
# MAGIC - `silver_va_oig_reviews`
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

from pyspark.sql import functions as F
from pyspark.sql.functions import (
    add_months,
    col,
    concat,
    current_timestamp,
    lit,
    lpad,
    row_number,
    to_date,
    trim,
    trunc,
    upper,
    year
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
# MAGIC ## Payments
# MAGIC
# MAGIC Parse the payment date, drop negative amounts and add the fiscal year and the fiscal quarter start.
# COMMAND ----------

df_pay = spark.table("lh_bronze.bronze_va_oig_payments") \
    .filter(col("payment_id").isNotNull()) \
    .withColumn("payment_date", to_date("payment_date")) \
    .filter(col("payment_date").isNotNull() & (col("amount") >= 0)) \
    .withColumn("state", trim(upper(col("state")))) \
    .withColumn("quarter_start", add_months(trunc(add_months(col("payment_date"), 3), "quarter"), -3)) \
    .withColumn("fiscal_year", concat(lit("FY"), lpad((year(add_months(col("payment_date"), 3)) % 100).cast("string"), 2, "0")))
write_silver(finish(dedupe(df_pay, ["payment_id"])), "lh_silver.silver_va_oig_payments")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Reviews
# MAGIC
# MAGIC Keep reviews with a payment reference, a 0/1 improper flag and a non-negative error amount.
# COMMAND ----------

df_rev = spark.table("lh_bronze.bronze_va_oig_reviews") \
    .filter(col("review_id").isNotNull() & col("payment_id").isNotNull()) \
    .withColumn("review_date", to_date("review_date")) \
    .filter(col("is_improper").isin(0, 1) & (col("error_amount") >= 0))
write_silver(finish(dedupe(df_rev, ["review_id"])), "lh_silver.silver_va_oig_reviews")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize
# COMMAND ----------

optimize_table("lh_silver.silver_va_oig_payments", ['program'])
print("Silver tables optimized")

SILVER_TABLES = ['lh_silver.silver_va_oig_payments', 'lh_silver.silver_va_oig_reviews']
for target in SILVER_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 88 in `notebooks/gold/`).
