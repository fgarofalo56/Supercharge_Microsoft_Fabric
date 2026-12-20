"""Direct Lake (on SQL) TMDL semantic model generation, refresh and DAX queries."""

from __future__ import annotations

import json
import struct
import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from . import fabric as f

if TYPE_CHECKING:
    from .manifest import UseCase

Columns = dict[str, list[tuple[str, str]]]  # table -> [(column, sql data type)]
ColumnFetcher = Callable[[], Columns]

_INTS = {"bigint", "int", "smallint", "tinyint"}
_DECS = {"decimal", "numeric", "money", "smallmoney"}
_FLOATS = {"float", "real"}
_DATES = {"date", "datetime", "datetime2", "smalldatetime", "datetimeoffset"}


def tmdl_type(sql_type: str) -> str:
    """Map an INFORMATION_SCHEMA DATA_TYPE to a TMDL dataType."""
    t = sql_type.lower()
    if t in _INTS:
        return "int64"
    if t in _DECS:
        return "decimal"
    if t in _FLOATS:
        return "double"
    if t == "bit":
        return "boolean"
    if t in _DATES:
        return "dateTime"
    return "string"


def quote(name: str) -> str:
    """TMDL object name, single-quoted when it has anything but word characters."""
    if name.replace("_", "").isalnum():
        return name
    return "'" + name.replace("'", "''") + "'"


def fetch_columns_sql(server: str, database: str, tables: list[str]) -> Columns:
    """Read column schemas from the gold lakehouse SQL endpoint.

    pyodbc is imported lazily: CI does not install it.
    """
    import pyodbc

    tok = f.token(f.RES_SQL).encode("utf-16-le")
    attrs = {1256: struct.pack("=i", len(tok)) + tok}  # SQL_COPT_SS_ACCESS_TOKEN
    cn = pyodbc.connect(
        f"Driver={{ODBC Driver 18 for SQL Server}};Server={server},1433;"
        f"Database={database};Encrypt=yes;",
        attrs_before=attrs,
        autocommit=True,
        timeout=60,
    )
    try:
        wanted = set(tables)
        out: Columns = {}
        for table, column, dtype in _query_schema(cn):
            if table in wanted:
                out.setdefault(table, []).append((column, dtype))
        return out
    finally:
        cn.close()


def sync_gold_columns(
    ws: str,
    sql_endpoint: dict[str, str],
    database: str,
    tables: list[str],
    attempts: int = 3,
    wait: int = 30,
) -> Columns:
    """Sync the SQL endpoint and read the gold columns, again if a table is missing.

    A sync can miss a table the notebook has just written (#259). A table with no
    columns, or whose sync reports Failure, costs another try; NotRun does not.
    After the last try the columns found so far are returned and ``build_tmdl``
    raises for any table that still has none.
    """
    for attempt in range(1, attempts + 1):
        status = f.refresh_sql_metadata(ws, sql_endpoint["id"])
        columns = fetch_columns_sql(sql_endpoint["connectionString"], database, tables)
        late = [t for t in tables if not columns.get(t) or status.get(t) == "Failure"]
        if not late:
            break
        if attempt < attempts:
            print(
                f"  SQL endpoint sync {attempt}/{attempts}: not ready {late}, "
                f"trying again in {wait} s"
            )
            time.sleep(wait)
        else:
            print(f"  warning: after {attempts} SQL endpoint syncs, not ready: {late}")
    return columns


def _query_schema(cn: Any, attempts: int = 4) -> list[Any]:
    """Read the dbo column list, retrying when the endpoint's own sync deadlocks us."""
    for attempt in range(1, attempts + 1):
        try:
            cur = cn.cursor()
            cur.execute(
                "SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE "
                "FROM INFORMATION_SCHEMA.COLUMNS "
                "WHERE TABLE_SCHEMA = 'dbo' ORDER BY TABLE_NAME, ORDINAL_POSITION"
            )
            return list(cur.fetchall())
        except Exception as exc:
            # 40001: this session was the deadlock victim; SQL Server says to rerun it.
            if attempt == attempts or exc.args[:1] != ("40001",):
                raise
            time.sleep(10 * attempt)
    raise AssertionError("unreachable")


