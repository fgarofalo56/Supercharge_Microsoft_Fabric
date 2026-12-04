# Databricks notebook source

# MAGIC %md
# MAGIC # Gold Layer: EHR Go-Live Operations KPIs
# MAGIC
# MAGIC Go-live help-desk volume and resolution time, user adoption and downtime by site. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_ehr_ticket_kpis` - Site x month x category x severity with site name, state and wave
# MAGIC - `gold_va_ehr_adoption_kpis` - Site x month training completion, active use and downtime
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

T_TICKET_KPIS = "lh_gold.gold_va_ehr_ticket_kpis"
T_ADOPTION_KPIS = "lh_gold.gold_va_ehr_adoption_kpis"

print(f"Batch: {batch_id}")


# COMMAND ----------

# MAGIC %md
# MAGIC Declared gold column lists (used by the unit tests).

# COMMAND ----------

GOLD_COLUMNS = {
    "gold_va_ehr_ticket_kpis": [
        "site_id",
        "opened_month",
        "category",
        "severity",
        "site_name",
        "state",
        "wave",
        "go_live_date",
        "tickets",
        "resolved_tickets",
        "hours_total",
        "avg_hours_to_resolve",
        "pct_resolved",
        "data_label",
    ],
    "gold_va_ehr_adoption_kpis": [
        "site_id",
        "month",
        "site_name",
        "state",
        "wave",
        "go_live_date",
        "users_total",
        "users_trained",
        "active_users",
        "downtime_minutes",
        "training_completion_rate",
        "active_user_rate",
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

df_dim = spark.table("lh_silver.silver_va_ehr_sites").select(
    "go_live_date", "site_id", "site_name", "state", "wave"
)
df_adoption = spark.table("lh_silver.silver_va_ehr_adoption")
df_tickets = spark.table("lh_silver.silver_va_ehr_tickets")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Ticket KPIs (site x month x category x severity)

# COMMAND ----------

df_ticket_kpis = df_tickets.groupBy("site_id", "opened_month", "category", "severity").agg(
    F.count("*").alias("tickets"),
    F.sum(F.when(col("resolved"), 1).otherwise(0)).alias("resolved_tickets"),
    F.coalesce(F.sum("hours_to_resolve"), F.lit(0.0)).alias("hours_total"),
)
df_ticket_kpis = df_ticket_kpis.join(df_dim, "site_id", "inner")
df_ticket_kpis = df_ticket_kpis.withColumn("avg_hours_to_resolve", F.round(col("hours_total") / col("resolved_tickets"), 1))
df_ticket_kpis = df_ticket_kpis.withColumn("pct_resolved", F.round(col("resolved_tickets") / col("tickets"), 4))
df_ticket_kpis = df_ticket_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_TICKET_KPIS
write_gold(df_ticket_kpis.select(*GOLD_COLUMNS["gold_va_ehr_ticket_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Adoption KPIs (site x month)

# COMMAND ----------

df_adoption_kpis = df_adoption.groupBy("site_id", "month").agg(
    F.sum("users_total").alias("users_total"),
    F.sum("users_trained").alias("users_trained"),
    F.sum("active_users").alias("active_users"),
    F.sum("downtime_minutes").alias("downtime_minutes"),
)
df_adoption_kpis = df_adoption_kpis.join(df_dim, "site_id", "inner")
df_adoption_kpis = df_adoption_kpis.withColumn("training_completion_rate", F.round(col("users_trained") / col("users_total"), 4))
df_adoption_kpis = df_adoption_kpis.withColumn("active_user_rate", F.round(col("active_users") / col("users_total"), 4))
df_adoption_kpis = df_adoption_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_ADOPTION_KPIS
write_gold(df_adoption_kpis.select(*GOLD_COLUMNS["gold_va_ehr_adoption_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_TICKET_KPIS, ["site_id"])
optimize_table(T_ADOPTION_KPIS, ["site_id"])
print("Gold tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the ehr go-live operations report.
