# Databricks notebook source

# MAGIC %md
# MAGIC # Gold Layer: Women Veterans Health KPIs
# MAGIC
# MAGIC Women veterans enrolment, provider coverage, maternity coordination and mammography screening. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_women_facility_kpis` - Facility x month counts and coverage, coordination and screening rates
# MAGIC - `gold_va_women_network_trend` - Network x month counts and rates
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

T_FACILITY_KPIS = "lh_gold.gold_va_women_facility_kpis"
T_NETWORK_TREND = "lh_gold.gold_va_women_network_trend"

print(f"Batch: {batch_id}")


# COMMAND ----------

# MAGIC %md
# MAGIC Declared gold column lists (used by the unit tests).

# COMMAND ----------

GOLD_COLUMNS = {
    "gold_va_women_facility_kpis": [
        "facility_id",
        "month",
        "facility_name",
        "network_id",
        "state",
        "enrolled_women_veterans",
        "wh_pcp_count",
        "women_with_wh_pcp",
        "maternity_referrals",
        "maternity_coordinated_7d",
        "mammography_eligible",
        "mammography_screened",
        "wh_pcp_coverage_rate",
        "mammography_screening_rate",
        "maternity_coordination_rate",
        "women_per_wh_pcp",
        "data_label",
    ],
    "gold_va_women_network_trend": [
        "network_id",
        "month",
        "enrolled_women_veterans",
        "wh_pcp_count",
        "women_with_wh_pcp",
        "maternity_referrals",
        "maternity_coordinated_7d",
        "mammography_eligible",
        "mammography_screened",
        "wh_pcp_coverage_rate",
        "mammography_screening_rate",
        "maternity_coordination_rate",
        "women_per_wh_pcp",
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

df_dim = spark.table("lh_silver.silver_va_women_facilities").select(
    "facility_id", "facility_name", "network_id", "state"
)
df_facility_monthly = spark.table("lh_silver.silver_va_women_facility_monthly")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Facility KPIs (facility x month)

# COMMAND ----------

df_facility_kpis = df_facility_monthly.groupBy("facility_id", "month").agg(
    F.sum("enrolled_women_veterans").alias("enrolled_women_veterans"),
    F.sum("wh_pcp_count").alias("wh_pcp_count"),
    F.sum("women_with_wh_pcp").alias("women_with_wh_pcp"),
    F.sum("maternity_referrals").alias("maternity_referrals"),
    F.sum("maternity_coordinated_7d").alias("maternity_coordinated_7d"),
    F.sum("mammography_eligible").alias("mammography_eligible"),
    F.sum("mammography_screened").alias("mammography_screened"),
)
df_facility_kpis = df_facility_kpis.join(df_dim, "facility_id", "inner")
df_facility_kpis = df_facility_kpis.withColumn("wh_pcp_coverage_rate", F.round(col("women_with_wh_pcp") / col("enrolled_women_veterans"), 4))
df_facility_kpis = df_facility_kpis.withColumn("mammography_screening_rate", F.round(col("mammography_screened") / col("mammography_eligible"), 4))
df_facility_kpis = df_facility_kpis.withColumn("maternity_coordination_rate", F.round(col("maternity_coordinated_7d") / col("maternity_referrals"), 4))
df_facility_kpis = df_facility_kpis.withColumn("women_per_wh_pcp", F.round(col("enrolled_women_veterans") / col("wh_pcp_count"), 1))
df_facility_kpis = df_facility_kpis.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_FACILITY_KPIS
write_gold(df_facility_kpis.select(*GOLD_COLUMNS["gold_va_women_facility_kpis"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Network Trend (network x month)

# COMMAND ----------

df_network_trend = df_facility_monthly.join(df_dim, "facility_id", "inner").groupBy("network_id", "month").agg(
    F.sum("enrolled_women_veterans").alias("enrolled_women_veterans"),
    F.sum("wh_pcp_count").alias("wh_pcp_count"),
    F.sum("women_with_wh_pcp").alias("women_with_wh_pcp"),
    F.sum("maternity_referrals").alias("maternity_referrals"),
    F.sum("maternity_coordinated_7d").alias("maternity_coordinated_7d"),
    F.sum("mammography_eligible").alias("mammography_eligible"),
    F.sum("mammography_screened").alias("mammography_screened"),
)
df_network_trend = df_network_trend.withColumn("wh_pcp_coverage_rate", F.round(col("women_with_wh_pcp") / col("enrolled_women_veterans"), 4))
df_network_trend = df_network_trend.withColumn("mammography_screening_rate", F.round(col("mammography_screened") / col("mammography_eligible"), 4))
df_network_trend = df_network_trend.withColumn("maternity_coordination_rate", F.round(col("maternity_coordinated_7d") / col("maternity_referrals"), 4))
df_network_trend = df_network_trend.withColumn("women_per_wh_pcp", F.round(col("enrolled_women_veterans") / col("wh_pcp_count"), 1))
df_network_trend = df_network_trend.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_NETWORK_TREND
write_gold(df_network_trend.select(*GOLD_COLUMNS["gold_va_women_network_trend"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_FACILITY_KPIS, ["facility_id"])
optimize_table(T_NETWORK_TREND, ["network_id"])
print("Gold tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the women veterans health report.
