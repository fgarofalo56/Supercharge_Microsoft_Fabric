# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Power BI Activity Cleansing
# MAGIC
# MAGIC Transforms Bronze Power BI activity events and capacity timepoints into typed, deduplicated Silver tables.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate events on `Id` (latest ingestion wins)
# MAGIC - Rename PascalCase audit-log columns to snake_case, derive `activity_date`
# MAGIC - Drop events without a user or timestamp
# MAGIC - Clamp negative CU / duration values out of timepoints
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_pbi_activity_events`, `silver_pbi_capacity_timepoints`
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


def write_silver(df, target):
    # Full overwrite keeps reruns idempotent (deduplicated above).
    df.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true") \
        .saveAsTable(target)
    print(f"Wrote {spark.table(target).count():,} rows to {target}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Activity Events

# COMMAND ----------

df_events = spark.table("lh_bronze.bronze_pbi_activity_events") \
    .filter(col("Id").isNotNull() & col("UserId").isNotNull() & col("CreationTime").isNotNull())

w = Window.partitionBy("Id").orderBy(col("_bronze_ingested_at").desc())
df_events = df_events.withColumn("_rn", row_number().over(w)).filter(col("_rn") == 1).drop("_rn")

df_events_silver = df_events.select(
    col("Id").alias("event_id"),
    col("CreationTime").alias("event_time"),
    to_date("CreationTime").alias("activity_date"),
    trim(col("UserId")).alias("user_id"),
    col("Operation").alias("operation"),
    col("Activity").alias("activity"),
    col("WorkspaceId").alias("workspace_id"),
    col("WorkSpaceName").alias("workspace_name"),
    col("CapacityId").alias("capacity_id"),
    col("CapacityName").alias("capacity_name"),
    col("ArtifactId").alias("artifact_id"),
    col("ArtifactKind").alias("artifact_kind"),
    col("ItemName").alias("item_name"),
    col("DatasetName").alias("dataset_name"),
    col("ReportName").alias("report_name"),
    col("ConsumptionMethod").alias("consumption_method"),
    col("DistributionMethod").alias("distribution_method"),
    col("IsSuccess").alias("is_success"),
) \
    .withColumn("_silver_timestamp", current_timestamp()) \
    .withColumn("_batch_id", lit(batch_id))

write_silver(df_events_silver, "lh_silver.silver_pbi_activity_events")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Capacity Timepoints

# COMMAND ----------

df_tp = spark.table("lh_bronze.bronze_pbi_capacity_timepoints") \
    .filter(col("Timepoint").isNotNull()) \
    .filter((col("TotalCUSeconds") >= 0) & (col("DurationSeconds") >= 0))

df_tp_silver = df_tp.select(
    col("Timepoint").alias("timepoint"),
    to_date("Timepoint").alias("timepoint_date"),
    col("Workspace").alias("workspace_name"),
    col("ItemKind").alias("item_kind"),
    col("ItemName").alias("item_name"),
    col("Operation").alias("operation"),
    col("User").alias("user_id"),
    col("DurationSeconds").alias("duration_seconds"),
    col("TotalCUSeconds").alias("total_cu_seconds"),
    col("TimepointCUSeconds").alias("timepoint_cu_seconds"),
    col("ThrottlingSeconds").alias("throttling_seconds"),
    col("PctOfBaseCapacity").alias("pct_of_base_capacity"),
) \
    .withColumn("_silver_timestamp", current_timestamp()) \
    .withColumn("_batch_id", lit(batch_id))

write_silver(df_tp_silver, "lh_silver.silver_pbi_capacity_timepoints")

# COMMAND ----------

optimize_table("lh_silver.silver_pbi_activity_events", ["user_id"])
optimize_table("lh_silver.silver_pbi_capacity_timepoints", ["workspace_name"])
print("Silver tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 60 in `notebooks/gold/`).
