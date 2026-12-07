"""openFDA drug adverse events deployer (public ``fabric-samples-healthcare``).

The build step starts a pipeline that downloads about 400 GB of openFDA JSON and
runs for hours, so it refuses to start without ``confirm_long_running=True``.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from .. import fabric
from . import _common as c

if TYPE_CHECKING:
    from pathlib import Path

    from ..state import DeployState

SAMPLE_DIR = "analytics-bi-largecomplex-jsondataset"
LH, WH, PL = "fda_drugadverse_events_lh", "fda_warehouse", "fda_ds_silver_pipeline"
SM, RPT = "fda_adverse_events_model", "fda_adverse_events_report"
NOTEBOOKS = [
    ("DownloadFDADataset", "01-FDA-Download-DrugEvent-Dataset"),
    ("CreateSilverTables", "02-FDA-DrugEvent-CreateSilverTables"),
]
GOLD = "fda_drug_event_fatigue_insomnia"

LONG_RUNNING_WARNING = (
    "openFDA build WARNING: the pipeline downloads about 400 GB of drug-event JSON "
    "(1,400+ files) from openFDA, then flattens it into Silver Delta tables. "
    "Expect it to run for HOURS (rate limiting included), to hold roughly 400 GB "
    "of OneLake storage, and to consume substantial Fabric capacity (CU) the "
    "whole time. Pass confirm_long_running=True (CLI: the explicit confirm flag) "
    "only if you intend that."
)


class LongRunningNotConfirmedError(RuntimeError):
    """Raised when the openFDA build is requested without explicit confirmation."""


def deploy_openfda(
    ws_id: str,
    ws_name: str,
    state: DeployState,
    *,
    cache_dir: Path | None = None,
    dry_run: bool = False,
    is_service_principal: bool = False,
    phase: str = "build",
    confirm_long_running: bool = False,
) -> dict[str, Any]:
    """Deploy openFDA. ``phase="build"`` starts the multi-hour pipeline;
    ``phase="gold"`` builds the warehouse gold table, Date table and model
    (run it after the pipeline has finished).
    """
    if phase not in ("build", "gold"):
        raise ValueError("phase must be 'build' or 'gold'")
    if phase == "build" and not confirm_long_running:
        raise LongRunningNotConfirmedError(LONG_RUNNING_WARNING)
    state.record_workspace(
        ws_name,
        ws_id,
        "showcase",
        "extras.openfda",
        description="openFDA drug adverse events (public fabric-samples-healthcare)",
    )
    rec = c.Recorder(
        state,
        ws_id,
        ws_name,
        is_service_principal=is_service_principal,
        dry_run=dry_run,
    )
    jobs: dict[str, str] = {}
    sample = None if dry_run else c.fetch_samples(cache_dir) / SAMPLE_DIR

    lh_id = rec.item("Lakehouse", LH)
    wh_id = rec.item("Warehouse", WH)
    wh_conn = ""
    if wh_id:
        _, _, wh = fabric.call("GET", f"workspaces/{ws_id}/warehouses/{wh_id}")
        wh_conn = wh["properties"]["connectionString"]

    if phase == "build":
        acts: list[dict[str, Any]] = []
        prev = None
        for act, nb in NOTEBOOKS:
            definition = None
            if sample and lh_id:
                definition = c.notebook_definition(
                    sample / f"{nb}.ipynb", ws_id, lh_id, LH
                )
            nid = rec.item("Notebook", nb, definition)
            acts.append(
                {
                    "name": act,
                    "type": "TridentNotebook",
                    "dependsOn": (
                        [{"activity": prev, "dependencyConditions": ["Succeeded"]}]
                        if prev
                        else []
                    ),
                    "policy": {
                        "timeout": "1.00:00:00",
                        "retry": 0,
                        "retryIntervalInSeconds": 30,
                        "secureOutput": False,
                        "secureInput": False,
                    },
                    "typeProperties": {"notebookId": nid, "workspaceId": ws_id},
                }
            )
            prev = act
        pl_id = rec.item(
            "DataPipeline",
            PL,
            c.pipeline_definition({"properties": {"activities": acts}}),
            "Download openFDA drug-event JSON files and flatten into Silver tables",
        )
        if pl_id and not dry_run:
            jobs[PL] = fabric.run_job(ws_id, pl_id, "Pipeline")
    elif not dry_run and wh_id:
        c.sql_exec(wh_conn, WH, _gold_sql())
        sm_id = rec.item(
            "SemanticModel",
            SM,
            {"parts": _semantic_model_parts(wh_conn, wh_id)},
            "Direct Lake model over fda_warehouse gold (fatigue/insomnia) + Date",
        )
        rec.plan.append(f"gold {sm_id}")
    else:
        rec.plan += ["gold tables", f"SemanticModel {SM}"]

    state.save()
    return {"plan": rec.plan, "jobs": jobs}


def _gold_sql() -> list[str]:
    return [
        f"DROP TABLE IF EXISTS dbo.{GOLD}",
        f"""CREATE TABLE dbo.{GOLD} AS
