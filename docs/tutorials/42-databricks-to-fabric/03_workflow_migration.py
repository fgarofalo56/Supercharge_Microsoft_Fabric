"""Tutorial 42: turn Databricks Jobs JSON into Fabric pipeline JSON.

Activity shapes follow the Learn "DataPipeline definition" page. Notebook, Spark
job definition and child pipeline IDs are not known from a job, so they are
written as ``<...>`` placeholders and listed in ``manual-review.md``.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, fabric, outputs

MOCK_WORKSPACE = "00000000-0000-0000-0000-000000000000"

SPARK_TASKS = (
    "python_wheel_task",
    "spark_jar_task",
    "spark_python_task",
    "spark_submit_task",
)
CONDITIONS = {
    "EQUAL_TO": "@equals({0}, {1})",
    "NOT_EQUAL": "@not(equals({0}, {1}))",
    "GREATER_THAN": "@greater({0}, {1})",
    "GREATER_THAN_OR_EQUAL": "@greaterOrEquals({0}, {1})",
    "LESS_THAN": "@less({0}, {1})",
    "LESS_THAN_OR_EQUAL": "@lessOrEquals({0}, {1})",
}
_RUN_IF = {"ALL_SUCCESS": "Succeeded", "ALL_DONE": "Completed"}


class _Job:
    def __init__(self, name: str, workspace: str) -> None:
        self.name = name
        self.workspace = workspace
        self.reviews: list[str] = []

    def review(self, note: str) -> None:
        self.reviews.append(f"Job `{self.name}`: {note}")

    def placeholder(self, what: str, source: Any) -> str:
        self.review(f"fill in the {what} for `{source}`")
        return f"<{what}: {source}>"

    def value(self, text: Any) -> str:
        """A literal or job parameter as a pipeline expression operand."""
        text = str(text)
        match = re.fullmatch(r"\{\{job\.parameters\.(\w+)\}\}", text)
        if match:
            return f"pipeline().parameters.{match.group(1)}"
        if "{{" in text:
            self.review(f"rewrite the dynamic value `{text}`")
        return "'" + text.replace("'", "''") + "'"


def _inactive(name: str, job: _Job, reason: str) -> dict[str, Any]:
    """A deactivated stand-in that fails, so later activities do not run past it."""
    job.review(f"task `{name}` has no mapping ({reason}); added as inactive")
    return {
        "name": name,
        "type": "Wait",
        "state": "InActive",
        "onInactiveMarkAs": "Failed",
        "description": f"Manual review: {reason}",
        "typeProperties": {"waitTimeInSeconds": 1},
    }


def _activity(task: dict[str, Any], job: _Job) -> dict[str, Any]:
    name = task.get("task_key", "task")

    def activity(kind: str, properties: dict[str, Any], **extra: Any):
        return {"name": name, "type": kind, "typeProperties": properties, **extra}

    def notebook(source: str, parameters: dict[str, Any]):
        properties: dict[str, Any] = {
            "notebookId": job.placeholder("notebook ID", source),
            "workspaceId": job.workspace,
        }
        if parameters:
            properties["parameters"] = {
                k: {"value": str(v), "type": "string"} for k, v in parameters.items()
            }
            if any("{{" in str(v) for v in parameters.values()):
                job.review(f"task `{name}`: rewrite its dynamic parameter values")
        return activity("TridentNotebook", properties)

    if "notebook_task" in task:
        spec = task["notebook_task"]
        return notebook(
            spec.get("notebook_path", name), spec.get("base_parameters", {})
        )
    for kind in SPARK_TASKS:
        if kind in task:
            job.review(f"task `{name}`: repackage the {kind} as a Spark job definition")
            return activity(
                "SparkJobDefinition",
                {
                    "sparkJobDefinitionId": job.placeholder(
                        "Spark job definition ID", name
                    ),
                    "workspaceId": job.workspace,
                },
            )
    if "sql_task" in task:
        spec = task["sql_task"]
        if "query" not in spec and "file" not in spec:
            return _inactive(name, job, "SQL alert or dashboard refresh")
        source = spec.get("query", spec.get("file"))
        job.review(f"task `{name}`: paste the T-SQL and set the warehouse")
        return activity(
            "Script",
            {
                "database": "<warehouse or SQL endpoint>",
                "scripts": [{"type": "Query", "text": f"<T-SQL for {source}>"}],
            },
        )
    if "run_job_task" in task:
        child = task["run_job_task"].get("job_id")
        reference = job.placeholder("pipeline for job", child)
        return activity(
            "ExecutePipeline",
            {
                "pipeline": {"referenceName": reference, "type": "PipelineReference"},
                "waitOnCompletion": True,
            },
            policy={},
        )
    if "condition_task" in task:
        spec = task["condition_task"]
        template = CONDITIONS.get(spec.get("op", ""))
        if not template:
            return _inactive(name, job, f"condition operator {spec.get('op')}")
        value = template.format(
            job.value(spec.get("left")), job.value(spec.get("right"))
        )
        return activity(
            "IfCondition",
            {
                "expression": {"type": "Expression", "value": value},
                "ifTrueActivities": [],
                "ifFalseActivities": [],
            },
        )
    if "for_each_task" in task:
        spec = task["for_each_task"]
        inputs = str(spec.get("inputs", "[]"))
        value = (
            f"@{job.value(inputs)}"
            if "{{" in inputs
            else "@json('" + inputs.replace("'", "''") + "')"
        )
        properties: dict[str, Any] = {
            "items": {"type": "Expression", "value": value},
            "activities": [_activity(spec.get("task", {}), job)],
        }
        if spec.get("concurrency", 1) > 1:
            properties["batchCount"] = spec["concurrency"]
        else:
            properties["isSequential"] = True
        return activity("ForEach", properties)
    if "dbt_task" in task:
        job.review(f"task `{name}`: build a notebook that runs dbt-fabric")
        return notebook(f"dbt-fabric notebook for {name}", {})
    kinds = [k for k in task if k.endswith("_task")]
    if "pipeline_task" in kinds:
        return _inactive(name, job, "DLT pipeline_task needs a manual rewrite (Step 6)")
    return _inactive(name, job, f"task type {', '.join(kinds) or 'unknown'}")


def convert_tasks(tasks: list[dict[str, Any]], job: _Job) -> list[dict[str, Any]]:
    """Activities with their dependencies. Simple branches nest under the If."""
    activities = {t["task_key"]: _activity(t, job) for t in tasks}
    needed = {d["task_key"] for t in tasks for d in t.get("depends_on", [])}
    nested: set[str] = set()
    for task in tasks:
        key, activity = task["task_key"], activities[task["task_key"]]
        links = task.get("depends_on", [])
        condition = _RUN_IF.get(task.get("run_if", "ALL_SUCCESS"))
        if condition is None:
            job.review(f"task `{key}`: run_if {task['run_if']} has no equivalent")
            condition = "Succeeded"
        branches = [d for d in links if d.get("outcome")]
        if branches:
            parent = activities.get(branches[0]["task_key"], {})
            if (
                len(links) == 1
                and key not in needed
                and parent.get("type") == "IfCondition"
            ):
                side = (
                    "ifTrueActivities"
                    if branches[0]["outcome"] == "true"
                    else "ifFalseActivities"
                )
                parent["typeProperties"][side].append(activity | {"dependsOn": []})
                nested.add(key)
                continue
            job.review(f"task `{key}`: rebuild its If branch by hand; left inactive")
            activity |= {"state": "InActive", "onInactiveMarkAs": "Failed"}
        activity["dependsOn"] = [
            {"activity": d["task_key"], "dependencyConditions": [condition]}
            for d in links
        ]
    return [a for key, a in activities.items() if key not in nested]


def convert_job(
    document: dict[str, Any], workspace: str, fallback: str
) -> tuple[str, dict[str, Any] | None, list[str]]:
    """Return ``(job name, pipeline content or None, review notes)``."""
    settings = document.get("settings", document)
    job = _Job(settings.get("name", fallback), workspace)
    if "continuous" in settings:
        job.review(
            "continuous job; no pipeline written. Re-author it as a streaming job "
            "against Eventstream (Tutorial 04)"
        )
        return job.name, None, job.reviews
    if "schedule" in settings:
        cron = settings["schedule"].get("quartz_cron_expression", "")
        zone = settings["schedule"].get("timezone_id", "")
        job.review(f"create the pipeline schedule for cron `{cron}` ({zone})")
    if "trigger" in settings:
        kinds = ", ".join(k for k in settings["trigger"] if k != "pause_status")
        job.review(f"re-author the {kinds} trigger (storage event or Eventstream)")
    tasks = settings.get("tasks", [])
    if not tasks:
        job.review("no tasks in the file; no pipeline written")
        return job.name, None, job.reviews
    properties: dict[str, Any] = {"activities": convert_tasks(tasks, job)}
    if settings.get("parameters"):
        properties["parameters"] = {
            p["name"]: {"type": "string", "defaultValue": p.get("default", "")}
            for p in settings["parameters"]
        }
    return job.name, {"properties": properties}, job.reviews


def mock_jobs() -> dict[str, dict[str, Any]]:
    tasks = [
        {"task_key": "load", "notebook_task": {"notebook_path": "/etl/load"}},
        {
            "task_key": "check",
            "depends_on": [{"task_key": "load"}],
            "condition_task": {"op": "GREATER_THAN", "left": "1", "right": "0"},
        },
        {
            "task_key": "publish",
            "depends_on": [{"task_key": "check", "outcome": "true"}],
            "sql_task": {"query": {"query_id": "q-1"}, "warehouse_id": "w-1"},
        },
        {
            "task_key": "refresh_dlt",
            "depends_on": [{"task_key": "load"}],
            "pipeline_task": {"pipeline_id": "p-1"},
        },
    ]
    return {
        "nightly_etl.json": {
            "job_id": 101,
            "settings": {
                "name": "nightly_etl",
                "schedule": {
                    "quartz_cron_expression": "0 0 2 * * ?",
                    "timezone_id": "UTC",
                },
                "tasks": tasks,
            },
        },
        "slot_stream.json": {
            "settings": {
                "name": "slot_stream",
                "continuous": {"pause_status": "UNPAUSED"},
                "tasks": [tasks[0]],
            }
        },
    }


def read_jobs(folder: Path) -> dict[str, dict[str, Any]]:
    jobs = {}
    for path in sorted(folder.glob("*.json")):
        try:
            jobs[path.name] = json.loads(path.read_text(encoding="utf-8-sig"))
        except ValueError as exc:
            raise cli.CliError(f"{path} is not valid JSON: {exc}") from exc
    if not jobs:
        raise cli.CliError(f"No .json job files in {folder}")
    return jobs


def _build_parser():
    parser = cli.build_parser("Convert Databricks jobs to Fabric pipelines.")
    parser.add_argument("--source-jobs-folder", help="Folder of Jobs API JSON files.")
    parser.add_argument("--target-workspace", help="Fabric workspace ID.")
    parser.add_argument("--output-dir", default="./fabric-pipelines/")
    fabric.add_apply_option(parser)
    return parser


def _run(args) -> int:
    cli.require_args(args, "source_jobs_folder", "target_workspace")
    if args.mock_mode:
        if args.apply:
            raise cli.CliError("--apply cannot be used with --mock-mode.")
        jobs, workspace = mock_jobs(), MOCK_WORKSPACE
    else:
        workspace = fabric.require_guid(args.target_workspace, "--target-workspace")
        jobs = read_jobs(Path(args.source_jobs_folder))
    out = Path(args.output_dir)
    reviews: list[str] = []
    used: set[str] = set()
    for filename, document in jobs.items():
        name, content, notes = convert_job(document, workspace, Path(filename).stem)
        reviews += notes
        if content is None:
            continue
        stem = re.sub(r"[^A-Za-z0-9_-]+", "_", name) or "job"
        if stem.lower() in used:
            stem = f"{stem}_{len(used)}"
        used.add(stem.lower())
        outputs.write_json(out / f"{stem}.pipeline.json", content)
        fabric.submit_create(
            f"workspaces/{workspace}/dataPipelines",
            {
                "displayName": stem,
                "definition": {
                    "parts": [fabric.definition_part("pipeline-content.json", content)]
                },
            },
            out / f"{stem}.request.json",
            apply=args.apply,
        )
    outputs.write_markdown(
        out / "manual-review.md",
        ["# Manual review", ""] + [f"- {r}" for r in reviews or ["Nothing listed."]],
    )
    print(
        f"{len(used)} pipelines written to {out}; {len(reviews)} items in "
        "manual-review.md"
    )
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
