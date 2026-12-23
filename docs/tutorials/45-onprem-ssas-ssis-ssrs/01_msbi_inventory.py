"""Inventory SSAS, SSIS and SSRS and plan migration waves (Tutorial 45, Steps 1-2).

SSAS is read through ADOMD.NET (pyadomd) and SSIS through ``SSISDB.catalog``
views (pyodbc), both with the signed-in Windows account. SSRS is read through its
REST API v2.0 (SQL Server 2017 and later) with NTLM. Scores come from object
counts and are a starting point for planning.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    import argparse
    from collections.abc import Callable

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, fabric, outputs, scoring, waves

#: The fixed wave order. A wave item's stage is an index into this.
WAVE_LABELS = (
    "Source Data",
    "ETL",
    "Semantic (Tabular)",
    "Semantic (Multidimensional)",
    "Reports",
    "Coexistence",
    "Cutover",
)
SSAS_FIELDS = ["database", "mode", "model", "object_type", "name", "last_processed"]
MDX_FIELDS = ["database", "name", "kind", "expression"]
SSIS_FIELDS = [
    "folder",
    "project",
    "package",
    "parameters",
    "environments",
    "last_execution",
    "source_databases",
]
SSRS_FIELDS = [
    "kind",
    "path",
    "name",
    "last_rendered",
    "data_source_type",
    "data_source_database",
    "detail",
]
SCORE_FIELDS = ["artifact", "type", "score", "complexity", "effort_days"]
_SERVER = re.compile(r"^[A-Za-z0-9._-]+(\\[A-Za-z0-9_$]+)?([,:]\d+)?$")
_DATABASE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_ .-]*$")
_CATALOG_IN_STRING = re.compile(
    r"(?:initial catalog|database)\s*=\s*\"?([^;\"]+)", re.IGNORECASE
)
# An expression made only of these translates without judgement.
_SAFE_DAX = re.compile(
    # One way to match each character, so a long failure cannot backtrack badly.
    # A dot is allowed only inside a number, never between two bracketed names.
    r"(?:\[[^\[\]]+\]|IF(?=\()|[\d\s+\-*/(),<>=]|(?<=\d)\.(?=\d))+"
)


def _sibling(filename: str, name: str) -> Any:
    """Load another script in this folder (its name starts with a digit)."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, Path(__file__).with_name(filename)
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


ssrs = _sibling("04_export_ssrs_subscriptions.py", "tutorial45_ssrs")
ssis = _sibling("03_ssis_to_pipeline.py", "tutorial45_ssis")


def translate_mdx(expression: str) -> str | None:
    """DAX for measure references, arithmetic and IIF. ``None`` means do it by hand."""
    text = re.sub(
        r"\[Measures\]\.(\[[^\[\]]+\])", r"\1", expression.strip(), flags=re.I
    )
    text = re.sub(r"\bIIF\s*\(", "IF(", text, flags=re.I)
    return text if _SAFE_DAX.fullmatch(text) else None


def _connection_database(connection: str | None) -> str:
    """Only the database name leaves a connection string (it may hold a password)."""
    match = _CATALOG_IN_STRING.search(connection or "")
    return match.group(1).strip() if match else ""


def check_server(name: str, option: str) -> str:
    server = re.sub(r"^tcp:(//)?", "", name or "", flags=re.I)
    if not _SERVER.match(server):
        raise cli.CliError(f"{option} is not a server name: {name}")
    return server


