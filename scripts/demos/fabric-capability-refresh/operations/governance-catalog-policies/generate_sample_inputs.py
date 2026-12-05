"""Synthetic catalog, policy, connection and tenant-setting inputs for the governance demo (group 02).

Scenario: a synthetic casino operator's compliance-reporting estate (60 items
across 5 workspaces, 3 domains), 12 cloud connections, three Fabric policy
sets and a tenant-settings snapshot. Item and owner identifiers are salted
hashes of synthetic labels. No personal data is generated.

Run from the repository root (``FABRIC_POC_HASH_SALT`` is any non-secret demo
value)::

    FABRIC_POC_HASH_SALT=<demo-salt> python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/generate_sample_inputs.py --out <output-dir>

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

SEED = 20261202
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


DOMAINS = {
    "gaming-compliance": {
        "default_label": "Confidential",
        "subdomains": ["ctr-sar", "w2g"],
    },
    "casino-operations": {
        "default_label": "Internal",
        "subdomains": ["floor", "marketing"],
    },
    "federal-reporting": {"default_label": "Confidential", "subdomains": ["fincen"]},
}
TYPES = ["Lakehouse", "Warehouse", "Notebook", "Semantic model", "Report"]
LABELS = ["Public", "Internal", "Confidential", ""]
TAGS = ["pii-free", "regulatory", "gold", "sandbox"]
CATEGORIES = {
    "framework": ["tenant_settings_audit_enabled", "delegation_enabled"],
    "fabric-feature-gates": ["preview_features_enabled", "copilot_enabled"],
    "information-protection-sharing": [
        "labels_enabled",
        "external_sharing_enabled",
        "guest_access_enabled",
    ],
    "networking-encryption": [
        "private_link_enabled",
        "block_public_internet",
        "cmk_enabled",
    ],
    "developer-api-identities": ["service_principals_api", "git_integration"],
    "onelake-audit-monitoring": [
        "onelake_external_apps",
        "audit_enabled",
        "usage_metrics",
    ],
}


def guid_from(salt: str, label: str) -> str:
    h = hash_id(salt, label)
    return f"{h[:8]}-{h[8:12]}-4{h[13:16]}-a{h[17:20]}-{h[20:32]}"


def build(rng: random.Random, salt: str) -> dict[str, Any]:
    domain_names = list(DOMAINS)
    items = []
    for i in range(60):
        dom = rng.choice(domain_names)
        sub = rng.choice(DOMAINS[dom]["subdomains"] + [""])
        endorsement = rng.choice(["", "", "Promoted", "Certified"])
        items.append(
            {
                "item_id": "it-" + hash_id(salt, f"item{i}")[:10],
                "workspace": f"ws{i % 5}",
                "domain": dom if rng.random() > 0.1 else "",
                "subdomain": sub,
                "item_type": rng.choice(TYPES),
                "endorsement": endorsement,
                "label": rng.choice(LABELS),
                "owner": ""
                if rng.random() < 0.1
                else "own-" + hash_id(salt, f"owner{i % 7}")[:8],
                "tags": ";".join(
                    sorted(rng.sample([*TAGS, "undefined-tag"], rng.randint(0, 2)))
                ),
                "reviewer": rng.choice(["", "rev-" + hash_id(salt, "reviewer")[:8]])
                if endorsement == "Certified"
                else "",
                "viewer_can_access": rng.random() < 0.7,
            }
        )
    trusted = [guid_from(salt, "tenant-a"), guid_from(salt, "tenant-b")]
    conns = []
    for i in range(12):
        conns.append(
            {
                "connection_id": "cn-" + hash_id(salt, f"conn{i}")[:10],
                "auth": rng.choice(
                    ["OAuth2", "WorkspaceIdentity", "Basic", "ServicePrincipal"]
                ),
                "tenant": rng.choice([*trusted, guid_from(salt, "tenant-untrusted")]),
                "owner": ""
                if i % 6 == 5
                else "own-" + hash_id(salt, f"owner{i % 7}")[:8],
                "consumers": 0 if i % 5 == 4 else rng.randint(1, 6),
            }
        )
    policies = {
        "external-data-sharing": {
            "scope": "tenant",
            "default": "Block",
            "rules": [
                {"if": {"workspace_domain": "federal-reporting"}, "effect": "Allow"}
            ],
            "cases": [
                ({"workspace_domain": "federal-reporting"}, "Allow"),
                ({"workspace_domain": "casino-operations"}, "Block"),
            ],
        },
        "item-creation": {
            "scope": "capacity",
            "default": "Allow",
            "rules": [
                {"if": {"item_type": "Lakehouse"}, "effect": "Allow"},
                {"if": {"item_type": "Warehouse"}, "effect": "Allow"},
            ],
            "cases": [
                ({"item_type": "Lakehouse"}, "Allow"),
                ({"item_type": "Notebook"}, "Block"),
            ],
        },
        "workspace-settings": {
            "scope": "tenant",
            "default": "Allow",
            "rules": [
                {"if": {"role": "Admin", "group": "platform-admins"}, "effect": "Allow"}
            ],
            "cases": [
                ({"role": "Admin", "group": "platform-admins"}, "Allow"),
                ({"role": "Admin", "group": "everyone"}, "Block"),
            ],
        },
    }
    snap = {}
    for cat, names in CATEGORIES.items():
        for n in names:
            expected = rng.random() < 0.6
            observed = expected if rng.random() < 0.8 else not expected
            snap[f"{cat}/{n}"] = {"expected": expected, "observed": observed}
    return {
        "items": items,
        "config": {
            "domains": DOMAINS,
            "defined_tags": TAGS,
            "trusted_tenants": trusted,
            "allowed_auth": ["OAuth2", "WorkspaceIdentity", "ServicePrincipal"],
            "page_size": 7,
            "metadata_scanning_enabled": True,
            "excluded_workspaces": ["ws4"],
        },
        "connections": conns,
        "policies": policies,
        "tenant_settings": snap,
        "edges": [
            [f"{items[i]['item_id']}", f"{items[j]['item_id']}"]
            for i, j in [(0, 1), (1, 2), (1, 3), (2, 4), (3, 4), (4, 5), (6, 7)]
        ],
    }


def write(out: Path, salt: str) -> list[str]:
    rng = random.Random(SEED)
    data = build(rng, salt)
    keys = [
        "item_id",
        "workspace",
        "domain",
        "subdomain",
        "item_type",
        "endorsement",
        "label",
        "owner",
        "tags",
        "reviewer",
        "viewer_can_access",
    ]
    write_csv(out / "items.csv", keys, [[it[k] for k in keys] for it in data["items"]])
    write_csv(out / "lineage_edges.csv", ["source", "target"], data["edges"])
    for name in ("config", "connections", "policies", "tenant_settings"):
        write_json(out / f"{name}.json", data[name])
    return [
        "items.csv",
        "lineage_edges.csv",
        "config.json",
        "connections.json",
        "policies.json",
        "tenant_settings.json",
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
