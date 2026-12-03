# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Population Health Cleansing
# MAGIC
# MAGIC Transforms Bronze Synthea-derived tables into typed, deduplicated Silver tables and tags chronic-condition groups by SNOMED description text.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate on patient_id / encounter_id and natural keys
# MAGIC - Parse dates to DATE
# MAGIC - Derive `condition_group` (Diabetes, Hypertension, COPD, Depression, PTSD) from the condition description
# MAGIC - Drop negative costs
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_pophealth_facilities`, `silver_va_pophealth_patients`, `silver_va_pophealth_conditions`, `silver_va_pophealth_encounters`, `silver_va_pophealth_medications`, `silver_va_pophealth_hba1c`
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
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
    row_number,
    to_date,
    trim,
    upper,
)
from pyspark.sql.window import Window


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
print(f"Processing batch: {batch_id}")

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


def dedupe(df, keys):
    """Keep the latest ingestion per natural key."""
    w = Window.partitionBy(*keys).orderBy(col("_bronze_ingested_at").desc())
    return df.withColumn("_rn", row_number().over(w)).filter(col("_rn") == 1).drop("_rn")


def finish(df):
    return df \
        .withColumn("_silver_timestamp", current_timestamp()) \
        .withColumn("_batch_id", lit(batch_id)) \
        .drop("_bronze_ingested_at", "_bronze_source_file", "_bronze_batch_id", "_bronze_load_date")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Facilities

# COMMAND ----------

df_fac = spark.table("lh_bronze.bronze_va_pophealth_facilities") \
    .filter(col("facility_id").isNotNull()) \
    .withColumn("facility_name", trim(col("facility_name"))) \
    .withColumn("state", trim(upper(col("state"))))
finish(dedupe(df_fac, ["facility_id"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_pophealth_facilities")
print("Wrote", "lh_silver.silver_va_pophealth_facilities")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Patients (synthetic)

# COMMAND ----------

df_p = spark.table("lh_bronze.bronze_va_pophealth_patients") \
    .filter(col("patient_id").isNotNull()) \
    .withColumn("birth_date", to_date("birth_date")) \
    .withColumn("death_date", to_date("death_date")) \
    .withColumn("state", trim(upper(col("state"))))
finish(dedupe(df_p, ["patient_id"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_pophealth_patients")
print("Wrote", "lh_silver.silver_va_pophealth_patients")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Conditions (synthetic)

# COMMAND ----------

desc = F.lower(col("description"))
group = (
    F.when(desc.rlike("diabet") & ~desc.rlike("prediabet"), "Diabetes")
    .when(desc.rlike("hypertension") & ~desc.rlike("pregnan|pulmonary"), "Hypertension")
    .when(desc.rlike("chronic obstructive|emphysema"), "COPD")
    .when(desc.rlike("depress"), "Depression")
    .when(desc.rlike("post.?traumatic|stress disorder"), "PTSD")
)
df_c = spark.table("lh_bronze.bronze_va_pophealth_conditions") \
    .filter(col("patient_id").isNotNull() & col("start_date").isNotNull()) \
    .withColumn("start_date", to_date("start_date")) \
    .withColumn("stop_date", to_date("stop_date")) \
    .withColumn("condition_group", group)
finish(dedupe(df_c, ["patient_id", "code", "start_date"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_pophealth_conditions")
print("Wrote", "lh_silver.silver_va_pophealth_conditions")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Encounters (synthetic)

# COMMAND ----------

df_e = spark.table("lh_bronze.bronze_va_pophealth_encounters") \
    .filter(col("encounter_id").isNotNull() & col("start_date").isNotNull()) \
    .withColumn("start_date", to_date("start_date")) \
    .withColumn("stop_date", to_date("stop_date")) \
    .filter(col("total_claim_cost") >= 0)
finish(dedupe(df_e, ["encounter_id"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_pophealth_encounters")
print("Wrote", "lh_silver.silver_va_pophealth_encounters")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Medications (synthetic)

# COMMAND ----------

df_m = spark.table("lh_bronze.bronze_va_pophealth_medications") \
    .filter(col("patient_id").isNotNull() & col("start_date").isNotNull()) \
    .withColumn("start_date", to_date("start_date")) \
    .withColumn("stop_date", to_date("stop_date")) \
    .filter(col("total_cost") >= 0)
finish(dedupe(df_m, ["patient_id", "code", "start_date"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_pophealth_medications")
print("Wrote", "lh_silver.silver_va_pophealth_medications")

# COMMAND ----------

# MAGIC %md
# MAGIC ## HbA1c lab results (synthetic, LOINC 4548-4 only)

# COMMAND ----------

df_h = spark.table("lh_bronze.bronze_va_pophealth_hba1c") \
    .filter(col("patient_id").isNotNull() & col("observation_date").isNotNull()) \
    .filter(col("code") == "4548-4") \
    .withColumn("observation_date", to_date("observation_date"))
finish(dedupe(df_h, ["patient_id", "observation_date"])).write.format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable("lh_silver.silver_va_pophealth_hba1c")
print("Wrote", "lh_silver.silver_va_pophealth_hba1c")

# COMMAND ----------

optimize_table("lh_silver.silver_va_pophealth_conditions", ["patient_id"])
optimize_table("lh_silver.silver_va_pophealth_encounters", ["patient_id"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 69 in `notebooks/gold/`).
