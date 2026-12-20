"""Synthetic inputs for the recovery windows demo (operations group 10).

Writes ``backup_catalog.csv``: a fictional backup history for the primary SQL
database in ``fixtures/incident_timeline.json``, shaped after the backup
frequencies in the Learn backup article (full weekly, differential every 12
hours, transaction log about every 10 minutes). Log times get seeded jitter of
up to one minute either way, because Learn says only "approximately". The file
is synthetic and is not a ``sys.dm_database_backups`` export. The newest time
is the timeline's "now"; nothing reads the clock.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/recovery-windows/generate_sample_inputs.py --out <output-dir>

Output is deterministic for a given seed. Nothing here makes a network call.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

SEED = 20261219
HERE = Path(__file__).resolve().parent
TIMELINE = HERE / "fixtures" / "incident_timeline.json"
DEFAULT_OUT = HERE / "sample_inputs" / "generated"
HISTORY_DAYS = 10
LOG_INTERVAL_MINUTES = 10
LOG_JITTER_SECONDS = 60
DIFF_INTERVAL_HOURS = 12
FULL_INTERVAL_DAYS = 7
CATALOG = "backup_catalog.csv"


def build(now: datetime, rng: random.Random) -> list[tuple[str, str]]:
    """Return (backup_type, finish_time) rows: D full, I differential, L log."""
    start = (now - timedelta(days=HISTORY_DAYS)).replace(hour=2, minute=0, second=0)
    rows: list[tuple[str, datetime]] = []
    cursor = start
    while cursor <= now:
        offset = (cursor - start) / timedelta(days=1)
        if offset % FULL_INTERVAL_DAYS == 0:
            rows.append(("D", cursor))
        elif (cursor - start) % timedelta(hours=DIFF_INTERVAL_HOURS) == timedelta(0):
            rows.append(("I", cursor))
        cursor += timedelta(hours=DIFF_INTERVAL_HOURS)
    steps = int((now - start) / timedelta(minutes=LOG_INTERVAL_MINUTES))
    for step in range(1, steps + 1):
        nominal = start + timedelta(minutes=LOG_INTERVAL_MINUTES * step)
        jitter = rng.randint(-LOG_JITTER_SECONDS, LOG_JITTER_SECONDS)
        rows.append(("L", min(nominal + timedelta(seconds=jitter), now)))
    rows.sort(key=lambda r: (r[1], r[0]))
    return [(kind, when.isoformat()) for kind, when in rows]


def write_csv(path: Path, rows: list[tuple[str, str]]) -> None:
    """Write the catalog with a fixed line ending so output is byte-identical."""
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writerow(["backup_type", "backup_finish_time"])
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate deterministic synthetic inputs."
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help="output directory"
    )
    args = parser.parse_args(argv)
    timeline = json.loads(TIMELINE.read_text(encoding="utf-8"))
    now = datetime.fromisoformat(timeline["now"])
    rows = build(now, random.Random(SEED))
    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / CATALOG, rows)
    manifest = {CATALOG: hashlib.sha256((args.out / CATALOG).read_bytes()).hexdigest()}
    (args.out / "manifest.json").write_bytes(
        (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    )
    total = sum((args.out / n).stat().st_size for n in (CATALOG, "manifest.json"))
    sys.stdout.write(f"wrote 2 files ({total} bytes) to {args.out}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
