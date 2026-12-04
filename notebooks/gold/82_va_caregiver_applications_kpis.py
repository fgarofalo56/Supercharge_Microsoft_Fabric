# Databricks notebook source

# MAGIC %md
# MAGIC # Gold Layer: Caregiver Support Program KPIs
# MAGIC
# MAGIC Caregiver support applications, approval rate, decision days and stipend payments. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_caregiver_application_kpis` - Facility x application month x program tier, with name, state and network
# MAGIC - `gold_va_caregiver_stipend_kpis` - Facility x payment month x program tier stipend payments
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

T_APPLICATION_KPIS = "lh_gold.gold_va_caregiver_application_kpis"
T_STIPEND_KPIS = "lh_gold.gold_va_caregiver_stipend_kpis"

print(f"Batch: {batch_id}")


# COMMAND ----------

# MAGIC %md
# MAGIC Declared gold column lists (used by the unit tests).

# COMMAND ----------

GOLD_COLUMNS = {
    "gold_va_caregiver_application_kpis": [
        "facility_id",
        "application_month",
        "program_tier",
        "facility_name",
        "network_id",
        "state",
        "applications",
        "approved",
        "denied",
        "pending",
        "decided",
        "decision_days_total",
        "approval_rate",
        "avg_decision_days",
        "data_label",
    ],
    "gold_va_caregiver_stipend_kpis": [
        "facility_id",
        "payment_month",
        "program_tier",
        "facility_name",
        "network_id",
        "state",
        "payments",
        "stipend_total",
        "avg_stipend",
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

df_dim = spark.table("lh_silver.silver_va_caregiver_facilities").select(
    "facility_id", "facility_name", "network_id", "state"
)
df_applications = spark.table("lh_silver.silver_va_caregiver_applications")
df_payments = spark.table("lh_silver.silver_va_caregiver_payments")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Application KPIs (facility x month x tier)

# COMMAND ----------

df_application_kpis = df_applications.groupBy("facility_id", "application_month", "program_tier").agg(
    F.count("*").alias("applications"),
    F.sum(F.when(col("status") == "Approved", 1).otherwise(0)).alias("approved"),
    F.sum(F.when(col("status") == "Denied", 1).otherwise(0)).alias("denied"),
    F.sum(F.when(col("status") == "Pending", 1).otherwise(0)).alias("pending"),
    F.sum(F.when(col("status") != "Pending", 1).otherwise(0)).alias("decided"),
    F.coalesce(F.sum("decision_days"), F.lit(0.0)).alias("decision_days_total"),
)
df_application_kpis = df_application_kpis.join(df_dim, "facility_id", "inner")
df_application_kpis = df_application_kpis.withColumn("approval_rate", F.round(col("approved") / col("decided"), 4))
df_application_kpis = df_application_kpis.withColumn("avg_decision_days", F.round(col("decision_days_total") / col("decided"), 1))
df_application_kpis = df_application_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_APPLICATION_KPIS
write_gold(df_application_kpis.select(*GOLD_COLUMNS["gold_va_caregiver_application_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Stipend KPIs (facility x month x tier)

# COMMAND ----------

df_stipend_kpis = df_payments.groupBy("facility_id", "payment_month", "program_tier").agg(
    F.count("*").alias("payments"),
    F.round(F.sum("stipend_amount"), 2).alias("stipend_total"),
)
df_stipend_kpis = df_stipend_kpis.join(df_dim, "facility_id", "inner")
df_stipend_kpis = df_stipend_kpis.withColumn("avg_stipend", F.round(col("stipend_total") / col("payments"), 2))
df_stipend_kpis = df_stipend_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_STIPEND_KPIS
write_gold(df_stipend_kpis.select(*GOLD_COLUMNS["gold_va_caregiver_stipend_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_APPLICATION_KPIS, ["facility_id"])
optimize_table(T_STIPEND_KPIS, ["facility_id"])
print("Gold tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the caregiver support program report.
