#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): iq-ontology-graph-plan-twin demo (Fabric IQ: ontology, graph, planning and digital twin builder).

Simulates, against deterministic synthetic inputs:
  * ontology entity/relationship schema and table-binding validation, metric arithmetic;
  * graph reachability (BFS) vs join-based counts, opt-in materialization, permission-trimmed counts;
  * planning scenario arithmetic, two-method totals, driver tree and write-back reconciliation;
  * digital twin mapping rules, proposal-first ontology changes and a Turtle-style round trip.

These are teaching models of documented behaviour on synthetic data, not the
Fabric service. No model, network or cloud call is made. A pass here is not
evidence that any capability works in a tenant. It also asserts that the
walkthrough README mentions every row id of this group and carries the
matrix availability label for it.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/local_validation.py [--inputs <dir>]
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
from collections import deque

import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
README = (
    ROOT
    / "docs/tutorials/capability-refresh/intelligence/06-iq-ontology-graph-plan-twin/README.md"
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
    "intel-iq-workload-overview": "simulated: stage labels",
    "intel-iq-ontology": "simulated: ontology schema, bindings, metric",
    "intel-iq-ontology-integrations": "simulated: permission-trimmed answer count",
    "intel-iq-graph-item": "simulated: reachability two ways",
    "intel-iq-graph-nl2gql-data-agent": "portal-only",
    "intel-iq-plan": "simulated: planning arithmetic",
    "intel-iq-plan-native-engine": "simulated: two-method totals",
    "intel-digital-twin-builder-core": "simulated: twin mapping rules",
    "intel-iq-ontology-agent": "simulated: proposal-first changes",
    "intel-iq-ontology-import-export-versions": "simulated: round trip and empty-target rule",
    "intel-iq-ontology-graph-materialization": "simulated: opt-in materialization",
    "intel-iq-plan-components": "simulated: driver tree and write-back reconcile",
}

Check = tuple[str, bool]


