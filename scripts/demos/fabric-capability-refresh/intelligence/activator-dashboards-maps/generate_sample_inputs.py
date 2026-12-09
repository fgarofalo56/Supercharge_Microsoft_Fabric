#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the activator-dashboards-maps demo.

Scenario: energy grid operations. Five synthetic transformers (TX-01..TX-05)
report load and oil temperature once a minute for two hours. Known patterns are
injected so rule outcomes are exact:

  * TX-01 load 88 at minutes 30-32 (burst of three readings above 85);
  * TX-02 load 95 at minutes 50-54 (sustained overload);
  * TX-03 load 30 at minutes 70-72 (drops out of the 40-85 range);
  * TX-04 sends nothing in minutes 60-79 (silent device);
  * TX-05 load rises by 12 at minute 100 and stays.

Everything else is uniform noise in 58-62. Locations are fictional rectangle
coordinates, not real assets. No PII; FABRIC_POC_HASH_SALT is unused.

Writes to ``--out`` (default ``sample_inputs/generated/``, not committed):
``transformer_readings.csv``, ``substations.geojson``, ``dashboard_def.json``,
``ontology_entities.json``.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from pathlib import Path
from typing import Any

DEFAULT_SEED = 5404
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
MINUTES = 120
TRANSFORMERS = [f"TX-{i:02d}" for i in range(1, 6)]


def readings(rng: random.Random) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for minute in range(MINUTES):
        for tx in TRANSFORMERS:
            if tx == "TX-04" and 60 <= minute <= 79:
                continue
            load = rng.uniform(58, 62)
            if tx == "TX-01" and 30 <= minute <= 32:
                load = 88.0
            elif tx == "TX-02" and 50 <= minute <= 54:
                load = 95.0
            elif tx == "TX-03" and 70 <= minute <= 72:
                load = 30.0
            elif tx == "TX-05" and minute >= 100:
                load = 82.0
            rows.append(
                {
                    "transformer_id": tx,
                    "minute": minute,
                    "load_pct": round(load, 2),
                    "oil_temp_c": round(55 + load * 0.3 + rng.uniform(-1, 1), 2),
                }
            )
    return rows


def geo() -> dict[str, Any]:
    pts = {
        "TX-01": (-100.10, 40.10),
        "TX-02": (-100.05, 40.12),
        "TX-03": (-99.98, 40.08),
        "TX-04": (-99.90, 40.15),
        "TX-05": (-100.20, 40.30),
    }  # TX-05 outside the territory
    feats: list[dict[str, Any]] = [
        {
            "type": "Feature",
            "properties": {"transformer_id": k, "layer": "eventhouse"},
            "geometry": {"type": "Point", "coordinates": list(v)},
        }
        for k, v in pts.items()
    ]
    feats.append(
        {
            "type": "Feature",
            "properties": {"name": "service-territory", "layer": "lakehouse"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [-100.15, 40.0],
                        [-99.85, 40.0],
                        [-99.85, 40.2],
                        [-100.15, 40.2],
                        [-100.15, 40.0],
                    ]
                ],
            },
        }
    )
    return {"type": "FeatureCollection", "features": feats}


DASHBOARD = {
    "parameters": [{"name": "TransformerId", "default": "TX-02"}],
    "tiles": [
        {
            "id": "kpi-max-load",
            "kind": "kpi",
            "kql": "Readings | where TransformerId == _TransformerId | summarize MaxLoad=max(LoadPct)",
        },
        {
            "id": "ts-load",
            "kind": "timeseries",
            "kql": "Readings | where TransformerId == _TransformerId | summarize AvgLoad=avg(LoadPct) by bin(Minute, 5)",
        },
    ],
}

ONTOLOGY = {
    "entities": [
        {"type": "Transformer", "key": "transformer_id", "count": 5},
        {"type": "Substation", "key": "substation_id", "count": 2},
    ],
    "relationships": [["Transformer", "locatedAt", "Substation"]],
}


def generate(out: Path, seed: int = DEFAULT_SEED) -> None:
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    with (out / "transformer_readings.csv").open(
        "w", encoding="utf-8", newline=""
    ) as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["transformer_id", "minute", "load_pct", "oil_temp_c"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(readings(rng))
    payloads = {
        "substations.geojson": geo(),
        "dashboard_def.json": DASHBOARD,
        "ontology_entities.json": ONTOLOGY,
    }
    for name, obj in payloads.items():
        (out / name).write_text(
            json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8"
        )
    for name in ("transformer_readings.csv", *payloads):
        print(f"wrote {out / name}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    args = parser.parse_args(argv)
    generate(args.out, args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
