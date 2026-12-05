"""Preflight checks for the semantic-models-direct-lake-reports demo (local environment and config only).

This script makes no network calls. It validates the Python version, the
libraries the local scripts import, the hashing salt, and (when supplied) the
approved-scope file that ``cloud_smoke.py --execute`` requires.

Usage, from the repository root:

    python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/preflight.py
    python scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/preflight.py --scope-file <path-to-scope.json>

Exit codes: 0 all checks passed, 1 at least one check failed.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import re
import sys
from pathlib import Path

GROUP = "semantic-models-direct-lake-reports"
REQUIRED_ENV = ("FABRIC_POC_HASH_SALT",)
REQUIRED_MODULES = ("pandas", "yaml")
# Keys every approved-scope file must carry, plus the ones this group needs.
REQUIRED_SCOPE_KEYS = (
    "workspace_id",
    "capacity_name",
    "budget_usd",
    "approved_by",
    "semantic_model_id",
)
GUID_KEYS = ("workspace_id", "semantic_model_id")
GUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


def check_python() -> list[str]:
    """Return problems with the interpreter version."""
    major, minor = (int(part) for part in platform.python_version_tuple()[:2])
    if (major, minor) < (3, 10):
        return [f"Python 3.10+ required, found {platform.python_version()}"]
    return []


def check_modules() -> list[str]:
    """Return problems for importable-library checks (no import side effects)."""
    return [
        f"missing Python module '{name}' (install the repo requirements)"
        for name in REQUIRED_MODULES
        if importlib.util.find_spec(name) is None
    ]


def check_env() -> list[str]:
    """Return problems with required environment variables (values never printed)."""
    return [
        f"environment variable {name} is not set (any non-empty string for local runs)"
        for name in REQUIRED_ENV
        if not os.environ.get(name)
    ]


SCOPE_SUFFIXES = (".json", ".yaml", ".yml")


def resolve_scope_path(path: Path) -> tuple[Path | None, str | None]:
    """Resolve a scope path taken from the CLI or env; reject traversal, odd suffixes, non-files."""
    if ".." in path.parts:
        return None, f"scope file path must not contain '..': {path}"
    resolved = path.resolve()
    if resolved.suffix.lower() not in SCOPE_SUFFIXES:
        return None, "scope file must be a .json, .yaml or .yml file"
    if not resolved.is_file():
        return None, f"scope file not found: {path}"
    return resolved, None


def check_scope(path: Path) -> list[str]:
    """Validate an approved-scope JSON file without contacting any service."""
    resolved, error = resolve_scope_path(path)
    if resolved is None:
        return [error or "scope file is not usable"]
    path = resolved
    try:
        scope = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"scope file is not valid JSON: {exc}"]
    if not isinstance(scope, dict):
        return ["scope file must contain a JSON object"]
    problems: list[str] = []
    for key in REQUIRED_SCOPE_KEYS:
        value = scope.get(key)
        if value in (None, ""):
            problems.append(f"scope file is missing '{key}'")
        elif isinstance(value, str) and ("<" in value or ">" in value):
            problems.append(f"scope key '{key}' still holds a placeholder: {value}")
    for key in GUID_KEYS:
        value = scope.get(key)
        if isinstance(value, str) and value and not GUID_RE.match(value):
            problems.append(f"scope key '{key}' is not a GUID")
    budget = scope.get("budget_usd")
    if budget is not None and (
        isinstance(budget, bool) or not isinstance(budget, (int, float)) or budget <= 0
    ):
        problems.append("scope key 'budget_usd' must be a positive number")
    return problems


def main(argv: list[str] | None = None) -> int:
    """Run all checks and return the process exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--scope-file",
        type=Path,
        default=None,
        help="optional approved-scope JSON to validate",
    )
    args = parser.parse_args(argv)

    problems = check_python() + check_modules() + check_env()
    if args.scope_file is not None:
        problems += check_scope(args.scope_file)

    if problems:
        print(f"PREFLIGHT FAILED for {GROUP}:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print(f"PREFLIGHT OK for {GROUP} (no network calls were made)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
