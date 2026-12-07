#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the iq-ontology-graph-plan-twin demo (Fabric IQ: ontology, graph, planning and digital twin builder).

Scenario: federal grants office (synthetic codes only). Files: tables.json, ontology.json,
awards.json, access.json, budget.json, drivers.json, twin.json, proposals.json, stages.json.

Writes JSON files to ``--out`` (default ``sample_inputs/generated/``, git-ignored).
Same seed gives byte-identical files. No personal data is generated.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from typing import Any

DEFAULT_SEED = 6106
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"

STATES = ["TX", "NM", "OK", "AZ", "CO"]


def build_files(rng: random.Random) -> dict[str, Any]:
    agencies = [f"AG{i}" for i in range(1, 4)]
    programs = [
        {"program_id": f"P{i:02d}", "agency_code": agencies[(i - 1) % 3]}
        for i in range(1, 7)
    ]
    recipients = [
        {"recipient_id": f"R{i:03d}", "state": rng.choice(STATES)} for i in range(1, 17)
    ]
    awards = [
        {
            "award_id": f"A{i:03d}",
            "program_id": rng.choice(programs)["program_id"],
            "recipient_id": rng.choice(recipients)["recipient_id"],
            "amount": rng.randint(10, 90) * 1000,
        }
        for i in range(1, 25)
    ]
    tables = {
        "agencies": ["agency_code"],
        "programs": ["program_id", "agency_code"],
        "awards": ["award_id", "program_id", "recipient_id", "amount"],
        "recipients": ["recipient_id", "state"],
    }
    ontology = {
        "entity_types": {
            "Agency": {
                "key": "agency_code",
                "table": "agencies",
                "properties": {"agency_code": "agency_code"},
            },
            "Program": {
                "key": "program_id",
                "table": "programs",
                "properties": {
                    "program_id": "program_id",
                    "agency_code": "agency_code",
                },
            },
            "Award": {
                "key": "award_id",
                "table": "awards",
                "properties": {"award_id": "award_id", "amount": "amount"},
            },
            "Recipient": {
                "key": "recipient_id",
                "table": "recipients",
                "properties": {"recipient_id": "recipient_id", "state": "state"},
            },
        },
        "relationships": [
            {
                "name": "administers",
                "from": "Agency",
                "to": "Program",
                "via": {
                    "table": "programs",
                    "from_col": "agency_code",
                    "to_col": "program_id",
                },
            },
            {
                "name": "funds",
                "from": "Program",
                "to": "Award",
                "via": {
                    "table": "awards",
                    "from_col": "program_id",
                    "to_col": "award_id",
                },
            },
            {
                "name": "receives",
                "from": "Award",
                "to": "Recipient",
                "via": {
                    "table": "awards",
                    "from_col": "award_id",
                    "to_col": "recipient_id",
                },
            },
        ],
        "metrics": {
            "TotalAwarded": {"entity": "Award", "column": "amount", "aggregate": "sum"}
        },
    }
    access = {
        "owner": {"readable_states": STATES},
        "restricted": {"readable_states": ["TX", "NM"]},
    }
    budget = {
        "total": 1_200_000,
        "programs": {p["program_id"]: rng.randint(10, 30) * 10_000 for p in programs},
        "scenarios": {"base": 1.0, "growth_5pct": 1.05, "cut_10pct": 0.90},
    }
    # Make the program budgets sum to the total.
    keys = sorted(budget["programs"])
    run = sum(budget["programs"][k] for k in keys[:-1])
    budget["programs"][keys[-1]] = budget["total"] - run
    drivers = {
        "units": 1250,
        "price_cents": 4800,
        "reported_revenue_cents": 6_000_000,
        "writeback_rows": [100_000, 250_000, 650_000],
    }
    twin = {
        "entity_types": {
            "Pump": {
                "properties": {"asset_id": "string", "install_year": "int"},
                "timeseries": {"flow_lpm": "double", "temp_c": "double"},
            },
            "Room": {
                "properties": {"room_id": "string"},
                "timeseries": {"humidity": "double"},
            },
        },
        "mappings": [
            {
                "entity": "Pump",
                "source_table": "pump_assets",
                "columns": {
                    "asset_id": "string",
                    "install_year": "int",
                    "flow_lpm": "double",
                    "temp_c": "double",
                },
            },
            {
                "entity": "Room",
                "source_table": "rooms",
                "columns": {"room_id": "string", "humidity": "double"},
            },
        ],
        "relationships": [{"name": "locatedIn", "from": "Pump", "to": "Room"}],
        "workspace": {"autoscale_billing_spark": False},
    }
    proposals = [
        {"id": "pr1", "adds_entity_types": ["Audit"], "approved": True},
        {"id": "pr2", "adds_entity_types": ["Scratch"], "approved": False},
    ]
    stages = {
        "ontology": "public-preview",
        "graph": "public-preview",
        "plan": "ga",
        "operations_agent": "ga",
    }
    return {
        "tables": tables,
        "agencies": [{"agency_code": a} for a in agencies],
        "programs": programs,
        "recipients": recipients,
        "awards": awards,
        "ontology": ontology,
        "access": access,
        "budget": budget,
        "drivers": drivers,
        "twin": twin,
        "proposals": proposals,
        "stages": stages,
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
