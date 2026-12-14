"""Tests for scripts/demo_deploy/extras (all mocked, no network)."""

from __future__ import annotations

import ast
import io
import json
import os
import sys
import types
import zipfile
from pathlib import Path
from unittest import mock

import pytest

from scripts.demo_deploy.extras import _common as c
from scripts.demo_deploy.extras import cms, jumpstarts, openfda
from scripts.demo_deploy.state import DeployState

EXTRAS = Path(c.__file__).parent
WS = "00000000-0000-0000-0000-000000000001"
CAP = "00000000-0000-0000-0000-000000000002"


@pytest.fixture
def state(tmp_path: Path) -> DeployState:
    return DeployState(tmp_path / "state.json")


def _sample_zip() -> bytes:
    """Minimal archive shaped like the sample repo at the pinned commit."""
    buf = io.BytesIO()
    top = f"fabric-samples-healthcare-{c.SAMPLES_COMMIT}/"
    art = io.BytesIO()
    pipe = {
        "properties": {
            "activities": [{"name": n, "typeProperties": {}} for n in cms.NOTEBOOKS_LH]
        }
    }
    with zipfile.ZipFile(art, "w") as az:
        az.writestr("cms_pipeline.DataPipeline/pipeline-content.json", json.dumps(pipe))
        az.writestr(
            "CMS_Direct_Lake_Star_Schema.SemanticModel/definition/expressions.tmdl",
            'Sql.Database("old.example", "old-id")',
        )
        az.writestr(
            "CMS Medicare Part D Star Schema.Report/definition.pbir",
            json.dumps(
                {"datasetReference": {"byConnection": {"pbiModelDatabaseName": "x"}}}
            ),
        )
        for name, ds in (
            ("cms_lh_data_agent.DataAgent", "lakehouse-tables-cms_lakehouse"),
            ("cms_sm_data_agent.DataAgent", "semantic-model-cms_semantic_model"),
        ):
            az.writestr(f"data_agents/{name}/.platform", "{}")
            az.writestr(
                f"data_agents/{name}/Files/Config/draft/{ds}/datasource.json",
                json.dumps({"type": "lakehouse_tables", "elements": []}),
            )
    with zipfile.ZipFile(buf, "w") as zf:
        base = top + cms.SAMPLE_DIR + "/"
        for nb in cms.NOTEBOOKS_LH.values():
            zf.writestr(base + nb + ".ipynb", json.dumps({"cells": []}))
        zf.writestr(base + "demoautomation/artifacts.zip", art.getvalue())
    return buf.getvalue()


# ----------------------------------------------------------------- static scans
def test_no_spark_side_calls_or_subprocess_tokens() -> None:
    files = list(EXTRAS.glob("*.py"))
    assert files
    for f in files:
        text = f.read_text(encoding="utf-8")
        assert "notebookutils" not in text, f.name
        assert "mssparkutils" not in text, f.name
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = ast.unparse(node.func)
                if fn.startswith("subprocess."):
                    src = ast.unparse(node)
                    assert "get-access-token" not in src, f.name
                    assert "'az'" not in src, f.name
        assert "get-access-token" not in text, f.name


# ---------------------------------------------------------------------- openFDA
def test_openfda_build_refuses_without_confirmation(state: DeployState) -> None:
    with mock.patch.object(openfda.fabric, "run_job") as run_job:
        with pytest.raises(openfda.LongRunningNotConfirmedError, match="400 GB"):
            openfda.deploy_openfda(WS, "FDA", state)
        run_job.assert_not_called()
    assert state.workspaces == {}
    for word in ("HOURS", "storage", "capacity"):
        assert word in openfda.LONG_RUNNING_WARNING


def test_openfda_build_dry_run_when_confirmed(state: DeployState) -> None:
    out = openfda.deploy_openfda(
        WS, "FDA", state, dry_run=True, confirm_long_running=True
    )
    assert "DataPipeline fda_ds_silver_pipeline" in out["plan"]
    assert out["jobs"] == {}


# ------------------------------------------------------------------- jumpstarts
def test_allow_list_nonempty_and_english_only() -> None:
    ids = jumpstarts.JUMPSTART_ALLOW_LIST
    assert ids and len(ids) == len(set(ids))
    assert "hochschul-insights" not in ids
    for text in (*ids, *jumpstarts.JUMPSTARTS.values()):
        assert text.isascii()


def _fake_js_module() -> tuple[types.SimpleNamespace, mock.Mock]:
    js = mock.Mock()
    return types.SimpleNamespace(jumpstart=js), js


