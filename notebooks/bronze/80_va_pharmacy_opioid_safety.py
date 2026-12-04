# Databricks notebook source

# MAGIC %md
# MAGIC # Bronze Layer: Pharmacy Opioid Safety Ingestion
# MAGIC
# MAGIC Ingests SYNTHETIC facilities, facility-month fill counts by channel and facility-month opioid safety counts into Bronze Delta tables.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/va_pharmacy/ (from `generate.py --dataset va_pharmacy`)
# MAGIC - **Domain:** VA Health Access (pharmacy, opioid safety, facility-level aggregates)
# MAGIC - **Synthetic:** every row is generated; only facility-month aggregate counts exist; there are no prescriber or patient rows
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_va_pharmacy_facilities`
# MAGIC - `bronze_va_pharmacy_opioid_safety`
# MAGIC - `bronze_va_pharmacy_fills`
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


SOURCE_DIR = _get_arg("source_dir", "Files/output/va_pharmacy")
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source dir: {SOURCE_DIR}")
print(f"Batch ID: {BATCH_ID}")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schemas

# COMMAND ----------

SCHEMAS = {
    "bronze_va_pharmacy_facilities": StructType([
        StructField("facility_id", StringType(), False),
        StructField("facility_name", StringType(), True),
        StructField("facility_type", StringType(), True),
        StructField("network_id", StringType(), True),
        StructField("state", StringType(), True),
        StructField("city", StringType(), True),
        StructField("latitude", DoubleType(), True),
        StructField("longitude", DoubleType(), True),
    ]),
    "bronze_va_pharmacy_opioid_safety": StructType([
        StructField("record_id", StringType(), False),
        StructField("facility_id", StringType(), True),
        StructField("month", StringType(), True),
        StructField("opioid_patients", IntegerType(), True),
        StructField("high_dose_patients", IntegerType(), True),
        StructField("naloxone_coprescribed", IntegerType(), True),
        StructField("benzo_concurrent", IntegerType(), True),
    ]),
    "bronze_va_pharmacy_fills": StructType([
        StructField("record_id", StringType(), False),
        StructField("facility_id", StringType(), True),
        StructField("month", StringType(), True),
        StructField("channel", StringType(), True),
        StructField("fills", IntegerType(), True),
        StructField("days_supply_total", IntegerType(), True),
        StructField("opioid_fills", IntegerType(), True),
    ]),
}

TABLES = [
    "bronze_va_pharmacy_facilities",
    "bronze_va_pharmacy_opioid_safety",
    "bronze_va_pharmacy_fills",
]

# Natural key checked for nulls per table.
KEYS = {
    "bronze_va_pharmacy_facilities": "facility_id",
    "bronze_va_pharmacy_opioid_safety": "record_id",
    "bronze_va_pharmacy_fills": "record_id",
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
    null_keys = df_raw.filter(col(KEYS[name]).isNull()).count()
    print(f"{name}: {record_count:,} records, {null_keys} null {KEYS[name]}")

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

for name in TABLES:
    print(f"lh_bronze.{name}: {spark.table('lh_bronze.' + name).count():,} rows")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to the Silver layer (notebook 80 in `notebooks/silver/`).
