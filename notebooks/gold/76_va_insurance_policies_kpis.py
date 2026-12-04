# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Life Insurance KPIs
# MAGIC
# MAGIC Policies in force, coverage, premiums and claims paid. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_insurance_policy_kpis` - product x state x issue year with policies, in-force counts, coverage and premium
# MAGIC - `gold_va_insurance_claim_kpis` - product x claim month with claims, claims paid, amount paid and days to pay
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

T_POL = "lh_gold.gold_va_insurance_policy_kpis"
T_CLM = "lh_gold.gold_va_insurance_claim_kpis"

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
# MAGIC ## Policy KPIs (product x state x issue year)

# COMMAND ----------

df_pol = spark.table("lh_silver.silver_va_insurance_policies")
df_p = df_pol.groupBy("product", "state", "issue_year").agg(
    F.count("*").alias("policies"),
    F.sum(F.when(col("is_in_force"), 1).otherwise(0)).alias("policies_in_force"),
    F.sum("coverage_amount").alias("total_coverage"),
    F.sum(F.when(col("is_in_force"), col("coverage_amount")).otherwise(0)).alias("coverage_in_force"),
    F.round(F.sum("monthly_premium"), 2).alias("total_monthly_premium"),
)
df_p = df_p.withColumn("avg_coverage", F.round(col("total_coverage") / col("policies"), 0))
target_table = T_POL
write_gold(with_label(df_p), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Claim KPIs (product x month)

# COMMAND ----------

df_clm = spark.table("lh_silver.silver_va_insurance_claims")
paid = col("claim_status") == "Paid"
df_c = df_clm.groupBy("product", "claim_month").agg(
    F.count("*").alias("claims"),
    F.sum(F.when(paid, 1).otherwise(0)).alias("claims_paid"),
    F.sum(F.when(col("claim_status") == "Pending", 1).otherwise(0)).alias("claims_pending"),
    F.round(F.sum(F.when(paid, col("amount_paid")).otherwise(0)), 2).alias("total_amount_paid"),
    F.sum(F.when(paid, col("days_to_pay")).otherwise(0)).alias("total_days_to_pay"),
)
df_c = df_c.withColumn("avg_days_to_pay", F.round(col("total_days_to_pay") / col("claims_paid"), 1))
target_table = T_CLM
write_gold(with_label(df_c), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_POL, ["product"])
optimize_table(T_CLM, ["product"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT product, SUM(policies) AS policies, SUM(policies_in_force) AS in_force,
           SUM(coverage_in_force) AS coverage_in_force
    FROM {T_POL}
    GROUP BY product ORDER BY coverage_in_force DESC
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the life insurance report.