SELECT a.[safetyreportid], lower(a.[reactionmeddrapt]) AS [reactionmeddrapt], CAST(b.[receivedate] AS date) AS [receivedate]
FROM [{LH}].[dbo].[fda_drug_event_patient_reaction] a
LEFT JOIN [{LH}].[dbo].[fda_drug_event] b ON a.[safetyreportid] = b.[safetyreportid]
WHERE a.[reactionmeddrapt] IN ('FATIGUE','Fatigue','INSOMNIA','Insomnia')""",
        "DROP TABLE IF EXISTS dbo.[Date]",
        """CREATE TABLE dbo.[Date] AS
WITH d AS (SELECT DATEADD(day, n.n, CAST('2004-01-01' AS date)) AS [Date]
           FROM (SELECT a.v + b.v*10 + c.v*100 + e.v*1000 AS n
                 FROM (VALUES(0),(1),(2),(3),(4),(5),(6),(7),(8),(9)) a(v)
                 CROSS JOIN (VALUES(0),(1),(2),(3),(4),(5),(6),(7),(8),(9)) b(v)
                 CROSS JOIN (VALUES(0),(1),(2),(3),(4),(5),(6),(7),(8),(9)) c(v)
                 CROSS JOIN (VALUES(0),(1),(2),(3),(4),(5),(6),(7),(8),(9)) e(v)) n
           WHERE n.n <= DATEDIFF(day, '2004-01-01', '2026-12-31'))
SELECT [Date], CAST(YEAR([Date]) AS bigint) AS [Year],
  CAST(CONCAT('Q', DATEPART(quarter,[Date]), ' ', YEAR([Date])) AS varchar(10)) AS [Quarter_Year],
  CAST(YEAR([Date])*10 + DATEPART(quarter,[Date]) AS bigint) AS [Quarter_Year_Order],
  CAST(DATENAME(month,[Date]) AS varchar(12)) AS [Month], CAST(MONTH([Date]) AS bigint) AS [Month_Num],
  CAST(CONCAT(LEFT(DATENAME(month,[Date]),3), ' ', YEAR([Date])) AS varchar(10)) AS [Month_Year],
  CAST(YEAR([Date])*100 + MONTH([Date]) AS bigint) AS [Month_Year_Order],
  CAST(CONCAT('W', DATEPART(week,[Date]), ' ', YEAR([Date])) AS varchar(10)) AS [Week_Year],
  CAST(YEAR([Date])*100 + DATEPART(week,[Date]) AS bigint) AS [Week_Year_Order],
  CAST(DATENAME(weekday,[Date]) AS varchar(12)) AS [Day_Name], CAST(DATEPART(weekday,[Date]) AS bigint) AS [Day_Num_Week]
