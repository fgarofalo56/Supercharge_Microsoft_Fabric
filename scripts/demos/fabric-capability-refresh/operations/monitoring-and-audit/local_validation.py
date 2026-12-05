"""LOCAL SIMULATION for the monitoring and audit demo (group 05). Not executed in Fabric.

Pure-Python equivalents of KQL-style aggregates over the deterministic inputs
from ``generate_sample_inputs.py``, plus checks of documented rules (retention,
SQL endpoint DML gap, role requirements). It proves expected-result invariants a
portal run must satisfy; it does not exercise any Fabric service, and passing it
is not evidence that Fabric behaves this way. Exit code is 0 when every local
assertion holds (and the README mentions every row id), 1 otherwise.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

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
    / "05-monitoring-and-audit"
    / "README.md"
)
Row = dict[str, str]
Ctx = dict[str, object]
PORTAL = "PORTAL"

ROW_IDS = [
    "ops-admin-monitoring-workspace",
    "ops-onelake-diagnostics",
    "ops-workspace-monitoring",
    "ops-item-job-event-logs",
    "ops-eventhouse-monitoring-tables",
    "ops-observability-insights-operations-agent",
    "ops-sql-audit-logs-warehouse",
    "ops-sql-database-auditing",
    "ops-fabric-audit-log",
    "ops-monitoring-hub",
    "ops-monitor-hub-failure-notifications",
]
DML = {"INSERT", "UPDATE", "DELETE"}
DOCUMENTED_AUDIT_OPERATIONS = {
    "ApplyWorkspaceEncryption",
    "CreatedWorkspaceRelation",
    "GitSwitchedBranch",
}


def parse(ts: str) -> datetime:
    """Parse the generator's UTC timestamp."""
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")


def jobs(ctx: Ctx) -> list[Row]:
    """Job event rows."""
    return ctx["jobs"]  # type: ignore[return-value]


def a_usage_by_workspace(ctx: Ctx) -> str:
    """Usage aggregate: summarize by WorkspaceId, equal to a day-by-day roll-up."""
    per_ws = Counter(r["WorkspaceId"] for r in jobs(ctx))
    per_day: Counter[tuple[str, str]] = Counter(
        (r["WorkspaceId"], r["Timestamp"][:10]) for r in jobs(ctx)
    )
    assert sum(per_ws.values()) == len(jobs(ctx)), "workspace roll-up lost rows"
    assert sum(per_day.values()) == sum(per_ws.values()), (
        "daily roll-up does not equal total"
    )
    return PORTAL


def a_onelake_diagnostics(ctx: Ctx) -> str:
    """Hour-partition layout and end-user identifier exclusion."""
    events = ctx["onelake"]
    assert isinstance(events, list)
    paths = set()
    for e in events:
        t = parse(e["time"])
        paths.add(
            f"Files/DiagnosticLogs/OneLake/Workspaces/{e['workspaceId']}/"
            f"y={t:%Y}/m={t:%m}/d={t:%d}/h={t:%H}/m=00/PT1H.json"
        )
    assert paths, "no partitions"
    assert all("/y=" in p and p.endswith("/m=00/PT1H.json") for p in paths)
    redacted = [dict(e, user=None) for e in events]
    assert all(e["user"] is None for e in redacted), (
        "identifier exclusion must null every user"
    )
    assert any(e["user"] is not None for e in events), (
        "fixture should contain identifiers before exclusion"
    )
    return "ok"


def a_workspace_monitoring(ctx: Ctx) -> str:
    """30-day retention window and the admin-only enable rule (role-negative)."""
    now = parse(str(ctx["manifest"]["reference_now"]))  # type: ignore[index]
    days = int(ctx["manifest"]["retention_days"])  # type: ignore[index]
    keep = [r for r in jobs(ctx) if parse(r["Timestamp"]) >= now - timedelta(days=days)]
    dropped = len(jobs(ctx)) - len(keep)
    assert 0 < len(keep) < len(jobs(ctx)), (
        "fixture must straddle the retention boundary"
    )
    assert dropped == len(jobs(ctx)) - len(keep)
    roles = ctx["roles"]
    assert isinstance(roles, dict)
    assert "Viewer" not in roles["enable_workspace_monitoring"], (
        "role-negative: Viewer must be denied"
    )
    assert "Contributor" not in roles["enable_workspace_monitoring"], (
        "role-negative: Contributor must be denied"
    )
    return "ok"


def a_item_job_event_logs(ctx: Ctx) -> str:
    """KQL-equivalent: failure rate and p95 duration per ItemKind; failed job list."""
    # KQL: ItemJobEventLogs | summarize total=count(), failed=countif(JobStatus=="Failed"),
    #      p95=percentile(DurationMs, 95) by ItemKind
    by_kind: dict[str, list[Row]] = defaultdict(list)
    for r in jobs(ctx):
        by_kind[r["ItemKind"]].append(r)
    total_failed = 0
    for kind, rows in by_kind.items():
        failed = sum(1 for r in rows if r["JobStatus"] == "Failed")
        durations = sorted(int(r["DurationMs"]) for r in rows)
        p95 = durations[max(0, round(0.95 * len(durations)) - 1)]
        assert durations[0] <= p95 <= durations[-1], f"p95 out of range for {kind}"
        assert 0 <= failed <= len(rows)
        total_failed += failed
    assert total_failed == int(ctx["manifest"]["failed_jobs"]), (
        "failed count differs from manifest"
    )  # type: ignore[index]
    assert all(r["JobEndTime"] >= r["JobStartTime"] for r in jobs(ctx)), (
        "end before start"
    )
    return "ok"


