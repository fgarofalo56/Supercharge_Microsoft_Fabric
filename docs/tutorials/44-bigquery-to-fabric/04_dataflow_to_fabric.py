"""Tutorial 44: turn Airflow DAG files into Fabric pipeline skeletons.

The DAG files are parsed with ``ast`` and never imported or run. Tasks keep their
names and dependencies. A task that does work becomes a Fail activity naming the
Fabric activity to put there, so an unfinished pipeline cannot succeed.
"""

from __future__ import annotations

import ast
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import itertools

from _migration_common import cli, fabric, outputs

# (pattern in the operator class name, suggested Fabric activity); first match wins
SUGGESTIONS = (
    (r"Dataflow|Beam", "Notebook (PySpark) or Copy, replacing the Beam job"),
    (r"GCSToBigQuery|BigQueryToGCS|Transfer|To\w+Operator", "Copy"),
    (r"BigQuery", "Script or Stored procedure on the Warehouse"),
    (r"Python|Bash", "Notebook"),
    (r"Sensor", "Until or an event trigger"),
    (r"Email", "Office 365 Outlook"),
    (r"TriggerDagRun", "Invoke pipeline"),
)
_NO_WORK = ("EmptyOperator", "DummyOperator")

MOCK_DAG = """\
with DAG(dag_id="daily_sales", schedule="@daily") as dag:
    start = EmptyOperator(task_id="start")
    ingest = DataflowStartFlexTemplateOperator(task_id="ingest_events")
    build = BigQueryInsertJobOperator(task_id="build_sales")
    notify = EmailOperator(task_id="notify", trigger_rule="all_done")
    start >> ingest >> build >> notify
"""


@dataclass
class Task:
    task_id: str
    operator: str
    upstream: list[str] = field(default_factory=list)
    trigger_rule: str = "all_success"


@dataclass
class Dag:
    dag_id: str
    schedule: str = ""
    tasks: dict[str, Task] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)


def _call_name(node) -> str:
    if not isinstance(node, ast.Call):
        return ""
    func = node.func
    return getattr(func, "id", None) or getattr(func, "attr", "")


def _keyword(call: ast.Call, *names: str) -> str:
    for keyword in call.keywords:
        if keyword.arg in names:
            value = keyword.value
            if isinstance(value, ast.Constant):
                return str(value.value)
            return ast.unparse(value)
    return ""


class _Reader(ast.NodeVisitor):
    def __init__(self, dag: Dag) -> None:
        self.dag = dag
        self.names: dict[str, str] = {}  # variable -> task_id

    def _task(self, call) -> str:
        operator = _call_name(call)
        if not operator.endswith(("Operator", "Sensor")):
            return ""
        task_id = _keyword(call, "task_id")
        if not task_id:
            self.dag.notes.append(f"{operator} has no task_id")
            return ""
        self.dag.tasks.setdefault(
            task_id,
            Task(
                task_id,
                operator,
                trigger_rule=_keyword(call, "trigger_rule") or "all_success",
            ),
        )
        return task_id

    def _refs(self, node) -> list[str]:
        if isinstance(node, ast.List | ast.Tuple):
            return [ref for item in node.elts for ref in self._refs(item)]
        if isinstance(node, ast.Name) and node.id in self.names:
            return [self.names[node.id]]
        task = self._task(node)
        if task:
            return [task]
        self.dag.notes.append(f"Unresolved dependency: {ast.unparse(node)}")
        return []

    def _link(self, upstream: list[str], downstream: list[str]) -> None:
        for child in downstream:
            known = self.dag.tasks[child].upstream
            known += [u for u in upstream if u not in known]

    def _shift(self, node) -> list[str]:
        """Apply ``a >> b`` and return the refs a further ``>>`` chains from."""
        if not isinstance(node, ast.BinOp):
            return self._refs(node)
        left, right = self._shift(node.left), self._shift(node.right)
        if isinstance(node.op, ast.RShift):
            self._link(left, right)
        elif isinstance(node.op, ast.LShift):
            self._link(right, left)
        return right

    def visit_Assign(self, node: ast.Assign) -> None:
        task = self._task(node.value)
        for target in node.targets:
            if task and isinstance(target, ast.Name):
                self.names[target.id] = task
        if not task:
            self.generic_visit(node)

    def visit_Expr(self, node: ast.Expr) -> None:
        value = node.value
        if isinstance(value, ast.BinOp) and isinstance(
            value.op, ast.RShift | ast.LShift
        ):
            self._shift(value)
            return
        name = _call_name(value)
        if name in ("set_upstream", "set_downstream") and value.args:
            here = self._refs(value.func.value)
            other = self._refs(value.args[0])
            if name == "set_upstream":
                self._link(other, here)
            else:
                self._link(here, other)
        elif name == "chain":
            steps = [self._refs(a) for a in value.args]
            for first, second in itertools.pairwise(steps):
                self._link(first, second)
        elif not self._task(value):
            self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        self.dag.notes.append("Tasks built in a loop: check the list by hand")
        self.generic_visit(node)