def read_ssas(
    query: Callable[[str | None, str], list[dict]],
) -> tuple[list[dict], list[dict]]:
    """``query(database, dmv_sql)`` returns rows. Gives (inventory rows, MDX list)."""
    rows: list[dict] = []
    mdx: list[dict] = []

    def add(database, mode, model, kind, name, processed=None):
        values = (database, mode, model, kind, name, str(processed or ""))
        rows.append(dict(zip(SSAS_FIELDS, values, strict=True)))

    def select(database: str, view: str) -> list[dict]:
        return query(database, f"SELECT * FROM $SYSTEM.{view}")

    catalogs = query(None, "SELECT [CATALOG_NAME] FROM $SYSTEM.DBSCHEMA_CATALOGS")
    for database in (c["CATALOG_NAME"] for c in catalogs):
        try:  # TMSCHEMA views exist only for Tabular databases
            tables = select(database, "TMSCHEMA_TABLES")
        except cli.CliError:
            tables = None
        if tables is not None:
            tabular = (database, "Tabular", "Model")
            names = {t["ID"]: t["Name"] for t in tables}
            add(*tabular, "model", "Model")
            for table in tables:
                add(*tabular, "measure group", table["Name"])
            for part in select(database, "TMSCHEMA_PARTITIONS"):
                label = f"{names.get(part.get('TableID'), '')}/{part['Name']}"
                add(*tabular, "partition", label, part.get("RefreshedTime"))
            for measure in select(database, "TMSCHEMA_MEASURES"):
                add(*tabular, "measure", measure["Name"])
            for role in select(database, "TMSCHEMA_ROLES"):
                add(*tabular, "role", role["Name"])
            for source in select(database, "TMSCHEMA_DATA_SOURCES"):
                found = _connection_database(source.get("ConnectionString"))
                if found:
                    add(*tabular, "data source", found)
            continue
        mode = "Multidimensional"
        for cube in select(database, "MDSCHEMA_CUBES"):
            if str(cube.get("CUBE_SOURCE", 1)) == "1":
                name = cube["CUBE_NAME"]
                processed = cube.get("LAST_DATA_UPDATE")
                add(database, mode, name, "model", name, processed)
        for group in select(database, "MDSCHEMA_MEASUREGROUPS"):
            add(
                database,
                mode,
                group["CUBE_NAME"],
                "measure group",
                group["MEASUREGROUP_NAME"],
            )
        for view, column, kind in (
            ("MDSCHEMA_MEASURES", "MEASURE_NAME", "measure"),
            ("MDSCHEMA_SETS", "SET_NAME", "named set"),
        ):
            for item in select(database, view):
                name, expression = item[column], item.get("EXPRESSION")
                add(database, mode, item["CUBE_NAME"], kind, name)
                if expression:
                    values = (database, name, kind, str(expression))
                    mdx.append(dict(zip(MDX_FIELDS, values, strict=True)))
    return rows, mdx


def read_ssis(cursor: Any) -> list[dict]:
    """Read ``SSISDB.catalog`` views through a DB-API cursor."""

    def fetch(sql: str) -> list:
        cursor.execute(sql)
        return cursor.fetchall()

    packages = fetch(
        "SELECT f.name, p.name, p.project_id, k.name FROM catalog.packages k "
        "JOIN catalog.projects p ON p.project_id = k.project_id "
        "JOIN catalog.folders f ON f.folder_id = p.folder_id"
    )
    parameters = fetch(
        "SELECT project_id, object_type, object_name, parameter_name, "
        "CASE WHEN sensitive = 0 THEN CAST(design_default_value AS nvarchar(4000)) "
        "END FROM catalog.object_parameters"
    )
    environments = fetch(
        "SELECT project_id, environment_name FROM catalog.environment_references"
    )
    executions = {
        (folder, project, package): started
        for folder, project, package, started in fetch(
            "SELECT folder_name, project_name, package_name, MAX(start_time) "
            "FROM catalog.executions GROUP BY folder_name, project_name, package_name"
        )
    }
    rows = []
    for folder, project, project_id, package in packages:
        # object_type 20 is a project parameter, 30 a package parameter
        mine = [
            p
            for p in parameters
            if p[0] == project_id and (p[1] == 20 or p[2] == package)
        ]
        databases = sorted(
            {str(p[4]) for p in mine if p[3].endswith(".InitialCatalog") and p[4]}
        )
        values = (
            folder,
            project,
            package,
            len(mine),
            "; ".join(sorted(e[1] for e in environments if e[0] == project_id)),
            str(executions.get((folder, project, package)) or ""),
            "; ".join(databases),
        )
        rows.append(dict(zip(SSIS_FIELDS, values, strict=True)))
    return rows


