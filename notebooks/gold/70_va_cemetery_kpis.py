# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Cemetery Operations KPIs
# MAGIC
# MAGIC Interments and scheduling lead time, marker timeliness against the 60-day target, grounds scorecards and remaining capacity. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_cemetery_interment_kpis` - interments by cemetery, month and type with lead-day totals
# MAGIC - `gold_va_cemetery_marker_timeliness` - marker orders and days to set by cemetery and fiscal quarter
# MAGIC - `gold_va_cemetery_grounds_scorecard` - one row per quarterly audit with height/alignment, cleanliness and overall scores
# MAGIC - `gold_va_cemetery_capacity` - plots remaining and years to closure per cemetery
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC - `docs/best-practices/data-modeling-star-schema.md`
# MAGIC
# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration

# COMMAND ----------

import os
from datetime import datetime

from pyspark.sql.functions import (
    avg,
    col,
    count,
    current_timestamp,
    lit,
    round as spark_round,
    sum as spark_sum,
    when,
)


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
print(f"Batch: {batch_id}")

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


def gold_frame(df):
    return df.withColumn("_gold_timestamp", current_timestamp()).withColumn("_batch_id", lit(batch_id))


def delta_writer(df):
    return df.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Interment KPIs

# COMMAND ----------

cem = spark.table("lh_silver.silver_va_cemetery_cemeteries") \
    .select("cemetery_id", "cemetery_name", "state")

df_int = spark.table("lh_silver.silver_va_cemetery_interments") \
    .groupBy("cemetery_id", "fiscal_year", "fiscal_quarter", "interment_month", "interment_type") \
    .agg(
        count("*").alias("interments"),
        spark_sum("scheduling_lead_days").alias("sum_lead_days"),
    ) \
    .join(cem, "cemetery_id", "left") \
    .withColumn("interments", col("interments").cast("int")) \
    .withColumn("sum_lead_days", col("sum_lead_days").cast("long")) \
    .withColumn("avg_lead_days", spark_round(col("sum_lead_days") / col("interments"), 2)) \
    .withColumn("data_label", lit("SYNTHETIC"))
delta_writer(gold_frame(df_int)).saveAsTable("lh_gold.gold_va_cemetery_interment_kpis")
print("Wrote gold_va_cemetery_interment_kpis")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Marker Timeliness (target: set within 60 days of order)

# COMMAND ----------

df_mk = spark.table("lh_silver.silver_va_cemetery_marker_orders") \
    .groupBy("cemetery_id", "fiscal_year", "fiscal_quarter") \
    .agg(
        count("*").alias("orders"),
        spark_sum("is_set").alias("orders_set"),
        spark_sum("set_within_60").alias("set_within_60"),
        spark_sum("days_to_set").alias("sum_days_to_set"),
    ) \
    .join(cem, "cemetery_id", "left") \
    .withColumn("orders", col("orders").cast("int")) \
    .withColumn("orders_set", col("orders_set").cast("int")) \
    .withColumn("set_within_60", col("set_within_60").cast("int")) \
    .withColumn("pending_orders", (col("orders") - col("orders_set")).cast("int")) \
    .withColumn("sum_days_to_set", col("sum_days_to_set").cast("long")) \
    .withColumn(
        "avg_days_to_set",
        when(col("orders_set") > 0, spark_round(col("sum_days_to_set") / col("orders_set"), 1)),
    ) \
    .withColumn("data_label", lit("SYNTHETIC"))
delta_writer(gold_frame(df_mk)).saveAsTable("lh_gold.gold_va_cemetery_marker_timeliness")
print("Wrote gold_va_cemetery_marker_timeliness")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Grounds Scorecard

# COMMAND ----------

df_gs = spark.table("lh_silver.silver_va_cemetery_grounds_audits") \
    .join(cem, "cemetery_id", "left") \
    .select(
        "cemetery_id",
        "cemetery_name",
        "state",
        "fiscal_year",
        "fiscal_quarter",
        "audit_date",
        "height_alignment_score",
        "cleanliness_score",
        "overall_score",
        when(col("overall_score") >= 90, "Excellent")
        .when(col("overall_score") >= 80, "Good")
        .otherwise("Needs attention").alias("score_band"),
    ) \
    .withColumn("data_label", lit("SYNTHETIC"))
delta_writer(gold_frame(df_gs)).saveAsTable("lh_gold.gold_va_cemetery_grounds_scorecard")
print("Wrote gold_va_cemetery_grounds_scorecard")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Capacity and Years to Closure

# COMMAND ----------

df_cap = spark.table("lh_silver.silver_va_cemetery_cemeteries") \
    .select(
        "cemetery_id",
        "cemetery_name",
        "state",
        "latitude",
        "longitude",
        "total_plots",
        "plots_remaining",
        "annual_interment_pace",
        "years_to_closure",
        when(col("years_to_closure") < 5, "Under 5 years")
        .when(col("years_to_closure") < 15, "5 to 15 years")
        .otherwise("15+ years").alias("closure_band"),
    ) \
    .withColumn("data_label", lit("SYNTHETIC"))
delta_writer(gold_frame(df_cap)).saveAsTable("lh_gold.gold_va_cemetery_capacity")
print("Wrote gold_va_cemetery_capacity")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table("lh_gold.gold_va_cemetery_interment_kpis", ["cemetery_id"])
optimize_table("lh_gold.gold_va_cemetery_marker_timeliness", ["cemetery_id"])
optimize_table("lh_gold.gold_va_cemetery_grounds_scorecard", ["cemetery_id"])
optimize_table("lh_gold.gold_va_cemetery_capacity", ["cemetery_id"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql("""
    SELECT interment_type, SUM(interments) AS interments,
           ROUND(SUM(sum_lead_days) / SUM(interments), 1) AS avg_lead_days
    FROM lh_gold.gold_va_cemetery_interment_kpis
    GROUP BY interment_type ORDER BY interments DESC
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the cemetery operations report and data agent.
