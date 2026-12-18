---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Capacity Surge Protection, Billing and Cost Governance
type: feature
---
# 💸 Capacity Surge Protection, Billing and Cost Governance

<div align="center" markdown>

**Protect Interactive Workloads, Control Spend and Right-Size Fabric Capacities**

![Category](https://img.shields.io/badge/Category-Administration-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

This page covers the capacity-administration features that decide who can consume how much compute and how it is billed: **surge protection** (capacity-level and workspace-level), **on-demand billing and the F0 capacity**, **On-demand Billing for Spark**, the **Chargeback app**, the **SKU estimator**, capacity alerts and capacity management in the OneLake catalog. Surge protection is a **capacity compute cap, not request-rate throttling and not a networking feature**; the earlier description under [Workspace IP Firewall](workspace-ip-firewall.md) was wrong.

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Capacity-level surge protection (background rejection and recovery thresholds) | **GA** | [Manage surge protection](https://learn.microsoft.com/fabric/enterprise/surge-protection) | Fabric F SKUs only (not F0, P or trial); does not stop in-progress jobs; does not block autoscale-billed operations; OneLake activity unaffected |
| Workspace-level surge protection (per-workspace CU cap over a rolling 24 hours) | **GA** (Nov 2026) | same article | F SKUs only; soft limit evaluated every 5 minutes; excludes autoscale compute; not applied to Dataflow Gen1, paginated reports, scorecards, graph model, Activator (new), Dataflow Gen2 editing |
| Workspace states: Available, Mission critical, Blocked; manual block, unblock and forgive | **GA** | same article | Capacity admin; Mission critical does not override capacity throttling |
| Surge notifications (banner; email to workspace or capacity contacts) | **Public preview** (the *Email ... contacts (preview)* options; the banner is not labelled preview) | same article | Per-capacity setting |
| Capacity Metrics app: Workspace Blocked Details page | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Workspace blocked details](https://learn.microsoft.com/fabric/enterprise/metrics-app-workspace-blocked-details) | Last 14 days; drill-through from Health page |
| On-demand billing and F0 capacity | **Public preview** | [On-demand billing in Microsoft Fabric](https://learn.microsoft.com/fabric/enterprise/on-demand-billing) | F0 or hybrid F2+; spend limits are not hard caps; some quotas default to 0 CU hours; unavailable on trial capacities |
| On-demand Billing for Spark (formerly Autoscale Billing for Spark) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Autoscale billing for Spark overview](https://learn.microsoft.com/fabric/data-engineering/autoscale-billing-for-spark-overview) | F SKUs incl. F0, not P or trial; capacity admin; changing max CU cancels running on-demand Spark jobs |
| Capacity Metrics app default report, On-demand Compute for Spark pages | **GA** | [Capacity Metrics app](https://learn.microsoft.com/fabric/enterprise/metrics-app) | On-demand pages are meaningful only when on-demand billing (preview) is on |
| On-demand Compute page | **Public preview** | [Metrics app on-demand compute page](https://learn.microsoft.com/fabric/enterprise/metrics-app-on-demand-compute-page) | Shows 14 days of on-demand workloads and the 24-hour cumulative use against on-demand billing limits |
| Capacity Metrics app preview report | **Public preview** | same article | Shown beside the default report in app v3.0 |
| Chargeback app | **GA** per [capability audit](../validation/fabric-capability-audit.md) (the article carries no stage banner) | [Microsoft Fabric Chargeback app](https://learn.microsoft.com/fabric/enterprise/chargeback-app) | Capacity admin; refreshes daily, not real time |
| Fabric SKU estimator | **Public preview** | [Fabric capacity estimator](https://www.microsoft.com/microsoft-fabric/capacity-estimator) | Public web tool |
| Capacity management in OneLake catalog Govern (pause, resize, reassign, settings) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Manage capacity settings in Govern](https://learn.microsoft.com/fabric/governance/onelake-catalog-manage-settings) | Capacity or Fabric admin |
| Capacity alert templates | **GA** (Sep 2026 per What's New) | [What's new in Microsoft Fabric](https://learn.microsoft.com/fabric/fundamentals/whats-new) | Built on Real-Time hub capacity events |
| Capacity SKUs and licenses | **GA** | [Fabric licenses and capacity](https://learn.microsoft.com/fabric/enterprise/licenses) | F2-F8192; P SKUs only for existing EA customers and being retired |

**Verified 2026-12-04.** Rows marked "per [capability audit](../validation/fabric-capability-audit.md)" were taken from the capability matrix and not re-fetched in this refresh lane; the surge protection, on-demand billing, Metrics app, Chargeback and licensing rows were verified against the fetched articles. Commercial documentation does not establish GCC or FedRAMP availability.

**Hands-on walkthrough:** [Capacity, surge and cost](../tutorials/capability-refresh/operations/01-capacity-surge-cost/README.md) (created by a later lane of this refresh; the link resolves once that tutorial lands).

---

## 🔐 Prerequisites and permissions

| Task | Minimum |
|---|---|
| Configure surge protection, unblock workspaces, enable on-demand billing, set spend limits | **Capacity admin** on the capacity |
| Create an F0 capacity | Permission to create resources in the Azure subscription; quota for on-demand billing and on-demand-billing-enabled capacities |
| Resize or switch F0 and paid SKUs | Azure RBAC actions in [Scale your Fabric capacity](https://learn.microsoft.com/fabric/enterprise/scale-capacity#prerequisites) |
| Install Metrics or Chargeback apps | Capacity admin |

---

## 🏗️ How surge protection works

```mermaid
flowchart TD
    J[New operation] --> W{Workspace Blocked?}
    W -- yes --> R1[Rejected: workspace blocked]
    W -- no --> C{Capacity-level surge active?<br/>24h background % >= rejection threshold}
    C -- yes, background op --> R2[Rejected: RejectedSurgeProtection]
    C -- no --> OK[Runs, smoothed against capacity]
    R2 -. recovers when 24h background % < recovery threshold .-> OK
```

### Capacity level

You set a **background operations rejection threshold** and a **recovery threshold**. The capacity compares its 24-hour background percentage (smoothed committed utilization projected over 24 hours) with the threshold. At or above it, new background operations are rejected; below the recovery threshold they are accepted again. Without surge protection the capacity lets this value reach 100% before rejecting. In-progress jobs keep running, so the threshold is not an upper bound on usage, and interactive requests can still be delayed or rejected.

Capacity states you will see in the Metrics app **System events** table and Real-Time hub: `NotOverloaded`, `SurgeProtectionActive`, `InteractiveDelayAndSurgeProtectionActive`, `InteractiveRejectedAndSurgeProtectionActive`, `AllRejected`.

### Workspace level

A single percentage cap on CU consumption per workspace over a **rolling 24-hour window** (for example, on an F2 with 48 CU-hours per day a 5% limit is 2.4 CU-hours). A workspace that reaches the cap becomes **Blocked** indefinitely or for a set number of hours. States: **Available** (default), **Mission critical** (exempt from surge rules, still subject to capacity throttling), **Blocked** (rejects interactive and background operations). The window does not reset when a block ends, so a workspace can be blocked again immediately.

---

## ⚙️ Configuration steps (portal)

### Enable capacity-level surge protection

1. Review the Metrics app **Compute** page charts (Background rejection, Interactive rejection, Utilization) to choose thresholds. If 80-90% of use is background work, surge protection may not help.
2. Open the Fabric admin portal > **Capacity settings** > select the capacity > expand **Surge protection**.
3. Set **Background Operations** to **On**, set the **Rejection threshold** and **Recovery threshold**, then **Apply**.

### Enable workspace-level surge protection

1. **OneLake catalog** > **Govern** > **Capacities** > select the capacity.
2. Under **Surge protection**, turn **Workspace consumption** on, set the **Rejection Threshold** (a percentage of capacity CU) and the **Block** duration (indefinite or hours).
3. For manual control, open the **Workspaces** table > gear icon in **Actions** > **Workspace availability** > Available, Mission critical or Blocked.

### Notifications

OneLake catalog **Govern** > **Capacities** > capacity settings > **Capacity Notifications** (or admin portal **Capacity settings** > **Throttling notifications**): turn on the banner and optionally the preview email options, enter recipients separated by semicolons, **Apply**.

### Rollback and recovery

- **Disable surge protection:** set the capacity-level **Background Operations** toggle or the **Workspace consumption** toggle to **Off**, then **Apply**.
- **Unblock a workspace:** admin portal > **Capacity settings** > capacity > **Workspaces** table > **Unblock**, review consumption and confirm. Unblocking can also forgive recorded consumption so the workspace is less likely to be blocked again. Changing or deleting the rule does **not** unblock a blocked workspace; change the limit first, then unblock. Marking a workspace Mission critical also unblocks it.
- Unblocking does not cancel or restart in-flight operations.

### On-demand billing and F0 (preview)

1. Enable a category on an existing F2+ capacity: Fabric admin portal > **Capacity settings** > capacity > **Details** tab > expand **On-demand billing** > turn the category **On**. Turn it **Off** to roll back; smoothed consumption bills to the capacity per the transition table in the official article.
2. Create an F0 capacity: Azure portal > **Microsoft Fabric** > **Create** > SKU **F0**. Set category spend limits in the Fabric admin portal afterwards. F0 cannot turn on-demand billing off; **upgrade to a paid SKU** with **Scale** > **Change size** instead (check capacity quota first, because on-demand quota does not cover paid SKUs).
3. Spend limits: per category, 24-hour rolling window, evaluated every five minutes, **not a hard cap** (in-progress jobs finish and are charged). Default is the full category quota.

### On-demand Billing for Spark

OneLake catalog > **Govern** > **Capacities** > capacity > **Capacity settings** > **On-demand Billing for Fabric Spark** > turn on, set **Maximum Capacity Units (CU)**, **Apply**. On F0 this must be enabled explicitly before Spark runs. Spark does not use a category spend limit. Enabling, disabling or reducing the maximum cancels running on-demand Spark jobs, so change it outside job windows.

---

## ⚠️ Limitations

| Area | Limitation |
|---|---|
| Surge protection | F SKUs only; not F0; capacity-level protection rejects some UI-initiated actions billed as background; workspace limits are soft |
| Metrics app | Does not reflect surge thresholds on throttling visuals; no alerts; 14-day compute window |
| On-demand billing | Preview; not on trial; enabled per capacity not per workspace; paused capacity pauses its categories; VNet data gateway limits not enforced; storage billed separately |
| Chargeback | Daily refresh; service principal operations appear as "Power BI Service"; users show as "Masked user" when the Show user data setting is off |
| Capacity overage | A separate feature with its own article ([Enable capacity overage](https://learn.microsoft.com/fabric/enterprise/enable-capacity-overage)) appeared in official search results during verification; it is not in the capability matrix and is not covered here |

---

## 💰 Cost considerations

Pay-as-you-go F SKUs bill per second with a one-minute minimum; reservations lower the rate for steady use. On-demand billing is billed through separate Azure meters at a multiplier of the pay-as-you-go price per CU-hour, and consumption is not smoothed. A spend limit of 0 rejects new work for that category but does not stop in-progress or non-enforced operations. Trial capacities have no autoscale or on-demand billing. Use the [Fabric SKU estimator](https://www.microsoft.com/microsoft-fabric/capacity-estimator) (preview) with real Metrics app data to right-size, and the Chargeback app to allocate cost by workspace, item and domain.

---

## 📚 References

| Resource | URL |
|---|---|
| Manage surge protection | https://learn.microsoft.com/fabric/enterprise/surge-protection |
| On-demand billing | https://learn.microsoft.com/fabric/enterprise/on-demand-billing |
| Set up on-demand billing | https://learn.microsoft.com/fabric/enterprise/on-demand-billing-setup |
| On-demand billing for Spark | https://learn.microsoft.com/fabric/data-engineering/configure-autoscale-billing |
| Capacity Metrics app | https://learn.microsoft.com/fabric/enterprise/metrics-app |
| Chargeback app | https://learn.microsoft.com/fabric/enterprise/chargeback-app |
| Licenses and capacity | https://learn.microsoft.com/fabric/enterprise/licenses |

---

## 🔗 Related Documents

- [Fabric Unified Admin Monitoring](fabric-unified-admin-monitoring.md) -- Metrics app and Monitor hub
- [Administration, Licensing and Permissions](administration-licensing-and-permissions.md) -- trial, regions, workspace roles
- [Workspace IP Firewall](workspace-ip-firewall.md) -- networking, not capacity
- [Tenant Settings Reference](tenant-settings-reference.md)
- [Workspace Monitoring](workspace-monitoring.md)
- [Capacity Planning and Cost Optimization](../best-practices/capacity-planning-cost-optimization.md) -- best-practice guidance (owned by another lane)
- [FinOps Cost Governance](../best-practices/finops-cost-governance.md)
