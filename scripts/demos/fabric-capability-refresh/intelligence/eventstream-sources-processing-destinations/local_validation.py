#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): eventstream-sources-processing-destinations demo.

Simulates, against deterministic synthetic telemetry:
  * event payload validation against a JSON-schema subset (stdlib validator);
  * no-code operators (filter, manage fields, tumbling-window group-by) computed
    twice (pure Python and pandas) and reconciled;
  * the SQL operator modelled with stdlib sqlite3;
  * reference-data enrichment, multi-schema inference, DeltaFlow-style CDC
    flattening, large-message flagging and destination routing counts;
  * an Activator-style threshold rule evaluated on the stream;
  * connector availability labels cross-checked against the coverage matrix.

These are teaching models of documented behaviour, not the Fabric engine.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/local_validation.py [--inputs <dir>]
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
README = (
    ROOT
    / "docs/tutorials/capability-refresh/intelligence/01-eventstream-sources-processing-destinations/README.md"
)
MATRIX = ROOT / "docs/validation/fabric-capability-coverage.yaml"
LARGE_BYTES = (
    1_000_000  # illustrative threshold for the demo, NOT the documented service limit
)
THRESHOLD_C = 70.0

COVERAGE = {
    "intel-eventstream-sources-azure-messaging": "simulated: source tag counted",
    "intel-eventstream-sources-kafka-cloud-streams": "simulated: source tag counted",
    "intel-eventstream-source-mqtt": "simulated: source tag counted",
    "intel-eventstream-source-custom-endpoint": "simulated: source tag counted",
    "intel-eventstream-source-database-cdc": "simulated: CDC flattening",
    "intel-eventstream-source-oracle-cdc": "portal-only",
    "intel-eventstream-source-fabric-capacity-events": "portal-only",
    "intel-eventstream-source-workspace-identity-eventhubs": "portal-only",
    "intel-eventstream-source-http-pagination": "portal-only",
    "intel-eventstream-custom-connector": "portal-only",
    "intel-eventstream-processing-no-code-operators": "simulated: filter, manage fields, window",
    "intel-eventstream-processing-sql-operator": "simulated: sqlite3",
    "intel-eventstream-processing-reference-data": "simulated: enrichment join",
    "intel-eventstream-processing-multi-schema-inference": "simulated: schema detection",
    "intel-eventstream-processing-deltaflow": "simulated: CDC flattening",
    "intel-eventstream-processing-large-messages": "simulated: size flag",
    "intel-eventstream-destinations-core": "simulated: routing counts",
    "intel-eventstream-destination-spark-notebook": "portal-only",
    "intel-eventstream-activator-rules-in-eventstream": "simulated: threshold rule",
    "intel-eventstream-private-network-connectors": "portal-only",
    "intel-eventstream-workspace-private-link-monitoring": "portal-only",
    "intel-rth-hub-streams-and-fabric-events": "portal-only",
    "intel-eventstream-source-azure-data-explorer": "portal-only",
    "intel-eventstream-source-cribl": "portal-only",
    "intel-eventstream-source-solace": "portal-only",
    "intel-eventstream-source-sap-datasphere": "portal-only",
    "intel-eventstream-source-azure-iot-operations": "portal-only",
    "intel-eventstream-source-sample-and-weather": "portal-only",
    "intel-eventstream-source-capacity-operation-events": "portal-only",
}


def validate(instance: Any, schema: dict[str, Any]) -> list[str]:
    """Tiny JSON-schema subset: type, required, enum, minimum, maximum, properties."""
    kinds = {"object": dict, "string": str, "integer": int, "number": (int, float)}
    errs: list[str] = []
    want = schema.get("type")
    if want and (not isinstance(instance, kinds[want]) or isinstance(instance, bool)):
        return [f"expected {want}"]
    if isinstance(instance, dict):
        errs += [
            f"missing {k}" for k in schema.get("required", []) if k not in instance
        ]
        for key, sub in schema.get("properties", {}).items():
            if key in instance:
                errs += [f"{key}: {e}" for e in validate(instance[key], sub)]
    if "enum" in schema and instance not in schema["enum"]:
        errs.append("not in enum")
    if isinstance(instance, (int, float)):
        if "minimum" in schema and instance < schema["minimum"]:
            errs.append("below minimum")
        if "maximum" in schema and instance > schema["maximum"]:
            errs.append("above maximum")
    return errs


def minute_key(ts: str) -> str:
    return ts[:16]  # YYYY-MM-DDTHH:MM


def window_avg(events: list[dict[str, Any]]) -> dict[tuple[str, str], float]:
    acc: dict[tuple[str, str], list[float]] = defaultdict(list)
    for e in events:
        acc[(e["equipment_id"], minute_key(e["ts"]))].append(e["temp_c"])
    return {k: round(sum(v) / len(v), 4) for k, v in acc.items()}


