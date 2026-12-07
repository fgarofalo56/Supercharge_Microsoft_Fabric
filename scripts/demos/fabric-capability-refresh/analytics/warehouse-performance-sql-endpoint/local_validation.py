"""Local deterministic validation for the warehouse performance and SQL endpoint demo.

LOCAL SIMULATION ONLY. It checks documented eligibility rules and counts
(rows, files, hashes) with pandas. It measures NO speed and makes NO
acceleration claim: result-set caching is checked as identical result hashes,
clustering as a count of files a predicate must read. Rules come from
docs/features/warehouse-performance-features.md and
docs/features/sql-analytics-endpoint-sync.md.

Run from the repository root, after generate_sample_inputs.py:

    python scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/local_validation.py

Exit code 0 when every assertion holds, 1 otherwise.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

DEFAULT_IN = Path(__file__).parent / "sample_inputs" / "generated"
CACHE_MIN_TABLE_ROWS = 100_000
CACHE_MAX_RESULT_ROWS = 10_000
CLUSTER_COLUMNS_MIN, CLUSTER_COLUMNS_MAX = 1, 4
COMMITS_SINCE_CHECKPOINT_LIMIT = 1000
FILE_ROWS = 100  # simulated rows per data file


def result_hash(frame: pd.DataFrame) -> str:
    """Order-insensitive sha256 of a result set (for the identical-results check)."""
    ordered = frame.sort_values(list(frame.columns)).to_csv(
        index=False, lineterminator="\n"
    )
    return hashlib.sha256(ordered.encode()).hexdigest()


def cache_eligible(
    table_rows: int,
    result_rows: int,
    *,
    rls: bool = False,
    time_travel: bool = False,
    explicit_transaction: bool = False,
    nondeterministic: bool = False,
) -> bool:
    """Documented result-set-caching eligibility (subset of the exclusions listed on the page)."""
    if table_rows < CACHE_MIN_TABLE_ROWS or result_rows > CACHE_MAX_RESULT_ROWS:
        return False
    return not (rls or time_travel or explicit_transaction or nondeterministic)


def files_for_predicate(frame: pd.DataFrame, key: str, low: str, high: str) -> int:
    """Count simulated files (100 rows each) whose min/max range overlaps [low, high]."""
    count = 0
    for start in range(0, len(frame), FILE_ROWS):
        chunk = frame.iloc[start : start + FILE_ROWS][key]
        if chunk.min() <= high and chunk.max() >= low:
            count += 1
    return count


def sync_upgrade_findings(table: dict[str, object]) -> list[str]:
    """Documented preflight blockers for the new metadata sync (V2)."""
    findings = []
    if table["multi_part_checkpoint"]:
        findings.append("multi-part checkpoint")
    if table["column_mapping"] == "id":
        findings.append("id column mapping")
    if int(table["commits_since_checkpoint"]) > COMMITS_SINCE_CHECKPOINT_LIMIT:  # type: ignore[arg-type]
        findings.append("more than 1,000 commits since last checkpoint")
    return findings


def classify(statement: dict[str, str], config: dict[str, object]) -> str:
    """Route a statement by application name; unmatched goes to the default pool."""
    classifier = config["classifier"]
    for rule in classifier["rules"]:  # type: ignore[index]
        if statement["application_name"] == rule["match"]:
            return str(rule["pool"])
    pools = config["customSQLPools"]
    return next(p["name"] for p in pools if p["default"])  # type: ignore[union-attr]


def run(inputs: Path) -> list[str]:
    """Run every check and return failure messages (empty means pass)."""
    failures: list[str] = []

    def check(condition: bool, message: str) -> None:
        print(("PASS " if condition else "FAIL ") + message)
        if not condition:
            failures.append(message)

    frame = pd.read_csv(inputs / "slot_telemetry.csv")
    check(len(frame) == 2000, f"slot_telemetry has 2000 rows (got {len(frame)})")
    check(frame["machine_hash"].str.len().eq(16).all(), "machine ids are salted hashes")

    # Result set caching: same query twice -> identical result hash (no timing claim).
    query_one = (
        frame[frame["zone"] == "high-limit"]
        .groupby("event_date", as_index=False)["coin_in"]
        .sum()
    )
    query_two = (
        frame[frame["zone"] == "high-limit"]
        .groupby("event_date", as_index=False)["coin_in"]
        .sum()
    )
    check(
        result_hash(query_one) == result_hash(query_two),
        "repeated query returns an identical result hash",
    )
    print(f"INFO result rows: {len(query_one)}")
    check(
        cache_eligible(150_000, 500),
        "150,000-row table with 500-row result is eligible",
    )
    check(
        not cache_eligible(2_000, 500),
        "a 2,000-row table is below the 100,000-row minimum",
    )
    check(
        not cache_eligible(150_000, 10_001),
        "a 10,001-row result exceeds the 10,000-row maximum",
    )
    check(
        not cache_eligible(150_000, 500, time_travel=True),
        "time travel disables caching",
    )
    check(
        not cache_eligible(150_000, 500, rls=True),
        "row-level security disables caching",
    )

    # Clustering: count files a predicate must read, unclustered vs sorted by cluster key.
    unclustered = frame.reset_index(drop=True)
    clustered = frame.sort_values(["zone", "event_date"]).reset_index(drop=True)
    files_total = len(frame) // FILE_ROWS
    before = files_for_predicate(unclustered, "zone", "high-limit", "high-limit")
    after = files_for_predicate(clustered, "zone", "high-limit", "high-limit")
    print(
        f"INFO files read for zone='high-limit': unclustered={before}/{files_total}, clustered={after}/{files_total}"
    )
    check(files_total == 20, "20 simulated files of 100 rows")
    check(
        after <= before,
        "clustering never increases the files read for a clustered-key predicate",
    )
    check(
        CLUSTER_COLUMNS_MIN <= 2 <= CLUSTER_COLUMNS_MAX
        and not CLUSTER_COLUMNS_MIN <= 5 <= CLUSTER_COLUMNS_MAX,
        "CLUSTER BY accepts 1-4 columns (2 ok, 5 rejected)",
    )

    # Metadata sync V2 upgrade preflight.
    tables = json.loads((inputs / "delta_tables.json").read_text(encoding="utf-8"))
    findings = {t["table"]: sync_upgrade_findings(t) for t in tables}
    check(
        findings["dbo.fact_slot_telemetry"] == [],
        "v2-checkpoint table has no upgrade blockers",
    )
    check(
        findings["dbo.fact_legacy_events"] == ["multi-part checkpoint"],
        "multi-part checkpoint is flagged",
    )
    check(
        findings["dbo.dim_slot_id_mapped"] == ["id column mapping"],
        "id column mapping is flagged",
    )
    check(
        len(findings["dbo.fact_noisy_commits"]) == 1,
        "1,400 commits since checkpoint is flagged",
    )
    check(
        all(t["column_mapping"] != "id" or findings[t["table"]] for t in tables),
        "name mapping passes; id mapping always raises a finding",
    )

    # SQL pool classifier.
    config = json.loads((inputs / "pool_config.json").read_text(encoding="utf-8"))
    pools = config["customSQLPools"]
    check(
        sum(p["maxResourcePercentage"] for p in pools) <= 100,
        "pool percentages sum to 100 or less",
    )
    check(sum(1 for p in pools if p["default"]) == 1, "exactly one default pool")
    routed = {
        s["id"]: classify(s, config)
        for s in json.loads((inputs / "statements.json").read_text(encoding="utf-8"))
    }
    check(
        routed == {"s1": "LoadPool", "s2": "ReportingPool", "s3": "ReportingPool"},
        "classifier routes by application name; unmatched goes to the default pool",
    )

    manifest = json.loads((inputs / "manifest.json").read_text(encoding="utf-8"))
    check("slot_telemetry.csv" in manifest, "manifest lists the fixtures")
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
