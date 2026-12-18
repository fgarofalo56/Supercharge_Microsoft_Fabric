# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze Layer: SAP ERP Extract
# MAGIC
# MAGIC Load the twelve SAP-shaped extract files into the Bronze layer exactly as extracted.
# MAGIC SAP table and field names stay uppercase (`VBELN`, `MATKL`, `VKORG`, `HKONT`), the way a
# MAGIC migration team sees them in the source system. Dates stay `YYYYMMDD` text and `TCURR.GDATU`
# MAGIC stays in SAP's inverted form. Nothing is converted here; Silver does that.
# MAGIC
# MAGIC ## Data Source
# MAGIC - **Type:** Parquet files standing in for an SAP table extract (Copy job, SAP Table connector or Open Mirroring)
# MAGIC - **Location:** Files/output/bronze_sap_*.parquet
# MAGIC - **Data:** synthetic, invented company, customer and material names
# MAGIC
# MAGIC ## Targets
# MAGIC | Table | SAP source |
# MAGIC |-------|------------|
# MAGIC | bronze_sap_t001 | T001 company codes |
# MAGIC | bronze_sap_tvko | TVKO sales organisations |
# MAGIC | bronze_sap_mara | MARA material master |
# MAGIC | bronze_sap_kna1 | KNA1 customer master |
# MAGIC | bronze_sap_vbak, bronze_sap_vbap | VBAK/VBAP sales order header and item |
# MAGIC | bronze_sap_vbrk, bronze_sap_vbrp | VBRK/VBRP billing header and item |
# MAGIC | bronze_sap_bkpf, bronze_sap_bseg | BKPF/BSEG accounting document header and line |
# MAGIC | bronze_sap_tcurr | TCURR exchange rates |
# MAGIC | bronze_sap_gl_hierarchy | Financial statement version (account hierarchy) |
# MAGIC
# MAGIC - **Format:** Delta Lake, overwrite (idempotent reruns)

# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/tutorials/58-sap-to-fabric/README.md`
# MAGIC - `docs/best-practices/migration-patterns.md`
# MAGIC
# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration

# COMMAND ----------

from datetime import datetime

from pyspark.sql.functions import current_timestamp, input_file_name, lit

SOURCE_DIR = "Files/output"
SAP_TABLES = [
    "t001",
    "tvko",
    "mara",
    "kna1",
    "vbak",
    "vbap",
    "vbrk",
    "vbrp",
    "bkpf",
    "bseg",
    "tcurr",
    "gl_hierarchy",
]
BATCH_ID = datetime.now().strftime("%Y%m%d_%H%M%S")

print(f"Source directory: {SOURCE_DIR}")
print(f"Tables: {len(SAP_TABLES)}")
print(f"Batch ID: {BATCH_ID}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Load Each Extract As-Is
# MAGIC
# MAGIC No renames and no casts. The load metadata columns are the only additions.

# COMMAND ----------

counts = {}
for name in SAP_TABLES:
    source = f"{SOURCE_DIR}/bronze_sap_{name}.parquet"
    target = f"lh_bronze.bronze_sap_{name}"
    df = (
        spark.read.parquet(source)
        .withColumn("_fabric_ingested_at", current_timestamp())
        .withColumn("_fabric_batch_id", lit(BATCH_ID))
        .withColumn("_fabric_source_file", input_file_name())
    )
    (
        df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .saveAsTable(target)
    )
    counts[name] = spark.table(target).count()
    print(f"{target}: {counts[name]:,} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Data Quality Checks (Bronze)
# MAGIC
# MAGIC Minimal validation: the keys that every later join relies on must be present.

# COMMAND ----------

KEY_CHECKS = {
    "vbak": "VBELN",
    "vbap": "VBELN",
    "vbrk": "VBELN",
    "vbrp": "VBELN",
    "bkpf": "BELNR",
    "bseg": "BELNR",
    "mara": "MATNR",
    "kna1": "KUNNR",
}
for name, key in KEY_CHECKS.items():
    nulls = spark.table(f"lh_bronze.bronze_sap_{name}").filter(f"{key} IS NULL").count()
    print(f"  null {key} in {name}: {nulls}")
    assert nulls == 0, f"Found {nulls} null {key} rows in bronze_sap_{name}"

assert counts["vbrp"] > 0 and counts["bseg"] > 0, "billing items and GL lines must not be empty"

# COMMAND ----------

# MAGIC %md
# MAGIC ## Post-Ingestion Summary

# COMMAND ----------

display(
    spark.sql(
        f"""
        SELECT VKORG, WAERK, COUNT(*) AS billing_documents,
               MIN(FKDAT) AS first_billing_date, MAX(FKDAT) AS last_billing_date
        FROM lh_bronze.bronze_sap_vbrk
        WHERE _fabric_batch_id = '{BATCH_ID}'
        GROUP BY VKORG, WAERK
        ORDER BY VKORG
        """
    )
)

# COMMAND ----------

# Record checkpoint for downstream
checkpoint_path = "Files/checkpoints/bronze_sap_erp"
mssparkutils.fs.put(
    f"{checkpoint_path}/last_batch.txt",
    f"{BATCH_ID}|{sum(counts.values())}|{datetime.now().isoformat()}",
    True,
)
print(f"Checkpoint written: {checkpoint_path}/last_batch.txt")
