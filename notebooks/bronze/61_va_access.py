# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Facility Access Ingestion
# MAGIC
# MAGIC Ingests a facility dimension and SYNTHETIC monthly access metrics into Bronze Delta tables.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/ (from `generate.py --dataset va_access`; requires the `VA_FACILITIES_CSV` environment variable at generation time)
# MAGIC - **Domain:** Veteran Access Explorer
# MAGIC - **Synthetic:** facility locations come from the supplied CSV; the access metrics (wait days, access score, appointment volume) are generated and are NOT real measurements
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_va_facilities`
# MAGIC - `bronze_va_access_metrics`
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


SOURCE_DIR = _get_arg("source_dir", "Files/output")
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source dir: {SOURCE_DIR}")
print(f"Batch ID: {BATCH_ID}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schemas

# COMMAND ----------

SCHEMAS = {
    "bronze_va_facilities": StructType([
        StructField("facility_id", StringType(), False),
        StructField("facility_name", StringType(), True),
        StructField("latitude", DoubleType(), True),
        StructField("longitude", DoubleType(), True),
        StructField("city", StringType(), True),
        StructField("state", StringType(), True),
        StructField("facility_type", StringType(), True),
    ]),
    "bronze_va_access_metrics": StructType([
        StructField("facility_id", StringType(), False),
        StructField("metric_month", StringType(), False),
        StructField("avg_wait_days_new", DoubleType(), True),
        StructField("avg_wait_days_established", DoubleType(), True),
        StructField("access_score", DoubleType(), True),
        StructField("appointment_volume", IntegerType(), True),
        StructField("is_synthetic", BooleanType(), True),
    ]),
}

# COMMAND ----------

# MAGIC %md
# MAGIC ## Read, Check and Write Bronze Tables

# COMMAND ----------

# Read with the file's own physical types, then enforce the declared schema by
# casting (a strict read schema fails on int64 -> IntegerType parquet columns).
for name, schema in SCHEMAS.items():
    source_path = f"{SOURCE_DIR}/{name}.parquet"
    target_table = f"lh_bronze.{name}"

    df_src = spark.read.parquet(source_path)
    df_raw = df_src.select(
        [col(f.name).cast(f.dataType).alias(f.name) for f in schema.fields]
    )
    record_count = df_raw.count()
    null_keys = df_raw.filter(col("facility_id").isNull()).count()
    print(f"{name}: {record_count:,} records, {null_keys} null facility_id")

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
# MAGIC **Next Step:** Continue to Silver layer (notebook 61 in `notebooks/silver/`).
