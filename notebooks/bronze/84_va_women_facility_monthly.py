# Databricks notebook source

# MAGIC %md
# MAGIC # Bronze Layer: Women Veterans Health Ingestion
# MAGIC
# MAGIC Ingests SYNTHETIC facilities and facility-month women veterans health counts into Bronze Delta tables.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/va_women/ (from `generate.py --dataset va_women`)
# MAGIC - **Domain:** VA Health Programs (women veterans health, facility-level aggregates)
# MAGIC - **Synthetic:** every row is generated; only facility-month aggregate counts exist; there are no person-level rows
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_va_women_facilities`
# MAGIC - `bronze_va_women_facility_monthly`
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


SOURCE_DIR = _get_arg("source_dir", "Files/output/va_women")
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source dir: {SOURCE_DIR}")
print(f"Batch ID: {BATCH_ID}")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schemas

# COMMAND ----------

SCHEMAS = {
    "bronze_va_women_facilities": StructType([
        StructField("facility_id", StringType(), False),
        StructField("facility_name", StringType(), True),
        StructField("facility_type", StringType(), True),
        StructField("network_id", StringType(), True),
        StructField("state", StringType(), True),
        StructField("city", StringType(), True),
        StructField("latitude", DoubleType(), True),
        StructField("longitude", DoubleType(), True),
    ]),
    "bronze_va_women_facility_monthly": StructType([
        StructField("record_id", StringType(), False),
        StructField("facility_id", StringType(), True),
        StructField("month", StringType(), True),
        StructField("enrolled_women_veterans", IntegerType(), True),
        StructField("wh_pcp_count", IntegerType(), True),
        StructField("women_with_wh_pcp", IntegerType(), True),
        StructField("maternity_referrals", IntegerType(), True),
        StructField("maternity_coordinated_7d", IntegerType(), True),
        StructField("mammography_eligible", IntegerType(), True),
        StructField("mammography_screened", IntegerType(), True),
    ]),
}

TABLES = [
    "bronze_va_women_facilities",
    "bronze_va_women_facility_monthly",
]

# Natural key checked for nulls per table.
KEYS = {
    "bronze_va_women_facilities": "facility_id",
    "bronze_va_women_facility_monthly": "record_id",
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
# MAGIC **Next Step:** Continue to the Silver layer (notebook 84 in `notebooks/silver/`).
