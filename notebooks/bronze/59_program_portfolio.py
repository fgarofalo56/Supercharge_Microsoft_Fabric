# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Program Portfolio Ingestion
# MAGIC
# MAGIC Ingests synthetic program portfolio data (intake, multi-cloud cost, Fabric capacity usage, monthly budget) into Bronze Delta tables.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/ (from `generate.py --dataset program_portfolio`)
# MAGIC - **Domain:** Program Command Center (synthetic; no real programs, tenants or accounts)
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_program_intake`
# MAGIC - `bronze_program_cloud_cost`
# MAGIC - `bronze_program_fabric_usage`
# MAGIC - `bronze_program_budget`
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
    "bronze_program_intake": StructType([
        StructField("program_id", StringType(), False),
        StructField("name", StringType(), True),
        StructField("sponsor_role", StringType(), True),
        StructField("stage", StringType(), True),
        StructField("start_date", StringType(), True),
        StructField("primary_cloud", StringType(), True),
    ]),
    "bronze_program_cloud_cost": StructType([
        StructField("usage_date", StringType(), False),
        StructField("program_id", StringType(), False),
        StructField("provider", StringType(), True),
        StructField("service", StringType(), True),
        StructField("cost_usd", DoubleType(), True),
    ]),
    "bronze_program_fabric_usage": StructType([
        StructField("usage_date", StringType(), False),
        StructField("workspace_id", StringType(), True),
        StructField("workspace_name", StringType(), True),
        StructField("program_id", StringType(), False),
        StructField("capacity_name", StringType(), True),
        StructField("cu_seconds", DoubleType(), True),
    ]),
    "bronze_program_budget": StructType([
        StructField("program_id", StringType(), False),
        StructField("budget_month", StringType(), False),
        StructField("budget_usd", DoubleType(), True),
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
    null_keys = df_raw.filter(col("program_id").isNull()).count()
    print(f"{name}: {record_count:,} records, {null_keys} null program_id")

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
# MAGIC **Next Step:** Continue to Silver layer (`59_program_portfolio_cleansed.py`).
