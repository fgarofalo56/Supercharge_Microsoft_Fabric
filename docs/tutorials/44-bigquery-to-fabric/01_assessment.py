"""Tutorial 44: inventory BigQuery, plan waves, size capacity and estimate egress.

The F-SKU table, egress prices and wave labels are the ones in the README. All of
them are starting points to check against current vendor pages.
"""

from __future__ import annotations

import math
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import capacity, cli, outputs, scoring, waves

GB = 1024**3

# Reservation or required slots -> F-SKU (README "Starting Recommendation"; where
# the README gives a range, the upper SKU).
SLOT_TO_FSKU = (
    (100, "F8"),
    (500, "F32"),
    (1000, "F64"),
    (2000, "F64"),
    (5000, "F128"),
    (10000, "F256"),
    (20000, "F512"),
)

# (TB in the tier, USD per TB), from the README egress table. Volume above the
# listed tiers is priced at the last rate.
EGRESS_TIERS = ((1.0, 120.0), (9.0, 110.0), (math.inf, 80.0))
# Exported size as a multiple of BigQuery logical bytes. Parquet is taken as 1.0,
# an upper bound; CSV as 5x that (low end of the README's 5-10x).
STRATEGY_SIZE_FACTOR = {"compressed-parquet": 1.0, "csv": 5.0}
SHORTCUT_READ_FRACTION = 0.10  # assumption: share of data read during coexistence
BUDGET_BUFFER = 0.20

WAVE_LABELS = (
    "Reference dimensions",
    "Bronze tables",
    "Silver / curated tables",
    "Gold / fact tables",
    "BI semantic models, Looker to Power BI",
    "BigQuery ML retraining",
    "Decommission BigQuery datasets",
)
TABLE_TYPES = {"BASE TABLE", "VIEW", "MATERIALIZED VIEW", "EXTERNAL", "CLONE"}

INVENTORY_FIELDS = (
    "region",
    "project_id",
    "dataset_id",
    "object_name",
    "object_type",
    "total_rows",
    "size_gb",
    "last_modified",
    "complexity",
)
SLOT_FIELDS = (
    "region",
    "day",
    "user_email",
    "job_type",
    "statement_type",
    "slot_hours",
    "query_count",
    "tb_processed",
)

_PROJECT = re.compile(r"^[A-Za-z][A-Za-z0-9.:-]*[A-Za-z0-9]$")
_REGION = re.compile(r"^[a-z]+(-[a-z0-9]+)*$")
_DATASET = re.compile(r"^\w+$")


@dataclass
class Table:
    region: str
    project: str
    dataset: str
    name: str
    table_type: str = "BASE TABLE"
    total_rows: int = 0
    logical_bytes: int = 0
    last_modified: str = ""
    partition_column: str = ""
    partition_type: str = ""  # DATE, TIMESTAMP, DATETIME, INT64 or INGESTION
    clustering: list[str] = field(default_factory=list)
    data_types: list[str] = field(default_factory=list)
    partitions: list[str] = field(default_factory=list)


@dataclass
class Snapshot:
    tables: list[Table]
    routines: list[dict]
    slots: list[dict]


# ------------------------------------------------------------------ scoring
def complexity_score(table: Table) -> int:
    """Points for size, types BigQuery has and Warehouse lacks, and layout."""
    size_gb = table.logical_bytes / GB
    score = 30 if size_gb > 1000 else 15 if size_gb > 100 else 5 if size_gb > 10 else 0
    types = " ".join(table.data_types).upper()
    score += sum(25 for kind in ("STRUCT<", "ARRAY<") if kind in types)
    score += sum(10 for kind in ("GEOGRAPHY", "JSON", "BIGNUMERIC") if kind in types)
    score += {"VIEW": 15, "MATERIALIZED VIEW": 20, "EXTERNAL": 10}.get(
        table.table_type, 0
    )
    score += 5 if table.partition_column else 0
    score += 3 if table.clustering else 0
    return score