def read_ssrs(client: Any) -> list[dict]:
    """Reports, shared datasets and subscriptions from the REST API."""
    rows: list[dict] = []

    def add(kind, path, name, source_type="", database="", detail=""):
        # The REST API has no last-render time, so that column stays empty.
        values = (kind, path, name, "", source_type, database, detail)
        rows.append(dict(zip(SSRS_FIELDS, values, strict=True)))

    for report in client.get_all("Reports"):
        report_id = fabric.require_guid(report.get("Id", ""), "SSRS report ID")
        sources = client.get_all(f"Reports({report_id})/DataSources")
        definition = client.get_bytes(f"Reports({report_id})/Content/$value")
        root = ssis.parse_xml(definition, report["Path"])
        tags = {element.tag.rsplit("}", 1)[-1] for element in root.iter()}
        notes = [
            label
            for tag, label in (
                ("CodeModules", "custom assembly"),
                ("CustomReportItem", "custom report item"),
                ("Subreport", "subreport"),
            )
            if tag in tags
        ]
        if any(s.get("IsReference") for s in sources):
            notes.append("shared data source")
        types = {s.get("DataSourceType") or "" for s in sources}
        databases = {_connection_database(s.get("ConnectionString")) for s in sources}
        add(
            "report",
            report["Path"],
            report["Name"],
            "; ".join(sorted(types - {""})),
            "; ".join(sorted(databases - {""})),
            "; ".join(notes),
        )
    for dataset in client.get_all("DataSets"):
        add("dataset", dataset["Path"], dataset["Name"])
    manifest = ssrs.build_manifest(client.get_all("Subscriptions"))
    for sub in manifest["subscriptions"]:
        detail = "data-driven" if sub["data_driven"] else sub["schedule"]
        add("subscription", sub["report"], sub["description"], detail=detail)
    return rows


def mock_inventory() -> dict[str, list[dict]]:
    tabular = ("SalesTabular", "Tabular", "Model")
    cube = ("FinanceCube", "Multidimensional", "Finance")
    ssas_rows = [
        (*tabular, "model", "Model", "2026-12-01"),
        (*tabular, "measure group", "FactSales", ""),
        (*tabular, "partition", "FactSales/2026", "2026-12-01"),
        (*tabular, "measure", "Sales", ""),
        (*tabular, "role", "SalesRegionRLS", ""),
        (*tabular, "data source", "Sales", ""),
        (*cube, "model", "Finance", "2026-12-01"),
        (*cube, "measure group", "GL", ""),
        (*cube, "measure", "Margin", ""),
        (*cube, "named set", "Top10", ""),
    ]
    mdx = [
        ("FinanceCube", "Margin", "measure", "[Measures].[Sales] - [Measures].[Cost]"),
        ("FinanceCube", "Top10", "named set", "TOPCOUNT([Customer].[Name], 10)"),
    ]
    ssis_rows = [
        ("ETL", "Sales", "LoadSales.dtsx", 4, "Prod", "2026-12-20", "Sales"),
        ("ETL", "Finance", "LoadGL.dtsx", 7, "Prod", "2026-12-21", "Finance"),
    ]
    pnl, regional = "/Finance/Monthly PnL", "/Sales/Regional Summary"
    ssrs_rows = [
        ("report", pnl, "Monthly PnL", "2026-12-01", "OLEDB-MD", "FinanceCube", ""),
        ("report", regional, "Regional", "2026-12-18", "SQL", "Sales", "subreport"),
        ("report", "/Archive/Old Stock", "Old Stock", "2025-01-10", "SQL", "Sales", ""),
        ("dataset", "/Datasets/Regions", "Regions", "", "", "", ""),
        ("subscription", regional, "Per manager", "", "", "", "data-driven"),
    ]
    return {
        "ssas": [dict(zip(SSAS_FIELDS, r, strict=True)) for r in ssas_rows],
        "mdx": [dict(zip(MDX_FIELDS, r, strict=True)) for r in mdx],
        "ssis": [dict(zip(SSIS_FIELDS, r, strict=True)) for r in ssis_rows],
        "ssrs": [dict(zip(SSRS_FIELDS, r, strict=True)) for r in ssrs_rows],
    }


