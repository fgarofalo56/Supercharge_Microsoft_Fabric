# Databricks notebook source
# MAGIC %md
# MAGIC # Silver Layer: SAP ERP Conformed Tables
# MAGIC
# MAGIC Turn the SAP extracts into typed, readable tables. This is the mapping a migration team
# MAGIC does by hand: SAP field names become snake_case names, `YYYYMMDD` text becomes a date,
# MAGIC and the SAP-specific encodings are resolved once so Gold never sees them.
# MAGIC
# MAGIC ## Outputs
# MAGIC | Table | Built from | What changes |
# MAGIC |-------|------------|--------------|
# MAGIC | silver_sap_company | T001 + TVKO | company code with its currency, country and sales org |
# MAGIC | silver_sap_billing_item | VBRK + VBRP + MARA + TVKO + KNA1 | one row per billing item, material group and customer country attached |
# MAGIC | silver_sap_order_item | VBAK + VBAP + MARA + TVKO + KNA1 | one row per sales order item |
# MAGIC | silver_sap_gl_line | BKPF + BSEG + hierarchy leaf | one row per GL line with `signed_amount_local` (S = plus, H = minus) |
# MAGIC | silver_sap_fx_rate | TCURR | `GDATU` un-inverted, indirect quotes and factors resolved to one multiplier, `valid_to` derived |
# MAGIC | silver_sap_gl_hierarchy | financial statement version | one row per account with its level 1, 2 and 3 node |
# MAGIC
# MAGIC Cells marked `PURE-LOGIC` use only pandas, so the repo's unit tests run them without Spark.

# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/tutorials/58-sap-to-fabric/README.md`
# MAGIC - `docs/best-practices/migration-patterns.md`
# MAGIC
# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration

# COMMAND ----------

import numpy as np
import pandas as pd
from pyspark.sql.functions import col, current_timestamp, to_date, when
from pyspark.sql.types import (
    DateType,
    DoubleType,
    StringType,
    StructField,
    StructType,
)

BRONZE = "lh_bronze"
SILVER = "lh_silver"

