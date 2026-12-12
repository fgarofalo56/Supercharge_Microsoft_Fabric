"""Build the Fabric UserDataFunction item definition from ``function_app.py``.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Definition parts (Microsoft Learn, "User Data Function definition"):
``definition.json`` (functions, connected data sources, libraries),
``function_app.py`` (the code) and ``resources/functions.json`` (bindings and
parameter metadata). The functions metadata is derived by parsing the source, so
it cannot drift from the code.
"""

from __future__ import annotations

import ast
import json
from typing import Any

SCHEMA_URL = (
    "https://developer.microsoft.com/json-schemas/fabric/item/"
    "userDataFunction/definition/1.1.0/schema.json"
)
SQL_BINDING_TYPES = {"FabricSqlConnection"}
CONTEXT_BINDING_TYPES = {"UserDataFunctionContext"}


def _annotation_name(node: ast.arg) -> str:
    ann = node.annotation
    if isinstance(ann, ast.Attribute):
        return ann.attr
    if isinstance(ann, ast.Name):
        return ann.id
    return "str"


def _decorator_call(dec: ast.expr) -> tuple[str, dict[str, Any]] | None:
    """``udf.connection(argName=..., alias=...)`` -> ("connection", {...})."""
    if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
        kwargs = {
            k.arg: k.value.value
            for k in dec.keywords
            if k.arg and isinstance(k.value, ast.Constant)
        }
        return dec.func.attr, kwargs
    return None


def parse_functions(source: str) -> list[dict[str, Any]]:
    """Return one dict per ``@udf.function()``: name, doc, params, bindings."""
    found: list[dict[str, Any]] = []
    for node in ast.parse(source).body:
        if not isinstance(node, ast.FunctionDef):
            continue
        decs = [d for d in map(_decorator_call, node.decorator_list) if d]
        if "function" not in {name for name, _ in decs}:
            continue
        conn = {k["argName"]: k for n, k in decs if n == "connection"}
        ctx = {k["argName"] for n, k in decs if n == "context"}
        params: list[dict[str, str]] = []
        bindings: list[dict[str, Any]] = []
        for arg in node.args.args:
            kind = _annotation_name(arg)
            if arg.arg in conn and kind in SQL_BINDING_TYPES:
                bindings.append(
                    {
                        "itemType": None,
                        "subType": kind,
                        "alias": conn[arg.arg]["alias"],
                        "name": arg.arg,
                        "direction": "In",
                        "type": "FabricItem",
                    }
                )
            elif arg.arg in ctx and kind in CONTEXT_BINDING_TYPES:
                bindings.append(
                    {
                        "name": arg.arg,
                        "direction": "In",
                        "type": "UserDataFunctionContext",
                    }
                )
            else:
                params.append({"dataType": kind, "name": arg.arg})
        returns = node.returns.id if isinstance(node.returns, ast.Name) else "str"
        found.append(
            {
                "name": node.name,
                "description": (ast.get_docstring(node) or "").splitlines()[0]
                if ast.get_docstring(node)
                else "",
                "params": params,
                "bindings": bindings,
                "returns": returns,
            }
        )
    return found


def connection_aliases(functions: list[dict[str, Any]]) -> set[str]:
    return {b["alias"] for fn_ in functions for b in fn_["bindings"] if "alias" in b}


def definition_json(
    functions: list[dict[str, Any]], workspace_id: str, sql_db_id: str, alias: str
) -> dict[str, Any]:
    return {
        "$schema": SCHEMA_URL,
        "runtime": "PYTHON",
        "connectedDataSources": [
            {
                "alias": alias,
                "artifactId": sql_db_id,
                "artifactType": "SqlDbNative",
                "workspaceId": workspace_id,
            }
        ],
        "functions": [
            {
                "name": f["name"],
                "description": f["description"],
                "isPublicEndpointEnabled": True,  # Entra-authenticated, as in the docs sample
            }
            for f in functions
        ],
        "libraries": {
            "public": [
                {"name": "fabric-user-data-functions", "type": "PYPI", "version": "1.0"}
            ],
            "private": [],
        },
    }


def functions_metadata(functions: list[dict[str, Any]]) -> dict[str, Any]:
    meta = []
    for f in functions:
        http = {
            "methods": ["POST"],
            "route": "",
            "authLevel": "Anonymous",
            "name": "req",
            "direction": "In",
            "type": "HttpTrigger",
        }
        meta.append(
            {
                "name": f["name"],
                "scriptFile": "function_app.py",
                "bindings": [http, *f["bindings"]],
                "fabricProperties": {
                    "fabricMetadataSchemaVersion": "1.1.0",
                    "fabricFunctionParameters": f["params"],
                    "fabricFunctionReturnType": f["returns"],
                },
            }
        )
    return {"runtime": "PYTHON", "functionsMetadata": meta}


def build_parts(
    source: str, workspace_id: str, sql_db_id: str, alias: str
) -> dict[str, str]:
    """``{definition path: text}`` for the UserDataFunction item."""
    functions = parse_functions(source)
    return {
        "definition.json": json.dumps(
            definition_json(functions, workspace_id, sql_db_id, alias), indent=2
        ),
        "function_app.py": source,
        "resources/functions.json": json.dumps(functions_metadata(functions), indent=2),
    }
