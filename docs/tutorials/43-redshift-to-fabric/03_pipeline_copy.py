#!/usr/bin/env python3
"""Build a Fabric pipeline that copies UNLOAD Parquet files from S3 to a table.

The create request is written to a file. It is sent only with ``--apply``.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, fabric, outputs

# --copy-mode -> Lakehouse sink table action
COPY_MODES = {"delta": "Append", "full": "OverwriteSchema"}
_TABLE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def parse_s3_uri(uri: str) -> tuple[str, str]:
    """Split ``s3://bucket/prefix`` into bucket and prefix."""
    match = re.match(r"^s3[an]?://([a-z0-9][a-z0-9.-]+)(?:/(.*))?$", uri or "")
    if not match:
        raise cli.CliError(f"Not an s3://bucket/prefix URI: {uri!r}")
    return match.group(1), (match.group(2) or "").strip("/")


def pipeline_content(
    *,
    bucket: str,
    prefix: str,
    connection_id: str,
    workspace_id: str,
    lakehouse_id: str,
    lakehouse: str,
    table: str,
    copy_mode: str,
) -> dict[str, Any]:
    """The ``pipeline-content.json`` of a one-activity Copy pipeline."""
    source = {
        "type": "ParquetSource",
        "storeSettings": {
            "type": "AmazonS3ReadSettings",
            "recursive": True,
            "wildcardFolderPath": prefix,
            "wildcardFileName": "*.parquet",
        },
        "datasetSettings": {
            "type": "Parquet",
            "typeProperties": {
                "location": {"type": "AmazonS3Location", "bucketName": bucket}
            },
            "externalReferences": {"connection": connection_id},
        },
    }
    sink = {
        "type": "LakehouseTableSink",
        "tableActionOption": COPY_MODES[copy_mode],
        "datasetSettings": {
            "type": "LakehouseTable",
            "typeProperties": {"table": table},
            "linkedService": {
                "name": lakehouse,
                "properties": {
                    "type": "Lakehouse",
                    "typeProperties": {
                        "workspaceId": workspace_id,
                        "artifactId": lakehouse_id,
                        "rootFolder": "Tables",
                    },
                },
            },
        },
    }
    activity = {
        "name": f"copy_{table}",
        "type": "Copy",
        "dependsOn": [],
        "typeProperties": {"source": source, "sink": sink},
    }
    return {"properties": {"activities": [activity]}}


def _build_parser():
    parser = cli.build_parser("Create a Fabric pipeline that copies S3 Parquet.")
    parser.add_argument("--source-s3", help="s3://bucket/prefix of the UNLOAD files.")
    parser.add_argument("--target-lakehouse", help="Lakehouse name.")
    parser.add_argument("--lakehouse-id")
    parser.add_argument("--target-table")
    parser.add_argument("--workspace-id")
    parser.add_argument("--s3-connection-id", help="Fabric connection to Amazon S3.")
    parser.add_argument(
        "--copy-mode",
        choices=sorted(COPY_MODES),
        default="full",
        help="delta appends to the table; full overwrites it.",
    )
    parser.add_argument("--output-dir", default="./pipeline-output")
    fabric.add_apply_option(parser)
    return parser


def _run(args) -> None:
    cli.require_args(
        args, "source_s3", "target_lakehouse", "target_table", "workspace_id"
    )
    apply = args.apply and not args.mock_mode
    ids = {
        "workspace_id": args.workspace_id or "<workspace-id>",
        "lakehouse_id": args.lakehouse_id or "<lakehouse-id>",
        "connection_id": args.s3_connection_id or "<s3-connection-id>",
    }
    if apply:
        for name, value in ids.items():
            fabric.require_guid(value, name)
    bucket, prefix = parse_s3_uri(
        args.source_s3 or "s3://your-fabric-staging-bucket/redshift-export/sample/"
    )
    table = args.target_table or "bronze_sample"
    if not _TABLE.match(table):
        raise cli.CliError(f"Not a valid table name: {table!r}")
    content = pipeline_content(
        bucket=bucket,
        prefix=prefix,
        lakehouse=args.target_lakehouse or "lh_bronze",
        table=table,
        copy_mode=args.copy_mode,
        **ids,
    )
    name = f"pl_copy_{table}"
    out = Path(args.output_dir)
    outputs.write_json(out / f"{name}.pipeline-content.json", content)
    part = fabric.definition_part("pipeline-content.json", content)
    result = fabric.submit_create(
        f"workspaces/{ids['workspace_id']}/dataPipelines",
        {"displayName": name, "definition": {"parts": [part]}},
        out / f"{name}.request.json",
        apply=apply,
    )
    print(f"{'Sent' if result.sent else 'Wrote'} {result.request_file}")
    if any(value.startswith("<") for value in ids.values()):
        print("Pass --lakehouse-id and --s3-connection-id to fill the placeholders.")


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
