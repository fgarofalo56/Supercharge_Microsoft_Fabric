"""Compare a Synapse dedicated SQL pool with a Fabric warehouse (Tutorial 41 Step 8).

Checks row counts, a sampled content hash, the aggregates in ``tables.yaml`` and
query latency. The checks live in ``_migration_common/validation.py``.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, validation

if TYPE_CHECKING:
    import argparse


def _connect_synapse(connection_string: str) -> Any:
    pyodbc = cli.require_module("pyodbc", "pyodbc")
    try:
        # Dedicated SQL pools reject some statements inside a transaction.
        return pyodbc.connect(connection_string, autocommit=True)
    except Exception as exc:
        # The driver's message can repeat parts of the connection string.
        state = exc.args[0] if exc.args else ""
        raise cli.CliError(
            f"Could not connect to Synapse ({type(exc).__name__} {str(state)[:5]}). "
            "Check the ODBC connection string, sign-in and firewall."
        ) from None


def _build_parser() -> argparse.ArgumentParser:
    parser = cli.build_parser("Validate a Synapse to Fabric Warehouse migration.")
    validation.add_validation_options(parser)
    parser.add_argument(
        "--source-conn-env",
        default="SYN_CONN",
        help="NAME of the environment variable holding the Synapse ODBC "
        "connection string (default: %(default)s).",
    )
    return parser


def _run(args: argparse.Namespace) -> int:
    cli.require_args(args, "tables_yaml", "target_workspace", "target_warehouse")
    if args.mock_mode:
        specs = validation.mock_tables()
        source, target = validation.mock_readers(specs)
    else:
        specs = validation.load_tables(args.tables_yaml)
        source = validation.DbApiReader(
            _connect_synapse(cli.read_secret(args.source_conn_env)), style="tsql"
        )
        target = validation.FabricWarehouseReader.from_ids(
            args.target_workspace, args.target_warehouse
        )
    report = validation.run_validation(
        specs, source, target, sample_size=args.sample_size
    )
    validation.write_html_report(
        args.output_report, report, title="Synapse to Fabric validation"
    )
    print(report.summary())
    print(f"Report: {args.output_report}")
    return report.exit_code


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
