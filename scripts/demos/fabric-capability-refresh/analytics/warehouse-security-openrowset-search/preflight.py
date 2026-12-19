"""Preflight for analytics group 09 (Warehouse security, OPENROWSET and search). Makes NO network calls.

Validates the environment (and, when given, the approval scope file) before any
cloud step. Exits 0 when everything required is present and 2 with one line per
problem otherwise. Values are never printed, only names. Nothing here changes a
tenant setting or grants a permission.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/preflight.py [--scope-file <scope.json>]

Identifiers must be GUIDs. Sign-in is not checked here.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

REQUIRED_ENV = ("FABRIC_TENANT_ID", "FABRIC_WORKSPACE_ID")
GUID = re.compile(r"^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$")
SCOPE_KEYS = (
    "approved_by",
    "approval_ref",
    "workspace_id",
    "budget_usd",
    "allow_actions",
)
SCOPE_SUFFIXES = (".json", ".yaml", ".yml")


def check_env(env: Mapping[str, str]) -> list[str]:
    """Return one problem string per missing or malformed variable."""
    problems = []
    for name in REQUIRED_ENV:
        value = env.get(name, "")
        if not value:
            problems.append(f"missing environment variable {name}")
        elif name.endswith("_ID") and not GUID.match(value):
            problems.append(f"{name} must be a GUID")
    return problems


def resolve_scope_path(path: Path) -> tuple[Path | None, str | None]:
    """Resolve a scope path from the CLI; reject traversal, odd suffixes and non-files."""
    if ".." in path.parts:
        return None, f"scope file path must not contain '..': {path}"
    resolved = path.resolve()
    if resolved.suffix.lower() not in SCOPE_SUFFIXES:
        return None, "scope file must be a .json, .yaml or .yml file"
    if not resolved.is_file():
        return None, f"scope file not found: {path}"
    return resolved, None


def check_scope(path: Path, env: Mapping[str, str]) -> list[str]:
    """Validate the approval scope file against the environment."""
    resolved, error = resolve_scope_path(path)
    if resolved is None:
        return [error or "scope file is not usable"]
    try:
        scope = json.loads(resolved.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"scope file unreadable: {exc}"]
    if not isinstance(scope, dict):
        return ["scope file must contain a JSON object"]
    problems = [f"scope file missing key {k}" for k in SCOPE_KEYS if k not in scope]
    if problems:
        return problems
    if not str(scope["approved_by"]).strip() or not str(scope["approval_ref"]).strip():
        problems.append("scope approved_by / approval_ref must be non-empty")
    if not isinstance(scope["budget_usd"], (int, float)) or scope["budget_usd"] < 0:
        problems.append("scope budget_usd must be a non-negative number")
    if not GUID.match(str(scope["workspace_id"])):
        problems.append("scope workspace_id must be a GUID")
    elif (
        env.get("FABRIC_WORKSPACE_ID")
        and str(scope["workspace_id"]).lower() != env["FABRIC_WORKSPACE_ID"].lower()
    ):
        problems.append("scope workspace_id does not match FABRIC_WORKSPACE_ID")
    if not isinstance(scope["allow_actions"], list):
        problems.append("scope allow_actions must be a list")
    elif scope["allow_actions"]:
        problems.append(
            "this group has no mutating action: allow_actions must be empty"
        )
    return problems


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Validate environment and approval scope."
    )
    parser.add_argument(
        "--scope-file", type=Path, default=None, help="approval scope JSON"
    )
    args = parser.parse_args(argv)
    problems = check_env(os.environ)
    if args.scope_file is not None:
        problems += check_scope(args.scope_file, os.environ)
    if problems:
        sys.stderr.write("PREFLIGHT FAILED (nothing was contacted):\n")
        for p in problems:
            sys.stderr.write(f"  - {p}\n")
        sys.stderr.write("See the README prerequisites section for each variable.\n")
        return 2
    print(
        "preflight ok: environment"
        + (" and scope file" if args.scope_file else "")
        + " are complete"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
