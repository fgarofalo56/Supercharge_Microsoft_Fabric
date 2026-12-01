"""convert.py: Databricks source -> ipynb."""

import base64
import json

from scripts.demo_deploy.convert import (
    Lakehouse,
    notebook_definition,
    py_to_cells,
    py_to_ipynb,
)

SRC = """# Databricks notebook source
# MAGIC %md
# MAGIC # Title
# MAGIC
# MAGIC body

# COMMAND ----------

x = 1
y = 2

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT 1

# COMMAND ----------
"""

LH = Lakehouse("lh-id", "lh_silver", "ws-id")


def test_cell_splitting_and_header_dropped() -> None:
    cells = py_to_cells(SRC)
    assert [c["cell_type"] for c in cells] == ["markdown", "code", "code"]
    assert "Databricks notebook source" not in json.dumps(cells)


def test_md_magic_becomes_markdown() -> None:
    md = py_to_cells(SRC)[0]
    assert "".join(md["source"]) == "# Title\n\nbody"


def test_sql_magic_becomes_sql_cell() -> None:
    sql = py_to_cells(SRC)[2]
    assert sql["cell_type"] == "code"
    assert "".join(sql["source"]) == "%%sql\nSELECT 1"


def test_plain_code_cell() -> None:
    assert "".join(py_to_cells(SRC)[1]["source"]) == "x = 1\ny = 2"


def test_lakehouse_metadata() -> None:
    bronze = Lakehouse("b-id", "lh_bronze", "ws-id")
    nb = py_to_ipynb(SRC, LH, [bronze, LH])
    lakehouse = nb["metadata"]["dependencies"]["lakehouse"]
    assert lakehouse["default_lakehouse"] == "lh-id"
    assert lakehouse["default_lakehouse_name"] == "lh_silver"
    assert lakehouse["default_lakehouse_workspace_id"] == "ws-id"
    assert {k["id"] for k in lakehouse["known_lakehouses"]} == {"b-id", "lh-id"}


def test_notebook_definition_payload() -> None:
    d = notebook_definition(SRC, LH)
    assert d["format"] == "ipynb"
    part = d["parts"][0]
    assert part["path"] == "notebook-content.ipynb"
    assert part["payloadType"] == "InlineBase64"
    nb = json.loads(base64.b64decode(part["payload"]))
    assert len(nb["cells"]) == 3
