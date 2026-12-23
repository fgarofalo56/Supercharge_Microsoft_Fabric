#!/usr/bin/env python3
"""Inventory an Amazon Redshift database and plan its move to Fabric.

Commands: ``inventory`` (default), ``wave-plan``, ``wlm-mapping`` and
``capacity-recommendation``. See the Tutorial 43 README.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import (
    capacity,
    cli,
    outputs,
    scoring,
    validation,
    waves,
)

WAVE_LABELS = (
    "Spectrum external tables",
    "Reference and dimension tables",
    "Bronze fact tables",
    "Silver and aggregate tables",
    "Gold and BI tables, materialized views",
    "BI semantic models, QuickSight rebind, decommission",
)
# node type -> (largest node count the row covers, F-SKU), from the README table
SIZING_TABLES: dict[str, list[tuple[float, str]]] = {
    "dc2.large": [(2, "F8")],
    "ra3.xlplus": [(2, "F16"), (4, "F32")],
    "ra3.4xlarge": [(4, "F64"), (8, "F128")],
    "ra3.16xlarge": [(4, "F256"), (8, "F512"), (16, "F1024"), (32, "F2048")],
}
HOURS_PER_MONTH = 730
SCALING_SHARE_FOR_STEP_UP = 0.30
INVENTORY_FIELDS = [
    "object",
    "type",
    "language",
    "size_mb",
    "rows",
    "depends_on",
    "stage",
    "score",
    "band",
    "effort_days",
    "reasons",
]
UNSUPPORTED_TYPES = {
    "super": "stored as varchar(max) holding JSON; review",
    "hllsketch": "no Fabric type; recompute with APPROX_COUNT_DISTINCT",
    "geometry": "not supported in Warehouse; keep in a Lakehouse",
    "geography": "not supported in Warehouse; keep in a Lakehouse",
    "oid": "not supported; drop or convert to bigint",
}
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_$-]*$")

# --------------------------------------------------------------- live queries
SQL_TABLES = """
SELECT table_schema AS schema, table_name AS name
FROM svv_tables
WHERE table_schema NOT IN ('information_schema', 'pg_catalog', 'pg_internal')
  AND table_type = 'BASE TABLE'
"""
SQL_SIZES = """
SELECT "schema" AS schema, "table" AS name, size AS size_mb, tbl_rows AS rows,
       diststyle
FROM svv_table_info
"""
SQL_COLUMNS = """
SELECT table_schema AS schema, table_name AS table_name, column_name AS name,
       data_type, character_maximum_length AS length,
       numeric_precision AS precision, numeric_scale AS scale,
       is_nullable, column_default
FROM svv_columns
WHERE table_schema NOT IN ('information_schema', 'pg_catalog', 'pg_internal')
ORDER BY table_schema, table_name, ordinal_position
"""
SQL_TABLE_DEF = """
SELECT schemaname AS schema, tablename AS table_name, "column" AS name,
       encoding, distkey, sortkey
FROM pg_table_def
"""
SQL_VIEWS = """
SELECT schemaname AS schema, viewname AS name, definition
FROM pg_views
WHERE schemaname NOT IN ('information_schema', 'pg_catalog', 'pg_internal')
"""
SQL_MATVIEWS = 'SELECT "schema" AS schema, name FROM stv_mv_info'
SQL_EXTERNALS = """
SELECT schemaname AS schema, tablename AS name, location, input_format,
       output_format
FROM svv_external_tables
"""
SQL_ROUTINES = """
SELECT n.nspname AS schema, p.proname AS name, l.lanname AS language,
       oidvectortypes(p.proargtypes) AS arguments,
       format_type(p.prorettype, NULL) AS returns, p.prosrc AS body
FROM pg_proc p
JOIN pg_namespace n ON n.oid = p.pronamespace
JOIN pg_language l ON l.oid = p.prolang
WHERE n.nspname NOT IN ('pg_catalog', 'information_schema')
"""
# STL views keep seven days, so there is no date filter.
SQL_QUERIES = """
SELECT query, userid, starttime, endtime, aborted,
       DATEDIFF(ms, starttime, endtime) AS elapsed_ms
