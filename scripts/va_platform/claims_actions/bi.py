"""Direct Lake model (TMDL) and PBIR report for the claims supervisor worklist.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Reuses the TMDL and PBIR generation of ``scripts.demo_deploy`` (``model.build_tmdl``
and the report visual helpers) so the output matches the other VA models.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

from scripts.demo_deploy import model as model_mod
from scripts.demo_deploy import report as report_mod
from scripts.demo_deploy.manifest import Measure, Relationship
from scripts.va_platform._common import DISCLAIMER

MODEL_NAME = "va-claims-supervisor_model"
REPORT_NAME = "va-claims-supervisor_report"
WORKLIST = "claim_worklist"
ACTIONS = "claim_actions"

# Column types as created by schema.sql (INFORMATION_SCHEMA data types).
COLUMNS: model_mod.Columns = {
    WORKLIST: [
        ("claim_id", "varchar"),
        ("veteran_ref", "varchar"),
        ("center_name", "varchar"),
        ("network_id", "varchar"),
        ("claim_type", "varchar"),
        ("received_date", "date"),
        ("days_pending", "int"),
        ("priority", "varchar"),
        ("status", "varchar"),
        ("assigned_to", "varchar"),
        ("last_action_at", "datetime2"),
    ],
    ACTIONS: [
        ("action_id", "int"),
        ("claim_id", "varchar"),
        ("action", "varchar"),
        ("detail", "nvarchar"),
        ("target_center", "varchar"),
        ("actor", "nvarchar"),
        ("action_at", "datetime2"),
    ],
}

MEASURES = [
    Measure(
        "Open Claims",
        WORKLIST,
        'CALCULATE(COUNTROWS(claim_worklist), claim_worklist[status] <> "Closed")',
        "#,0",
    ),
    Measure(
        "Over 125 Days",
        WORKLIST,
        "CALCULATE(COUNTROWS(claim_worklist), claim_worklist[days_pending] > 125)",
        "#,0",
    ),
    Measure(
        "Escalated Today",
        ACTIONS,
        "VAR t = TODAY() RETURN COUNTROWS(FILTER(claim_actions, "
        'claim_actions[action] = "escalate" && claim_actions[action_at] >= t)) + 0',
        "#,0",
    ),
    Measure(
        "Actions Today",
        ACTIONS,
        "VAR t = TODAY() RETURN COUNTROWS(FILTER(claim_actions, claim_actions[action_at] >= t)) + 0",
        "#,0",
    ),
    # Bound to the claimId parameter of the data-function buttons.
    Measure(
        "Selected Claim",
        WORKLIST,
        'SELECTEDVALUE(claim_worklist[claim_id], "")',
        "",
    ),
]


def use_case() -> SimpleNamespace:
    """Duck-typed stand-in for a manifest ``UseCase`` (what build_tmdl reads)."""
    return SimpleNamespace(
        id="va-claims-supervisor",
        title="Claims Supervisor Worklist (Act from the report)",
        gold_tables=[WORKLIST, ACTIONS],
        measures=MEASURES,
        relationships=[Relationship(ACTIONS, "claim_id", WORKLIST, "claim_id")],
    )


def build_model_files(sql_endpoint: dict[str, str]) -> dict[str, str]:
    """TMDL files for the Direct Lake model over the SQL database's analytics endpoint."""
    return model_mod.build_tmdl(use_case(), sql_endpoint, COLUMNS)  # type: ignore[arg-type]


def _textbox(name: str, pos: tuple[int, int, int, int], text: str) -> dict[str, Any]:
    x, y, w, h = pos
    return {
        "$schema": f"{report_mod.BASE}/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": 0, "width": w, "height": h},
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [{"textRuns": [{"value": text}]}],
                        }
                    }
                ]
            },
        },
    }


def build_report_files(model_id: str) -> dict[str, str]:
    """PBIR files: title, four cards, bar by center, and the worklist table.

    The data function button is not generated: its PBIR shape is not documented,
    so the deploy script prints the portal steps instead.
    """
    proj = report_mod._projection
    visuals: dict[str, dict[str, Any]] = {
        "title": _textbox(
            "title",
            (0, 0, 1280, 36),
            "Claims supervisor worklist - oldest pending first",
        ),
        "disclaimer": _textbox("disclaimer", (0, 684, 1280, 36), DISCLAIMER),
    }
    kpis = [m for m in MEASURES if m.format]  # numeric measures only; Selected Claim feeds the buttons
    width = 1280 // len(kpis)
    for i, m in enumerate(kpis):
        visuals[f"card{i + 1}"] = report_mod._visual(
            f"card{i + 1}",
            "card",
            (i * width, 40, width - 10, 100),
            {"Values": [proj("Measure", m.table, m.name)]},
        )
    visuals["bar_center"] = report_mod._visual(
        "bar_center",
        "clusteredBarChart",
        (0, 150, 420, 530),
        {
            "Category": [proj("Column", WORKLIST, "center_name")],
            "Y": [proj("Measure", WORKLIST, "Over 125 Days")],
        },
    )
    table_cols = (
        "claim_id",
        "center_name",
        "claim_type",
        "days_pending",
        "priority",
        "status",
        "assigned_to",
    )
    worklist = report_mod._visual(
        "worklist",
        "tableEx",
        (430, 150, 850, 530),
        {"Values": [proj("Column", WORKLIST, c) for c in table_cols]},
    )
    worklist["visual"]["query"]["sortDefinition"] = {
        "sort": [
            {
                "field": report_mod._field("Column", WORKLIST, "days_pending"),
                "direction": "Descending",
            }
        ]
    }
    visuals["worklist"] = worklist

    base = report_mod.BASE
    page = "page1"
    files = {
        "definition.pbir": json.dumps(
            {
                "version": "4.0",
                "datasetReference": {
                    "byConnection": {
                        "connectionString": None,
                        "pbiServiceModelId": None,
                        "pbiModelVirtualServerName": "sobe_wowvirtualserver",
                        "pbiModelDatabaseName": model_id,
                        "name": "EntityDataSource",
                        "connectionType": "pbiServiceXmlaStyleLive",
                    }
                },
            },
            indent=2,
        ),
        "definition/version.json": json.dumps(
            {
                "$schema": f"{base}/versionMetadata/1.0.0/schema.json",
                "version": "2.0.0",
            },
            indent=2,
        ),
        "definition/report.json": json.dumps(
            {
                "$schema": f"{base}/report/2.0.0/schema.json",
                "themeCollection": {
                    "baseTheme": {
                        "name": "CY24SU10",
                        "reportVersionAtImport": "5.59",
                        "type": "SharedResources",
                    }
                },
            },
            indent=2,
        ),
        "definition/pages/pages.json": json.dumps(
            {
                "$schema": f"{base}/pagesMetadata/1.0.0/schema.json",
                "pageOrder": [page],
                "activePageName": page,
            },
            indent=2,
        ),
        f"definition/pages/{page}/page.json": json.dumps(
            {
                "$schema": f"{base}/page/2.0.0/schema.json",
                "name": page,
                "displayName": "Claims worklist",
                "displayOption": "FitToPage",
                "height": 720,
                "width": 1280,
            },
            indent=2,
        ),
    }
    for name, vis in visuals.items():
        files[f"definition/pages/{page}/visuals/{name}/visual.json"] = json.dumps(
            vis, indent=2
        )
    return files
