"""Synthetic inputs for the table health, file-based view and hot cache demo.

Writes a folder of five small CSV files (fictional service payments) that the
file-based materialized lake view simulation reads, plus ``manifest.json`` with
a SHA-256 per file. Output is deterministic and makes no network call.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/generate_sample_inputs.py --out <output-dir>

Files 01 to 03 share one schema; 04 adds a ``channel`` column; 05 has no
``region`` column.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
from pathlib import Path

SEED = 20261219
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
REGIONS = ["North Basin", "Coastal Strip", "Mesa District"]
CHANNELS = ["web", "counter"]
ROWS_PER_FILE = 5
FILES = {
    "orders_2026-12-01.csv": ["order_id", "region", "amount"],
    "orders_2026-12-02.csv": ["order_id", "region", "amount"],
    "orders_2026-12-03.csv": ["order_id", "region", "amount"],
    "orders_2026-12-04.csv": ["order_id", "region", "amount", "channel"],
    "orders_2026-12-05.csv": ["order_id", "amount"],
}


def write_files(out: Path) -> list[str]:
    """Write the CSV folder; return relative names in a fixed order."""
    rng = random.Random(SEED)
    folder = out / "orders"
    folder.mkdir(parents=True, exist_ok=True)
    order_id = 1000
    names = []
    for name, header in FILES.items():
        with (folder / name).open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh, quoting=csv.QUOTE_ALL, lineterminator="\n")
            writer.writerow(header)
            for _ in range(ROWS_PER_FILE):
                order_id += 1
                values = {
                    "order_id": order_id,
                    "region": rng.choice(REGIONS),
                    "amount": f"{rng.randint(500, 99900) / 100:.2f}",
                    "channel": rng.choice(CHANNELS),
                }
                writer.writerow([values[c] for c in header])
        names.append(f"orders/{name}")
    return names


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Generate deterministic inputs.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    names = write_files(args.out)
    manifest = {
        n: hashlib.sha256((args.out / n).read_bytes()).hexdigest() for n in names
    }
    (args.out / "manifest.json").write_bytes(
        (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    )
    total = sum((args.out / n).stat().st_size for n in [*names, "manifest.json"])
    print(f"wrote {len(names) + 1} files ({total} bytes) to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
