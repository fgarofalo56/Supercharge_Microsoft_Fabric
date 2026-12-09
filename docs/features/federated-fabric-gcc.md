---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Commercial Fabric for GCC Customers
type: feature
---
# Commercial Fabric for GCC Customers

<div align="center" markdown>

**Use the full Microsoft Fabric platform from a Microsoft 365 GCC organization, with a clear view of what changes when you do**

![Category](https://img.shields.io/badge/Category-Government_Cloud-purple?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Current-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.1.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability.

| Capability | Availability | Restrictions | Official source |
|---|---|---|---|
| Commercial Fabric for GCC customers | **GA** (documented service) | Signed amendment required; Fabric runs in the **commercial** cloud and is FedRAMP High authorized there; GCC commitments (data residency, personnel screening), CJIS, DFARS and CMMC do not apply; GCC licenses and capacity do not work in Commercial and vice versa | [Fabric for GCC](https://learn.microsoft.com/fabric/enterprise/us-government-community-cloud-medium) |
| Fabric REST API | Commercial endpoint only | **Not available to Power BI in GCC** (`api.powerbigov.us` is the Power BI REST API only). A previous row of the endpoint table showed it as available in GCC; corrected on 2026-12-04 | [Fabric for GCC](https://learn.microsoft.com/fabric/enterprise/us-government-community-cloud-medium) |
| Warehouse T-SQL enhancements (`QUALIFY`, `GROUP BY ALL`, expanded analytical functions) | Stage label unconfirmed in commercial Fabric (see the T-SQL page); commercial feature parity applies to Commercial Fabric for GCC | The GCC article states the same functionality as public Fabric. This is a statement about Commercial Fabric only, not about GCC High | [Warehouse T-SQL enhancements](warehouse-t-sql-enhancements.md) |

**Verified 2026-12-04.** Commercial documentation does not establish GCC High or FedRAMP availability; see [Fabric for US Government](fabric-us-government.md) for the GCC High feature list. The Fabric REST API and Fabric items are reachable only through the commercial environment for GCC organizations.

**Walkthrough:** [Hands-on walkthrough](../tutorials/capability-refresh/operations/08-resilience-and-government-clouds/README.md) (created by a later lane).

## Overview

As of December 2026, eligible Microsoft 365 **GCC** organizations can use the **full Microsoft Fabric platform in the Microsoft commercial cloud**. Fabric is FedRAMP High authorized there. Access is enabled by signing a **Commercial Fabric for GCC** amendment with your Microsoft account team or licensing partner.

This page follows the official model from Microsoft Learn: [Fabric for US Government GCC customers](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-medium). It covers how the dual environment works, what the amendment changes, licensing and capacity, regions, working across both environments, and the compliance determination you own.

!!! tip "GCC High or DoD?"
    This page is for **GCC** customers. GCC High customers have a separate, dedicated Fabric environment with a defined workload list; see [Microsoft Fabric for US Government (GCC, GCC High, DoD)](fabric-us-government.md). DoD (IL5/IL6) and IC / air-gapped environments are not announced.

### Who This Is For

| Audience | What You Will Find |
|----------|--------------------|
| **State and local government (GCC)** | How to adopt Fabric through the amendment and what changes contractually |
| **Federal civilian agencies in GCC** | Licensing, capacity, and data classification guidance for your compliance determination |
| **Tribal governments** | Options for hybrid analytics where data stays under tribal control |
| **ISSOs and compliance teams** | The GCC vs Commercial comparison and the checklist to review before signing |
| **Architects** | Choosing GCC-only, Commercial-only, or both environments |

### Key Principle

!!! warning "Commercial Fabric for GCC is a commercial service"
    The amendment states that the service is provided under commercial Product Terms and Online Services terms. **GCC commitments (data residency, personnel screening) do not apply, and data can leave the GCC environment.** You are responsible for your own compliance determination. If you need CJIS, DFARS or CMMC coverage, use GCC High instead.

---

## How It Works: One Identity, Two Environments

GCC customers keep **one Microsoft Entra identity** and gain access to **two fully isolated environments**. There is no synchronization between them and no cross-environment discovery.

```mermaid
flowchart LR
    U[Microsoft Entra identity<br/>one sign-in] --> G
    U --> C
    subgraph G[Power BI in GCC]
      G1[app.powerbigov.us]
      G2[api.powerbigov.us]
      G3[GCC Premium capacity]
    end
    subgraph C[Fabric in Commercial]
      C1[app.fabric.microsoft.com]
      C2[api.fabric.microsoft.com]
      C3[Fabric F SKU capacity]
    end
    G -. no sync, no discovery .- C
```

### URLs and Endpoints

| Item | Power BI in GCC | Fabric in Commercial |
|------|-----------------|----------------------|
| **Portal** | `app.powerbigov.us` | `app.fabric.microsoft.com` |
| **Fabric REST API** | Not available in Power BI GCC | `api.fabric.microsoft.com` |
| **Power BI REST API** | `api.powerbigov.us` | `api.powerbi.com` |
| **Capacity** | GCC Premium capacity | F SKU capacity in a commercial Azure subscription |
| **Licences** | GCC licences | Commercial entitlements (see below) |

### Your Options

| Option | Description |
|--------|-------------|
| **GCC-only** | Keep using Power BI in GCC. No amendment needed. |
| **Commercial-only** | Use Fabric in Commercial for everything. Content is **migrated manually**. |
| **Both in parallel** | Keep Power BI in GCC for some content and use Fabric in Commercial for new analytics. See [Choosing GCC-only, Commercial-only, or both](#choosing-gcc-only-commercial-only-or-both). |

---

## The Amendment

### What It Covers

- Customers must sign the **Commercial Fabric for GCC** amendment through their Microsoft account team or licensing partner, **after legal and procurement review**.
- Access is **enabled only after signing**.
- The amendment states the service is a commercial service under commercial Product Terms and Online Services terms.
- GCC commitments such as **data residency** and **personnel screening** do not apply.
- **Data can leave the GCC environment.**
- The customer is responsible for its own compliance determination.

### How to Accept

1. Engage your Microsoft account team or licensing partner and request the Commercial Fabric for GCC amendment.
2. Route the amendment through legal and procurement review, with your ISSO or security officer involved.
3. Complete the compliance determination (see [Your Compliance Determination](#your-compliance-determination)).
4. Sign the amendment. Access is enabled after signing.
5. Provision capacity in a commercial Azure subscription and assign licences (next section).

---

## Licensing and Capacity

| Item | Details |
|------|---------|
| **Power BI Pro / PPU** | GCC Power BI Pro and Premium Per User map **1:1** to commercial entitlements at no extra charge, including qualifying G5-based Pro. |
| **Free licence** | "Fabric (Free) for Government" is provisioned. |
| **Fabric capacity** | F SKUs (F2 to F8192) are **bought separately** in a commercial Azure subscription, pay-as-you-go or reservation. |
| **Resource provider** | The `Microsoft.Fabric` resource provider must be registered in the subscription. |
| **Cross-use** | GCC licences and GCC Premium capacity do **not** work in Commercial, and Commercial capacity does not work in GCC. |
| **Authoring** | Capacity alone does not enable Power BI authoring; Pro or PPU is still needed. |

```bash
# Register the Fabric resource provider in the commercial subscription
az provider register --namespace Microsoft.Fabric
az provider show --namespace Microsoft.Fabric --query registrationState -o tsv
```

!!! note "Right-size before you reserve"
    Capacity is a separate commercial purchase. Start with pay-as-you-go while you validate workloads, then move steady-state capacity to a reservation. See [Capacity planning and cost optimization](../best-practices/capacity-planning-cost-optimization.md).

---

## Regions

- Fabric for GCC customers runs in **Azure public regions**. Most government customers choose **US regions**.
- It is **not** hosted in Azure Government regions (US Gov Virginia and US Gov Texas).
- Check the [Fabric region availability](https://learn.microsoft.com/en-us/fabric/admin/region-availability) page for the current list, and pick the capacity region deliberately because it determines where OneLake data is stored.

---

## Feature Availability

Fabric in Commercial for GCC customers has the **same features as public Fabric, with no reduction**: all workloads, OneLake, Direct Lake, data agents and Copilot. Every pattern in this repo applies as written.

| Capability | Availability |
|-----------|--------------|
| Lakehouse, Warehouse, notebooks, pipelines | Same as public Fabric |
| Real-Time Intelligence | Same as public Fabric |
| Power BI, Direct Lake | Same as public Fabric |
| OneLake, shortcuts, mirroring | Same as public Fabric |
| Data agents, Copilot | Same as public Fabric |
| Customer-managed keys, Private Link, outbound access protection | Same as public Fabric |

---

## Working Across Both Environments

The two environments are isolated, so cross-environment work is explicit and uses standard mechanisms.

| Topic | How it works |
|-------|--------------|
| **Moving data** | Over standard protocols, APIs and SQL endpoints. There are **no native connectors** between the environments. |
| **Files** | OneDrive, SharePoint and Office files can move between GCC and a Commercial Fabric workspace, with a warning and a confirmation prompt. |
| **Auditing** | Activity from both environments is captured in **Microsoft Purview for GCC**. |
| **Admin settings** | Configured **separately** in each environment. |
| **Discovery** | None. Content in one environment is not visible from the other. |

### Moving Data Patterns

| Pattern | When to use | Notes |
|---------|-------------|-------|
| **SQL endpoint / API pull** | Source exposes SQL or REST | Fabric pipelines or notebooks in Commercial read from the source with standard protocols |
| **ADLS Gen2 landing zone** | Batch file exchange | Export de-identified or approved data to a storage account, then use a OneLake shortcut or pipeline |
| **File export** | Small, periodic extracts | Write Parquet or CSV from the source system and upload to a lakehouse Files area |

```python
# Example: export an approved, de-identified extract to Parquet for upload.
# Hash salt comes from the environment; never hard-code it.
import hashlib
import os

import pandas as pd

SALT = os.environ["FABRIC_POC_HASH_SALT"]

def hash_id(value: str) -> str:
    return hashlib.sha256((SALT + value).encode("utf-8")).hexdigest()

df = pd.read_csv("hourly_telemetry.csv")
df["player_key"] = df["player_id"].astype(str).map(hash_id)
df = df.drop(columns=["player_id", "player_name"])
df.to_parquet("hourly_telemetry_deid.parquet", index=False)
```

---

## Your Compliance Determination

Because the amendment moves you to a commercial service, the decision about **what data may be placed in Commercial Fabric belongs to you**. The sections below are guidance to structure that determination with your ISSO. They are not legal or compliance advice.

### GCC vs Commercial Fabric

| Aspect | Power BI in GCC | Fabric in Commercial (via amendment) |
|--------|-----------------|--------------------------------------|
| **Cloud** | Government community cloud | Microsoft commercial cloud |
| **Terms** | GCC terms | Commercial Product Terms / Online Services terms |
| **Data residency commitments** | GCC commitments apply | Do not apply; data can leave the GCC environment |
| **Personnel screening** | GCC commitments apply | Do not apply |
| **FedRAMP** | Per your GCC authorization | FedRAMP High authorized for Fabric in commercial |
| **CJIS / DFARS / CMMC** | Confirm with your compliance team | **Not designed to meet them**; use GCC High |
| **Features** | Power BI in GCC | Full Fabric platform |

!!! warning "CJIS, DFARS and CMMC"
    Commercial Fabric for GCC is not designed to meet CJIS, DFARS or CMMC requirements. Do not use it for CJIS-type data unless your compliance team approves. For those requirements, see GCC High in [Microsoft Fabric for US Government](fabric-us-government.md).

### Data Classification: What May Go to Commercial Fabric

Use a classification matrix as the first filter. The "Can move?" column is a conservative starting point; your agency policy and ISSO decide.

| Classification | Can move to Commercial Fabric? | Examples |
|---------------|-------------------------------|----------|
| **Public / open data** | Yes | Published statistics, census data, weather data, open datasets |
| **De-identified / anonymized data** | Yes, with review | Aggregated metrics, trend data without PII |
| **For Official Use Only (FOUO)** | Case by case | Depends on agency policy and content |
| **Controlled Unclassified Information (CUI)** | Only with explicit compliance approval | Data marked CUI per NIST SP 800-171 |
| **PII** | Only with explicit compliance approval | SSN, names with addresses, biometrics |
| **PHI** | Only with explicit compliance approval and applicable agreements | HIPAA-covered records |
| **Criminal Justice Information (CJI)** | No, unless approved by compliance; use GCC High | CJIS data |
| **ITAR / export controlled** | No, unless approved by compliance | Defense articles, technical data |
| **Federal Tax Information (FTI)** | Only with explicit compliance approval | IRS safeguarding requirements |
| **Law Enforcement Sensitive (LES)** | No, unless approved by compliance | Investigative data |

```mermaid
flowchart TD
    S([Should this data go to Commercial Fabric?]) --> A{CUI, PII, PHI, CJI,<br/>ITAR, FTI or LES?}
    A -- Yes --> B{Compliance team has<br/>approved in writing?}
    B -- No --> X[Keep in GCC or use GCC High]
    B -- Yes --> P[Proceed with documented approval]
    A -- No --> C{Public or<br/>already published?}
    C -- Yes --> P
    C -- No --> D{Can it be de-identified<br/>or aggregated first?}
    D -- Yes --> E[De-identify, document the process, then proceed]
    D -- No --> F{ISSO / ATO allows data<br/>outside the GCC boundary?}
    F -- Yes --> P
    F -- No --> X
```

### Security Controls Checklist

```
[ ] Legal and procurement review of the amendment completed
[ ] Compliance determination documented and signed by the ISSO / security officer
[ ] Data classification completed for all datasets planned for Commercial
[ ] Sensitivity labels applied to Fabric items
[ ] DLP policies active (SSN patterns, credit card numbers, etc.)
[ ] Admin settings reviewed separately in each environment
[ ] Audit logging confirmed in Microsoft Purview for GCC
[ ] Conditional Access and MFA enforced for all users
[ ] Network controls decided (Private Link if required)
[ ] Capacity region chosen deliberately (US region)
[ ] Incident response plan updated to cover Commercial Fabric
[ ] Data transfer procedures between environments documented
[ ] Quarterly access reviews scheduled
```

### Identity Security

| Control | Implementation |
|---------|---------------|
| **MFA** | Required for all users via Conditional Access |
| **Conditional Access** | Location-based, device-compliance and risk-based policies |
| **Session management** | Sign-in frequency of 8 hours or less; persistent browser sessions disabled |
| **Access reviews** | Quarterly review of workspace role assignments |
| **Just-in-time access** | Consider Privileged Identity Management for admin roles |
| **Named accounts** | No shared accounts |

### Compliance Framework Mapping

| Framework | Guidance |
|-----------|----------|
| **FedRAMP** | Fabric is FedRAMP High authorized in the commercial cloud. Confirm that your agency accepts that authorization for the data you plan to host. See [FedRAMP compliance](../compliance/fedramp.md). |
| **NIST SP 800-171 / CMMC** | Not designed to meet CMMC. If CUI is in scope, use GCC High or obtain explicit approval from your compliance team. |
| **CJIS** | Not designed to meet CJIS. Use GCC High. |
| **DFARS** | Not designed to meet DFARS. Use GCC High. |
| **HIPAA** | Evaluate applicable agreements and controls with your compliance team before placing PHI. De-identified data per HIPAA Safe Harbor may be permissible. |
| **StateRAMP** | Varies by state; check your state's requirements. |

---

## Choosing GCC-only, Commercial-only, or both

| Choice | Fits when | Watch for |
|--------|-----------|-----------|
| **GCC-only** | Data must stay under GCC commitments; Power BI reporting is enough | No Fabric engineering, RTI or Direct Lake workloads |
| **Commercial-only** | The compliance team accepts commercial terms for all workloads; you want one environment | Manual content migration; data can leave GCC |
| **Both in parallel** | Sensitive reporting stays in GCC, new analytics moves to Fabric | Two sets of admin settings, no sync, no discovery, separate licences and capacity |

Practical sequence for "both":

1. Classify datasets and decide which move (see the matrix above).
2. Keep existing Power BI GCC content where it is.
3. Stand up Fabric capacity and a pilot workspace in Commercial with approved or public data.
4. Move data with SQL endpoints, APIs or an ADLS Gen2 landing zone.
5. Review admin settings in each environment independently.
6. Revisit the split quarterly as Microsoft Learn updates the GCC and GCC High pages.

For decision support beyond GCC, see [Choosing a Fabric Cloud Environment](../decisions/fabric-cloud-environment.md).

---

## Best Practices

### Data Management

- Classify before you copy; record the classification and approval for every dataset that moves.
- Prefer aggregated, de-identified extracts over raw records.
- Hash identifiers with a salt from an environment variable or secret store, never from source code.
- Keep a data transfer log so audits can show what moved, when and under whose approval.

### Identity and Access

- Use Entra groups for workspace roles; avoid direct user assignments.
- Apply least privilege; most users need Viewer or Contributor, not Admin.
- Review workspace roles quarterly.

### Operations

- Configure admin and tenant settings in each environment on purpose; they do not carry over.
- Monitor capacity consumption; capacity is a commercial purchase billed separately.
- Use Purview for GCC for audit, and confirm both environments' activity appears.

---

## Gotchas and Common Pitfalls

| Gotcha | Impact | Mitigation |
|--------|--------|------------|
| **Two environments, no sync** | Content in Power BI GCC does not appear in Fabric Commercial | Plan migration of reports and semantic models explicitly |
| **Separate admin settings** | A setting enabled in GCC is not enabled in Commercial | Maintain a settings baseline for both |
| **GCC licences and capacity do not cross over** | A GCC Premium capacity cannot host Commercial Fabric items | Buy F SKU capacity in a commercial Azure subscription |
| **Capacity does not grant authoring** | Users still cannot author Power BI content | Assign Pro or PPU (mapped 1:1 from GCC) |
| **Resource provider not registered** | Capacity creation fails | Register `Microsoft.Fabric` in the subscription |
| **Sensitivity labels and DLP are per environment** | Labels and policies do not follow data across | Configure labels and DLP in both |
| **Wrong region** | Data lands outside your intended geography | Select a US region when creating capacity |
| **Assuming GCC terms still apply** | Residency and screening commitments no longer hold for Commercial | Document the compliance determination before moving data |
| **File moves between OneDrive/SharePoint and Commercial workspaces** | Users see a warning and confirmation prompt | Train users on what the prompt means |

---

## Frequently Asked Questions

??? question "Do I need the amendment to keep using Power BI in GCC?"
    No. GCC-only usage continues as before. The amendment is required to use Fabric in Commercial.

??? question "Does my GCC Power BI Pro licence work in Commercial Fabric?"
    After the amendment, GCC Pro and PPU map 1:1 to commercial entitlements at no extra charge. GCC Premium capacity does not work in Commercial; buy F SKU capacity instead.

??? question "Is the data stored in Azure Government?"
    No. Fabric for GCC customers runs in Azure public regions, and most government customers choose US regions.

??? question "Is Fabric FedRAMP High authorized here?"
    Fabric is FedRAMP High authorized in the commercial cloud. GCC commitments such as data residency and personnel screening do not apply, so you must make your own compliance determination.

??? question "Can I use it for CJIS, DFARS or CMMC workloads?"
    It is not designed to meet them. See GCC High in [Microsoft Fabric for US Government](fabric-us-government.md).

??? question "What about DoD or IC environments?"
    Not announced by Microsoft Learn.

---

## Alternative: separate commercial tenant (pre-amendment pattern)

Before the amendment existed, some GCC organizations ran Fabric in a **separate commercial Entra tenant** and invited GCC users as B2B guests. The **official route is now the Commercial Fabric for GCC amendment**, which gives you one identity and two environments without a separate tenant. Consider the older pattern only if you already operate one or have a reason to keep the tenants isolated.

Key facts if you maintain that pattern:

- Guest access uses B2B collaboration; configure cross-cloud settings with the **tenant ID**, because domain lookup does not work cross-cloud.
- B2B direct connect is not supported cross-cloud; invite by full UPN.
- Configure MFA trust in cross-tenant access settings to avoid double MFA prompts.
- Sensitivity labels, DLP and Purview governance are per tenant.
- Tenant-level Private Link is single-tenant; cross-tenant access needs workspace-level Private Link or public access with strong authentication.
- Azure Government and Azure commercial VNets cannot peer natively; use VPN or ExpressRoute.

See [Entra B2B in government and national clouds](https://learn.microsoft.com/entra/external-id/b2b-government-national-clouds) for the identity details.

---

## Casino POC: Applying the Classification

For the Supercharge Microsoft Fabric POC, here is how a classification pass might look for the casino domain when a GCC-based tribal gaming organization evaluates Commercial Fabric. The decisions are illustrative; your compliance team decides.

| Dataset | Classification | Starting position |
|---------|---------------|-------------------|
| Slot machine telemetry (aggregated hourly) | Non-sensitive (no PII) | Candidate for Commercial Fabric |
| Table game performance metrics | Non-sensitive (no PII) | Candidate for Commercial Fabric |
| Hotel occupancy and F&B revenue | Non-sensitive | Candidate for Commercial Fabric |
| Player demographics (de-identified) | Non-sensitive after de-identification | Candidate for Commercial Fabric |
| Player loyalty data (with PII) | Sensitive (PII) | Needs explicit approval, otherwise keep in GCC |
| Currency Transaction Reports (CTR) | Regulated (FinCEN) | Needs explicit approval, otherwise keep in GCC |
| Suspicious Activity Reports (SAR) | Regulated (FinCEN) | Needs explicit approval, otherwise keep in GCC |
| W-2G tax data | Regulated (IRS) | Needs explicit approval, otherwise keep in GCC |

---

## Federal Agency Considerations

| Agency | Public data, good Commercial Fabric candidates | Data needing compliance review |
|--------|-----------------------------------------------|--------------------------------|
| **USDA** | Crop production and food safety inspection statistics via public APIs | Producer-level records with PII |
| **SBA** | Loan program statistics and disaster loan summaries | Applicant-level data (PII) |
| **NOAA** | Weather, climate and ocean data; streaming feeds into Real-Time Intelligence | Few restrictions |
| **EPA** | Monitoring data, TRI facility reports, air quality | Enforcement details of ongoing investigations (possible LES) |
| **DOI** | Land management, geological survey, natural resource statistics | Tribal trust data and certain land records |
| **DOJ** | Published crime statistics (UCR/NIBRS) | Active investigations, CJIS data, victim and witness information: use GCC High, not Commercial Fabric for GCC |

---

## References

| Resource | URL |
|----------|-----|
| Fabric for US Government GCC customers | [learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-medium](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-medium) |
| Fabric for US Government GCC High customers | [learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high) |
| Fabric region availability | [learn.microsoft.com/en-us/fabric/admin/region-availability](https://learn.microsoft.com/en-us/fabric/admin/region-availability) |

Related pages in this repo: [Microsoft Fabric for US Government (GCC, GCC High, DoD)](fabric-us-government.md), [Choosing a Fabric Cloud Environment](../decisions/fabric-cloud-environment.md), [FedRAMP compliance](../compliance/fedramp.md).

---

> **Disclaimer:** This document summarizes Microsoft Learn guidance as of December 2026. It does not constitute legal or compliance advice. Organizations must consult with their Information System Security Officer (ISSO), legal counsel and compliance teams before signing the amendment or moving data. Data classification decisions and compliance determinations are the responsibility of the implementing organization.
