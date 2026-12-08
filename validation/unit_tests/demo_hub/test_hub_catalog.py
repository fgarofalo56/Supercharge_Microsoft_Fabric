"""Catalog generator: allow-list from state, deep links, tenant from token."""

from __future__ import annotations

import base64
import json
from typing import TYPE_CHECKING, Any

from scripts.demo_deploy import hub_catalog as hc
from scripts.demo_deploy.state import DeployState

if TYPE_CHECKING:
    from pathlib import Path

TID = "00000000-0000-0000-0000-0000000000aa"
WS1 = "00000000-0000-0000-0000-000000000001"
WS_PRIVATE = "00000000-0000-0000-0000-000000000009"


def _jwt(claims: dict[str, str]) -> str:
    body = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return f"h.{body}.s"


def _item(t: str, n: str, i: str) -> dict[str, str]:
    return {"type": t, "displayName": n, "id": i}


def _patch(
    monkeypatch: Any, live: dict[str, list[dict[str, str]]], gone: tuple[str, ...] = ()
) -> list[str]:
    calls: list[str] = []

    def call(method: str, path: str, *a: Any, **k: Any) -> tuple[int, dict, Any]:
        calls.append(path)
        ws = path.split("/")[1] if path.startswith("workspaces/") else ""
        return (404 if ws in gone else 200), {}, {}

    monkeypatch.setattr(hc.f, "token", lambda *a, **k: _jwt({"tid": TID}))
    monkeypatch.setattr(hc.f, "call", call)
    monkeypatch.setattr(hc.f, "items", lambda ws, typ=None: live[ws])
    return calls


def test_link_formats() -> None:
    assert hc.link(TID, WS1) == (
        f"https://app.fabric.microsoft.com/groups/{WS1}/list"
        f"?ctid={TID}&experience=fabric-developer"
    )
    assert hc.link(TID, WS1, "Notebook", "i1") == (
        f"https://app.fabric.microsoft.com/groups/{WS1}/synapsenotebooks/i1"
        f"?ctid={TID}&experience=fabric-developer"
    )
    for typ, route in hc.ROUTE.items():
        assert f"/{route}/x?" in (hc.link(TID, WS1, typ, "x") or "")
    assert hc.link(TID, WS1, "Mystery", "x") is None


def test_tenant_from_token() -> None:
    assert hc.tenant_from_token(_jwt({"tid": TID})) == TID


def test_unrecorded_workspace_excluded(monkeypatch: Any, tmp_path: Path) -> None:
    st = DeployState(tmp_path / "s.json")
    st.record_workspace("Demo - A", WS1, "usecase", "usecase:a", description="d")
    live = {
        WS1: [
            _item("Notebook", "zz", "i2"),
            _item("Lakehouse", "lh", "i1"),
            _item("SQLEndpoint", "lh", "i3"),
            _item("Mystery", "m", "i4"),
        ],
        WS_PRIVATE: [_item("Lakehouse", "secret", "i9")],  # never in state
    }
    calls = _patch(monkeypatch, live)
    cat = hc.build_catalog(st)
    assert cat["tenant"] == TID
    assert cat["prefix"] == ""
    assert [w["id"] for w in cat["workspaces"]] == [WS1]
    assert WS_PRIVATE not in json.dumps(cat)
    assert "workspaces" not in calls  # no discovery listing
    ws = cat["workspaces"][0]
    assert ws["kind"] == "usecase" and ws["jumpstart"] is None
    assert [(i["type"], i["name"]) for i in ws["items"]] == [
        ("Lakehouse", "lh"),
        ("Mystery", "m"),
        ("Notebook", "zz"),
    ]
    assert ws["items"][1]["url"] is None


def test_gone_workspace_omitted_with_warning(
    monkeypatch: Any, tmp_path: Path, capsys: Any
) -> None:
    st = DeployState(tmp_path / "s.json")
    st.record_workspace("Demo - A", WS1, "va", "x")
    _patch(monkeypatch, {WS1: []}, gone=(WS1,))
    assert hc.build_catalog(st)["workspaces"] == []
    err = capsys.readouterr().err
    assert "gone live" in err
    assert WS1 not in err


def test_write_catalog_prints_counts_only(
    monkeypatch: Any, tmp_path: Path, capsys: Any
) -> None:
    st = DeployState(tmp_path / "s.json")
    st.record_workspace("P - A", WS1, "jumpstart", "js", jumpstart={"k": 1})
    _patch(monkeypatch, {WS1: [_item("Lakehouse", "lh", "i1")]})
    out = tmp_path / "o" / "cat.json"
    assert hc.write_catalog(st, out) == 0
    assert WS1 not in capsys.readouterr().out
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["workspaces"][0]["jumpstart"] == {"k": 1}


def test_catalog_records_prefix(monkeypatch: Any, tmp_path: Path) -> None:
    """The hub resolves curated (unprefixed) names through this field."""
    st = DeployState(tmp_path / "s.json")
    st.prefix = "Hub Verify - "
    st.record_workspace("Hub Verify - A", WS1, "usecase", "usecase:a")
    _patch(monkeypatch, {WS1: [_item("Lakehouse", "lh", "i1")]})
    cat = hc.build_catalog(st)
    assert cat["prefix"] == "Hub Verify - "
    assert [w["name"] for w in cat["workspaces"]] == ["Hub Verify - A"]
