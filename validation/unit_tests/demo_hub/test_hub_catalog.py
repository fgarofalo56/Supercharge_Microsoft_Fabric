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


# ---------------------------------------------------------------- governance fields
LABEL_ID = "11111111-2222-3333-4444-555555555555"
TAG_ID = "66666666-7777-8888-9999-000000000000"


def _gov_setup(monkeypatch: Any, label_id: str | None, tags: bool = True) -> Any:
    """A real manifest, its target items live (with tags), a label read back."""
    from scripts.demo_deploy import governance as gov
    from scripts.demo_deploy import manifest as mf

    uc = mf.load_by_id("public-health-safe-sharing")
    live = []
    for n, t in enumerate(gov.targets(uc)):
        item = _item(t.type, t.name, f"item-{n}")
        if tags:
            item["tags"] = [{"id": TAG_ID, "displayName": "synthetic-data"}]  # type: ignore[assignment]
        live.append(item)

    def call(method: str, path: str, *a: Any, **k: Any) -> tuple[int, dict, Any]:
        body: dict[str, Any] = {}
        if label_id:
            body = {"sensitivityLabel": {"id": label_id}}
        return 200, {}, body

    monkeypatch.setattr(hc.f, "call", call)
    return uc, live


def test_governance_present_names_only(monkeypatch: Any) -> None:
    from scripts.demo_deploy import governance as gov

    uc, live = _gov_setup(monkeypatch, LABEL_ID)
    cfg = gov.resolve(uc)
    gv = hc.governance_for(
        uc.workspace_name, WS1, live, [uc], "", {LABEL_ID: cfg.label}
    )
    assert gv == {
        "tags": ["synthetic-data"],
        "label": cfg.label,
        "shareable": True,  # manifest public_shareable AND live label matches
    }
    assert LABEL_ID not in json.dumps(gv) and TAG_ID not in json.dumps(gv)


def test_governance_partial_label_unknown_is_not_shareable(monkeypatch: Any) -> None:
    uc, live = _gov_setup(monkeypatch, LABEL_ID)
    gv = hc.governance_for(uc.workspace_name, WS1, live, [uc], "", {})
    assert gv == {"tags": ["synthetic-data"], "label": None, "shareable": False}


def test_governance_tags_without_a_label_read_back_is_unknown(
    monkeypatch: Any,
) -> None:
    uc, live = _gov_setup(monkeypatch, None)  # tags on the items, no label read
    gv = hc.governance_for(uc.workspace_name, WS1, live, [uc], "", {LABEL_ID: "x"})
    assert gv == {"tags": ["synthetic-data"], "label": None, "shareable": None}


def test_governance_shareable_needs_every_item_labelled(monkeypatch: Any) -> None:
    from scripts.demo_deploy import governance as gov

    uc, live = _gov_setup(monkeypatch, LABEL_ID)
    cfg = gov.resolve(uc)
    non_lake = [it for it in live if it["type"] != "Lakehouse"]
    assert len(non_lake) >= 2
    unlabelled = non_lake[0]["id"]

    def call(method: str, path: str, *a: Any, **k: Any) -> tuple[int, dict, Any]:
        if path.endswith("/" + unlabelled):
            return 200, {}, {}  # this item carries no label
        return 200, {}, {"sensitivityLabel": {"id": LABEL_ID}}

    monkeypatch.setattr(hc.f, "call", call)
    gv = hc.governance_for(
        uc.workspace_name, WS1, live, [uc], "", {LABEL_ID: cfg.label}
    )
    assert gv is not None
    assert gv["shareable"] is False and gv["label"] is None


def test_governance_absent_when_nothing_applied(monkeypatch: Any) -> None:
    uc, live = _gov_setup(monkeypatch, None, tags=False)
    assert hc.governance_for(uc.workspace_name, WS1, live, [uc], "", {}) is None


def test_governance_absent_without_manifest(monkeypatch: Any) -> None:
    uc, live = _gov_setup(monkeypatch, LABEL_ID)
    assert hc.governance_for("Demo - A", WS1, live, [uc], "", {LABEL_ID: "x"}) is None


def test_build_catalog_governance_key_only_when_known(
    monkeypatch: Any, tmp_path: Path
) -> None:
    from scripts.demo_deploy import governance as gov
    from scripts.demo_deploy import manifest as mf

    uc = mf.load_by_id("public-health-safe-sharing")
    st = DeployState(tmp_path / "s.json")
    st.record_workspace("Demo - A", WS1, "usecase", "usecase:a")
    st.record_workspace(uc.workspace_name, WS_PRIVATE, "usecase", "usecase:p")
    live = {
        WS1: [_item("Lakehouse", "lh", "i1")],
        WS_PRIVATE: [_item("Lakehouse", "lh", "i2")],  # nothing governed on it
    }
    _patch(monkeypatch, live)
    monkeypatch.setattr(mf, "load_all", lambda: [uc])
    monkeypatch.setattr(gov, "load_local", lambda: gov.LocalConfig())
    cat = hc.build_catalog(st)
    assert all("governance" not in w for w in cat["workspaces"])


def test_build_catalog_survives_governance_failure(
    monkeypatch: Any, tmp_path: Path
) -> None:
    from scripts.demo_deploy import manifest as mf

    st = DeployState(tmp_path / "s.json")
    st.record_workspace("Demo - A", WS1, "usecase", "usecase:a")
    _patch(monkeypatch, {WS1: [_item("Lakehouse", "lh", "i1")]})

    def boom() -> list[Any]:
        raise RuntimeError("no manifests")

    monkeypatch.setattr(mf, "load_all", boom)
    assert len(hc.build_catalog(st)["workspaces"]) == 1


def test_build_catalog_adds_governance_for_governed_workspace(
    monkeypatch: Any, tmp_path: Path
) -> None:
    from scripts.demo_deploy import governance as gov
    from scripts.demo_deploy import manifest as mf

    uc, live = _gov_setup(monkeypatch, LABEL_ID)
    label = gov.resolve(uc).label
    st = DeployState(tmp_path / "s.json")
    st.record_workspace("Demo - A", WS1, "usecase", "usecase:a")
    st.record_workspace(uc.workspace_name, WS_PRIVATE, "usecase", "usecase:p")
    monkeypatch.setattr(hc.f, "token", lambda *a, **k: _jwt({"tid": TID}))
    monkeypatch.setattr(
        hc.f, "items", lambda ws, typ=None: live if ws == WS_PRIVATE else []
    )
    monkeypatch.setattr(mf, "load_all", lambda: [uc])
    local = gov.LocalConfig(label_ids={label: LABEL_ID})
    monkeypatch.setattr(gov, "load_local", lambda: local)
    by_name = {w["name"]: w for w in hc.build_catalog(st)["workspaces"]}
    assert "governance" not in by_name["Demo - A"]  # no manifest for it
    assert by_name[uc.workspace_name]["governance"]["label"] == label
    assert LABEL_ID not in json.dumps(by_name[uc.workspace_name]["governance"])
