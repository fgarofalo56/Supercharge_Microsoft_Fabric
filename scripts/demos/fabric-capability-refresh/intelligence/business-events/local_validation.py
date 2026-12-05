#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): business-events demo.

Business-event PUBLISHING and CONSUMPTION are simulated and asserted
INDEPENDENTLY, then reconciled:

  * publish side: a batch is validated against the event schema set; valid events
    are appended to a simulated bus, invalid ones are rejected and counted;
  * consume side: consumers read a PRE-SEEDED bus fixture with no publisher run;
    region and schema-set rules decide who may consume;
  * reconcile: publish -> bus -> consume counts per consumer;
  * the documented notebook call shape is built (never executed) and checked.

These are teaching models of documented behaviour, not the Fabric engine.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/business-events/local_validation.py [--inputs <dir>]
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
GROUP_DOCS = ROOT / "docs/tutorials/capability-refresh/intelligence/02-business-events"
README = GROUP_DOCS / "README.md"
MATRIX = ROOT / "docs/validation/fabric-capability-coverage.yaml"
# Built from parts so this file never contains the non-existent API name verbatim.
BANNED_API = "mssparkutils." + "notification." + "publishBusinessEvent"
RETENTION_DAYS = 30  # illustrative value for the simulation, NOT a documented default

COVERAGE = {
    "intel-eventstream-schema-registry": "simulated: schema set validation",
    "intel-business-events-publish-eventstream": "simulated: publish side",
    "intel-business-events-consume-eventstream": "simulated: consume side",
    "intel-business-events-core-and-eventhouse-retention": "simulated: retention window",
    "intel-business-events-publish-notebook-udf": "simulated: documented call shape",
    "intel-business-events-publish-activator": "simulated: preview publisher kept separate",
}


def validate(instance: Any, schema: dict[str, Any]) -> list[str]:
    """Tiny JSON-schema subset: type, required, enum, minimum, properties."""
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
    if (
        isinstance(instance, (int, float))
        and "minimum" in schema
        and instance < schema["minimum"]
    ):
        errs.append("below minimum")
    return errs


