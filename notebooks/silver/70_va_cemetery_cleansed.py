# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Cemetery Operations Cleansing
# MAGIC
# MAGIC Transforms the SYNTHETIC cemetery, interment, marker-order and grounds-audit Bronze tables into typed, deduplicated Silver tables with fiscal-period columns and timeliness flags.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate on each natural key (latest ingestion wins); parse dates
# MAGIC - Derive fiscal year / quarter (federal year starting October) and the interment month
# MAGIC - Recompute scheduling lead days from the dates and drop negative leads
# MAGIC - Flag markers set within 60 days; compute the overall grounds score
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_cemetery_cemeteries`, `silver_va_cemetery_interments`, `silver_va_cemetery_marker_orders`, `silver_va_cemetery_grounds_audits`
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
    concat,
    current_timestamp,
    date_trunc,
    datediff,
    floor,
    lit,
    lpad,
    month,
    round as spark_round,
    row_number,
    to_date,
    when,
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
MARKER_TARGET_DAYS = 60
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


def delta_writer(df):
    # Full overwrite keeps reruns idempotent (deduplicated above).
    return df.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true")


def with_fiscal(df, date_col):
    """Add fiscal_year ('FY25') and fiscal_quarter ('Q1'..'Q4'); the federal year starts in October."""
    m = month(col(date_col))
    fy = year(col(date_col)) + when(m >= 10, 1).otherwise(0)
    return df \
        .withColumn("fiscal_year", concat(lit("FY"), lpad((fy % 100).cast("string"), 2, "0"))) \
        .withColumn("fiscal_quarter", concat(lit("Q"), (floor(((m + 2) % 12) / 3) + 1).cast("string")))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cemeteries

# COMMAND ----------

df_cem = spark.table("lh_bronze.bronze_va_cemetery_cemeteries") \
    .filter(col("cemetery_id").isNotNull()) \
    .filter(col("plots_remaining") >= 0)
delta_writer(finish(dedupe(df_cem, ["cemetery_id"]))).saveAsTable("lh_silver.silver_va_cemetery_cemeteries")
print(f"Wrote {spark.table('lh_silver.silver_va_cemetery_cemeteries').count():,} cemeteries")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Interments

# COMMAND ----------

df_int = spark.table("lh_bronze.bronze_va_cemetery_interments") \
    .filter(col("interment_id").isNotNull() & col("cemetery_id").isNotNull()) \
    .withColumn("request_date", to_date("request_date")) \
    .withColumn("interment_date", to_date("interment_date")) \
    .withColumn("scheduling_lead_days", datediff(col("interment_date"), col("request_date"))) \
    .filter(col("scheduling_lead_days") >= 0) \
    .withColumn("interment_month", date_trunc("month", col("interment_date")).cast("date"))
df_int = with_fiscal(df_int, "interment_date")
delta_writer(finish(dedupe(df_int, ["interment_id"]))).saveAsTable("lh_silver.silver_va_cemetery_interments")
print(f"Wrote {spark.table('lh_silver.silver_va_cemetery_interments').count():,} interments")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Marker orders

# COMMAND ----------

df_mk = spark.table("lh_bronze.bronze_va_cemetery_marker_orders") \
    .filter(col("order_id").isNotNull() & col("cemetery_id").isNotNull()) \
    .withColumn("order_date", to_date("order_date")) \
    .withColumn("set_date", to_date("set_date")) \
    .withColumn("days_to_set", datediff(col("set_date"), col("order_date"))) \
    .withColumn("is_set", col("set_date").isNotNull().cast("int")) \
    .withColumn(
        "set_within_60",
        when(col("days_to_set").isNotNull() & (col("days_to_set") <= MARKER_TARGET_DAYS), 1).otherwise(0),
    )
df_mk = with_fiscal(df_mk, "order_date")
delta_writer(finish(dedupe(df_mk, ["order_id"]))).saveAsTable("lh_silver.silver_va_cemetery_marker_orders")
print(f"Wrote {spark.table('lh_silver.silver_va_cemetery_marker_orders').count():,} marker orders")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Grounds audits

# COMMAND ----------

df_au = spark.table("lh_bronze.bronze_va_cemetery_grounds_audits") \
    .filter(col("audit_id").isNotNull() & col("cemetery_id").isNotNull()) \
    .filter(col("height_alignment_score").between(0, 100) & col("cleanliness_score").between(0, 100)) \
    .withColumn("audit_date", to_date("audit_date")) \
    .withColumn(
        "overall_score",
        spark_round((col("height_alignment_score") + col("cleanliness_score")) / 2, 1),
    )
df_au = with_fiscal(df_au, "audit_date")
delta_writer(finish(dedupe(df_au, ["audit_id"]))).saveAsTable("lh_silver.silver_va_cemetery_grounds_audits")
print(f"Wrote {spark.table('lh_silver.silver_va_cemetery_grounds_audits').count():,} audits")

# COMMAND ----------

optimize_table("lh_silver.silver_va_cemetery_interments", ["cemetery_id"])
optimize_table("lh_silver.silver_va_cemetery_marker_orders", ["cemetery_id"])
optimize_table("lh_silver.silver_va_cemetery_grounds_audits", ["cemetery_id"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 70 in `notebooks/gold/`).
