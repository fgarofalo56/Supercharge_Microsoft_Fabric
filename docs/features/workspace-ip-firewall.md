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
| Workspace IP firewall rules | **Public preview** (the *Configure workspace IP firewall rules (preview)* heading in the advanced-networking article carries the label; the setup article and the tenant settings index carry no stage label, so treat the stage as preview until the sources agree) | [Protect workspaces by using IP firewall rules](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-overview), [Set up workspace IP firewall rules](https://learn.microsoft.com/fabric/security/security-workspace-level-firewall-set-up) | Workspace on a Fabric or trial capacity; public IPv4/CIDR only (no RFC 1918 ranges); up to 256 rules per workspace; inbound only |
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

## 🎰 Example: restrict a casino workspace to corporate egress

1. A workspace admin lists the corporate and VPN **public** egress ranges from the network team.
2. Add them as CIDR rules (portal steps above), keeping a documented break-glass admin network.
3. Verify from an allowed and a non-allowed network that access is granted and denied respectively.
4. Record the rule set in change control so it can be restored through the `PUT` call.

This is a perimeter control, not a compliance attestation: it does not by itself satisfy any NIST 800-53 or FedRAMP requirement.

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
