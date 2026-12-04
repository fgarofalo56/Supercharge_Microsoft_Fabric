---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Fabric Policies, Protection Policies and Connection Governance
type: feature
---
# 📜 Fabric Policies, Protection Policies and Connection Governance

<div align="center" markdown>

**Condition-Based Governance Rules, Label-Based Access Control and Cloud Connection Allowlists**

![Category](https://img.shields.io/badge/Category-Governance-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Fabric offers three related admin controls that are easy to confuse:

- **Microsoft Fabric policies**: allow-list rules stored as policy items, evaluated when users attempt governed actions (external data sharing, item creation, workspace settings editing).
- **Purview protection policies**: sensitivity-label-based access control for Fabric items, authored in the Microsoft Purview portal.
- **Data connection policies**: tenant-wide authentication-method and Entra-tenant allowlists for cloud connections, plus the cloud connection admin APIs.

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Fabric policies core (policy sets, scopes, activation, audit) | **Public preview** | [What are Microsoft Fabric policies (preview)?](https://learn.microsoft.com/fabric/governance/fabric-policies-overview) | **Policies (preview)** tenant setting; not supported in capacity regions West Europe, North Europe and West US; one active policy per scope; changes take up to 15 minutes; Git stores but cannot activate; no CU cost |
| Policy: Allow external data sharing (tenant scope) | **Public preview** | [Policy article](https://learn.microsoft.com/fabric/governance/fabric-policies-external-data-sharing) | Tenant admin activates; default **Block all** |
| Policy: Allow item creation (capacity scope) | **Public preview** | [Policy article](https://learn.microsoft.com/fabric/governance/fabric-policies-item-creation) | Capacity admin activates; default allow all item types |
| Policy: Allow workspace settings editing (tenant scope) | **Public preview** | [Policy article](https://learn.microsoft.com/fabric/governance/fabric-policies-edit-workspace-settings) | Tenant admin activates |
| Purview protection policies for Fabric | **Public preview** (the Purview portal page is "Protection policies (preview)"; the Fabric overview carries no banner) | [Protection policies in Fabric](https://learn.microsoft.com/fabric/governance/protection-policies-overview) | Needs Microsoft 365 E3/E5 label licensing; max 50 policies and 100 users or groups per policy; no guest users; no Git or deployment pipeline integration; up to 24 hours to take effect |
| Connection authentication allowlist | **Public preview per the feature article; the What's New GA table lists GA in Sep 2026 (sources conflict, see discrepancy below)** | [Data connection policies (preview)](https://learn.microsoft.com/fabric/data-factory/data-connection-policies) | Tenant admin; applies to all cloud connections tenant-wide |
| Connection tenant allowlist | **Public preview per the feature article; What's New lists GA Sep 2026 (conflict)** | same article | Max 100 tenant IDs; GUID entry only |
| Cloud connection admin APIs | **Public preview per the Data source management article; What's New lists GA Sep 2026 (conflict)** | [Data source management](https://learn.microsoft.com/fabric/data-factory/data-source-management) | Fabric admin or service principal with `Tenant.Read.All` or `Tenant.ReadWrite.All` |

!!! warning "Discrepancy with the capability matrix"
    The matrix records the two allowlists and the cloud connection admin APIs as GA (Sep 2026 What's New). The full feature articles still say "preview". This page follows the articles and flags the conflict; treat these three as **not confirmed GA** until the articles are updated.

**Verified 2026-12-04.** Commercial documentation does not establish GCC or FedRAMP availability, and Fabric policies exclude three capacity regions.

**Hands-on walkthrough:** [Governance, catalog and policies](../tutorials/capability-refresh/operations/02-governance-catalog-policies/README.md) (created by a later lane of this refresh; the link resolves once that tutorial lands).

---

## 🔐 Prerequisites and permissions

| Control | Minimum |
|---|---|
| Create a Fabric policy item | Permission to create items in the workspace that stores it (use a secured admin workspace on a Fabric capacity) |
| Activate a tenant-scope policy | **Fabric administrator** |
| Activate a capacity-scope policy | **Capacity administrator** |
| Create a Purview protection policy | At least **Information Protection Admin**; a label scoped to *Files & other data assets* with **Control access** protection |
| Authentication or tenant allowlist | **Fabric tenant administrator** |
| Cloud connection admin APIs | Fabric admin or service principal with the Tenant scopes above |

---

## 🏗️ How Fabric policies work

```mermaid
flowchart TD
    A[User action] --> S{Admin scope<br/>Tenant or Capacity}
    S --> P[Active policy for scope]
    P --> R{Policy has rules?}
    R -- no --> D[Apply policy default]
    R -- yes --> M{Any rule's conditions match?<br/>conditions ANDed}
    M -- yes --> OK[Allow]
    M -- no --> X[Block]
    D --> L[Audit log]
    OK --> L
    X --> L
```

A policy is an allow list: the only effect is **Allow**, and an action is denied when rules exist but none match. Scope (Tenant or Capacity) is fixed at creation. Rule limits: 100 rules per tenant policy, 50 per capacity policy, 50 values per condition. Conditions available: workspaces, security groups, sensitivity labels, recipient email domain (external data sharing), item type (item creation), workspace settings. Unspecified conditions match everything, multiple conditions are ANDed.

**Protection policies** bind one sensitivity label to a list of users and groups who keep their existing access to items carrying that label; everyone else is blocked. The user who last applied the label is not denied. Service principals cannot be added directly, so add them to a security group first or existing integrations break.

**Data connection policies** block a connection at creation (red banner) or turn existing connections **Offline** with status **Policy Evaluation Failure** (for example `DMTS_BlockedByAuthenticationKindPolicies`). Changes can take up to one hour to propagate.

---

## ⚙️ Configuration steps

### Fabric policy

1. A Fabric admin enables the **Policies (preview)** tenant setting (optionally scoped to security groups).
2. In a workspace choose **New item** > **Policy set**, pick the admin scope, and add rules with conditions (see the [get started article](https://learn.microsoft.com/fabric/governance/fabric-policies-get-started)).
3. **Activate** the policy; manage active policies in **OneLake catalog** > **Govern** > **Policies**.
4. Validate with test users who are and are not in the security groups before rollout.

Programmatic management is documented in [Automate Fabric policies with the REST APIs](https://learn.microsoft.com/fabric/governance/fabric-policies-rest-api); this page does not reproduce payloads that were not verified.

### Protection policy

Purview portal > **Information Protection** > **Policies** > **Protection policies (preview)** > **New protection policy** > name > choose the label (one per policy) > data source **Microsoft Fabric** only > access control (users and groups who retain access, optional *retain full control*) > choose on or off > review > **Submit**. Allow up to 24 hours.

### Authentication and tenant allowlists

Admin portal > **Data Policies** > **Data connection policies** > **Authentication allowlist** or **Tenant allowlist** > turn on **Restrict to allowlist** > add methods or tenant ID GUIDs > **Save** > confirm the organization-wide risk prompt.

### Rollback

- **Fabric policy:** delete or edit the active rules, or delete the policy to return to the default. Remember the default for external data sharing is Block all.
- **Protection policy:** edit or delete the policy in the Purview portal (or create it turned off first).
- **Allowlists:** turn **Restrict to allowlist** off to remove enforcement, or add the missing method or tenant ID; blocked connections recover after propagation (up to one hour).

---

## ⚠️ Limitations

- Fabric policies: not supported in West Europe, North Europe and West US capacity regions; one active policy per scope; effect is Allow only.
- Protection policies cover native Fabric items plus Power BI semantic models only; no guest users.
- Allowlists apply to cloud connections only and cannot be validated against tenant names.
- Blocking shareable cloud connections (Manage connections and gateways, tenant administration) does not remove shares that already exist.

---

## 💰 Cost considerations

Fabric policies are included with the Fabric license and do not consume capacity units. Protection policies need Microsoft 365 E3 or E5 label licensing. The official articles list no charge for data connection policies.

---

## 📚 References

| Resource | URL |
|---|---|
| Fabric policies overview | https://learn.microsoft.com/fabric/governance/fabric-policies-overview |
| Protection policies in Fabric | https://learn.microsoft.com/fabric/governance/protection-policies-overview |
| Create and manage protection policies | https://learn.microsoft.com/fabric/governance/protection-policies-create |
| Data connection policies | https://learn.microsoft.com/fabric/data-factory/data-connection-policies |
| Data source management (admin connection APIs) | https://learn.microsoft.com/fabric/data-factory/data-source-management |

---

## 🔗 Related Documents

- [External Data Sharing](external-data-sharing.md) -- governed by the Allow external data sharing policy
- [Tenant Settings Reference](tenant-settings-reference.md) -- Policies and information protection settings
- [OneLake Catalog](onelake-catalog.md) -- Govern > Policies
- [Network Isolation, OAP and Keys](network-isolation-oap-and-keys.md) -- OAP data connection rules
- [Data Governance Deep Dive](../best-practices/data-governance-deep-dive.md)
