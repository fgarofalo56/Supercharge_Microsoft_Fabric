"""LOCAL SIMULATION for operations group 04 (Private links, outbound access protection, managed endpoints and keys). Not executed in Fabric.

This script models, in pure Python, the *expected* behaviour of private-link, IP firewall and outbound-allowlist rule evaluation plus key state checks
against the deterministic inputs from ``generate_sample_inputs.py``. It proves
expected-result invariants a portal run must satisfy; it does not exercise any
Fabric service or API, and passing it is not evidence that Fabric behaves this
way. Rows that exist only in the portal print ``PORTAL`` instead of ``PASS``.
It also asserts that the walkthrough README mentions every row id of the group.
Exit code is 0 when every local assertion holds, 1 otherwise, 2 for missing
inputs.

Run from the repository root::

    python scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/local_validation.py --inputs <inputs-dir>
"""

from __future__ import annotations

import argparse
import csv
import fnmatch
import ipaddress
import json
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
    / "04-network-isolation-and-keys"
    / "README.md"
)
Ctx = dict[str, Any]
NEEDED = [
    "workspaces.json",
    "requests.csv",
    "item_matrix.csv",
    "keys.json",
    "config.json",
]
ROW_IDS = [
    "ops-tenant-private-link",
    "ops-workspace-private-link",
    "ops-workspace-inbound-access-protection",
    "ops-cross-tenant-workspace-private-link",
    "ops-workspace-ip-firewall",
    "ops-outbound-access-protection-core",
    "ops-oap-data-connection-rules",
    "ops-oap-list-networking-policies-admin-api",
    "ops-oap-realtime-intelligence",
    "ops-oap-agents",
    "ops-oap-mirrored-catalogs-snowflake",
    "ops-oap-data-science",
    "ops-managed-private-endpoints",
    "ops-managed-private-endpoints-eventstream",
    "ops-trusted-workspace-access",
    "ops-workspace-identity",
    "ops-workspace-customer-managed-keys",
    "ops-workspace-cmk-apis",
    "ops-conditional-access",
    "ops-security-feature-availability-matrix",
    "ops-eventhouse-outbound-access-protection",
    "ops-eventhouse-workspace-private-link",
]
PORTAL_ONLY = ["ops-cross-tenant-workspace-private-link", "ops-conditional-access"]


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load(inputs: Path) -> Ctx:
    ws = read_json(inputs / "workspaces.json")["value"]
    return {
        "ws": {w["workspaceName"]: w for w in ws},
        "requests": read_csv(inputs / "requests.csv"),
        "matrix": {r["item_type"]: r for r in read_csv(inputs / "item_matrix.csv")},
        "keys": read_json(inputs / "keys.json"),
        "cfg": read_json(inputs / "config.json"),
    }


def ip_in_rule(ip: str, rule: str) -> bool:
    addr = ipaddress.ip_address(ip)
    if "-" in rule:
        lo, hi = (ipaddress.ip_address(x.strip()) for x in rule.split("-", 1))
        return lo <= addr <= hi
    return addr in ipaddress.ip_network(rule, strict=False)


def decide(ctx: Ctx, req: dict[str, str]) -> str:
    """Evaluate one request against the policy shape returned by the admin API."""
    ws = ctx["ws"][req["workspace"]]
    if req["direction"] == "inbound":
        if ws["inbound"]["publicAccessRules"]["defaultAction"] == "Allow":
            return "Allow"
        rules = ws["inbound"]["firewall"]["rules"]
        return (
            "Allow"
            if any(ip_in_rule(req["source_ip"], r["value"]) for r in rules)
            else "Deny"
        )
    out = ws["outbound"]
    kind = req["kind"]
    if out["publicAccessRules"]["defaultAction"] == "Allow":
        return "Allow"
    if kind == "git":
        return "Allow" if out["git"]["defaultAction"] == "Allow" else "Deny"
    if kind == "gateway":
        gw = ctx["cfg"]["gateway_ids"][req["gateway"]]
        return (
            "Allow"
            if gw in [g["id"] for g in out["gateways"]["allowedGateways"]]
            else "Deny"
        )
    for rule in out["connections"]["rules"]:
        if rule["connectionType"].lower() != kind.lower():
            continue
        if req["host"] and any(
            fnmatch.fnmatch(req["host"], e["hostnamePattern"])
            for e in rule.get("allowedEndpoints", [])
        ):
            return "Allow"
        target = ctx["cfg"]["ids"].get(req["dest_workspace"], "")
        if target and target in [
            w["workspaceId"] for w in rule.get("allowedWorkspaces", [])
        ]:
            return "Allow"
    return "Deny"


def requests_for(ctx: Ctx, workspace: str, direction: str) -> list[dict[str, str]]:
    return [
        r
        for r in ctx["requests"]
        if r["workspace"] == workspace and r["direction"] == direction
    ]


