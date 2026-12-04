---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Administration, Licensing and Permissions
type: feature
---
# 🪪 Administration, Licensing and Permissions

<div align="center" markdown>

**Region Availability, Trial Capacity, Workspace Roles and the Three-Level Permission Model**

![Category](https://img.shields.io/badge/Category-Administration-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Before a Fabric demo or deployment works, three things have to line up: the **region** must support the workload, the workspace must sit on the right **capacity or trial**, and the people involved need the right **workspace role and item permissions**. This page consolidates the official guidance for those basics and links to the deeper pages.

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Fabric region availability (Power BI-only regions, per-region unavailable features) | **GA** | [Fabric region availability](https://learn.microsoft.com/fabric/admin/region-availability) | Some regions are Power BI only (for example Chile Central, Austria East, Belgium Central, France South); some features are unavailable per region (Operations agent, Digital twin builder preview, Observability in Fabric, Fabric App preview); Multi-Geo lets a capacity sit in another region |
| Fabric trial capacity | **GA** | [Try Microsoft Fabric for free](https://learn.microsoft.com/fabric/fundamentals/fabric-trial) | 60 days; F4 or F64 equivalent; up to 1 TB OneLake; no Copilot, Trusted workspace access, Data agent, AI functions or AI services; Private Link disabled; evaluation only; per-tenant trial limit |
| Workspace roles (Admin, Member, Contributor, Viewer; service principals) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Roles in workspaces](https://learn.microsoft.com/fabric/fundamentals/roles-workspaces) | Highest role wins; roles can go to users, groups and service principals |
| Item permissions, sharing and the three-level permission model | **GA** | [Permission model](https://learn.microsoft.com/fabric/security/permission-model) | Share grants Read by default (metadata only) |
| Capacity SKUs and licenses | **GA** | [Licenses and capacity](https://learn.microsoft.com/fabric/enterprise/licenses) | See [Capacity Surge Protection and Billing](capacity-surge-and-billing.md) |

**Verified 2026-12-04.** Region, trial, permission model and licensing rows were verified against fetched articles or search excerpts of them; the workspace roles row relies on the matrix and the permission-model article. Commercial documentation does not establish GCC or FedRAMP availability; see [Fabric for US Government](fabric-us-government.md).

**Hands-on walkthroughs:** [Capacity, surge and cost](../tutorials/capability-refresh/operations/01-capacity-surge-cost/README.md) (region and trial) and [OneLake data security](../tutorials/capability-refresh/operations/03-onelake-data-security/README.md) (roles and permissions). Both are created by later lanes of this refresh; the links resolve once those tutorials land.

---

## 🔐 Prerequisites and permissions

| Task | Minimum |
|---|---|
| Start a trial | Trials enabled for the tenant (tenant setting **Users can try Microsoft Fabric paid features**), a per-user license, and the tenant's trial limit not reached; the person who starts it becomes capacity admin |
| Share a trial | Capacity admin enables contributor permissions, or assigns workspaces to the trial capacity (workspace type **Fabric Trial**) |
| Assign workspace roles | Workspace **Admin** (add admins, members); **Member** can add members and below |
| Share an item | Write or reshare permission on the item |

---

## 🏗️ How it works

### Regions

Fabric workloads are available in most Azure public regions, but each tenant has a **home region** and some regions are Power BI only or lack specific features. To use a workload your home region lacks, create the capacity in a supported region (**Multi-Geo**), then assign workspaces to that capacity. Non-Power BI Fabric workspaces cannot be moved between regions until their items are deleted, and after a move it can take up to 30 minutes before non-Power BI items can be created.

### Trial

A trial is an **F4 or F64**-sized capacity for 60 days. At expiry, workspaces fall back to Pro and non-Power BI items become inactive but remain in OneLake for **14 days**, during which assigning the workspace to a paid F or P capacity reactivates them. Trial eligibility is not guaranteed and depends on tenant settings, the concurrent trial limit and previous trials.

### Roles and permissions

```mermaid
flowchart TD
    A[1. Entra authentication] --> B[2. Fabric access<br/>workspace role or item permission]
    B --> C[3. Data security<br/>SQL / semantic model / OneLake security]
```

| Capability | Admin | Member | Contributor | Viewer |
|---|---|---|---|---|
| Delete the workspace | Yes | No | No | No |
| Add admins | Yes | No | No | No |
| Add members | Yes | Yes | No | No |
| Write data, create items | Yes | Yes | Yes | No |
| Read data | Yes | Yes | Yes | Yes |

- **Workspace roles** apply to every item in that workspace only. **Item permissions** (from sharing) apply to one item; sharing grants **Read** (metadata and reports) by default, which does **not** include SQL or OneLake data. `ReadData` and `ReadAll` gate SQL and OneLake access.
- Removing a user's item permission does not remove their workspace role: to hide an item from someone, remove both.
- **Compute-level** permissions (SQL analytics endpoint, semantic model RLS or OLS) and **OneLake security** add data-level control; see [OneLake Security](onelake-security.md).
- For Direct Lake reports, recipients also need data access (for example `ReadData` on the lakehouse, or a fixed-identity data source credential). Cross-tenant shares require explicit OneLake permissions granted by the data owner.

---

## ⚙️ Configuration steps (portal)

### Start a trial

1. Open the Account manager (profile picture) in Fabric and select **Start trial** (or try a Fabric feature to trigger one).
2. Choose the trial capacity region (default is your home region), accept terms, **Activate**.
3. Create a workspace and set **Workspace settings** > **Workspace type** to **Trial**.

To end a trial early: **OneLake catalog** > **Govern** > **Capacities** > **Trials** tab > cog icon for the capacity.

### Assign workspace roles

Workspace > **Manage access** > **Add people or groups** > choose a role. Prefer security groups. Review roles before sharing sensitive workspaces.

### Rollback

Remove role assignments or item permissions to reverse them (and remember the highest role wins). For a trial, the rollback is reassignment to a paid capacity before day 60 plus 14 days.

---

## ⚠️ Limitations

- Trial capacities lack Copilot, Trusted workspace access, Data agent, AI functions and AI services, Private Link and on-demand billing, and are not for production.
- Power BI Premium Per User does not provision a Fabric capacity.
- Viewers of Power BI content on F SKUs smaller than F64 need Pro, PPU or an individual trial.
- Business-event data is governed by data access roles, not workspace roles.

---

## 💰 Cost considerations

Trials are free for 60 days. After that, F SKUs bill per second with a one-minute minimum; see [Capacity Surge Protection and Billing](capacity-surge-and-billing.md) for on-demand billing and F0.

---

## 📚 References

| Resource | URL |
|---|---|
| Fabric region availability | https://learn.microsoft.com/fabric/admin/region-availability |
| Multi-Geo support | https://learn.microsoft.com/fabric/admin/service-admin-premium-multi-geo |
| Try Fabric for free | https://learn.microsoft.com/fabric/fundamentals/fabric-trial |
| Permission model | https://learn.microsoft.com/fabric/security/permission-model |
| Roles in workspaces | https://learn.microsoft.com/fabric/fundamentals/roles-workspaces |
| Licenses and capacity | https://learn.microsoft.com/fabric/enterprise/licenses |

---

## 🔗 Related Documents

- [Capacity Surge Protection and Billing](capacity-surge-and-billing.md)
- [Tenant Settings Reference](tenant-settings-reference.md)
- [OneLake Security](onelake-security.md)
- [Network Isolation, OAP and Keys](network-isolation-oap-and-keys.md)
- [Fabric for US Government](fabric-us-government.md)
- [Identity & RBAC Patterns](../best-practices/identity-rbac-patterns.md)
