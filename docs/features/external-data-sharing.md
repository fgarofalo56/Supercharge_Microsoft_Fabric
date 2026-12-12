---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — External Data Sharing
type: feature
---
# 🤝 External Data Sharing - Cross-Tenant In-Place OneLake Sharing

<div align="center" markdown>

**Share OneLake Tables and Files with Another Fabric Tenant Without Copying Data**

![Category](https://img.shields.io/badge/Category-Governance-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

External data sharing lets a user in one Fabric tenant share tables or files from OneLake with a user in **another** Fabric tenant. Nothing is copied: accepting the share creates a **read-only OneLake shortcut** in a lakehouse in the consumer tenant that points back to the provider data, so changes in the source appear immediately. It is unrelated to sharing Power BI semantic models with Entra B2B guest users, and external share links do not work for users in the tenant that created the share (use OneLake shortcuts within a tenant).

### Availability (verified 2026-12-04)

!!! warning "Availability unconfirmed — official sources conflict (as of 2026-12-04)"
    The [External data sharing overview](https://learn.microsoft.com/fabric/governance/external-data-sharing-overview) and [Enable external data sharing](https://learn.microsoft.com/fabric/governance/external-data-sharing-enable) articles carry **no stage banner**. However, the tenant settings index describes the *Users can accept external data shares* setting with the wording "the security limitations of this preview feature", and the related Fabric policy article ([Fabric policies](fabric-policies-and-connection-governance.md)) is itself in preview. Until a dated GA entry or a corrected setting description exists, treat this feature as **unavailable for production commitments** and do not present it as generally available.

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| External data sharing (cross-tenant in-place OneLake share) | **Availability unconfirmed — official sources conflict (as of 2026-12-04)** | [Overview](https://learn.microsoft.com/fabric/governance/external-data-sharing-overview) | Both tenants must enable tenant settings; read-only; consumer picks a lakehouse; provider governance (labels, DLP) is not enforced in the consumer tenant; shortcuts inside shared folders do not resolve |
| Fabric policy: Allow external data sharing (tenant scope) | **Public preview** | [Fabric policies](https://learn.microsoft.com/fabric/governance/fabric-policies-external-data-sharing) | Default is Block all; see [Fabric Policies and Connection Governance](fabric-policies-and-connection-governance.md) |

**Verified 2026-12-04.** The stage conflict is recorded in the capability audit; no demo should depend on this feature being GA. Commercial documentation does not establish GCC or FedRAMP availability.

**Hands-on walkthrough:** none (the capability matrix lists no walkthrough for this row while the stage is unconfirmed).

---

## 🔐 Prerequisites and permissions

| Who | Requirement |
|---|---|
| Provider Fabric admin | Enable the **External data sharing** tenant setting (export and sharing settings) and choose who may create shares |
| Consumer Fabric admin | Enable **Users can accept external data shares** in the consuming tenant |
| Share creator | Standard Fabric **Read** and **Reshare** permission on the item; a supported item with at least one folder or table |
| Share recipient | An external-tenant user who receives the link and chooses a **lakehouse** in their tenant |

Supported sources (provider): tables or files in lakehouses and warehouses, and KQL, SQL and mirrored databases. Consumer shortcuts can only be created in lakehouses; Power BI, Spark, ML experiments and the SQL analytics endpoint can then read the shortcut.

---

## 🏗️ How it works

```mermaid
sequenceDiagram
    participant P as Provider user
    participant A as Provider tenant (OneLake)
    participant C as Consumer user
    participant B as Consumer lakehouse
    P->>A: External data share on item (tables or folders)
    P->>C: Invitation link (valid 90 days)
    C->>B: Accept share, choose lakehouse
    B-->>A: Read-only shortcut to live provider data
```

Cross-tenant access uses a dedicated Fabric-to-Fabric mechanism and does not need Entra B2B guest access.

---

## ⚙️ Configuration steps (portal)

1. Provider admin: tenant settings > **External data sharing** > enable and scope to security groups. Consumer admin: **Users can accept external data shares** > enable.
2. Provider user: find the item in a workspace or the OneLake catalog > context menu > **External data share**.
3. In **New external data share**, select the folders or tables and choose **Save and continue**.
4. Enter the recipient email and **Send** (or **Copy link**). The recipient has **90 days** to accept.
5. Consumer user opens the link, accepts, and selects a lakehouse for the shortcut.

The REST API also supports a **service principal** recipient (`type: ServicePrincipal`, identified by Entra object ID and tenant ID) and service-principal acceptance, but **only through the API**. For guidance on which identity to use, see [External Data Sharing: Identity, Acceptance, and Operational Continuity](../best-practices/external-data-sharing-identity-acceptance.md).

### Revoke and rollback

Anyone with Read and Reshare permission on the item can revoke a share at any time from **Manage permissions** > **External data shares**. Revocation immediately breaks the consumer shortcut, which can disrupt consumer workloads, so notify the consumer first. To stop all sharing, disable the provider tenant setting or leave the Fabric policy at its default **Block all**.

---

## ⚠️ Limitations and security considerations

- The share grants read-only access to **any user in the recipient's home tenant** whose tenant admin allows it; the provider cannot control who in the consumer tenant sees the data, and the consumer can grant access further, even to guests.
- Provider labels, DLP, label inheritance and export encryption are **not** enforced in the consumer tenant. Provider policies that restrict access to the source still apply at the source.
- Data can cross geographic boundaries when accessed in the consumer tenant.
- Shortcuts contained in a shared folder do not resolve in the consumer tenant.

---

## 💰 Cost considerations

The overview lists no separate charge for the share. Consumer-side compute for queries over the shortcut runs on the consumer's capacity.

---

## 📚 References

| Resource | URL |
|---|---|
| External data sharing overview | https://learn.microsoft.com/fabric/governance/external-data-sharing-overview |
| Enable external data sharing | https://learn.microsoft.com/fabric/governance/external-data-sharing-enable |
| Create an external data share | https://learn.microsoft.com/fabric/governance/external-data-sharing-create |
| Fabric policy: Allow external data sharing | https://learn.microsoft.com/fabric/governance/fabric-policies-external-data-sharing |

---

## 🔗 Related Documents

- [Fabric Policies and Connection Governance](fabric-policies-and-connection-governance.md) -- the Allow external data sharing policy
- [Tenant Settings Reference](tenant-settings-reference.md) -- Information protection and sharing settings
- [OneLake Catalog](onelake-catalog.md) -- cross-tenant sharing discovery in Govern
- [OneLake Security](onelake-security.md)
- [OneLake Shortcuts](onelake-shortcuts-s3-gcs-dataverse.md)
- [Data Sharing and Federation](../best-practices/data-sharing-federation.md)
- [External Data Sharing: Identity, Acceptance, and Operational Continuity](../best-practices/external-data-sharing-identity-acceptance.md)
