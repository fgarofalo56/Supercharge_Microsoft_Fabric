#!/usr/bin/env python3
"""Generate deterministic SYNTHETIC inputs for the copilot-mcp-industry demo (Copilot, MCP servers and industry solutions).

Scenario: casino compliance analyst with Copilot and MCP clients (synthetic, no PII). Files:
catalogue.json, requested.json, tenant_settings.json, licenses.json, usage.json,
consumption.json, interactions.json, industry.json, foundry.json.

Writes JSON files to ``--out`` (default ``sample_inputs/generated/``, git-ignored).
Same seed gives byte-identical files. No personal data is generated.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/generate_sample_inputs.py --out <out-dir>
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path
from typing import Any

DEFAULT_SEED = 8108
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"


def build_files(rng: random.Random) -> dict[str, Any]:
    catalogue = [
        {"name": "Fabric Core", "stage": "ga", "official": True},
        {
            "name": "Fabric IQ",
            "stage": "ga",
            "official": True,
            "scopes": ["Item.Read.All", "Item.Execute.All"],
            "sovereign": False,
        },
        {"name": "Data agent", "stage": "ga", "official": True},
        {"name": "Eventhouse", "stage": "public-preview", "official": True},
        {"name": "Activator", "stage": "public-preview", "official": True},
        {"name": "Operations agent", "stage": "public-preview", "official": True},
        {"name": "Data Warehouse", "stage": "public-preview", "official": True},
        {"name": "OneLake", "stage": "public-preview", "official": True},
        {"name": "Data Factory", "stage": "public-preview", "official": True},
        {"name": "Ontology", "stage": "public-preview", "official": True},
    ]
    requested = [
        {"client": "client_a", "server": "Fabric Core", "claims_stage": "ga"},
        {
            "client": "client_a",
            "server": "Eventhouse",
            "claims_stage": "public-preview",
        },
        {
            "client": "client_b",
            "server": "Community Fabric Helper",
            "claims_stage": "ga",
        },
        {"client": "client_b", "server": "Ontology", "claims_stage": "ga"},
    ]
    tenant = {
        "capabilities": {
            "copilot_in_fabric": ["copilot", "azure_openai"],
            "m365_copilot_chat": [
                "copilot",
                "azure_openai",
                "m365_admin_center",
                "fabric_iq_plugin",
            ],
            "operations_agent": ["copilot", "azure_openai", "teams"],
        },
        "enabled": ["copilot", "azure_openai", "teams", "m365_admin_center"],
        "capacity_region_group": "other",
        "cross_geo_enabled": False,
    }
    licenses = {
        "users": [
            {
                "user": "licensed_analyst",
                "m365_copilot_premium": True,
                "reads": ["sm_slots", "sm_compliance"],
            },
            {
                "user": "unlicensed_analyst",
                "m365_copilot_premium": False,
                "reads": ["sm_slots"],
            },
            {
                "user": "licensed_limited",
                "m365_copilot_premium": True,
                "reads": ["sm_slots"],
            },
        ],
        "semantic_models": ["sm_slots", "sm_compliance", "sm_hr"],
    }
    usage = [
        {
            "event": f"u{i:02d}",
            "feature": rng.choice(["copilot_chat", "data_agent", "operations_agent"]),
            "tokens_k": rng.randint(1, 8),
        }
        for i in range(1, 16)
    ]
    consumption = {"synthetic_cu_seconds_per_ktoken": 3, "budget_cu_seconds": 300}
    interactions = [
        {
            "id": f"i{i:02d}",
            "item_label": rng.choice(["Public", "Internal", "Confidential"]),
            "surface": rng.choice(["copilot", "data_agent"]),
        }
        for i in range(1, 13)
    ]
    industry = [
        {
            "solution": "Healthcare data solutions",
            "stage": "ga",
            "existing_customer_only_after": "2026-10-01",
            "managed_support_ends": "2027-12-31",
        },
        {
            "solution": "DAX Copilot integration",
            "stage": "ga",
            "needs_subscription": True,
        },
        {
            "solution": "DAX Copilot data transformation",
            "stage": "public-preview",
            "needs_subscription": True,
        },
        {
            "solution": "Orchestrate multimodal AI insights",
            "stage": "public-preview",
            "existing_customer_only_after": "2026-10-01",
        },
        {
            "solution": "Nonprofit data solutions",
            "stage": "deprecated",
            "support_ends": "2027-02-01",
        },
        {
            "solution": "Sustainability data solutions",
            "stage": "deprecated",
            "support_ends": "2025-11-14",
        },
    ]
    foundry = {
        "connections": [
            {"tool": "ontology", "auth": "entra_delegated", "capacity_required": True},
            {
                "tool": "data_agent",
                "auth": "entra_delegated",
                "capacity_required": True,
            },
        ],
        "estimated_agent_calls": 6,
        "max_agent_calls": 20,
    }
    return {
        "catalogue": catalogue,
        "requested": requested,
        "tenant_settings": tenant,
        "licenses": licenses,
        "usage": usage,
        "consumption": consumption,
        "interactions": interactions,
        "industry": industry,
        "foundry": foundry,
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