def unsupported_features(snapshot: Snapshot) -> list[tuple[str, str, str]]:
    """``(object, feature, what to do)`` for things with no 1:1 equivalent."""
    advice = {
        "STRUCT<": ("STRUCT column", "Flatten, or store as JSON in VARCHAR(MAX)"),
        "ARRAY<": ("ARRAY column", "Store as JSON and use OPENJSON, or a child table"),
        "GEOGRAPHY": ("GEOGRAPHY column", "Store as WKT in VARCHAR or as lat/long"),
        "BIGNUMERIC": ("BIGNUMERIC column", "Check the range against DECIMAL(38,9)"),
    }
    found = []
    for table in snapshot.tables:
        name = f"{table.dataset}.{table.name}"
        types = " ".join(table.data_types).upper()
        found += [(name, *value) for key, value in advice.items() if key in types]
        if table.table_type == "MATERIALIZED VIEW":
            found.append((name, "Materialized view", "Recreate as a lake view"))
        if table.table_type == "EXTERNAL":
            found.append((name, "External table", "Recreate as a shortcut or a load"))
        if table.partition_type == "INGESTION":
            found.append(
                (name, "Ingestion-time partitioning", "Add an ingestion_date column")
            )
    for routine in snapshot.routines:
        if str(routine.get("language", "")).upper() == "JAVASCRIPT":
            name = f"{routine['dataset']}.{routine['name']}"
            found.append((name, "JavaScript UDF", "Rewrite in a notebook"))
    return found


# ------------------------------------------------------------------ live read
def _check(value: str, pattern: re.Pattern, what: str) -> str:
    if not pattern.fullmatch(value or ""):
        raise cli.CliError(f"Not a valid {what}: {value!r}")
    return value


def parse_regions(text: str) -> list[str]:
    return [_check(r.strip().lower(), _REGION, "region") for r in text.split(",")]


def _query(client, sql: str, region: str) -> list[dict]:
    try:
        rows = client.query(sql, location=region).result()
        return [dict(row.items()) for row in rows]
    except Exception as exc:
        raise cli.CliError(f"BigQuery query failed in {region}: {exc}") from exc


def view_name(project: str, region: str, view: str) -> str:
    """A region-qualified INFORMATION_SCHEMA view name."""
    _check(project, _PROJECT, "project ID")
    _check(region, _REGION, "region")
    return f"`{project}`.`region-{region}`.INFORMATION_SCHEMA.{view}"


def _region_snapshot(client, project: str, region: str) -> Snapshot:
    def read(sql: str) -> list[dict]:
        return _query(client, sql, region)

    tables: dict[tuple[str, str], Table] = {}
    for row in read(
        "SELECT table_schema, table_name, table_type "
        f"FROM {view_name(project, region, 'TABLES')}"
    ):
        key = (row["table_schema"], row["table_name"])
        tables[key] = Table(region, project, *key, table_type=row["table_type"])
    for row in read(
        "SELECT table_schema, table_name, total_rows, total_logical_bytes, "
        "storage_last_modified_time "
        f"FROM {view_name(project, region, 'TABLE_STORAGE')} WHERE deleted = FALSE"
    ):
        table = tables.get((row["table_schema"], row["table_name"]))
        if table:
            table.total_rows = int(row["total_rows"] or 0)
            table.logical_bytes = int(row["total_logical_bytes"] or 0)
            modified = row["storage_last_modified_time"]
            table.last_modified = modified.isoformat() if modified else ""
    for row in read(
        "SELECT table_schema, table_name, column_name, data_type, "
        "is_partitioning_column, clustering_ordinal_position "
        f"FROM {view_name(project, region, 'COLUMNS')} "
        "ORDER BY table_schema, table_name, clustering_ordinal_position"
    ):
        table = tables.get((row["table_schema"], row["table_name"]))
        if not table:
            continue
        table.data_types.append(row["data_type"])
        if row["is_partitioning_column"] == "YES":
            column = row["column_name"]
            table.partition_column = column
            ingestion = column.startswith("_PARTITION")
            table.partition_type = "INGESTION" if ingestion else row["data_type"]
        if row["clustering_ordinal_position"] is not None:
            table.clustering.append(row["column_name"])
    for dataset in sorted({t.dataset for t in tables.values() if t.partition_column}):
        _check(dataset, _DATASET, "dataset name")
        for row in read(
            "SELECT table_name, partition_id "
            f"FROM `{project}.{dataset}.INFORMATION_SCHEMA.PARTITIONS`"
        ):
            table = tables.get((dataset, row["table_name"]))
            partition = row["partition_id"]
            if table and partition and partition not in table.partitions:
                table.partitions.append(partition)
    routines = [
        {
            "region": region,
            "project": project,
            "dataset": row["routine_schema"],
            "name": row["routine_name"],
            "type": row["routine_type"],
            "language": row["external_language"] or "SQL",
            "body": row["routine_definition"],
        }
        for row in read(
            "SELECT routine_schema, routine_name, routine_type, external_language, "
            f"routine_definition FROM {view_name(project, region, 'ROUTINES')}"
        )
    ]
    # SCRIPT parent jobs repeat their children's slot time.
    slots = [
        {"region": region, **row}
        for row in read(
            "SELECT DATE(creation_time) AS day, user_email, job_type, statement_type, "
            "SUM(total_slot_ms) / 1000 / 60 / 60 AS slot_hours, "
            "COUNT(*) AS query_count, "
            "SUM(total_bytes_processed) / POW(1024, 4) AS tb_processed "
            f"FROM {view_name(project, region, 'JOBS_BY_PROJECT')} "
            "WHERE creation_time >= "
            "TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 DAY) "
            "AND state = 'DONE' "
            "AND (statement_type IS NULL OR statement_type != 'SCRIPT') "
            "GROUP BY 1, 2, 3, 4 ORDER BY day DESC, slot_hours DESC"
        )
    ]
    return Snapshot(list(tables.values()), routines, slots)


