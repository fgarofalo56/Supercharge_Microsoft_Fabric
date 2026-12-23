"""Tutorial 44: write EXPORT DATA statements and, with ``--apply``, run them."""

from __future__ import annotations

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs

_PROJECT = re.compile(r"^[A-Za-z][A-Za-z0-9.:-]*[A-Za-z0-9]$")
_BUCKET = re.compile(r"^[a-z0-9][a-z0-9._-]+[a-z0-9]$")
_REGION = re.compile(r"^[a-z]+(-[a-z0-9]+)*$")
_NAME = re.compile(r"^\w+$")

# partition_id length -> (parse format, folder label format)
_GRAINS = {
    4: ("%Y", "%Y"),
    6: ("%Y%m", "%Y-%m"),
    8: ("%Y%m%d", "%Y-%m-%d"),
    10: ("%Y%m%d%H", "%Y-%m-%d-%H"),
}

MOCK_TABLES = [
    {"region": "us", "dataset": "warehouse", "table": "customers"},
    {
        "region": "us",
        "dataset": "warehouse",
        "table": "events",
        "partition_column": "_PARTITIONTIME",
        "partition_type": "INGESTION",
        "partitions": ["20260401", "20260402"],
    },
]


@dataclass
class Export:
    name: str
    region: str
    sql: str


def _check(value, pattern: re.Pattern, what: str) -> str:
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise cli.CliError(f"Not a valid {what}: {value!r}")
    return value


def _next(start: datetime, length: int) -> datetime:
    if length == 4:
        return start.replace(year=start.year + 1)
    if length == 6:
        return (start + timedelta(days=32)).replace(day=1)
    return start + (timedelta(days=1) if length == 8 else timedelta(hours=1))


def partition_filter(column: str, kind: str, partition: str) -> tuple[str, str] | None:
    """``(folder label, WHERE clause)`` for one partition ID, or None if unknown."""
    if kind == "INGESTION":
        column, kind = "_PARTITIONTIME", "TIMESTAMP"
    if kind not in ("DATE", "TIMESTAMP", "DATETIME"):
        return None
    if partition == "__NULL__" or (
        partition == "__UNPARTITIONED__" and column == "_PARTITIONTIME"
    ):
        return "__HIVE_DEFAULT_PARTITION__", f"`{column}` IS NULL"
    if len(partition) not in _GRAINS or not partition.isdigit():
        return None
    parse, label = _GRAINS[len(partition)]
    try:
        start = datetime.strptime(partition, parse)
    except ValueError:
        return None
    literal = "%Y-%m-%d" if kind == "DATE" else "%Y-%m-%d %H:%M:%S"
    low, high = (
        f"{kind} '{moment.strftime(literal)}'"
        for moment in (start, _next(start, len(partition)))
    )
    return start.strftime(label), f"`{column}` >= {low} AND `{column}` < {high}"


def statement(uri: str, source: str, where: str = "") -> str:
    clause = f"\nWHERE {where}" if where else ""
    return (
        "EXPORT DATA OPTIONS(\n"
        f"  uri = '{uri}',\n"
        "  format = 'PARQUET',\n"
        "  compression = 'SNAPPY',\n"
        "  overwrite = true\n"
        ") AS\n"
        f"SELECT * FROM `{source}`{clause};"
    )


def plan_exports(project: str, bucket: str, tables: list) -> list[Export]:
    """One export per partition, or per table when it has none we can filter."""
    _check(project, _PROJECT, "project ID")
    _check(bucket, _BUCKET, "bucket name")
    exports = []
    for entry in tables:
        if not isinstance(entry, dict):
            raise cli.CliError("Each table needs 'dataset' and 'table'.")
        dataset = _check(entry.get("dataset"), _NAME, "dataset name")
        table = _check(entry.get("table"), _NAME, "table name")
        region = _check(entry.get("region", "us"), _REGION, "region")
        source = f"{project}.{dataset}.{table}"
        base = f"gs://{bucket}/{dataset}/{table}"
        column = entry.get("partition_column")
        partitions = entry.get("partitions") or []
        filters = []
        if column and partitions:
            _check(column, _NAME, "column name")
            filters = [
                partition_filter(column, entry.get("partition_type"), str(p))
                for p in partitions
            ]
        if not filters or None in filters:
            if filters:
                print(f"{dataset}.{table}: cannot filter by partition, one export")
            sql = statement(f"{base}/part-*.parquet", source)
            exports.append(Export(f"{dataset}.{table}", region, sql))
            continue
        for label, where in filters:
            sql = statement(f"{base}/dt={label}/part-*.parquet", source, where)
            exports.append(Export(f"{dataset}.{table} dt={label}", region, sql))
    return exports


def load_in_scope(path: str) -> list:
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8-sig"))
    except yaml.YAMLError as exc:
        raise cli.CliError(f"{path} is not valid YAML: {exc}") from exc
    tables = data.get("tables") if isinstance(data, dict) else None
    if not tables or not isinstance(tables, list):
        raise cli.CliError(f"{path} needs a non-empty 'tables' list.")
    return tables


def run_exports(project: str, exports: list[Export], parallelism: int) -> list[str]:
    """Run each statement as a BigQuery job; return the failures."""
    bigquery = cli.require_module("google.cloud.bigquery", "google-cloud-bigquery")
    try:
        client = bigquery.Client(project=project)
    except Exception as exc:
        raise cli.CliError(f"Could not sign in to Google Cloud: {exc}") from exc

    def run(export: Export) -> str:
        try:
            client.query(export.sql, location=export.region).result()
        except Exception as exc:
            return f"{export.name}: {exc}"
        return ""

    with ThreadPoolExecutor(max_workers=parallelism) as pool:
        return [error for error in pool.map(run, exports) if error]


def _build_parser():
    parser = cli.build_parser("Export BigQuery tables to GCS as Parquet.")
    parser.add_argument("--gcp-project")
    parser.add_argument("--bucket", help="GCS bucket name, without gs://.")
    parser.add_argument("--tables-yaml", help="in-scope-tables.yaml from Step 1.")
    parser.add_argument("--parallelism", type=int, default=4)
    parser.add_argument("--output-dir", default="./export-sql")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Run the statements in BigQuery. By default they are only written.",
    )
    return parser


def _run(args) -> int:
    cli.require_args(args, "gcp_project", "bucket", "tables_yaml")
    if args.apply and args.mock_mode:
        raise cli.CliError("--apply cannot be used with --mock-mode.")
    if args.parallelism < 1:
        raise cli.CliError("--parallelism must be at least 1.")
    project = args.gcp_project or "my-analytics-prod"
    bucket = args.bucket or "my-fabric-export-bucket"
    tables = MOCK_TABLES if args.mock_mode else load_in_scope(args.tables_yaml)
    exports = plan_exports(project, bucket, tables)
    path = outputs.write_text(
        Path(args.output_dir) / "export-data.sql",
        "\n\n".join(e.sql for e in exports) + "\n",
    )
    print(f"Wrote {len(exports)} EXPORT DATA statements to {path}")
    if not args.apply:
        print("Dry run. Nothing ran in BigQuery; add --apply to run them.")
        return cli.EXIT_OK
    failures = run_exports(project, exports, args.parallelism)
    for failure in failures:
        print(f"FAILED {failure}")
    print(f"{len(exports) - len(failures)} of {len(exports)} exports succeeded.")
    return cli.EXIT_ERROR if failures else cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
