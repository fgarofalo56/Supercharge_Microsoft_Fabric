#!/usr/bin/env python3
"""Convert Redshift table and view definitions to Fabric Warehouse T-SQL.

Writes DDL files only. Nothing is run against the source or the target beyond
catalog reads.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs

if TYPE_CHECKING:
    from collections.abc import Callable


def _load_assessment() -> Any:
    """Import 01_assessment.py, whose name Python cannot import directly."""
    alias = "redshift_t43_assessment"
    if alias not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            alias, Path(__file__).with_name("01_assessment.py")
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[alias] = module
        spec.loader.exec_module(module)
    return sys.modules[alias]


assessment = _load_assessment()

# Redshift type name -> Fabric Warehouse type
SIMPLE_TYPES = {
    "smallint": "smallint",
    "int2": "smallint",
    "integer": "int",
    "int": "int",
    "int4": "int",
    "bigint": "bigint",
    "int8": "bigint",
    "real": "real",
    "float4": "real",
    "double precision": "float",
    "float8": "float",
    "float": "float",
    "boolean": "bit",
    "bool": "bit",
    "date": "date",
    "timestamp": "datetime2(6)",
    "timestamp without time zone": "datetime2(6)",
    "time": "time(6)",
    "time without time zone": "time(6)",
}
INTEGER_TYPES = {"smallint", "int", "bigint"}
MAX_BYTES = 8000


def convert_type(type_text: str) -> tuple[str | None, str | None]:
    """Return ``(Fabric type, note)``. A type of ``None`` has no mapping.

    Both engines count ``char(n)`` and ``varchar(n)`` in bytes, so lengths carry
    over unchanged.
    """
    text = " ".join(type_text.strip().lower().split())
    match = re.match(r"^([a-z0-9_ ]+?)\s*(?:\(\s*([0-9a-z ,]+?)\s*\))?$", text)
    if not match:
        return None, f"unrecognised type {type_text!r}: manual review"
    base, args = match.group(1), (match.group(2) or "").replace(" ", "")
    if base in SIMPLE_TYPES:
        return SIMPLE_TYPES[base], None
    if base in ("timestamptz", "timestamp with time zone"):
        return "datetime2(6)", "TIMESTAMPTZ: convert values to UTC when loading"
    if base in ("timetz", "time with time zone"):
        return "time(6)", "TIMETZ: convert values to UTC; manual review"
    if base in ("decimal", "numeric"):
        return f"decimal({args or '18,0'})", None
    if base in ("character", "char", "nchar", "bpchar"):
        return f"char({args or (256 if base == 'bpchar' else 1)})", None
    if base in ("character varying", "varchar", "nvarchar", "text"):
        length = "256" if base == "text" or not args else args
        if length == "max" or int(length) > MAX_BYTES:
            return "varchar(max)", f"{base}({length}) exceeds {MAX_BYTES} bytes"
        return f"varchar({length})", None
    if base in ("varbyte", "binary varying", "varbinary"):
        if args.isdigit() and int(args) <= MAX_BYTES:
            return f"varbinary({args})", None
        return "varbinary(max)", "VARBYTE: check the 16 MB limit"
    if base == "super":
        return "varchar(max)", "SUPER held as JSON text (16 MB limit): manual review"
    if base in assessment.UNSUPPORTED_TYPES:
        return None, f"{base}: {assessment.UNSUPPORTED_TYPES[base]}"
    return None, f"unrecognised type {base!r}: manual review"


def bracket(name: str) -> str:
    return "[" + name.replace("]", "]]") + "]"


def convert_column(column: dict[str, Any]) -> tuple[str, list[str]]:
    """Return the DDL line (a comment when unmapped) and the notes."""
    name, source = column["name"], column["type"]
    target, note = convert_type(source)
    notes = [f"{name}: {note}"] if note else []
    default = str(column.get("default") or "")
    if target is None:
        return f"-- BLOCKED: {bracket(name)} {source}: {note}", notes
    if "identity" in default.lower():
        if target not in INTEGER_TYPES:
            notes.append(f"{name}: identity on {source}: manual review")
        else:
            notes.append(
                f"{name}: {source} IDENTITY widened to BIGINT IDENTITY. Seed and "
                "step are dropped; values are unique but can have gaps"
            )
            target = "BIGINT IDENTITY"
    elif default:
        notes.append(f"{name}: DEFAULT {default} not carried over: manual review")
    null = "NULL" if column["nullable"] else "NOT NULL"
    return f"{bracket(name)} {target} {null}", notes


def table_ddl(table: dict[str, Any]) -> tuple[str, list[str], bool]:
    """Return ``(DDL, notes, blocked)`` for one table."""
    converted = [convert_column(c) for c in table["columns"]]
    notes = ["Removed Redshift physical clauses: DISTSTYLE, DISTKEY, SORTKEY, ENCODE"]
    notes += [n for _, column_notes in converted for n in column_notes]
    lines = [line for line, _ in converted]
    active = [i for i, line in enumerate(lines) if not line.startswith("--")]
    body = [
        f"    {line}," if i in active[:-1] else f"    {line}"
        for i, line in enumerate(lines)
    ]
    header = [f"-- Converted from Redshift table {table['schema']}.{table['name']}"]
    header += [f"-- {note}" for note in notes]
    if not active:
        header.append("-- No column could be converted; no table is created.")
        return "\n".join([*header, *body]) + "\n", notes, True
    name = f"{bracket(table['schema'])}.{bracket(table['name'])}"
    ddl = [*header, f"CREATE TABLE {name} (", *body, ");"]
    return "\n".join(ddl) + "\n", notes, len(active) < len(lines)


# ----------------------------------------------------------- dialect translation
_PROTECTED = re.compile(r"'(?:[^']|'')*'|--[^\n]*|/\*.*?\*/", re.DOTALL)
_HELD = "\x00(\\d+)\x00"


def _split_args(text: str) -> list[str]:
    args, depth, start = [], 0, 0
    for index, char in enumerate(text):
        depth += {"(": 1, ")": -1}.get(char, 0)
        if char == "," and depth == 0:
            args.append(text[start:index].strip())
            start = index + 1
    return [*args, text[start:].strip()]


# Functions that need no rule: same name and meaning in T-SQL, or written by a rule.
_KNOWN_FUNCTIONS = frozenset(
    [
        "ABS",
        "APPROX_COUNT_DISTINCT",
        "AVG",
        "CAST",
        "CEILING",
        "CHARINDEX",
        "COALESCE",
        "CONCAT",
        "COUNT",
        "DATEADD",
        "DATEDIFF",
        "DENSE_RANK",
        "FIRST_VALUE",
        "FLOOR",
        "GETDATE",
        "LAG",
        "LAST_VALUE",
        "LEAD",
        "LEFT",
        "LEN",
        "LOWER",
        "LTRIM",
        "MAX",
        "MIN",
        "NTILE",
        "NULLIF",
        "PERCENTILE_CONT",
        "RANK",
        "REPLACE",
        "RIGHT",
        "ROW_NUMBER",
        "RTRIM",
        "SQRT",
        "STRING_AGG",
        "SUBSTRING",
        "SUM",
        "SYSUTCDATETIME",
        "TOP",
        "TRIM",
        "UPPER",
    ]
)
# Words that can stand before "(" without being a function call.
_NOT_FUNCTIONS = frozenset(
    [
        "ALL",
        "AND",
        "ANY",
        "AS",
        "BETWEEN",
        "BY",
        "CASE",
        "CHAR",
        "DECIMAL",
        "DISTINCT",
        "ELSE",
        "EXCEPT",
        "EXISTS",
        "FROM",
        "GROUP",
        "HAVING",
        "IN",
        "INTERSECT",
        "JOIN",
        "LIKE",
        "NOT",
        "NUMERIC",
        "ON",
        "OR",
        "OVER",
        "SELECT",
        "THEN",
        "UNION",
        "USING",
        "VALUES",
        "VARBINARY",
        "VARCHAR",
        "WHEN",
        "WHERE",
    ]
)


def _unknown_functions(sql: str) -> list[str]:
    calls = (name.upper() for name in re.findall(r"\b([A-Za-z_]\w*)\s*\(", sql))
    return sorted(set(calls) - _KNOWN_FUNCTIONS - _NOT_FUNCTIONS)


def _rewrite_calls(
    sql: str, name: str, build: Callable[[list[str]], str | None]
) -> str:
    """Replace ``name(...)`` calls, including nested ones, using ``build``."""
    pattern = re.compile(rf"\b{name}\s*\(", re.IGNORECASE)
    position = 0
    while match := pattern.search(sql, position):
        depth, end = 1, match.end()
        while end < len(sql) and depth:
            depth += {"(": 1, ")": -1}.get(sql[end], 0)
            end += 1
        if depth:
            break
        inner = _rewrite_calls(sql[match.end() : end - 1], name, build)
        new = build(_split_args(inner))
        if new is None:
            position = match.end()
            continue
        sql = sql[: match.start()] + new + sql[end:]
        position = match.start() + len(new)
    return sql


@dataclass
class Translation:
    sql: str
    review: list[str]


def translate_sql(sql: str) -> Translation:
    """Apply the README dialect rules. What they cannot settle is listed."""
    held: list[str] = []
    review: list[str] = []

    def hold(match: re.Match) -> str:
        held.append(match.group(0))
        return f"\x00{len(held) - 1}\x00"

    text = _PROTECTED.sub(hold, sql)

    def unquote_part(function: str, args: list[str]) -> str:
        literal = re.fullmatch(_HELD, args[0])
        if literal:
            args[0] = held[int(literal.group(1))].strip("'")
        return f"{function}({', '.join(args)})"

    for function in ("DATEADD", "DATEDIFF"):
        text = _rewrite_calls(text, function, lambda a, f=function: unquote_part(f, a))
    text = _rewrite_calls(
        text,
        "MEDIAN",
        lambda a: f"PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY {a[0]})",
    )
    text = _rewrite_calls(
        text, "STRPOS", lambda a: f"CHARINDEX({a[1]}, {a[0]})" if len(a) == 2 else None
    )

    def position(args: list[str]) -> str | None:
        parts = re.split(r"\s+IN\s+", ", ".join(args), maxsplit=1, flags=re.IGNORECASE)
        return f"CHARINDEX({parts[0]}, {parts[1]})" if len(parts) == 2 else None

    text = _rewrite_calls(text, "POSITION", position)
    text = re.sub(
        r"\bAPPROXIMATE\s+COUNT\s*\(\s*DISTINCT\s+([^()]+?)\s*\)",
        r"APPROX_COUNT_DISTINCT(\1)",
        text,
        flags=re.IGNORECASE,
    )
    text = re.sub(r"\bLISTAGG\s*\(", "STRING_AGG(", text, flags=re.IGNORECASE)
    text = re.sub(r"\bNVL\s*\(", "COALESCE(", text, flags=re.IGNORECASE)
    text = re.sub(r"\bSYSDATE\b", "SYSUTCDATETIME()", text, flags=re.IGNORECASE)
    text = re.sub(r"\bTRUE\b", "1", text, flags=re.IGNORECASE)
    text = re.sub(r"\bFALSE\b", "0", text, flags=re.IGNORECASE)

    def cast(match: re.Match) -> str:
        target, note = convert_type(match.group(2))
        if target is None or note:
            review.append(f"cast to {match.group(2)}: check the target type")
        return f"CAST({match.group(1)} AS {target or match.group(2)})"

    operand = r"((?:[A-Za-z_][\w$]*\.)*[A-Za-z_][\w$]*|\x00\d+\x00|\b\d+(?:\.\d+)?)"
    kind = (
        r"(double precision|character varying(?:\(\d+\))?"
        r"|timestamp(?: with(?:out)? time zone)?|[A-Za-z]\w*(?:\(\d+(?:,\s*\d+)?\))?)"
    )
    text = re.sub(rf"{operand}::{kind}", cast, text)
    if "::" in text:
        review.append("a :: cast on an expression was left as written")

    if "||" in text:
        text = text.replace("||", "+")
        review.append("|| became +: check that both sides are character values")

    limit = re.search(r"\s+LIMIT\s+(\d+)\s*(;?)\s*$", text, re.IGNORECASE)
    if limit and len(re.findall(r"\bSELECT\b", text, re.IGNORECASE)) == 1:
        rows = limit.group(1)
        text = text[: limit.start()] + limit.group(2)
        text = re.sub(
            r"\bSELECT(\s+DISTINCT)?\b",
            lambda m: f"SELECT{m.group(1) or ''} TOP ({rows})",
            text,
            count=1,
            flags=re.IGNORECASE,
        )
    if re.search(r"\b(LIMIT|OFFSET)\b", text, re.IGNORECASE):
        review.append("LIMIT or OFFSET needs a hand rewrite (TOP or OFFSET FETCH)")
    for pattern, message in (
        (r"!?~\*?|\bSIMILAR\s+TO\b", "regular expressions"),
        (r"\bILIKE\b", "ILIKE (case-insensitive match)"),
        (r"\bPIVOT\b|\bCONNECT\s+BY\b", "PIVOT or CONNECT BY"),
    ):
        if re.search(pattern, text, re.IGNORECASE):
            review.append(f"{message}: no rule, port by hand")
    for name in _unknown_functions(text):
        review.append(f"function {name}: no rule, check it in T-SQL")
    text = re.sub(_HELD, lambda m: held[int(m.group(1))], text)
    return Translation(text, review)


def view_ddl(view: dict[str, Any]) -> tuple[str, list[str]]:
    definition = re.sub(
        r"\s*WITH\s+NO\s+SCHEMA\s+BINDING", "", view["definition"], flags=re.IGNORECASE
    ).strip()
    result = translate_sql(definition.rstrip(";"))
    body = result.sql
    if not re.match(r"(?i)\s*create\s", body):
        name = f"{bracket(view['schema'])}.{bracket(view['name'])}"
        body = f"CREATE VIEW {name} AS\n{body}"
    header = [f"-- Converted from Redshift view {view['schema']}.{view['name']}"]
    header += [f"-- REVIEW: {item}" for item in result.review]
    header.append("-- Translated by rules. Read it before you run it.")
    return "\n".join([*header, body + ";"]) + "\n", result.review


def _safe(item: dict[str, Any]) -> bool:
    return assessment.is_plain_name(item["schema"]) and assessment.is_plain_name(
        item["name"]
    )


def convert(
    catalog: dict[str, Any], out: Path, *, include_views: bool, target: str
) -> int:
    """Write one file per object and ``conversion_report.md``."""
    report: list[list[str]] = []

    def write(item: dict[str, Any], ddl: str, kind: str, notes: list[str]) -> None:
        label = f"{item['schema']}.{item['name']}"
        outputs.write_text(out / f"{label}.sql", ddl)
        report.append([label, kind, "; ".join(notes)])

    def skip(item: dict[str, Any], why: str) -> None:
        report.append([f"{item['schema']}.{item['name']}", "skipped", why])

    for table in catalog["tables"]:
        if not _safe(table):
            skip(table, "unsafe name")
            continue
        ddl, notes, blocked = table_ddl(table)
        write(table, ddl, "blocked" if blocked else "table", notes)
    for view in catalog["views"] if include_views else []:
        if view["materialized"]:
            skip(view, "materialized view: recreate as a materialized lake view")
        elif _safe(view):
            ddl, review = view_ddl(view)
            write(view, ddl, "view", review)
        else:
            skip(view, "unsafe name")
    outputs.write_markdown(
        out / "conversion_report.md",
        [
            f"# Schema conversion for {target}",
            "",
            outputs.markdown_table(["Object", "Result", "Notes"], report),
        ],
    )
    return len(report)


def _build_parser():
    parser = cli.build_parser("Convert Redshift schemas to Fabric Warehouse DDL.")
    parser.add_argument("--source-host")
    parser.add_argument("--source-db")
    parser.add_argument("--source-user")
    parser.add_argument("--source-port", type=int, default=5439)
    parser.add_argument(
        "--password-env",
        default="REDSHIFT_PASSWORD",
        help="NAME of the environment variable that holds the password.",
    )
    parser.add_argument("--iam", action="store_true", help="Sign in with AWS IAM.")
    parser.add_argument("--aws-region")
    parser.add_argument("--target-warehouse", help="Named in the report only.")
    parser.add_argument("--target-workspace", help="Named in the report only.")
    parser.add_argument("--output-ddl", default="./output-ddl/")
    parser.add_argument(
        "--include-views", action="store_true", help="Also translate view bodies."
    )
    return parser


def _run(args) -> None:
    if args.mock_mode:
        catalog = assessment.mock_catalog()
    else:
        cli.require_args(args, "source_host", "source_db", "source_user")
        catalog = assessment.collect_catalog(
            assessment.connect(
                args.source_host,
                args.source_db,
                args.source_user,
                password_env=args.password_env,
                iam=args.iam,
                region=args.aws_region,
                port=args.source_port,
            )
        )
    target = (
        f"{args.target_workspace or 'your workspace'}/"
        f"{args.target_warehouse or 'your warehouse'}"
    )
    count = convert(
        catalog,
        Path(args.output_ddl),
        include_views=args.include_views,
        target=target,
    )
    print(f"Converted {count} objects into {args.output_ddl}")


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
