#!/usr/bin/env python3
"""Preflight for the iq-ontology-graph-plan-twin demo (Fabric IQ: ontology, graph, planning and digital twin builder).

Validates environment variables and the approved-scope file that the
``cloud_smoke.py --execute`` path needs. It makes NO network calls and exits
non-zero with a clear message when anything is missing. It is safe to run
anywhere; local simulation (``local_validation.py``) does not need it.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/preflight.py \
        --scope-file <path-to-approved-scope.json>

Environment:
    FABRIC_WORKSPACE_ID   GUID of the approved scratch workspace.
    DEMO_RUN_ID           4-12 chars, lowercase letters/digits (tags this run).
    DEMO_SCOPE_FILE       Optional alternative to --scope-file.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

GUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
RUN_ID_RE = re.compile(r"^[a-z0-9]{4,12}$")
SCOPE_FIELDS = (
    "workspace_id",
    "capacity_id",
    "budget_usd_max",
    "approved_by",
    "expires_utc",
)
MAX_MODEL_CALLS_CEILING = 20


def check_environment(env: dict[str, str]) -> list[str]:
    """Return a list of human-readable problems with the environment."""
    problems: list[str] = []
    if not GUID_RE.match(env.get("FABRIC_WORKSPACE_ID", "")):
        problems.append("FABRIC_WORKSPACE_ID is missing or not a GUID")
    if not RUN_ID_RE.match(env.get("DEMO_RUN_ID", "")):
        problems.append("DEMO_RUN_ID is missing or not 4-12 lowercase letters/digits")
    return problems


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


def check_scope(path: Path | None, env: dict[str, str]) -> list[str]:
    """Return problems with the approved-scope file (workspace, capacity, budget)."""
    if path is None:
        return ["no scope file: pass --scope-file or set DEMO_SCOPE_FILE"]
    resolved, error = resolve_scope_path(path)
    if resolved is None:
        return [error or "scope file is not usable"]
    path = resolved
    try:
        scope = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"scope file is not valid JSON: {exc}"]
    problems = [
        f"scope file missing field '{k}'" for k in SCOPE_FIELDS if k not in scope
    ]
    if problems:
        return problems
    if not GUID_RE.match(str(scope["workspace_id"])):
        problems.append("scope workspace_id is not a GUID")
    if not GUID_RE.match(str(scope["capacity_id"])):
        problems.append("scope capacity_id is not a GUID")
    if scope["workspace_id"] != env.get("FABRIC_WORKSPACE_ID"):
        problems.append("scope workspace_id does not match FABRIC_WORKSPACE_ID")
    budget = scope["budget_usd_max"]
    if not isinstance(budget, (int, float)) or not 0 < budget <= 50:
        problems.append("scope budget_usd_max must be a number in (0, 50]")
    calls = scope.get("max_model_calls", 0)
    if (
        not isinstance(calls, int)
        or isinstance(calls, bool)
        or not 0 <= calls <= MAX_MODEL_CALLS_CEILING
    ):
        problems.append(
            f"scope max_model_calls (optional) must be an integer 0-{MAX_MODEL_CALLS_CEILING}"
        )
    try:
        expires = datetime.fromisoformat(
            str(scope["expires_utc"]).replace("Z", "+00:00")
        )
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires <= datetime.now(timezone.utc):
            problems.append("scope file has expired")
    except ValueError:
        problems.append("scope expires_utc is not an ISO-8601 timestamp")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--scope-file", type=Path, default=os.environ.get("DEMO_SCOPE_FILE") or None
    )
    args = parser.parse_args(argv)
    scope_path = args.scope_file
    problems = check_environment(dict(os.environ)) + check_scope(
        scope_path, dict(os.environ)
    )
    if problems:
        print("PREFLIGHT FAILED (no network calls were made):", file=sys.stderr)
        for problem in problems:
            print(f"  - {problem}", file=sys.stderr)
        print(
            "Local simulation does not need this: run local_validation.py.",
            file=sys.stderr,
        )
        return 2
    print(
        "PREFLIGHT OK: environment and approved scope look valid (nothing was contacted)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
