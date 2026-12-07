"""LOCAL SIMULATION of Spark compute planning rules. This is NOT Fabric
execution and it makes NO acceleration or benchmark claim: the comparison
harness only reports a ratio for measured, comparable runs.

Docs: https://learn.microsoft.com/fabric/data-engineering/create-custom-spark-pools
      https://learn.microsoft.com/fabric/data-engineering/spark-compute
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from xml.parsers import expat

import pandas as pd

DEFAULT_INPUTS = Path(__file__).resolve().parent / "sample_inputs" / "generated"
NODE_VCORES = {"Small": 4, "Medium": 8, "Large": 16, "XLarge": 32, "XXLarge": 64}
MAX_POOL_NODES = 200
VCORES_PER_CU = 2
BURST = 3
HC_DEFAULT_NOTEBOOKS = 5
RESOURCE_PROFILES = {
    "writeHeavy": {"vorder": False, "default_for_new_workspaces": True},
    "readHeavyForSpark": {"vorder": False, "default_for_new_workspaces": False},
    "readHeavyForPBI": {"vorder": True, "default_for_new_workspaces": False},
}


def capacity_vcores(sku_cu: int) -> tuple[int, int]:
    base = sku_cu * VCORES_PER_CU
    return base, base * BURST


def pool_peak_vcores(pool: dict[str, object]) -> int:
    scale = pool["autoScale"]
    assert isinstance(scale, dict)
    if scale["maxNodeCount"] > MAX_POOL_NODES:
        raise ValueError("custom pools support at most 200 nodes")
    return int(scale["maxNodeCount"]) * NODE_VCORES[str(pool["nodeSize"])]


def cost_bound_cu_hours(peak_vcores: int, hours: float) -> float:
    """Upper bound of capacity consumption (CU-hours) while the pool is busy."""
    return peak_vcores / VCORES_PER_CU * hours


def scaledown_prereqs(
    nee: bool, runtime: str, store_hns: bool, store_type: str
) -> list[str]:
    problems = []
    if not nee:
        problems.append("native execution engine must be enabled")
    if tuple(int(p) for p in runtime.split(".")) < (1, 3):
        problems.append("runtime 1.3 or later required")
    if store_type != "BlockBlobStorage" or store_hns:
        problems.append(
            "remote shuffle store must be BlockBlobStorage with HNS disabled"
        )
    return problems


def count_pom_dependencies(pom: Path) -> int:
    """Count <dependency> elements with expat, refusing DTDs and entity declarations (no XXE)."""
    count = 0

    def refuse(*_args: object) -> None:
        raise ValueError("pom.xml must not declare a DOCTYPE or entities")

    def start(name: str, _attrs: object) -> None:
        nonlocal count
        if name == "http://maven.apache.org/POM/4.0.0 dependency":
            count += 1

    parser = expat.ParserCreate(namespace_separator=" ")
    parser.StartDoctypeDeclHandler = refuse
    parser.EntityDeclHandler = refuse
    parser.StartElementHandler = start
    parser.Parse(pom.read_bytes(), True)
    return count


def pom_gate(pom: Path, spark: str, publish_mode: str, oap: bool) -> list[str]:
    problems = [] if count_pom_dependencies(pom) else ["pom has no dependencies"]
    if tuple(int(p) for p in spark.split(".")) < (4, 0):
        problems.append("pom.xml import needs Spark 4.0+")
    if publish_mode != "Full":
        problems.append("pom.xml import needs Full publish mode")
    if oap:
        problems.append("not supported with outbound access protection; upload JARs")
    return problems


def compare_runs(doc: dict[str, object]) -> float | None:
    """Return the mean-time ratio only for measured, comparable runs."""
    base = doc["baseline"]
    cand = doc["candidate"]
    assert isinstance(base, list) and isinstance(cand, list)
    if doc.get("synthetic"):
        return None
    if len(base) < 3 or len(cand) < 3:
        return None
    if {r["rows_out"] for r in base} != {r["rows_out"] for r in cand}:
        return None
    mean_b = sum(r["seconds"] for r in base) / len(base)
    mean_c = sum(r["seconds"] for r in cand) / len(cand)
    return mean_b / mean_c


def queue_depth(jobs: pd.DataFrame, available_vcores: int) -> tuple[int, int]:
    """FIFO admission model: jobs running at t0 and jobs queued."""
    used = 0
    running = 0
    for vcores in jobs["vcores"]:
        if used + vcores <= available_vcores:
            used += vcores
            running += 1
    return running, len(jobs) - running


def run(inputs: Path) -> list[str]:
    log: list[str] = []

    def check(label: str, ok: bool, detail: str) -> None:
        if not ok:
            raise AssertionError(f"FAIL {label}: {detail}")
        log.append(f"PASS {label}: {detail}")

    base, burst = capacity_vcores(64)
    check(
        "capacity-f64-vcores", (base, burst) == (128, 384), f"base={base} burst={burst}"
    )
    pool = json.loads((inputs / "pool_config.json").read_text(encoding="utf-8"))
    peak = pool_peak_vcores(pool)
    check(
        "custom-pool-peak",
        peak == 8 and peak <= base,
        f"peak_vcores={peak} (2 Small nodes x 4)",
    )
    bound = cost_bound_cu_hours(peak, 1.0)
    check(
        "custom-pool-cost-bound",
        bound == 4.0,
        f"<= {bound} CU-hours per busy hour (upper bound, not a bill)",
    )
    try:
        pool_peak_vcores({"nodeSize": "Small", "autoScale": {"maxNodeCount": 201}})
        check("pool-node-limit", False, "201 nodes accepted")
    except ValueError:
        check("pool-node-limit", True, "201 nodes rejected (limit 200)")

    check(
        "hc-session-packing",
        math.ceil(12 / HC_DEFAULT_NOTEBOOKS) == 3,
        "12 notebooks / 5 per session = 3 sessions",
    )
    check(
        "resource-profile-defaults",
        [k for k, v in RESOURCE_PROFILES.items() if v["default_for_new_workspaces"]]
        == ["writeHeavy"],
        "writeHeavy default; V-Order off",
    )
    check(
        "scaledown-prereqs",
        scaledown_prereqs(True, "2.0", False, "BlockBlobStorage") == []
        and len(scaledown_prereqs(False, "1.2", True, "ADLS")) == 3,
        "valid=0 problems, invalid=3 problems",
    )
    pom = inputs / "pom.xml"
    check(
        "maven-pom-gate",
        pom_gate(pom, "4.1", "Full", False) == []
        and len(pom_gate(pom, "3.5", "Quick", True)) == 3,
        "ok on 4.1/Full; 3 problems on 3.5/Quick/OAP",
    )

    runs = json.loads((inputs / "benchmark_runs.json").read_text(encoding="utf-8"))
    check(
        "benchmark-refuses-synthetic",
        compare_runs(runs) is None,
        "synthetic runs -> no ratio",
    )
    measured = {
        "baseline": [{"rows_out": 5, "seconds": 10.0}] * 3,
        "candidate": [{"rows_out": 5, "seconds": 5.0}] * 3,
    }
    check(
        "benchmark-comparable-ratio",
        compare_runs(measured) == 2.0,
        "3+3 comparable runs -> ratio 2.0 (harness arithmetic only)",
    )
    mismatch = {
        "baseline": [{"rows_out": 5, "seconds": 1.0}] * 3,
        "candidate": [{"rows_out": 6, "seconds": 1.0}] * 3,
    }
    check(
        "benchmark-refuses-row-mismatch",
        compare_runs(mismatch) is None,
        "row counts differ -> no ratio",
    )

    jobs = pd.read_csv(inputs / "jobs.csv")
    running, queued = queue_depth(jobs, burst)
    check(
        "job-queue-model",
        running + queued == len(jobs) and queued > 0,
        f"jobs={len(jobs)} running_at_t0={running} queued={queued} (burst={burst} vCores)",
    )

    meters = pd.read_csv(inputs / "meter_readings.csv")
    parsed = meters["reading_json"].map(json.loads)
    check(
        "json-rows-parse",
        len(parsed) == 500 and all("v" in p for p in parsed),
        "500 JSON payloads parse (engine-independent result a NEE run must match)",
    )
    return log


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args()
    if not (args.inputs / "pool_config.json").exists():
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
