"""Convert SSIS control flow to Fabric pipeline definitions (Tutorial 45, Step 7).

Reads ``.dtsx`` files saved by SQL Server 2012 or later. Each package is rated:

* Green: every task has a pipeline activity;
* Yellow: needs changes (Script Task or Component, a task with no mapping, an
  expression or OR precedence constraint, an event handler);
* Red: has a third-party task or component. No pipeline is written.

A task with no mapping becomes an inactive placeholder that fails the run until
it is replaced. Execute SQL activities are inactive too, until a connection is
set on them.
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, Any
from xml.parsers import expat

if TYPE_CHECKING:
    import argparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, fabric, outputs

DTS = "{www.microsoft.com/SqlServer/Dts}"
_SQLTASK = "{www.microsoft.com/sqlserver/dts/tasks/sqltask}"
_MICROSOFT = ("microsoft.", "stock:", "ssis.")
CONDITIONS = {"0": "Succeeded", "1": "Failed", "2": "Completed"}
MOCK_WORKSPACE = "00000000-0000-0000-0000-000000000000"

#: Where to rebuild a task that has no direct pipeline activity.
REBUILD = {
    "scripttask": "a Fabric notebook or Function activity",
    "pipeline": "Dataflow Gen2 or a notebook (data flow)",
    "executepackagetask": "an Execute pipeline activity, once the child exists",
    "sendmailtask": "an Office 365 Outlook activity",
    "filesystemtask": "a Copy or Delete activity",
    "ftptask": "a Copy activity with an FTP or SFTP connection",
    "bulkinserttask": "a Copy activity",
    "webservicetask": "a Web activity",
}


def parse_xml(data: bytes, name: str) -> ET.Element:
    """Parse XML, refusing a DOCTYPE in any encoding (so no entity expansion)."""

    def refuse(*_: Any) -> None:
        raise cli.CliError(f"{name} contains a DOCTYPE, which is not allowed.")

    scanner = expat.ParserCreate()
    scanner.StartDoctypeDeclHandler = refuse
    try:
        scanner.Parse(data, True)
        return ET.fromstring(data)
    except (expat.ExpatError, ET.ParseError, ValueError, LookupError) as exc:
        raise cli.CliError(f"{name} is not readable XML: {exc}") from exc


@dataclass
class Package:
    name: str
    activities: list[dict[str, Any]] = field(default_factory=list)
    review: list[str] = field(default_factory=list)
    third_party: list[str] = field(default_factory=list)

    @property
    def rating(self) -> str:
        if self.third_party:
            return "Red"
        return "Yellow" if self.review else "Green"


@dataclass
class _Level:
    """Converted activities, and the ones a constraint attaches to."""

    activities: list[dict[str, Any]]
    entries: list[dict[str, Any]]
    exits: list[dict[str, Any]]


def _short_type(creation_name: str) -> str:
    """``Microsoft.ScriptTask`` and ``SSIS.Pipeline.3`` to the bare task name."""
    words = creation_name.split(",")[0].replace("STOCK:", "").split(".")
    return next((w for w in reversed(words) if w and not w.isdigit()), creation_name)


def _is_microsoft(type_name: str) -> bool:
    return type_name.lower().startswith(_MICROSOFT)


def _scan_components(task: ET.Element, label: str, package: Package) -> None:
    """Rate the components inside a data flow task."""
    for component in task.iter("component"):
        kind = component.get("componentClassID", "")
        for prop in component.iter("property"):
            if prop.get("name") == "UserComponentTypeName" and prop.text:
                kind = prop.text
        where = f"{label} / {component.get('name', kind)}"
        if "scriptcomponent" in kind.lower():
            package.review.append(f"{where}: Script Component, rewrite in a notebook")
        elif not _is_microsoft(kind):
            package.third_party.append(f"{where}: component {kind.split(',')[0]}")


def _unique(name: str, used: set[str]) -> str:
    base = name[:50] or "activity"
    candidate, number = base, 1
    while candidate.lower() in used:
        number += 1
        candidate = f"{base}_{number}"
    used.add(candidate.lower())
    return candidate


def _inactive(activity: dict[str, Any], mark: str = "Failed") -> None:
    activity["state"] = "InActive"
    activity["onInactiveMarkAs"] = mark


def _activity(name: str, kind: str, properties: dict[str, Any]) -> dict[str, Any]:
    return {"name": name, "type": kind, "dependsOn": [], "typeProperties": properties}


def _convert_loop(
    task: ET.Element, label: str, kind: str, package: Package, used: set[str]
) -> dict[str, Any]:
    children = _convert_level(task, package, used).activities
    if kind == "foreachloop":
        made = _activity(
            _unique(label, used),
            "ForEach",
            {
                "items": {"type": "Expression", "value": "@json('[]')"},
                "activities": children,
            },
        )
    else:
        made = _activity(
            _unique(label, used),
            "Until",
            {
                "expression": {"type": "Expression", "value": "@bool(1)"},
                "activities": children,
            },
        )
    _inactive(made)
    package.review.append(f"{label}: set the loop items or end condition")
    return made


def _convert_task(
    task: ET.Element, label: str, kind: str, package: Package, used: set[str]
) -> dict[str, Any]:
    short = _short_type(kind)
    lower = short.lower()
    if lower in ("foreachloop", "forloop"):
        return _convert_loop(task, label, lower, package, used)
    if lower == "executesqltask":
        data = task.find(f".//{_SQLTASK}SqlTaskData")
        sql = "" if data is None else data.get(f"{_SQLTASK}SqlStatementSource", "")
        made = _activity(
            _unique(label, used),
            "Script",
            {"scripts": [{"type": "NonQuery", "text": sql}]},
        )
        _inactive(made)
        if not sql:
            package.review.append(f"{label}: SQL comes from a variable or file")
        return made
    made = _activity(_unique(label, used), "Wait", {"waitTimeInSeconds": 1})
    if lower == "sequence":  # an empty container
        _inactive(made, "Succeeded")
        return made
    _inactive(made)
    if lower == "pipeline":
        _scan_components(task, label, package)
    if lower in REBUILD:
        package.review.append(f"{label}: {short}, use {REBUILD[lower]}")
    elif _is_microsoft(kind):
        package.review.append(f"{label}: {short} has no mapping")
    else:
        package.third_party.append(f"{label}: task {kind.split(',')[0]}")
    return made


def _convert_level(parent: ET.Element, package: Package, used: set[str]) -> _Level:
    """Convert one container.

    Sequence containers are flattened, because pipelines have no equivalent.
    """
    nodes: dict[str, _Level] = {}
    for task in parent.findall(f"{DTS}Executables/{DTS}Executable"):
        label = task.get(f"{DTS}ObjectName")
        kind = task.get(f"{DTS}ExecutableType") or task.get(f"{DTS}CreationName")
        if not label or not kind:
            raise cli.CliError(
                f"{package.name}: unsupported package format. Upgrade it to "
                "SQL Server 2012 or later."
            )
        ref = task.get(f"{DTS}refId") or task.get(f"{DTS}DTSID") or label
        if task.find(f"{DTS}EventHandlers/{DTS}EventHandler") is not None:
            package.review.append(f"{label}: event handler, add an On failure path")
        node = None
        if _short_type(kind).lower() == "sequence":
            node = _convert_level(task, package, used)
        if node is None or not node.activities:
            made = _convert_task(task, label, kind, package, used)
            node = _Level([made], [made], [made])
        if task.get(f"{DTS}Disabled") == "True":
            for activity in node.activities:
                _inactive(activity, "Succeeded")
        nodes[ref] = node
    _apply_constraints(parent, nodes, package)
    activities = [a for node in nodes.values() for a in node.activities]
    names = {a["name"] for a in activities}
    upstream = {d["activity"] for a in activities for d in a["dependsOn"]}
    return _Level(
        activities,
        [
            a
            for node in nodes.values()
            for a in node.entries
            if not any(d["activity"] in names for d in a["dependsOn"])
        ],
        [a for node in nodes.values() for a in node.exits if a["name"] not in upstream],
    )


def _apply_constraints(
    parent: ET.Element, nodes: dict[str, _Level], package: Package
) -> None:
    """Turn precedence constraints into ``dependsOn``."""
    path = f"{DTS}PrecedenceConstraints/{DTS}PrecedenceConstraint"
    pending: list[tuple[dict, str, str]] = []
    for constraint in parent.findall(path):
        source = nodes.get(constraint.get(f"{DTS}From", ""))
        target = nodes.get(constraint.get(f"{DTS}To", ""))
        if source is None or target is None:
            label = constraint.get(f"{DTS}ObjectName", "constraint")
            package.review.append(f"{label}: constraint points at a missing task")
            continue
        condition = CONDITIONS.get(constraint.get(f"{DTS}Value", "0"), "Succeeded")
        blocked = ""
        if constraint.get(f"{DTS}EvalOp", "2") != "2":
            expression = constraint.get(f"{DTS}Expression", "")
            blocked = f"add the expression {expression!r} as an If condition"
        elif constraint.get(f"{DTS}LogicalAnd", "True") != "True":
            blocked = "OR constraint, a pipeline dependency is always AND"
        elif condition != "Succeeded" and len(source.exits) > 1:
            blocked = "failure path out of a container with several end tasks"
        for activity in target.entries:
            if blocked:
                package.review.append(f"{activity['name']}: {blocked}")
                _inactive(activity)
            pending.extend((activity, last["name"], condition) for last in source.exits)
    for activity, name, condition in pending:
        for dependency in activity["dependsOn"]:
            if dependency["activity"] == name:
                if condition not in dependency["dependencyConditions"]:
                    dependency["dependencyConditions"].append(condition)
                break
        else:
            activity["dependsOn"].append(
                {"activity": name, "dependencyConditions": [condition]}
            )


def convert_package(data: bytes, name: str) -> Package:
    """Parse one ``.dtsx`` and rate it."""
    root = parse_xml(data, name)
    if root.tag != f"{DTS}Executable":
        raise cli.CliError(f"{name} is not an SSIS package.")
    package = Package(name=name)
    if root.find(f"{DTS}EventHandlers/{DTS}EventHandler") is not None:
        package.review.append("Package event handler: add an On failure path")
    package.activities = _convert_level(root, package, set()).activities
    return package


def _mock_package(tasks: list[tuple[str, str]]) -> bytes:
    """A small package whose tasks run one after another."""
    body = ""
    for name, kind in tasks:
        sql = ""
        if kind == "Microsoft.ExecuteSQLTask":
            sql = (
                '<DTS:ObjectData><S:SqlTaskData S:SqlStatementSource="EXEC dbo.load"/>'
                "</DTS:ObjectData>"
            )
        body += (
            f'<DTS:Executable DTS:refId="{name}" DTS:ObjectName="{name}" '
            f'DTS:ExecutableType="{kind}">{sql}</DTS:Executable>'
        )
    links = "".join(
        f'<DTS:PrecedenceConstraint DTS:From="{a[0]}" DTS:To="{b[0]}"/>'
        for a, b in pairwise(tasks)
    )
    return (
        f'<DTS:Executable xmlns:DTS="{DTS[1:-1]}" xmlns:S="{_SQLTASK[1:-1]}">'
        f"<DTS:Executables>{body}</DTS:Executables>"
        f"<DTS:PrecedenceConstraints>{links}</DTS:PrecedenceConstraints>"
        "</DTS:Executable>"
    ).encode()


def mock_packages() -> dict[str, bytes]:
    sql = "Microsoft.ExecuteSQLTask"
    return {
        "LoadCustomers": _mock_package([("Truncate", sql), ("Load", sql)]),
        "LoadSales": _mock_package(
            [("Stage", sql), ("Cleanse", "Microsoft.ScriptTask"), ("Merge", sql)]
        ),
        "ExportToVendor": _mock_package(
            [("Extract", sql), ("Upload", "Contoso.Ssis.SecureFtpTask")]
        ),
    }


def read_packages(folder: str) -> dict[str, bytes]:
    root = Path(folder)
    if not root.is_dir():
        raise cli.CliError(f"No such folder: {folder}")
    files = sorted(p for p in root.rglob("*") if p.suffix.lower() == ".dtsx")
    if not files:
        raise cli.CliError(f"No .dtsx files in {folder}")
    return {
        p.relative_to(root).with_suffix("").as_posix(): p.read_bytes() for p in files
    }


def write_pipelines(
    packages: list[Package],
    output_dir: Path,
    workspace_id: str,
    *,
    apply: bool = False,
    client: fabric.FabricClient | None = None,
) -> None:
    used: set[str] = set()
    rows = []
    notes = ["# SSIS conversion report", ""]
    for package in packages:
        pipeline = ""
        if package.rating != "Red":
            stem = re.sub(r"[^A-Za-z0-9_-]+", "_", package.name)
            pipeline = _unique(f"pl_{stem}", used)
            content = {"properties": {"activities": package.activities}}
            outputs.write_json(
                output_dir / f"{pipeline}.pipeline-content.json", content
            )
            part = fabric.definition_part("pipeline-content.json", content)
            fabric.submit_create(
                f"workspaces/{workspace_id}/dataPipelines",
                {"displayName": pipeline, "definition": {"parts": [part]}},
                output_dir / f"{pipeline}.request.json",
                apply=apply,
                client=client,
            )
        rows.append(
            {"package": package.name, "rating": package.rating, "pipeline": pipeline}
        )
        notes += [f"## {package.name}: {package.rating}", ""]
        if package.rating == "Red":
            notes.append("No pipeline. Run it on Azure-SSIS or rewrite it.")
        notes += [f"- {line}" for line in package.third_party + package.review]
        notes.append("")
    outputs.write_csv(output_dir / "ssis_classification.csv", rows)
    outputs.write_markdown(output_dir / "ssis_conversion_report.md", notes)


def _build_parser() -> argparse.ArgumentParser:
    parser = cli.build_parser("Convert SSIS packages to Fabric pipeline definitions.")
    parser.add_argument("--source-folder", help="Folder of .dtsx files")
    parser.add_argument("--target-workspace", help="Fabric workspace ID")
    parser.add_argument("--output-dir", default="./fabric-pipelines")
    fabric.add_apply_option(parser)
    return parser


def _run(args: argparse.Namespace) -> int:
    cli.require_args(args, "source_folder", "target_workspace")
    if args.mock_mode:
        if args.apply:
            raise cli.CliError("--apply cannot be used with --mock-mode.")
        sources, workspace = mock_packages(), MOCK_WORKSPACE
    else:
        workspace = fabric.require_guid(args.target_workspace, "--target-workspace")
        sources = read_packages(args.source_folder)
    packages = [convert_package(data, name) for name, data in sources.items()]
    client = fabric.FabricClient() if args.apply else None
    write_pipelines(
        packages, Path(args.output_dir), workspace, apply=args.apply, client=client
    )
    for package in packages:
        print(f"{package.rating:6} {package.name}")
    print(f"Report written to {args.output_dir}")
    return cli.EXIT_OK


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
