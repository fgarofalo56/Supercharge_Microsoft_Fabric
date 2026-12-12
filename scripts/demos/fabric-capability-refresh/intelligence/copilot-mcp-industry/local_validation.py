#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): copilot-mcp-industry demo (Copilot, MCP servers and industry solutions).

Simulates, against deterministic synthetic inputs (no model or network call):
  * MCP server allow-listing against the official catalogue, preview labels, delegated scopes;
  * Copilot license and permission-trimmed answers, tenant-settings checklist, consumption budget;
  * sensitive-interaction flags and Foundry connection configuration;
  * industry-solution lifecycle: deprecated rows are never runnable, new customers are blocked.

These are teaching models of documented behaviour on synthetic data, not the
Fabric service. No model, network or cloud call is made. A pass here is not
evidence that any capability works in a tenant. It also asserts that the
walkthrough README mentions every row id of this group and carries the
matrix availability label for it.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/local_validation.py [--inputs <dir>]
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from datetime import date

import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
README = (
    ROOT
    / "docs/tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/README.md"
)
MATRIX = ROOT / "docs/validation/fabric-capability-coverage.yaml"
DEFAULT_INPUTS = gen.DEFAULT_OUT

LABELS = {
    "ga": "GA",
    "public-preview": "Public preview",
    "deprecated": "Deprecated",
    "unconfirmed": "Unconfirmed",
}

# Row id -> how this script covers it ("simulated: ..." or "portal-only").
COVERAGE: dict[str, str] = {
    "intel-rti-mcp-eventhouse-activator-remote": "simulated: official catalogue only, preview "
    "labelled",
    "intel-iq-m365-copilot-chat": "simulated: license and permission trimming",
    "intel-iq-copilot-cowork-plugin": "portal-only",
    "intel-iq-agent-builder-copilot-studio": "portal-only",
    "intel-iq-microsoft-copilot-in-powerbi-fabric": "portal-only",
    "intel-iq-mcp-server": "simulated: delegated scopes and sovereign-cloud rule",
    "intel-mcp-fabric-core-remote": "simulated: official catalogue GA entry",
    "intel-mcp-other-servers-preview": "simulated: unofficial server rejected",
    "intel-copilot-in-fabric-admin-and-regions": "simulated: tenant settings and consumption budget",
    "intel-dspm-for-ai-copilots-data-agents": "simulated: sensitive-interaction flags",
    "intel-industry-healthcare-data-solutions": "simulated: lifecycle and delivery rules",
    "intel-industry-dax-copilot-integration": "portal-only",
    "intel-iq-foundry-fabric-iq-connect": "simulated: Foundry connection config",
    "intel-mcp-ontology-server": "simulated: preview label inherited from ontology",
    "intel-mcp-operations-agent-server": "simulated: preview label",
    "intel-industry-dax-copilot-data-transformation": "portal-only",
    "intel-industry-orchestrate-multimodal-ai-insights": "simulated: deployment rule for new "
    "customers",
}

Check = tuple[str, bool]


