#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): eventhouse-operations-security demo.

Simulates, against deterministic synthetic inputs:
  * KQL-equivalent latest-per-key (arg_max) and windowed aggregates in pandas,
    reconciled with pure Python;
  * an update policy (source -> derived table) with transactional and
    non-transactional failure semantics, and the accelerated-shortcut
    prerequisites;
  * continuous ingestion from a blob manifest (each blob once, re-run is a no-op);
  * Azure Monitor style record mapping, entity-diagram relationship integrity;
  * outbound-access allow-list, read-only SQL endpoint rules, CMK / private-link
    config presence;
  * vector search (cosine top-k on 8-dim synthetic vectors).

These are teaching models of documented behaviour, not the Fabric engine.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/local_validation.py [--inputs <dir>]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import tempfile
from itertools import pairwise
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
README = (
    ROOT
    / "docs/tutorials/capability-refresh/intelligence/03-eventhouse-operations-security/README.md"
)
MATRIX = ROOT / "docs/validation/fabric-capability-coverage.yaml"
THRESHOLD_C = 72.0

COVERAGE = {
    "analytics-lakehouse-update-policies-accelerated-shortcuts": "simulated: acceleration prerequisites",
    "intel-eventhouse-kql-database-core": "simulated: arg_max + windowed aggregate",
    "intel-eventhouse-update-policies-accelerated-shortcuts": "simulated: update policy semantics",
    "intel-eventhouse-continuous-ingestion-azure-storage": "simulated: blob manifest",
    "intel-eventhouse-azure-monitor-ingestion": "simulated: record mapping",
    "intel-eventhouse-entity-diagram": "simulated: relationship integrity",
    "intel-eventhouse-security-opp-cmk-private-link": "simulated: allow-list + config presence",
    "intel-eventhouse-endpoint-lakehouse-warehouse": "simulated: read-only endpoint rule",
    "intel-eventhouse-vector-search": "simulated: cosine top-k",
    "intel-eventhouse-openai-plugins": "simulated: callout allow-list only",
}


