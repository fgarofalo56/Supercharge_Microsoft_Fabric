# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Community Care KPIs
# MAGIC
# MAGIC Referral volume, referral-to-appointment timeliness, episode cost and claims-paid timeliness. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_ccare_referral_kpis` - facility x month x service line, with name, state and network
# MAGIC - `gold_va_ccare_eligibility_mix` - eligibility reason x month
# MAGIC - `gold_va_ccare_provider_timeliness` - one row per synthetic community provider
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

T_KPIS = "lh_gold.gold_va_ccare_referral_kpis"
T_MIX = "lh_gold.gold_va_ccare_eligibility_mix"
T_PROV = "lh_gold.gold_va_ccare_provider_timeliness"

# A provider is flagged slow when its average referral-to-appointment time exceeds this many days.
SLOW_PROVIDER_DAYS = 20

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
    """Additive counters shared by every gold table."""
    paid = col("claim_status") == "Paid"
    return [
        F.count("*").alias("referrals"),
        F.sum("days_referral_to_appt").alias("total_days_referral_to_appt"),
        F.round(F.sum("episode_cost"), 2).alias("total_episode_cost"),
        F.sum(F.when(paid, 1).otherwise(0)).alias("claims_paid"),
        F.sum(F.when(paid, col("days_to_pay")).otherwise(0)).alias("total_days_to_pay"),
        F.sum(F.when(col("paid_within_30"), 1).otherwise(0)).alias("paid_within_30_count"),
    ]


def with_ratios(df):
    return df \
        .withColumn("avg_days_referral_to_appt", F.round(col("total_days_referral_to_appt") / col("referrals"), 2)) \
        .withColumn("cost_per_episode", F.round(col("total_episode_cost") / col("referrals"), 2)) \
        .withColumn("avg_days_to_pay", F.round(col("total_days_to_pay") / col("claims_paid"), 2)) \
        .withColumn("pct_paid_within_30", F.round(col("paid_within_30_count") / col("claims_paid"), 4)) \
        .withColumn("data_label", lit("SYNTHETIC"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Referral KPIs (facility x month x service line)

# COMMAND ----------

df_fac = spark.table("lh_silver.silver_va_ccare_facilities").select(
    "facility_id", "facility_name", "network_id", "state"
)
df_prov = spark.table("lh_silver.silver_va_ccare_providers").select(
    "provider_id", col("provider_name"), "provider_network", col("state").alias("provider_state")
)
df_ref = spark.table("lh_silver.silver_va_ccare_referrals")

df_kpis = df_ref.groupBy("facility_id", "referral_month", "service_line").agg(*agg_exprs())
df_kpis = df_kpis.join(df_fac, "facility_id", "inner").select(
    "facility_id", "facility_name", "network_id", "state", "referral_month", "service_line",
    "referrals", "total_days_referral_to_appt", "total_episode_cost",
    "claims_paid", "total_days_to_pay", "paid_within_30_count",
)
target_table = T_KPIS
write_gold(with_ratios(df_kpis), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Eligibility Mix (eligibility reason x month)

# COMMAND ----------

df_mix = df_ref.groupBy("eligibility_reason", "referral_month").agg(*agg_exprs())
month_total = df_ref.groupBy("referral_month").agg(F.count("*").alias("month_referrals"))
df_mix = df_mix.join(month_total, "referral_month", "inner") \
    .withColumn("share_of_month", F.round(col("referrals") / col("month_referrals"), 4)) \
    .drop("month_referrals")
target_table = T_MIX
write_gold(with_ratios(df_mix), target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Provider Timeliness (one row per provider)

# COMMAND ----------

df_pt = df_ref.groupBy("provider_id").agg(*agg_exprs())
df_pt = df_prov.join(df_pt, "provider_id", "inner")
df_pt = with_ratios(df_pt) \
    .withColumn("is_slow", col("avg_days_referral_to_appt") > SLOW_PROVIDER_DAYS)
target_table = T_PROV
write_gold(df_pt, target_table)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_KPIS, ["facility_id"])
optimize_table(T_MIX, ["eligibility_reason"])
optimize_table(T_PROV, ["provider_id"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT provider_network, COUNT(*) AS providers, SUM(referrals) AS referrals,
           ROUND(SUM(total_days_referral_to_appt) / SUM(referrals), 1) AS avg_days_to_appt
    FROM {T_PROV}
    GROUP BY provider_network ORDER BY avg_days_to_appt DESC
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the community care report.
