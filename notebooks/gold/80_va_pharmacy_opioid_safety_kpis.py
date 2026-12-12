# Databricks notebook source

# MAGIC %md
# MAGIC # Gold Layer: Pharmacy Opioid Safety KPIs
# MAGIC
# MAGIC Facility-level opioid safety rates and prescription fill volumes by channel. Aggregates only. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_pharmacy_osi_kpis` - Facility x month high-dose, naloxone co-prescribing and concurrent benzodiazepine rates
# MAGIC - `gold_va_pharmacy_fill_kpis` - Facility x month x channel prescription fills and days supply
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

T_OSI_KPIS = "lh_gold.gold_va_pharmacy_osi_kpis"
T_FILL_KPIS = "lh_gold.gold_va_pharmacy_fill_kpis"

print(f"Batch: {batch_id}")


# COMMAND ----------

# MAGIC %md
# MAGIC Declared gold column lists (used by the unit tests).

# COMMAND ----------

GOLD_COLUMNS = {
    "gold_va_pharmacy_osi_kpis": [
        "facility_id",
        "month",
        "facility_name",
        "network_id",
        "state",
        "opioid_patients",
        "high_dose_patients",
        "naloxone_coprescribed",
        "benzo_concurrent",
        "pct_high_dose",
        "naloxone_coprescribing_rate",
        "benzo_concurrent_rate",
        "data_label",
    ],
    "gold_va_pharmacy_fill_kpis": [
        "facility_id",
        "month",
        "channel",
        "facility_name",
        "network_id",
        "state",
        "fills",
        "days_supply_total",
        "opioid_fills",
        "avg_days_supply",
        "opioid_fill_share",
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

df_dim = spark.table("lh_silver.silver_va_pharmacy_facilities").select(
    "facility_id", "facility_name", "network_id", "state"
)
df_fills = spark.table("lh_silver.silver_va_pharmacy_fills")
df_opioid_safety = spark.table("lh_silver.silver_va_pharmacy_opioid_safety")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Opioid Safety KPIs (facility x month)

# COMMAND ----------

df_osi_kpis = df_opioid_safety.groupBy("facility_id", "month").agg(
    F.sum("opioid_patients").alias("opioid_patients"),
    F.sum("high_dose_patients").alias("high_dose_patients"),
    F.sum("naloxone_coprescribed").alias("naloxone_coprescribed"),
    F.sum("benzo_concurrent").alias("benzo_concurrent"),
)
df_osi_kpis = df_osi_kpis.join(df_dim, "facility_id", "inner")
df_osi_kpis = df_osi_kpis.withColumn("pct_high_dose", F.round(col("high_dose_patients") / col("opioid_patients"), 4))
df_osi_kpis = df_osi_kpis.withColumn("naloxone_coprescribing_rate", F.round(col("naloxone_coprescribed") / col("opioid_patients"), 4))
df_osi_kpis = df_osi_kpis.withColumn("benzo_concurrent_rate", F.round(col("benzo_concurrent") / col("opioid_patients"), 4))
df_osi_kpis = df_osi_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_OSI_KPIS
write_gold(df_osi_kpis.select(*GOLD_COLUMNS["gold_va_pharmacy_osi_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Fill KPIs (facility x month x channel)

# COMMAND ----------

df_fill_kpis = df_fills.groupBy("facility_id", "month", "channel").agg(
    F.sum("fills").alias("fills"),
    F.sum("days_supply_total").alias("days_supply_total"),
    F.sum("opioid_fills").alias("opioid_fills"),
)
df_fill_kpis = df_fill_kpis.join(df_dim, "facility_id", "inner")
df_fill_kpis = df_fill_kpis.withColumn("avg_days_supply", F.round(col("days_supply_total") / col("fills"), 1))
df_fill_kpis = df_fill_kpis.withColumn("opioid_fill_share", F.round(col("opioid_fills") / col("fills"), 4))
df_fill_kpis = df_fill_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_FILL_KPIS
write_gold(df_fill_kpis.select(*GOLD_COLUMNS["gold_va_pharmacy_fill_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_OSI_KPIS, ["facility_id"])
optimize_table(T_FILL_KPIS, ["facility_id"])
print("Gold tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the pharmacy opioid safety report.
