"""fpm_inventory_repair: logical-id rewrites for the fpm-fabric-inventory repair."""

import json
from pathlib import Path

import pytest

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


def _with_cross_db_tile() -> dict:
    dash = _dashboard()
    dash["queries"].append(
        {
            "id": "q-views",
            "dataSource": {"kind": "inline", "dataSourceId": INV_SRC},
            "text": 'database("Activity Events").ItemsViews(1h) | count',
        }
    )
    dash["tiles"].append(
        {
            "id": "t3",
            "title": "Items Views",
            "queryRef": {"kind": "query", "queryId": "q-views"},
        }
    )
    return dash


def test_rewrite_dashboard_names_the_activity_cluster_in_cross_db_queries() -> None:
    out, dropped = r.rewrite_dashboard(_with_cross_db_tile(), INV, ACT)
    text = {q["id"]: q["text"] for q in out["queries"]}
    assert text["q-views"] == (
        'cluster("https://act.kusto").database("Activity Events")'
        ".ItemsViews(1h) | count"
    )
    assert text["q-inv"] == "Workspaces | count"
    assert dropped == []


def test_rewrite_dashboard_drops_cross_db_tiles_without_activity_events() -> None:
    out, dropped = r.rewrite_dashboard(_with_cross_db_tile(), INV, None)
    assert [t["id"] for t in out["tiles"]] == ["t1"]
    assert dropped == ["Top 10 Activities", "Items Views"]


def test_rewrite_dashboard_widens_only_the_time_range() -> None:
    dash = _dashboard()
    hour = {"kind": "dynamic", "count": 1, "unit": "hours"}
    dash["parameters"] = [
        {"kind": "duration", "defaultValue": hour},
        {"kind": "string", "defaultValue": {"kind": "all"}},
    ]
    out, _ = r.rewrite_dashboard(dash, INV, ACT)
    assert [p["defaultValue"] for p in out["parameters"]] == [
        r.TIME_RANGE,
        {"kind": "all"},
    ]


SETTINGS_CALL, APPS_CALL = r.POSITIONAL_CALLS


def test_patch_inventory_notebook_selects_columns_once() -> None:
    src = f"    {SETTINGS_CALL}\r\n        {APPS_CALL}\r\n    y = 2\r\n"
    out = r.patch_inventory_notebook(src)
    assert out is not None
    assert f"{SETTINGS_CALL}[['Setting Name', 'Title'," in out
    assert f"{APPS_CALL}[['App Name', 'App Id'," in out
    assert out.count("\r\n") == 3  # line endings kept
    assert r.patch_inventory_notebook(out) is None  # idempotent


def test_patch_inventory_notebook_finishes_a_partial_patch() -> None:
    settings = f"{SETTINGS_CALL}[{r.POSITIONAL_CALLS[SETTINGS_CALL]!r}]"
    out = r.patch_inventory_notebook(f"{settings}\n{APPS_CALL}\n")
    assert out == f"{settings}\n{APPS_CALL}[{r.POSITIONAL_CALLS[APPS_CALL]!r}]\n"


@pytest.mark.parametrize("missing", [SETTINGS_CALL, APPS_CALL])
def test_patch_inventory_notebook_refuses_unknown_source(missing: str) -> None:
    src = "\n".join(call for call in r.POSITIONAL_CALLS if call != missing)
    with pytest.raises(ValueError, match="expected one"):
        r.patch_inventory_notebook(src)


def test_apply_leaves_existing_pipelines_alone(monkeypatch) -> None:
    sent: list[str] = []
    monkeypatch.setattr(r.f, "ensure_item", lambda ws, name, *a: sent.append(name))
    r.apply(
        {
            "ws": "w",
            "pipelines": {"Refresh Inventory": "{}", "Refresh Scanner API": "{}"},
            "existing": {"Refresh Inventory"},
            "notebook": None,
            "dashboard": {"tiles": []},
        }
    )
    assert sent == ["Refresh Scanner API", r.DASHBOARD]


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
            "notebook": None,
            "existing": set(),
        },
    )
    monkeypatch.setattr(r, "apply", lambda p: sent.append("apply"))
    assert r.main(["--source", str(tmp_path)]) == 0
    assert sent == []
    assert "dry run" in capsys.readouterr().out
