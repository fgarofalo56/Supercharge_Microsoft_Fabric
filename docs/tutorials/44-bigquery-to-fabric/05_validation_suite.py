"""Tutorial 44: compare BigQuery tables with their Fabric Warehouse copies.

Checks row counts, a key-ordered sample hashed in Python, aggregates and query
latency. ``tables.yaml`` is described in the README.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, validation


def bigquery_reader(project: str) -> validation.DbApiReader:
    bigquery = cli.require_module("google.cloud.bigquery", "google-cloud-bigquery")
    dbapi = cli.require_module("google.cloud.bigquery.dbapi", "google-cloud-bigquery")
    try:
        connection = dbapi.connect(bigquery.Client(project=project))
    except Exception as exc:
        raise cli.CliError(f"Could not connect to BigQuery: {exc}") from exc
    return validation.DbApiReader(connection, style="backtick")


def _build_parser():
    parser = cli.build_parser("Validate a BigQuery to Fabric Warehouse migration.")
    parser.add_argument("--source-bq-project", help="Google Cloud project ID.")
    validation.add_validation_options(parser)
    return parser


def _run(args) -> int:
    cli.require_args(
        args,
        "source_bq_project",
        "target_workspace",
        "target_warehouse",
        "tables_yaml",
    )
    if args.mock_mode:
        specs = validation.mock_tables()
        source, target = validation.mock_readers(specs)
    else:
        specs = validation.load_tables(args.tables_yaml)
        source = bigquery_reader(args.source_bq_project)
        target = validation.FabricWarehouseReader.from_ids(
            args.target_workspace, args.target_warehouse
        )
    report = validation.run_validation(
        specs, source, target, sample_size=args.sample_size
    )
    validation.write_html_report(
        args.output_report, report, title="BigQuery to Fabric validation"
    )
    print(report.summary())
    print(f"Report: {args.output_report}")
    return report.exit_code


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
