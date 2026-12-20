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


# ----------------------------------------------------------------- report-only
def _report_only_env(monkeypatch, tmp_path, *, ws="ws1", gold="gold1", counts=None):  # type: ignore[no-untyped-def]
    """Fake every REST/SQL touchpoint; returns the use case, call log and state."""
    from scripts.demo_deploy import fabric as fab
    from scripts.demo_deploy import model as model_mod
    from scripts.demo_deploy import report as report_mod
    from scripts.demo_deploy.state import DeployState

    log: list[str] = []
    uc = manifest.load_by_id("casino")
    monkeypatch.delenv("FABRIC_POC_HASH_SALT", raising=False)
    monkeypatch.delenv("FABRIC_CAPACITY_ID", raising=False)
    monkeypatch.setattr(fab, "find_workspace", lambda _n: ws)
    monkeypatch.setattr(fab, "find", lambda _w, _n, _t: gold)
    monkeypatch.setattr(
        fab, "lakehouse_sql_endpoint", lambda *_: {"id": "sq", "connectionString": "c"}
    )
    monkeypatch.setattr(
        fab, "refresh_sql_metadata", lambda *_: (log.append("sqlrefresh"), {})[1]
    )
    monkeypatch.setattr(model_mod.time, "sleep", lambda s: log.append(f"sleep {s}"))
    monkeypatch.setattr(fab, "items", lambda _w, _t=None: [])
    for name in ("ensure_workspace", "ensure_lakehouse", "ensure_item", "run_job"):
        monkeypatch.setattr(fab, name, _boom)
    monkeypatch.setattr(cli, "_generate", _boom)
    monkeypatch.setattr(cli.onelake, "upload_file", _boom)
    monkeypatch.setattr(cli.agent_mod, "deploy_agent", _boom)
    monkeypatch.setattr(
        model_mod,
        "count_rows_sql",
        lambda *_: counts if counts is not None else {t: 5 for t in uc.gold_tables},
    )
    monkeypatch.setattr(
        model_mod,
        "fetch_columns_sql",
        lambda *_: {t: [("id", "int")] for t in uc.gold_tables},
    )
    monkeypatch.setattr(
        model_mod, "deploy_model", lambda *_a, **_k: (log.append("model"), "m1")[1]
    )
    monkeypatch.setattr(model_mod, "smoke_dax", lambda *_: "ok")
    monkeypatch.setattr(
        report_mod, "deploy_report", lambda *_a, **_k: log.append("report")
    )
    return uc, log, DeployState(tmp_path / "state.json")


