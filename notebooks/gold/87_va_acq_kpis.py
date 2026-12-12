# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Acquisition and Supply Chain KPIs
# MAGIC
# MAGIC Spend, on-time delivery, vendor performance and supply risk for synthetic purchase orders. EVERY metric is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_acq_spend_kpis` - orders, spend and on-time delivery by month, category and contract vehicle
# MAGIC - `gold_va_acq_vendor_scorecard` - one row per vendor with spend, on-time rate and spend share
# MAGIC - `gold_va_acq_state_supply` - orders, spend, late and open orders by state, fiscal year and category
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC - `docs/best-practices/data-modeling-star-schema.md`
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
    lit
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

T_SPEND = "lh_gold.gold_va_acq_spend_kpis"
T_VENDOR = "lh_gold.gold_va_acq_vendor_scorecard"
T_STATE = "lh_gold.gold_va_acq_state_supply"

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
# MAGIC ## Spend and Delivery KPIs by Month
# MAGIC
# MAGIC Cancelled orders are excluded. On-time orders are delivered orders that were not late; open orders have no delivery yet.
# COMMAND ----------

ven = spark.table("lh_silver.silver_va_acq_vendors")
ordr = spark.table("lh_silver.silver_va_acq_orders").filter(col("order_status") != "Cancelled")
delivered = col("order_status") == "Delivered"
late = col("is_late") == 1

df_spend = ordr.groupBy(col("order_month").alias("month_start"), "fiscal_year", "category", "contract_vehicle").agg(
    F.count("*").cast("int").alias("orders"),
    F.round(F.sum("order_amount"), 2).alias("spend"),
    F.sum(F.when(delivered, 1).otherwise(0)).cast("int").alias("delivered_orders"),
    F.sum(F.when(late, 1).otherwise(0)).cast("int").alias("late_orders"),
    F.sum(F.when(col("order_status") == "Open", 1).otherwise(0)).cast("int").alias("open_orders"),
    F.sum(F.when(late, col("delay_days")).otherwise(0)).cast("int").alias("total_delay_days"),
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_spend, T_SPEND)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Vendor Scorecard
# MAGIC
# MAGIC One row per vendor. `spend_share_pct` is the vendor's share of all spend and `spend_rank` ranks vendors by spend (1 = largest).
# COMMAND ----------

df_vendor = ordr.groupBy("vendor_id").agg(
    F.count("*").cast("int").alias("orders"),
    F.round(F.sum("order_amount"), 2).alias("spend"),
    F.sum(F.when(delivered, 1).otherwise(0)).cast("int").alias("delivered_orders"),
    F.sum(F.when(late, 1).otherwise(0)).cast("int").alias("late_orders"),
    F.round(F.avg(F.when(late, col("delay_days"))), 1).alias("avg_delay_days"),
).join(
    ven.select("vendor_id", "vendor_name", "primary_category", "is_small_business", "state"), "vendor_id"
).withColumn(
    "on_time_pct",
    F.round((col("delivered_orders") - col("late_orders")) * 100.0 / F.greatest(col("delivered_orders"), F.lit(1)), 2),
).withColumn(
    "spend_share_pct", F.round(col("spend") * 100.0 / F.sum("spend").over(Window.partitionBy()), 3)
).withColumn(
    "spend_rank", F.rank().over(Window.orderBy(col("spend").desc()))
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_vendor, T_VENDOR)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Supply by State
# MAGIC
# MAGIC Where orders, spend, late orders and open orders land by facility state.
# COMMAND ----------

df_state = ordr.groupBy("state", "fiscal_year", "category").agg(
    F.count("*").cast("int").alias("orders"),
    F.round(F.sum("order_amount"), 2).alias("spend"),
    F.sum(F.when(delivered, 1).otherwise(0)).cast("int").alias("delivered_orders"),
    F.sum(F.when(late, 1).otherwise(0)).cast("int").alias("late_orders"),
    F.sum(F.when(col("order_status") == "Open", 1).otherwise(0)).cast("int").alias("open_orders"),
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_state, T_STATE)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake
# COMMAND ----------

optimize_table(T_SPEND, ['category'])
optimize_table(T_VENDOR, ['vendor_id'])
optimize_table(T_STATE, ['state'])
print("Gold tables optimized")

GOLD_TABLES = ['lh_gold.gold_va_acq_spend_kpis', 'lh_gold.gold_va_acq_vendor_scorecard', 'lh_gold.gold_va_acq_state_supply']
for target in GOLD_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary
# COMMAND ----------

spark.sql(f"""
    SELECT vendor_name, primary_category, orders, spend, on_time_pct, spend_rank, data_label
    FROM {T_VENDOR}
    ORDER BY on_time_pct LIMIT 10
""").show(truncate=False)
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the Acquisition and Supply Chain report.
