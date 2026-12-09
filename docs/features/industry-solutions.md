---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Industry Solutions in Microsoft Fabric
type: feature
---
# 🏭 Industry Solutions in Microsoft Fabric — Healthcare, Nonprofit and Sustainability

<div align="center" markdown>

**What Is Still Available, What Is Changing Delivery Model, and What Has Been Retired or Deprecated**

![Category](https://img.shields.io/badge/Category-Industry_Solutions-purple?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Microsoft publishes industry solution accelerators that run on Fabric. This page records their **current lifecycle state** because several have changed delivery model, been deprecated or been discontinued. Nothing here is a runnable demo in this repository: the repository's casino and federal demos use synthetic data and do not deploy these products, and partner licensing (for example a Dragon Ambient eXperience Copilot subscription) cannot be exercised with synthetic data. Use this page to plan, not to promise availability.

## ✅ Availability and Verification (2026-12-04)

> The page's **Status** badge describes authoring progress only. Stage labels come from Microsoft Learn, verified **2026-12-04**. Commercial documentation does not establish GCC or FedRAMP availability.

| Solution | Stage | Official source | Restrictions and dates |
|---|---|---|---|
| Healthcare data solutions in Microsoft Fabric (healthcare data foundations on FHIR, OMOP transformations, DICOM, Azure Health Data Services data export, CMS claims, SDOH, Dynamics 365 Customer Insights data preparation, care management analytics, patient outreach analytics) | **GA components, delivery model changing** | [Overview](https://learn.microsoft.com/industry/healthcare/healthcare-data-solutions/overview) | From **2026-08-03** a downloadable source code and documentation package is available for customer-managed implementations; from **2026-10-01** only existing customers can deploy the current managed solution; support for the managed solution **ends 2027-12-31**. New customers should use the downloadable package |
| DAX Copilot integration with Fabric (conversational data in OneLake) | **GA** (no preview banner) | [DAX Copilot integration](https://learn.microsoft.com/industry/healthcare/dax-copilot-integration/overview) | Needs a Dragon Ambient eXperience (DAX) Copilot subscription; transcripts and audio land in a lakehouse organised by date |
| Healthcare data solutions: DAX Copilot data transformation | Public preview | [DAX Copilot data transformation](https://learn.microsoft.com/industry/healthcare/healthcare-data-solutions/dax-copilot-data-transformation-overview) | Terms through your DAX Copilot account executive |
| Healthcare data solutions: Orchestrate multimodal AI insights | Public preview | [Orchestrate multimodal AI insights](https://learn.microsoft.com/industry/healthcare/healthcare-data-solutions/orchestrate-multimodal-ai-insights-overview) | Managed-solution deployment only for existing customers after 2026-10-01 |
| Discover and build cohorts; Unstructured clinical notes enrichment | **Retired** (discontinued November 2025) | [Overview (Important banner)](https://learn.microsoft.com/industry/healthcare/healthcare-data-solutions/overview) | Remove the notebooks, pipelines and cohorts from existing deployments |
| Nonprofit data solutions in Microsoft Fabric (preview) | **Deprecated** | [Nonprofit data solutions](https://learn.microsoft.com/industry/nonprofit/nonprofit-data-solutions) | From **2027-02-01** Microsoft ends product engineering support and removes the Microsoft-published offer from Fabric; already deployed assets stay usable; open-source assets are on GitHub |
| Sustainability data solutions in Microsoft Fabric | **Deprecated** (transitioned to GitHub on 2025-11-14) | [Sustainability deprecations](https://learn.microsoft.com/dynamics365/sustainability/whats-new/whats-new-deprecations) | Learn documentation removed; existing solutions keep working; access via the GitHub repository request |

**Healthcare components with no stage label** in the overview (foundations, OMOP, DICOM, Azure Health Data Services export, CMS claims, SDOH, Customer Insights preparation, care management, patient outreach) are shown above as part of the GA solution; confirm each in the product documentation before a customer commitment.

Hands-on walkthrough: [Copilot, MCP and industry](../tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/README.md) (created by the tutorial lanes). The walkthrough for deprecated and retired rows is an assessment, not a deployment.

## 🔐 Prerequisites and Permissions

- Healthcare data solutions: a Fabric workspace and capacity, plus the prerequisites in the product documentation; the downloadable package is a customer-managed implementation. Handle any real patient data under your organisation's HIPAA and privacy controls; this repository uses synthetic data only.
- DAX Copilot integration: a DAX Copilot subscription and the matching administrative permissions.
- Nonprofit and sustainability: no new deployments are available from Fabric; reuse requires the open-source assets.

## ⚙️ How It Works

```mermaid
flowchart LR
    SRC["Clinical, claims and imaging sources"] --> ING["Healthcare data foundations<br/>(FHIR, OMOP, DICOM)"]
    ING --> LH[("Bronze / silver / gold lakehouses")]
    LH --> ANA["Care management and<br/>patient outreach analytics"]
    DAX["DAX Copilot<br/>conversational data"] --> LH
```

The solutions use the same medallion pattern as this repository: ingestion pipelines and notebooks land data in lakehouses, standards-based transformations normalise it, and analytics templates read the gold layer.

## 🛠️ Planning Steps

1. **Inventory.** List which of these solutions are deployed in your tenant and which assets they created.
2. **Healthcare.** Existing customers can continue using the managed solution until 2027-12-31 and should plan the move to the downloadable package; new customers start with the package from the [Microsoft Download Center](https://aka.ms/HLSFabric).
3. **Retired capabilities.** If you deployed cohort discovery or clinical notes enrichment, remove their notebooks, pipelines and cohorts.
4. **Nonprofit.** Document deployed assets, integrations and support ownership before 2027-02-01; plan for open-source or partner-led support.
5. **Sustainability.** Use the GitHub repository for access; do not link to removed Learn documentation.

## ⚠️ Limitations

- Healthcare data solutions are not exercised in this repository; use cases here are synthetic-data demos, not the product.
- Managed healthcare deployment is closed to new customers after 2026-10-01.
- Nonprofit and sustainability offers are no longer deployable from Fabric.

## 💰 Cost Considerations

Healthcare data solutions run on Fabric capacity (pipelines, notebooks, lakehouses, Power BI); DAX Copilot has its own subscription; Dynamics 365 components have their own licensing. The deprecated offers carry no new Microsoft engineering cost after the stated dates.

## 🔗 Related Documents

- [Fabric US Government](fabric-us-government.md) -- cloud availability comparison
- [Data Mesh Enterprise Patterns](data-mesh-enterprise-patterns.md) -- domain data ownership
- [Medallion Architecture Deep Dive](../best-practices/medallion-architecture-deep-dive.md) -- layer design used by these solutions
- [Fabric IQ](fabric-iq.md) -- ontology for domain modeling

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
