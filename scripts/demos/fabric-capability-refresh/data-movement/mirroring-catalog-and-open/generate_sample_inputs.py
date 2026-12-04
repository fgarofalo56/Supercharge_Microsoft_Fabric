"""Deterministic synthetic inputs for the catalog / open mirroring demo (group 03).

Scenario: a fraud-analytics team exposes external lakehouse catalogs through
mirrored catalogs (metadata only) and lands its own change records through an
open-mirroring landing zone. The generator writes:

* ``catalog_tree.json`` - synthetic catalogs/schemas/tables with formats and kinds;
* ``catalog_events.json`` - metadata changes to replay (schema/table add/remove);
* ``landing_zone/Transactions/`` - a format-faithful landing-zone folder
  (``_metadata.json``, 20-digit sequential file names, ``__rowMarker__`` as the
  final column). Data files are **CSV stand-ins**; a real landing zone needs
  Parquet (or documented delimited text with column types in ``_metadata.json``);
* ``monitor_logs.csv`` - synthetic Azure-Monitor-style log rows;
* ``manifest.json`` - expected counts.

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/generate_sample_inputs.py --out <output-dir>

No personal data is generated and nothing here makes a network call.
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

SEED = 20261206
SALT_ENV = "FABRIC_POC_HASH_SALT"
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
INITIAL_ROWS = 100
CATEGORIES = ["Audit", "Request", "Throttle", "Error"]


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


def catalog_tree() -> dict[str, object]:
    """Synthetic catalogs; ``kind``/``format`` drive the visibility rules."""

    def t(name: str, fmt: str = "delta", kind: str = "table") -> dict[str, str]:
        return {"name": name, "format": fmt, "kind": kind}

    return {
        "databricks_main": {
            "retail_raw": [
                t("customers"),
                t("orders"),
                t("ext_csv_feed", "csv", "external"),
                t("v_orders", "delta", "view"),
            ],
            "retail_secure": [
                t("orders_by_region", "delta", "view"),
                t("revenue_metrics", "delta", "metric_view"),
            ],
            "retail_curated": [t("fact_sales"), t("dim_product")],
        },
        "aws_glue_demo": {
            "payments": [t("txn_events", "iceberg"), t("chargebacks", "iceberg")],
            "risk": [t("scores", "iceberg")],
        },
        "dremio_demo": {"fraud": [t("alerts", "iceberg"), t("cases", "iceberg")]},
        "google_demo": {"ledger": [t("postings", "iceberg"), t("accounts", "iceberg")]},
    }


def catalog_events() -> list[dict[str, str]]:
    """Metadata changes replayed by the local auto-sync simulation."""
    return [
        {
            "catalog": "databricks_main",
            "action": "add_table",
            "schema": "retail_curated",
            "table": "fact_returns",
            "format": "delta",
            "kind": "table",
        },
        {
            "catalog": "databricks_main",
            "action": "remove_table",
            "schema": "retail_raw",
            "table": "orders",
        },
        {"catalog": "databricks_main", "action": "add_schema", "schema": "retail_ml"},
        {
            "catalog": "aws_glue_demo",
            "action": "add_table",
            "schema": "payments",
            "table": "refunds",
            "format": "iceberg",
            "kind": "table",
        },
        {"catalog": "aws_glue_demo", "action": "remove_schema", "schema": "risk"},
    ]


def landing_zone(rng: random.Random, salt: str) -> dict[str, list[dict[str, object]]]:
    """Return ordered landing-zone files (name -> rows)."""
    accounts = [hash_id(f"ACCT-{i:03d}", salt) for i in range(1, 21)]

    def row(txn_id: int, amount: int | None = None) -> dict[str, object]:
        return {
            "txn_id": txn_id,
            "account_hash": rng.choice(accounts),
            "amount_cents": amount if amount is not None else rng.randint(100, 90000),
        }

    initial = [
        row(i) for i in range(1, INITIAL_ROWS + 1)
    ]  # no __rowMarker__: all inserts
    f2: list[dict[str, object]] = []
    for i in range(101, 106):  # 5 inserts
        f2.append({**row(i), "__rowMarker__": 0})
    for i in (3, 7, 11):  # 3 updates (full row data required)
        f2.append({**row(i, 777_00), "__rowMarker__": 1})
    f2.append(
        {**row(3, 888_00), "__rowMarker__": 1}
    )  # same key updated twice: order matters
    for i in (20, 21):  # 2 deletes
        f2.append(
            {
                "txn_id": i,
                "account_hash": None,
                "amount_cents": None,
                "__rowMarker__": 2,
            }
        )
    f2.append({**row(500, 1_00), "__rowMarker__": 4})  # upsert on missing key -> insert
    f2.append(
        {**row(5, 999_00), "__rowMarker__": 4}
    )  # upsert on existing key -> update
    f2.append(
        {"txn_id": 9999, "account_hash": None, "amount_cents": None, "__rowMarker__": 2}
    )  # delete missing: no change
    f3: list[dict[str, object]] = [
        {
            "txn_id": 30,
            "account_hash": None,
            "amount_cents": None,
            "__rowMarker__": 2,
        },  # key change = delete + insert
        {**row(1030, 123_00), "__rowMarker__": 0},
    ]
    return {
        "00000000000000000001": initial,
        "00000000000000000002": f2,
        "00000000000000000003": f3,
    }


def monitor_logs(rng: random.Random) -> list[dict[str, object]]:
    """Synthetic log rows with deterministic durations."""
    rows = []
    for i in range(200):
        rows.append(
            {
                "time": f"2026-12-04T{i // 60:02d}:{i % 60:02d}:00Z",
                "category": rng.choice(CATEGORIES),
                "level": rng.choice(["Info", "Warning", "Error"]),
                "operation": rng.choice(
                    ["mirror.read", "mirror.write", "catalog.sync"]
                ),
                "duration_ms": rng.randint(5, 4000),
            }
        )
    return rows


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    """Write rows to CSV, keeping ``__rowMarker__`` last when present."""
    columns: list[str] = []
    for row in rows:
        for key in row:
            if key not in columns:
                columns.append(key)
    if "__rowMarker__" in columns:
        columns.remove("__rowMarker__")
        columns.append("__rowMarker__")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_all(out: Path, seed: int = SEED) -> list[Path]:
    """Generate every input file under ``out`` and return the paths written."""
    salt = require_salt()
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name, payload in (
        ("catalog_tree.json", catalog_tree()),
        ("catalog_events.json", catalog_events()),
    ):
        path = out / name
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        written.append(path)
    zone = out / "landing_zone" / "Transactions"
    zone.mkdir(parents=True, exist_ok=True)
    meta = zone / "_metadata.json"
    meta.write_text(
        json.dumps({"keyColumns": ["txn_id"]}, indent=2) + "\n", encoding="utf-8"
    )
    written.append(meta)
    files = landing_zone(rng, salt)
    for name, rows in files.items():
        path = zone / f"{name}.csv"
        write_csv(path, rows)
        written.append(path)
    logs = out / "monitor_logs.csv"
    write_csv(logs, monitor_logs(rng))
    written.append(logs)
    manifest = {
        "initial_rows": INITIAL_ROWS,
        "landing_files": len(files),
        "log_rows": 200,
        "expected_final_rows": INITIAL_ROWS
        + 5
        - 2
        + 1
        - 1
        + 1,  # +5 ins, -2 del, +1 upsert-new, -1 key change del, +1 ins
    }
    path = out / "manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    written.append(path)
    return written


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate synthetic catalog/open mirroring inputs."
    )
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
