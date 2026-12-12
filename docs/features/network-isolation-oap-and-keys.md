---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Network Isolation, Outbound Access Protection and Customer-Managed Keys
type: feature
---
# 🔒 Network Isolation, Outbound Access Protection and Customer-Managed Keys

<div align="center" markdown>

**Workspace Private Links, Inbound and Outbound Controls, and Workspace Encryption Keys**

![Category](https://img.shields.io/badge/Category-Security_Networking-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Fabric network isolation works at three layers: **inbound** (tenant or workspace private links, inbound access protection, IP firewall rules), **outbound** (workspace outbound access protection, OAP, with managed private endpoints or data connection rules) and **encryption at rest** (workspace customer-managed keys, CMK). This page tracks the stage, restrictions and steps for each, plus the official per-item-type feature availability matrix you should check before every networking demo. IP-allow-list configuration lives in [Workspace IP Firewall](workspace-ip-firewall.md).

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Workspace-level private links (inbound) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Workspace-level private links](https://learn.microsoft.com/fabric/security/security-workspace-level-private-links-overview) | F SKUs only (no P or trial); tenant setting **Configure workspace-level inbound network rules**; re-register `Microsoft.Fabric`; up to 30 minutes to apply; one private link service per workspace; extensibility workloads blocked under Private Link; not in GCC High |
| Workspace inbound access protection (deny public access, communication policy API) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Enable inbound access protection](https://learn.microsoft.com/fabric/security/security-workspace-enable-inbound-access-protection) | Tenant setting required (off by default) |
| Cross-tenant workspace private links | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Cross-tenant private links](https://learn.microsoft.com/fabric/security/security-cross-tenant-communication) | `Microsoft.Fabric` provider registered in both tenants |
| Workspace outbound access protection (OAP) overview and Admin API: List Networking Communication Policies | **GA** per [capability audit](../validation/fabric-capability-audit.md) (the overview carries no stage banner) | [Workspace outbound access protection](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview) | Fabric SKUs only (no trial or other capacity types); regions where Data Engineering is supported; admin API needs `Tenant.Read.All` or `Tenant.ReadWrite.All` |
| OAP data connection rules (connectors, gateways, Git access) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Allow list with data connection rules](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-allow-list-connector) | Data Factory, mirrored databases, mirrored catalogs and Snowflake database items (the latter preview); not available in Qatar Central; portal UI cannot configure rules when private links are on (use the REST API) |
| OAP for Eventhouse | **GA** per [capability audit](../validation/fabric-capability-audit.md) (What's New, Sep 2026) | [OAP for Eventhouse](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-eventhouse) | Eventhouse-specific article not re-fetched in this lane |
| Eventhouse workspace Private Link | **GA** per [capability audit](../validation/fabric-capability-audit.md) (What's New, Sep 2026) | [Set up tenant and workspace private links](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/set-up-tenant-workspace-private-links) | Underlying article not re-fetched in this lane |
| OAP for Eventstream and Activator | **Public preview** | [OAP for Eventstream](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-eventstream) | Same-workspace destinations only; cross-workspace and external destinations blocked; Activator has its own article |
| OAP for Data agent and Operations agent | **Public preview** | [OAP for Data agent](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-data-agent) | Operations agent is GA but its OAP support is preview; Power Automate and cross-workspace actions blocked; a data agent cannot publish to Copilot with OAP |
| OAP for mirrored catalogs and Snowflake database items | **Public preview** | [OAP for mirrored catalogs and Snowflake](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-mirrored-catalogs-snowflake-database) | Needs a data connection rule for the catalog connection |
| OAP for Data Science (ML experiments and models) | **Public preview** | [OAP for Data Science](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-data-science) | No extra configuration; notebook code is governed by Data Engineering OAP |
| Managed private endpoints for Eventstream | **Public preview** | [Eventstream private endpoint](https://learn.microsoft.com/fabric/real-time-intelligence/event-streams/set-up-private-endpoint) | Preview |
| Workspace customer-managed key APIs (assign, get, reset encryption) | **GA** per [capability audit](../validation/fabric-capability-audit.md) (What's New, Aug 2026) | [Customer-managed keys for Fabric workspaces](https://learn.microsoft.com/fabric/security/workspace-customer-managed-keys) | Workspace admin; tenant admin uses List Workspaces for status |
| Workspace CMK for Eventhouse and CMK in BYOK-capacity workspaces | **Availability unconfirmed — official sources conflict (as of 2026-12-04)** | same article, "Supported items" | See quotations below |
| Security feature availability matrix (private links, CMK, OAP by item type) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Security feature availability](https://learn.microsoft.com/fabric/security/security-feature-availability) | Per-item GA or preview; check before each demo |

!!! warning "Availability unconfirmed — official sources conflict (as of 2026-12-04)"
    **Eventhouse CMK.** The What's New GA table says "September 2026 | Eventhouse customer-managed keys (Generally Available)". The workspace CMK article (fetched 2026-12-04) still lists "Eventhouse (preview)" under supported items, and the Eventhouse encryption article is titled "Data Encryption in Fabric Eventhouse (Preview)". **BYOK capacities.** The same article says "You can turn on CMK for workspaces hosted in BYOK capacities... (preview)". Neither source is clearly newer. Do not present Eventhouse CMK or CMK on BYOK capacities as generally available, and note that the repo's [Customer-Managed Keys](../best-practices/customer-managed-keys.md) best-practice page (owned by another lane) still says Eventhouse is "platform-managed MMK only".

**Verified 2026-12-04.** Rows marked "per [capability audit](../validation/fabric-capability-audit.md)" were not re-fetched in this lane; the OAP overview, IP firewall and CMK articles were fetched in full. Commercial documentation does not establish GCC or FedRAMP availability (workspace private links are not available in GCC High).

**Hands-on walkthrough:** [Network isolation and keys](../tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md) (created by a later lane of this refresh; the link resolves once that tutorial lands).

---

## 🔐 Prerequisites and permissions

| Task | Minimum |
|---|---|
| Enable inbound or outbound workspace rules for the tenant | **Fabric administrator** (tenant settings under Advanced networking; changes up to 15 minutes) |
| Configure workspace private link, inbound protection, OAP, IP rules | **Workspace admin** on a workspace on an F SKU capacity; Azure permissions to create a private link service and endpoint |
| First use | Re-register the **Microsoft.Fabric** resource provider (and `Microsoft.Network` feature for OAP) on the subscription |
| CMK | Fabric admin enables **Apply customer-managed keys**; Entra admin (for example Cloud Application Administrator) creates the *Fabric Platform CMK* service principal; Key Vault admin grants it **Key Vault Crypto Service Encryption User**; workspace admin enables it |

---

## 🏗️ How it works

```mermaid
flowchart LR
    U[Client] -->|private endpoint| PL[Workspace private link service]
    U -->|allowed public IP| FW[IP firewall rules]
    PL --> W[(Workspace)]
    FW --> W
    W -->|outbound blocked by default| OAP{OAP exceptions}
    OAP -->|Data Engineering, OneLake| MPE[Managed private endpoints]
    OAP -->|Data Factory, mirroring, RTI, IQ| DCR[Data connection rules]
    W --- CMK[Key Vault key<br/>envelope encryption]
```

- **Workspace private link:** the workspace is reached at an FQDN built from its ID (for example `{workspaceId}.z{xy}.w.api.fabric.microsoft.com`, where `xy` is the first two characters of the ID). Choosing **Allow connections from selected networks and workspace level private links** denies public access; it can take up to 30 minutes.
- **OAP:** when on, all outbound connections are blocked. Data Engineering and OneLake use managed private endpoints; Data Factory, mirrored databases and catalogs, Fabric IQ and most Real-Time Intelligence items use data connection rules. OAP is incompatible with OneLake diagnostics across workspaces and with Fabric external data sharing, and a workspace with unsupported items cannot enable it.
- **CMK:** envelope encryption; a Microsoft-managed data key is wrapped by your key. Only versionless RSA keys (2048, 3072 or 4096 bit; not 4096 for SQL database) in Key Vault or Managed HSM with soft delete and purge protection; Fabric checks daily for a new version.

---

## ⚙️ Configuration steps

### Workspace private link (portal)

1. A Fabric admin enables **Configure workspace-level inbound network rules**.
2. Create the private link service in Azure from the official ARM template (deploy a custom template with the tenant ID and workspace ID), then create a private endpoint with resource type `Microsoft.Fabric/privateLinkServicesForFabric`, target subresource `workspace`, and a private DNS zone `privatelink.fabric.microsoft.com`.
3. Verify with `nslookup {workspaceid}.z{xy}.w.api.fabric.microsoft.com` from a VM in the network.
4. Optionally deny public access (Workspace settings > **Inbound networking**).

API alternative for the public-access rule (documented): `PUT https://api.fabric.microsoft.com/v1/workspaces/{workspaceID}/networking/communicationPolicy` with `{"inbound":{"publicAccessRules":{"defaultAction":"Deny"}}}`.

### Outbound access protection

Workspace settings > **Outbound networking** > turn on outbound access protection, then add managed private endpoints or data connection rules. When private links are on, set data connection rules through the REST APIs *Workspaces - Get/Set Outbound Cloud Connection Rules* and *Get/Set Outbound Gateway Rules*. Audit tenant-wide with *Workspaces - List Networking Communication Policies*.

### Workspace CMK

1. Fabric admin: enable **Apply customer-managed keys** (Encryption).
2. Create the *Fabric Platform CMK* enterprise application (app ID `61d6811f-7544-4e75-a1e6-1c59c0383311`) in your tenant.
3. In Key Vault enable soft delete and purge protection and grant the app **Key Vault Crypto Service Encryption User** (or get/wrap/unwrap).
4. Workspace settings > **Encryption** > **Apply customer-managed keys** > enter the versionless key identifier > **Apply**. Check status (Active, Enable in progress, Failed).

### Rollback

- **Private link / public access:** set the connection setting back to allow all networks (up to 30 minutes), or `PUT` the communication policy with `"defaultAction": "Allow"`; keep a break-glass network path before denying public access.
- **OAP:** turn it off in workspace settings; the tenant setting for outbound rules, if turned off, switches OAP off everywhere.
- **CMK:** disable **Apply customer-managed keys**; the workspace stays encrypted with Microsoft-managed keys. You cannot disable while item encryption is in progress. To block access instead, revoke the key in Key Vault; reads and writes fail within about 60 minutes and recover when the key is restored.

---

## ⚠️ Limitations

| Area | Limitation |
|---|---|
| Capacity | F SKUs only for private links, OAP and CMK; trial capacities not supported for CMK, OAP or Private Link |
| Unsupported items | A workspace with unsupported items cannot enable OAP or CMK, and unsupported items cannot be added afterwards |
| CMK coverage | Spark cluster temp data, environment libraries, pipeline and copy job metadata, ML metadata and warehouse backend caches are not protected by CMK; policy set items are not protected |
| CMK mirrored items | Mirrored Dataverse and Mirrored Azure Databricks Catalog unsupported in CMK workspaces |
| Private links | Capacity Metrics app not supported on workspaces with workspace-level private links; admin monitoring workspace and OneLake catalog Govern are unavailable under Private Link |
| Notebooks and warehouse under OAP | Querying warehouse file paths with the `dbo` schema from notebooks is unsupported; use T-SQL |

---

## 💰 Cost considerations

Private link service, private endpoints, DNS, VMs or Bastion used for testing, and Key Vault or Managed HSM are billed by Azure. OAP and CMK have no separate Fabric charge in the official articles. Workspace monitoring and diagnostics consume capacity.

---

## 📚 References

| Resource | URL |
|---|---|
| Workspace-level private links | https://learn.microsoft.com/fabric/security/security-workspace-level-private-links-overview |
| Set up workspace-level private links | https://learn.microsoft.com/fabric/security/security-workspace-level-private-links-set-up |
| Workspace outbound access protection | https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview |
| Data connection rules | https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-allow-list-connector |
| Customer-managed keys for Fabric workspaces | https://learn.microsoft.com/fabric/security/workspace-customer-managed-keys |
| Security feature availability | https://learn.microsoft.com/fabric/security/security-feature-availability |

---

## 🔗 Related Documents

- [Workspace IP Firewall](workspace-ip-firewall.md) -- IP allow lists
- [Tenant Settings Reference](tenant-settings-reference.md) -- Advanced networking and Encryption settings
- [Fabric Policies and Connection Governance](fabric-policies-and-connection-governance.md)
- [Administration, Licensing and Permissions](administration-licensing-and-permissions.md)
- [Workspace Monitoring](workspace-monitoring.md) -- OneLake diagnostics and OAP
- [Network Security](../best-practices/network-security.md)
- [Outbound Access Protection](../best-practices/outbound-access-protection.md)
- [Customer-Managed Keys](../best-practices/customer-managed-keys.md)
- [VNet Data Gateway](vnet-data-gateway.md)
