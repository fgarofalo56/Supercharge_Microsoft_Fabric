"""Tutorial 44: save BigQuery INFORMATION_SCHEMA metadata before decommissioning.

Table data is not copied. The files hold DDL, view and routine text, which can
contain anything someone wrote into them, so store them like source code.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs

VIEWS = (
    "SCHEMATA",
    "TABLES",
    "COLUMNS",
    "TABLE_OPTIONS",
    "VIEWS",
    "ROUTINES",
    "PARAMETERS",
)
_PROJECT = re.compile(r"^[A-Za-z][A-Za-z0-9.:-]*[A-Za-z0-9]$")
_REGION = re.compile(r"^[a-z]+(-[a-z0-9]+)*$")


def metadata_query(project: str, region: str, view: str) -> str:
    if not _PROJECT.fullmatch(project) or not _REGION.fullmatch(region):
        raise cli.CliError(f"Not a valid project or region: {project!r} {region!r}")
    return f"SELECT * FROM `{project}`.`region-{region}`.INFORMATION_SCHEMA.{view}"


def live_fetch(project: str):
    bigquery = cli.require_module("google.cloud.bigquery", "google-cloud-bigquery")
    try:
        client = bigquery.Client(project=project)
    except Exception as exc:
        raise cli.CliError(f"Could not sign in to Google Cloud: {exc}") from exc

    def fetch(region: str, view: str) -> list[dict]:
        sql = metadata_query(project, region, view)
        try:
            rows = client.query(sql, location=region).result()
            return [dict(row.items()) for row in rows]
        except Exception as exc:
            raise cli.CliError(f"Could not read {view} in {region}: {exc}") from exc

    return fetch


def mock_fetch(region: str, view: str) -> list[dict]:
    return [{"catalog_name": "my-analytics-prod", "region": region, "view": view}]


def backup(out: Path, regions: list[str], fetch) -> dict[str, int]:
    """One JSON file per view and region, plus ``manifest.json`` with row counts."""
    counts = {}
    for region in regions:
        for view in VIEWS:
            rows = fetch(region, view)
            name = f"{region}/{view.lower()}.json"
            outputs.write_json(out / name, rows)
            counts[name] = len(rows)
    outputs.write_json(out / "manifest.json", {"files": counts})
    return counts


def _build_parser():
    parser = cli.build_parser("Back up BigQuery metadata to JSON files.")
    parser.add_argument("--project", help="Google Cloud project ID.")
    parser.add_argument("--regions", default="US", help="Comma separated, e.g. US,EU.")
    parser.add_argument("--output", default="./bq-backup/")
    return parser


def _run(args) -> int:
    cli.require_args(args, "project")
    regions = [r.strip().lower() for r in args.regions.split(",")]
    if not all(_REGION.fullmatch(r) for r in regions):
        raise cli.CliError(f"Not a valid region list: {args.regions!r}")
    fetch = mock_fetch if args.mock_mode else live_fetch(args.project)
    counts = backup(Path(args.output), regions, fetch)
    print(f"Wrote {len(counts)} files and manifest.json to {args.output}")
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
