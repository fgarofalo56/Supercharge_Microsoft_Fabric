# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Budget Execution Ingestion
# MAGIC
# MAGIC Ingests SYNTHETIC budget-execution data (enacted budget, monthly obligations and outlays by appropriation account / program activity / object class, and an award-level sample) into Bronze Delta tables.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/va_budget/ (from `generate.py --dataset va_budget`)
# MAGIC - **Domain:** VA enterprise financial management
# MAGIC - **Synthetic:** the shape mirrors public spending data, but every account title, recipient and dollar amount is invented
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_va_budget_appropriations` (enacted budget per account per fiscal year)
# MAGIC - `bronze_va_budget_transactions` (monthly obligations and outlays)
# MAGIC - `bronze_va_budget_awards` (contract and grant award sample)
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


SOURCE_DIR = _get_arg("source_dir", "Files/output/va_budget")
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source dir: {SOURCE_DIR}")
print(f"Batch ID: {BATCH_ID}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schemas

# COMMAND ----------

SCHEMAS = {
    "bronze_va_budget_appropriations": StructType([
        StructField("account_id", StringType(), False),
        StructField("account_title", StringType(), True),
        StructField("administration", StringType(), True),
        StructField("fiscal_year", StringType(), False),
        StructField("enacted_budget", DoubleType(), True),
    ]),
    "bronze_va_budget_transactions": StructType([
        StructField("account_id", StringType(), False),
        StructField("account_title", StringType(), True),
        StructField("program_activity", StringType(), True),
        StructField("object_class_code", StringType(), True),
        StructField("object_class_name", StringType(), True),
        StructField("fiscal_year", StringType(), True),
        StructField("fiscal_quarter", StringType(), True),
        StructField("period_month", StringType(), True),
        StructField("obligations", DoubleType(), True),
        StructField("outlays", DoubleType(), True),
    ]),
    "bronze_va_budget_awards": StructType([
        StructField("award_id", StringType(), False),
        StructField("award_type", StringType(), True),
        StructField("recipient_name", StringType(), True),
        StructField("recipient_state", StringType(), True),
        StructField("account_id", StringType(), True),
        StructField("account_title", StringType(), True),
        StructField("object_class_code", StringType(), True),
        StructField("award_description", StringType(), True),
        StructField("action_date", StringType(), True),
        StructField("fiscal_year", StringType(), True),
        StructField("fiscal_quarter", StringType(), True),
        StructField("obligated_amount", DoubleType(), True),
    ]),
}

# COMMAND ----------

# MAGIC %md
# MAGIC ## Read, Check and Write Bronze Tables

# COMMAND ----------

# Read with the file's own physical types, then enforce the declared schema by
# casting (a strict read schema fails on type-width mismatches in parquet).
TABLES = [
    "bronze_va_budget_appropriations",
    "bronze_va_budget_transactions",
    "bronze_va_budget_awards",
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
# MAGIC **Next Step:** Continue to Silver layer (notebook 71 in `notebooks/silver/`).
