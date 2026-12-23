"""Build a CDC Copy job from SQL Server to a Fabric Warehouse (Tutorial 45, Step 4).

Writes the Copy job request and an hourly schedule request to files. ``--apply``
sends both. The connector type names for SQL Server and Warehouse are not in the
Copy job definition reference, so open the created job in Fabric and check it.
"""

from __future__ import annotations

import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import argparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, fabric, outputs

SCHEDULE_MINUTES = 60
#: The job type Fabric uses to run a Copy job.
JOB_TYPE = "Execute"
PENDING_ID = "COPY_JOB_ID_FROM_CREATE_RESPONSE"
MOCK_WORKSPACE = "11111111-1111-1111-1111-111111111111"
MOCK_CONNECTION = "22222222-2222-2222-2222-222222222222"
MOCK_WAREHOUSE = "33333333-3333-3333-3333-333333333333"


def split_tables(text: str) -> list[tuple[str, str]]:
    """``"a,sales.b"`` to ``[("dbo", "a"), ("sales", "b")]``."""
    tables = []
    for entry in filter(None, (part.strip() for part in (text or "").split(","))):
        schema, _, table = entry.rpartition(".")
        tables.append((schema or "dbo", table))
    if not tables or any(not table for _, table in tables):
        raise cli.CliError("--tables needs a comma-separated list of table names.")
    return tables


def copy_job_content(
    database: str,
    tables: list[tuple[str, str]],
    connection_id: str,
    workspace_id: str,
    warehouse_id: str,
) -> dict[str, Any]:
    activities = []
    for schema, table in tables:
        dataset = {"datasetSettings": {"schema": schema, "table": table}}
        key = f"{database}.{schema}.{table}"
        activities.append(
            {
                "id": str(uuid.uuid5(uuid.NAMESPACE_URL, key)),
                "properties": {
                    "source": {
                        **dataset,
                        "changeDataSettings": {"readMethod": "SnapshotPlusIncremental"},
                    },
                    "destination": {
                        **dataset,
                        "writeBehavior": "Upsert",
                        "tableOption": "autoCreate",
                    },
                    "translator": {"type": "TabularTranslator"},
                    "typeConversionSettings": {
                        "typeConversion": {
                            "allowDataTruncation": False,
                            "treatBooleanAsNumber": False,
                        }
                    },
                },
            }
        )
    return {
        "properties": {
            "jobMode": "CDC",
            "source": {
                "type": "SqlServerTable",
                "connectionSettings": {
                    "type": "SqlServer",
                    "typeProperties": {"database": database},
                    "externalReferences": {"connection": connection_id},
                },
            },
            "destination": {
                "type": "DataWarehouseTable",
                "connectionSettings": {
                    "type": "DataWarehouse",
                    "typeProperties": {
                        "workspaceId": workspace_id,
                        "artifactId": warehouse_id,
                    },
                },
            },
        },
        "activities": activities,
    }


def schedule_body(start: datetime) -> dict[str, Any]:
    """Run every hour, from ``start`` for one year."""
    stamp = "%Y-%m-%dT%H:%M:%S"
    return {
        "enabled": True,
        "configuration": {
            "type": "Cron",
            "interval": SCHEDULE_MINUTES,
            "startDateTime": start.strftime(stamp),
            "endDateTime": (start + timedelta(days=365)).strftime(stamp),
            "localTimeZoneId": "UTC",
        },
    }


def create_copy_job(
    workspace_id: str,
    name: str,
    content: dict[str, Any],
    start: datetime,
    output_dir: Path,
    *,
    apply: bool = False,
    client: fabric.FabricClient | None = None,
) -> None:
    outputs.write_json(output_dir / "copyjob-content.json", content)
    part = fabric.definition_part("copyjob-content.json", content)
    if apply and client is None:
        client = fabric.FabricClient()
    created = fabric.submit_create(
        f"workspaces/{workspace_id}/copyJobs",
        {"displayName": name, "definition": {"parts": [part]}},
        output_dir / "copyjob.request.json",
        apply=apply,
        client=client,
    )
    item_id = PENDING_ID
    if created.sent:
        item_id = fabric.require_guid(
            (created.response or {}).get("id", ""), "The new Copy job ID"
        )
    fabric.submit_create(
        f"workspaces/{workspace_id}/items/{item_id}/jobs/{JOB_TYPE}/schedules",
        schedule_body(start),
        output_dir / "schedule.request.json",
        apply=apply,
        client=client,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = cli.build_parser("Create a CDC Copy job with an hourly schedule.")
    parser.add_argument("--source-server", help="SQL Server name, used in the job name")
    parser.add_argument("--source-database")
    parser.add_argument("--tables", help="Comma-separated, table or schema.table")
    parser.add_argument("--target-warehouse", help="Fabric Warehouse ID")
    parser.add_argument("--workspace-id", help="Fabric workspace ID")
    parser.add_argument(
        "--source-connection-id", help="ID of the Fabric connection to the SQL Server"
    )
    parser.add_argument("--schedule", choices=["hourly"], default="hourly")
    parser.add_argument("--output-dir", default="./copy-job")
    fabric.add_apply_option(parser)
    return parser


def _run(args: argparse.Namespace) -> int:
    cli.require_args(
        args,
        "source_server",
        "source_database",
        "tables",
        "target_warehouse",
        "workspace_id",
        "source_connection_id",
    )
    if args.mock_mode:
        if args.apply:
            raise cli.CliError("--apply cannot be used with --mock-mode.")
        server, database = "onprem-sql01", "Sales"
        tables = split_tables("SalesOrderHeader,SalesOrderDetail,Customer")
        workspace, connection = MOCK_WORKSPACE, MOCK_CONNECTION
        warehouse = MOCK_WAREHOUSE
        start = datetime(2027, 1, 1)
    else:
        server, database = args.source_server, args.source_database
        tables = split_tables(args.tables)
        workspace = fabric.require_guid(args.workspace_id, "--workspace-id")
        connection = fabric.require_guid(
            args.source_connection_id, "--source-connection-id"
        )
        warehouse = fabric.require_guid(args.target_warehouse, "--target-warehouse")
        start = datetime.now(timezone.utc).replace(minute=0, second=0)
    content = copy_job_content(database, tables, connection, workspace, warehouse)
    name = "".join(c if c.isalnum() else "_" for c in f"cj_{server}_{database}")
    create_copy_job(
        workspace, name, content, start, Path(args.output_dir), apply=args.apply
    )
    verb = "Created" if args.apply else "Wrote requests for"
    print(f"{verb} {name} ({len(tables)} tables) in {args.output_dir}")
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
