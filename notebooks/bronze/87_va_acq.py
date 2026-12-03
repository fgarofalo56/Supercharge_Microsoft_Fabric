# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Acquisition and Supply Chain Ingestion
# MAGIC
# MAGIC Ingests SYNTHETIC acquisition and supply-chain data into Bronze Delta tables. All data is synthetic. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/va_acquisition/ (from `generate.py --dataset va_acquisition`)
# MAGIC - **Synthetic:** every record is generated for demonstration
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_va_acq_vendors`
# MAGIC - `bronze_va_acq_orders`
# MAGIC - **Format:** Delta Lake
# MAGIC - **Mode:** overwrite (full reload; idempotent reruns)
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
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


SOURCE_DIR = _get_arg("source_dir", "Files/output/va_acquisition")
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source dir: {SOURCE_DIR}")
print(f"Batch ID: {BATCH_ID}")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schemas
# COMMAND ----------

SCHEMAS = {
    "bronze_va_acq_vendors": StructType([
        StructField("vendor_id", StringType(), False),
        StructField("vendor_name", StringType(), True),
        StructField("primary_category", StringType(), True),
        StructField("is_small_business", IntegerType(), True),
        StructField("state", StringType(), True),
    ]),
    "bronze_va_acq_orders": StructType([
        StructField("order_id", StringType(), False),
        StructField("vendor_id", StringType(), True),
        StructField("facility_id", StringType(), True),
        StructField("state", StringType(), True),
        StructField("category", StringType(), True),
        StructField("contract_vehicle", StringType(), True),
        StructField("order_date", StringType(), True),
        StructField("promised_date", StringType(), True),
        StructField("delivered_date", StringType(), True),
        StructField("order_status", StringType(), True),
        StructField("quantity", IntegerType(), True),
        StructField("unit_cost", DoubleType(), True),
        StructField("order_amount", DoubleType(), True),
    ]),
}
# COMMAND ----------

# MAGIC %md
# MAGIC ## Read, Check and Write Bronze Tables
# COMMAND ----------

# Natural key per table (null check below).
KEYS = {
    "bronze_va_acq_vendors": "vendor_id",
    "bronze_va_acq_orders": "order_id",
}

BRONZE_TABLES = ['bronze_va_acq_vendors', 'bronze_va_acq_orders']

# Read with the file's own physical types, then enforce the declared schema by
# casting (a strict read schema fails on int64 -> IntegerType parquet columns).
for name in BRONZE_TABLES:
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

for name in BRONZE_TABLES:
    print(f"lh_bronze.{name}: {spark.table('lh_bronze.' + name).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Silver layer (notebook 87 in `notebooks/silver/`).
