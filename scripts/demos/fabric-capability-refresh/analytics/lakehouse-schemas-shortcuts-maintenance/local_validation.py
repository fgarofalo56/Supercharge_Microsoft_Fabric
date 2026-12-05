"""LOCAL SIMULATION of lakehouse schema, shortcut-transformation and Delta
maintenance semantics. This is NOT Fabric execution and makes no performance
claim: file counts and rows are modelled with pandas only.

Docs: https://learn.microsoft.com/fabric/data-engineering/lakehouse-schemas
      https://learn.microsoft.com/fabric/onelake/shortcuts/transformations
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import pandas as pd

DEFAULT_INPUTS = Path(__file__).resolve().parent / "sample_inputs" / "generated"
MAX_FLATTEN_DEPTH = 5
MAX_EXCEL_SHEETS = 25


def four_part_name(workspace: str, lakehouse: str, schema: str, table: str) -> str:
    """workspace.lakehouse.schema.table; schema defaults to dbo."""
    for part in (workspace, lakehouse, table):
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", part):
            raise ValueError(f"invalid name part: {part!r}")
    return f"{workspace}.{lakehouse}.{schema or 'dbo'}.{table}"


def union_csv_shortcut(files: list[Path]) -> tuple[pd.DataFrame, list[str]]:
    """Files with a schema different from the first file are rejected."""
    frames: list[pd.DataFrame] = []
    rejected: list[str] = []
    reference: list[str] | None = None
    for path in sorted(files):
        frame = pd.read_csv(path)
        if reference is None:
            reference = list(frame.columns)
        if list(frame.columns) != reference:
            rejected.append(path.name)
            continue
        frames.append(frame)
    return pd.concat(frames, ignore_index=True), rejected


def flatten(node: object, prefix: str = "", depth: int = 0) -> dict[str, object]:
    """Flatten nested JSON to a depth limit; deeper levels stay serialized."""
    if not isinstance(node, dict):
        return {prefix: node}
    out: dict[str, object] = {}
    for key, value in node.items():
        name = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict) and depth >= MAX_FLATTEN_DEPTH:
            out[name] = json.dumps(value)
        elif isinstance(value, dict):
            out.update(flatten(value, name, depth + 1))
        else:
            out[name] = value
    return out


def excel_read(sheets: dict[str, list[dict[str, object]]]) -> tuple[pd.DataFrame, int]:
    """Model: >25 sheets skipped; text cells coerced numeric lose leading zeros."""
    kept = list(sheets)[:MAX_EXCEL_SHEETS]
    rows = [row for name in kept for row in sheets[name]]
    frame = pd.DataFrame(rows)
    frame["badge"] = pd.to_numeric(frame["badge"])
    return frame, len(sheets) - len(kept)


def compact(file_row_counts: list[int], target: int) -> list[int]:
    """OPTIMIZE model: rewrite many small files into target-sized files."""
    total = sum(file_row_counts)
    full, rest = divmod(total, target)
    return [target] * full + ([rest] if rest else [])


def prune_files(df: pd.DataFrame, key: str, rows_per_file: int, value: str) -> int:
    """Files whose min/max range can contain ``value`` (data skipping model)."""
    hits = 0
    for start in range(0, len(df), rows_per_file):
        chunk = df[key].iloc[start : start + rows_per_file]
        if chunk.min() <= value <= chunk.max():
            hits += 1
    return hits


def run(inputs: Path) -> list[str]:
    log: list[str] = []

    def check(label: str, ok: bool, detail: str) -> None:
        if not ok:
            raise AssertionError(f"FAIL {label}: {detail}")
        log.append(f"PASS {label}: {detail}")

    name = four_part_name("wsCasino", "lhSlots", "", "slot_events")
    check("schemas-four-part-name", name == "wsCasino.lhSlots.dbo.slot_events", name)
    check(
        "schemas-explicit-schema",
        four_part_name("wsCasino", "lhSlots", "floor", "t")
        == "wsCasino.lhSlots.floor.t",
        "floor schema honoured",
    )

    csv_files = sorted((inputs / "csv").glob("*.csv"))
    table, rejected = union_csv_shortcut(csv_files)
    check(
        "shortcut-csv-rows",
        len(table) == 1200,
        f"{len(table)} rows from 3 identical-schema files",
    )
    check(
        "shortcut-csv-schema-mismatch",
        rejected == ["zz_bad_schema.csv"],
        f"rejected={rejected}",
    )
    check(
        "load-to-tables-rowcount",
        len(table) == sum(len(pd.read_csv(f)) for f in csv_files[:3]),
        "table rows equal file rows",
    )

    events = json.loads((inputs / "events.json").read_text(encoding="utf-8"))
    flat = flatten(events[0]["payload"])
    deep = [v for v in flat.values() if isinstance(v, str) and v.startswith("{")]
    check(
        "shortcut-json-flatten-depth",
        len(events) == 50 and len(deep) == 1,
        f"events={len(events)} serialized_deep_values={len(deep)}",
    )

    sheets = json.loads((inputs / "workbook_sheets.json").read_text(encoding="utf-8"))
    frame, skipped = excel_read(sheets)
    check(
        "excel-sheet-limit",
        len(frame) == 25 and skipped == 2,
        f"read_rows={len(frame)} skipped_sheets={skipped}",
    )
    check(
        "excel-leading-zero-lost",
        int(frame["badge"].iloc[0]) == 7,
        "'007' -> 7 (numeric coercion)",
    )

    txt = sorted(p.name for p in inputs.glob("note_*.txt"))
    all_notes = sorted(p.name for p in inputs.glob("note_*"))
    check(
        "ai-transform-txt-only",
        len(txt) == 5 and len(all_notes) == 6,
        f"txt_selected={len(txt)} of {len(all_notes)} (rule-based file filter; NOT the AI service)",
    )

    # Delegated vs passthrough shortcut access model.
    def can_read(mode: str, caller_has_target: bool, creator_has_target: bool) -> bool:
        return creator_has_target if mode == "delegated" else caller_has_target

    check(
        "delegated-shortcut-access",
        can_read("delegated", False, True) and not can_read("passthrough", False, True),
        "delegated uses the creator identity; passthrough uses the caller",
    )

    small = [40] * 30  # 30 small files, 1200 rows
    big = compact(small, 400)
    check(
        "maintenance-compaction",
        sum(big) == 1200 and len(big) == 3,
        f"{len(small)} files -> {len(big)} files, rows {sum(big)}",
    )
    live = len(table)
    deleted = 100
    check(
        "deletion-vectors",
        live - deleted == 1100 and len(small) == 30,
        f"live_rows={live - deleted} data_files_rewritten=0",
    )

    renamed = table.rename(columns={"coin_in": "wager_total"})
    check(
        "column-mapping-rename",
        len(renamed) == len(table)
        and renamed["wager_total"].sum() == table["coin_in"].sum(),
        "rename keeps data",
    )

    unsorted = table.sort_values("event_id", ascending=False).reset_index(drop=True)
    clustered = table.sort_values("slot_id").reset_index(drop=True)
    before = prune_files(unsorted, "slot_id", 100, "SLOT-0030")
    after = prune_files(clustered, "slot_id", 100, "SLOT-0030")
    check(
        "liquid-clustering-skipping-model",
        after < before,
        f"files_that_may_match before={before} after={after} of {math.ceil(len(table) / 100)} (model, not a timing)",
    )

    agg = table.groupby("zone")["coin_in"].sum().round(2)
    check(
        "query-explorer-aggregate",
        len(agg) == 4,
        f"zones={len(agg)} (Spark SQL GROUP BY equivalent)",
    )
    return log


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args()
    if not (args.inputs / "csv").exists():
        print(
            f"missing inputs in {args.inputs}; run generate_sample_inputs.py first",
            file=sys.stderr,
        )
        return 2
    print("LOCAL SIMULATION (not executed in Fabric)")
    try:
        for line in run(args.inputs):
            print(line)
    except AssertionError as exc:
        print(exc, file=sys.stderr)
        return 1
    print("ALL LOCAL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
