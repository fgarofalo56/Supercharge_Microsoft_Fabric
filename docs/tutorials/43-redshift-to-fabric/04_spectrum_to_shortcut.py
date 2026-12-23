#!/usr/bin/env python3
"""Turn Redshift Spectrum external tables into OneLake shortcuts to the same S3.

Each shortcut goes under ``Files/spectrum/{schema}``. The requests are written to
files and sent only with ``--apply``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, fabric, outputs

_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_$-]*$")
_LOCATION = re.compile(r"^s3[an]?://([a-z0-9][a-z0-9.-]+)/(.+?)/?$")
MOCK_ROWS = [
    {
        "schema": "spectrum",
        "name": "clickstream_2026_q1",
        "location": "s3://your-fabric-staging-bucket/spectrum/clickstream/2026q1",
        "input_format": "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat",
    }
]


def shortcut_body(
    row: dict[str, str], region: str, connection_id: str
) -> dict[str, Any]:
    """The Create Shortcut request body. Raises ``ValueError`` when unusable."""
    schema, name = row.get("schema", ""), row.get("name", "")
    if not (_NAME.match(schema) and _NAME.match(name)):
        raise ValueError("the schema or table name is not a safe folder name")
    match = _LOCATION.match(row.get("location", ""))
    if not match:
        raise ValueError("the location is not an s3://bucket/prefix folder")
    bucket, prefix = match.groups()
    return {
        "path": f"Files/spectrum/{schema}",
        "name": name,
        "target": {
            "amazonS3": {
                "location": f"https://{bucket}.s3.{region}.amazonaws.com",
                "subpath": f"/{prefix}",
                "connectionId": connection_id,
            }
        },
    }


def read_note(row: dict[str, str]) -> str:
    folder = f"Files/spectrum/{row.get('schema')}/{row.get('name')}"
    if "parquet" in row.get("input_format", "").lower():
        return f'spark.read.parquet("{folder}")'
    return f"not Parquet: read {folder} with the matching Spark format; review"


def _build_parser():
    parser = cli.build_parser("Create OneLake shortcuts for Spectrum tables.")
    parser.add_argument("--spectrum-inventory", help="spectrum_externals.csv.")
    parser.add_argument("--workspace-id")
    parser.add_argument("--lakehouse-id")
    parser.add_argument("--s3-connection-id")
    parser.add_argument("--aws-region", help="Region of the S3 bucket.")
    parser.add_argument("--output-dir", default="./shortcut-output")
    fabric.add_apply_option(parser)
    return parser


def _run(args) -> None:
    cli.require_args(
        args,
        "spectrum_inventory",
        "workspace_id",
        "lakehouse_id",
        "s3_connection_id",
        "aws_region",
    )
    apply = args.apply and not args.mock_mode
    workspace = args.workspace_id or "<workspace-id>"
    lakehouse = args.lakehouse_id or "<lakehouse-id>"
    connection = args.s3_connection_id or "<s3-connection-id>"
    region = args.aws_region or "us-east-1"
    if not re.match(r"^[a-z0-9-]+$", region):
        raise cli.CliError(f"Not an AWS region: {region!r}")
    if apply:
        fabric.require_guid(workspace, "Workspace ID")
        fabric.require_guid(lakehouse, "Lakehouse ID")
        fabric.require_guid(connection, "S3 connection ID")
    rows = MOCK_ROWS if args.mock_mode else outputs.read_csv(args.spectrum_inventory)
    client = fabric.FabricClient() if apply else None
    out = Path(args.output_dir)
    report: list[list[str]] = []
    failed = 0
    for row in rows:
        label = f"{row.get('schema')}.{row.get('name')}"
        try:
            body = shortcut_body(row, region, connection)
        except ValueError as exc:
            report.append([label, "skipped", str(exc)])
            continue
        try:
            result = fabric.submit_create(
                f"workspaces/{workspace}/items/{lakehouse}/shortcuts",
                body,
                out / f"{row['schema']}.{row['name']}.request.json",
                apply=apply,
                client=client,
            )
        except cli.CliError as exc:
            failed += 1
            report.append([label, "failed", str(exc)])
            continue
        report.append([label, "sent" if result.sent else "written", read_note(row)])
    outputs.write_markdown(
        out / "shortcuts.md",
        [
            "# Spectrum shortcuts",
            "",
            outputs.markdown_table(["Table", "Request", "How to read it"], report),
        ],
    )
    print(f"{len(report)} external tables; see {out / 'shortcuts.md'}")
    if failed:
        raise cli.CliError(f"{failed} shortcut requests failed.")


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
