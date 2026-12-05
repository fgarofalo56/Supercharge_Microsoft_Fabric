# Databricks notebook source
# MAGIC %md
# MAGIC # Materialized lake views: optimal refresh demo (Fabric-run)
# MAGIC
# MAGIC **Not executed in Fabric (as of 2026-12-04).** Import into a Fabric workspace
# MAGIC attached to a **schema-enabled** lakehouse named `lh_silver`. Runtime 2.0
# MAGIC (Spark 4.1) is required for `notebookutils.lakehouse.refreshMlv`.
# MAGIC
# MAGIC - MLV SQL authoring and lineage: GA. `REFRESH_HINT` optimal refresh: **preview**.
# MAGIC - PySpark-authored MLVs and `refreshMlv`: **preview**; PySpark MLVs always refresh fully.
# MAGIC - Data is synthetic. Source: `Files/cr4a/mlv/initial.csv` and `changes.csv`
# MAGIC   (produced by `generate_sample_inputs.py`, uploaded by the operator).
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/features/materialized-lake-views.md`
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC - `docs/best-practices/spark-runtime-migration.md`
# MAGIC
# COMMAND ----------

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
import notebookutils  # provided by the Fabric runtime

SRC = "silver.cage_txn"
MLV = "gold.cage_txn_mlv"
EXPECTED_INITIAL_VIEW_ROWS = 980  # 1000 rows - 20 negative amounts dropped
EXPECTED_AFTER_CHANGES = 1052  # from local_validation.py (mixed cycle)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Source table with Change Data Feed (CDF)

# COMMAND ----------

spark.sql("CREATE SCHEMA IF NOT EXISTS silver")
spark.sql("CREATE SCHEMA IF NOT EXISTS gold")
spark.conf.set("spark.materialized.lake.views.dv.auto.create.enabled", "true")

initial = (
    spark.read.option("header", True)
    .option("inferSchema", True)
    .csv("Files/cr4a/mlv/initial.csv")
)
initial.write.format("delta").mode("overwrite").saveAsTable(SRC)
spark.sql(
    f"ALTER TABLE {SRC} SET TBLPROPERTIES ('delta.enableChangeDataFeed' = 'true')"
)
assert spark.table(SRC).count() == 1000

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Create the MLV with a constraint and a refresh hint

# COMMAND ----------

spark.sql(
    f"""
CREATE OR REPLACE MATERIALIZED LAKE VIEW {MLV}
(
    CONSTRAINT amount_nonneg CHECK (amount >= 0) ON MISMATCH DROP
)
(
    REFRESH_HINT pk UNIQUE (txn_id)
)
PARTITIONED BY (region)
AS
SELECT txn_id, player_id, region, txn_date, amount, round(amount * 0.02, 2) AS fee
FROM {SRC}
"""
)
count = spark.table(MLV).count()
assert count == EXPECTED_INITIAL_VIEW_ROWS, count
print(f"initial MLV rows: {count}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Apply inserts, updates and deletes, then refresh (optimal)

# COMMAND ----------

changes = (
    spark.read.option("header", True)
    .option("inferSchema", True)
    .csv("Files/cr4a/mlv/changes.csv")
)
changes.createOrReplaceTempView("cr4a_changes")
spark.sql(
    f"""
MERGE INTO {SRC} t
USING cr4a_changes c ON t.txn_id = c.txn_id
WHEN MATCHED AND c._change_type = 'delete' THEN DELETE
WHEN MATCHED AND c._change_type = 'update_postimage' THEN UPDATE SET
  t.player_id = c.player_id, t.region = c.region, t.txn_date = c.txn_date, t.amount = c.amount
WHEN NOT MATCHED AND c._change_type = 'insert' THEN INSERT
  (txn_id, player_id, region, txn_date, amount) VALUES (c.txn_id, c.player_id, c.region, c.txn_date, c.amount)
"""
)
operation = notebookutils.lakehouse.refreshMlv(
    "cage_txn_mlv", "optimal"
)  # asynchronous
print(operation)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. Verify: the optimal refresh result equals a full recompute
# MAGIC
# MAGIC `refreshMlv` returns immediately. Wait for the run details page to show
# MAGIC completion (portal), then run this cell.

# COMMAND ----------

mlv_rows = spark.table(MLV).count()
recomputed = spark.sql(f"SELECT txn_id FROM {SRC} WHERE amount >= 0").count()
assert mlv_rows == recomputed == EXPECTED_AFTER_CHANGES, (mlv_rows, recomputed)
dupes = spark.sql(
    f"SELECT txn_id, COUNT(*) c FROM {MLV} GROUP BY txn_id HAVING COUNT(*) > 1"
).count()
assert dupes == 0, "refresh hint key must be unique (Fabric does not validate it)"
print(f"OK: {mlv_rows} rows, 0 duplicate keys")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 5. Cleanup (only objects created above)

# COMMAND ----------

spark.sql(f"DROP MATERIALIZED LAKE VIEW IF EXISTS {MLV}")
spark.sql(f"DROP TABLE IF EXISTS {SRC}")
