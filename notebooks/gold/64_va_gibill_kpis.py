# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: GI Bill Education KPIs
# MAGIC
# MAGIC Enrollment, payments, completion and persistence for education benefits. EVERY metric is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_gibill_enrollment_kpis` - students, payments, completion and persistence by term, institution, institution type and benefit chapter
# MAGIC - `gold_va_gibill_institution_outcomes` - one row per institution with completion, persistence and payments
# MAGIC - `gold_va_gibill_payments_by_state` - payments by institution state, fiscal year and institution type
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

T_KPIS = "lh_gold.gold_va_gibill_enrollment_kpis"
T_OUT = "lh_gold.gold_va_gibill_institution_outcomes"
T_STATE = "lh_gold.gold_va_gibill_payments_by_state"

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
# MAGIC ## Enrollment KPIs by Term
# MAGIC
# MAGIC Each student has one benefit chapter and one institution, so distinct-student counts add up across the grouping columns. Completion compares completed vs withdrawn terms (in-progress terms are excluded); persistence is the share of finished terms followed by another term.
# COMMAND ----------

inst = spark.table("lh_silver.silver_va_gibill_institutions")
enr = spark.table("lh_silver.silver_va_gibill_enrollments").join(
    inst.select("institution_id", "institution_name", "institution_type", "state"), "institution_id"
)
done = col("term_outcome") == "Completed Term"
wd = col("term_outcome") == "Withdrawn"
finished = col("term_outcome") != "In Progress"

df_kpi = enr.groupBy(
    "term_start", "term_label", "fiscal_year", "institution_id", "institution_type", "benefit_chapter"
).agg(
    F.countDistinct("veteran_id").cast("int").alias("enrolled_students"),
    F.count("*").cast("int").alias("enrollments"),
    F.round(F.sum("total_payment"), 2).alias("total_payments"),
    F.round(F.sum("tuition_payment"), 2).alias("tuition_total"),
    F.round(F.sum("housing_payment"), 2).alias("housing_total"),
    F.sum(F.when(done, 1).otherwise(0)).cast("int").alias("completed_terms"),
    F.sum(F.when(wd, 1).otherwise(0)).cast("int").alias("withdrawn_terms"),
    F.sum(F.when(finished, col("persisted_next_term")).otherwise(0)).cast("int").alias("persisted_students"),
    F.sum(F.when(finished, 1).otherwise(0)).cast("int").alias("persistence_eligible"),
    F.round(F.avg("entitlement_months_remaining"), 1).alias("avg_entitlement_months_remaining"),
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_kpi, T_KPIS)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Institution Outcomes
# MAGIC
# MAGIC One row per institution across all terms, with a completion rank (1 = best).
# COMMAND ----------

df_out = enr.groupBy("institution_id", "institution_name", "institution_type", "state").agg(
    F.countDistinct("veteran_id").cast("int").alias("enrolled_students"),
    F.count("*").cast("int").alias("enrollments"),
    F.round(F.sum("total_payment"), 2).alias("total_payments"),
    F.round(
        F.sum(F.when(done, 1).otherwise(0)) * 100.0
        / F.greatest(F.sum(F.when(done | wd, 1).otherwise(0)), F.lit(1)), 2,
    ).alias("completion_rate_pct"),
    F.round(
        F.sum(F.when(finished, col("persisted_next_term")).otherwise(0)) * 100.0
        / F.greatest(F.sum(F.when(finished, 1).otherwise(0)), F.lit(1)), 2,
    ).alias("persistence_rate_pct"),
    F.round(F.avg("entitlement_months_remaining"), 1).alias("avg_entitlement_months_remaining"),
).withColumn(
    "avg_payment_per_student", F.round(col("total_payments") / F.greatest(col("enrolled_students"), F.lit(1)), 2)
).withColumn(
    "completion_rank", F.rank().over(Window.orderBy(col("completion_rate_pct").desc()))
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_out, T_OUT)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Payments by State
# MAGIC
# MAGIC Tuition and housing payments by institution state, fiscal year and institution type.
# COMMAND ----------

df_state = enr.groupBy("state", "fiscal_year", "institution_type").agg(
    F.countDistinct("veteran_id").cast("int").alias("students"),
    F.round(F.sum("total_payment"), 2).alias("total_payments"),
    F.round(F.sum("tuition_payment"), 2).alias("tuition_total"),
    F.round(F.sum("housing_payment"), 2).alias("housing_total"),
).withColumn(
    "avg_payment_per_student", F.round(col("total_payments") / F.greatest(col("students"), F.lit(1)), 2)
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_state, T_STATE)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake
# COMMAND ----------

optimize_table(T_KPIS, ["institution_id"])
optimize_table(T_OUT, ["institution_id"])
optimize_table(T_STATE, ["state"])
print("Gold tables optimized")

GOLD_TABLES = ['lh_gold.gold_va_gibill_enrollment_kpis', 'lh_gold.gold_va_gibill_institution_outcomes', 'lh_gold.gold_va_gibill_payments_by_state']
for target in GOLD_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary
# COMMAND ----------

spark.sql(f"""
    SELECT institution_name, institution_type, enrolled_students, completion_rate_pct, avg_payment_per_student, data_label
    FROM {T_OUT}
    ORDER BY completion_rate_pct LIMIT 10
""").show(truncate=False)
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the GI Bill Education report.
