# Databricks notebook source
# MAGIC %md
# MAGIC # Lakehouse schemas, liquid clustering, deletion vectors (Fabric-run)
# MAGIC
# MAGIC **Not executed in Fabric (as of 2026-12-04).** Attach a **schema-enabled**
# MAGIC lakehouse named `lh_bronze`. Runtime 2.0 (Spark 4.1, Delta 4.2): deletion
# MAGIC vectors and adaptive target file size are on by default there; on Runtime 1.3
# MAGIC set them explicitly and expect different defaults (V-Order and Optimize Write
# MAGIC are off by default for workspaces created after April 2025).
# MAGIC
# MAGIC Synthetic input: `Files/cr4a/lakehouse/csv/slots_day{1,2,3}.csv` (1,200 rows).
# MAGIC No `/tmp` or `dbutils`; paths are lakehouse-relative.
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC - `docs/best-practices/spark-runtime-migration.md`
# MAGIC - `docs/tutorials/16-performance-tuning/README.md`
# MAGIC
# COMMAND ----------

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Schema-qualified tables (rows: schemas, load-to-tables equivalent)

# COMMAND ----------

spark.sql("CREATE SCHEMA IF NOT EXISTS floor")
df = (
    spark.read.option("header", True)
    .option("inferSchema", True)
    .csv("Files/cr4a/lakehouse/csv/slots_day*.csv")
)
df.write.format("delta").mode("overwrite").saveAsTable("floor.slot_events")
assert spark.table("floor.slot_events").count() == 1200
assert (
    spark.sql("SHOW TABLES IN dbo").count() >= 0
)  # dbo exists in every schema-enabled lakehouse

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Liquid clustering, deletion vector delete, column mapping

# COMMAND ----------

spark.sql("DROP TABLE IF EXISTS floor.slot_clustered")
spark.sql(
    "CREATE TABLE floor.slot_clustered CLUSTER BY (slot_id) AS SELECT * FROM floor.slot_events"
)
spark.sql("OPTIMIZE floor.slot_clustered")
assert spark.table("floor.slot_clustered").count() == 1200

spark.sql(
    "ALTER TABLE floor.slot_clustered SET TBLPROPERTIES ('delta.enableDeletionVectors' = 'true')"
)
spark.sql("DELETE FROM floor.slot_clustered WHERE zone = 'bar-top'")
remaining = spark.table("floor.slot_clustered").count()
deleted_expected = spark.table("floor.slot_events").where("zone = 'bar-top'").count()
assert remaining == 1200 - deleted_expected, (remaining, deleted_expected)

# Column mapping upgrade is irreversible (writer 5 / reader 2): demo table only.
spark.sql("DROP TABLE IF EXISTS floor.slot_mapped")
spark.sql("CREATE TABLE floor.slot_mapped AS SELECT * FROM floor.slot_events")
spark.sql(
    "ALTER TABLE floor.slot_mapped SET TBLPROPERTIES "
    "('delta.columnMapping.mode' = 'name', 'delta.minReaderVersion' = '2', 'delta.minWriterVersion' = '5')"
)
spark.sql("ALTER TABLE floor.slot_mapped RENAME COLUMN coin_in TO wager_total")
assert spark.table("floor.slot_mapped").count() == 1200

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. Cleanup (only tables created above)

# COMMAND ----------

for table in ("floor.slot_events", "floor.slot_clustered", "floor.slot_mapped"):
    spark.sql(f"DROP TABLE IF EXISTS {table}")
spark.sql("DROP SCHEMA IF EXISTS floor")
