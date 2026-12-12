# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Workforce HR KPIs
# MAGIC
# MAGIC Headcount, hires, separations, vacancy and a facility scorecard for a synthetic workforce. EVERY metric is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_workforce_headcount_kpis` - headcount, hires, separations by month, occupation and network
# MAGIC - `gold_va_workforce_vacancy_kpis` - authorized, filled and vacant positions by quarter, occupation and network
# MAGIC - `gold_va_workforce_facility_scorecard` - one row per facility with attrition, vacancy and a vacancy rank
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
    add_months,
    col,
    concat,
    current_timestamp,
    lit,
    lpad,
    year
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

T_HEAD = "lh_gold.gold_va_workforce_headcount_kpis"
T_VAC = "lh_gold.gold_va_workforce_vacancy_kpis"
T_FAC = "lh_gold.gold_va_workforce_facility_scorecard"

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
# MAGIC ## Headcount KPIs by Month
# MAGIC
# MAGIC A month spine is cross-joined to employees; an employee counts in every month from the hire month through the separation month. Hires and separations are counted in their own month.
# COMMAND ----------

months = spark.sql("SELECT explode(sequence(to_date('2023-10-01'), to_date('2026-09-01'), interval 1 month)) AS month_start")
emp = spark.table("lh_silver.silver_va_workforce_employees")
active = emp.crossJoin(months).filter(
    (col("hire_month") <= col("month_start"))
    & (col("separation_month").isNull() | (col("separation_month") >= col("month_start")))
).withColumn("fiscal_year", concat(lit("FY"), lpad((year(add_months(col("month_start"), 3)) % 100).cast("string"), 2, "0")))

df_head = active.groupBy("month_start", "fiscal_year", "occupation", "network_id").agg(
    F.count("*").cast("int").alias("headcount"),
    F.sum(F.when(col("hire_month") == col("month_start"), 1).otherwise(0)).cast("int").alias("hires"),
    F.sum(F.when(col("separation_month") == col("month_start"), 1).otherwise(0)).cast("int").alias("separations"),
    F.sum(col("is_veteran")).cast("int").alias("veteran_headcount"),
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_head, T_HEAD)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Vacancy KPIs by Quarter
# MAGIC
# MAGIC Authorized, filled and vacant positions roll up from facility to network; the vacancy rate is vacant over authorized.
# COMMAND ----------

vac = spark.table("lh_silver.silver_va_workforce_vacancies")
df_vac = vac.groupBy("quarter_start", "fiscal_year", "occupation", "network_id").agg(
    F.countDistinct("facility_id").cast("int").alias("facilities"),
    F.sum("authorized_positions").cast("int").alias("authorized_positions"),
    F.sum("filled_positions").cast("int").alias("filled_positions"),
    F.sum("vacant_positions").cast("int").alias("vacant_positions"),
    F.round(F.avg("avg_days_to_fill"), 1).alias("avg_days_to_fill"),
).withColumn(
    "vacancy_rate_pct",
    F.round(col("vacant_positions") * 100.0 / F.greatest(col("authorized_positions"), F.lit(1)), 2),
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_vac, T_VAC)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Facility Scorecard
# MAGIC
# MAGIC One row per facility: headcount on the last day, FY26 separations and attrition, latest-quarter vacancy and a vacancy rank (1 = most vacant).
# COMMAND ----------

fac_emp = emp.groupBy("facility_id", "network_id", "state").agg(
    F.sum(F.when(col("separation_date").isNull(), 1).otherwise(0)).cast("int").alias("headcount_end"),
    F.sum(F.when(col("separation_date") >= F.to_date(lit("2025-10-01")), 1).otherwise(0)).cast("int").alias("separations_fy26"),
)
latest_q = vac.agg(F.max("quarter_start").alias("q")).first()["q"]
fac_vac = vac.filter(col("quarter_start") == lit(latest_q)).groupBy("facility_id").agg(
    F.sum("authorized_positions").cast("int").alias("authorized_positions"),
    F.sum("vacant_positions").cast("int").alias("vacant_positions"),
    F.round(F.avg("avg_days_to_fill"), 1).alias("avg_days_to_fill"),
)
df_fac = fac_emp.join(fac_vac, "facility_id", "left").fillna(0, ["authorized_positions", "vacant_positions"]).withColumn(
    "attrition_pct_fy26",
    F.round(col("separations_fy26") * 100.0 / F.greatest(col("headcount_end") + col("separations_fy26"), F.lit(1)), 2),
).withColumn(
    "vacancy_rate_pct",
    F.round(col("vacant_positions") * 100.0 / F.greatest(col("authorized_positions"), F.lit(1)), 2),
).withColumn(
    "vacancy_rank", F.rank().over(Window.orderBy(col("vacancy_rate_pct").desc()))
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_fac, T_FAC)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake
# COMMAND ----------

optimize_table(T_HEAD, ['occupation'])
optimize_table(T_VAC, ['occupation'])
optimize_table(T_FAC, ['facility_id'])
print("Gold tables optimized")

GOLD_TABLES = ['lh_gold.gold_va_workforce_headcount_kpis', 'lh_gold.gold_va_workforce_vacancy_kpis', 'lh_gold.gold_va_workforce_facility_scorecard']
for target in GOLD_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary
# COMMAND ----------

spark.sql(f"""
    SELECT facility_id, state, headcount_end, attrition_pct_fy26, vacancy_rate_pct, vacancy_rank, data_label
    FROM {T_FAC}
    ORDER BY vacancy_rank LIMIT 10
""").show(truncate=False)
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the Workforce report.
