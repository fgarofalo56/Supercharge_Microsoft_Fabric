---
title: Home
description: A personal, hands-on Microsoft Fabric reference for regulated industries — from casino & gaming through Tribal Nations to federal agency analytics. Not an official Microsoft product.
hide:
  - navigation
  - toc
hero: assets/heroes/home.svg
hero_alt: "Supercharge Microsoft Fabric — a hands-on Fabric reference for regulated industries: casino & gaming, Tribal Nations, and federal agency analytics, on F64 capacity"
last_reviewed: 2026-05-29
---
# Supercharge Microsoft Fabric

**A hands-on Microsoft Fabric reference for data teams in regulated industries — it starts in casino & gaming, bridges through Tribal Nations gaming and health, and extends out to federal agency analytics.** Same medallion + governance backbone, applied across each domain.

*Real-time insights · Medallion Architecture · Regulatory Compliance · Direct Lake BI*

!!! info "Personal project — not an official Microsoft product"
    This is a personal, community-built reference maintained by [Frank Garofalo](https://github.com/fgarofalo56). It is **not** a sanctioned Microsoft deliverable, nor official Microsoft Fabric product documentation, and opinions here are the author's own. The compliance pages (FedRAMP, HIPAA, NIST 800-53, NIGC MICS, Title 31/BSA, etc.) are **reference control mappings for education and POC scoping — not authorizations, attestations, or certifications.**

[Quick Start](prerequisites.md){ .md-button .md-button--primary }
[Tutorials](tutorials/index.md){ .md-button }

---

## Three Core Paradigms

This reference is built on three paradigms that define how data flows from source to insight inside Microsoft Fabric.

**OneLake** is the unified storage layer. It's Delta Lake–native — Fabric engines read and write Delta tables to a single lake with no data movement — and interoperates with Apache Iceberg via metadata virtualization (shortcuts and the Iceberg/Delta translation layer), so Iceberg readers and writers can work against the same data.

**Medallion Architecture** (Bronze → Silver → Gold) organizes that data by quality tier. Bronze captures raw ingestion, Silver cleanses and validates, Gold produces business-ready KPIs and star schemas.

**Direct Lake** connects Power BI semantic models straight to Gold-layer Delta tables in OneLake — low-latency analytics with no import step and no scheduled refresh. (On large or over-limit models it can fall back to DirectQuery, and cold caches warm on first access.)

Together they give you a single pipeline from raw events to executive dashboards, with governance enforced by Microsoft Purview at every layer.

---

## How this relates to CSA-in-a-Box

This project is a **Microsoft Fabric reference** — use it once you've committed to Fabric (the SaaS, Microsoft-managed platform) and want hands-on patterns, tutorials, POC agendas, and governance mappings on F64 capacity.

Its sibling, **[CSA-in-a-Box](https://fgarofalo56.github.io/csa-inabox/)**, is the **Azure-native, build-your-own PaaS/IaaS** alternative: the same Data Mesh + Data Fabric + Data Lakehouse capabilities assembled from Azure services you own and operate — for teams whose environment doesn't offer Fabric (as of December 2026: DoD IL5/IL6 and IC / air-gapped, not announced), or who deliberately don't want SaaS and need full control of the environment. **[CSA Loom](https://fgarofalo56.github.io/csa-inabox/fiab/)** is the productized, Fabric-like console layer over CSA-in-a-Box.

### Which one do I use?

| Your situation | Use |
| --- | --- |
| Fabric is GA in your cloud and you want it (SaaS, Microsoft-managed) | **Microsoft Fabric** — and **this repo** for hands-on depth |
| US Government, GCC tenant | **Commercial Fabric for GCC** (signed amendment, FedRAMP High, Azure commercial regions) — and **this repo** for hands-on depth. See [Fabric for US Government](features/fabric-us-government.md) |
| US Government, GCC High | **Fabric in GCC High** (US Gov Virginia / Texas; subset of workloads; FedRAMP High under assessment) — and **this repo**, noting that CMK, outbound access protection, workspace identity, workspace monitoring, Fabric IQ, workspace Private Link and User Data Functions are unsupported. See [Fabric for US Government](features/fabric-us-government.md) |
| Fabric isn't available in your environment (DoD IL5/IL6, IC / air-gapped — not announced), or you depend on a capability GCC High doesn't offer (e.g. CMK, outbound access protection, workspace Private Link, Fabric IQ) | **[CSA-in-a-Box](https://fgarofalo56.github.io/csa-inabox/)** |
| You could get Fabric but won't take SaaS — you need control / sovereignty / custom networking | **[CSA-in-a-Box](https://fgarofalo56.github.io/csa-inabox/)** (a permanent choice, by design) |
| You want the CSA stack with a Fabric-like console + guided deploy | **[CSA Loom](https://fgarofalo56.github.io/csa-inabox/fiab/)** |

---

## Start Here

<div class="grid cards" markdown>

-   :material-rocket-launch:{ .lg .middle } __Quick Start__

    ---

    Prerequisites, Azure setup, one-click Bicep deployment

    [:octicons-arrow-right-24: Get started](prerequisites.md)

-   :material-school:{ .lg .middle } __Tutorials__

    ---

    50+ self-paced, hands-on tutorials from Bronze ingestion to AI/ML

    [:octicons-arrow-right-24: Browse tutorials](tutorials/index.md)

-   :material-domain:{ .lg .middle } __Architecture__

    ---

    System design, component overview, data flow diagrams

    [:octicons-arrow-right-24: View architecture](architecture.md)

-   :material-calendar-check:{ .lg .middle } __3-Day POC Agenda__

    ---

    A curated subset of the tutorials, packaged as a guided workshop: Foundation → Transformation → BI & Governance

    [:octicons-arrow-right-24: View agenda](poc-agenda/README.md)

</div>

---

## Choose Your Path

<div class="grid cards" markdown>

-   :material-database-cog:{ .lg .middle } __Data Engineers__

    ---

    PySpark notebooks, pipelines, ETL, medallion implementation

    [:octicons-arrow-right-24: Bronze layer tutorial](tutorials/01-bronze-layer/README.md)

-   :material-chart-areaspline:{ .lg .middle } __BI Developers__

    ---

    Direct Lake, Power BI semantic models, DAX measures

    [:octicons-arrow-right-24: Direct Lake tutorial](tutorials/05-direct-lake-powerbi/README.md)

-   :material-shield-lock:{ .lg .middle } __Security & Compliance__

    ---

    Microsoft Purview governance, gaming internal controls (NIGC MICS), and anti-money-laundering reporting (CTR/SAR)

    [:octicons-arrow-right-24: Governance tutorial](tutorials/07-governance-purview/README.md)

-   :material-lightning-bolt:{ .lg .middle } __Real-Time Analytics__

    ---

    Eventstreams, Eventhouse, KQL for streaming workloads

    [:octicons-arrow-right-24: Real-time tutorial](tutorials/04-real-time-analytics/README.md)

-   :material-flag-variant:{ .lg .middle } __US Government (GCC / GCC High)__

    ---

    As of December 2026: Commercial Fabric for GCC customers (FedRAMP High authorized) and Fabric in GCC High (subset of workloads, FedRAMP High under assessment). Pick the right environment first.

    [:octicons-arrow-right-24: Fabric for US Government](features/fabric-us-government.md)

</div>

---

## Feature Documentation

<div class="grid cards" markdown>

-   :material-brain:{ .lg .middle } __Fabric IQ__

    ---

    Natural language data exploration with Ontology & Plan layers

    [:octicons-arrow-right-24: Fabric IQ](features/fabric-iq.md)

-   :material-lightning-bolt:{ .lg .middle } __Real-Time Intelligence__

    ---

    Eventstreams, Eventhouse, KQL, Business Events, Maps

    [:octicons-arrow-right-24: RTI](features/real-time-intelligence.md)

-   :material-robot:{ .lg .middle } __AI Copilot__

    ---

    Copilot Studio integration and governance configuration

    [:octicons-arrow-right-24: Copilot](features/ai-copilot-configuration.md)

-   :material-lan:{ .lg .middle } __Data Mesh__

    ---

    Enterprise data mesh patterns with Fabric domains

    [:octicons-arrow-right-24: Data Mesh](features/data-mesh-enterprise-patterns.md)

</div>

[:octicons-arrow-right-24: View all features](features/index.md){ .md-button }

---

## Compliance & Governance

This reference covers casino/gaming regulations (NIGC MICS, Title 31/BSA, IRS Gaming) and supports **8 federal agency domains** — USDA, SBA, NOAA, EPA, DOI, DOT/FAA, Tribal Healthcare, and DOJ.

!!! warning "These are reference mappings, not authorizations"
    The compliance and governance pages illustrate how Fabric controls *can* map to each framework, for education and POC scoping. They are **not** ATOs, attestations, audits, or certifications, and they don't represent the compliance posture of any production system.

| Framework | Coverage |
|:----------|:---------|
| **NIGC MICS** | Minimum Internal Control Standards |
| **Title 31/BSA** | Anti-money laundering, CTR/SAR |
| **IRS Gaming** | W-2G, 1042-S reporting |
| **State Gaming Commissions** | Jurisdiction-specific requirements |
| **FedRAMP** | Commercial Fabric for GCC customers: FedRAMP High authorized. Fabric in GCC High: FedRAMP High under assessment (as of December 2026, per [Microsoft Learn](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high)). See [Fabric for US Government](features/fabric-us-government.md) |

[:octicons-arrow-right-24: Security documentation](security.md){ .md-button }

---

## Quick Links

<div class="grid cards" markdown>

-   :fontawesome-brands-github:{ .lg .middle } __GitHub Repository__

    ---

    Source code, issues, and releases

    [:octicons-arrow-right-24: Open on GitHub](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric)

-   :material-file-document-multiple:{ .lg .middle } __Documentation__

    ---

    Full documentation index and guides

    [:octicons-arrow-right-24: Browse docs](getting-started/index.md)

-   :material-cog:{ .lg .middle } __Infrastructure__

    ---

    Bicep IaC modules for Azure deployment

    [:octicons-arrow-right-24: View infra](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/tree/main/infra)

-   :material-play-box-multiple:{ .lg .middle } __Demos & Samples__

    ---

    One-click Fabric demos and real-data samples for customer conversations — Fabric Jumpstart, Fabric Demo Gallery, CMS Part D

    [:octicons-arrow-right-24: Browse demos](demo-resources.md)

-   :material-currency-usd:{ .lg .middle } __Cost Estimation__

    ---

    F64 capacity sizing, plus a US Government section (GCC and GCC High). Pricing changes often — verify current rates on the Azure pricing calculator.

    [:octicons-arrow-right-24: Cost details](cost-estimation.md)

</div>

---

> **Currency:** Last reviewed 2026-05-29. Microsoft Fabric features and pricing change frequently — verify against Microsoft Learn and the Azure pricing calculator before relying on any figure here.

<div align="center" markdown>

**License:** MIT · **Maintained by:** [Frank Garofalo](https://github.com/fgarofalo56) · A personal/community project — not affiliated with, sponsored by, or endorsed by Microsoft.

[:material-github: View on GitHub](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric){ .md-button }

</div>
