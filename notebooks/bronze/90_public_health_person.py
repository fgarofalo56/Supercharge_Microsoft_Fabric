# Databricks notebook source

# MAGIC %md
# MAGIC # Bronze Layer: Public Health Reporting (Person-Level, Synthetic)
# MAGIC
# MAGIC Ingests SYNTHETIC person-level records for a fictional federal public health reporting program into a Bronze Delta table.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet file
# MAGIC - **Location:** Files/output/public_health_reporting/ (from `generate.py --dataset public_health_reporting`)
# MAGIC - **Synthetic:** every row is generated. SSNs are 900-series (never issued), card numbers are the card industry's published test numbers, emails are at example.com. Nothing here describes a real person.
# MAGIC - **Sensitivity:** this table is person-level. It stays in the lakehouse; the public model never contains it.
# MAGIC
# MAGIC ## Targets
# MAGIC - `bronze_public_health_person`
# MAGIC - **Format:** Delta Lake
# MAGIC - **Mode:** overwrite (full reload; idempotent reruns)
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/use-cases/governance/public-health-safe-sharing.md`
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


SOURCE_DIR = _get_arg("source_dir", "Files/output/public_health_reporting")
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source dir: {SOURCE_DIR}")
print(f"Batch ID: {BATCH_ID}")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Define Schema

# COMMAND ----------

SCHEMAS = {
    "bronze_public_health_person": StructType([
        StructField("person_id", StringType(), False),
        StructField("first_name", StringType(), True),
        StructField("last_name", StringType(), True),
        StructField("ssn", StringType(), True),
        StructField("birth_date", StringType(), True),
        StructField("email", StringType(), True),
        StructField("street_address", StringType(), True),
        StructField("program", StringType(), True),
        StructField("diagnosis_group", StringType(), True),
        StructField("region", StringType(), True),
        StructField("months_enrolled", IntegerType(), True),
        StructField("payment_card_number", StringType(), True),
        StructField("card_type", StringType(), True),
        StructField("card_expiry", StringType(), True),
        StructField("record_hash", StringType(), True),
    ]),
}

TABLES = ["bronze_public_health_person"]

# Natural key checked for nulls per table.
KEYS = {"bronze_public_health_person": "person_id"}


# COMMAND ----------

# MAGIC %md
# MAGIC ## Read, Check and Write Bronze Table

# COMMAND ----------

# Read with the file's own physical types, then enforce the declared schema by
# casting (a strict read schema fails on int64 -> IntegerType parquet columns).
for name in TABLES:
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

for name in TABLES:
    print(f"lh_bronze.{name}: {spark.table('lh_bronze.' + name).count():,} rows")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to the Silver layer (notebook 90 in `notebooks/silver/`).
