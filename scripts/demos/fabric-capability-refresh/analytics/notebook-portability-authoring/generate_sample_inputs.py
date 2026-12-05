"""Generate deterministic synthetic inputs for the notebook portability demo.

Builds an ILLUSTRATIVE Git folder layout (not the exact Fabric item schema) with
two notebooks, a resources folder, deployment rules, a lakehouse shortcut
definition and a data-access-role file. All names are synthetic; no PII.

Local simulation only. Nothing here talks to Fabric.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

SEED = 4103
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"


def generate(out: Path, seed: int = SEED) -> dict[str, int]:
    rng = random.Random(seed)
    repo = out / "git_repo"
    for name, binding in (
        ("Bronze_Load.Notebook", "lh_bronze"),
        ("Gold_Kpi.Notebook", "lh_gold"),
    ):
        folder = repo / name
        (folder / "resources").mkdir(parents=True, exist_ok=True)
        (folder / "settings.illustrative.json").write_text(
            json.dumps({"autoBinding": True, "defaultLakehouseName": binding}),
            encoding="utf-8",
        )
        (folder / "resources" / "lookup.csv").write_bytes(
            bytes(rng.randrange(256) for _ in range(2048))
        )
    (repo / ".gitignore").write_text("*.tmp\nresources/cache/\n", encoding="utf-8")
    lakehouse = repo / "lh_bronze.Lakehouse"
    lakehouse.mkdir(parents=True, exist_ok=True)
    (lakehouse / "shortcuts.metadata.json").write_text(
        json.dumps(
            [
                {
                    "name": f"sc_{i}",
                    "path": "/Tables/dbo",
                    "target": {"type": "OneLake"},
                }
                for i in range(3)
            ]
        ),
        encoding="utf-8",
    )
    (lakehouse / "data-access-roles.json").write_text(
        json.dumps(
            [
                {
                    "name": "floor_ops",
                    "members": ["group:floor-analysts"],
                    "paths": ["Tables/dbo"],
                }
            ]
        ),
        encoding="utf-8",
    )
    rules = {
        "target_stage": "Test",
        "lakehouse_rule": {"Bronze_Load": "lh_bronze_test"},
    }
    (out / "deployment_rules.json").write_text(json.dumps(rules), encoding="utf-8")
    targets = {
        "Test": ["lh_bronze", "lh_bronze_test", "lh_gold"],
        "Prod": ["lh_bronze", "lh_gold"],
    }
    (out / "target_workspaces.json").write_text(json.dumps(targets), encoding="utf-8")
    (out / "agent_scope.json").write_text(
        json.dumps(
            {
                "workspace_id": "00000000-0000-0000-0000-000000000000",
                "approved_lakehouses": ["lh_bronze"],
                "approved_budget_usd": 25,
                "sandbox": True,
            }
        ),
        encoding="utf-8",
    )
    return {"notebooks": 2, "shortcuts": 3}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    (out / ".gitignore").write_text("*\n", encoding="utf-8")
    counts = generate(out, args.seed)
    print(f"wrote {counts} to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
