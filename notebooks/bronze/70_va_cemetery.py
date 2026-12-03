# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Cemetery Operations Ingestion
# MAGIC
# MAGIC Ingests SYNTHETIC national-cemetery operations data (invented cemeteries, interments, headstone/marker orders and grounds audits) into Bronze Delta tables.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/va_cemetery/ (from `generate.py --dataset va_cemetery`)
# MAGIC - **Domain:** VA memorial affairs
# MAGIC - **Synthetic:** every cemetery name, interment and score is invented; nothing describes a real cemetery or person
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_va_cemetery_cemeteries` (one row per invented cemetery, with capacity)
# MAGIC - `bronze_va_cemetery_interments` (one row per interment)
# MAGIC - `bronze_va_cemetery_marker_orders` (headstone/marker orders and days to set)
# MAGIC - `bronze_va_cemetery_grounds_audits` (quarterly grounds condition scores)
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


SOURCE_DIR = _get_arg("source_dir", "Files/output/va_cemetery")
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source dir: {SOURCE_DIR}")
print(f"Batch ID: {BATCH_ID}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schemas

# COMMAND ----------

SCHEMAS = {
    "bronze_va_cemetery_cemeteries": StructType([
        StructField("cemetery_id", StringType(), False),
        StructField("cemetery_name", StringType(), True),
        StructField("state", StringType(), True),
        StructField("latitude", DoubleType(), True),
        StructField("longitude", DoubleType(), True),
        StructField("total_plots", IntegerType(), True),
        StructField("plots_remaining", IntegerType(), True),
        StructField("annual_interment_pace", IntegerType(), True),
        StructField("years_to_closure", DoubleType(), True),
        StructField("is_busy_site", BooleanType(), True),
    ]),
    "bronze_va_cemetery_interments": StructType([
        StructField("interment_id", StringType(), False),
        StructField("cemetery_id", StringType(), True),
        StructField("request_date", StringType(), True),
        StructField("interment_date", StringType(), True),
        StructField("interment_type", StringType(), True),
        StructField("scheduling_lead_days", IntegerType(), True),
        StructField("service_branch", StringType(), True),
        StructField("service_era", StringType(), True),
    ]),
    "bronze_va_cemetery_marker_orders": StructType([
        StructField("order_id", StringType(), False),
        StructField("interment_id", StringType(), True),
        StructField("cemetery_id", StringType(), True),
        StructField("marker_type", StringType(), True),
        StructField("order_date", StringType(), True),
        StructField("set_date", StringType(), True),
        StructField("days_to_set", IntegerType(), True),
        StructField("order_status", StringType(), True),
    ]),
    "bronze_va_cemetery_grounds_audits": StructType([
        StructField("audit_id", StringType(), False),
        StructField("cemetery_id", StringType(), True),
        StructField("audit_date", StringType(), True),
        StructField("height_alignment_score", DoubleType(), True),
        StructField("cleanliness_score", DoubleType(), True),
        StructField("sections_inspected", IntegerType(), True),
    ]),
}

# COMMAND ----------

# MAGIC %md
# MAGIC ## Read, Check and Write Bronze Tables

# COMMAND ----------

# Read with the file's own physical types, then enforce the declared schema by
# casting (a strict read schema fails on int64 -> IntegerType parquet columns).
TABLES = [
    "bronze_va_cemetery_cemeteries",
    "bronze_va_cemetery_interments",
    "bronze_va_cemetery_marker_orders",
    "bronze_va_cemetery_grounds_audits",
]
for name in TABLES:
    schema = SCHEMAS[name]
    source_path = f"{SOURCE_DIR}/{name}.parquet"
    target_table = f"lh_bronze.{name}"

    df_src = spark.read.parquet(source_path)
    df_raw = df_src.select(
        [col(f.name).cast(f.dataType).alias(f.name) for f in schema.fields]
    )
    record_count = df_raw.count()
    key_col = schema.fields[0].name
    null_keys = df_raw.filter(col(key_col).isNull()).count()
    print(f"{name}: {record_count:,} records, {null_keys} null {key_col}")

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
# MAGIC **Next Step:** Continue to Silver layer (notebook 70 in `notebooks/silver/`).
