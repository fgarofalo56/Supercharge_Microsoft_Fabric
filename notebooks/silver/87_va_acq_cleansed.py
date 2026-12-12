# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Acquisition and Supply Chain Cleansing
# MAGIC
# MAGIC Transforms Bronze tables into typed, deduplicated Silver tables. All data is synthetic.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate vendors on `vendor_id` and orders on `order_id`
# MAGIC - Parse order, promised and delivered dates; drop non-positive quantities and negative amounts
# MAGIC - Derive `delay_days`, `is_late`, the order month and the fiscal year (Oct start)
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_acq_vendors`
# MAGIC - `silver_va_acq_orders`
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
# MAGIC ## Vendors
# COMMAND ----------

df_ven = spark.table("lh_bronze.bronze_va_acq_vendors") \
    .filter(col("vendor_id").isNotNull()) \
    .withColumn("vendor_name", trim(col("vendor_name"))) \
    .withColumn("state", trim(upper(col("state"))))
write_silver(finish(dedupe(df_ven, ["vendor_id"])), "lh_silver.silver_va_acq_vendors")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Orders
# MAGIC
# MAGIC Delay is delivered minus promised days; it is only defined for delivered orders. A late order has a positive delay.
# COMMAND ----------

df_ord = spark.table("lh_bronze.bronze_va_acq_orders") \
    .filter(col("order_id").isNotNull() & col("vendor_id").isNotNull()) \
    .withColumn("order_date", to_date("order_date")) \
    .withColumn("promised_date", to_date("promised_date")) \
    .withColumn("delivered_date", to_date("delivered_date")) \
    .filter(col("order_date").isNotNull() & (col("quantity") > 0) & (col("order_amount") >= 0)) \
    .withColumn("delay_days", F.datediff(col("delivered_date"), col("promised_date"))) \
    .withColumn("is_late", F.when(col("delay_days").isNull(), lit(None).cast("int")).otherwise((col("delay_days") > 0).cast("int"))) \
    .withColumn("order_month", trunc("order_date", "month")) \
    .withColumn("fiscal_year", concat(lit("FY"), lpad((year(add_months(col("order_date"), 3)) % 100).cast("string"), 2, "0")))
write_silver(finish(dedupe(df_ord, ["order_id"])), "lh_silver.silver_va_acq_orders")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize
# COMMAND ----------

optimize_table("lh_silver.silver_va_acq_orders", ['vendor_id'])
print("Silver tables optimized")

SILVER_TABLES = ['lh_silver.silver_va_acq_vendors', 'lh_silver.silver_va_acq_orders']
for target in SILVER_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 87 in `notebooks/gold/`).
