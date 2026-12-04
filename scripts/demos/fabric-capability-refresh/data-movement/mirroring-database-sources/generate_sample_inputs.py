"""Deterministic synthetic inputs for the database-mirroring demo (group 02).

Scenario: a synthetic payments ``transactions`` table in an operational database
is mirrored for fraud analytics. The generator writes an initial snapshot, an
ordered change feed (insert/update/delete plus a mid-stream schema change), a
synthetic source catalog (to exercise table-limit, primary-key and name-length
checks), two view definitions with refresh timestamps, and a role map.

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/generate_sample_inputs.py --out <output-dir>

Account identifiers are salted hashes of synthetic ids; no personal or card data
is generated. Nothing here makes a network call.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import sys
from pathlib import Path

SEED = 20261205
SALT_ENV = "FABRIC_POC_HASH_SALT"
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
SNAPSHOT_ROWS = 300
SCHEMA_CHANGE_AFTER_LSN = 40
N_INSERT, N_UPDATE, N_DELETE = 20, 25, 8
STATUSES = ["authorized", "settled", "flagged", "reversed"]
CATEGORIES = ["grocery", "fuel", "travel", "dining", "online"]


def require_salt() -> str:
    """Return the hash salt or exit with a clear message."""
    salt = os.environ.get(SALT_ENV, "")
    if not salt:
        sys.stderr.write(
            f"ERROR: {SALT_ENV} is not set. Export any non-secret demo value, "
            f"for example {SALT_ENV}=<demo-salt>.\n"
        )
        raise SystemExit(2)
    return salt


def hash_id(value: str, salt: str) -> str:
    """Salted SHA-256, truncated."""
    return hashlib.sha256(f"{salt}:{value}".encode()).hexdigest()[:16]


def build(seed: int = SEED, salt: str | None = None) -> dict[str, object]:
    """Build every synthetic input as plain Python structures."""
    salt = salt if salt is not None else require_salt()
    rng = random.Random(seed)
    accounts = [hash_id(f"ACCT-{i:04d}", salt) for i in range(1, 41)]

    def txn(txn_id: int, ts_s: int) -> dict[str, object]:
        return {
            "txn_id": txn_id,
            "account_hash": rng.choice(accounts),
            "amount_cents": rng.randint(100, 250000),
            "status": rng.choice(STATUSES[:2]),
            "ts": f"2026-12-04T{ts_s // 3600:02d}:{ts_s % 3600 // 60:02d}:{ts_s % 60:02d}Z",
        }

    snapshot = [txn(i, i) for i in range(1, SNAPSHOT_ROWS + 1)]
    state = {int(r["txn_id"]): r for r in snapshot}  # type: ignore[call-overload]
    ids = list(state)
    rng.shuffle(ids)
    update_ids = ids[:N_UPDATE]
    delete_ids = ids[N_UPDATE : N_UPDATE + N_DELETE]
    next_id = SNAPSHOT_ROWS + 1

    plan: list[tuple[str, int]] = []
    plan += [("I", next_id + i) for i in range(N_INSERT)]
    plan += [("U", k) for k in update_ids]
    plan += [("D", k) for k in delete_ids]
    rng.shuffle(plan)
    # An update after a delete of the same key would be invalid; keep sets disjoint (they are).

    feed: list[dict[str, object]] = []
    for lsn, (op, key) in enumerate(plan, 1):
        commit_ms = 1_000 * (3600 + lsn * 7)
        if op == "I":
            row = txn(key, 3600 + lsn * 7)
        else:
            row = dict(state.get(key, {"txn_id": key}))
            if op == "U":
                row["status"] = rng.choice(STATUSES)
                row["amount_cents"] = rng.randint(100, 250000)
        if lsn > SCHEMA_CHANGE_AFTER_LSN and op != "D":
            row["merchant_category"] = rng.choice(CATEGORIES)
        state[key] = row if op != "D" else state.get(key, row)
        feed.append(
            {
                "lsn": lsn,
                "op": op,
                **row,
                "commit_ms": commit_ms,
                "apply_ms": commit_ms + rng.randint(800, 9000),
            }
        )

    tables = [
        {"name": n, "has_pk": True}
        for n in [
            "transactions",
            "accounts_dim",
            "merchants_dim",
            "chargebacks",
            "fraud_labels",
            "device_events",
            "rules_catalog",
            "alerts",
            "case_notes_ref",
            "limits",
        ]
    ]
    tables.append({"name": "audit_log_heap", "has_pk": False})
    tables.append({"name": "ledger_adjustments_for_prior_year_q4", "has_pk": True})

    views = [
        {
            "name": "v_flagged_by_day",
            "kind": "view",
            "refreshed_hour": 0,
            "complex_nested": False,
        },
        {
            "name": "mv_account_exposure",
            "kind": "materialized",
            "refreshed_hour": 0,
            "complex_nested": False,
        },
        {
            "name": "v_nested_subquery_report",
            "kind": "view",
            "refreshed_hour": 0,
            "complex_nested": True,
        },
    ]
    roles = {
        "FRAUD_ANALYST": ["transactions", "alerts"],
        "AUDITOR": ["transactions", "audit_log_heap"],
        "READONLY_NONE": [],
    }
    manifest = {
        "snapshot_rows": len(snapshot),
        "feed_events": len(feed),
        "inserts": N_INSERT,
        "updates": N_UPDATE,
        "deletes": N_DELETE,
        "schema_change_after_lsn": SCHEMA_CHANGE_AFTER_LSN,
        "tables": len(tables),
    }
    return {
        "snapshot": snapshot,
        "feed": feed,
        "tables": tables,
        "views": views,
        "roles": roles,
        "manifest": manifest,
    }


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    """Write rows to CSV with a stable column order."""
    columns: list[str] = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_all(out: Path, seed: int = SEED) -> list[Path]:
    """Generate every input file under ``out`` and return the paths written."""
    data = build(seed)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name in ("snapshot", "feed"):
        path = out / f"{name}.csv"
        write_csv(path, data[name])  # type: ignore[arg-type]
        written.append(path)
    for name in ("tables", "views", "roles", "manifest"):
        path = out / f"{name}.json"
        path.write_text(json.dumps(data[name], indent=2) + "\n", encoding="utf-8")
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Generate synthetic mirroring inputs.")
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help="output directory"
    )
    parser.add_argument("--seed", type=int, default=SEED, help="PRNG seed")
    args = parser.parse_args(argv)
    for path in write_all(args.out, args.seed):
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
