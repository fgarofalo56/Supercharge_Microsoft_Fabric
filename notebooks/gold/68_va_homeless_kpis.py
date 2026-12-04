# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Homelessness / HUD-VASH-style Housing KPIs
# MAGIC
# MAGIC Placement KPIs, voucher utilisation and 12-month retention cohorts. All metrics are synthetic and carry `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_homeless_placement_kpis` - referrals, placements, days to housing and outreach per facility and fiscal year
# MAGIC - `gold_va_homeless_voucher_utilization` - vouchers allocated and utilised per facility and month
# MAGIC - `gold_va_homeless_retention_cohorts` - 12-month retention and returns to homelessness by placement cohort and network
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

T_PLACE = "lh_gold.gold_va_homeless_placement_kpis"
T_VOUCH = "lh_gold.gold_va_homeless_voucher_utilization"
T_RET = "lh_gold.gold_va_homeless_retention_cohorts"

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


def stamp(df):
    return df.withColumn("_gold_timestamp", current_timestamp()).withColumn("_batch_id", lit(batch_id))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Placement KPIs

# COMMAND ----------

fac = spark.table("lh_silver.silver_va_homeless_facilities").select(
    "facility_id", "facility_name", "network_id", "state"
)
ref = spark.table("lh_silver.silver_va_homeless_referrals")
out = (
    spark.table("lh_silver.silver_va_homeless_outreach")
    .withColumn("fiscal_year", F.concat(F.lit("FY"), F.lpad((F.when(F.month("month") >= 10, F.year("month") + 1).otherwise(F.year("month")) % 100).cast("string"), 2, "0")))
    .groupBy("facility_id", "fiscal_year")
    .agg(
        F.sum("outreach_contacts").alias("outreach_contacts"),
        F.sum("veterans_engaged").alias("veterans_engaged"),
    )
)
df_place = (
    ref.groupBy("facility_id", "fiscal_year")
    .agg(
        F.count("*").alias("referrals"),
        F.sum(F.col("housed").cast("int")).alias("placements"),
        F.round(F.avg("days_to_housing"), 1).alias("avg_days_to_housing"),
    )
    .join(out, ["facility_id", "fiscal_year"], "left")
    .join(fac, "facility_id", "left")
    .withColumn("placement_rate_pct", F.round(100.0 * col("placements") / col("referrals"), 2))
    .withColumn("data_label", lit("SYNTHETIC"))
)
stamp(df_place).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(T_PLACE)
print("Wrote", T_PLACE)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Voucher Utilization

# COMMAND ----------

df_vouch = (
    spark.table("lh_silver.silver_va_homeless_vouchers")
    .join(fac, "facility_id", "left")
    .withColumn("fiscal_year", F.concat(F.lit("FY"), F.lpad((F.when(F.month("month") >= 10, F.year("month") + 1).otherwise(F.year("month")) % 100).cast("string"), 2, "0")))
    .withColumn(
        "utilization_pct",
        F.round(100.0 * col("vouchers_utilized") / F.greatest(col("vouchers_allocated"), lit(1)), 2),
    )
    .withColumn("data_label", lit("SYNTHETIC"))
)
stamp(df_vouch).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(T_VOUCH)
print("Wrote", T_VOUCH)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Retention Cohorts

# COMMAND ----------

# Cohort = fiscal quarter of placement; only placements at least 12 months old are retention-eligible.
housed = ref.filter(col("housed")).join(fac.select("facility_id", "network_id"), "facility_id", "left")
quarter = F.floor(((F.month("placement_date") + 2) % 12) / 3) + 1
df_ret = (
    housed.withColumn("placement_fiscal_year", F.concat(F.lit("FY"), F.lpad((F.when(F.month("placement_date") >= 10, F.year("placement_date") + 1).otherwise(F.year("placement_date")) % 100).cast("string"), 2, "0")))
    .withColumn("cohort", F.concat(col("placement_fiscal_year"), F.lit(" Q"), quarter.cast("string")))
    .groupBy("cohort", "placement_fiscal_year", "network_id")
    .agg(
        F.count("*").alias("placements"),
        F.sum(F.col("retention_eligible").cast("int")).alias("retention_eligible"),
        F.sum(F.col("retained_12m").cast("int")).alias("retained_12m"),
        F.sum(F.col("returned_to_homelessness").cast("int")).alias("returned_to_homelessness"),
    )
    .withColumn(
        "retention_rate_pct",
        F.when(col("retention_eligible") > 0, F.round(100.0 * col("retained_12m") / col("retention_eligible"), 2)),
    )
    .withColumn(
        "return_rate_pct",
        F.when(col("retention_eligible") > 0, F.round(100.0 * col("returned_to_homelessness") / col("retention_eligible"), 2)),
    )
    .withColumn("data_label", lit("SYNTHETIC"))
)
stamp(df_ret).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(T_RET)
print("Wrote", T_RET)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_PLACE, ["facility_id"])
optimize_table(T_VOUCH, ["facility_id"])
optimize_table(T_RET, ["network_id"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT network_id, SUM(vouchers_allocated) AS allocated, SUM(vouchers_utilized) AS utilized
    FROM {T_VOUCH} GROUP BY network_id ORDER BY allocated DESC LIMIT 10
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the homelessness housing report.
