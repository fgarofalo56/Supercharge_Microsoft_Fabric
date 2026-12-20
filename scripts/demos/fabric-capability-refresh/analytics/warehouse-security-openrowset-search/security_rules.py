"""Row-level security, column-level security and dynamic data masking, simulated.

LOCAL SIMULATION - not executed in Fabric. Rules cited to Microsoft Learn (read
2026-12-19):

* row-level security: https://learn.microsoft.com/fabric/data-warehouse/row-level-security
* column-level security: https://learn.microsoft.com/fabric/data-warehouse/column-level-security
* dynamic data masking: https://learn.microsoft.com/fabric/data-warehouse/dynamic-data-masking

Demo assumptions (Learn does not state them, so they are printed and listed):

* ASSUME_EVAL_ORDER: a crafted expression is evaluated on every row before the
  row filter hides the row. Learn says a divide-by-zero error can leak a filtered
  value but does not describe the evaluation order.
* ASSUME_ERROR_TEXT: the divide-by-zero message wording is the demo's.
* ASSUME_LINE: the Msg 230 line number is 1. The Learn example shows line 12 for
  its own script.
* ASSUME_RANDOM: random(a,b) draws from a seeded generator. Learn gives the range
  only, so the checks assert the range and never a value.
"""

from __future__ import annotations

import random
import re
from typing import Any

ASSUME_EVAL_ORDER = (
    "crafted expressions run on every row before the row filter hides it"
)
ASSUME_ERROR_TEXT = "the divide-by-zero message wording"
ASSUME_LINE = "the line number in the Msg 230 text"
ASSUME_RANDOM = "random(a,b) values come from a seeded generator"

DATABASE = "DemoWarehouse"
SCHEMA = "sales"
TABLE = "Accounts"
MASK_SEED = 20261219

COLUMNS = [
    "AccountID",
    "Region",
    "OwnerName",
    "Email",
    "Phone",
    "CreditLimit",
    "OpenedOn",
    "RiskBand",
    "CardNumber",
]
# column -> (data type, mask function or None)
MASKS: dict[str, tuple[str, str | None]] = {
    "AccountID": ("int", None),
    "Region": ("varchar(16)", None),
    "OwnerName": ("varchar(100)", "default()"),
    "Email": ("varchar(100)", "email()"),
    "Phone": ("varchar(12)", 'partial(1,"XXXXXXX",0)'),
    "CreditLimit": ("int", "default()"),
    "OpenedOn": ("date", "default()"),
    "RiskBand": ("int", "random(1, 5)"),
    "CardNumber": ("char(16)", "default()"),
}
# Documented examples, taken from the dynamic data masking article.
DOCUMENTED_MASK_EXAMPLES = [
    ("default()", "varchar(100)", "Jane Example", "XXXX"),
    ("default()", "int", "100000", "0"),
    ("default()", "date", "2024-03-14", "1900-01-01"),
    ("email()", "varchar(100)", "alex@example.com", "aXXX@XXXX.com"),
    ('partial(1,"XXXXXXX",0)', "varchar(12)", "555.123.1234", "5XXXXXXX"),
    ('partial(5,"XXXXXXX",0)', "varchar(12)", "555.123.1234", "555.1XXXXXXX"),
]

# role: admin sees clear values (Learn: Administrator, Member, Contributor or UNMASK/CONTROL).
USERS: dict[str, dict[str, Any]] = {
    "nora.north@example.com": {
        "role": "analyst",
        "region": "North",
        "select": [c for c in COLUMNS if c != "CardNumber"],
        "unmask": [],
    },
    "sam.south@example.com": {
        "role": "analyst",
        "region": "South",
        "select": [c for c in COLUMNS if c != "CardNumber"],
        "unmask": ["Email"],
    },
    "eli.east@example.com": {
        "role": "analyst",
        "region": "East",
        "select": [c for c in COLUMNS if c != "CardNumber"],
        "unmask": [],
    },
    "ada.admin@example.com": {
        "role": "admin",
        "region": "",
        "select": list(COLUMNS),
        "unmask": [],
    },
}


class SqlError(Exception):
    """An error a warehouse would return; ``str()`` is the text printed."""


def msg_230(column: str) -> str:
    """The Msg 230 text, in the shape of the Learn example."""
    return (
        "Msg 230, Level 14, State 1, Line 1\n"
        f"The SELECT permission was denied on the column '{column}' of the object "
        f"'{TABLE}', database '{DATABASE}', schema '{SCHEMA}'."
    )


