"""LOCAL SIMULATION for the resilience and government-cloud demo (group 08). Not executed in Fabric.

Computes RPO and RTO arithmetic over a simulated incident timeline, the 30-day
activation wait and the abstract meter units for the DR setting, and checks the
government-cloud boundary table so no claim of GCC or FedRAMP availability can
slip in. The targets are synthetic planning numbers, not Microsoft commitments;
passing proves arithmetic and boundary invariants only. Exit code is 0 when every
local assertion holds (and the README mentions every row id), 1 otherwise.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable

HERE = Path(__file__).resolve().parent
DEFAULT_INPUTS = HERE / "sample_inputs" / "generated"
README = (
    HERE.parents[4]
    / "docs"
    / "tutorials"
    / "capability-refresh"
    / "operations"
    / "08-resilience-and-government-clouds"
    / "README.md"
)
Ctx = dict[str, Any]
PORTAL = "PORTAL"

ROW_IDS = [
    "ops-onelake-dr-geo-replication",
    "ops-fabric-gcc-high-restrictions",
    "ops-fabric-gcc-commercial",
]
GCC_HIGH_UNAVAILABLE = {
    "customer-managed-keys",
    "outbound-access-protection",
    "workspace-identity",
    "workspace-monitoring",
    "workspace-private-link",
    "user-data-functions",
    "fabric-iq-items",
}
FORBIDDEN_CLAIMS = (
    "fedramp high authorized",
    "fedramp authorized",
    "cjis compliant",
    "cmmc compliant",
)


def parse(ts: str) -> datetime:
    """Parse the generator's UTC timestamp."""
    return datetime.strptime(ts, "%Y-%m-%dT%H:%M:%SZ")


def compute_rpo_rto(timeline: dict[str, Any]) -> tuple[float, float]:
    """RPO = incident start minus the last replicated checkpoint; RTO = restored minus incident start (minutes)."""
    start = parse(timeline["incident_start"])
    last = max(
        parse(c) for c in timeline["replicated_checkpoints"] if parse(c) <= start
    )
    restored = parse(timeline["service_restored"])
    return (start - last).total_seconds() / 60, (restored - start).total_seconds() / 60


def a_dr(ctx: Ctx) -> str:
    """RPO/RTO against synthetic targets, 30-day wait, meter units, items outside OneLake, role-negative."""
    t = ctx["timeline"]
    rpo, rto = compute_rpo_rto(t)
    assert 0 < rpo <= 30, (
        f"RPO should be under two 15-minute checkpoint intervals, was {rpo}"
    )
    assert rpo <= t["target_rpo_min"], f"RPO {rpo} over target"
    assert rto <= t["target_rto_min"], f"RTO {rto} over target"
    assert parse(t["failover_declared"]) > parse(t["incident_start"]) and parse(
        t["service_restored"]
    ) > parse(t["failover_declared"])
    dr = ctx["dr"]
    enabled = parse(dr["toggle_enabled_at"])
    effective = enabled + timedelta(days=dr["wait_days"])
    assert (effective - enabled).days == 30, "documented 30-day wait"
    assert parse(t["incident_start"]) < effective + timedelta(days=60)
    storage = sum(g * dr["units_per_gb_day"] for g in dr["storage_gb_by_day"])
    ops = sum(o / 1000 * dr["units_per_1k_operations"] for o in dr["operations_by_day"])
    assert (
        storage > 0 and ops > 0 and dr["meters"] == ["BCDR Storage", "BCDR Operations"]
    )
    outside = [i for i in ctx["items"] if not i["in_onelake"]]
    assert outside and all(
        i["type"] in {"KQLDatabase", "KQLQueryset"} for i in outside
    ), "KQL items need a separate approach"
    assert "Viewer" not in ctx["roles"]["change_dr_setting"], (
        "role-negative: a Viewer cannot change the DR setting"
    )
    return PORTAL


def a_gcc_high(ctx: Ctx) -> str:
    """GCC High unavailable list matches the matrix; no authorization claim is present."""
    gh = ctx["boundary"]["gcc-high"]
    assert set(gh["unavailable"]) == GCC_HIGH_UNAVAILABLE, (
        "unavailable list drifted from the matrix"
    )
    assert gh["fedramp_high"] == "assessment-in-progress"
    text = json.dumps(ctx["boundary"]).lower()
    assert not [c for c in FORBIDDEN_CLAIMS if c in text], (
        "forbidden compliance claim present"
    )
    assert ctx["boundary"]["commercial"]["unavailable"] == []
    return PORTAL


def a_gcc_commercial(ctx: Ctx) -> str:
    """Commercial Fabric for GCC customers carries no GCC commitments and no REST API for Power BI GCC."""
    gcc = ctx["boundary"]["gcc"]
    assert gcc["compliance_commitments"] == [], (
        "commercial docs do not establish GCC commitments"
    )
    assert gcc["fabric_rest_api_for_power_bi_gcc"] is False
    assert "CJIS" in gcc["note"] and "not covered" in gcc["note"]
    return PORTAL


ASSERTIONS: dict[str, Callable[[Ctx], str]] = {
    "ops-onelake-dr-geo-replication": a_dr,
    "ops-fabric-gcc-high-restrictions": a_gcc_high,
    "ops-fabric-gcc-commercial": a_gcc_commercial,
}


def load_ctx(inputs: Path) -> Ctx:
    """Load every generated input; exit 2 with a clear message when missing."""
    names = {
        "timeline": "incident_timeline.json",
        "dr": "dr_setting.json",
        "items": "items.json",
        "boundary": "boundary.json",
        "roles": "role_matrix.json",
        "manifest": "manifest.json",
    }
    missing = [n for n in names.values() if not (inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {inputs}: {', '.join(missing)}. Run generate_sample_inputs.py --out <dir> first.\n"
        )
        raise SystemExit(2)
    return {
        k: json.loads((inputs / n).read_text(encoding="utf-8"))
        for k, n in names.items()
    }


def check_readme(path: Path) -> list[str]:
    """Return the row ids the README does not mention."""
    if not path.is_file():
        return list(ROW_IDS)
    text = path.read_text(encoding="utf-8")
    return [r for r in ROW_IDS if r not in text]


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 08).")
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    ctx = load_ctx(args.inputs)
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)")
    failures = 0
    for row_id in ROW_IDS:
        try:
            result = ASSERTIONS[row_id](ctx)
            print(f"{'PORTAL' if result == PORTAL else 'PASS  '} {row_id}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {row_id}: {exc}")
    absent = check_readme(README)
    if absent:
        failures += 1
        print(f"FAIL  README does not mention: {', '.join(absent)}")
    else:
        print("PASS   README mentions every row id")
    print(f"{len(ROW_IDS) + 1 - failures}/{len(ROW_IDS) + 1} local checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
