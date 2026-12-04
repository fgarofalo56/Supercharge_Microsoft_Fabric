# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: Energy AMI Meter Readings
# MAGIC
# MAGIC This notebook ingests raw AMI (Advanced Metering Infrastructure) smart meter
# MAGIC readings into the Bronze layer for a regional electric utility.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files from AMI head-end export
# MAGIC - **Location:** Files/output/bronze_energy_meters.parquet (+ bronze_energy_outage_events.parquet)
# MAGIC - **Volume:** ~115M records/day (1.2M meters x 96 intervals)
# MAGIC
# MAGIC ## Target
# MAGIC - **Table:** bronze_energy_meters
# MAGIC - **Format:** Delta Lake
# MAGIC - **Mode:** Overwrite (full refresh per run so demo reruns are idempotent)
# MAGIC - **Compliance:** NERC CIP audit trail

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
    to_timestamp,
)
from pyspark.sql.types import (
    BooleanType,
    LongType,
    DoubleType,
    StringType,
    StructField,
    StructType,
    TimestampType,
)

# Configuration
SOURCE_PATH = "Files/output/bronze_energy_meters.parquet"
TARGET_TABLE = "lh_bronze.bronze_energy_meters"
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")
CHECKPOINT_PATH = "Files/checkpoints/energy_meters"

print(f"Source: {SOURCE_PATH}")
print(f"Target: {TARGET_TABLE}")
print(f"Batch ID: {BATCH_ID}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schema

# COMMAND ----------

meter_schema = StructType([
    StructField("meter_id", StringType(), False),
    StructField("reading_timestamp", StringType(), False),
    StructField("kwh_delivered", DoubleType(), True),
    StructField("kwh_received", DoubleType(), True),
    StructField("voltage_a", DoubleType(), True),
    StructField("power_factor", DoubleType(), True),
    StructField("demand_kw", DoubleType(), True),
    StructField("tamper_flag", BooleanType(), True),
    StructField("read_quality", StringType(), True),
    StructField("rate_class", StringType(), True),
    StructField("district", StringType(), True),
    StructField("feeder_id", StringType(), True),
    StructField("lat", DoubleType(), True),
    StructField("lon", DoubleType(), True),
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

df_raw = conform(spark.read.parquet(SOURCE_PATH), meter_schema)

record_count = df_raw.count()
print(f"Records read: {record_count:,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Add Ingestion Metadata

# COMMAND ----------

df_bronze = df_raw \
    .withColumn("reading_timestamp", to_timestamp(col("reading_timestamp"))) \
    .withColumn("_fabric_ingested_at", current_timestamp()) \
    .withColumn("_fabric_batch_id", lit(BATCH_ID)) \
    .withColumn("_fabric_source_file", input_file_name()) \
    .withColumn("_fabric_notebook", lit("55_energy_meters"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Data Quality Checks (Pre-Write)

# COMMAND ----------

null_meter_ids = df_bronze.filter(col("meter_id").isNull()).count()
null_timestamps = df_bronze.filter(col("reading_timestamp").isNull()).count()
negative_kwh = df_bronze.filter(col("kwh_delivered") < 0).count()

print(f"Null meter_ids: {null_meter_ids}")
print(f"Null timestamps: {null_timestamps}")
print(f"Negative kWh: {negative_kwh}")

if null_meter_ids > 0 or null_timestamps > 0:
    print("WARNING: Null key fields detected - records will be quarantined")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Write to Bronze Delta Table

# COMMAND ----------

# Quarantine bad records
df_good = df_bronze.filter(
    col("meter_id").isNotNull() & col("reading_timestamp").isNotNull()
)
df_quarantine = df_bronze.filter(
    col("meter_id").isNull() | col("reading_timestamp").isNull()
)

# Write good records
df_good.write \
    .format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(TARGET_TABLE)

# Write quarantine
if df_quarantine.count() > 0:
    df_quarantine.write \
        .format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true") \
        .saveAsTable("lh_bronze.bronze_energy_meters_quarantine")

print(f"Written {df_good.count():,} records to {TARGET_TABLE}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Ingest Outage Events
# MAGIC
# MAGIC Gold reliability indices (SAIDI/SAIFI) read `bronze_energy_outage_events`.

# COMMAND ----------

OUTAGE_SOURCE_PATH = "Files/output/bronze_energy_outage_events.parquet"
OUTAGE_TABLE = "lh_bronze.bronze_energy_outage_events"

outage_schema = StructType([
    StructField("event_id", StringType(), False),
    StructField("feeder_id", StringType(), True),
    StructField("substation_id", StringType(), True),
    StructField("district", StringType(), True),
    StructField("start_datetime", StringType(), True),
    StructField("restore_datetime", StringType(), True),
    StructField("duration_minutes", DoubleType(), True),
    StructField("cause_code", StringType(), True),
    StructField("cause_description", StringType(), True),
    StructField("customers_affected", LongType(), True),
    StructField("equipment_failed", StringType(), True),
    StructField("weather_related", BooleanType(), True),
    StructField("major_event", BooleanType(), True),
])

df_outages = (
    conform(spark.read.parquet(OUTAGE_SOURCE_PATH), outage_schema)
    .withColumn("_fabric_ingested_at", current_timestamp())
    .withColumn("_fabric_batch_id", lit(BATCH_ID))
)

df_outages.write \
    .format("delta") \
    .mode("overwrite") \
    .option("overwriteSchema", "true") \
    .saveAsTable(OUTAGE_TABLE)

print(f"Written {spark.table(OUTAGE_TABLE).count():,} outage events to {OUTAGE_TABLE}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Post-Write Validation

# COMMAND ----------

total = spark.table(TARGET_TABLE).count()
print(f"Total records in {TARGET_TABLE}: {total:,}")

# NERC CIP audit log entry
audit_entry = {
    "timestamp": datetime.now().isoformat(),
    "notebook": "55_energy_meters",
    "operation": "BRONZE_INGEST",
    "table": TARGET_TABLE,
    "records_written": df_good.count(),
    "records_quarantined": df_quarantine.count() if df_quarantine.count() > 0 else 0,
    "batch_id": BATCH_ID,
}
print(f"NERC CIP Audit: {audit_entry}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Checkpoint for Incremental Loading

# COMMAND ----------

# Save watermark for next incremental load
try:
    max_ts = df_good.selectExpr("max(reading_timestamp) as max_ts").collect()[0]["max_ts"]
    mssparkutils.fs.put(
        f"{CHECKPOINT_PATH}/watermark.txt",
        str(max_ts),
        True
    )
    print(f"Watermark saved: {max_ts}")
except Exception as e:
    print(f"Watermark save skipped (first run or local): {e}")