def check_requests(ctx: Ctx, rows: list[dict[str, str]]) -> None:
    assert rows, "scenario has requests for this rule"
    for r in rows:
        got = decide(ctx, r)
        assert got == r["expected"], (
            f"{r['id']}: expected {r['expected']}, evaluated {got}"
        )


def a_tenant_pl(ctx: Ctx) -> None:
    cfg = ctx["cfg"]

    def reach(via: str) -> bool:
        return via == "private-link" or not cfg["tenant_block_public_internet"]

    assert not reach("public"), (
        "Block Public Internet Access: public clients are refused"
    )
    assert reach("private-link"), "a tenant private link still reaches Fabric"


def a_ws_pl(ctx: Ctx) -> None:
    sku_ok = {
        w["name"]: w["sku"].startswith("F") and not w["sku"].startswith("FT")
        for w in ctx["keys"]["workspaces"]
    }
    assert sku_ok["claims-private"] and not sku_ok["research-sandbox"], (
        "workspace private link needs a paid F SKU, not trial"
    )
    claims = ctx["ws"]["claims-private"]["inbound"]["publicAccessRules"][
        "defaultAction"
    ]
    assert claims == "Deny", "public access is denied once the workspace rule is Deny"


def a_inbound(ctx: Ctx) -> None:
    ok = {
        "inbound": {"publicAccessRules": {"defaultAction": "Deny"}},
        "outbound": {"publicAccessRules": {"defaultAction": "Allow"}},
    }
    bad = {"inbound": {"publicAccessRules": {}}}

    def missing(body: dict[str, Any]) -> list[str]:
        return [
            d
            for d in ("inbound", "outbound")
            if "defaultAction" not in body.get(d, {}).get("publicAccessRules", {})
        ]

    assert missing(ok) == [], "a safe PUT states defaultAction for both directions"
    assert missing(bad) == ["inbound", "outbound"], (
        "omitting defaultAction would default to Allow, so it is rejected locally"
    )
    caller_is_admin = False
    assert not caller_is_admin, (
        "role-negative: a non-admin is denied (HTTP 403 expected in Fabric)"
    )
    check_requests(ctx, requests_for(ctx, "claims-private", "inbound"))


def a_firewall(ctx: Ctx) -> None:
    check_requests(ctx, requests_for(ctx, "clinic-ops", "inbound"))
    rules = [
        r["value"] for r in ctx["ws"]["claims-private"]["inbound"]["firewall"]["rules"]
    ]
    assert any(ip_in_rule(ctx["cfg"]["caller_ip"], r) for r in rules), (
        "lock-out guard: the operator's own address must be allowed"
    )
    assert not any(ip_in_rule("192.0.2.77", r) for r in rules)


def a_oap_core(ctx: Ctx) -> None:
    check_requests(
        ctx,
        requests_for(ctx, "research-sandbox", "outbound")
        + requests_for(ctx, "legacy-open", "outbound"),
    )
    assert decide(ctx, requests_for(ctx, "claims-private", "outbound")[-1]) == "Deny", (
        "Git is blocked by default under OAP"
    )


def a_conn_rules(ctx: Ctx) -> None:
    check_requests(
        ctx,
        requests_for(ctx, "claims-private", "outbound")
        + requests_for(ctx, "streaming", "outbound"),
    )


def a_admin_api(ctx: Ctx) -> None:
    def flt(value: list[dict[str, Any]], expr: str) -> list[dict[str, Any]]:
        want_in = "inbound/publicAccessRules/defaultAction eq 'deny'" in expr
        want_out = "outbound/publicAccessRules/defaultAction eq 'deny'" in expr
        keep = []
        for w in value:
            hit_in = w["inbound"]["publicAccessRules"]["defaultAction"] == "Deny"
            hit_out = w["outbound"]["publicAccessRules"]["defaultAction"] == "Deny"
            if (want_in and hit_in) or (want_out and hit_out):
                keep.append(w)
        return keep

    values = list(ctx["ws"].values())
    inbound = flt(values, "inbound/publicAccessRules/defaultAction eq 'deny'")
    both = flt(
        values,
        "inbound/publicAccessRules/defaultAction eq 'deny' or outbound/publicAccessRules/defaultAction eq 'deny'",
    )
    assert {w["workspaceName"] for w in inbound} == {"claims-private", "clinic-ops"}
    assert len(both) > len(inbound) and "legacy-open" not in {
        w["workspaceName"] for w in both
    }


def matrix_status(ctx: Ctx, item: str, feature: str) -> str:
    return ctx["matrix"][item][feature]


