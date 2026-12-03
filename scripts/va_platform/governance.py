#!/usr/bin/env python3
"""OneLake security (row and column level) and catalog metadata for the VA showcase.

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Three things, all resolved by name at run time:

1. Marketplace-style item descriptions for every VA gold lakehouse, semantic
   model, data agent and report (derived from the use-case manifest titles and
   descriptions; no numbers are invented).
2. OneLake security data access roles on ONE lakehouse (``lh_gold`` in
   ``VA - Health Access``): a row-filtered role and a column-hidden role. The
   roles API replaces the full role set, so existing roles (including
   DefaultReader) are read first and sent back unchanged.
3. Optional Fabric tags (admin API). Failure is non-fatal.

Default is a DRY RUN that prints each call and makes no network call.

Run::

    python -m scripts.va_platform.governance                       # dry run
    python -m scripts.va_platform.governance --apply [--member user@example.org]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from scripts.va_platform import _common as c

USECASES = _ROOT / "scripts" / "demo_deploy" / "usecases"
MAX_DESCRIPTION = 256

ROLE_ROWS = "NetworkAnalystsN14"
ROLE_COLUMNS = "CareCoordinatorsNoCost"
ROW_NETWORK = "Network 14"

# Facility and network level gold tables that carry network_id
# (va-health-access-wait-times; columns checked against the live gold column list).
ACCESS_TABLES = (
    "gold_va_access_wait_kpis",
    "gold_va_access_facility_map",
    "gold_va_access_network_summary",
)

# Community care gold tables (va-community-care) and the columns each exposes.
# The cost columns are deliberately absent from every list: a column constraint is
# an allow-list, so anything not named is hidden from the role.
HIDDEN_COST_COLUMNS = ("total_episode_cost", "cost_per_episode")
CCARE_COLUMNS: dict[str, tuple[str, ...]] = {
    "gold_va_ccare_referral_kpis": (
        "facility_id", "facility_name", "network_id", "state", "referral_month",
        "service_line", "referrals", "total_days_referral_to_appt", "claims_paid",
        "total_days_to_pay", "paid_within_30_count", "avg_days_referral_to_appt",
        "avg_days_to_pay", "pct_paid_within_30", "data_label",
    ),
    "gold_va_ccare_eligibility_mix": (
        "referral_month", "eligibility_reason", "referrals",
        "total_days_referral_to_appt", "claims_paid", "total_days_to_pay",
        "paid_within_30_count", "share_of_month", "avg_days_referral_to_appt",
        "avg_days_to_pay", "pct_paid_within_30", "data_label",
    ),
    "gold_va_ccare_provider_timeliness": (
        "provider_id", "provider_name", "provider_network", "provider_state",
        "referrals", "total_days_referral_to_appt", "claims_paid",
        "total_days_to_pay", "paid_within_30_count", "avg_days_referral_to_appt",
        "avg_days_to_pay", "pct_paid_within_30", "data_label", "is_slow",
    ),
}  # fmt: skip

TAGS = ("VA showcase", "Synthetic", "Certified data product")


# --------------------------------------------------------------- descriptions
def load_manifests() -> list[dict[str, Any]]:
    out = []
    for path in sorted(USECASES.glob("va-*.yaml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        out.append(
            {
                "id": data["id"],
                "title": data["title"],
                "workspace": data["workspace"],
                "description": data.get("description", "").strip(),
            }
        )
    return out


def fit(text: str, limit: int = MAX_DESCRIPTION) -> str:
    """Trim to ``limit`` characters on a word boundary, ending with a period."""
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:.")
    return cut + "."


def blurb_model(m: dict[str, Any]) -> str:
    return fit(f"Certified semantic model: {m['title']}. {m['description']}")


def blurb_report(m: dict[str, Any]) -> str:
    return fit(f"Interactive report: {m['title']}. {m['description']}")


def blurb_agent(m: dict[str, Any]) -> str:
    return fit(
        f"Data agent: ask plain-language questions about {m['title']}. "
        "Answers come from certified gold tables. All data is synthetic."
    )


def blurb_lakehouse(workspace: str, manifests: list[dict[str, Any]]) -> str:
    titles = "; ".join(m["title"] for m in manifests)
    return fit(
        f"Certified gold data products for {workspace}: {titles}. All data is synthetic."
    )


def description_targets(
    manifests: list[dict[str, Any]],
) -> list[tuple[str, str, str, str]]:
    """``(workspace, item name, item type, description)`` for every VA item."""
    targets: list[tuple[str, str, str, str]] = []
    by_ws: dict[str, list[dict[str, Any]]] = {}
    for m in manifests:
        by_ws.setdefault(m["workspace"], []).append(m)
        targets += [
            (m["workspace"], f"{m['id']}_model", "SemanticModel", blurb_model(m)),
            (m["workspace"], f"{m['id']}_report", "Report", blurb_report(m)),
            (m["workspace"], f"{m['id']}_data_agent", "DataAgent", blurb_agent(m)),
        ]
    for ws, ms in sorted(by_ws.items()):
        targets.append((ws, c.GOLD_LAKEHOUSE, "Lakehouse", blurb_lakehouse(ws, ms)))
    return targets


# ------------------------------------------------------------------ OneLake roles
def _role(
    name: str, paths: list[str], constraints: dict[str, Any], members: dict[str, Any]
) -> dict[str, Any]:
    return {
        "name": name,
        "decisionRules": [
            {
                "effect": "Permit",
                "permission": [
                    {"attributeName": "Path", "attributeValueIncludedIn": paths},
                    {"attributeName": "Action", "attributeValueIncludedIn": ["Read"]},
                ],
                "constraints": constraints,
            }
        ],
        "members": members,
    }


def row_role(members: dict[str, Any]) -> dict[str, Any]:
    """Read on the facility/network tables, rows limited to one network."""
    rows = [
        {
            "tablePath": f"/Tables/{t}",
            "value": f"SELECT * FROM {t} WHERE network_id = {c.quote_sql_literal(ROW_NETWORK)}",
        }
        for t in ACCESS_TABLES
    ]
    return _role(
        ROLE_ROWS,
        [f"/Tables/{t}" for t in ACCESS_TABLES],
        {"rows": rows},
        members,
    )


def column_role(members: dict[str, Any]) -> dict[str, Any]:
    """Read on the community care tables with the cost columns left out."""
    cols = [
        {
            "tablePath": f"/Tables/{t}",
            "columnNames": list(names),
            "columnEffect": "Permit",
            "columnAction": ["Read"],
        }
        for t, names in CCARE_COLUMNS.items()
    ]
    return _role(
        ROLE_COLUMNS,
        [f"/Tables/{t}" for t in CCARE_COLUMNS],
        {"columns": cols},
        members,
    )


def merge_roles(
    existing: list[dict[str, Any]], ours: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Keep every existing role untouched (minus server-assigned id/eTag); replace ours by name."""
    names = {r["name"] for r in ours}
    kept = [
        {k: v for k, v in role.items() if k not in ("id", "eTag")}
        for role in existing
        if role.get("name") not in names
    ]
    return [*kept, *ours]