def count_rows_sql(server: str, database: str, tables: list[str]) -> dict[str, int]:
    """COUNT(*) per gold table through the SQL endpoint (pyodbc imported lazily)."""
    import pyodbc

    tok = f.token(f.RES_SQL).encode("utf-16-le")
    attrs = {1256: struct.pack("=i", len(tok)) + tok}
    cn = pyodbc.connect(
        f"Driver={{ODBC Driver 18 for SQL Server}};Server={server},1433;"
        f"Database={database};Encrypt=yes;",
        attrs_before=attrs,
        timeout=60,
    )
    try:
        out: dict[str, int] = {}
        for t in tables:
            row = cn.cursor().execute(f"SELECT COUNT_BIG(*) FROM dbo.[{t}]").fetchone()
            out[t] = int(row[0]) if row else 0
        return out
    finally:
        cn.close()


def _is_state_column(name: str) -> bool:
    """State columns get a geography category so map visuals geocode them."""
    n = name.lower()
    return n in ("state", "primary_state", "state_code", "state_name") or n.endswith(
        "_state"
    )


def _table_tmdl(uc: UseCase, table: str, columns: list[tuple[str, str]]) -> str:
    lines = [f"table {quote(table)}", ""]
    for m in uc.measures:
        if m.table == table:
            lines.append(f"\tmeasure {quote(m.name)} = {m.expression}")
            if m.format:  # text measures (e.g. a selected id) carry no format string
                lines.append(f"\t\tformatString: {m.format}")
            lines.append("")
    for col, dtype in columns:
        lines += [
            f"\tcolumn {quote(col)}",
            f"\t\tdataType: {tmdl_type(dtype)}",
        ]
        if _is_state_column(col):
            lines.append("\t\tdataCategory: StateOrProvince")
        lines += [
            "\t\tsummarizeBy: none",
            f"\t\tsourceColumn: {col}",
            "",
        ]
    lines += [
        f"\tpartition {quote(table)} = entity",
        "\t\tmode: directLake",
        "\t\tsource",
        f"\t\t\tentityName: {table}",
        "\t\t\tschemaName: dbo",
        "\t\t\texpressionSource: DatabaseQuery",
        "",
    ]
    return "\n".join(lines)


SECURITY_ROLE = "GovernedViewers"


def security_role_tmdl(uc: UseCase) -> str | None:
    """Object-level security role for the restricted model tables and columns.

    Driven by the manifest ``governance:`` block (``restricted_tables``,
    ``restricted_columns`` and role ``hidden_columns``), limited to tables the
    model contains. ``None`` when nothing is restricted, so the model is unchanged.
    OLS applies to workspace Viewers only; Admin, Member and Contributor bypass it.
    """
    # va_platform passes a duck-typed use case without a governance attribute.
    gov = getattr(uc, "governance", None)
    if gov is None:
        return None
    hidden_tables = {t for t in gov.restricted_tables if t in uc.gold_tables}
    hidden_cols: dict[str, set[str]] = {}
    maps = [gov.restricted_columns, *[r.hidden_columns for r in gov.roles]]
    for cmap in maps:
        for table, cols in cmap.items():
            if table in uc.gold_tables:
                hidden_cols.setdefault(table, set()).update(cols)
    if not hidden_tables and not hidden_cols:
        return None
    lines = [f"role {SECURITY_ROLE}", "\tmodelPermission: read", ""]
    for table in uc.gold_tables:
        if table in hidden_tables:
            lines += [
                f"\ttablePermission {quote(table)}",
                "\t\tmetadataPermission: none",
                "",
            ]
        elif table in hidden_cols:
            lines.append(f"\ttablePermission {quote(table)}")
            for col in sorted(hidden_cols[table]):
                lines += [
                    f"\t\tcolumnPermission {quote(col)}",
                    "\t\t\tmetadataPermission: none",
                ]
            lines.append("")
    return "\n".join(lines)


