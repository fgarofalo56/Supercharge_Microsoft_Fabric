"""Deterministic synthetic inputs for the Dataflow Gen2 demo (group 04).

Scenario: a synthetic small-business lending portfolio (loosely modelled on
federal guaranteed-loan reporting) is cleaned, partitioned and loaded by a
Dataflow Gen2. The generator writes a ``loans.csv`` with deliberate defects
(duplicate loan ids, padded text, bad amounts), a ``diagnostics.csv`` that mimics
a downloaded refresh-diagnostics export, a parameter file and a manifest of
expected counts. Borrower identifiers are salted hashes of synthetic ids; no
personal data is generated.

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/generate_sample_inputs.py --out <output-dir>

Nothing here makes a network call.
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

SEED = 20261207
SALT_ENV = "FABRIC_POC_HASH_SALT"
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
LOANS = 400
DUPLICATES = 12
BAD_AMOUNTS = 7
STATES = ["AK", "AZ", "MT", "NM", "OK", "SD"]
STATUS = ["approved", "disbursed", "paid-in-full", "charged-off"]
STEPS = [
    "Source",
    "Changed type",
    "Removed duplicates",
    "Trimmed text",
    "Grouped rows",
    "Added column",
]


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


def build_loans(rng: random.Random, salt: str) -> list[dict[str, object]]:
    """Synthetic loans with duplicates, padded text and a few unparseable amounts."""
    rows: list[dict[str, object]] = []
    for i in range(1, LOANS + 1):
        rows.append(
            {
                "loan_id": f"L{i:05d}",
                "borrower_hash": hash_id(f"BORROWER-{rng.randint(1, 150):04d}", salt),
                "state": rng.choice(STATES),
                "naics2": rng.choice(["11", "23", "31", "44", "54", "72"]),
                "amount_cents": rng.randint(5_000_00, 750_000_00),
                "approved_date": f"2026-{rng.randint(1, 11):02d}-{rng.randint(1, 28):02d}",
                "status": rng.choice(STATUS),
            }
        )
    for k in rng.sample(range(LOANS), DUPLICATES):  # exact duplicate rows appended
        rows.append(dict(rows[k]))
    for k in rng.sample(range(LOANS), BAD_AMOUNTS):  # unparseable amounts
        rows[k]["amount_cents"] = "n/a"
    for k in rng.sample(range(LOANS), 25):  # padded text
        rows[k]["state"] = f"  {rows[k]['state']} "
    rng.shuffle(rows)
    return rows


def build_diagnostics(rng: random.Random) -> list[dict[str, object]]:
    """Synthetic refresh-diagnostics rows (query, step, duration, rows)."""
    out = []
    for query in ("Loans", "LoansByState"):
        for step in STEPS:
            out.append(
                {
                    "query": query,
                    "step": step,
                    "duration_ms": rng.randint(20, 9000),
                    "rows": rng.randint(0, LOANS + DUPLICATES),
                }
            )
    return out


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    """Write rows to CSV with a stable column order."""
    columns = list(rows[0])
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_all(out: Path, seed: int = SEED) -> list[Path]:
    """Generate every input file under ``out`` and return the paths written."""
    salt = require_salt()
    rng = random.Random(seed)
    out.mkdir(parents=True, exist_ok=True)
    loans = build_loans(rng, salt)
    diag = build_diagnostics(rng)
    written: list[Path] = []
    for name, rows in (("loans.csv", loans), ("diagnostics.csv", diag)):
        write_csv(out / name, rows)
        written.append(out / name)
    params = {"fiscal_year": 2026, "region": "mountain-west", "ai_row_cap": 50}
    manifest = {
        "raw_rows": len(loans),
        "distinct_loans": LOANS,
        "duplicates": DUPLICATES,
        "bad_amounts": BAD_AMOUNTS,
        "states": len(STATES),
        "diagnostic_rows": len(diag),
    }
    for name, payload in (("params.json", params), ("manifest.json", manifest)):
        (out / name).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        written.append(out / name)
    return written


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate synthetic Dataflow Gen2 inputs."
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
