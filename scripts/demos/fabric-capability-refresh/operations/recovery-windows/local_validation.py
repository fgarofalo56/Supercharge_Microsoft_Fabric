"""LOCAL SIMULATION for operations group 10 (Recovery windows). Not executed in Fabric.

Runs the four calculators in ``recovery_windows.py`` over the one timeline fixture
and asserts the expected result for every case: one hour inside and one hour
outside each documented limit, plus the other cases in the walkthrough. It also
checks that the rule module, the fixture and the walkthrough agree on every
constant, and that the walkthrough mentions every row id. It proves what the
demo's rules produce. It does not exercise any Fabric service, and passing it is
not evidence that Fabric behaves this way.
Exit code is 0 when every assertion holds, 1 otherwise, 2 for missing inputs.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/recovery-windows/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import csv
import importlib.util
import sys
from datetime import datetime, timedelta
from itertools import pairwise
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
    / "10-recovery-windows"
    / "README.md"
)
Ctx = dict[str, Any]
NEEDED = ["backup_catalog.csv"]
ROW_IDS = [
    "dm-sqldb-backup-restore",
    "dm-mirror-automatic-reseed",
    "ops-workspace-retention-recovery",
    "ops-item-recovery-recycle-bin",
]
PORTAL_ONLY: list[str] = []
LOG_GAP_MAX_SECONDS = 12 * 60
# Constants the walkthrough must state, as they appear in its text.
README_CONSTANTS = (
    "1 to 35",
    "7 to 90",
    "3 to 90",
    "30 days",
    "not documented",
    "not executed in Fabric",
    "What Microsoft Learn does not say",
)


def load_module() -> Any:
    """Load the rule module by file path."""
    name = "_recovery_windows_rules"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, HERE / "recovery_windows.py")
    if spec is None or spec.loader is None:
        raise ImportError(name)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load(inputs: Path) -> Ctx:
    rw = load_module()
    timeline = rw.load_timeline()
    results = rw.run_timeline(timeline)
    with (inputs / "backup_catalog.csv").open(newline="", encoding="utf-8") as fh:
        catalog = list(csv.DictReader(fh))
    return {
        "rw": rw,
        "timeline": timeline,
        "now": rw.parse_time(timeline["now"]),
        "results": rw.by_id(results),
        "all": results,
        "catalog": catalog,
    }


def expect(ctx: Ctx, key: str, status: str) -> Any:
    result = ctx["results"][key]
    assert result.recoverable == status, (
        f"{key}: expected {status}, got {result.recoverable} ({result.how})"
    )
    return result


def entry(ctx: Ctx, section: str, key: str) -> dict[str, Any]:
    return next(e for e in ctx["timeline"][section] if e["id"] == key)


def age_hours(ctx: Ctx, stamp: str) -> float:
    return (ctx["now"] - ctx["rw"].parse_time(stamp)) / timedelta(hours=1)


def a_constants(ctx: Ctx) -> None:
    """The fixture's documented limits equal the rule module's constants."""
    rw = ctx["rw"]
    lim = ctx["timeline"]["documented_limits"]
    sql = lim["sql_backup_retention_days"]
    assert (sql["min"], sql["default"], sql["max"]) == (
        rw.SQL_RETENTION_MIN,
        rw.SQL_RETENTION_DEFAULT,
        rw.SQL_RETENTION_MAX,
    )
    ws = lim["workspace_retention_days"]
    assert (ws["min"], ws["default"], ws["max"]) == (
        rw.WS_RETENTION_MIN,
        rw.WS_RETENTION_DEFAULT,
        rw.WS_RETENTION_MAX,
    )
    item = lim["item_retention_days"]
    assert (item["min"], item["default"], item["max"]) == (
        rw.ITEM_RETENTION_MIN,
        rw.ITEM_RETENTION_DEFAULT,
        rw.ITEM_RETENTION_MAX,
    )
    assert lim["my_workspace_retention_days"] == rw.MY_WORKSPACE_RETENTION == 30
    assert lim["mirror_threshold_example_percent"] == 70
    for m in ctx["timeline"]["mirrors"]:
        assert m["threshold_percent"] == lim["mirror_threshold_example_percent"]


def a_boundary_offsets(ctx: Ctx) -> None:
    """Every case labelled one hour inside or outside really is one hour off its limit."""
    rw = ctx["rw"]
    for db in ctx["timeline"]["sql_databases"]:
        if db["offset_hours"] is not None:
            expected = db["retention_days"] * 24 + db["offset_hours"]
            assert age_hours(ctx, db["restore_point"]) == expected, db["id"]
    for ws in ctx["timeline"]["workspaces"]:
        if ws["offset_hours"] is not None:
            days = 30 if ws["kind"] == "my-workspace" else ws["retention_days_current"]
            assert age_hours(ctx, ws["deleted_at"]) == days * 24 + ws["offset_hours"], (
                ws["id"]
            )
    for it in ctx["timeline"]["items"]:
        if it["offset_hours"] is not None:
            expected = it["retention_days"] * 24 + it["offset_hours"]
            assert age_hours(ctx, it["deleted_at"]) == expected, it["id"]
    assert rw.BOUNDARY == "not documented"
    for r in ctx["all"]:
        if r.kind != "mirror" and r.until.startswith(("20", "closed")):
            assert r.boundary == "not documented", r.asset


def a_sql(ctx: Ctx) -> None:
    """SQL restore: limits 1, 7, 35 days, first log backup, deleted database."""
    rw = ctx["rw"]
    for days in (1, 7, 35):
        inside = expect(ctx, f"sqldb-limit-{days}d-in", "yes")
        assert "1h 0m left" in inside.until, inside.until
        outside = expect(ctx, f"sqldb-limit-{days}d-out", "no")
        assert "1h 0m ago" in outside.until, outside.until
    primary = expect(ctx, "sqldb-claims-intake", "yes")
    assert "2026-12-27 09:25 UTC" in primary.until, primary.until
    assert "no overwrite" in primary.how and "no REST" in primary.how
    assert primary.by_whom == "Admin, Contributor, Member"
    early = expect(ctx, "sqldb-new-before-first-log", "no")
    assert "first log backup" in early.how
    both = expect(ctx, "sqldb-deleted", "unknown")
    assert "restore works only from live" in both.how and "kept until" in both.how
    now = ctx["now"]
    for bad in (0, 36):
        probe = dict(
            entry(ctx, "sql_databases", "sqldb-limit-7d-in"), retention_days=bad
        )
        assert rw.sql_restore(probe, now).recoverable == "no", bad
    future = dict(entry(ctx, "sql_databases", "sqldb-limit-7d-in"))
    future["restore_point"] = (now + timedelta(hours=1)).isoformat()
    assert rw.sql_restore(future, now).recoverable == "no"
    catalog = ctx["catalog"]
    kinds = [row["backup_type"] for row in catalog]
    assert kinds.count("D") == 2 and kinds.count("I") >= 18, (
        "weekly full, 12-hourly differential"
    )
    logs = [
        datetime.fromisoformat(r["backup_finish_time"])
        for r in catalog
        if r["backup_type"] == "L"
    ]
    gaps = [(b - a).total_seconds() for a, b in pairwise(logs)]
    assert max(gaps) <= LOG_GAP_MAX_SECONDS, "log backups about every 10 minutes"
    restore_point = rw.parse_time(
        entry(ctx, "sql_databases", "sqldb-claims-intake")["restore_point"]
    )
    assert any(
        timedelta(0) <= t - restore_point <= timedelta(seconds=LOG_GAP_MAX_SECONDS)
        for t in logs
    ), "a log backup follows the primary restore point within one gap"


def a_mirror(ctx: Ctx) -> None:
    """Reseed: three conditions, SQL Server 2025 default, threshold comparison."""
    assert "reseed fires" in expect(ctx, "mirror-azure-all-three", "yes").how
    for key in (
        "mirror-azure-log-below",
        "mirror-azure-wait-other",
        "mirror-azure-flag-off",
    ):
        assert "2 of 3 conditions met" in expect(ctx, key, "no").how, key
    equal = expect(ctx, "mirror-azure-log-equal", "no")
    assert "log use above threshold" in equal.how, (
        "'more than' means equal does not fire"
    )
    default = expect(ctx, "mirror-sql2025-default", "no")
    assert "off on SQL Server 2025 by default" in default.how
    assert "sys.sp_change_feed_configure_parameters" in default.how
    enabled = expect(ctx, "mirror-sql2025-enabled", "yes")
    assert "stays available" in enabled.lost, (
        "item stays readable, no incremental changes"
    )


def a_workspace(ctx: Ctx) -> None:
    """Workspace retention: 7, 90, My workspace 30, shortened and lengthened settings."""
    rw = ctx["rw"]
    for key in ("ws-limit-7d", "ws-limit-90d", "my-workspace-30d"):
        assert "1h 0m left" in expect(ctx, f"{key}-in", "yes").until
        assert "1h 0m ago" in expect(ctx, f"{key}-out", "no").until
    expect(ctx, "ws-regional-planning", "yes")
    off = expect(ctx, "ws-setting-off", "yes")
    assert "7 day default" in off.how
    short = expect(ctx, "ws-shortened", "no")
    assert "now 7" in short.how and "irreversibly" in short.lost
    longer = expect(ctx, "ws-lengthened", "yes")
    assert "(50d 0h 0m left)" in longer.until, (
        "Learn's example: 30 to 60 days, 10 days gone, 50 left"
    )
    now = ctx["now"]
    probe = dict(entry(ctx, "workspaces", "ws-limit-7d-in"), retention_days_current=91)
    assert rw.workspace_retention(probe, now).recoverable == "no"
    mine = dict(
        entry(ctx, "workspaces", "my-workspace-30d-in"), retention_days_current=7
    )
    assert rw.workspace_retention(mine, now).recoverable == "yes", (
        "tenant setting does not apply"
    )


def a_item(ctx: Ctx) -> None:
    """Item recovery: 3 and 90 days, unsupported type, name conflict, roles, setting off."""
    rw = ctx["rw"]
    for key in ("item-limit-3d", "item-limit-90d"):
        assert "1h 0m left" in expect(ctx, f"{key}-in", "yes").until
        assert "1h 0m ago" in expect(ctx, f"{key}-out", "no").until
    primary = expect(ctx, "item-intake-notebook", "yes")
    assert "shared permissions" in primary.lost
    assert "irreversibly" in expect(ctx, "item-unsupported-type", "no").lost
    bin_case = expect(ctx, "item-name-conflict-bin", "yes")
    assert "numeric suffix" in bin_case.how
    rest = expect(ctx, "item-name-conflict-rest", "blocked")
    assert "409 ItemDisplayNameAlreadyInUse" in rest.how
    assert "Viewer" in expect(ctx, "item-viewer", "blocked").how
    assert "off" in expect(ctx, "item-setting-off", "no").until
    assert "preview" in expect(ctx, "item-preview-type", "yes").how
    now = ctx["now"]
    supported = {
        s["type"]: s["preview"] for s in ctx["timeline"]["supported_item_types"]
    }
    probe = dict(entry(ctx, "items", "item-limit-3d-in"), retention_days=2)
    assert rw.item_recovery(probe, now, supported).recoverable == "no"


def a_repeatable(ctx: Ctx) -> None:
    """Two runs print the same bytes, and no result lacks a rule."""
    rw = ctx["rw"]
    again = rw.run_timeline(rw.load_timeline())
    assert rw.render(ctx["timeline"], ctx["all"]) == rw.render(ctx["timeline"], again)
    assert all(r.rules for r in ctx["all"]), "every row carries at least one rule id"
    for r in ctx["all"]:
        for rule in r.rules:
            assert rule in rw.RULES, rule
            if rule.startswith("L"):
                assert rw.RULES[rule][1] in rw.SOURCES, rule


CHECKS: dict[str, Callable[[Ctx], None]] = {
    "dm-sqldb-backup-restore": lambda c: (
        a_constants(c),
        a_boundary_offsets(c),
        a_sql(c),
        a_repeatable(c),
    ),
    "dm-mirror-automatic-reseed": a_mirror,
    "ops-workspace-retention-recovery": a_workspace,
    "ops-item-recovery-recycle-bin": a_item,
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
    print("LOCAL SIMULATION - not executed in Fabric (rules read 2026-12-19)")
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
        lacking = [c for c in README_CONSTANTS if c not in text]
        if lacking:
            failures += 1
            print(f"FAIL  README does not state: {', '.join(lacking)}")
        else:
            print("PASS  README states the limits, the boundary and the label")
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
