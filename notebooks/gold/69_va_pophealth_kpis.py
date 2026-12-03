# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Population Health KPIs
# MAGIC
# MAGIC Chronic-condition prevalence, care gaps and utilisation over Synthea-derived synthetic patients. Windows are anchored on the latest encounter date in the data, never the system clock. Every row carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_pophealth_chronic_prevalence` - prevalence of chronic-condition groups by age band and gender
# MAGIC - `gold_va_pophealth_care_gaps` - living patients with a chronic condition and whether they had an encounter in the last 12 months and, for diabetes, an HbA1c test in the last 12 months
# MAGIC - `gold_va_pophealth_utilization` - encounters and cost by network, fiscal year and encounter class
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

T_PREV = "lh_gold.gold_va_pophealth_chronic_prevalence"
T_GAPS = "lh_gold.gold_va_pophealth_care_gaps"
T_UTIL = "lh_gold.gold_va_pophealth_utilization"
GROUPS = ["Diabetes", "Hypertension", "COPD", "Depression", "PTSD"]
GAP_DAYS = 365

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
# MAGIC ## Patient Base and Data Window

# COMMAND ----------

fac = spark.table("lh_silver.silver_va_pophealth_facilities").select(
    "facility_id", "facility_name", "network_id"
)
enc = spark.table("lh_silver.silver_va_pophealth_encounters")
# The data window ends at the latest encounter (Synthea dates are run-relative).
anchor = enc.agg(F.max("start_date").alias("d")).first()["d"]
print(f"Anchor date (latest encounter): {anchor}")

age = F.floor(F.datediff(F.lit(anchor), col("birth_date")) / 365.25)
patients = (
    spark.table("lh_silver.silver_va_pophealth_patients")
    .withColumn("age", age)
    .withColumn(
        "age_band",
        F.when(col("age") < 35, "<35")
        .when(col("age") < 50, "35-49")
        .when(col("age") < 65, "50-64")
        .when(col("age") < 80, "65-79")
        .otherwise("80+"),
    )
    .join(fac, "facility_id", "left")
)
has_cond = (
    spark.table("lh_silver.silver_va_pophealth_conditions")
    .filter(col("condition_group").isNotNull())
    .select("patient_id", "condition_group")
    .distinct()
)
print(f"Patients: {patients.count():,}; patient-condition pairs: {has_cond.count():,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Chronic-Condition Prevalence

# COMMAND ----------

groups = spark.createDataFrame([(g,) for g in GROUPS], ["condition_group"])
base = patients.select("patient_id", "age_band", "gender")
df_prev = (
    groups.crossJoin(base)
    .join(has_cond.withColumn("has_condition", lit(1)), ["patient_id", "condition_group"], "left")
    .groupBy("condition_group", "age_band", "gender")
    .agg(
        F.count("*").alias("patients"),
        F.sum(F.coalesce(col("has_condition"), lit(0))).alias("patients_with_condition"),
    )
    .withColumn("prevalence_pct", F.round(100.0 * col("patients_with_condition") / col("patients"), 2))
    .withColumn("data_label", lit("SYNTHETIC"))
)
stamp(df_prev).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(T_PREV)
print("Wrote", T_PREV)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Care Gaps

# COMMAND ----------

# A care gap = living patient with the condition and no encounter in the 12 months to the anchor date.
# The HbA1c gap (has_hba1c_gap) is the diabetes-specific gap: a living Diabetes patient with no
# HbA1c result (LOINC 4548-4) in the same 12-month window. It is false (not NULL) for every other
# condition_group, so `has_hba1c_gap = 1` is safe to aggregate without a group filter.
hba1c = spark.table("lh_silver.silver_va_pophealth_hba1c")
last_hba1c = hba1c.groupBy("patient_id").agg(F.max("observation_date").alias("last_hba1c_date"))
hba1c_recent = (
    hba1c.filter(F.datediff(F.lit(anchor), col("observation_date")).between(0, GAP_DAYS))
    .groupBy("patient_id")
    .agg(F.count("*").alias("hba1c_tests_last_12m"))
)
last_enc = enc.groupBy("patient_id").agg(F.max("start_date").alias("last_encounter_date"))
recent = (
    enc.filter(F.datediff(F.lit(anchor), col("start_date")) <= GAP_DAYS)
    .groupBy("patient_id")
    .agg(F.count("*").alias("encounters_last_12m"))
)
df_gaps = (
    patients.filter(col("death_date").isNull())
    .join(has_cond, "patient_id")
    .join(last_enc, "patient_id", "left")
    .join(recent, "patient_id", "left")
    .join(last_hba1c, "patient_id", "left")
    .join(hba1c_recent, "patient_id", "left")
    .withColumn("encounters_last_12m", F.coalesce(col("encounters_last_12m"), lit(0)))
    .withColumn("days_since_last_encounter", F.datediff(F.lit(anchor), col("last_encounter_date")))
    .withColumn("has_care_gap", col("encounters_last_12m") == 0)
    .withColumn("hba1c_tests_last_12m", F.coalesce(col("hba1c_tests_last_12m"), lit(0)).cast("int"))
    .withColumn(
        "has_hba1c_gap",
        (col("condition_group") == "Diabetes") & (col("hba1c_tests_last_12m") == 0),
    )
    .withColumn("anchor_date", F.lit(anchor))
    .select(
        "patient_id", "condition_group", "facility_id", "facility_name", "state",
        "age_band", "gender", "last_encounter_date", "days_since_last_encounter",
        "encounters_last_12m", "has_care_gap", "last_hba1c_date", "hba1c_tests_last_12m",
        "has_hba1c_gap", "anchor_date",
    )
    .withColumn("data_label", lit("SYNTHETIC"))
)
stamp(df_gaps).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(T_GAPS)
print("Wrote", T_GAPS)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Utilization by Encounter Class

# COMMAND ----------

df_util = (
    enc.join(patients.select("patient_id", "network_id"), "patient_id", "left")
    .withColumn("fiscal_year", F.concat(F.lit("FY"), F.lpad((F.when(F.month("start_date") >= 10, F.year("start_date") + 1).otherwise(F.year("start_date")) % 100).cast("string"), 2, "0")))
    .groupBy("network_id", "fiscal_year", "encounter_class")
    .agg(
        F.count("*").alias("encounters"),
        F.countDistinct("patient_id").alias("patients"),
        F.round(F.sum("total_claim_cost"), 2).alias("total_claim_cost"),
        F.round(F.avg("total_claim_cost"), 2).alias("avg_claim_cost"),
    )
    .withColumn("data_label", lit("SYNTHETIC"))
)
stamp(df_util).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(T_UTIL)
print("Wrote", T_UTIL)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_PREV, ["condition_group"])
optimize_table(T_GAPS, ["condition_group"])
optimize_table(T_UTIL, ["encounter_class"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT condition_group, SUM(patients_with_condition) AS patients_with_condition, SUM(patients) AS patients
    FROM {T_PREV} GROUP BY condition_group ORDER BY patients_with_condition DESC
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the population health report.
