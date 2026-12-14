"""Synthetic inputs for the safe public sharing demo (group 09).

Scenario: a fictional federal health reporting program. ``person_detail.csv`` is
the person-level event data that must stay in the lakehouse; ``program_summary.csv``
is the aggregate a public report may show, with counts below 11 suppressed
(blank) and ``count_is_suppressed`` set. Person identifiers are salted hashes of
synthetic labels. No real person, agency, state or county appears, and no
sensitive attribute is generated: the over-wide model's sensitive columns exist
only as column NAMES in the TMDL fixtures, never as data.

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/generate_sample_inputs.py --out <output-dir>

Output is deterministic for a given seed and salt. Nothing here makes a network call.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import sys
from collections import Counter
from pathlib import Path
from typing import Any

SEED = 20261214
SALT_ENV = "FABRIC_POC_HASH_SALT"
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
SUPPRESSION_THRESHOLD = 11
PERSONS = 400
EVENTS = 1600
AGE_BANDS = ["00-17", "18-34", "35-49", "50-64", "65+"]
REGION_GROUPS = ["Region A", "Region B", "Region C", "Region D"]
REGION_WEIGHTS = [8, 6, 3, 1]
CATEGORIES = ["Preventive", "Primary care", "Specialty", "Behavioral health"]
PERIODS = [202601, 202602, 202603]


def hash_id(salt: str, label: str) -> str:
    """Salted SHA-256 hex digest of a synthetic label."""
    return hashlib.sha256(f"{salt}:{label}".encode()).hexdigest()


def write_csv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    """Write a CSV with a fixed line ending so output is byte-identical."""
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n", quoting=csv.QUOTE_ALL)
        writer.writerow(header)
        writer.writerows(rows)


def build(rng: random.Random, salt: str) -> tuple[list[list[Any]], list[list[Any]]]:
    """Return (person-level event rows, aggregate rows with small cells suppressed)."""
    people = []
    for i in range(PERSONS):
        people.append(
            (
                "p-" + hash_id(salt, f"person{i}")[:12],
                rng.choice(AGE_BANDS),
                rng.choices(REGION_GROUPS, weights=REGION_WEIGHTS)[0],
            )
        )
    events = []
    for _ in range(EVENTS):
        pid, age, region = rng.choice(people)
        events.append([pid, rng.choice(PERIODS), region, age, rng.choice(CATEGORIES)])
    counts = Counter((e[1], e[2], e[3], e[4]) for e in events)
    summary = []
    for key in sorted(counts):
        n = counts[key]
        small = n < SUPPRESSION_THRESHOLD
        summary.append([*key, "" if small else n, small])
    return events, summary


def write(out: Path, salt: str) -> list[str]:
    rng = random.Random(SEED)
    events, summary = build(rng, salt)
    write_csv(
        out / "person_detail.csv",
        ["person_id", "period_key", "region_group", "age_band", "service_category"],
        events,
    )
    write_csv(
        out / "program_summary.csv",
        [
            "period_key",
            "region_group",
            "age_band",
            "service_category",
            "service_count",
            "count_is_suppressed",
        ],
        summary,
    )
    return ["person_detail.csv", "program_summary.csv"]


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate deterministic synthetic inputs."
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help="output directory"
    )
    args = parser.parse_args(argv)
    salt = os.environ.get(SALT_ENV, "")
    if not salt:
        sys.stderr.write(
            f"ERROR: {SALT_ENV} is required (any non-secret demo value).\n"
        )
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    names = write(args.out, salt)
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
