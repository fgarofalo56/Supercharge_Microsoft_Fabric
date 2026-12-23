"""Tutorial 42: write Fabric Warehouse DDL for Unity Catalog tables.

The script only writes files. Run the DDL yourself after reading it.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs

# DBSQL type -> Fabric Warehouse type, as in the Step 8 table. TINYINT, SMALLINT,
# FLOAT, DOUBLE and TIMESTAMP_NTZ follow the Learn "data types" page.
TYPE_MAP = {
    "BIGINT": "BIGINT",
    "LONG": "BIGINT",
    "INT": "INT",
    "SMALLINT": "SMALLINT",
    "TINYINT": "SMALLINT",
    "FLOAT": "REAL",
    "DOUBLE": "FLOAT",
    "STRING": "VARCHAR(8000)",
    "BOOLEAN": "BIT",
    "TIMESTAMP": "DATETIME2(6)",
    "TIMESTAMP_NTZ": "DATETIME2(6)",
    "DATE": "DATE",
    "BINARY": "VARBINARY(MAX)",
}
ARRAY_REASON = (
    "ARRAY is not supported in Warehouse. Move the table to a Lakehouse and Spark, "
    "or normalize it."
)


def _databricks():
    """``01_assessment.py`` next to this file holds the Databricks access code."""
    if "t42_assessment" not in sys.modules:
        path = Path(__file__).with_name("01_assessment.py")
        spec = importlib.util.spec_from_file_location("t42_assessment", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    return sys.modules["t42_assessment"]


def convert_type(source: str) -> tuple[str | None, str]:
    """Return ``(Fabric type or None, note)``. ``None`` means refused."""
    text = source.strip()
    base = re.match(r"\w*", text).group(0).upper()
    if base in ("DECIMAL", "NUMERIC"):
        match = re.fullmatch(r"\w+\s*(\(\s*\d+\s*(,\s*\d+\s*)?\))?", text)
        if match:
            size = (match.group(1) or "(10,0)").replace(" ", "")
            return f"DECIMAL{size}", ""
    if base == "ARRAY":
        return None, ARRAY_REASON
    if base in ("MAP", "STRUCT"):
        return "VARCHAR(MAX)", f"{base} stored as JSON text"
    if base == "STRING":
        return TYPE_MAP[base], "set an explicit length, or VARCHAR(MAX) if unbounded"
    if text.upper() in TYPE_MAP:
        return TYPE_MAP[text.upper()], ""
    return None, f"no mapping for type {text}"


def _quote(name: str) -> str:
    return "[" + str(name).replace("]", "]]") + "]"


def table_ddl(table: dict[str, Any]) -> tuple[str | None, list[str]]:
    """Return ``(CREATE TABLE or None, review notes)`` for one table."""
    name = f"{table['catalog']}.{table['schema']}.{table['name']}"
    lines, notes, refused = [], [], False
    for column in table["columns"]:
        kind, note = convert_type(column["type"])
        if note:
            notes.append(f"`{name}`.`{column['name']}`: {note}")
        if kind is None:
            refused = True
            continue
        null = "NULL" if column.get("nullable", True) else "NOT NULL"
        lines.append(f"    {_quote(column['name'])} {kind} {null}")
    if refused or not lines:
        notes.append(f"`{name}`: no DDL written")
        return None, notes
    target = f"{_quote(table['schema'])}.{_quote(table['name'])}"
    return f"CREATE TABLE {target} (\n" + ",\n".join(lines) + "\n);\n", notes


def read_tables(client: Any, catalog: str | None) -> tuple[list[dict], list[str]]:
    tables, notes = [], []
    catalogs = [catalog] if catalog else [c.name for c in client.catalogs.list()]
    for catalog_name in (c for c in catalogs if c != "system"):
        for schema in client.schemas.list(catalog_name=catalog_name):
            if schema.name == "information_schema":
                continue
            for item in client.tables.list(
                catalog_name=catalog_name, schema_name=schema.name
            ):
                info = item.as_dict()
                if "VIEW" in info.get("table_type", ""):
                    notes.append(
                        f"`{catalog_name}.{schema.name}.{info['name']}`: view; "
                        "rewrite it in T-SQL"
                    )
                    continue
                tables.append(
                    {
                        "catalog": catalog_name,
                        "schema": schema.name,
                        "name": info["name"],
                        "columns": [
                            {
                                "name": c["name"],
                                "type": c.get("type_text", ""),
                                "nullable": c.get("nullable", True),
                            }
                            for c in info.get("columns", [])
                        ],
                    }
                )
    return tables, notes


def mock_dbsql_tables() -> list[dict[str, Any]]:
    def table(name: str, *columns: tuple[str, str]) -> dict[str, Any]:
        return {
            "catalog": "main",
            "schema": "gold",
            "name": name,
            "columns": [{"name": n, "type": t} for n, t in columns],
        }

    return [
        table(
            "fact_slot_revenue",
            ("machine_id", "string"),
            ("day", "date"),
            ("revenue", "decimal(18,2)"),
            ("attributes", "map<string,string>"),
        ),
        table("player_tags", ("player_id", "bigint"), ("tags", "array<string>")),
    ]


def _build_parser():
    parser = cli.build_parser("Convert DBSQL table definitions to Fabric DDL.")
    parser.add_argument("--source-host", help="Databricks workspace URL.")
    parser.add_argument("--databricks-token-env", default="DATABRICKS_TOKEN")
    parser.add_argument("--catalog", help="One catalog; default is all of them.")
    parser.add_argument("--target-warehouse", help="Warehouse name, for the header.")
    parser.add_argument("--target-workspace", help="Workspace ID, for the header.")
    parser.add_argument("--output-ddl", default="./output-ddl/")
    return parser


def _run(args) -> int:
    cli.require_args(args, "source_host", "target_warehouse", "target_workspace")
    if args.mock_mode:
        tables, notes = mock_dbsql_tables(), []
    else:
        host = args.source_host
        if "://" not in host:
            host = f"https://{host}"  # DBSQL shows the bare host name
        client = _databricks().workspace_client(host, args.databricks_token_env)
        tables, notes = read_tables(client, args.catalog)
    out = Path(args.output_ddl)
    header = (
        f"-- For warehouse {args.target_warehouse or '(mock)'} in workspace "
        f"{args.target_workspace or '(mock)'}. Review before running.\n"
    ).replace("\r", " ")
    written = 0
    for table in tables:
        ddl, table_notes = table_ddl(table)
        notes += table_notes
        if ddl:
            stem = ".".join((table["catalog"], table["schema"], table["name"]))
            stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", stem)
            outputs.write_text(out / f"{stem}.sql", header + ddl)
            written += 1
    outputs.write_markdown(
        out / "manual-review.md",
        ["# Manual review", ""] + [f"- {n}" for n in notes or ["Nothing listed."]],
    )
    print(f"{written} of {len(tables)} tables written to {out}")
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
