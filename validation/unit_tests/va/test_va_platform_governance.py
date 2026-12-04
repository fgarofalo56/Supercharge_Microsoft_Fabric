"""Tests for the OneLake security and catalog metadata script (item 20B).

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.va_platform import governance as g

GOLD_COLUMNS = Path(
    os.environ.get(
        "VA_GOLD_COLUMNS_MD", REPO_ROOT / "temp" / "va-showcase" / "gold_columns.md"
    )
)


def test_descriptions_fit_and_cover_every_manifest() -> None:
    manifests = g.load_manifests()
    assert len(manifests) >= 20
    targets = g.description_targets(manifests)
    assert targets
    for _ws, _name, _typ, text in targets:
        assert 0 < len(text) <= g.MAX_DESCRIPTION
    types = {t[2] for t in targets}
    assert types == {"SemanticModel", "Report", "DataAgent", "Lakehouse"}
    lakehouses = [t for t in targets if t[2] == "Lakehouse"]
    assert all(t[1] == "lh_gold" for t in lakehouses)
    assert len({t[0] for t in lakehouses}) == len(lakehouses)


def test_fit_trims_on_word_boundary() -> None:
    out = g.fit("word " * 100, 30)
    assert len(out) <= 30 and out.endswith(".")


def test_row_role_filters_network_14() -> None:
    role = g.row_role({"microsoftEntraMembers": []})
    rule = role["decisionRules"][0]
    assert rule["effect"] == "Permit"
    rows = rule["constraints"]["rows"]
    assert {r["tablePath"] for r in rows} == {f"/Tables/{t}" for t in g.ACCESS_TABLES}
    for r in rows:
        assert r["value"].endswith("WHERE network_id = 'Network 14'")
    assert role["members"] == {"microsoftEntraMembers": []}


def test_column_role_hides_cost_columns() -> None:
    role = g.column_role({"microsoftEntraMembers": []})
    cols = role["decisionRules"][0]["constraints"]["columns"]
    assert {c["tablePath"] for c in cols} == {f"/Tables/{t}" for t in g.CCARE_COLUMNS}
    for c in cols:
        assert not set(c["columnNames"]) & set(g.HIDDEN_COST_COLUMNS)
        assert c["columnEffect"] == "Permit" and c["columnAction"] == ["Read"]


@pytest.mark.skipif(
    not GOLD_COLUMNS.exists(), reason="live gold column list not present"
)
def test_columns_match_live_gold_list() -> None:
    text = GOLD_COLUMNS.read_text(encoding="utf-8")
    for table, names in g.CCARE_COLUMNS.items():
        line = next(ln for ln in text.splitlines() if f"`{table}`" in ln)
        live = {part.strip().split(" ")[0] for part in line.split(":", 1)[1].split(",")}
        assert set(names) | set(g.HIDDEN_COST_COLUMNS) == live, table
    for table in g.ACCESS_TABLES:
        line = next(ln for ln in text.splitlines() if f"`{table}`" in ln)
        assert "network_id" in line


def test_tables_exist_in_manifests() -> None:
    manifests = {
        m.stem: m.read_text(encoding="utf-8")
        for m in (REPO_ROOT / "scripts" / "demo_deploy" / "usecases").glob("va-*.yaml")
    }
    wait = manifests["va-health-access-wait-times"]
    care = manifests["va-community-care"]
    assert all(t in wait for t in g.ACCESS_TABLES)
    assert all(t in care for t in g.CCARE_COLUMNS)


def test_merge_keeps_existing_roles_and_replaces_ours() -> None:
    default = {
        "name": "DefaultReader",
        "id": "server-id",
        "eTag": "e",
        "decisionRules": [{"effect": "Permit"}],
        "members": {"fabricItemMembers": [{"itemAccess": ["ReadAll"]}]},
    }
    stale = {"name": g.ROLE_ROWS, "decisionRules": []}
    merged = g.merge_roles([default, stale], [g.row_role({}), g.column_role({})])
    names = [r["name"] for r in merged]
    assert names == ["DefaultReader", g.ROLE_ROWS, g.ROLE_COLUMNS]
    kept = merged[0]
    assert kept["decisionRules"] == default["decisionRules"]
    assert kept["members"] == default["members"]
    assert "id" not in kept and "eTag" not in kept
    assert merged[1] is not stale


def test_dry_run_makes_no_network_call(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    from scripts.demo_deploy import fabric as f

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
    assert g.main([]) == 0
    out = capsys.readouterr().out
    assert "DRY RUN" in out
    assert "PUT workspaces/" in out and "dataAccessRoles" in out
    assert "admin/tags/bulkCreateTags" in out
    assert "Not an official U.S. Department of Veterans Affairs system" in out
    assert not re.search(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", out
    )
    json.dumps(out)  # printable


def test_no_members_by_default() -> None:
    assert (
        g.row_role({"microsoftEntraMembers": []})["members"]["microsoftEntraMembers"]
        == []
    )