def test_report_only_dry_run_makes_no_calls(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(subprocess, "run", _boom)
    monkeypatch.setattr(urllib.request, "urlopen", _boom)
    monkeypatch.delenv("FABRIC_POC_HASH_SALT", raising=False)
    assert cli.main(["deploy", "casino", "--report-only", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "DRY RUN" in out and "report:" in out and "model:" in out
    assert "pipeline" not in out and "generate" not in out and "upload" not in out


def test_report_only_missing_workspace(monkeypatch, tmp_path, capsys) -> None:  # type: ignore[no-untyped-def]
    uc, log, st = _report_only_env(monkeypatch, tmp_path, ws=None)
    assert cli.deploy_report_only(uc, False, st) == 1
    assert "full deploy" in capsys.readouterr().err
    assert log == []


def test_report_only_missing_gold_lakehouse(monkeypatch, tmp_path, capsys) -> None:  # type: ignore[no-untyped-def]
    uc, log, st = _report_only_env(monkeypatch, tmp_path, gold=None)
    assert cli.deploy_report_only(uc, False, st) == 1
    assert "lh_gold" in capsys.readouterr().err
    assert log == []


def test_report_only_empty_gold_table(monkeypatch, tmp_path, capsys) -> None:  # type: ignore[no-untyped-def]
    uc0 = manifest.load_by_id("casino")
    counts = {t: 5 for t in uc0.gold_tables}
    counts[uc0.gold_tables[0]] = 0
    uc, log, st = _report_only_env(monkeypatch, tmp_path, counts=counts)
    assert cli.deploy_report_only(uc, False, st) == 1
    assert "empty" in capsys.readouterr().err
    assert "model" not in log and "report" not in log


def test_report_only_missing_table_raises_cleanly(
    monkeypatch, tmp_path, capsys
) -> None:  # type: ignore[no-untyped-def]
    from scripts.demo_deploy import model as model_mod

    uc, log, st = _report_only_env(monkeypatch, tmp_path)

    def raiser(*_a):  # type: ignore[no-untyped-def]
        raise RuntimeError("Invalid object name")

    monkeypatch.setattr(model_mod, "count_rows_sql", raiser)
    assert cli.deploy_report_only(uc, False, st) == 1
    assert "could not sync or count" in capsys.readouterr().err
    assert "model" not in log and "report" not in log


def test_report_only_happy_path(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    from scripts.demo_deploy import model as model_mod

    uc, log, st = _report_only_env(monkeypatch, tmp_path)
    monkeypatch.setattr(
        model_mod, "refresh_model", lambda *_: (log.append("refresh"), "Completed")[1]
    )
    assert cli.deploy_report_only(uc, False, st) == 0
    assert log == ["sqlrefresh", "model", "refresh", "report"]
    assert (tmp_path / "state.json").exists()


def _late_columns(uc):  # type: ignore[no-untyped-def]
    """A fetcher whose last gold table has no columns on the first call."""
    calls: list[int] = []

    def fetch(*_a):  # type: ignore[no-untyped-def]
        calls.append(1)
        ready = uc.gold_tables if len(calls) > 1 else uc.gold_tables[:-1]
        return {t: [("id", "int")] for t in ready}

    return fetch


def test_report_only_syncs_again_for_a_late_table(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    from scripts.demo_deploy import model as model_mod

    uc, log, st = _report_only_env(monkeypatch, tmp_path)
    monkeypatch.setattr(model_mod, "fetch_columns_sql", _late_columns(uc))
    monkeypatch.setattr(model_mod, "refresh_model", lambda *_: "Completed")
    assert cli.deploy_report_only(uc, False, st) == 0
    assert log == ["sqlrefresh", "sleep 30", "sqlrefresh", "model", "report"]


def test_full_deploy_syncs_again_for_a_late_table(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    from scripts.demo_deploy import fabric as fab
    from scripts.demo_deploy import model as model_mod

    uc, log, st = _report_only_env(monkeypatch, tmp_path)
    st.record_workspace(uc.workspace_name, "ws1", "usecase", "usecase:casino")
    got: list[dict[str, object]] = []
    monkeypatch.setattr(model_mod, "fetch_columns_sql", _late_columns(uc))
    monkeypatch.setattr(model_mod, "refresh_model", lambda *_: "Completed")
    monkeypatch.setattr(
        model_mod,
        "deploy_model",
        lambda _ws, _uc, _sql, fetch: (got.append(fetch()), "m1")[1],
    )
    monkeypatch.setattr(fab, "ensure_lakehouse", lambda _w, name: name)
    monkeypatch.setattr(fab, "ensure_item", lambda *_: "i1")
    monkeypatch.setattr(fab, "run_job", lambda *_: "j1")
    monkeypatch.setattr(fab, "wait_job", lambda *_: {"status": "Completed"})
    monkeypatch.setattr(cli.onelake, "upload_file", lambda *_: 1)
    monkeypatch.setattr(cli.agent_mod, "deploy_agent", lambda *_: None)
    monkeypatch.setattr(cli, "_governance_step", lambda *_: 0)
    assert cli._deploy_items(uc, "ws1", tmp_path, st) == 0
    assert log == ["sqlrefresh", "sleep 30", "sqlrefresh", "report"]
    assert set(got[0]) == set(uc.gold_tables)


def test_report_only_failed_refresh_does_not_push_report(
    monkeypatch, tmp_path, capsys
) -> None:  # type: ignore[no-untyped-def]
    from scripts.demo_deploy import model as model_mod

    uc, log, st = _report_only_env(monkeypatch, tmp_path)
    monkeypatch.setattr(model_mod, "refresh_model", lambda *_: "Failed")
    assert cli.deploy_report_only(uc, False, st) == 1
    assert "Failed" in capsys.readouterr().out
    assert "report" not in log


# ---------------------------------------------------------------------- export
def _export_env(monkeypatch, status="Succeeded", post=(202, {"id": "e1"})):  # type: ignore[no-untyped-def]
    import time as time_mod

    from scripts.demo_deploy import fabric as fab
    from scripts.demo_deploy import report_export as rx

    calls: list[tuple[str, str]] = []
    monkeypatch.setattr(fab, "find_workspace", lambda _n: "ws1")
    monkeypatch.setattr(fab, "find", lambda *_: "rep1")
    monkeypatch.setattr(time_mod, "sleep", lambda _s: None)

    def fake_pbi(method, path, body=None):  # type: ignore[no-untyped-def]
        calls.append((method, path))
        if method == "POST":
            assert body in ({"format": "PNG"}, {"format": "PDF"})
            return post
        if status == "Failed":
            return 200, {"status": "Failed", "error": {"code": "boom"}}
        return 200, {"status": "Succeeded"}

    monkeypatch.setattr(fab, "pbi", fake_pbi)
    return rx, calls


def _zip_bytes(names: list[str]) -> bytes:
    import io
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for n in names:
            zf.writestr(n, b"png-" + n.encode())
    return buf.getvalue()


def test_export_dry_run_makes_no_calls(monkeypatch, capsys, tmp_path) -> None:  # type: ignore[no-untyped-def]
    from scripts.demo_deploy import fabric as fab
    from scripts.demo_deploy import report_export as rx

    monkeypatch.setattr(urllib.request, "urlopen", _boom)
    monkeypatch.setattr(fab, "token", _boom)
    monkeypatch.setattr(fab, "find_workspace", _boom)
    assert rx.main(["casino", "--out", str(tmp_path / "o")]) == 0
    assert "DRY RUN" in capsys.readouterr().out
    assert not (tmp_path / "o").exists()


def test_export_zip_extracts_pages(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    rx, calls = _export_env(monkeypatch)
    monkeypatch.setattr(rx, "download", lambda *_: _zip_bytes(["p1.png", "p2.png"]))
    out = tmp_path / "o"
    assert rx.main(["casino", "--apply", "--out", str(out)]) == 0
    assert sorted(p.name for p in out.iterdir()) == ["p1.png", "p2.png"]
    assert calls[0][1].endswith("/ExportTo")


def test_export_single_png(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    rx, _ = _export_env(monkeypatch)
    monkeypatch.setattr(rx, "download", lambda *_: b"\x89PNGdata")
    out = tmp_path / "o"
    assert rx.main(["casino", "--apply", "--out", str(out)]) == 0
    assert (out / "casino.png").read_bytes() == b"\x89PNGdata"


def test_export_pdf(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    rx, _ = _export_env(monkeypatch)
    monkeypatch.setattr(rx, "download", lambda *_: b"%PDF-1.7")
    out = tmp_path / "o"
    assert rx.main(["casino", "--apply", "--format", "pdf", "--out", str(out)]) == 0
    assert (out / "casino.pdf").read_bytes() == b"%PDF-1.7"


def test_export_cleans_only_its_default_folder(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    rx, _ = _export_env(monkeypatch)
    monkeypatch.setattr(rx, "download", lambda *_: _zip_bytes(["p1.png"]))
    monkeypatch.setattr(rx, "default_out", lambda uc_id: tmp_path / "default" / uc_id)
    chosen, default = tmp_path / "chosen", tmp_path / "default" / "casino"
    for folder in (chosen, default):
        folder.mkdir(parents=True)
        (folder / "old.png").write_bytes(b"old")
    assert rx.main(["casino", "--apply", "--out", str(chosen)]) == 0
    assert rx.main(["casino", "--apply"]) == 0
    assert sorted(p.name for p in chosen.iterdir()) == ["old.png", "p1.png"]
    assert [p.name for p in default.iterdir()] == ["p1.png"]


def test_export_failed_status(monkeypatch, tmp_path, capsys) -> None:  # type: ignore[no-untyped-def]
    rx, _ = _export_env(monkeypatch, status="Failed")
    monkeypatch.setattr(rx, "download", _boom)
    assert rx.main(["casino", "--apply", "--out", str(tmp_path / "o")]) == 1
    assert "boom" in capsys.readouterr().err


def test_export_refused_post(monkeypatch, tmp_path, capsys) -> None:  # type: ignore[no-untyped-def]
    rx, _ = _export_env(monkeypatch, post=(403, {"error": "Forbidden"}))
    monkeypatch.setattr(rx, "download", _boom)
    assert rx.main(["casino", "--apply", "--out", str(tmp_path / "o")]) == 1
    err = capsys.readouterr().err
    assert "403" in err and "Export reports as image files" in err and "pdf" in err


def test_export_zip_member_cannot_escape(monkeypatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    rx, _ = _export_env(monkeypatch)
    monkeypatch.setattr(
        rx, "download", lambda *_: _zip_bytes(["../evil.png", "..\\evil2.png"])
    )
    out = tmp_path / "sub" / "o"
    assert rx.main(["casino", "--apply", "--out", str(out)]) == 0
    assert sorted(p.name for p in out.iterdir()) == ["evil.png", "evil2.png"]
    assert not (tmp_path / "sub" / "evil.png").exists()


def test_history_days_absent_leaves_commands_unchanged() -> None:
    uc = manifest.load_by_id("casino")
    assert uc.history_days is None
    assert all("--days" not in c for c in cli.generate_commands(uc))


def test_history_days_reaches_both_command_forms() -> None:
    import dataclasses

    uc = manifest.load_by_id("casino")
    flag_gen = dataclasses.replace(uc.generators[0], history_days=None)
    ds_gen = manifest.Generator("doj", 100, None, 400)
    plain_ds = manifest.Generator("sba", 100)
    uc = dataclasses.replace(
        uc, generators=[flag_gen, ds_gen, plain_ds], history_days=90
    )
    cmds = cli.generate_commands(uc)
    assert cmds[0][-2:] == ["--days", "90"] and cmds[0][-4] == flag_gen.flag
    assert cmds[1][-2:] == ["--days", "400"]  # per-generator override wins
    assert cmds[2][-2:] == ["--days", "90"]
    assert cmds[2][-6:-2] == ["--dataset", "sba", "--records", "100"]


def test_local_run_commands_keep_history_days() -> None:
    import dataclasses
    from pathlib import Path

    from scripts.demo_deploy import local_run

    uc = manifest.load_by_id("casino")
    uc = dataclasses.replace(uc, history_days=45)
    cmds = local_run.local_generate_commands(uc, 10, Path("out"))
    assert all(c[-2:] == ["--days", "45"] for c in cmds)
