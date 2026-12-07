---
hero: assets/heroes/features.svg
hero_alt: "Fabric feature — Workspace IP Firewall"
type: feature
---
# 🛡️ Workspace IP Firewall

<div align="center" markdown>

**IP-Based Inbound Access Control for Fabric Workspaces**

![Category](https://img.shields.io/badge/Category-Security_Networking-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

> **Scope change (2026-12-04):** earlier versions of this page also described "surge protection" as request-rate throttling with per-endpoint limits and 429 retry logic. That description was incorrect. Fabric surge protection is a **capacity administration** feature (a per-workspace compute-unit cap over a rolling 24 hours, plus capacity-level background rejection). It now lives in [Capacity Surge Protection and Billing](capacity-surge-and-billing.md). The unsupported REST payloads, "trusted service bypass" and service-tag procedures that appeared here were removed because no official documentation supports them.

## 🎯 Overview

Workspace IP firewall rules let a **workspace admin** allow inbound connections to a workspace only from a list of trusted **public** IP addresses. The rules add a network layer on top of Entra ID authentication and workspace roles. They apply to inbound traffic only and do not restrict outbound connections (use [outbound access protection](network-isolation-oap-and-keys.md) for that).

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Workspace IP firewall rules | **Unconfirmed**: the setup article (updated 2026-02-12), the inbound access protection article and the tenant settings index carry no preview or GA label and the release tracker has no entry; an earlier "(preview)" reading came from a tenant-setting label that no longer appears. Do not present this as GA or as preview | [Protect workspaces by using IP firewall rules](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-overview), [Set up workspace IP firewall rules](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-set-up) | Workspace on a Fabric or trial capacity; public IPv4/CIDR only (no RFC 1918 ranges); up to 256 rules per workspace; inbound only |
| Resource instance rules (inbound trusted resources) | **Public preview** (per tenant setting *Allow inbound trusted resources (preview)*) | [Manage workspace inbound access with resource instance rules](https://learn.microsoft.com/fabric/onelake/onelake-manage-inbound-access-trusted-resources) | Allows named Azure resource instances whose outbound IPs are dynamic |

**Verified 2026-12-04** against the articles above. Commercial Fabric documentation does not establish availability in GCC, GCC High or other sovereign clouds; see [Fabric for US Government](fabric-us-government.md).

**Hands-on walkthrough:** [Network isolation and keys](../tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md) (created by a later lane of this refresh; the link resolves once that tutorial lands).

---

## 🔐 Prerequisites and permissions

| Requirement | Detail |
|---|---|
| Tenant setting | **Configure workspace IP firewall rules and trusted resource instances** (Advanced networking). Enabled by default; a Fabric administrator can disable it. Changes take up to 15 minutes. |
| Role | **Workspace admin** on the target workspace. |
| Workspace type | Assigned to a Fabric capacity or a trial capacity. |
| Resource provider | First use of workspace-level network features in the tenant: re-register **Microsoft.Fabric** in the Azure subscription (Subscriptions > Settings > Resource providers > Microsoft.Fabric > Re-register). |

---

## 🏗️ How it works

When rules are enabled, Fabric checks the client's public IP against the allow list before granting access to workspace items. Two kinds of connection reach the workspace: connections from an allowed public IP, and connections from an approved virtual network through workspace private endpoints. Everything else is denied.

```mermaid
flowchart LR
    A[Client request] --> B{Source via workspace<br/>private endpoint?}
    B -- yes --> OK[Allowed]
    B -- no --> C{Public IP in<br/>allow list?}
    C -- yes --> OK
    C -- no --> D[Denied]
```

Supported item types per the official overview: Lakehouse, SQL analytics endpoint and shortcuts, direct OneLake endpoint connections, Notebooks, Spark Job Definitions, Environments, ML experiments and models, Pipelines, Copy jobs, Mounted Data Factories, Warehouses, Dataflows Gen2 (CI/CD), Variable Libraries, Mirrored databases, Eventstreams and Eventhouses.

**Not supported:** Databricks Unity Catalog mirrored items, OneLake security, and Power BI and Copilot experiences.

### Interaction with tenant and workspace network settings

Portal access to the IP firewall settings depends on whether the workspace allows public access. If the tenant requires Private Link, open the workspace settings from a network that uses the tenant private link. **API access to the rules always remains available** from the network path allowed by your tenant settings, which is the recovery route if a misconfigured rule locks you out. The official overview has a nine-scenario table; read it before combining IP rules with tenant or workspace private links.

---

## ⚙️ Configuration steps

### Portal

1. Open the workspace and select **Workspace settings** > **Inbound networking**.
2. Under **Workspace connection settings**, select **Allow connections from selected networks and workspace level private links**.
3. Under **Allow public addresses to access this workspace**, select **Edit**, then **Add address**.
4. Enter a **Rule name**, choose **Single IP**, **IP range** or **CIDR**, and enter the address. Repeat for each rule.
5. Select **Apply**.

### REST API (from the official setup article)

```text
GET  https://api.fabric.microsoft.com/v1/workspaces/<workspace-id>/networking/communicationpolicy/inbound/firewall
PUT  https://api.fabric.microsoft.com/v1/workspaces/<workspace-id>/networking/communicationpolicy/inbound/firewall
PUT  https://api.fabric.microsoft.com/v1/workspaces/{workspaceID}/networking/communicationPolicy
```

Request body for the firewall `PUT`:

```json
{
  "rules": [
    { "displayName": "corpip", "value": "xxx.xxx.xxx.xx" }
  ]
}
```

Request body to set the default public-access action (the third call):

```json
{
  "inbound": {
    "publicAccessRules": { "defaultAction": "Deny" }
  }
}
```

### Rollback

Capture the current rules with the `GET` call before changing anything. To roll back, `PUT` the saved rule set, or in the portal set the connection setting back to allow all networks. If the workspace is inaccessible because of a wrong rule, call the API from an allowed network path to update the rules. Disabling the tenant setting is a tenant-wide change and should not be used as a per-workspace rollback.

---

## ⚠️ Limitations

| Limitation | Detail |
|---|---|
| Address types | Public internet addresses only. RFC 1918 ranges (10.x, 172.16-172.31.x, 192.168.x) are not supported. |
| Rule count | Up to 256 IP firewall rules per workspace. |
| Naming | No duplicate rule names; no spaces in IP addresses. |
| Private-endpoint VMs | Public IPs of VMs on virtual networks with private endpoints (tenant or workspace level) cannot be added as rules. |
| ExpressRoute | Use the NAT IP addresses for Microsoft peering. |
| Direction | Inbound only. |
| Unsupported items | Databricks Unity Catalog mirrored items, OneLake security, Power BI and Copilot experiences. |
| Capacity types | All Fabric capacity types, including trial, support the feature. |

---

## 💰 Cost considerations

The official articles state no separate charge for workspace IP firewall rules. Network design cost (private endpoints, gateways) is outside this feature; see [Network Isolation, OAP and Keys](network-isolation-oap-and-keys.md).

---

## 🎰 Casino implementation

!!! info "Illustrative design"
    Workspace names, property codes, rule names and address ranges below are an example design. The address ranges are reserved documentation ranges (TEST-NET), not real networks. The portal steps, the three REST calls and the limits come from the official setup and overview articles. This is a perimeter control, not a compliance attestation.

### Scenario: restrict casino workspaces to known egress points

A multi-property operator keeps one production workspace per environment tier, for example `ws-casino-gold-prod` (Gold tables, semantic models, notebooks) and `ws-casino-compliance-prod` (CTR, SAR and W-2G preparation). The goal is that Spark notebooks, pipelines, SQL endpoints and OneLake endpoint connections in those workspaces accept connections only from known public egress addresses: each property's site egress, the corporate and VPN egress, and one break-glass administration network.

| Rule name (illustrative) | Type | Example value | Purpose |
|---|---|---|---|
| `corp-hq-egress` | CIDR | `203.0.113.0/28` | Corporate headquarters and VPN egress |
| `prop001-site-egress` | CIDR | `198.51.100.0/29` | Property 001 back office |
| `prop002-site-egress` | CIDR | `198.51.100.8/29` | Property 002 back office |
| `breakglass-admin` | Single IP | `192.0.2.10` | Break-glass admin workstation, change-controlled |

Design rules that follow from the documented limits:

- Rules must be **public** IPv4 addresses. RFC 1918 ranges are not supported, so private site addressing is never listed; use the site's public NAT address.
- Public IPs of VMs on virtual networks with private endpoints cannot be added. Those clients reach the workspace through a workspace private endpoint instead.
- Rule names must be unique and addresses cannot contain spaces.
- ExpressRoute with Microsoft peering: list the NAT IP addresses, not the on-premises addresses.
- A workspace holds up to 256 rules. A handful per property is fine; hundreds of vendor addresses are a sign to use a private endpoint or a resource instance rule instead.

### Portal steps

1. Confirm the tenant setting **Configure workspace IP firewall rules** is on (it is by default; changes take up to 15 minutes) and that you are workspace admin on a workspace assigned to a Fabric or trial capacity.
2. Workspace settings > **Inbound networking** > under **Workspace connection settings** select **Allow connections from selected networks and workspace level private links**.
3. Under **Allow public addresses to access this workspace** select **Edit** > **Add address**, then give each rule a name, a type (**Single IP**, **IP range** or **CIDR**) and an address. Select **Apply**.
4. From a listed network, open the workspace and run a notebook cell and a SQL endpoint query. From an unlisted network, confirm that the same workspace is refused.
5. Record the rule set (below) in change control.

### Keep the rules in a reviewed file and validate before applying (illustrative design)

The rule set is small enough to live as JSON in the repository next to the infrastructure code, with a pull request as the approval step. This script is an example built on the documented `GET` and `PUT` calls: it checks the documented constraints locally, snapshots the live rules, and only then sends the change. The rules file holds the same `rules` array the API takes.

```python
"""Validate and apply workspace IP firewall rules from a reviewed JSON file."""
import ipaddress
import json
import sys

import requests
from azure.identity import DefaultAzureCredential

RFC1918 = [ipaddress.ip_network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]
workspace_id, rules_file = sys.argv[1], sys.argv[2]
apply_changes = "--apply" in sys.argv

with open(rules_file, encoding="utf-8") as fh:
    rules = json.load(fh)["rules"]

# Local checks that mirror the documented limits
assert len(rules) <= 256, "workspace IP firewall allows up to 256 rules"
names = [r["displayName"] for r in rules]
assert len(names) == len(set(names)), "duplicate rule names are not allowed"
for r in rules:
    net = ipaddress.ip_network(r["value"].replace(" ", ""), strict=False)
    assert net.version == 4, f"{r['displayName']}: expected IPv4"
    assert not any(net.overlaps(p) for p in RFC1918), f"{r['displayName']}: RFC 1918 ranges are not supported"
    assert " " not in r["value"], f"{r['displayName']}: no spaces in addresses"

url = f"https://api.fabric.microsoft.com/v1/workspaces/{workspace_id}/networking/communicationpolicy/inbound/firewall"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
headers = {"Authorization": f"Bearer {token}"}

before = requests.get(url, headers=headers, timeout=60)
before.raise_for_status()
with open(f"firewall-before-{workspace_id}.json", "w", encoding="utf-8") as fh:
    fh.write(before.text)                      # rollback snapshot
print("rules before:", before.text[:300])

if apply_changes:
    resp = requests.put(url, headers=headers, json={"rules": rules}, timeout=60)
    print(resp.status_code, resp.text[:300])
    resp.raise_for_status()
else:
    print("validation passed; re-run with --apply to send the PUT")
```

The setup article shows the request body as `{ "rules": [ { "displayName": "...", "value": "..." } ] }` with a single-address placeholder. It does not show how range or CIDR values are written. Create one range or CIDR rule in the portal, read it back with the `GET` call, and match that representation in your file before the first `--apply`. Treat the `PUT` as replacing the rule set, and confirm that behavior against the `GET` result.

### Order of operations to avoid locking yourself out

1. `GET` and save the current rules.
2. Add the rules for the networks you are on, plus the break-glass rule, **before** switching the connection setting to selected networks.
3. Apply, then test from an allowed and a blocked network.
4. If a wrong rule locks the portal out, call the API from a network path your tenant settings still allow; the API remains reachable for exactly this recovery.

### Interaction with the other casino controls

| Control | Interaction |
|---|---|
| OneLake security roles | OneLake security is **not supported** with workspace IP firewall rules. Data-plane roles in [OneLake Security](onelake-security.md#casino-implementation) and the network perimeter here must be designed separately and tested together. |
| Power BI and Copilot | These experiences are listed as unsupported, so a report or semantic model consumer is not governed by the firewall rules. Treat floor dashboards that use them as outside this perimeter. |
| Mirrored Databricks catalog items | Unity Catalog mirrored items are unsupported. |

### Change evidence

Reads and writes of the rules are recorded in the Fabric audit log as `GetFolderFirewallRules` and `SetFolderFirewallRules`; enabling or disabling inbound protection appears as `EnableWorkspaceInboundAccessProtection` and `DisableWorkspaceInboundAccessProtection` (see the [Fabric operation list](https://learn.microsoft.com/fabric/admin/operation-list)). Pair the saved `GET` snapshot with those events for each change ticket.

---

## 🏛️ Federal implementation

!!! info "Illustrative design"
    Agency workspaces, rule names and address ranges are synthetic (documentation ranges). This design applies documented workspace IP firewall rules to agency isolation; it does not satisfy NIST 800-53 or FedRAMP controls by itself, and commercial documentation does not establish workspace IP firewall availability in GCC or GCC High. Verify the environment in [Fabric for US Government](fabric-us-government.md) before relying on any of it.

### Scenario: agency workspaces that accept connections only from agency networks

| Workspace (illustrative) | Allowed sources | Notes |
|---|---|---|
| `ws-usda-prod` | USDA program office egress, platform team egress | Crop and program pipelines |
| `ws-sba-prod` | SBA program office egress, platform team egress | Loan portfolio pipelines |
| `ws-noaa-prod` | NOAA program office egress, platform team egress | Climate data pipelines |
| `ws-epa-prod` | EPA program office egress, platform team egress | Facility pipelines |
| `ws-doi-prod` | DOI program office egress, platform team egress | Resource pipelines |
| `ws-oversight-prod` | Oversight office egress, platform team egress | Cross-agency reporting |

The firewall is configured **per workspace**, so each agency gets its own rule file with its own change approver. The shared platform-team egress rule appears in every file; the agency rule appears only in that agency's file. No agency's address is ever listed in another agency's workspace.

### Per-agency rule files

```json
{
  "rules": [
    { "displayName": "epa-program-office-egress", "value": "198.51.100.64/28" },
    { "displayName": "platform-team-egress",      "value": "203.0.113.16/29" },
    { "displayName": "breakglass-admin",          "value": "192.0.2.20" }
  ]
}
```

Apply each file with the script in the [casino section](#casino-implementation) against the matching workspace ID. The rule-count limit (256 per workspace) is per workspace, so five agencies do not share one budget.

### Reaching a restricted workspace without a public IP rule

Clients on virtual networks with workspace private endpoints are allowed through the private endpoint path, not through IP rules, and cannot be added as IP rules. For agency compute that runs inside a virtual network, plan a workspace private endpoint (see [Network Isolation, OAP and Keys](network-isolation-oap-and-keys.md)). For Azure services with dynamic outbound IPs, the documented alternative is a resource instance rule (inbound trusted resources, public preview) rather than a list of addresses.

Because the overview contains a scenario table for combinations of tenant-level and workspace-level private links with IP rules, read it before combining controls, and test each combination from an allowed and a blocked client.

### Control mapping: what this does and does not cover (illustrative design)

| Concern | What the firewall rules provide | What they do not provide |
|---|---|---|
| Source restriction to approved networks | Documented inbound allow list per workspace | Nothing about identity, role or row access; Entra authentication and workspace roles still apply |
| Separation between agencies | Each workspace has its own allow list | Data-plane isolation; use [OneLake Security](onelake-security.md#federal-implementation) roles |
| Outbound exfiltration | Not covered; inbound only | Use outbound access protection |
| Power BI and Copilot access | Not covered; unsupported | Govern through Power BI tenant settings and sensitivity labels |
| Evidence of change | Audit events `GetFolderFirewallRules` and `SetFolderFirewallRules` | A complete access log; use OneLake diagnostics and the audit log |

### Continuous verification (illustrative design)

- On a schedule, call the `GET` rules endpoint for each agency workspace and compare with the approved rule file in the repository. A difference is a drift finding.
- Alert on `SetFolderFirewallRules` events in the Fabric audit log that are not tied to an approved change; see [Fabric Unified Admin Monitoring](fabric-unified-admin-monitoring.md#federal-implementation).
- Re-test one allowed and one blocked client after every change and attach the result to the change record.

---

## 📚 References

| Resource | URL |
|---|---|
| Protect workspaces by using IP firewall rules | https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-overview |
| Set up workspace IP firewall rules | https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-set-up |
| Inbound network protection in Fabric | https://learn.microsoft.com/fabric/security/security-inbound-overview |
| Manage admin access to workspace inbound access protection settings | https://learn.microsoft.com/fabric/security/security-workspace-enable-inbound-access-protection |
| Advanced networking tenant settings | https://learn.microsoft.com/fabric/admin/service-admin-portal-advanced-networking |

---

## 🔗 Related Documents

- [Capacity Surge Protection and Billing](capacity-surge-and-billing.md) — surge protection (a capacity feature, formerly mis-described on this page)
- [Network Isolation, OAP and Keys](network-isolation-oap-and-keys.md) — workspace private links, outbound access protection, CMK
- [Tenant Settings Reference](tenant-settings-reference.md) — the Advanced networking settings
- [Network Security](../best-practices/network-security.md) — comprehensive network security patterns
- [Outbound Access Protection](../best-practices/outbound-access-protection.md)
- [VNet Data Gateway](vnet-data-gateway.md)
- [OneLake Security](onelake-security.md)
- [Workspace Monitoring](workspace-monitoring.md)
- [Fabric REST APIs](fabric-rest-apis.md)
- [Customer-Managed Keys](../best-practices/customer-managed-keys.md)
- [Architecture](../architecture.md)
