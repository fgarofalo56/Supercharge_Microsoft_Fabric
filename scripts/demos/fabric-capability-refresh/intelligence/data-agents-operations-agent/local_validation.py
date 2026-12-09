#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): data-agents-operations-agent demo (Data agents and operations agents).

Simulates, against deterministic synthetic inputs:
  * permission-trimmed grounding (an agent may only cite tables its role can read);
  * evaluation metrics (routing accuracy, 1,000-row cap) against a keyword-router stub;
  * service principal configuration rules, Foundry binding rule, MCP publish rule;
  * operations agent state vs transition rule evaluation on a 5-minute series;
  * read-only pipeline failure classification and a dev/test manifest diff.

These are teaching models of documented behaviour on synthetic data, not the
Fabric service. No model, network or cloud call is made. A pass here is not
evidence that any capability works in a tenant. It also asserts that the
walkthrough README mentions every row id of this group and carries the
matrix availability label for it.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/local_validation.py [--inputs <dir>]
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
from itertools import pairwise

import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
README = (
    ROOT
    / "docs/tutorials/capability-refresh/intelligence/05-data-agents-operations-agent/README.md"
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
    "intel-operations-agent-core": "simulated: state vs transition rules, action cap",
    "intel-operations-agent-investigator-performance": "portal-only",
    "intel-operations-agent-pipelines": "simulated: failure classification, read-only",
    "intel-data-agent-core": "simulated: permission-trimmed grounding",
    "intel-data-agent-sdk-evaluation": "simulated: evaluation metrics against a stub",
    "intel-data-agent-service-principal": "simulated: auth configuration rules",
    "intel-data-agent-copilot-studio-m365": "portal-only",
    "intel-data-agent-foundry-service": "simulated: one data agent per Foundry agent",
    "intel-data-agent-mcp-and-visuals": "simulated: published-only MCP exposure",
    "intel-data-agent-topics-nl2sql-rows": "simulated: 1,000-row cap and topics",
    "intel-data-agent-alm-git-deployment": "simulated: manifest diff",
    "intel-operations-agent-observability-investigation": "portal-only",
}

Check = tuple[str, bool]


