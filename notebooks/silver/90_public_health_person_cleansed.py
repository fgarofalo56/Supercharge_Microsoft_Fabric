# Databricks notebook source

# MAGIC %md
# MAGIC # Silver Layer: Public Health Reporting Cleansing (Person-Level, Synthetic)
# MAGIC
# MAGIC Transforms the Bronze SYNTHETIC person table into a typed, deduplicated Silver table. Still person-level: this table must never be added to a public semantic model.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate on `person_id` (latest ingestion wins)
# MAGIC - Parse `birth_date`; trim text columns
# MAGIC - Drop rows with a missing region, program or diagnosis group, or `months_enrolled` outside 1-12
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_public_health_person`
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

from pyspark.sql.functions import (
    col,
    current_timestamp,
    lit,
    row_number,
    to_date,
    trim,
)
from pyspark.sql.window import Window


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


batch_id = _get_arg("batch_id", datetime.now().strftime("%Y%m%d_%H%M%S"))
print(f"Processing batch: {batch_id}")


# COMMAND ----------

# MAGIC %md
# MAGIC Maintenance helper: `optimize_table` compacts a Delta table and Z-orders only on non-partition columns (Delta rejects Z-ordering on partition columns), and never fails the pipeline.

# COMMAND ----------

def optimize_table(table: str, zorder_cols: list[str] | None = None) -> None:
    """OPTIMIZE a Delta table; Z-order only on non-partition columns (Delta forbids partition columns)."""
    try:
        parts = set(spark.sql(f"DESCRIBE DETAIL {table}").first()["partitionColumns"] or [])
        cols = [c for c in (zorder_cols or []) if c not in parts]
        spark.sql(f"OPTIMIZE {table}" + (f" ZORDER BY ({', '.join(cols)})" if cols else ""))
    except Exception as exc:  # maintenance must never fail the pipeline
        print(f"OPTIMIZE skipped for {table}: {exc}")


def dedupe(df, keys):
    """Keep the latest ingestion per natural key."""
    w = Window.partitionBy(*keys).orderBy(col("_bronze_ingested_at").desc())
    return df.withColumn("_rn", row_number().over(w)).filter(col("_rn") == 1).drop("_rn")


def finish(df):
    return df \
        .withColumn("_silver_timestamp", current_timestamp()) \
        .withColumn("_batch_id", lit(batch_id)) \
        .drop("_bronze_ingested_at", "_bronze_source_file", "_bronze_batch_id", "_bronze_load_date")


def write_silver(df, target_table):
    # Full overwrite keeps reruns idempotent (deduplicated above).
    df.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true") \
        .saveAsTable(target_table)
    print(f"Wrote {spark.table(target_table).count():,} rows to {target_table}")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Person (restricted: lakehouse only)

# COMMAND ----------

df_person = spark.table("lh_bronze.bronze_public_health_person") \
    .filter(col("person_id").isNotNull()) \
    .withColumn("birth_date", to_date("birth_date")) \
    .withColumn("region", trim(col("region"))) \
    .withColumn("program", trim(col("program"))) \
    .withColumn("diagnosis_group", trim(col("diagnosis_group"))) \
    .filter(col("region").isNotNull() & col("program").isNotNull() & col("diagnosis_group").isNotNull()) \
    .filter(col("months_enrolled").between(1, 12))
target_table = "lh_silver.silver_public_health_person"
write_silver(finish(dedupe(df_person, ["person_id"])), target_table)


# COMMAND ----------

optimize_table("lh_silver.silver_public_health_person", ["person_id"])
print("Silver tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to the Gold layer (notebook 90 in `notebooks/gold/`).
