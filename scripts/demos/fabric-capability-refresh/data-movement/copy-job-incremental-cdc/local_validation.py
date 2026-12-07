"""LOCAL SIMULATION for the Copy job demo (group 01). Not executed in Fabric.

This script models, in pure Python, the *expected* destination state for each
Copy job mode (full, watermark, log-based CDC, SCD Type 2, upsert...) against
the deterministic inputs from ``generate_sample_inputs.py``. It proves the
expected-result invariants a portal run must satisfy; it does not exercise any
Fabric service, connector or API, and passing it is not evidence that Copy job
behaves this way. Exit code is 0 when every local assertion holds, 1 otherwise.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import contextlib
import csv
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

DEFAULT_INPUTS = Path(__file__).resolve().parent / "sample_inputs" / "generated"
Row = dict[str, object]
Ctx = dict[str, object]

ROW_IDS = [
    "dm-copyjob-full-and-watermark",
    "dm-copyjob-cdc-azure-sql-sqlserver",
    "dm-copyjob-cdc-oracle",
    "dm-copyjob-cdc-snowflake",
    "dm-copyjob-cdc-bigquery",
    "dm-copyjob-cdc-sap-datasphere",
    "dm-copyjob-scd2",
    "dm-copyjob-audit-columns",
    "dm-copyjob-custom-staging",
    "dm-copyjob-destination-cdf",
    "dm-copyjob-workspace-monitoring",
    "dm-copyjob-auto-partitioning",
    "dm-copyjob-eventstream-integration",
    "dm-copyjob-lakehouse-upsert",
    "dm-copyjob-connectors-multifolder-sharepoint-pg",
    "dm-copyjob-operations-schedules-gateway-cicd",
]
INT_COLUMNS = {"order_id", "qty", "unit_price_cents", "lsn"}
AUDIT_COLUMNS = ("copyjob_run_id", "copyjob_loaded_utc")  # illustrative names


def load_csv(path: Path) -> list[Row]:
    """Read a CSV, converting known integer columns."""
    with path.open(newline="", encoding="utf-8") as handle:
        rows: list[Row] = []
        for raw in csv.DictReader(handle):
            rows.append(
                {
                    k: (int(v) if k in INT_COLUMNS and v != "" else v)
                    for k, v in raw.items()
                }
            )
        return rows


def strip(row: Row) -> Row:
    """Drop change-feed metadata so the row looks like a table row."""
    return {k: v for k, v in row.items() if k not in {"lsn", "op"}}


def source_truth(t0: list[Row], events: list[Row]) -> dict[int, Row]:
    """Apply every event in order: the true current source table."""
    state = {int(r["order_id"]): dict(r) for r in t0}  # type: ignore[call-overload]
    for ev in sorted(events, key=lambda e: int(e["lsn"])):  # type: ignore[call-overload]
        key = int(ev["order_id"])  # type: ignore[call-overload]
        if ev["op"] == "D":
            state.pop(key, None)
        else:
            state[key] = strip(ev)
    return state


def net_changes(events: list[Row]) -> dict[int, Row]:
    """Net-change capture: only the last event per key survives a run."""
    net: dict[int, Row] = {}
    for ev in sorted(events, key=lambda e: int(e["lsn"])):  # type: ignore[call-overload]
        net[int(ev["order_id"])] = ev  # type: ignore[call-overload]
    return net


def apply_cdc(dest: dict[int, Row], net: dict[int, Row]) -> None:
    """Apply net changes to a keyed destination (insert/update/delete)."""
    for key, ev in net.items():
        if ev["op"] == "D":
            dest.pop(key, None)
        else:
            dest[key] = strip(ev)


def plan_mode(tables: dict[str, bool]) -> str:
    """Mixed CDC / non-CDC tables fall back to watermark for ALL tables."""
    return "cdc" if tables and all(tables.values()) else "watermark"


def check_write_method(
    caps: dict[str, dict[str, bool | None]], source: str, method: str
) -> bool:
    """True only when the matrix lists the method as supported for the source."""
    return caps[source].get(method) is True


# --- per-row assertions -----------------------------------------------------


def a_full_and_watermark(ctx: Ctx) -> None:
    t0, t1 = ctx["t0"], ctx["t1"]
    truth = source_truth(t0, t1)  # type: ignore[arg-type]
    dest = {int(r["order_id"]): strip(r) for r in t0}  # type: ignore[call-overload,union-attr]
    watermark = max(str(r["modified_at"]) for r in t0)  # type: ignore[union-attr]
    for key, row in truth.items():
        if str(row["modified_at"]) > watermark:
            dest[key] = row  # upsert by key
    deleted = {int(e["order_id"]) for e in t1 if e["op"] == "D"}  # type: ignore[call-overload,union-attr]
    ghosts = set(dest) - set(truth)
    assert ghosts == deleted, "watermark copy must keep deleted rows as ghosts"
    assert len(ghosts) == ctx["manifest"]["t1_deletes"]  # type: ignore[index]
    appended = len(t0) + len(
        [k for k, r in truth.items() if str(r["modified_at"]) > watermark]
    )  # type: ignore[arg-type]
    assert appended > len(truth), "append mode duplicates updated rows"
    full = dict(truth)  # full copy: replace everything
    assert full == truth and not (set(full) - set(truth))


def a_cdc_sql(ctx: Ctx) -> None:
    t0, t1 = ctx["t0"], ctx["t1"]
    truth = source_truth(t0, t1)  # type: ignore[arg-type]
    dest = {int(r["order_id"]): strip(r) for r in t0}  # type: ignore[call-overload,union-attr]
    net = net_changes(t1)  # type: ignore[arg-type]
    apply_cdc(dest, net)
    assert dest == truth, "CDC destination must equal source truth (deletes included)"
    m = ctx["manifest"]
    assert len(t1) == m["t1_events"]  # type: ignore[arg-type,index]
    assert len(net) == m["t1_update_keys"] + m["t1_deletes"] + m["t1_inserts"]  # type: ignore[index]
    assert plan_mode({"orders": True, "refs": True}) == "cdc"
    assert plan_mode({"orders": True, "refs": False}) == "watermark", (
        "mixed -> watermark"
    )


def a_cdc_oracle(ctx: Ctx) -> None:
    a_cdc_sql(ctx)
    caps = ctx["caps"]
    assert check_write_method(caps, "oracle", "cdc")  # type: ignore[arg-type]
    assert not check_write_method(caps, "oracle", "scd2"), (
        "SCD2 unsupported for Oracle CDC"
    )


def _source_cdc(ctx: Ctx, source: str) -> None:
    assert check_write_method(ctx["caps"], source, "cdc")  # type: ignore[arg-type]
    t0, t1 = ctx["t0"], ctx["t1"]
    dest = {int(r["order_id"]): strip(r) for r in t0}  # type: ignore[call-overload,union-attr]
    apply_cdc(dest, net_changes(t1))  # type: ignore[arg-type]
    assert dest == source_truth(t0, t1)  # type: ignore[arg-type]


def a_cdc_snowflake(ctx: Ctx) -> None:
    _source_cdc(ctx, "snowflake")


def a_cdc_bigquery(ctx: Ctx) -> None:
    _source_cdc(ctx, "bigquery")


def a_cdc_sap(ctx: Ctx) -> None:
    _source_cdc(ctx, "sap-datasphere")
    good = {
        "group_delta": "None",
        "format": "Parquet",
        "load_type": "Initial and Delta",
    }

    def valid(cfg: dict[str, str]) -> bool:
        return cfg == good

    assert valid(good)
    assert not valid({**good, "group_delta": "Group by Day"}), (
        "Group Delta must be None"
    )
    assert not valid({**good, "format": "CSV"}), "replication flow must write Parquet"
    assert not valid({**good, "load_type": "Initial"}), (
        "load type must be Initial and Delta"
    )


def build_scd2(t0: list[Row], net: dict[int, Row]) -> list[Row]:
    """History table with Valid_From / Valid_To / Is_Current and soft deletes."""
    hist: list[Row] = [
        {
            **strip(r),
            "Valid_From": r["modified_at"],
            "Valid_To": None,
            "Is_Current": True,
        }
        for r in t0
    ]
    current = {int(r["order_id"]): r for r in hist if r["Is_Current"]}  # type: ignore[call-overload]
    for key, ev in net.items():
        old = current.get(key)
        if old is not None:
            old["Valid_To"], old["Is_Current"] = ev["modified_at"], False
            current.pop(key)
        if ev["op"] != "D":
            row: Row = {
                **strip(ev),
                "Valid_From": ev["modified_at"],
                "Valid_To": None,
                "Is_Current": True,
            }
            hist.append(row)
            current[key] = row
    return hist


def a_scd2(ctx: Ctx) -> None:
    t0, t1 = ctx["t0"], ctx["t1"]
    hist = build_scd2(t0, net_changes(t1))  # type: ignore[arg-type]
    truth = source_truth(t0, t1)  # type: ignore[arg-type]
    m = ctx["manifest"]
    cur = [r for r in hist if r["Is_Current"]]
    assert len(cur) == len(truth)
    per_key: dict[int, int] = {}
    for r in cur:
        per_key[int(r["order_id"])] = per_key.get(int(r["order_id"]), 0) + 1  # type: ignore[call-overload]
    assert max(per_key.values()) == 1, "one current row per key"
    assert len(hist) == m["base_rows"] + m["t1_update_keys"] + m["t1_inserts"]  # type: ignore[index,operator]
    closed = [r for r in hist if not r["Is_Current"]]
    assert len(closed) == m["t1_update_keys"] + m["t1_deletes"]  # type: ignore[index,operator]
    deleted = {int(e["order_id"]) for e in t1 if e["op"] == "D"}  # type: ignore[call-overload,union-attr]
    assert not deleted & {int(r["order_id"]) for r in cur}, (
        "soft-deleted keys have no current row"
    )  # type: ignore[call-overload]
    assert not check_write_method(ctx["caps"], "oracle", "scd2")  # type: ignore[arg-type]


def a_audit(ctx: Ctx) -> None:
    t0 = ctx["t0"]
    dest = [
        {
            **strip(r),
            AUDIT_COLUMNS[0]: "run-0001",
            AUDIT_COLUMNS[1]: "2026-12-01T01:00:00Z",
        }
        for r in t0  # type: ignore[union-attr]
    ]
    assert all(r[AUDIT_COLUMNS[0]] and r[AUDIT_COLUMNS[1]] for r in dest)
    assert set(dest[0]) == set(strip(t0[0])) | set(AUDIT_COLUMNS)  # type: ignore[index]


def a_staging(ctx: Ctx) -> None:
    t0, t1 = ctx["t0"], ctx["t1"]
    dest = {int(r["order_id"]): strip(r) for r in t0}  # type: ignore[call-overload,union-attr]
    before = dict(dest)
    staging = net_changes(t1)  # type: ignore[arg-type]

    def commit(fail: bool) -> None:
        trial = dict(dest)
        apply_cdc(trial, staging)
        if fail:
            raise RuntimeError("injected commit failure")
        dest.clear()
        dest.update(trial)

    with contextlib.suppress(RuntimeError):
        commit(fail=True)
    assert dest == before and staging, (
        "failed commit leaves destination untouched, staging kept"
    )
    commit(fail=False)
    assert dest == source_truth(t0, t1)  # type: ignore[arg-type]


def a_destination_cdf(ctx: Ctx) -> None:
    t0, t1 = ctx["t0"], ctx["t1"]
    dest = {int(r["order_id"]): strip(r) for r in t0}  # type: ignore[call-overload,union-attr]
    feed: list[tuple[str, int]] = []
    for key, ev in net_changes(t1).items():  # type: ignore[arg-type]
        if ev["op"] == "I":
            feed.append(("insert", key))
        elif ev["op"] == "D":
            feed.append(("delete", key))
        else:
            feed += [("update_preimage", key), ("update_postimage", key)]
        assert (key in dest) == (ev["op"] != "I")
    counts = {t: sum(1 for c, _ in feed if c == t) for t in {c for c, _ in feed}}
    m = ctx["manifest"]
    assert counts == {
        "insert": m["t1_inserts"],  # type: ignore[index]
        "delete": m["t1_deletes"],  # type: ignore[index]
        "update_preimage": m["t1_update_keys"],  # type: ignore[index]
        "update_postimage": m["t1_update_keys"],  # type: ignore[index]
    }


def a_monitoring(ctx: Ctx) -> None:
    net = net_changes(ctx["t1"])  # type: ignore[arg-type]
    log = [
        {
            "run_id": "run-0001",
            "status": "Succeeded",
            "rows_read": len(ctx["t0"]),
            "rows_written": len(ctx["t0"]),
        },  # type: ignore[arg-type]
        {
            "run_id": "run-0002",
            "status": "Succeeded",
            "rows_read": len(net),
            "rows_written": len(net),
        },
    ]
    assert sum(int(r["rows_written"]) for r in log) == len(ctx["t0"]) + len(net)  # type: ignore[arg-type,call-overload]
    assert all(r["status"] == "Succeeded" for r in log)


def a_partitioning(ctx: Ctx) -> None:
    keys = sorted(int(r["order_id"]) for r in ctx["t0"])  # type: ignore[call-overload,union-attr]
    n = 4
    lo, hi = keys[0], keys[-1] + 1
    width = -(-(hi - lo) // n)
    ranges = [(lo + i * width, min(lo + (i + 1) * width, hi)) for i in range(n)]
    buckets = [[k for k in keys if a <= k < b] for a, b in ranges]
    assert sum(len(b) for b in buckets) == len(keys), "partitions cover every row once"
    assert all(ranges[i][1] == ranges[i + 1][0] for i in range(n - 1)), (
        "no gaps or overlaps"
    )
    caps = ctx["caps"]
    assert check_write_method(caps, "azure-sql-or-sql-server", "watermark")  # type: ignore[arg-type]


def a_eventstream(ctx: Ctx) -> None:
    net = net_changes(ctx["t1"])  # type: ignore[arg-type]
    names = {"I": "inserted", "U": "updated", "D": "deleted"}
    envelope = [
        {"seq": i, "table": "orders", "change": names[str(ev["op"])], "key": key}
        for i, (key, ev) in enumerate(
            sorted(net.items(), key=lambda kv: int(kv[1]["lsn"])), 1
        )  # type: ignore[call-overload]
    ]
    assert len(envelope) == len(net)
    assert [e["seq"] for e in envelope] == sorted(e["seq"] for e in envelope)  # type: ignore[type-var]
    assert {e["change"] for e in envelope} == {"inserted", "updated", "deleted"}


def a_lakehouse_upsert(ctx: Ctx) -> None:
    t0, t1, t2 = ctx["t0"], ctx["t1"], ctx["t2"]
    dest = {int(r["order_id"]): strip(r) for r in t0}  # type: ignore[call-overload,union-attr]
    net = net_changes(t1)  # type: ignore[arg-type]
    apply_cdc(dest, net)
    snapshot = dict(dest)
    apply_cdc(dest, net)  # idempotent re-run
    assert dest == snapshot, "upsert re-run must not duplicate or change rows"
    apply_cdc(dest, net_changes(t2))  # type: ignore[arg-type]
    columns = set().union(*(r.keys() for r in dest.values()))
    assert "channel" in columns, "new source column appears once rows carrying it land"
    legacy = [r for k, r in dest.items() if k <= 200]
    assert all("channel" not in r for r in legacy), (
        "older rows lack the column (null in a table)"
    )


def a_connectors(ctx: Ctx) -> None:
    caps = ctx["caps"]
    assert check_write_method(caps, "postgresql", "full")  # type: ignore[arg-type]
    assert check_write_method(caps, "postgresql", "watermark")  # type: ignore[arg-type]
    assert not check_write_method(caps, "postgresql", "cdc"), (
        "PostgreSQL: full and watermark only"
    )
    folders = ["landing/2026/12/01", "landing/2026/12/02", "archive/2025/01"]
    selected = [f for f in folders if f.startswith("landing/")]
    assert selected == folders[:2], "multi-folder selection picks only included folders"


def a_operations(ctx: Ctx) -> None:
    start = datetime(2026, 12, 4, 8, 0)
    end = datetime(2026, 12, 4, 12, 0)
    interval = timedelta(minutes=60)
    runs, t = [], start
    while t <= end and len(runs) < 100:  # bounded
        runs.append(t)
        t += interval
    assert len(runs) == 5, "hourly schedule over four hours yields five runs"
    payload = {"enabled": True, "configuration": {"type": "Cron", "interval": 60}}
    assert json.loads(json.dumps(payload))["configuration"]["interval"] == 60


ASSERTIONS: dict[str, Callable[[Ctx], None]] = {
    "dm-copyjob-full-and-watermark": a_full_and_watermark,
    "dm-copyjob-cdc-azure-sql-sqlserver": a_cdc_sql,
    "dm-copyjob-cdc-oracle": a_cdc_oracle,
    "dm-copyjob-cdc-snowflake": a_cdc_snowflake,
    "dm-copyjob-cdc-bigquery": a_cdc_bigquery,
    "dm-copyjob-cdc-sap-datasphere": a_cdc_sap,
    "dm-copyjob-scd2": a_scd2,
    "dm-copyjob-audit-columns": a_audit,
    "dm-copyjob-custom-staging": a_staging,
    "dm-copyjob-destination-cdf": a_destination_cdf,
    "dm-copyjob-workspace-monitoring": a_monitoring,
    "dm-copyjob-auto-partitioning": a_partitioning,
    "dm-copyjob-eventstream-integration": a_eventstream,
    "dm-copyjob-lakehouse-upsert": a_lakehouse_upsert,
    "dm-copyjob-connectors-multifolder-sharepoint-pg": a_connectors,
    "dm-copyjob-operations-schedules-gateway-cicd": a_operations,
}


def load_ctx(inputs: Path) -> Ctx:
    """Load generated inputs; exit 2 with guidance when they are missing."""
    needed = [
        "orders_t0.csv",
        "changes_t1.csv",
        "changes_t2.csv",
        "manifest.json",
        "connector_capabilities.json",
    ]
    missing = [n for n in needed if not (inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {inputs}: {', '.join(missing)}. "
            "Run generate_sample_inputs.py first.\n"
        )
        raise SystemExit(2)
    return {
        "t0": load_csv(inputs / "orders_t0.csv"),
        "t1": load_csv(inputs / "changes_t1.csv"),
        "t2": load_csv(inputs / "changes_t2.csv"),
        "manifest": json.loads((inputs / "manifest.json").read_text(encoding="utf-8")),
        "caps": json.loads(
            (inputs / "connector_capabilities.json").read_text(encoding="utf-8")
        ),
    }


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 01).")
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    ctx = load_ctx(args.inputs)
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)")
    failures = 0
    for row_id in ROW_IDS:
        try:
            ASSERTIONS[row_id](ctx)
            print(f"PASS  {row_id}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {row_id}: {exc}")
    print(f"{len(ROW_IDS) - failures}/{len(ROW_IDS)} local assertions passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
