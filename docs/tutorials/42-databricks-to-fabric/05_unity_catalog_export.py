"""Tutorial 42: export Unity Catalog objects, grants and table lineage to JSON."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs

FILES = ("catalogs", "schemas", "tables", "grants", "lineage")
LINEAGE_QUERY = (
    "SELECT source_table_full_name, target_table_full_name, entity_type, "
    "MAX(event_time) AS last_event_time FROM system.access.table_lineage "
    "WHERE source_table_full_name IS NOT NULL "
    "AND target_table_full_name IS NOT NULL GROUP BY ALL"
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


def grants_for(client: Any, securable_type: str, full_name: str) -> list[dict]:
    """Direct grants on one object, following every page."""
    found: list[dict] = []
    token = None
    while True:
        reply = client.grants.get(
            securable_type, full_name, max_results=0, page_token=token
        ).as_dict()
        found += [
            {"securable_type": securable_type, "full_name": full_name, **entry}
            for entry in reply.get("privilege_assignments", [])
        ]
        token = reply.get("next_page_token")
        if not token:
            return found


def export_metastore(client: Any) -> dict[str, list[dict]]:
    result: dict[str, list[dict]] = {name: [] for name in FILES}
    for catalog in client.catalogs.list():
        if catalog.name == "system":
            continue
        result["catalogs"].append(catalog.as_dict())
        result["grants"] += grants_for(client, "catalog", catalog.name)
        for schema in client.schemas.list(catalog_name=catalog.name):
            if schema.name == "information_schema":
                continue
            result["schemas"].append(schema.as_dict())
            schema_name = f"{catalog.name}.{schema.name}"
            result["grants"] += grants_for(client, "schema", schema_name)
            for table in client.tables.list(
                catalog_name=catalog.name, schema_name=schema.name
            ):
                result["tables"].append(table.as_dict())
                result["grants"] += grants_for(
                    client, "table", f"{schema_name}.{table.name}"
                )
    return result


def mock_export() -> dict[str, list[dict]]:
    return {
        "catalogs": [{"name": "main", "owner": "data-admins"}],
        "schemas": [{"catalog_name": "main", "name": "gold"}],
        "tables": [
            {
                "full_name": "main.gold.fact_slot_revenue",
                "table_type": "MANAGED",
                "data_source_format": "DELTA",
            }
        ],
        "grants": [
            {
                "securable_type": "table",
                "full_name": "main.gold.fact_slot_revenue",
                "principal": "analysts",
                "privileges": ["SELECT"],
            }
        ],
        "lineage": [
            {
                "source_table_full_name": "main.silver.slot_cleansed",
                "target_table_full_name": "main.gold.fact_slot_revenue",
                "entity_type": "JOB",
                "last_event_time": "2026-12-01T02:00:00Z",
            }
        ],
    }


def _build_parser():
    parser = cli.build_parser("Export a Unity Catalog metastore.")
    parser.add_argument("--metastore-id", help="Metastore the workspace must be on.")
    parser.add_argument("--databricks-host", help="Or set DATABRICKS_HOST.")
    parser.add_argument("--databricks-token-env", default="DATABRICKS_TOKEN")
    parser.add_argument(
        "--warehouse-id",
        default=os.environ.get("DATABRICKS_WAREHOUSE_ID"),
        help="SQL warehouse, needed to read lineage.",
    )
    parser.add_argument("--output-dir", default="./uc-export/")
    return parser


def _run(args) -> int:
    cli.require_args(args, "metastore_id")
    if args.mock_mode:
        data = mock_export()
    else:
        databricks = _databricks()
        client = databricks.workspace_client(
            args.databricks_host, args.databricks_token_env
        )
        actual = client.metastores.summary().metastore_id
        if actual != args.metastore_id:
            raise cli.CliError(
                f"This workspace is on metastore {actual}, not {args.metastore_id}."
            )
        data = export_metastore(client)
        if args.warehouse_id:
            data["lineage"] = databricks.run_sql(
                client, args.warehouse_id, LINEAGE_QUERY
            )
        else:
            data["lineage"] = [
                {"manual_review": "Not read. Pass --warehouse-id to export lineage."}
            ]
    out = Path(args.output_dir)
    for name in FILES:
        outputs.write_json(out / f"{name}.json", data[name])
    counts = ", ".join(f"{len(data[n])} {n}" for n in FILES)
    print(f"Wrote {counts} to {out}")
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
