# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Power BI Usage & Adoption KPIs
# MAGIC
# MAGIC Daily active users, report views, top reports, capacity units by workspace and the weekly adoption trend. All data is synthetic.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_pbi_daily_active_users` - active users, events and report views per day
# MAGIC - `gold_pbi_report_views` - views and unique viewers per report (top reports)
# MAGIC - `gold_pbi_capacity_by_workspace` - CU seconds, throttling and load per workspace (from timepoints)
# MAGIC - `gold_pbi_weekly_adoption` - weekly active users trend with week-over-week change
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
    col,
    countDistinct,
    current_timestamp,
    date_trunc,
    lag,
    lit,
    when,
)
import pyspark.sql.functions as F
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

T_DAU = "lh_gold.gold_pbi_daily_active_users"
T_REPORTS = "lh_gold.gold_pbi_report_views"
T_CAP = "lh_gold.gold_pbi_capacity_by_workspace"
T_WEEKLY = "lh_gold.gold_pbi_weekly_adoption"

VIEW_ACTIVITIES = ["ViewReport", "ViewDashboard"]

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


def write_gold(df, target):
    df = df.withColumn("_gold_timestamp", current_timestamp()).withColumn("_batch_id", lit(batch_id))
    try:
        df.write.format("delta") \
            .mode("overwrite") \
            .option("overwriteSchema", "true") \
            .saveAsTable(target)
        print(f"Wrote {target}")
    except Exception as e:
        print(f"ERROR writing {target}: {e}")
        raise

# COMMAND ----------

# MAGIC %md
# MAGIC ## Read Silver Data

# COMMAND ----------

df_ev = spark.table("lh_silver.silver_pbi_activity_events").filter(col("is_success"))
df_tp = spark.table("lh_silver.silver_pbi_capacity_timepoints")
is_view = col("activity").isin(VIEW_ACTIVITIES)
print(f"Events: {df_ev.count():,}  timepoints: {df_tp.count():,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Daily Active Users

# COMMAND ----------

df_dau = df_ev.groupBy("activity_date").agg(
    countDistinct("user_id").alias("active_users"),
    F.count("*").alias("events"),
    F.sum(when(is_view, 1).otherwise(0)).alias("report_views"),
)
write_gold(df_dau, T_DAU)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Top Reports (views)

# COMMAND ----------

df_reports = df_ev.filter(col("activity") == "ViewReport").groupBy("report_name", "workspace_name").agg(
    F.count("*").alias("views"),
    countDistinct("user_id").alias("unique_viewers"),
    F.max("activity_date").alias("last_viewed_date"),
)
write_gold(df_reports, T_REPORTS)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Capacity Units by Workspace (timepoints)

# COMMAND ----------

df_cap = df_tp.groupBy("workspace_name").agg(
    F.round(F.sum("total_cu_seconds"), 1).alias("total_cu_seconds"),
    F.round(F.sum("throttling_seconds"), 1).alias("throttling_seconds"),
    F.round(F.avg("pct_of_base_capacity"), 2).alias("avg_pct_of_base_capacity"),
    F.count("*").alias("operations"),
    countDistinct("user_id").alias("distinct_users"),
)
write_gold(df_cap, T_CAP)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Weekly Adoption Trend

# COMMAND ----------

df_week = df_ev.withColumn("week_start", date_trunc("week", col("event_time")).cast("date")) \
    .groupBy("week_start").agg(
        countDistinct("user_id").alias("weekly_active_users"),
        F.sum(when(is_view, 1).otherwise(0)).alias("report_views"),
    )

w = Window.orderBy("week_start")
df_week = df_week \
    .withColumn("prev_wau", lag("weekly_active_users").over(w)) \
    .withColumn("wau_change_pct",
        when(col("prev_wau") > 0,
             F.round((col("weekly_active_users") - col("prev_wau")) / col("prev_wau") * 100, 2))) \
    .drop("prev_wau")
write_gold(df_week, T_WEEKLY)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_DAU, ["activity_date"])
optimize_table(T_REPORTS, ["report_name"])
optimize_table(T_CAP, ["workspace_name"])
optimize_table(T_WEEKLY, ["week_start"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"SELECT report_name, views, unique_viewers FROM {T_REPORTS} ORDER BY views DESC LIMIT 5").show(truncate=False)
spark.sql(f"SELECT * FROM {T_WEEKLY} ORDER BY week_start DESC LIMIT 5").show()

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the Power BI Usage & Adoption report.
