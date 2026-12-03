# Databricks notebook source

# MAGIC %md
# MAGIC # Gold Layer: Suicide Prevention Program Aggregates KPIs
# MAGIC
# MAGIC Facility- and network-level monthly suicide prevention program counts and rates. Aggregates only. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_sprev_facility_kpis` - Facility x month counts, safety-plan completion rate and 7-day follow-up rate
# MAGIC - `gold_va_sprev_network_kpis` - Network x month counts and rates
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

T_FACILITY_KPIS = "lh_gold.gold_va_sprev_facility_kpis"
T_NETWORK_KPIS = "lh_gold.gold_va_sprev_network_kpis"

print(f"Batch: {batch_id}")


# COMMAND ----------

# MAGIC %md
# MAGIC Declared gold column lists (used by the unit tests).

# COMMAND ----------

GOLD_COLUMNS = {
    "gold_va_sprev_facility_kpis": [
        "facility_id",
        "month",
        "facility_label",
        "network_id",
        "state",
        "outreach_contacts",
        "crisis_line_referrals",
        "program_enrolments",
        "safety_plans_due",
        "safety_plans_completed",
        "followups_due",
        "followups_within_7d",
        "partnership_events",
        "safety_plan_completion_rate",
        "followup_7d_rate",
        "data_label",
    ],
    "gold_va_sprev_network_kpis": [
        "network_id",
        "month",
        "outreach_contacts",
        "crisis_line_referrals",
        "program_enrolments",
        "safety_plans_due",
        "safety_plans_completed",
        "followups_due",
        "followups_within_7d",
        "partnership_events",
        "safety_plan_completion_rate",
        "followup_7d_rate",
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

df_dim = spark.table("lh_silver.silver_va_sprev_facilities").select(
    "facility_id", "facility_label", "network_id", "state"
)
df_facility_monthly = spark.table("lh_silver.silver_va_sprev_facility_monthly")
df_network_monthly = spark.table("lh_silver.silver_va_sprev_network_monthly")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Facility KPIs (facility x month)

# COMMAND ----------

df_facility_kpis = df_facility_monthly.groupBy("facility_id", "month").agg(
    F.sum("outreach_contacts").alias("outreach_contacts"),
    F.sum("crisis_line_referrals").alias("crisis_line_referrals"),
    F.sum("program_enrolments").alias("program_enrolments"),
    F.sum("safety_plans_due").alias("safety_plans_due"),
    F.sum("safety_plans_completed").alias("safety_plans_completed"),
    F.sum("followups_due").alias("followups_due"),
    F.sum("followups_within_7d").alias("followups_within_7d"),
    F.sum("partnership_events").alias("partnership_events"),
)
df_facility_kpis = df_facility_kpis.join(df_dim, "facility_id", "inner")
df_facility_kpis = df_facility_kpis.withColumn("safety_plan_completion_rate", F.round(col("safety_plans_completed") / col("safety_plans_due"), 4))
df_facility_kpis = df_facility_kpis.withColumn("followup_7d_rate", F.round(col("followups_within_7d") / col("followups_due"), 4))
df_facility_kpis = df_facility_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_FACILITY_KPIS
write_gold(df_facility_kpis.select(*GOLD_COLUMNS["gold_va_sprev_facility_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Network KPIs (network x month)

# COMMAND ----------

df_network_kpis = df_network_monthly.groupBy("network_id", "month").agg(
    F.sum("outreach_contacts").alias("outreach_contacts"),
    F.sum("crisis_line_referrals").alias("crisis_line_referrals"),
    F.sum("program_enrolments").alias("program_enrolments"),
    F.sum("safety_plans_due").alias("safety_plans_due"),
    F.sum("safety_plans_completed").alias("safety_plans_completed"),
    F.sum("followups_due").alias("followups_due"),
    F.sum("followups_within_7d").alias("followups_within_7d"),
    F.sum("partnership_events").alias("partnership_events"),
)
df_network_kpis = df_network_kpis.withColumn("safety_plan_completion_rate", F.round(col("safety_plans_completed") / col("safety_plans_due"), 4))
df_network_kpis = df_network_kpis.withColumn("followup_7d_rate", F.round(col("followups_within_7d") / col("followups_due"), 4))
df_network_kpis = df_network_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_NETWORK_KPIS
write_gold(df_network_kpis.select(*GOLD_COLUMNS["gold_va_sprev_network_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_FACILITY_KPIS, ["facility_id"])
optimize_table(T_NETWORK_KPIS, ["network_id"])
print("Gold tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the suicide prevention program aggregates report.
