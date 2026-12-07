"""Host side of ``python -m scripts.demo_deploy local-run <use-case>``.

Generates a small dataset on the host, then runs the manifest's notebooks inside
a pinned Spark 3.5 + Delta 3.2 + Python 3.11 container (Fabric runtime 1.3
equivalent) via ``local/runner.py``. Needs Docker; no Java or pyspark on the host.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

from .manifest import REPO_ROOT, UseCase

LOCAL_DIR = Path(__file__).parent / "local"
DOCKERFILE = LOCAL_DIR / "Dockerfile"
IMAGE_REPO = "demo-deploy-local"
WORK_ROOT = REPO_ROOT / "temp" / "demo-deploy-local"
DEFAULT_COUNT = 2000
ENV_SALT = "FABRIC_POC_HASH_SALT"
LAKEHOUSE_DIR = "lakehouses"  # under the per-use-case work dir


def image_tag(dockerfile: Path = DOCKERFILE) -> str:
    """``demo-deploy-local:<hash of Dockerfile>`` (line endings normalised)."""
    data = dockerfile.read_bytes().replace(b"\r\n", b"\n")
    return f"{IMAGE_REPO}:{hashlib.sha256(data).hexdigest()[:12]}"


def image_exists(tag: str) -> bool:
    res = subprocess.run(
        ["docker", "image", "inspect", tag], capture_output=True, check=False
    )
    return res.returncode == 0


def build_command(tag: str) -> list[str]:
    return ["docker", "build", "-t", tag, "-f", str(DOCKERFILE), str(LOCAL_DIR)]


def ensure_image() -> str:
    tag = image_tag()
    if image_exists(tag):
        return tag
    print(
        f"building {tag} (first build downloads ~1-2 GB, a few minutes)...", flush=True
    )
    subprocess.run(build_command(tag), check=True)
    return tag


def local_generate_commands(uc: UseCase, count: int, out_dir: Path) -> list[list[str]]:
    """The deploy generate commands, with every record count overridden."""
    from . import __main__ as cli

    small = dataclasses.replace(
        uc, generators=[dataclasses.replace(g, records=count) for g in uc.generators]
    )
    cmds = []
    for cmd in cli.generate_commands(small):
        cmd = list(cmd)
        cmd[cmd.index("--output") + 1] = str(out_dir)
        cmds.append(cmd)
    return cmds


def docker_run_command(
    tag: str, repo: Path, work: Path, only: str | None = None, rerun: bool = False
) -> list[str]:
    """Container invocation: repo read-only, work dir read-write, no network.

    The salt is forwarded by name only (``-e NAME``), so its value never appears
    on a command line.
    """
    cmd = [
        "docker",
        "run",
        "--rm",
        "--network",
        "none",
        "-v",
        f"{repo.as_posix()}:/repo:ro",
        "-v",
        f"{work.as_posix()}:/scratch",
        "-e",
        ENV_SALT,
        "-e",
        "PYTHONDONTWRITEBYTECODE=1",
        "-e",
        "SPARK_LOCAL_IP=127.0.0.1",  # no network: skip hostname resolution
        "-e",
        "SPARK_LOCAL_HOSTNAME=localhost",
        tag,
        "--plan",
        "/scratch/plan.json",
        "--scratch",
        f"/scratch/{LAKEHOUSE_DIR}",
    ]
    if rerun:
        cmd.append("--rerun")
    if only:
        cmd += ["--only", only]
    return cmd


def plan_payload(uc: UseCase) -> dict[str, object]:
    return {
        "id": uc.id,
        "notebooks": uc.notebooks,
        "uploads": [{"source": u.source, "target": u.target} for u in uc.uploads],
        "gold_tables": uc.gold_tables,
    }


def run_local(
    uc: UseCase,
    count: int = DEFAULT_COUNT,
    keep: bool = False,
    only: str | None = None,
    work_root: Path = WORK_ROOT,
    rerun: bool = False,
) -> int:
    if rerun and only:
        raise SystemExit(
            "error: --rerun runs the whole chain; it cannot be combined with --only"
        )
    if not os.environ.get(ENV_SALT):
        raise SystemExit(f"error: set environment variable(s): {ENV_SALT}")
    if shutil.which("docker") is None:
        raise SystemExit("error: Docker is required for local-run (docker not found)")

    work = work_root / uc.id
    out_dir = work / "output"
    lakes = work / LAKEHOUSE_DIR
    if only is None and lakes.exists():
        shutil.rmtree(lakes)  # fresh lakehouses; --only layers build on the last run
    out_dir.mkdir(parents=True, exist_ok=True)

    env = dict(os.environ)
    env["PYTHONPATH"] = str(REPO_ROOT) + (
        os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else ""
    )
    if only in (None, "bronze"):
        for cmd in local_generate_commands(uc, count, out_dir):
            subprocess.run(cmd, check=True, cwd=REPO_ROOT, env=env)

    (work / "plan.json").write_text(json.dumps(plan_payload(uc)), encoding="utf-8")
    tag = ensure_image()
    run_env = dict(os.environ, MSYS_NO_PATHCONV="1")
    rc = subprocess.run(
        docker_run_command(tag, REPO_ROOT, work, only, rerun), env=run_env, check=False
    ).returncode
    if not keep and lakes.exists():
        shutil.rmtree(lakes, ignore_errors=True)
    elif keep:
        print(f"kept: {lakes}")
    return rc
