"""OPENROWSET type inference and an explicit WITH schema, simulated.

LOCAL SIMULATION - not executed in Fabric. PUBLIC PREVIEW: reading files from
OneLake paths with OPENROWSET is in preview (Learn, read 2026-12-19:
https://learn.microsoft.com/fabric/data-warehouse/browse-file-content-with-openrowset).

What Learn says: column types are estimated from a sample of the data; if the
sample is not representative the types or sizes can be unexpected; the WITH
clause sets types explicitly; CSV needs HEADER_ROW=True to take names from the
first row.

Demo assumptions (Learn does not state them, so they are printed and listed):

* ASSUME_SAMPLE: the sample is the first 5 data rows of the first file read.
  Learn gives no sample size and does not say which files are sampled.
* ASSUME_INFERENCE: whole numbers infer ``int``, other numbers ``float``,
  ISO dates ``date``, anything else ``varchar(8000)``. Learn gives no algorithm.
* ASSUME_EXTRA_COLUMN: a column that appears only in a later file is not in a
  schema inferred from the first file. Learn does not say what happens.
* ASSUME_MISSING_COLUMN: with a WITH schema, a column absent from a file reads
  as NULL. Learn does not say what happens.
* ASSUME_CONVERSION_ERROR: the conversion error wording is the demo's.
"""

from __future__ import annotations

import csv
import re
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pathlib import Path

SAMPLE_ROWS = 5
FILES = ["sales_2026_01.csv", "sales_2026_02.csv", "sales_2026_03.csv"]
ASSUME_SAMPLE = (
    f"the sample is the first {SAMPLE_ROWS} data rows of the first file read"
)
ASSUME_INFERENCE = "int, float, date and varchar(8000) from the sampled text"
ASSUME_EXTRA_COLUMN = "a column only in a later file is absent from the inferred schema"
ASSUME_MISSING_COLUMN = "with a WITH schema, a column absent from a file reads as NULL"
ASSUME_CONVERSION_ERROR = "the conversion error wording"

# The explicit schema that fixes the drift. Same text goes into the T-SQL.
EXPLICIT_SCHEMA = [
    ("sale_id", "int"),
    ("region", "varchar(16)"),
    ("units", "int"),
    ("unit_price", "decimal(9,2)"),
    ("sold_on", "date"),
    ("store_code", "varchar(16)"),
    ("promo_code", "varchar(16)"),
]
ONELAKE_URL = "https://onelake.dfs.fabric.microsoft.com/<workspaceId>/<lakehouseId>/Files/latest/{name}"

_INT = re.compile(r"-?\d+")
_FLOAT = re.compile(r"-?\d+\.\d+")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class ConversionError(Exception):
    """A value does not fit the column type."""


def read_file(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Read one CSV with a header row (HEADER_ROW=True)."""
    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = list(reader.fieldnames or [])
        return header, list(reader)


def infer_type(values: list[str]) -> str:
    """Infer one column type from sampled text (ASSUME_INFERENCE)."""
    if values and all(_INT.fullmatch(v) for v in values):
        return "int"
    if values and all(_INT.fullmatch(v) or _FLOAT.fullmatch(v) for v in values):
        return "float"
    if values and all(_DATE.fullmatch(v) for v in values):
        return "date"
    return "varchar(8000)"


def infer_schema(path: Path) -> list[tuple[str, str]]:
    """Infer a schema from the sample of one file (ASSUME_SAMPLE)."""
    header, rows = read_file(path)
    sample = rows[:SAMPLE_ROWS]
    return [(col, infer_type([r[col] for r in sample])) for col in header]


def convert(value: str, sql_type: str, column: str) -> object:
    """Convert one text value, or raise ConversionError (ASSUME_CONVERSION_ERROR)."""
    if value == "":
        return None
    base = sql_type.split("(")[0]
    try:
        if base == "int":
            return int(value)
        if base in ("float", "decimal"):
            return float(value)
    except ValueError:
        raise ConversionError(
            f"Error converting data type varchar to {sql_type} in column '{column}': '{value}'"
        ) from None
    if base == "date" and not _DATE.fullmatch(value):
        raise ConversionError(
            f"Error converting data type varchar to date in column '{column}': '{value}'"
        )
    return value


def read_with_schema(
    path: Path, schema: list[tuple[str, str]]
) -> tuple[list[str], list[list[object]], list[str]]:
    """Read one file through a schema. Returns names, rows, and columns the file does not return.

    Columns in the file but not in the schema are not returned (ASSUME_EXTRA_COLUMN).
    Schema columns missing from the file read as NULL (ASSUME_MISSING_COLUMN).
    """
    header, rows = read_file(path)
    out = []
    for row in rows:
        out.append([convert(row.get(c, ""), t, c) for c, t in schema])
    dropped = [c for c in header if c not in {n for n, _ in schema}]
    return [c for c, _ in schema], out, dropped


def with_clause(schema: list[tuple[str, str]]) -> str:
    """The WITH clause text for a schema."""
    return "WITH (" + ",\n      ".join(f"{c} {t}" for c, t in schema) + "\n) AS data"


def tsql(name: str, schema: list[tuple[str, str]] | None = None) -> str:
    """T-SQL that reads one file; with a schema it carries the WITH clause."""
    head = (
        "SELECT TOP 10 *\n"
        f"FROM OPENROWSET(BULK '{ONELAKE_URL.format(name=name)}',\n"
        "                FORMAT = 'CSV',\n"
        "                HEADER_ROW = TRUE)"
    )
    return head + " AS data" if schema is None else head + "\n" + with_clause(schema)
