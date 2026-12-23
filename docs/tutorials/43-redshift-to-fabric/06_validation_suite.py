#!/usr/bin/env python3
"""Compare Redshift tables with their Fabric Warehouse copies.

Row counts, a key-ordered sample hashed in Python, your aggregate queries and
their latency. Exit code 3 means the run failed the 95% rule.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, validation


def _load_assessment() -> Any:
    """Import 01_assessment.py for its Redshift connection."""
    alias = "redshift_t43_assessment"
    if alias not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            alias, Path(__file__).with_name("01_assessment.py")
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[alias] = module
        spec.loader.exec_module(module)
    return sys.modules[alias]


def _build_parser():
    parser = cli.build_parser("Validate a Redshift to Fabric migration.")
    parser.add_argument("--redshift-host")
    parser.add_argument("--redshift-db")
    parser.add_argument("--redshift-user")
    parser.add_argument("--redshift-port", type=int, default=5439)
    parser.add_argument(
        "--password-env",
        default="REDSHIFT_PASSWORD",
        help="NAME of the environment variable that holds the password.",
    )
    parser.add_argument("--iam", action="store_true", help="Sign in with AWS IAM.")
    parser.add_argument("--aws-region")
    validation.add_validation_options(parser)
    return parser


def _run(args) -> int:
    cli.require_args(
        args,
        "redshift_host",
        "redshift_db",
        "redshift_user",
        "target_workspace",
        "target_warehouse",
        "tables_yaml",
    )
    if args.mock_mode:
        specs = validation.mock_tables()
        source, target = validation.mock_readers(specs)
    else:
        specs = validation.load_tables(args.tables_yaml)
        connection = _load_assessment().connect(
            args.redshift_host,
            args.redshift_db,
            args.redshift_user,
            password_env=args.password_env,
            iam=args.iam,
            region=args.aws_region,
            port=args.redshift_port,
        )
        source = validation.DbApiReader(connection, style="ansi")
        target = validation.FabricWarehouseReader.from_ids(
            args.target_workspace, args.target_warehouse
        )
    report = validation.run_validation(
        specs, source, target, sample_size=args.sample_size
    )
    validation.write_html_report(
        args.output_report, report, title="Redshift to Fabric validation"
    )
    print(report.summary())
    print(f"Report: {args.output_report}")
    return report.exit_code


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
