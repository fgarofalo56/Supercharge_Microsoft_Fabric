"""Databricks-source ``.py`` notebook -> Fabric ipynb definition.

Cells split on ``# COMMAND ----------``. ``# MAGIC %md`` becomes a markdown
cell, ``# MAGIC %sql`` a code cell starting ``%%sql``. The default lakehouse is
bound through ``metadata.dependencies.lakehouse`` (see prior-art
``notebook_with_lakehouse``).
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from .fabric import part

HEADER = "# Databricks notebook source"
SEPARATOR = "# COMMAND ----------"
MAGIC = "# MAGIC"


@dataclass(frozen=True)
class Lakehouse:
    id: str
    name: str
    workspace_id: str


def _strip_magic(line: str) -> str:
    """Remove the ``# MAGIC `` prefix (a bare ``# MAGIC`` is an empty line)."""
    if line.startswith(MAGIC + " "):
        return line[len(MAGIC) + 1 :]
    if line.strip() == MAGIC:
        return ""
    return line


def _cell(lines: list[str]) -> dict[str, Any] | None:
    # Trim blank edges.
    while lines and not lines[0].strip():
        lines = lines[1:]
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    if not lines:
        return None
    first = lines[0].strip()
    body: list[str]
    if lines[0].startswith(MAGIC) and all(
        ln.startswith(MAGIC) or not ln.strip() for ln in lines
    ):
        body = [_strip_magic(ln) for ln in lines]
        directive = body[0].strip()
        if directive == "%md":
            kind, body = "markdown", body[1:]
        elif directive == "%sql":
            kind, body = "code", ["%%sql", *body[1:]]
        else:
            kind = "code"
    else:
        kind, body = "code", list(lines)
    del first
    source = [ln + "\n" for ln in body[:-1]] + [body[-1]] if body else []
    cell: dict[str, Any] = {"cell_type": kind, "metadata": {}, "source": source}
    if kind == "code":
        cell["execution_count"] = None
        cell["outputs"] = []
    return cell


def py_to_cells(text: str) -> list[dict[str, Any]]:
    """Split Databricks notebook source into ipynb cells."""
    lines = text.replace("\r\n", "\n").split("\n")
    if lines and lines[0].strip() == HEADER:
        lines = lines[1:]
    cells: list[dict[str, Any]] = []
    current: list[str] = []
    for line in [*lines, SEPARATOR]:
        if line.strip() == SEPARATOR:
            cell = _cell(current)
            if cell:
                cells.append(cell)
            current = []
        else:
            current.append(line)
    return cells


def py_to_ipynb(
    text: str, default: Lakehouse, known: list[Lakehouse] | None = None
) -> dict[str, Any]:
    """Build the ipynb document with the lakehouse binding in its metadata."""
    known_ids = [{"id": lh.id} for lh in (known or [])]
    if not any(k["id"] == default.id for k in known_ids):
        known_ids.insert(0, {"id": default.id})
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "cells": py_to_cells(text),
        "metadata": {
            "language_info": {"name": "python"},
            "kernel_info": {"name": "synapse_pyspark"},
            "kernelspec": {
                "name": "synapse_pyspark",
                "display_name": "Synapse PySpark",
            },
            "dependencies": {
                "lakehouse": {
                    "default_lakehouse": default.id,
                    "default_lakehouse_name": default.name,
                    "default_lakehouse_workspace_id": default.workspace_id,
                    "known_lakehouses": known_ids,
                }
            },
        },
    }


def notebook_definition(
    text: str, default: Lakehouse, known: list[Lakehouse] | None = None
) -> dict[str, Any]:
    """Fabric notebook definition payload (ipynb format, base64 part)."""
    nb = py_to_ipynb(text, default, known)
    return {
        "format": "ipynb",
        "parts": [part("notebook-content.ipynb", json.dumps(nb))],
    }
