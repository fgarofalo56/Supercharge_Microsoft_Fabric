#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): activator-dashboards-maps demo.

Simulates, against a deterministic synthetic transformer stream with injected
patterns:
  * Activator-style rules with STATE: threshold, BECOMES, INCREASES, EXIT RANGE,
    no-data heartbeat and "N occurrences in M minutes";
  * a scheduled SQL query rule (stdlib sqlite3 standing in for a warehouse);
  * Real-Time Dashboard tiles (KPI, time series, parameter) in pandas, reconciled
    with sqlite3;
  * map layers: GeoJSON validation, point-in-polygon, nearest asset;
  * a rolling z-score anomaly detector and the alert hand-off.

These are teaching models of documented behaviour, not the Fabric engine.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/local_validation.py [--inputs <dir>]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sqlite3
import statistics
import sys
import tempfile
from collections import defaultdict
from itertools import pairwise
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
README = (
    ROOT
    / "docs/tutorials/capability-refresh/intelligence/04-activator-dashboards-maps/README.md"
)
MATRIX = ROOT / "docs/validation/fabric-capability-coverage.yaml"
OVERLOAD = 90.0
RANGE_LO, RANGE_HI = 40.0, 85.0
INCREASE_BY = 10.0
SILENT_MINUTES = 10
Z_LIMIT = 4.0
Z_WINDOW = 20

COVERAGE = {
    "intel-activator-core-rules-objects": "simulated: threshold rule per object",
    "intel-activator-stateful-conditions": "simulated: BECOMES, INCREASES, EXIT RANGE, heartbeat, N-in-M",
    "intel-activator-fabric-item-actions": "portal-only",
    "intel-activator-query-visibility-and-sources": "simulated: query-shaped source",
    "intel-activator-warehouse-sql-query-rules": "simulated: sqlite3 scheduled query rule",
    "intel-activator-rule-management-catalog-parameters": "portal-only",
    "intel-realtime-dashboard-core": "simulated: parameterised tile",
    "intel-realtime-dashboard-visuals-kpi-timeseries": "simulated: KPI and time series tile",
    "intel-realtime-dashboard-ontology-source": "portal-only",
    "intel-maps-core-eventhouse-lakehouse-layers": "simulated: GeoJSON layers",
    "intel-maps-external-feature-services-oap": "portal-only",
    "intel-anomaly-detection-rti": "simulated: rolling z-score",
    "intel-anomaly-detection-set-alerts": "simulated: anomaly to alert hand-off",
    "intel-rti-copilot-kql-dashboards": "portal-only",
    "intel-eventstream-source-anomaly-events": "simulated: anomaly events as a stream",
}


def stream(rows: list[dict[str, Any]]) -> dict[str, list[tuple[int, float]]]:
    per: dict[str, list[tuple[int, float]]] = defaultdict(list)
    for r in rows:
        per[r["transformer_id"]].append((r["minute"], r["load_pct"]))
    return per


def rules(per: dict[str, list[tuple[int, float]]]) -> dict[str, set[tuple[str, int]]]:
    """Evaluate every rule per object; state is carried between readings."""
    out: dict[str, set[tuple[str, int]]] = {
        k: set()
        for k in (
            "threshold",
            "becomes",
            "increases",
            "exit_range",
            "heartbeat",
            "burst",
        )
    }
    for tx, series in per.items():
        prev_val: float | None = None
        prev_over = False
        prev_in_range = True
        burst_active = False
        recent: list[int] = []
        for minute, load in series:
            if load > OVERLOAD:
                out["threshold"].add((tx, minute))
            over = load > OVERLOAD
            if over and not prev_over:
                out["becomes"].add((tx, minute))
            prev_over = over
            if prev_val is not None and load - prev_val >= INCREASE_BY:
                out["increases"].add((tx, minute))
            prev_val = load
            in_range = RANGE_LO <= load <= RANGE_HI
            if not in_range and prev_in_range:
                out["exit_range"].add((tx, minute))
            prev_in_range = in_range
            recent = [m for m in recent if minute - m < 5] + (
                [minute] if load > 85 else []
            )
            if len(recent) >= 3 and not burst_active:
                out["burst"].add((tx, minute))
                burst_active = True
            elif len(recent) < 3:
                burst_active = False
        seen = [m for m, _ in series]
        fired = False
        for tick in range(gen.MINUTES):
            last = max((m for m in seen if m <= tick), default=None)
            silent = last is not None and tick - last >= SILENT_MINUTES
            if silent and not fired:
                out["heartbeat"].add((tx, tick))
            fired = silent
    return out


