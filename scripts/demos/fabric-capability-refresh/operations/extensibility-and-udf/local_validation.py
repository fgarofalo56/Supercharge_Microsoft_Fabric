"""LOCAL SIMULATION for the extensibility and UDF demo (group 07). Not executed in Fabric.

Contains a LOCAL STUB that mimics the documented user data function programming
model (``fn.UserDataFunctions`` / ``@udf.function`` / ``@udf.connection``) so
input-validation logic can be tested on a laptop. The stub is not the Fabric
runtime and imports no Fabric package. The Workload Hub checks model documented
availability rules only; the Fabric Extensibility Toolkit itself is UNCONFIRMED
and is not exercised. Exit code is 0 when every local assertion holds (and the
README mentions every row id), 1 otherwise.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import json
import sys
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
    / "07-extensibility-and-udf"
    / "README.md"
)
Ctx = dict[str, Any]
PORTAL = "PORTAL"

ROW_IDS = [
    "ops-workload-hub",
    "ops-user-data-functions-core",
    "ops-workload-hub-workspace-assignment",
]
PAYLOAD_LIMIT_KB = 4 * 1024  # matrix: 4 MB payload
TIMEOUT_S = 240  # matrix: 240 s timeout
DESCRIPTION_LIMIT = 200  # from the documented sample


class UserThrownError(Exception):
    """Local stand-in for the documented ``fn.UserThrownError``."""

    def __init__(self, message: str, properties: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.properties = properties or {}


class _StubUserDataFunctions:
    """Local stub of ``fn.UserDataFunctions``: records decorated functions only."""

    def __init__(self) -> None:
        self.registry: dict[str, Callable[..., Any]] = {}

    def function(self) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        """Stand-in for ``@udf.function()``."""

        def register(func: Callable[..., Any]) -> Callable[..., Any]:
            self.registry[func.__name__] = func
            return func

        return register


udf = _StubUserDataFunctions()


@udf.function()
def validate_equipment_note(productDescription: str, productModelId: int) -> str:  # noqa: N803 - mirrors the documented sample's argument style
    """Input validation only (no connection is bound in the local stub)."""
    if len(productDescription) > DESCRIPTION_LIMIT:
        raise UserThrownError(
            f"Descriptions have a {DESCRIPTION_LIMIT} character limit.",
            {"Description": productDescription[:20]},
        )
    if productModelId <= 0:
        raise UserThrownError(
            "productModelId must be positive.", {"productModelId": productModelId}
        )
    return "accepted"


def invoke(call: dict[str, Any]) -> str:
    """Local invocation including the platform limits taken from the matrix."""
    if call["payload_kb"] > PAYLOAD_LIMIT_KB:
        return "rejected-payload"
    if call["duration_s"] > TIMEOUT_S:
        return "rejected-timeout"
    try:
        return udf.registry["validate_equipment_note"](
            call["productDescription"], call["productModelId"]
        )
    except UserThrownError:
        return "user-error"


def workload_available(
    workload: dict[str, Any], workspace: str, capacity: str, settings: dict[str, Any]
) -> bool:
    """Availability: tenant enabled, capacity allowed, workspace-level assignment allowed."""
    if not workload["tenant_enabled"] or capacity not in workload["capacities"]:
        return False
    if not workload["workspaces"].get(workspace, False):
        return False
    return not (
        workload["stage"] == "preview"
        and not settings["workspace_admins_can_add_workloads_preview"]
    )


def a_workload_hub(ctx: Ctx) -> str:
    """Tenant switch and capacity list gate availability; stage is carried per workload."""
    wl = {w["name"]: w for w in ctx["workloads"]}
    s = ctx["settings"]
    assert workload_available(wl["Contoso Sensor Viewer"], "ws-1", "cap-a", s)
    assert not workload_available(wl["Northwind Ledger"], "ws-2", "cap-b", s), (
        "tenant-disabled workload must be unavailable"
    )
    assert not workload_available(wl["Contoso Sensor Viewer"], "ws-1", "cap-z", s), (
        "capacity not allowed"
    )
    assert {w["stage"] for w in wl.values()} <= {"GA", "preview"}
    return PORTAL


def a_udf_core(ctx: Ctx) -> str:
    """Local stub: validation outcomes match the fixture kinds; owner-only edit (role-negative)."""
    expected = {
        "ok": "accepted",
        "long-description": "user-error",
        "bad-model-id": "user-error",
    }
    for call in ctx["calls"]:
        got = invoke(call)
        if call["kind"] == "oversize":
            assert got == "rejected-payload", f"call {call['call_id']}: {got}"
        else:
            assert got == expected[call["kind"]], (
                f"call {call['call_id']} ({call['kind']}): {got}"
            )
    roles = ctx["roles"]
    assert roles["edit_function"] == ["Owner"], "documented: owner-only edit"
    assert "Contributor" not in roles["edit_function"], (
        "role-negative: a Contributor cannot edit"
    )
    counts = {
        k: sum(1 for c in ctx["calls"] if c["kind"] == k)
        for k in ctx["manifest"]["by_kind"]
    }
    assert counts == ctx["manifest"]["by_kind"]
    return "ok"


def a_assignment(ctx: Ctx) -> str:
    """Workspace-level preview assignment needs the preview tenant setting and an Admin."""
    wl = {w["name"]: w for w in ctx["workloads"]}
    on = {"workspace_admins_can_add_workloads_preview": True}
    off = {"workspace_admins_can_add_workloads_preview": False}
    preview = wl["Fabrikam Quality Lab"]
    assert workload_available(preview, "ws-1", "cap-a", on)
    assert not workload_available(preview, "ws-1", "cap-a", off), (
        "setting off must block workspace-level preview assignment"
    )
    assert workload_available(wl["Contoso Sensor Viewer"], "ws-1", "cap-a", off), (
        "GA capacity-level assignment has no preview label"
    )
    assert ctx["roles"]["assign_workload_to_workspace"] == ["Admin"]
    return PORTAL


ASSERTIONS: dict[str, Callable[[Ctx], str]] = {
    "ops-workload-hub": a_workload_hub,
    "ops-user-data-functions-core": a_udf_core,
    "ops-workload-hub-workspace-assignment": a_assignment,
}


def load_ctx(inputs: Path) -> Ctx:
    """Load every generated input; exit 2 with a clear message when missing."""
    names = {
        "calls": "function_calls.json",
        "workloads": "workloads.json",
        "roles": "role_matrix.json",
        "settings": "tenant_settings.json",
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
    parser = argparse.ArgumentParser(description="Local simulation checks (group 07).")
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
