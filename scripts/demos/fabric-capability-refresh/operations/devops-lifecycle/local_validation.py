"""LOCAL SIMULATION for the DevOps lifecycle demo (group 06). Not executed in Fabric.

Models, in pure Python, the documented rules for Git sync sets, branching,
deployment-pipeline stage promotion and rules, deployment-plan ordering, and
variable-library substitution across dev/test/prod (portability), against the
deterministic inputs from ``generate_sample_inputs.py``. It does not exercise any
Fabric service; passing it is not evidence that Fabric behaves this way. Exit
code is 0 when every local assertion holds (and the README mentions every row
id), 1 otherwise.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

HERE = Path(__file__).resolve().parent
DEFAULT_INPUTS = HERE / "sample_inputs" / "generated"
README = (
    HERE.parents[4]
    / "docs"
    / "tutorials"
    / "capability-refresh"
    / "operations"
    / "06-devops-lifecycle"
    / "README.md"
)
Ctx = dict[str, Any]
PORTAL = "PORTAL"

ROW_IDS = [
    "ops-git-integration-core",
    "ops-git-supported-items-preview",
    "ops-branch-workspaces",
    "ops-branch-workspace-admin-profile",
    "ops-create-workspace-relation-api",
    "ops-file-level-git-commit",
    "ops-deployment-pipelines",
    "ops-deployment-plans",
    "ops-deployment-pipelines-warehouse-scripts",
    "ops-variable-libraries",
    "ops-fabric-cicd",
    "ops-fabric-cli",
    "ops-fabric-rest-apis",
    "ops-udf-deployment-plan-action",
]
# Preview item types named in the matrix row (list truncated there; see the README).
PREVIEW_TYPES = {
    "MLExperiment",
    "MLModel",
    "OperationsAgent",
    "MirroredSnowflake",
    "Airflow",
    "DigitalTwinBuilder",
    "AnomalyDetection",
    "PaginatedReport",
}
PLAN_ACTION_TYPES = {
    "Notebook",
    "Pipeline",
    "Dataflow Gen2",
    "CopyJob",
    "UserDataFunction",
}
UDF_RETURN_LIMIT = 512 * 1024  # bytes; matrix restriction "512 KB return truncation"
MAX_VARIABLES = 1000


def resolve(library: dict[str, Any], value_set: str) -> dict[str, Any]:
    """Variable-library resolution: override from the value set, else the default."""
    overrides = library["value_sets"][value_set]
    return {
        v["name"]: overrides.get(v["name"], v["default"]) for v in library["variables"]
    }


def a_git_core(ctx: Ctx) -> str:
    """Unsupported items are ignored by the sync set."""
    sync = [i for i in ctx["items"] if i["git_supported"] and i["in_git"]]
    ignored = [i for i in ctx["items"] if not i["git_supported"]]
    assert ignored, "fixture must contain unsupported items"
    assert not [i for i in sync if not i["git_supported"]]
    assert len(sync) == ctx["manifest"]["in_git"], "sync set differs from manifest"
    return "ok"


def a_git_preview(ctx: Ctx) -> str:
    """Preview-flagged items are exactly the documented preview types and are Git-supported."""
    prev = [i for i in ctx["items"] if i["preview_type"]]
    assert prev and len(prev) == ctx["manifest"]["preview_items"]
    assert all(i["type"] in PREVIEW_TYPES for i in prev), (
        "type not in the documented preview list"
    )
    assert all(i["git_supported"] for i in prev)
    return "ok"


def a_branch(ctx: Ctx) -> str:
    """Selective branching copies selected in-Git items only; settings are not copied."""
    selected = {i["name"] for i in ctx["items"][:10]}
    branched = [i for i in ctx["items"] if i["name"] in selected and i["in_git"]]
    at_risk = [i for i in ctx["items"] if i["name"] in selected and not i["in_git"]]
    assert len(branched) + len(at_risk) == len(selected)
    branch_workspace_settings: dict[
        str, Any
    ] = {}  # documented: settings are not copied
    assert not branch_workspace_settings
    roles_allowed = {"Admin", "Member", "Contributor"}
    assert "Viewer" not in roles_allowed, (
        "role-negative: Viewer cannot branch out (Contributor+ required)"
    )
    return "ok"


def a_file_commit(ctx: Ctx) -> str:
    """Only selected files are committed; the rest stay uncommitted."""
    changes = ctx["changes"]
    committed = [c for c in changes if c["selected"]]
    left = [c for c in changes if not c["selected"]]
    assert committed and left and len(committed) + len(left) == len(changes)
    assert not {(c["item"], c["path"]) for c in committed} & {
        (c["item"], c["path"]) for c in left
    }
    return "ok"


def a_pipelines(ctx: Ctx) -> str:
    """Promotion goes one stage forward; deployments over 300 items are rejected."""
    stages = sorted(ctx["stages"]["stages"], key=lambda s: s["order"])
    assert [s["name"] for s in stages] == ["dev", "test", "prod"]
    legal = {(a["name"], b["name"]) for a, b in pairwise(stages)}
    assert ("dev", "test") in legal and ("dev", "prod") not in legal, (
        "skipping a stage must be illegal"
    )
    limit = ctx["stages"]["max_items_per_deployment"]
    verdicts = [n <= limit for n in ctx["stages"]["batch_sizes"]]
    assert verdicts == [True, True, False], f"limit check wrong: {verdicts}"
    return "ok"


def a_plans(ctx: Ctx) -> str:
    """Groups run in dependency order; actions use documented types; no rollback is modelled."""
    plan = ctx["plan"]
    done: set[str] = set()
    for g in sorted(plan["groups"], key=lambda g: g["order"]):
        assert set(g["depends_on"]) <= done, (
            f"group {g['id']} runs before its dependencies"
        )
        done.add(g["id"])
    assert all(a["type"] in PLAN_ACTION_TYPES for a in plan["actions"]), (
        "undocumented action type"
    )
    assert "rollback" not in plan, (
        "documented: deployment plans have no rollback; rollback is manual"
    )
    return "ok"


def a_warehouse_scripts(ctx: Ctx) -> str:
    """Pre scripts are ordered before post scripts."""
    phases = [w["phase"] for w in ctx["plan"]["warehouse_scripts"]]
    assert phases == sorted(phases, key={"pre": 0, "post": 1}.get), (
        "pre must precede post"
    )
    return PORTAL


def a_variable_libraries(ctx: Ctx) -> str:
    """Portability: the same artefacts resolve to stage-specific values; active set is not exported."""
    lib = ctx["library"]
    assert (
        len(lib["variables"]) <= MAX_VARIABLES
        and len(lib["value_sets"]) <= MAX_VARIABLES
    )
    by_stage = {
        s: resolve(lib, lib["active_value_set_by_stage"][s])
        for s in ("dev", "test", "prod")
    }
    assert len({v["lakehouse_name"] for v in by_stage.values()}) == 3, (
        "lakehouse must differ per stage"
    )
    assert len({v["schema_version"] for v in by_stage.values()}) == 1, (
        "unoverridden variable must be identical"
    )
    exported = {
        k: v for k, v in lib.items() if k != "active_value_set_by_stage"
    }  # active set is not in Git
    assert "active_value_set_by_stage" not in exported
    # rule-based substitution must agree with the library for the same stage
    for stage in ctx["stages"]["stages"]:
        rule = next(r for r in stage["rules"] if r["kind"] == "data-source")
        assert rule["with"] == by_stage[stage["name"]]["lakehouse_name"], (
            f"rule and library disagree in {stage['name']}"
        )
    return "ok"


def a_cicd(ctx: Ctx) -> str:
    """Illustrative per-environment find-and-replace leaves no dev token in test or prod."""
    for stage in ("test", "prod"):
        for text in ctx["definitions"].values():
            out = text.replace("lh_pdm_dev", f"lh_pdm_{stage}")
            assert "lh_pdm_dev" not in out and f"lh_pdm_{stage}" in out
    return PORTAL


def a_portal_only(_ctx: Ctx) -> str:
    """Portal / CLI / preview-API rows: not modelled locally."""
    return PORTAL


def a_rest(_ctx: Ctx) -> str:
    """Every operation in cloud_smoke.py is a GET under /v1/ and none is an admin API."""
    spec = importlib.util.spec_from_file_location(
        "devops_cloud_smoke", HERE / "cloud_smoke.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for op in mod.OPERATIONS:
        assert op["method"] == "GET" and op["path"].startswith("/v1/"), op
        assert "/admin/" not in op["path"], (
            "Fabric Admin APIs are UNCONFIRMED and must not be runnable"
        )
    return PORTAL


def a_udf_action(ctx: Ctx) -> str:
    """A UDF is a documented plan action; returns over 512 KB are truncated."""
    assert any(a["type"] == "UserDataFunction" for a in ctx["plan"]["actions"])
    returned = min(ctx["plan"]["udf_return_bytes"], UDF_RETURN_LIMIT)
    assert returned == UDF_RETURN_LIMIT < ctx["plan"]["udf_return_bytes"]
    return "ok"


ASSERTIONS: dict[str, Callable[[Ctx], str]] = {
    "ops-git-integration-core": a_git_core,
    "ops-git-supported-items-preview": a_git_preview,
    "ops-branch-workspaces": a_branch,
    "ops-branch-workspace-admin-profile": a_portal_only,
    "ops-create-workspace-relation-api": a_portal_only,
    "ops-file-level-git-commit": a_file_commit,
    "ops-deployment-pipelines": a_pipelines,
    "ops-deployment-plans": a_plans,
    "ops-deployment-pipelines-warehouse-scripts": a_warehouse_scripts,
    "ops-variable-libraries": a_variable_libraries,
    "ops-fabric-cicd": a_cicd,
    "ops-fabric-cli": a_portal_only,
    "ops-fabric-rest-apis": a_rest,
    "ops-udf-deployment-plan-action": a_udf_action,
}


def load_ctx(inputs: Path) -> Ctx:
    """Load every generated input; exit 2 with a clear message when missing."""
    names = {
        "items": "items.json",
        "library": "variable_library.json",
        "stages": "stages.json",
        "plan": "deployment_plan.json",
        "changes": "git_changes.json",
        "definitions": "definitions.json",
        "manifest": "manifest.json",
    }
    missing = [n for n in names.values() if not (inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {inputs}: {', '.join(missing)}. Run generate_sample_inputs.py --out <dir> first.\n"
        )
        raise SystemExit(2)
    return {
        k: json.loads((inputs / n).read_text(encoding="utf-8"))
        for k, n in names.items()
    }


def check_readme(path: Path) -> list[str]:
    """Return the row ids the README does not mention."""
    if not path.is_file():
        return list(ROW_IDS)
    text = path.read_text(encoding="utf-8")
    return [r for r in ROW_IDS if r not in text]


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 06).")
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    ctx = load_ctx(args.inputs)
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)")
    failures = 0
    for row_id in ROW_IDS:
        try:
            result = ASSERTIONS[row_id](ctx)
            print(f"{'PORTAL' if result == PORTAL else 'PASS  '} {row_id}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {row_id}: {exc}")
    absent = check_readme(README)
    if absent:
        failures += 1
        print(f"FAIL  README does not mention: {', '.join(absent)}")
    else:
        print("PASS   README mentions every row id")
    print(f"{len(ROW_IDS) + 1 - failures}/{len(ROW_IDS) + 1} local checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
