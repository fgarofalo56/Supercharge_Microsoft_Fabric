# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: OIG Improper Payments KPIs
# MAGIC
# MAGIC Illustrative improper-payment analytics on SYNTHETIC payments and reviews. A flag is a prompt for human review, never a finding about a real payee. EVERY metric is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_oig_error_rates` - payments, reviewed and improper counts and dollars by quarter, program and state
# MAGIC - `gold_va_oig_error_types` - improper payments and error dollars by fiscal year, program and error type
# MAGIC - `gold_va_oig_risk_bands` - review coverage and improper rate by synthetic risk band and program
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC - `docs/best-practices/data-modeling-star-schema.md`
# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration
# COMMAND ----------

import os
from datetime import datetime

from pyspark.sql import functions as F
from pyspark.sql.functions import (
    col,
    current_timestamp,
    lit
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

T_RATES = "lh_gold.gold_va_oig_error_rates"
T_TYPES = "lh_gold.gold_va_oig_error_types"
T_BANDS = "lh_gold.gold_va_oig_risk_bands"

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
# MAGIC ## Error Rates by Quarter
# MAGIC
# MAGIC Payments are left-joined to their review (at most one per payment), so unreviewed payments still count in the totals. Rates are reviewed-payment based.
# COMMAND ----------

pay = spark.table("lh_silver.silver_va_oig_payments")
rev = spark.table("lh_silver.silver_va_oig_reviews").select(
    "payment_id", "review_id", "error_type", "is_improper", "error_amount"
)
j = pay.join(rev, "payment_id", "left")
reviewed = col("review_id").isNotNull()
improper = col("is_improper") == 1

df_rates = j.groupBy("quarter_start", "fiscal_year", "program", "state").agg(
    F.count("*").cast("int").alias("payments"),
    F.round(F.sum("amount"), 2).alias("payment_dollars"),
    F.sum(F.when(reviewed, 1).otherwise(0)).cast("int").alias("payments_reviewed"),
    F.sum(F.when(improper, 1).otherwise(0)).cast("int").alias("improper_payments"),
    F.round(F.sum(F.when(reviewed, col("amount")).otherwise(0.0)), 2).alias("dollars_reviewed"),
    F.round(F.sum(F.when(improper, col("error_amount")).otherwise(0.0)), 2).alias("improper_dollars"),
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_rates, T_RATES)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Error Types
# MAGIC
# MAGIC Improper payments only: how many and how many dollars by error type.
# COMMAND ----------

df_types = j.filter(improper).groupBy("fiscal_year", "program", "error_type").agg(
    F.count("*").cast("int").alias("improper_payments"),
    F.round(F.sum("error_amount"), 2).alias("error_dollars"),
    F.round(F.avg("error_amount"), 2).alias("avg_error_amount"),
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_types, T_TYPES)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Risk Bands
# MAGIC
# MAGIC Does the synthetic risk score concentrate errors? Compare improper rate and review coverage across Low, Medium and High bands.
# COMMAND ----------

df_bands = j.groupBy("risk_band", "program").agg(
    F.count("*").cast("int").alias("payments"),
    F.sum(F.when(reviewed, 1).otherwise(0)).cast("int").alias("payments_reviewed"),
    F.sum(F.when(improper, 1).otherwise(0)).cast("int").alias("improper_payments"),
    F.round(F.sum(F.when(improper, col("error_amount")).otherwise(0.0)), 2).alias("error_dollars"),
).withColumn(
    "improper_pct", F.round(col("improper_payments") * 100.0 / F.greatest(col("payments_reviewed"), F.lit(1)), 2)
).withColumn(
    "review_coverage_pct", F.round(col("payments_reviewed") * 100.0 / F.greatest(col("payments"), F.lit(1)), 2)
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_bands, T_BANDS)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake
# COMMAND ----------

optimize_table(T_RATES, ['program'])
optimize_table(T_TYPES, ['program'])
optimize_table(T_BANDS, ['program'])
print("Gold tables optimized")

GOLD_TABLES = ['lh_gold.gold_va_oig_error_rates', 'lh_gold.gold_va_oig_error_types', 'lh_gold.gold_va_oig_risk_bands']
for target in GOLD_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary
# COMMAND ----------

spark.sql(f"""
    SELECT risk_band, program, payments, payments_reviewed, improper_pct, review_coverage_pct, data_label
    FROM {T_BANDS}
    ORDER BY improper_pct DESC LIMIT 10
""").show(truncate=False)
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the Improper Payments report.
