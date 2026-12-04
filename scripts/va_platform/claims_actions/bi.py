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


PANEL_X, PANEL_W = 1034, 230  # right edge 1264: a 16 px page margin

# (visual name, label, function, {parameter: source}); a source is "claim" for the
# Selected Claim measure or the name of an input slicer below.
BUTTONS = [
    (
        "btn_escalate",
        "Escalate",
        "escalateClaim",
        {"claimId": "claim", "reason": "in_reason"},
    ),
    ("btn_note", "Add note", "addNote", {"claimId": "claim", "note": "in_reason"}),
    (
        "btn_reassign",
        "Reassign",
        "reassignClaim",
        {"claimId": "claim", "targetCenter": "in_center", "note": "in_reason"},
    ),
]
HINT = (
    "1. Click a claim in the worklist.  2. Type a reason.  3. Press a button. "
    "The function writes to the SQL database and the report refreshes."
)


def _lit_str(value: str) -> dict[str, Any]:
    return {"expr": {"Literal": {"Value": "'" + value.replace("'", "''") + "'"}}}


def _color(hex_color: str) -> dict[str, Any]:
    return {"solid": {"color": _lit_str(hex_color)}}


def _state(selector: dict[str, str], **props: Any) -> dict[str, Any]:
    return {"properties": props, "selector": selector}


def _input_slicer(
    name: str, pos: tuple[int, int, int, int], title: str
) -> dict[str, Any]:
    x, y, w, h = pos
    return {
        "$schema": f"{report_mod.BASE}/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": 0, "width": w, "height": h},
        "visual": {
            "visualType": "textSlicer",
            "visualContainerObjects": {
                "title": [
                    {
                        "properties": {
                            "show": report_mod._lit(True),
                            "text": report_mod._lit(title),
                        }
                    }
                ]
            },
        },
    }


def _function_button(
    spec: tuple[str, str, str, dict[str, str]],
    pos: tuple[int, int, int, int],
    workspace_id: str,
    udf_id: str,
) -> dict[str, Any]:
    """An actionButton whose action is a Fabric user data function (translytical).

    Shape captured from a button built in the report editor (PBIR visualContainer 2.15).
    """
    name, label, function, params = spec
    x, y, w, h = pos
    parameters: list[dict[str, Any]] = []
    for pname, source in params.items():
        base = {
            "name": pname,
            "dataType": "string",
            "isOptional": False,
            "defaultValue": None,
        }
        if source == "claim":
            base |= {
                "type": "ValueParameter",
                "value": {
                    "expr": {
                        "Measure": {
                            "Expression": {"SourceRef": {"Entity": WORKLIST}},
                            "Property": "Selected Claim",
                        }
                    }
                },
            }
        else:
            base |= {"type": "SlicerParameter", "slicer": source, "autoClear": False}
        parameters.append(base)
    default, disabled = {"id": "default"}, {"id": "disabled"}
    zero = {"expr": {"Literal": {"Value": "0D"}}}
    return {
        "$schema": f"{report_mod.BASE}/visualContainer/2.15.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": 1, "width": w, "height": h},
        "visual": {
            "visualType": "actionButton",
            "objects": {
                "icon": [
                    {
                        "properties": {"shapeType": _lit_str("blank")},
                        "selector": default,
                    }
                ],
                # The on/off switch is a selector-less entry; values are per button state.
                "text": [
                    {"properties": {"show": report_mod._lit(True)}},
                    _state(default, text=_lit_str(label), fontColor=_color("#FFFFFF")),
                    _state(disabled, text=_lit_str(label), fontColor=_color("#6B7280")),
                ],
                "fill": [
                    {"properties": {"show": report_mod._lit(True)}},
                    _state(default, fillColor=_color("#1F4E79"), transparency=zero),
                    _state(disabled, fillColor=_color("#E5E7EB"), transparency=zero),
                ],
            },
            "visualContainerObjects": {
                "visualLink": [
                    {
                        "properties": {
                            "show": report_mod._lit(True),
                            "type": _lit_str("DataFunction"),
                            "dataFunction": {
                                "kind": "ItemLocation",
                                "byReference": {
                                    "itemId": _lit_str(udf_id),
                                    "workspaceId": _lit_str(workspace_id),
                                },
                                "metadata": {
                                    "dataFunction": {
                                        "name": function,
                                        "autoRefresh": True,
                                        "parameters": parameters,
                                    }
                                },
                            },
                        }
                    }
                ]
            },
        },
        "howCreated": "InsertVisualButton",
    }


