"""Generate deterministic synthetic inputs for the materialized-lake-views demo.

Scenario: a synthetic casino cage ledger (``silver.cage_txn``) receives an
initial load plus insert / update / delete batches shaped like Delta Change Data
Feed rows (``_change_type``). No PII: player ids are synthetic ``P#####`` tokens.

Local simulation only. Nothing here talks to Fabric.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/generate_sample_inputs.py --out <dir>
"""

from __future__ import annotations

import argparse
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SEED = 4104
REGIONS = ("north", "south", "east", "west")
INITIAL_ROWS = 1000
BAD_ROWS = 20  # negative amounts, dropped by the CHECK constraint
INSERTS = 100
UPDATES = 50
DELETES = 30
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"


def _row(
    rng: random.Random, txn_id: int, amount: float | None = None
) -> dict[str, object]:
    return {
        "txn_id": txn_id,
        "player_id": f"P{rng.randint(0, 999):05d}",
        "region": rng.choice(REGIONS),
        "txn_date": (date(2026, 1, 1) + timedelta(days=rng.randint(0, 59))).isoformat(),
        "amount": round(rng.uniform(5, 5000), 2) if amount is None else amount,
    }


def generate(out: Path, seed: int = SEED) -> dict[str, int]:
    """Write initial.csv and changes.csv under ``out``; return row counts."""
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    (out / ".gitignore").write_text("*\n", encoding="utf-8")

    rows = [_row(rng, i) for i in range(1, INITIAL_ROWS + 1)]
    for i in rng.sample(range(INITIAL_ROWS), BAD_ROWS):
        rows[i]["amount"] = -round(rng.uniform(1, 100), 2)
    initial = pd.DataFrame(rows)
    initial.to_csv(out / "initial.csv", index=False)

    changes: list[dict[str, object]] = []
    for k in range(INSERTS):
        changes.append({**_row(rng, INITIAL_ROWS + 1 + k), "_change_type": "insert"})
    existing = list(range(1, INITIAL_ROWS + 1))
    chosen = rng.sample(existing, UPDATES + DELETES)
    for txn_id in chosen[:UPDATES]:
        base = rows[txn_id - 1]
        changes.append(
            {
                **base,
                "amount": round(rng.uniform(5, 5000), 2),
                "_change_type": "update_postimage",
            }
        )
    for txn_id in chosen[UPDATES:]:
        changes.append({**rows[txn_id - 1], "_change_type": "delete"})
    pd.DataFrame(changes).to_csv(out / "changes.csv", index=False)
    return {"initial": len(initial), "changes": len(changes)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    counts = generate(args.out, args.seed)
    print(
        f"wrote initial={counts['initial']} changes={counts['changes']} to {args.out}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
