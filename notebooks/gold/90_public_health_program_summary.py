# Databricks notebook source

# MAGIC %md
# MAGIC # Gold Layer: Public Health Reporting (Aggregate-Only Summary plus Restricted Person Table)
# MAGIC
# MAGIC EVERY row is synthetic and carries `data_label = 'SYNTHETIC'`.
# MAGIC
# MAGIC ## Target Tables
# MAGIC - `gold_public_health_program_summary` - region x program x condition group counts with small-cell suppression. **The only table a public model may contain.**
# MAGIC - `gold_public_health_person` - person-level detail. **Restricted: lakehouse only.** It exists so the deliberately over-wide anti-pattern model can be built from the same data. It is never added to the governed model.
# MAGIC
# MAGIC ## Small-cell suppression (disclosure avoidance)
# MAGIC
# MAGIC The aggregate table withholds every count below 11 (zero included): the count and every value derived from it become NULL, and `is_suppressed` is true.
# MAGIC
# MAGIC Sources for the threshold:
# MAGIC - CMS Limited Data Set (LDS) Data Use Agreement: "no Beneficiary(ies)-related data cell (e.g., admittances, discharges, patients) with a size of 1-10 will be used in publication" - https://www.cms.gov/files/document/lds-dua-terms-and-conditions.pdf
# MAGIC - CMS form CMS-R-0235L, section 8a: "no cell (eg. admittances, discharges, patients) less than 11 may be displayed. Also, no use of percentages or other mathematical formulas may be used if they result in the display of a cell less than 11" - https://www.cms.gov/Medicare/CMS-Forms/CMS-Forms/downloads/cms-r-0235l.pdf
# MAGIC
# MAGIC This demo takes the stricter reading (suppress everything below 11, zero included, and every rate, average or complement that would reveal a suppressed cell).
# MAGIC
# MAGIC **Complementary suppression.** If a group of cells has a published total and exactly one cell is suppressed, the cell can be recovered by subtraction. The function therefore hides further cells in such a group until at least two are hidden and their sum is itself at least 11, repeats across every grouping that publishes totals, and reports any group whose total must be withheld. This notebook publishes NO totals (one non-overlapping cell table), so no subtraction is possible; the function is tested for the case where totals are published.
# MAGIC
# MAGIC **Limit.** Suppression lowers re-identification risk; it does not remove it. Disclosure avoidance is a statistical review, not a product feature.
# MAGIC
# MAGIC ## Related Docs
# MAGIC
# MAGIC - `docs/use-cases/governance/public-health-safe-sharing.md`
# MAGIC - `docs/best-practices/medallion-architecture-deep-dive.md`
# MAGIC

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
    lit,
)
from pyspark.sql.types import (
    BooleanType,
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)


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

T_PROGRAM_SUMMARY = "lh_gold.gold_public_health_program_summary"
T_PERSON = "lh_gold.gold_public_health_person"

print(f"Batch: {batch_id}")


# COMMAND ----------

# MAGIC %md
# MAGIC Declared gold column lists (used by the unit tests). The aggregate table has no identifier, name, date of birth, contact or payment column.

# COMMAND ----------

GOLD_COLUMNS = {
    "gold_public_health_program_summary": [
        "region",
        "program",
        "condition_group",
        "reported_count",
        "avg_months_enrolled",
        "is_suppressed",
        "data_label",
    ],
    "gold_public_health_person": [
        "person_id",
        "first_name",
        "last_name",
        "ssn",
        "birth_date",
        "email",
        "street_address",
        "program",
        "diagnosis_group",
        "region",
        "months_enrolled",
        "payment_card_number",
        "card_type",
        "card_expiry",
        "record_hash",
        "data_label",
    ],
}

# Dimension values (fictional regions). Kept in step with the generator by a unit test.
REGIONS = [f"Region {i:02d}" for i in range(1, 9)]
PROGRAMS = ["Program Alpha", "Program Beta", "Program Gamma", "Program Delta"]
CONDITION_GROUPS = [f"Condition Group {c}" for c in "ABCDEF"]

