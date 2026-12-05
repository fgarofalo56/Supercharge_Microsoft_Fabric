"""Deterministic synthetic inputs for the DevOps lifecycle demo (group 06).

Scenario: a synthetic manufacturing predictive-maintenance workspace promoted
dev -> test -> prod. The generator writes a variable library with per-stage value
sets, deployment-pipeline stages with rules, a workspace item inventory, a
deployment plan, a Git change list and item definitions that carry dev-only
tokens (for the substitution check).

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/generate_sample_inputs.py --out <output-dir>

Output is deterministic for a given seed and salt. Owner identifiers are salted
hashes of synthetic values; no personal data is generated. Nothing here makes a
network call.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
from pathlib import Path

SEED = 20261204
SALT_ENV = "FABRIC_POC_HASH_SALT"
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
STAGES = ("dev", "test", "prod")
# Item types and flags are synthetic. git_supported mirrors the idea that
# unsupported items are ignored by Git integration; preview marks the preview
# item types listed in the matrix row for the supported-items list.
ITEM_TYPES = (
    ("Notebook", True, False),
    ("DataPipeline", True, False),
    ("Lakehouse", True, False),
    ("VariableLibrary", True, False),
    ("MLModel", True, True),
    ("MLExperiment", True, True),
    ("OperationsAgent", True, True),
    (
        "Dashboard",
        False,
        False,
    ),  # legacy Power BI dashboards: not supported (synthetic flag)
)


def require_salt() -> str:
    """Return the hash salt or exit with a clear message."""
    salt = os.environ.get(SALT_ENV, "")
    if not salt:
        sys.stderr.write(
            f"ERROR: {SALT_ENV} is not set. Set it to any non-secret demo value, "
            f"for example: {SALT_ENV}=demo\n"
        )
        raise SystemExit(2)
    return salt


def hid(salt: str, value: str) -> str:
    """Salted, truncated SHA-256 of a synthetic identifier."""
    return hashlib.sha256(f"{salt}:{value}".encode()).hexdigest()[:16]


def build_items(rng: random.Random, salt: str) -> list[dict[str, object]]:
    """Item inventory (40 items)."""
    items = []
    for n in range(40):
        kind, supported, preview = ITEM_TYPES[n % len(ITEM_TYPES)]
        items.append(
            {
                "name": f"{kind.lower()}_{n:02d}",
                "type": kind,
                "git_supported": supported,
                "preview_type": preview,
                "in_git": supported and rng.random() > 0.15,
                "owner": hid(salt, f"owner:{rng.randrange(4)}"),
            }
        )
    return items


def build_library() -> dict[str, object]:
    """Variable library: defaults plus per-stage overrides."""
    return {
        "variables": [
            {"name": "lakehouse_name", "type": "String", "default": "lh_pdm_dev"},
            {"name": "batch_size", "type": "Integer", "default": 500},
            {"name": "schema_version", "type": "String", "default": "v3"},
            {"name": "alert_threshold_pct", "type": "Number", "default": 5.0},
        ],
        "value_sets": {
            "dev": {},
            "test": {"lakehouse_name": "lh_pdm_test", "batch_size": 2000},
            "prod": {
                "lakehouse_name": "lh_pdm_prod",
                "batch_size": 10000,
                "alert_threshold_pct": 1.5,
            },
        },
        "active_value_set_by_stage": {"dev": "dev", "test": "test", "prod": "prod"},
    }


def build_stages() -> dict[str, object]:
    """Deployment pipeline stages and rules (synthetic ids)."""
    stages = []
    for i, name in enumerate(STAGES):
        stages.append(
            {
                "name": name,
                "order": i,
                "workspace_id": f"00000000-0000-4000-8000-{i + 1:012d}",
                "rules": [
                    {
                        "kind": "data-source",
                        "item": "notebook_00",
                        "replace": "lh_pdm_dev",
                        "with": f"lh_pdm_{name}",
                    },
                    {
                        "kind": "parameter",
                        "item": "datapipeline_01",
                        "name": "batch_size",
                        "value": [500, 2000, 10000][i],
                    },
                ],
            }
        )
    return {
        "stages": stages,
        "max_items_per_deployment": 300,
        "batch_sizes": [40, 300, 301],
    }


def build_plan() -> dict[str, object]:
    """Deployment plan: ordered groups with pre/post actions."""
    return {
        "groups": [
            {
                "id": "g1",
                "order": 1,
                "depends_on": [],
                "items": ["lakehouse_02", "variablelibrary_03"],
            },
            {
                "id": "g2",
                "order": 2,
                "depends_on": ["g1"],
                "items": ["notebook_00", "datapipeline_01"],
            },
            {"id": "g3", "order": 3, "depends_on": ["g2"], "items": ["mlmodel_04"]},
        ],
        "actions": [
            {"id": "a1", "phase": "pre", "group": "g1", "type": "Notebook"},
            {"id": "a2", "phase": "post", "group": "g2", "type": "Pipeline"},
            {"id": "a3", "phase": "post", "group": "g3", "type": "UserDataFunction"},
        ],
        "warehouse_scripts": [
            {"id": "w1", "phase": "pre", "sql": "-- synthetic: drop temp objects"},
            {
                "id": "w2",
                "phase": "post",
                "sql": "-- synthetic: grant select to reporting role",
            },
        ],
        "udf_return_bytes": 600 * 1024,
    }


def build_git_changes() -> list[dict[str, object]]:
    """File-level change list; selected files are the ones to commit."""
    files = [
        ("notebook_00", "notebook-content.py"),
        ("notebook_00", ".platform"),
        ("datapipeline_01", "pipeline-content.json"),
        ("lakehouse_02", ".platform"),
        ("variablelibrary_03", "variables.json"),
        ("mlmodel_04", "metadata.json"),
    ]
    return [
        {"item": i, "path": p, "selected": n % 2 == 0} for n, (i, p) in enumerate(files)
    ]


def build_definitions() -> dict[str, str]:
    """Item definitions containing dev-only tokens, for the substitution check."""
    return {
        "notebook_00": "attach lakehouse lh_pdm_dev; batch=500",
        "datapipeline_01": "source=lh_pdm_dev; threshold=5.0",
    }


def main(argv: list[str] | None = None) -> int:
    """Generate every input file and a manifest."""
    parser = argparse.ArgumentParser(
        description="Generate synthetic inputs (group 06)."
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help="output directory"
    )
    args = parser.parse_args(argv)
    salt = require_salt()
    rng = random.Random(SEED)
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    items = build_items(rng, salt)
    files = {
        "items.json": items,
        "variable_library.json": build_library(),
        "stages.json": build_stages(),
        "deployment_plan.json": build_plan(),
        "git_changes.json": build_git_changes(),
        "definitions.json": build_definitions(),
    }
    for name, payload in files.items():
        (out / name).write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    manifest = {
        "seed": SEED,
        "items": len(items),
        "git_supported": sum(1 for i in items if i["git_supported"]),
        "in_git": sum(1 for i in items if i["in_git"]),
        "preview_items": sum(1 for i in items if i["preview_type"]),
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(files)} data files and manifest.json to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
