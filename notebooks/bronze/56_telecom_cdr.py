# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Telecom CDR Ingestion
# MAGIC
# MAGIC Ingests raw Call Detail Records (CDR/xDR) into the Bronze layer for a
# MAGIC regional wireless carrier with 3.5M subscribers and 8,000 cell sites.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files (CDR feed)
# MAGIC - **Location:** Files/output/ (bronze_telecom_cdr, _cell_sites, _subscribers parquet)
# MAGIC - **Volume:** ~50K events/sec peak
# MAGIC
# MAGIC ## Target
# MAGIC - **Table:** bronze_telecom_cdr
# MAGIC - **Format:** Delta Lake
# MAGIC - **Mode:** Overwrite (idempotent reruns)
# MAGIC
# MAGIC ## Compliance
# MAGIC - CPNI (47 CFR 64.2001-2009): raw subscriber data, restricted access
# MAGIC - GDPR: EU roaming records flagged for residency controls

# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC - `docs/features/real-time-intelligence.md`
# MAGIC
# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration

# COMMAND ----------

from datetime import datetime

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col,
    current_timestamp,
    input_file_name,
    lit,
)
from pyspark.sql.types import (
    DoubleType,
    IntegerType,
    LongType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

# Configuration
SOURCE_PATH = "Files/output/bronze_telecom_cdr.parquet"
TARGET_TABLE = "lh_bronze.bronze_telecom_cdr"
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")
CHECKPOINT_PATH = "Files/checkpoints/bronze_telecom_cdr"

print(f"Source: {SOURCE_PATH}")
print(f"Target: {TARGET_TABLE}")
print(f"Batch ID: {BATCH_ID}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schema

# COMMAND ----------

cdr_schema = StructType([
    StructField("cdr_id", StringType(), False),
    StructField("subscriber_id", StringType(), False),
    StructField("call_type", StringType(), False),
    StructField("start_dt", StringType(), False),
    StructField("duration_sec", IntegerType(), True),
    StructField("bytes_up", LongType(), True),
    StructField("bytes_down", LongType(), True),
    StructField("cell_id", StringType(), True),
    StructField("sector", StringType(), True),
    StructField("rat_type", StringType(), True),
    StructField("rated_amount", DoubleType(), True),
    StructField("_ingested_at", StringType(), True),
    StructField("_source", StringType(), True),
    StructField("_batch_id", StringType(), True),
])

# COMMAND ----------

# MAGIC %md
# MAGIC ## Conform Helper
# MAGIC
# MAGIC The generators write parquet via pandas (int64, double, ISO-string dates), and Spark refuses to
# MAGIC narrow those with a read schema. So we read the file's own schema, then select and cast to the
# MAGIC declared StructType (the contract). Missing declared columns become typed nulls with a warning.

# COMMAND ----------

def conform(df, schema):
    """Select and cast columns of df to the declared schema, in order."""
    missing = [f.name for f in schema.fields if f.name not in df.columns]
    if missing:
        print(f"WARNING: declared columns absent from source, filled with NULL: {missing}")
    return df.select(
        [
            (col(f.name) if f.name in df.columns else lit(None)).cast(f.dataType).alias(f.name)
            for f in schema.fields
        ]
    )

# COMMAND ----------

# MAGIC %md
# MAGIC ## Read Source Data

# COMMAND ----------

df_raw = conform(spark.read.parquet(SOURCE_PATH), cdr_schema)

record_count = df_raw.count()
print(f"Records read: {record_count:,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Add Bronze Metadata

# COMMAND ----------

df_bronze = df_raw \
    .withColumn("_bronze_ingested_at", current_timestamp()) \
    .withColumn("_bronze_batch_id", lit(BATCH_ID)) \
    .withColumn("_bronze_source_file", input_file_name())

# COMMAND ----------

# MAGIC %md
# MAGIC ## Data Quality Checks (Pre-Write)

# COMMAND ----------

null_cdr_id = df_bronze.filter(col("cdr_id").isNull()).count()
null_subscriber = df_bronze.filter(col("subscriber_id").isNull()).count()
null_call_type = df_bronze.filter(col("call_type").isNull()).count()

print(f"Null cdr_id:        {null_cdr_id}")
print(f"Null subscriber_id: {null_subscriber}")
print(f"Null call_type:     {null_call_type}")

if null_cdr_id > 0 or null_subscriber > 0:
    print("WARNING: Null values in required fields detected")

# Call type distribution
print("\nCall type distribution:")
df_bronze.groupBy("call_type").count().orderBy("call_type").show()

# COMMAND ----------

# MAGIC %md
# MAGIC ## Write to Bronze Delta Table

# COMMAND ----------

df_bronze.write \
    .format("delta") \
    .mode("overwrite") \
    .option("mergeSchema", "true") \
    .saveAsTable(TARGET_TABLE)

final_count = spark.table(TARGET_TABLE).count()
print(f"Total records in {TARGET_TABLE}: {final_count:,}")
print(f"Batch {BATCH_ID} complete: {record_count:,} records written")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Reference Data (subscribers + cell sites)
# MAGIC
# MAGIC Silver enriches CDRs with `bronze_telecom_subscribers` and `bronze_telecom_cell_sites`.

# COMMAND ----------

REFERENCE_SOURCES = {
    "Files/output/bronze_telecom_subscribers.parquet": "lh_bronze.bronze_telecom_subscribers",
    "Files/output/bronze_telecom_cell_sites.parquet": "lh_bronze.bronze_telecom_cell_sites",
}

for src, target in REFERENCE_SOURCES.items():
    (
        spark.read.parquet(src)
        .withColumn("_bronze_ingested_at", current_timestamp())
        .withColumn("_bronze_batch_id", lit(BATCH_ID))
        .write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target)
    )
    print(f"{target}: {spark.table(target).count():,} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ## CPNI Access Logging
# MAGIC
# MAGIC Log this ingestion event for CPNI audit trail.

# COMMAND ----------

from pyspark.sql import Row

audit_record = Row(
    event_type="BRONZE_INGESTION",
    table_name=TARGET_TABLE,
    batch_id=BATCH_ID,
    record_count=record_count,
    timestamp=datetime.now().isoformat(),
    user=mssparkutils.credentials.getCurrentUser() if hasattr(mssparkutils, 'credentials') else "notebook_user",
    contains_cpni=True,
)
print(f"CPNI Audit: {audit_record}")
