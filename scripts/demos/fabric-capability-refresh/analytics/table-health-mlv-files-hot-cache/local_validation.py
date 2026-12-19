"""LOCAL SIMULATION for analytics group 10 (table health, file-based views, hot cache).

Not executed in Fabric. This script runs the three rule modules over committed
fixtures and generated CSV files, prints what each rule decides, and asserts the
results. Passing proves the demo is self-consistent; it is not evidence that
Fabric behaves this way. Every rule is either cited to a Learn page (read
2026-12-19) or printed as a demo assumption at the end.

Exit code is 0 when every assertion holds, 1 otherwise, 2 for missing inputs.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/local_validation.py --inputs <inputs-dir>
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
    / "analytics"
    / "10-table-health-mlv-files-hot-cache"
    / "README.md"
)
AS_OF = "2026-12-19"
Ctx = dict[str, Any]
CSV_NAMES = [f"orders_2026-12-0{n}.csv" for n in range(1, 6)]
NEEDED = ["manifest.json", *[f"orders/{n}" for n in CSV_NAMES]]
ROW_HEALTH = "analytics-lakehouse-table-health-check"
ROW_MLV = "analytics-spark-mlv-file-data-ingestion"
ROW_HOT = "intel-eventhouse-smart-query-acceleration"
ROW_IDS = [ROW_HEALTH, ROW_MLV, ROW_HOT]
PORTAL_ONLY: list[str] = []

DEMO_ASSUMPTIONS = [
    "The sample health counts and histograms are invented. Some exceed the int type Learn lists for the size column.",
    "1.2 GB in the health article is read as 1.2 GiB (Learn does not define the unit).",
    "The ledger of files already read is the demo's device; Learn does not say how Fabric tracks files.",
    "MIRROR reads only an added file and drops the rows of a removed file; Learn gives the outcome, not the read set.",
    "FIXED rejects the whole refresh when an added file differs in columns (any difference counts as drift).",
    "The P95 pools every query lookback of the seven days, using nearest rank.",
    "Only the d.hh:mm:ss timespan format is accepted, and Hot is not rounded.",
]
NOT_DOCUMENTED = [
    "The thresholds behind many small files and many deleted rows.",
    "The severity order when several anomalies exist (only that the most severe is returned).",
    "The default refresh_mode.",
    "APPEND_ONLY with an overwritten file (left out of the simulation).",
    "APPEND_ONLY with a removed file (left out of the simulation).",
    "MIRROR with an overwritten file (left out of the simulation).",
    "The percentile method behind P95.",
    "Any stage on the Learn pages for the health procedure and for file-based views.",
]


def load_script(name: str) -> Any:
    """Load a sibling module by file path."""
    unique = f"_table_health_{name}"
    if unique in sys.modules:
        return sys.modules[unique]
    spec = importlib.util.spec_from_file_location(unique, HERE / f"{name}.py")
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = importlib.util.module_from_spec(spec)
    sys.modules[unique] = module
    spec.loader.exec_module(module)
    return module


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load(inputs: Path) -> Ctx:
    mlv = load_script("mlv_file_rules")
    folder = {n: mlv.read_source_file(inputs / "orders" / n) for n in CSV_NAMES}
    return {
        "health": load_script("health_rules"),
        "mlv": mlv,
        "hot": load_script("hot_cache_rules"),
        "health_rows": read_json(HERE / "fixtures" / "health_rows.json")["rows"],
        "hot_fixture": read_json(HERE / "fixtures" / "hot_cache_cases.json"),
        "folder": folder,
    }


def a_health(ctx: Ctx) -> None:
    """Decide the action per table; counts explain it and never change it."""
    h = ctx["health"]
    print("== analytics-lakehouse-table-health-check (GA) ==")
    print("Lakehouse tables through the SQL analytics endpoint; not Warehouse tables.")
    for row in ctx["health_rows"]:
        assert not h.row_problems(row), f"{row['table']}: {h.row_problems(row)}"
        d = h.decide(row)
        assert d.action_id == row["expect_action"], (row["table"], d.action_id)
        print(
            f"{row['table']} [{row['scenario']}]: PotentialAnomalyType {d.code} "
            f"({d.description}) -> {d.action_id}"
        )
        print(f"    action: {d.action_text}")
        for line in h.explain(row):
            print(f"    explains: {line}")
        # The decision must not move when the counts are blanked.
        blanked = dict(row)
        for col in (
            "PhysicalRowCount",
            "DeletedRowCount",
            "FileCount",
            "FileSizeInBytes",
        ):
            blanked[col] = 0
        blanked["histogram"] = {}
        assert h.decide(blanked) == d, "decision must read only PotentialAnomalyType"
    codes = {r["PotentialAnomalyType"] for r in ctx["health_rows"]}
    assert codes >= {0, 1, 2, 3, 4}, "every documented code is covered"
    assert len(h.histogram_columns()) == 27
    try:
        h.decide({"PotentialAnomalyType": 9})
    except ValueError:
        pass
    else:
        raise AssertionError("an unknown code must be rejected")
    print(
        "OPTIMIZE runs in Spark, the Lakehouse or a pipeline, not in the SQL analytics endpoint."
    )


def _show(result: Any, view: Any) -> None:
    print(
        f"    {result.operation:7s} {result.outcome:8s} files read: "
        f"{result.files_read if result.files_read else 'none'}; rows now {result.row_count}"
    )
    if result.outcome != "ok":
        print(f"      reason: {result.reason}")
    print(f"      ledger: {sorted(view.ledger)}")


def a_mlv(ctx: Ctx) -> None:
    """Refresh modes, schema modes and the guards for cases Learn leaves out."""
    m = ctx["mlv"]
    folder = ctx["folder"]
    f1, f2, f3, f4, f5 = (folder[n] for n in CSV_NAMES)
    print(
        "== analytics-spark-mlv-file-data-ingestion [PUBLIC PREVIEW: file-based materialized lake view] =="
    )
    print(
        "Preview: Learn states no stage on this page; the stage comes from the Fabric November 2026 feature summary."
    )
    reads: dict[str, dict[str, list[str]]] = {}
    for mode in m.REFRESH_MODES:
        print(f"  refresh_mode {mode}, schema_mode DYNAMIC")
        view = m.View("DYNAMIC", mode)
        r0 = m.create(view, {f1.name: f1, f2.name: f2})
        _show(r0, view)
        assert r0.files_read == [f1.name, f2.name] and r0.row_count == 10
        step = {f1.name: f1, f2.name: f2, f3.name: f3}
        r1 = m.refresh(view, step)
        _show(r1, view)
        reads[mode] = {"add": r1.files_read}
        assert r1.row_count == 15
        remaining = {f2.name: f2, f3.name: f3}
        if mode == "APPEND_ONLY":
            try:
                m.refresh(view, remaining)
            except m.NotSimulatedError as exc:
                print(f"    skipped: {exc}")
            else:
                raise AssertionError("APPEND_ONLY removal must not be simulated")
            changed = m.SourceFile(f2.name, f2.columns, f2.rows[:1], "changed")
            try:
                m.refresh(view, {f1.name: f1, f2.name: changed, f3.name: f3})
            except m.NotSimulatedError as exc:
                print(f"    skipped: {exc}")
            else:
                raise AssertionError("an overwritten file must not be simulated")
        else:
            r2 = m.refresh(view, remaining)
            _show(r2, view)
            reads[mode]["remove"] = r2.files_read
            assert r2.row_count == 10
            assert view.rows_from(f1.name) == 0, "rows of the removed file are gone"
    assert reads["APPEND_ONLY"]["add"] == [CSV_NAMES[2]], "old files are not read again"
    assert reads["FULL"]["add"] == CSV_NAMES[:3], "FULL reprocesses the folder"
    assert reads["MIRROR"]["add"] == [CSV_NAMES[2]]
    assert reads["FULL"]["remove"] == CSV_NAMES[1:3]
    assert reads["MIRROR"]["remove"] == []

    print("  schema_mode DYNAMIC (refresh_mode APPEND_ONLY): fills NULLs")
    view = m.View("DYNAMIC", "APPEND_ONLY")
    m.create(view, {f1.name: f1, f2.name: f2})
    _show(m.refresh(view, {f1.name: f1, f2.name: f2, f4.name: f4}), view)
    assert view.columns[-1] == "channel" and view.null_count("channel") == 10
    _show(m.refresh(view, {f1.name: f1, f2.name: f2, f4.name: f4, f5.name: f5}), view)
    assert view.null_count("region") == 5, "a file without region writes NULL"
    print(
        f"      columns {view.columns}; NULL channel {view.null_count('channel')}, "
        f"NULL region {view.null_count('region')}"
    )

    print("  schema_mode FIXED (refresh_mode APPEND_ONLY): rejects drift")
    fixed = m.View("FIXED", "APPEND_ONLY")
    m.create(fixed, {f1.name: f1, f2.name: f2})
    rejected = m.refresh(fixed, {f1.name: f1, f2.name: f2, f4.name: f4})
    _show(rejected, fixed)
    assert rejected.outcome == "rejected" and rejected.row_count == 10
    assert sorted(fixed.ledger) == [f1.name, f2.name], "ledger unchanged"
    failed = m.create(m.View("FIXED", "FULL"), {f1.name: f1, f4.name: f4})
    print(f"    create over mixed schemas: {failed.outcome} ({failed.reason})")
    assert failed.outcome == "failed"
    for bad in (("DYNAMIC", "SOMETIMES"), ("LOOSE", "FULL")):
        try:
            m.View(*bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad} must be rejected")


def a_hot(ctx: Ctx) -> None:
    """P95 of seven days, clamp to MinHot and MaxHot, no-signal and invalid policies."""
    hc = ctx["hot"]
    fx = ctx["hot_fixture"]
    assert fx["window_days"] == hc.WINDOW_DAYS == 7
    assert fx["percentile"] == hc.PERCENTILE == 95
    assert hc.parse_timespan(fx["min_hot_floor"]) == hc.MIN_HOT_FLOOR_SECONDS
    print(
        "== intel-eventhouse-smart-query-acceleration [PUBLIC PREVIEW: smart hot cache] =="
    )
    print(
        "Preview: the Learn page says public preview and that syntax may change before GA."
    )
    for case in fx["cases"]:
        current = case["current_hot"]
        d = hc.choose_hot(
            case["policy"],
            case["daily_lookback_hours"],
            None if current is None else hc.parse_timespan(current),
        )
        hot = hc.format_timespan(d.hot_seconds)
        p95 = "none" if d.p95_seconds is None else f"{d.p95_seconds // 3600} h"
        print(
            f"  {case['name']}: MinHot {case['policy']['MinHot']}, MaxHot "
            f"{case['policy']['MaxHot']}, profile {case['policy'].get('Profile', 'Performance')}"
            f" -> P95 {p95}, Hot {hot} ({d.reason})"
        )
        want = case["expect"]
        assert hot == want["hot"], (case["name"], hot)
        want_p95 = want["p95_hours"]
        assert (d.p95_seconds is None) == (want_p95 is None)
        if want_p95 is not None:
            assert d.p95_seconds == want_p95 * 3600
            pooled = sorted(h for day in case["daily_lookback_hours"] for h in day)
            rank = -(-95 * len(pooled) // 100)
            assert pooled[rank - 1] == want_p95, "nearest rank, checked independently"
    for bad in fx["invalid_policies"]:
        problems = hc.policy_problems(bad["policy"])
        print(f"  rejected: {bad['name']}: {'; '.join(problems)}")
        assert any(bad["expect_problem_contains"] in p for p in problems), bad["name"]
    good = {"IsEnabled": True, "MinHot": "1.00:00:00", "MaxHot": "30.00:00:00"}
    assert hc.policy_problems(good) == []
    try:
        hc.choose_hot(good, [[1]] * 3)
    except ValueError:
        pass
    else:
        raise AssertionError("fewer than seven days must be rejected")


CHECKS: dict[str, Callable[[Ctx], None]] = {
    ROW_HEALTH: a_health,
    ROW_MLV: a_mlv,
    ROW_HOT: a_hot,
}


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 10).")
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    missing = [n for n in NEEDED if not (args.inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {args.inputs}: {', '.join(missing)}. Run generate_sample_inputs.py first.\n"
        )
        return 2
    print(f"LOCAL SIMULATION - not executed in Fabric (as of {AS_OF})")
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
    print("== Demo assumptions (printed, not Fabric behaviour) ==")
    for line in DEMO_ASSUMPTIONS:
        print(f"  - {line}")
    print("== Microsoft Learn does not say (read 2026-12-19) ==")
    for line in NOT_DOCUMENTED:
        print(f"  - {line}")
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
