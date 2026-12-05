"""Deterministic synthetic inputs for the extensibility and UDF demo (group 07).

Scenario: a synthetic predictive-maintenance team publishes a user data function
that validates equipment-note submissions, and a tenant admin decides which
partner workloads each workspace may add through the Workload Hub. The generator
writes function call fixtures, a workload catalog with assignment states and a
role matrix.

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/generate_sample_inputs.py --out <output-dir>

Output is deterministic for a given seed and salt. Submitter identifiers are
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
from pathlib import Path

SEED = 20261204
SALT_ENV = "FABRIC_POC_HASH_SALT"
DEFAULT_OUT = Path(__file__).resolve().parent / "sample_inputs" / "generated"
N_CALLS = 60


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


def build_calls(rng: random.Random, salt: str) -> list[dict[str, object]]:
    """Function-call fixtures: mostly valid, some over the description limit, some oversize."""
    calls = []
    for n in range(N_CALLS):
        kind = rng.choices(
            ["ok", "long-description", "bad-model-id", "oversize"],
            weights=[70, 12, 10, 8],
        )[0]
        description = "x" * (
            rng.randrange(201, 260)
            if kind == "long-description"
            else rng.randrange(5, 120)
        )
        calls.append(
            {
                "call_id": n,
                "submitter": hid(salt, f"submitter:{rng.randrange(6)}"),
                "productDescription": description,
                "productModelId": -1
                if kind == "bad-model-id"
                else rng.randrange(1, 5000),
                "payload_kb": rng.randrange(4100, 6000)
                if kind == "oversize"
                else rng.randrange(1, 900),
                "duration_s": rng.randrange(1, 200),
                "kind": kind,
            }
        )
    return calls


def build_workloads() -> list[dict[str, object]]:
    """Synthetic partner workloads; names are fictional."""
    return [
        {
            "name": "Contoso Sensor Viewer",
            "stage": "GA",
            "tenant_enabled": True,
            "capacities": ["cap-a", "cap-b"],
            "workspaces": {"ws-1": True, "ws-2": False},
        },
        {
            "name": "Fabrikam Quality Lab",
            "stage": "preview",
            "tenant_enabled": True,
            "capacities": ["cap-a"],
            "workspaces": {"ws-1": True},
        },
        {
            "name": "Northwind Ledger",
            "stage": "GA",
            "tenant_enabled": False,
            "capacities": ["cap-b"],
            "workspaces": {"ws-2": True},
        },
    ]


def main(argv: list[str] | None = None) -> int:
    """Generate every input file and a manifest."""
    parser = argparse.ArgumentParser(
        description="Generate synthetic inputs (group 07)."
    )
    parser.add_argument(
        "--out", type=Path, default=DEFAULT_OUT, help="output directory"
    )
    args = parser.parse_args(argv)
    salt = require_salt()
    rng = random.Random(SEED)
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    calls = build_calls(rng, salt)
    files = {
        "function_calls.json": calls,
        "workloads.json": build_workloads(),
        "role_matrix.json": {
            "edit_function": ["Owner"],
            "invoke_function": ["Owner", "Admin", "Member", "Contributor"],
            "assign_workload_to_workspace": ["Admin"],
        },
        "tenant_settings.json": {"workspace_admins_can_add_workloads_preview": True},
    }
    for name, payload in files.items():
        (out / name).write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    counts = {
        k: sum(1 for c in calls if c["kind"] == k)
        for k in ("ok", "long-description", "bad-model-id", "oversize")
    }
    manifest = {"seed": SEED, "calls": len(calls), "by_kind": counts}
    (out / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"wrote {len(files)} data files and manifest.json to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
