# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Readiness and Employment KPIs
# MAGIC
# MAGIC Entitlement and rehabilitation outcomes and counselor caseload. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_vre_outcome_kpis` - track x state x application month with entitlement and rehabilitation counters
# MAGIC - `gold_va_vre_caseload` - one row per counselor with open cases, outcomes and an over-target flag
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

T_OUT = "lh_gold.gold_va_vre_outcome_kpis"
T_CASE = "lh_gold.gold_va_vre_caseload"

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
# MAGIC ## Outcome KPIs (track x state x month)

# COMMAND ----------

df_app = spark.table("lh_silver.silver_va_vre_applicants")
status = col("case_status")
df_out = df_app.groupBy("track", "state", "application_month").agg(
    F.count("*").alias("applicants"),
    F.sum(F.when(status != "Pending Decision", 1).otherwise(0)).alias("decided"),
    F.sum(F.when(~status.isin("Pending Decision", "Not Entitled"), 1).otherwise(0)).alias("entitled"),
    F.sum(F.when(status == "Plan Active", 1).otherwise(0)).alias("plans_active"),
    F.sum(F.when(status == "Rehabilitated", 1).otherwise(0)).alias("rehabilitated"),
    F.sum(F.when(status == "Discontinued", 1).otherwise(0)).alias("discontinued"),
    F.sum(F.when(col("employed"), 1).otherwise(0)).alias("employed"),
    F.sum(F.coalesce(col("days_to_decision"), lit(0.0))).alias("total_days_to_decision"),
)
df_out = df_out \
    .withColumn("entitlement_rate", F.round(col("entitled") / col("decided"), 4)) \
    .withColumn("avg_days_to_decision", F.round(col("total_days_to_decision") / col("decided"), 1))
target_table = T_OUT
write_gold(with_label(df_out), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Counselor Caseload (one row per counselor)

# COMMAND ----------

df_cns = spark.table("lh_silver.silver_va_vre_counselors").select("counselor_id", "state", "target_caseload")
df_case = df_app.groupBy("counselor_id").agg(
    F.count("*").alias("applicants"),
    F.sum(F.when(col("case_status").isin("Plan Active", "Pending Decision"), 1).otherwise(0)).alias("open_cases"),
    F.sum(F.when(col("case_status") == "Rehabilitated", 1).otherwise(0)).alias("rehabilitated"),
    F.sum(F.when(col("employed"), 1).otherwise(0)).alias("employed"),
)
df_case = df_cns.join(df_case, "counselor_id", "inner") \
    .withColumn("over_target", col("open_cases") > col("target_caseload"))
target_table = T_CASE
write_gold(with_label(df_case), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_OUT, ["track"])
optimize_table(T_CASE, ["counselor_id"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT track, SUM(applicants) AS applicants, SUM(rehabilitated) AS rehabilitated, SUM(employed) AS employed
    FROM {T_OUT}
    GROUP BY track ORDER BY applicants DESC
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the readiness and employment report.

