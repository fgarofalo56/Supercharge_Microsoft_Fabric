# Databricks notebook source

# MAGIC %md
# MAGIC # Gold Layer: Long-Term Care KPIs
# MAGIC
# MAGIC Community living center occupancy and quality, and home-based primary care enrolment. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_ltc_clc_kpis` - Community living center x month census, occupancy and quality stars
# MAGIC - `gold_va_ltc_hbpc_kpis` - Facility x month home-based primary care capacity, enrolment and visits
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

T_CLC_KPIS = "lh_gold.gold_va_ltc_clc_kpis"
T_HBPC_KPIS = "lh_gold.gold_va_ltc_hbpc_kpis"

print(f"Batch: {batch_id}")


# COMMAND ----------

# MAGIC %md
# MAGIC Declared gold column lists (used by the unit tests).

# COMMAND ----------

GOLD_COLUMNS = {
    "gold_va_ltc_clc_kpis": [
        "facility_id",
        "month",
        "facility_name",
        "network_id",
        "state",
        "facility_months",
        "bed_capacity",
        "adc_total",
        "admissions",
        "discharges",
        "star_total",
        "occupancy_rate",
        "avg_quality_star",
        "data_label",
    ],
    "gold_va_ltc_hbpc_kpis": [
        "facility_id",
        "month",
        "facility_name",
        "network_id",
        "state",
        "hbpc_capacity",
        "hbpc_enrolled",
        "hbpc_visits",
        "hbpc_utilization",
        "visits_per_enrolled",
        "data_label",
    ],
}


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


# COMMAND ----------

# MAGIC %md
# MAGIC ## Silver Inputs

# COMMAND ----------

df_dim = spark.table("lh_silver.silver_va_ltc_facilities").select(
    "facility_id", "facility_name", "network_id", "state"
)
df_clc_census = spark.table("lh_silver.silver_va_ltc_clc_census")
df_hbpc = spark.table("lh_silver.silver_va_ltc_hbpc")


# COMMAND ----------

# MAGIC %md
# MAGIC ## CLC KPIs (facility x month)

# COMMAND ----------

df_clc_kpis = df_clc_census.groupBy("facility_id", "month").agg(
    F.count("*").alias("facility_months"),
    F.sum("bed_capacity").alias("bed_capacity"),
    F.sum("avg_daily_census").alias("adc_total"),
    F.sum("admissions").alias("admissions"),
    F.sum("discharges").alias("discharges"),
    F.sum("quality_star").alias("star_total"),
)
df_clc_kpis = df_clc_kpis.join(df_dim, "facility_id", "inner")
df_clc_kpis = df_clc_kpis.withColumn("occupancy_rate", F.round(col("adc_total") / col("bed_capacity"), 4))
df_clc_kpis = df_clc_kpis.withColumn("avg_quality_star", F.round(col("star_total") / col("facility_months"), 2))
df_clc_kpis = df_clc_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_CLC_KPIS
write_gold(df_clc_kpis.select(*GOLD_COLUMNS["gold_va_ltc_clc_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## HBPC KPIs (facility x month)

# COMMAND ----------

df_hbpc_kpis = df_hbpc.groupBy("facility_id", "month").agg(
    F.sum("hbpc_capacity").alias("hbpc_capacity"),
    F.sum("hbpc_enrolled").alias("hbpc_enrolled"),
    F.sum("hbpc_visits").alias("hbpc_visits"),
)
df_hbpc_kpis = df_hbpc_kpis.join(df_dim, "facility_id", "inner")
df_hbpc_kpis = df_hbpc_kpis.withColumn("hbpc_utilization", F.round(col("hbpc_enrolled") / col("hbpc_capacity"), 4))
df_hbpc_kpis = df_hbpc_kpis.withColumn("visits_per_enrolled", F.round(col("hbpc_visits") / col("hbpc_enrolled"), 2))
df_hbpc_kpis = df_hbpc_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_HBPC_KPIS
write_gold(df_hbpc_kpis.select(*GOLD_COLUMNS["gold_va_ltc_hbpc_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_CLC_KPIS, ["facility_id"])
optimize_table(T_HBPC_KPIS, ["facility_id"])
print("Gold tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the long-term care report.
