"""LOCAL SIMULATION of notebook portability rules (auto-binding, deployment
rules, Resources-in-Git limits, lakehouse Git definitions, DAR sync). This is
NOT Fabric execution; the JSON shapes are illustrative, not the Fabric schema.

Docs: https://learn.microsoft.com/fabric/data-engineering/notebook-source-control-deployment
      https://learn.microsoft.com/fabric/data-engineering/lakehouse-git-deployment-pipelines
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import sys
from pathlib import Path

DEFAULT_INPUTS = Path(__file__).resolve().parent / "sample_inputs" / "generated"
RESOURCES_COMMIT_LIMIT_BYTES = 50 * 1024 * 1024


def resolve_binding(
    notebook: str, bound_name: str, targets: list[str], rules: dict[str, dict[str, str]]
) -> tuple[str | None, str]:
    """Deployment rules override auto-binding; else bind by name if present."""
    rule = rules.get("lakehouse_rule", {})
    if notebook in rule:
        return rule[notebook], "deployment-rule"
    if bound_name in targets:
        return bound_name, "auto-binding"
    return None, "unbound"


def resources_ok(total_bytes: int) -> bool:
    return total_bytes < RESOURCES_COMMIT_LIMIT_BYTES


def ignored(path: str, patterns: list[str]) -> bool:
    return any(fnmatch.fnmatch(path, p) or path.startswith(p) for p in patterns)


def dar_sync(role: str, target_dar_enabled: bool, target_opted_in: bool) -> str:
    if role not in {"Admin", "Member"}:
        return "skipped: only Admin/Member can sync DAR"
    if target_dar_enabled and not target_opted_in:
        return "LakehouseImportUserActionNeededForObjectOverwrite"
    return "synced"


def agent_scope_ok(scope: dict[str, object]) -> list[str]:
    """Approval gate for the data engineering agent (preview): never run unscoped."""
    missing = [
        k
        for k in (
            "workspace_id",
            "approved_lakehouses",
            "approved_budget_usd",
            "sandbox",
        )
        if not scope.get(k)
    ]
    return [f"scope missing {k}" for k in missing]


def run(inputs: Path) -> list[str]:
    log: list[str] = []

    def check(label: str, ok: bool, detail: str) -> None:
        if not ok:
            raise AssertionError(f"FAIL {label}: {detail}")
        log.append(f"PASS {label}: {detail}")

    repo = inputs / "git_repo"
    rules = json.loads((inputs / "deployment_rules.json").read_text(encoding="utf-8"))
    targets = json.loads(
        (inputs / "target_workspaces.json").read_text(encoding="utf-8")
    )["Test"]
    bronze = resolve_binding("Bronze_Load", "lh_bronze", targets, rules)
    gold = resolve_binding("Gold_Kpi", "lh_gold", targets, rules)
    prod_gold = resolve_binding("Gold_Kpi", "lh_missing", targets, rules)
    check("auto-binding-by-name", gold == ("lh_gold", "auto-binding"), str(gold))
    check(
        "deployment-rule-overrides",
        bronze == ("lh_bronze_test", "deployment-rule"),
        str(bronze),
    )
    check("unbound-when-absent", prod_gold == (None, "unbound"), str(prod_gold))

    sizes = [p.stat().st_size for p in repo.rglob("lookup.csv")]
    check(
        "resources-under-limit",
        resources_ok(sum(sizes)),
        f"files={len(sizes)} bytes={sum(sizes)} limit={RESOURCES_COMMIT_LIMIT_BYTES}",
    )
    check(
        "resources-over-limit-detected",
        not resources_ok(60 * 1024 * 1024),
        "60 MB resource set would exceed the 50 MB commit limit",
    )
    patterns = (repo / ".gitignore").read_text(encoding="utf-8").split()
    check(
        "gitignore-patterns",
        ignored("a.tmp", patterns) and not ignored("lookup.csv", patterns),
        f"patterns={patterns}",
    )

    shortcuts = json.loads(
        (repo / "lh_bronze.Lakehouse" / "shortcuts.metadata.json").read_text(
            encoding="utf-8"
        )
    )
    check(
        "lakehouse-shortcut-definitions",
        len(shortcuts) == 3 and all("target" in s for s in shortcuts),
        f"shortcuts={len(shortcuts)}",
    )
    roles = json.loads(
        (repo / "lh_bronze.Lakehouse" / "data-access-roles.json").read_text(
            encoding="utf-8"
        )
    )
    check("dar-definition", len(roles) == 1, f"roles={len(roles)} (preview feature)")
    check(
        "dar-sync-permissions",
        dar_sync("Contributor", False, False).startswith("skipped"),
        dar_sync("Contributor", False, False),
    )
    check(
        "dar-opt-in-error",
        dar_sync("Admin", True, False)
        == "LakehouseImportUserActionNeededForObjectOverwrite",
        "target DAR enabled but not opted in",
    )
    check("dar-sync-ok", dar_sync("Member", True, True) == "synced", "opted in")

    scope = json.loads((inputs / "agent_scope.json").read_text(encoding="utf-8"))
    check(
        "agent-scope-complete",
        agent_scope_ok(scope) == [],
        "scope has workspace, lakehouses, budget, sandbox",
    )
    check(
        "agent-scope-missing-detected",
        len(agent_scope_ok({})) == 4,
        "empty scope -> 4 problems",
    )
    return log


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args()
    if not (args.inputs / "git_repo").exists():
        print(
            f"missing inputs in {args.inputs}; run generate_sample_inputs.py first",
            file=sys.stderr,
        )
        return 2
    print("LOCAL SIMULATION (not executed in Fabric)")
    try:
        for line in run(args.inputs):
            print(line)
    except AssertionError as exc:
        print(exc, file=sys.stderr)
        return 1
    print("ALL LOCAL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
