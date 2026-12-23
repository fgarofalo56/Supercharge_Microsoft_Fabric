#!/usr/bin/env python3
"""Save a Redshift cluster's configuration to JSON before decommissioning it.

Covers the cluster description, its parameter groups (WLM is one parameter) and
the snapshot list. Values under secret-looking names are removed.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs

# An ARN only points at a secret, so names ending in Arn are kept.
_SECRET = re.compile(r"(?i)(password|secret|token|accesskey|privatekey)(?!.*arn$)")


def redact(value: Any) -> Any:
    """Copy ``value`` with anything under a secret-looking name replaced."""
    if isinstance(value, dict):
        hidden = _SECRET.search(str(value.get("ParameterName", "")))
        return {
            k: "REDACTED"
            if _SECRET.search(str(k)) or (hidden and k == "ParameterValue")
            else redact(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


def _pages(client: Any, operation: str, key: str, **kwargs: Any) -> list[Any]:
    paginator = client.get_paginator(operation)
    return [item for page in paginator.paginate(**kwargs) for item in page[key]]


def collect(client: Any, cluster: str) -> dict[str, Any]:
    clusters = _pages(
        client, "describe_clusters", "Clusters", ClusterIdentifier=cluster
    )
    if not clusters:
        raise cli.CliError(f"No such cluster: {cluster}")
    parameters = {
        group["ParameterGroupName"]: _pages(
            client,
            "describe_cluster_parameters",
            "Parameters",
            ParameterGroupName=group["ParameterGroupName"],
        )
        for group in clusters[0].get("ClusterParameterGroups", [])
    }
    snapshots = _pages(
        client,
        "describe_cluster_snapshots",
        "Snapshots",
        ClusterIdentifier=cluster,
    )
    return {"cluster": clusters[0], "parameters": parameters, "snapshots": snapshots}


def mock_backup(cluster: str) -> dict[str, Any]:
    group = f"{cluster}-params"
    return {
        "cluster": {
            "ClusterIdentifier": cluster,
            "NodeType": "ra3.4xlarge",
            "NumberOfNodes": 8,
            "ClusterParameterGroups": [{"ParameterGroupName": group}],
        },
        "parameters": {
            group: [
                {
                    "ParameterName": "wlm_json_configuration",
                    "ParameterValue": '[{"name":"etl_queue","query_concurrency":5}]',
                }
            ]
        },
        "snapshots": [
            {"SnapshotIdentifier": f"{cluster}-final-pre-fabric", "Status": "available"}
        ],
    }


def write_backup(data: dict[str, Any], out: Path) -> None:
    for name, content in data.items():
        outputs.write_json(out / f"{name}.json", redact(content))
    outputs.write_json(
        out / "manifest.json",
        {
            "generated": outputs.generated_line(),
            "files": [f"{name}.json" for name in data],
            "parameter_groups": len(data["parameters"]),
            "snapshots": len(data["snapshots"]),
        },
    )


def _build_parser():
    parser = cli.build_parser("Back up Redshift cluster metadata.")
    parser.add_argument("--cluster", help="Cluster identifier.")
    parser.add_argument("--aws-region")
    parser.add_argument("--output", default="./redshift-backup/")
    return parser


def _run(args) -> None:
    cli.require_args(args, "cluster")
    cluster = args.cluster or "sample-cluster"
    if args.mock_mode:
        data = mock_backup(cluster)
    else:
        boto3 = cli.require_module("boto3", "boto3")
        try:
            client = boto3.client("redshift", region_name=args.aws_region)
            data = collect(client, cluster)
        except cli.CliError:
            raise
        except Exception as exc:
            raise cli.CliError(f"AWS call failed: {exc}") from exc
    write_backup(data, Path(args.output))
    print(f"Wrote {len(data) + 1} files to {args.output}")


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
