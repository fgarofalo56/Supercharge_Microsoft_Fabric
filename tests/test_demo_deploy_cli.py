"""CLI: dry-run makes no network and no az/subprocess calls."""

import os
import subprocess
import urllib.request

import pytest

from scripts.demo_deploy import __main__ as cli
from scripts.demo_deploy import manifest, pipeline


def _boom(*_a, **_k):  # type: ignore[no-untyped-def]
    raise AssertionError("network/subprocess call during dry run")


def test_dry_run_casino(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(subprocess, "run", _boom)
    monkeypatch.setattr(subprocess, "Popen", _boom)
    monkeypatch.setattr(urllib.request, "urlopen", _boom)
    monkeypatch.delenv("FABRIC_POC_HASH_SALT", raising=False)
    assert cli.main(["deploy", "casino", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "DRY RUN" in out
    assert "UC - Casino Floor Analytics" in out
    assert "casino_pipeline" in out
    assert "--slots" in out


def test_real_deploy_requires_salt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FABRIC_POC_HASH_SALT", raising=False)
    monkeypatch.setattr(subprocess, "run", _boom)
    with pytest.raises(SystemExit, match="FABRIC_POC_HASH_SALT"):
        cli.main(["deploy", "casino"])


def test_list(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["list"]) == 0
    assert "casino" in capsys.readouterr().out


def test_pipeline_chain() -> None:
    p = pipeline.build_pipeline("ws", [("bronze", "a", "1"), ("silver", "b", "2"), ("gold", "c", "3")])
    acts = p["properties"]["activities"]
    assert acts[0]["dependsOn"] == []
    assert acts[1]["dependsOn"][0]["dependencyConditions"] == ["Succeeded"]
    assert acts[2]["dependsOn"][0]["activity"] == acts[1]["name"]
    assert all(a["type"] == "TridentNotebook" and a["typeProperties"]["workspaceId"] == "ws" for a in acts)


def test_generate_commands_use_manifest_flags() -> None:
    uc = manifest.load_by_id("casino")
    cmds = cli.generate_commands(uc)
    assert len(cmds) == len(uc.generators)
    assert "--slots" in cmds[0]


def test_generate_subprocess_has_pythonpath(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    calls: list[dict] = []  # type: ignore[type-arg]

    def fake_run(cmd, **kwargs):  # type: ignore[no-untyped-def]
        calls.append(kwargs)

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(cli, "SCRATCH", tmp_path)
    monkeypatch.setenv("PYTHONPATH", "/existing/path")
    cli._generate(manifest.load_by_id("casino"))
    assert calls
    for kw in calls:
        assert kw["cwd"] == manifest.REPO_ROOT
        parts = kw["env"]["PYTHONPATH"].split(os.pathsep)
        assert parts[0] == str(manifest.REPO_ROOT)
        assert "/existing/path" in parts


def test_validate_workspace_selects_matching_manifests(  # type: ignore[no-untyped-def]
    monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    monkeypatch.setattr(cli, "validate_one", lambda uc: [uc.id] + ["OK"] * 6)
    ws = manifest.load_by_id("veteran-access-explorer").workspace_name
    assert cli.main(["validate", "--workspace", ws]) == 0
    assert "veteran-access-explorer" in capsys.readouterr().out


def test_validate_unknown_workspace_errors() -> None:
    with pytest.raises(SystemExit):
        cli.main(["validate", "--workspace", "No Such Workspace"])


def test_collision_gives_nonzero_exit(  # type: ignore[no-untyped-def]
    monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    monkeypatch.setattr(
        cli, "check_workspace_collisions", lambda _m: ["workspace 'W': 'a' and 'b' both claim x"]
    )
    assert cli.main(["deploy", "casino", "--dry-run"]) == 2
    assert "'a' and 'b'" in capsys.readouterr().err
    assert cli.main(["validate", "casino"]) == 2
