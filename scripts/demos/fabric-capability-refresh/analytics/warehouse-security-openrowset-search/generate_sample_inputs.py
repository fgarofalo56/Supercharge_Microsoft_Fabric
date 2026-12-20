"""Synthetic inputs for the warehouse security, OPENROWSET and search demo (analytics 09).

Everything is fictional. People are invented, e-mail addresses use example.com and
phone numbers use the 555 range. Files written:

* ``accounts.csv`` and ``user_region.csv``: the table the security part queries
  and the mapping table a row-level security predicate joins to.
* ``openrowset/sales_2026_01.csv`` to ``sales_2026_03.csv``: three files whose
  schema drifts. The third adds a column and changes a type.
* ``search_documents.jsonl``: ten short documents with three-number vectors.
* ``manifest.json``: SHA-256 of every file.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/generate_sample_inputs.py --out <output-dir>

Output is deterministic (seeded, no clock reads). Nothing here makes a network call.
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

ACCOUNT_HEADER = [
    "AccountID",
    "Region",
    "OwnerName",
    "Email",
    "Phone",
    "CreditLimit",
    "OpenedOn",
    "RiskBand",
    "CardNumber",
]
# (id, region, owner, email, phone, credit limit, opened on)
ACCOUNTS = [
    (
        1,
        "North",
        "Mira Ostrand",
        "mira.ostrand@example.com",
        "555.010.0101",
        12000,
        "2024-03-14",
    ),
    (
        2,
        "North",
        "Tomas Brightwell",
        "tomas.b@example.com",
        "555.010.0102",
        20000,
        "2023-11-02",
    ),
    (
        3,
        "South",
        "Zed Quillfeather",
        "zed.q@example.com",
        "555.010.0203",
        31000,
        "2025-01-20",
    ),
    (
        4,
        "South",
        "Ines Harbottle",
        "ines.h@example.com",
        "555.010.0204",
        8500,
        "2022-07-09",
    ),
    (
        5,
        "East",
        "Oskar Pennywhistle",
        "oskar.p@example.com",
        "555.010.0305",
        15000,
        "2024-09-30",
    ),
    (
        6,
        "North",
        "Priya Wenlock",
        "priya.w@example.com",
        "555.010.0106",
        27000,
        "2021-05-17",
    ),
    (
        7,
        "South",
        "Luca Thistledown",
        "luca.t@example.com",
        "555.010.0207",
        9900,
        "2025-06-01",
    ),
    (
        8,
        "East",
        "Hana Marchbanks",
        "hana.m@example.com",
        "555.010.0308",
        41000,
        "2020-12-12",
    ),
]
USER_REGIONS = [
    ("nora.north@example.com", "North"),
    ("sam.south@example.com", "South"),
    ("eli.east@example.com", "East"),
]

SALES_HEADER_V1 = ["sale_id", "region", "units", "unit_price", "sold_on", "store_code"]
SALES_HEADER_V3 = [*SALES_HEADER_V1, "promo_code"]
SALES_FILES = {
    "sales_2026_01.csv": (
        SALES_HEADER_V1,
        [
            [101, "North", 3, "12.50", "2026-01-05", "101"],
            [102, "South", 1, "99.00", "2026-01-09", "102"],
            [103, "East", 6, "4.25", "2026-01-14", "103"],
            [104, "North", 2, "31.00", "2026-01-21", "101"],
            [105, "South", 4, "7.75", "2026-01-28", "104"],
            [106, "East", 2, "15.00", "2026-01-30", "103"],
        ],
    ),
    "sales_2026_02.csv": (
        SALES_HEADER_V1,
        [
            [201, "North", 5, "12.50", "2026-02-03", "101"],
            [202, "East", 1, "250.00", "2026-02-11", "105"],
            [203, "South", 7, "3.40", "2026-02-19", "102"],
            [204, "North", 2, "31.00", "2026-02-24", "104"],
        ],
    ),
    "sales_2026_03.csv": (
        SALES_HEADER_V3,
        [
            [301, "North", 2, "12.50", "2026-03-02", "N-204", "SPRING10"],
            [302, "South", 3, "8.20", "2026-03-08", "101", ""],
            [303, "East", 1, "250.00", "2026-03-15", "S-310", "SPRING10"],
            [304, "North", 4, "31.00", "2026-03-22", "102", ""],
        ],
    ),
}

# (id, text, vector)
DOCUMENTS = [
    ("d01", "Mountain bike brakes need a bleed every season", [0.90, 0.40, 0.10]),
    ("d02", "Choosing a mountain trail for a first weekend ride", [0.70, 0.20, 0.60]),
    ("d03", "Road bike tyre pressure for wet roads", [0.80, 0.50, 0.20]),
    ("d04", "Bike chain wax versus oil, a bench test", [0.30, 0.90, 0.30]),
    ("d05", "Mountain hut booking rules for the spring season", [0.10, 0.20, 0.95]),
    ("d06", "Fixing a squeaky disc brake without new pads", [0.85, 0.35, 0.05]),
    ("d07", "Commuter bike lights and what the law requires", [0.40, 0.80, 0.40]),
    (
        "d08",
        "Trail etiquette for walkers and riders on shared paths",
        [0.50, 0.30, 0.80],
    ),
    ("d09", "Bike bike bike: a short glossary of bike parts", [0.20, 0.70, 0.60]),
    ("d10", "Snow report and lift hours for the mountain resort", [0.15, 0.25, 0.90]),
]


def write_csv(path: Path, header: list[str], rows: list[list[object]]) -> None:
    """Write a CSV with a fixed line ending so output is byte-identical."""
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def write(out: Path) -> list[str]:
    """Write every input file and return the relative names."""
    rng = random.Random(SEED)
    (out / "openrowset").mkdir(parents=True, exist_ok=True)
    rows = []
    for acct in ACCOUNTS:
        card = f"9000{acct[0]:04d}{rng.randrange(10**8):08d}"
        rows.append([*acct, rng.randint(1, 5), card])
    write_csv(out / "accounts.csv", ACCOUNT_HEADER, rows)
    write_csv(
        out / "user_region.csv", ["UserName", "Region"], [list(r) for r in USER_REGIONS]
    )
    names = ["accounts.csv", "user_region.csv"]
    for name, (header, body) in SALES_FILES.items():
        write_csv(out / "openrowset" / name, header, body)
        names.append(f"openrowset/{name}")
    lines = [
        json.dumps({"id": i, "text": t, "vector": v}, sort_keys=True)
        for i, t, v in DOCUMENTS
    ]
    with (out / "search_documents.jsonl").open("w", newline="", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    names.append("search_documents.jsonl")
    return names


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate deterministic synthetic inputs."
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help="output directory"
    )
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    names = write(args.out)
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
