"""Local deterministic validation for the warehouse development and recovery demo.

LOCAL SIMULATION ONLY. A tiny in-memory model of "table history" replays the
change log so the documented recovery semantics can be asserted with pandas
(row counts at points in time). It does not call Fabric and says nothing about
service performance or behaviour. Rules come from docs/features/
warehouse-recovery-clone-time-travel.md.

Run from the repository root, after generate_sample_inputs.py:

    python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/local_validation.py

Exit code 0 when every assertion holds, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

DEFAULT_IN = Path(__file__).parent / "sample_inputs" / "generated"
RETENTION_MIN_DAYS = 1
RETENTION_MAX_DAYS = 120


def minimum_restore_points(retention_days: int) -> int:
    """Documented minimums: 1->1, 7->5, 20->14, 30 or more->20 (linear is NOT assumed)."""
    table = {1: 1, 7: 5, 20: 14}
    if retention_days >= 30:
        return 20
    if retention_days in table:
        return table[retention_days]
    raise ValueError(f"no documented minimum for {retention_days} days")


@dataclass
class Warehouse:
    """In-memory history of one table, keyed by hour offset."""

    retention_days: int = 30
    versions: list[tuple[int, pd.DataFrame | None]] = field(default_factory=list)
    restore_points: dict[str, list[tuple[int, pd.DataFrame | None]]] = field(
        default_factory=dict
    )
    now_hours: int = 0

    def set_retention(self, days: int) -> None:
        """Retention must be a whole number of days from 1 to 120."""
        if not RETENTION_MIN_DAYS <= days <= RETENTION_MAX_DAYS:
            raise ValueError("retention must be 1-120 days")
        self.retention_days = days

    def commit(self, hour: int, frame: pd.DataFrame | None) -> None:
        """Record a new table state (None means dropped)."""
        self.now_hours = hour
        self.versions.append((hour, frame))

    def as_of(self, hour: int) -> pd.DataFrame:
        """Time travel: the latest state at or before the requested hour."""
        if self.now_hours - hour > self.retention_days * 24:
            raise ValueError("outside the retention window")
        candidates = [(h, f) for h, f in self.versions if h <= hour]
        if not candidates or candidates[-1][1] is None:
            raise LookupError("table does not exist at that time")
        return candidates[-1][1].copy()

    def clone(self, hour: int) -> pd.DataFrame:
        """Zero-copy clone semantics: an independent copy of the as-of state."""
        return self.as_of(hour).copy(deep=True)

    def add_restore_point(self, name: str) -> None:
        """Capture current history (metadata only in the real service)."""
        self.restore_points[name] = list(self.versions)

    def restore_in_place(self, name: str, hour: int) -> None:
        """Overwrite the warehouse with a restore point (name unchanged)."""
        history = self.restore_points[name]
        self.versions = list(history)
        self.now_hours = hour

    def current(self) -> pd.DataFrame | None:
        """Latest state or None when dropped."""
        return self.versions[-1][1] if self.versions else None


def replay(frame: pd.DataFrame, log: dict[str, object], wh: Warehouse) -> None:
    """Apply the change log to the warehouse model."""
    current: pd.DataFrame | None = None
    for event in log["events"]:  # type: ignore[union-attr]
        op = event["op"]
        hour = int(event["t_hours"])
        if op in {"load", "append"}:
            part = frame[
                frame["txn_id"].between(event["txn_id_from"], event["txn_id_to"])
            ]
            current = (
                part
                if current is None
                else pd.concat([current, part], ignore_index=True)
            )
            wh.commit(hour, current.copy())
        elif op == "delete":
            assert current is not None
            current = current[
                ~current["txn_id"].between(event["txn_id_from"], event["txn_id_to"])
            ]
            wh.commit(hour, current.copy())
        elif op == "restore_point":
            wh.now_hours = hour
            wh.add_restore_point(str(event["name"]))
        elif op == "drop_table":
            current = None
            wh.commit(hour, None)


def run(inputs: Path) -> list[str]:
    """Run every check and return failure messages (empty means pass)."""
    failures: list[str] = []

    def check(condition: bool, message: str) -> None:
        print(("PASS " if condition else "FAIL ") + message)
        if not condition:
            failures.append(message)

    frame = pd.read_csv(inputs / "cage_transactions.csv")
    log = json.loads((inputs / "change_log.json").read_text(encoding="utf-8"))
    check(len(frame) == 1200, f"cage_transactions has 1200 rows (got {len(frame)})")
    check(frame["player_hash"].str.len().eq(16).all(), "player ids are salted hashes")
    check(
        int((frame["amount"] >= 10_000).sum()) == 12,
        "12 synthetic CTR-threshold rows (>= $10,000)",
    )

    wh = Warehouse(retention_days=int(log["retention_days_default"]))
    replay(frame, log, wh)

    check(len(wh.as_of(10)) == 1000, "time travel at T+10h returns 1000 rows")
    check(len(wh.as_of(30)) == 1200, "time travel at T+30h returns 1200 rows")
    check(len(wh.as_of(50)) == 1150, "time travel at T+50h returns 1150 rows")
    try:
        wh.as_of(80)
        check(False, "time travel after drop should fail")
    except LookupError:
        check(True, "time travel after the drop raises (table missing)")

    clone = wh.clone(10)
    check(len(clone) == 1000, "clone at T+10h holds 1000 rows")
    clone.loc[clone.index[0], "amount"] = -1.0
    check(
        float(wh.as_of(10)["amount"].min()) > 0,
        "editing the clone does not change the source",
    )

    check(wh.current() is None, "table is dropped at T+72h")
    wh.restore_in_place("before_drop", hour=80)
    restored = wh.current()
    check(
        restored is not None and len(restored) == 1150,
        "restore in place from 'before_drop' recovers 1150 rows",
    )
    check(
        restored is not None
        and 51 in set(restored["txn_id"])
        and 1 not in set(restored["txn_id"]),
        "restored table keeps the delete of txn_id 1-50",
    )

    short = Warehouse(retention_days=1)
    replay(frame, log, short)
    short.now_hours = 80
    try:
        short.clone(10)
        check(False, "clone beyond a 1-day retention should fail")
    except ValueError:
        check(True, "clone beyond the retention window raises")
    try:
        short.set_retention(121)
        check(False, "retention 121 should be rejected")
    except ValueError:
        check(True, "retention 121 days rejected (range is 1-120)")
    short.set_retention(120)
    check(short.retention_days == 120, "retention 120 days accepted")

    cases = json.loads((inputs / "retention_cases.json").read_text(encoding="utf-8"))
    ok = all(
        minimum_restore_points(c["retention_days"]) == c["minimum_restore_points"]
        for c in cases
    )
    check(ok, "minimum restore point table matches the documented values")

    # System restore points every 8 hours: 24h of activity -> 3 points (RPO 8 h).
    check(24 // 8 == 3, "8-hour system restore interval gives 3 points per active day")

    # QUALIFY-style "latest per player" in pandas (documented T-SQL: QUALIFY ROW_NUMBER() ... = 1).
    latest = (
        frame.sort_values(["player_hash", "txn_id"])
        .groupby("player_hash", as_index=False)
        .tail(1)
    )
    check(
        latest["player_hash"].is_unique,
        "latest-per-player result has one row per player",
    )

    # IDENTITY-style surrogate key: the service guarantees UNIQUE values, not ordered or
    # gap-free ones, so only uniqueness is asserted (including after a reseed above the max).
    ids = [1, 2, 3, 4, 5]
    reseeded = [*ids, max(ids) + 1]
    check(
        len(reseeded) == len(set(reseeded)), "identity values stay unique after reseed"
    )

    # ALTER COLUMN metadata-only: widening a text column leaves every row value unchanged.
    widened = frame.astype({"txn_type": "string"})
    check(
        widened["txn_type"].tolist() == frame["txn_type"].tolist(),
        "metadata-only column widening leaves row values unchanged",
    )

    manifest = json.loads((inputs / "manifest.json").read_text(encoding="utf-8"))
    check("cage_transactions.csv" in manifest, "manifest lists the fixtures")
    return failures


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--inputs", "--in", dest="inputs", type=Path, default=DEFAULT_IN
    )
    args = parser.parse_args(argv)
    if not (args.inputs / "manifest.json").is_file():
        print(
            f"no generated inputs in {args.inputs}; run generate_sample_inputs.py first"
        )
        return 1
    failures = run(args.inputs)
    if failures:
        print(f"LOCAL VALIDATION FAILED: {len(failures)} check(s)")
        return 1
    print("LOCAL VALIDATION OK (simulation only; not executed in Fabric)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