print(f"Source lakehouse: {BRONZE}")
print(f"Target lakehouse: {SILVER}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Pure logic: exchange rates and the account hierarchy
# MAGIC
# MAGIC `TCURR` is where SAP's storage quirks live:
# MAGIC - `GDATU` is stored inverted, `99999999 - YYYYMMDD` as text, so the newest rate sorts first.
# MAGIC - `UKURS` is negative for an indirect quotation, which means "units of the from-currency per
# MAGIC   one unit of the to-currency". The multiplier is `1 / abs(UKURS)`.
# MAGIC - `FFACT` and `TFACT` scale the quotation (JPY is quoted per 100). The amount is
# MAGIC   `amount * rate * TFACT / FFACT`.
# MAGIC
# MAGIC `build_fx_rate` resolves all three into one `rate_to_target` multiplier per row.

# COMMAND ----------

# PURE-LOGIC
import numpy as np
import pandas as pd


def uninvert_gdatu(gdatu) -> str:
    """SAP stores TCURR.GDATU as 99999999 - YYYYMMDD. Return the real YYYYMMDD."""
    return f"{99999999 - int(gdatu):08d}"


def build_fx_rate(tcurr: pd.DataFrame) -> pd.DataFrame:
    """TCURR (SAP names, as extracted) -> one row per rate with a single multiplier.

    SAP field names are kept in the comments. ``valid_to`` is the day before the next
    ``valid_from`` of the same rate type and currency pair; the newest row has no end.
    """
    ukurs = tcurr["UKURS"].astype(float).to_numpy()  # UKURS: exchange rate, negative = indirect
    ffact = tcurr["FFACT"].astype(float).to_numpy()  # FFACT: from factor
    tfact = tcurr["TFACT"].astype(float).to_numpy()  # TFACT: to factor
    if (ukurs == 0).any():
        raise ValueError("TCURR has a rate of 0; SAP does not allow it")
    direct = np.where(ukurs > 0, ukurs, 1.0 / np.abs(ukurs))
    out = pd.DataFrame(
        {
            "rate_type": tcurr["KURST"].astype(str).to_numpy(),  # KURST
            "from_currency": tcurr["FCURR"].astype(str).to_numpy(),  # FCURR
            "to_currency": tcurr["TCURR"].astype(str).to_numpy(),  # TCURR
            "valid_from": pd.to_datetime(
                [uninvert_gdatu(g) for g in tcurr["GDATU"]], format="%Y%m%d"
            ),  # GDATU, un-inverted
            "exchange_rate_raw": ukurs,  # UKURS as stored
            "from_factor": ffact,  # FFACT
            "to_factor": tfact,  # TFACT
            "rate_to_target": direct * tfact / ffact,  # multiplier: amount * rate_to_target
        }
    )
    keys = ["rate_type", "from_currency", "to_currency"]
    out = out.sort_values([*keys, "valid_from"]).reset_index(drop=True)
    next_from = out.groupby(keys)["valid_from"].shift(-1)
    out["valid_to"] = next_from - pd.Timedelta(days=1)
    return out


def flatten_hierarchy(h: pd.DataFrame) -> pd.DataFrame:
    """Financial statement version (node tree) -> one row per account with its three levels.

    ``h`` has node_id, parent_node_id, node_text, level and HKONT (leaves only).
    """
    nodes = {
        r["node_id"]: r
        for r in h.to_dict("records")
    }
    rows = []
    for r in nodes.values():
        account = r["HKONT"]
        if account is None or (isinstance(account, float) and np.isnan(account)):
            continue
        chain = {}
        cur = r
        while cur is not None:
            chain[int(cur["level"])] = cur
            parent = cur["parent_node_id"]
            cur = nodes.get(parent) if isinstance(parent, str) else None
        if set(chain) != {1, 2, 3}:
            raise ValueError(f"account {account} does not sit on a 3-level path")
        rows.append(
            {
                "gl_account": str(account),  # HKONT
                "level1_node": chain[1]["node_id"],
                "level1_text": chain[1]["node_text"],
                "level2_node": chain[2]["node_id"],
                "level2_text": chain[2]["node_text"],
                "level3_node": chain[3]["node_id"],
                "level3_text": chain[3]["node_text"],
            }
        )
    return pd.DataFrame(rows).sort_values("gl_account").reset_index(drop=True)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Helper: pandas to Spark
# MAGIC
# MAGIC The rate and hierarchy tables are tiny, so they go through pandas and come back with an
# MAGIC explicit schema. Python dates and `None` keep `valid_to` a real nullable date.

# COMMAND ----------


def to_spark(pdf: pd.DataFrame, schema: StructType):
    rows = []
    for row in pdf.itertuples(index=False, name=None):
        vals = []
        for v in row:
            if isinstance(v, pd.Timestamp):
                vals.append(v.date())
            elif v is pd.NaT or (isinstance(v, float) and np.isnan(v)):
                vals.append(None)
            elif hasattr(v, "item"):
                vals.append(v.item())
            else:
                vals.append(v)
        rows.append(tuple(vals))
    return spark.createDataFrame(rows, schema)


# COMMAND ----------

# MAGIC %md
# MAGIC ## silver_sap_fx_rate (TCURR)

# COMMAND ----------

fx = build_fx_rate(spark.table(f"{BRONZE}.bronze_sap_tcurr").toPandas())
fx_schema = StructType(
    [
        StructField("rate_type", StringType()),
        StructField("from_currency", StringType()),
        StructField("to_currency", StringType()),
        StructField("valid_from", DateType()),
        StructField("exchange_rate_raw", DoubleType()),
        StructField("from_factor", DoubleType()),
        StructField("to_factor", DoubleType()),
        StructField("rate_to_target", DoubleType()),
        StructField("valid_to", DateType()),
    ]
)
(
    to_spark(fx, fx_schema)
    .withColumn("_silver_processed_at", current_timestamp())
    .write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{SILVER}.silver_sap_fx_rate")
)
print(f"silver_sap_fx_rate rows: {spark.table(f'{SILVER}.silver_sap_fx_rate').count():,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## silver_sap_gl_hierarchy (financial statement version)

# COMMAND ----------

hier = flatten_hierarchy(spark.table(f"{BRONZE}.bronze_sap_gl_hierarchy").toPandas())
hier_schema = StructType([StructField(c, StringType()) for c in hier.columns])
(
    to_spark(hier, hier_schema)
    .withColumn("_silver_processed_at", current_timestamp())
    .write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{SILVER}.silver_sap_gl_hierarchy")
)
print(f"silver_sap_gl_hierarchy rows: {spark.table(f'{SILVER}.silver_sap_gl_hierarchy').count():,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## silver_sap_company (T001 + TVKO)

# COMMAND ----------

t001 = spark.table(f"{BRONZE}.bronze_sap_t001")
tvko = spark.table(f"{BRONZE}.bronze_sap_tvko")

df_company = (
    t001.join(tvko, "BUKRS", "left")
    .select(
        col("BUKRS").alias("company_code"),  # T001.BUKRS
        col("BUTXT").alias("company_name"),  # T001.BUTXT
        col("WAERS").alias("local_currency"),  # T001.WAERS
        col("LAND1").alias("country"),  # T001.LAND1
        col("VKORG").alias("sales_org"),  # TVKO.VKORG
        col("VTEXT").alias("sales_org_name"),  # TVKO.VTEXT
    )
    .withColumn("_silver_processed_at", current_timestamp())
)
(
    df_company.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{SILVER}.silver_sap_company")
)
print(f"silver_sap_company rows: {spark.table(f'{SILVER}.silver_sap_company').count():,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Shared lookups
# MAGIC
# MAGIC Material group comes from MARA, company code from TVKO and the customer country from KNA1.

# COMMAND ----------

mara = spark.table(f"{BRONZE}.bronze_sap_mara").select(
    "MATNR",
    col("MATKL").alias("material_group"),  # MARA.MATKL
    col("MAKTX").alias("material_description"),  # MARA.MAKTX
    col("MTART").alias("material_type"),  # MARA.MTART
    col("MEINS").alias("base_unit"),  # MARA.MEINS
)
org = tvko.select(
    "VKORG",
    col("BUKRS").alias("company_code"),  # TVKO.BUKRS
    col("VTEXT").alias("sales_org_name"),  # TVKO.VTEXT
)
cust = spark.table(f"{BRONZE}.bronze_sap_kna1").select(
    "KUNNR",
    col("LAND1").alias("customer_country"),  # KNA1.LAND1
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## silver_sap_billing_item (VBRK + VBRP)

# COMMAND ----------

vbrk = spark.table(f"{BRONZE}.bronze_sap_vbrk").select(
    "VBELN",
    col("FKART").alias("billing_type"),  # VBRK.FKART
    to_date(col("FKDAT"), "yyyyMMdd").alias("billing_date"),  # VBRK.FKDAT
    col("VKORG").alias("sales_org"),  # VBRK.VKORG
    col("KUNAG").alias("sold_to_customer"),  # VBRK.KUNAG
    col("WAERK").alias("document_currency"),  # VBRK.WAERK
)
vbrp = spark.table(f"{BRONZE}.bronze_sap_vbrp").select(
    col("VBELN").alias("billing_document"),  # VBRP.VBELN
    col("POSNR").alias("billing_item"),  # VBRP.POSNR
    "MATNR",
    col("FKIMG").alias("billed_quantity"),  # VBRP.FKIMG
    col("NETWR").alias("net_value"),  # VBRP.NETWR, in document currency
    col("AUBEL").alias("sales_order"),  # VBRP.AUBEL
    col("AUPOS").alias("sales_order_item"),  # VBRP.AUPOS
)

df_billing = (
    vbrp.join(vbrk, vbrp["billing_document"] == vbrk["VBELN"], "inner")
    .join(org, vbrk["sales_org"] == org["VKORG"], "left")
    .join(mara, "MATNR", "left")
    .join(cust, vbrk["sold_to_customer"] == cust["KUNNR"], "left")
    .select(
        "billing_document",
        "billing_item",
        "billing_type",
        "billing_date",
        "sales_org",
        "sales_org_name",
        "company_code",
        "sold_to_customer",
        "customer_country",
        "document_currency",
        col("MATNR").alias("material"),  # VBRP.MATNR
        "material_group",
        "material_description",
        "material_type",
        "base_unit",
        "billed_quantity",
        "net_value",
        "sales_order",
        "sales_order_item",
    )
    .withColumn("_silver_processed_at", current_timestamp())
)
(
    df_billing.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{SILVER}.silver_sap_billing_item")
)
print(f"silver_sap_billing_item rows: {spark.table(f'{SILVER}.silver_sap_billing_item').count():,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## silver_sap_order_item (VBAK + VBAP)

# COMMAND ----------

vbak = spark.table(f"{BRONZE}.bronze_sap_vbak").select(
    "VBELN",
    to_date(col("AUDAT"), "yyyyMMdd").alias("order_date"),  # VBAK.AUDAT
    col("VKORG").alias("sales_org"),  # VBAK.VKORG
    col("VTWEG").alias("distribution_channel"),  # VBAK.VTWEG
    col("SPART").alias("division"),  # VBAK.SPART
    col("KUNNR").alias("sold_to_customer"),  # VBAK.KUNNR
    col("WAERK").alias("document_currency"),  # VBAK.WAERK
)
vbap = spark.table(f"{BRONZE}.bronze_sap_vbap").select(
    col("VBELN").alias("sales_order"),  # VBAP.VBELN
    col("POSNR").alias("sales_order_item"),  # VBAP.POSNR
    "MATNR",
    col("KWMENG").alias("ordered_quantity"),  # VBAP.KWMENG
    col("NETWR").alias("net_value"),  # VBAP.NETWR, in document currency
)

df_order = (
    vbap.join(vbak, vbap["sales_order"] == vbak["VBELN"], "inner")
    .join(org, vbak["sales_org"] == org["VKORG"], "left")
    .join(mara, "MATNR", "left")
    .join(cust, vbak["sold_to_customer"] == cust["KUNNR"], "left")
    .select(
        "sales_order",
        "sales_order_item",
        "order_date",
        "sales_org",
        "sales_org_name",
        "company_code",
        "distribution_channel",
        "division",
        "sold_to_customer",
        "customer_country",
        "document_currency",
        col("MATNR").alias("material"),  # VBAP.MATNR
        "material_group",
        "ordered_quantity",
        "net_value",
    )
    .withColumn("_silver_processed_at", current_timestamp())
)
(
    df_order.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{SILVER}.silver_sap_order_item")
)
print(f"silver_sap_order_item rows: {spark.table(f'{SILVER}.silver_sap_order_item').count():,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## silver_sap_gl_line (BKPF + BSEG)
# MAGIC
# MAGIC `BSEG.SHKZG` says whether the amount is a debit (`S`) or a credit (`H`). Both `DMBTR` and
# MAGIC `WRBTR` are positive, so the sign has to be built: `signed_amount_local` is plus for `S`
# MAGIC and minus for `H`. A balanced document sums to zero.

# COMMAND ----------

bkpf = spark.table(f"{BRONZE}.bronze_sap_bkpf").select(
    col("BUKRS").alias("company_code"),  # BKPF.BUKRS
    col("BELNR").alias("document_number"),  # BKPF.BELNR
    col("GJAHR").alias("fiscal_year"),  # BKPF.GJAHR
    col("BLART").alias("document_type"),  # BKPF.BLART
    to_date(col("BUDAT"), "yyyyMMdd").alias("posting_date"),  # BKPF.BUDAT
    col("WAERS").alias("local_currency"),  # BKPF.WAERS
)
bseg = spark.table(f"{BRONZE}.bronze_sap_bseg").select(
    col("BUKRS").alias("b_company_code"),
    col("BELNR").alias("b_document_number"),
    col("GJAHR").alias("b_fiscal_year"),
    col("BUZEI").alias("line_item"),  # BSEG.BUZEI
    col("HKONT").alias("gl_account"),  # BSEG.HKONT
    col("SHKZG").alias("debit_credit"),  # BSEG.SHKZG: S debit, H credit
    col("DMBTR").alias("amount_local"),  # BSEG.DMBTR, local currency, positive
    col("WRBTR").alias("amount_document"),  # BSEG.WRBTR, document currency, positive
)
leaf = spark.table(f"{SILVER}.silver_sap_gl_hierarchy").select(
    "gl_account", col("level3_node").alias("hierarchy_leaf")
)

df_gl = (
    bseg.join(
        bkpf,
        (bseg["b_company_code"] == bkpf["company_code"])
        & (bseg["b_document_number"] == bkpf["document_number"])
        & (bseg["b_fiscal_year"] == bkpf["fiscal_year"]),
        "inner",
    )
    .join(leaf, "gl_account", "left")
    .withColumn(
        "signed_amount_local",
        when(col("debit_credit") == "S", col("amount_local")).otherwise(-col("amount_local")),
    )
    .select(
        "company_code",
        "document_number",
        "fiscal_year",
        "line_item",
        "document_type",
        "posting_date",
        "local_currency",
        "gl_account",
        "hierarchy_leaf",
        "debit_credit",
        "amount_local",
        "amount_document",
        "signed_amount_local",
    )
    .withColumn("_silver_processed_at", current_timestamp())
)
(
    df_gl.write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{SILVER}.silver_sap_gl_line")
)
gl_rows = spark.table(f"{SILVER}.silver_sap_gl_line").count()
print(f"silver_sap_gl_line rows: {gl_rows:,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Validation
# MAGIC
# MAGIC Every accounting document must balance to zero, and every GL account must sit on the hierarchy.

# COMMAND ----------

unbalanced = spark.sql(
    f"""
    SELECT COUNT(*) AS n FROM (
        SELECT company_code, document_number, fiscal_year, ROUND(SUM(signed_amount_local), 2) AS net
        FROM {SILVER}.silver_sap_gl_line
        GROUP BY company_code, document_number, fiscal_year
        HAVING ABS(SUM(signed_amount_local)) > 1
    )
    """
).first()["n"]
unmapped = spark.table(f"{SILVER}.silver_sap_gl_line").filter("hierarchy_leaf IS NULL").count()
print(f"Unbalanced documents: {unbalanced}")
print(f"GL lines without a hierarchy leaf: {unmapped}")
assert unbalanced == 0, f"{unbalanced} accounting documents do not balance"
assert unmapped == 0, f"{unmapped} GL lines have no hierarchy leaf"

# COMMAND ----------

# Checkpoint
checkpoint_path = "Files/checkpoints/silver_sap_erp"
mssparkutils.fs.put(
    f"{checkpoint_path}/last_run.txt",
    f"gl_lines={gl_rows}",
    True,
)
print("Silver checkpoint written")