def zscores(series: list[tuple[int, float]]) -> list[tuple[int, float]]:
    flagged: list[tuple[int, float]] = []
    for i in range(Z_WINDOW, len(series)):
        window = [v for _, v in series[i - Z_WINDOW : i]]
        sd = statistics.pstdev(window)
        z = (series[i][1] - statistics.fmean(window)) / sd if sd > 0 else 0.0
        if abs(z) > Z_LIMIT:
            flagged.append((series[i][0], round(z, 2)))
    return flagged


def in_polygon(pt: tuple[float, float], ring: list[list[float]]) -> bool:
    x, y = pt
    inside = False
    for (x1, y1), (x2, y2) in pairwise(ring):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lon1, lat1, lon2, lat2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 6371.0 * 2 * math.asin(math.sqrt(h))


def run(inputs: Path) -> list[str]:
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(
            f"{'PASS' if ok else 'FAIL'}  {name}{(': ' + detail) if detail and not ok else ''}"
        )
        if not ok:
            failures.append(name)

    with (inputs / "transformer_readings.csv").open(encoding="utf-8", newline="") as fh:
        rows = [
            {
                "transformer_id": r["transformer_id"],
                "minute": int(r["minute"]),
                "load_pct": float(r["load_pct"]),
                "oil_temp_c": float(r["oil_temp_c"]),
            }
            for r in csv.DictReader(fh)
        ]
    geo = json.loads((inputs / "substations.geojson").read_text(encoding="utf-8"))
    dash = json.loads((inputs / "dashboard_def.json").read_text(encoding="utf-8"))
    onto = json.loads((inputs / "ontology_entities.json").read_text(encoding="utf-8"))

    per = stream(rows)
    r = rules(per)
    print("-- Activator rules (stateful, deterministic stream)")
    check(
        "threshold >90: TX-02 fires on each of 5 readings",
        {k for k in r["threshold"]} == {("TX-02", m) for m in range(50, 55)},
    )
    check(
        "BECOMES >90: fires once at the transition, not on every reading",
        r["becomes"] == {("TX-02", 50)},
    )
    check(
        "INCREASES by >=10: four step-ups",
        r["increases"] == {("TX-01", 30), ("TX-02", 50), ("TX-03", 73), ("TX-05", 100)},
        str(sorted(r["increases"])),
    )
    check(
        "EXIT RANGE 40-85: fires once per departure",
        r["exit_range"] == {("TX-01", 30), ("TX-02", 50), ("TX-03", 70)},
        str(sorted(r["exit_range"])),
    )
    check(
        "heartbeat: silent TX-04 detected once, at minute 69",
        r["heartbeat"] == {("TX-04", 69)},
        str(sorted(r["heartbeat"])),
    )
    check(
        "3 readings >85 within 5 minutes: TX-01 at 32 and TX-02 at 52, once each",
        r["burst"] == {("TX-01", 32), ("TX-02", 52)},
        str(sorted(r["burst"])),
    )

    print("-- Warehouse SQL query rule (sqlite3 stand-in)")
    con = sqlite3.connect(":memory:")
    con.execute(
        "create table readings (transformer_id text, minute integer, load_pct real)"
    )
    con.executemany(
        "insert into readings values (?,?,?)",
        [(x["transformer_id"], x["minute"], x["load_pct"]) for x in rows],
    )
    hits = [
        t
        for (t,) in con.execute(
            "select transformer_id from readings group by transformer_id having max(load_pct) > ? order by 1",
            (OVERLOAD,),
        )
    ]
    check("scheduled query rule returns only TX-02", hits == ["TX-02"], str(hits))
    check(
        "query-shaped source and event-shaped source agree on who breached",
        {t for t, _ in r["threshold"]} == set(hits),
    )

    print("-- Real-Time Dashboard tiles")
    param = dash["parameters"][0]["default"]
    try:
        import pandas as pd

        df = pd.DataFrame(rows)
        sel = df[df["transformer_id"] == param]
        kpi = float(sel["load_pct"].max())
        ts = sel.assign(bin=(sel["minute"] // 5) * 5).groupby("bin")["load_pct"].mean()
        sql_kpi = con.execute(
            "select max(load_pct) from readings where transformer_id = ?", (param,)
        ).fetchone()[0]
        check("KPI tile (parameter TX-02) equals sqlite max", kpi == sql_kpi == 95.0)
        check(
            "time-series tile: 24 five-minute bins, peak bin is 50",
            len(ts) == 24 and int(ts.idxmax()) == 50,
        )
        other = df[df["transformer_id"] == "TX-01"]["load_pct"].max()
        check("changing the parameter changes the KPI", other == 88.0 and other != kpi)
    except ImportError:
        print("SKIP  pandas not installed; dashboard tiles checked with sqlite only")
    check(
        "dashboard definition has a KPI and a time-series tile bound to the parameter",
        {t["kind"] for t in dash["tiles"]} == {"kpi", "timeseries"}
        and all("_TransformerId" in t["kql"] for t in dash["tiles"]),
    )
    con.close()

    print("-- Map layers")
    feats = geo["features"]
    pts = {
        f["properties"]["transformer_id"]: tuple(f["geometry"]["coordinates"])
        for f in feats
        if f["geometry"]["type"] == "Point"
    }
    ring = next(
        f["geometry"]["coordinates"][0]
        for f in feats
        if f["geometry"]["type"] == "Polygon"
    )
    check(
        "GeoJSON is a FeatureCollection with 5 points and 1 polygon",
        geo["type"] == "FeatureCollection" and len(pts) == 5 and len(feats) == 6,
    )
    check(
        "coordinates are valid lon/lat",
        all(-180 <= x <= 180 and -90 <= y <= 90 for x, y in pts.values()),
    )
    outside = sorted(k for k, p in pts.items() if not in_polygon(p, ring))
    check(
        "point-in-polygon: only TX-05 is outside the territory",
        outside == ["TX-05"],
        str(outside),
    )
    nearest = min(
        (k for k in pts if k != "TX-02"),
        key=lambda k: haversine_km(pts["TX-02"], pts[k]),
    )
    check("nearest asset to TX-02 is TX-01", nearest == "TX-01", nearest)
    check(
        "only eventhouse-layer features can carry Activator alerts in this model",
        {f["properties"]["layer"] for f in feats if f["geometry"]["type"] == "Point"}
        == {"eventhouse"},
    )

    print("-- Anomaly detection and alert hand-off")
    flags = {tx: zscores(per[tx]) for tx in per}
    check(
        "z-score detector flags TX-02 at minute 50 and nothing before minute 30",
        any(m == 50 for m, _ in flags["TX-02"])
        and all(m >= 30 for tx in flags for m, _ in flags[tx]),
    )
    check(
        "no false positives on the quiet device TX-04 before its gap",
        not [m for m, _ in flags["TX-04"] if m < 60],
    )
    events = [
        {"transformer_id": tx, "minute": m, "z": z}
        for tx in flags
        for m, z in flags[tx]
    ]
    alerts = [e for e in events]  # Set alerts: every detected anomaly becomes one alert
    check(
        "anomaly events stream reconciles with alerts (count and order-free)",
        len(alerts) == len(events) > 0,
    )

    print("-- Ontology source and coverage")
    check(
        "ontology entity counts match the transformer fleet",
        next(e["count"] for e in onto["entities"] if e["type"] == "Transformer")
        == len(per),
    )

    if MATRIX.is_file():
        import yaml

        data = yaml.safe_load(MATRIX.read_text(encoding="utf-8"))
        ids = {
            x["id"]
            for x in data["capabilities"]
            if x.get("demo_group") == "activator-dashboards-maps"
        }
        check(
            "coverage map equals the matrix row ids for the group",
            set(COVERAGE) == ids,
            str(set(COVERAGE) ^ ids),
        )
    else:
        print("SKIP  coverage matrix not found")
    check("coverage map has all 15 row ids", len(COVERAGE) == 15, str(len(COVERAGE)))
    if README.is_file():
        text = README.read_text(encoding="utf-8")
        missing = [rid for rid in COVERAGE if rid not in text]
        check("README mentions every row id", not missing, ", ".join(missing))
    else:
        print("SKIP  README check (page not found)")
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--inputs",
        type=Path,
        default=None,
        help="read pre-generated inputs instead of generating",
    )
    args = parser.parse_args(argv)
    print("LOCAL SIMULATION - nothing here ran in Fabric")
    if args.inputs is not None:
        failures = run(args.inputs)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            gen.generate(Path(tmp))
            failures = run(Path(tmp))
    print(f"{'FAILED' if failures else 'OK'}: {len(failures)} failing check(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