def update_policy(
    source_batch: list[dict[str, Any]], transform_fails: bool, transactional: bool
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return (source_rows_stored, target_rows). Model of IsTransactional semantics."""
    if transform_fails:
        return ([], []) if transactional else (list(source_batch), [])
    target = [
        {
            "equipment_id": r["equipment_id"],
            "ts": r["ts"],
            "severity": "high" if r["temp_c"] > THRESHOLD_C + 8 else "medium",
        }
        for r in source_batch
        if r["temp_c"] > THRESHOLD_C
    ]
    return list(source_batch), target


def accelerated_ok(cfg: dict[str, Any]) -> bool:
    """Update policy source may be an external delta table only with query acceleration enabled."""
    return cfg["kind"] == "external-delta" and bool(cfg["acceleration_enabled"])


def ingest_blobs(manifest: list[dict[str, Any]], seen: set[str]) -> list[str]:
    """Continuous ingestion model: pick up each new blob name exactly once."""
    new = [b["name"] for b in manifest if b["name"] not in seen]
    seen.update(new)
    return new


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def run(inputs: Path) -> list[str]:
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(
            f"{'PASS' if ok else 'FAIL'}  {name}{(': ' + detail) if detail and not ok else ''}"
        )
        if not ok:
            failures.append(name)

    with (inputs / "readings.csv").open(encoding="utf-8", newline="") as fh:
        rows = [
            {
                **r,
                "temp_c": float(r["temp_c"]),
                "vibration_mm_s": float(r["vibration_mm_s"]),
            }
            for r in csv.DictReader(fh)
        ]
    nts = json.loads((inputs / "maintenance_notes.json").read_text(encoding="utf-8"))
    blobs = json.loads((inputs / "blob_manifest.json").read_text(encoding="utf-8"))
    ent = json.loads((inputs / "entity_model.json").read_text(encoding="utf-8"))
    sec = json.loads((inputs / "security_config.json").read_text(encoding="utf-8"))
    logs = [
        json.loads(x)
        for x in (inputs / "monitor_logs.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]

    # KQL-equivalent: Readings | summarize arg_max(ts, *) by equipment_id ; summarize avg(temp_c) by bin(ts, 1h)
    latest_py: dict[str, dict[str, Any]] = {}
    for r in rows:
        if (
            r["equipment_id"] not in latest_py
            or r["ts"] > latest_py[r["equipment_id"]]["ts"]
        ):
            latest_py[r["equipment_id"]] = r
    try:
        import pandas as pd

        df = pd.DataFrame(rows)
        idx = df.groupby("equipment_id")["ts"].idxmax()
        latest_pd = df.loc[idx].set_index("equipment_id")["ts"].to_dict()
        check(
            "arg_max latest-per-equipment: pandas equals pure Python",
            latest_pd == {k: v["ts"] for k, v in latest_py.items()},
        )
        df["hour"] = df["ts"].str.slice(0, 13)
        hourly = df.groupby("hour")["temp_c"].mean()
        check(
            "hourly avg(temp_c) bins: 4 hourly bins for 240 minutes", len(hourly) == 4
        )
    except ImportError:
        print("SKIP  pandas not installed")
    check("6 equipment have a latest row", len(latest_py) == 6)

    src, tgt = update_policy(rows, transform_fails=False, transactional=True)
    expect = sum(1 for r in rows if r["temp_c"] > THRESHOLD_C)
    check(
        "update policy: target rows == filtered source rows",
        len(tgt) == expect and len(src) == len(rows) and expect > 0,
    )
    s2, t2 = update_policy(rows, transform_fails=True, transactional=True)
    check(
        "update policy transactional + failing transform: source batch not stored",
        s2 == [] and t2 == [],
    )
    s3, t3 = update_policy(rows, transform_fails=True, transactional=False)
    check(
        "update policy non-transactional + failing transform: source stored, target empty",
        len(s3) == len(rows) and t3 == [],
    )
    check(
        "accelerated shortcut prerequisites accepted for external delta + acceleration",
        accelerated_ok(sec["shortcut_table"]),
    )
    check(
        "accelerated shortcut prerequisites rejected without acceleration",
        not accelerated_ok({**sec["shortcut_table"], "acceleration_enabled": False}),
    )

    seen: set[str] = set()
    first = ingest_blobs(blobs["batch1"], seen)
    again = ingest_blobs(blobs["batch1"], seen)
    second = ingest_blobs(blobs["batch1"] + blobs["batch2"], seen)
    check(
        "continuous ingestion: batch1 ingested once, re-scan is a no-op",
        len(first) == 5 and again == [],
    )
    check(
        "continuous ingestion: new blobs picked up, nothing duplicated",
        len(second) == 3 and len(seen) == 8,
    )

    mapped = [
        {k: r[k] for k in ("TimeGenerated", "Category", "Level", "Message")}
        for r in logs
    ]
    check(
        "monitor mapping keeps 4 columns and drops the extra one",
        all(len(m) == 4 for m in mapped) and len(mapped) == len(logs),
    )

    bad_rel = [
        rel
        for rel in ent["relationships"]
        if rel[1] not in ent["tables"][rel[0]] or rel[3] not in ent["tables"][rel[2]]
    ]
    check("entity diagram: every relationship column exists", not bad_rel, str(bad_rel))
    mermaid = "erDiagram\n" + "\n".join(
        f"  {a} }}o--|| {c} : {b}" for a, b, c, _ in ent["relationships"]
    )
    check(
        "entity diagram text is deterministic and has 3 edges",
        mermaid.count("}o--||") == 3,
    )

    verdicts = {
        e["id"]: ("allow" if e["host"] in sec["outbound_allowlist"] else "block")
        for e in sec["egress_attempts"]
    }
    check(
        "outbound access: allow-list verdicts match expectations",
        all(verdicts[e["id"]] == e["expect"] for e in sec["egress_attempts"]),
    )
    ro = {
        o["id"]: ("allow" if o["op"] == "select" else "deny")
        for o in sec["sql_endpoint_ops"]
    }
    check(
        "read-only endpoint: selects allowed, writes denied",
        all(ro[o["id"]] == o["expect"] for o in sec["sql_endpoint_ops"]),
    )
    check(
        "CMK and workspace private link config present with placeholders only",
        sec["cmk"]["enabled"]
        and sec["cmk"]["key_uri"].startswith("<")
        and sec["workspace_private_link"]["public_access"] == "disabled",
    )

    q = nts["query_embedding"]
    ranked = sorted(nts["items"], key=lambda n: cosine(q, n["embedding"]), reverse=True)
    check(
        "vector search: top-1 is the note the query was derived from",
        ranked[0]["note_id"] == nts["expected_top1"],
        ranked[0]["note_id"],
    )
    check(
        "vector search: scores sorted descending",
        all(
            cosine(q, a["embedding"]) >= cosine(q, b["embedding"])
            for a, b in pairwise(ranked)
        ),
    )
    check(
        "openai plugin callout: only allow-listed endpoint is callable",
        "<approved-openai-endpoint>" in sec["outbound_allowlist"]
        and verdicts["E2"] == "block",
    )

    if MATRIX.is_file():
        import yaml

        data = yaml.safe_load(MATRIX.read_text(encoding="utf-8"))
        ids = {
            r["id"]
            for r in data["capabilities"]
            if r.get("demo_group") == "eventhouse-operations-security"
        }
        check(
            "coverage map equals the matrix row ids for the group",
            set(COVERAGE) == ids,
            str(set(COVERAGE) ^ ids),
        )
    else:
        print("SKIP  coverage matrix not found")
    check("coverage map has all 10 row ids", len(COVERAGE) == 10, str(len(COVERAGE)))
    if README.is_file():
        text = README.read_text(encoding="utf-8")
        missing = [rid for rid in COVERAGE if rid not in text]
        check("README mentions every row id", not missing, ", ".join(missing))
    else:
        print("SKIP  README check (page not found)")
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--inputs",
        type=Path,
        default=None,
        help="read pre-generated inputs instead of generating",
    )
    args = parser.parse_args(argv)
    print("LOCAL SIMULATION - nothing here ran in Fabric")
    if args.inputs is not None:
        failures = run(args.inputs)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            gen.generate(Path(tmp))
            failures = run(Path(tmp))
    print(f"{'FAILED' if failures else 'OK'}: {len(failures)} failing check(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
