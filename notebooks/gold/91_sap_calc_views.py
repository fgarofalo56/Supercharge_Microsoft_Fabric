# Databricks notebook source
# MAGIC %md
# MAGIC # Gold Layer: SAP Calculation Views Rebuilt
# MAGIC
# MAGIC Rebuild two typical HANA calculation views as gold tables: a sales revenue view with
# MAGIC currency conversion, and a general ledger P&L over an account hierarchy.
# MAGIC
# MAGIC ## Outputs
# MAGIC | Table | HANA construct it replaces |
# MAGIC |-------|----------------------------|
# MAGIC | gold_sap_sales_revenue | calculation view with a currency-conversion node and input parameters |
# MAGIC | gold_sap_gl_pnl | calculation view over the financial statement version (level hierarchy) |
# MAGIC | gold_sap_company | the company code dimension |
# MAGIC
# MAGIC ## Parameters
# MAGIC `TARGET_CURRENCY` and `RATE_TYPE` mirror the input parameters of the HANA view
# MAGIC (target currency and exchange rate type). Change them and rerun to get another currency.
# MAGIC
# MAGIC ## Sources
# MAGIC - **silver_sap_billing_item**, **silver_sap_order_item**, **silver_sap_gl_line**,
# MAGIC   **silver_sap_gl_hierarchy**, **silver_sap_fx_rate**, **silver_sap_company**
# MAGIC
# MAGIC Cells marked `PURE-LOGIC` use only pandas, so the repo's unit tests run them without Spark.
# MAGIC The volumes here are small. At production volume, port the same logic to Spark joins.

# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/tutorials/58-sap-to-fabric/README.md`
# MAGIC - `docs/best-practices/migration-patterns.md`
# MAGIC
# COMMAND ----------

# MAGIC %md
# MAGIC ## Configuration (parameter cell)

# COMMAND ----------

# Input parameters, as on the HANA calculation view
TARGET_CURRENCY = "USD"  # HANA: target currency input parameter
RATE_TYPE = "M"  # HANA: exchange rate type (TCURR.KURST), M = average rate
PNL_ROOT = "PL"  # level 1 node of the profit and loss branch

SILVER = "lh_silver"
SALES_TABLE = "lh_gold.gold_sap_sales_revenue"
PNL_TABLE = "lh_gold.gold_sap_gl_pnl"
COMPANY_TABLE = "lh_gold.gold_sap_company"

