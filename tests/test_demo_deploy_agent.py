"""agent.py: Data Agent definition."""

import base64
import json
from typing import Any

import pytest

from scripts.demo_deploy import agent, manifest

COLUMNS = {
    "gold_slot_performance": [("zone", "varchar"), ("net_win", "float")],
    "gold_compliance_reporting": [("ctr_filed", "bigint")],
    "gold_financial_summary": [("total_volume", "decimal")],
}


def _parts() -> dict[str, Any]:
    uc = manifest.load_by_id("casino")
    d = agent.build_definition(uc, "ws", "lh", "lh_gold", COLUMNS)
    return {p["path"]: json.loads(base64.b64decode(p["payload"])) for p in d["parts"]}


def test_min_fewshots() -> None:
    assert agent.MIN_FEWSHOTS == 3
    uc = manifest.load_by_id("casino")
    uc.fewshots = uc.fewshots[:2]
    with pytest.raises(ValueError, match="few-shots"):
        agent.build_definition(uc, "ws", "lh", "lh_gold", COLUMNS)


def test_draft_layout_and_instructions() -> None:
    parts = _parts()
    assert "Files/Config/data_agent.json" in parts
    stage = parts["Files/Config/draft/stage_config.json"]
    assert "casino" in stage["aiInstructions"].lower()
    assert len(parts["Files/Config/draft/lakehouse-tables-lh_gold/fewshots.json"]["fewShots"]) >= 3


def test_datasource_element_tree() -> None:
    ds = _parts()["Files/Config/draft/lakehouse-tables-lh_gold/datasource.json"]
    assert ds["type"] == "lakehouse_tables"
    assert ds["artifactId"] == "lh"
    schemas = ds["elements"][0]
    assert schemas["type"] == "schema_grouping"
    dbo = schemas["children"][0]
    assert dbo["type"] == "lakehouse_tables.schema"
    grouping = dbo["children"][0]
    assert grouping["type"] == "table_grouping"
    tables = grouping["children"]
    assert {t["display_name"] for t in tables} == set(COLUMNS)
    assert all(t["type"] == "lakehouse_tables.table" and t["is_selected"] for t in tables)
    assert all(c["type"] == "lakehouse_tables.column" for c in tables[0]["children"])


def test_published_copy_and_publish_info() -> None:
    parts = _parts()
    draft = {p for p in parts if "/draft/" in p}
    published = {p.replace("/draft/", "/published/") for p in draft}
    assert published <= set(parts)
    assert "Files/Config/publish_info.json" in parts
    d = "Files/Config/draft/lakehouse-tables-lh_gold/datasource.json"
    assert parts[d]["elements"] and parts[d.replace("/draft/", "/published/")] == parts[d]


def test_unpublished_has_no_published_parts() -> None:
    uc = manifest.load_by_id("casino")
    d = agent.build_definition(uc, "ws", "lh", "lh_gold", COLUMNS, publish=False)
    assert not any("/published/" in p["path"] for p in d["parts"])
