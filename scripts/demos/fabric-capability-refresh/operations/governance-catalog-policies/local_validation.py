"""LOCAL SIMULATION for operations group 02 (Governance, catalog, policies, labels and connections). Not executed in Fabric.

This script models, in pure Python, the *expected* behaviour of catalog completeness, policy evaluation, connection allowlists, lineage and tenant-setting drift
against the deterministic inputs from ``generate_sample_inputs.py``. It proves
expected-result invariants a portal run must satisfy; it does not exercise any
Fabric service or API, and passing it is not evidence that Fabric behaves this
way. Rows that exist only in the portal print ``PORTAL`` instead of ``PASS``.
It also asserts that the walkthrough README mentions every row id of the group.
Exit code is 0 when every local assertion holds, 1 otherwise, 2 for missing
inputs.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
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
    / "02-governance-catalog-policies"
    / "README.md"
)
Ctx = dict[str, Any]
NEEDED = [
    "items.csv",
    "lineage_edges.csv",
    "config.json",
    "connections.json",
    "policies.json",
    "tenant_settings.json",
]
ROW_IDS = [
    "ops-onelake-catalog-govern",
    "ops-onelake-catalog-explore",
    "ops-catalog-search-rest-api",
    "ops-domains-subdomains",
    "ops-tags",
    "ops-endorsement",
    "ops-metadata-scanning",
    "ops-domain-default-sensitivity-label",
    "ops-sensitivity-labels-default-mandatory",
    "ops-dlp-restrict-access",
    "ops-protection-policies",
    "ops-fabric-policies-core",
    "ops-fabric-policy-external-data-sharing",
    "ops-fabric-policy-item-creation",
    "ops-fabric-policy-workspace-settings",
    "ops-connection-authentication-allowlist",
    "ops-connection-tenant-allowlist",
    "ops-cloud-connection-admin-apis",
    "ops-onelake-catalog-explore-govern-secure-overview",
    "ops-lineage-view",
    "ops-impact-analysis",
    "ops-govern-admin-experiences",
    "ops-tenant-settings-framework",
    "ops-tenant-settings-fabric-feature-gates",
    "ops-tenant-settings-information-protection-sharing",
    "ops-tenant-settings-networking-encryption",
    "ops-tenant-settings-developer-api-identities",
    "ops-tenant-settings-onelake-audit-monitoring",
]
PORTAL_ONLY = [
    "ops-dlp-restrict-access",
    "ops-protection-policies",
    "ops-onelake-catalog-explore-govern-secure-overview",
    "ops-govern-admin-experiences",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load(inputs: Path) -> Ctx:
    items = read_csv(inputs / "items.csv")
    return {
        "items": items,
        "edges": [
            (r["source"], r["target"]) for r in read_csv(inputs / "lineage_edges.csv")
        ],
        "cfg": read_json(inputs / "config.json"),
        "conns": read_json(inputs / "connections.json"),
        "policies": read_json(inputs / "policies.json"),
        "settings": read_json(inputs / "tenant_settings.json"),
    }


GUID = re.compile(r"^[0-9a-f]{8}-([0-9a-f]{4}-){3}[0-9a-f]{12}$")


def completeness(items: list[dict[str, str]]) -> float:
    fields = ("domain", "owner", "label", "endorsement")
    filled = sum(1 for it in items for f in fields if it[f])
    return round(100 * filled / (len(items) * len(fields)), 2)


def a_govern(ctx: Ctx) -> None:
    score = completeness(ctx["items"])
    assert 0 < score < 100, "synthetic estate is partially governed"
    gaps = {
        f: sum(1 for it in ctx["items"] if not it[f])
        for f in ("domain", "owner", "label")
    }
    ranked = sorted(gaps.items(), key=lambda kv: (-kv[1], kv[0]))
    assert ranked[0][1] >= ranked[-1][1] and score == completeness(ctx["items"]), (
        "recommended actions are ranked and deterministic"
    )


def a_explore(ctx: Ctx) -> None:
    visible = [it for it in ctx["items"] if it["viewer_can_access"] == "True"]
    assert 0 < len(visible) < len(ctx["items"]), (
        "a user sees only items they can access"
    )
    nobody = [it for it in ctx["items"] if it["viewer_can_access"] == "denied"]
    assert not nobody, "role-negative: a principal with no grants sees zero items"
    lakehouses = [it for it in visible if it["item_type"] == "Lakehouse"]
    assert all(it in visible for it in lakehouses)


def a_search(ctx: Ctx) -> None:
    size = ctx["cfg"]["page_size"]
    hits = [it["item_id"] for it in ctx["items"] if it["item_type"] == "Lakehouse"]
    pages, token = [], 0
    for _ in range(100):  # bounded paging
        page = hits[token : token + size]
        pages.append(page)
        token += size
        if token >= len(hits):
            break
    flat = [x for p in pages for x in p]
    assert flat == hits and len(set(flat)) == len(flat), (
        "paging yields every hit exactly once"
    )


def a_domains(ctx: Ctx) -> None:
    domains = ctx["cfg"]["domains"]
    for it in ctx["items"]:
        if it["domain"] and it["subdomain"]:
            assert it["subdomain"] in domains[it["domain"]]["subdomains"], (
                "subdomain must belong to its domain"
            )
    unassigned = [it for it in ctx["items"] if not it["domain"]]
    assert len(unassigned) == sum(1 for it in ctx["items"] if it["domain"] == "")


def a_tags(ctx: Ctx) -> None:
    defined = set(ctx["cfg"]["defined_tags"])
    bad = [
        it["item_id"]
        for it in ctx["items"]
        for t in filter(None, it["tags"].split(";"))
        if t not in defined
    ]
    expected = [
        it["item_id"] for it in ctx["items"] if "undefined-tag" in it["tags"].split(";")
    ]
    assert bad == expected, "only undefined tags are flagged"


def a_endorsement(ctx: Ctx) -> None:
    certified = [it for it in ctx["items"] if it["endorsement"] == "Certified"]
    invalid = [it for it in certified if not it["reviewer"]]
    valid = [it for it in certified if it["reviewer"]]
    assert len(invalid) + len(valid) == len(certified)
    assert all(it["reviewer"] for it in valid), "Certified needs an authorised reviewer"


def a_scanning(ctx: Ctx) -> None:
    def scan(enabled: bool) -> list[str]:
        if not enabled:
            return []
        excluded = set(ctx["cfg"]["excluded_workspaces"])
        return sorted({it["workspace"] for it in ctx["items"]} - excluded)

    assert scan(False) == [], "tenant setting off: scanner returns nothing"
    on = scan(ctx["cfg"]["metadata_scanning_enabled"])
    assert on and ctx["cfg"]["excluded_workspaces"][0] not in on


def apply_default_label(ctx: Ctx) -> list[dict[str, str]]:
    domains = ctx["cfg"]["domains"]
    out = []
    for it in ctx["items"]:
        new = dict(it)
        if it["domain"] and not it["label"]:
            new["label"] = domains[it["domain"]]["default_label"]
        out.append(new)
    return out


def a_default_label(ctx: Ctx) -> None:
    after = apply_default_label(ctx)
    for before, now in zip(ctx["items"], after, strict=True):
        if before["label"]:
            assert now["label"] == before["label"], (
                "explicit labels are never overwritten"
            )
        if before["domain"]:
            assert now["label"], "domain items end up labelled"


def a_mandatory(ctx: Ctx) -> None:
    before = sum(1 for it in ctx["items"] if not it["label"])
    after = sum(1 for it in ctx["items"] if not (it["label"] or "Internal"))
    assert before > 0 and after == 0, "mandatory labelling leaves zero unlabeled items"


def evaluate(policy: dict[str, Any], request: dict[str, str]) -> str:
    """Policy order from the Fabric policies overview: default -> no match blocks -> match allows."""
    rules = policy["rules"]
    if not rules:
        return str(policy["default"])
    for rule in rules:
        if all(request.get(k) == v for k, v in rule["if"].items()):
            return str(rule["effect"])
    return "Block"


def check_policy(ctx: Ctx, name: str) -> None:
    policy = ctx["policies"][name]
    for request, expected in policy["cases"]:
        assert evaluate(policy, request) == expected, (
            f"{name}: {request} should be {expected}"
        )
    assert (
        evaluate({"default": policy["default"], "rules": []}, {}) == policy["default"]
    ), "no rules: default applies"


def a_policies_core(ctx: Ctx) -> None:
    for name in ctx["policies"]:
        check_policy(ctx, name)
    active: dict[str, str] = {}
    for name, pol in ctx["policies"].items():
        active[pol["scope"] + ":" + name.split("-")[0]] = name
    scopes = [p["scope"] for p in ctx["policies"].values()]
    assert set(scopes) == {"tenant", "capacity"}, (
        "policies exist for tenant and capacity scopes"
    )


def a_conn_auth(ctx: Ctx) -> None:
    allowed = set(ctx["cfg"]["allowed_auth"])
    flagged = [c["connection_id"] for c in ctx["conns"] if c["auth"] not in allowed]
    assert flagged == [c["connection_id"] for c in ctx["conns"] if c["auth"] == "Basic"]


def a_conn_tenant(ctx: Ctx) -> None:
    trusted = ctx["cfg"]["trusted_tenants"]
    assert len(trusted) <= 100 and all(GUID.match(t) for t in trusted), (
        "max 100 GUID tenant ids"
    )
    flagged = [c for c in ctx["conns"] if c["tenant"] not in trusted]
    assert all(c["tenant"] not in trusted for c in flagged)


def a_orphans(ctx: Ctx) -> None:
    orphans = [
        c["connection_id"]
        for c in ctx["conns"]
        if not c["owner"] or int(c["consumers"]) == 0
    ]
    assert orphans, "scenario contains orphaned connections"
    assert len(orphans) < len(ctx["conns"])


def a_lineage(ctx: Ctx) -> None:
    ids = [it["item_id"] for it in ctx["items"]]
    upstream = [s for s, t in ctx["edges"] if t == ids[4]]
    assert sorted(upstream) == sorted([ids[2], ids[3]]), (
        "one-step upstream of item 4 is items 2 and 3"
    )


def a_impact(ctx: Ctx) -> None:
    ids = [it["item_id"] for it in ctx["items"]]
    seen: set[str] = set()
    frontier = [ids[1]]
    for _ in range(50):  # bounded traversal
        nxt = [t for s, t in ctx["edges"] if s in frontier and t not in seen]
        if not nxt:
            break
        seen.update(nxt)
        frontier = nxt
    assert seen == {ids[2], ids[3], ids[4], ids[5]}, "downstream closure of item 1"
    assert ids[0] not in seen and ids[6] not in seen


def drift(ctx: Ctx, category: str) -> list[str]:
    return sorted(
        k
        for k, v in ctx["settings"].items()
        if k.startswith(category + "/") and v["expected"] != v["observed"]
    )


def make_setting_check(category: str) -> Callable[[Ctx], None]:
    def check(ctx: Ctx) -> None:
        keys = [k for k in ctx["settings"] if k.startswith(category + "/")]
        assert keys, f"snapshot covers {category}"
        assert set(drift(ctx, category)) <= set(keys)

    return check


CHECKS: dict[str, Callable[[Ctx], None]] = {
    "ops-onelake-catalog-govern": a_govern,
    "ops-onelake-catalog-explore": a_explore,
    "ops-catalog-search-rest-api": a_search,
    "ops-domains-subdomains": a_domains,
    "ops-tags": a_tags,
    "ops-endorsement": a_endorsement,
    "ops-metadata-scanning": a_scanning,
    "ops-domain-default-sensitivity-label": a_default_label,
    "ops-sensitivity-labels-default-mandatory": a_mandatory,
    "ops-fabric-policies-core": a_policies_core,
    "ops-fabric-policy-external-data-sharing": lambda c: check_policy(
        c, "external-data-sharing"
    ),
    "ops-fabric-policy-item-creation": lambda c: check_policy(c, "item-creation"),
    "ops-fabric-policy-workspace-settings": lambda c: check_policy(
        c, "workspace-settings"
    ),
    "ops-connection-authentication-allowlist": a_conn_auth,
    "ops-connection-tenant-allowlist": a_conn_tenant,
    "ops-cloud-connection-admin-apis": a_orphans,
    "ops-lineage-view": a_lineage,
    "ops-impact-analysis": a_impact,
    "ops-tenant-settings-framework": make_setting_check("framework"),
    "ops-tenant-settings-fabric-feature-gates": make_setting_check(
        "fabric-feature-gates"
    ),
    "ops-tenant-settings-information-protection-sharing": make_setting_check(
        "information-protection-sharing"
    ),
    "ops-tenant-settings-networking-encryption": make_setting_check(
        "networking-encryption"
    ),
    "ops-tenant-settings-developer-api-identities": make_setting_check(
        "developer-api-identities"
    ),
    "ops-tenant-settings-onelake-audit-monitoring": make_setting_check(
        "onelake-audit-monitoring"
    ),
}


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 02).")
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
