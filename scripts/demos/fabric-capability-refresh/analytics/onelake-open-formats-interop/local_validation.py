"""Local deterministic validation for the OneLake open-formats demo.

LOCAL SIMULATION ONLY. This encodes documented rules (see the feature page
docs/features/onelake-iceberg-interop.md) and checks them against synthetic
inputs. It does not call Fabric and proves nothing about service behaviour.

Run from the repository root, after generate_sample_inputs.py:

    python scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/local_validation.py

Exit code 0 when every assertion holds, 1 otherwise.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import pandas as pd

DEFAULT_IN = Path(__file__).parent / "sample_inputs" / "generated"

# Documented rules (docs/features/onelake-iceberg-interop.md, availability table).
MAX_COMMITS_EXCLUSIVE = 5000
COOL_MIN_DAYS = 30
COLD_MIN_DAYS = 90
FILES_PER_ITERATIVE_READ = 5000
MAX_SHORTCUT_HOPS = 5


def virtualization_verdict(meta: dict[str, object]) -> tuple[bool, str]:
    """Return (eligible, reason) for Delta-to-Iceberg virtualization per documented limits."""
    if meta.get("iceberg_equality_deletes"):
        return False, "iceberg equality deletes make conversion fail"
    if meta["data_format"] != "parquet":
        return False, "parquet only"
    commits = int(meta["commits"])  # type: ignore[arg-type]
    if commits >= MAX_COMMITS_EXCLUSIVE:
        return False, f"{commits} commits (needs fewer than {MAX_COMMITS_EXCLUSIVE})"
    return True, "eligible"


def recommended_compat(meta: dict[str, object]) -> str:
    """IcebergCompatV3 when deletion vectors exist, otherwise V2."""
    return "V3" if meta["deletion_vectors"] else "V2"


def early_deletion(tier: str, stored_days: int) -> bool:
    """True when a file is deleted before the tier minimum (cool 30, cold 90 days)."""
    minimum = {"hot": 0, "cool": COOL_MIN_DAYS, "cold": COLD_MIN_DAYS}[tier]
    return stored_days < minimum


def iterative_reads(files: int) -> int:
    """Number of 5,000-file reads a size-report scan needs (matrix wording)."""
    return math.ceil(files / FILES_PER_ITERATIVE_READ)


def run(inputs: Path) -> list[str]:
    """Run every check and return failure messages (empty means pass)."""
    failures: list[str] = []

    def check(condition: bool, message: str) -> None:
        print(("PASS " if condition else "FAIL ") + message)
        if not condition:
            failures.append(message)

    readings = pd.read_csv(inputs / "meter_readings.csv")
    check(len(readings) == 2000, f"meter_readings has 2000 rows (got {len(readings)})")
    check(readings["meter_hash"].nunique() == 40, "40 distinct hashed meters")
    check(
        readings["meter_hash"].str.len().eq(16).all(),
        "meter ids are 16-char salted hashes",
    )
    check(
        not readings["meter_hash"].str.startswith("METER").any(),
        "no raw meter ids present",
    )
    check(readings["kwh"].gt(0).all(), "all kWh values are positive")
    check(
        readings.duplicated(["meter_hash", "reading_date"]).sum() == 0,
        "no duplicate (meter, date) rows",
    )

    metadata = json.loads((inputs / "table_metadata.json").read_text(encoding="utf-8"))
    verdicts = {m["table"]: virtualization_verdict(m) for m in metadata}
    check(
        verdicts["meter_readings"][0],
        "meter_readings is eligible for Iceberg virtualization",
    )
    check(
        not verdicts["meter_events_hot"][0]
        and "5200" in verdicts["meter_events_hot"][1],
        "meter_events_hot (5,200 commits) is rejected by the 5,000-commit limit",
    )
    check(
        not verdicts["partner_iceberg_equality"][0],
        "equality-delete Iceberg source cannot be virtualized",
    )
    by_name = {m["table"]: m for m in metadata}
    check(
        recommended_compat(by_name["meter_corrections"]) == "V3",
        "deletion vectors -> IcebergCompatV3 recommended",
    )
    check(
        recommended_compat(by_name["meter_readings"]) == "V2",
        "no deletion vectors -> IcebergCompatV2 recommended",
    )
    check(
        by_name["meter_attributes"]["column_mapping"] == "none"
        and int(by_name["meter_attributes"]["nested_without_field_ids"]) > 0,  # type: ignore[arg-type]
        "table without IcebergCompat flags nested columns that could be dropped",
    )
    check(
        int(by_name["meter_corrections"]["void_columns"]) == 1,  # type: ignore[arg-type]
        "void column present (documented as dropped on conversion)",
    )

    files = json.loads((inputs / "storage_files.json").read_text(encoding="utf-8"))
    flagged = [
        f["file_id"]
        for f in files
        if early_deletion(f["tier"], f["stored_days_before_delete"])
    ]
    check(len(files) == 60, f"60 simulated files (got {len(files)})")
    check(
        all(not early_deletion("hot", f["stored_days_before_delete"]) for f in files),
        "hot tier has no minimum retention",
    )
    check(
        early_deletion("cool", 29) and not early_deletion("cool", 30),
        "cool boundary: 29 days flagged, 30 days not",
    )
    check(
        early_deletion("cold", 89) and not early_deletion("cold", 90),
        "cold boundary: 89 days flagged, 90 days not",
    )
    print(f"INFO early-deletion candidates in fixture: {len(flagged)}")

    inventory = {
        i["item"]: i["files"]
        for i in json.loads(
            (inputs / "item_inventory.json").read_text(encoding="utf-8")
        )
    }
    check(
        iterative_reads(inventory["lh_energy_bronze"]) == 3,
        "12,000 files -> 3 iterative reads",
    )
    check(
        iterative_reads(inventory["lh_energy_silver"]) == 1,
        "4,999 files -> 1 iterative read",
    )
    check(
        iterative_reads(inventory["lh_energy_gold"]) == 2,
        "5,001 files -> 2 iterative reads",
    )

    graph = json.loads((inputs / "shortcut_graph.json").read_text(encoding="utf-8"))
    chains = graph["chains"]
    check(
        len(chains["within_limit"]) <= MAX_SHORTCUT_HOPS,
        "5-hop shortcut chain is within the limit",
    )
    check(
        len(chains["over_limit"]) > MAX_SHORTCUT_HOPS,
        "7-hop shortcut chain exceeds the 5-hop limit",
    )

    manifest = json.loads((inputs / "manifest.json").read_text(encoding="utf-8"))
    check(
        set(manifest) >= {"meter_readings.csv", "table_metadata.json"},
        "manifest lists the fixtures",
    )
    return failures


def main(argv: list[str] | None = None) -> int:
    """Entry point."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--inputs", "--in", dest="inputs", type=Path, default=DEFAULT_IN
    )
    args = parser.parse_args(argv)
    if not (args.inputs / "manifest.json").is_file():
        print(
            f"no generated inputs in {args.inputs}; run generate_sample_inputs.py first"
        )
        return 1
    failures = run(args.inputs)
    if failures:
        print(f"LOCAL VALIDATION FAILED: {len(failures)} check(s)")
        return 1
    print("LOCAL VALIDATION OK (simulation only; not executed in Fabric)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
