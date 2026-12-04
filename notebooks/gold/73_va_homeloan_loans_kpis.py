# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Home Loan Guaranty KPIs
# MAGIC
# MAGIC Loan guaranty volume, funding fees, appraisal timeliness and default outcomes. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_homeloan_volume_kpis` - state x guaranty month x loan purpose with amounts, fees and appraisal counters
# MAGIC - `gold_va_homeloan_default_kpis` - state x default month x outcome with foreclosure-avoidance counters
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

from pyspark.sql import functions as F
from pyspark.sql.functions import (
    col,
    current_timestamp,
    lit,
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

T_VOL = "lh_gold.gold_va_homeloan_volume_kpis"
T_DEF = "lh_gold.gold_va_homeloan_default_kpis"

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

def write_gold(df, target_table):
    df = df.withColumn("_gold_timestamp", current_timestamp()).withColumn("_batch_id", lit(batch_id))
    try:
        df.write.format("delta") \
            .mode("overwrite") \
            .option("overwriteSchema", "true") \
            .saveAsTable(target_table)
        print(f"Wrote {target_table}")
    except Exception as e:
        print(f"ERROR writing {target_table}: {e}")
        raise

def with_label(df):
    return df.withColumn("data_label", lit("SYNTHETIC"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Volume KPIs (state x month x purpose)

# COMMAND ----------

df_loans = spark.table("lh_silver.silver_va_homeloan_loans")
df_vol = df_loans.groupBy("state", "guaranty_month", "loan_purpose").agg(
    F.count("*").alias("loans"),
    F.round(F.sum("loan_amount"), 2).alias("total_loan_amount"),
    F.round(F.sum("funding_fee"), 2).alias("total_funding_fee"),
    F.sum(F.when(col("fee_exempt"), 1).otherwise(0)).alias("fee_exempt_loans"),
    F.sum("appraisal_days").alias("total_appraisal_days"),
    F.sum(F.when(col("appraisal_within_10"), 1).otherwise(0)).alias("appraisal_within_10_count"),
)
df_vol = df_vol \
    .withColumn("avg_loan_amount", F.round(col("total_loan_amount") / col("loans"), 2)) \
    .withColumn("avg_appraisal_days", F.round(col("total_appraisal_days") / col("loans"), 2)) \
    .withColumn("pct_appraisal_within_10", F.round(col("appraisal_within_10_count") / col("loans"), 4))
target_table = T_VOL
write_gold(with_label(df_vol), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Default Outcomes (state x month x outcome)

# COMMAND ----------

df_def = spark.table("lh_silver.silver_va_homeloan_defaults")
df_dk = df_def.groupBy("state", "default_month", "outcome").agg(
    F.count("*").alias("defaults"),
    F.sum(F.when(col("foreclosure_avoided"), 1).otherwise(0)).alias("foreclosures_avoided"),
    F.sum("days_to_resolution").alias("total_days_to_resolution"),
)
df_dk = df_dk \
    .withColumn("avg_days_to_resolution", F.round(col("total_days_to_resolution") / col("defaults"), 1)) \
    .withColumn("avoidance_rate", F.round(col("foreclosures_avoided") / col("defaults"), 4))
target_table = T_DEF
write_gold(with_label(df_dk), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_VOL, ["state"])
optimize_table(T_DEF, ["outcome"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT outcome, SUM(defaults) AS defaults,
           ROUND(SUM(total_days_to_resolution) / SUM(defaults), 1) AS avg_days_to_resolution
    FROM {T_DEF}
    GROUP BY outcome ORDER BY defaults DESC
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the home loan guaranty report.

