#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): migration-assessment demo.

Asserts, against deterministic synthetic inputs, that:
  * assessment is read-only and ordered BEFORE any change step;
  * a stand-in classifier encodes the documented upgrade restrictions
    (SHIR / managed VNet IR / SSIS IR / tumbling-window and custom event
    triggers / long-tail connectors are not upgraded; schedule and
    storage-event triggers upgrade disabled);
  * the Gen1 in-place upgrade model keeps ids, names, schedules, connections;
  * every row id of this group has a coverage mode and a README section.

The classifier is a teaching stand-in. The authoritative result is the
Fabric assessment output, which this script never calls.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/local_validation.py [--inputs <dir>]
"""

from __future__ import annotations

import argparse
import csv
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
README = (
    ROOT
    / "docs/tutorials/capability-refresh/data-movement/05-migration-assessment/README.md"
)

COVERAGE = {
    "dm-dataflow-mdf-transforms": "simulated: mdf transform eligibility",
    "dm-dataflow-mdf-upgrade": "simulated: classifier + assess-first ordering",
    "dm-dataflow-gen1-upgrade-wizard": "simulated: in-place upgrade preserves metadata",
    "dm-adf-migration-assessment": "simulated: classifier + assess-first ordering",
    "dm-synapse-ai-migration-skills": "portal-only: assessment step ordering simulated",
    "dm-warehouse-migration-assistant-teradata": "simulated: object triage",
    "dm-adf-factory-item-view-in-fabric": "simulated: trigger/runtime exclusions",
}
STAND_IN_SUPPORTED_TRANSFORMS = {
    "select",
    "filter",
    "join",
    "aggregate",
    "derive",
    "window",
}
EXPECTED = {  # golden values for seed 4120
    "adf": {"ready": 4, "ready_followup": 12, "needs_redesign": 24},
    "teradata": {"auto_candidate": 18, "manual_review": 12},
}

PLAN = [  # (phase, mutates)
    ("inventory", False),
    ("assess", False),
    ("review-findings", False),
    ("pilot-upgrade-one-asset", True),
    ("validate-pilot", False),
]


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def classify_adf(row: dict[str, str]) -> str:
    """Stand-in classification of one ADF asset."""
    if (
        row["uses_shir"] == "1"
        or row["uses_managed_vnet_ir"] == "1"
        or row["uses_ssis_ir"] == "1"
    ):
        return "needs_redesign"
    if (
        row["trigger_type"] in {"tumbling_window", "custom_event"}
        or row["connector"] == "longtail"
    ):
        return "needs_redesign"
    transforms = {t for t in row["mdf_transforms"].split(";") if t}
    if transforms - STAND_IN_SUPPORTED_TRANSFORMS:
        return "needs_redesign"
    if row["trigger_type"] in {"schedule", "storage_event"}:
        return (
            "ready_followup"  # triggers arrive disabled and must be re-enabled by hand
        )
    return "ready"


def classify_teradata(row: dict[str, str]) -> str:
    if row["object_type"] in {"table", "view"} and row["teradata_specific"] == "0":
        return "auto_candidate"
    return "manual_review"


def upgrade_gen1_in_place(row: dict[str, str]) -> dict[str, str]:
    """Model of the in-place upgrade: id, name, schedule and connections retained."""
    return dict(row, generation="2")


def run(inputs: Path) -> list[str]:
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(
            f"{'PASS' if ok else 'FAIL'}  {name}{(': ' + detail) if detail and not ok else ''}"
        )
        if not ok:
            failures.append(name)

    adf = read(inputs / "adf_inventory.csv")
    gen1 = read(inputs / "gen1_dataflows.csv")
    td = read(inputs / "teradata_objects.csv")
    check(
        "row counts 40/12/30",
        (len(adf), len(gen1), len(td)) == (40, 12, 30),
        f"{len(adf)}/{len(gen1)}/{len(td)}",
    )

    phases = [p for p, _ in PLAN]
    first_change = next(i for i, (_, mut) in enumerate(PLAN) if mut)
    check("assess precedes first mutating phase", phases.index("assess") < first_change)
    check(
        "inventory and assess are read-only",
        not any(m for p, m in PLAN if p in {"inventory", "assess"}),
    )

    adf_counts = Counter(classify_adf(r) for r in adf)
    check(
        "ADF classification matches golden",
        dict(adf_counts) == EXPECTED["adf"],
        str(dict(adf_counts)),
    )
    td_counts = Counter(classify_teradata(r) for r in td)
    check(
        "Teradata triage matches golden",
        dict(td_counts) == EXPECTED["teradata"],
        str(dict(td_counts)),
    )

    mdf = [r for r in adf if r["kind"] == "mapping_dataflow"]
    check("mapping data flows present (8)", len(mdf) == 8, str(len(mdf)))
    unsupported = [
        r
        for r in mdf
        if set(r["mdf_transforms"].split(";")) - STAND_IN_SUPPORTED_TRANSFORMS
    ]
    check(
        "some MDF assets flagged for redesign (unsupported transform)",
        len(unsupported) > 0,
    )
    check(
        "trigger/runtime exclusions all classified needs_redesign",
        all(
            classify_adf(r) == "needs_redesign"
            for r in adf
            if r["trigger_type"] in {"tumbling_window", "custom_event"}
            or r["uses_shir"] == "1"
        ),
    )

    upgraded = [upgrade_gen1_in_place(r) for r in gen1]
    keep = ("dataflow_id", "name", "schedule_cron", "connection_count")
    check(
        "Gen1 upgrade retains id/name/schedule/connections",
        all(
            all(u[k] == o[k] for k in keep) for u, o in zip(upgraded, gen1, strict=True)
        ),
    )

    check("coverage map has all 7 row ids", len(COVERAGE) == 7)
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