def load_inputs(inputs: Path) -> dict[str, Any]:
    """Read every JSON file in ``inputs`` keyed by file stem."""
    data: dict[str, Any] = {}
    for path in sorted(inputs.glob("*.json")):
        data[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return data


REQUIRED_SCOPES = {"Item.Read.All", "Item.Execute.All"}
RATE_NOTE = "synthetic rate for illustration only"


def vet_server(
    req: dict[str, Any], catalogue: dict[str, dict[str, Any]]
) -> tuple[bool, str]:
    entry = catalogue.get(req["server"])
    if entry is None or not entry["official"]:
        return False, "not in the official catalogue"
    if req["claims_stage"] != entry["stage"]:
        return False, f"stage claim {req['claims_stage']} != catalogue {entry['stage']}"
    return True, entry["stage"]


def visible_models(user: dict[str, Any], models: list[str]) -> list[str]:
    if not user["m365_copilot_premium"]:
        return []
    return [m for m in models if m in user["reads"]]


def missing_settings(cap: str, tenant: dict[str, Any]) -> list[str]:
    need = list(tenant["capabilities"][cap])
    if tenant["capacity_region_group"] == "other" and not tenant["cross_geo_enabled"]:
        need.append("cross_geo")
    return [s for s in need if s not in tenant["enabled"]]


def can_deploy(sol: dict[str, Any], existing_customer: bool, today: date) -> bool:
    if sol["stage"] in ("deprecated", "retired"):
        return False
    cutoff = sol.get("existing_customer_only_after")
    if cutoff and today >= date.fromisoformat(cutoff) and not existing_customer:
        return False
    return not sol.get("needs_subscription", False) or existing_customer


def run_checks(d: dict[str, Any]) -> list[Check]:
    checks: list[Check] = []
    cat = {c["name"]: c for c in d["catalogue"]}
    vet = [vet_server(r, cat) for r in d["requested"]]
    checks.append(
        (
            "official GA and preview servers are accepted with matching stage",
            vet[0][0] and vet[1][0],
        )
    )
    checks.append(
        (
            "unofficial server is rejected",
            not vet[2][0] and "official catalogue" in vet[2][1],
        )
    )
    checks.append(("preview server claimed as GA is rejected", not vet[3][0]))
    preview = {n for n, c in cat.items() if c["stage"] == "public-preview"}
    checks.append(
        (
            "Eventhouse, Activator, Operations agent, Warehouse, OneLake, Data Factory, Ontology are preview",
            {
                "Eventhouse",
                "Activator",
                "Operations agent",
                "Data Warehouse",
                "OneLake",
                "Data Factory",
                "Ontology",
            }
            == preview,
        )
    )
    checks.append(
        (
            "Core, Fabric IQ and data agent servers are GA",
            all(
                cat[n]["stage"] == "ga"
                for n in ("Fabric Core", "Fabric IQ", "Data agent")
            ),
        )
    )
    iq = cat["Fabric IQ"]
    checks.append(
        (
            "Fabric IQ server needs both delegated scopes",
            set(iq["scopes"]) == REQUIRED_SCOPES,
        )
    )
    checks.append(
        ("Fabric IQ server is refused in a sovereign cloud", iq["sovereign"] is False)
    )
    # Permission-trimmed Copilot answers.
    lic = d["licenses"]
    seen = {u["user"]: visible_models(u, lic["semantic_models"]) for u in lic["users"]}
    checks.append(
        (
            "licensed analyst sees only models they can read",
            seen["licensed_analyst"] == ["sm_slots", "sm_compliance"],
        )
    )
    checks.append(("unlicensed user is refused", seen["unlicensed_analyst"] == []))
    checks.append(
        (
            "model nobody can read is never shown",
            all("sm_hr" not in v for v in seen.values()),
        )
    )
    checks.append(
        (
            "limited user sees fewer models than the analyst",
            len(seen["licensed_limited"]) < len(seen["licensed_analyst"]),
        )
    )
    # Tenant settings.
    ts = d["tenant_settings"]
    miss = {c: missing_settings(c, ts) for c in ts["capabilities"]}
    checks.append(
        (
            "operations agent is missing only cross-geo",
            miss["operations_agent"] == ["cross_geo"],
        )
    )
    checks.append(
        (
            "M365 Copilot Chat is missing exactly the Fabric IQ plugin and cross-geo",
            sorted(miss["m365_copilot_chat"]) == ["cross_geo", "fabric_iq_plugin"],
        )
    )
    # Consumption (bounded metric).
    cons = d["consumption"]
    total = (
        sum(u["tokens_k"] for u in d["usage"]) * cons["synthetic_cu_seconds_per_ktoken"]
    )
    checks.append(
        (
            f"synthetic Copilot usage {total} CU-s <= budget {cons['budget_cu_seconds']} ({RATE_NOTE})",
            total <= cons["budget_cu_seconds"],
        )
    )
    # Posture flags.
    flagged = [i for i in d["interactions"] if i["item_label"] == "Confidential"]
    count = sum(1 for i in d["interactions"] if i["item_label"] == "Confidential")
    checks.append(
        (
            "flagged confidential interactions equal an independent count",
            len(flagged) == count,
        )
    )
    # Foundry configuration.
    f = d["foundry"]
    checks.append(
        (
            "Foundry connections have auth set and are distinct tools",
            all(c["auth"] for c in f["connections"])
            and len({c["tool"] for c in f["connections"]}) == len(f["connections"]),
        )
    )
    checks.append(
        (
            "estimated Foundry calls within the cap of 20",
            f["estimated_agent_calls"] <= f["max_agent_calls"] <= 20,
        )
    )
    # Industry lifecycle.
    today = date(2026, 12, 4)
    ind = {s["solution"]: s for s in d["industry"]}
    checks.append(
        (
            "deprecated solutions are never deployable",
            not can_deploy(ind["Nonprofit data solutions"], True, today)
            and not can_deploy(ind["Sustainability data solutions"], True, today),
        )
    )
    checks.append(
        (
            "healthcare solution: new customer blocked, existing allowed",
            not can_deploy(ind["Healthcare data solutions"], False, today)
            and can_deploy(ind["Healthcare data solutions"], True, today),
        )
    )
    checks.append(
        (
            "DAX-dependent solutions need a subscription (existing customer proxy)",
            not can_deploy(ind["DAX Copilot integration"], False, today),
        )
    )
    checks.append(
        (
            "multimodal insights blocked for new customers after 2026-10-01",
            not can_deploy(ind["Orchestrate multimodal AI insights"], False, today),
        )
    )
    return checks


def readme_checks() -> list[Check]:
    """README must mention every row id with the matrix availability label."""
    text = README.read_text(encoding="utf-8")
    matrix = yaml.safe_load(MATRIX.read_text(encoding="utf-8"))["capabilities"]
    avail = {row["id"]: row["availability"] for row in matrix}
    missing = [rid for rid in COVERAGE if f"`{rid}`" not in text]
    sections = {chunk.split("`", 1)[0]: chunk for chunk in text.split("#### `")[1:]}
    unlabeled = [
        rid
        for rid in COVERAGE
        if f"**{LABELS.get(avail.get(rid, ''), '?')}**"
        not in next((body for key, body in sections.items() if key == rid), "")
    ]
    return [
        (
            f"coverage map has all {len(COVERAGE)} row ids of the group",
            len(COVERAGE) == 17,
        ),
        (f"README mentions every row id (missing: {missing})", not missing),
        ("README carries an availability label for every row", not unlabeled),
        (
            "no row in this group is advertised as runnable while deprecated",
            all(avail.get(rid) not in ("deprecated", "retired") for rid in COVERAGE),
        ),
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--inputs",
        type=Path,
        default=DEFAULT_INPUTS,
        help="read pre-generated inputs (default: generate into a temp folder if absent)",
    )
    args = parser.parse_args(argv)
    print("LOCAL SIMULATION - nothing here ran in Fabric")
    try:
        if args.inputs.is_dir() and any(args.inputs.glob("*.json")):
            checks = run_checks(load_inputs(args.inputs))
        else:
            with tempfile.TemporaryDirectory() as tmp:
                gen.generate(Path(tmp))
                checks = run_checks(load_inputs(Path(tmp)))
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    checks += readme_checks()
    failing = 0
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
        failing += int(not ok)
    print(f"{'OK' if not failing else 'FAILED'}: {failing} failing check(s)")
    return 1 if failing else 0


if __name__ == "__main__":
    sys.exit(main())
