# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Gravesite Locator KPIs
# MAGIC
# MAGIC Locator searches by channel and state, found rate and cemetery demand. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_gravesite_search_kpis` - channel x state x search month with searches, found searches and results
# MAGIC - `gold_va_gravesite_cemetery_demand` - one row per cemetery with gravesites, searches and found rate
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

T_SRCH = "lh_gold.gold_va_gravesite_search_kpis"
T_CEM = "lh_gold.gold_va_gravesite_cemetery_demand"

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
# MAGIC ## Search KPIs (channel x state x month)

# COMMAND ----------

df_src = spark.table("lh_silver.silver_va_gravesite_searches")
df_s = df_src.groupBy("channel", "state", "search_month").agg(
    F.count("*").alias("searches"),
    F.sum(F.when(col("found"), 1).otherwise(0)).alias("found_searches"),
    F.sum("results_count").alias("total_results"),
)
df_s = df_s.withColumn("found_rate", F.round(col("found_searches") / col("searches"), 4))
target_table = T_SRCH
write_gold(with_label(df_s), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Cemetery Demand (one row per cemetery)

# COMMAND ----------

df_rec = spark.table("lh_silver.silver_va_gravesite_records")
df_gr = df_rec.groupBy("cemetery_id", "cemetery_name", "state").agg(F.count("*").alias("gravesites"))
df_cs = df_src.groupBy("cemetery_id").agg(
    F.count("*").alias("searches"),
    F.sum(F.when(col("found"), 1).otherwise(0)).alias("found_searches"),
)
df_c = df_gr.join(df_cs, "cemetery_id", "left") \
    .fillna({"searches": 0, "found_searches": 0}) \
    .withColumn("found_rate", F.round(col("found_searches") / col("searches"), 4)) \
    .withColumn("searches_per_100_gravesites", F.round(col("searches") * 100.0 / col("gravesites"), 2))
target_table = T_CEM
write_gold(with_label(df_c), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_SRCH, ["channel"])
optimize_table(T_CEM, ["cemetery_id"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT channel, SUM(searches) AS searches,
           ROUND(SUM(found_searches) * 1.0 / SUM(searches), 4) AS found_rate
    FROM {T_SRCH}
    GROUP BY channel ORDER BY found_rate DESC
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the gravesite locator report.

