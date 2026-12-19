"""Rules for the table health part (analytics-lakehouse-table-health-check).

LOCAL SIMULATION - not executed in Fabric. The decision reads only
``PotentialAnomalyType`` from a row shaped like the documented output of
``sys.sp_get_table_health_metrics``. Counts and histograms only explain it.

Source (read 2026-12-19): https://learn.microsoft.com/sql/relational-databases/system-stored-procedures/sp-get-table-health-metrics-transact-sql?view=fabric
The procedure covers Lakehouse tables through the SQL analytics endpoint, not
Warehouse tables.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

LEARN_URL = "https://learn.microsoft.com/sql/relational-databases/system-stored-procedures/sp-get-table-health-metrics-transact-sql?view=fabric"
LEARN_READ_ON = "2026-12-19"

# Documented targets (Learn gives "2 million rows" and "1.2 GB" per file).
TARGET_ROWS_PER_FILE = 2_000_000
# Learn does not define GB. Demo assumption: 1.2 GiB.
TARGET_FILE_BYTES = 12 * 2**30 // 10

# Documented anomaly codes and descriptions.
ANOMALY_DESCRIPTIONS = {
    0: "None",
    1: "Invalid file statistics",
    2: "Many deleted rows",
    3: "Many small files",
    4: "No recent checkpoint",
}
# Documented recommended action per code: (action id, text).
ACTIONS = {
    0: ("no-action", "No action required."),
    1: (
        "investigate-then-optimize",
        "Investigate the Delta log; re-run ingestion or run OPTIMIZE to regenerate file metadata.",
    ),
    2: (
        "optimize-rewrite",
        "Run OPTIMIZE from Spark or the Lakehouse to rewrite files without deleted rows.",
    ),
    3: (
        "optimize-compact",
        "Run OPTIMIZE to compact small files; consider larger upstream batches.",
    ),
    4: (
        "optimize-or-checkpoint",
        "Run OPTIMIZE or trigger a checkpoint from Spark.",
    ),
}

ROW_BINS = (
    "[0]",
    "[1,10)",
    "[10,100)",
    "[100,1k)",
    "[1k,10k)",
    "[10k,100k)",
    "[100k,1M)",
    "[1M,10M)",
    "[10M+)",
)
SIZE_BINS = (
    "[0]",
    "[1,1KiB)",
    "[1KiB,16KiB)",
    "[16KiB,256KiB)",
    "[256KiB,4MiB)",
    "[4MiB,64MiB)",
    "[64MiB,1GiB)",
    "[1GiB,16GiB)",
    "[16GiB+)",
)
HISTOGRAM_FAMILIES = {
    "FileRowCount": ROW_BINS,
    "FileDeletedRowCount": ROW_BINS,
    "FileSize": SIZE_BINS,
}
SUMMARY_COLUMNS = (
    "SnapshotVersion",
    "CheckpointVersion",
    "PhysicalRowCount",
    "DeletedRowCount",
    "FileCount",
    "DeletedBitmapCount",
    "FileSizeInBytes",
)


@dataclass(frozen=True)
class Decision:
    """The action chosen from the anomaly type."""

    code: int
    description: str
    action_id: str
    action_text: str


def histogram_columns() -> list[str]:
    """All 27 documented histogram column names."""
    return [f"{fam}{b}" for fam, bins in HISTOGRAM_FAMILIES.items() for b in bins]


def decide(row: dict[str, Any]) -> Decision:
    """Pick the action from ``PotentialAnomalyType`` alone."""
    code = row["PotentialAnomalyType"]
    if code not in ACTIONS:
        raise ValueError(f"unknown PotentialAnomalyType {code!r}")
    action_id, text = ACTIONS[code]
    return Decision(code, ANOMALY_DESCRIPTIONS[code], action_id, text)


def row_problems(row: dict[str, Any]) -> list[str]:
    """Check that a fixture row has the documented shape and agrees with itself."""
    problems: list[str] = []
    for col in SUMMARY_COLUMNS:
        if col not in row:
            problems.append(f"missing column {col}")
    valid = set(histogram_columns())
    for name in row.get("histogram", {}):
        if name not in valid:
            problems.append(f"unknown histogram column {name}")
    code = row.get("PotentialAnomalyType")
    if code not in ANOMALY_DESCRIPTIONS:
        problems.append("unknown PotentialAnomalyType")
    elif row.get("PotentialAnomalyDescription") != ANOMALY_DESCRIPTIONS[code]:
        problems.append("PotentialAnomalyDescription does not match the code")
    if problems:
        return problems
    for fam in HISTOGRAM_FAMILIES:
        total = sum(v for k, v in row["histogram"].items() if k.startswith(fam + "["))
        if total != row["FileCount"]:
            problems.append(
                f"{fam} bins add up to {total}, FileCount is {row['FileCount']}"
            )
    if row["DeletedRowCount"] > row["PhysicalRowCount"]:
        problems.append("DeletedRowCount exceeds PhysicalRowCount")
    return problems


def explain(row: dict[str, Any]) -> list[str]:
    """Lines that explain the decision. They never change it."""
    count = row["FileCount"]
    if count == 0:
        return ["empty table: no data files, all histogram values 0"]
    avg_rows = row["PhysicalRowCount"] // count
    avg_bytes = row["FileSizeInBytes"] // count
    rows_note = "below" if avg_rows < TARGET_ROWS_PER_FILE else "at or above"
    size_note = "below" if avg_bytes < TARGET_FILE_BYTES else "at or above"
    ratio = row["DeletedRowCount"] / row["PhysicalRowCount"]
    lines = [
        f"avg rows per file {avg_rows:,} ({rows_note} the documented {TARGET_ROWS_PER_FILE:,})",
        f"avg file size {avg_bytes:,} bytes ({size_note} the 1.2 GB target)",
        f"deleted rows {row['DeletedRowCount']:,} of {row['PhysicalRowCount']:,} ({ratio:.1%}); Learn gives no threshold",
        f"files with a delete bitmap: {row['DeletedBitmapCount']}",
    ]
    checkpoint = row["CheckpointVersion"]
    if checkpoint is None:
        lines.append("no checkpoint exists")
    else:
        gap = row["SnapshotVersion"] - checkpoint
        lines.append(
            f"snapshot {row['SnapshotVersion']}, checkpoint {checkpoint} (gap {gap})"
        )
    if row["PotentialAnomalyType"] == 1:
        lines.append(
            "type 1: Learn says the procedure cannot reliably assess the table, so treat these counts with care"
        )
    return lines