def live_snapshot(project: str, regions: list[str]) -> Snapshot:
    _check(project, _PROJECT, "project ID")
    bigquery = cli.require_module("google.cloud.bigquery", "google-cloud-bigquery")
    try:
        client = bigquery.Client(project=project)
    except Exception as exc:
        raise cli.CliError(f"Could not sign in to Google Cloud: {exc}") from exc
    result = Snapshot([], [], [])
    for region in regions:
        part = _region_snapshot(client, project, region)
        result.tables += part.tables
        result.routines += part.routines
        result.slots += part.slots
    return result


def mock_snapshot() -> Snapshot:
    """Fixed sample data: 18.4 TB of logical storage."""

    def table(dataset: str, name: str, tb: float, **extra) -> Table:
        return Table(
            "us",
            "my-analytics-prod",
            dataset,
            name,
            logical_bytes=round(tb * 1024 * GB),
            total_rows=round(tb * 1e10),
            last_modified="2026-04-01T00:00:00+00:00",
            **extra,
        )

    day = {"partition_column": "event_date", "partition_type": "DATE"}
    tables = [
        table("warehouse", "dim_date", 0.002),
        table("warehouse", "customers", 0.098, data_types=["INT64", "STRING"]),
        table(
            "bronze",
            "events",
            6.5,
            data_types=["DATE", "STRUCT<a INT64>", "ARRAY<STRING>"],
            partitions=["20260401", "20260402"],
            **day,
        ),
        table("silver", "sessions", 4.2, clustering=["customer_id"], **day),
        table("gold", "fact_sales", 4.0, data_types=["BIGNUMERIC"]),
        table("gold", "fact_bets", 3.6),
        table("gold", "v_daily_sales", 0.0, table_type="VIEW"),
    ]
    routines = [
        {
            "region": "us",
            "project": "my-analytics-prod",
            "dataset": "analytics",
            "name": name,
            "type": "FUNCTION",
            "language": language,
            "body": body,
        }
        for name, language, body in (
            ("fmt_phone", "SQL", "REGEXP_REPLACE(s, r'[^0-9]', '')"),
            ("normalize_email", "JAVASCRIPT", "return email.toLowerCase();"),
        )
    ]
    slots = [
        {
            "region": "us",
            "day": f"2026-04-{n:02d}",
            "user_email": "etl@example.com",
            "job_type": "QUERY",
            "statement_type": "SELECT",
            "slot_hours": 12000 + 400 * n,
            "query_count": 500,
            "tb_processed": 3.5,
        }
        for n in range(1, 15)
    ]
    return Snapshot(tables, routines, slots)


# ------------------------------------------------------------------ outputs
def inventory_rows(snapshot: Snapshot) -> list[dict]:
    """One row per dataset, table, view and routine."""
    rows = []
    totals: dict[tuple[str, str, str], list[int]] = defaultdict(lambda: [0, 0])
    for t in snapshot.tables:
        total = totals[(t.region, t.project, t.dataset)]
        total[0] += t.total_rows
        total[1] += t.logical_bytes
        rows.append(
            {
                "region": t.region,
                "project_id": t.project,
                "dataset_id": t.dataset,
                "object_name": t.name,
                "object_type": t.table_type,
                "total_rows": t.total_rows,
                "size_gb": round(t.logical_bytes / GB, 3),
                "last_modified": t.last_modified,
                "complexity": scoring.band_for_score(complexity_score(t)),
            }
        )
    for (region, project, dataset), (count, size) in sorted(totals.items()):
        rows.append(
            {
                "region": region,
                "project_id": project,
                "dataset_id": dataset,
                "object_type": "DATASET",
                "total_rows": count,
                "size_gb": round(size / GB, 3),
            }
        )
    for r in snapshot.routines:
        rows.append(
            {
                "region": r["region"],
                "project_id": r["project"],
                "dataset_id": r["dataset"],
                "object_name": r["name"],
                "object_type": r["type"],
            }
        )
    return rows


