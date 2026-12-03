# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Claims Document Intelligence KPIs
# MAGIC
# MAGIC Extraction quality per field, claims intake by type / era / processing center / month, and the queue of forms that need human review. EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_claimsdi_extraction_quality` - per field: forms, correct, field accuracy, average confidence, low-confidence count
# MAGIC - `gold_va_claimsdi_claims_intake` - claims by type, service era, processing center and month, with review counts
# MAGIC - `gold_va_claimsdi_review_queue` - one row per form with at least one low-confidence field
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC - `docs/best-practices/data-modeling-star-schema.md`
# MAGIC
# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration

# COMMAND ----------

import os
from datetime import datetime

from pyspark.sql.functions import (
    avg,
    col,
    count,
    current_timestamp,
    date_trunc,
    least,
    lit,
    round as spark_round,
    sum as spark_sum,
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


batch_id = _get_arg("batch_id", datetime.now().strftime("%Y%m%d_%H%M%S"))

FIELDS = [
    "claim_id", "veteran_name", "file_number", "claim_type", "date_received",
    "conditions_claimed", "service_branch", "service_era", "processing_center",
    "signature_date",
]
T_COMPARE = "lh_silver.silver_va_claimsdi_doc_compare"
T_QUALITY = "lh_gold.gold_va_claimsdi_extraction_quality"
T_INTAKE = "lh_gold.gold_va_claimsdi_claims_intake"
T_REVIEW = "lh_gold.gold_va_claimsdi_review_queue"

print(f"Batch: {batch_id}")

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


def gold_frame(df):
    return df.withColumn("_gold_timestamp", current_timestamp()).withColumn("_batch_id", lit(batch_id))


def delta_writer(df):
    return df.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Extraction Quality (per field)

# COMMAND ----------

cmp_df = spark.table(T_COMPARE)
per_field = None
for f in FIELDS:
    part = cmp_df.agg(
        count("*").alias("forms"),
        spark_sum(col(f"{f}_match")).alias("correct"),
        avg(col(f"{f}_conf")).alias("avg_confidence"),
        spark_sum(col(f"{f}_low")).alias("low_confidence_count"),
    ).withColumn("field_name", lit(f))
    per_field = part if per_field is None else per_field.unionByName(part)

df_quality = per_field.select(
    "field_name",
    col("forms").cast("int"),
    col("correct").cast("int"),
    spark_round(col("correct") / col("forms"), 4).alias("field_accuracy"),
    spark_round(col("avg_confidence"), 4).alias("avg_confidence"),
    col("low_confidence_count").cast("int"),
).withColumn("data_label", lit("SYNTHETIC"))
delta_writer(gold_frame(df_quality)).saveAsTable(T_QUALITY)
print(f"Wrote {T_QUALITY}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Claims Intake (type / era / center / month)

# COMMAND ----------

df_intake = cmp_df \
    .withColumn("received_month", date_trunc("month", col("date_received")).cast("date")) \
    .groupBy("claim_type", "service_era", "processing_center", "received_month") \
    .agg(
        count("*").alias("forms"),
        spark_sum("needs_review").alias("needs_review"),
        spark_sum("fields_correct").alias("fields_correct"),
    ) \
    .withColumn("forms", col("forms").cast("int")) \
    .withColumn("needs_review", col("needs_review").cast("int")) \
    .withColumn("fields_correct", col("fields_correct").cast("int")) \
    .withColumn("data_label", lit("SYNTHETIC"))
delta_writer(gold_frame(df_intake)).saveAsTable(T_INTAKE)
print(f"Wrote {T_INTAKE}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Human Review Queue

# COMMAND ----------

conf_cols = [col(f"{f}_conf") for f in FIELDS]
df_review = cmp_df.filter(col("needs_review") == 1).select(
    "doc_id",
    "claim_id",
    "claim_type",
    "processing_center",
    "date_received",
    "low_conf_fields",
    "fields_correct",
    spark_round(least(*conf_cols), 3).alias("min_confidence"),
    col("needs_review"),
).withColumn("data_label", lit("SYNTHETIC"))
delta_writer(gold_frame(df_review)).saveAsTable(T_REVIEW)
print(f"Wrote {T_REVIEW}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_QUALITY, ["field_name"])
optimize_table(T_INTAKE, ["processing_center"])
optimize_table(T_REVIEW, ["processing_center"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT field_name, forms, correct, field_accuracy, avg_confidence, data_label
    FROM {T_QUALITY} ORDER BY field_accuracy ASC
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the Extraction Quality report and the claims-intake data agent.