def flatten_cdc(ops: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Apply c/u/d in sequence order -> analytics-ready current-state table."""
    state: dict[str, dict[str, Any]] = {}
    for op in sorted(ops, key=lambda o: o["seq"]):
        if op["op"] == "c":
            state[op["wo_id"]] = {k: v for k, v in op.items() if k not in ("seq", "op")}
        elif op["op"] == "u":
            state[op["wo_id"]].update(
                {k: v for k, v in op.items() if k not in ("seq", "op", "wo_id")}
            )
        elif op["op"] == "d":
            state.pop(op["wo_id"], None)
    return state


def run(inputs: Path) -> list[str]:
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(
            f"{'PASS' if ok else 'FAIL'}  {name}{(': ' + detail) if detail and not ok else ''}"
        )
        if not ok:
            failures.append(name)

    events = [
        json.loads(x)
        for x in (inputs / "telemetry.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    schema = json.loads((inputs / "telemetry_schema.json").read_text(encoding="utf-8"))
    cdc_ops = [
        json.loads(x)
        for x in (inputs / "cdc_changes.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    with (inputs / "reference_equipment.csv").open(encoding="utf-8", newline="") as fh:
        ref = {r["equipment_id"]: r for r in csv.DictReader(fh)}
    conns = json.loads((inputs / "connectors.json").read_text(encoding="utf-8"))

    bad = [e["event_id"] for e in events if validate(e, schema)]
    check("every event validates against the JSON schema", not bad, str(bad[:3]))
    check(
        "a corrupted event is rejected by the validator",
        bool(validate({**events[0], "temp_c": 9999}, schema)),
    )
    check("event ids are unique", len({e["event_id"] for e in events}) == len(events))

    per_source: dict[str, int] = defaultdict(int)
    for e in events:
        per_source[e["source"]] += 1
    check(
        "all 4 source styles present and counts reconcile",
        len(per_source) == 4 and sum(per_source.values()) == len(events),
    )

    hot = [e for e in events if e["temp_c"] > THRESHOLD_C]  # filter operator
    check("filter operator: hot events found", len(hot) > 0)
    managed = [
        {"equipment": e["equipment_id"], "temp_f": round(e["temp_c"] * 9 / 5 + 32, 2)}
        for e in events
    ]
    check(
        "manage fields: rename + derive keeps row count",
        len(managed) == len(events) and "temp_f" in managed[0],
    )

    py_win = window_avg(events)
    try:
        import pandas as pd

        frame = pd.DataFrame(events)
        frame["minute"] = frame["ts"].str.slice(0, 16)
        pd_win = (
            frame.groupby(["equipment_id", "minute"])["temp_c"]
            .mean()
            .round(4)
            .to_dict()
        )
        check("tumbling 1-minute window: pure Python equals pandas", py_win == pd_win)
    except ImportError:
        print("SKIP  pandas not installed; window reconciliation uses pure Python only")

    con = sqlite3.connect(":memory:")
    con.execute("create table ev (equipment_id text, ts text, temp_c real)")
    con.executemany(
        "insert into ev values (?,?,?)",
        [(e["equipment_id"], e["ts"], e["temp_c"]) for e in events],
    )
    sql_hot = dict(
        con.execute(
            "select equipment_id, count(*) from ev where temp_c > ? group by equipment_id",
            (THRESHOLD_C,),
        ).fetchall()
    )
    py_hot: dict[str, int] = defaultdict(int)
    for e in hot:
        py_hot[e["equipment_id"]] += 1
    check("SQL operator model equals the filter+count result", sql_hot == dict(py_hot))
    con.close()

    unmatched = {e["equipment_id"] for e in events if e["equipment_id"] not in ref}
    enriched = [
        {**e, **ref[e["equipment_id"]]} for e in events if e["equipment_id"] in ref
    ]
    check(
        "reference join: unknown equipment flagged exactly (EQ-099)",
        unmatched == {"EQ-099"},
        str(unmatched),
    )
    check(
        "reference join: enriched rows carry line and criticality",
        all("line" in r and "criticality" in r for r in enriched),
    )

    v2 = [e for e in events if "vibration_mm_s" in e]
    v1 = [e for e in events if "vibration_mm_s" not in e]
    check(
        "multi-schema inference: two shapes (v1 without, v2 with vibration)",
        bool(v1) and bool(v2) and len(v1) + len(v2) == len(events),
    )

    state = flatten_cdc(cdc_ops)
    check(
        "DeltaFlow-style flatten: delete removes WO-008, WO-002 closed",
        "WO-008" not in state
        and state["WO-002"]["status"] == "closed"
        and len(state) == 7,
    )

    large = [e["event_id"] for e in events if e["payload_bytes"] >= LARGE_BYTES]
    check(
        "large-message flag finds the oversize events", len(large) >= 1, str(len(large))
    )

    routes = {
        "eventhouse": len(events),
        "lakehouse": len(events) - len(large),
        "derived": len(hot),
    }
    check(
        "destination routing: eventhouse receives all, lakehouse excludes large",
        routes["eventhouse"] == len(events)
        and routes["lakehouse"] + len(large) == len(events),
    )

    alerts = []
    last_hot: dict[str, bool] = {}
    for e in events:  # Activator-style BECOMES-above rule: alert on transition only
        now_hot = e["temp_c"] > THRESHOLD_C
        if now_hot and not last_hot.get(e["equipment_id"], False):
            alerts.append(e["event_id"])
        last_hot[e["equipment_id"]] = now_hot
    check(
        "Activator-style rule alerts on transitions, fewer than raw hot events",
        0 < len(alerts) <= len(hot),
    )

    matrix_avail: dict[str, str] = {}
    if MATRIX.is_file():
        import yaml

        data = yaml.safe_load(MATRIX.read_text(encoding="utf-8"))
        matrix_avail = {
            r["id"]: r["availability"]
            for r in data["capabilities"]
            if r.get("demo_group") == "eventstream-sources-processing-destinations"
        }
        mism = [
            c["row_id"]
            for c in conns
            if matrix_avail.get(c["row_id"]) != c["availability"]
        ]
        check(
            "connector availability labels match the coverage matrix",
            not mism,
            str(mism),
        )
        check(
            "coverage map equals the matrix row ids for the group",
            set(COVERAGE) == set(matrix_avail),
            str(set(COVERAGE) ^ set(matrix_avail)),
        )
    else:
        print("SKIP  coverage matrix not found")
    check("coverage map has all 29 row ids", len(COVERAGE) == 29, str(len(COVERAGE)))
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
