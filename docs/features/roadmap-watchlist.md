---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Roadmap Watch List (Not Available)
type: feature
---
# 🔭 Roadmap Watch List — Not Available, Roadmap Only

<div align="center" markdown>

**Items Described by Microsoft as Upcoming or Under Development. None Is Runnable Today (Verified 2026-12-04)**

![Category](https://img.shields.io/badge/Category-Roadmap-lightgrey?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

!!! danger "Not available — roadmap only"
    Everything on this page is **not available**. Roadmap dates and "upcoming" wording **do not prove availability**. Do not build demos, tutorials or customer commitments on these items, and do not describe them as runnable. Re-check the official source before moving any item to an availability table.

## 🎯 Overview

This page isolates capabilities that Microsoft Learn describes as upcoming, planned or under development at the capability-matrix cutoff of 2026-12-04. Keeping them in one place prevents roadmap items from leaking into the feature pages that document available capabilities.

## ✅ Availability (verified 2026-12-04)

| Capability | Availability | Why it is not available | Official source (verified 2026-12-04) |
|---|---|---|---|
| **Power BI Desktop for Apps** | **Roadmap** (listed in the November 2026 Power BI update as "Power BI Desktop for Apps (Preview)": "An upcoming Desktop experience lets you build interactive Fabric apps from a semantic model with AI-assisted authoring, direct text editing, a **Design** pane, and local preview.") | The description says "upcoming"; the monthly update introduces the item but does not state that it can be used yet. It overlaps the Fabric Apps (preview) work tracked by other lanes | [Power BI November 2026 update](https://learn.microsoft.com/power-bi/fundamentals/whats-new) |
| **Extensibility Toolkit: item CRUD notification API and Fabric scheduler support** | **Roadmap** (Learn: "currently under development ... planned capabilities and may change before release") | The key concepts article marks both as under development. See the conflict note below | [Key concepts and features](https://learn.microsoft.com/fabric/extensibility-toolkit/key-concepts#item-crud-notification-api) |

### Conflict note: Extensibility Toolkit lifecycle notifications

Official pages do not fully agree. The **key concepts** article says the CRUD notification API and the Fabric scheduler for the Extensibility Toolkit are "currently under development" and "planned capabilities". A separate how-to page, [Enable item lifecycle notifications](https://learn.microsoft.com/fabric/extensibility-toolkit/how-to-enable-item-lifecycle-notifications), says lifecycle notifications "are currently under development and will be available soon", while another how-to, [Enable Item Lifecycle Notifications](https://learn.microsoft.com/fabric/extensibility-toolkit/how-to-enable-remote-item-lifecycle), gives an implementation example and a local development stub. Because at least two official statements say "under development", this repository treats the scheduler and CRUD notification API as **roadmap** and does not present them as runnable. Re-verify before any demo.

## 🔐 Prerequisites and permissions

None: nothing here can be used yet. When an item ships, its owning page (not this page) will carry prerequisites.

## 🧠 How to use this page

```mermaid
flowchart LR
    R[Roadmap or upcoming wording] --> W[This watch list]
    W -->|official article states GA or preview and gives steps| P[Move to an availability table on a feature page]
    W -->|still upcoming| W
```

## ⚠️ Limitations

- Preview and GA labels from other pages never apply to these rows.
- Roadmap-only rows have **no hands-on walkthrough** by design (the capability matrix records no demo for them).
- Commercial documentation does not establish GCC or FedRAMP availability for any future item.

## 💰 Cost considerations

Not applicable until an item ships.

## 🧪 Hands-on walkthrough

None. The matrix marks these rows `roadmap` with no demo group, so no walkthrough exists or is planned.

## 🔗 Related pages

- [Semantic model views, descriptions and Power BI 2026 updates](semantic-model-views-and-descriptions.md)
- [Fabric Extensibility Toolkit](fabric-extensibility-toolkit.md)
