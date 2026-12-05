"""Synthetic case table and OneLake security roles for the data-security demo (group 03).

Scenario: a synthetic federal justice analytics lakehouse with a ``cases``
table (200 rows, 4 districts). District analysts may see only their district;
the informant code column must be hidden from everyone except the auditor.
Case and informant identifiers are salted hashes of synthetic labels. No
personal data is generated.

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/onelake-data-security/generate_sample_inputs.py --out <output-dir>

Output is deterministic for a given seed and salt. Identifiers that look like
keys are salted hashes (``FABRIC_POC_HASH_SALT`` is required). Nothing here
makes a network call.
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
from typing import Any

SEED = 20261203
SALT_ENV = "FABRIC_POC_HASH_SALT"
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"


def hash_id(salt: str, label: str) -> str:
    """Salted SHA-256 hex digest of a synthetic label."""
    return hashlib.sha256(f"{salt}:{label}".encode()).hexdigest()


FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def neutralize(value: Any) -> Any:
    """Prefix a quote so spreadsheet apps never read a text cell as a formula."""
    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return "'" + value
    return value


def write_csv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    """Write a CSV with a fixed line ending so output is byte-identical."""
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n", quoting=csv.QUOTE_ALL)
        writer.writerow([neutralize(v) for v in header])
        writer.writerows([neutralize(v) for v in row] for row in rows)


def write_json(path: Path, obj: Any) -> None:
    """Write sorted, indented JSON with a trailing newline."""
    path.write_bytes((json.dumps(obj, indent=2, sort_keys=True) + "\n").encode("utf-8"))


DISTRICTS = ["D01", "D02", "D03", "D04"]
COLUMNS = ["case_id", "district", "offense_category", "status", "informant_code"]


def build(rng: random.Random, salt: str) -> dict[str, Any]:
    cases = []
    for i in range(200):
        cases.append(
            [
                "case-" + hash_id(salt, f"case{i}")[:10],
                rng.choice(DISTRICTS),
                rng.choice(["fraud", "trafficking", "cyber", "civil-rights"]),
                rng.choice(["open", "closed", "sealed"]),
                "inf-" + hash_id(salt, f"informant{i}")[:8],
            ]
        )
    roles = [
        {
            "name": "d01-analyst",
            "permission": "Read",
            "path": "Tables/cases",
            "rows": "district = 'D01'",
            "columns": ["case_id", "district", "offense_category", "status"],
            "members": ["analyst_d01"],
        },
        {
            "name": "d02-analyst",
            "permission": "Read",
            "path": "Tables/cases",
            "rows": "district IN ('D02','D03')",
            "columns": ["case_id", "district", "offense_category", "status"],
            "members": ["analyst_d02"],
        },
        {
            "name": "auditor",
            "permission": "Read",
            "path": "Tables/cases",
            "rows": None,
            "columns": None,
            "members": ["auditor"],
        },
        {
            "name": "ingest-writer",
            "permission": "ReadWrite",
            "path": "Tables/cases",
            "rows": None,
            "columns": None,
            "members": ["writer"],
        },
    ]
    principals = [
        {"id": "admin", "workspace_role": "Admin", "item_permission": "Write"},
        {"id": "member", "workspace_role": "Member", "item_permission": "Write"},
        {
            "id": "contributor",
            "workspace_role": "Contributor",
            "item_permission": "Write",
        },
        {"id": "analyst_d01", "workspace_role": "Viewer", "item_permission": "Read"},
        {"id": "analyst_d02", "workspace_role": "Viewer", "item_permission": "Read"},
        {"id": "auditor", "workspace_role": "Viewer", "item_permission": "Read"},
        {"id": "writer", "workspace_role": "Viewer", "item_permission": "Read"},
        {"id": "outsider", "workspace_role": "Viewer", "item_permission": "Read"},
        {"id": "sql_only", "workspace_role": "None", "item_permission": "ReadData"},
    ]
    config = {
        "item_owner": "admin",
        "authorized_engines": ["engine-registered"],
        "workspace_role_matrix": {
            "Admin": {"edit_security": True, "write": True, "read_onelake": True},
            "Member": {"edit_security": True, "write": True, "read_onelake": True},
            "Contributor": {
                "edit_security": False,
                "write": True,
                "read_onelake": True,
            },
            "Viewer": {"edit_security": False, "write": False, "read_onelake": False},
        },
        "columns": COLUMNS,
    }
    return {"cases": cases, "roles": roles, "principals": principals, "config": config}


def write(out: Path, salt: str) -> list[str]:
    rng = random.Random(SEED)
    data = build(rng, salt)
    write_csv(out / "cases.csv", COLUMNS, data["cases"])
    for name in ("roles", "principals", "config"):
        write_json(out / f"{name}.json", data[name])
    return ["cases.csv", "roles.json", "principals.json", "config.json"]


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
    write_json(args.out / "manifest.json", manifest)
    total = sum((args.out / n).stat().st_size for n in [*names, "manifest.json"])
    print(f"wrote {len(names) + 1} files ({total} bytes) to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
