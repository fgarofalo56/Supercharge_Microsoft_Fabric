"""Generate deterministic synthetic inputs for the warehouse recovery demo.

Scenario: synthetic casino cage transactions (no real players, no PII). The
change log drives a local replay of warehouse history so time travel, clone,
restore points and recovery can be checked without Fabric.

Outputs (written to --out, default ``sample_inputs/generated/``, not committed):

- ``cage_transactions.csv``  1,200 rows with salted-hash player ids
- ``change_log.json``        ordered operations with UTC hour offsets
- ``retention_cases.json``   documented minimum restore point cases
- ``manifest.json``          sha256 of each file

Run from the repository root:

    FABRIC_POC_HASH_SALT=<any-local-string> python scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/generate_sample_inputs.py
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
from pathlib import Path

import pandas as pd

SEED = 6
ROWS = 1200
PLAYERS = 150
CTR_THRESHOLD = 10_000
BASE_UTC = "2026-11-01T00:00:00Z"
TXN_TYPES = ("cash_in", "cash_out", "marker_redeem", "front_money")
DEFAULT_OUT = Path(__file__).parent / "sample_inputs" / "generated"


def hash_id(raw: str, salt: str) -> str:
    """Return the first 16 hex chars of a salted sha256."""
    return hashlib.sha256(f"{salt}:{raw}".encode()).hexdigest()[:16]


def build_transactions(rng: random.Random, salt: str) -> pd.DataFrame:
    """Synthetic cage transactions; a few exceed the $10,000 CTR threshold."""
    players = [hash_id(f"PLAYER-{i:05d}", salt) for i in range(PLAYERS)]
    rows = []
    for txn_id in range(1, ROWS + 1):
        amount = round(rng.choice([rng.uniform(20, 900), rng.uniform(900, 9_900)]), 2)
        if txn_id % 97 == 0:
            amount = round(rng.uniform(CTR_THRESHOLD, 14_000), 2)
        rows.append(
            {
                "txn_id": txn_id,
                "player_hash": rng.choice(players),
                "txn_type": rng.choice(TXN_TYPES),
                "amount": amount,
            }
        )
    return pd.DataFrame(rows)


def change_log() -> dict[str, object]:
    """Ordered operations. Hours are offsets from BASE_UTC."""
    return {
        "base_utc": BASE_UTC,
        "table": "dbo.cage_transactions",
        "events": [
            {"t_hours": 0, "op": "load", "txn_id_from": 1, "txn_id_to": 1000},
            {"t_hours": 24, "op": "append", "txn_id_from": 1001, "txn_id_to": 1200},
            {"t_hours": 48, "op": "delete", "txn_id_from": 1, "txn_id_to": 50},
            {"t_hours": 60, "op": "restore_point", "name": "before_drop"},
            {"t_hours": 72, "op": "drop_table"},
        ],
        "retention_days_default": 30,
        "retention_days_min": 1,
        "retention_days_max": 120,
    }


def retention_cases() -> list[dict[str, int]]:
    """Minimum restore points per retention, from the restore-in-place article."""
    return [
        {"retention_days": 1, "minimum_restore_points": 1},
        {"retention_days": 7, "minimum_restore_points": 5},
        {"retention_days": 20, "minimum_restore_points": 14},
        {"retention_days": 30, "minimum_restore_points": 20},
        {"retention_days": 120, "minimum_restore_points": 20},
    ]


def write_json(path: Path, payload: object) -> None:
    """Write stable, sorted JSON."""
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args(argv)

    salt = os.environ.get("FABRIC_POC_HASH_SALT", "")
    if not salt:
        print("FABRIC_POC_HASH_SALT must be set (any non-empty string for local runs)")
        return 1
    rng = random.Random(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    build_transactions(rng, salt).to_csv(
        args.out / "cage_transactions.csv", index=False, lineterminator="\n"
    )
    write_json(args.out / "change_log.json", change_log())
    write_json(args.out / "retention_cases.json", retention_cases())
    manifest = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(args.out.iterdir())
        if p.is_file() and p.name != "manifest.json"
    }
    write_json(args.out / "manifest.json", manifest)
    total = sum(p.stat().st_size for p in args.out.iterdir() if p.is_file())
    print(
        f"wrote {len(manifest)} files to {args.out} ({total} bytes, seed={args.seed})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