FROM stl_query
ORDER BY elapsed_ms DESC
"""
SQL_WLM = """
SELECT service_class, TRIM(name) AS name, num_query_tasks AS slots,
       query_working_mem AS memory_mb, max_execution_time AS timeout_ms
FROM stv_wlm_service_class_config
WHERE service_class > 4
ORDER BY service_class
"""


def is_plain_name(name: str) -> bool:
    """True when a catalog name is safe to use in SQL and in a file name."""
    return bool(_NAME.match(name or ""))


def connect(
    host: str,
    database: str,
    user: str,
    *,
    password_env: str,
    iam: bool = False,
    region: str | None = None,
    port: int = 5439,
) -> Any:
    """Open a Redshift connection with a password from the environment or IAM."""
    psycopg2 = cli.require_module("psycopg2", "psycopg2-binary")
    if iam:
        boto3 = cli.require_module("boto3", "boto3")
        try:
            client = boto3.client("redshift", region_name=region)
            reply = client.get_cluster_credentials(
                DbUser=user,
                DbName=database,
                ClusterIdentifier=host.split(".")[0],
                AutoCreate=False,
            )
        except Exception as exc:
            raise cli.CliError(f"Could not get IAM credentials: {exc}") from exc
        user, password = reply["DbUser"], reply["DbPassword"]
    else:
        password = cli.read_secret(password_env)
    try:
        connection = psycopg2.connect(
            host=host,
            port=port,
            dbname=database,
            user=user,
            password=password,
            sslmode="require",
        )
    except Exception as exc:
        raise cli.CliError(f"Could not connect to {host}: {exc}") from exc
    connection.autocommit = True
    return connection


def fetch(connection: Any, sql: str) -> list[dict[str, Any]]:
    cursor = connection.cursor()
    try:
        cursor.execute(sql)
        names = [column[0] for column in cursor.description or []]
        return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]
    except Exception as exc:
        raise cli.CliError(f"Redshift query failed: {exc}") from exc
    finally:
        cursor.close()


def _set_search_path(connection: Any, schemas: list[str]) -> None:
    """pg_table_def only lists schemas on the search_path."""
    quoted = ", ".join(validation.quote_identifier(s, "ansi") for s in schemas)
    cursor = connection.cursor()
    try:
        cursor.execute(f"SET search_path TO {quoted}")
    finally:
        cursor.close()


def column_type(row: dict[str, Any]) -> str:
    """Rebuild a type string such as ``numeric(18,4)`` from ``svv_columns``."""
    base = str(row["data_type"]).strip().lower()
    if base in ("numeric", "decimal") and row.get("precision"):
        return f"{base}({row['precision']},{row.get('scale') or 0})"
    if row.get("length") and ("char" in base or base == "varbyte"):
        return f"{base}({row['length']})"
    return base


def collect_catalog(connection: Any) -> dict[str, Any]:
    """Read everything the four commands and the converters need."""
    tables = {(r["schema"], r["name"]): dict(r) for r in fetch(connection, SQL_TABLES)}
    for table in tables.values():
        table.update(size_mb=0, rows=0, diststyle="", columns=[])
    for row in fetch(connection, SQL_SIZES):
        key = (row["schema"], row["name"])
        if key in tables:
            tables[key].update(
                size_mb=int(row["size_mb"] or 0),
                rows=int(row["rows"] or 0),
                diststyle=row["diststyle"] or "",
            )
    schemas = sorted({s for s, _ in tables if is_plain_name(s)})
    if schemas:
        _set_search_path(connection, schemas)
    physical = {
        (r["schema"], r["table_name"], r["name"]): r
        for r in fetch(connection, SQL_TABLE_DEF)
    }
    for row in fetch(connection, SQL_COLUMNS):
        key = (row["schema"], row["table_name"])
        if key not in tables:
            continue
        extra = physical.get((*key, row["name"]), {})
        tables[key]["columns"].append(
            {
                "name": row["name"],
                "type": column_type(row),
                "nullable": str(row["is_nullable"]).upper() != "NO",
                "default": row.get("column_default"),
                "encoding": extra.get("encoding") or "",
                "distkey": bool(extra.get("distkey")),
                "sortkey": int(extra.get("sortkey") or 0),
            }
        )
    matviews = {
        (r["schema"].strip(), r["name"].strip())
        for r in fetch(connection, SQL_MATVIEWS)
    }
    views = [
        {**r, "materialized": (r["schema"], r["name"]) in matviews}
        for r in fetch(connection, SQL_VIEWS)
    ]
    return {
        "tables": list(tables.values()),
        "views": views,
        "externals": fetch(connection, SQL_EXTERNALS),
        "routines": fetch(connection, SQL_ROUTINES),
        "queries": fetch(connection, SQL_QUERIES),
        "wlm": fetch(connection, SQL_WLM),
    }


# ------------------------------------------------------------------ mock data
def _col(name: str, kind: str, **extra: Any) -> dict[str, Any]:
    column = {
        "name": name,
        "type": kind,
        "nullable": True,
        "default": None,
        "encoding": "az64",
        "distkey": False,
        "sortkey": 0,
    }
    return {**column, **extra}


def _table(
    name: str, size: int, rows: int, style: str, columns: list[dict[str, Any]]
) -> dict[str, Any]:
    return {
        "schema": "analytics",
        "name": name,
        "size_mb": size,
        "rows": rows,
        "diststyle": style,
        "columns": columns,
    }


def _routine(name, language, arguments, returns, body) -> dict[str, str]:
    return {
        "schema": "analytics",
        "name": name,
        "language": language,
        "arguments": arguments,
        "returns": returns,
        "body": body,
    }


def mock_catalog() -> dict[str, Any]:
    """A fixed, small catalog that exercises every conversion."""
    identity = "\"identity\"(1001, 0, '1,1'::text)"
    tables = [
        _table(
            "dim_player",
            240,
            120_000,
            "ALL",
            [
                _col(
                    "player_id",
                    "integer",
                    nullable=False,
                    default=identity,
                    sortkey=1,
                ),
                _col("display_name", "character varying(120)", encoding="lzo"),
                _col("profile", "super", encoding="zstd"),
                _col("joined_at", "timestamp with time zone"),
            ],
        ),
        _table(
            "fact_player_session",
            184_320,
            2_400_000_000,
            "KEY(player_id)",
            [
                _col("session_id", "bigint", nullable=False),
                _col("player_id", "integer", distkey=True),
                _col("start_ts", "timestamp without time zone", sortkey=1),
                _col("coin_in", "numeric(18,4)"),
                _col("notes", "character varying(65535)", encoding="zstd"),
                _col("visitor_sketch", "hllsketch", encoding="raw"),
            ],
        ),
        _table(
            "agg_daily_revenue",
            512,
            3_650,
            "EVEN",
            [
                _col("gaming_date", "date", sortkey=1),
                _col("net_revenue", "numeric(18,4)"),
            ],
        ),
    ]
    views = [
        {
            "schema": "analytics",
            "name": "v_session_summary",
            "materialized": False,
            "definition": (
                "SELECT player_id, DATEDIFF('day', MIN(start_ts), MAX(start_ts)) AS d,"
                " MEDIAN(coin_in) AS median_in, SUM(coin_in)::decimal(18,2) AS total"
                " FROM analytics.fact_player_session GROUP BY player_id"
                " ORDER BY total DESC LIMIT 100;"
            ),
        },
        {
            "schema": "analytics",
            "name": "mv_daily_revenue",
            "materialized": True,
            "definition": (
                "SELECT gaming_date, SUM(net_revenue) AS r"
                " FROM analytics.agg_daily_revenue GROUP BY gaming_date"
            ),
        },
    ]
    parquet = "org.apache.hadoop.hive.ql.io.parquet.MapredParquet"
    externals = [
        {
            "schema": "spectrum",
            "name": "clickstream_2026_q1",
            "location": "s3://your-fabric-staging-bucket/spectrum/clickstream/2026q1",
            "input_format": f"{parquet}InputFormat",
            "output_format": f"{parquet}OutputFormat",
        }
    ]
    routines = [
        _routine("f_net", "sql", "numeric, numeric", "numeric", "SELECT $1 - $2"),
        _routine(
            "f_mask",
            "plpythonu",
            "character varying",
            "character varying",
            "return '***' + card[-4:]",
        ),
        _routine(
            "sp_refresh_daily",
            "plpgsql",
            "date",
            "void",
            "BEGIN\n  DELETE FROM analytics.agg_daily_revenue WHERE gaming_date = $1;"
            "\n  RAISE NOTICE 'refreshed';\nEND;",
        ),
    ]
    queries = [
        {
            "query": n,
            "userid": 100,
            "starttime": f"2026-01-0{n} 02:00:00",
            "endtime": f"2026-01-0{n} 02:00:0{n}",
            "aborted": 0,
            "elapsed_ms": n * 1000,
        }
        for n in range(1, 7)
    ]
    wlm = [
        {
            "service_class": number,
            "name": name,
            "slots": slots,
            "memory_mb": memory,
            "timeout_ms": 0,
        }
        for number, name, slots, memory in (
            (6, "etl_queue", 5, 2048),
            (7, "bi_queue", 10, 1024),
            (8, "adhoc_queue", 5, 512),
        )
    ]
    return {
        "tables": tables,
        "views": views,
        "externals": externals,
        "routines": routines,
        "queries": queries,
        "wlm": wlm,
    }


# ------------------------------------------------------------------ inventory
def base_type(type_text: str) -> str:
    return type_text.split("(", 1)[0].strip().lower()


def find_dependencies(sql: str, known: set[str], own: str) -> list[str]:
    """Known ``schema.name`` objects mentioned in a view or routine body."""
    text = re.sub(r"'(?:[^']|'')*'|--[^\n]*", " ", sql).replace('"', "").lower()
    found = []
    for name in sorted(known):
        short = name.split(".", 1)[1]
        pattern = rf"(?<![\w.])(?:{re.escape(name.lower())}|{re.escape(short.lower())})"
        if name != own and re.search(pattern + r"(?![\w.])", text):
            found.append(name)
    return found


def _stage(name: str, rows: int) -> int:
    """Index into ``WAVE_LABELS`` for a table, by name prefix, then by size."""
    lowered = name.lower()
    for prefixes, stage in (
        (("dim_", "ref_", "lookup_"), 1),
        (("fact_", "bronze_", "raw_"), 2),
        (("silver_", "agg_", "stg_"), 3),
        (("gold_", "rpt_"), 4),
    ):
        if lowered.startswith(prefixes):
            return stage
    return 1 if rows < 1_000_000 else 2


def score_table(table: dict[str, Any]) -> tuple[int, list[str]]:
    columns = table["columns"]
    score, reasons = len(columns) // 10, []
    if any(c["distkey"] for c in columns):
        score += 5
        reasons.append("distkey")
    if any(c["sortkey"] < 0 for c in columns):
        score += 15
        reasons.append("interleaved sortkey")
    unsupported = [c for c in columns if base_type(c["type"]) in UNSUPPORTED_TYPES]
    if unsupported:
        score += 20 * len(unsupported)
        reasons.append("unsupported types: " + " ".join(c["name"] for c in unsupported))
    gb = table["size_mb"] / 1024
    if gb > 100:
        score += 30 if gb > 1000 else 10
        reasons.append(f"{gb:.0f} GB")
    return score, reasons


def score_view(definition: str, depends_on: list[str]) -> tuple[int, list[str]]:
    score = 5 + 3 * len(depends_on) + len(definition) // 500
    reasons = []
    if "no schema binding" in definition.lower():
        score += 15
        reasons.append("late-binding view")
    return score, reasons


def score_routine(routine: dict[str, Any]) -> tuple[int, list[str]]:
    language = routine["language"].lower()
    base = {"sql": 10, "plpgsql": 25}.get(language, 40)
    lines = len((routine["body"] or "").splitlines())
    return base + lines // 10, [f"{language} routine"]


def build_inventory(catalog: dict[str, Any]) -> list[dict[str, Any]]:
    known = {
        f"{o['schema']}.{o['name']}"
        for kind in ("tables", "views", "externals")
        for o in catalog[kind]
    }
    rows: list[dict[str, Any]] = []

    def add(obj, kind, stage, scored, depends=(), language="", size=0, count=0):
        score, reasons = scored
        band = scoring.band_for_score(score)
        rows.append(
            {
                "object": obj,
                "type": kind,
                "language": language,
                "size_mb": size,
                "rows": count,
                "depends_on": ";".join(depends),
                "stage": stage,
                "score": score,
                "band": band,
                "effort_days": scoring.effort_days(band),
                "reasons": "; ".join(reasons),
            }
        )

    for t in catalog["tables"]:
        add(
            f"{t['schema']}.{t['name']}",
            "table",
            _stage(t["name"], t["rows"]),
            score_table(t),
            size=t["size_mb"],
            count=t["rows"],
        )
    for e in catalog["externals"]:
        add(f"{e['schema']}.{e['name']}", "external table", 0, (1, []))
    for v in catalog["views"]:
        name = f"{v['schema']}.{v['name']}"
        depends = find_dependencies(v["definition"], known, name)
        kind = "materialized view" if v["materialized"] else "view"
        add(name, kind, 4, score_view(v["definition"], depends), depends)
    seen: dict[str, int] = {}
    for r in catalog["routines"]:
        name = f"{r['schema']}.{r['name']}"
        seen[name] = seen.get(name, 0) + 1
        if seen[name] > 1:  # overloaded
            name = f"{name}#{seen[name]}"
        language = r["language"].lower()
        kind = "procedure" if language == "plpgsql" else "function"
        depends = find_dependencies(r["body"] or "", known, name)
        add(name, kind, 3, score_routine(r), depends, language)
    return rows


def physical_design_rows(catalog: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for table in catalog["tables"]:
        columns = table["columns"]
        keyed = sorted(
            (c for c in columns if c["sortkey"]), key=lambda c: abs(c["sortkey"])
        )
        rows.append(
            {
                "table": f"{table['schema']}.{table['name']}",
                "diststyle": table["diststyle"],
                "distkey": " ".join(c["name"] for c in columns if c["distkey"]),
                "sortkey": " ".join(c["name"] for c in keyed),
                "interleaved": any(c["sortkey"] < 0 for c in columns),
                "encodings": " ".join(
                    f"{c['name']}={c['encoding']}"
                    for c in columns
                    if c["encoding"] not in ("", "none")
                ),
            }
        )
    return rows


def unsupported_features(catalog: dict[str, Any]) -> list[str]:
    lines = ["# Redshift features without a direct Fabric equivalent", ""]
    for table in catalog["tables"]:
        name = f"{table['schema']}.{table['name']}"
        for column in table["columns"]:
            kind = base_type(column["type"])
            if kind in UNSUPPORTED_TYPES:
                lines.append(
                    f"- `{name}.{column['name']}` is {kind}: {UNSUPPORTED_TYPES[kind]}"
                )
        if any(c["sortkey"] < 0 for c in table["columns"]):
            lines.append(f"- `{name}` has an interleaved sortkey: removed")
    for view in catalog["views"]:
        if view["materialized"]:
            lines.append(
                f"- `{view['schema']}.{view['name']}` is a materialized view: "
                "recreate it as a materialized lake view"
            )
    for routine in catalog["routines"]:
        if routine["language"].lower().startswith("plpython"):
            lines.append(
                f"- `{routine['schema']}.{routine['name']}` is a Python UDF: AWS ended "
                "support after 2026-06-30; port it to a notebook"
            )
    return lines


def query_window(queries: list[dict[str, Any]]) -> str:
    """Describe the period the query history really covers."""
    stamps = sorted(str(q["starttime"]) for q in queries)
    if not stamps:
        return "no queries found"
    span = datetime.fromisoformat(stamps[-1]) - datetime.fromisoformat(stamps[0])
    days = span.total_seconds() / 86400
    return f"{len(stamps)} queries from {stamps[0]} to {stamps[-1]} ({days:.1f} days)"


def write_inventory(catalog: dict[str, Any], out: Path) -> None:
    rows = build_inventory(catalog)
    outputs.write_csv(out / "inventory.csv", rows, INVENTORY_FIELDS)
    outputs.write_csv(
        out / "distkey_sortkey_report.csv",
        physical_design_rows(catalog),
        ["table", "diststyle", "distkey", "sortkey", "interleaved", "encodings"],
    )
    outputs.write_csv(
        out / "spectrum_externals.csv",
        catalog["externals"],
        ["schema", "name", "location", "input_format", "output_format"],
    )
    scored = ["object", "type", "score", "band", "effort_days", "reasons"]
    outputs.write_csv(
        out / "complexity_scores.csv", [{k: r[k] for k in scored} for r in rows], scored
    )
    outputs.write_json(out / "wlm_queues.json", catalog["wlm"])
    outputs.write_markdown(
        out / "unsupported_features.md", unsupported_features(catalog)
    )
    outputs.write_json(out / "udfs.json", catalog["routines"])
    outputs.write_csv(
        out / "query_history.csv",
        catalog["queries"],
        ["query", "userid", "starttime", "endtime", "aborted", "elapsed_ms"],
    )
    print(f"Wrote {len(rows)} objects to {out}")
    print(f"Query history: {query_window(catalog['queries'])}")


# ------------------------------------------------------ the other three commands
def plan(rows: list[dict[str, Any]], max_days: float) -> list[waves.Wave]:
    items = [
        waves.WaveItem(
            r["object"],
            float(r["effort_days"]),
            tuple(d for d in r["depends_on"].split(";") if d),
            int(r["stage"]),
        )
        for r in rows
    ]
    return waves.plan_waves(items, max_effort_days=max_days, labels=WAVE_LABELS)


def map_queue(queue: dict[str, Any]) -> tuple[str, str, str, str]:
    """Return queue name, workload, workspace and capacity."""
    name = str(queue.get("name") or queue.get("service_class"))
    words = re.split(r"[^a-z]+", name.lower())
    if "etl" in words or "load" in words:
        return name, "Nightly ETL", "ws-fabric-etl", "F64 (dedicated)"
    if "bi" in words or "report" in words:
        return name, "Power BI / QuickSight", "ws-fabric-bi", "Shared F64"
    if "adhoc" in words or "analyst" in words:
        return name, "Analyst ad-hoc", "ws-fabric-analyst", "Shared F64 with throttle"
    return name, "Review", "ws-fabric-shared", "Shared F64 (review)"


def recommend_sku(
    node_type: str, node_count: int, scaling_hours: float
) -> tuple[str, list[str]]:
    table = SIZING_TABLES.get(node_type)
    if table is None:
        raise cli.CliError(
            f"No sizing row for {node_type}. Known types: {', '.join(SIZING_TABLES)}"
        )
    if node_count < 1 or scaling_hours < 0:
        raise cli.CliError(
            "Node count must be positive and scaling hours not negative."
        )
    sku = capacity.lookup_sku(node_count, table)
    reasons = [f"{node_count} x {node_type} maps to {sku} in the README table."]
    if node_count > table[-1][0]:
        reasons.append(
            "The cluster is larger than the largest row for this node type, "
            f"so treat {sku} as a floor."
        )
    share = scaling_hours / HOURS_PER_MONTH
    if share > SCALING_SHARE_FOR_STEP_UP:
        sku = capacity.step_sku(sku, 1)
        reasons.append(
            f"Concurrency Scaling ran {share:.0%} of the month (over 30%), "
            f"so one step up to {sku}."
        )
    return sku, reasons


def _p95(values: list[float]) -> float:
    ordered = sorted(values)
    return ordered[max(0, -(-95 * len(ordered) // 100) - 1)]


def capacity_report(
    args: Any, inventory: list[dict[str, Any]], queries: list[dict[str, Any]]
) -> list[str]:
    sku, reasons = recommend_sku(
        args.node_type or "ra3.4xlarge",
        8 if args.node_count is None else args.node_count,
        args.concurrency_scaling_hours_per_month,
    )
    if inventory:
        total = sum(float(r["size_mb"] or 0) for r in inventory) / 1024
        reasons.append(f"Inventory holds {total:,.1f} GB.")
    if queries:
        slow = _p95([float(q["elapsed_ms"]) for q in queries]) / 1000
        reasons.append(f"Query history: {query_window(queries)}, p95 {slow:.1f} s.")
    lines = ["# Capacity recommendation", "", f"**Starting F-SKU:** {sku}", ""]
    return [*lines, *(f"- {r}" for r in reasons), "", capacity.SIZING_NOTE]


# ------------------------------------------------------------------------ cli
def _build_parser():
    parser = cli.build_parser("Assess a Redshift database for migration to Fabric.")
    parser.add_argument(
        "--command",
        default="inventory",
        choices=["inventory", "wave-plan", "wlm-mapping", "capacity-recommendation"],
    )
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
    parser.add_argument("--output-dir", default="./assessment-output")
    parser.add_argument("--inventory", help="inventory.csv from the inventory command.")
    parser.add_argument("--max-wave-effort-days", type=float, default=10.0)
    parser.add_argument("--wlm-config", help="wlm_queues.json.")
    parser.add_argument("--output", default="./fabric-capacity-plan.md")
    parser.add_argument("--node-type")
    parser.add_argument("--node-count", type=int)
    parser.add_argument("--concurrency-scaling-hours-per-month", type=float, default=0)
    parser.add_argument("--query-history-csv")
    return parser


def _inventory_command(args, out: Path) -> None:
    if args.mock_mode:
        catalog = mock_catalog()
    else:
        cli.require_args(args, "redshift_host", "redshift_db", "redshift_user")
        catalog = collect_catalog(
            connect(
                args.redshift_host,
                args.redshift_db,
                args.redshift_user,
                password_env=args.password_env,
                iam=args.iam,
                region=args.aws_region,
                port=args.redshift_port,
            )
        )
    write_inventory(catalog, out)


def _wave_plan_command(args, out: Path) -> None:
    cli.require_args(args, "inventory")
    rows = (
        build_inventory(mock_catalog())
        if args.mock_mode
        else outputs.read_csv(args.inventory)
    )
    waves.write_waves_md(
        out / "migration-waves.md",
        plan(rows, args.max_wave_effort_days),
        script="01_assessment.py",
    )
    print(f"Wrote {out / 'migration-waves.md'}")


def _wlm_command(args) -> None:
    cli.require_args(args, "wlm_config")
    if args.mock_mode:
        queues = mock_catalog()["wlm"]
    else:
        try:
            queues = json.loads(Path(args.wlm_config).read_text(encoding="utf-8-sig"))
        except ValueError as exc:
            raise cli.CliError(f"{args.wlm_config} is not valid JSON: {exc}") from exc
    table = outputs.markdown_table(
        ["Redshift queue", "Workload", "Fabric workspace", "Capacity"],
        [map_queue(q) for q in queues],
    )
    outputs.write_markdown(
        args.output, ["# Fabric workspace and capacity plan", "", table]
    )
    print(f"Wrote {args.output}")


def _capacity_command(args, out: Path) -> None:
    cli.require_args(args, "node_type", "node_count")
    if args.mock_mode:
        catalog = mock_catalog()
        inventory, queries = build_inventory(catalog), catalog["queries"]
    else:
        inventory = outputs.read_csv(args.inventory) if args.inventory else []
        queries = (
            outputs.read_csv(args.query_history_csv) if args.query_history_csv else []
        )
    lines = capacity_report(args, inventory, queries)
    outputs.write_markdown(out / "capacity-recommendation.md", lines)
    print("\n".join(lines))


def _run(args) -> None:
    out = Path(args.output_dir)
    if args.command == "inventory":
        _inventory_command(args, out)
    elif args.command == "wave-plan":
        _wave_plan_command(args, out)
    elif args.command == "wlm-mapping":
        _wlm_command(args)
    else:
        _capacity_command(args, out)


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
