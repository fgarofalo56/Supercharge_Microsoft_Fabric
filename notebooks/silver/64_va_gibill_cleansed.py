# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: GI Bill Education Cleansing
# MAGIC
# MAGIC Transforms Bronze tables into typed, deduplicated Silver tables. All data is synthetic.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate institutions on `institution_id` and enrollments on `enrollment_id`
# MAGIC - Parse `term_start` to DATE, drop negative payments / entitlement
# MAGIC - Derive `total_payment` and fiscal year (Oct start)
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_gibill_institutions`, `silver_va_gibill_enrollments`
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
    add_months,
    col,
    concat,
    current_timestamp,
    lit,
    lpad,
    row_number,
    to_date,
    trim,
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
# MAGIC ## Institutions
# COMMAND ----------

df_inst = spark.table("lh_bronze.bronze_va_gibill_institutions") \
    .filter(col("institution_id").isNotNull()) \
    .withColumn("institution_name", trim(col("institution_name"))) \
    .withColumn("state", trim(upper(col("state"))))
write_silver(finish(dedupe(df_inst, ["institution_id"])), "lh_silver.silver_va_gibill_institutions")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Enrollments
# MAGIC
# MAGIC Parse the term start, drop negative payments, add `total_payment` and the fiscal year (October start).
# COMMAND ----------

df_enr = spark.table("lh_bronze.bronze_va_gibill_enrollments") \
    .filter(col("enrollment_id").isNotNull() & col("veteran_id").isNotNull() & col("institution_id").isNotNull()) \
    .withColumn("term_start", to_date("term_start")) \
    .filter(col("term_start").isNotNull()) \
    .filter((col("tuition_payment") >= 0) & (col("housing_payment") >= 0) & (col("entitlement_months_remaining") >= 0)) \
    .withColumn("total_payment", col("tuition_payment") + col("housing_payment")) \
    .withColumn("fiscal_year", concat(lit("FY"), lpad((year(add_months(col("term_start"), 3)) % 100).cast("string"), 2, "0")))
write_silver(finish(dedupe(df_enr, ["enrollment_id"])), "lh_silver.silver_va_gibill_enrollments")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize
# COMMAND ----------

optimize_table("lh_silver.silver_va_gibill_enrollments", ["institution_id"])
print("Silver tables optimized")

SILVER_TABLES = ['lh_silver.silver_va_gibill_institutions', 'lh_silver.silver_va_gibill_enrollments']
for target in SILVER_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 64 in `notebooks/gold/`).
