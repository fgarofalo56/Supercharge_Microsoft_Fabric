"""LOCAL SIMULATION for operations group 09 (Safe public sharing). Not executed in Fabric.

This script models, in pure Python, what a pre-publish review should find: the
exposure scanner over the over-wide and governed TMDL fixtures, the small-cell
suppression rule on the generated aggregate, and the estate sweep over fixture
JSON. It proves expected-result invariants a portal run must satisfy; it does not
exercise any Fabric service or API, and passing it is not evidence that Fabric
behaves this way. Rows that exist only in the portal print ``PORTAL`` instead of
``PASS``. It also asserts that the walkthrough README mentions every row id.
Exit code is 0 when every local assertion holds, 1 otherwise, 2 for missing inputs.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import re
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
    / "operations"
    / "09-safe-public-sharing"
    / "README.md"
)
Ctx = dict[str, Any]
NEEDED = ["person_detail.csv", "program_summary.csv"]
THRESHOLD = 11
ROW_IDS = [
    "ops-publish-to-web-embed-code-governance",
    "ops-pre-publish-model-review",
]
PORTAL_ONLY: list[str] = []


def load_script(name: str) -> Any:
    """Load a sibling script by file path (registered in sys.modules for dataclasses)."""
    unique = f"_safe_public_sharing_{name}"
    if unique in sys.modules:
        return sys.modules[unique]
    spec = importlib.util.spec_from_file_location(unique, HERE / f"{name}.py")
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = importlib.util.module_from_spec(spec)
    sys.modules[unique] = module
    spec.loader.exec_module(module)
    return module


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def read_dir(directory: Path) -> dict[str, str]:
    return {
        p.name: p.read_text(encoding="utf-8") for p in sorted(directory.glob("*.tmdl"))
    }


def load(inputs: Path) -> Ctx:
    scanner = load_script("exposure_scanner")
    return {
        "scanner": scanner,
        "events": read_csv(inputs / "person_detail.csv"),
        "summary": read_csv(inputs / "program_summary.csv"),
        "over": read_dir(HERE / "fixtures" / "over_wide"),
        "governed": read_dir(HERE / "fixtures" / "governed"),
    }


def a_embed_governance(ctx: Ctx) -> None:
    """Sweep outcomes, the 'unavailable is never clean' rule, and a read-only smoke plan."""
    import json

    sweep = load_script("exposure_sweep")
    smoke = load_script("cloud_smoke")
    fixtures = HERE / "fixtures" / "sweep"
    codes = json.loads((fixtures / "embed_codes.json").read_text(encoding="utf-8"))
    scan = json.loads((fixtures / "scan_result.json").read_text(encoding="utf-8"))
    rows = sweep.sweep(codes["embed_codes"], scan)
    counts = sweep.summarize(rows)
    assert counts[sweep.EXPOSED] == 1 and counts[sweep.CLEAN] == 1, counts
    assert counts[sweep.UNAVAILABLE] == 3, (
        "never-refreshed, object-level-security and missing models are 'schema unavailable'"
    )
    assert sweep.exit_code(rows) == 1, "an exposed model wins the exit code"
    only_unavailable = [r for r in rows if r.status == sweep.UNAVAILABLE]
    assert sweep.exit_code(only_unavailable) == 3, "unavailable alone is not exit 0"
    assert not smoke.MUTATIONS, "the group has no mutating operation"


def a_model_review(ctx: Ctx) -> None:
    """Scanner verdicts, governed model shape, suppression and the object-level security role."""
    scanner = ctx["scanner"]
    over = scanner.scan(ctx["over"])
    assert not over.ok, "the over-wide model must fail the scan"
    flagged = {(f.table, f.column) for f in over.blocking}
    for planted in (
        ("person_detail", "ssn"),
        ("person_detail", "first_name"),
        ("person_detail", "Date Of Birth"),
        ("claim_line", "diagnosis_code"),
    ):
        assert planted in flagged, f"planted column not flagged: {planted}"
    governed = scanner.scan(ctx["governed"])
    assert governed.ok, "the governed model must pass the scan"
    text = "\n".join(ctx["governed"].values())
    assert "metadataPermission: none" in text, (
        "governed model carries an object-level security role"
    )
    event_columns = set(ctx["events"][0])
    summary_columns = set(ctx["summary"][0])
    assert "person_id" in event_columns and "person_id" not in summary_columns, (
        "person-level key stays out of the aggregate"
    )
    assert "person_id" not in text, "governed model has no person-level key"
    suppressed = 0
    for row in ctx["summary"]:
        if row["service_count"] == "":
            suppressed += 1
            assert row["count_is_suppressed"] == "True", "blank counts are flagged"
        else:
            assert int(row["service_count"]) >= THRESHOLD, (
                f"unsuppressed cell below {THRESHOLD}: {row}"
            )
    assert suppressed > 0, "the synthetic data includes at least one small cell"


CHECKS: dict[str, Callable[[Ctx], None]] = {
    "ops-publish-to-web-embed-code-governance": a_embed_governance,
    "ops-pre-publish-model-review": a_model_review,
}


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
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-14)")
    ctx = load(args.inputs)
    failures = 0
    if set(CHECKS) | set(PORTAL_ONLY) != set(ROW_IDS) or set(CHECKS) & set(PORTAL_ONLY):
        print("FAIL  row bookkeeping: CHECKS and PORTAL_ONLY must partition ROW_IDS")
        failures += 1
    for row_id in ROW_IDS:
        if row_id in PORTAL_ONLY:
            print(f"PORTAL {row_id} (portal-only; not simulated)")
            continue
        try:
            CHECKS[row_id](ctx)
            print(f"PASS  {row_id}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {row_id}: {exc}")
    if README.is_file():
        text = README.read_text(encoding="utf-8")
        absent = [r for r in ROW_IDS if r not in text]
        if absent:
            failures += 1
            print(f"FAIL  README is missing row ids: {', '.join(absent)}")
        else:
            print(f"PASS  README mentions all {len(ROW_IDS)} row ids")
    else:
        failures += 1
        print(f"FAIL  README not found: {README}")
    simulated = len(ROW_IDS) - len(PORTAL_ONLY)
    print(
        f"{simulated}/{simulated} simulated rows checked, {len(PORTAL_ONLY)} portal-only rows, {failures} failure(s)"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