def in_scope_tables(snapshot: Snapshot) -> dict:
    """The export list that ``03_export_to_gcs.py`` reads."""
    return {
        "tables": [
            {
                "region": t.region,
                "dataset": t.dataset,
                "table": t.name,
                "partition_column": t.partition_column or None,
                "partition_type": t.partition_type or None,
                "partitions": sorted(t.partitions),
            }
            for t in snapshot.tables
            if t.table_type in ("BASE TABLE", "CLONE")
        ]
    }


def write_inventory(out: Path, snapshot: Snapshot) -> None:
    outputs.write_csv(out / "inventory.csv", inventory_rows(snapshot), INVENTORY_FIELDS)
    outputs.write_csv(out / "slot_consumption.csv", snapshot.slots, SLOT_FIELDS)
    scores = [
        {
            "table": f"{t.dataset}.{t.name}",
            "score": complexity_score(t),
            "complexity": scoring.band_for_score(complexity_score(t)),
        }
        for t in snapshot.tables
    ]
    outputs.write_csv(
        out / "complexity_scores.csv", scores, ("table", "score", "complexity")
    )
    outputs.write_json(out / "udfs.json", snapshot.routines)
    found = unsupported_features(snapshot)
    outputs.write_markdown(
        out / "unsupported_features.md",
        [
            "# BigQuery features without a 1:1 Fabric equivalent",
            "",
            outputs.markdown_table(["Object", "Feature", "What to do"], found)
            if found
            else "None found.",
        ],
    )
    outputs.write_text(
        out / "in-scope-tables.yaml",
        yaml.safe_dump(in_scope_tables(snapshot), sort_keys=False),
    )


# ------------------------------------------------------------------ planning
def wave_stage(dataset: str, name: str, size_gb: float) -> int:
    """Index into ``WAVE_LABELS``, from naming conventions then size."""
    dataset, name = dataset.lower(), name.lower()
    if name.startswith(("dim_", "ref_", "lkp_")):
        return 0
    if "bronze" in dataset or "raw" in dataset:
        return 1
    if "gold" in dataset or name.startswith(("fact_", "agg_")):
        return 3
    if "silver" in dataset or "curated" in dataset:
        return 2
    return 0 if size_gb < 1 else 2


def _tables_from_inventory(rows: list[dict]) -> list[dict]:
    try:
        return [
            {**r, "size_gb": float(r["size_gb"] or 0)}
            for r in rows
            if r["object_type"] in TABLE_TYPES
        ]
    except (KeyError, ValueError) as exc:
        raise cli.CliError(f"The inventory CSV is not from this script: {exc}") from exc


def wave_items(rows: list[dict]) -> list[waves.WaveItem]:
    return [
        waves.WaveItem(
            f"{r['dataset_id']}.{r['object_name']}",
            scoring.effort_days(r.get("complexity", "")),
            stage=wave_stage(r["dataset_id"], r["object_name"], r["size_gb"]),
            load=r["size_gb"] / 1024,
        )
        for r in _tables_from_inventory(rows)
    ]


def egress_cost(tb: float) -> float:
    """Tiered monthly price in USD for ``tb`` terabytes."""
    cost = 0.0
    for width, rate in EGRESS_TIERS:
        used = min(tb, width)
        cost += used * rate
        tb -= used
        if tb <= 0:
            break
    return cost


def budget_with_buffer(cost: float) -> float:
    return cost * (1 + BUDGET_BUFFER)


def egress_estimate(rows: list[dict], strategy: str) -> dict[str, float]:
    size_tb = sum(r["size_gb"] for r in _tables_from_inventory(rows)) / 1024
    export_tb = size_tb * STRATEGY_SIZE_FACTOR[strategy]
    high = export_tb * EGRESS_TIERS[0][1]  # everything at the first-tier rate
    return {
        "logical_tb": size_tb,
        "export_tb": export_tb,
        "low": egress_cost(export_tb),
        "high": high,
        "shortcut": high * SHORTCUT_READ_FRACTION,
        "budget": budget_with_buffer(high),
    }


