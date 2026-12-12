# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Pension and Survivor Benefits KPIs
# MAGIC
# MAGIC Claim volumes and processing days, beneficiaries and monthly payments. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_pension_claim_kpis` - benefit type x beneficiary type x state x received month with decisions and days
# MAGIC - `gold_va_pension_payment_kpis` - payment month x benefit type x beneficiary type with beneficiaries and total paid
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

T_CLM = "lh_gold.gold_va_pension_claim_kpis"
T_PAY = "lh_gold.gold_va_pension_payment_kpis"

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
# MAGIC ## Claim KPIs

# COMMAND ----------

df_clm = spark.table("lh_silver.silver_va_pension_claims")
granted = col("decision") == "Granted"
df_k = df_clm.groupBy("benefit_type", "beneficiary_type", "state", "received_month").agg(
    F.count("*").alias("claims"),
    F.sum(F.when(col("decision") != "Pending", 1).otherwise(0)).alias("decided"),
    F.sum(F.when(granted, 1).otherwise(0)).alias("granted"),
    F.sum(F.when(col("decision") == "Denied", 1).otherwise(0)).alias("denied"),
    F.sum(F.coalesce(col("days_to_decision"), lit(0.0))).alias("total_days_to_decision"),
    F.round(F.sum(F.coalesce(col("monthly_amount"), lit(0.0))), 2).alias("total_granted_monthly_amount"),
)
df_k = df_k \
    .withColumn("avg_days_to_decision", F.round(col("total_days_to_decision") / col("decided"), 1)) \
    .withColumn("grant_rate", F.round(col("granted") / col("decided"), 4))
target_table = T_CLM
write_gold(with_label(df_k), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Payment KPIs

# COMMAND ----------

df_pay = spark.table("lh_silver.silver_va_pension_payments") \
    .withColumn("avg_payment", F.round(col("total_paid") / col("beneficiaries"), 2))
target_table = T_PAY
write_gold(with_label(df_pay), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_CLM, ["benefit_type"])
optimize_table(T_PAY, ["benefit_type"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT benefit_type, SUM(claims) AS claims, SUM(granted) AS granted,
           ROUND(SUM(total_days_to_decision) / SUM(decided), 1) AS avg_days_to_decision
    FROM {T_CLM}
    GROUP BY benefit_type ORDER BY avg_days_to_decision DESC
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the pension and survivor benefits report.

