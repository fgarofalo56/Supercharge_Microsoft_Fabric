"""Deterministic synthetic inputs for the Copy job demo (group 01).

Scenario: a synthetic retail ``orders`` table is copied to a lakehouse. The
generator writes an initial snapshot (t0) and two change batches (t1: inserts,
updates, deletes; t2: a source schema change that adds a ``channel`` column).

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/generate_sample_inputs.py --out <output-dir>

Output is deterministic for a given seed and salt. Store identifiers are hashed
with ``FABRIC_POC_HASH_SALT``; no personal data is generated. Nothing here makes
a network call.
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

SEED = 20261204
SALT_ENV = "FABRIC_POC_HASH_SALT"
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
BASE_ROWS = 200
N_UPDATE_KEYS = 30
N_EXTRA_UPDATES = 3  # keys updated twice in the same batch (net-change coalescing)
N_DELETES = 10
N_INSERTS_T1 = 20
N_INSERTS_T2 = 5

# Capability table transcribed from the coverage matrix restrictions column
# (docs/validation/fabric-capability-coverage.yaml, verified 2026-12-04).
# scd2=None means the matrix does not list SCD2 for that source.
CONNECTOR_CAPABILITIES: dict[str, dict[str, bool | None]] = {
    "azure-sql-or-sql-server": {
        "full": True,
        "watermark": True,
        "cdc": True,
        "scd2": True,
    },
    "oracle": {"full": True, "watermark": True, "cdc": True, "scd2": False},
    "snowflake": {"full": True, "watermark": True, "cdc": True, "scd2": True},
    "bigquery": {"full": True, "watermark": True, "cdc": True, "scd2": True},
    "sap-datasphere": {"full": True, "watermark": True, "cdc": True, "scd2": None},
    "postgresql": {"full": True, "watermark": True, "cdc": False, "scd2": False},
}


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
    """Salted SHA-256, truncated; used for store identifiers."""
    return hashlib.sha256(f"{salt}:{value}".encode()).hexdigest()[:16]


def stamp(batch: int, offset: int) -> str:
    """Deterministic UTC timestamp: batch N is day N+1, offset in seconds."""
    return f"2026-12-{1 + batch:02d}T00:{offset // 60:02d}:{offset % 60:02d}Z"


def build(
    seed: int = SEED, salt: str | None = None
) -> dict[str, list[dict[str, object]]]:
    """Build all synthetic tables as lists of dict rows."""
    salt = salt if salt is not None else require_salt()
    rng = random.Random(seed)
    stores = [hash_id(f"STORE-{i:03d}", salt) for i in range(1, 9)]
    statuses = ["open", "packed", "shipped"]

    def new_row(order_id: int, batch: int, offset: int) -> dict[str, object]:
        return {
            "order_id": order_id,
            "store_hash": rng.choice(stores),
            "sku": f"SKU-{rng.randint(1, 40):04d}",
            "qty": rng.randint(1, 20),
            "unit_price_cents": rng.randint(199, 9999),
            "status": rng.choice(statuses),
            "modified_at": stamp(batch, offset),
        }

    t0 = [new_row(i, 0, i) for i in range(1, BASE_ROWS + 1)]
    keys = list(range(1, BASE_ROWS + 1))
    rng.shuffle(keys)
    update_keys = keys[:N_UPDATE_KEYS]
    delete_keys = keys[N_UPDATE_KEYS : N_UPDATE_KEYS + N_DELETES]
    twice = update_keys[:N_EXTRA_UPDATES]

    t1: list[dict[str, object]] = []
    state = {int(r["order_id"]): r for r in t0}  # type: ignore[call-overload]
    offset = 0

    def emit(op: str, row: dict[str, object]) -> None:
        t1.append({"lsn": len(t1) + 1, "op": op, **row})

    for k in update_keys + twice:
        offset += 1
        row = dict(state[k])
        row["qty"] = rng.randint(21, 40)
        row["status"] = rng.choice(statuses)
        row["modified_at"] = stamp(1, offset)
        state[k] = row
        emit("U", row)
    for k in delete_keys:
        offset += 1
        row = dict(state[k])
        row["modified_at"] = stamp(1, offset)
        emit("D", row)
    for k in range(BASE_ROWS + 1, BASE_ROWS + N_INSERTS_T1 + 1):
        offset += 1
        emit("I", new_row(k, 1, offset))

    t2: list[dict[str, object]] = []
    channels = ["store", "web", "app"]
    first = BASE_ROWS + N_INSERTS_T1 + 1
    for n, k in enumerate(range(first, first + N_INSERTS_T2), 1):
        row = new_row(k, 2, n)
        row["channel"] = rng.choice(channels)
        t2.append({"lsn": 100 + n, "op": "I", **row})

    manifest = {
        "table": "orders",
        "base_rows": len(t0),
        "t1_events": len(t1),
        "t1_inserts": N_INSERTS_T1,
        "t1_update_events": N_UPDATE_KEYS + N_EXTRA_UPDATES,
        "t1_update_keys": N_UPDATE_KEYS,
        "t1_deletes": N_DELETES,
        "t2_inserts": len(t2),
        "t2_new_column": "channel",
    }
    return {"orders_t0": t0, "changes_t1": t1, "changes_t2": t2, "manifest": [manifest]}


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
    for name in ("orders_t0", "changes_t1", "changes_t2"):
        path = out / f"{name}.csv"
        write_csv(path, data[name])
        written.append(path)
    manifest = out / "manifest.json"
    manifest.write_text(
        json.dumps(data["manifest"][0], indent=2) + "\n", encoding="utf-8"
    )
    caps = out / "connector_capabilities.json"
    caps.write_text(
        json.dumps(CONNECTOR_CAPABILITIES, indent=2) + "\n", encoding="utf-8"
    )
    written += [manifest, caps]
    return written


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Generate synthetic Copy job inputs.")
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
