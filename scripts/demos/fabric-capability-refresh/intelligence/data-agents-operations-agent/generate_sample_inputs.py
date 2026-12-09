#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the data-agents-operations-agent demo (Data agents and operations agents).

Scenario: casino floor operations (no PII). Files: tables.json, roles.json (salted hashed
principal ids), questions.json, metrics.json, sp_configs.json, pipeline_runs.json,
bindings.json, manifests.json.

Writes JSON files to ``--out`` (default ``sample_inputs/generated/``, git-ignored).
Same seed gives byte-identical files. No personal data is generated.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
from pathlib import Path
from typing import Any

DEFAULT_SEED = 5105
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"

TABLES = {
    "slot_telemetry": ["machine_id", "ts", "temp_c", "coin_in"],
    "maintenance_tickets": ["ticket_id", "machine_id", "opened_ts", "severity"],
    "player_activity": ["session_id", "machine_id", "minutes_played"],
    "compliance_sar": ["case_id", "pattern_code", "amount_band"],
}
ROLE_READS = {
    "ops_analyst": ["slot_telemetry", "maintenance_tickets"],
    "floor_manager": ["slot_telemetry", "maintenance_tickets", "player_activity"],
    "compliance": ["compliance_sar", "player_activity"],
}
KEYWORDS = {
    "temperature": "slot_telemetry",
    "coin": "slot_telemetry",
    "ticket": "maintenance_tickets",
    "severity": "maintenance_tickets",
    "session": "player_activity",
    "minutes": "player_activity",
    "sar": "compliance_sar",
    "structuring": "compliance_sar",
}
ASKER = {
    "slot_telemetry": "ops_analyst",
    "maintenance_tickets": "ops_analyst",
    "player_activity": "floor_manager",
    "compliance_sar": "compliance",
}
QUESTION_STEMS = [
    ("What was the average temperature of the machines yesterday", "slot_telemetry"),
    ("Which machines have the highest coin in this week", "slot_telemetry"),
    ("How many open tickets have high severity", "maintenance_tickets"),
    ("List the oldest tickets by severity", "maintenance_tickets"),
    ("Average minutes played per session by machine", "player_activity"),
    ("How many session records exist for machine M03", "player_activity"),
    ("Count SAR structuring cases by amount band", "compliance_sar"),
    ("Which pattern codes appear most in SAR cases", "compliance_sar"),
    ("Top 5 machines by temperature spikes", "slot_telemetry"),
    ("Tickets opened per machine last month", "maintenance_tickets"),
    ("Total coin in per machine", "slot_telemetry"),
    ("Longest session minutes played", "player_activity"),
]


def _hash(role: str) -> str:
    salt = os.environ.get("FABRIC_POC_HASH_SALT")
    if not salt:
        raise RuntimeError(
            "FABRIC_POC_HASH_SALT is required to hash the synthetic principal ids "
            "(set it to any non-empty value, for example: FABRIC_POC_HASH_SALT=demo)"
        )
    return hashlib.sha256(f"{salt}:{role}".encode()).hexdigest()[:12]


def build_files(rng: random.Random) -> dict[str, Any]:
    roles = {
        role: {"principal_hash": _hash(role), "reads": reads}
        for role, reads in sorted(ROLE_READS.items())
    }
    questions = []
    for i, (text, table) in enumerate(QUESTION_STEMS, start=1):
        questions.append(
            {
                "id": f"q{i:02d}",
                "text": text,
                "expected_table": table,
                "asked_by_role": ASKER[table],
                "rows_returned": rng.choice([12, 48, 250, 999, 1000, 1480]),
            }
        )
    # Deliberate permission probe: an ops_analyst asks about SAR data.
    questions.append(
        {
            "id": "q13",
            "text": "Count SAR structuring cases by amount band",
            "expected_table": None,
            "asked_by_role": "ops_analyst",
            "rows_returned": 0,
        }
    )
    metrics = {}
    for m in range(1, 7):
        series = []
        base = 70 + rng.randint(0, 6)
        for tick in range(24):
            hot = (
                6 <= tick < 12
                if m == 3
                else (tick in (4, 5, 15, 16, 17) if m == 5 else False)
            )
            series.append(base + (18 if hot else 0) + rng.randint(-2, 2))
        metrics[f"M{m:02d}"] = series
    sp_configs = [
        {
            "name": "agent_floor_sp",
            "backing": "lakehouse",
            "identity": "service_principal",
            "tenant_setting_enabled": True,
        },
        {
            "name": "agent_kql_sp",
            "backing": "kql",
            "identity": "service_principal",
            "tenant_setting_enabled": True,
        },
        {
            "name": "agent_mi",
            "backing": "lakehouse",
            "identity": "managed_identity",
            "tenant_setting_enabled": True,
        },
        {
            "name": "agent_nosetting",
            "backing": "lakehouse",
            "identity": "service_principal",
            "tenant_setting_enabled": False,
        },
    ]
    codes = ["Timeout", "AuthFailed", "SourceMissing", "SchemaDrift"]
    pipeline_runs = [
        {
            "run_id": f"r{i:02d}",
            "pipeline": f"nightly_{i % 3}",
            "status": "Failed" if i % 2 else "Succeeded",
            "error_code": rng.choice(codes) if i % 2 else None,
        }
        for i in range(1, 9)
    ]
    bindings = [
        {"foundry_agent": "fa1", "data_agents": ["agent_floor"]},
        {"foundry_agent": "fa2", "data_agents": ["agent_floor", "agent_ops"]},
    ]
    manifest_keys = ["name", "instructions", "example_queries", "sources", "published"]
    manifests = {
        "dev": {
            "name": "agent_floor",
            "instructions": "Answer only from granted tables.",
            "example_queries": 6,
            "sources": ["lh_dev"],
            "published": False,
        },
        "test": {
            "name": "agent_floor",
            "instructions": "Answer only from granted tables.",
            "example_queries": 6,
            "sources": ["lh_test"],
            "published": True,
        },
        "required_keys": manifest_keys,
    }
    topics = [
        {
            "topic": "machine health",
            "tables": ["slot_telemetry", "maintenance_tickets"],
        },
        {"topic": "player sessions", "tables": ["player_activity"]},
    ]
    return {
        "tables": TABLES,
        "roles": roles,
        "keywords": KEYWORDS,
        "questions": questions,
        "metrics": metrics,
        "sp_configs": sp_configs,
        "pipeline_runs": pipeline_runs,
        "bindings": bindings,
        "manifests": manifests,
        "topics": topics,
        "published_agents": ["agent_floor"],
        "mcp_exposed": ["agent_floor"],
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
