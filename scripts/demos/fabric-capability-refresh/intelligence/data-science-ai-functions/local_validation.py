#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): data-science-ai-functions demo (Data science lifecycle, AI functions and semantic link).

Simulates, against deterministic synthetic inputs and a deterministic STUB (no model call):
  * AI function output schema and bounded metrics (classify, extract, similarity, embed);
  * MLflow best-run selection, PREDICT schema, AutoML leaderboard, endpoint policy and CU-second budget;
  * semantic-link relationship integrity and measure arithmetic, anomaly count, retrieval top-1;
  * Data Wrangler recorded steps and separate meter lines.

These are teaching models of documented behaviour on synthetic data, not the
Fabric service. No model, network or cloud call is made. A pass here is not
evidence that any capability works in a tenant. It also asserts that the
walkthrough README mentions every row id of this group and carries the
matrix availability label for it.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/local_validation.py [--inputs <dir>]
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
import hashlib
import math
import re

import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
README = (
    ROOT
    / "docs/tutorials/capability-refresh/intelligence/07-data-science-ai-functions/README.md"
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
    "intel-ds-mlflow-experiments": "simulated: best run by RMSE",
    "intel-ds-ml-model-registry-batch-scoring": "simulated: PREDICT schema and row count",
    "intel-ds-automl-low-code": "simulated: leaderboard and time budget",
    "intel-ds-ml-model-endpoints": "simulated: flavors, 5 versions, CU-second budget",
    "intel-ds-ml-endpoint-dataflow-gen2": "simulated: caller role rule",
    "intel-ds-ai-functions-notebooks": "simulated: output schema and bounded metrics",
    "intel-ds-ai-functions-multimodal": "simulated: file manifest and call budget",
    "intel-ds-semantic-link": "simulated: relationships and measure",
    "intel-ds-synapseml": "simulated: anomaly count range",
    "intel-ds-rag-vector-patterns": "simulated: retrieval top-1",
    "intel-ds-data-wrangler": "simulated: recorded steps",
    "intel-ds-foundry-tools-prebuilt-ai": "simulated: separate meter lines",
}

Check = tuple[str, bool]


