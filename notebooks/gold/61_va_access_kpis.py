# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Facility Access KPIs
# MAGIC
# MAGIC Facility dimension (with coordinates) and monthly access metrics per facility. EVERY access metric is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_facility_dim` - facility id, name, latitude, longitude, city, state, type
# MAGIC - `gold_va_access_monthly` - monthly wait days, access score and appointment volume per facility (synthetic)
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
    col,
    current_timestamp,
    lit,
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

T_DIM = "lh_gold.gold_va_facility_dim"
T_MONTHLY = "lh_gold.gold_va_access_monthly"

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


def write_gold(df, target):
    df = df.withColumn("_gold_timestamp", current_timestamp()).withColumn("_batch_id", lit(batch_id))
    try:
        df.write.format("delta") \
            .mode("overwrite") \
            .option("overwriteSchema", "true") \
            .saveAsTable(target)
        print(f"Wrote {target}")
    except Exception as e:
        print(f"ERROR writing {target}: {e}")
        raise

# COMMAND ----------

# MAGIC %md
# MAGIC ## Facility Dimension

# COMMAND ----------

df_fac = spark.table("lh_silver.silver_va_facilities").select(
    "facility_id", "facility_name", "latitude", "longitude", "city", "state", "facility_type"
)
write_gold(df_fac, T_DIM)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Monthly Access Metrics (synthetic)

# COMMAND ----------

df_met = spark.table("lh_silver.silver_va_access_metrics").select(
    "facility_id",
    "metric_month",
    "avg_wait_days_new",
    "avg_wait_days_established",
    "access_score",
    "appointment_volume",
    "is_synthetic",
) \
    .withColumn("data_label", lit("SYNTHETIC"))
# Every row is labelled SYNTHETIC: the metrics are generated, never measured.
write_gold(df_met, T_MONTHLY)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_DIM, ["facility_id"])
optimize_table(T_MONTHLY, ["facility_id"])
print("Gold tables optimized")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary

# COMMAND ----------

spark.sql(f"""
    SELECT d.facility_name, d.state, m.metric_month, m.avg_wait_days_new, m.access_score, m.data_label
    FROM {T_MONTHLY} m JOIN {T_DIM} d ON m.facility_id = d.facility_id
    ORDER BY m.metric_month DESC LIMIT 10
""").show(truncate=False)

# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the Veteran Access Explorer map and report.
