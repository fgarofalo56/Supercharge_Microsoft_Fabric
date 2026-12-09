---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — OneLake Storage Tiers, Lifecycle Management and Storage Reporting
type: feature
---
# 🗄️ OneLake Storage Tiers, Lifecycle Management and Storage Reporting

<div align="center" markdown>

**Hot, Cool and Cold Tiers, Workspace Lifecycle Policies, the OneLake Storage Report and Access Tools (Verified 2026-12-04)**

![Category](https://img.shields.io/badge/Category-OneLake-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## 🎯 Overview

OneLake supports the same **hot, cool and cold** access tiers as Azure Storage. All data lands in the hot tier by default; you can move data to cheaper-to-store, costlier-to-read tiers by API, by a **lifecycle management** policy or by changing a workspace default tier. A separate **OneLake storage report** shows how much each item stores. This page records the stage, limits and cost behaviour so a tiering decision accounts for capacity-unit consumption as well as storage price.

Documentation only: nothing here was executed against a tenant. No price or CU figure on this page is a repository measurement; figures marked "official example" are Microsoft's illustration, not a guarantee.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability.

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| **OneLake storage tiers** (hot, cool, cold) | **GA** (What's new July 2026; the article carries no stage banner) | Cool minimum 30 days and cold minimum 90 days (early deletion or movement fees); **block blobs only** (OneLake diagnostics append blobs excluded); items whose storage is not fully billable are exempt from tier changes; first use can take up to 24 hours to show cool and cold operations | [OneLake storage tiers](https://learn.microsoft.com/fabric/onelake/onelake-storage-tiers) |
| **OneLake lifecycle management** | **GA** (same stage evidence) | One policy per workspace with up to **10 rules**; runs about once a day and rules take up to 24 hours to apply; workspace **Admin** required; up to 10 `prefixMatch` prefixes per rule; actions `TierToCool`, `TierToCold`, `enableAutoTierToHotFromCool` | [Lifecycle management](https://learn.microsoft.com/fabric/onelake/onelake-lifecycle-management) |
| **OneLake storage report** (item size reporting) | **GA** (What's new; the article carries no stage banner) | Workspace Admin; **refresh consumes capacity units** and is cached for 8 hours; splits visible, system and soft-deleted data | [Get the size of OneLake items](https://learn.microsoft.com/fabric/onelake/how-to-get-item-size) |
| **OneLake file explorer and ADLS Gen2 APIs** | **GA** (no stage label in the OneLake overview; matrix evidence only, the file explorer article was not re-fetched) | File explorer is Windows only; workspace maps to a container and item to a folder | [OneLake overview](https://learn.microsoft.com/fabric/onelake/onelake-overview) |
| **Capacity Metrics reporting changes (May 2026)** | In effect | Operation names include the tier, for example "OneLake Read (Hot)"; operations are reported per workspace; item-level detail needs OneLake diagnostics; billing rates unchanged | [OneLake storage tiers: reporting changes](https://learn.microsoft.com/fabric/onelake/onelake-storage-tiers#changes-to-onelake-consumption-reporting) |

!!! warning "Sovereign clouds"
    Commercial documentation does not establish that tiers, lifecycle management or the storage report exist in GCC, GCC High or FedRAMP boundaries. The GCC High article does not mention them. See [Fabric for US Government](fabric-us-government.md).

## 🔐 Prerequisites and permissions

| Task | Required |
|---|---|
| Create, update or delete a lifecycle policy | Workspace **Admin** |
| Open the storage report | Workspace admin (portal: Workspace settings, OneLake, Storage report) |
| Change the workspace default tier | Fabric REST `Modify Default Tier` (see the official operation) |
| Change a file's tier | `Set Blob Tier`, `Copy Blob`, Azure Storage Explorer, or lifecycle rules |

## 🧠 How it works

```mermaid
flowchart LR
    U[Upload lands in default tier - Hot] --> H[Hot: highest storage price, lowest transactions]
    H -->|lifecycle rule or Set Blob Tier| C[Cool: 30-day minimum]
    C -->|rule or Set Blob Tier| K[Cold: 90-day minimum]
    K -.->|Copy Blob avoids early-deletion fee| H
    C -.->|enableAutoTierToHotFromCool, once per 30 days| H
```

Moving to a cooler tier is a **write** to the destination tier; moving to a warmer tier is a **read** from the source tier plus a retrieval fee, and early movement can add an early-deletion charge. All tiers are online with the same retrieval latency and throughput, with slightly lower availability for cool and cold.

## ⚙️ Configuration steps

### Lifecycle policy (portal)

1. Workspace settings, **OneLake**, **Lifecycle management**.
2. **Add** a rule (or a template rule), set scope (whole workspace or path prefixes beginning with an item name, for example `myLakehouse.Lakehouse/Files`), the condition (days after creation, modification or last access) and the action.
3. Rules run about daily. Using `daysAfterLastAccessTimeGreaterThan` makes OneLake turn on **access time tracking** for the workspace automatically; only the first read in 24 hours updates the access time.

API updates are full-policy replacements through the **Import Policy** API; see [OneLake Lifecycle Policy APIs](https://learn.microsoft.com/rest/api/fabric/core/onelake-lifecycle-policy).

### Storage report (portal)

Workspace settings, **OneLake**, **Storage report**, **Refresh**. The refresh scans every item, can take hours or more for very large workspaces, and cannot be started again during the 8-hour cache window.

### Size of an item with PowerShell (official)

```powershell
$ctx = New-AzStorageContext -StorageAccountName 'onelake' -UseConnectedAccount -endpoint 'fabric.microsoft.com'
$workspaceName = 'myworkspace'
$itemPath = 'mylakehouse.lakehouse'
$colitems = Get-AzDataLakeGen2ChildItem -Context $ctx -FileSystem $workspaceName -Path $itemPath -Recurse -FetchProperty | Measure-Object -property Length -sum
"Total file size: " + ($colitems.sum / 1GB) + " GB"
```

This does not work on shortcuts that point directly at an ADLS container; create the shortcut to a directory at least one level below the container. Source: [Get the size of OneLake items](https://learn.microsoft.com/fabric/onelake/how-to-get-item-size).

## ⚠️ Limitations

- Only block blobs can be tiered; convert OneLake diagnostics append blobs to block blobs for long-term storage.
- Changing a workspace default tier moves all files without an explicit tier; moving to a cooler default incurs write charges and moving to a warmer default incurs read and retrieval charges.
- On-premises data gateway versions before June 2026 cause OneLake transactions from Oracle and SQL Server mirroring to consume CUs; upgrade the gateway.

## 💰 Cost considerations

- Storage per GB falls from hot to cold while transaction and retrieval CU consumption rises.
- **Official example (10 TB retained five years, 1 TB read once a year):** storage of $13,800 hot, $7,500 cool and $2,400 cold over 60 months at the listed rates, but a 1-TB read costs about 2,600 CU seconds hot, 206,500 cool (about 4% of daily F64 capacity) and 665,000 cold (about 12%). Microsoft's guidance: hot is generally cost-effective when at least 50% of the data is read per month; load historical data directly to cool or cold; use lifecycle rules.
- A storage report refresh costs about **1,626 CUs per 10,000 iterative read operations of 5,000 files each** (a 50,000,000-file workspace is 10,000 operations).
- These figures are vendor examples and rates change; confirm in [Fabric pricing](https://azure.microsoft.com/pricing/details/microsoft-fabric/) before deciding.

## 🧪 Hands-on walkthrough

[OneLake open formats and interop walkthrough](../tutorials/capability-refresh/analytics/05-onelake-open-formats-interop/README.md) (created by a later lane; the link resolves once it exists). A tier-change demo must be sized against the tenant's capacity first.

## 🔗 Related pages

- [OneLake shortcuts](onelake-shortcuts-s3-gcs-dataverse.md)
- [OneLake Iceberg interoperability](onelake-iceberg-interop.md)
- [Capacity Planning and Cost Optimization](../best-practices/capacity-planning-cost-optimization.md)
