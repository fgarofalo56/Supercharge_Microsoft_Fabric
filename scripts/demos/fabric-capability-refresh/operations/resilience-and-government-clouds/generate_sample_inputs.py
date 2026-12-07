"""Deterministic synthetic inputs for the resilience and government-cloud demo (group 08).

Scenario: a synthetic federal justice analytics team sets its own recovery
targets, replays a simulated regional incident to compute RPO and RTO, prices the
disaster recovery storage meters in abstract units, and lists which capabilities
it may assume in each cloud environment. The targets and prices are synthetic
planning numbers, NOT Microsoft commitments.

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/generate_sample_inputs.py --out <output-dir>

Output is deterministic for a given seed and salt. Item owner identifiers are
salted hashes of synthetic values; no personal data is generated. Nothing here
makes a network call.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

SEED = 20261204
SALT_ENV = "FABRIC_POC_HASH_SALT"
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
INCIDENT_START = datetime(2026, 11, 20, 14, 7, 0)
CHECKPOINT_MINUTES = 15
TARGET_RPO_MIN = 30  # synthetic customer target
TARGET_RTO_MIN = 240  # synthetic customer target


def require_salt() -> str:
    """Return the hash salt or exit with a clear message."""
    salt = os.environ.get(SALT_ENV, "")
    if not salt:
        sys.stderr.write(
            f"ERROR: {SALT_ENV} is not set. Set it to any non-secret demo value, "
            f"for example: {SALT_ENV}=demo\n"
        )
        raise SystemExit(2)
    return salt


def hid(salt: str, value: str) -> str:
    """Salted, truncated SHA-256 of a synthetic identifier."""
    return hashlib.sha256(f"{salt}:{value}".encode()).hexdigest()[:16]


def iso(ts: datetime) -> str:
    """UTC ISO timestamp."""
    return ts.strftime("%Y-%m-%dT%H:%M:%SZ")


def build_timeline(rng: random.Random) -> dict[str, object]:
    """Replication checkpoints, then an incident, a failover decision and recovery."""
    first = INCIDENT_START - timedelta(hours=2)
    checkpoints = []
    ts = first
    while ts < INCIDENT_START - timedelta(minutes=rng.randrange(1, CHECKPOINT_MINUTES)):
        checkpoints.append(iso(ts))
        ts += timedelta(minutes=CHECKPOINT_MINUTES)
    declared = INCIDENT_START + timedelta(minutes=rng.randrange(20, 50))
    restored = declared + timedelta(minutes=rng.randrange(90, 180))
    return {
        "replicated_checkpoints": checkpoints,
        "incident_start": iso(INCIDENT_START),
        "failover_declared": iso(declared),
        "service_restored": iso(restored),
        "target_rpo_min": TARGET_RPO_MIN,
        "target_rto_min": TARGET_RTO_MIN,
    }


def build_dr_setting(rng: random.Random) -> dict[str, object]:
    """Capacity DR toggle, the documented 30-day wait, and abstract meter units."""
    return {
        "toggle_enabled_at": "2026-11-01T00:00:00Z",
        "wait_days": 30,
        "meters": ["BCDR Storage", "BCDR Operations"],
        "storage_gb_by_day": [rng.randrange(900, 1100) for _ in range(30)],
        "units_per_gb_day": 0.01,
        "units_per_1k_operations": 0.05,
        "operations_by_day": [rng.randrange(20_000, 60_000) for _ in range(30)],
    }


def build_items(salt: str) -> list[dict[str, object]]:
    """Item inventory; KQL database and queryset sit outside OneLake storage."""
    kinds = (
        ("Lakehouse", True),
        ("Warehouse", True),
        ("KQLDatabase", False),
        ("KQLQueryset", False),
        ("Notebook", True),
    )
    return [
        {
            "name": f"{k.lower()}_{n}",
            "type": k,
            "in_onelake": in_onelake,
            "owner": hid(salt, f"owner:{n % 3}"),
        }
        for n, (k, in_onelake) in enumerate(kinds * 2)
    ]


def build_boundary() -> dict[str, object]:
    """Capability boundary per environment, transcribed from the coverage matrix."""
    gov_missing = [
        "customer-managed-keys",
        "outbound-access-protection",
        "workspace-identity",
        "workspace-monitoring",
        "workspace-private-link",
        "user-data-functions",
        "fabric-iq-items",
    ]
    return {
        "commercial": {"unavailable": []},
        "gcc": {
            "note": "Commercial Fabric used by GCC customers; GCC compliance commitments (CJIS, DFARS, CMMC) are not covered.",
            "fabric_rest_api_for_power_bi_gcc": False,
            "compliance_commitments": [],
        },
        "gcc-high": {
            "unavailable": gov_missing,
            "fedramp_high": "assessment-in-progress",
        },
    }


def main(argv: list[str] | None = None) -> int:
    """Generate every input file and a manifest."""
    parser = argparse.ArgumentParser(
        description="Generate synthetic inputs (group 08)."
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help="output directory"
    )
    args = parser.parse_args(argv)
    salt = require_salt()
    rng = random.Random(SEED)
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    files = {
        "incident_timeline.json": build_timeline(rng),
        "dr_setting.json": build_dr_setting(rng),
        "items.json": build_items(salt),
        "boundary.json": build_boundary(),
        "role_matrix.json": {
            "change_dr_setting": ["CapacityAdmin"],
            "view_items": ["Admin", "Member", "Contributor", "Viewer"],
        },
    }
    for name, payload in files.items():
        (out / name).write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    manifest = {
        "seed": SEED,
        "checkpoints": len(files["incident_timeline.json"]["replicated_checkpoints"]),
        "items": len(files["items.json"]),
    }  # type: ignore[index, arg-type]
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(files)} data files and manifest.json to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
