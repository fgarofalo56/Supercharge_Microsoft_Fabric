"""local-run harness: docker command construction, cell planning, stub surface.

No Docker, no network, no pyspark: subprocess is monkeypatched.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts.demo_deploy import local_run
from scripts.demo_deploy.local import runner
from scripts.demo_deploy.manifest import load_by_id

NOTEBOOK = """# Databricks notebook source
# MAGIC %md
# MAGIC # Title

# COMMAND ----------

# MAGIC %pip install foo

# COMMAND ----------

# MAGIC %sql
# MAGIC -- a comment
# MAGIC SELECT 1;
# MAGIC SELECT ';' AS semi

# COMMAND ----------

x = 1
print(x)
"""


def test_plan_cells_routes_each_kind() -> None:
    plans = runner.plan_cells(NOTEBOOK)
    assert [p.action for p in plans] == ["skip-markdown", "skip-magic", "sql", "code"]
    assert plans[3].source.startswith("x = 1")
    assert runner.split_sql(plans[2].source) == ["SELECT 1", "SELECT ';' AS semi"]


def test_plan_cells_indexes_are_stable() -> None:
    assert [p.index for p in runner.plan_cells(NOTEBOOK)] == [0, 1, 2, 3]


def test_stub_surface(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    stub = runner.build_stub(lakehouse="lh_silver")
    for name in ("put", "mkdirs", "ls", "exists", "rm"):
        assert callable(getattr(stub.fs, name))
    assert stub.mssparkutils is stub
    assert stub.notebook.getArgument("x", "dflt") == "dflt"
    assert stub.runtime.context["defaultLakehouseName"] == "lh_silver"

    stub.fs.mkdirs("Files/a")
    stub.fs.put("Files/a/f.txt", "hi", True)
    assert stub.fs.exists("Files/a/f.txt")
    assert [f.name for f in stub.fs.ls("Files/a")] == ["f.txt"]
    stub.fs.rm("Files/a", True)
    assert not stub.fs.exists("Files/a")

    with pytest.raises(runner.NotebookExit) as ex:
        stub.notebook.exit("done")
    assert ex.value.value == "done"
    with pytest.raises(runner.NotAvailableLocallyError, match="not available locally"):
        stub.credentials.getToken("storage")
    with pytest.raises(runner.NotAvailableLocallyError):
        stub.fs.ls("abfss://x@y/z")


def test_notebook_exit_is_not_swallowed_by_except_exception() -> None:
    assert not issubclass(runner.NotebookExit, Exception)


def test_image_tag_is_hash_of_dockerfile(tmp_path: Path) -> None:
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_bytes(b"FROM x\nRUN y\n")
    b.write_bytes(b"FROM x\r\nRUN y\r\n")
    assert local_run.image_tag(a) == local_run.image_tag(b)
    assert local_run.image_tag(a).startswith("demo-deploy-local:")
    b.write_bytes(b"FROM z\n")
    assert local_run.image_tag(a) != local_run.image_tag(b)


def test_docker_run_command_mounts_and_env() -> None:
    repo, work = Path("E:/repo"), Path("E:/repo/temp/demo-deploy-local/uc")
    cmd = local_run.docker_run_command("demo-deploy-local:abc", repo, work, "gold")
    assert cmd[:3] == ["docker", "run", "--rm"]
    assert "E:/repo:/repo:ro" in cmd
    assert f"{work.as_posix()}:/scratch" in cmd
    assert "demo-deploy-local:abc" in cmd
    assert cmd[-2:] == ["--only", "gold"]
    # salt is forwarded by name only, never by value
    assert "FABRIC_POC_HASH_SALT" in cmd
    assert not any(a.startswith("FABRIC_POC_HASH_SALT=") for a in cmd)


def test_docker_run_command_rerun_flag() -> None:
    repo, work = Path("E:/repo"), Path("E:/repo/temp/w")
    assert "--rerun" not in local_run.docker_run_command("t", repo, work)
    assert "--rerun" in local_run.docker_run_command("t", repo, work, rerun=True)


def test_rerun_cannot_combine_with_only() -> None:
    with pytest.raises(SystemExit):
        local_run.run_local(load_by_id("casino"), only="gold", rerun=True)


def test_cli_wires_rerun(monkeypatch: pytest.MonkeyPatch) -> None:
    from scripts.demo_deploy import __main__ as cli

    seen: dict[str, object] = {}

    def fake(uc: object, count: int, keep: bool, only: object, rerun: bool = False) -> int:
        seen.update(rerun=rerun, only=only)
        return 0

    monkeypatch.setattr(local_run, "run_local", fake)
    assert cli.main(["local-run", "casino", "--rerun"]) == 0
    assert seen["rerun"] is True
    assert cli.main(["local-run", "casino"]) == 0
    assert seen["rerun"] is False


def test_runner_rerun_arg_parsing(monkeypatch: pytest.MonkeyPatch) -> None:
    got: dict[str, object] = {}

    def fake_run(plan: Path, scratch: Path, repo: Path, only: object, rerun: bool) -> int:
        got["rerun"] = rerun
        return 0

    monkeypatch.setattr(runner, "run", fake_run)
    assert runner.main(["--plan", "p", "--scratch", "s", "--rerun"]) == 0
    assert got["rerun"] is True
    with pytest.raises(SystemExit):
        runner.main(["--plan", "p", "--scratch", "s", "--rerun", "--only", "gold"])


def test_generate_commands_override_count_and_output(tmp_path: Path) -> None:
    uc = load_by_id("casino")
    cmds = local_run.local_generate_commands(uc, 123, tmp_path)
    assert len(cmds) == len(uc.generators)
    for cmd in cmds:
        assert cmd[cmd.index("--output") + 1] == str(tmp_path)
        assert "123" in cmd
    fin = local_run.local_generate_commands(load_by_id("financial-fraud-detection"), 50, tmp_path)
    assert "--dataset" in fin[0] and fin[0][-1] == "50"


def test_run_local_orchestration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[list[str]] = []

    def fake_run(cmd: list[str], **_k: object) -> subprocess.CompletedProcess[bytes]:
        calls.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setenv("FABRIC_POC_HASH_SALT", "x")
    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(local_run.shutil, "which", lambda _n: "docker")
    uc = load_by_id("financial-fraud-detection")
    assert local_run.run_local(uc, 10, work_root=tmp_path) == 0
    kinds = [c[0] if c[0] == "docker" else "gen" for c in calls]
    assert kinds.count("gen") == 1
    assert [c[1] for c in calls if c[0] == "docker"][:1] == ["image"]  # inspect first
    assert any(c[:2] == ["docker", "run"] for c in calls)
    plan = (tmp_path / uc.id / "plan.json").read_text(encoding="utf-8")
    assert "gold_fraud_scores" in plan


def test_run_local_requires_salt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("FABRIC_POC_HASH_SALT", raising=False)
    with pytest.raises(SystemExit, match="FABRIC_POC_HASH_SALT"):
        local_run.run_local(load_by_id("financial-fraud-detection"))
