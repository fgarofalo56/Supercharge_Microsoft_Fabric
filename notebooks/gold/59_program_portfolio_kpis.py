# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Program Portfolio KPIs
# MAGIC
# MAGIC Program-level spend vs budget, daily spend by provider, Fabric capacity units by workspace, and an all-programs summary. All data is synthetic.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_program_spend_vs_budget` - total spend vs total budget per program, with `is_over_budget`
# MAGIC - `gold_program_daily_spend` - daily cloud spend by provider (and program)
# MAGIC - `gold_program_fabric_cu` - Fabric CU seconds by workspace
# MAGIC - `gold_program_summary` - one row per program: usage, spend, budget, status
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
    coalesce,
    countDistinct,
    current_timestamp,
    lit,
    when,
)
import pyspark.sql.functions as F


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

T_SPEND_BUDGET = "lh_gold.gold_program_spend_vs_budget"
T_DAILY = "lh_gold.gold_program_daily_spend"
T_CU = "lh_gold.gold_program_fabric_cu"
T_SUMMARY = "lh_gold.gold_program_summary"

WATCH_THRESHOLD_PCT = 90.0  # "Watch" status when spend >= 90% of budget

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

df_intake = spark.table("lh_silver.silver_program_intake")
df_cost = spark.table("lh_silver.silver_program_cloud_cost")
df_fab = spark.table("lh_silver.silver_program_fabric_usage")
df_bud = spark.table("lh_silver.silver_program_budget")
print(f"Programs: {df_intake.count():,}  cost rows: {df_cost.count():,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Spend vs Budget (per program)

# COMMAND ----------

spend = df_cost.groupBy("program_id").agg(F.round(F.sum("cost_usd"), 2).alias("total_spend_usd"))
budget = df_bud.groupBy("program_id").agg(F.round(F.sum("budget_usd"), 2).alias("total_budget_usd"))

df_sb = df_intake.select(
        "program_id", col("name").alias("program_name"), "stage", "primary_cloud"
    ) \
    .join(spend, "program_id", "left") \
    .join(budget, "program_id", "left") \
    .withColumn("total_spend_usd", coalesce(col("total_spend_usd"), lit(0.0))) \
    .withColumn("total_budget_usd", coalesce(col("total_budget_usd"), lit(0.0))) \
    .withColumn("variance_usd", F.round(col("total_budget_usd") - col("total_spend_usd"), 2)) \
    .withColumn("pct_of_budget",
        when(col("total_budget_usd") > 0,
             F.round(col("total_spend_usd") / col("total_budget_usd") * 100, 2)).otherwise(lit(None))) \
    .withColumn("is_over_budget",
        when(col("total_spend_usd") > col("total_budget_usd"), lit(1)).otherwise(lit(0)))

write_gold(df_sb, T_SPEND_BUDGET)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Daily Spend by Provider

# COMMAND ----------

df_daily = df_cost.groupBy("usage_date", "provider", "program_id").agg(
    F.round(F.sum("cost_usd"), 2).alias("cost_usd")
)
write_gold(df_daily, T_DAILY)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Fabric Capacity Units by Workspace

# COMMAND ----------

df_cu = df_fab.groupBy("workspace_id", "workspace_name", "program_id", "capacity_name").agg(
    F.round(F.sum("cu_seconds"), 0).alias("cu_seconds"),
    F.round(F.sum("cu_seconds") / 3600.0, 2).alias("cu_hours"),
    countDistinct("usage_date").alias("days_active"),
)
write_gold(df_cu, T_CU)

# COMMAND ----------

# MAGIC %md
# MAGIC ## All-Programs Summary

# COMMAND ----------

cu_by_program = df_fab.groupBy("program_id").agg(
    F.round(F.sum("cu_seconds"), 0).alias("fabric_cu_seconds"),
    countDistinct("workspace_id").alias("fabric_workspaces"),
)

df_summary = spark.table(T_SPEND_BUDGET) \
    .join(df_intake.select("program_id", "sponsor_role", "start_date"), "program_id", "left") \
    .join(cu_by_program, "program_id", "left") \
    .withColumn("fabric_cu_seconds", coalesce(col("fabric_cu_seconds"), lit(0.0))) \
    .withColumn("fabric_workspaces", coalesce(col("fabric_workspaces"), lit(0))) \
    .withColumn("status",
        when(col("is_over_budget") == 1, lit("Over Budget"))
        .when(col("pct_of_budget") >= WATCH_THRESHOLD_PCT, lit("Watch"))
        .otherwise(lit("On Track"))) \
    .select(
        "program_id", "program_name", "sponsor_role", "stage", "primary_cloud", "start_date",
        "total_spend_usd", "total_budget_usd", "variance_usd", "pct_of_budget",
        "is_over_budget", "fabric_cu_seconds", "fabric_workspaces", "status",
    )
write_gold(df_summary, T_SUMMARY)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_SPEND_BUDGET, ["program_id"])
optimize_table(T_DAILY, ["program_id"])
optimize_table(T_CU, ["program_id"])
optimize_table(T_SUMMARY, ["program_id"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

print("=== Programs over budget ===")
spark.sql(f"""
    SELECT program_name, total_spend_usd, total_budget_usd, pct_of_budget
    FROM {T_SPEND_BUDGET} WHERE is_over_budget = 1 ORDER BY pct_of_budget DESC
""").show(truncate=False)

spark.sql(f"SELECT status, COUNT(*) AS programs FROM {T_SUMMARY} GROUP BY status").show()

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the Program Command Center report.
