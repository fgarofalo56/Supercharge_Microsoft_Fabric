"""fpm_inventory_repair: logical-id rewrites for the fpm-fabric-inventory repair."""

import json
from pathlib import Path

from scripts.demo_deploy.extras import fpm_inventory_repair as r

NB_LOGICAL = "logical-notebook-id"
INV_SRC = "source-inventory"
ACT_SRC = "source-activity"


def _dashboard() -> dict:
    return {
        "dataSources": [
            {
                "name": "Platform Inventory",
                "id": INV_SRC,
                "clusterUri": "",
                "database": "logical-db",
                "workspace": r.ZERO_GUID,
            },
            {
                "name": "Activity Events",
                "id": ACT_SRC,
                "clusterUri": "",
                "database": "",
                "workspace": "upstream-ws",
            },
        ],
        "queries": [
            {
                "id": "q-inv",
                "dataSource": {"kind": "inline", "dataSourceId": INV_SRC},
                "text": "Workspaces | count",
            },
            {
                "id": "q-act",
                "dataSource": {"kind": "inline", "dataSourceId": ACT_SRC},
                "text": "ActivityEvents | count",
            },
        ],
        "tiles": [
            {
                "id": "t1",
                "title": "Workspaces",
                "queryRef": {"kind": "query", "queryId": "q-inv"},
            },
            {
                "id": "t2",
                "title": "Top 10 Activities",
                "queryRef": {"kind": "query", "queryId": "q-act"},
            },
        ],
    }


INV = {"clusterUri": "https://inv.kusto", "database": "inv-db", "workspace": "inv-ws"}
ACT = {"clusterUri": "https://act.kusto", "database": "act-db", "workspace": "act-ws"}


def test_rewrite_pipeline_swaps_logical_and_zero_ids() -> None:
    content = json.dumps({"notebookId": NB_LOGICAL, "workspaceId": r.ZERO_GUID})
    out = json.loads(r.rewrite_pipeline(content, {NB_LOGICAL: "real-nb"}, "real-ws"))
    assert out == {"notebookId": "real-nb", "workspaceId": "real-ws"}


def test_rewrite_dashboard_binds_both_sources() -> None:
    src = _dashboard()
    out, dropped = r.rewrite_dashboard(src, INV, ACT)
    by_name = {s["name"]: s for s in out["dataSources"]}
    assert by_name["Platform Inventory"] == {**src["dataSources"][0], **INV}
    assert by_name["Activity Events"]["workspace"] == "act-ws"
    assert len(out["tiles"]) == 2 and dropped == []
    assert src["dataSources"][0]["database"] == "logical-db"  # input not mutated


def test_rewrite_dashboard_drops_activity_tiles_without_that_jumpstart() -> None:
    out, dropped = r.rewrite_dashboard(_dashboard(), INV, None)
    assert [s["name"] for s in out["dataSources"]] == ["Platform Inventory"]
    assert [q["id"] for q in out["queries"]] == ["q-inv"]
    assert [t["id"] for t in out["tiles"]] == ["t1"]
    assert dropped == ["Top 10 Activities"]


def test_logical_id_reads_platform_file(tmp_path: Path) -> None:
    item = tmp_path / "X.Notebook"
    item.mkdir()
    (item / ".platform").write_text(
        json.dumps({"config": {"logicalId": NB_LOGICAL}}), encoding="utf-8"
    )
    assert r.logical_id(item) == NB_LOGICAL


def test_main_dry_run_sends_nothing(monkeypatch, tmp_path: Path, capsys) -> None:
    sent: list[str] = []
    monkeypatch.setattr(
        r,
        "plan",
        lambda src: {
            "ws": "w",
            "pipelines": {"Refresh Inventory": "{}"},
            "dashboard": {"tiles": []},
            "dropped": [],
            "activity": True,
        },
    )
    monkeypatch.setattr(r, "apply", lambda p: sent.append("apply"))
    assert r.main(["--source", str(tmp_path)]) == 0
    assert sent == []
    assert "dry run" in capsys.readouterr().out
