"""Deployed-state record: idempotence, atomic save, prefix round-trip."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING

from scripts.demo_deploy import manifest
from scripts.demo_deploy.state import DeployState, default_path, prefix_slug

if TYPE_CHECKING:
    import pytest

WS = "00000000-0000-0000-0000-000000000001"
ITEM = "00000000-0000-0000-0000-000000000002"


def test_missing_file_is_empty(tmp_path: Path) -> None:
    st = DeployState.load(tmp_path / "nope.json")
    assert st.workspaces == {}


def test_slug_and_default_path() -> None:
    assert prefix_slug("") == "default"
    assert prefix_slug("Demo - ") == "demo"
    assert default_path("QA ").name == "qa.json"


def test_record_is_idempotent(tmp_path: Path) -> None:
    st = DeployState(tmp_path / "s.json")
    for _ in range(2):
        st.record_workspace("W", WS, "usecase", "usecase:x")
        st.record_item("W", "Notebook", "nb", ITEM)
        st.record_skip("W", "act", "user-identity-only")
    ws = st.workspaces["W"]
    assert len(st.workspaces) == 1
    assert len(ws["items"]) == 1
    assert len(ws["skipped"]) == 1
    st.record_item("W", "Notebook", "nb", "00000000-0000-0000-0000-000000000003")
    assert len(ws["items"]) == 1
    assert ws["items"][0]["id"].endswith("3")


def test_atomic_save_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "sub" / "s.json"
    st = DeployState(path)
    st.prefix = "P - "
    st.record_workspace("W", WS, "jumpstart", "js:x", jumpstart={"id": "j"})
    st.record_app("https://example.invalid/app", ITEM, WS)
    st.save()
    assert [p.name for p in path.parent.iterdir()] == ["s.json"]
    back = DeployState.load(path)
    assert back.prefix == "P - "
    assert back.workspaces["W"]["jumpstart"] == {"id": "j"}
    assert json.loads(path.read_text(encoding="utf-8"))["app"]["item_id"] == ITEM


def test_prefix_round_trip_and_collisions() -> None:
    ucs = manifest.load_all()
    uc = ucs[0]
    p = manifest.with_prefix(uc, "T - ")
    assert p.workspace_name == "T - " + uc.workspace_name
    assert manifest.load_by_id(uc.id).workspace_name == uc.workspace_name
    # state keyed by the prefixed name round-trips
    st = DeployState(Path("unused.json"))
    st.record_workspace(p.workspace_name, WS, "usecase", f"usecase:{uc.id}")
    assert p.workspace_name in st.workspaces

    # two manifests sharing a workspace and tables collide under the prefixed name
    a = replace(ucs[0], workspace="Shared")
    b = replace(ucs[1], workspace="Shared", gold_tables=ucs[0].gold_tables)
    msgs = manifest.check_workspace_collisions([a, b], "T - ")
    assert msgs
    assert all("T - Shared" in m for m in msgs)
    apart = replace(b, workspace="Other")
    assert manifest.check_workspace_collisions([a, apart], "T - ") == []


def test_ci_masks_recorded_ids_only_in_github_actions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Public run logs must never show workspace/item ids or the hub host."""
    host = "example-0000.invalid"
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    st = DeployState(tmp_path / "s.json")
    st.record_workspace("Demo - A", WS, "usecase", "usecase:a")
    assert capsys.readouterr().out == ""  # local runs print nothing extra

    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    st.record_workspace("Demo - A", WS, "usecase", "usecase:a")
    st.record_item("Demo - A", "Lakehouse", "lh", ITEM)
    st.record_app(f"https://{host}", ITEM, WS)
    masked = {
        line.removeprefix("::add-mask::")
        for line in capsys.readouterr().out.splitlines()
        if line.startswith("::add-mask::")
    }
    assert {WS, ITEM, host, f"https://{host}"} <= masked
    assert WS.replace("-", "") in masked  # Fabric appends dash-less ids to item names
    assert WS.upper() in masked