def _split(text: str) -> list[str]:
    return [part.strip() for part in text.split(";") if part.strip()]


def build_artifacts(data: dict[str, list[dict]]) -> dict[str, dict]:
    """Score each artifact and record what it depends on."""
    artifacts: dict[str, dict] = {}

    def add(item_id, kind, stage, score, depends_on=()):
        band = scoring.band_for_score(score)
        artifacts[item_id] = {
            "type": kind,
            "stage": stage,
            "score": score,
            "complexity": band,
            "effort_days": scoring.effort_days(band),
            "depends_on": sorted(set(depends_on)),
        }

    def source(name: str) -> str:
        item_id = f"sql:{name}"
        if item_id not in artifacts:
            add(item_id, "SQL database", 0, 5)
        return item_id

    databases: dict[str, list[dict]] = {}
    for row in data["ssas"]:
        databases.setdefault(row["database"], []).append(row)
    for name, rows in databases.items():
        kinds = [r["object_type"] for r in rows]
        sources = [source(r["name"]) for r in rows if r["object_type"] == "data source"]
        if rows[0]["mode"] == "Tabular":
            score = 5 + kinds.count("measure") + 2 * kinds.count("role")
            add(f"ssas:{name}", "SSAS Tabular", 2, score, sources)
        else:
            manual = sum(
                translate_mdx(m["expression"]) is None
                for m in data["mdx"]
                if m["database"] == name
            )
            score = 35 + 2 * kinds.count("measure group") + 5 * manual
            add(f"ssas:{name}", "SSAS Multidimensional", 3, score, sources)
    for row in data["ssis"]:
        sources = [source(d) for d in _split(row["source_databases"])]
        score = 12 + int(row["parameters"]) + 5 * len(sources)
        item_id = f"ssis:{row['folder']}/{row['project']}/{row['package']}"
        add(item_id, "SSIS package", 1, score, sources)
    data_driven = {
        r["path"]
        for r in data["ssrs"]
        if r["kind"] == "subscription" and r["detail"] == "data-driven"
    }
    for row in data["ssrs"]:
        if row["kind"] != "report":
            continue
        cube = "OLEDB-MD" in row["data_source_type"]
        depends = [
            f"ssas:{d}" if cube else source(d)
            for d in _split(row["data_source_database"])
        ]
        score = 8 + (15 if cube else 0) + (25 if row["path"] in data_driven else 0)
        add(f"ssrs:{row['path']}", "SSRS report", 4, score, depends)
    return artifacts


def couplings(artifacts: dict[str, dict]) -> list[tuple[str, str]]:
    """Reports that query an SSAS database directly."""
    return [
        (item_id, dependency)
        for item_id, artifact in sorted(artifacts.items())
        if artifact["type"] == "SSRS report"
        for dependency in artifact["depends_on"]
        if dependency.startswith("ssas:")
    ]


def plan(artifacts: dict[str, dict], max_days: float) -> list[waves.Wave]:
    items = [
        waves.WaveItem(
            item_id,
            float(a["effort_days"]),
            depends_on=tuple(a["depends_on"]),
            stage=int(a["stage"]),
        )
        for item_id, a in artifacts.items()
    ]
    planned = waves.plan_waves(items, max_effort_days=max_days, labels=WAVE_LABELS)
    for report, cube in couplings(artifacts):
        for wave in planned:
            if report in wave.items:
                wave.notes.append(
                    f"`{report}` queries `{cube}`: migrate the cube first"
                )
    return planned


