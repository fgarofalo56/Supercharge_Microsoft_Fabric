# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Power BI Activity Ingestion
# MAGIC
# MAGIC Ingests synthetic Power BI activity events and capacity timepoints into Bronze Delta tables.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files
# MAGIC - **Location:** Files/output/ (from `generate.py --dataset pbi_activity`)
# MAGIC - **Domain:** Power BI Usage & Adoption (synthetic; reserved example domains for users, no real tenant data)
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_pbi_activity_events`
# MAGIC - `bronze_pbi_capacity_timepoints`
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
    TimestampType,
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

def _strings(*names):
    return [StructField(n, StringType(), True) for n in names]


SCHEMAS = {
    "bronze_pbi_activity_events": StructType(
        _strings("Id")
        + [StructField("RecordType", IntegerType(), True), StructField("CreationTime", TimestampType(), True)]
        + _strings(
            "Operation", "UserId", "Activity", "ItemName", "WorkSpaceName", "WorkspaceId",
            "CapacityId", "CapacityName", "ArtifactId", "ArtifactKind", "DatasetName",
            "ReportName", "ConsumptionMethod", "DistributionMethod",
        )
        + [StructField("IsSuccess", BooleanType(), True)]
    ),
    "bronze_pbi_capacity_timepoints": StructType(
        [StructField("Timepoint", TimestampType(), True)]
        + _strings("Workspace", "ItemKind", "ItemName", "Operation", "User")
        + [
            StructField("DurationSeconds", DoubleType(), True),
            StructField("TotalCUSeconds", DoubleType(), True),
            StructField("TimepointCUSeconds", DoubleType(), True),
            StructField("ThrottlingSeconds", DoubleType(), True),
            StructField("PctOfBaseCapacity", DoubleType(), True),
        ]
    ),
}
KEY_COLUMNS = {"bronze_pbi_activity_events": "Id", "bronze_pbi_capacity_timepoints": "Timepoint"}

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
    null_keys = df_raw.filter(col(KEY_COLUMNS[name]).isNull()).count()
    print(f"{name}: {record_count:,} records, {null_keys} null {KEY_COLUMNS[name]}")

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
# MAGIC **Next Step:** Continue to Silver layer (notebook 60 in `notebooks/silver/`).