def load_inputs(inputs: Path) -> dict[str, Any]:
    """Read every JSON file in ``inputs`` keyed by file stem."""
    data: dict[str, Any] = {}
    for path in sorted(inputs.glob("*.json")):
        data[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return data


def ontology_problems(onto: dict[str, Any], tables: dict[str, list[str]]) -> list[str]:
    problems: list[str] = []
    types = onto["entity_types"]
    for name, et in types.items():
        cols = tables.get(et["table"])
        if cols is None:
            problems.append(f"{name}: table {et['table']} missing")
            continue
        if et["key"] not in cols:
            problems.append(f"{name}: key {et['key']} not in table")
        for prop, col in et["properties"].items():
            if col not in cols:
                problems.append(f"{name}.{prop}: column {col} not in table")
    for rel in onto["relationships"]:
        for end in ("from", "to"):
            if rel[end] not in types:
                problems.append(f"{rel['name']}: unknown entity {rel[end]}")
    return problems


def edges(
    d: dict[str, Any], allowed_states: set[str] | None = None
) -> list[tuple[str, str]]:
    """Graph edges derived from bindings; optionally trimmed by recipient state."""
    state = {r["recipient_id"]: r["state"] for r in d["recipients"]}
    out: list[tuple[str, str]] = []
    for p in d["programs"]:
        out.append((p["agency_code"], p["program_id"]))
    for a in d["awards"]:
        if (
            allowed_states is not None
            and state[a["recipient_id"]] not in allowed_states
        ):
            continue
        out.append((a["program_id"], a["award_id"]))
        out.append((a["award_id"], a["recipient_id"]))
    return out


def reach(edge_list: list[tuple[str, str]], start: str) -> set[str]:
    adj: dict[str, list[str]] = {}
    for s, t in edge_list:
        adj.setdefault(s, []).append(t)
    seen = {start}
    queue = deque([start])
    while queue:
        for nxt in adj.get(queue.popleft(), []):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def to_triples(onto: dict[str, Any]) -> list[str]:
    triples = [f"{n} a EntityType ." for n in sorted(onto["entity_types"])]
    triples += [f"{r['from']} {r['name']} {r['to']} ." for r in onto["relationships"]]
    return triples


def from_triples(
    triples: list[str], target_empty: bool
) -> tuple[set[str], set[tuple[str, str, str]]]:
    if not target_empty:
        raise ValueError("import is only allowed into an empty ontology")
    ents: set[str] = set()
    rels: set[tuple[str, str, str]] = set()
    for line in triples:
        s, p, o, _dot = line.split(" ")
        if p == "a":
            ents.add(s)
        else:
            rels.add((s, p, o))
    return ents, rels


def run_checks(d: dict[str, Any]) -> list[Check]:
    checks: list[Check] = []
    onto, tables = d["ontology"], d["tables"]
    # Stage labels (the IQ split verified 2026-12-04).
    st = d["stages"]
    checks.append(
        (
            "stage map: ontology and graph preview, plan and operations agent GA",
            st
            == {
                "ontology": "public-preview",
                "graph": "public-preview",
                "plan": "ga",
                "operations_agent": "ga",
            },
        )
    )
    # Ontology schema and binding validation.
    checks.append(
        ("ontology schema and bindings valid", ontology_problems(onto, tables) == [])
    )
    broken = json.loads(json.dumps(onto))
    broken["relationships"][0]["to"] = "Nonexistent"
    broken["entity_types"]["Award"]["properties"]["amount"] = "no_such_column"
    found = ontology_problems(broken, tables)
    checks.append(
        ("validator catches an unknown entity and an unbound column", len(found) == 2)
    )
    # Metric arithmetic.
    total = sum(a["amount"] for a in d["awards"])
    spec = onto["metrics"]["TotalAwarded"]
    checks.append(
        (
            "TotalAwarded metric equals independent sum",
            spec["aggregate"] == "sum"
            and total == sum(int(a[spec["column"]]) for a in d["awards"]),
        )
    )
    # Graph reachability two ways.
    elist = edges(d)
    recipients_by_agency = {}
    for ag in (a["agency_code"] for a in d["agencies"]):
        recipients_by_agency[ag] = {n for n in reach(elist, ag) if n.startswith("R")}
    joined: dict[str, set[str]] = {a["agency_code"]: set() for a in d["agencies"]}
    agency_of = {p["program_id"]: p["agency_code"] for p in d["programs"]}
    for a in d["awards"]:
        joined[agency_of[a["program_id"]]].add(a["recipient_id"])
    checks.append(
        (
            "BFS reachability equals join-based recipients per agency",
            recipients_by_agency == joined,
        )
    )
    checks.append(
        (
            "every agency reaches at least one recipient",
            all(recipients_by_agency.values()),
        )
    )
    # Permission-trimmed counts.
    allowed = {k: set(v["readable_states"]) for k, v in d["access"].items()}
    owner = len(
        {
            n
            for ag in joined
            for n in reach(edges(d, allowed["owner"]), ag)
            if n.startswith("R")
        }
    )
    restricted = len(
        {
            n
            for ag in joined
            for n in reach(edges(d, allowed["restricted"]), ag)
            if n.startswith("R")
        }
    )
    checks.append(
        (
            f"restricted role sees fewer recipients ({restricted} < {owner})",
            0 < restricted < owner,
        )
    )

    # Materialization: schema only until opt-in.
    def materialized_nodes(opt_in: bool) -> int:
        return (
            (
                len(d["agencies"])
                + len(d["programs"])
                + len(d["awards"])
                + len(d["recipients"])
            )
            if opt_in
            else 0
        )

    checks.append(
        ("schema-only graph has zero instance nodes", materialized_nodes(False) == 0)
    )
    checks.append(
        (
            "opt-in materialization yields one node per bound row",
            materialized_nodes(True) == 3 + 6 + 24 + 16,
        )
    )
    # Planning arithmetic.
    b = d["budget"]
    checks.append(
        ("program budgets sum to the total", sum(b["programs"].values()) == b["total"])
    )
    scen = {k: round(b["total"] * f, 2) for k, f in b["scenarios"].items()}
    checks.append(
        (
            "scenario totals equal base times factor",
            scen
            == {
                "base": 1_200_000.0,
                "growth_5pct": 1_260_000.0,
                "cut_10pct": 1_080_000.0,
            },
        )
    )
    loop_total = 0.0
    for v in b["programs"].values():
        loop_total += v * b["scenarios"]["growth_5pct"]
    checks.append(
        (
            "loop and aggregate totals agree (native engine model)",
            abs(loop_total - scen["growth_5pct"]) < 0.01,
        )
    )
    # Driver tree and write-back.
    dr = d["drivers"]
    revenue_cents = dr["units"] * dr["price_cents"]
    checks.append(
        (
            "driver tree: units x price equals reported revenue",
            revenue_cents == dr["reported_revenue_cents"],
        )
    )
    checks.append(
        (
            "write-back rows reconcile to the sheet total",
            sum(dr["writeback_rows"]) == 1_000_000,
        )
    )
    # Twin mapping.
    tw = d["twin"]
    ok_map = True
    for m in tw["mappings"]:
        et = tw["entity_types"][m["entity"]]
        declared = {**et["properties"], **et["timeseries"]}
        ok_map &= declared == m["columns"]
        ok_map &= all(
            t in ("double", "int")
            for c, t in m["columns"].items()
            if c in et["timeseries"]
        )
    checks.append(
        ("twin mappings match entity properties and time series are numeric", ok_map)
    )
    checks.append(
        (
            "twin relationship endpoints exist",
            all(
                r["from"] in tw["entity_types"] and r["to"] in tw["entity_types"]
                for r in tw["relationships"]
            ),
        )
    )
    checks.append(
        (
            "Autoscale Billing for Spark is off for the twin workspace",
            tw["workspace"]["autoscale_billing_spark"] is False,
        )
    )
    # Proposal-first.
    ents = set(onto["entity_types"])
    after = set(ents)
    for p in d["proposals"]:
        if p["approved"]:
            after |= set(p["adds_entity_types"])
    checks.append(
        (
            "approved proposal adds its entity, unapproved does not",
            after == ents | {"Audit"},
        )
    )
    # Round trip.
    triples = to_triples(onto)
    e2, r2 = from_triples(triples, target_empty=True)
    checks.append(
        (
            "export then import restores entities and relationships",
            e2 == ents
            and r2 == {(r["from"], r["name"], r["to"]) for r in onto["relationships"]},
        )
    )
    try:
        from_triples(triples, target_empty=False)
        refused = False
    except ValueError:
        refused = True
    checks.append(("import into a non-empty ontology is refused", refused))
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
