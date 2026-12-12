# Databricks notebook source

# MAGIC %md
# MAGIC # Silver Layer: EHR Go-Live Operations Cleansing
# MAGIC
# MAGIC Transforms Bronze SYNTHETIC site, ticket and adoption tables into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate sites, tickets and adoption rows on their ids
# MAGIC - Parse go-live, ticket and month dates; derive first-of-month `opened_month`
# MAGIC - Drop negative counts and hours; keep open tickets (null hours)
# MAGIC - Drop adoption rows where trained or active users exceed total users
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_ehr_sites`, `silver_va_ehr_tickets`, `silver_va_ehr_adoption`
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
# MAGIC ## Sites

# COMMAND ----------

df_sites = spark.table("lh_bronze.bronze_va_ehr_sites") \
    .filter(col("site_id").isNotNull()) \
    .withColumn("site_name", trim(col("site_name"))) \
    .withColumn("state", trim(upper(col("state")))) \
    .withColumn("go_live_date", to_date("go_live_date")) \
    .filter(col("go_live_date").isNotNull()) \
    .filter(col("user_count").isNull() | (col("user_count") >= 0))
target_table = "lh_silver.silver_va_ehr_sites"
write_silver(finish(dedupe(df_sites, ["site_id"])), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Tickets

# COMMAND ----------

df_tickets = spark.table("lh_bronze.bronze_va_ehr_tickets") \
    .filter(col("ticket_id").isNotNull()) \
    .withColumn("opened_date", to_date("opened_date")) \
    .filter(col("opened_date").isNotNull()) \
    .filter(col("hours_to_resolve").isNull() | (col("hours_to_resolve") >= 0)) \
    .withColumn("opened_month", trunc("opened_date", "month")) \
    .withColumn("resolved", col("resolved") & col("hours_to_resolve").isNotNull())
target_table = "lh_silver.silver_va_ehr_tickets"
write_silver(finish(dedupe(df_tickets, ["ticket_id"])), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Adoption

# COMMAND ----------

df_adoption = spark.table("lh_bronze.bronze_va_ehr_adoption") \
    .filter(col("record_id").isNotNull()) \
    .withColumn("month", to_date("month")) \
    .filter(col("month").isNotNull()) \
    .filter(col("users_total").isNull() | (col("users_total") >= 0)) \
    .filter(col("users_trained").isNull() | (col("users_trained") >= 0)) \
    .filter(col("active_users").isNull() | (col("active_users") >= 0)) \
    .filter(col("downtime_minutes").isNull() | (col("downtime_minutes") >= 0)) \
    .filter((col("users_trained") <= col("users_total")) & (col("active_users") <= col("users_total")))
target_table = "lh_silver.silver_va_ehr_adoption"
write_silver(finish(dedupe(df_adoption, ["record_id"])), target_table)


# COMMAND ----------

optimize_table("lh_silver.silver_va_ehr_tickets", ["site_id"])
print("Silver tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to the Gold layer (notebook 81 in `notebooks/gold/`).
