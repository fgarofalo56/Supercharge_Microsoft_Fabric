"""Synthetic capacity consumption for the surge-protection and cost demo (group 01).

Scenario: a synthetic F64 capacity shared by four workspaces of a casino
operator. For 48 hours (5-minute buckets) one ad-hoc development workspace
runs away with compute; the others stay near their baseline. Series values are
CU-seconds consumed per bucket. Workspace names are salted hashes of synthetic
labels. No personal data is generated.

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/generate_sample_inputs.py --out <output-dir>

Output is deterministic for a given seed and salt. Identifiers that look like
keys are salted hashes (``FABRIC_POC_HASH_SALT`` is required). Nothing here
makes a network call.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import sys
from pathlib import Path
from typing import Any

SEED = 20261201
SALT_ENV = "FABRIC_POC_HASH_SALT"
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"


def hash_id(salt: str, label: str) -> str:
    """Salted SHA-256 hex digest of a synthetic label."""
    return hashlib.sha256(f"{salt}:{label}".encode()).hexdigest()


FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def neutralize(value: Any) -> Any:
    """Prefix a quote so spreadsheet apps never read a text cell as a formula."""
    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return "'" + value
    return value


def write_csv(path: Path, header: list[str], rows: list[list[Any]]) -> None:
    """Write a CSV with a fixed line ending so output is byte-identical."""
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n", quoting=csv.QUOTE_ALL)
        writer.writerow([neutralize(v) for v in header])
        writer.writerows([neutralize(v) for v in row] for row in rows)


def write_json(path: Path, obj: Any) -> None:
    """Write sorted, indented JSON with a trailing newline."""
    path.write_bytes((json.dumps(obj, indent=2, sort_keys=True) + "\n").encode("utf-8"))


CAPACITY_CU = 64
BUCKET_SECONDS = 300
BUCKETS = 576  # 48 hours
LABELS = ["slots-telemetry", "marketing-bi", "adhoc-dev", "compliance-reporting"]
BASELINE = {
    "slots-telemetry": 900,
    "marketing-bi": 500,
    "adhoc-dev": 300,
    "compliance-reporting": 400,
}


def build(rng: random.Random, salt: str) -> dict[str, Any]:
    names = {lab: "ws-" + hash_id(salt, lab)[:10] for lab in LABELS}
    rows: list[list[object]] = []
    for lab in LABELS:
        for t in range(BUCKETS):
            val = int(BASELINE[lab] * rng.uniform(0.7, 1.3))
            if lab == "adhoc-dev" and 300 <= t < 430:
                val += 5200  # runaway job
            rows.append([t, names[lab], val])
    config = {
        "capacity_sku": "F64",
        "capacity_cu": CAPACITY_CU,
        "bucket_seconds": BUCKET_SECONDS,
        "window_buckets": 288,
        "workspace_cap_pct": 12.0,
        "block_hours": 6,
        "background_reject_pct": 85.0,
        "background_recover_pct": 70.0,
        "alert_utilisation_pct": 90.0,
        "workspaces": names,
        "contacts": ["ops-mailbox-placeholder"],
        "email_options_preview": True,
    }
    bg = []
    for t in range(BUCKETS):
        lift = (
            45.0
            if 300 <= t < 440
            else (45.0 * (1 - (t - 440) / 40) if 440 <= t < 480 else 0.0)
        )
        bg.append(round(50 + lift + rng.uniform(-3, 3), 2))
    billing = {
        "note": "demo placeholder rate, NOT a price; look up current pricing in the Azure portal",
        "rate_per_cu_hour": 0.18,
        "on_demand_multiplier": 1.5,
        "spark_demand_cu": [int(rng.uniform(8, 40)) for _ in range(24)],
        "spark_max_cu": 24,
        "category_spend_limit_cu_hours": 6.0,
        "category_inflight_cu_hours": 1.2,
    }
    skus = [
        {"sku": f"F{n}", "cu": n}
        for n in (2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192)
    ]
    return {
        "cu_series": rows,
        "config": config,
        "bg24": [[i, v] for i, v in enumerate(bg)],
        "billing": billing,
        "sku_catalog": skus,
        "trial": {"days": 60, "start": "2026-12-04"},
    }


def write(out: Path, salt: str) -> list[str]:
    rng = random.Random(SEED)
    data = build(rng, salt)
    write_csv(
        out / "cu_series.csv", ["bucket", "workspace", "cu_seconds"], data["cu_series"]
    )
    write_csv(out / "bg24.csv", ["bucket", "bg24_pct"], data["bg24"])
    for name in ("config", "billing", "sku_catalog", "trial"):
        write_json(out / f"{name}.json", data[name])
    return [
        "cu_series.csv",
        "bg24.csv",
        "config.json",
        "billing.json",
        "sku_catalog.json",
        "trial.json",
    ]


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate deterministic synthetic inputs."
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help="output directory"
    )
    args = parser.parse_args(argv)
    salt = os.environ.get(SALT_ENV, "")
    if not salt:
        sys.stderr.write(
            f"ERROR: {SALT_ENV} is required (any non-secret demo value).\n"
        )
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    names = write(args.out, salt)
    manifest = {
        n: hashlib.sha256((args.out / n).read_bytes()).hexdigest() for n in names
    }
    write_json(args.out / "manifest.json", manifest)
    total = sum((args.out / n).stat().st_size for n in [*names, "manifest.json"])
    print(f"wrote {len(names) + 1} files ({total} bytes) to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
