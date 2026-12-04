# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Budget Execution KPIs
# MAGIC
# MAGIC Enacted budget vs obligations vs outlays by appropriation account and fiscal quarter, obligations by object class, and the largest awards. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_budget_execution_kpis` - account x fiscal quarter: quarterly share of enacted budget, obligated, outlayed, cumulative figures and % obligated
# MAGIC - `gold_va_budget_object_class` - account x fiscal year x object class: obligated and outlayed
# MAGIC - `gold_va_budget_top_awards` - the 25 largest awards per fiscal year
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
    current_timestamp,
    lit,
    round as spark_round,
    row_number,
    sum as spark_sum,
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
TOP_AWARDS_PER_YEAR = 25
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
# MAGIC ## Budget Execution KPIs (account x fiscal quarter)
# MAGIC
# MAGIC `enacted_budget` is the quarter's straight-lined share (annual / 4) so it sums to the annual enacted budget over a fiscal year; `fy_enacted_budget` is the full-year figure used for cumulative `% obligated`.

# COMMAND ----------

tx = spark.table("lh_silver.silver_va_budget_transactions")
ap = spark.table("lh_silver.silver_va_budget_appropriations") \
    .select("account_id", "administration", "fiscal_year", col("enacted_budget").alias("fy_enacted_budget"))

per_q = tx.groupBy("account_id", "account_title", "fiscal_year", "fiscal_quarter").agg(
    spark_sum("obligations").alias("obligated"),
    spark_sum("outlays").alias("outlayed"),
)
w_cum = Window.partitionBy("account_id", "fiscal_year").orderBy("fiscal_quarter") \
    .rowsBetween(Window.unboundedPreceding, Window.currentRow)
df_kpi = per_q.join(ap, ["account_id", "fiscal_year"], "left") \
    .withColumn("enacted_budget", spark_round(col("fy_enacted_budget") / 4, 2)) \
    .withColumn("obligated", spark_round(col("obligated"), 2)) \
    .withColumn("outlayed", spark_round(col("outlayed"), 2)) \
    .withColumn("cum_obligated", spark_round(spark_sum("obligated").over(w_cum), 2)) \
    .withColumn("cum_outlayed", spark_round(spark_sum("outlayed").over(w_cum), 2)) \
    .withColumn("pct_obligated", spark_round(col("cum_obligated") / col("fy_enacted_budget"), 4)) \
    .withColumn("pct_outlayed", spark_round(col("cum_outlayed") / col("fy_enacted_budget"), 4)) \
    .withColumn("data_label", lit("SYNTHETIC")) \
    .select(
        "account_id", "account_title", "administration", "fiscal_year", "fiscal_quarter",
        "fy_enacted_budget", "enacted_budget", "obligated", "outlayed",
        "cum_obligated", "cum_outlayed", "pct_obligated", "pct_outlayed", "data_label",
    )
delta_writer(gold_frame(df_kpi)).saveAsTable("lh_gold.gold_va_budget_execution_kpis")
print("Wrote gold_va_budget_execution_kpis")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Obligations by Object Class

# COMMAND ----------

df_oc = tx.groupBy("account_id", "account_title", "fiscal_year", "object_class_code", "object_class_name").agg(
    spark_round(spark_sum("obligations"), 2).alias("obligated"),
    spark_round(spark_sum("outlays"), 2).alias("outlayed"),
).withColumn("data_label", lit("SYNTHETIC"))
delta_writer(gold_frame(df_oc)).saveAsTable("lh_gold.gold_va_budget_object_class")
print("Wrote gold_va_budget_object_class")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Top Awards per Fiscal Year

# COMMAND ----------

w_rank = Window.partitionBy("fiscal_year").orderBy(col("obligated_amount").desc(), col("award_id"))
df_top = spark.table("lh_silver.silver_va_budget_awards") \
    .withColumn("award_rank", row_number().over(w_rank)) \
    .filter(col("award_rank") <= TOP_AWARDS_PER_YEAR) \
    .select(
        "fiscal_year", "award_rank", "award_id", "award_type", "recipient_name", "recipient_state",
        "account_id", "account_title", "object_class_code", "award_description", "action_date",
        "obligated_amount",
    ) \
    .withColumn("data_label", lit("SYNTHETIC"))
delta_writer(gold_frame(df_top)).saveAsTable("lh_gold.gold_va_budget_top_awards")
print("Wrote gold_va_budget_top_awards")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table("lh_gold.gold_va_budget_execution_kpis", ["account_id"])
optimize_table("lh_gold.gold_va_budget_object_class", ["account_id"])
optimize_table("lh_gold.gold_va_budget_top_awards", ["account_id"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql("""
    SELECT account_title, fiscal_year, SUM(enacted_budget) AS enacted, SUM(obligated) AS obligated,
           ROUND(SUM(obligated) / SUM(enacted_budget), 3) AS pct_obligated
    FROM lh_gold.gold_va_budget_execution_kpis
    GROUP BY account_title, fiscal_year ORDER BY pct_obligated ASC
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the budget execution report and data agent.
