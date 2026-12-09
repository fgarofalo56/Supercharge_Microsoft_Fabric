"""LOCAL SIMULATION of materialized lake view (MLV) refresh semantics.

This is NOT Fabric execution. It models, with pandas, the documented behaviour:
incremental refresh driven by Change Data Feed rows must equal a full
recompute; REFRESH_HINT keys must be unique and non-null; a source schema
change forces a full refresh; CHECK constraints drop or fail rows; PySpark
authored MLVs always refresh fully.

Docs: https://learn.microsoft.com/fabric/data-engineering/materialized-lake-views/optimal-refresh-handling-deletes-updates
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

DEFAULT_INPUTS = Path(__file__).resolve().parent / "sample_inputs" / "generated"
KEY = "txn_id"


def mlv_definition(source: pd.DataFrame) -> pd.DataFrame:
    """The MLV query: drop negative amounts (constraint), add a fee column."""
    kept = source[source["amount"] >= 0].copy()
    kept["fee"] = (kept["amount"] * 0.02).round(2)
    return kept.sort_values(KEY).reset_index(drop=True)


def apply_changes(source: pd.DataFrame, changes: pd.DataFrame) -> pd.DataFrame:
    """Apply CDF-shaped rows to the source table (insert / update / delete)."""
    cols = list(source.columns)
    deleted = changes.loc[changes["_change_type"] == "delete", KEY]
    upserts = changes[changes["_change_type"].isin(["insert", "update_postimage"])]
    out = source[~source[KEY].isin(deleted) & ~source[KEY].isin(upserts[KEY])]
    return pd.concat([out, upserts[cols]], ignore_index=True)


def incremental_refresh(
    view: pd.DataFrame,
    changes: pd.DataFrame,
    schema_changed: bool,
    source: pd.DataFrame,
) -> tuple[pd.DataFrame, str, int]:
    """Refresh using the unique-key hint. Returns (view, mode, rows_touched)."""
    if schema_changed:
        return mlv_definition(source), "full", len(source)
    touched = changes.copy()
    gone = touched.loc[touched["_change_type"] == "delete", KEY]
    upserts = touched[touched["_change_type"].isin(["insert", "update_postimage"])]
    rebuilt = mlv_definition(upserts.drop(columns="_change_type"))
    keep = view[~view[KEY].isin(gone) & ~view[KEY].isin(upserts[KEY])]
    merged = pd.concat([keep, rebuilt], ignore_index=True).sort_values(KEY)
    return merged.reset_index(drop=True), "incremental", len(touched)


def check_hint_unique(view: pd.DataFrame, cols: list[str]) -> tuple[int, int]:
    """Mirror the documented duplicate and NULL-key checks."""
    dupes = int((view.groupby(cols).size() > 1).sum())
    nulls = int(view[cols[0]].isna().sum())
    return dupes, nulls


def constraint_filter(df: pd.DataFrame, mode: str) -> pd.DataFrame:
    """CHECK (amount >= 0) ON MISMATCH DROP | FAIL."""
    bad = df["amount"] < 0
    if mode == "FAIL" and bad.any():
        raise ValueError(f"constraint violated by {int(bad.sum())} rows")
    return df[~bad]


def pyspark_refresh_mode(requested: str) -> str:
    """PySpark-authored MLVs (preview) are always refreshed in full."""
    return "full"


def validate_refresh_mlv_args(name: str, refresh_mode: str = "optimal") -> None:
    """Shape of notebookutils.lakehouse.refreshMlv(name, refreshMode)."""
    if not name:
        raise ValueError("name is required")
    if refresh_mode not in {"optimal", "full"}:
        raise ValueError("refreshMode must be 'optimal' or 'full'")


def run(inputs: Path) -> list[str]:
    initial = pd.read_csv(inputs / "initial.csv")
    changes = pd.read_csv(inputs / "changes.csv")
    log: list[str] = []

    def check(label: str, ok: bool, detail: str) -> None:
        if not ok:
            raise AssertionError(f"FAIL {label}: {detail}")
        log.append(f"PASS {label}: {detail}")

    view = mlv_definition(initial)
    check(
        "initial-view-rows",
        len(view) == len(initial) - 20,
        f"{len(view)} rows (20 negative amounts dropped)",
    )

    # Cycle 1: inserts only, 2: updates only, 3: deletes only, 4: all three.
    cycles = {
        "insert": changes[changes["_change_type"] == "insert"],
        "update": changes[changes["_change_type"] == "update_postimage"],
        "delete": changes[changes["_change_type"] == "delete"],
        "mixed": changes,
    }
    for name, batch in cycles.items():
        src = apply_changes(initial, batch)
        inc, mode, touched = incremental_refresh(view, batch, False, src)
        full = mlv_definition(src)
        same = inc.equals(full)
        check(
            f"incremental-equals-full-{name}",
            same and mode == "incremental" and touched == len(batch),
            f"mode={mode} touched={touched} rows={len(inc)} full_rows={len(full)}",
        )
    check(
        "incremental-touches-less",
        len(changes) < len(initial),
        f"{len(changes)} change rows vs {len(initial)} source rows",
    )

    src = apply_changes(initial, changes)
    _, mode, touched = incremental_refresh(view, changes, True, src)
    check(
        "schema-change-falls-back-to-full",
        mode == "full" and touched == len(src),
        f"mode={mode} touched={touched}",
    )

    dupes, nulls = check_hint_unique(view, [KEY])
    check(
        "refresh-hint-key-unique",
        dupes == 0 and nulls == 0,
        f"duplicate_keys={dupes} null_keys={nulls}",
    )
    bad = pd.concat([view, view.head(3)], ignore_index=True)
    dupes, _ = check_hint_unique(bad, [KEY])
    check("duplicate-key-detected", dupes == 3, f"duplicate_keys={dupes} (3 injected)")

    dropped = len(initial) - len(constraint_filter(initial, "DROP"))
    check("constraint-drop", dropped == 20, f"dropped={dropped}")
    try:
        constraint_filter(initial, "FAIL")
        check("constraint-fail", False, "no error raised")
    except ValueError as exc:
        check("constraint-fail", "20 rows" in str(exc), str(exc))

    check(
        "pyspark-authoring-full-only",
        pyspark_refresh_mode("optimal") == "full",
        "requested optimal -> full",
    )
    validate_refresh_mlv_args("cage_txn_mlv", "optimal")
    try:
        validate_refresh_mlv_args("cage_txn_mlv", "incremental")
        check("refreshMlv-args", False, "bad mode accepted")
    except ValueError:
        check("refreshMlv-args", True, "'incremental' rejected; optimal/full accepted")
    return log


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args()
    if not (args.inputs / "initial.csv").exists():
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
