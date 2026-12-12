# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Access and Wait Times Cleansing
# MAGIC
# MAGIC Transforms Bronze facility and SYNTHETIC appointment tables into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate facilities on `facility_id` and appointments on `appointment_id`
# MAGIC - Parse `appointment_date` to DATE and derive first-of-month `appointment_month`
# MAGIC - Validate latitude / longitude ranges; drop negative waits
# MAGIC - Recompute `within_standard` from `wait_days` and `standard_days`
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_access_facilities`, `silver_va_access_appointments`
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
# MAGIC ## Facilities

# COMMAND ----------

df_fac = spark.table("lh_bronze.bronze_va_access_facilities") \
    .filter(col("facility_id").isNotNull()) \
    .filter(col("latitude").between(-90, 90) & col("longitude").between(-180, 180)) \
    .withColumn("facility_name", trim(col("facility_name"))) \
    .withColumn("city", trim(col("city"))) \
    .withColumn("state", trim(upper(col("state"))))
target_table = "lh_silver.silver_va_access_facilities"
write_silver(finish(dedupe(df_fac, ["facility_id"])), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Appointments (synthetic)

# COMMAND ----------

df_app = spark.table("lh_bronze.bronze_va_access_appointments") \
    .filter(col("appointment_id").isNotNull() & col("facility_id").isNotNull()) \
    .withColumn("appointment_date", to_date("appointment_date")) \
    .filter(col("appointment_date").isNotNull() & (col("wait_days") >= 0)) \
    .withColumn("appointment_month", trunc("appointment_date", "month")) \
    .withColumn("within_standard", col("wait_days") <= col("standard_days"))
target_table = "lh_silver.silver_va_access_appointments"
write_silver(finish(dedupe(df_app, ["appointment_id"])), target_table)

# COMMAND ----------

optimize_table("lh_silver.silver_va_access_appointments", ["facility_id"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to the Gold layer (notebook 65 in `notebooks/gold/`).