def build_tmdl(
    uc: UseCase,
    sql_endpoint: dict[str, str],
    columns: Columns,
    allow_missing_columns: bool = False,
) -> dict[str, str]:
    """Return ``{definition path: text}`` for the whole model.

    ``allow_missing_columns`` is for offline previews only: a table with no known
    columns is emitted without any, instead of raising.
    """
    missing = [t for t in uc.gold_tables if not columns.get(t)]
    if missing and not allow_missing_columns:
        raise ValueError(f"no columns for gold tables (not built yet?): {missing}")
    conn, sid = sql_endpoint["connectionString"], sql_endpoint["id"]
    refs = "\n".join(f"ref table {quote(t)}" for t in uc.gold_tables)
    files: dict[str, str] = {
        "definition.pbism": json.dumps({"version": "4.0", "settings": {}}),
        "definition/database.tmdl": "database\n\tcompatibilityLevel: 1604\n",
        "definition/model.tmdl": (
            "model Model\n\tculture: en-US\n"
            "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
            "\tsourceQueryCulture: en-US\n\tdataAccessOptions\n"
            "\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n" + refs + "\n"
        ),
        "definition/expressions.tmdl": (
            "expression DatabaseQuery =\n\t\tlet\n"
            f'\t\t    database = Sql.Database("{conn}", "{sid}")\n'
            "\t\tin\n\t\t    database\n"
            "\tannotation PBI_IncludeFutureArtifacts = False\n"
        ),
    }
    for table in uc.gold_tables:
        files[f"definition/tables/{table}.tmdl"] = _table_tmdl(
            uc, table, columns.get(table, [])
        )
    role = security_role_tmdl(uc)
    if role is not None:
        files[f"definition/roles/{SECURITY_ROLE}.tmdl"] = role
        files["definition/model.tmdl"] += f"ref role {SECURITY_ROLE}\n"
    if uc.relationships:
        rel_lines = []
        for r in uc.relationships:
            rel_lines += [
                f"relationship {r.from_table}_{r.from_column}_{r.to_table}",
                f"\tfromColumn: {quote(r.from_table)}.{quote(r.from_column)}",
                f"\ttoColumn: {quote(r.to_table)}.{quote(r.to_column)}",
                "",
            ]
        files["definition/relationships.tmdl"] = "\n".join(rel_lines)
    return files


def model_definition(files: dict[str, str]) -> dict[str, Any]:
    return {"parts": [f.part(path, text) for path, text in files.items()]}


def deploy_model(
    ws: str, uc: UseCase, sql_endpoint: dict[str, str], fetcher: ColumnFetcher
) -> str:
    files = build_tmdl(uc, sql_endpoint, fetcher())
    return f.ensure_item(
        ws,
        model_name(uc),
        "SemanticModel",
        model_definition(files),
        f"Direct Lake model for {uc.title}",
    )


def model_name(uc: UseCase) -> str:
    return f"{uc.id}_model"


def refresh_model(ws: str, model_id: str, timeout_s: int = 900) -> str:
    """Full refresh (framing) and poll; returns the final status string."""
    status, res = f.pbi(
        "POST", f"groups/{ws}/datasets/{model_id}/refreshes", {"type": "full"}
    )
    if status not in (200, 202):
        return f"SubmitFailed({status}: {res})"
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        time.sleep(10)
        _, hist = f.pbi("GET", f"groups/{ws}/datasets/{model_id}/refreshes?$top=1")
        values = hist.get("value", []) if isinstance(hist, dict) else []
        if values and values[0].get("status") != "Unknown":
            return str(values[0]["status"])
    return "Timeout"


def execute_dax(ws: str, model_id: str, query: str) -> list[dict[str, Any]]:
    """Run a DAX query via executeQueries; returns the rows of the first table."""
    status, res = f.pbi(
        "POST",
        f"groups/{ws}/datasets/{model_id}/executeQueries",
        {"queries": [{"query": query}], "serializerSettings": {"includeNulls": True}},
    )
    if status != 200:
        raise RuntimeError(f"DAX failed: {status} {res}")
    return list(res["results"][0]["tables"][0]["rows"])


SP_DAX_SKIP = (
    "skipped: executeQueries does not support service principals on "
    "SSO-enabled (Direct Lake) models"
)


def smoke_dax(ws: str, model_id: str, query: str) -> str:
    """Run the DAX smoke query and describe the outcome in one line.

    Power BI documents that service principals cannot call executeQueries on
    semantic models with SSO enabled, which Direct Lake models are by default.
    So under an app-only token a 401 is a known limit, not a failed deploy: it is
    reported as skipped and the steps after it (report, data agent) still run.
    Any other failure, or any failure as a user, still raises.
    """
    try:
        return f"rows: {len(execute_dax(ws, model_id, query))}"
    except RuntimeError as err:
        from .hub import is_service_principal

        if str(err).startswith("DAX failed: 401") and is_service_principal(
            f.token(f.RES_PBI)
        ):
            return SP_DAX_SKIP
        raise
