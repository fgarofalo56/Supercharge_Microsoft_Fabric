---
hero: assets/heroes/industries.svg
hero_alt: Governance and data marketplace method for a federal benefits and health organization
type: feature
---
# Governance and Data Marketplace for the VA Mission Showcase

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Every table, glossary term, data product and workspace name in this page describes an invented demo; nothing here describes a real agency system, dataset or access process.

!!! example "Deploy this demo"
    Run the governance steps in this order:

    ```bash
    # 1. Deploy the flagships (repeat per flagship id)
    python -m scripts.demo_deploy deploy va-disability-claims-backlog
    python -m scripts.demo_deploy deploy va-claims-document-intelligence
    python -m scripts.demo_deploy deploy va-health-access-wait-times
    python -m scripts.demo_deploy deploy va-community-care
    python -m scripts.demo_deploy deploy va-budget-execution
    ```

    2. **Domain setup** - create the `VA Mission` domain, its six subdomains, and assign each `VA - <Subdomain>` workspace (see [Fabric domain and subdomains](#fabric-domain-and-subdomains)).
    3. **Endorsement** - promote the flagship gold lakehouses and semantic models in the portal (see [Endorsement](#endorsement)).
    4. **Purview** - create the governance domain, data products, glossary terms and access flow (see [Purview Unified Catalog](#purview-unified-catalog-as-the-data-marketplace)).

    **Prerequisites:** the deploy prerequisites in the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), plus Fabric admin (or domain admin) rights for step 2 and Microsoft Purview Data Governance rights for step 4.

## Executive Summary

A showcase of many workspaces is only as useful as the answer to a simple question: how does someone find the right data, know whether to trust it, and ask for access? This page describes how the VA Mission showcase answers that question by applying the **Cloud Scale Analytics (CSA) / data-mesh method natively in Microsoft Fabric and Microsoft Purview**, with no extra platform to run.

The method has four parts, each of which maps to a built-in capability:

1. **Domains.** Fabric organizes workspaces under a domain with subdomains, so ownership follows the mission area rather than the technology.
2. **Endorsement.** Fabric item endorsement tells consumers which gold lakehouses and semantic models are intended for reuse.
3. **Sensitivity labels.** A domain-level default label gives new items a protection baseline.
4. **A marketplace.** The Purview Unified Catalog publishes governed data products with glossary terms, and a request-and-approve flow for access.

Everything below is a method you can follow in your own tenant. Portal steps depend on the rights your tenant grants; this page does not claim screenshots or live results from any particular tenant.

| Attribute | Detail |
|-----------|--------|
| **Fabric domain** | `VA Mission` |
| **Subdomains** | AI Agents, Benefits, Health Access, Health Programs, Memorial, Enterprise |
| **Workspaces** | One `VA - <Subdomain>` workspace per subdomain |
| **Purview governance domain** | `VA Mission` |
| **Data products** | Claims, Health Access, Budget |
| **Glossary terms** | 5 |

---

## How the pieces fit

```mermaid
flowchart TD
    subgraph Purview["Microsoft Purview Unified Catalog"]
        GD["Governance domain: VA Mission"]
        DPC["Data product: Claims"]
        DPH["Data product: Health Access"]
        DPB["Data product: Budget"]
        GD --> DPC
        GD --> DPH
        GD --> DPB
    end

    subgraph Fabric["Microsoft Fabric"]
        FD["Fabric domain: VA Mission"]
        SD["Subdomains: AI Agents, Benefits,<br/>Health Access, Health Programs,<br/>Memorial, Enterprise"]
        WS["Workspaces: VA - subdomain"]
        GOLD["Gold lakehouses and<br/>Direct Lake semantic models"]
        CONS["Data agents and reports"]
        FD --> SD --> WS --> GOLD --> CONS
    end

    DPC -. maps to .-> GOLD
    DPH -. maps to .-> GOLD
    DPB -. maps to .-> GOLD
    GD -. mirrors .-> FD
```

Purview owns the business view (what the data means, who stewards it, how to ask for it). Fabric owns the physical view (which workspace and lakehouse holds it). A data product is the bridge: it points at the gold assets that implement it.

---

## Fabric domain and subdomains

The showcase creates one Fabric domain, `VA Mission`, with six subdomains: **AI Agents**, **Benefits**, **Health Access**, **Health Programs**, **Memorial** and **Enterprise**. Each `VA - <Subdomain>` workspace is assigned to the matching subdomain, so for example `VA - Benefits` sits under the Benefits subdomain.

Setup is idempotent: look up the domain and subdomains by name first, create only what is missing, then assign workspaces. It uses the Fabric admin Domains REST API and requires a **Fabric administrator** (or a **domain admin** for the domain in question).

Create the parent domain:

```http
POST https://api.fabric.microsoft.com/v1/admin/domains
Content-Type: application/json

{
  "displayName": "VA Mission",
  "description": "Synthetic VA mission showcase"
}
```

Create a subdomain by naming the parent domain id returned above:

```http
POST https://api.fabric.microsoft.com/v1/admin/domains
Content-Type: application/json

{
  "displayName": "Benefits",
  "parentDomainId": "<parent-domain-id>"
}
```

Assign workspaces to a subdomain:

```http
POST https://api.fabric.microsoft.com/v1/admin/domains/<subdomain-id>/assignWorkspaces
Content-Type: application/json

{
  "workspacesIds": ["<workspace-id>", "<workspace-id>"]
}
```

Repeat the subdomain call and the assignment call for each of the six subdomains. Running the sequence again is safe because existing domains are found by name and assignment of an already-assigned workspace is a no-op in effect. Placeholders above stand in for ids you read from the API at run time; none are recorded in this repository.

---

## Endorsement

Endorsement tells consumers which items to trust and reuse. The showcase **Promotes** the flagship gold lakehouses and semantic models:

1. Open the item's **settings**.
2. Choose **Endorsement**.
3. Select **Promoted** and apply.

**Certified** is a stronger signal, and it needs two tenant-level prerequisites: certification must be enabled by a Fabric administrator, and an authorized certifier group must be specified. Without both, only Promoted is available, which is why the showcase uses Promoted.

There is **no public REST API to set endorsement**, so this is a portal step. Plan it as a short manual checklist after the flagships are deployed rather than something the deploy script does.

---

## Sensitivity labels

If your tenant publishes sensitivity labels, set a **default label at the domain level**: in the domain's settings, open **Delegated settings**, then **Information protection**, and choose the default label. Items in the domain's workspaces then inherit a protection baseline. Because the showcase data is synthetic, the label is a demonstration of the control, not a classification of real data. If the tenant publishes no labels, skip this step.

---

## Purview Unified Catalog as the data marketplace

Purview Unified Catalog is the marketplace layer: a place to publish curated, governed data products and let consumers discover them and request access. The showcase describes this as a **method**; the portal steps depend on whether your tenant grants you Microsoft Purview Data Governance rights.

### Governance domain

Create a governance domain named `VA Mission`. It mirrors the Fabric domain and holds the data products and glossary terms below.

### Data products

Three data products, each mapped to the gold assets of the flagships that produce it:

| Data product | Flagships | Gold assets come from |
|--------------|-----------|----------------------|
| **Claims** | [Disability Claims Backlog](disability-claims-backlog.md), [Claims Document Intelligence](claims-document-intelligence.md) | Gold lakehouse and semantic model in `VA - Benefits` and `VA - AI Agents` |
| **Health Access** | [Health Access Wait Times](health-access-wait-times.md), [Community Care](community-care.md) | Gold lakehouse and semantic model in `VA - Health Access` |
| **Budget** | [Budget Execution](budget-execution.md) | Gold lakehouse and semantic model in `VA - Enterprise` |

For each data product, add the gold assets as its data assets, name a data product owner, write a short description and intended use, and link the glossary terms that apply.

### Glossary terms

| Term | Definition |
|------|------------|
| **Claim pending days** | The number of days a claim has been open since it was received and not yet decided. |
| **Backlog claim** | A claim that has been pending more than 125 days. |
| **Wait time** | The elapsed days between a request for an appointment and the date care is delivered. |
| **Community care referral** | A referral that sends a patient to a non-VA provider for care instead of an internal facility. |
| **Obligation rate** | Obligations as a share of the available budget, showing how much of the funds have been committed. |

All five are synthetic-demo definitions written for this showcase; they are not official definitions.

### Consumer flow

1. **Discover.** A consumer searches the Unified Catalog and finds a data product such as Claims, with its description, owner, glossary terms and linked assets.
2. **Request access.** The consumer submits an access request on the data product, stating the purpose.
3. **Approve.** The data product owner or designated approver reviews the request and grants it, and the consumer then opens the underlying Fabric item.

---

## Which repo, when

This repo is a **Microsoft Fabric reference** — use it once you've committed to Fabric (the SaaS, Microsoft-managed platform) and want hands-on patterns, tutorials, POC agendas, and governance mappings on F64 capacity.

Its sibling, **[CSA-in-a-Box](https://fgarofalo56.github.io/csa-inabox/)**, is the **Azure-native, build-your-own PaaS/IaaS** alternative: the same Data Mesh + Data Fabric + Data Lakehouse capabilities assembled from Azure services you own and operate — for teams whose environment doesn't offer Fabric (as of December 2026: DoD IL5/IL6 and IC / air-gapped, not announced), or who deliberately don't want SaaS and need full control of the environment. **[CSA Loom](https://fgarofalo56.github.io/csa-inabox/fiab/)** is the productized, Fabric-like console layer over CSA-in-a-Box.

This page is the Fabric-native route to the same method: domains, endorsement and the Purview marketplace without assembling the platform yourself. For US Government tenants, see [Fabric for US Government](../../features/fabric-us-government.md) to check which of these capabilities your cloud offers before you plan the portal steps.

---

## Reset

To tear the governance layer down without touching the data:

1. **Unassign workspaces** from each subdomain (the Domains API `unassignWorkspaces` operation, or the portal).
2. **Delete the six `VA Mission` subdomains.**
3. **Delete the `VA Mission` domain.**
4. In Purview, remove the data products, glossary terms and the `VA Mission` governance domain if you created them.

Endorsement badges disappear when the items themselves are deleted; to clear them earlier, set the items back to **None** in the portal. The flagship workspaces are removed separately with the toolkit's own teardown, as described in the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md).