def test_install_only_allow_listed_ids(state: DeployState) -> None:
    mod, js = _fake_js_module()
    with (
        mock.patch.dict(sys.modules, {"fabric_jumpstart": mod}),
        mock.patch.object(jumpstarts.fabric, "ensure_workspace", return_value=WS),
        mock.patch.object(jumpstarts.fabric, "items", return_value=[]),
    ):
        with pytest.raises(ValueError, match="allow-list"):
            jumpstarts.install_jumpstarts(CAP, state, ids=["hochschul-insights"])
        js.install.assert_not_called()
        res = jumpstarts.install_jumpstarts(
            CAP, state, prefix="T-", ids=["retail-sales"]
        )
    assert res["retail-sales"]["status"] == "installed"
    (call,) = js.install.call_args_list
    assert call.args[0] in jumpstarts.JUMPSTART_ALLOW_LIST
    assert call.kwargs["workspace_id"] == WS
    assert call.kwargs["unattended"] is True
    assert "T-JS - Real-Time Retail Sales Monitoring" in state.workspaces
    assert state.workspaces["T-JS - Real-Time Retail Sales Monitoring"]["kind"] == (
        "jumpstart"
    )


def test_install_env_is_scoped_and_restored(state: DeployState) -> None:
    mod, js = _fake_js_module()
    seen: list[str | None] = []
    js.install.side_effect = lambda *a, **k: seen.append(
        os.environ.get(jumpstarts.CREDENTIAL_ENV)
    )
    os.environ.pop(jumpstarts.CREDENTIAL_ENV, None)
    with (
        mock.patch.dict(sys.modules, {"fabric_jumpstart": mod}),
        mock.patch.object(jumpstarts.fabric, "ensure_workspace", return_value=WS),
        mock.patch.object(jumpstarts.fabric, "items", return_value=[]),
    ):
        jumpstarts.install_jumpstarts(CAP, state, ids=["retail-sales"])
    assert seen == ["AzureCliCredential"]
    assert jumpstarts.CREDENTIAL_ENV not in os.environ


def test_install_failure_is_recorded_and_continues(state: DeployState) -> None:
    mod, js = _fake_js_module()
    js.install.side_effect = [RuntimeError("boom"), None]
    with (
        mock.patch.dict(sys.modules, {"fabric_jumpstart": mod}),
        mock.patch.object(jumpstarts.fabric, "ensure_workspace", return_value=WS),
        mock.patch.object(jumpstarts.fabric, "items", return_value=[]),
    ):
        res = jumpstarts.install_jumpstarts(
            CAP, state, ids=["retail-sales", "grid-intelligence"]
        )
    assert res["retail-sales"]["status"] == "failed"
    assert res["grid-intelligence"]["status"] == "installed"


# -------------------------------------------------------------------- cache/CMS
def test_fetch_uses_pinned_sha(tmp_path: Path) -> None:
    urls: list[str] = []

    def fake(url: str) -> bytes:
        urls.append(url)
        return _sample_zip()

    root = c.fetch_samples(tmp_path, download=fake)
    assert urls == [c.SAMPLES_ZIP_URL]
    assert c.SAMPLES_COMMIT in urls[0]
    assert len(c.SAMPLES_COMMIT) == 40
    assert (root / cms.SAMPLE_DIR / "01-DownloadCMSDataCsvFiles.ipynb").is_file()
    c.fetch_samples(tmp_path, download=fake)  # cached: no second download
    assert len(urls) == 1


def _patch_fabric(created: list[tuple[str, str]]):
    def ensure_item(ws, name, typ, definition=None, description="", **_):
        created.append((typ, name))
        return f"id-{name}"

    return mock.patch.multiple(
        cms.fabric,
        ensure_item=mock.Mock(side_effect=ensure_item),
        lakehouse_sql_endpoint=mock.Mock(
            return_value={"id": "ep-id", "connectionString": "ep.example"}
        ),
        run_job=mock.Mock(return_value="job-1"),
        find=mock.Mock(return_value=None),
        lro=mock.Mock(),
    )


def test_cms_deploy_records_items(state: DeployState, tmp_path: Path) -> None:
    created: list[tuple[str, str]] = []
    with (
        _patch_fabric(created),
        mock.patch.object(c, "download_zip", return_value=_sample_zip()),
    ):
        out = cms.deploy_cms(WS, "CMS", state, cache_dir=tmp_path)
    items = {(i["type"], i["name"]) for i in state.workspaces["CMS"]["items"]}
    assert ("Lakehouse", "cms_lakehouse") in items
    assert ("SemanticModel", "cms_semantic_model") in items
    assert ("Report", "cms_report") in items
    assert ("DataPipeline", "cms_pipeline") in items
    assert out["jobs"] == {"cms_pipeline": "job-1"}
    assert state.workspaces["CMS"]["kind"] == "showcase"
    assert state.path.is_file()


