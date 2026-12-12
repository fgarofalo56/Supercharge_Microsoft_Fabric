# Databricks notebook source
# MAGIC %md
# MAGIC # Native execution engine comparison harness (Fabric-run)
# MAGIC
# MAGIC **Not executed in Fabric (as of 2026-12-04).** Records wall-clock seconds and
# MAGIC output row counts for the same query with `spark.native.enabled` on and off.
# MAGIC It makes **no acceleration claim**: a ratio is only meaningful when you have
# MAGIC at least 3 runs per setting on the same data, same capacity, same pool, with
# MAGIC identical `rows_out` (see `local_validation.py::compare_runs`).
# MAGIC
# MAGIC Native execution engine: GA on Runtime 1.3 and 2.0, operators may fall back
# MAGIC to the JVM engine (check the Spark advisor). JSON acceleration is **preview**
# MAGIC and the overview article still lists JSON as unaccelerated: treat it as
# MAGIC unconfirmed. Session settings are per session; run each setting in a fresh
# MAGIC session.
# MAGIC
# MAGIC Input: `Files/cr4a/spark/meter_readings.csv` (500 synthetic rows).
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/best-practices/spark-runtime-migration.md`
# MAGIC - `docs/features/spark-environments-job-definitions.md`
# MAGIC - `docs/best-practices/05-spark-notebooks.md`
# MAGIC
# COMMAND ----------

import json
import time

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
import notebookutils  # provided by the Fabric runtime

NATIVE = spark.conf.get("spark.native.enabled", "false")
print(f"spark.native.enabled={NATIVE}; runtime={spark.version}")

# COMMAND ----------

df = (
    spark.read.option("header", True)
    .option("inferSchema", True)
    .csv("Files/cr4a/spark/meter_readings.csv")
)
query = df.groupBy("feeder").sum("kwh")
started = time.monotonic()
rows_out = query.count()
seconds = round(time.monotonic() - started, 3)
assert df.count() == 500
assert rows_out <= 12, rows_out
record = {"native": NATIVE, "rows_out": rows_out, "seconds": seconds}
print(json.dumps(record))

# COMMAND ----------

# MAGIC %md
# MAGIC Append `record` to a local `benchmark_runs.json` (baseline vs candidate) and run
# MAGIC `compare_runs` from `local_validation.py` on your machine. Do not publish a
# MAGIC ratio from fewer than 3 comparable runs per side.
# MAGIC
# MAGIC Cleanup: nothing persisted. Stop the session (Run > Stop session) so the pool
# MAGIC releases capacity.

# COMMAND ----------

notebookutils.notebook.exit(json.dumps(record))
