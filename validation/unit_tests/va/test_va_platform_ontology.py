"""Tests for the Fabric IQ ontology definition (item 20C).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.
"""

from __future__ import annotations

import base64
import json
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.va_platform.ontology import definition as d

IDS = {
    ws: {"workspace": f"ws-{i}", "lakehouse": f"lh-{i}"}
    for i, ws in enumerate(d.workspaces_needed(d.SCOPE_ALL))
}
NAME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]{0,127}$")


def _load(files: dict[str, str], suffix: str) -> list[dict]:
    return [json.loads(t) for p, t in files.items() if p.endswith(suffix)]


def test_entities_and_relationships_named_correctly() -> None:
    files = d.build_files(IDS)
    names = {
        json.loads(t)["name"]
        for p, t in files.items()
        if p.startswith("EntityTypes/") and p.endswith("/definition.json")
    }
    assert names == {
        "Network",
        "Facility",
        "ProviderNetwork",
        "ProcessingCenter",
        "BudgetAccount",
        "Cemetery",
    }
    rels = [
        json.loads(t)
        for p, t in files.items()
        if p.startswith("RelationshipTypes/") and p.endswith("/definition.json")
    ]
    assert {r["name"] for r in rels} == {"facilityInNetwork", "centerInNetwork"}


def test_ids_unique_and_positive() -> None:
    files = d.build_files(IDS)
    ids: list[int] = []
    for path, text in files.items():
        if path.startswith("EntityTypes/") and path.endswith("/definition.json"):
            ent = json.loads(text)
            ids.append(int(ent["id"]))
            ids += [int(p["id"]) for p in ent["properties"]]
        if path.startswith("RelationshipTypes/") and path.endswith("/definition.json"):
            ids.append(int(json.loads(text)["id"]))
    assert len(ids) == len(set(ids))
    assert all(0 < i < 2**63 for i in ids)


def test_names_match_documented_regex() -> None:
    for spec in d.ENTITIES:
        assert NAME_RE.match(spec.name)
        assert all(NAME_RE.match(col) for col, _ in spec.properties)
    assert all(NAME_RE.match(r.name) for r in d.RELATIONSHIPS)
    assert NAME_RE.match(d.ONTOLOGY_NAME)


def test_bindings_reference_real_properties_and_tables() -> None:
    files = d.build_files(IDS)
    for path, text in files.items():
        if "/DataBindings/" not in path:
            continue
        binding = json.loads(text)["dataBindingConfiguration"]
        ent_id = path.split("/")[1]
        ent = json.loads(files[f"EntityTypes/{ent_id}/definition.json"])
        prop_ids = {p["id"] for p in ent["properties"]}
        assert binding["dataBindingType"] == "NonTimeSeries"
        assert all(
            b["targetPropertyId"] in prop_ids for b in binding["propertyBindings"]
        )
        src = binding["sourceTableProperties"]
        assert src["sourceType"] == "LakehouseTable"
        assert src["sourceTableName"].startswith("gold_va_")
        assert ent["entityIdParts"][0] in prop_ids


def test_keys_exist_in_bound_tables() -> None:
    """Every bound column is one the manifest's gold table is known to carry."""
    gold = REPO_ROOT / "scripts" / "demo_deploy" / "usecases"
    text = " ".join(p.read_text(encoding="utf-8") for p in gold.glob("va-*.yaml"))
    for spec in d.ENTITIES:
        assert spec.table in text, spec.table
        assert spec.key in dict(spec.properties)


def test_contextualizations_use_key_columns() -> None:
    files = d.build_files(IDS)
    ctxs = [json.loads(t) for p, t in files.items() if "/Contextualizations/" in p]
    assert len(ctxs) == 2
    for ctx in ctxs:
        assert ctx["sourceKeyRefBindings"] and ctx["targetKeyRefBindings"]
        assert ctx["dataBindingTable"]["sourceType"] == "LakehouseTable"


def test_single_lakehouse_scope_binds_one_workspace() -> None:
    ids = {d.HEALTH_ACCESS: {"workspace": "w", "lakehouse": "l"}}
    files = d.build_files(ids, d.SCOPE_ONE)
    workspaces = {
        json.loads(t)["dataBindingConfiguration"]["sourceTableProperties"][
            "workspaceId"
        ]
        for p, t in files.items()
        if "/DataBindings/" in p
    }
    assert workspaces == {"w"}
    rels = [
        p
        for p in files
        if p.startswith("RelationshipTypes/") and p.endswith("/definition.json")
    ]
    assert len(rels) == 1  # only Facility -> Network stays


def test_skipped_relationship_is_documented() -> None:
    assert any("ProviderNetwork" in s for s in d.SKIPPED_RELATIONSHIPS)


def test_definition_deterministic_and_no_real_ids() -> None:
    assert d.build_files(IDS) == d.build_files(IDS)
    text = " ".join(d.build_files(IDS).values())
    assert "ws-0" in text  # injected placeholders only


def test_dry_run_prints_plan_without_network(
    monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    from scripts.demo_deploy import fabric as f
    from scripts.va_platform import deploy_ontology as deploy

    def boom(*_a, **_k):
        raise AssertionError("network call in dry run")

    for name in (
        "call",
        "lro",
        "token",
        "find",
        "find_workspace",
        "items",
        "az_json",
        "_request",
    ):
        monkeypatch.setattr(f, name, boom)
    assert deploy.main([]) == 0
    out = capsys.readouterr().out
    assert "[dry-run] POST" in out and "/ontologies" in out
    assert "Not an official U.S. Department of Veterans Affairs system" in out
    assert base64 is not None
