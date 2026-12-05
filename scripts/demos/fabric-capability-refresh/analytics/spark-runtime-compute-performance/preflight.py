"""Preflight for the spark-runtime-compute-performance demo. Offline: reads env/config only, no network.

Exits 0 when every required setting is present and well formed, else exits 1
with one message per problem.

Required: FABRIC_WORKSPACE_ID (GUID), FABRIC_CAPACITY_SKU (F2..F2048 or Trial),
FABRIC_REGION, FABRIC_DEMO_CONFIRMED=yes (operator confirms an approved,
non-production workspace), FABRIC_CUSTOM_POOLS_ENABLED=yes. Values may also come from --config JSON.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

GUID = re.compile(r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$")
SKU = re.compile(r"^(F(2|4|8|16|32|64|128|256|512|1024|2048)|Trial)$")
REQUIRED = [
    "FABRIC_WORKSPACE_ID",
    "FABRIC_CAPACITY_SKU",
    "FABRIC_REGION",
    "FABRIC_DEMO_CONFIRMED",
    "FABRIC_CUSTOM_POOLS_ENABLED",
]


CONFIG_SUFFIXES = (".json", ".yaml", ".yml")


def resolve_config_path(path: Path) -> Path:
    """Resolve a config path from the CLI; reject traversal, odd suffixes and non-files."""
    if ".." in path.parts:
        raise SystemExit(f"--config rejected: path must not contain '..': {path}")
    resolved = path.resolve()
    if resolved.suffix.lower() not in CONFIG_SUFFIXES:
        raise SystemExit("--config rejected: must be a .json, .yaml or .yml file")
    if not resolved.is_file():
        raise SystemExit(f"--config rejected: file not found: {path}")
    return resolved


def collect(config: Path | None) -> dict[str, str]:
    values = {k: os.environ.get(k, "") for k in REQUIRED}
    if config is not None:
        loaded = json.loads(resolve_config_path(config).read_text(encoding="utf-8"))
        for key in REQUIRED:
            values[key] = str(loaded.get(key, values[key]))
    return values


def problems(values: dict[str, str]) -> list[str]:
    found = [f"missing {k}" for k in REQUIRED if not values.get(k)]
    if values.get("FABRIC_WORKSPACE_ID") and not GUID.match(
        values["FABRIC_WORKSPACE_ID"]
    ):
        found.append("FABRIC_WORKSPACE_ID is not a GUID")
    if values.get("FABRIC_CAPACITY_SKU") and not SKU.match(
        values["FABRIC_CAPACITY_SKU"]
    ):
        found.append("FABRIC_CAPACITY_SKU must be an F SKU (for example F64) or Trial")
    if (
        values.get("FABRIC_DEMO_CONFIRMED")
        and values["FABRIC_DEMO_CONFIRMED"].lower() != "yes"
    ):
        found.append("FABRIC_DEMO_CONFIRMED must be 'yes'")
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--config", type=Path, default=None, help="optional JSON with the same keys"
    )
    args = parser.parse_args()
    found = problems(collect(args.config))
    if found:
        print("PREFLIGHT FAILED (no network calls were made):", file=sys.stderr)
        for line in found:
            print(f"  - {line}", file=sys.stderr)
        return 1
    print(
        "preflight ok: configuration is present (nothing was verified against Fabric)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
