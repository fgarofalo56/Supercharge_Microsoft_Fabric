"""Lakehouse Data Agent definition (draft + published) and deployment."""

from __future__ import annotations

import json
import uuid
from typing import TYPE_CHECKING, Any

from . import fabric as f

if TYPE_CHECKING:
    from .manifest import UseCase

MIN_FEWSHOTS = 3

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/dataAgent/definition"
Columns = dict[str, list[tuple[str, str]]]

_DT = {
    "bigint": "int64",
    "int": "int64",
    "smallint": "int64",
    "tinyint": "int64",
    "decimal": "decimal",
    "numeric": "decimal",
    "float": "double",
    "real": "double",
    "bit": "boolean",
    "date": "dateTime",
    "datetime": "dateTime",
    "datetime2": "dateTime",
}


def agent_name(uc: UseCase) -> str:
    return f"{uc.id}_data_agent"


def _node(
    name: str,
    typ: str,
    children: list[dict[str, Any]] | None = None,
    data_type: str | None = None,
) -> dict[str, Any]:
    node: dict[str, Any] = {
        "id": str(uuid.uuid4()),
        "is_selected": True,
        "display_name": name,
        "type": typ,
        "description": None,
    }
    if data_type:
        node["data_type"] = data_type
    node["children"] = children or []
    return node


def elements(tables: list[str], columns: Columns) -> list[dict[str, Any]]:
    """schema_grouping -> schema -> table_grouping -> table -> column, all selected."""
    table_nodes = [
        _node(
            t,
            "lakehouse_tables.table",
            [
                _node(
                    c, "lakehouse_tables.column", data_type=_DT.get(d.lower(), "string")
                )
                for c, d in columns.get(t, [])
            ],
        )
        for t in tables
    ]
    dbo = _node(
        "dbo",
        "lakehouse_tables.schema",
        [_node("Tables", "table_grouping", table_nodes)],
    )
    return [_node("Schemas", "schema_grouping", [dbo])]


def _json_part(path: str, obj: Any) -> dict[str, str]:
    return f.part(path, json.dumps(obj, ensure_ascii=False, indent=2))


def build_definition(
    uc: UseCase,
    ws: str,
    lh_id: str,
    lh_name: str,
    columns: Columns,
    publish: bool = True,
) -> dict[str, Any]:
    if len(uc.fewshots) < MIN_FEWSHOTS:
        raise ValueError(
            f"{uc.id}: need at least {MIN_FEWSHOTS} few-shots, got {len(uc.fewshots)}"
        )
    folder = f"lakehouse-tables-{lh_name}"
    datasource: dict[str, Any] = {
        "$schema": f"{SCHEMA}/dataSource/1.0.0/schema.json",
        "artifactId": lh_id,
        "workspaceId": ws,
        "dataSourceInstructions": None,
        "displayName": lh_name,
        "type": "lakehouse_tables",
        "userDescription": uc.description or uc.title,
        "metadata": {},
        "elements": elements(uc.gold_tables, columns),
    }
    fewshots = {
        "$schema": f"{SCHEMA}/fewShots/1.0.0/schema.json",
        "fewShots": [
            {"id": str(uuid.uuid4()), "question": s.question, "query": s.query}
            for s in uc.fewshots
        ],
    }
    draft = [
        _json_part(
            "Files/Config/data_agent.json",
            {"$schema": f"{SCHEMA}/dataAgent/2.1.0/schema.json"},
        ),
        _json_part(
            "Files/Config/draft/stage_config.json",
            {
                "$schema": f"{SCHEMA}/stageConfiguration/1.0.0/schema.json",
                "aiInstructions": uc.agent_instructions,
            },
        ),
        _json_part(f"Files/Config/draft/{folder}/datasource.json", datasource),
        _json_part(f"Files/Config/draft/{folder}/fewshots.json", fewshots),
    ]
    parts = list(draft)
    if publish:
        parts += publish_parts(draft)
    return {"parts": parts}


def publish_parts(draft: list[dict[str, str]]) -> list[dict[str, str]]:
    """Copy draft -> published and add publish_info.json."""
    out = [
        dict(p, path=p["path"].replace("/draft/", "/published/"))
        for p in draft
        if p["path"].startswith("Files/Config/draft/")
    ]
    out.append(
        _json_part(
            "Files/Config/publish_info.json",
            {
                "$schema": f"{SCHEMA}/publishInfo/1.0.0/schema.json",
                "description": "Published by scripts.demo_deploy",
            },
        )
    )
    return out


def deploy_agent(
    ws: str, uc: UseCase, lh_id: str, lh_name: str, columns: Columns
) -> str:
    """Create or update (in place) the published agent. Run after gold tables exist."""
    definition = build_definition(uc, ws, lh_id, lh_name, columns)
    name = agent_name(uc)
    existing = f.find(ws, name, "DataAgent")
    if existing:
        f.lro(
            "POST",
            f"workspaces/{ws}/items/{existing}/updateDefinition",
            {"definition": definition},
            label=f"update DataAgent {name}",
        )
        return existing
    f.lro(
        "POST",
        f"workspaces/{ws}/dataAgents",
        {
            "displayName": name,
            "description": f"Data agent for {uc.title}",
            "definition": definition,
        },
        label=f"create DataAgent {name}",
    )
    agent_id = f.find(ws, name, "DataAgent")
    if not agent_id:
        raise RuntimeError(f"DataAgent {name} not found after create")
    return agent_id


def get_selected_tables(ws: str, agent_id: str) -> list[str]:
    """Round-trip ``getDefinition`` and list selected table names (AC5 check)."""
    res = f.lro(
        "POST",
        f"workspaces/{ws}/items/{agent_id}/getDefinition",
        {},
        label="getDefinition",
    )
    import base64

    names: list[str] = []
    for p in res["definition"]["parts"]:
        if p["path"].startswith("Files/Config/published/") and p["path"].endswith(
            "datasource.json"
        ):
            ds = json.loads(base64.b64decode(p["payload"]))

            def walk(nodes: list[dict[str, Any]]) -> None:
                for n in nodes:
                    if n["type"] == "lakehouse_tables.table" and n["is_selected"]:
                        names.append(n["display_name"])
                    walk(n.get("children", []))

            walk(ds.get("elements", []))
    return names