def test_cms_service_principal_never_creates_user_only_types(
    state: DeployState,
) -> None:
    created: list[tuple[str, str]] = []
    with _patch_fabric(created):
        rec = c.Recorder(state, WS, "CMS", is_service_principal=True)
        state.record_workspace("CMS", WS, "showcase", "t")
        for typ in sorted(c.USER_ONLY_TYPES):
            assert rec.item(typ, f"x_{typ}") is None
        assert rec.item("Lakehouse", "lh") == "id-lh"
    assert created == [("Lakehouse", "lh")]
    skipped = {s["name"]: s["reason"] for s in state.workspaces["CMS"]["skipped"]}
    assert set(skipped) == {f"x_{t}" for t in c.USER_ONLY_TYPES}
    assert set(skipped.values()) == {"user-identity-only"}


def test_cms_sp_deploy_creates_only_allowed_types(
    state: DeployState, tmp_path: Path
) -> None:
    created: list[tuple[str, str]] = []
    with (
        _patch_fabric(created),
        mock.patch.object(c, "download_zip", return_value=_sample_zip()),
    ):
        cms.deploy_cms(WS, "CMS", state, cache_dir=tmp_path, is_service_principal=True)
    assert not {t for t, _ in created} & c.USER_ONLY_TYPES
    assert created


def _finish_mocks(
    monkeypatch: pytest.MonkeyPatch, status: str = "Completed", refresh: str = ""
) -> list[str]:
    log: list[str] = []
    monkeypatch.setattr(cms.fabric, "find", lambda _ws, name, _t: f"id-{name}")
    monkeypatch.setattr(
        cms.fabric,
        "wait_job",
        lambda *_a, **_k: log.append("wait") or {"status": status},
    )
    monkeypatch.setattr(
        cms.fabric,
        "pipeline_activity_runs",
        lambda *_a: [
            {"activityName": "DownloadCMSDataset", "status": "Failed"},
            {"activityName": "CreateCMSDataFlatTable", "status": "Skipped"},
        ],
    )
    monkeypatch.setattr(
        cms.fabric, "lakehouse_sql_endpoint", lambda *_a: {"id": "ep-id"}
    )
    monkeypatch.setattr(
        cms.fabric, "refresh_sql_metadata", lambda _ws, ep: log.append(f"sync {ep}")
    )
    monkeypatch.setattr(
        cms.model_mod,
        "refresh_model",
        lambda _ws, sm: log.append(f"refresh {sm}") or refresh or "Completed",
    )
    return log


def test_finish_cms_data_syncs_then_refreshes(monkeypatch: pytest.MonkeyPatch) -> None:
    log = _finish_mocks(monkeypatch)
    cms.finish_cms_data(WS, "job-1")
    assert log == ["wait", "sync ep-id", "refresh id-cms_semantic_model"]


def test_finish_cms_data_names_the_failed_activity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    log = _finish_mocks(monkeypatch, status="Failed")
    with pytest.raises(RuntimeError, match=r"ended Failed \(failed: DownloadCMS"):
        cms.finish_cms_data(WS, "job-1")
    assert log == ["wait"]


def test_finish_cms_data_raises_on_failed_refresh(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _finish_mocks(monkeypatch, refresh="SubmitFailed(400: secret-id)")
    with pytest.raises(RuntimeError, match=r"refresh ended SubmitFailed$"):
        cms.finish_cms_data(WS, "job-1")


def test_finish_cms_data_timeout_hides_the_job_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _finish_mocks(monkeypatch)
    monkeypatch.setattr(
        cms.fabric, "wait_job", mock.Mock(side_effect=TimeoutError("job job-1"))
    )
    with pytest.raises(RuntimeError, match="still running after 60 min") as err:
        cms.finish_cms_data(WS, "job-1")
    assert "job-1" not in str(err.value)


def test_cms_dry_run_touches_nothing(state: DeployState) -> None:
    with _patch_fabric([]) as _:
        out = cms.deploy_cms(WS, "CMS", state, dry_run=True)
        assert not cms.fabric.ensure_item.called
    assert "Lakehouse cms_lakehouse" in out["plan"]
    assert state.workspaces["CMS"]["items"] == []
