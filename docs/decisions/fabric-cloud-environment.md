---
hero: assets/heroes/decisions.svg
hero_alt: Decision — Choosing a Fabric Cloud Environment
type: decision
---
# Choosing a Fabric Cloud Environment: Commercial, Commercial for GCC, or GCC High

<div align="center" markdown>

**Which Microsoft Fabric environment fits a US Government or regulated workload**

![Category](https://img.shields.io/badge/Category-Architecture-purple?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-02` | **Version:** 1.0.0

---

!!! warning "Reference guidance, not a compliance determination"
    This page summarizes publicly documented Microsoft Learn content as of December 2026. It is not an authorization, attestation, or legal opinion. Each customer makes its own compliance determination and should confirm the current state with its Microsoft account team. Sources: [Commercial Fabric for GCC](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-medium) and [Fabric for GCC High](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high).

## Status

**Accepted** (as of December 2026). Revisit when Microsoft announces changes to GCC High feature coverage, the GCC High FedRAMP High assessment, or DoD/IC availability.

## TL;DR

Choose **Commercial Fabric for GCC** when you are an eligible M365 GCC organization and want the full, unreduced Fabric platform (FedRAMP High authorized in the Commercial cloud) and you do not need CJIS, DFARS, or CMMC alignment. Choose **Fabric in GCC High** when you need those obligations or Azure Government regions, and accept a subset of workloads. For **DoD (IL5/IL6) and IC / air-gapped** environments, Fabric availability has not been announced, so consider an Azure-native build (see [CSA-in-a-Box](https://fgarofalo56.github.io/csa-inabox/)).

---

## Context

US Government customers can reach Fabric through different environments, and each makes different trade-offs between feature coverage and compliance posture:

- **Commercial Fabric for GCC customers**: eligible M365 GCC organizations get the full Fabric platform in the Microsoft commercial cloud, under a signed amendment. Power BI stays in GCC (`app.powerbigov.us`); Fabric runs in Commercial (`app.fabric.microsoft.com`).
- **Fabric for GCC High customers**: a dedicated environment (`app.high.powerbigov.us`, `highapi.fabric.microsoft.us`) in the US Gov Virginia and US Gov Texas regions, with a subset of workloads.
- **DoD (IL5/IL6), IC / air-gapped**: Fabric availability is not announced. No timelines are assumed here.

## Decision Drivers

| Driver | Why it matters |
|--------|----------------|
| **CJIS, DFARS, or CMMC obligations** | Commercial Fabric for GCC is not designed for these. Use GCC High. |
| **GCC commitments** (data residency, personnel screening) | These do not apply to Fabric running in the Commercial cloud. |
| **Dependency on features GCC High does not support** | CMK, outbound access protection, workspace identity, workspace monitoring, Fabric IQ, workspace Private Link, User Data Functions. |
| **Existing GCC Power BI estate** | Power BI stays in GCC; data moves to and from Fabric via standard APIs and SQL endpoints (no native connectors). |
| **Region and pricing** | Commercial uses Azure public regions and commercial pricing; GCC High uses Azure Government regions with government pricing. |
| **Feature parity** | Commercial for GCC has the same features as public Fabric; GCC High is partial. |
| **Time to start** | GCC needs a signed amendment; GCC High needs eligibility intake and has no free licences or trials. |

## Decision Flowchart

```mermaid
flowchart TD
    START([US Government or regulated Fabric workload]) --> IL{DoD IL5/IL6 or<br/>IC / air-gapped?}
    IL -->|Yes| AZ[Fabric not announced:<br/>consider Azure-native build<br/>e.g. CSA-in-a-Box]
    IL -->|No| OBL{CJIS, DFARS or CMMC<br/>obligations, or need GCC<br/>residency / screening?}
    OBL -->|Yes| HIGH{Need CMK, outbound access<br/>protection, workspace Private Link<br/>or Fabric IQ?}
    OBL -->|No| GCC{Eligible M365 GCC org<br/>and willing to sign<br/>the amendment?}
    HIGH -->|Yes| AZ
    HIGH -->|No| GCCH[Fabric in GCC High<br/>US Gov Virginia / Texas<br/>subset of workloads]
    GCC -->|Yes| COMGCC[Commercial Fabric for GCC<br/>full platform, FedRAMP High<br/>Azure commercial regions]
    GCC -->|No| COM[Commercial Fabric<br/>public cloud]

    style COMGCC fill:#4CAF50,color:#fff
    style COM fill:#4CAF50,color:#fff
    style GCCH fill:#2196F3,color:#fff
    style AZ fill:#FF9800,color:#fff
```

## Options Considered

### Option 1: Commercial Fabric

Standard public Fabric for organizations without a US Government environment requirement. Full feature set, Azure public regions.

### Option 2: Commercial Fabric for GCC

Full Fabric platform for eligible M365 GCC organizations, run in the commercial cloud.

- Requires a signed "Commercial Fabric for GCC" amendment via the account team; access is enabled only after signing.
- GCC Pro/PPU licences map 1:1 to commercial entitlements at no charge; "Fabric (Free) for Government" is provisioned.
- F SKU capacity (F2 to F8192) is bought in a commercial Azure subscription (PAYG or reservation). GCC licences and GCC Premium capacity do not work in Commercial.
- One Entra identity, two fully isolated environments, no sync.
- Not designed for CJIS, DFARS, or CMMC; GCC commitments (residency, personnel screening) do not apply.

### Option 3: Fabric in GCC High

A dedicated environment in US Gov Virginia and US Gov Texas.

- Available: Data Engineering (lakehouse, notebooks, Spark, GraphQL), Data Factory (pipeline, Dataflow Gen2, Copy job, gateways), Data Science, Warehouse, SQL database, Power BI including Direct Lake, Real-Time Intelligence (eventstream, eventhouse, Activator, real-time dashboard), deployment pipelines, sensitivity labels.
- Not supported: CMK, outbound access protection, workspace identity, workspace monitoring, Fabric IQ (graph, ontology, operations agent), workspace Private Link, User Data Functions.
- Partial: shortcuts (ADLS Gen2/Blob only), mirroring (Azure SQL DB only), Copilot (Power BI subset plus Dataflow Gen2).
- Tenant Private Link is supported. FedRAMP High for GCC High is under assessment.
- No free licences or trials; Pro plus capacity are required.

### Option 4: DoD (IL5/IL6) or IC / air-gapped

Fabric availability is not announced for these environments. Do not plan around an assumed date. Consider an Azure-native build that you own and operate; the README positioning table points to [CSA-in-a-Box](https://fgarofalo56.github.io/csa-inabox/) for this case.

## Comparison

| Dimension | Commercial | Commercial for GCC | GCC High | DoD / IC |
|-----------|------------|--------------------|----------|----------|
| **Fabric availability** | Yes | Yes (signed amendment) | Yes (subset) | Not announced |
| **Feature parity** | Full | Full (same as public Fabric) | Partial (see unsupported list) | n/a |
| **Regions** | Azure public | Azure public (not Azure Government) | US Gov Virginia, US Gov Texas | n/a |
| **FedRAMP High** | Authorized (commercial cloud) | Authorized | Under assessment | Not announced |
| **CJIS / DFARS / CMMC** | Not designed for these | Not designed for these | Use this option | Not announced |
| **GCC commitments** (residency, screening) | No | Do not apply | Per environment | n/a |
| **Licences and capacity** | Standard | GCC Pro/PPU at no charge; F SKU in commercial subscription | Pro plus capacity; no free or trial | n/a |
| **Power BI location** | Commercial | GCC (`app.powerbigov.us`) | GCC High | n/a |

## Decision

- Default to **Commercial Fabric for GCC** for eligible GCC organizations that do not carry CJIS, DFARS, or CMMC obligations.
- Use **Fabric in GCC High** when those obligations or Azure Government region requirements apply and the supported workloads cover the need.
- For DoD (IL5/IL6) and IC / air-gapped environments, or when GCC High lacks a required capability, plan an Azure-native design and revisit if Microsoft announces availability.

## Consequences

- Teams on Commercial for GCC get the full feature set but own the compliance determination, because GCC commitments do not apply there.
- Teams on GCC High lose CMK, outbound access protection, workspace Private Link, Fabric IQ, workspace monitoring, and workspace identity, and must adapt the POC content accordingly (see [Federal Agency Tracks](../poc-agenda/federal-agency-tracks.md)).
- Working across GCC and Commercial means moving data through standard APIs or SQL endpoints; there are no native connectors. Purview for GCC audits both.
- Cost differs by environment; see [Cost Estimation](../cost-estimation.md).

## Related

| Resource | Description |
|----------|-------------|
| [Fabric for US Government](../features/fabric-us-government.md) | Hub page for GCC and GCC High |
| [Federated Fabric across GCC and Commercial](../features/federated-fabric-gcc.md) | Working across both environments |
| [Prerequisites](../prerequisites.md) | Environment prerequisites |
| [Fabric vs Competing Platforms](fabric-databricks-synapse.md) | Platform selection |
