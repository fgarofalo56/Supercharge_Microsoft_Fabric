# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Decision Reviews and Appeals KPIs
# MAGIC
# MAGIC Decision review volumes, days to decision, outcome rates and month-end pending inventory. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_appeals_decision_kpis` - lane x state x received month with decided counts, outcomes and total days
# MAGIC - `gold_va_appeals_inventory_kpis` - lane x month-end snapshot with pending count and average age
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

T_DEC = "lh_gold.gold_va_appeals_decision_kpis"
T_INV = "lh_gold.gold_va_appeals_inventory_kpis"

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
# MAGIC ## Decision KPIs (lane x state x month)

# COMMAND ----------

df_dec = spark.table("lh_silver.silver_va_appeals_decisions")
decided = col("status") == "Decided"
df_kpis = df_dec.groupBy("lane", "state", "received_month").agg(
    F.count("*").alias("appeals"),
    F.sum(F.when(decided, 1).otherwise(0)).alias("decided"),
    F.sum(F.when(col("outcome") == "Grant", 1).otherwise(0)).alias("granted"),
    F.sum(F.when(col("outcome") == "Deny", 1).otherwise(0)).alias("denied"),
    F.sum(F.when(col("outcome") == "Remand", 1).otherwise(0)).alias("remanded"),
    F.sum(F.when(decided, col("days_to_decision")).otherwise(0)).alias("total_days_to_decision"),
)
df_kpis = df_kpis \
    .withColumn("avg_days_to_decision", F.round(col("total_days_to_decision") / col("decided"), 1)) \
    .withColumn("grant_rate", F.round(col("granted") / col("decided"), 4)) \
    .withColumn("remand_rate", F.round(col("remanded") / col("decided"), 4))
target_table = T_DEC
write_gold(with_label(df_kpis), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Pending Inventory (lane x month-end)

# COMMAND ----------

df_inv = spark.table("lh_silver.silver_va_appeals_inventory") \
    .withColumn("total_pending_age_days", F.round(col("pending_count") * col("avg_age_days"), 1))
target_table = T_INV
write_gold(with_label(df_inv.select("snapshot_month", "lane", "pending_count", "avg_age_days", "total_pending_age_days")), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_DEC, ["lane"])
optimize_table(T_INV, ["lane"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT lane, SUM(appeals) AS appeals, SUM(decided) AS decided,
           ROUND(SUM(total_days_to_decision) / SUM(decided), 1) AS avg_days_to_decision
    FROM {T_DEC}
    GROUP BY lane ORDER BY avg_days_to_decision DESC
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the decision reviews and appeals report.