def mdx_report(mdx: list[dict]) -> list[str]:
    translated = [(m, translate_mdx(m["expression"])) for m in mdx]
    done = sum(dax is not None for _, dax in translated)
    lines = [
        "# MDX to DAX translation report",
        "",
        f"{len(mdx)} expressions: {done} translated, {len(mdx) - done} to do by hand.",
        "Test every translation against the cube. Scope assignments and cell",
        "calculations are not read, so check the cube script.",
    ]
    for item, dax in translated:
        lines += ["", f"## {item['database']}: {item['name']} ({item['kind']})", ""]
        lines += ["```mdx", item["expression"], "```", ""]
        lines += ["```dax", dax, "```"] if dax else ["**Manual review.**"]
    return lines


def unsupported_features(data: dict[str, list[dict]]) -> list[str]:
    found = []
    for row in data["ssas"]:
        if row["mode"] == "Multidimensional" and row["object_type"] == "model":
            found.append(
                f"{row['database']}: multidimensional cube. Check cell security, "
                "writeback, custom rollups and actions by hand."
            )
        if row["object_type"] == "named set":
            found.append(f"{row['database']}: named set {row['name']}")
    for row in data["ssrs"]:
        if row["detail"] == "data-driven":
            found.append(f"{row['path']}: data-driven subscription ({row['name']})")
        elif row["kind"] == "report" and "custom" in row["detail"]:
            found.append(f"{row['path']}: {row['detail']}, check it renders in Fabric")
    return ["# Features to check before migrating", ""] + [f"- {f}" for f in found]


def write_inventory(output_dir: Path, data: dict[str, list[dict]]) -> dict[str, dict]:
    """Write the seven inventory files."""
    artifacts = build_artifacts(data)
    ordered = sorted(artifacts.items())
    outputs.write_csv(output_dir / "ssas_inventory.csv", data["ssas"], SSAS_FIELDS)
    outputs.write_csv(output_dir / "ssis_inventory.csv", data["ssis"], SSIS_FIELDS)
    outputs.write_csv(output_dir / "ssrs_inventory.csv", data["ssrs"], SSRS_FIELDS)
    outputs.write_markdown(
        output_dir / "mdx_dax_translation_report.md", mdx_report(data["mdx"])
    )
    outputs.write_csv(
        output_dir / "complexity_scores.csv",
        [
            {"artifact": item_id, **{k: a[k] for k in SCORE_FIELDS[1:]}}
            for item_id, a in ordered
        ],
        SCORE_FIELDS,
    )
    outputs.write_json(
        output_dir / "dependency_graph.json",
        {
            item_id: {"stage": a["stage"], "depends_on": a["depends_on"]}
            for item_id, a in ordered
        },
    )
    outputs.write_markdown(
        output_dir / "unsupported_features.md", unsupported_features(data)
    )
    return artifacts


def load_artifacts(folder: str) -> dict[str, dict]:
    """Rebuild the wave-plan input from an inventory folder."""
    root = Path(folder)
    try:
        graph = json.loads((root / "dependency_graph.json").read_text("utf-8"))
        scores = outputs.read_csv(root / "complexity_scores.csv")
        return {
            row["artifact"]: {
                **graph[row["artifact"]],
                "type": row["type"],
                "effort_days": float(row["effort_days"]),
            }
            for row in scores
        }
    except (KeyError, ValueError, TypeError) as exc:
        raise cli.CliError(
            f"Inventory files in {folder} are not usable: {exc}"
        ) from exc


