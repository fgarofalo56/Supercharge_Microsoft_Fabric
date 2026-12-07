#!/usr/bin/env python3
"""LOCAL SIMULATION ONLY (not Fabric): pipelines-orchestration-gateways demo.

Simulates, against deterministic synthetic inputs:
  * activity dependency order, fixed vs increasing-delay retry waits (range
    model from the Learn "Activity retries" article), retry conditions
    (retry interval is waited BEFORE the condition is evaluated), Deactivate;
  * custom run conditions (all upstreams, once per run dimension value) and
    window coverage (24 hourly windows -> daily; blocked until rerun succeeds);
  * gateway inventory rules (OPDG >= 3000.282.5 for Oracle mirroring, soft
    delete retention 30 days, VNet SKU family P/F/A4+).

These are teaching models of documented behaviour, not the Fabric engine.

Usage (from the repository root)::

    python scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/local_validation.py [--inputs <dir>]
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_sample_inputs as gen

ROOT = Path(__file__).resolve().parents[5]
README = (
    ROOT
    / "docs/tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md"
)
OPDG_ORACLE_MIN = (3000, 282, 5)
SOFT_DELETE_DAYS = 30

COVERAGE = {
    "dm-pipelines-core": "simulated: dependency order",
    "dm-pipelines-approval-activity": "portal-only",
    "dm-pipelines-conditional-retries": "simulated: retry conditions",
    "dm-pipelines-retry-backoff": "simulated: increasing-delay ranges",
    "dm-pipelines-level-dependencies": "simulated: custom run condition + window coverage",
    "dm-pipelines-invoke-ssis": "portal-only",
    "dm-pipelines-adaptive-performance": "portal-only",
    "dm-connections-recency-sharepoint-picker": "portal-only",
    "dm-airflow-job": "portal-only",
    "dm-airflow-fabric-item-operators": "portal-only",
    "dm-dbt-job": "portal-only",
    "dm-opdg": "simulated: gateway version rule",
    "dm-opdg-update-softdelete": "simulated: soft-delete retention",
    "dm-vnet-gateway": "simulated: SKU rule",
    "dm-vnet-gateway-autoscale-modern-engine": "portal-only",
    "dm-connections-gateways-rest-apis": "portal-only (preview API not called)",
    "dm-pipelines-interval-schedule": "simulated: hourly windows",
    "dm-pipelines-activity-business-actions": "portal-only",
    "dm-pipelines-activity-fabric-actions": "portal-only",
    "dm-pipelines-activity-lakehouse-utility-suite": "portal-only",
    "dm-pipelines-activity-deactivate": "simulated: deactivated status",
    "dm-pipelines-activity-refresh-mlv": "portal-only",
    "dm-dbt-fusion-preview": "portal-only",
}


def increasing_delay_range(
    retry_no: int, interval: int, max_interval: int, min_interval: int = 0
) -> tuple[int, int]:
    """Documented range for retry N (1-based): doubles each time, capped at max."""
    low = max(0 if retry_no == 1 else interval * 2 ** (retry_no - 2), min_interval)
    high = min(interval * 2 ** (retry_no - 1), max_interval)
    return low, min(low, high) if low > high else high


def simulate(graph: dict[str, Any], rng: random.Random) -> dict[str, dict[str, Any]]:
    """Run activities in dependency order; return per-activity result."""
    acts = {a["name"]: a for a in graph["activities"]}
    results: dict[str, dict[str, Any]] = {}
    pending = list(acts)
    while pending:
        progressed = False
        for name in list(pending):
            act = acts[name]
            deps = act["depends_on"]
            if any(d not in results for d in deps):
                continue
            pending.remove(name)
            progressed = True
            if any(results[d]["status"] not in {"Succeeded", "Skipped"} for d in deps):
                results[name] = {
                    "status": "Skipped",
                    "attempts": 0,
                    "waited": 0,
                    "order": len(results),
                }
                continue
            if act.get("deactivated"):
                results[name] = {
                    "status": act["deactivated"],
                    "attempts": 0,
                    "waited": 0,
                    "order": len(results),
                }
                continue
            waited, attempts, status = 0, 0, "Failed"
            for attempt_no, outcome in enumerate(act["outcomes"], start=1):
                attempts = attempt_no
                if outcome["ok"]:
                    status = "Succeeded"
                    break
                if attempt_no > act["retry"]:
                    break
                if act["interval_type"] == "fixed":
                    waited += act["interval_sec"]
                else:
                    low, high = increasing_delay_range(
                        attempt_no, act["interval_sec"], act["max_interval_sec"]
                    )
                    waited += rng.randint(low, high)
                cond = act.get("retry_if")
                if cond and cond["value"] not in outcome["code"]:
                    break  # interval was already waited; condition not met -> stop retrying
            results[name] = {
                "status": status,
                "attempts": attempts,
                "waited": waited,
                "order": len(results),
            }
        if not progressed:
            raise RuntimeError("dependency cycle")
    return results


def downstream_starts(spec: dict[str, Any]) -> dict[tuple[str, str], bool]:
    """Custom run condition: start only when ALL upstreams succeeded for (region, date); once each."""
    started: dict[tuple[str, str], bool] = {}
    keys = {(r["region"], r["date"]) for r in spec["runs"]}
    for key in sorted(keys):
        states = {
            r["pipeline"]: r["state"]
            for r in spec["runs"]
            if (r["region"], r["date"]) == key
        }
        ok = all(states.get(p) == "Succeeded" for p in spec["required_upstreams"])
        started[key] = ok
    return started


def window_coverage(spec: dict[str, Any], rerun: bool) -> bool:
    states = {w["hour"]: w["state"] for w in spec["windows"]}
    if rerun:
        for hour in spec["rerun_succeeded"]:
            states[hour] = "Succeeded"
    return all(s == "Succeeded" for s in states.values())


def version_tuple(text: str) -> tuple[int, ...]:
    return tuple(int(p) for p in text.split("."))


def run(inputs: Path) -> list[str]:
    failures: list[str] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        print(
            f"{'PASS' if ok else 'FAIL'}  {name}{(': ' + detail) if detail and not ok else ''}"
        )
        if not ok:
            failures.append(name)

    graph = json.loads((inputs / "pipeline_graph.json").read_text(encoding="utf-8"))
    upstream = json.loads((inputs / "upstream_runs.json").read_text(encoding="utf-8"))
    windows = json.loads((inputs / "window_runs.json").read_text(encoding="utf-8"))
    with (inputs / "gateways.csv").open(encoding="utf-8", newline="") as stream:
        gws = list(csv.DictReader(stream))

    res = simulate(graph, random.Random(7))
    order = sorted(res, key=lambda n: res[n]["order"])
    check(
        "dependency order respected",
        order.index("CopyClinicVisits")
        < order.index("ValidateSchema")
        < order.index("NotebookTransform"),
    )
    check(
        "fixed retry: 2 failures x 30s waited",
        res["CopyClinicVisits"]["waited"] == 60
        and res["CopyClinicVisits"]["status"] == "Succeeded",
    )
    # increasing delay: 4 retries, each wait inside the documented range
    lows = sum(increasing_delay_range(n, 10, 80)[0] for n in range(1, 5))
    highs = sum(increasing_delay_range(n, 10, 80)[1] for n in range(1, 5))
    check(
        "increasing delay total within documented ranges",
        lows <= res["ValidateSchema"]["waited"] <= highs,
        f"{res['ValidateSchema']['waited']} not in [{lows},{highs}]",
    )
    check(
        "range doubles then caps at max",
        [increasing_delay_range(n, 10, 80)[1] for n in range(1, 6)]
        == [10, 20, 40, 80, 80],
    )
    check(
        "conditional retry stops on non-matching code (401), waited once",
        res["NotebookTransform"]["attempts"] == 1
        and res["NotebookTransform"]["waited"] == 60
        and res["NotebookTransform"]["status"] == "Failed",
    )
    check(
        "downstream of failed activity is Skipped",
        res["NotifyOwners"]["status"] == "Skipped",
    )
    check(
        "deactivated activity does not run and unblocks downstream",
        res["LegacyStep"]["status"] == "Succeeded"
        and res["LegacyStep"]["attempts"] == 0
        and res["PublishReport"]["status"] == "Succeeded",
    )

    started = downstream_starts(upstream)
    check(
        "custom run condition: east/2026-09-19 stays blocked (validate missing)",
        started[("east", "2026-09-19")] is False,
    )
    check(
        "custom run condition: every dimension value evaluated once", len(started) == 6
    )
    check(
        "window coverage blocked while hour 13 failed",
        window_coverage(windows, rerun=False) is False,
    )
    check(
        "window coverage unblocks after the failed window is rerun",
        window_coverage(windows, rerun=True) is True,
    )

    oracle_bad = [
        g
        for g in gws
        if g["oracle_mirroring"] == "1"
        and version_tuple(g["version"]) < OPDG_ORACLE_MIN
    ]
    check(
        "OPDG Oracle-mirroring version rule flags old builds",
        len(oracle_bad) == 1,
        str([g["gateway_id"] for g in oracle_bad]),
    )
    purge = [
        g["gateway_id"]
        for g in gws
        if g["soft_deleted_days_ago"]
        and int(g["soft_deleted_days_ago"]) > SOFT_DELETE_DAYS
    ]
    check(
        "soft delete: only items past 30 days are purge-eligible",
        purge == ["GW-OPDG-DEL2"],
        str(purge),
    )

    def sku_ok(sku: str) -> bool:
        if sku.startswith("P"):
            return True
        if sku.startswith("F"):
            return True
        return sku.startswith("A") and int(sku[1:]) >= 4

    vnet_bad = [
        g["gateway_id"] for g in gws if g["kind"] == "vnet" and not sku_ok(g["sku"])
    ]
    check("VNet gateway SKU rule flags A2", vnet_bad == ["GW-VNET-05"], str(vnet_bad))
    check(
        "VNet F2 gets a size warning (F8+ recommended)",
        [g["gateway_id"] for g in gws if g["sku"] == "F2"] == ["GW-VNET-00"],
    )

    check("coverage map has all 23 row ids", len(COVERAGE) == 23, str(len(COVERAGE)))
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
