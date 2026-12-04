#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the pipelines-orchestration-gateways demo.

Scenario: a nightly clinic-operations batch (no patient data, no PII) with
ingest -> validate -> transform pipelines, a retry/failure script per
activity, run-condition upstream runs, hourly windows and a gateway inventory.

Writes to ``--out`` (default ``sample_inputs/generated/``, not committed):
``pipeline_graph.json``, ``upstream_runs.json``, ``window_runs.json``, ``gateways.csv``.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path
from typing import Any

DEFAULT_SEED = 4121
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"


def pipeline_graph() -> dict[str, Any]:
    """Activity DAG with retry settings and a scripted outcome per attempt.

    ``outcomes`` lists the result of each attempt in order; the simulation
    reads them instead of calling anything.
    """
    return {
        "activities": [
            {
                "name": "CopyClinicVisits",
                "depends_on": [],
                "retry": 3,
                "interval_type": "fixed",
                "interval_sec": 30,
                "retry_if": None,
                "outcomes": [
                    {"ok": False, "code": "429"},
                    {"ok": False, "code": "429"},
                    {"ok": True},
                ],
            },
            {
                "name": "ValidateSchema",
                "depends_on": ["CopyClinicVisits"],
                "retry": 4,
                "interval_type": "increasing",
                "interval_sec": 10,
                "max_interval_sec": 80,
                "retry_if": None,
                "outcomes": [
                    {"ok": False, "code": "503"},
                    {"ok": False, "code": "503"},
                    {"ok": False, "code": "503"},
                    {"ok": False, "code": "503"},
                    {"ok": True},
                ],
            },
            {
                "name": "NotebookTransform",
                "depends_on": ["ValidateSchema"],
                "retry": 5,
                "interval_type": "fixed",
                "interval_sec": 60,
                "retry_if": {"field": "error_code", "op": "contains", "value": "429"},
                "outcomes": [{"ok": False, "code": "401"}],
            },
            {
                "name": "NotifyOwners",
                "depends_on": ["NotebookTransform"],
                "retry": 1,
                "interval_type": "fixed",
                "interval_sec": 30,
                "retry_if": None,
                "outcomes": [{"ok": True}],
            },
            {
                "name": "LegacyStep",
                "depends_on": ["ValidateSchema"],
                "retry": 1,
                "interval_type": "fixed",
                "interval_sec": 30,
                "retry_if": None,
                "deactivated": "Succeeded",
                "outcomes": [{"ok": False, "code": "500"}],
            },
            {
                "name": "PublishReport",
                "depends_on": ["LegacyStep"],
                "retry": 1,
                "interval_type": "fixed",
                "interval_sec": 30,
                "retry_if": None,
                "outcomes": [{"ok": True}],
            },
        ]
    }


def upstream_runs(rng: random.Random) -> dict[str, Any]:
    """Upstream pipeline runs keyed by run dimension (region + processing date)."""
    runs: list[dict[str, Any]] = []
    regions = ["north", "south", "east"]
    for day in ("2026-09-18", "2026-09-19"):
        for region in regions:
            for pipeline in ("ingest", "validate"):
                # one validate run is deliberately missing to keep a downstream blocked
                if pipeline == "validate" and region == "east" and day == "2026-09-19":
                    continue
                runs.append(
                    {
                        "pipeline": pipeline,
                        "region": region,
                        "date": day,
                        "state": "Succeeded" if rng.random() > 0.05 else "Failed",
                    }
                )
    return {"required_upstreams": ["ingest", "validate"], "runs": runs}


def window_runs() -> dict[str, Any]:
    """24 hourly upstream windows for one day; hour 13 failed first, then was rerun."""
    windows = [{"hour": h, "state": "Succeeded"} for h in range(24)]
    windows[13]["state"] = "Failed"
    return {"day": "2026-09-18", "windows": windows, "rerun_succeeded": [13]}


def gateways(rng: random.Random) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for i in range(8):
        rows.append(
            {
                "gateway_id": f"GW-OPDG-{i:02d}",
                "kind": "opdg",
                "version": f"3000.{rng.choice([270, 282, 290])}.{rng.choice([1, 5, 9])}",
                "sku": "",
                "oracle_mirroring": int(i % 3 == 0),
                "soft_deleted_days_ago": "",
            }
        )
    for i, sku in enumerate(["F2", "F8", "F16", "P1", "A4", "A2"]):
        rows.append(
            {
                "gateway_id": f"GW-VNET-{i:02d}",
                "kind": "vnet",
                "version": "",
                "sku": sku,
                "oracle_mirroring": 0,
                "soft_deleted_days_ago": "",
            }
        )
    rows.append(
        {
            "gateway_id": "GW-OPDG-DEL1",
            "kind": "opdg",
            "version": "3000.282.5",
            "sku": "",
            "oracle_mirroring": 0,
            "soft_deleted_days_ago": 12,
        }
    )
    rows.append(
        {
            "gateway_id": "GW-OPDG-DEL2",
            "kind": "opdg",
            "version": "3000.282.5",
            "sku": "",
            "oracle_mirroring": 0,
            "soft_deleted_days_ago": 41,
        }
    )
    return rows


def generate(out: Path, seed: int = DEFAULT_SEED) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(seed)
    paths = {
        "pipeline_graph": out / "pipeline_graph.json",
        "upstream_runs": out / "upstream_runs.json",
        "window_runs": out / "window_runs.json",
        "gateways": out / "gateways.csv",
    }
    for key, payload in (
        ("pipeline_graph", pipeline_graph()),
        ("upstream_runs", upstream_runs(rng)),
        ("window_runs", window_runs()),
    ):
        paths[key].write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    rows = gateways(rng)
    with paths["gateways"].open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)
    for name, path in generate(args.out, args.seed).items():
        print(f"wrote {name}: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
