#!/usr/bin/env python3
"""Deploy the "Act from the report" translytical task flow for the VA showcase.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Builds, in workspace ``VA - Benefits``: a Fabric SQL database
(``sqldb_va_claims_ops``) seeded with a synthetic claims worklist, a user data
functions item (``udf_va_claims_actions``) wired to it, a Direct Lake semantic
model (``va-claims-supervisor_model``) and a report (``va-claims-supervisor_report``).

Default is a DRY RUN that prints every REST call and makes no network call. Pass
``--apply`` to execute. Auth is the operator's ``az login``. Steps whose API
shape is not documented (the data function button, publishing) print the
portal steps instead.

Run::

    python -m scripts.va_platform.deploy_claims_actions            # dry run
    python -m scripts.va_platform.deploy_claims_actions --apply
"""

from __future__ import annotations

import argparse
import re
import struct
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from scripts.va_platform import _common as c
from scripts.va_platform.claims_actions import bi, seed, udf_definition

HERE = Path(__file__).resolve().parent / "claims_actions"
SQLDB_NAME = "sqldb_va_claims_ops"
UDF_NAME = "udf_va_claims_actions"
UDF_ALIAS = "vaclaimsops"

SQLDB_DESCRIPTION = (
    "Synthetic claims supervisor worklist and action log for the translytical "
    "task flow demo. All data is synthetic."
)
UDF_DESCRIPTION = (
    "Escalate, reassign or annotate a pending claim from a Power BI report button. "
    "Synthetic data only."
)


def split_batches(sql_text: str) -> list[str]:
    """Split a script on lines containing only GO."""
    parts = re.split(r"^\s*GO\s*$", sql_text, flags=re.MULTILINE | re.IGNORECASE)
    return [p.strip() for p in parts if p.strip()]


def run_sql(
    props: dict[str, Any], batches: list[str], rows: list[dict[str, Any]], reseed: bool
) -> int:
    """Create the schema and seed the worklist through pyodbc (apply mode only)."""
    import pyodbc  # lazy: CI does not install it

    from scripts.demo_deploy import fabric as f

    server = str(props["serverFqdn"]).split(",")[0]
    tok = f.token(f.RES_SQL).encode("utf-16-le")
    attrs = {1256: struct.pack("=i", len(tok)) + tok}  # SQL_COPT_SS_ACCESS_TOKEN
    conn = pyodbc.connect(
        f"Driver={{ODBC Driver 18 for SQL Server}};Server={server},1433;"
        f"Database={props['databaseName']};Encrypt=yes;",
        attrs_before=attrs,
        timeout=60,
    )
    try:
        cur = conn.cursor()
        for batch in batches:
            cur.execute(batch)
        conn.commit()
        return seed.write_worklist(conn, rows, reseed=reseed)
    finally:
        conn.close()


def resolve_sql_endpoint(
    api: c.Api, ws: str, host_override: str | None
) -> dict[str, str] | None:
    """SQL analytics endpoint (id + host) of the SQL database, or None when unknown."""
    if not api.apply:
        return {
            "id": "<SQL analytics endpoint id>",
            "connectionString": host_override or "<SQL analytics endpoint host>",
        }
    from scripts.demo_deploy import fabric as f

    ep_id = f.find(ws, SQLDB_NAME, "SQLEndpoint")
    if not ep_id:
        return None
    host = host_override
    if not host:
        status, res = api.request(
            "GET", f"workspaces/{ws}/sqlEndpoints/{ep_id}/connectionString"
        )
        if status == 200 and isinstance(res, dict):
            host = res.get("connectionString")
    if not host:
        return None
    return {"id": ep_id, "connectionString": str(host)}


