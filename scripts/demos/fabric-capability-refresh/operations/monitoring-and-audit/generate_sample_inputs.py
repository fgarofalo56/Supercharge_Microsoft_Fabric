"""Deterministic synthetic inputs for the monitoring and audit demo (group 05).

Scenario: a synthetic casino compliance workspace runs nightly CTR/SAR pipeline
jobs. The generator writes an ``ItemJobEventLogs``-shaped event log (columns taken
from the Learn schema page), a Purview-style audit extract, a SQL audit extract,
a OneLake diagnostics extract and a role matrix.

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/generate_sample_inputs.py --out <output-dir>

Output is deterministic for a given seed and salt. Principal identifiers are
salted hashes of synthetic values; no personal data is generated. Nothing here
makes a network call.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

SEED = 20261204
SALT_ENV = "FABRIC_POC_HASH_SALT"
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
REFERENCE_NOW = datetime(2026, 12, 4, 0, 0, 0)  # fixed "now" for retention maths
RETENTION_DAYS = 30  # workspace monitoring default retention (matrix restrictions)
WORKSPACE_ID = "11111111-2222-4333-8444-555555555555"  # synthetic, not a real id
CAPACITY_ID = "66666666-7777-4888-9999-aaaaaaaaaaaa"  # synthetic, not a real id
ITEMS = (  # (ItemKind, ItemName, JobType)
    ("DataPipeline", "pl_ctr_nightly", "Data Pipeline"),
    ("Notebook", "nb_sar_structuring", "RunNotebook"),
    ("Lakehouse", "lh_compliance", "TableMaintenance"),
    ("CopyJob", "cj_cage_orders", "CopyJob"),
)
N_EVENTS = 300
JOB_COLUMNS = (
    "Timestamp",
    "ItemId",
    "ItemKind",
    "ItemName",
    "WorkspaceId",
    "CapacityId",
    "DurationMs",
    "ExecutingPrincipalId",
    "ExecutingPrincipalType",
    "JobInstanceId",
    "JobInvokeType",
    "JobType",
    "JobStatus",
    "JobScheduleTime",
    "JobStartTime",
    "JobEndTime",
)
AUDIT_OPERATIONS = (
    "ApplyWorkspaceEncryption",
    "CreatedWorkspaceRelation",
    "GitSwitchedBranch",
)
PRINCIPALS = ("analyst-a", "analyst-b", "pipeline-sp", "admin-a", "auditor-a")


def require_salt() -> str:
    """Return the hash salt or exit with a clear message."""
    salt = os.environ.get(SALT_ENV, "")
    if not salt:
        sys.stderr.write(
            f"ERROR: {SALT_ENV} is not set. Set it to any non-secret demo value, "
            f"for example: {SALT_ENV}=demo\n"
        )
        raise SystemExit(2)
    return salt


def hid(salt: str, value: str) -> str:
    """Salted, truncated SHA-256 of a synthetic identifier."""
    return hashlib.sha256(f"{salt}:{value}".encode()).hexdigest()[:16]


def iso(ts: datetime) -> str:
    """UTC ISO timestamp without microseconds."""
    return ts.strftime("%Y-%m-%dT%H:%M:%SZ")


def build_job_events(rng: random.Random, salt: str) -> list[dict[str, object]]:
    """Job events across 45 days so retention filtering has something to drop."""
    rows: list[dict[str, object]] = []
    for n in range(N_EVENTS):
        kind, name, job_type = ITEMS[n % len(ITEMS)]
        sched = REFERENCE_NOW - timedelta(
            days=rng.randrange(0, 45), hours=rng.randrange(0, 24)
        )
        start = sched + timedelta(seconds=rng.randrange(1, 120))
        dur_ms = rng.randrange(20_000, 900_000)
        status = rng.choices(["Completed", "Failed"], weights=[85, 15])[0]
        principal = rng.choice(PRINCIPALS)
        invoke = "scheduled" if n % 3 else "on-demand"
        rows.append(
            {
                "Timestamp": iso(start + timedelta(milliseconds=dur_ms)),
                "ItemId": hid(salt, f"item:{name}"),
                "ItemKind": kind,
                "ItemName": name,
                "WorkspaceId": WORKSPACE_ID,
                "CapacityId": CAPACITY_ID,
                "DurationMs": dur_ms,
                "ExecutingPrincipalId": hid(salt, f"principal:{principal}"),
                "ExecutingPrincipalType": "ServicePrincipal"
                if principal == "pipeline-sp"
                else "User",
                "JobInstanceId": hid(salt, f"job:{n}"),
                "JobInvokeType": invoke,
                "JobType": job_type,
                "JobStatus": status,
                "JobScheduleTime": iso(sched),
                "JobStartTime": iso(start),
                "JobEndTime": iso(start + timedelta(milliseconds=dur_ms)),
            }
        )
    rows.sort(key=lambda r: str(r["Timestamp"]))
    return rows


def build_audit(rng: random.Random, salt: str) -> list[dict[str, object]]:
    """Purview-style audit extract using only operation names cited in the matrix."""
    rows = []
    for n in range(24):
        rows.append(
            {
                "CreationTime": iso(
                    REFERENCE_NOW - timedelta(hours=rng.randrange(1, 600))
                ),
                "Operation": AUDIT_OPERATIONS[n % len(AUDIT_OPERATIONS)],
                "UserKey": hid(salt, f"principal:{rng.choice(PRINCIPALS)}"),
                "WorkspaceId": WORKSPACE_ID,
            }
        )
    rows.sort(key=lambda r: str(r["CreationTime"]))
    return rows


def build_sql_audit(rng: random.Random, salt: str) -> list[dict[str, object]]:
    """SQL audit extract; the SQL analytics endpoint never records DML (documented limit)."""
    rows = []
    for n in range(60):
        endpoint = "warehouse" if n % 2 == 0 else "sql-analytics-endpoint"
        actions = (
            ["SELECT", "INSERT", "UPDATE", "DELETE"]
            if endpoint == "warehouse"
            else ["SELECT"]
        )
        rows.append(
            {
                "event_time": iso(
                    REFERENCE_NOW - timedelta(minutes=rng.randrange(1, 5000))
                ),
                "endpoint": endpoint,
                "action": rng.choice(actions),
                "principal": hid(salt, f"principal:{rng.choice(PRINCIPALS)}"),
                "statement_hash": hid(salt, f"stmt:{n}"),
            }
        )
    rows.sort(key=lambda r: str(r["event_time"]))
    return rows


def build_onelake(rng: random.Random, salt: str) -> list[dict[str, object]]:
    """OneLake diagnostics extract; user is null when identifiers are excluded."""
    rows = []
    for n in range(48):
        ts = REFERENCE_NOW - timedelta(
            hours=rng.randrange(1, 72), minutes=rng.randrange(0, 60)
        )
        rows.append(
            {
                "time": iso(ts),
                "workspaceId": WORKSPACE_ID,
                "operation": rng.choice(["read", "write"]),
                "user": None
                if n % 4 == 0
                else hid(salt, f"principal:{rng.choice(PRINCIPALS)}"),
            }
        )
    rows.sort(key=lambda r: str(r["time"]))
    return rows


def write_csv(
    path: Path, rows: list[dict[str, object]], columns: tuple[str, ...] | None = None
) -> None:
    """Write rows as a CSV with a stable column order."""
    cols = columns or tuple(rows[0])
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=cols, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    """Generate every input file and a manifest of expected aggregates."""
    parser = argparse.ArgumentParser(
        description="Generate synthetic inputs (group 05)."
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help="output directory"
    )
    args = parser.parse_args(argv)
    salt = require_salt()
    rng = random.Random(SEED)
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    jobs = build_job_events(rng, salt)
    audit = build_audit(rng, salt)
    sql = build_sql_audit(rng, salt)
    onelake = build_onelake(rng, salt)
    write_csv(out / "item_job_event_logs.csv", jobs, JOB_COLUMNS)
    write_csv(out / "audit_events.csv", audit)
    write_csv(out / "sql_audit.csv", sql)
    with (out / "onelake_diagnostics.jsonl").open(
        "w", encoding="utf-8", newline="\n"
    ) as handle:
        for row in onelake:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
    roles = {
        "enable_workspace_monitoring": ["Admin"],
        "query_monitoring_database": ["Admin", "Member", "Contributor"],
        "query_sql_audit_logs": ["Admin", "AuditQueries"],
        "view_monitor_hub_items": ["Admin", "Member", "Contributor", "Viewer"],
    }
    (out / "role_matrix.json").write_text(
        json.dumps(roles, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    manifest = {
        "seed": SEED,
        "reference_now": iso(REFERENCE_NOW),
        "retention_days": RETENTION_DAYS,
        "counts": {
            "job_events": len(jobs),
            "audit_events": len(audit),
            "sql_audit": len(sql),
            "onelake_diagnostics": len(onelake),
        },
        "failed_jobs": sum(1 for r in jobs if r["JobStatus"] == "Failed"),
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(manifest['counts'])} data files and manifest.json to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
