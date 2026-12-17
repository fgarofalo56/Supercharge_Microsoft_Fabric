---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Fabric tags for workspaces and items
type: feature
---
# 🏷️ Fabric Tags

<div align="center" markdown>

**Admin-defined labels for workspaces and items: classify, find and report. They describe; they do not block.**

![Category](https://img.shields.io/badge/Category-Governance-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Documentation_only-blue?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-14` | **Version:** 1.0.0

**Verified on Microsoft Learn: 2026-12-14.**

!!! warning "Documentation, with limited live evidence"
    This page is documentation. Tags were applied to items and read back by API on 2026-12-14 (one new workspace, then 22 existing workspaces); see [Live evidence (2026-12-14)](../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14). Nothing else here was run in Fabric.

!!! danger "Fabric tags are not Azure resource tags"
    Fabric tags are metadata on Fabric workspaces and items, defined in the Fabric admin portal and applied in Fabric. Azure resource tags (such as the cost-allocation tags on Azure resources deployed by this repo's Bicep) are a different mechanism on Azure resources. Setting one does not set the other.

---

## 🎯 Overview

Learn: "Tags in Microsoft Fabric let you apply additional metadata to workspaces and items, making it easier to categorize, organize, and discover data." Tags are configurable text labels that admins define at the tenant or domain level ([Tags overview](https://learn.microsoft.com/fabric/governance/tags-overview)).

**Control type: describes.** A tag classifies and helps people and tools find content. It does not restrict access, and Microsoft Learn does not list a tag as a blocker of Publish to web. Use tags to drive review and reporting, and pair them with controls that block (see the [control matrix](../best-practices/security/preventing-public-data-exposure.md#control-matrix)).

| Item | What Learn states | Source |
|---|---|---|
| Licence | Tags are not named among the capabilities that need Purview licensing; Learn says "Everything else works with your Fabric license." | [Get started with Fabric governance](https://learn.microsoft.com/fabric/governance/get-started-with-fabric-governance) |
| Preview or GA | The tags pages carry no preview or GA statement | [Tags overview](https://learn.microsoft.com/fabric/governance/tags-overview) |
| Government clouds | Not stated on Microsoft Learn for GCC, GCC High or DoD. See the [availability table](sensitivity-labels-information-protection.md#government-cloud-availability) | n/a |

---

## 🧩 How tags work

| Step | Who | What |
|---|---|---|
| Define | Fabric admins (tenant-level tags); Fabric or domain admins (domain-level tags) | Create, rename, delete a tag. Deleting a tag removes it from every item where it was applied. |
| Apply to a workspace | Workspace admins only | Up to 10 tags per workspace. Viewer, Member and Contributor can see workspace tags but not change them. |
| Apply to an item | Users with Write or Contributor permission on the item | Up to 10 tags per item. Workspace and item tag limits are counted independently. |
| Discover | Everyone who can see the content | Filter and search by tag in the catalog, workspace lists, lineage and global search. |
| Govern at scale | Admins | The metadata scanning (scanner) APIs return the applied tag IDs for items and workspaces. |

Tenant-level tags are available everywhere. Domain-level tags are available only for items and workspaces assigned to that domain (and its subdomains); a domain-level tag cannot duplicate a tenant-level name, but the same name can exist in different domains. If a workspace is moved to another domain, existing domain-level tags stay applied but may not be available to reapply.

Sources: [Tags overview](https://learn.microsoft.com/fabric/governance/tags-overview), [Create and manage a set of tags](https://learn.microsoft.com/fabric/governance/tags-define), [Apply tags](https://learn.microsoft.com/fabric/governance/tags-apply).

### Limits to design around

| Limit | Value |
|---|---|
| Unique tags in a tenant | 10,000 |
| Tags per item | 10 |
| Tags per workspace | 10 (counted separately from item tags) |
| Tag name length | Up to 40 characters; letters, numbers, spaces (not at the start) and special characters (which must also include letters or numbers) |
| Visibility | The tag icon can take several hours to appear after a tag is applied; global search by tag can lag too |

Because of the propagation delay, verify an automated tagging run by reading the tags back through the API, not by looking for the icon.

---

## 🔌 Programmatic access

| Need | Learn reference |
|---|---|
| Create, list, rename, delete tenant and domain tags | [Fabric REST Admin APIs for tags](https://learn.microsoft.com/rest/api/fabric/admin/tags) |
| Apply or remove tags on an item | [Apply Tags](https://learn.microsoft.com/rest/api/fabric/core/tags/apply-tags) |
| Apply or remove tags on a workspace | [Apply Workspace Tags](https://learn.microsoft.com/rest/api/fabric/core/workspaces/apply-workspace-tags) |
| Read tags in bulk | Scanner APIs include a `tags` field of applied tag IDs; resolve IDs to names with the List Tags admin API ([Metadata scanning overview](https://learn.microsoft.com/fabric/governance/metadata-scanning-overview)) |

Learn states that you must have a Fabric administrator role to create and manage tenant-level tags. Tag identifiers are tenant-specific; keep them in local configuration, not in source control.

---

## 🛡️ Using tags for public-sharing governance

A tag can carry the fact that a workspace or model is public, restricted or under review. Practical uses:

- **Mark the dedicated public workspace** (for example a tag naming it as the approved public-release workspace) so reviews and sweeps can find it.
- **Mark restricted workspaces and items** so a sweep that joins [embed codes](public-sharing-exposure-controls.md#embed-code-review) to the scanner API results can flag a published model that sits in a workspace tagged as restricted.
- **Report coverage** with the scanner APIs and the OneLake catalog Govern insights.

What a tag cannot do: stop a report in a tagged workspace from being published to the web, restrict who can query the model, or classify the data automatically. Those jobs belong to the tenant setting, [sensitivity labels, protection policies and DLP](sensitivity-labels-information-protection.md), and the data design.

---

## 📚 References

| Topic | Microsoft Learn |
|---|---|
| Tags overview | <https://learn.microsoft.com/fabric/governance/tags-overview> |
| Define tags | <https://learn.microsoft.com/fabric/governance/tags-define> |
| Apply tags | <https://learn.microsoft.com/fabric/governance/tags-apply> |
| Tags admin REST API | <https://learn.microsoft.com/rest/api/fabric/admin/tags> |
| Apply Tags (item) | <https://learn.microsoft.com/rest/api/fabric/core/tags/apply-tags> |
| Apply Workspace Tags | <https://learn.microsoft.com/rest/api/fabric/core/workspaces/apply-workspace-tags> |
| Get started with Fabric governance (licensing split) | <https://learn.microsoft.com/fabric/governance/get-started-with-fabric-governance> |
| Metadata scanning | <https://learn.microsoft.com/fabric/governance/metadata-scanning-overview> |

---

## 🔗 Related Documents

- [Public sharing exposure controls](public-sharing-exposure-controls.md)
- [Sensitivity labels and information protection](sensitivity-labels-information-protection.md)
- [Preventing public data exposure](../best-practices/security/preventing-public-data-exposure.md)
- [OneLake catalog](onelake-catalog.md)
- [Walkthrough: Safe public sharing](../tutorials/capability-refresh/operations/09-safe-public-sharing/README.md)
