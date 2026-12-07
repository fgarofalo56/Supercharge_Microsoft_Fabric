"""LOCAL SIMULATION for the catalog / open mirroring demo (group 03). Not executed in Fabric.

Models (a) metadata-only catalog mirroring - visibility filters, schema/table
selection and automatic metadata sync - and (b) the open-mirroring landing-zone
contract (``_metadata.json`` keys, 20-digit sequential files, ``__rowMarker__``
semantics) against deterministic inputs. It never contacts a catalog, OneLake or
Fabric; passing it is not evidence that any mirrored catalog works. The catalog
selection model is taken from the Azure Databricks and AWS Glue mirroring
articles; Dremio and Google behavior must be observed in the portal.
Exit code is 0 when every local assertion holds, 1 otherwise.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable

DEFAULT_INPUTS = Path(__file__).resolve().parent / "sample_inputs" / "generated"
Ctx = dict[str, object]
Tree = dict[str, dict[str, list[dict[str, str]]]]

ROW_IDS = [
    "dm-mirror-databricks-catalog",
    "dm-mirror-open-mirroring",
    "dm-mirror-dremio-catalog",
    "dm-mirror-aws-glue",
    "dm-mirror-google-lakehouse-catalog",
    "dm-mirror-azure-monitor",
]


def visible_tables(
    tree: Tree, catalog: str, databricks_rules: bool = False
) -> dict[str, list[str]]:
    """Tables a mirrored catalog would list. Databricks hides views/metric views/non-Delta external."""
    out: dict[str, list[str]] = {}
    for schema, tables in tree[catalog].items():
        keep = []
        for t in tables:
            if databricks_rules and (
                t["kind"] in {"view", "metric_view"}
                or (t["kind"] == "external" and t["format"] != "delta")
            ):
                continue
            keep.append(t["name"])
        out[schema] = keep
    return out


def select(
    visible: dict[str, list[str]],
    unselect_schemas: set[str],
    exclude: set[tuple[str, str]],
) -> dict[str, list[str]]:
    """Selection model: unselecting a schema drops its tables; tables can be excluded."""
    return {
        s: [t for t in ts if (s, t) not in exclude]
        for s, ts in visible.items()
        if s not in unselect_schemas
    }


def replay(tree: Tree, events: list[dict[str, str]], catalog: str) -> Tree:
    """Apply metadata events for one catalog to a copy of the tree."""
    new = copy.deepcopy(tree)
    for ev in events:
        if ev["catalog"] != catalog:
            continue
        schemas = new[catalog]
        if ev["action"] == "add_schema":
            schemas.setdefault(ev["schema"], [])
        elif ev["action"] == "remove_schema":
            schemas.pop(ev["schema"], None)
        elif ev["action"] == "add_table":
            schemas.setdefault(ev["schema"], []).append(
                {"name": ev["table"], "format": ev["format"], "kind": ev["kind"]}
            )
        elif ev["action"] == "remove_table":
            schemas[ev["schema"]] = [
                t for t in schemas[ev["schema"]] if t["name"] != ev["table"]
            ]
    return new


def load_landing(
    zone: Path,
) -> tuple[dict[str, object], list[tuple[str, list[dict[str, str]], list[str]]]]:
    """Read ``_metadata.json`` and the data files in name order."""
    meta = json.loads((zone / "_metadata.json").read_text(encoding="utf-8"))
    files = []
    for path in sorted(zone.glob("*.csv")):
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            files.append((path.stem, list(reader), list(reader.fieldnames or [])))
    return meta, files


def validate_files(
    files: list[tuple[str, list[dict[str, str]], list[str]]],
) -> list[str]:
    """Landing-zone format rules: 20-digit continuous names; marker is the last column."""
    errors: list[str] = []
    numbers = []
    for name, _rows, header in files:
        if not re.fullmatch(r"\d{20}", name):
            errors.append(f"{name}: file name must be 20 digits")
        else:
            numbers.append(int(name))
        if "__rowMarker__" in header and header[-1] != "__rowMarker__":
            errors.append(f"{name}: __rowMarker__ must be the final column")
    if numbers and numbers != list(range(numbers[0], numbers[0] + len(numbers))):
        errors.append("file numbers must be continuous and monotonically increasing")
    return errors


def apply_landing(
    files: list[tuple[str, list[dict[str, str]], list[str]]], key: str
) -> dict[str, dict[str, str]]:
    """Apply rows in file/row order using the documented __rowMarker__ semantics."""
    dest: dict[str, dict[str, str]] = {}
    for _name, rows, _hdr in files:
        for r in rows:
            marker = r.get("__rowMarker__")
            data = {k: v for k, v in r.items() if k != "__rowMarker__" and v != ""}
            k = r[key]
            if marker in (None, "", "0"):
                dest[k] = data  # insert (initial load has no marker)
            elif marker in {"1", "4"}:
                dest[k] = data  # update, or insert when missing (update/upsert)
            elif marker == "2":
                dest.pop(k, None)  # delete; deleting a missing key is a no-op
            else:
                raise AssertionError(f"unknown __rowMarker__ {marker}")
    return dest


def set_key_columns(existing: list[str] | None, new: list[str]) -> list[str]:
    """keyColumns can be added later but never changed once set."""
    if existing is not None and existing != new:
        raise ValueError("keyColumns cannot be changed once set")
    return new


# --- per-row assertions -----------------------------------------------------


def a_databricks(ctx: Ctx) -> None:
    tree: Tree = ctx["tree"]  # type: ignore[assignment]
    vis = visible_tables(tree, "databricks_main", databricks_rules=True)
    assert vis["retail_raw"] == ["customers", "orders"], (
        "views and non-Delta external tables hidden"
    )
    assert vis["retail_secure"] == [], "views / metric views are not shown"
    sel = select(vis, {"retail_curated"}, {("retail_raw", "orders")})
    assert "retail_curated" not in sel and sel["retail_raw"] == ["customers"]
    assert select(vis, set(), set())["retail_curated"] == [
        "fact_sales",
        "dim_product",
    ], "reselecting restores all"
    mirrored = {f"{s}.{t}": {"kind": "shortcut"} for s, ts in vis.items() for t in ts}
    assert mirrored and all("rows" not in v for v in mirrored.values()), (
        "metadata only: no data copied"
    )
    after = replay(tree, ctx["events"], "databricks_main")  # type: ignore[arg-type]
    synced = visible_tables(after, "databricks_main", databricks_rules=True)
    assert (
        "fact_returns" in synced["retail_curated"]
        and "orders" not in synced["retail_raw"]
    )
    assert "retail_ml" in synced
    static = visible_tables(tree, "databricks_main", databricks_rules=True)
    assert "fact_returns" not in static["retail_curated"], (
        "auto-sync off: new tables absent"
    )


def a_open_mirroring(ctx: Ctx) -> None:
    meta, files = load_landing(ctx["zone"])  # type: ignore[arg-type]
    assert meta == {"keyColumns": ["txn_id"]}
    assert validate_files(files) == []
    dest = apply_landing(files, "txn_id")
    m = ctx["manifest"]
    assert len(dest) == m["expected_final_rows"]  # type: ignore[index]
    assert dest["3"]["amount_cents"] == "88800", (
        "same key updated twice: last row wins (order matters)"
    )
    assert dest["5"]["amount_cents"] == "99900", "upsert on an existing key updates"
    assert "500" in dest, "upsert on a missing key inserts"
    assert "20" not in dest and "21" not in dest, "deletes applied"
    assert "9999" not in dest, "delete of a missing key is a no-op"
    assert "30" not in dest and "1030" in dest, (
        "key change = delete old key + insert new key"
    )
    reordered = [
        files[0],
        (files[1][0], list(reversed(files[1][1])), files[1][2]),
        files[2],
    ]
    assert apply_landing(reordered, "txn_id")["3"]["amount_cents"] != "88800", (
        "row order is significant"
    )
    gap = [files[0], files[2]]
    assert any("continuous" in e for e in validate_files(gap))
    bad_header = [("00000000000000000009", [], ["__rowMarker__", "txn_id"])]
    assert any("final column" in e for e in validate_files(bad_header))
    assert any("20 digits" in e for e in validate_files([("1", [], ["txn_id"])]))
    keys = set_key_columns(None, ["txn_id"])
    try:
        set_key_columns(keys, ["other"])
    except ValueError:
        pass
    else:
        raise AssertionError("changing keyColumns must be rejected")


def _generic_catalog(ctx: Ctx, catalog: str, expect_schemas: set[str]) -> None:
    tree: Tree = ctx["tree"]  # type: ignore[assignment]
    vis = visible_tables(tree, catalog)
    assert set(vis) == expect_schemas
    sel = select(vis, {sorted(vis)[0]}, set())
    assert sorted(vis)[0] not in sel, "unselecting a schema unselects its tables"
    assert select(vis, set(), set()) == vis, "reselecting restores all tables"


def a_dremio(ctx: Ctx) -> None:
    _generic_catalog(ctx, "dremio_demo", {"fraud"})


def a_glue(ctx: Ctx) -> None:
    _generic_catalog(ctx, "aws_glue_demo", {"payments", "risk"})
    tree: Tree = ctx["tree"]  # type: ignore[assignment]
    after = replay(tree, ctx["events"], "aws_glue_demo")  # type: ignore[arg-type]
    vis = visible_tables(after, "aws_glue_demo")
    assert "refunds" in vis["payments"], (
        "auto-sync includes newly created Iceberg tables in selected databases"
    )
    assert "risk" not in vis, "database removal is reflected"


def a_google(ctx: Ctx) -> None:
    _generic_catalog(ctx, "google_demo", {"ledger"})


def a_monitor(ctx: Ctx) -> None:
    logs = ctx["logs"]
    m = ctx["manifest"]
    assert len(logs) == m["log_rows"]  # type: ignore[arg-type,index]
    counts: dict[str, int] = {}
    for r in logs:  # type: ignore[union-attr]
        counts[r["category"]] = counts.get(r["category"], 0) + 1
    assert sum(counts.values()) == m["log_rows"]  # type: ignore[index]
    durations = sorted(int(r["duration_ms"]) for r in logs)  # type: ignore[union-attr]
    p95 = durations[int(0.95 * (len(durations) - 1))]
    assert 0 < p95 <= 4000
    errors = [r for r in logs if r["level"] == "Error"]  # type: ignore[union-attr]
    assert 0 < len(errors) < len(logs)  # type: ignore[arg-type]


ASSERTIONS: dict[str, Callable[[Ctx], None]] = {
    "dm-mirror-databricks-catalog": a_databricks,
    "dm-mirror-open-mirroring": a_open_mirroring,
    "dm-mirror-dremio-catalog": a_dremio,
    "dm-mirror-aws-glue": a_glue,
    "dm-mirror-google-lakehouse-catalog": a_google,
    "dm-mirror-azure-monitor": a_monitor,
}


def load_ctx(inputs: Path) -> Ctx:
    """Load generated inputs; exit 2 with guidance when they are missing."""
    needed = [
        "catalog_tree.json",
        "catalog_events.json",
        "monitor_logs.csv",
        "manifest.json",
        "landing_zone/Transactions/_metadata.json",
    ]
    missing = [n for n in needed if not (inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {inputs}: {', '.join(missing)}. "
            "Run generate_sample_inputs.py first.\n"
        )
        raise SystemExit(2)

    def js(name: str) -> object:
        return json.loads((inputs / name).read_text(encoding="utf-8"))

    with (inputs / "monitor_logs.csv").open(newline="", encoding="utf-8") as handle:
        logs = list(csv.DictReader(handle))
    return {
        "tree": js("catalog_tree.json"),
        "events": js("catalog_events.json"),
        "manifest": js("manifest.json"),
        "zone": inputs / "landing_zone" / "Transactions",
        "logs": logs,
    }


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 03).")
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    ctx = load_ctx(args.inputs)
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)")
    failures = 0
    for row_id in ROW_IDS:
        try:
            ASSERTIONS[row_id](ctx)
            print(f"PASS  {row_id}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {row_id}: {exc}")
    print(f"{len(ROW_IDS) - failures}/{len(ROW_IDS)} local assertions passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