FROM d""",
        f"SELECT 'gold_rows', COUNT_BIG(*) FROM dbo.{GOLD}",
        "SELECT 'date_rows', COUNT_BIG(*) FROM dbo.[Date]",
    ]


def _col(
    name: str,
    dt: str,
    fmt: str | None = None,
    summarize: str = "none",
    sort_by: str | None = None,
) -> str:
    s = f"\tcolumn {name}\n\t\tdataType: {dt}\n"
    if fmt:
        s += f"\t\tformatString: {fmt}\n"
    s += f"\t\tsummarizeBy: {summarize}\n\t\tsourceColumn: {name}\n"
    if sort_by:
        s += f"\t\tsortByColumn: {sort_by}\n"
    return s + "\n"


def _table(name: str, cols: list[str], measures: str = "", category: str = "") -> str:
    t = f"table {name}\n" + (f"\tdataCategory: {category}\n" if category else "")
    t += "\n" + measures + "".join(cols)
    t += (
        f"\tpartition {name} = entity\n\t\tmode: directLake\n\t\tsource\n"
        f"\t\t\tentityName: {name}\n\t\t\tschemaName: dbo\n"
        "\t\t\texpressionSource: DatabaseQuery\n\n"
    )
    return t


def _semantic_model_parts(wh_conn: str, wh_id: str) -> list[dict[str, str]]:
    measures = (
        f"\tmeasure 'Adverse Event Reports' = DISTINCTCOUNT({GOLD}[safetyreportid])\n"
        "\t\tformatString: #,0\n\n"
        f"\tmeasure 'Reaction Mentions' = COUNTROWS({GOLD})\n\t\tformatString: #,0\n\n"
        "\tmeasure 'Fatigue Reports' = CALCULATE([Adverse Event Reports], "
        f'{GOLD}[reactionmeddrapt] = "fatigue")\n\t\tformatString: #,0\n\n'
        "\tmeasure 'Insomnia Reports' = CALCULATE([Adverse Event Reports], "
        f'{GOLD}[reactionmeddrapt] = "insomnia")\n\t\tformatString: #,0\n\n'
    )
    date_cols = [
        _col("Date", "dateTime", "Short Date"),
        _col("Year", "int64", "0"),
        _col("Quarter_Year", "string", sort_by="Quarter_Year_Order"),
        _col("Quarter_Year_Order", "int64", "0"),
        _col("Month", "string", sort_by="Month_Num"),
        _col("Month_Num", "int64", "0"),
        _col("Month_Year", "string", sort_by="Month_Year_Order"),
        _col("Month_Year_Order", "int64", "0"),
        _col("Week_Year", "string", sort_by="Week_Year_Order"),
        _col("Week_Year_Order", "int64", "0"),
        _col("Day_Name", "string", sort_by="Day_Num_Week"),
        _col("Day_Num_Week", "int64", "0"),
    ]
    files = {
        "definition.pbism": json.dumps({"version": "4.0", "settings": {}}),
        "definition/database.tmdl": "database\n\tcompatibilityLevel: 1604\n",
        "definition/model.tmdl": (
            "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
            "\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n"
            f"\t\treturnErrorValuesAsNull\n\nref table {GOLD}\nref table Date\n"
        ),
        "definition/expressions.tmdl": (
            "expression DatabaseQuery =\n\t\tlet\n"
            f'\t\t    database = Sql.Database("{wh_conn}", "{wh_id}")\n'
            "\t\tin\n\t\t    database\n"
            "\tlineageTag: 3f9d5b7e-1c2a-4e8b-9a6d-0b1c2d3e4f50\n\n"
            "\tannotation PBI_IncludeFutureArtifacts = False\n"
        ),
        f"definition/tables/{GOLD}.tmdl": _table(
            GOLD,
            [
                _col("safetyreportid", "string"),
                _col("reactionmeddrapt", "string"),
                _col("receivedate", "dateTime", "Short Date"),
            ],
            measures,
        ),
        "definition/tables/Date.tmdl": _table("Date", date_cols, category="Time"),
        "definition/relationships.tmdl": (
            f"relationship {GOLD}_receivedate_Date\n"
            f"\tfromColumn: {GOLD}.receivedate\n\ttoColumn: Date.Date\n"
        ),
    }
    return [fabric.part(k, v) for k, v in files.items()]
