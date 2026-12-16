"""Shared-workspace collision check and deploy lock."""

from __future__ import annotations

import copy
import os
import subprocess
import sys
from typing import TYPE_CHECKING

import pytest
import yaml

from scripts.demo_deploy import __main__ as cli
from scripts.demo_deploy import manifest
from scripts.demo_deploy.manifest import UseCase, check_workspace_collisions, parse

if TYPE_CHECKING:
    from pathlib import Path

CASINO = manifest.USECASES_DIR / "casino.yaml"


def _make(
    uc_id: str,
    workspace: str | None = "VA - Test",
    gold: str = "gold_x",
    target: str | None = None,
    nb_stem: str | None = None,
) -> UseCase:
    """A casino-derived manifest with distinct names unless overridden."""
    with CASINO.open(encoding="utf-8") as fh:
        data = copy.deepcopy(yaml.safe_load(fh))
    data["id"] = uc_id
    data["title"] = f"Title {uc_id}"
    if workspace:
        data["workspace"] = workspace
    data["gold_tables"] = [gold]
    data["measures"] = [{**m, "table": gold} for m in data["measures"][:1]]
    data["relationships"] = []
    data.pop("visual", None)
    data.pop("report", None)
    data["uploads"] = [
        {"source": "a.parquet", "target": target or f"Files/output/{uc_id}.parquet"}
    ]
    # Distinct (nonexistent) notebooks: no table refs, stems unique unless overridden.
    data["notebooks"] = {
        layer: [f"notebooks/{layer}/{nb_stem or uc_id}_{layer}.py"]
        for layer in manifest.LAYERS
    }
    return parse(data, source=uc_id)


def test_same_workspace_same_table_reported() -> None:
    problems = check_workspace_collisions(
        [_make("a", gold="g_t"), _make("b", gold="g_t")]
    )
    assert len(problems) == 1
    assert "'a'" in problems[0] and "'b'" in problems[0] and "g_t" in problems[0]


def test_different_workspaces_do_not_collide() -> None:
    a = _make(
        "a", workspace="VA - One", gold="g_t", target="Files/x.parquet", nb_stem="s"
    )
    b = _make(
        "b", workspace="VA - Two", gold="g_t", target="Files/x.parquet", nb_stem="s"
    )
    assert check_workspace_collisions([a, b]) == []


def test_distinct_names_same_workspace_ok() -> None:
    assert (
        check_workspace_collisions([_make("a", gold="g_a"), _make("b", gold="g_b")])
        == []
    )


def test_files_target_collision() -> None:
    problems = check_workspace_collisions(
        [
            _make("a", gold="g_a", target="Files/s.csv"),
            _make("b", gold="g_b", target="Files/s.csv"),
        ]
    )
    assert len(problems) == 1 and "Files/s.csv" in problems[0]


def test_notebook_stem_collision() -> None:
    problems = check_workspace_collisions(
        [_make("a", gold="g_a", nb_stem="same"), _make("b", gold="g_b", nb_stem="same")]
    )
    assert any("notebook stem 'same_bronze'" in p for p in problems)


def test_default_workspace_is_title_based() -> None:
    a = _make("a", workspace=None, gold="g_t")
    b = _make("b", workspace=None, gold="g_t")
    assert (
        check_workspace_collisions([a, b]) == []
    )  # titles differ -> different workspaces


def test_real_manifests_have_no_collisions() -> None:
    assert check_workspace_collisions(manifest.load_all()) == []


# ---- deploy lock ---------------------------------------------------------------


def test_lock_refuses_live_pid(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lock = tmp_path / "deploy.lock"
    holder = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        lock.write_text(
            f"{holder.pid} other 2026-01-01T00:00:00+00:00\n", encoding="utf-8"
        )
        monkeypatch.setenv(cli.ENV_LOCK, str(lock))
        with pytest.raises(SystemExit, match="another deploy"), cli.deploy_lock("mine"):
            pass
        assert lock.exists()  # not removed by the refused attempt
    finally:
        holder.kill()
        holder.wait()


def test_lock_replaces_stale_pid(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    lock = tmp_path / "sub" / "deploy.lock"
    lock.parent.mkdir()
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait()
    lock.write_text(f"{dead.pid} old 2026-01-01T00:00:00+00:00\n", encoding="utf-8")
    monkeypatch.setenv(cli.ENV_LOCK, str(lock))
    with cli.deploy_lock("mine"):
        body = lock.read_text(encoding="utf-8").split()
        assert body[0] == str(os.getpid()) and body[1] == "mine"
    assert "stale" in capsys.readouterr().out
    assert not lock.exists()


def test_lock_removed_on_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lock = tmp_path / "deploy.lock"
    monkeypatch.setenv(cli.ENV_LOCK, str(lock))
    with pytest.raises(RuntimeError), cli.deploy_lock("x"):
        raise RuntimeError("boom")
    assert not lock.exists()
