# Databricks notebook source

# MAGIC %md
# MAGIC # Silver Layer: Long-Term Care Cleansing
# MAGIC
# MAGIC Transforms Bronze SYNTHETIC facility, census and home-based care tables into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate facilities, census and home-based care rows on their record ids
# MAGIC - Parse month dates; drop negative counts
# MAGIC - Drop census rows where average daily census exceeds beds, or the star score is outside 1-5
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_ltc_facilities`, `silver_va_ltc_clc_census`, `silver_va_ltc_hbpc`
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
# MAGIC ## Facilities

# COMMAND ----------

df_facilities = spark.table("lh_bronze.bronze_va_ltc_facilities") \
    .filter(col("facility_id").isNotNull()) \
    .filter(col("latitude").between(-90, 90) & col("longitude").between(-180, 180)) \
    .withColumn("facility_name", trim(col("facility_name"))) \
    .withColumn("city", trim(col("city"))) \
    .withColumn("state", trim(upper(col("state"))))
target_table = "lh_silver.silver_va_ltc_facilities"
write_silver(finish(dedupe(df_facilities, ["facility_id"])), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Clc Census

# COMMAND ----------

df_clc_census = spark.table("lh_bronze.bronze_va_ltc_clc_census") \
    .filter(col("record_id").isNotNull()) \
    .withColumn("month", to_date("month")) \
    .filter(col("month").isNotNull()) \
    .filter(col("bed_capacity").isNull() | (col("bed_capacity") >= 0)) \
    .filter(col("avg_daily_census").isNull() | (col("avg_daily_census") >= 0)) \
    .filter(col("admissions").isNull() | (col("admissions") >= 0)) \
    .filter(col("discharges").isNull() | (col("discharges") >= 0)) \
    .filter((col("avg_daily_census") <= col("bed_capacity")) & col("quality_star").between(1, 5))
target_table = "lh_silver.silver_va_ltc_clc_census"
write_silver(finish(dedupe(df_clc_census, ["record_id"])), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Hbpc

# COMMAND ----------

df_hbpc = spark.table("lh_bronze.bronze_va_ltc_hbpc") \
    .filter(col("record_id").isNotNull()) \
    .withColumn("month", to_date("month")) \
    .filter(col("month").isNotNull()) \
    .filter(col("hbpc_capacity").isNull() | (col("hbpc_capacity") >= 0)) \
    .filter(col("hbpc_enrolled").isNull() | (col("hbpc_enrolled") >= 0)) \
    .filter(col("hbpc_visits").isNull() | (col("hbpc_visits") >= 0)) \
    .filter(col("hbpc_enrolled") <= col("hbpc_capacity"))
target_table = "lh_silver.silver_va_ltc_hbpc"
write_silver(finish(dedupe(df_hbpc, ["record_id"])), target_table)


# COMMAND ----------

optimize_table("lh_silver.silver_va_ltc_clc_census", ["facility_id"])
print("Silver tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to the Gold layer (notebook 85 in `notebooks/gold/`).