def entra_member(upn: str) -> dict[str, str]:
    """Resolve a user principal name to an Entra member object via the operator's az login."""
    from scripts.demo_deploy import fabric as f

    user = f.az_json(["ad", "user", "show", "--id", upn])
    account = f.az_json(["account", "show"])
    return {"objectId": str(user["id"]), "tenantId": str(account["tenantId"])}


def list_roles(api: c.Api, ws: str, lh: str) -> tuple[int, list[dict[str, Any]]]:
    roles: list[dict[str, Any]] = []
    path = f"workspaces/{ws}/items/{lh}/dataAccessRoles"
    token = ""
    while True:
        status, res = api.request(
            "GET", path + (f"?continuationToken={token}" if token else "")
        )
        if not api.apply:
            return 0, []
        if status != 200 or not isinstance(res, dict):
            return status, []
        roles += list(res.get("value", []))
        token = res.get("continuationToken") or ""
        if not token:
            return 200, roles


def apply_roles(api: c.Api, members: list[dict[str, str]]) -> None:
    ws = api.workspace(c.WS_HEALTH_ACCESS)
    lh = api.find(ws, c.GOLD_LAKEHOUSE, "Lakehouse") or ""
    member_block: dict[str, Any] = {"microsoftEntraMembers": members}
    ours = [row_role(member_block), column_role(member_block)]
    if not members:
        api.say("no --member given: both roles are created with no members")
    status, existing = list_roles(api, ws, lh)
    if not api.apply:
        api.say(
            "(dry run) the live run keeps every role returned above (DefaultReader "
            "included) and only adds or replaces the two roles below; the PUT then "
            "carries that merged set. Shown here without the existing roles."
        )
    if api.apply and status != 200:
        api.manual(
            "Turn on OneLake security for lh_gold (the roles API is not available yet)",
            [
                "Open lh_gold in VA - Health Access.",
                "Select Manage OneLake security and confirm the opt-in prompt.",
                "Re-run this script with --apply.",
            ],
        )
        return
    body = {"value": merge_roles(existing, ours)}
    path = f"workspaces/{ws}/items/{lh}/dataAccessRoles"
    if api.apply:
        status, res = api.request("PUT", path + "?dryRun=true", body)
        if status != 200:
            api.manual(
                f"Roles dry run was rejected (HTTP {status}); create them in the portal",
                [
                    "Open lh_gold in VA - Health Access > Manage OneLake security > New role.",
                    f"Role {ROLE_ROWS}: Read on {', '.join(ACCESS_TABLES)}; row security "
                    f"network_id = {c.quote_sql_literal(ROW_NETWORK)}.",
                    f"Role {ROLE_COLUMNS}: Read on {', '.join(CCARE_COLUMNS)}; column security "
                    f"hides {', '.join(HIDDEN_COST_COLUMNS)}.",
                    f"API said: {str(res)[:300]}",
                ],
            )
            return
    status, res = api.request("PUT", path, body)
    if api.apply and status != 200:
        api.say(f"WARNING: role update failed (HTTP {status}): {str(res)[:300]}")


