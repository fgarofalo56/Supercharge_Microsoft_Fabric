# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Veteran Population Demand Cleansing
# MAGIC
# MAGIC Transforms Bronze tables into typed, deduplicated Silver tables. All data is synthetic.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate population on county, fiscal year, age band and era; demand on county, fiscal year and service line
# MAGIC - Drop negative estimates, margins of error, demand and capacity
# MAGIC - Flag the 75+ age bands as `is_senior`
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_popdemand_population`
# MAGIC - `silver_va_popdemand_demand`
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
# MAGIC ## Population
# MAGIC
# MAGIC ACS-shaped rows: an estimate with a margin of error and a reliability class per county, age band and service era.
# COMMAND ----------

df_pop = spark.table("lh_bronze.bronze_va_popdemand_population") \
    .filter(col("county_id").isNotNull() & col("fiscal_year").isNotNull()) \
    .filter((col("veterans_estimate") >= 0) & (col("margin_of_error") >= 0)) \
    .withColumn("state", trim(upper(col("state")))) \
    .withColumn("is_senior", col("age_band").isin("75-84", "85+").cast("int"))
write_silver(
    finish(dedupe(df_pop, ["county_id", "fiscal_year", "age_band", "service_era"])),
    "lh_silver.silver_va_popdemand_population",
)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Demand
# MAGIC
# MAGIC Annual demand and capacity units per county and service line.
# COMMAND ----------

df_dem = spark.table("lh_bronze.bronze_va_popdemand_demand") \
    .filter(col("county_id").isNotNull() & col("service_line").isNotNull()) \
    .filter((col("demand_units") >= 0) & (col("capacity_units") >= 0))
write_silver(
    finish(dedupe(df_dem, ["county_id", "fiscal_year", "service_line"])),
    "lh_silver.silver_va_popdemand_demand",
)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize
# COMMAND ----------

optimize_table("lh_silver.silver_va_popdemand_population", ['county_id'])
print("Silver tables optimized")

SILVER_TABLES = ['lh_silver.silver_va_popdemand_population', 'lh_silver.silver_va_popdemand_demand']
for target in SILVER_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 89 in `notebooks/gold/`).
