"""Tutorial 42: save Databricks workspace metadata before decommissioning.

Jobs, clusters, warehouses, pipelines and notebook sources. Values under
secret-like names are replaced with ``***``. Notebook source is saved as it is,
so keep the folder private.
"""

from __future__ import annotations

import base64
import importlib.util
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs

REDACTED = "***"
_SECRET_NAME = re.compile(
    r"password|passwd|pwd|secret|token|account[._-]?key|access[._-]?key|api[._-]?key"
    r"|client[._-]?secret|sas|connection[._-]?string|credential",
    re.IGNORECASE,
)
_SECRET_VALUE = re.compile(
    r"AccountKey=|SharedAccessKey=|Password=|\bdapi[0-9a-f]{32}|[?&]sig=",
    re.IGNORECASE,
)
_SUFFIXES = {"PYTHON": ".py", "SQL": ".sql", "SCALA": ".scala", "R": ".r"}


def _databricks():
    """``01_assessment.py`` next to this file holds the Databricks access code."""
    if "t42_assessment" not in sys.modules:
        path = Path(__file__).with_name("01_assessment.py")
        spec = importlib.util.spec_from_file_location("t42_assessment", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    return sys.modules["t42_assessment"]


def redact(value: Any, name: str = "") -> Any:
    """Replace secret values. ``{{secrets/...}}`` references are kept."""
    if isinstance(value, dict):
        # {"name": "db_password", "default": "..."} style job parameters.
        label = str(value.get("name") or value.get("key") or "")
        return {
            k: redact(
                v,
                label
                if k in ("default", "value") and _SECRET_NAME.search(label)
                else (name if name == "spark_env_vars" else str(k)),
            )
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact(v, name) for v in value]
    if not isinstance(value, str) or value.startswith("{{secrets/") or not value:
        return value
    # Every environment variable value goes: any of them can be a secret.
    if name == "spark_env_vars" or _SECRET_NAME.search(name):
        return REDACTED
    return REDACTED if _SECRET_VALUE.search(value) else value


def notebook_file(path: str, language: str) -> Path:
    """A relative file path for a workspace path, with nothing that can escape."""
    parts = [
        re.sub(r"[^A-Za-z0-9_. -]+", "_", p)
        for p in PurePosixPath(path).parts
        if p not in ("/", ".", "..")
    ]
    parts = [p for p in parts if p.strip(". ")] or ["notebook"]
    return Path("notebooks", *parts[:-1], parts[-1] + _SUFFIXES.get(language, ".txt"))


def collect(client: Any) -> tuple[dict[str, list[dict]], dict[Path, str]]:
    jobs = []
    for listed in client.jobs.list(expand_tasks=True):
        job = listed.as_dict()
        if job.get("has_more"):
            job = client.jobs.get(job["job_id"]).as_dict()
        jobs.append(job)
    metadata = {
        "jobs": jobs,
        "clusters": [c.as_dict() for c in client.clusters.list()],
        "warehouses": [w.as_dict() for w in client.warehouses.list()],
        "pipelines": [
            client.pipelines.get(p.pipeline_id).as_dict()
            for p in client.pipelines.list_pipelines()
        ],
    }
    notebooks: dict[Path, str] = {}
    for item in client.workspace.list("/", recursive=True):
        info = item.as_dict()
        if info.get("object_type") != "NOTEBOOK":
            continue
        content = client.workspace.export(info["path"]).content or ""
        target = notebook_file(info["path"], info.get("language", ""))
        notebooks[target] = base64.b64decode(content).decode("utf-8", "replace")
    return metadata, notebooks


def mock_workspace() -> tuple[dict[str, list[dict]], dict[Path, str]]:
    metadata = {
        "jobs": [{"job_id": 101, "settings": {"name": "nightly_etl"}}],
        "clusters": [
            {
                "cluster_name": "shared-etl",
                "spark_env_vars": {"SQL_PASSWORD": "example-only"},
            }
        ],
        "warehouses": [{"name": "bi-warehouse", "cluster_size": "Medium"}],
        "pipelines": [{"name": "slot_dlt"}],
    }
    return metadata, {notebook_file("/Shared/etl/load", "PYTHON"): "print('load')\n"}


def write_backup(
    out: Path, metadata: dict[str, list[dict]], notebooks: dict[Path, str]
) -> None:
    for name, items in metadata.items():
        outputs.write_json(out / f"{name}.json", redact(items))
    for path, source in notebooks.items():
        outputs.write_text(out / path, source)
    counts = {name: len(items) for name, items in metadata.items()}
    counts["notebooks"] = len(notebooks)
    outputs.write_json(
        out / "manifest.json", {"generated": outputs.generated_line(), "counts": counts}
    )


def _build_parser():
    parser = cli.build_parser("Back up Databricks workspace metadata.")
    parser.add_argument("--databricks-host", help="Or set DATABRICKS_HOST.")
    parser.add_argument("--databricks-token-env", default="DATABRICKS_TOKEN")
    parser.add_argument("--output", default="./databricks-backup/")
    return parser


def _run(args) -> int:
    if args.mock_mode:
        metadata, notebooks = mock_workspace()
    else:
        client = _databricks().workspace_client(
            args.databricks_host, args.databricks_token_env
        )
        metadata, notebooks = collect(client)
    write_backup(Path(args.output), metadata, notebooks)
    print(f"Backup written to {args.output}")
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
