# Databricks notebook source

# MAGIC %md
# MAGIC # Bronze Layer: EHR Go-Live Operations Ingestion
# MAGIC
# MAGIC Ingests SYNTHETIC go-live sites, help-desk tickets and monthly adoption records into Bronze Delta tables.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/va_ehr/ (from `generate.py --dataset va_ehr`)
# MAGIC - **Domain:** VA Health Access (EHR modernization go-live operations)
# MAGIC - **Synthetic:** every row is generated; sites, waves, dates and tickets are invented and no real facility or schedule is represented
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_va_ehr_sites`
# MAGIC - `bronze_va_ehr_tickets`
# MAGIC - `bronze_va_ehr_adoption`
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
    BooleanType,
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


SOURCE_DIR = _get_arg("source_dir", "Files/output/va_ehr")
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source dir: {SOURCE_DIR}")
print(f"Batch ID: {BATCH_ID}")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schemas

# COMMAND ----------

SCHEMAS = {
    "bronze_va_ehr_sites": StructType([
        StructField("site_id", StringType(), False),
        StructField("site_name", StringType(), True),
        StructField("network_id", StringType(), True),
        StructField("state", StringType(), True),
        StructField("wave", StringType(), True),
        StructField("go_live_date", StringType(), True),
        StructField("user_count", IntegerType(), True),
    ]),
    "bronze_va_ehr_tickets": StructType([
        StructField("ticket_id", StringType(), False),
        StructField("site_id", StringType(), True),
        StructField("opened_date", StringType(), True),
        StructField("category", StringType(), True),
        StructField("severity", StringType(), True),
        StructField("resolved", BooleanType(), True),
        StructField("hours_to_resolve", DoubleType(), True),
    ]),
    "bronze_va_ehr_adoption": StructType([
        StructField("record_id", StringType(), False),
        StructField("site_id", StringType(), True),
        StructField("month", StringType(), True),
        StructField("users_total", IntegerType(), True),
        StructField("users_trained", IntegerType(), True),
        StructField("active_users", IntegerType(), True),
        StructField("downtime_minutes", IntegerType(), True),
    ]),
}

TABLES = [
    "bronze_va_ehr_sites",
    "bronze_va_ehr_tickets",
    "bronze_va_ehr_adoption",
]

# Natural key checked for nulls per table.
KEYS = {
    "bronze_va_ehr_sites": "site_id",
    "bronze_va_ehr_tickets": "ticket_id",
    "bronze_va_ehr_adoption": "record_id",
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
# MAGIC **Next Step:** Continue to the Silver layer (notebook 81 in `notebooks/silver/`).