print(f"Target currency: {TARGET_CURRENCY}, rate type: {RATE_TYPE}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Pure logic: currency conversion
# MAGIC
# MAGIC `silver_sap_fx_rate` already holds one `rate_to_target` multiplier per rate row, with the
# MAGIC inverted dates, indirect quotes and factors resolved. Conversion is then a lookup of the
# MAGIC rate in force on the document date (the latest `valid_from` on or before it) and a
# MAGIC multiplication. Rates in the table all point at one currency (here USD). A target other than
# MAGIC that currency is reached through it: `rate(from) / rate(target)`.
# MAGIC
# MAGIC A missing rate raises an error. A silent gap would give plausible but wrong totals.

# COMMAND ----------

# PURE-LOGIC
import numpy as np
import pandas as pd


def _rates_to_pivot(fx, ccy, dates, rate_type):
    """Multiplier from each currency to the rate table's own to-currency, on each date."""
    fx = fx[fx["rate_type"] == rate_type]
    pivots = fx["to_currency"].unique()
    if len(pivots) != 1:
        raise ValueError(f"rate type {rate_type!r} must point at one currency, found {list(pivots)}")
    pivot = str(pivots[0])
    cc = pd.Series(ccy).astype(str).to_numpy()
    left = pd.DataFrame(
        {
            "ccy": cc,
            "d": pd.to_datetime(pd.Series(dates)).astype("datetime64[ns]").to_numpy(),
            "pos": np.arange(len(cc)),
        }
    ).sort_values("d")
    right = fx[["from_currency", "valid_from", "valid_to", "rate_to_target"]].copy()
    right["valid_from"] = pd.to_datetime(right["valid_from"]).astype("datetime64[ns]")
    right["valid_to"] = pd.to_datetime(right["valid_to"]).astype("datetime64[ns]")
    right = right.sort_values("valid_from")
    merged = pd.merge_asof(
        left,
        right,
        left_on="d",
        right_on="valid_from",
        left_by="ccy",
        right_by="from_currency",
        direction="backward",
    )
    expired = merged["valid_to"].notna() & (merged["d"] > merged["valid_to"])
    merged.loc[expired, "rate_to_target"] = np.nan
    out = np.full(len(cc), np.nan)
    out[merged["pos"].to_numpy()] = merged["rate_to_target"].to_numpy()
    out[cc == pivot] = 1.0
    return out, pivot


def conversion_rate(fx, ccy, dates, target, rate_type="M"):
    """Rate to multiply an amount in ``ccy`` by to get ``target``, in force on ``dates``."""
    num, pivot = _rates_to_pivot(fx, ccy, dates, rate_type)
    if target == pivot:
        den = 1.0
    else:
        den, _ = _rates_to_pivot(fx, [target] * len(num), dates, rate_type)
    rate = num / den
    missing = np.isnan(rate)
    if missing.any():
        pairs = sorted(
            {
                (str(c), str(pd.Timestamp(d).date()))
                for c, d in zip(
                    np.asarray(ccy)[missing],
                    np.asarray(pd.to_datetime(pd.Series(dates)))[missing],
                    strict=True,
                )
            }
        )[:5]
        raise ValueError(f"no {rate_type} rate to {target} for {pairs}")
    return rate


def month_start(dates):
    return pd.to_datetime(pd.Series(dates)).dt.to_period("M").dt.to_timestamp()


# COMMAND ----------

# MAGIC %md
# MAGIC ## Pure logic: the two views
# MAGIC
# MAGIC **Sales revenue.** Billing items convert at the rate in force on the billing date and order
# MAGIC items at the rate in force on the order date. The constant-currency column converts every
# MAGIC billing item at the rate in force on the first month of history, so
# MAGIC `billed_net_target - billed_net_target_constant` is the currency effect. Billed and ordered
# MAGIC rows aggregate onto the same month grain.
# MAGIC
# MAGIC **GL P&L.** Each GL line takes its level 1, 2 and 3 nodes from the hierarchy through its
# MAGIC account. The P&L branch keeps its lines and reports them with the sign flipped
# MAGIC (`amount_local = -signed_amount_local`), so revenue is positive, costs are negative and
# MAGIC operating profit is the sum. Each line converts at the rate in force on its posting date.

# COMMAND ----------

# PURE-LOGIC
SALES_KEYS = [
    "month",
    "sales_org",
    "company_code",
    "material_group",
    "customer_country",
    "document_currency",
]


def build_sales_revenue(billing, orders, fx, target, rate_type="M"):
    b = billing.copy()
    o = orders.copy()
    b["month"] = month_start(b["billing_date"]).to_numpy()
    o["month"] = month_start(o["order_date"]).to_numpy()
    first_month = min(b["month"].min(), o["month"].min())

    rate = conversion_rate(fx, b["document_currency"], b["billing_date"], target, rate_type)
    rate_const = conversion_rate(
        fx, b["document_currency"], [first_month] * len(b), target, rate_type
    )
    b["billed_net_target"] = b["net_value"].astype(float) * rate
    b["billed_net_target_constant"] = b["net_value"].astype(float) * rate_const
    o_rate = conversion_rate(fx, o["document_currency"], o["order_date"], target, rate_type)
    o["ordered_net_target"] = o["net_value"].astype(float) * o_rate

    b_agg = (
        b.groupby(SALES_KEYS, dropna=False)
        .agg(
            billed_net_doc=("net_value", "sum"),
            billed_net_target=("billed_net_target", "sum"),
            billed_net_target_constant=("billed_net_target_constant", "sum"),
            billed_quantity=("billed_quantity", "sum"),
            billing_documents=("billing_document", "nunique"),
        )
        .reset_index()
    )
    o_agg = (
        o.groupby(SALES_KEYS, dropna=False)
        .agg(ordered_net_target=("ordered_net_target", "sum"))
        .reset_index()
    )
    out = b_agg.merge(o_agg, on=SALES_KEYS, how="outer")
    for c in [
        "billed_net_doc",
        "billed_net_target",
        "billed_net_target_constant",
        "billed_quantity",
        "billing_documents",
        "ordered_net_target",
    ]:
        out[c] = out[c].fillna(0)
    out["billing_documents"] = out["billing_documents"].astype("int64")
    out["target_currency"] = target
    for c in ["billed_net_doc", "billed_net_target", "billed_net_target_constant", "ordered_net_target"]:
        out[c] = out[c].round(2)
    cols = [
        "month",
        "sales_org",
        "company_code",
        "material_group",
        "customer_country",
        "document_currency",
        "target_currency",
        "billed_net_doc",
        "billed_net_target",
        "billed_net_target_constant",
        "ordered_net_target",
        "billed_quantity",
        "billing_documents",
    ]
    return out[cols].sort_values(SALES_KEYS).reset_index(drop=True)


PNL_KEYS = [
    "month",
    "company_code",
    "local_currency",
    "level1_node",
    "level1_text",
    "level2_node",
    "level2_text",
    "level3_node",
    "level3_text",
    "gl_account",
]


def build_gl_pnl(gl_line, hierarchy, fx, target, rate_type="M", root="PL"):
    pnl = gl_line.merge(hierarchy, on="gl_account", how="inner")
    pnl = pnl[pnl["level1_node"] == root].copy()
    pnl["month"] = month_start(pnl["posting_date"]).to_numpy()
    pnl["amount_local"] = -pnl["signed_amount_local"].astype(float)
    rate = conversion_rate(fx, pnl["local_currency"], pnl["posting_date"], target, rate_type)
    pnl["amount_target"] = pnl["amount_local"] * rate
    out = pnl.groupby(PNL_KEYS, dropna=False)[["amount_local", "amount_target"]].sum().reset_index()
    out["target_currency"] = target
    out["amount_local"] = out["amount_local"].round(2)
    out["amount_target"] = out["amount_target"].round(2)
    cols = [*PNL_KEYS[:3], "target_currency", *PNL_KEYS[3:], "amount_local", "amount_target"]
    return out[cols].sort_values(PNL_KEYS).reset_index(drop=True)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Maintenance helper
# MAGIC
# MAGIC `optimize_table` compacts a Delta table and Z-orders only on non-partition columns, and never fails the pipeline.

# COMMAND ----------


def optimize_table(table: str, zorder_cols: list[str] | None = None) -> None:
    """OPTIMIZE a Delta table; Z-order only on non-partition columns (Delta forbids partition columns)."""
    try:
        parts = set(spark.sql(f"DESCRIBE DETAIL {table}").first()["partitionColumns"] or [])
        cols = [c for c in (zorder_cols or []) if c not in parts]
        spark.sql(f"OPTIMIZE {table}" + (f" ZORDER BY ({', '.join(cols)})" if cols else ""))
    except Exception as exc:  # maintenance must never fail the pipeline
        print(f"OPTIMIZE skipped for {table}: {exc}")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Read Silver

# COMMAND ----------

from pyspark.sql.functions import col, current_timestamp

fx = spark.table(f"{SILVER}.silver_sap_fx_rate").toPandas()
billing = spark.table(f"{SILVER}.silver_sap_billing_item").toPandas()
orders = spark.table(f"{SILVER}.silver_sap_order_item").toPandas()
gl_line = spark.table(f"{SILVER}.silver_sap_gl_line").toPandas()
hierarchy = spark.table(f"{SILVER}.silver_sap_gl_hierarchy").toPandas()
print(
    f"fx {len(fx):,} | billing items {len(billing):,} | order items {len(orders):,} | "
    f"GL lines {len(gl_line):,} | hierarchy accounts {len(hierarchy):,}"
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## gold_sap_sales_revenue

# COMMAND ----------

sales = build_sales_revenue(billing, orders, fx, TARGET_CURRENCY, RATE_TYPE)
sales["month"] = sales["month"].dt.date

(
    spark.createDataFrame(sales)
    .withColumn("billing_documents", col("billing_documents").cast("long"))
    .withColumn("_gold_processed_at", current_timestamp())
    .write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(SALES_TABLE)
)
sales_rows = spark.table(SALES_TABLE).count()
print(f"gold_sap_sales_revenue rows: {sales_rows:,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## gold_sap_gl_pnl

# COMMAND ----------

pnl = build_gl_pnl(gl_line, hierarchy, fx, TARGET_CURRENCY, RATE_TYPE, PNL_ROOT)
pnl["month"] = pnl["month"].dt.date

(
    spark.createDataFrame(pnl)
    .withColumn("_gold_processed_at", current_timestamp())
    .write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(PNL_TABLE)
)
pnl_rows = spark.table(PNL_TABLE).count()
print(f"gold_sap_gl_pnl rows: {pnl_rows:,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## gold_sap_company

# COMMAND ----------

(
    spark.table(f"{SILVER}.silver_sap_company")
    .select("company_code", "company_name", "local_currency", "country", "sales_org", "sales_org_name")
    .withColumn("_gold_processed_at", current_timestamp())
    .write.format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(COMPANY_TABLE)
)
print(f"gold_sap_company rows: {spark.table(COMPANY_TABLE).count():,}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Reconciliation
# MAGIC
# MAGIC The gold P&L must equal the sign-flipped sum of the P&L lines in the GL, per company code,
# MAGIC at every hierarchy level. The billed total in document currency must equal the silver
# MAGIC billing total.

# COMMAND ----------

gl_pl = gl_line.merge(hierarchy, on="gl_account")
gl_pl = gl_pl[gl_pl["level1_node"] == PNL_ROOT]
source_total = -gl_pl["signed_amount_local"].sum()
gold_total = pnl["amount_local"].sum()
print(f"P&L operating profit, local currencies mixed: source {source_total:,.2f} | gold {gold_total:,.2f}")
assert abs(source_total - gold_total) < 1.0, "gold P&L does not reconcile to the GL lines"

for level in ("level1_node", "level2_node", "level3_node"):
    src = (-gl_pl.groupby(["company_code", level])["signed_amount_local"].sum()).round(2)
    got = pnl.groupby(["company_code", level])["amount_local"].sum().round(2)
    diff = (src - got).abs().max()
    print(f"  {level}: max difference per company code {diff:.2f}")
    assert diff < 1.0, f"{level} does not reconcile"

billed_doc = billing["net_value"].sum()
assert abs(billed_doc - sales["billed_net_doc"].sum()) < 1.0, "billed total does not reconcile"
effect = (sales["billed_net_target"] - sales["billed_net_target_constant"]).sum()
print(f"Currency effect on billed revenue (target minus constant currency): {effect:,.2f} {TARGET_CURRENCY}")

# COMMAND ----------

optimize_table(SALES_TABLE, ["sales_org", "material_group"])
optimize_table(PNL_TABLE, ["company_code", "gl_account"])
optimize_table(COMPANY_TABLE, ["company_code"])
print("Gold tables optimized")

# COMMAND ----------

display(
    spark.sql(
        f"""
        SELECT material_group,
               ROUND(SUM(billed_net_target), 0) AS billed_net_target,
               ROUND(100 * SUM(billed_net_target) / SUM(SUM(billed_net_target)) OVER (), 1) AS share_pct
        FROM {SALES_TABLE}
        GROUP BY material_group
        ORDER BY billed_net_target DESC
        """
    )
)

# COMMAND ----------

# Checkpoint
checkpoint_path = "Files/checkpoints/gold"
mssparkutils.fs.put(
    f"{checkpoint_path}/sap_last_run.txt",
    f"sales={sales_rows}|pnl={pnl_rows}|target={TARGET_CURRENCY}",
    True,
)
print("Gold checkpoint written")