def load_inputs(inputs: Path) -> dict[str, Any]:
    """Read every JSON file in ``inputs`` keyed by file stem."""
    data: dict[str, Any] = {}
    for path in sorted(inputs.glob("*.json")):
        data[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    return data


LABELS_ALLOWED = {"hardware", "software", "cosmetic"}
HW = {"bill jam", "coin hopper empty", "door open", "noise"}
SW = {"screen flicker", "network drop"}
DIM = 8
PII_RE = re.compile(r"@|\b\d{3}-\d{2}-\d{4}\b|\b\d{16}\b")
CALL_BUDGET_ROWS = 20


def stub_classify(text: str) -> str:
    """Deterministic stand-in for ai.classify(hardware, software, cosmetic)."""
    for phrase in sorted(HW):
        if phrase in text:
            return "hardware"
    for phrase in sorted(SW):
        if phrase in text:
            return "software"
    return "cosmetic"


def stub_extract(row: dict[str, Any]) -> dict[str, str]:
    return {"machine_id": row["machine_id"], "zone": row["zone"]}


def bow(text: str) -> dict[str, int]:
    out: dict[str, int] = {}
    for w in re.findall(r"[a-z]+", text.lower()):
        out[w] = out.get(w, 0) + 1
    return out


def cosine(a: dict[str, int], b: dict[str, int]) -> float:
    dot = sum(v * b.get(k, 0) for k, v in a.items())
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def stub_embed(text: str) -> list[float]:
    h = hashlib.sha256(text.encode()).digest()
    vec = [(b - 127.5) for b in h[:DIM]]
    norm = math.sqrt(sum(v * v for v in vec))
    return [v / norm for v in vec]


def apply_steps(
    rows: list[dict[str, Any]], steps: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    for s in steps:
        if s["op"] == "drop_null":
            rows = [r for r in rows if r.get(s["column"]) is not None]
        elif s["op"] == "rename":
            rows = [
                {(s["to"] if k == s["from"] else k): v for k, v in r.items()}
                for r in rows
            ]
    return rows


def run_checks(d: dict[str, Any]) -> list[Check]:
    checks: list[Check] = []
    # AI functions against the stub: schema and bounded metrics only.
    comments = d["comments"]
    labels = [stub_classify(c["text"]) for c in comments]
    checks.append(
        ("classify labels are all in the allowed set", set(labels) <= LABELS_ALLOWED)
    )
    agree = sum(
        1
        for lab, c in zip(labels, comments, strict=True)
        if lab
        == (
            "hardware"
            if c["issue"] in HW
            else "software"
            if c["issue"] in SW
            else "cosmetic"
        )
    )
    checks.append(
        (
            f"classify agreement {agree}/{len(comments)} >= 0.9",
            agree / len(comments) >= 0.9,
        )
    )
    checks.append(
        (
            "extract returns the expected keys",
            all(set(stub_extract(c)) == {"machine_id", "zone"} for c in comments),
        )
    )
    sims = [cosine(bow(comments[0]["text"]), bow(c["text"])) for c in comments]
    checks.append(
        (
            "similarity stays within 0..1 and self-similarity is 1",
            all(0.0 <= s <= 1.0 + 1e-9 for s in sims) and abs(sims[0] - 1.0) < 1e-9,
        )
    )
    emb = [stub_embed(c["text"]) for c in comments]
    checks.append(
        (
            "embeddings have fixed dimension and unit length",
            all(len(e) == DIM and abs(sum(x * x for x in e) - 1.0) < 1e-9 for e in emb),
        )
    )
    checks.append(("embedding is deterministic", stub_embed("a") == stub_embed("a")))
    checks.append(
        (
            "synthetic comments contain no email, SSN or card-like text",
            not any(PII_RE.search(c["text"]) for c in comments),
        )
    )
    checks.append(
        (
            f"row budget: {len(comments)} rows <= {CALL_BUDGET_ROWS}",
            len(comments) <= CALL_BUDGET_ROWS,
        )
    )
    # Multimodal manifest.
    f = d["files"]
    ok = [
        m
        for m in f["manifest"]
        if m["type"] in f["allowed_types"] and m["kb"] <= f["max_kb"]
    ]
    checks.append(
        (
            "allowed files accepted, zip rejected",
            len(ok) == len(f["manifest"])
            and f["rejected_example"]["type"] not in f["allowed_types"],
        )
    )
    # MLflow run selection.
    runs = d["runs"]
    best = min(runs, key=lambda r: r["metrics"]["rmse"])
    checks.append(
        (
            "all run metrics positive and finite",
            all(
                r["metrics"]["rmse"] > 0 and math.isfinite(r["metrics"]["rmse"])
                for r in runs
            ),
        )
    )
    checks.append(
        (
            f"best run is {best['run_id']} (lowest RMSE)",
            best["run_id"]
            == sorted(runs, key=lambda r: (r["metrics"]["rmse"], r["run_id"]))[0][
                "run_id"
            ],
        )
    )
    # Registry and PREDICT.
    reg = d["registry"]
    checks.append(
        (
            "PREDICT input columns equal the model signature",
            reg["scoring_input_columns"] == reg["signature_inputs"],
        )
    )
    checks.append(
        (
            "batch scoring keeps the row count",
            reg["scoring_rows_in"] == reg["scoring_rows_out"],
        )
    )
    # AutoML leaderboard.
    trials = reg["automl_trials"]
    board = sorted(trials, key=lambda t: (t["metric"], t["trial"]))
    checks.append(
        (
            "AutoML leaderboard sorted ascending by metric",
            [t["metric"] for t in board] == sorted(t["metric"] for t in trials),
        )
    )
    used = 0
    kept = 0
    for t in trials:
        if used + t["seconds"] > reg["automl_time_budget_seconds"]:
            break
        used += t["seconds"]
        kept += 1
    checks.append(
        (
            "time budget bounds the trial count",
            used <= reg["automl_time_budget_seconds"] and kept <= len(trials),
        )
    )
    # Endpoint policy.
    pol = d["endpoint_policy"]
    accepted = [
        c["name"]
        for c in reg["candidates"]
        if c["flavor"] in pol["allowed_flavors"] and c["has_schema"]
    ]
    checks.append(
        (
            "only supported flavors with a schema are accepted",
            accepted == ["ok_sklearn", "ok_lightgbm"],
        )
    )
    active = sum(1 for v in reg["versions"] if v["active"])
    checks.append(
        (
            f"active versions {active} <= {pol['max_active_versions']}",
            active <= pol["max_active_versions"],
        )
    )
    cost = pol["cu_seconds_per_node_second"] * pol["planned_node_seconds"]
    checks.append(
        (
            f"endpoint CU-seconds {cost} <= budget {pol['cu_seconds_budget']}",
            cost <= pol["cu_seconds_budget"],
        )
    )
    callers = {
        c["name"]: c["service_principal_allowed"]
        and c["role"] in ("Contributor", "Member", "Admin")
        for c in pol["dataflow_callers"]
    }
    checks.append(
        (
            "Dataflow caller needs SP flag and Contributor or higher",
            callers == {"sp_ok": True, "sp_viewer": False, "sp_off": False},
        )
    )
    # Semantic link.
    sm = d["semantic_model"]
    machine_ids = {m["machine_id"] for m in sm["machines"]}
    checks.append(
        (
            "every Coin.machine_id resolves to Machines",
            all(r["machine_id"] in machine_ids for r in sm["coin_rows"]),
        )
    )
    checks.append(
        (
            "measure SUM(Coin[coin_in]) equals independent sum",
            sm["measure"]["definition"] == "SUM(Coin[coin_in])"
            and sum(r["coin_in"] for r in sm["coin_rows"])
            == sum(sum(v[:5]) for v in d["slot_daily"].values()),
        )
    )
    # SynapseML-style anomaly rule.
    flagged = 0
    for vals in d["slot_daily"].values():
        mean = sum(vals) / len(vals)
        sd = math.sqrt(sum((v - mean) ** 2 for v in vals) / len(vals))
        flagged += sum(1 for v in vals if sd and abs(v - mean) / sd > 3)
    checks.append((f"z-score anomaly count {flagged} within 1..5", 1 <= flagged <= 5))
    # Retrieval top-1.
    docs = {x["doc_id"]: bow(x["text"]) for x in d["documents"]}
    top = [
        max(sorted(docs), key=lambda k: cosine(bow(q["q"]), docs[k]))
        for q in d["questions"]
    ]
    checks.append(
        (
            "retrieval top-1 matches the expected document",
            top == [q["expected"] for q in d["questions"]],
        )
    )
    # Wrangler.
    w = d["wrangler"]
    out = apply_steps(w["input"], w["steps"])
    checks.append(
        (
            "recorded steps give the expected schema and row count",
            len(out) == w["expected_rows"]
            and sorted(out[0]) == sorted(w["expected_columns"]),
        )
    )
    # Meters.
    m = d["meters"]
    names = [x["meter"] for x in m["lines"]]
    checks.append(
        (
            "AI Services and AI functions are separate meter lines",
            "ai_services" in names
            and "ai_functions" in names
            and len(set(names)) == len(names),
        )
    )
    checks.append(
        (
            "metered total is within budget",
            sum(x["cu_seconds"] for x in m["lines"]) <= m["budget_cu_seconds"],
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
