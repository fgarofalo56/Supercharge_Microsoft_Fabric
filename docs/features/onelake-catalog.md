---
hero: assets/heroes/features.svg
hero_alt: "Fabric feature — OneLake Catalog - Unified Data Discovery & Governance Hub"
type: feature
---
# 📚 OneLake Catalog - Unified Data Discovery & Governance Hub

<div align="center" markdown>

**Discover, Endorse, and Govern All Fabric Items from a Single Pane**

![Category](https://img.shields.io/badge/Category-Governance-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

---

## 🎯 Overview

OneLake Catalog is Microsoft Fabric's unified data discovery hub that provides a centralized experience for browsing, searching, tagging, endorsing, and governing all items across your Fabric estate. Available as a **Generally Available** feature, OneLake Catalog replaces the fragmented experience of navigating between workspaces, Lakehouses, Warehouses, and semantic models to find the right dataset -- instead offering a single searchable catalog that spans the entire organization's Fabric footprint.

OneLake Catalog sits at the intersection of data discovery and data governance. While data engineers create and curate assets in workspaces, OneLake Catalog makes those assets findable and trustworthy for consumers across the organization. It integrates with Microsoft Purview for sensitivity labeling and classification, supports endorsement workflows for data quality certification, and provides a governance dashboard that gives domain owners visibility into label coverage, endorsement status, and usage patterns.

### Key Capabilities

| Capability | Description |
|-----------|-------------|
| **Full-Text Search** | Search across item names, descriptions, tags, column names, and metadata across all accessible workspaces |
| **Faceted Filtering** | Filter by item type (Lakehouse, Warehouse, Semantic Model, etc.), endorsement status, domain, workspace, and sensitivity label |
| **Endorsement Badges** | Promote items as recommended or certify them as authoritative through approval workflows |
| **Sensitivity Labels** | View and apply Microsoft Purview Information Protection labels to classify data sensitivity |
| **Govern Tab** | Governance insights, recommended actions and admin experiences (capacities, workspaces, configurations) |
| **Secure Tab** | Workspace roles and OneLake security roles across items |
| **Recently Accessed** | Quick access to items you recently opened or queried |
| **Trending Items** | Discover popular items based on workspace-wide usage signals |
| **Lineage Integration** | View upstream and downstream dependencies for any catalog item |
| **Tags and Descriptions** | Add custom tags and rich descriptions to improve discoverability |
| **Search API (Preview)** | Programmatic metadata discovery via `POST /v1/catalog/search` |

### Why OneLake Catalog Matters

| Challenge | OneLake Catalog Solution |
|-----------|------------------------|
| Analysts can't find the right dataset | Full-text search with faceted filtering across all workspaces |
| Duplicate or untrusted copies of data | Endorsement badges distinguish authoritative sources |
| No visibility into data sensitivity | Purview sensitivity labels visible on every item |
| Domain owners lack governance overview | Govern tab with coverage metrics and compliance dashboards |
| Hard to discover related items | Lineage view shows upstream/downstream dependencies |
| Manual data asset documentation | Tags, descriptions, and column-level annotations |

### Where OneLake Catalog Fits

```mermaid
flowchart TB
    subgraph Producers["👤 Data Producers"]
        DE["Data Engineers"]
        DS["Data Scientists"]
        BI["BI Developers"]
    end

    subgraph Catalog["📚 OneLake Catalog"]
        SEARCH["🔍 Search & Discovery"]
        ENDORSE["🏷️ Endorsement"]
        GOVERN["🛡️ Governance"]
        META["📋 Metadata Index"]
    end

    subgraph Items["💾 Fabric Items"]
        LH["🏠 Lakehouses"]
        WH["🏢 Warehouses"]
        SM["📊 Semantic Models"]
        NB["📓 Notebooks"]
        DF["🔄 Dataflows"]
        EH["⚡ Eventhouses"]
    end

    subgraph Consumers["👤 Data Consumers"]
        AN["Analysts"]
        EX["Executives"]
        APP["Applications"]
        AGT["AI Agents"]
    end

    Producers --> Items
    Items --> META
    META --> SEARCH
    META --> ENDORSE
    META --> GOVERN
    SEARCH --> Consumers
    ENDORSE --> Consumers

    style Catalog fill:#6C3483,stroke:#4A235A,color:#fff
    style Items fill:#2471A3,stroke:#1A5276,color:#fff
    style Consumers fill:#27AE60,stroke:#1E8449,color:#fff
    style Producers fill:#E67E22,stroke:#CA6F1E,color:#fff
```

---

## 🏗️ Architecture

OneLake Catalog is a metadata service that indexes all Fabric items across workspaces and domains, providing a queryable discovery layer without duplicating the underlying data. The catalog ingests metadata from each workspace, builds a search index, and exposes it through both the Fabric portal UI and a REST API.

### Component Architecture

```mermaid
flowchart LR
    subgraph Workspaces["🔷 Fabric Workspaces"]
        WS1["Workspace A<br/>Casino Analytics"]
        WS2["Workspace B<br/>Federal Data"]
        WS3["Workspace C<br/>Shared Services"]
    end

    subgraph Indexing["📋 Metadata Indexing"]
        CRAWL["Item Crawler"]
        SCHEMA["Schema Extractor"]
        TAG["Tag Aggregator"]
        LINEAGE["Lineage Builder"]
    end

    subgraph CatalogCore["📚 OneLake Catalog Core"]
        IDX["Search Index"]
        ENDORSE["Endorsement<br/>Registry"]
        LABEL["Sensitivity<br/>Label Store"]
        USAGE["Usage<br/>Analytics"]
    end

    subgraph Integration["🔌 Integrations"]
        PURVIEW["Microsoft Purview<br/>Classification"]
        API["Search API<br/>(Preview)"]
        PORTAL["Fabric Portal<br/>UI"]
    end

    Workspaces --> CRAWL
    CRAWL --> SCHEMA
    CRAWL --> TAG
    CRAWL --> LINEAGE
    SCHEMA --> IDX
    TAG --> IDX
    LINEAGE --> IDX
    IDX --> PORTAL
    IDX --> API
    ENDORSE --> PORTAL
    LABEL <--> PURVIEW

    style Workspaces fill:#2471A3,stroke:#1A5276,color:#fff
    style Indexing fill:#E67E22,stroke:#CA6F1E,color:#fff
    style CatalogCore fill:#6C3483,stroke:#4A235A,color:#fff
    style Integration fill:#27AE60,stroke:#1E8449,color:#fff
```

### Metadata Flow

1. **Item Crawler** continuously monitors Fabric workspaces for new, modified, or deleted items
2. **Schema Extractor** reads table schemas, column names, data types, and descriptions from Lakehouses, Warehouses, and Semantic Models
3. **Tag Aggregator** collects user-defined tags, endorsement status, and sensitivity labels
4. **Lineage Builder** traces data flow relationships from source (Bronze) through transformations (Silver) to consumption (Gold/Reports)
5. **Search Index** consolidates all metadata into a queryable index supporting full-text search and faceted filtering
6. **Endorsement Registry** tracks promotion and certification status with approval audit trails
7. **Usage Analytics** aggregates access patterns for trending items and popularity signals

### Access Control Model

OneLake Catalog respects Fabric workspace permissions. Users only see items in the catalog that they have at least **Viewer** access to in the source workspace.

| Role | Catalog Capability |
|------|-------------------|
| **Viewer** | Search, browse, view descriptions and tags, see endorsement badges |
| **Contributor** | All Viewer capabilities + add/edit tags, descriptions, request endorsement |
| **Member** | All Contributor capabilities + promote items (Promoted badge) |
| **Admin** | All Member capabilities + certify items (Certified badge), manage govern tab |
| **Domain Admin** | Cross-workspace governance dashboard, domain-level endorsement policies |

> 💡 **Tip**: OneLake Catalog does not grant data access. Discovering an item in the catalog does not mean you can query its data. Users must have appropriate permissions on the underlying workspace item (Lakehouse, Warehouse, etc.) to access the actual data.

---

## ⚙️ Discovery Features

### Full-Text Search

OneLake Catalog search covers all indexed metadata including item names, descriptions, tags, table names, column names, and measure definitions.

**Search scope:**

| Metadata Field | Example Search | Indexed |
|---------------|---------------|---------|
| Item name | `slot telemetry` | ✅ |
| Description | `casino floor monitoring` | ✅ |
| Tags | `compliance` | ✅ |
| Table names | `bronze_slot_telemetry` | ✅ |
| Column names | `machine_id` | ✅ |
| Measure names | `Net Win` | ✅ |
| Workspace name | `Casino Analytics` | ✅ |
| Owner/creator | `jdoe@contoso.com` | ✅ |
| Sensitivity label | `Confidential` | ✅ |

**Search operators:**

```
# Basic keyword search
slot telemetry

# Exact phrase
"bronze slot telemetry"

# Filter by item type
slot telemetry type:Lakehouse

# Filter by endorsement
revenue type:SemanticModel endorsed:certified

# Filter by domain
crop production domain:USDA

# Combine filters
compliance type:Lakehouse domain:Casino endorsed:promoted
```

### Faceted Filtering

The catalog UI provides faceted filters on the left panel for interactive refinement:

| Facet | Values |
|-------|--------|
| **Item Type** | Lakehouse, Warehouse, Semantic Model, Notebook, Dataflow, Pipeline, Eventhouse, Report, Dashboard |
| **Endorsement** | None, Promoted, Certified |
| **Sensitivity Label** | Public, General, Confidential, Highly Confidential |
| **Domain** | User-defined domains (e.g., Casino, USDA, SBA, NOAA, EPA, DOI) |
| **Workspace** | All accessible workspaces |
| **Owner** | Item creator or assigned owner |
| **Modified Date** | Last 7 days, 30 days, 90 days, custom range |

### Recently Accessed

The "Recently Accessed" section on the catalog home page shows the last 20 items you opened, queried, or modified. This provides a personal favorites-like experience without requiring explicit bookmarking.

### Trending Items

"Trending Items" surfaces the most-viewed items across workspaces you have access to, based on aggregated usage signals over the past 7 days. This helps new team members discover important datasets organically.

### Lineage View

From any catalog item, click the **Lineage** button to see the full upstream and downstream dependency graph. The lineage view shows:

- **Upstream**: Source systems, ingestion pipelines, Bronze tables, transformations
- **Current item**: Highlighted in the graph
- **Downstream**: Dependent reports, dashboards, notebooks, and derived datasets

```mermaid
flowchart LR
    subgraph Sources["📡 Sources"]
        EH["Event Hub<br/>Slot Telemetry"]
        API["REST API<br/>Player Data"]
    end

    subgraph Bronze["🥉 Bronze"]
        BT["bronze_slot_telemetry"]
        BP["bronze_player_activity"]
    end

    subgraph Silver["🥈 Silver"]
        ST["silver_slot_cleansed"]
        SP["silver_player_validated"]
    end

    subgraph Gold["🥇 Gold"]
        GS["gold_slot_performance"]
        GP["gold_player_kpis"]
    end

    subgraph Consumption["📊 Consumption"]
        SM["Semantic Model<br/>Casino Analytics"]
        RPT["Power BI Report<br/>Floor Dashboard"]
        NB["Notebook<br/>ML Scoring"]
    end

    Sources --> Bronze --> Silver --> Gold --> Consumption
    SM --> RPT

    style Bronze fill:#CD7F32,stroke:#8B5A2B,color:#fff
    style Silver fill:#C0C0C0,stroke:#808080,color:#000
    style Gold fill:#FFD700,stroke:#B8860B,color:#000
    style Consumption fill:#6C3483,stroke:#4A235A,color:#fff
```

---

## 🏷️ Endorsement & Certification

Endorsement is OneLake Catalog's mechanism for signaling data quality and trustworthiness. It replaces ad-hoc naming conventions (e.g., "final_v2_approved") with formal badges that are visible across the entire catalog.

### Endorsement Levels

| Level | Badge | Who Can Apply | Meaning |
|-------|-------|--------------|---------|
| **None** | — | N/A | Default state; item has not been reviewed |
| **Promoted** | 🔵 | Workspace Members | Item is recommended for use by the team; informal endorsement |
| **Certified** | ✅ | Workspace Admins / Domain Admins | Item meets organizational quality standards; formal certification |

### Promotion Workflow

Promotion is a lightweight endorsement that any workspace **Member** can apply. It signals "I recommend this item" without requiring a formal approval process.

```mermaid
sequenceDiagram
    participant DE as Data Engineer
    participant CAT as OneLake Catalog
    participant TEAM as Team Members

    DE->>CAT: Create Lakehouse item
    DE->>CAT: Add description + tags
    DE->>CAT: Set endorsement = "Promoted"
    CAT->>CAT: Display 🔵 Promoted badge
    TEAM->>CAT: Search for "slot telemetry"
    CAT->>TEAM: Return item with Promoted badge
    TEAM->>TEAM: Trust signal: team-recommended

    Note over DE,TEAM: Promotion is instant, no approval needed
```

### Certification Workflow

Certification is a formal endorsement that requires **Admin** privileges and implies organizational review. It is the highest trust signal in the catalog.

```mermaid
sequenceDiagram
    participant DE as Data Engineer
    participant QA as Quality Assurance
    participant ADMIN as Workspace Admin
    participant CAT as OneLake Catalog
    participant ORG as Organization

    DE->>CAT: Request certification
    DE->>QA: Submit quality checklist
    QA->>QA: Validate schema, completeness, accuracy
    QA->>ADMIN: Recommend certification
    ADMIN->>CAT: Set endorsement = "Certified"
    CAT->>CAT: Display ✅ Certified badge
    CAT->>CAT: Record audit trail (who, when, why)
    ORG->>CAT: Search for certified datasets
    CAT->>ORG: Return items with Certified badge

    Note over DE,ORG: Certification implies organizational review
```

### Endorsement Best Practices

| Practice | Description |
|----------|-------------|
| **Gold layer = Certified** | Only certify Gold-layer items that have passed quality validation |
| **Silver layer = Promoted** | Promote Silver-layer items for team use but reserve certification for production |
| **Bronze layer = None** | Leave Bronze items unendorsed; they are raw and not curated |
| **Add descriptions** | Always add a description before endorsing -- explain what the data contains and its refresh schedule |
| **Document quality criteria** | Define what "certified" means for your organization (e.g., passes all Great Expectations suites) |
| **Review quarterly** | Schedule quarterly reviews to ensure certified items still meet quality standards |

### Endorsement Configuration (Admin)

Tenant admins can control endorsement policies at the tenant and domain level:

```
Fabric Admin Portal > Tenant Settings > Content Certification

- Enable certification: ✅
- Certification allowed for: "Specific security groups"
- Security groups: "Data Stewards", "Domain Admins"
- Documentation link: "https://wiki.contoso.com/data-certification-policy"
```

---

## 🛡️ Govern and Secure Tabs

The OneLake catalog has three experiences: **Explore** (find and inspect items), **Govern** (governance health and administration) and **Secure** (workspace roles and OneLake security roles across items). Govern and Secure are GA but roll out by region; if they are not yet available in your region use the Admin portal during the rollout.

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Explore, Govern and Secure experiences (overview) | **GA** | [OneLake catalog overview](https://learn.microsoft.com/fabric/governance/onelake-catalog-overview) | Embedded in Teams, Excel and Copilot Studio; shows only items the user can access |
| Govern tab: governance insights, recommended actions, Govern report | **GA** | [Govern and manage your Fabric data estate](https://learn.microsoft.com/fabric/governance/onelake-catalog-govern) | Rolling out by region; not available when Private Link is active; no cross-tenant or guest users; estate data refreshes daily from admin monitoring storage (up to a day stale); subitems such as tables excluded; viewers of the admin monitoring workspace need Pro unless it is on a capacity |
| Govern: admin experiences (Capacities, Workspaces, Configurations, Azure connections, Workloads, Fabric identities, Branding, Organizational themes) | **GA** | same article | Entries shown depend on your admin roles |
| Secure tab | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Secure your data](https://learn.microsoft.com/fabric/governance/secure-your-data) | Admin or Member sees data per workspace; Contributors and Viewers see only their own access; only OneLake security roles supported |
| Tags | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Tags overview](https://learn.microsoft.com/fabric/governance/tags-overview) | Fabric admin defines tags (these are Fabric item tags, not the Bicep resource tags used elsewhere in this repo) |
| Metadata scanning (scanner APIs) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Metadata scanning overview](https://learn.microsoft.com/fabric/governance/metadata-scanning-overview) | Tenant admin setting required |
| Lineage view | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Lineage](https://learn.microsoft.com/fabric/governance/lineage) | Any workspace role can open it; Viewers do not see data sources; downstream items in other workspaces appear only in impact analysis |
| Impact analysis | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Impact analysis](https://learn.microsoft.com/fabric/governance/impact-analysis) | Needs write permission on the item; inaccessible downstream items show as Limited access |
| Catalog Search REST API | **Public preview** | [Catalog - Search](https://learn.microsoft.com/rest/api/fabric/core/catalog/search) | Delegated scope `Catalog.Read.All`; returns only entries with Read or higher control-plane permission; 50 calls/min (500/min unified platform quota) |

**Verified 2026-12-04.** The overview, Govern and Search API rows were verified against fetched articles; rows marked "per [capability audit](../validation/fabric-capability-audit.md)" were not re-fetched in this lane. Commercial documentation does not establish GCC or FedRAMP availability.

**Hands-on walkthroughs:** [Governance, catalog and policies](../tutorials/capability-refresh/operations/02-governance-catalog-policies/README.md) and [OneLake data security](../tutorials/capability-refresh/operations/03-onelake-data-security/README.md) (created by later lanes of this refresh; links resolve once those tutorials land).

### What Govern provides

- **All data estate** view (tenant-wide) or **My items** view, with **Governance insights**, **Recommended actions** cards (issue, why it matters, how to fix) and a **View more** report with three tabs: manage your data estate, protect/secure/comply (sensitivity label coverage and DLP), and discover/trust/reuse (freshness, curation, descriptions, endorsement, sharing).
- Governance capabilities in one place: Domains, Tags, Endorsement, Metadata scanning, cross-tenant sharing discovery and Policies (see [Fabric Policies and Connection Governance](fabric-policies-and-connection-governance.md)).
- **Administrative experiences**: Capacities, Workspaces, Configurations (tenant settings; see [Tenant Settings Reference](tenant-settings-reference.md)), Azure connections, Workloads, Fabric identities, Branding, Organizational themes. Quick access cards open the Admin monitoring workspace, Manage users and Audit logs. Earlier versions of this page pointed admins to the Admin portal path; the documented path is now **OneLake catalog > Govern > Configurations**.

Do not edit the autogenerated Govern report or its semantic model; copy the report to customize it.

### Secure tab

Review who has access, bulk-add or manage workspace role assignments, and create, edit or delete OneLake security roles across items from one place. See [OneLake Security](onelake-security.md) for the role model.

### Prerequisites and permissions

| Experience | Minimum |
|---|---|
| Explore | Any Fabric user (sees only accessible items) |
| Govern estate view and admin experiences | Fabric admin; domain admins and capacity admins see Domains or Capacities respectively |
| Secure | Workspace Admin or Member to manage data access and roles |
| Search API | `Catalog.Read.All` delegated scope; user, service principal or managed identity |

### Rollback

Governance insights are read-only, so there is nothing to roll back. For Secure tab role changes use the role list to delete or edit the role (see [OneLake Security](onelake-security.md) for rollback guidance). If the Govern report stops refreshing, delete the generated report and semantic model from My workspaces and reopen Govern to regenerate them.

---

## 🔍 Catalog Search REST API (Preview)

The Catalog Search API provides programmatic discovery of catalog entries (items, workspaces and tables) across workspaces. It returns only entries the caller can read, and entries are metadata only: they do not grant access to data.

```http
POST https://api.fabric.microsoft.com/v1/catalog/search

{
  "search": "sales",
  "pageSize": 4,
  "filter": "Type eq 'Report' or Type eq 'Lakehouse' or Type eq 'Workspace' or Type eq 'Table'"
}
```

Notes from the official reference:

- `search` matches display name, workspace display name and description (table entries also match column names and descriptions). Operators: `" "` exact phrase, `*` and `?` wildcards, `&&` require every term.
- `filter` supports `Type` and `WorkspaceId` with `eq`, `ne`, `and`, `or` and parentheses.
- `pageSize` is 1 to 1000 (default 50). A `continuationToken` carries the earlier search, filter and page size and **must not** be combined with `search` or `filter`.
- Entries carry `id`, `type`, `catalogEntryType` (`FabricItem`, `Workspace` or `Object`), `displayName`, `description` and `hierarchy`. They do not carry endorsement, sensitivity label, domain or owner fields; read governance metadata from the owning item.
- Throttling: 50 calls per minute for this API; a `429` response includes a `Retry-After` header.

The earlier request shape on this page (`query`, `filters`, `top`, `orderBy`) and its response example were not documented and were removed, as was the invented MCP tool definition. For MCP-based discovery see [Fabric MCP](fabric-mcp.md) and the official MCP tools reference.

---

## 🎰 Casino Implementation

!!! note "Illustrative scenarios"
    The casino and federal sections below are domain design scenarios for this POC, not official product behavior. Endorsement, sensitivity label and domain steps follow the portal; the earlier API call shapes were replaced by the documented Catalog Search API above.

### Domain Setup for Gaming

Configure the Casino domain to group all gaming-related items in the catalog:

```
Fabric Admin Portal > Domains > New Domain

Name: Casino Gaming
Description: All casino floor analytics, compliance, and player management items
Owners: casino-data-stewards@contoso.com
Workspaces: Casino Analytics, Casino Compliance, Casino Real-Time
```

### Endorsement Strategy for Gaming Items

| Layer | Items | Endorsement | Rationale |
|-------|-------|-------------|-----------|
| **Bronze** | bronze_slot_telemetry, bronze_table_games, bronze_player_activity | None | Raw, unvalidated ingestion |
| **Silver** | silver_slot_cleansed, silver_player_validated, silver_table_games_enriched | Promoted | Team-validated, schema-enforced |
| **Gold** | gold_slot_performance, gold_player_kpis, gold_compliance_ctr, gold_compliance_sar | **Certified** | Production-quality, compliance-approved |
| **Semantic Models** | Casino Floor Analytics, Player 360, Compliance Reporting | **Certified** | Executive-facing, audited |
| **Reports** | Floor Dashboard, Daily Compliance Summary, W-2G Report | **Certified** | Regulatory-facing reports |

### Compliance Dataset Certification Checklist

Before certifying any compliance-related dataset (CTR, SAR, W-2G), the following checks must pass:

| Check | Tool | Criteria |
|-------|------|----------|
| Schema validation | Great Expectations | All required columns present with correct types |
| Completeness | Great Expectations | <0.1% null rate on required fields |
| Threshold accuracy | Unit test | CTR threshold = $10,000 exact; W-2G thresholds by game type |
| PII masking | Manual review | SSN hashed (SHA-256), card numbers masked (last 4 only) |
| Sensitivity label | Purview | "Highly Confidential" label applied |
| Refresh SLA | Data Factory | Updated within 15 minutes of source event |
| Audit trail | Purview | Full lineage from source to Gold documented |

### Casino Catalog Search Examples

```
# Find all compliance-related certified items
compliance type:Lakehouse endorsed:certified domain:Casino

# Find SAR-related notebooks
sar type:Notebook domain:Casino

# Find all items tagged with "regulatory"
tag:regulatory domain:Casino

# Find W-2G reporting datasets
w-2g type:SemanticModel endorsed:certified
```

### Tagging Strategy

Apply consistent tags to improve discoverability:

| Tag | Applied To | Purpose |
|-----|-----------|---------|
| `compliance` | CTR, SAR, W-2G items | Regulatory dataset identification |
| `pii` | Player tables with personal data | Privacy-sensitive data flagging |
| `real-time` | Eventhouse tables, streaming items | Real-time data sources |
| `financial` | Revenue, coin-in/out, jackpot items | Financial data classification |
| `nigc-mics` | Items subject to NIGC MICS standards | Regulatory framework tagging |
| `medallion-bronze` / `silver` / `gold` | Medallion layer items | Architecture layer identification |

---

## 🏛️ Federal Agency Implementation

### Cross-Agency Catalog with Domain Boundaries

Each federal agency operates as a separate domain in OneLake Catalog, providing clear governance boundaries while enabling cross-agency discovery for authorized users.

```mermaid
flowchart TB
    subgraph Catalog["📚 OneLake Catalog"]
        SEARCH["Unified Search"]
    end

    subgraph Domains["📁 Agency Domains"]
        D1["🌾 USDA<br/>Agricultural Data"]
        D2["💼 SBA<br/>Loan Programs"]
        D3["🌀 NOAA<br/>Weather & Climate"]
        D4["🌊 EPA<br/>Environmental"]
        D5["🏔️ DOI<br/>Natural Resources"]
    end

    subgraph SharedItems["🔗 Cross-Agency"]
        GEO["Geospatial<br/>Reference Data"]
        CAL["Calendar<br/>Dimensions"]
        STATE["State/Region<br/>Dimensions"]
    end

    SEARCH --> Domains
    SEARCH --> SharedItems
    D1 -.->|"Shared dims"| SharedItems
    D2 -.->|"Shared dims"| SharedItems
    D3 -.->|"Shared dims"| SharedItems
    D4 -.->|"Shared dims"| SharedItems
    D5 -.->|"Shared dims"| SharedItems

    style Catalog fill:#6C3483,stroke:#4A235A,color:#fff
    style Domains fill:#2471A3,stroke:#1A5276,color:#fff
    style SharedItems fill:#27AE60,stroke:#1E8449,color:#fff
```

### Domain Configuration per Agency

| Domain | Workspaces | Domain Admin | Sensitivity Default |
|--------|-----------|-------------|-------------------|
| **USDA** | USDA Bronze, USDA Silver, USDA Gold, USDA Analytics | usda-data-steward@agency.gov | General (open data) |
| **SBA** | SBA Lending, SBA Analytics | sba-data-steward@agency.gov | Confidential (PII in loan data) |
| **NOAA** | NOAA Observations, NOAA Analytics | noaa-data-steward@agency.gov | Public (open weather data) |
| **EPA** | EPA Compliance, EPA Analytics | epa-data-steward@agency.gov | General (public environmental data) |
| **DOI** | DOI Parks, DOI Analytics | doi-data-steward@agency.gov | General (public visitation data) |

### FISMA Labeling for Federal Data

Federal Information Security Modernization Act (FISMA) requires classification of all federal information systems. Map FISMA impact levels to Purview sensitivity labels:

| FISMA Impact Level | Purview Label | Data Examples |
|-------------------|---------------|---------------|
| **Low** | Public | NOAA weather observations, DOI park boundaries, EPA facility locations |
| **Moderate** | Confidential | SBA loan applicant data, USDA farm subsidy recipients, EPA enforcement actions |
| **High** | Highly Confidential | SBA borrower SSNs, USDA personnel records, EPA criminal investigations |

### Federal Endorsement Policy

```
Agency Data Governance Policy:

1. All Bronze-layer items: No endorsement (raw ingestion, not validated)
2. All Silver-layer items: Promoted (schema-validated, team-reviewed)
3. All Gold-layer items: Certified (quality-checked, compliance-approved)
4. Cross-agency shared dimensions: Certified (approved by data governance board)

Certification Requirements (Federal):
- Data quality score > 95% (Great Expectations suite pass)
- Sensitivity label applied
- FISMA classification documented
- Data dictionary complete
- Lineage documented from source API to Gold table
- Section 508 accessibility compliance for reports
```

### Cross-Agency Discovery Examples

```
# Find all certified crop production data
crop production endorsed:certified domain:USDA

# Find weather data that's publicly shareable
weather type:Lakehouse label:Public domain:NOAA

# Find all loan-related items across agencies
loan type:Lakehouse

# Find EPA enforcement data with proper sensitivity
enforcement endorsed:certified label:Confidential domain:EPA

# Discover shared dimension tables
type:Lakehouse tag:shared-dimension

# Find all items modified in the last 7 days across agencies
modified:last7days type:Lakehouse
```

### Cross-Agency Governance Dashboard

The federal governance dashboard aggregates metrics across all agency domains:

| Agency | Items | Endorsed % | Labeled % | Description % | Health Score |
|--------|-------|-----------|----------|---------------|--------------|
| 🌾 USDA | 42 | 88% | 100% | 92% | 85/100 |
| 💼 SBA | 38 | 82% | 100% | 88% | 78/100 |
| 🌀 NOAA | 35 | 91% | 95% | 90% | 90/100 |
| 🌊 EPA | 40 | 85% | 100% | 87% | 88/100 |
| 🏔️ DOI | 32 | 78% | 92% | 85% | 80/100 |
| **Total** | **187** | **85%** | **97%** | **88%** | **84/100** |

> ⚠️ **Warning**: Cross-agency data sharing must comply with each agency's data sharing agreements (DSAs) and Privacy Impact Assessments (PIAs). OneLake Catalog visibility does not imply authorization to access or combine data across agency boundaries. All cross-agency access must be documented and approved through the federal data governance board.

---

## ⚠️ Limitations

| Limitation | Details |
|---|---|
| Govern availability | Rolls out by region; unavailable when Private Link is active; no cross-tenant or guest-user scenarios |
| Data freshness | Estate insights and recommended actions are built from admin monitoring storage refreshed daily, so they can be up to a day behind |
| Subitems | Tables and other subitems are excluded from Govern insights |
| Search API | Public preview; 50 calls per minute; metadata discovery only |
| Endorsement | Applies to items, not columns; levels are None, Promoted and Certified |
| Multi-cloud cataloging | The catalog covers Fabric items only; use Microsoft Purview for non-Fabric sources |
| Not a data access control | Discovering an item does not grant access to its data; see [OneLake Security](onelake-security.md) |

Statements in earlier versions of this page about a 15-minute indexing delay, a 50-tag-per-item limit and the absence of an endorsement API were not found in the official documentation and were removed.

---

## 📚 References

| Resource | URL |
|----------|-----|
| OneLake Catalog Overview | https://learn.microsoft.com/fabric/governance/onelake-catalog |
| Endorsement and Certification | https://learn.microsoft.com/fabric/governance/endorsement-overview |
| Sensitivity Labels in Fabric | https://learn.microsoft.com/fabric/governance/information-protection |
| Fabric Domains | https://learn.microsoft.com/fabric/governance/domains |
| Microsoft Purview Integration | https://learn.microsoft.com/fabric/governance/use-microsoft-purview-hub |
| OneLake Catalog Search API (Preview) | https://learn.microsoft.com/rest/api/fabric/core/catalog/search |
| Fabric Admin Portal Settings | https://learn.microsoft.com/fabric/admin/admin-center |
| Data Governance Best Practices | https://learn.microsoft.com/fabric/governance/governance-compliance-overview |

---

## 🔗 Related Documents

- [OneLake Security](onelake-security.md) -- Fine-grained access control for items discovered in the catalog
- [Data Mesh Enterprise Patterns](data-mesh-enterprise-patterns.md) -- Domain-based organization that drives catalog structure
- [Data Agents](data-agents.md) -- AI agents that use catalog search for data discovery
- [Fabric IQ](fabric-iq.md) -- Natural language querying that can leverage catalog metadata
- [Fabric Policies and Connection Governance](fabric-policies-and-connection-governance.md) -- Policies surfaced in Govern
- [Tenant Settings Reference](tenant-settings-reference.md) -- Configurations under Govern
- [Fabric Unified Admin Monitoring](fabric-unified-admin-monitoring.md) -- Admin monitoring workspace behind the Govern report
- [External Data Sharing](external-data-sharing.md) -- Cross-tenant sharing discovery
- [Architecture](../architecture.md) -- System architecture overview

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Data Governance, Security, Compliance, Federal Data Stewards
> - **Classification**: Internal
> - **Next Review**: 2026-07-13
