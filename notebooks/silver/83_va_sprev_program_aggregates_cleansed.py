# Databricks notebook source

# MAGIC %md
# MAGIC # Silver Layer: Suicide Prevention Program Aggregates Cleansing
# MAGIC
# MAGIC Transforms Bronze SYNTHETIC facility and network monthly aggregates into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate facilities and both monthly aggregate tables on their record ids
# MAGIC - Parse month dates; drop negative counts and null keys
# MAGIC - Drop rows where completed safety plans or on-time follow-ups exceed the number due
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_sprev_facilities`, `silver_va_sprev_facility_monthly`, `silver_va_sprev_network_monthly`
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

from pyspark.sql.functions import (
    col,
    current_timestamp,
    lit,
    row_number,
    to_date,
    trim,
    trunc,
    upper,
    when,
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
# MAGIC ## Facilities

# COMMAND ----------

df_facilities = spark.table("lh_bronze.bronze_va_sprev_facilities") \
    .filter(col("facility_id").isNotNull()) \
    .filter(col("latitude").between(-90, 90) & col("longitude").between(-180, 180)) \
    .withColumn("facility_label", trim(col("facility_label"))) \
    .withColumn("city", trim(col("city"))) \
    .withColumn("state", trim(upper(col("state"))))
target_table = "lh_silver.silver_va_sprev_facilities"
write_silver(finish(dedupe(df_facilities, ["facility_id"])), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Facility Monthly

# COMMAND ----------

df_facility_monthly = spark.table("lh_bronze.bronze_va_sprev_facility_monthly") \
    .filter(col("record_id").isNotNull()) \
    .withColumn("month", to_date("month")) \
    .filter(col("month").isNotNull()) \
    .filter(col("outreach_contacts").isNull() | (col("outreach_contacts") >= 0)) \
    .filter(col("crisis_line_referrals").isNull() | (col("crisis_line_referrals") >= 0)) \
    .filter(col("program_enrolments").isNull() | (col("program_enrolments") >= 0)) \
    .filter(col("safety_plans_due").isNull() | (col("safety_plans_due") >= 0)) \
    .filter(col("safety_plans_completed").isNull() | (col("safety_plans_completed") >= 0)) \
    .filter(col("followups_due").isNull() | (col("followups_due") >= 0)) \
    .filter(col("followups_within_7d").isNull() | (col("followups_within_7d") >= 0)) \
    .filter(col("partnership_events").isNull() | (col("partnership_events") >= 0)) \
    .filter((col("safety_plans_completed") <= col("safety_plans_due")) & (col("followups_within_7d") <= col("followups_due")))
target_table = "lh_silver.silver_va_sprev_facility_monthly"
write_silver(finish(dedupe(df_facility_monthly, ["record_id"])), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Network Monthly

# COMMAND ----------

df_network_monthly = spark.table("lh_bronze.bronze_va_sprev_network_monthly") \
    .filter(col("record_id").isNotNull()) \
    .withColumn("month", to_date("month")) \
    .filter(col("month").isNotNull()) \
    .filter(col("outreach_contacts").isNull() | (col("outreach_contacts") >= 0)) \
    .filter(col("crisis_line_referrals").isNull() | (col("crisis_line_referrals") >= 0)) \
    .filter(col("program_enrolments").isNull() | (col("program_enrolments") >= 0)) \
    .filter(col("safety_plans_due").isNull() | (col("safety_plans_due") >= 0)) \
    .filter(col("safety_plans_completed").isNull() | (col("safety_plans_completed") >= 0)) \
    .filter(col("followups_due").isNull() | (col("followups_due") >= 0)) \
    .filter(col("followups_within_7d").isNull() | (col("followups_within_7d") >= 0)) \
    .filter(col("partnership_events").isNull() | (col("partnership_events") >= 0)) \
    .filter((col("safety_plans_completed") <= col("safety_plans_due")) & (col("followups_within_7d") <= col("followups_due")))
target_table = "lh_silver.silver_va_sprev_network_monthly"
write_silver(finish(dedupe(df_network_monthly, ["record_id"])), target_table)


# COMMAND ----------

optimize_table("lh_silver.silver_va_sprev_facility_monthly", ["facility_id"])
print("Silver tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to the Gold layer (notebook 83 in `notebooks/gold/`).