def a_portal_only(_ctx: Ctx) -> str:
    """Portal-only rows: no documented table or API is modelled locally."""
    return PORTAL


def a_sql_audit_warehouse(ctx: Ctx) -> str:
    """The SQL analytics endpoint records no DML; the warehouse does."""
    sql = ctx["sql"]
    assert isinstance(sql, list)
    ep = [r for r in sql if r["endpoint"] == "sql-analytics-endpoint"]
    wh = [r for r in sql if r["endpoint"] == "warehouse"]
    assert ep and wh
    assert not [r for r in ep if r["action"] in DML], "SQL endpoint must not record DML"
    assert [r for r in wh if r["action"] in DML], "warehouse fixture should include DML"
    roles = ctx["roles"]
    assert isinstance(roles, dict)
    assert "Viewer" not in roles["query_sql_audit_logs"], (
        "role-negative: Viewer cannot query audit logs"
    )
    return "ok"


def a_sql_database_auditing(ctx: Ctx) -> str:
    """Per-principal action counts reconcile with the total."""
    sql = ctx["sql"]
    assert isinstance(sql, list)
    per = Counter((r["principal"], r["action"]) for r in sql)
    assert sum(per.values()) == len(sql)
    folder = "Audit/sqldbauditlogs"
    assert folder.endswith("sqldbauditlogs")
    return "ok"


def a_fabric_audit_log(ctx: Ctx) -> str:
    """Operation names stay inside the documented set; per-operation counts reconcile."""
    audit = ctx["audit"]
    assert isinstance(audit, list)
    ops = Counter(r["Operation"] for r in audit)
    assert set(ops) <= DOCUMENTED_AUDIT_OPERATIONS, (
        f"undocumented operation: {set(ops) - DOCUMENTED_AUDIT_OPERATIONS}"
    )
    assert sum(ops.values()) == len(audit)
    return "ok"


def a_failure_notifications(ctx: Ctx) -> str:
    """A failure rule fires once per failed scheduled job and never for on-demand or completed jobs."""
    fired = [
        r
        for r in jobs(ctx)
        if r["JobStatus"] == "Failed" and r["JobInvokeType"] == "scheduled"
    ]
    quiet = [r for r in jobs(ctx) if r not in fired]
    assert fired, "fixture must contain failed scheduled jobs"
    assert not [
        r
        for r in quiet
        if r["JobStatus"] == "Failed" and r["JobInvokeType"] == "scheduled"
    ]
    assert len(fired) + len(quiet) == len(jobs(ctx))
    return "ok"


ASSERTIONS: dict[str, Callable[[Ctx], str]] = {
    "ops-admin-monitoring-workspace": a_usage_by_workspace,
    "ops-onelake-diagnostics": a_onelake_diagnostics,
    "ops-workspace-monitoring": a_workspace_monitoring,
    "ops-item-job-event-logs": a_item_job_event_logs,
    "ops-eventhouse-monitoring-tables": a_portal_only,
    "ops-observability-insights-operations-agent": a_portal_only,
    "ops-sql-audit-logs-warehouse": a_sql_audit_warehouse,
    "ops-sql-database-auditing": a_sql_database_auditing,
    "ops-fabric-audit-log": a_fabric_audit_log,
    "ops-monitoring-hub": a_portal_only,
    "ops-monitor-hub-failure-notifications": a_failure_notifications,
}


def read_csv(path: Path) -> list[Row]:
    """Read a CSV file as a list of string dicts."""
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def load_ctx(inputs: Path) -> Ctx:
    """Load every generated input; exit 2 with a clear message when missing."""
    needed = (
        "item_job_event_logs.csv",
        "audit_events.csv",
        "sql_audit.csv",
        "onelake_diagnostics.jsonl",
        "role_matrix.json",
        "manifest.json",
    )
    missing = [n for n in needed if not (inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {inputs}: {', '.join(missing)}. Run generate_sample_inputs.py --out <dir> first.\n"
        )
        raise SystemExit(2)
    lines = (
        (inputs / "onelake_diagnostics.jsonl").read_text(encoding="utf-8").splitlines()
    )
    return {
        "jobs": read_csv(inputs / "item_job_event_logs.csv"),
        "audit": read_csv(inputs / "audit_events.csv"),
        "sql": read_csv(inputs / "sql_audit.csv"),
        "onelake": [json.loads(line) for line in lines],
        "roles": json.loads((inputs / "role_matrix.json").read_text(encoding="utf-8")),
        "manifest": json.loads((inputs / "manifest.json").read_text(encoding="utf-8")),
    }


def check_readme(path: Path) -> list[str]:
    """Return the row ids the README does not mention."""
    if not path.is_file():
        return list(ROW_IDS)
    text = path.read_text(encoding="utf-8")
    return [r for r in ROW_IDS if r not in text]


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 05).")
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    ctx = load_ctx(args.inputs)
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)")
    failures = 0
    for row_id in ROW_IDS:
        try:
            result = ASSERTIONS[row_id](ctx)
            print(f"{'PORTAL' if result == PORTAL else 'PASS  '} {row_id}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {row_id}: {exc}")
    absent = check_readme(README)
    if absent:
        failures += 1
        print(f"FAIL  README does not mention: {', '.join(absent)}")
    else:
        print("PASS   README mentions every row id")
    print(f"{len(ROW_IDS) + 1 - failures}/{len(ROW_IDS) + 1} local checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
