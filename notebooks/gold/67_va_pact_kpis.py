# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: PACT Act Toxic Exposure KPIs
# MAGIC
# MAGIC Screening volume and positive rate by facility and month, exposure by service era, and presumptive-condition claim linkage. All metrics are synthetic and carry `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_pact_screening_kpis` - screenings, positives and follow-up per facility and month
# MAGIC - `gold_va_pact_exposure_by_era` - positive-screen rate and follow-up by service era and exposure type
# MAGIC - `gold_va_pact_claim_linkage` - screened veterans who filed a related claim, with grant rate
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

T_KPIS = "lh_gold.gold_va_pact_screening_kpis"
T_ERA = "lh_gold.gold_va_pact_exposure_by_era"
T_LINK = "lh_gold.gold_va_pact_claim_linkage"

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
# MAGIC ## Screening KPIs by Facility and Month

# COMMAND ----------

fac = spark.table("lh_silver.silver_va_pact_facilities").select(
    "facility_id", "facility_name", "network_id", "state"
)
scr = spark.table("lh_silver.silver_va_pact_screenings")

df_kpis = (
    scr.groupBy("facility_id", "screening_month", "fiscal_year")
    .agg(
        F.count("*").alias("screenings"),
        F.sum(F.col("screen_positive").cast("int")).alias("positive_screens"),
        F.sum(F.col("followup_completed").cast("int")).alias("followups_completed"),
        F.round(F.avg("followup_days"), 1).alias("avg_followup_days"),
    )
    .join(fac, "facility_id", "left")
    .withColumn("positive_rate_pct", F.round(100.0 * col("positive_screens") / col("screenings"), 2))
    .withColumn(
        "followup_rate_pct",
        F.round(100.0 * col("followups_completed") / F.greatest(col("positive_screens"), lit(1)), 2),
    )
    .withColumn("data_label", lit("SYNTHETIC"))
)
stamp(df_kpis).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(T_KPIS)
print("Wrote", T_KPIS)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Exposure by Service Era

# COMMAND ----------

era_totals = scr.groupBy("service_era").agg(F.count("*").alias("era_screenings"))
df_era = (
    scr.filter(col("screen_positive"))
    .groupBy("service_era", "exposure_type")
    .agg(
        F.count("*").alias("positive_screens"),
        F.sum(F.col("followup_completed").cast("int")).alias("followups_completed"),
    )
    .join(era_totals, "service_era")
    .withColumn("positive_rate_pct", F.round(100.0 * col("positive_screens") / col("era_screenings"), 2))
    .withColumn(
        "followup_rate_pct",
        F.round(100.0 * col("followups_completed") / col("positive_screens"), 2),
    )
    .withColumn("data_label", lit("SYNTHETIC"))
)
stamp(df_era).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(T_ERA)
print("Wrote", T_ERA)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Claim Linkage

# COMMAND ----------

# Claims filed by screened-positive veterans, split by whether follow-up was completed.
pos = (
    scr.filter(col("screen_positive"))
    .groupBy("fiscal_year", "exposure_type", "followup_completed")
    .agg(F.count("*").alias("positive_screens"))
)
clm = spark.table("lh_silver.silver_va_pact_claims").join(
    scr.select("screening_id", "fiscal_year", "screen_positive", "followup_completed"),
    "screening_id",
)
linked = (
    clm.filter(col("screen_positive"))
    .groupBy("fiscal_year", "exposure_type", "followup_completed")
    .agg(
        F.count("*").alias("claims_filed"),
        F.sum((col("decision") == "Granted").cast("int")).alias("claims_granted"),
        F.sum((col("decision") == "Denied").cast("int")).alias("claims_denied"),
        F.sum((col("decision") == "Pending").cast("int")).alias("claims_pending"),
        F.round(F.avg("days_to_decision"), 1).alias("avg_days_to_decision"),
    )
)
df_link = (
    pos.join(linked, ["fiscal_year", "exposure_type", "followup_completed"], "left")
    .fillna(0, subset=["claims_filed", "claims_granted", "claims_denied", "claims_pending"])
    .withColumn("filing_rate_pct", F.round(100.0 * col("claims_filed") / col("positive_screens"), 2))
    .withColumn(
        "grant_rate_pct",
        F.round(
            100.0 * col("claims_granted") / F.greatest(col("claims_granted") + col("claims_denied"), lit(1)),
            2,
        ),
    )
    .withColumn("data_label", lit("SYNTHETIC"))
)
stamp(df_link).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(T_LINK)
print("Wrote", T_LINK)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_KPIS, ["facility_id"])
optimize_table(T_ERA, ["service_era"])
optimize_table(T_LINK, ["exposure_type"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT service_era, exposure_type, positive_screens, positive_rate_pct, followup_rate_pct
    FROM {T_ERA} ORDER BY positive_screens DESC LIMIT 10
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the PACT Act toxic exposure report.
