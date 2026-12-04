#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the data-science-ai-functions demo (Data science lifecycle, AI functions and semantic link).

Scenario: casino slot analytics (synthetic, no PII). Files: slot_daily.json, runs.json,
registry.json, comments.json, documents.json, files.json, semantic_model.json, meters.json,
wrangler.json, endpoint_policy.json.

Writes JSON files to ``--out`` (default ``sample_inputs/generated/``, git-ignored).
Same seed gives byte-identical files. No personal data is generated.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from typing import Any

DEFAULT_SEED = 7107
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"

ISSUES = [
    "bill jam",
    "screen flicker",
    "noise",
    "coin hopper empty",
    "door open",
    "network drop",
]
ZONES = ["north", "south", "east", "west"]
LABELS = ["hardware", "software", "cosmetic"]
HW = {"bill jam", "coin hopper empty", "door open", "noise"}
SW = {"screen flicker", "network drop"}


def build_files(rng: random.Random) -> dict[str, Any]:
    machines = [f"M{i:02d}" for i in range(1, 9)]
    days = 30
    series = {
        m: [rng.randint(900, 1100) + (d % 7) * 40 for d in range(days)]
        for m in machines
    }
    series["M04"][17] += 2400  # one deliberate spike
    runs = []
    for w in (1, 2, 3, 5, 7):
        # moving-average forecast error on M01 for window w (deterministic)
        s = series["M01"]
        errs = [s[i] - sum(s[i - w : i]) / w for i in range(w, days)]
        rmse = (sum(e * e for e in errs) / len(errs)) ** 0.5
        runs.append(
            {
                "run_id": f"run{w}",
                "params": {"window": w},
                "metrics": {"rmse": round(rmse, 3)},
            }
        )
    registry = {
        "model": "slot_forecast",
        "signature_inputs": ["machine_id", "day_index", "lag1"],
        "scoring_input_columns": ["machine_id", "day_index", "lag1"],
        "scoring_rows_in": 240,
        "scoring_rows_out": 240,
        "versions": [
            {"version": v, "flavor": "sklearn", "has_schema": True, "active": v >= 4}
            for v in range(1, 7)
        ],
        "candidates": [
            {"name": "ok_sklearn", "flavor": "sklearn", "has_schema": True},
            {"name": "ok_lightgbm", "flavor": "lightgbm", "has_schema": True},
            {"name": "tensor_model", "flavor": "pytorch", "has_schema": True},
            {"name": "schemaless", "flavor": "xgboost", "has_schema": False},
        ],
        "automl_trials": [
            {
                "trial": i,
                "metric": round(rng.uniform(40, 90), 2),
                "seconds": rng.randint(5, 25),
            }
            for i in range(1, 9)
        ],
        "automl_time_budget_seconds": 120,
    }
    endpoint_policy = {
        "allowed_flavors": ["keras", "lightgbm", "sklearn", "xgboost"],
        "max_active_versions": 5,
        "cu_seconds_per_node_second": 5,
        "planned_node_seconds": 600,
        "cu_seconds_budget": 5000,
        "dataflow_callers": [
            {"name": "sp_ok", "service_principal_allowed": True, "role": "Contributor"},
            {"name": "sp_viewer", "service_principal_allowed": True, "role": "Viewer"},
            {
                "name": "sp_off",
                "service_principal_allowed": False,
                "role": "Contributor",
            },
        ],
    }
    comments = []
    for i in range(1, 21):
        issue = rng.choice(ISSUES)
        comments.append(
            {
                "id": f"c{i:02d}",
                "machine_id": rng.choice(machines),
                "zone": rng.choice(ZONES),
                "text": f"{issue} reported on machine near the {rng.choice(ZONES)} bar",
                "issue": issue,
            }
        )
    documents = [
        {"doc_id": "d1", "text": "slot machine bill jam troubleshooting steps"},
        {"doc_id": "d2", "text": "coin hopper refill procedure for floor staff"},
        {"doc_id": "d3", "text": "network drop diagnostics for slot floor switches"},
    ]
    questions = [
        {"q": "how to fix a bill jam", "expected": "d1"},
        {"q": "refill the coin hopper", "expected": "d2"},
        {"q": "diagnose network drop", "expected": "d3"},
    ]
    files = {
        "manifest": [
            {"path": "Files/synthetic/receipt_01.png", "type": "png", "kb": 120},
            {"path": "Files/synthetic/report_01.pdf", "type": "pdf", "kb": 800},
        ],
        "max_kb": 5000,
        "allowed_types": ["png", "jpg", "pdf"],
        "rejected_example": {
            "path": "Files/synthetic/archive.zip",
            "type": "zip",
            "kb": 100,
        },
    }
    semantic = {
        "tables": {
            "Machines": ["machine_id", "zone"],
            "Coin": ["machine_id", "day", "coin_in"],
        },
        "relationships": [{"from": "Coin.machine_id", "to": "Machines.machine_id"}],
        "machines": [
            {"machine_id": m, "zone": ZONES[i % 4]} for i, m in enumerate(machines)
        ],
        "coin_rows": [
            {"machine_id": m, "day": d, "coin_in": v}
            for m, vs in series.items()
            for d, v in enumerate(vs[:5])
        ],
        "measure": {"name": "Total Coin In", "definition": "SUM(Coin[coin_in])"},
    }
    meters = {
        "lines": [
            {"meter": "ai_functions", "cu_seconds": 1200},
            {"meter": "ai_services", "cu_seconds": 800},
        ],
        "budget_cu_seconds": 5000,
    }
    wrangler = {
        "input": [
            {"machine_id": "M01", "coin": 10, "note": None},
            {"machine_id": "M02", "coin": 12, "note": "ok"},
            {"machine_id": "M03", "coin": None, "note": "ok"},
        ],
        "steps": [
            {"op": "drop_null", "column": "coin"},
            {"op": "rename", "from": "note", "to": "comment"},
        ],
        "expected_columns": ["machine_id", "coin", "comment"],
        "expected_rows": 2,
    }
    return {
        "slot_daily": series,
        "runs": runs,
        "registry": registry,
        "endpoint_policy": endpoint_policy,
        "comments": comments,
        "documents": documents,
        "questions": questions,
        "files": files,
        "semantic_model": semantic,
        "meters": meters,
        "wrangler": wrangler,
    }


def generate(out: Path, seed: int = DEFAULT_SEED) -> list[Path]:
    """Write every input file into ``out`` and return the paths."""
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    written: list[Path] = []
    for name, payload in build_files(rng).items():
        path = out / f"{name}.json"
        path.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)
    try:
        paths = generate(args.out, args.seed)
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    for path in paths:
        print(f"wrote {path} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
