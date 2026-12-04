# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Homelessness / HUD-VASH-style Housing Cleansing
# MAGIC
# MAGIC Transforms Bronze SYNTHETIC voucher, outreach and referral tables into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate on facility/month and referral_id
# MAGIC - Parse dates to DATE; derive federal `fiscal_year`
# MAGIC - Drop negative counts and vouchers utilised above allocation
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_homeless_facilities`, `silver_va_homeless_vouchers`, `silver_va_homeless_outreach`, `silver_va_homeless_referrals`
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

from pyspark.sql import functions as F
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


# COMMAND ----------

# MAGIC %md
# MAGIC ## Facilities

# COMMAND ----------

df_fac = spark.table("lh_bronze.bronze_va_homeless_facilities") \
    .filter(col("facility_id").isNotNull()) \
    .withColumn("facility_name", trim(col("facility_name"))) \
    .withColumn("state", trim(upper(col("state"))))
finish(dedupe(df_fac, ["facility_id"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_homeless_facilities")
print("Wrote", "lh_silver.silver_va_homeless_facilities")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Vouchers (synthetic)

# COMMAND ----------

df_v = spark.table("lh_bronze.bronze_va_homeless_vouchers") \
    .filter(col("facility_id").isNotNull() & col("month").isNotNull()) \
    .withColumn("month", to_date("month")) \
    .filter((col("vouchers_allocated") >= 0) & (col("vouchers_utilized") >= 0)) \
    .filter(col("vouchers_utilized") <= col("vouchers_allocated"))
finish(dedupe(df_v, ["facility_id", "month"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_homeless_vouchers")
print("Wrote", "lh_silver.silver_va_homeless_vouchers")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Outreach (synthetic)

# COMMAND ----------

df_o = spark.table("lh_bronze.bronze_va_homeless_outreach") \
    .filter(col("facility_id").isNotNull() & col("month").isNotNull()) \
    .withColumn("month", to_date("month")) \
    .filter((col("outreach_contacts") >= 0) & (col("veterans_engaged") >= 0))
finish(dedupe(df_o, ["facility_id", "month"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_homeless_outreach")
print("Wrote", "lh_silver.silver_va_homeless_outreach")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Referrals (synthetic)

# COMMAND ----------

df_r = spark.table("lh_bronze.bronze_va_homeless_referrals") \
    .filter(col("referral_id").isNotNull() & col("referral_date").isNotNull()) \
    .withColumn("referral_date", to_date("referral_date")) \
    .withColumn("placement_date", to_date("placement_date")) \
    .withColumn("fiscal_year", F.concat(F.lit("FY"), F.lpad((F.when(F.month("referral_date") >= 10, F.year("referral_date") + 1).otherwise(F.year("referral_date")) % 100).cast("string"), 2, "0"))) \
    .filter(col("days_to_housing").isNull() | (col("days_to_housing") >= 0))
finish(dedupe(df_r, ["referral_id"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_homeless_referrals")
print("Wrote", "lh_silver.silver_va_homeless_referrals")

# COMMAND ----------

optimize_table("lh_silver.silver_va_homeless_vouchers", ["facility_id"])
optimize_table("lh_silver.silver_va_homeless_outreach", ["facility_id"])
optimize_table("lh_silver.silver_va_homeless_referrals", ["facility_id"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 68 in `notebooks/gold/`).
