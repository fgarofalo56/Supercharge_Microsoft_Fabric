# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: Disability Claims Backlog KPIs
# MAGIC
# MAGIC Monthly claims flow and backlog by processing center, rating decision mix, and a center scorecard. EVERY metric is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_va_claims_backlog_kpis` - monthly received, completed, pending and backlog (pending > 125 days) by center
# MAGIC - `gold_va_claims_rating_mix` - decisions by center, claim type, priority group, decision and combined rating band
# MAGIC - `gold_va_claims_center_scorecard` - one row per center with totals, latest backlog and rank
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

BACKLOG_DAYS = 125  # a claim is "backlog" when pending longer than this

T_KPIS = "lh_gold.gold_va_claims_backlog_kpis"
T_MIX = "lh_gold.gold_va_claims_rating_mix"
T_SCORE = "lh_gold.gold_va_claims_center_scorecard"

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
# MAGIC ## Monthly Backlog KPIs by Center
# MAGIC
# MAGIC A claim is pending at a month end when it was received on or before that date and not yet completed by it. Backlog = pending for more than 125 days at that month end. All metrics are synthetic.
# COMMAND ----------

clm = spark.table("lh_silver.silver_va_claims_claims")
ctr = spark.table("lh_silver.silver_va_claims_centers").select("center_id", "center_name")

bounds = clm.agg(F.min("received_month").alias("lo"), F.max("received_month").alias("hi")).first()
months = spark.range(1).select(
    F.explode(F.sequence(F.lit(bounds["lo"]), F.lit(bounds["hi"]), F.expr("interval 1 month"))).alias("month_start")
).withColumn("month_end", F.last_day("month_start"))

grid = months.crossJoin(ctr)

pending = clm.alias("c").join(
    months.alias("m"),
    (col("c.received_date") <= col("m.month_end"))
    & (col("c.completed_date").isNull() | (col("c.completed_date") > col("m.month_end"))),
).groupBy(col("m.month_start").alias("month_start"), col("c.center_id").alias("center_id")).agg(
    F.count("*").alias("pending_claims"),
    F.sum(F.when(F.datediff(col("m.month_end"), col("c.received_date")) > BACKLOG_DAYS, 1).otherwise(0)).alias("backlog_claims"),
    F.avg(F.datediff(col("m.month_end"), col("c.received_date"))).alias("avg_days_pending"),
)

received = clm.groupBy(col("received_month").alias("month_start"), "center_id").agg(F.count("*").alias("claims_received"))
completed = clm.filter(col("is_completed")).groupBy(
    F.trunc("completed_date", "month").alias("month_start"), "center_id"
).agg(F.count("*").alias("claims_completed"), F.avg("days_to_complete").alias("avg_days_to_complete"))

df_kpi = grid.join(received, ["month_start", "center_id"], "left") \
    .join(completed, ["month_start", "center_id"], "left") \
    .join(pending, ["month_start", "center_id"], "left") \
    .select(
        "month_start",
        F.concat(F.lit("FY"), F.lpad((F.year(F.add_months("month_start", 3)) % 100).cast("string"), 2, "0")).alias("fiscal_year"),
        "center_id",
        "center_name",
        F.coalesce("claims_received", F.lit(0)).cast("int").alias("claims_received"),
        F.coalesce("claims_completed", F.lit(0)).cast("int").alias("claims_completed"),
        F.coalesce("pending_claims", F.lit(0)).cast("int").alias("pending_claims"),
        F.coalesce("backlog_claims", F.lit(0)).cast("int").alias("backlog_claims"),
        F.round(F.when(col("pending_claims") > 0, col("backlog_claims") * 100.0 / col("pending_claims")).otherwise(0.0), 2).alias("backlog_pct"),
        F.round(F.coalesce("avg_days_pending", F.lit(0.0)), 1).alias("avg_days_pending"),
        F.round(F.coalesce("avg_days_to_complete", F.lit(0.0)), 1).alias("avg_days_to_complete"),
    ).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_kpi, T_KPIS)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Rating Decision Mix
# MAGIC
# MAGIC Completed claims by fiscal year of decision, center, claim type, priority group, decision (Grant / Partial Grant / Deny) and combined rating band.
# COMMAND ----------

df_mix = clm.filter(col("is_completed")).groupBy(
    col("completed_fiscal_year").alias("fiscal_year"),
    "center_id", "claim_type", "priority_group", "rating_decision", "combined_rating_band",
).agg(
    F.count("*").alias("decisions"),
    F.round(F.avg("days_to_complete"), 1).alias("avg_days_to_complete"),
    F.round(F.avg("conditions_claimed"), 2).alias("avg_conditions_claimed"),
).withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_mix, T_MIX)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Center Scorecard
# MAGIC
# MAGIC One row per processing center: lifetime volumes, decision mix and the position at the latest month end, with a rank by backlog share.
# COMMAND ----------

last_month = df_kpi.agg(F.max("month_start")).first()[0]
latest = df_kpi.filter(col("month_start") == lit(last_month)).select(
    "center_id", "pending_claims", "backlog_claims", "backlog_pct", "avg_days_pending"
)
tot = df_kpi.groupBy("center_id").agg(
    F.sum("claims_received").alias("claims_received"),
    F.sum("claims_completed").alias("claims_completed"),
)
dec = clm.groupBy("center_id").agg(
    F.round(F.avg(F.when(col("is_completed"), col("days_to_complete"))), 1).alias("avg_days_to_complete"),
    F.round(
        F.sum(F.when(col("rating_decision").isin("Grant", "Partial Grant"), 1).otherwise(0)) * 100.0
        / F.greatest(F.sum(F.when(col("is_completed"), 1).otherwise(0)), F.lit(1)), 2,
    ).alias("grant_rate_pct"),
    F.round(F.avg(F.when(col("priority_group") == "PACT Act", 1.0).otherwise(0.0)) * 100.0, 2).alias("pact_act_share_pct"),
)
ctr_full = spark.table("lh_silver.silver_va_claims_centers").select(
    "center_id", "center_name", "primary_state", "network_id"
)
df_score = ctr_full.join(tot, "center_id").join(dec, "center_id").join(latest, "center_id") \
    .withColumn("as_of_month", lit(last_month)) \
    .withColumn("backlog_rank", F.rank().over(Window.orderBy(col("backlog_pct").desc()))) \
    .withColumn("data_label", lit("SYNTHETIC"))
write_gold(df_score, T_SCORE)
# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake
# COMMAND ----------

optimize_table(T_KPIS, ["center_id"])
optimize_table(T_MIX, ["center_id"])
optimize_table(T_SCORE, ["center_id"])
print("Gold tables optimized")

GOLD_TABLES = ['lh_gold.gold_va_claims_backlog_kpis', 'lh_gold.gold_va_claims_rating_mix', 'lh_gold.gold_va_claims_center_scorecard']
for target in GOLD_TABLES:
    print(f"{target}: {spark.table(target).count():,} rows")
# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation Summary
# COMMAND ----------

spark.sql(f"""
    SELECT center_name, month_start, pending_claims, backlog_claims, backlog_pct, data_label
    FROM {T_KPIS}
    ORDER BY month_start DESC, backlog_pct DESC LIMIT 10
""").show(truncate=False)
# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect the Gold tables to Power BI via Direct Lake for the Disability Claims Backlog report.
