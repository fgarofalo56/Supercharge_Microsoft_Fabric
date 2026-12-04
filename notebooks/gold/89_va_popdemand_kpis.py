# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Veteran Population Demand KPIs
# MAGIC
# MAGIC Veteran population by geography, age band and service era, with county demand and capacity gaps. Census ACS-SHAPED synthetic estimates. EVERY metric is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_popdemand_veteran_counts` - veterans and margin of error by fiscal year, state, setting, age band and era
# MAGIC - `gold_va_popdemand_county_demand` - one row per county and fiscal year with demand, capacity and gap
# MAGIC - `gold_va_popdemand_service_lines` - demand, capacity and gap by state, setting and service line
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

T_COUNTS = "lh_gold.gold_va_popdemand_veteran_counts"
T_COUNTY = "lh_gold.gold_va_popdemand_county_demand"
T_LINES = "lh_gold.gold_va_popdemand_service_lines"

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
# MAGIC ## Veteran Counts
# MAGIC
# MAGIC Estimates add up; the combined margin of error uses the ACS convention of the root of the sum of squared margins.
# COMMAND ----------

pop = spark.table("lh_silver.silver_va_popdemand_population")
dem = spark.table("lh_silver.silver_va_popdemand_demand")

df_counts = pop.groupBy("fiscal_year", "state", "setting", "age_band", "service_era").agg(
    F.countDistinct("county_id").cast("int").alias("counties"),
    F.sum("veterans_estimate").cast("int").alias("veterans"),
    F.round(F.sqrt(F.sum(col("margin_of_error") * col("margin_of_error"))), 0).cast("int").alias("margin_of_error"),
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_counts, T_COUNTS)
# COMMAND ----------

# MAGIC %md
# MAGIC ## County Demand
# MAGIC
# MAGIC One row per county and fiscal year. `capacity_gap_units` is demand minus capacity (positive means unmet demand) and `gap_rank` ranks counties within a year by gap percent (1 = largest gap).
# COMMAND ----------

county_pop = pop.groupBy("county_id", "fiscal_year").agg(
    F.first("county_name").alias("county_name"),
    F.first("state").alias("state"),
    F.first("setting").alias("setting"),
    F.sum("veterans_estimate").cast("int").alias("veterans"),
    F.sum(F.when(col("is_senior") == 1, col("veterans_estimate")).otherwise(0)).cast("int").alias("senior_veterans"),
)
county_dem = dem.groupBy("county_id", "fiscal_year").agg(
    F.sum("demand_units").cast("int").alias("demand_units"),
    F.sum("capacity_units").cast("int").alias("capacity_units"),
)
df_county = county_pop.join(county_dem, ["county_id", "fiscal_year"]).withColumn(
    "senior_share_pct", F.round(col("senior_veterans") * 100.0 / F.greatest(col("veterans"), F.lit(1)), 2)
).withColumn(
    "demand_per_1000", F.round(col("demand_units") * 1000.0 / F.greatest(col("veterans"), F.lit(1)), 1)
).withColumn(
    "capacity_gap_units", col("demand_units") - col("capacity_units")
).withColumn(
    "gap_pct", F.round((col("demand_units") - col("capacity_units")) * 100.0 / F.greatest(col("demand_units"), F.lit(1)), 2)
).withColumn(
    "gap_rank", F.rank().over(Window.partitionBy("fiscal_year").orderBy(col("gap_pct").desc()))
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_county, T_COUNTY)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Service Lines
# MAGIC
# MAGIC Demand and capacity by state, setting and service line (county attributes joined from the population table).
# COMMAND ----------

geo = pop.select("county_id", "state", "setting").dropDuplicates(["county_id"])
df_lines = dem.join(geo, "county_id").groupBy("fiscal_year", "state", "setting", "service_line").agg(
    F.countDistinct("county_id").cast("int").alias("counties"),
    F.sum("demand_units").cast("int").alias("demand_units"),
    F.sum("capacity_units").cast("int").alias("capacity_units"),
).withColumn(
    "gap_units", col("demand_units") - col("capacity_units")
).withColumn(
    "gap_pct", F.round((col("demand_units") - col("capacity_units")) * 100.0 / F.greatest(col("demand_units"), F.lit(1)), 2)
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_lines, T_LINES)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake
# COMMAND ----------

optimize_table(T_COUNTS, ['state'])
optimize_table(T_COUNTY, ['county_id'])
optimize_table(T_LINES, ['state'])
print("Gold tables optimized")

GOLD_TABLES = ['lh_gold.gold_va_popdemand_veteran_counts', 'lh_gold.gold_va_popdemand_county_demand', 'lh_gold.gold_va_popdemand_service_lines']
for target in GOLD_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary
# COMMAND ----------

spark.sql(f"""
    SELECT county_name, state, setting, fiscal_year, veterans, demand_per_1000, gap_pct, gap_rank, data_label
    FROM {T_COUNTY}
    ORDER BY gap_rank LIMIT 10
""").show(truncate=False)
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the Veteran Population Demand report.
