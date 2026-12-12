# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Claims Document Intelligence Ingestion
# MAGIC
# MAGIC Ingests the SYNTHETIC claim-form ground truth and the field extraction (simulated, or written by the live Document Intelligence extractor) into Bronze Delta tables.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/va_claimsdi/ (from `generate.py --dataset va_claimsdi`, or the extraction parquet uploaded by `scripts/va_ai/doc_intel_extract.py --upload`)
# MAGIC - **Domain:** VA claims document intelligence
# MAGIC - **Synthetic:** every form, veteran name and file number is invented; the extraction is either a simulation with OCR-style noise or a live extraction of the synthetic PDFs
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_va_claimsdi_ground_truth` (one row per form)
# MAGIC - `bronze_va_claimsdi_extracted` (long shape: doc_id, field_name, value, confidence, page)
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


SOURCE_DIR = _get_arg("source_dir", "Files/output/va_claimsdi")
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source dir: {SOURCE_DIR}")
print(f"Batch ID: {BATCH_ID}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schemas

# COMMAND ----------

SCHEMAS = {
    "bronze_va_claimsdi_ground_truth": StructType([
        StructField("doc_id", StringType(), False),
        StructField("claim_id", StringType(), True),
        StructField("veteran_name", StringType(), True),
        StructField("file_number", StringType(), True),
        StructField("claim_type", StringType(), True),
        StructField("date_received", StringType(), True),
        StructField("conditions_claimed", StringType(), True),
        StructField("service_branch", StringType(), True),
        StructField("service_era", StringType(), True),
        StructField("processing_center", StringType(), True),
        StructField("signature_date", StringType(), True),
    ]),
    "bronze_va_claimsdi_extracted": StructType([
        StructField("doc_id", StringType(), False),
        StructField("field_name", StringType(), False),
        StructField("value", StringType(), True),
        StructField("confidence", DoubleType(), True),
        StructField("page", IntegerType(), True),
    ]),
}

# COMMAND ----------

# MAGIC %md
# MAGIC ## Read, Check and Write Bronze Tables

# COMMAND ----------

# Read with the file's own physical types, then enforce the declared schema by
# casting (a strict read schema fails on int64 -> IntegerType parquet columns).
TABLES = ["bronze_va_claimsdi_ground_truth", "bronze_va_claimsdi_extracted"]
for name in TABLES:
    schema = SCHEMAS[name]
    source_path = f"{SOURCE_DIR}/{name}.parquet"
    target_table = f"lh_bronze.{name}"

    df_src = spark.read.parquet(source_path)
    df_raw = df_src.select(
        [col(f.name).cast(f.dataType).alias(f.name) for f in schema.fields]
    )
    record_count = df_raw.count()
    null_keys = df_raw.filter(col("doc_id").isNull()).count()
    print(f"{name}: {record_count:,} records, {null_keys} null doc_id")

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
# MAGIC **Next Step:** Continue to Silver layer (notebook 62 in `notebooks/silver/`).
