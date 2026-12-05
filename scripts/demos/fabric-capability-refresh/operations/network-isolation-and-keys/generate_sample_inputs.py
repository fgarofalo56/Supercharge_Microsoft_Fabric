"""Synthetic workspace network policies, requests and key states for the network-isolation demo (group 04).

Scenario: a synthetic tribal health analytics estate: six workspaces with
inbound and outbound network policies in the shape returned by the
admin List Networking Communication Policies API, a fixed set of access
requests with expected decisions, an item-type availability matrix and
customer-managed key states. Workspace, gateway and endpoint ids are salted
hashes of synthetic labels. No personal data is generated.

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/generate_sample_inputs.py --out <output-dir>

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

SEED = 20261204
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


WS_LABELS = [
    "claims-private",
    "clinic-ops",
    "research-sandbox",
    "reporting",
    "streaming",
    "legacy-open",
]


def guid_from(salt: str, label: str) -> str:
    h = hash_id(salt, label)
    return f"{h[:8]}-{h[8:12]}-4{h[13:16]}-a{h[17:20]}-{h[20:32]}"


def build(salt: str) -> dict[str, Any]:
    ids = {lab: guid_from(salt, lab) for lab in WS_LABELS}
    gw = guid_from(salt, "gateway-onprem")
    pol = {
        "claims-private": {
            "in": "Deny",
            "fw": [("corp", "203.0.113.0/24")],
            "out": "Deny",
            "conn": [
                {
                    "connectionType": "SQL",
                    "defaultAction": "Deny",
                    "allowedEndpoints": [{"hostnamePattern": "*.database.windows.net"}],
                },
                {
                    "connectionType": "lakehouse",
                    "defaultAction": "Deny",
                    "allowedWorkspaces": [{"workspaceId": ids["reporting"]}],
                },
            ],
            "gw": [gw],
            "git": "Deny",
        },
        "clinic-ops": {
            "in": "Deny",
            "fw": [("vpn", "198.51.100.10-198.51.100.20")],
            "out": "Allow",
            "conn": [],
            "gw": [],
            "git": "Allow",
        },
        "research-sandbox": {
            "in": "Allow",
            "fw": [],
            "out": "Deny",
            "conn": [],
            "gw": [],
            "git": "Deny",
        },
        "reporting": {
            "in": "Allow",
            "fw": [],
            "out": "Allow",
            "conn": [],
            "gw": [],
            "git": "Allow",
        },
        "streaming": {
            "in": "Allow",
            "fw": [],
            "out": "Deny",
            "conn": [
                {
                    "connectionType": "Web",
                    "defaultAction": "Deny",
                    "allowedEndpoints": [
                        {"hostnamePattern": "events.contoso-demo.example"}
                    ],
                }
            ],
            "gw": [],
            "git": "Deny",
        },
        "legacy-open": {
            "in": "Allow",
            "fw": [],
            "out": "Allow",
            "conn": [],
            "gw": [],
            "git": "Allow",
        },
    }
    workspaces = []
    for lab in WS_LABELS:
        p = pol[lab]
        workspaces.append(
            {
                "workspaceId": ids[lab],
                "workspaceName": lab,
                "workspaceType": "Workspace",
                "inbound": {
                    "publicAccessRules": {"defaultAction": p["in"]},
                    "firewall": {
                        "rules": [{"displayName": n, "value": v} for n, v in p["fw"]]
                    },
                },
                "outbound": {
                    "publicAccessRules": {"defaultAction": p["out"]},
                    "connections": {"defaultAction": p["out"], "rules": p["conn"]},
                    "gateways": {
                        "defaultAction": p["out"],
                        "allowedGateways": [{"id": g} for g in p["gw"]],
                    },
                    "git": {"defaultAction": p["git"]},
                    "managedPrivateEndpoints": [],
                },
            }
        )
    requests = [
        # id, workspace, direction, source_ip, via, kind, host, dest_workspace, gateway, expected
        [
            "r01",
            "claims-private",
            "inbound",
            "203.0.113.50",
            "public",
            "",
            "",
            "",
            "",
            "Allow",
        ],
        [
            "r02",
            "claims-private",
            "inbound",
            "192.0.2.77",
            "public",
            "",
            "",
            "",
            "",
            "Deny",
        ],
        [
            "r03",
            "clinic-ops",
            "inbound",
            "198.51.100.15",
            "public",
            "",
            "",
            "",
            "",
            "Allow",
        ],
        [
            "r04",
            "clinic-ops",
            "inbound",
            "198.51.100.99",
            "public",
            "",
            "",
            "",
            "",
            "Deny",
        ],
        ["r05", "reporting", "inbound", "192.0.2.1", "public", "", "", "", "", "Allow"],
        [
            "r06",
            "claims-private",
            "outbound",
            "",
            "",
            "SQL",
            "sql01.database.windows.net",
            "",
            "",
            "Allow",
        ],
        [
            "r07",
            "claims-private",
            "outbound",
            "",
            "",
            "SQL",
            "sql01.example.org",
            "",
            "",
            "Deny",
        ],
        [
            "r08",
            "claims-private",
            "outbound",
            "",
            "",
            "lakehouse",
            "",
            "reporting",
            "",
            "Allow",
        ],
        [
            "r09",
            "claims-private",
            "outbound",
            "",
            "",
            "lakehouse",
            "",
            "clinic-ops",
            "",
            "Deny",
        ],
        [
            "r10",
            "claims-private",
            "outbound",
            "",
            "",
            "gateway",
            "",
            "",
            "onprem",
            "Allow",
        ],
        ["r11", "claims-private", "outbound", "", "", "git", "", "", "", "Deny"],
        [
            "r12",
            "streaming",
            "outbound",
            "",
            "",
            "Web",
            "events.contoso-demo.example",
            "",
            "",
            "Allow",
        ],
        [
            "r13",
            "streaming",
            "outbound",
            "",
            "",
            "Web",
            "other.example.net",
            "",
            "",
            "Deny",
        ],
        [
            "r14",
            "research-sandbox",
            "outbound",
            "",
            "",
            "Web",
            "any.example.net",
            "",
            "",
            "Deny",
        ],
        [
            "r15",
            "legacy-open",
            "outbound",
            "",
            "",
            "Web",
            "any.example.net",
            "",
            "",
            "Allow",
        ],
    ]
    matrix = [
        ["Lakehouse", "ga", "ga", "ga"],
        ["Warehouse", "ga", "ga", "ga"],
        ["Eventhouse", "ga", "ga", "ga"],
        ["Eventstream", "ga", "preview", "preview"],
        ["Activator", "ga", "preview", "none"],
        ["Data agent", "ga", "preview", "none"],
        ["Operations agent", "ga", "preview", "none"],
        ["Mirrored catalog", "ga", "preview", "none"],
        ["Snowflake database", "ga", "preview", "none"],
        ["ML experiment and model", "ga", "preview", "none"],
    ]
    keys = {
        "workspaces": [
            {"name": "claims-private", "sku": "F64", "cmk": "Active"},
            {"name": "research-sandbox", "sku": "FT64", "cmk": "Disabled"},
            {"name": "reporting", "sku": "F64", "cmk": "Disabled"},
        ],
        "status_values": [
            "Disabled",
            "Active",
            "EnableInProgress",
            "DisableInProgress",
            "Failed",
        ],
        "revoke_minutes_max": 60,
        "sample_response_in_progress": {
            "encryptionDetail": {
                "keyIdentifier": "https://kv-demo.vault.azure.net/keys/demo/",
                "encryptionStatus": "EnableInProgress",
            },
            "retry_after_seconds": 900,
        },
    }
    config = {
        "tenant_block_public_internet": True,
        "tenant_private_link": True,
        "workspace_private_link_workspaces": [ids["claims-private"]],
        "caller_ip": "203.0.113.50",
        "ids": ids,
        "gateway_ids": {"onprem": gw},
        "storage_resource_instance_rules": [ids["claims-private"]],
        "cloud": "commercial",
        "mpes": [
            {
                "name": "mpe-sql",
                "workspace": "claims-private",
                "provisioningState": "Succeeded",
                "status": "Approved",
            },
            {
                "name": "mpe-pending",
                "workspace": "claims-private",
                "provisioningState": "Succeeded",
                "status": "Pending",
            },
            {
                "name": "mpe-failed",
                "workspace": "claims-private",
                "provisioningState": "Failed",
                "status": "Approved",
            },
        ],
    }
    return {
        "workspaces": {"value": workspaces},
        "requests": requests,
        "matrix": matrix,
        "keys": keys,
        "config": config,
    }


def write(out: Path, salt: str) -> list[str]:
    random.Random(SEED)  # seeded for symmetry; this group's inputs are fixed fixtures
    data = build(salt)
    write_json(out / "workspaces.json", data["workspaces"])
    write_csv(
        out / "requests.csv",
        [
            "id",
            "workspace",
            "direction",
            "source_ip",
            "via",
            "kind",
            "host",
            "dest_workspace",
            "gateway",
            "expected",
        ],
        data["requests"],
    )
    write_csv(
        out / "item_matrix.csv",
        ["item_type", "private_link", "oap", "managed_private_endpoint"],
        data["matrix"],
    )
    write_json(out / "keys.json", data["keys"])
    write_json(out / "config.json", data["config"])
    return [
        "workspaces.json",
        "requests.csv",
        "item_matrix.csv",
        "keys.json",
        "config.json",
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
