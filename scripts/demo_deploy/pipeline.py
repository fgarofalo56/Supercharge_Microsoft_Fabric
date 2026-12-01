"""One DataPipeline with TridentNotebook activities chained bronze -> silver -> gold."""

from __future__ import annotations

import json
from typing import Any

from . import fabric as f

POLICY = {
    "timeout": "1.00:00:00",
    "retry": 0,
    "retryIntervalInSeconds": 30,
    "secureOutput": False,
    "secureInput": False,
}


def activity_name(layer: str, notebook_name: str) -> str:
    return f"{layer}_{notebook_name}"[:55]


def build_pipeline(
    ws: str, ordered: list[tuple[str, str, str]]
) -> dict[str, Any]:
    """``ordered`` = [(layer, notebook display name, notebook id)] in run order."""
    activities: list[dict[str, Any]] = []
    prev: str | None = None
    for layer, name, nb_id in ordered:
        act = activity_name(layer, name)
        activities.append(
            {
                "name": act,
                "type": "TridentNotebook",
                "dependsOn": (
                    [{"activity": prev, "dependencyConditions": ["Succeeded"]}]
                    if prev
                    else []
                ),
                "policy": dict(POLICY),
                "typeProperties": {"notebookId": nb_id, "workspaceId": ws},
            }
        )
        prev = act
    return {"properties": {"activities": activities}}


def pipeline_definition(content: dict[str, Any]) -> dict[str, Any]:
    return {"parts": [f.part("pipeline-content.json", json.dumps(content, indent=2))]}
