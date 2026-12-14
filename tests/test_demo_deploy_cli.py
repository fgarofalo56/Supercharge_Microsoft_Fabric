"""CLI: dry-run makes no network and no az/subprocess calls."""

import os
import subprocess
import urllib.request

import pytest

from scripts.demo_deploy import __main__ as cli
from scripts.demo_deploy import manifest, pipeline


def _boom(*_a, **_k):  # type: ignore[no-untyped-def]
    raise AssertionError("network/subprocess call during dry run")


def test_dry_run_casino(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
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
    p = pipeline.build_pipeline(
        "ws", [("bronze", "a", "1"), ("silver", "b", "2"), ("gold", "c", "3")]
    )
    acts = p["properties"]["activities"]
    assert acts[0]["dependsOn"] == []
    assert acts[1]["dependsOn"][0]["dependencyConditions"] == ["Succeeded"]
    assert acts[2]["dependsOn"][0]["activity"] == acts[1]["name"]
    assert all(
        a["type"] == "TridentNotebook" and a["typeProperties"]["workspaceId"] == "ws"
        for a in acts
    )


def test_generate_commands_use_manifest_flags() -> None:
    uc = manifest.load_by_id("casino")
    cmds = cli.generate_commands(uc)
    assert len(cmds) == len(uc.generators)
    assert "--slots" in cmds[0]


def test_generate_subprocess_has_pythonpath(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:  # type: ignore[no-untyped-def]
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
        cli,
        "check_workspace_collisions",
        lambda _m: ["workspace 'W': 'a' and 'b' both claim x"],
    )
    assert cli.main(["deploy", "casino", "--dry-run"]) == 2
    assert "'a' and 'b'" in capsys.readouterr().err
    assert cli.main(["validate", "casino"]) == 2


# ------------------------------------------------------------------ governance
def test_governance_plan_cli_makes_no_calls(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from scripts.demo_deploy import fabric

    monkeypatch.setattr(subprocess, "run", _boom)
    monkeypatch.setattr(urllib.request, "urlopen", _boom)
    monkeypatch.setattr(fabric, "token", _boom)
    assert cli.main(["governance", "plan", "casino"]) == 0
    out = capsys.readouterr().out
    assert "[dry-run]" in out and "<workspace-id>" in out


def test_governance_plan_unknown_use_case() -> None:
    assert cli.main(["governance", "plan", "no-such-case"]) == 2


def test_deploy_dry_run_prints_governance_step(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(urllib.request, "urlopen", _boom)
    assert cli.main(["deploy", "casino", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "governance:" in out and "--governance apply" in out


def test_deploy_governance_flag_choices() -> None:
    with pytest.raises(SystemExit):
        cli.main(["deploy", "casino", "--governance", "bogus"])


def test_restore_requires_snapshot() -> None:
    with pytest.raises(SystemExit):
        cli.main(["governance", "restore", "casino"])


def test_governance_scan_fails_closed_without_scanner(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path
) -> None:  # type: ignore[no-untyped-def]
    from scripts.demo_deploy import governance

    monkeypatch.setattr(governance, "SCANNER_PATH", tmp_path / "missing.py")
    assert cli.main(["governance", "scan", "casino"]) == 1
    assert "fail closed" in capsys.readouterr().out


def test_hub_false_use_cases_are_left_out_of_all(
    monkeypatch: pytest.MonkeyPatch, tmp_path
) -> None:  # type: ignore[no-untyped-def]
    from scripts.demo_deploy import hub

    profiles = tmp_path / "p.yaml"
    profiles.write_text(
        "everything: {usecases: all, jumpstarts: []}\n"
        "explicit: {usecases: [one, hidden], jumpstarts: []}\n"
        "fine: {usecases: [one], jumpstarts: []}\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(hub, "PROFILES_PATH", profiles)
    monkeypatch.setattr(hub, "list_ids", lambda: ["hidden", "one"])
    visible = {"one": True, "hidden": False}

    class _UC:
        def __init__(self, uid: str) -> None:
            self.hub = visible[uid]

    monkeypatch.setattr(hub, "load_by_id", lambda uid: _UC(uid))
    assert hub.load_profile("everything")["usecases"] == ["one"]
    assert hub.load_profile("fine")["usecases"] == ["one"]
    with pytest.raises(hub.PreflightError, match="hub: false"):
        hub.load_profile("explicit")
    assert "hidden" in hub.list_ids()  # the id is still listed


def test_list_ids_still_returns_hub_false(tmp_path) -> None:  # type: ignore[no-untyped-def]
    import yaml

    src = manifest.USECASES_DIR / "casino.yaml"
    raw = yaml.safe_load(src.read_text(encoding="utf-8"))
    raw["id"] = "hidden-case"
    raw["hub"] = False
    (tmp_path / "hidden-case.yaml").write_text(yaml.safe_dump(raw), encoding="utf-8")
    assert manifest.list_ids(tmp_path) == ["hidden-case"]
    assert manifest.load_by_id("hidden-case", tmp_path).hub is False


def test_governance_scan_tmdl_dir_that_is_missing_or_empty_fails(
    capsys: pytest.CaptureFixture[str], tmp_path
) -> None:  # type: ignore[no-untyped-def]
    assert cli.main(["governance", "scan", "casino", "--tmdl-dir", str(tmp_path)]) == 1
    assert "no *.tmdl" in capsys.readouterr().out
    missing = str(tmp_path / "nope")
    assert cli.main(["governance", "scan", "casino", "--tmdl-dir", missing]) == 1
    assert "not a directory" in capsys.readouterr().out
