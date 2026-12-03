# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: Workforce HR Cleansing
# MAGIC
# MAGIC Transforms Bronze tables into typed, deduplicated Silver tables. All data is synthetic.
# MAGIC
# MAGIC ## Transformations
# MAGIC - Deduplicate employees on `employee_id` and vacancies on facility, occupation and quarter
# MAGIC - Parse hire, separation and quarter dates to DATE; drop separations before hire and filled > authorized
# MAGIC - Derive hire and separation month, `vacant_positions` and the fiscal year (Oct start)
# MAGIC
# MAGIC ## Targets
# MAGIC - `silver_va_workforce_employees`
# MAGIC - `silver_va_workforce_vacancies`
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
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
    row_number,
    to_date,
    trim,
    trunc,
    upper,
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


def write_silver(df, target):
    # Full overwrite keeps reruns idempotent (deduplicated above).
    df.write.format("delta") \
        .mode("overwrite") \
        .option("overwriteSchema", "true") \
        .saveAsTable(target)
    print(f"Wrote {spark.table(target).count():,} rows to {target}")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Employees
# MAGIC
# MAGIC Parse hire and separation dates, derive the hire and separation months.
# COMMAND ----------

df_emp = spark.table("lh_bronze.bronze_va_workforce_employees") \
    .filter(col("employee_id").isNotNull() & col("facility_id").isNotNull()) \
    .withColumn("hire_date", to_date("hire_date")) \
    .withColumn("separation_date", to_date("separation_date")) \
    .filter(col("hire_date").isNotNull()) \
    .filter(col("separation_date").isNull() | (col("separation_date") >= col("hire_date"))) \
    .withColumn("hire_month", trunc("hire_date", "month")) \
    .withColumn("separation_month", trunc("separation_date", "month")) \
    .withColumn("is_separated", col("separation_date").isNotNull().cast("int"))
write_silver(finish(dedupe(df_emp, ["employee_id"])), "lh_silver.silver_va_workforce_employees")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Vacancies
# MAGIC
# MAGIC Parse the quarter, drop impossible rows, add `vacant_positions` and the fiscal year (October start).
# COMMAND ----------

df_vac = spark.table("lh_bronze.bronze_va_workforce_vacancies") \
    .filter(col("facility_id").isNotNull() & col("occupation").isNotNull()) \
    .withColumn("quarter_start", to_date("quarter_start")) \
    .filter(col("quarter_start").isNotNull()) \
    .filter((col("authorized_positions") >= 0) & (col("filled_positions") >= 0) & (col("filled_positions") <= col("authorized_positions"))) \
    .withColumn("vacant_positions", col("authorized_positions") - col("filled_positions")) \
    .withColumn("fiscal_year", concat(lit("FY"), lpad((year(add_months(col("quarter_start"), 3)) % 100).cast("string"), 2, "0")))
write_silver(finish(dedupe(df_vac, ["facility_id", "occupation", "quarter_start"])), "lh_silver.silver_va_workforce_vacancies")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize
# COMMAND ----------

optimize_table("lh_silver.silver_va_workforce_employees", ['facility_id'])
print("Silver tables optimized")

SILVER_TABLES = ['lh_silver.silver_va_workforce_employees', 'lh_silver.silver_va_workforce_vacancies']
for target in SILVER_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Continue to Gold layer (notebook 86 in `notebooks/gold/`).