# ------------------------------------------------------------------- tags
def apply_tags(api: c.Api, targets: list[tuple[str, str, str]]) -> None:
    """Create tenant tags and apply them. Every failure is non-fatal."""
    api.step("Fabric tags (optional, needs Fabric admin)")
    try:
        status, res = api.request("GET", "admin/tags")
        have: dict[str, str] = {}
        if api.apply and status == 200 and isinstance(res, dict):
            have = {
                t["displayName"]: t["id"] for t in res.get("value", res.get("tags", []))
            }
        elif api.apply:
            api.say(f"tags skipped: list tags returned HTTP {status}")
            return
        missing = [t for t in TAGS if t not in have]
        if missing:
            status, res = api.request(
                "POST",
                "admin/tags/bulkCreateTags",
                {
                    "scope": {"type": "Tenant"},
                    "createTagsRequest": [{"displayName": t} for t in missing],
                },
            )
            if api.apply and status in (200, 201) and isinstance(res, dict):
                have.update({t["displayName"]: t["id"] for t in res.get("tags", [])})
            elif api.apply:
                api.say(f"tags skipped: create tags returned HTTP {status}")
                return
        for ws_name, name, typ in targets:
            ws = api.workspace(ws_name)
            item = api.find(ws, name, typ)
            if not item:
                continue
            ids = [have.get(t, f"<tag id '{t}'>") for t in TAGS]
            api.request(
                "POST", f"workspaces/{ws}/items/{item}/applyTags", {"tags": ids}
            )
    except Exception as exc:  # tags are optional
        api.say(f"tags skipped: {exc}")


# ------------------------------------------------------------------- main
def apply_descriptions(
    api: c.Api, manifests: list[dict[str, Any]]
) -> list[tuple[str, str, str]]:
    api.step("1. Item descriptions (catalog blurbs)")
    touched: list[tuple[str, str, str]] = []
    cache: dict[str, dict[tuple[str, str], dict[str, Any]]] = {}
    for ws_name, name, typ, text in description_targets(manifests):
        ws = api.workspace(ws_name)
        if api.apply:
            from scripts.demo_deploy import fabric as f

            index = cache.setdefault(
                ws, {(i["displayName"], i["type"]): i for i in f.items(ws)}
            )
            item = index.get((name, typ))
            if not item:
                api.say(f"   not deployed, skipped: {ws_name} / {name} ({typ})")
                continue
            if item.get("description") == text:
                api.say(f"   up to date: {ws_name} / {name}")
                touched.append((ws_name, name, typ))
                continue
            item_id = str(item["id"])
        else:
            item_id = f"<id of {typ} '{name}'>"
        api.request("PATCH", f"workspaces/{ws}/items/{item_id}", {"description": text})
        touched.append((ws_name, name, typ))
    return touched


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--apply", action="store_true", help="execute (default: dry run)")
    ap.add_argument(
        "--member",
        action="append",
        default=[],
        metavar="UPN",
        help="add this user to both OneLake roles (repeatable); default: no members",
    )
    ap.add_argument("--skip-descriptions", action="store_true")
    ap.add_argument("--skip-roles", action="store_true")
    ap.add_argument("--skip-tags", action="store_true")
    args = ap.parse_args(argv)

    api = c.Api(apply=args.apply)
    api.say(c.DISCLAIMER)
    api.say(f"mode: {'APPLY' if args.apply else 'DRY RUN (no network calls)'}")
    manifests = load_manifests()
    api.say(f"{len(manifests)} VA use-case manifests")

    touched: list[tuple[str, str, str]] = []
    if not args.skip_descriptions:
        touched = apply_descriptions(api, manifests)
    if not args.skip_roles:
        api.step(
            f"2. OneLake security roles on {c.GOLD_LAKEHOUSE} in {c.WS_HEALTH_ACCESS}"
        )
        members = [] if not args.apply else [entra_member(u) for u in args.member]
        if not args.apply and args.member:
            api.say(f"(dry run) would resolve {len(args.member)} member(s) with az")
        apply_roles(api, members)
    if not args.skip_tags:
        apply_tags(api, touched)
    api.say(
        "\ndone."
        if args.apply
        else "\ndry run complete; nothing was sent. Re-run with --apply."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