def publish(
    batch: list[dict[str, Any]], schema_set: dict[str, Any]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Publish side only: returns (bus, rejected). Needs no consumer."""
    bus: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for ev in batch:
        spec = schema_set["eventTypes"].get(ev["eventTypeName"])
        if (
            spec is None
            or ev["dataVersion"] != spec["version"]
            or validate(ev["eventData"], spec["schema"])
        ):
            rejected.append(ev)
        else:
            bus.append(ev)
    return bus, rejected


def can_consume(consumer: dict[str, Any], schema_set: dict[str, Any]) -> bool:
    """Consumer must be in the same region as the Event Schema Set."""
    return (
        consumer["region"] == schema_set["region"]
        and consumer["schemaSet"] == schema_set["name"]
    )


def consume(
    bus: list[dict[str, Any]], consumer: dict[str, Any], schema_set: dict[str, Any]
) -> list[dict[str, Any]]:
    """Consume side only: needs a bus, never a publisher."""
    if not can_consume(consumer, schema_set):
        return []
    return [e for e in bus if e["eventTypeName"] in consumer["eventTypes"]]


def notebook_publish_call(
    schema_set: dict[str, Any],
    event_type: str,
    data: dict[str, Any],
    version: str = "v1",
) -> str:
    """Return the DOCUMENTED call text (notebookutils.businessEvents.publish); never executed here."""
    return (
        "notebookutils.businessEvents.publish("
        f"eventSchemaSetWorkspace='<workspace-name>', eventSchemaSet='{schema_set['name']}', "
        f"eventTypeName='{event_type}', eventData={json.dumps(data, sort_keys=True)}, dataVersion='{version}')"
    )


def run(inputs: Path) -> list[str]:
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(
            f"{'PASS' if ok else 'FAIL'}  {name}{(': ' + detail) if detail and not ok else ''}"
        )
        if not ok:
            failures.append(name)

    sset = json.loads((inputs / "event_schema_set.json").read_text(encoding="utf-8"))
    batch = [
        json.loads(x)
        for x in (inputs / "publish_batch.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    fixture = [
        json.loads(x)
        for x in (inputs / "bus_fixture.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    consumers = json.loads((inputs / "consumers.json").read_text(encoding="utf-8"))
    by_name = {c["name"]: c for c in consumers}

    print("-- PUBLISH side (no consumer involved)")
    bus, rejected = publish(batch, sset)
    check(
        "publish: 3 schema violations + 1 unknown type rejected",
        len(rejected) == 4,
        str(len(rejected)),
    )
    check(
        "publish: accepted + rejected == batch size",
        len(bus) + len(rejected) == len(batch),
    )
    per_pub = Counter(e["publisher"] for e in bus)
    check(
        "publish: all four publisher kinds represented",
        set(per_pub) == set(gen.PUBLISHERS),
        str(dict(per_pub)),
    )
    check(
        "publish: unknown event type is never put on the bus",
        all(e["eventTypeName"] in sset["eventTypes"] for e in bus),
    )

    print("-- CONSUME side (pre-seeded fixture, no publisher run)")
    es = consume(fixture, by_name["eventstream-consumer"], sset)
    act = consume(fixture, by_name["activator-consumer"], sset)
    wrong = consume(fixture, by_name["wrong-region-consumer"], sset)
    check(
        "consume: eventstream consumer gets every fixture event",
        len(es) == len(fixture),
    )
    check(
        "consume: activator consumer gets only MaintenanceThresholdBreached",
        0 < len(act) < len(fixture)
        and {e["eventTypeName"] for e in act} == {"MaintenanceThresholdBreached"},
    )
    check("consume: consumer in another region gets nothing", wrong == [])
    check(
        "consume: events from the fixture all validate", not publish(fixture, sset)[1]
    )

    print("-- RECONCILE publish -> bus -> consume")
    es2 = consume(bus, by_name["eventstream-consumer"], sset)
    act2 = consume(bus, by_name["activator-consumer"], sset)
    breached = sum(
        1 for e in bus if e["eventTypeName"] == "MaintenanceThresholdBreached"
    )
    check("reconcile: eventstream consumer == published", len(es2) == len(bus))
    check(
        "reconcile: activator consumer == published MaintenanceThresholdBreached",
        len(act2) == breached,
    )

    print("-- retention, call shape, preview publisher")
    cutoff = max(e["time"] for e in bus)
    day = int(cutoff[8:10])
    kept = [e for e in bus if day - int(e["time"][8:10]) < RETENTION_DAYS]
    check("retention window keeps all events of a one-day demo", len(kept) == len(bus))
    call = notebook_publish_call(
        sset,
        "WorkOrderClosed",
        {"workOrderId": "WO-9999", "equipmentId": "EQ-001", "durationMin": 30},
    )
    check(
        "notebook call uses documented API and parameter order",
        call.startswith("notebookutils.businessEvents.publish(eventSchemaSetWorkspace=")
        and call.index("eventSchemaSet=")
        < call.index("eventTypeName=")
        < call.index("eventData=")
        < call.index("dataVersion='v1'"),
    )
    texts = [
        p.read_text(encoding="utf-8")
        for p in list(GROUP_DOCS.glob("*.md"))
        + list(Path(__file__).parent.glob("*.py"))
        if p.is_file()
    ]
    check(
        "the non-existent notification publish API appears nowhere in this group",
        all(BANNED_API not in t for t in texts),
    )
    activator_events = [e for e in bus if e["publisher"] == "activator"]
    check(
        "activator (preview) publisher is counted separately from GA publishers",
        0 < len(activator_events) < len(bus),
    )

    if MATRIX.is_file():
        import yaml

        data = yaml.safe_load(MATRIX.read_text(encoding="utf-8"))
        ids = {
            r["id"]
            for r in data["capabilities"]
            if r.get("demo_group") == "business-events"
        }
        check(
            "coverage map equals the matrix row ids for the group",
            set(COVERAGE) == ids,
            str(set(COVERAGE) ^ ids),
        )
    else:
        print("SKIP  coverage matrix not found")
    check("coverage map has all 6 row ids", len(COVERAGE) == 6, str(len(COVERAGE)))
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