def _adomd_query(server: str) -> Callable[[str | None, str], list[dict]]:
    """A ``query(database, sql)`` function over pyadomd."""
    pyadomd = cli.require_module("pyadomd", "pyadomd")

    def query(database: str | None, sql: str) -> list[dict]:
        connection = f"Provider=MSOLAP;Data Source={server};"
        if database:
            quoted = database.replace('"', '""')
            connection += f'Catalog="{quoted}";'
        try:
            with pyadomd.Pyadomd(connection) as conn, conn.cursor().execute(sql) as cur:
                names = [column.name for column in cur.description]
                return [dict(zip(names, row, strict=True)) for row in cur.fetchall()]
        except Exception as exc:  # ADOMD raises .NET exception types
            raise cli.CliError(f"SSAS query failed: {exc}") from exc

    return query


def _live_ssis(server: str, catalog: str) -> list[dict]:
    pyodbc = cli.require_module("pyodbc", "pyodbc")
    try:
        connection = pyodbc.connect(
            "Driver={ODBC Driver 18 for SQL Server};"
            f"Server={server};Database={{{catalog}}};"
            "Trusted_Connection=yes;Encrypt=yes"
        )
        try:
            return read_ssis(connection.cursor())
        finally:
            connection.close()
    except Exception as exc:
        raise cli.CliError(f"Could not read SSISDB on {server}: {exc}") from exc


def _live_inventory(args: argparse.Namespace) -> dict[str, list[dict]]:
    ssas_server = check_server(args.ssas_server, "--ssas-server")
    ssis_server = check_server(args.ssis_server, "--ssis-server")
    if not _DATABASE.match(args.ssis_catalog):
        raise cli.CliError("--ssis-catalog is not a database name.")
    url = ssrs.portal_url(args.ssrs_url)
    session = ssrs.ntlm_session(args.ssrs_user, args.ssrs_password_env)
    ssas_rows, mdx = read_ssas(_adomd_query(ssas_server))
    return {
        "ssas": ssas_rows,
        "mdx": mdx,
        "ssis": _live_ssis(ssis_server, args.ssis_catalog),
        "ssrs": read_ssrs(ssrs.SsrsClient(url, session)),
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = cli.build_parser("Inventory SSAS, SSIS and SSRS and plan waves.")
    parser.add_argument(
        "--command", choices=["inventory", "wave-plan"], default="inventory"
    )
    parser.add_argument("--ssas-server")
    parser.add_argument("--ssis-server")
    parser.add_argument("--ssis-catalog", default="SSISDB")
    parser.add_argument("--ssrs-url", help="Web portal URL, http://server/reports")
    parser.add_argument("--ssrs-user", help="DOMAIN\\user")
    parser.add_argument(
        "--ssrs-password-env",
        default="SSRS_PASSWORD",
        help="Name of the environment variable holding the password.",
    )
    parser.add_argument("--output-dir", default="./assessment-output")
    parser.add_argument("--inventory", help="Folder written by the inventory command")
    parser.add_argument("--max-wave-effort-days", type=float, default=15)
    return parser


def _run(args: argparse.Namespace) -> int:
    output_dir = Path(args.output_dir)
    if args.command == "wave-plan":
        cli.require_args(args, "inventory")
        if args.mock_mode:
            artifacts = build_artifacts(mock_inventory())
        else:
            artifacts = load_artifacts(args.inventory)
        planned = plan(artifacts, args.max_wave_effort_days)
        path = waves.write_waves_md(
            output_dir / "migration-waves.md", planned, script="01_msbi_inventory.py"
        )
        print(f"{len(planned)} waves written to {path}")
        return cli.EXIT_OK
    cli.require_args(args, "ssas_server", "ssis_server", "ssrs_url", "ssrs_user")
    data = mock_inventory() if args.mock_mode else _live_inventory(args)
    artifacts = write_inventory(output_dir, data)
    print(f"{len(artifacts)} artifacts inventoried in {output_dir}")
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
