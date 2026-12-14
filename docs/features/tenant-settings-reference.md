---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Tenant Settings Reference
type: feature
---
# ⚙️ Tenant Settings Reference - Areas That Gate the Features in This Repo

<div align="center" markdown>

**Where to Find, How to Scope and What to Check Before You Demo a Feature**

![Category](https://img.shields.io/badge/Category-Administration-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Fabric tenant settings control which features are available and to whom. This page groups the settings that matter for this repo's feature pages by **area**. It deliberately does not list every switch: use the official [tenant settings index](https://learn.microsoft.com/fabric/admin/tenant-settings-index) for the full list, and note that individual settings carry their own preview labels that can differ from the feature's own stage.

Tenant settings can establish governance, but they are **not a security boundary**: for example, turning off Export data does not remove a user's permission to query a semantic model they can read.

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Tenant settings framework (Govern > Configurations > Tenant settings) | **GA** | [About tenant settings](https://learn.microsoft.com/fabric/admin/about-tenant-settings) | Fabric admin role; changes take up to 15 minutes; many settings scope to security groups; the path is shown as **OneLake catalog > Govern > Configurations** (Admin portal path during regional rollout) |
| Microsoft Fabric feature enablement (preview gates, Copilot and Azure OpenAI, additional workloads, Azure AI) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Tenant settings index](https://learn.microsoft.com/fabric/admin/tenant-settings-index) | Contains opt-in gates for preview features; individual settings can be labelled preview |
| Information protection, export and sharing, discovery | **GA** per [capability audit](../validation/fabric-capability-audit.md) | same index | Sensitivity labels, external data sharing, guest access; protection policies require the label setting |
| Advanced networking and encryption | **GA** per [capability audit](../validation/fabric-capability-audit.md); individual settings can be preview (for example *Configure workspace IP firewall rules (preview)*) | [Advanced networking settings](https://learn.microsoft.com/fabric/admin/service-admin-portal-advanced-networking) | Tenant Private Link, Block Public Internet Access, workspace inbound and outbound network rules, IP firewall rules |
| Developer settings, admin API settings, Git integration and Fabric identities | **GA** per [capability audit](../validation/fabric-capability-audit.md) | same index | Service principal access to Fabric APIs; Fabric identities cap |
| OneLake, audit and usage, domain management | **GA** per [capability audit](../validation/fabric-capability-audit.md) | same index | External-app OneLake access; OneLake diagnostics identifiers; workspace monitoring opt-in (preview) |

**Verified 2026-12-04.** The framework row was verified against the fetched article; area rows rely on the matrix and the search excerpts of the index and advanced networking articles. Commercial documentation does not establish GCC or FedRAMP availability.

**Hands-on walkthrough:** [Governance, catalog and policies](../tutorials/capability-refresh/operations/02-governance-catalog-policies/README.md) (created by a later lane of this refresh; the link resolves once that tutorial lands).

---

## 🔐 Prerequisites and permissions

You need the **Fabric administrator** role. Open **OneLake catalog** > **Govern** > **Configurations** > **Tenant settings**, or, if Govern is not yet rolling out in your region, **Settings (gear)** > **Admin portal** > **Tenant settings**. Capacity admins and domain admins see only their own entries in Govern.

Each setting can be one of: disabled for the entire organization; enabled for the entire organization; enabled except for groups; enabled for specific security groups; enabled for specific groups except others. **The most restrictive setting for a user applies.**

---

## 🏗️ Settings by area and the feature pages they gate

| Area | Representative settings | Feature page |
|---|---|---|
| **Microsoft Fabric** | Opt-in gates for preview items (mirrored catalog, anomaly detection, Fabric App items, Event schema sets, workspace monitoring), Copilot and Azure OpenAI, **Workspace admins can add and remove additional workloads (preview)**, **Users can create deployment plan (preview) items**, **Policies (preview)** | [Extensibility Toolkit](fabric-extensibility-toolkit.md), [Deployment Pipelines](deployment-pipelines.md), [Fabric Policies](fabric-policies-and-connection-governance.md) |
| **Information protection, export and sharing** | Sensitivity labels, **External data sharing**, **Users can accept external data shares**, guest access and invitations | [External Data Sharing](external-data-sharing.md), [Fabric Policies](fabric-policies-and-connection-governance.md) |
| **Advanced networking** | Tenant-level Private Link, Block Public Internet Access, **Configure workspace-level inbound network rules** (off by default), **Configure workspace-level outbound network rules**, **Configure workspace IP firewall rules and trusted resource instances** (on by default) | [Network Isolation, OAP and Keys](network-isolation-oap-and-keys.md), [Workspace IP Firewall](workspace-ip-firewall.md) |
| **Encryption** | Customer-managed keys for workspaces | [Network Isolation, OAP and Keys](network-isolation-oap-and-keys.md) |
| **Developer and admin API** | Service principals can call Fabric public APIs and create workspaces, connections and pipelines; admin API metadata settings; Git integration admin settings; maximum Fabric identities | [Fabric REST APIs](fabric-rest-apis.md), [Git Integration](git-integration.md) |
| **OneLake** | **Users can access data stored in OneLake with apps external to Fabric** (required for shortcuts with OneLake security) | [OneLake Security](onelake-security.md) |
| **Audit and usage** | **Include end-user identifiers in OneLake diagnostic logs**, **Show user data in the Fabric Capacity Metrics app and reports** | [Workspace Monitoring](workspace-monitoring.md), [Capacity Surge and Billing](capacity-surge-and-billing.md) |
| **Domain management** | Domain workspace-assignment override (preview) | [OneLake Catalog](onelake-catalog.md) |

---

## 📤 Export and sharing settings in detail

**Verified on Microsoft Learn: 2026-12-14** against [Export and sharing settings](https://learn.microsoft.com/fabric/admin/service-admin-portal-export-sharing). These settings sit under **OneLake catalog > Govern > Configurations > Tenant settings**. Nothing here was read from or changed in a Fabric tenant; this is not executed in Fabric.

| Setting | What Learn says it does | Why it matters for exposure |
|---|---|---|
| **Publish to web** | People can publish reports publicly; "Publicly published reports don't require authentication to view them." Only admins can allow creation of new embed codes. Scope: entire organization, specific security groups, or disabled; **Choose how embed codes work** has an **Allow only existing embed codes** option. | The setting with the highest exposure risk. See [Public sharing exposure controls](public-sharing-exposure-controls.md). Access to a Publish to web report is not logged for auditing. |
| **Export to Excel** | Users can export data from a visualization to Excel; Fabric applies a sensitivity label to the exported file and protects it by the label's encryption settings. | A label travels with the file only in supported export paths. |
| **Export to .csv** | Users can export data from a tile, visualization or paginated report to .csv. | Learn's information-protection page states that label-based access control does not cover .csv or .txt exports. |
| **Download reports** | Users can download .pbix files and paginated reports. | A downloaded model leaves service-side controls. |
| **Users can work with semantic models in Excel using a live connection** | Allows export to Excel with a live connection to the XMLA endpoint, and Analyze in Excel. | A route to the whole model for users with Build permission. See [Internal paths](../best-practices/security/preventing-public-data-exposure.md#internal-paths). |
| **Allow shareable links to grant access to everyone in your organization** | Turn off to stop creation of "People in your organization" links; users can still share with specific people or people with existing access. | Limits broad internal sharing. |
| **Guest users can access Microsoft Fabric** and **Users can invite guest users to collaborate through item sharing and permissions** | Control B2B guest access to Fabric and invitations through Fabric sharing. | External access path that is authenticated, unlike Publish to web. |
| **Users can send email subscriptions to external users** | Turn off to stop subscribing external users to email subscriptions. | Content leaves the tenant by email. |
| **External data sharing** and **Users can accept external data shares** | Read-only links to OneLake data for collaborators in other tenants; see [External data sharing](external-data-sharing.md). | Separate from Publish to web; has its own security considerations. |
| **Certification** and **Endorse master data** | Who can certify items and endorse master data. | Endorsement signals trust; it does not decide public-suitability. |

Related Learn pages: [Manage embed codes](https://learn.microsoft.com/fabric/admin/service-admin-portal-embed-codes), [Secure embed](https://learn.microsoft.com/power-bi/collaborate-share/service-embed-secure).

---

## ⚙️ Configuration steps

1. Open the tenant settings page as above and use **Filter by keyword** for the setting name.
2. Expand the setting, choose enabled or disabled, and optionally specify security groups (and exclusions). Select **Apply**.
3. Wait up to **15 minutes** (the advanced networking article notes 10 to 20 minutes for Block Public Internet Access) before testing as a non-admin user.
4. Record the previous state so you can restore it.

### Rollback

Tenant setting changes are reversible: re-open the setting, restore the recorded state and **Apply**. Be careful with settings whose disabling has side effects: turning off **Configure workspace-level outbound network rules** also turns off outbound access protection in every workspace in the tenant, and turning off the inbound rule setting reverts all workspaces to their previous inbound configuration.

---

## ⚠️ Limitations

- Settings gate features; they do not change who can read data they already have access to.
- A feature's stage and its setting's label can differ. Always read both.
- Region and capacity restrictions (for example Fabric policies in three regions, GCC High differences) are stated in the feature pages, not in the setting.

---

## 💰 Cost considerations

Tenant settings are free to change. Enabling a setting can let users start consuming capacity (Copilot, on-demand billing categories, workspace monitoring), so review the related cost guidance in [Capacity Surge Protection and Billing](capacity-surge-and-billing.md).

---

## 📚 References

| Resource | URL |
|---|---|
| About tenant settings | https://learn.microsoft.com/fabric/admin/about-tenant-settings |
| Tenant settings index | https://learn.microsoft.com/fabric/admin/tenant-settings-index |
| Advanced networking settings | https://learn.microsoft.com/fabric/admin/service-admin-portal-advanced-networking |
| Workspace inbound access protection admin settings | https://learn.microsoft.com/fabric/security/security-workspace-enable-inbound-access-protection |

---

## 🔗 Related Documents

- [Administration, Licensing and Permissions](administration-licensing-and-permissions.md)
- [Fabric Policies and Connection Governance](fabric-policies-and-connection-governance.md)
- [Public Sharing Exposure Controls](public-sharing-exposure-controls.md)
- [Sensitivity Labels, DLP and Protection Policies](sensitivity-labels-information-protection.md)
- [Network Isolation, OAP and Keys](network-isolation-oap-and-keys.md)
- [OneLake Catalog](onelake-catalog.md) -- Govern > Configurations
- [Identity & RBAC Patterns](../best-practices/identity-rbac-patterns.md)
