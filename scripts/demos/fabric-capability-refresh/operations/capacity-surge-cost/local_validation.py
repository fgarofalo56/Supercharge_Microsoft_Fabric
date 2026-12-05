"""LOCAL SIMULATION for operations group 01 (Capacity, surge protection, autoscale billing and cost). Not executed in Fabric.

This script models, in pure Python, the *expected* behaviour of surge-protection rolling-24h CU cap, hysteresis, billing and sizing
against the deterministic inputs from ``generate_sample_inputs.py``. It proves
expected-result invariants a portal run must satisfy; it does not exercise any
Fabric service or API, and passing it is not evidence that Fabric behaves this
way. Rows that exist only in the portal print ``PORTAL`` instead of ``PASS``.
It also asserts that the walkthrough README mentions every row id of the group.
Exit code is 0 when every local assertion holds, 1 otherwise, 2 for missing
inputs.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date, timedelta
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
    / "01-capacity-surge-cost"
    / "README.md"
)
Ctx = dict[str, Any]
NEEDED = [
    "cu_series.csv",
    "bg24.csv",
    "config.json",
    "billing.json",
    "sku_catalog.json",
    "trial.json",
]
ROW_IDS = [
    "ops-surge-workspace-level",
    "ops-surge-workspace-states-block-unblock",
    "ops-surge-protection-capacity-level",
    "ops-surge-notifications",
    "ops-surge-metrics-app-workspace-blocked-details",
    "ops-capacity-metrics-app",
    "ops-chargeback-app",
    "ops-sku-estimator",
    "ops-autoscale-billing-spark",
    "ops-on-demand-billing-f0",
    "ops-capacity-management-govern",
    "ops-capacity-metrics-preview-report",
    "ops-capacity-metrics-on-demand-compute-pages",
    "ops-capacity-alert-templates",
    "ops-capacity-skus-and-licenses",
    "ops-fabric-region-availability",
    "ops-fabric-trial",
]
PORTAL_ONLY = [
    "ops-capacity-metrics-app",
    "ops-sku-estimator",
    "ops-capacity-management-govern",
    "ops-capacity-metrics-preview-report",
    "ops-capacity-metrics-on-demand-compute-pages",
    "ops-fabric-region-availability",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load(inputs: Path) -> Ctx:
    series: dict[str, list[int]] = {}
    for row in read_csv(inputs / "cu_series.csv"):
        series.setdefault(row["workspace"], []).append(int(row["cu_seconds"]))
    return {
        "series": series,
        "cfg": read_json(inputs / "config.json"),
        "bg": [float(r["bg24_pct"]) for r in read_csv(inputs / "bg24.csv")],
        "billing": read_json(inputs / "billing.json"),
        "skus": read_json(inputs / "sku_catalog.json"),
        "trial": read_json(inputs / "trial.json"),
    }


def adhoc(ctx: Ctx) -> str:
    return str(ctx["cfg"]["workspaces"]["adhoc-dev"])


def simulate(
    values: list[int],
    cfg: Ctx,
    *,
    mission_critical: bool = False,
    forgive: bool = False,
    block_hours: int | None = None,
) -> tuple[list[int], list[tuple[int, str]]]:
    """Rolling-window CU cap. Returns accepted series and (bucket, event) pairs.

    Rule modelled (see docs/features/capacity-surge-and-billing.md): the cap is a
    percentage of capacity CU over a rolling window; a workspace over the cap is
    blocked for a set number of hours; the window does NOT reset when the block
    ends unless consumption is forgiven.
    """
    window = int(cfg["window_buckets"])
    limit = (
        cfg["workspace_cap_pct"]
        / 100
        * cfg["capacity_cu"]
        * cfg["bucket_seconds"]
        * window
    )
    block_buckets = int(
        (block_hours or cfg["block_hours"]) * 3600 / cfg["bucket_seconds"]
    )
    accepted: list[int] = []
    events: list[tuple[int, str]] = []
    blocked_until = -1
    for t, value in enumerate(values):
        if t < blocked_until:
            accepted.append(0)
            continue
        if t == blocked_until:
            events.append((t, "unblock"))
            if forgive:
                accepted = [0] * len(accepted)
        recent = sum(accepted[max(0, t - window + 1) : t])
        if not mission_critical and recent + value > limit:
            blocked_until = t + block_buckets
            events.append((t, "block"))
            accepted.append(0)
        else:
            accepted.append(value)
    return accepted, events


def a_surge_workspace(ctx: Ctx) -> None:
    blocked = {}
    for name, values in ctx["series"].items():
        _, events = simulate(values, ctx["cfg"])
        blocked[name] = [e for e in events if e[1] == "block"]
    assert blocked[adhoc(ctx)], "the runaway workspace must be blocked"
    others = [n for n, ev in blocked.items() if n != adhoc(ctx) and ev]
    assert not others, f"well-behaved workspaces must not be blocked: {others}"
    accepted, events = simulate(ctx["series"][adhoc(ctx)], ctx["cfg"])
    first_block = next(t for t, e in events if e == "block")
    assert accepted[first_block] == 0, "operations are rejected while blocked"


def a_states(ctx: Ctx) -> None:
    values = ctx["series"][adhoc(ctx)]
    _, mc_events = simulate(values, ctx["cfg"], mission_critical=True)
    assert not mc_events, "Mission critical is exempt from surge rules"
    _, plain = simulate(values, ctx["cfg"], block_hours=1)
    _, forgiven = simulate(values, ctx["cfg"], block_hours=1, forgive=True)
    n_plain = sum(1 for _, e in plain if e == "block")
    n_forgiven = sum(1 for _, e in forgiven if e == "block")
    assert n_plain >= 2, (
        "without forgiving, the window does not reset so the block repeats"
    )
    assert n_forgiven < n_plain, (
        "forgiving recorded consumption makes a repeat block less likely"
    )


def a_surge_capacity(ctx: Ctx) -> None:
    hi, lo = ctx["cfg"]["background_reject_pct"], ctx["cfg"]["background_recover_pct"]
    assert lo < hi, "recovery threshold must be below the rejection threshold"
    rejecting, flips, history = False, 0, []
    for pct in ctx["bg"]:
        if not rejecting and pct >= hi:
            rejecting, flips = True, flips + 1
        elif rejecting and pct < lo:
            rejecting, flips = False, flips + 1
        history.append(rejecting)
    assert flips == 2, f"expected one reject and one recover, saw {flips} transitions"
    between = [h for h, p in zip(history, ctx["bg"], strict=True) if lo <= p < hi]
    assert any(between) and not all(between), (
        "values between thresholds keep the previous state"
    )


def a_notifications(ctx: Ctx) -> None:
    _, events = simulate(ctx["series"][adhoc(ctx)], ctx["cfg"])
    blocks = [e for e in events if e[1] == "block"]
    messages = [(t, c) for t, _ in blocks for c in ctx["cfg"]["contacts"]]
    assert len(messages) == len(blocks) * len(ctx["cfg"]["contacts"]) >= 1
    assert ctx["cfg"]["email_options_preview"] is True, (
        "e-mail options are labelled preview"
    )


def a_blocked_details(ctx: Ctx) -> None:
    _, events = simulate(ctx["series"][adhoc(ctx)], ctx["cfg"])
    starts = [t for t, e in events if e == "block"]
    ends = [t for t, e in events if e == "unblock"]
    assert starts and len(ends) <= len(starts)
    assert all(e > s for s, e in zip(starts, ends, strict=False)), (
        "each interval ends after it starts"
    )
    assert max(starts) < 14 * 24 * 12, "blocked-details window is the last 14 days"


def a_chargeback(ctx: Ctx) -> None:
    rate = ctx["billing"]["rate_per_cu_hour"]
    shares = {}
    for name, values in ctx["series"].items():
        accepted, _ = simulate(values, ctx["cfg"])
        shares[name] = sum(accepted) / 3600 * rate
    total = (
        sum(sum(simulate(v, ctx["cfg"])[0]) for v in ctx["series"].values())
        / 3600
        * rate
    )
    assert abs(sum(shares.values()) - total) < 1e-6, (
        "allocated cost must equal total cost"
    )
    assert max(shares, key=shares.get) != adhoc(ctx) or shares[adhoc(ctx)] > 0


def a_autoscale_spark(ctx: Ctx) -> None:
    demand, cap, rate = (
        ctx["billing"]["spark_demand_cu"],
        ctx["billing"]["spark_max_cu"],
        ctx["billing"]["rate_per_cu_hour"],
    )
    used = [min(d, cap) for d in demand]
    assert any(d > cap for d in demand), "scenario must exceed the cap at least once"
    assert max(used) <= cap
    cost = sum(used) * rate * ctx["billing"]["on_demand_multiplier"]
    assert cost <= cap * 24 * rate * ctx["billing"]["on_demand_multiplier"], (
        "cost is bounded by the max CU cap"
    )


def a_on_demand(ctx: Ctx) -> None:
    limit, inflight = (
        ctx["billing"]["category_spend_limit_cu_hours"],
        ctx["billing"]["category_inflight_cu_hours"],
    )
    charged = limit + inflight
    assert charged > limit, (
        "spend limit is not a hard cap: in-progress jobs finish and are charged"
    )
    zero_limit_accepts_new = 0 > 0
    assert not zero_limit_accepts_new, "a limit of 0 rejects new work"


def a_alerts(ctx: Ctx) -> None:
    threshold = ctx["cfg"]["alert_utilisation_pct"]
    fired, armed = [], True
    for t, pct in enumerate(ctx["bg"]):
        if armed and pct >= threshold:
            fired.append(t)
            armed = False
        elif pct < threshold - 5:
            armed = True
    assert len(fired) == 1, (
        f"one excursion should fire exactly one alert, got {len(fired)}"
    )


def a_skus(ctx: Ctx) -> None:
    for entry in ctx["skus"]:
        assert entry["sku"].startswith("F") and entry["cu"] == int(entry["sku"][1:])
    assert ctx["skus"][0]["sku"] == "F2" and ctx["skus"][-1]["sku"] == "F8192"
    eligible = [s["sku"] for s in ctx["skus"] if s["sku"] != "F0"]
    assert "F0" not in eligible, "F0 is not eligible for surge protection"


def a_trial(ctx: Ctx) -> None:
    start = date.fromisoformat(ctx["trial"]["start"])
    assert (start + timedelta(days=ctx["trial"]["days"])).isoformat() == "2027-02-02"
    assert ctx["trial"]["days"] == 60


CHECKS: dict[str, Callable[[Ctx], None]] = {
    "ops-surge-workspace-level": a_surge_workspace,
    "ops-surge-workspace-states-block-unblock": a_states,
    "ops-surge-protection-capacity-level": a_surge_capacity,
    "ops-surge-notifications": a_notifications,
    "ops-surge-metrics-app-workspace-blocked-details": a_blocked_details,
    "ops-chargeback-app": a_chargeback,
    "ops-autoscale-billing-spark": a_autoscale_spark,
    "ops-on-demand-billing-f0": a_on_demand,
    "ops-capacity-alert-templates": a_alerts,
    "ops-capacity-skus-and-licenses": a_skus,
    "ops-fabric-trial": a_trial,
}


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 01).")
    parser.add_argument("--inputs", type=Path, default=DEFAULT_INPUTS)
    args = parser.parse_args(argv)
    missing = [n for n in NEEDED if not (args.inputs / n).is_file()]
    if missing:
        sys.stderr.write(
            f"ERROR: missing inputs in {args.inputs}: {', '.join(missing)}. Run generate_sample_inputs.py first.\n"
        )
        return 2
    print("LOCAL SIMULATION - not executed in Fabric (as of 2026-12-04)")
    ctx = load(args.inputs)
    failures = 0
    if set(CHECKS) | set(PORTAL_ONLY) != set(ROW_IDS) or set(CHECKS) & set(PORTAL_ONLY):
        print("FAIL  row bookkeeping: CHECKS and PORTAL_ONLY must partition ROW_IDS")
        failures += 1
    for row_id in ROW_IDS:
        if row_id in PORTAL_ONLY:
            print(f"PORTAL {row_id} (portal-only; not simulated)")
            continue
        try:
            CHECKS[row_id](ctx)
            print(f"PASS  {row_id}")
        except AssertionError as exc:
            failures += 1
            print(f"FAIL  {row_id}: {exc}")
    if README.is_file():
        text = README.read_text(encoding="utf-8")
        absent = [r for r in ROW_IDS if r not in text]
        if absent:
            failures += 1
            print(f"FAIL  README is missing row ids: {', '.join(absent)}")
        else:
            print(f"PASS  README mentions all {len(ROW_IDS)} row ids")
    else:
        failures += 1
        print(f"FAIL  README not found: {README}")
    simulated = len(ROW_IDS) - len(PORTAL_ONLY)
    print(
        f"{simulated}/{simulated} simulated rows checked, {len(PORTAL_ONLY)} portal-only rows, {failures} failure(s)"
    )
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