def action_panel(workspace_id: str, udf_id: str) -> dict[str, dict[str, Any]]:
    """Input slicers, the three data function buttons and a how-to hint, right of the worklist."""
    x, w = PANEL_X, PANEL_W
    return {
        "panel_title": _textbox(
            "panel_title", (x, 156, w, 28), "Act on the selected claim"
        ),
        "in_reason": _input_slicer("in_reason", (x, 186, w, 78), "Reason or note"),
        "btn_escalate": _function_button(
            BUTTONS[0], (x, 270, w, 40), workspace_id, udf_id
        ),
        "btn_note": _function_button(BUTTONS[1], (x, 316, w, 40), workspace_id, udf_id),
        "in_center": _input_slicer(
            "in_center", (x, 366, w, 78), "Target center (for Reassign)"
        ),
        "btn_reassign": _function_button(
            BUTTONS[2], (x, 450, w, 40), workspace_id, udf_id
        ),
        "hint": _textbox("hint", (x, 500, w, 110), HINT),
    }


def build_report_files(
    model_id: str, functions: tuple[str, str] | None = None
) -> dict[str, str]:
    """PBIR files: title, four cards, bar by center, the worklist table and, when
    ``functions`` (workspace id, user data functions item id) is given, an action
    panel with input slicers and Escalate / Add note / Reassign buttons.
    """
    proj = report_mod._projection
    visuals: dict[str, dict[str, Any]] = {
        "title": _textbox(
            "title",
            (16, 4, 1248, 32),
            "Claims supervisor worklist - oldest pending first",
        ),
        "disclaimer": _textbox("disclaimer", (16, 684, 1248, 30), DISCLAIMER),
    }
    kpis = [
        m for m in MEASURES if m.format
    ]  # numeric measures only; Selected Claim feeds the buttons
    width = 1248 // len(kpis)
    for i, m in enumerate(kpis):
        visuals[f"card{i + 1}"] = report_mod._visual(
            f"card{i + 1}",
            "card",
            (16 + i * width, 36, width - 10, 112),
            {"Values": [proj("Measure", m.table, m.name)]},
        )
    visuals["bar_center"] = report_mod._visual(
        "bar_center",
        "clusteredBarChart",
        (16, 156, 330, 520) if functions else (16, 156, 410, 520),
        {
            "Category": [proj("Column", WORKLIST, "center_name")],
            "Y": [proj("Measure", WORKLIST, "Over 125 Days")],
        },
    )
    table_cols = (
        "claim_id",
        "center_name",
        "days_pending",
        "priority",
        "status",
        "assigned_to",
    )
    worklist = report_mod._visual(
        "worklist",
        "tableEx",
        (356, 156, 668, 520) if functions else (436, 156, 828, 520),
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
    if functions:
        visuals.update(action_panel(*functions))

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
                # Selecting a claim feeds the buttons; the KPI cards and bar keep totals.
                "visualInteractions": [
                    {"source": "worklist", "target": t, "type": "NoFilter"}
                    for t in visuals
                    if t.startswith("card") or t == "bar_center"
                ],
            },
            indent=2,
        ),
    }
    for name, vis in visuals.items():
        files[f"definition/pages/{page}/visuals/{name}/visual.json"] = json.dumps(
            vis, indent=2
        )
    return files