SMALL_CELL_THRESHOLD = 11
DIMENSIONS = ("region", "program", "condition_group")
DERIVED_COLUMNS = ("avg_months_enrolled",)
# Groupings (tuples of dimension names) for which a TOTAL is published next to the
# cells. Empty: this table publishes cells only, so nothing can be recovered by
# subtraction. If you add a total, list its grouping here.
PUBLISHED_TOTALS_BY = ()


# COMMAND ----------

# MAGIC %md
# MAGIC ## Suppression function (pure Python, no Spark)
# MAGIC
# MAGIC The unit tests load this very cell from the notebook source, so the tested code is the shipped code.

# COMMAND ----------

def _groups(cells, grouping):
    """Cell indexes by the values of the dimensions in ``grouping``."""
    out = {}
    for i, cell in enumerate(cells):
        out.setdefault(tuple(cell[d] for d in grouping), []).append(i)
    return out


def _determined(cells, hidden, groupings):
    """Hidden cells whose true value can be solved from the published totals.

    Each published total gives one linear equation over the hidden cells of its
    group. A hidden cell is determined when its unit vector lies in the row space
    of those equations. A group with a single hidden cell, or one whose hidden
    cells sum to zero, is determined too.
    """
    import numpy as np

    unknown = [i for i, h in enumerate(hidden) if h]
    if not unknown:
        return []
    col_of = {i: k for k, i in enumerate(unknown)}
    rows = []
    for grouping in groupings:
        for idxs in _groups(cells, grouping).values():
            members = [i for i in idxs if hidden[i]]
            if members:
                row = np.zeros(len(unknown))
                for i in members:
                    row[col_of[i]] = 1.0
                rows.append(row)
    if not rows:
        return []
    a = np.vstack(rows)
    base = np.linalg.matrix_rank(a)
    found = []
    for i in unknown:
        unit = np.zeros(len(unknown))
        unit[col_of[i]] = 1.0
        if np.linalg.matrix_rank(np.vstack([a, unit])) == base:
            found.append(i)
    return found


def suppress_small_cells(
    cells,
    threshold=SMALL_CELL_THRESHOLD,
    totals_by=(),
    derived=DERIVED_COLUMNS,
):
    """Apply small-cell and complementary suppression.

    ``cells``: list of dicts with the dimension keys, ``true_count`` (int) and any
    ``derived`` measures (averages, rates, complements).

    Returns ``(rows, withheld)``. ``rows`` has the dimension keys, ``reported_count``,
    the derived measures and ``is_suppressed``; for a suppressed cell the count and
    every derived measure are None. ``withheld`` lists ``(grouping, key)`` groups whose
    published total would still reveal a suppressed cell and so must not be published.
    """
    groupings = [tuple(g) for g in totals_by]
    hidden = [c["true_count"] < threshold for c in cells]

    def hide_smallest_visible(idxs):
        visible = [i for i in idxs if not hidden[i]]
        if not visible:
            return False
        j = min(visible, key=lambda i: (cells[i]["true_count"], i))
        hidden[j] = True
        return True

    changed = True
    while changed:
        changed = False
        for grouping in groupings:
            for idxs in _groups(cells, grouping).values():
                while True:
                    hid = [i for i in idxs if hidden[i]]
                    if not hid:
                        break
                    hidden_sum = sum(cells[i]["true_count"] for i in hid)
                    if len(hid) >= 2 and hidden_sum >= threshold:
                        break
                    if not hide_smallest_visible(idxs):
                        break
                    changed = True
        for i in _determined(cells, hidden, groupings):
            for grouping in groupings:
                for idxs in _groups(cells, grouping).values():
                    if i in idxs and hide_smallest_visible(idxs):
                        changed = True

    withheld = []
    determined = set(_determined(cells, hidden, groupings))
    for grouping in groupings:
        for key, idxs in _groups(cells, grouping).items():
            if any(hidden[i] and i in determined for i in idxs):
                withheld.append((grouping, key))

    rows = []
    for cell, is_hidden in zip(cells, hidden, strict=True):
        row = {d: cell[d] for d in DIMENSIONS}
        row["reported_count"] = None if is_hidden else int(cell["true_count"])
        for name in derived:
            row[name] = None if is_hidden else cell.get(name)
        row["is_suppressed"] = bool(is_hidden)
        rows.append(row)
    return rows, withheld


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