def parse_dag(source: str, filename: str) -> Dag:
    """Read the tasks of one DAG file. The code is parsed, never executed."""
    try:
        tree = ast.parse(source, filename=filename)
    except (SyntaxError, ValueError) as exc:
        raise cli.CliError(f"Cannot parse {filename}: {exc}") from exc
    dag = Dag(Path(filename).stem)
    calls = [n for n in ast.walk(tree) if _call_name(n) in ("DAG", "dag")]
    if calls:
        first = calls[0]
        positional = first.args[0] if first.args else None
        literal = positional.value if isinstance(positional, ast.Constant) else ""
        dag.dag_id = _keyword(first, "dag_id") or str(literal) or dag.dag_id
        dag.schedule = _keyword(first, "schedule", "schedule_interval")
    if len(calls) > 1:
        dag.notes.append("More than one DAG in this file: split it first")
    _Reader(dag).visit(tree)
    if not dag.tasks:
        dag.notes.append("No operator tasks found (TaskFlow is not read)")
    return dag


def suggestion(operator: str) -> str:
    if operator in _NO_WORK:
        return "Wait"
    return next(
        (text for pattern, text in SUGGESTIONS if re.search(pattern, operator)),
        "no known equivalent",
    )


def _safe_name(text: str) -> str:
    return re.sub(r"[^\w-]+", "_", text).strip("_") or "dag"


def to_pipeline(dag: Dag) -> dict:
    activities = []
    names = {task_id: _safe_name(task_id) for task_id in dag.tasks}
    for task in dag.tasks.values():
        condition = "Completed" if task.trigger_rule == "all_done" else "Succeeded"
        if task.trigger_rule not in ("all_success", "all_done"):
            dag.notes.append(f"{task.task_id}: trigger rule {task.trigger_rule}")
        activity = {
            "name": names[task.task_id],
            "description": f"Airflow {task.operator} {task.task_id}",
            "dependsOn": [
                {"activity": names[u], "dependencyConditions": [condition]}
                for u in task.upstream
            ],
        }
        if task.operator in _NO_WORK:
            activity.update(type="Wait", typeProperties={"waitTimeInSeconds": 1})
        else:
            message = f"Not migrated. Replace with: {suggestion(task.operator)}"
            activity.update(
                type="Fail",
                typeProperties={"message": message, "errorCode": "NOT_MIGRATED"},
            )
        activities.append(activity)
    return {"properties": {"activities": activities}}


def _report(dags: list[Dag]) -> list[str]:
    lines = ["# Airflow to Fabric pipeline conversion"]
    for dag in dags:
        rows = [
            (t.task_id, t.operator, suggestion(t.operator)) for t in dag.tasks.values()
        ]
        lines += ["", f"## {dag.dag_id}", ""]
        lines.append(f"Schedule (set it in Fabric): {dag.schedule or 'none found'}")
        lines += ["", outputs.markdown_table(["Task", "Operator", "Use"], rows)]
        lines += [f"- {note}" for note in dag.notes]
    return lines


def _build_parser():
    parser = cli.build_parser(
        "Convert Airflow (Cloud Composer) DAG files to Fabric pipeline skeletons."
    )
    parser.add_argument("--source-dag-folder", help="Folder of DAG .py files.")
    parser.add_argument("--target-workspace", help="Fabric workspace ID.")
    parser.add_argument("--output-dir", default="./fabric-pipelines/")
    fabric.add_apply_option(parser)
    return parser


def _run(args) -> int:
    cli.require_args(args, "source_dag_folder", "target_workspace")
    if args.apply and args.mock_mode:
        raise cli.CliError("--apply cannot be used with --mock-mode.")
    if args.apply:
        fabric.require_guid(args.target_workspace, "--target-workspace")
    if args.mock_mode:
        sources = {"daily_sales.py": MOCK_DAG}
    else:
        root = Path(args.source_dag_folder)
        if not root.is_dir():
            raise cli.CliError(f"No such folder: {root}")
        sources = {
            str(path): path.read_text(encoding="utf-8-sig")
            for path in sorted(root.rglob("*.py"))
        }
    dags = [parse_dag(source, name) for name, source in sources.items()]
    if not any(d.tasks for d in dags):
        raise cli.CliError("No DAG tasks found.")
    out = Path(args.output_dir)
    try:
        workspace = fabric.require_guid(args.target_workspace, "workspace")
    except cli.CliError:
        workspace = "{workspaceId}"  # dry run only; --apply was checked above
    names = [_safe_name(d.dag_id) for d in dags if d.tasks]
    if len(names) != len(set(names)):
        raise cli.CliError("Two DAGs have the same pipeline name.")
    for dag in (d for d in dags if d.tasks):
        name = _safe_name(dag.dag_id)
        pipeline = to_pipeline(dag)
        outputs.write_json(out / f"{name}.pipeline-content.json", pipeline)
        part = fabric.definition_part("pipeline-content.json", pipeline)
        fabric.submit_create(
            f"workspaces/{workspace}/dataPipelines",
            {"displayName": name, "definition": {"parts": [part]}},
            out / f"{name}.request.json",
            apply=args.apply,
        )
    outputs.write_markdown(out / "conversion-report.md", _report(dags))
    verb = "Created" if args.apply else "Wrote (not sent)"
    print(f"{verb} {len(names)} pipelines; see {out}")
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
