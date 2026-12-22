---
hero: assets/heroes/best-practices.svg
hero_alt: Best practice — Outbound Access Protection (OAP)
type: deep-dive
---
# 🛡️ Outbound Access Protection (OAP)

<div align="center" markdown>

**Prevent Data Exfiltration with Fabric-Native Network Controls**

![Category](https://img.shields.io/badge/Category-Security-red?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-April_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-02` | **Version:** 1.0.0

---

!!! warning "Not available in GCC High"
    Outbound access protection (OAP) is **not supported** in Microsoft Fabric for US Government GCC High (as of December 2026; see [Microsoft Learn](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high)). It **is** available in Commercial Microsoft Fabric, including Commercial Fabric for eligible GCC customers (Azure public regions). See [Microsoft Fabric for US Government](../features/fabric-us-government.md) for the environment comparison.

## 🎯 Overview

Workspace outbound access protection (OAP) is a Microsoft Fabric security feature, generally available for the core workspace setting (support for several item types is still preview, see the status table below), that reduces data exfiltration by controlling which external destinations items in a workspace can connect to. When enabled, OAP blocks all outbound connections by default and administrators allow approved destinations through managed private endpoints (Data Engineering and OneLake) or data connection rules (Data Factory, mirrored databases and other workloads).

For regulated environments -- casino gaming operations subject to NIGC MICS compliance, federal agencies bound by FedRAMP and FISMA, and healthcare workloads under HIPAA -- OAP provides a critical network-layer defense against unauthorized data movement.

> **Why OAP matters for this project:** Casino financial records, federal agency datasets, and healthcare PHI must never leave approved storage boundaries. OAP enforces this at the platform level, independent of user permissions or notebook code.

### Key Capabilities

| Capability | Description |
|------------|-------------|
| **Default-deny outbound** | All external connections blocked until explicitly allowed |
| **Managed private endpoints** | Permit Spark and OneLake access to specific private-link-capable sources, including another workspace in the same tenant |
| **Data connection rules** | Allow specific cloud or gateway connections for Data Factory, mirrored databases and other workloads, at endpoint or workspace granularity |
| **Posture audit** | Admin API lists the network communication policy of every workspace |
| **Workspace-level granularity** | Different rules per workspace for domain isolation |

---

## 🏗️ Architecture

OAP operates as a network policy layer between Fabric workspace workloads and external destinations. Every outbound request is evaluated against the workspace's rule set before the connection is permitted.

```mermaid
flowchart TB
    subgraph Fabric["Microsoft Fabric Workspace"]
        NB[Spark Notebooks]
        PL[Pipelines / Copy Activities]
        DF[Dataflows Gen2]
        SE[Semantic Models]
    end

    subgraph OAP["OAP Rule Engine"]
        RE[Rule Evaluation]
        AL[Allowlist Check]
        LOG[Audit Log]
    end

    subgraph Allowed["✅ Allowed Destinations"]
        ADLS1[ADLS Gen2: stcasinoprod]
        ADLS2[ADLS Gen2: stfederalprod]
        WS2[Fabric Workspace: ws_shared_gold]
    end

    subgraph Blocked["❌ Blocked Destinations"]
        EXT1[Unknown External Storage]
        EXT2[Personal OneDrive]
        EXT3[Unauthorized Cloud Services]
    end

    Fabric --> RE
    RE --> AL
    AL -->|Match| Allowed
    AL -->|No Match| LOG
    LOG --> Blocked

    style Blocked fill:#fee,stroke:#c00
    style Allowed fill:#efe,stroke:#0a0
    style OAP fill:#eef,stroke:#00c
```

### Request Flow

```mermaid
sequenceDiagram
    participant User as Notebook / Pipeline
    participant OAP as OAP Rule Engine
    participant Dest as External Destination
    participant Log as Audit Log

    User->>OAP: Outbound connection request
    OAP->>OAP: Evaluate against workspace rules
    alt Destination is allowlisted
        OAP->>Dest: Allow connection
        Dest-->>User: Data transfer proceeds
        OAP->>Log: Log allowed access
    else Destination not allowlisted
        OAP->>User: Block connection (403)
        OAP->>Log: Log blocked attempt
    end
```

---

## ⚙️ Configuration

### Enabling OAP at Workspace Level

Verified 2026-12-04 against [Workspace outbound access protection overview](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview) and [Set up](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-set-up). An earlier version of this section described an "Admin Portal > Workspaces > Security" toggle, per-storage-account and per-connector allow-list screens, and rule JSON. Those screens and payloads are not documented; the real model is below. OAP is configured **per workspace**, so each domain (casino, federal, healthcare) can have its own posture.

**Prerequisites:** workspace Admin role; the workspace on a purchased **F SKU** (trial and other capacities are not supported); the tenant setting **Configure workspace-level outbound network rules** enabled by a Fabric admin; the `Microsoft.Network` feature re-registered on the subscription; a region where Fabric Data Engineering workloads are supported.

**Step 1: Block outbound public access.** In the workspace, open **Workspace settings > Network Security** and switch **Block outbound public access** to On (or call `PUT https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/networking/communicationPolicy` with `outbound.publicAccessRules.defaultAction` set to `Deny`, sending the `inbound` value too so it is not reset to the default `Allow`). The change can take up to **15 minutes**. Git integration is blocked by default; turn on **Allow Git integration** if the workspace must sync with GitHub or Azure DevOps. A workspace that contains unsupported items cannot enable OAP, and unsupported items cannot be added while it is on.

> ⚠️ **Warning:** Enabling OAP blocks every outbound connection that is not explicitly allowed. Plan the allow list first and try it on a non-production workspace. Turning the tenant setting off disables OAP everywhere.

**Step 2: Allow what the workspace legitimately needs, using the mechanism for the workload.**

| Workload | How to allow outbound access |
|---|---|
| Data Engineering (lakehouses, notebooks, Spark job definitions, environments) and OneLake shortcuts | **Managed private endpoints** to the approved source; to reach another workspace in the same tenant, a managed private endpoint plus the Private Link service on the target workspace |
| Data Factory (Dataflows Gen2 CI/CD, pipelines, copy jobs), mirrored databases, mirrored catalogs, Snowflake database items, Fabric IQ items, Real-Time Intelligence items, Power BI semantic models and interactive reports | **Data connection rules** that allow specific cloud or gateway connections |
| Data Science, Data Warehouse | No allow list; supported items are covered without extra configuration (notebook code is governed by the Data Engineering rules) |

**Step 3: Choose the right granularity.** Some connection types allow specific **workspaces** (Dataflow, Fabric SQL Database, Lakehouse, Warehouse, Notebook, Spark Job Definition, Power BI semantic model). External types such as SQL Server, ADLS Gen2, Azure Blob, Databricks, Snowflake, PostgreSQL, Amazon S3 and Web allow specific **endpoints**. Datamarts, KQL databases, pipelines and copy jobs cannot be limited to individual workspaces.

---

## 📋 Allow-List Mechanisms and Status by Item Type

The earlier "rule types" JSON (`AzureDataLakeStorageGen2`, `FabricWorkspace`, `ExternalConnector`) was not a documented interface and was removed. Status below is from the capability matrix; each row cites the official article. The tenant availability can differ by subfeature, so confirm in the [security feature availability matrix](https://learn.microsoft.com/fabric/security/security-feature-availability) before a demo.

| Scope | Mechanism | Status | Key limitation |
|---|---|---|---|
| Workspace OAP core (block outbound public access, Git toggle) | Communication policy | GA | F SKU; 15 minutes to apply; not in GCC High; the Fabric portal cannot edit data connection rules when private links are on, use the REST API |
| Data connection rules (connectors, gateways, Git access) | Cloud and gateway connection rules | GA for Data Factory and mirrored databases | Get/Set Outbound Cloud Connection Rules and Gateway Rules APIs; not yet available in Qatar Central. The portal section is still labelled "Data connection rules (preview)"; the release tracker's September 2026 GA entry for Eventhouse OAP works through these rules (re-read 2026-12-21) |
| Admin posture API: List Networking Communication Policies | Tenant admin REST API | GA | Needs `Tenant.Read.All`; Fabric admin or service principal |
| Eventstream and Activator (RTI items other than Eventhouse) | Data connection rules | **Public preview** | Eventstream article is titled "(preview)"; same-workspace destinations only; cross-workspace and external destinations blocked; Event Hubs ingestion unaffected; Activator has its own article |
| Eventhouse | Data connection rules | GA per matrix | The Eventhouse-specific article was not fetched when the matrix was built |
| Data agent and Operations agent | Data connection rules | **Public preview** | Operations agent is GA but its OAP support is preview; Power Automate and cross-workspace actions are blocked; a data agent cannot publish to Copilot while OAP is on |
| Mirrored catalogs and Snowflake database items | Data connection rules | **Public preview** | Needs a data connection rule for the catalog connection |
| Data Science (ML experiments and models) | None needed | **Public preview** | Notebook code stays governed by Data Engineering OAP |
| Real-Time Events (Azure, Fabric, business events) | Data connection rules | Public preview | Listed as preview in the overview table |

Coverage rows: `ops-outbound-access-protection-core`, `ops-oap-data-connection-rules`, `ops-oap-list-networking-policies-admin-api`, `ops-oap-realtime-intelligence`, `ops-oap-agents`, `ops-oap-mirrored-catalogs-snowflake`, `ops-oap-data-science`. Walkthrough: [Network isolation and keys](../tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md); feature page: [Network isolation, OAP and keys](../features/network-isolation-oap-and-keys.md).

**Known incompatibilities (per the overview article):** OneLake Diagnostics (select a lakehouse in the same workspace if both are needed), Fabric external data sharing and cross-tenant allow lists; querying Warehouse file paths from notebooks with the `dbo` schema (use the T-SQL option instead); Power BI items other than semantic models and interactive reports.

---

## 🎰 Casino Data Protection

Casino gaming environments handle financial transaction data, player PII, and compliance records (CTR/SAR/W-2G) that must never leave approved storage boundaries.

### Casino OAP Configuration

```mermaid
flowchart LR
    subgraph WS_Casino["ws_casino_prod"]
        NB1[Bronze Ingestion Notebooks]
        NB2[Silver Transform Notebooks]
        NB3[Gold KPI Notebooks]
        PL1[Compliance Pipelines]
    end

    subgraph Allowed_Casino["✅ Allowed"]
        ST1[stcasinoprod - Lakehouse]
        ST2[stcasinoarchive - Long-term]
        WS_Gold[ws_shared_gold - Analytics]
    end

    subgraph Blocked_Casino["❌ Blocked"]
        PD[Personal Drives]
        EXT[External Analytics]
        UNK[Unknown Storage]
    end

    WS_Casino -->|OAP allows| Allowed_Casino
    WS_Casino -->|OAP blocks| Blocked_Casino

    style Blocked_Casino fill:#fee,stroke:#c00
    style Allowed_Casino fill:#efe,stroke:#0a0
```

### Casino Rule Set

| Rule | Destination | Access | Justification |
|------|-------------|--------|---------------|
| Managed private endpoint | `stcasinoprod` | Read/write (set by the storage role, not by OAP) | Primary medallion Lakehouse |
| Managed private endpoint | `stcasinoarchive` | Write | CTR/SAR 5-year retention archive |
| Managed private endpoint + Private Link on target | `ws_shared_gold` | Read | Cross-domain analytics consumption |
| Managed private endpoint + Private Link on target | `ws_casino_staging` | Read/write | Pre-production testing |
| Data connection rule | SQL Server connection (endpoint-scoped) | Cloud connection | Operational database ingestion |
| Data connection rule | Eventhouse (Real-Time Intelligence) | Cloud connection | Real-time floor monitoring |

### Compliance-Specific Protections

**CTR/SAR data isolation:** Currency Transaction Reports and Suspicious Activity Reports contain sensitive financial intelligence. With OAP on and managed private endpoints only to `stcasinoprod` and `stcasinoarchive`, Spark items in the workspace have no allowed path to other storage; verify this with the negative test below rather than assuming it.

```python
# This notebook runs inside ws_casino_prod with OAP enabled.
# Attempting to write CTR data to an unauthorized account would be blocked.

# ✅ Allowed -- writing to approved Lakehouse
df_ctr.write.format("delta").mode("append").save(
    "abfss://gold@stcasinoprod.dfs.core.windows.net/compliance/ctr_reports"
)

# ❌ Blocked by OAP -- connection refused
# df_ctr.write.format("delta").save(
#     "abfss://export@unauthorizedstorage.dfs.core.windows.net/exfil"
# )
```

---

## 🏛️ Federal Data Exfiltration Prevention

Federal agency data carries strict regulatory requirements. Each agency's data must be isolated according to its governing compliance framework.

### Agency Compliance Mapping

| Agency | Compliance Framework | Key Requirement | OAP Enforcement |
|--------|---------------------|-----------------|-----------------|
| **USDA** | FISMA Moderate | Agricultural data sovereignty | Restrict to `stfederalprod` |
| **SBA** | FISMA Moderate | Loan program data protection | Block cross-agency export |
| **NOAA** | FISMA Low/Moderate | Environmental data integrity | Allow public dataset reads |
| **EPA** | FISMA Moderate | Environmental compliance isolation | Restrict export destinations |
| **DOI** | FISMA Moderate | Land/resource data protection | Agency-scoped storage only |

### Federal Multi-Agency Architecture

```mermaid
flowchart TB
    subgraph WS_USDA["ws_federal_usda"]
        U1[USDA Bronze]
        U2[USDA Silver]
        U3[USDA Gold]
    end

    subgraph WS_NOAA["ws_federal_noaa"]
        N1[NOAA Bronze]
        N2[NOAA Silver]
        N3[NOAA Gold]
    end

    subgraph OAP_Rules["OAP Rules"]
        R1[USDA → stfederalprod/usda only]
        R2[NOAA → stfederalprod/noaa only]
        R3[Cross-agency → ws_federal_shared ReadOnly]
    end

    subgraph Shared["ws_federal_shared"]
        SG[Cross-Agency Gold Views]
    end

    WS_USDA -->|scoped write| R1
    WS_NOAA -->|scoped write| R2
    WS_USDA -->|read only| R3
    WS_NOAA -->|read only| R3
    R3 --> Shared
```

### HIPAA Protections (Tribal Healthcare)

Protected Health Information (PHI) in the Tribal Healthcare workspace calls for the strictest posture. This is a design intent, expressed with the documented mechanisms rather than an invented rule file:

| Control | Setting for `ws_tribal_healthcare` |
|---|---|
| Block outbound public access | On (communication policy `outbound` = `Deny`) |
| Managed private endpoints | Only to the one approved storage account and the approved SQL source |
| Data connection rules | Allow only Fabric-native connections the pipelines need; no Web, REST or third-party storage connectors |
| Cross-workspace access | None: no managed private endpoint to other workspaces and no workspace allow-list entries |
| Git integration | Off unless a reviewed repository is required |

> 🔒 **Control, not certification:** With these settings the workspace has no allowed outbound path other than the listed ones, which supports a minimum-necessary design. It does not by itself make a deployment HIPAA compliant, and OAP is not available in GCC High.


### FedRAMP Alignment (DOT/FAA)

For FedRAMP-aligned workloads in **Commercial Fabric** (including Commercial Fabric for GCC customers, which Microsoft describes as FedRAMP High authorized), OAP rules can restrict data flow to approved storage accounts, workspaces and connectors:

- Storage accounts limited to approved, agency-controlled accounts in US regions that meet your data residency requirements
- Cross-workspace connections limited to workspaces in the same tenant boundary
- External connectors restricted to services that hold the authorization your agency requires

!!! warning "Not available in GCC High"
    OAP is not supported in Fabric for US Government GCC High (as of December 2026; see [Microsoft Learn](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high)). GCC High uses US Gov Virginia and US Gov Texas only, and FedRAMP High for GCC High is under assessment. Use other controls there, such as tenant-level Private Link.

---

## 🔒 Multi-Workspace Strategy

The recommended pattern separates workspaces by domain and compliance boundary. Each workspace gets its own OAP rule set, and cross-workspace data sharing requires explicit bilateral approval.

### Workspace Topology

```mermaid
flowchart TB
    subgraph Casino["Casino Domain"]
        WC1[ws_casino_ops]
        WC2[ws_casino_compliance]
        WC3[ws_casino_analytics]
    end

    subgraph Federal["Federal Domain"]
        WF1[ws_federal_usda]
        WF2[ws_federal_noaa]
        WF3[ws_federal_sba]
        WF4[ws_federal_epa]
        WF5[ws_federal_doi]
    end

    subgraph Healthcare["Healthcare Domain"]
        WH1[ws_tribal_healthcare]
    end

    subgraph Shared["Shared Analytics"]
        WS1[ws_shared_gold]
    end

    WC1 <-->|OAP approved| WC2
    WC2 -->|ReadOnly| WC3
    WC3 -->|ReadOnly| WS1

    WF1 -->|ReadOnly| WS1
    WF2 -->|ReadOnly| WS1

    WH1 -.->|❌ No cross-workspace| WS1

    style Healthcare fill:#fee,stroke:#c00
    style Shared fill:#eef,stroke:#00c
```

### OAP Rule Matrix

| Source Workspace (illustrative design) | → `ws_shared_gold` | → Other Domain WS | → External Storage |
|-----------------|--------------------|--------------------|-------------------|
| `ws_casino_ops` | ReadOnly ✅ | Casino domain only ✅ | `stcasinoprod` only ✅ |
| `ws_casino_compliance` | ReadOnly ✅ | `ws_casino_ops` ✅ | `stcasinoprod` + archive ✅ |
| `ws_federal_usda` | ReadOnly ✅ | ❌ Blocked | `stfederalprod/usda` only ✅ |
| `ws_federal_noaa` | ReadOnly ✅ | ❌ Blocked | `stfederalprod/noaa` only ✅ |
| `ws_tribal_healthcare` | ❌ Blocked | ❌ Blocked | `sthealthcareprod` only ✅ |

### Cross-Workspace Access Pattern

An earlier "bilateral approval" pattern with inbound/outbound OAP rules on both workspaces is not documented. The documented pattern for a workspace with OAP on to read another workspace in the same tenant is: create a **managed private endpoint** in the source workspace that points to the target workspace, and enable the **Private Link service on the target workspace** (workspace-level private link). For Dataflows and other Data Factory items, add the target workspace to the connection's **data connection rule** where the connection type supports workspace granularity.

```
Source: ws_casino_analytics (OAP on)
  -> managed private endpoint to ws_shared_gold

Destination: ws_shared_gold
  -> workspace-level private link service enabled
```

---

## 📊 Monitoring & Alerting

An earlier version of this section described a `FabricAuditLogs` table with `Category == "OutboundAccessProtection"`, a field list (`RuleMatched`, `DestinationType`, ...), a Direct Lake dashboard over it and two Data Activator reflexes keyed on that table. No such table or schema is documented, so they were removed rather than left as a query that returns nothing. What is documented and testable:

| Need | Documented approach |
|---|---|
| Posture across the tenant (which workspaces block outbound access, which are open) | Admin API **List Networking Communication Policies** (needs `Tenant.Read.All`; Fabric admin or service principal). Run it on a schedule, store the result in a lakehouse table and alert on drift |
| Proof that the block works for one workspace | Role-negative test: from an item in the OAP workspace, attempt a connection to a destination that is **not** allow-listed (a synthetic public endpoint you control) and confirm it fails; then confirm the allow-listed destination succeeds |
| Who changed the policy | Fabric activity and Microsoft Purview audit entries for workspace network policy changes; confirm the event names in your tenant before building an alert, because this guide does not assert them |
| Capacity or throttling noise misread as a block | Use the Monitor hub run history and the Capacity Metrics app before treating a failure as an OAP block |

Suggested drift alert (design only, not executed in Fabric): store each policy export with a timestamp, compare to the previous export, and notify the security channel when any production workspace changes from `Deny` to `Allow` for outbound. Keep the notification channel and recipients outside this repository.

Walkthrough with a read-only posture assessment: [Network isolation and keys](../tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md).

---

## 🔧 API Management

Earlier versions listed PowerShell cmdlets (`Set-FabricWorkspaceSetting`, `Add-FabricOapRule`, `Get-FabricOapRules`, `Remove-FabricOapRule`), a `/outboundAccessProtection` REST resource and a `Microsoft.Fabric/workspaces/outboundAccessProtection` Bicep resource. None is in the Fabric REST API reference or Learn, so they were removed. Use the documented calls:

| Task | Documented call |
|---|---|
| Enable or disable outbound blocking | `PUT /v1/workspaces/{workspaceId}/networking/communicationPolicy` with `outbound.publicAccessRules.defaultAction` of `Deny` or `Allow` (send `inbound` as well) |
| Read the cloud connection rules | Workspaces - Get Outbound Cloud Connection Rules |
| Read the gateway rules | Workspaces - Get Outbound Gateway Rules |
| Audit all workspaces | Admin - List Networking Communication Policies |
| Managed private endpoints | Managed Private Endpoints REST API (targetFQDNs is supported by the API but not by the portal) |

```python
# Documented shape, not executed in Fabric. Read-only by default; the PUT is shown for reference.
import requests
from azure.identity import DefaultAzureCredential

workspace_id = "<workspace-id>"
token = DefaultAzureCredential().get_token("https://api.fabric.microsoft.com/.default").token
headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
url = f"https://api.fabric.microsoft.com/v1/workspaces/{workspace_id}/networking/communicationPolicy"

# Read the current policy first and keep a copy for rollback.
current = requests.get(url, headers=headers, timeout=30)
current.raise_for_status()

# Block outbound public access; repeat the existing inbound value so it is not reset.
body = {
    "inbound": current.json().get("inbound", {"publicAccessRules": {"defaultAction": "Allow"}}),
    "outbound": {"publicAccessRules": {"defaultAction": "Deny"}},
}
# requests.put(url, json=body, headers=headers, timeout=30).raise_for_status()  # approved change only
```

**Rollback:** PUT the saved policy back (or set outbound `defaultAction` to `Allow`); allow 15 minutes. **Infrastructure as code:** there is no documented Bicep resource for OAP, so keep the PUT in a reviewed script or pipeline step with the saved prior state, and keep the allow list (managed private endpoints, data connection rules) in the same change.

---

## ✅ Rollout, Verification and Rollback Checklist (verified 2026-12-04)

| Phase | Action | Expected result | Rollback |
|---|---|---|---|
| Preflight (read-only) | Confirm F SKU, tenant setting, `Microsoft.Network` registration, supported-items list for the workspace; export the current communication policy | No unsupported items; policy saved | None needed |
| Allow list first | Create the managed private endpoints (Data Engineering, OneLake) and data connection rules (Data Factory, mirrored databases, RTI, agents) the workload needs, with data source admin approval of each endpoint | Endpoints show Approved | Delete the endpoint or rule |
| Enable | Turn on Block outbound public access (or PUT the policy); wait up to 15 minutes | Policy shows outbound `Deny` | PUT the saved policy |
| Positive test | Run the pipeline, notebook or dataflow that uses an allowed destination | Succeeds | Add the missing rule, do not disable OAP |
| Negative test (role- and destination-negative) | From the same item, connect to a destination that is not allowed | Fails; record the error text | None |
| Preview items | For Eventstream, Activator, agents, mirrored catalogs, Data Science: repeat the tests and label results as preview | Behaviour matches the article's stated limits | Move the item to a workspace without OAP |
| Operate | Schedule the admin List Networking Communication Policies export and diff it | Drift reported | Restore policy |

Escalate to the Fabric admin when a rule appears correct but the connection is still blocked after 15 minutes, or when the portal cannot edit data connection rules because private links are on (use the REST APIs).

---

## ⚠️ Limitations

| Limitation | Impact | Workaround |
|-----------|--------|------------|
| **Workspace-level only** | Cannot scope rules to individual items (notebooks, pipelines) within a workspace | Use separate workspaces for different security zones |
| **No IP-based rules** | Cannot allowlist by IP range or VNET | Use Private Endpoints + Managed VNet for network-layer controls |
| **Propagation delay** | The block and rule changes can take up to 15 minutes to take effect | Plan changes during maintenance windows and verify with a negative test |
| **Granularity differs by connection type** | Endpoint granularity for external types, workspace granularity for some Fabric types, none for others (Datamarts, KQL database, pipelines, copy jobs) | Check the connector granularity table in the overview article |
| **Unsupported items** | A workspace with unsupported items cannot enable OAP; unsupported items cannot be added while it is on | Move unsupported items to a workspace without OAP |
| **Private-link portal gap** | The portal cannot configure data connection rules when workspace or tenant private links are enabled | Use the Outbound Cloud/Gateway Rules REST APIs |
| **No user-level exceptions** | OAP applies to all users in the workspace equally | Create separate workspaces for users needing different access |

> 💡 **Best practice:** Combine OAP with Managed Private Endpoints and Microsoft Purview sensitivity labels for defense-in-depth. OAP controls where data can go, Private Endpoints control network paths, and Purview controls what users can see.

---

## 📚 References

| Resource | Link |
|----------|------|
| Workspace outbound access protection overview | [learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview](https://learn.microsoft.com/fabric/security/workspace-outbound-access-protection-overview) |
| Fabric Security Overview | [learn.microsoft.com/fabric/security/security-overview](https://learn.microsoft.com/fabric/security/security-overview) |
| Managed Private Endpoints | [learn.microsoft.com/fabric/security/security-managed-private-endpoints-overview](https://learn.microsoft.com/fabric/security/security-managed-private-endpoints-overview) |
| Microsoft Purview in Fabric | [learn.microsoft.com/fabric/governance/microsoft-purview-fabric](https://learn.microsoft.com/fabric/governance/microsoft-purview-fabric) |
| Fabric REST API - Workspaces | [learn.microsoft.com/rest/api/fabric/core/workspaces](https://learn.microsoft.com/rest/api/fabric/core/workspaces) |
| NIGC MICS Standards | [nigc.gov/commission/mics](https://www.nigc.gov/download/minimum-internal-control-standards-for-class-ii-gaming/) |
| FedRAMP Authorization | [fedramp.gov](https://www.fedramp.gov) |
| HIPAA Security Rule | [hhs.gov/hipaa/for-professionals/security](https://www.hhs.gov/hipaa/for-professionals/security) |
| Data Activator Documentation | [learn.microsoft.com/fabric/data-activator](https://learn.microsoft.com/fabric/data-activator) |

---

> **Next:** [Error Handling & Monitoring](error-handling-monitoring.md) · [Alerting & Data Activator](alerting-data-activator.md) · [Data Governance Deep Dive](data-governance-deep-dive.md)
