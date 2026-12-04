# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Access and Wait Times KPIs
# MAGIC
# MAGIC Wait-time KPIs by facility, month and clinic type, a one-row-per-facility map table and a network rollup. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_access_wait_kpis` - facility x month x clinic type, with name, state and coordinates
# MAGIC - `gold_va_access_facility_map` - one row per facility with trailing three-month KPIs for an Azure Maps visual
# MAGIC - `gold_va_access_network_summary` - network x month rollup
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

T_KPIS = "lh_gold.gold_va_access_wait_kpis"
T_MAP = "lh_gold.gold_va_access_facility_map"
T_NET = "lh_gold.gold_va_access_network_summary"

# A facility is flagged "struggling" when fewer than this share of recent
# appointments meet the (synthetic) access standard.
STRUGGLING_BELOW = 0.65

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


def agg_exprs():
    """Additive counters and derived KPIs shared by every gold table."""
    new = col("patient_type") == "New"
    est = col("patient_type") == "Established"
    return [
        F.count("*").alias("appointments"),
        F.sum(F.when(new, 1).otherwise(0)).alias("appointments_new"),
        F.sum(F.when(est, 1).otherwise(0)).alias("appointments_established"),
        F.sum(F.when(new, col("wait_days")).otherwise(0)).alias("total_wait_days_new"),
        F.sum(F.when(est, col("wait_days")).otherwise(0)).alias("total_wait_days_established"),
        F.sum(F.when(col("within_standard"), 1).otherwise(0)).alias("within_standard_count"),
    ]


def with_ratios(df):
    return df \
        .withColumn("avg_wait_days_new", F.round(col("total_wait_days_new") / col("appointments_new"), 2)) \
        .withColumn(
            "avg_wait_days_established",
            F.round(col("total_wait_days_established") / col("appointments_established"), 2),
        ) \
        .withColumn("pct_within_standard", F.round(col("within_standard_count") / col("appointments"), 4)) \
        .withColumn("data_label", lit("SYNTHETIC"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Facility x Month x Clinic Type

# COMMAND ----------

df_fac = spark.table("lh_silver.silver_va_access_facilities").select(
    "facility_id", "facility_name", "facility_type", "network_id", "state", "city", "latitude", "longitude"
)
df_app = spark.table("lh_silver.silver_va_access_appointments")

df_kpis = df_app.groupBy("facility_id", "appointment_month", "clinic_type").agg(*agg_exprs())
df_kpis = df_kpis.join(df_fac, "facility_id", "inner") \
    .select(
        "facility_id", "facility_name", "facility_type", "network_id", "state", "latitude", "longitude",
        "appointment_month", "clinic_type",
        "appointments", "appointments_new", "appointments_established",
        "total_wait_days_new", "total_wait_days_established", "within_standard_count",
    )
df_kpis = with_ratios(df_kpis)
target_table = T_KPIS
write_gold(df_kpis, target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Facility Map (one row per facility, trailing three months)

# COMMAND ----------

latest = df_app.agg(F.max("appointment_month")).first()[0]
df_recent = df_app.filter(col("appointment_month") >= F.add_months(lit(latest), -2))
df_map = df_recent.groupBy("facility_id").agg(*agg_exprs())
df_map = df_fac.join(df_map, "facility_id", "left") \
    .withColumn("latest_month", lit(latest)) \
    .fillna(0, subset=[
        "appointments", "appointments_new", "appointments_established",
        "total_wait_days_new", "total_wait_days_established", "within_standard_count",
    ])
df_map = with_ratios(df_map) \
    .withColumn("is_struggling", (col("appointments") >= 10) & (col("pct_within_standard") < STRUGGLING_BELOW))
target_table = T_MAP
write_gold(df_map, target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Network Summary (network x month)

# COMMAND ----------

df_net = df_app.join(df_fac.select("facility_id", "network_id"), "facility_id", "inner") \
    .groupBy("network_id", "appointment_month") \
    .agg(*agg_exprs(), F.countDistinct("facility_id").alias("facilities_reporting"))
target_table = T_NET
write_gold(with_ratios(df_net), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_KPIS, ["facility_id"])
optimize_table(T_MAP, ["facility_id"])
optimize_table(T_NET, ["network_id"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT facility_name, state, appointments, avg_wait_days_new, pct_within_standard, is_struggling, data_label
    FROM {T_MAP}
    ORDER BY pct_within_standard ASC LIMIT 10
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the access map and report.