def recommend_capacity(
    slot_rows: list[dict], reservation: int, utilization: float
) -> tuple[str, float]:
    """``(F-SKU, p95 of daily average slots)``."""
    if not 0 < utilization <= 1 or reservation < 0:
        raise cli.CliError("Need 0 < --target-utilization <= 1 and slots >= 0.")
    daily: dict[str, float] = defaultdict(float)
    try:
        for row in slot_rows:
            daily[str(row["day"])] += float(row["slot_hours"] or 0)
    except (KeyError, ValueError) as exc:
        raise cli.CliError(f"Not a slot history CSV: {exc}") from exc
    if not daily:
        raise cli.CliError("The slot history has no rows.")
    ordered = sorted(hours / 24 for hours in daily.values())
    p95 = ordered[math.ceil(0.95 * len(ordered)) - 1]
    needed = max(reservation, p95 / utilization)
    return capacity.lookup_sku(needed, SLOT_TO_FSKU), p95


# ------------------------------------------------------------------ CLI
def _build_parser():
    parser = cli.build_parser("Assess a BigQuery project for migration to Fabric.")
    parser.add_argument(
        "--command",
        default="inventory",
        choices=(
            "inventory",
            "wave-plan",
            "capacity-recommendation",
            "egress-estimate",
        ),
    )
    parser.add_argument("--gcp-project", help="Google Cloud project ID.")
    parser.add_argument("--regions", default="US", help="Comma separated, e.g. US,EU.")
    parser.add_argument("--output-dir", default="./assessment-output")
    parser.add_argument("--inventory", help="inventory.csv from the inventory command.")
    parser.add_argument("--max-wave-effort-days", type=float, default=10)
    parser.add_argument("--max-wave-egress-tb", type=float, default=5)
    parser.add_argument("--slot-history", help="slot_consumption.csv.")
    parser.add_argument("--reservation-slots", type=int, default=0)
    parser.add_argument("--target-utilization", type=float, default=0.65)
    parser.add_argument("--target-region", default="eastus", help="Azure region.")
    parser.add_argument(
        "--strategy",
        default="compressed-parquet",
        choices=sorted(STRATEGY_SIZE_FACTOR),
    )
    return parser


def _run(args) -> int:
    out = Path(args.output_dir)
    if args.command == "inventory":
        cli.require_args(args, "gcp_project")
        snapshot = (
            mock_snapshot()
            if args.mock_mode
            else live_snapshot(args.gcp_project, parse_regions(args.regions))
        )
        write_inventory(out, snapshot)
        print(f"Wrote {len(snapshot.tables)} tables and views to {out}")
    elif args.command == "capacity-recommendation":
        cli.require_args(args, "slot_history")
        rows = (
            mock_snapshot().slots
            if args.mock_mode
            else outputs.read_csv(args.slot_history)
        )
        sku, p95 = recommend_capacity(
            rows, args.reservation_slots, args.target_utilization
        )
        lines = [
            "# Capacity recommendation",
            "",
            f"- Starting F-SKU: {sku}",
            f"- p95 of daily average slots: {p95:.0f}",
            f"- Reservation: {args.reservation_slots} slots",
            f"- Target utilization: {args.target_utilization:.0%}",
            "",
            f"{capacity.SIZING_NOTE} Fabric capacity is shared by all workloads.",
        ]
        outputs.write_markdown(out / "capacity-recommendation.md", lines)
        print(f"Starting F-SKU: {sku} (p95 daily average slots {p95:.0f})")
    else:
        cli.require_args(args, "inventory")
        rows = (
            inventory_rows(mock_snapshot())
            if args.mock_mode
            else outputs.read_csv(args.inventory)
        )
        if args.command == "wave-plan":
            plan = waves.plan_waves(
                wave_items(rows),
                max_effort_days=args.max_wave_effort_days,
                labels=WAVE_LABELS,
                max_load=args.max_wave_egress_tb,
                load_name="egress TB",
            )
            path = waves.write_waves_md(
                out / "migration-waves.md",
                plan,
                script="01_assessment.py",
                load_label="Egress (TB)",
            )
            print(f"Wrote {len(plan)} waves to {path}")
        else:
            e = egress_estimate(rows, args.strategy)
            print(
                "=== Egress Estimate ===\n"
                f"BigQuery logical size:         {e['logical_tb']:.1f} TB\n"
                f"Assumed export size:           {e['export_tb']:.1f} TB "
                f"({args.strategy}, to {args.target_region})\n"
                f"Estimated egress on full copy: ${e['low']:,.0f} - "
                f"${e['high']:,.0f} (one-time)\n"
                f"With shortcuts during coexist: ${e['shortcut']:,.0f} "
                f"(assumes {SHORTCUT_READ_FRACTION:.0%} is read)\n"
                f"Recommended budget:            ${e['budget']:,.0f} "
                f"(includes {BUDGET_BUFFER:.0%} buffer)\n"
                "Prices are the README's table. Check current GCP prices."
            )
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
