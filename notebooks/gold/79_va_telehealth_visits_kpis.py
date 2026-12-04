# Databricks notebook source

# MAGIC %md
# MAGIC # Gold Layer: Telehealth Visits KPIs
# MAGIC
# MAGIC Telehealth visit volume, no-show rate and satisfaction. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_telehealth_visit_kpis` - Facility x month x modality x specialty x patient area, with name, state and network
# MAGIC - `gold_va_telehealth_modality_trend` - Month x modality x patient area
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

T_VISIT_KPIS = "lh_gold.gold_va_telehealth_visit_kpis"
T_MODALITY_TREND = "lh_gold.gold_va_telehealth_modality_trend"

print(f"Batch: {batch_id}")


# COMMAND ----------

# MAGIC %md
# MAGIC Declared gold column lists (used by the unit tests).

# COMMAND ----------

GOLD_COLUMNS = {
    "gold_va_telehealth_visit_kpis": [
        "facility_id",
        "visit_month",
        "modality",
        "specialty",
        "patient_area",
        "facility_name",
        "network_id",
        "state",
        "scheduled",
        "completed",
        "no_shows",
        "survey_responses",
        "satisfaction_total",
        "duration_total",
        "no_show_rate",
        "avg_satisfaction",
        "avg_visit_minutes",
        "data_label",
    ],
    "gold_va_telehealth_modality_trend": [
        "visit_month",
        "modality",
        "patient_area",
        "scheduled",
        "completed",
        "no_shows",
        "survey_responses",
        "satisfaction_total",
        "duration_total",
        "no_show_rate",
        "avg_satisfaction",
        "avg_visit_minutes",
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

df_dim = spark.table("lh_silver.silver_va_telehealth_facilities").select(
    "facility_id", "facility_name", "network_id", "state"
)
df_visits = spark.table("lh_silver.silver_va_telehealth_visits")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Visit KPIs (facility x month x modality x specialty x area)

# COMMAND ----------

df_visit_kpis = df_visits.groupBy("facility_id", "visit_month", "modality", "specialty", "patient_area").agg(
    F.count("*").alias("scheduled"),
    F.sum(F.when(col("visit_status") == "Completed", 1).otherwise(0)).alias("completed"),
    F.sum(F.when(col("no_show"), 1).otherwise(0)).alias("no_shows"),
    F.sum(F.when(col("satisfaction_score").isNotNull(), 1).otherwise(0)).alias("survey_responses"),
    F.coalesce(F.sum("satisfaction_score"), F.lit(0.0)).alias("satisfaction_total"),
    F.sum("duration_minutes").alias("duration_total"),
)
df_visit_kpis = df_visit_kpis.join(df_dim, "facility_id", "inner")
df_visit_kpis = df_visit_kpis.withColumn("no_show_rate", F.round(col("no_shows") / col("scheduled"), 4))
df_visit_kpis = df_visit_kpis.withColumn("avg_satisfaction", F.round(col("satisfaction_total") / col("survey_responses"), 2))
df_visit_kpis = df_visit_kpis.withColumn("avg_visit_minutes", F.round(col("duration_total") / col("completed"), 1))
df_visit_kpis = df_visit_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_VISIT_KPIS
write_gold(df_visit_kpis.select(*GOLD_COLUMNS["gold_va_telehealth_visit_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Modality Trend (month x modality x area)

# COMMAND ----------

df_modality_trend = df_visits.groupBy("visit_month", "modality", "patient_area").agg(
    F.count("*").alias("scheduled"),
    F.sum(F.when(col("visit_status") == "Completed", 1).otherwise(0)).alias("completed"),
    F.sum(F.when(col("no_show"), 1).otherwise(0)).alias("no_shows"),
    F.sum(F.when(col("satisfaction_score").isNotNull(), 1).otherwise(0)).alias("survey_responses"),
    F.coalesce(F.sum("satisfaction_score"), F.lit(0.0)).alias("satisfaction_total"),
    F.sum("duration_minutes").alias("duration_total"),
)
df_modality_trend = df_modality_trend.withColumn("no_show_rate", F.round(col("no_shows") / col("scheduled"), 4))
df_modality_trend = df_modality_trend.withColumn("avg_satisfaction", F.round(col("satisfaction_total") / col("survey_responses"), 2))
df_modality_trend = df_modality_trend.withColumn("avg_visit_minutes", F.round(col("duration_total") / col("completed"), 1))
df_modality_trend = df_modality_trend.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_MODALITY_TREND
write_gold(df_modality_trend.select(*GOLD_COLUMNS["gold_va_telehealth_modality_trend"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_VISIT_KPIS, ["facility_id"])
optimize_table(T_MODALITY_TREND, ["visit_month"])
print("Gold tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the telehealth visits report.