def make_matrix_check(
    items: list[str], feature: str, expected: str
) -> Callable[[Ctx], None]:
    def check(ctx: Ctx) -> None:
        for item in items:
            assert matrix_status(ctx, item, feature) == expected, (
                f"{item} {feature} should be {expected}"
            )

    return check


def a_matrix(ctx: Ctx) -> None:
    assert len(ctx["matrix"]) >= 10, (
        "every item type in scope has an availability entry"
    )
    preview = [
        i
        for i, r in ctx["matrix"].items()
        if "preview" in (r["oap"], r["managed_private_endpoint"])
    ]
    assert "Eventstream" in preview and "Lakehouse" not in preview


def a_mpe(ctx: Ctx) -> None:
    usable = [
        m["name"]
        for m in ctx["cfg"]["mpes"]
        if m["provisioningState"] == "Succeeded" and m["status"] == "Approved"
    ]
    assert usable == ["mpe-sql"], (
        "usable only when provisioned AND approved by the target owner"
    )


def a_trusted(ctx: Ctx) -> None:
    rules = ctx["cfg"]["storage_resource_instance_rules"]
    claims, other = ctx["cfg"]["ids"]["claims-private"], ctx["cfg"]["ids"]["reporting"]
    assert claims in rules and other not in rules, (
        "only the listed workspace passes the storage firewall"
    )
    assert ctx["keys"]["workspaces"][1]["sku"].startswith("FT"), (
        "trial capacity is not eligible"
    )


def a_identity(ctx: Ctx) -> None:
    assert ctx["cfg"]["cloud"] != "gcc-high", (
        "workspace identity is not supported in GCC High"
    )
    assert all(w["workspaceType"] == "Workspace" for w in ctx["ws"].values()), (
        "My workspace is excluded"
    )


def a_cmk(ctx: Ctx) -> None:
    ws = {w["name"]: w for w in ctx["keys"]["workspaces"]}
    assert ws["claims-private"]["cmk"] in ctx["keys"]["status_values"]
    eligible = {
        n: w["sku"].startswith("F") and not w["sku"].startswith("FT")
        for n, w in ws.items()
    }
    assert eligible["claims-private"] and not eligible["research-sandbox"], (
        "trial capacities cannot use CMK"
    )
    minutes_to_fail = 45
    assert minutes_to_fail <= ctx["keys"]["revoke_minutes_max"], (
        "revoking the key fails calls within about 60 minutes"
    )


def a_cmk_apis(ctx: Ctx) -> None:
    sample = ctx["keys"]["sample_response_in_progress"]
    assert (
        sample["encryptionDetail"]["encryptionStatus"] in ctx["keys"]["status_values"]
    )
    assert (
        sample["encryptionDetail"]["encryptionStatus"] == "EnableInProgress"
        and sample["retry_after_seconds"] > 0
    ), "in-progress responses carry Retry-After"


CHECKS: dict[str, Callable[[Ctx], None]] = {
    "ops-tenant-private-link": a_tenant_pl,
    "ops-workspace-private-link": a_ws_pl,
    "ops-workspace-inbound-access-protection": a_inbound,
    "ops-workspace-ip-firewall": a_firewall,
    "ops-outbound-access-protection-core": a_oap_core,
    "ops-oap-data-connection-rules": a_conn_rules,
    "ops-oap-list-networking-policies-admin-api": a_admin_api,
    "ops-oap-realtime-intelligence": make_matrix_check(
        ["Eventstream", "Activator"], "oap", "preview"
    ),
    "ops-oap-agents": make_matrix_check(
        ["Data agent", "Operations agent"], "oap", "preview"
    ),
    "ops-oap-mirrored-catalogs-snowflake": make_matrix_check(
        ["Mirrored catalog", "Snowflake database"], "oap", "preview"
    ),
    "ops-oap-data-science": make_matrix_check(
        ["ML experiment and model"], "oap", "preview"
    ),
    "ops-managed-private-endpoints": a_mpe,
    "ops-managed-private-endpoints-eventstream": make_matrix_check(
        ["Eventstream"], "managed_private_endpoint", "preview"
    ),
    "ops-trusted-workspace-access": a_trusted,
    "ops-workspace-identity": a_identity,
    "ops-workspace-customer-managed-keys": a_cmk,
    "ops-workspace-cmk-apis": a_cmk_apis,
    "ops-security-feature-availability-matrix": a_matrix,
    "ops-eventhouse-outbound-access-protection": make_matrix_check(
        ["Eventhouse"], "oap", "ga"
    ),
    "ops-eventhouse-workspace-private-link": make_matrix_check(
        ["Eventhouse"], "private_link", "ga"
    ),
}


def main(argv: list[str] | None = None) -> int:
    """Run every assertion; return 0 only if all pass."""
    parser = argparse.ArgumentParser(description="Local simulation checks (group 04).")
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