def apply_mask(function: str, data_type: str, value: str, key: str = "") -> str:
    """Apply one documented mask function to a value and return the displayed text."""
    if function == "default()":
        base = data_type.split("(")[0]
        if base in ("varchar", "char", "nvarchar", "nchar", "text"):
            size = re.search(r"\((\d+)\)", data_type)
            return (
                "XXXX"[: int(size.group(1))]
                if size and int(size.group(1)) < 4
                else "XXXX"
            )
        if base in ("date", "datetime2", "datetime", "smalldatetime"):
            return "1900-01-01"
        return "0"
    if function == "email()":
        return value[:1] + "XXX@XXXX.com"
    random_match = re.fullmatch(r"random\((\d+),\s*(\d+)\)", function)
    if random_match:
        if data_type.split("(")[0] not in (
            "int",
            "bigint",
            "smallint",
            "tinyint",
            "decimal",
        ):
            raise SqlError("random() is for numeric types only")
        low, high = int(random_match.group(1)), int(random_match.group(2))
        return str(random.Random(f"{MASK_SEED}:{key}").randint(low, high))
    partial = re.fullmatch(r'partial\((\d+),\s*"([^"]*)",\s*(\d+)\)', function)
    if partial:
        prefix, pad, suffix = (
            int(partial.group(1)),
            partial.group(2),
            int(partial.group(3)),
        )
        if len(value) < prefix + suffix:
            raise SqlError("value shorter than prefix plus suffix: not simulated")
        tail = value[len(value) - suffix :] if suffix else ""
        return value[:prefix] + pad + tail
    raise SqlError(f"unsupported mask function {function}")


def visible_rows(user: str, rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Row-level security: a filter predicate on Region, allowing the admin role."""
    profile = USERS[user]
    if profile["role"] == "admin":
        return list(rows)
    return [r for r in rows if r["Region"] == profile["region"]]


def mask_row(user: str, row: dict[str, str], columns: list[str]) -> dict[str, str]:
    """Return the displayed row for one user and a column list."""
    profile = USERS[user]
    shown = {}
    for col in columns:
        data_type, function = MASKS[col]
        if function is None or profile["role"] == "admin" or col in profile["unmask"]:
            shown[col] = row[col]
        else:
            shown[col] = apply_mask(
                function, data_type, row[col], f"{row['AccountID']}:{col}"
            )
    return shown


def select(
    user: str, rows: list[dict[str, str]], columns: list[str] | str = "*"
) -> tuple[list[str], list[dict[str, str]]]:
    """Run ``SELECT <columns> FROM sales.Accounts`` as one user.

    A column without a SELECT grant raises Msg 230, also when the list came from ``*``.
    """
    cols = list(COLUMNS) if columns == "*" else list(columns)
    for col in cols:
        if col not in USERS[user]["select"]:
            raise SqlError(msg_230(col))
    return cols, [mask_row(user, r, cols) for r in visible_rows(user, rows)]


def leak_divide(
    user: str, rows: list[dict[str, str]], owner: str, constant: int
) -> str:
    """The documented divide-by-zero leak: ``1/(CreditLimit - constant)`` for one owner.

    Returns the text the user sees. Under ASSUME_EVAL_ORDER the expression runs
    before the row filter, so a hidden row can raise the error.
    """
    seen = [r for r in rows if r["OwnerName"] == owner]
    for row in seen:
        if int(row["CreditLimit"]) - constant == 0:
            raise SqlError("Divide by zero error encountered.")
    return f"{len(visible_rows(user, seen))} row(s)"


def leak_range(
    user: str, rows: list[dict[str, str]], low: int, high: int
) -> tuple[list[str], list[dict[str, str]]]:
    """The documented range-filter leak: filter on a masked column, read the masked output."""
    hits = [r for r in visible_rows(user, rows) if low < int(r["CreditLimit"]) < high]
    cols = ["AccountID", "OwnerName", "CreditLimit"]
    return cols, [mask_row(user, r, cols) for r in hits]


def tsql_setup() -> str:
    """The matching T-SQL, shown in step 1 of P-01 in the walkthrough."""
    lines = [
        f"CREATE SCHEMA {SCHEMA};",
        "GO",
        "CREATE SCHEMA Security;",
        "GO",
        f"CREATE TABLE {SCHEMA}.{TABLE} (",
        *[
            f"    {c} {t}{' MASKED WITH (FUNCTION = ' + chr(39) + f + chr(39) + ')' if f else ''}"
            f"{',' if i < len(MASKS) - 1 else ''}"
            for i, (c, (t, f)) in enumerate(MASKS.items())
        ],
        ");",
        "GO",
        "CREATE TABLE Security.UserRegion (UserName varchar(100), Region varchar(16));",
        "GO",
        "CREATE FUNCTION Security.tvf_region(@Region AS varchar(16))",
        "    RETURNS TABLE WITH SCHEMABINDING AS",
        "    RETURN SELECT 1 AS ok",
        "    FROM Security.UserRegion AS u",
        "    WHERE u.UserName = USER_NAME() AND u.Region = @Region",
        "       OR USER_NAME() = 'ada.admin@example.com';",
        "GO",
        "CREATE SECURITY POLICY RegionFilter",
        f"    ADD FILTER PREDICATE Security.tvf_region(Region) ON {SCHEMA}.{TABLE}",
        "    WITH (STATE = ON);",
        "GO",
        "-- one GRANT per analyst: every column except CardNumber",
        f"GRANT SELECT ON {SCHEMA}.{TABLE}({', '.join(c for c in COLUMNS if c != 'CardNumber')})",
        "    TO [nora.north@example.com];",
        "-- UNMASK on the column is the permission Learn names; confirm this GRANT syntax in the T-SQL reference",
        "GRANT UNMASK ON " + f"{SCHEMA}.{TABLE}(Email) TO [sam.south@example.com];",
    ]
    return "\n".join(lines)
