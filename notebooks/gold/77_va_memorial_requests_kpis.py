# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Memorial Benefits KPIs
# MAGIC
# MAGIC Memorial request volumes, outcomes and timeliness against targets. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_memorial_request_kpis` - request type x state x request month with outcomes and allowance totals
# MAGIC - `gold_va_memorial_timeliness` - request type x month with target days, within-target counts and average days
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

T_REQ = "lh_gold.gold_va_memorial_request_kpis"
T_TIME = "lh_gold.gold_va_memorial_timeliness"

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
# MAGIC ## Request KPIs (type x state x month)

# COMMAND ----------

df_req = spark.table("lh_silver.silver_va_memorial_requests")
df_k = df_req.groupBy("request_type", "state", "request_month").agg(
    F.count("*").alias("requests"),
    F.sum(F.when(col("outcome") != "Pending", 1).otherwise(0)).alias("decided"),
    F.sum(F.when(col("outcome") == "Approved", 1).otherwise(0)).alias("approved"),
    F.sum(F.when(col("outcome") == "Denied", 1).otherwise(0)).alias("denied"),
    F.round(F.sum(F.coalesce(col("allowance_amount"), lit(0.0))), 2).alias("total_allowance_amount"),
)
df_k = df_k.withColumn("approval_rate", F.round(col("approved") / col("decided"), 4))
target_table = T_REQ
write_gold(with_label(df_k), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Timeliness (type x month)

# COMMAND ----------

df_tg = spark.table("lh_silver.silver_va_memorial_targets").select("request_type", "target_days")
df_done = df_req.filter(col("outcome") != "Pending")
df_t = df_done.groupBy("request_type", "request_month").agg(
    F.count("*").alias("decided"),
    F.sum(F.when(col("within_target"), 1).otherwise(0)).alias("within_target_count"),
    F.sum("days_to_complete").alias("total_days_to_complete"),
)
df_t = df_t.join(df_tg, "request_type", "inner") \
    .withColumn("avg_days_to_complete", F.round(col("total_days_to_complete") / col("decided"), 1)) \
    .withColumn("pct_within_target", F.round(col("within_target_count") / col("decided"), 4))
target_table = T_TIME
write_gold(with_label(df_t), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_REQ, ["request_type"])
optimize_table(T_TIME, ["request_type"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT request_type, SUM(decided) AS decided,
           ROUND(SUM(within_target_count) * 1.0 / SUM(decided), 4) AS pct_within_target
    FROM {T_TIME}
    GROUP BY request_type ORDER BY pct_within_target
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the memorial benefits report.

