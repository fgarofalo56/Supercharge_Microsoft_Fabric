# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Veteran Population Demand Ingestion
# MAGIC
# MAGIC Ingests SYNTHETIC veteran population and service demand (Census ACS-shaped) data into Bronze Delta tables. All data is synthetic. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/va_popdemand/ (from `generate.py --dataset va_popdemand`)
# MAGIC - **Synthetic:** every record is generated for demonstration
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_va_popdemand_population`
# MAGIC - `bronze_va_popdemand_demand`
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


SOURCE_DIR = _get_arg("source_dir", "Files/output/va_popdemand")
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source dir: {SOURCE_DIR}")
print(f"Batch ID: {BATCH_ID}")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schemas
# COMMAND ----------

SCHEMAS = {
    "bronze_va_popdemand_population": StructType([
        StructField("county_id", StringType(), False),
        StructField("county_name", StringType(), True),
        StructField("state", StringType(), True),
        StructField("setting", StringType(), True),
        StructField("fiscal_year", StringType(), True),
        StructField("age_band", StringType(), True),
        StructField("service_era", StringType(), True),
        StructField("veterans_estimate", IntegerType(), True),
        StructField("margin_of_error", IntegerType(), True),
        StructField("reliability", StringType(), True),
    ]),
    "bronze_va_popdemand_demand": StructType([
        StructField("county_id", StringType(), False),
        StructField("fiscal_year", StringType(), True),
        StructField("service_line", StringType(), True),
        StructField("demand_units", IntegerType(), True),
        StructField("capacity_units", IntegerType(), True),
    ]),
}
# COMMAND ----------

# MAGIC %md
# MAGIC ## Read, Check and Write Bronze Tables
# COMMAND ----------

# Natural key per table (null check below).
KEYS = {
    "bronze_va_popdemand_population": "county_id",
    "bronze_va_popdemand_demand": "county_id",
}

BRONZE_TABLES = ['bronze_va_popdemand_population', 'bronze_va_popdemand_demand']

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
# MAGIC **Next Step:** Continue to Silver layer (notebook 89 in `notebooks/silver/`).
