"""Minimal PBIR report: KPI card row + one column chart + one table, bound to the model."""

from __future__ import annotations

import json
from typing import Any

from . import fabric as f
from .manifest import MAX_KPI_CARDS, UseCase

BASE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
PAGE_ID = "page1"


def report_name(uc: UseCase) -> str:
    return f"{uc.id}_report"


def _field(kind: str, table: str, prop: str) -> dict[str, Any]:
    return {
        kind: {"Expression": {"SourceRef": {"Entity": table}}, "Property": prop},
    }


def _projection(kind: str, table: str, prop: str) -> dict[str, Any]:
    return {"field": _field(kind, table, prop), "queryRef": f"{table}.{prop}"}


def _visual(
    name: str,
    vtype: str,
    pos: tuple[int, int, int, int],
    roles: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    x, y, w, h = pos
    return {
        "$schema": f"{BASE}/visualContainer/2.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": 0, "width": w, "height": h},
        "visual": {
            "visualType": vtype,
            "query": {
                "queryState": {r: {"projections": p} for r, p in roles.items()}
            },
            "drillFilterOtherVisuals": True,
        },
    }


def build_report_files(uc: UseCase, model_id: str) -> dict[str, str]:
    """Return ``{path: json text}`` for the report definition, bound to ``model_id``."""
    cards = uc.measures[:MAX_KPI_CARDS]
    visuals: dict[str, dict[str, Any]] = {}
    width = 1280 // max(len(cards), 1)
    for i, m in enumerate(cards):
        visuals[f"card{i + 1}"] = _visual(
            f"card{i + 1}",
            "card",
            (i * width, 0, width - 10, 120),
            {"Values": [_projection("Measure", m.table, m.name)]},
        )

    v = uc.visual
    cat_table = v.category_table if v else uc.measures[0].table
    value = next(
        (m for m in uc.measures if v and m.name == v.value_measure), uc.measures[0]
    )
    cat_col = v.category_column if v else None
    if cat_col:
        visuals["chart1"] = _visual(
            "chart1",
            "clusteredColumnChart",
            (0, 130, 760, 300),
            {
                "Category": [_projection("Column", cat_table, cat_col)],
                "Y": [_projection("Measure", value.table, value.name)],
            },
        )
    tbl_cols = (v.table_columns if v and v.table_columns else [])[:6]
    table_projections = [_projection("Column", cat_table, c) for c in tbl_cols]
    table_projections.append(_projection("Measure", value.table, value.name))
    visuals["table1"] = _visual(
        "table1", "tableEx", (770, 130, 510, 300), {"Values": table_projections}
    )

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
            {"$schema": f"{BASE}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"},
            indent=2,
        ),
        "definition/report.json": json.dumps(
            {
                "$schema": f"{BASE}/report/2.0.0/schema.json",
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
                "$schema": f"{BASE}/pagesMetadata/1.0.0/schema.json",
                "pageOrder": [PAGE_ID],
                "activePageName": PAGE_ID,
            },
            indent=2,
        ),
        f"definition/pages/{PAGE_ID}/page.json": json.dumps(
            {
                "$schema": f"{BASE}/page/2.0.0/schema.json",
                "name": PAGE_ID,
                "displayName": uc.title,
                "displayOption": "FitToPage",
                "height": 450,
                "width": 1280,
            },
            indent=2,
        ),
    }
    for name, vis in visuals.items():
        files[f"definition/pages/{PAGE_ID}/visuals/{name}/visual.json"] = json.dumps(
            vis, indent=2
        )
    return files


def report_definition(files: dict[str, str]) -> dict[str, Any]:
    return {"parts": [f.part(p, t) for p, t in files.items()]}


def deploy_report(ws: str, uc: UseCase, model_id: str) -> str:
    return f.ensure_item(
        ws,
        report_name(uc),
        "Report",
        report_definition(build_report_files(uc, model_id)),
        f"Report for {uc.title}",
    )