def write_gold(df, target_table):
    df = df.withColumn("_gold_timestamp", current_timestamp()).withColumn("_batch_id", lit(batch_id))
    try:
        df.write.format("delta") \
            .mode("overwrite") \
            .option("overwriteSchema", "true") \
            .saveAsTable(target_table)
        print(f"Wrote {target_table}")
    except Exception as e:
        print(f"ERROR writing {target_table}: {e}")
        raise


# COMMAND ----------

# MAGIC %md
# MAGIC ## Silver Input

# COMMAND ----------

df_person = spark.table("lh_silver.silver_public_health_person")


# COMMAND ----------

# MAGIC %md
# MAGIC ## Program Summary (region x program x condition group, small cells suppressed)

# COMMAND ----------

true_counts = {
    (r["region"], r["program"], r["diagnosis_group"]): (r["n"], r["avg_months"])
    for r in df_person.groupBy("region", "program", "diagnosis_group").agg(
        F.count(lit(1)).alias("n"),
        F.avg("months_enrolled").alias("avg_months"),
    ).collect()
}

# Full grid, so a cell with no people is a zero (and is suppressed) instead of a missing row.
cells = []
for region in REGIONS:
    for program in PROGRAMS:
        for condition in CONDITION_GROUPS:
            n, avg_months = true_counts.get((region, program, condition), (0, None))
            cells.append({
                "region": region,
                "program": program,
                "condition_group": condition,
                "true_count": int(n),
                "avg_months_enrolled": None if avg_months is None else round(float(avg_months), 1),
            })

summary_rows, withheld_totals = suppress_small_cells(cells, SMALL_CELL_THRESHOLD, PUBLISHED_TOTALS_BY)
n_suppressed = sum(1 for r in summary_rows if r["is_suppressed"])
print(f"Cells: {len(summary_rows)}, suppressed: {n_suppressed}, totals withheld: {len(withheld_totals)}")

summary_schema = StructType([
    StructField("region", StringType(), False),
    StructField("program", StringType(), False),
    StructField("condition_group", StringType(), False),
    StructField("reported_count", IntegerType(), True),
    StructField("avg_months_enrolled", DoubleType(), True),
    StructField("is_suppressed", BooleanType(), False),
])
df_summary = spark.createDataFrame(
    [
        (r["region"], r["program"], r["condition_group"], r["reported_count"],
         r["avg_months_enrolled"], r["is_suppressed"])
        for r in summary_rows
    ],
    schema=summary_schema,
).withColumn("data_label", lit("SYNTHETIC"))
target_table = T_PROGRAM_SUMMARY
write_gold(df_summary.select(*GOLD_COLUMNS["gold_public_health_program_summary"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Person (restricted: lakehouse only, never in the governed model)

# COMMAND ----------

df_person_gold = df_person.withColumn("data_label", lit("SYNTHETIC"))
target_table = T_PERSON
write_gold(df_person_gold.select(*GOLD_COLUMNS["gold_public_health_person"]), target_table)


# COMMAND ----------

# MAGIC %md
# MAGIC ## Optimize for Direct Lake

# COMMAND ----------

optimize_table(T_PROGRAM_SUMMARY, ["region"])
optimize_table(T_PERSON, ["person_id"])
print("Gold tables optimized")


# COMMAND ----------

# MAGIC %md
# MAGIC **Next Step:** Connect `gold_public_health_program_summary` to Power BI via Direct Lake. Do not add `gold_public_health_person` to any model that is shared outside the program.
