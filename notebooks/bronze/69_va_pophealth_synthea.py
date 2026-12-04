# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Population Health on Synthea
# MAGIC
# MAGIC Ingests Synthea-derived patients, conditions, encounters, medications and HbA1c lab results (LOINC 4548-4 only) (Synthea is an open-source synthetic patient generator) into Bronze Delta tables.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/ (from `generate.py --dataset va_pophealth`, which converts Synthea CSV output; direct identifiers (SSN, name, address) are dropped at generation)
# MAGIC - **Synthetic:** every row is generated; nothing here is a real record
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_va_pophealth_facilities`
# MAGIC - `bronze_va_pophealth_patients`
# MAGIC - `bronze_va_pophealth_conditions`
# MAGIC - `bronze_va_pophealth_encounters`
# MAGIC - `bronze_va_pophealth_medications`
# MAGIC - `bronze_va_pophealth_hba1c`
# MAGIC - **Format:** Delta Lake
# MAGIC - **Mode:** overwrite (full reload; idempotent reruns)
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

from pyspark.sql.functions import col, current_timestamp, lit
from pyspark.sql.types import (
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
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


SOURCE_DIR = _get_arg("source_dir", "Files/output/va_pophealth")
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source dir: {SOURCE_DIR}")
print(f"Batch ID: {BATCH_ID}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schemas

# COMMAND ----------

TABLES = [
    "bronze_va_pophealth_facilities",
    "bronze_va_pophealth_patients",
    "bronze_va_pophealth_conditions",
    "bronze_va_pophealth_encounters",
    "bronze_va_pophealth_medications",
    "bronze_va_pophealth_hba1c",
]

SCHEMAS = {
    "bronze_va_pophealth_facilities": StructType([
        StructField("facility_id", StringType(), False),
        StructField("facility_name", StringType(), True),
        StructField("facility_type", StringType(), True),
        StructField("network_id", StringType(), True),
        StructField("state", StringType(), True),
    ]),
    "bronze_va_pophealth_patients": StructType([
        StructField("patient_id", StringType(), False),
        StructField("birth_date", StringType(), True),
        StructField("death_date", StringType(), True),
        StructField("gender", StringType(), True),
        StructField("race", StringType(), True),
        StructField("ethnicity", StringType(), True),
        StructField("marital_status", StringType(), True),
        StructField("state", StringType(), True),
        StructField("facility_id", StringType(), True),
    ]),
    "bronze_va_pophealth_conditions": StructType([
        StructField("patient_id", StringType(), False),
        StructField("encounter_id", StringType(), True),
        StructField("start_date", StringType(), True),
        StructField("stop_date", StringType(), True),
        StructField("code", StringType(), True),
        StructField("description", StringType(), True),
    ]),
    "bronze_va_pophealth_encounters": StructType([
        StructField("encounter_id", StringType(), False),
        StructField("patient_id", StringType(), True),
        StructField("start_date", StringType(), True),
        StructField("stop_date", StringType(), True),
        StructField("encounter_class", StringType(), True),
        StructField("code", StringType(), True),
        StructField("description", StringType(), True),
        StructField("reason_description", StringType(), True),
        StructField("total_claim_cost", DoubleType(), True),
    ]),
    "bronze_va_pophealth_medications": StructType([
        StructField("patient_id", StringType(), False),
        StructField("encounter_id", StringType(), True),
        StructField("start_date", StringType(), True),
        StructField("stop_date", StringType(), True),
        StructField("code", StringType(), True),
        StructField("description", StringType(), True),
        StructField("dispenses", IntegerType(), True),
        StructField("total_cost", DoubleType(), True),
        StructField("reason_description", StringType(), True),
    ]),
    "bronze_va_pophealth_hba1c": StructType([
        StructField("patient_id", StringType(), False),
        StructField("observation_date", StringType(), True),
        StructField("code", StringType(), True),
        StructField("value", DoubleType(), True),
        StructField("units", StringType(), True),
    ]),
}

KEY_COLUMNS = {
    "bronze_va_pophealth_facilities": "facility_id",
    "bronze_va_pophealth_patients": "patient_id",
    "bronze_va_pophealth_conditions": "patient_id",
    "bronze_va_pophealth_encounters": "encounter_id",
    "bronze_va_pophealth_medications": "patient_id",
    "bronze_va_pophealth_hba1c": "patient_id",
}

# COMMAND ----------

# MAGIC %md
# MAGIC ## Read, Check and Write Bronze Tables

# COMMAND ----------

# Read with the file's own physical types, then enforce the declared schema by
# casting (a strict read schema fails on int64 -> IntegerType parquet columns).
for name in TABLES:
    schema = SCHEMAS[name]
    source_path = f"{SOURCE_DIR}/{name}.parquet"
    target_table = f"lh_bronze.{name}"

    df_src = spark.read.parquet(source_path)
    df_raw = df_src.select(
        [col(f.name).cast(f.dataType).alias(f.name) for f in schema.fields]
    )
    record_count = df_raw.count()
    null_keys = df_raw.filter(col(KEY_COLUMNS[name]).isNull()).count()
    print(f"{name}: {record_count:,} records, {null_keys} null {KEY_COLUMNS[name]}")

    df_bronze = df_raw \
        .withColumn("_bronze_ingested_at", current_timestamp()) \
        .withColumn("_bronze_source_file", lit(source_path)) \
        .withColumn("_bronze_batch_id", lit(BATCH_ID)) \
        .withColumn("_bronze_load_date", current_timestamp().cast("date"))

    df_bronze.write \
        .format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true") \
        .option("mergeSchema", "true") \
        .partitionBy("_bronze_load_date") \
        .saveAsTable(target_table)
    print(f"Wrote {record_count:,} records to {target_table}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Verify Ingestion

# COMMAND ----------

for name in SCHEMAS:
    print(f"lh_bronze.{name}: {spark.table('lh_bronze.' + name).count():,} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Silver layer (notebook 69 in `notebooks/silver/`).