def load_inputs(inputs: Path) -> dict[str, Any]:
    """Read every JSON file in ``inputs`` keyed by file stem."""
    data: dict[str, Any] = {}
    for path in sorted(inputs.glob("*.json")):
        data[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return data


ROW_CAP = 1000
ACTION_CAP_PER_DAY = 288  # 24 h x 12 evaluations per hour
ACCURACY_FLOOR = 0.8
CAUSE_MAP = {
    "Timeout": "retry later; check source capacity",
    "AuthFailed": "check connection credentials",
    "SourceMissing": "check the source path exists",
    "SchemaDrift": "review the source schema change",
}


def route(text: str, keywords: dict[str, str]) -> str | None:
    """Deterministic stub: first keyword hit decides the table."""
    lowered = text.lower()
    for word in sorted(keywords):
        if word in lowered:
            return keywords[word]
    return None


def answer(question: dict[str, Any], d: dict[str, Any]) -> dict[str, Any]:
    """Stub agent: refuses when the role cannot read the routed table."""
    table = route(question["text"], d["keywords"])
    readable = set(d["roles"][question["asked_by_role"]]["reads"])
    if table is None or table not in readable:
        return {
            "id": question["id"],
            "refused": True,
            "cited": [],
            "rows": 0,
            "truncated": False,
        }
    rows = int(question["rows_returned"])
    return {
        "id": question["id"],
        "refused": False,
        "cited": [table],
        "rows": min(rows, ROW_CAP),
        "truncated": rows > ROW_CAP,
    }


def evaluate_rule(series: list[int], threshold: int) -> tuple[int, int]:
    """Return (state_fires, transition_fires) for a 5-minute series."""
    state = sum(1 for v in series if v > threshold)
    transitions = sum(1 for prev, cur in pairwise(series) if prev <= threshold < cur)
    return state, transitions


def sp_problems(cfg: dict[str, Any]) -> list[str]:
    problems = []
    if cfg["identity"] != "service_principal":
        problems.append("managed identities are not supported")
    if cfg["backing"] == "kql":
        problems.append("KQL-backed agents are not supported")
    if not cfg["tenant_setting_enabled"]:
        problems.append("tenant setting is off")
    return problems


def run_checks(d: dict[str, Any]) -> list[Check]:
    checks: list[Check] = []
    answers = [answer(q, d) for q in d["questions"]]
    by_id = {a["id"]: a for a in answers}
    # Grounding and permissions.
    ok_cites = all(
        set(a["cited"]) <= set(d["roles"][q["asked_by_role"]]["reads"])
        for a, q in zip(answers, d["questions"], strict=True)
    )
    checks.append(("every cited table is readable by the asking role", ok_cites))
    answered = [a for a in answers if not a["refused"]]
    checks.append(
        (
            "every answered question cites at least one table",
            all(a["cited"] for a in answered),
        )
    )
    checks.append(
        (
            "SAR question from ops_analyst is refused, not answered",
            by_id["q13"]["refused"],
        )
    )
    # Evaluation metric (bounded, not exact strings).
    scored = [
        (a, q)
        for a, q in zip(answers, d["questions"], strict=True)
        if q["expected_table"]
    ]
    hits = sum(1 for a, q in scored if a["cited"] == [q["expected_table"]])
    accuracy = hits / len(scored)
    checks.append(
        (
            f"routing accuracy {accuracy:.2f} >= {ACCURACY_FLOOR}",
            accuracy >= ACCURACY_FLOOR,
        )
    )
    checks.append(
        (
            "answers have the expected schema",
            all(
                {"id", "refused", "cited", "rows", "truncated"} == set(a)
                for a in answers
            ),
        )
    )
    # 1,000-row cap.
    checks.append(
        (f"rows never exceed {ROW_CAP}", all(a["rows"] <= ROW_CAP for a in answers))
    )
    checks.append(
        (
            "answers above the cap are flagged truncated",
            all(
                a["truncated"] == (q["rows_returned"] > ROW_CAP)
                for a, q in zip(answers, d["questions"], strict=True)
                if not a["refused"]
            ),
        )
    )
    # Topics only reference configured tables.
    checks.append(
        (
            "topics reference only configured tables",
            all(set(t["tables"]) <= set(d["tables"]) for t in d["topics"]),
        )
    )
    # Principal hashing: ids are salted hashes, not role names.
    checks.append(
        (
            "principal ids are 12-char hashes",
            all(
                len(r["principal_hash"]) == 12 and r["principal_hash"] not in d["roles"]
                for r in d["roles"].values()
            ),
        )
    )
    # Service principal rules.
    res = {c["name"]: sp_problems(c) for c in d["sp_configs"]}
    checks.append(
        (
            "service principal + lakehouse + setting on is accepted",
            res["agent_floor_sp"] == [],
        )
    )
    checks.append(
        (
            "KQL-backed agent is rejected",
            "KQL-backed agents are not supported" in res["agent_kql_sp"],
        )
    )
    checks.append(
        (
            "managed identity is rejected",
            "managed identities are not supported" in res["agent_mi"],
        )
    )
    checks.append(
        (
            "missing tenant setting is rejected",
            "tenant setting is off" in res["agent_nosetting"],
        )
    )
    # Foundry binding and MCP exposure.
    flagged = [b["foundry_agent"] for b in d["bindings"] if len(b["data_agents"]) > 1]
    checks.append(("Foundry agent with two data agents is flagged", flagged == ["fa2"]))
    checks.append(
        (
            "MCP exposes only published agents",
            set(d["mcp_exposed"]) <= set(d["published_agents"]),
        )
    )
    # Operations agent rules.
    threshold = 80
    fires = {m: evaluate_rule(s, threshold) for m, s in d["metrics"].items()}
    checks.append(
        (
            "transition fires <= state fires for every machine",
            all(t <= s for s, t in fires.values()),
        )
    )
    checks.append(
        (
            "machine M03 sustained heat: 6 state fires, 1 transition",
            fires["M03"] == (6, 1),
        )
    )
    checks.append(
        (
            "machine M05 two episodes: 5 state fires, 2 transitions",
            fires["M05"] == (5, 2),
        )
    )
    checks.append(("quiet machines never fire", fires["M01"] == (0, 0)))
    total_actions = sum(s for s, _ in fires.values())
    checks.append(
        (
            f"daily action count {total_actions} <= cap {ACTION_CAP_PER_DAY}",
            total_actions <= ACTION_CAP_PER_DAY,
        )
    )
    # Pipelines: failure classification is read-only.
    failed = [r for r in d["pipeline_runs"] if r["status"] == "Failed"]
    advice = [
        {
            "run_id": r["run_id"],
            "cause": r["error_code"],
            "recommendation": CAUSE_MAP[r["error_code"]],
        }
        for r in failed
    ]
    checks.append(
        (
            "every failed run gets a mapped cause",
            len(advice) == len(failed) and all(a["cause"] in CAUSE_MAP for a in advice),
        )
    )
    checks.append(
        (
            "advice carries no write action",
            all(set(a) == {"run_id", "cause", "recommendation"} for a in advice),
        )
    )
    # ALM manifest diff.
    man = d["manifests"]
    required = set(man["required_keys"])
    checks.append(
        (
            "dev and test manifests have all required keys",
            required <= set(man["dev"]) and required <= set(man["test"]),
        )
    )
    diff = sorted(k for k in required if man["dev"][k] != man["test"][k])
    checks.append(
        (
            "dev/test differ only in sources and published flag",
            diff == ["published", "sources"],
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
            len(COVERAGE) == 12,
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