def button_steps() -> list[str]:
    return [
        f"Open report {bi.REPORT_NAME} in VA - Benefits, then Edit.",
        "Add three Input slicers (Insert > Slicer > Input) for Reason, Target center and Note; "
        "turn off their interactions with the other visuals (Format > Edit interactions).",
        "Insert > Button > Blank. In Format button, set Action to On and Type to Data function.",
        f"Next to Data function choose fx, pick workspace VA - Benefits, item {UDF_NAME}, "
        "function escalateClaim.",
        "Map claimId to the selected worklist row: create a measure "
        "Selected Claim = SELECTEDVALUE(claim_worklist[claim_id]) and pick it with fx; "
        "map reason to the Reason input slicer.",
        "Repeat for reassignClaim (claimId, targetCenter, note) and addNote (claimId, note); "
        "label the buttons Escalate, Reassign and Add note.",
        "Save, open the report in the service, click a worklist row, type a reason, press "
        "Escalate: the status changes to Escalated and Escalated Today goes up after a refresh.",
    ]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--apply", action="store_true", help="execute (default: dry run)")
    ap.add_argument("--seed", type=int, default=seed.DEFAULT_SEED)
    ap.add_argument(
        "--reseed",
        action="store_true",
        help="clear and reseed the worklist and action log",
    )
    ap.add_argument(
        "--data-only",
        action="store_true",
        help="stop after the SQL seed (use with --reseed to reset the demo between runs)",
    )
    ap.add_argument(
        "--rebuild-report",
        action="store_true",
        help="overwrite an existing report (drops buttons added in the portal)",
    )
    ap.add_argument(
        "--endpoint-host",
        help="SQL analytics endpoint host of the SQL database, if the API cannot supply it",
    )
    args = ap.parse_args(argv)

    api = c.Api(apply=args.apply)
    api.say(c.DISCLAIMER)
    api.say(f"mode: {'APPLY' if args.apply else 'DRY RUN (no network calls)'}")

    rows = seed.build_worklist(args.seed)
    over = sum(1 for r in rows if r["days_pending"] > seed.BACKLOG_DAYS)
    api.say(
        f"worklist: {len(rows)} synthetic claims, {over} older than {seed.BACKLOG_DAYS} days"
    )

    ws = api.workspace(c.WS_BENEFITS)

    api.step(f"1. SQL database {SQLDB_NAME}")
    db_id = api.ensure_typed(
        ws, "sqlDatabases", "SQLDatabase", SQLDB_NAME, description=SQLDB_DESCRIPTION
    )

    api.step("2. Schema and seed (pyodbc, Entra token)")
    batches = split_batches((HERE / "schema.sql").read_text(encoding="utf-8"))
    api.say(
        f"schema.sql: {len(batches)} batches; seed: insert {len(rows)} rows (parameterized)"
    )
    props: dict[str, Any] = {
        "serverFqdn": "<server>,1433",
        "databaseName": "<database>",
    }
    if args.apply:
        status, res = api.request("GET", f"workspaces/{ws}/sqlDatabases/{db_id}")
        if status != 200:
            raise SystemExit(
                f"cannot read SQL database properties: HTTP {status} {res}"
            )
        props = res["properties"]
        inserted = run_sql(props, batches, rows, args.reseed)
        api.say(
            f"seeded {inserted} rows"
            if inserted
            else "worklist already has rows; left as is"
        )
    else:
        for batch in batches:
            api.say("   " + batch.splitlines()[0])
        for row in rows[:3]:
            api.say(f"   sample row: {row}")

    if args.data_only:
        api.say("\n--data-only: functions, model and report left as they are.")
        return 0

    api.step(f"3. User data functions {UDF_NAME}")
    source = (HERE / "function_app.py").read_text(encoding="utf-8")
    parts = udf_definition.build_parts(source, ws, db_id, UDF_ALIAS)
    definition = {"parts": [_part(p, t) for p, t in parts.items()]}
    api.ensure_typed(
        ws,
        "userDataFunctions",
        "UserDataFunction",
        UDF_NAME,
        description=UDF_DESCRIPTION,
        definition=definition,
    )
    api.manual(
        "Confirm the functions are published (the REST create API has no publish call)",
        [
            f"Open {UDF_NAME} in VA - Benefits. The editor lists escalateClaim, reassignClaim, addNote.",
            "If the ribbon shows unpublished changes, select Publish and wait for it to finish.",
            f"Check Manage connections lists alias {UDF_ALIAS} pointing at {SQLDB_NAME}; "
            "if it is missing, Add data connection > pick the SQL database and keep that alias.",
            "Optional smoke test: Test > addNote with claimId CLM-100000 and a short note.",
        ],
    )

    api.step(f"4. Direct Lake semantic model {bi.MODEL_NAME}")
    endpoint = resolve_sql_endpoint(api, ws, args.endpoint_host)
    model_id: str | None = None
    if endpoint is None:
        api.manual(
            "Create the semantic model from the SQL analytics endpoint",
            [
                f"Open {SQLDB_NAME} > SQL analytics endpoint (it mirrors the tables; wait for sync).",
                f"New semantic model: name {bi.MODEL_NAME}, tables {bi.WORKLIST} and {bi.ACTIONS}.",
                "Add relationship claim_actions[claim_id] to claim_worklist[claim_id] (many to one).",
                *[f"Add measure {m.name} = {m.expression}" for m in bi.MEASURES],
                f"Then re-run this script with --endpoint-host <host> to build {bi.REPORT_NAME}, "
                "or build the report in the portal.",
            ],
        )
    else:
        files = bi.build_model_files(endpoint)
        api.say("model parts: " + ", ".join(sorted(files)))
        model_def = {"parts": [_part(p, t) for p, t in files.items()]}
        model_id = api.ensure_typed(
            ws,
            "items",
            "SemanticModel",
            bi.MODEL_NAME,
            description="Direct Lake model for the claims supervisor worklist. Synthetic data.",
            definition=model_def,
            extra={"type": "SemanticModel"},
        )
        if args.apply:
            from scripts.demo_deploy import fabric as f
            from scripts.demo_deploy import model as model_mod

            try:
                # The analytics endpoint does not list freshly seeded tables until its
                # metadata is synced; without this the first Direct Lake refresh fails.
                f.refresh_sql_metadata(ws, endpoint["id"])
                api.say(f"refresh: {model_mod.refresh_model(ws, model_id)}")
            except Exception as exc:  # non-fatal: tables may not be synced yet
                api.say(
                    f"refresh skipped ({exc}); refresh the model once the endpoint has synced"
                )

    api.step(f"5. Report {bi.REPORT_NAME}")
    if model_id is None:
        api.say("skipped: needs the semantic model (see manual step above)")
    elif api.apply and not args.rebuild_report and api.find(ws, bi.REPORT_NAME, "Report"):
        api.say(
            "   exists: kept as is, so buttons added in the portal survive "
            "(pass --rebuild-report to overwrite)"
        )
    else:
        rfiles = bi.build_report_files(model_id)
        api.say("report parts: " + ", ".join(sorted(rfiles)))
        report_def = {"parts": [_part(p, t) for p, t in rfiles.items()]}
        api.ensure_typed(
            ws,
            "items",
            "Report",
            bi.REPORT_NAME,
            description="Claims supervisor worklist with act-from-the-report buttons. Synthetic data.",
            definition=report_def,
            extra={"type": "Report"},
        )

    api.manual(
        "Add the data function buttons (PBIR button action shape is not documented)",
        button_steps(),
    )
    api.say(
        "\ndone."
        if args.apply
        else "\ndry run complete; nothing was sent. Re-run with --apply."
    )
    return 0


def _part(path: str, text: str) -> dict[str, str]:
    from scripts.demo_deploy import fabric as f

    return f.part(path, text)


if __name__ == "__main__":
    raise SystemExit(main())
