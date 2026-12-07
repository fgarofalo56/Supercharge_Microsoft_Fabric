# Databricks notebook source
# MAGIC %md
# MAGIC # Portable notebook: lakehouse auto-binding probe (Fabric-run)
# MAGIC
# MAGIC **Not executed in Fabric (as of 2026-12-04).** A notebook that deliberately
# MAGIC avoids hard-coded workspace and lakehouse ids so the same file works after
# MAGIC Git sync or deployment-pipeline promotion. It only prints which lakehouse is
# MAGIC bound and reads one table by schema-qualified name.
# MAGIC
# MAGIC Lakehouse auto-binding is a **preview** feature (off by default). Resources in
# MAGIC Git has a 50 MB commit limit. Agent features (notebook toolkit, data
# MAGIC engineering agent) are **preview** and are not exercised here.
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/features/git-integration.md`
# MAGIC - `docs/features/notebook-resources-environments.md`
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC
# COMMAND ----------

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
import notebookutils  # provided by the Fabric runtime

# COMMAND ----------

context = notebookutils.runtime.context
print("workspace:", context.get("currentWorkspaceName"))
print("default lakehouse:", context.get("defaultLakehouseName"))
assert context.get("defaultLakehouseName"), (
    "no default lakehouse bound: check auto-binding / deployment rules"
)

# COMMAND ----------

# Reads a table that exists in every schema-enabled lakehouse layout used by the demo.
tables = spark.sql("SHOW TABLES IN dbo")
print(f"dbo tables: {tables.count()}")
notebookutils.notebook.exit(context.get("defaultLakehouseName") or "")
