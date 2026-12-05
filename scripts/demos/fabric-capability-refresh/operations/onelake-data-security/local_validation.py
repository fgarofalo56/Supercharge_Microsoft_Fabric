"""LOCAL SIMULATION for operations group 03 (OneLake data security and access control). Not executed in Fabric.

This script models, in pure Python, the *expected* behaviour of role, RLS and CLS evaluation with visible rows and columns counted per principal
against the deterministic inputs from ``generate_sample_inputs.py``. It proves
expected-result invariants a portal run must satisfy; it does not exercise any
Fabric service or API, and passing it is not evidence that Fabric behaves this
way. Rows that exist only in the portal print ``PORTAL`` instead of ``PASS``.
It also asserts that the walkthrough README mentions every row id of the group.
Exit code is 0 when every local assertion holds, 1 otherwise, 2 for missing
inputs.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import re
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
    / "03-onelake-data-security"
    / "README.md"
)
Ctx = dict[str, Any]
NEEDED = ["cases.csv", "roles.json", "principals.json", "config.json"]
ROW_IDS = [
    "ops-onelake-security-data-access-roles",
    "ops-onelake-security-rls-cls",
    "ops-onelake-security-sql-endpoint-modes",
    "ops-onelake-security-authorized-third-party-engines",
    "ops-workspace-roles",
    "ops-item-permissions-and-sharing",
    "ops-onelake-catalog-secure-tab",
]
PORTAL_ONLY = []


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load(inputs: Path) -> Ctx:
    return {
        "cases": read_csv(inputs / "cases.csv"),
        "roles": read_json(inputs / "roles.json"),
        "principals": {p["id"]: p for p in read_json(inputs / "principals.json")},
        "cfg": read_json(inputs / "config.json"),
    }


EQ = re.compile(r"^district = '(D\d+)'$")
IN = re.compile(r"^district IN \((.+)\)$")


def predicate(expr: str | None) -> Callable[[dict[str, str]], bool]:
    """Tiny evaluator for the two RLS shapes used in this demo (not a T-SQL engine)."""
    if expr is None:
        return lambda row: True
    m = EQ.match(expr)
    if m:
        return lambda row: row["district"] == m.group(1)
    m = IN.match(expr)
    if m:
        wanted = {x.strip().strip("'") for x in m.group(1).split(",")}
        return lambda row: row["district"] in wanted
    raise AssertionError(f"unsupported predicate {expr}")


def validate_roles(roles: list[dict[str, Any]]) -> list[str]:
    """ReadWrite roles cannot carry RLS or CLS constraints."""
    return [
        r["name"]
        for r in roles
        if r["permission"] == "ReadWrite" and (r["rows"] or r["columns"])
    ]


def visible(
    ctx: Ctx, principal_id: str, *, identity: str | None = None
) -> tuple[int, list[str]]:
    """Rows and columns visible to a principal; union across the roles it belongs to."""
    who = ctx["principals"][identity or principal_id]
    all_cols = ctx["cfg"]["columns"]
    if who["workspace_role"] in ("Admin", "Member", "Contributor"):
        return len(ctx["cases"]), list(all_cols)
    rows: set[int] = set()
    cols: set[str] = set()
    for role in ctx["roles"]:
        if who["id"] in role["members"]:
            pred = predicate(role["rows"])
            rows |= {i for i, r in enumerate(ctx["cases"]) if pred(r)}
            cols |= set(role["columns"] or all_cols)
    return len(rows), [c for c in all_cols if c in cols]


def a_roles(ctx: Ctx) -> None:
    n, cols = visible(ctx, "analyst_d01")
    assert n > 0 and cols, "a role member sees data"
    n, cols = visible(ctx, "outsider")
    assert (n, cols) == (0, []), (
        "role-negative: a Viewer in no role sees zero rows and zero columns"
    )
    n_admin, _ = visible(ctx, "contributor")
    assert n_admin == len(ctx["cases"]), (
        "Admin, Member and Contributor already have data access"
    )


def a_rls_cls(ctx: Ctx) -> None:
    d01 = sum(1 for r in ctx["cases"] if r["district"] == "D01")
    n, cols = visible(ctx, "analyst_d01")
    assert n == d01, "RLS limits rows to the district"
    assert "informant_code" not in cols and "case_id" in cols, (
        "CLS hides the column (absent, not masked)"
    )
    assert all(c in ctx["cfg"]["columns"] for c in cols)
    n2, _ = visible(ctx, "analyst_d02")
    assert n2 == sum(1 for r in ctx["cases"] if r["district"] in ("D02", "D03"))
    na, cols_a = visible(ctx, "auditor")
    assert na == len(ctx["cases"]) and "informant_code" in cols_a, (
        "the auditor sees every row and column"
    )
    assert visible(ctx, "outsider") == (0, [])
    assert validate_roles(ctx["roles"]) == [], "ReadWrite roles carry no constraints"
    bad = [
        {
            "name": "x",
            "permission": "ReadWrite",
            "rows": "district = 'D01'",
            "columns": None,
        }
    ]
    assert validate_roles(bad) == ["x"], "a ReadWrite role with RLS is rejected"


def a_sql_modes(ctx: Ctx) -> None:
    owner = ctx["cfg"]["item_owner"]
    n_user, _ = visible(ctx, "sql_only")
    assert n_user == 0, "user identity mode: the caller's own roles apply (none)"
    n_delegated, _ = visible(ctx, "sql_only", identity=owner)
    assert n_delegated == len(ctx["cases"]), (
        "delegated mode evaluates under the item owner's identity"
    )
    assert ctx["principals"]["sql_only"]["item_permission"] == "ReadData", (
        "ReadData is what opens SQL in delegated mode"
    )


def a_engines(ctx: Ctx) -> None:
    authorized = set(ctx["cfg"]["authorized_engines"])

    def engine_rows(engine: str, principal: str) -> int:
        return visible(ctx, principal)[0] if engine in authorized else 0

    assert (
        engine_rows("engine-registered", "analyst_d01")
        == visible(ctx, "analyst_d01")[0]
    )
    assert engine_rows("engine-unregistered", "analyst_d01") == 0, (
        "an unregistered engine is denied protected data"
    )


def a_workspace_roles(ctx: Ctx) -> None:
    m = ctx["cfg"]["workspace_role_matrix"]
    assert m["Admin"]["edit_security"] and m["Member"]["edit_security"]
    assert m["Contributor"]["write"] and not m["Contributor"]["edit_security"]
    assert not m["Viewer"]["read_onelake"], (
        "Viewer cannot read OneLake data without a security role"
    )
    assert (
        sum(
            1
            for p in ctx["principals"].values()
            if p["workspace_role"] == "Viewer" and p["id"] != "outsider"
        )
        >= 1
    )


def a_item_permissions(ctx: Ctx) -> None:
    grants = {
        "Read": {"metadata": True, "sql": False, "onelake": False},
        "ReadData": {"metadata": False, "sql": "delegated-only", "onelake": False},
        "ReadAll": {"metadata": False, "sql": False, "onelake": "DefaultReader"},
        "Write": {"metadata": True, "sql": True, "onelake": True},
    }
    seen = {p["item_permission"] for p in ctx["principals"].values()}
    assert seen <= set(grants), "every generated permission is a known level"
    assert (
        grants["Read"]["metadata"]
        and not grants["Read"]["sql"]
        and not grants["Read"]["onelake"]
    )


def a_secure_tab(ctx: Ctx) -> None:
    def visible_roles(pid: str) -> list[str]:
        who = ctx["principals"][pid]
        if who["workspace_role"] in ("Admin", "Member"):
            return [r["name"] for r in ctx["roles"]]
        return [r["name"] for r in ctx["roles"] if pid in r["members"]]

    assert len(visible_roles("admin")) == len(ctx["roles"]), (
        "Admin and Member see all roles"
    )
    assert visible_roles("analyst_d01") == ["d01-analyst"], (
        "Viewers see only their own access"
    )
    assert visible_roles("outsider") == [], "role-negative: no roles, nothing to see"


CHECKS: dict[str, Callable[[Ctx], None]] = {
    "ops-onelake-security-data-access-roles": a_roles,
    "ops-onelake-security-rls-cls": a_rls_cls,
    "ops-onelake-security-sql-endpoint-modes": a_sql_modes,
    "ops-onelake-security-authorized-third-party-engines": a_engines,
    "ops-workspace-roles": a_workspace_roles,
    "ops-item-permissions-and-sharing": a_item_permissions,
    "ops-onelake-catalog-secure-tab": a_secure_tab,
}


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 03).")
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    missing = [n for n in NEEDED if not (args.inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {args.inputs}: {', '.join(missing)}. Run generate_sample_inputs.py first.\n"
        )
        return 2
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)")
    ctx = load(args.inputs)
    failures = 0
    if set(CHECKS) | set(PORTAL_ONLY) != set(ROW_IDS) or set(CHECKS) & set(PORTAL_ONLY):
        print("FAIL  row bookkeeping: CHECKS and PORTAL_ONLY must partition ROW_IDS")
        failures += 1
    for row_id in ROW_IDS:
        if row_id in PORTAL_ONLY:
            print(f"PORTAL {row_id} (portal-only; not simulated)")
            continue
        try:
            CHECKS[row_id](ctx)
            print(f"PASS  {row_id}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {row_id}: {exc}")
    if README.is_file():
        text = README.read_text(encoding="utf-8")
        absent = [r for r in ROW_IDS if r not in text]
        if absent:
            failures += 1
            print(f"FAIL  README is missing row ids: {', '.join(absent)}")
        else:
            print(f"PASS  README mentions all {len(ROW_IDS)} row ids")
    else:
        failures += 1
        print(f"FAIL  README not found: {README}")
    simulated = len(ROW_IDS) - len(PORTAL_ONLY)
    print(
        f"{simulated}/{simulated} simulated rows checked, {len(PORTAL_ONLY)} portal-only rows, {failures} failure(s)"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
