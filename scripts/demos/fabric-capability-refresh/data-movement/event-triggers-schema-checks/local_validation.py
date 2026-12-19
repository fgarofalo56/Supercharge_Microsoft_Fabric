"""LOCAL SIMULATION for data-movement group 09 (Event triggers and schema checks). Not executed in Fabric.

Runs every fixture event through three demo engines (pipeline trigger, Activator rule,
schema-aware eventstream, a PREVIEW feature), prints engine, rule, outcome and reason for
each event, and asserts the outcome and the reason of every event. It also asserts that the
walkthrough mentions every matrix row id and every constant the rules use. A pass proves
the demo rules behave as written; it is not evidence that Fabric behaves this way. Exit code
is 0 when every assertion holds, 1 otherwise, 2 for missing inputs.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

HERE = Path(__file__).resolve().parent
DEFAULT_INPUTS = HERE / "sample_inputs" / "generated"
README = (
    HERE.parents[4]
    / "docs"
    / "tutorials"
    / "capability-refresh"
    / "data-movement"
    / "09-event-triggers-schema-checks"
    / "README.md"
)
Ctx = dict[str, Any]
NEEDED = ["events.jsonl", "rules.json"]
ROW_IDS = [
    "dm-pipelines-event-triggers",
    "intel-activator-onelake-item-rules",
    "intel-eventstream-schema-aware-eventstreams",
]
PORTAL_ONLY: list[str] = []
MISSING = "missing required CloudEvents attribute: "
JOB_FAILED = "Microsoft.Fabric.JobEvents.ItemJobFailed"

# case -> (rule, outcome, reason, route). Written out by hand, not read from the engines.
EXPECTED: dict[str, tuple[str, str, str, str]] = {
    "PT-01": (
        "PT-RULE-1",
        "fired",
        "type, container, folder and file type match; FileName=jan.csv FolderName=claims/2026",
        "",
    ),
    "PT-02": ("none", "not fired", "file type .json is not .csv", ""),
    "PT-03": ("none", "not fired", "container archive is not landing", ""),
    "PT-04": (
        "none",
        "not fired",
        "event type Microsoft.Storage.BlobDeleted is not Microsoft.Storage.BlobCreated",
        "",
    ),
    "PT-05": ("none", "malformed", MISSING + "type", ""),
    "AR-01": ("AR-RULE-1", "fired", "event type, region and item match", ""),
    "AR-02": (
        "none",
        "not fired",
        "event type Microsoft.Fabric.JobEvents.ItemJobSucceeded is not " + JOB_FAILED,
        "",
    ),
    "AR-03": (
        "none",
        "not fired",
        "event source region eastus2 is not the rule region westus2; "
        "cross-region event configuration is not supported",
        "",
    ),
    "AR-04": (
        "none",
        "not fired",
        "event is for a different item than the rule item",
        "",
    ),
    "AR-05": ("none", "malformed", MISSING + "id", ""),
    "SE-01": (
        "ClaimSubmitted",
        "accepted",
        "event conforms to ClaimSubmitted",
        "Eventhouse eh-claims",
    ),
    "SE-02": (
        "ClaimAdjusted",
        "accepted",
        "event conforms to ClaimAdjusted",
        "Lakehouse lh-adjustments",
    ),
    "SE-03": (
        "ClaimSubmitted",
        "dropped",
        "field amount is string, schema says number",
        "",
    ),
    "SE-04": (
        "none",
        "dropped",
        "ce-type northwind.claims.ClaimVoided.v1 is not one of the schemas in claims-set",
        "",
    ),
    "SE-05": ("ClaimSubmitted", "dropped", "required field amount is missing", ""),
    "SE-06": (
        "ClaimSubmitted",
        "accepted",
        "event conforms to ClaimSubmitted",
        "Eventhouse eh-claims",
    ),
    "SE-07": (
        "none",
        "untyped pass-through",
        "source has no schema set, so the event stays untyped and flows through",
        "",
    ),
    "SE-08": ("none", "malformed", MISSING + "type", ""),
}
# Constants that the rule module, the fixture and the walkthrough must all carry.
README_CONSTANTS = [
    "Microsoft.Storage.BlobCreated",
    "landing",
    "claims/",
    ".csv",
    JOB_FAILED,
    "westus2",
    "00000000-0000-0000-0000-0000000000a1",
    "claims-set",
    "northwind.claims.ClaimSubmitted.v1",
    "northwind.claims.ClaimAdjusted.v1",
    "Eventhouse eh-claims",
    "Lakehouse lh-adjustments",
]


def load_rules() -> Any:
    """Load the rule module by file path."""
    name = "_event_triggers_event_rules"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, HERE / "event_rules.py")
    if spec is None or spec.loader is None:
        raise ImportError("event_rules")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_script(name: str) -> Any:
    """Load a sibling script by file path."""
    unique = f"_event_triggers_{name}"
    if unique in sys.modules:
        return sys.modules[unique]
    spec = importlib.util.spec_from_file_location(unique, HERE / f"{name}.py")
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = importlib.util.module_from_spec(spec)
    sys.modules[unique] = module
    spec.loader.exec_module(module)
    return module


def load(inputs: Path) -> Ctx:
    rules = load_rules()
    cases = rules.load_cases(inputs / "events.jsonl")
    results = {c["case"]: rules.evaluate(c) for c in cases}
    return {
        "rules": rules,
        "cases": cases,
        "results": results,
        "rules_json": json.loads((inputs / "rules.json").read_text(encoding="utf-8")),
    }


def print_table(ctx: Ctx) -> None:
    """Print one line per event: engine, rule, outcome, reason."""
    rules = ctx["rules"]
    print("engine, rule, outcome and reason for every fixture event")
    print(
        "NOTE: the schema-aware eventstream is a PREVIEW feature; its rows are marked (preview)"
    )
    for case in ctx["cases"]:
        print(rules.format_row(ctx["results"][case["case"]]))


def check_engine(ctx: Ctx, engine: str, prefix: str) -> None:
    """Every event of one engine has the expected rule, outcome, reason and route."""
    cases = [c for c in ctx["cases"] if c["engine"] == engine]
    assert cases, f"no fixture events for {engine}"
    outcomes = set()
    for case in cases:
        key = case["case"]
        assert key.startswith(prefix), f"{key} is filed under the wrong engine"
        assert key in EXPECTED, f"{key} has no expected result"
        result = ctx["results"][key]
        rule, outcome, reason, route = EXPECTED[key]
        assert result.rule == rule, f"{key}: rule {result.rule!r}, expected {rule!r}"
        assert result.outcome == outcome, (
            f"{key}: outcome {result.outcome!r}, expected {outcome!r}"
        )
        assert result.reason == reason, (
            f"{key}: reason {result.reason!r}, expected {reason!r}"
        )
        assert result.route == route, (
            f"{key}: route {result.route!r}, expected {route!r}"
        )
        outcomes.add(outcome)
    stray = {k for k in EXPECTED if k.startswith(prefix)} - {c["case"] for c in cases}
    assert not stray, f"expected cases missing from the fixture: {sorted(stray)}"
    assert "malformed" in outcomes, f"{engine}: no malformed event"


def a_pipeline_trigger(ctx: Ctx) -> None:
    """One match, near misses (file type, container, event type) and a malformed event."""
    check_engine(ctx, ctx["rules"].PIPELINE_ENGINE, "PT-")
    outcomes = [ctx["results"][k].outcome for k in EXPECTED if k.startswith("PT-")]
    assert outcomes.count("fired") == 1 and outcomes.count("not fired") == 3, outcomes
    rule = ctx["rules_json"]["pipeline_trigger"]
    assert rule["container"] == ctx["rules"].PT_CONTAINER == "landing"
    assert rule["folder_prefix"] == "claims/" and rule["file_suffix"] == ".csv"


def a_activator_rule(ctx: Ctx) -> None:
    """A failed job fires once; succeeded, other region and other item do not."""
    check_engine(ctx, ctx["rules"].ACTIVATOR_ENGINE, "AR-")
    outcomes = [ctx["results"][k].outcome for k in EXPECTED if k.startswith("AR-")]
    assert outcomes.count("fired") == 1 and outcomes.count("not fired") == 3, outcomes
    rule = ctx["rules_json"]["activator_rule"]
    assert rule["event_type"] == ctx["rules"].AR_EVENT_TYPE == JOB_FAILED
    assert rule["region"] == ctx["rules"].AR_REGION == "westus2"


def a_schema_aware(ctx: Ctx) -> None:
    """PREVIEW: schema check, routing by schema, untyped source and the drop reasons."""
    check_engine(ctx, ctx["rules"].EVENTSTREAM_ENGINE, "SE-")
    assert "preview" in ctx["rules"].EVENTSTREAM_ENGINE
    accepted = {
        k: ctx["results"][k].route
        for k in EXPECTED
        if ctx["results"][k].outcome == "accepted"
    }
    assert accepted["SE-01"] != accepted["SE-02"], (
        "schemas route to different destinations"
    )
    assert "SE-06" in accepted, "an extra field is accepted (demo assumption)"
    schemas = ctx["rules_json"]["schema_aware_eventstream_preview"]["schemas"]
    assert set(schemas) == set(ctx["rules"].SCHEMAS)
    smoke = load_script("cloud_smoke")
    assert not smoke.MUTATIONS, "the group has no mutating operation"


CHECKS: dict[str, Callable[[Ctx], None]] = {
    "dm-pipelines-event-triggers": a_pipeline_trigger,
    "intel-activator-onelake-item-rules": a_activator_rule,
    "intel-eventstream-schema-aware-eventstreams": a_schema_aware,
}


def readme_problems() -> list[str]:
    """Walkthrough must name every row id, every constant and the preview label."""
    if not README.is_file():
        return [f"README not found: {README}"]
    text = README.read_text(encoding="utf-8")
    problems = []
    absent = [r for r in ROW_IDS if r not in text]
    if absent:
        problems.append(f"README is missing row ids: {', '.join(absent)}")
    gone = [c for c in README_CONSTANTS if c not in text]
    if gone:
        problems.append(f"README is missing rule constants: {', '.join(gone)}")
    if "preview" not in text.lower():
        problems.append("README never says preview")
    return problems


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 09).")
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    missing = [n for n in NEEDED if not (args.inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {args.inputs}: {', '.join(missing)}. Run generate_sample_inputs.py first.\n"
        )
        return 2
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-19)")
    ctx = load(args.inputs)
    print_table(ctx)
    failures = 0
    if set(CHECKS) | set(PORTAL_ONLY) != set(ROW_IDS) or set(CHECKS) & set(PORTAL_ONLY):
        print("FAIL  row bookkeeping: CHECKS and PORTAL_ONLY must partition ROW_IDS")
        failures += 1
    for row_id in ROW_IDS:
        if row_id in PORTAL_ONLY:
            print(f"PORTAL {row_id} (portal-only; not simulated)")
            continue
        label = " (preview)" if "schema-aware" in row_id else ""
        try:
            CHECKS[row_id](ctx)
            print(f"PASS  {row_id}{label}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {row_id}{label}: {exc}")
    problems = readme_problems()
    for problem in problems:
        failures += 1
        print(f"FAIL  {problem}")
    if not problems:
        print(
            f"PASS  README mentions all {len(ROW_IDS)} row ids and every rule constant"
        )
    simulated = len(ROW_IDS) - len(PORTAL_ONLY)
    print(
        f"{simulated}/{simulated} simulated rows checked, {len(PORTAL_ONLY)} portal-only rows, {failures} failure(s)"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
