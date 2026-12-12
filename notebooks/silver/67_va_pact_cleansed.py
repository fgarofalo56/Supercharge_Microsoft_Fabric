# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: PACT Act Toxic Exposure Cleansing
# MAGIC
# MAGIC Transforms Bronze SYNTHETIC screening and claim tables into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate on screening_id / claim_id / facility_id
# MAGIC - Parse dates to DATE; derive `screening_month` and federal `fiscal_year`
# MAGIC - Drop negative follow-up / decision durations
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_pact_facilities`, `silver_va_pact_screenings`, `silver_va_pact_claims`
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

df_fac = spark.table("lh_bronze.bronze_va_pact_facilities") \
    .filter(col("facility_id").isNotNull()) \
    .withColumn("facility_name", trim(col("facility_name"))) \
    .withColumn("state", trim(upper(col("state"))))
finish(dedupe(df_fac, ["facility_id"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_pact_facilities")
print("Wrote", "lh_silver.silver_va_pact_facilities")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Screenings (synthetic)

# COMMAND ----------

df_scr = spark.table("lh_bronze.bronze_va_pact_screenings") \
    .filter(col("screening_id").isNotNull() & col("screening_date").isNotNull()) \
    .withColumn("screening_date", to_date("screening_date")) \
    .withColumn("screening_month", F.trunc("screening_date", "month")) \
    .withColumn("fiscal_year", F.concat(F.lit("FY"), F.lpad((F.when(F.month("screening_date") >= 10, F.year("screening_date") + 1).otherwise(F.year("screening_date")) % 100).cast("string"), 2, "0"))) \
    .filter(col("followup_days").isNull() | (col("followup_days") >= 0))
finish(dedupe(df_scr, ["screening_id"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_pact_screenings")
print("Wrote", "lh_silver.silver_va_pact_screenings")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Claims (synthetic)

# COMMAND ----------

df_clm = spark.table("lh_bronze.bronze_va_pact_claims") \
    .filter(col("claim_id").isNotNull() & col("claim_date").isNotNull()) \
    .withColumn("claim_date", to_date("claim_date")) \
    .withColumn("decision_date", to_date("decision_date")) \
    .filter(col("days_to_decision").isNull() | (col("days_to_decision") >= 0))
finish(dedupe(df_clm, ["claim_id"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_pact_claims")
print("Wrote", "lh_silver.silver_va_pact_claims")

# COMMAND ----------

optimize_table("lh_silver.silver_va_pact_screenings", ["facility_id"])
optimize_table("lh_silver.silver_va_pact_claims", ["screening_id"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 67 in `notebooks/gold/`).
