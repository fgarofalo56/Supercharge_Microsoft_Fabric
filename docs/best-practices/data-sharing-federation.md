---
hero: assets/heroes/best-practices.svg
hero_alt: "Best practice — Data Sharing & Federation for Microsoft Fabric"
type: deep-dive
---
# 🔗 Data Sharing & Federation for Microsoft Fabric

<div align="center" markdown>

**Cross-Workspace, Cross-Organization, and Cross-Cloud Data Access Patterns**

![Category](https://img.shields.io/badge/Category-Data_Integration-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-10` | **Version:** 1.1.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

---

## 🎯 Overview

Data sharing and federation in Microsoft Fabric enables organizations to provide governed access to data across workspace, organizational, and cloud boundaries without copying data. This guide covers OneLake shortcuts, in-tenant item sharing, cross-tenant OneLake external data sharing, Iceberg endpoint federation, and external catalog integration patterns for casino gaming and federal agency workloads.

!!! tip "Sharing with another organization's Fabric tenant?"
    Read [External Data Sharing: Identity, Acceptance, and Operational Continuity](external-data-sharing-identity-acceptance.md). It covers which identity should create and accept a share, the required permissions, the REST API flow, and a Lab validation runbook.

### Sharing vs. Federation vs. Copying

| Approach | Data Movement | Governance | Latency | Cost |
|----------|--------------|------------|---------|------|
| **OneLake Shortcuts** | None (zero-copy) | Source workspace controls access | Real-time | Lowest |
| **Item sharing (in-tenant)** | None | Item permissions granted to users or groups in your tenant (or B2B guests) | Real-time | Low |
| **OneLake external data sharing (cross-tenant)** | None (in-place, read-only shortcut in the consumer tenant) | Provider controls the share. **Consumer tenant governs access after acceptance** | Live | Low |
| **Iceberg Endpoint** | None (external read) | External catalog governs | Near-real-time | Low |
| **Copy Activity** | Full copy | Consumer owns copy | Batch latency | Highest |
| **Mirroring** | CDC replication | Source changes propagate | Near-real-time | Medium |

### Decision Framework

```mermaid
flowchart TB
    Q1{"Is the consumer<br/>inside your Fabric tenant?"}
    Q1 -->|Yes| Q2{"Same workspace?"}
    Q1 -->|No| Q0{"Does the consumer have<br/>its own Fabric tenant,<br/>and is read-only enough?"}

    Q2 -->|Yes| A1["Direct table reference<br/>No sharing needed"]
    Q2 -->|No| A2["OneLake Shortcut<br/>or item sharing"]

    Q0 -->|Yes| A0["OneLake external data sharing<br/>read-only shortcut in their lakehouse"]
    Q0 -->|No| Q3{"Can they read<br/>Iceberg/Delta?"}

    Q3 -->|Yes| A3["OneLake Iceberg endpoint<br/>or Delta Sharing via an<br/>external provider"]
    Q3 -->|No| A4["Copy Activity<br/>or REST API export"]

    style Q1 fill:#6C3483,stroke:#333,color:#fff
    style Q0 fill:#6C3483,stroke:#333,color:#fff
    style Q2 fill:#2471A3,stroke:#333,color:#fff
    style Q3 fill:#E67E22,stroke:#333,color:#fff
    style A0 fill:#27AE60,stroke:#333,color:#fff
    style A1 fill:#27AE60,stroke:#333,color:#fff
    style A2 fill:#27AE60,stroke:#333,color:#fff
    style A3 fill:#27AE60,stroke:#333,color:#fff
    style A4 fill:#27AE60,stroke:#333,color:#fff
```

The external-sharing branch is described in [External data sharing overview](https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-overview): the share is in-place and read-only, and it lands as a shortcut in a consumer **lakehouse**. Its release stage is currently unconfirmed; see the [feature page](../features/external-data-sharing.md).

---

## 🏗️ Architecture

### End-to-End Data Sharing Architecture

```mermaid
flowchart LR
    subgraph Publishers["Data Publishers"]
        P1["Casino Property<br/>Workspace"]
        P2["Federal Agency<br/>Workspace"]
        P3["External Partner<br/>Snowflake / Databricks"]
    end

    subgraph Sharing["Sharing Mechanisms"]
        S1["OneLake<br/>Shortcuts"]
        S2["OneLake external<br/>data sharing"]
        S3["Iceberg<br/>Endpoint"]
    end

    subgraph Consumers["Data Consumers"]
        C1["Corporate Analytics<br/>Workspace"]
        C2["Gaming Commission<br/>External"]
        C3["Cross-Agency<br/>Dashboard"]
        C4["Iceberg REST clients<br/>Snowflake / PyIceberg"]
    end

    P1 -->|Internal| S1
    P1 -->|Regulated| S2
    P2 -->|Internal| S1
    P2 -->|External| S3
    P3 -->|Inbound| S1

    S1 --> C1
    S1 --> C3
    S2 --> C2
    S3 --> C4

    style Publishers fill:#6C3483,stroke:#333,color:#fff
    style Sharing fill:#2471A3,stroke:#333,color:#fff
    style Consumers fill:#27AE60,stroke:#333,color:#fff
```

### Sharing Layer Components

| Component | Role | Scope |
|-----------|------|-------|
| **OneLake** | Unified storage layer for all Fabric items | Tenant-wide |
| **Shortcuts** | Virtual pointers to data in OneLake or external storage | Workspace-to-workspace, external clouds |
| **Item sharing** | Grant item permissions (Read, Read all, Build…) without a workspace role | Within the tenant (including B2B guests) |
| **OneLake external data sharing** | In-place, read-only share of tables or folders to another Fabric tenant | Cross-tenant only |
| **Iceberg Endpoint** | Open table format endpoint for external consumers | Cross-platform federation |
| **SQL Analytics Endpoint** | T-SQL read access to Lakehouse tables | BI tools, reporting |

---

## 🔗 Shortcut Patterns

### Shortcut Types

| Shortcut Type | Source | Target | Data Movement | Authentication |
|--------------|--------|--------|---------------|----------------|
| **Internal (OneLake)** | Another Lakehouse in the same tenant | Current Lakehouse | None | Workspace RBAC |
| **ADLS Gen2** | Azure Data Lake Storage Gen2 | Current Lakehouse | None | Service principal or Workspace identity |
| **Amazon S3** | AWS S3 bucket | Current Lakehouse | None | IAM access key |
| **Google Cloud Storage** | GCS bucket | Current Lakehouse | None | Service account key |
| **Dataverse** | Dataverse tables | Current Lakehouse | None | Entra ID |

### Pattern 1: Internal OneLake Shortcut

Share Gold-layer tables from a tenant workspace to a corporate analytics workspace without copying data.

```mermaid
flowchart LR
    subgraph Source["Source: ws-casino-vegas"]
        G1["lh_gold_vegas<br/>📊 slot_performance_daily<br/>📊 revenue_by_denom<br/>📊 player_ltv"]
    end

    subgraph Target["Target: ws-casino-corporate"]
        SC["lh_gold_corporate<br/>🔗 vegas/slot_performance_daily<br/>🔗 vegas/revenue_by_denom<br/>🔗 vegas/player_ltv"]
    end

    G1 -.->|OneLake Shortcut| SC

    style Source fill:#6C3483,stroke:#333,color:#fff
    style Target fill:#27AE60,stroke:#333,color:#fff
```

**Creating an internal shortcut (REST API):**

```python
import requests

def create_internal_shortcut(
    target_workspace_id: str,
    target_lakehouse_id: str,
    shortcut_name: str,
    source_workspace_id: str,
    source_lakehouse_id: str,
    source_table_path: str,
    headers: dict
) -> dict:
    """Create an internal OneLake shortcut."""
    url = (
        f"https://api.fabric.microsoft.com/v1"
        f"/workspaces/{target_workspace_id}"
        f"/items/{target_lakehouse_id}"
        f"/shortcuts"
    )

    payload = {
        "name": shortcut_name,
        "path": "Tables",
        "target": {
            "oneLake": {
                "workspaceId": source_workspace_id,
                "itemId": source_lakehouse_id,
                "path": f"Tables/{source_table_path}"
            }
        }
    }

    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()

# Example: Share Vegas Gold tables to Corporate workspace
create_internal_shortcut(
    target_workspace_id="ws-casino-corporate-id",
    target_lakehouse_id="lh-gold-corporate-id",
    shortcut_name="vegas_slot_performance_daily",
    source_workspace_id="ws-casino-vegas-id",
    source_lakehouse_id="lh-gold-vegas-id",
    source_table_path="slot_performance_daily",
    headers=get_auth_headers()
)
```

### Pattern 2: ADLS Gen2 Shortcut

Read data from an external Azure Data Lake Storage account without copying.

```python
def create_adls_shortcut(
    workspace_id: str,
    lakehouse_id: str,
    shortcut_name: str,
    adls_account: str,
    container: str,
    path: str,
    connection_id: str,
    headers: dict
) -> dict:
    """Create an ADLS Gen2 shortcut."""
    url = (
        f"https://api.fabric.microsoft.com/v1"
        f"/workspaces/{workspace_id}"
        f"/items/{lakehouse_id}"
        f"/shortcuts"
    )

    payload = {
        "name": shortcut_name,
        "path": "Tables",
        "target": {
            "adlsGen2": {
                "location": f"https://{adls_account}.dfs.core.windows.net",
                "subpath": f"/{container}/{path}",
                "connectionId": connection_id
            }
        }
    }

    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()

# Example: Shortcut to USDA open data in ADLS
create_adls_shortcut(
    workspace_id="ws-federal-usda-id",
    lakehouse_id="lh-bronze-usda-id",
    shortcut_name="usda_crop_production_raw",
    adls_account="stfederalopendata",
    container="usda",
    path="crop_production/delta",
    connection_id="conn-usda-adls-id",
    headers=get_auth_headers()
)
```

### Pattern 3: Cross-Cloud Shortcuts (S3 / GCS)

```python
# Amazon S3 shortcut for external partner data
def create_s3_shortcut(
    workspace_id: str,
    lakehouse_id: str,
    shortcut_name: str,
    s3_bucket: str,
    s3_path: str,
    connection_id: str,
    headers: dict
) -> dict:
    """Create an S3 shortcut."""
    payload = {
        "name": shortcut_name,
        "path": "Tables",
        "target": {
            "amazonS3": {
                "location": f"https://{s3_bucket}.s3.amazonaws.com",
                "subpath": f"/{s3_path}",
                "connectionId": connection_id
            }
        }
    }

    url = (
        f"https://api.fabric.microsoft.com/v1"
        f"/workspaces/{workspace_id}"
        f"/items/{lakehouse_id}"
        f"/shortcuts"
    )

    response = requests.post(url, headers=headers, json=payload)
    response.raise_for_status()
    return response.json()

# Example: Shortcut to partner gaming data in S3
create_s3_shortcut(
    workspace_id="ws-casino-vegas-id",
    lakehouse_id="lh-bronze-vegas-id",
    shortcut_name="partner_loyalty_data",
    s3_bucket="partner-gaming-data-prod",
    s3_path="loyalty/delta",
    connection_id="conn-partner-s3-id",
    headers=get_auth_headers()
)
```

> **💡 Tip:** Cross-cloud shortcuts (S3, GCS) incur cloud egress charges from the source cloud provider. Factor this into your cost model for high-volume data access patterns.

### Shortcut Transformation Pattern

Shortcuts point to raw data, but consumers need transformed views. Combine shortcuts with PySpark notebooks for "shortcut transformations."

```python
# Databricks notebook source
# MAGIC %md
# MAGIC # Shortcut Transformation: USDA Crop Production
# MAGIC Read from ADLS shortcut, transform, write to Silver Lakehouse

# Read from shortcut (Bronze)
raw_df = spark.read.format("delta").table("bronze.usda_crop_production_raw")

# Transform
silver_df = (
    raw_df
    .filter(F.col("year") >= 2020)
    .withColumn("yield_per_acre", F.col("production") / F.col("area_harvested"))
    .withColumn("_ingested_at", F.current_timestamp())
    .dropDuplicates(["state_fips", "commodity_code", "year"])
)

# Write to Silver (not a shortcut — actual Delta table)
silver_df.write.format("delta").mode("overwrite").saveAsTable("silver.usda_crop_production")
```

---

## 📤 Item Sharing and External Data Sharing { #item-sharing-and-external-data-sharing }

Fabric has two different "share" mechanisms. Don't mix them up.

- **Item sharing** grants item permissions to people or groups **in your tenant**, including Entra B2B guests, without giving them a workspace role ([Share items in Microsoft Fabric](https://learn.microsoft.com/en-us/fabric/fundamentals/share-items)).
- **OneLake external data sharing** shares tables or folders **in place** with a user or service principal in **another Fabric tenant**. Accepting the share creates a **read-only** shortcut in a lakehouse in the consumer tenant ([External data sharing overview](https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-overview)). This replaces the earlier "cross-tenant: future support planned" note on this page.

### Comparison { #sharing-mechanisms-comparison }

| Feature | Internal OneLake shortcut | Item sharing (in-tenant) | OneLake external data sharing (cross-tenant) |
|---------|---------------------------|--------------------------|----------------------------------------------|
| **Boundary** | Same tenant (or external storage) | Same tenant, including B2B guests | Another Fabric tenant only. Share links don't work for users in the creating tenant |
| **Mechanism** | Virtual pointer in OneLake | Item permissions on the item | Invitation that the consumer accepts, which creates a shortcut in a consumer lakehouse |
| **What the consumer can do** | Whatever their own permissions on the target allow | Depends on the permissions granted: Read, Edit, Share, Read all (SQL endpoint), Read all (Apache Spark), Build, Execute | **Read-only**. No write-back to the provider |
| **Who can create it** | Users with access to the target | Users with Share (Reshare) permission | Users or service principals with **Read + Reshare** on the item, within the *External data sharing* tenant setting |
| **Recipient types** | n/a | Users, groups, B2B guests | `User` (UPN) or `ServicePrincipal` (object ID + tenant ID) through the API. **Not groups** |
| **Governance after sharing** | Source item security | Your tenant's controls | **The consumer tenant's controls.** Provider labels, DLP and similar controls are not enforced in the consumer tenant |

Sources: [share-items](https://learn.microsoft.com/en-us/fabric/fundamentals/share-items), [external data sharing overview](https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-overview), [Create External Data Share API](https://learn.microsoft.com/en-us/rest/api/fabric/core/external-data-shares-provider/create-external-data-share).

### Creating an External Data Share { #creating-an-external-data-share }

An earlier version of this page showed a `POST …/items/{itemId}/shares` call with a `targetWorkspace` and Read/ReadAll/Write permissions. **That API is not documented and has been removed.** The documented endpoints are:

| Step | Tenant | Endpoint |
|------|--------|----------|
| Create | Provider | `POST /v1/workspaces/{workspaceId}/items/{itemId}/externalDataShares` |
| Read invitation details | Consumer | `GET /v1/externalDataShares/invitations/{invitationId}?providerTenantId={providerTenantId}` |
| Accept into a lakehouse | Consumer | `POST /v1/externalDataShares/invitations/{invitationId}/accept` |
| List / revoke | Provider | `GET …/externalDataShares`, `POST …/externalDataShares/{externalDataShareId}/revoke` |

For payloads, provider and consumer authentication contexts, and the question of which identity should accept, see the [API implementation outline](external-data-sharing-identity-acceptance.md#api-outline) in the dedicated guide.

### External Share Lifecycle { #external-share-lifecycle }

```mermaid
flowchart LR
    C["Create<br/>Provider: tables or folders<br/>(Read + Reshare)"] --> A["Accept within 90 days<br/>Consumer picks a lakehouse<br/>(Write on lakehouse)"]
    A --> U["Use<br/>Read-only shortcut<br/>Spark / SQL / Power BI"]
    U --> M["Monitor<br/>Share status + data freshness"]
    M --> R["Revoke<br/>Irreversible: re-create<br/>and rebuild if needed"]

    style C fill:#6C3483,stroke:#333,color:#fff
    style A fill:#2471A3,stroke:#333,color:#fff
    style U fill:#27AE60,stroke:#333,color:#fff
    style M fill:#E67E22,stroke:#333,color:#fff
    style R fill:#6C3483,stroke:#333,color:#fff
```

Revoking "completely and irreversibly severs all access", and a revoked share can't be restored ([Manage external data shares](https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-manage)). Treat revocation as a change-controlled event agreed with the consumer.

### Permission Scoping { #permission-scoping }

External data shares have no permission levels to choose from: access is **read-only**. Least privilege comes from **what** you share:

- Share a curated set of tables or folders (up to 100 paths per share), not a whole lakehouse.
- Build purpose-specific tables that contain only the columns and rows the consumer needs. A share includes everything under each shared path.
- Keep separate shares for separate consumers, so you can revoke one without affecting the others.

> **⚠️ Important:** If the consumer needs to send data back, that requires a second share in the opposite direction, or a separate integration. An external share never grants write access to the provider's data.

---

## 🌐 External Federation

### Iceberg Endpoint

OneLake hosts an Iceberg REST Catalog (IRC) on the OneLake table API endpoint. External engines use it to discover and read Lakehouse tables without copying them ([OneLake Iceberg metadata API](https://learn.microsoft.com/en-us/fabric/onelake/table-apis/iceberg-table-apis-overview)).

- **Delta tables are read through virtual Iceberg metadata.** A tenant or workspace admin must enable *automatic Delta Lake to Iceberg metadata conversion* first. That metadata is read-only: Iceberg clients can't commit to a Delta table. Conversion handles Parquet data only, needs fewer than 5,000 commits on the source table, and lags writes by 5 seconds to 2 minutes ([Use Iceberg tables with OneLake](https://learn.microsoft.com/en-us/fabric/onelake/onelake-iceberg-tables#limitations-and-considerations)).
- **Native Iceberg tables** created through the catalog accept writes and commits.

```mermaid
flowchart LR
    subgraph Fabric["Microsoft Fabric"]
        LH["Lakehouse<br/>Delta tables"]
        VIR["Virtual Iceberg metadata<br/>(conversion enabled)"]
        IRC["Iceberg REST Catalog<br/>onelake.table.fabric.microsoft.com/iceberg"]
    end

    subgraph External["External consumers"]
        SNO["Snowflake<br/>catalog-linked database"]
        PYI["PyIceberg / DuckDB"]
        OTH["Other IRC clients<br/>(no Learn sample)"]
    end

    LH --> VIR --> IRC
    IRC --> SNO
    IRC --> PYI
    IRC --> OTH

    style Fabric fill:#6C3483,stroke:#333,color:#fff
    style External fill:#27AE60,stroke:#333,color:#fff
```

**Connection values:**

```
Catalog base URL: https://onelake.table.fabric.microsoft.com/iceberg
Warehouse:        <WorkspaceID>/<LakehouseID>
                  (or MyWorkspace/MyLakehouse.Lakehouse when neither name has special characters)
First call:       GET <BaseUrl>/v1/config?warehouse=<Warehouse>  -> returns the prefix for later calls
Namespace:        the lakehouse schema (a fixed "dbo" when the lakehouse isn't schema-enabled)
Token:            Microsoft Entra ID, scope https://storage.azure.com/.default
```

`https://onelake.dfs.fabric.microsoft.com/...` is OneLake's ADLS-compatible storage path, where the table files live. It is **not** a catalog endpoint. An earlier version of this page used it as the Iceberg endpoint, in a Databricks `spark.read.format("iceberg").load(...)` example and as a Snowflake `CATALOG_URI`. Those examples are removed.

**Reading from Snowflake.** Create a `CATALOG_SOURCE = ICEBERG_REST` catalog integration with `CATALOG_URI = 'https://onelake.table.fabric.microsoft.com/iceberg'`, `CATALOG_NAME = '<WorkspaceID>/<LakehouseID>'`, vended credentials and OAuth client credentials. Then create a catalog-linked database on it and query `"dbo"."<table>"`. The full statement, taken from the Learn sample, is in [Direction 2: Fabric tables readable by Snowflake](../features/onelake-iceberg-interop.md#direction-2-fabric-tables-readable-by-snowflake). Before you run it:

- enable the tenant settings that let service principals call Fabric APIs and let apps outside Fabric reach OneLake ([Snowflake prerequisites](https://learn.microsoft.com/en-us/fabric/onelake/onelake-iceberg-snowflake#prerequisite));
- grant the service principal read access to the lakehouse;
- check networking: Snowflake reaches OneLake over the public network and doesn't support workspaces behind private link.

The statement follows Microsoft's sample. This repo hasn't run it.

**Reading from Python.** See the [PyIceberg example](../features/onelake-iceberg-interop.md#python-example-from-the-official-quickstart-pyiceberg). Learn also publishes a DuckDB sample ([Iceberg table API samples](https://learn.microsoft.com/en-us/fabric/onelake/table-apis/iceberg-table-apis-get-started#client-quickstart-examples)). Both use vended credentials. OneLake returns HTTPS credential prefixes but ABFS table locations, so clients must map one to the other.

### External Catalog Integration

| Client | Documented on Microsoft Learn | Integration method | Authentication |
|--------|------------------------------|--------------------|----------------|
| **Snowflake** | Yes: IRC sample, plus an object-store route for one table | `ICEBERG_REST` catalog integration and catalog-linked database; or an external volume with an `OBJECT_STORE` catalog pointed at one table's `metadata.json` | OAuth client credentials (service principal) |
| **PyIceberg** | Yes: IRC sample | REST catalog with vended credentials | Microsoft Entra token |
| **DuckDB** | Yes: IRC sample | `iceberg` extension, `ATTACH ... TYPE ICEBERG` | Microsoft Entra token |
| **Spark, Trino and other IRC clients** | No sample | Same base URL, warehouse and bearer token | Microsoft Entra token. Not tested by this repo; confirm the client supports the OneLake credential-prefix mapping |

An earlier version of this table listed AWS Glue and Apache Hive Metastore integrations. Learn documents neither, so they're removed.

### Delta Sharing (Outbound)

[Delta Sharing](https://delta.io/sharing/) is an open protocol: a sharing **server** gives recipients short-lived access to Delta tables, and recipients authenticate with a bearer token or OIDC federation. Databricks now calls it **OpenSharing**.

**Fabric doesn't include a Delta Sharing server.** No Microsoft Learn page describes creating Delta Sharing shares, recipients or tokens in Fabric. The Fabric [Delta Lake overview](https://learn.microsoft.com/en-us/fabric/fundamentals/delta-lake-overview) mentions the protocol only as part of the Delta ecosystem. An earlier version of this page showed a Python dictionary that claimed to configure a Fabric-native Delta Sharing provider, with `sharing_type`, recipients and token lifetimes. **No such Fabric configuration exists, so it has been removed.** Those settings belong to an Azure Databricks Unity Catalog provider.

To get Fabric data to a partner who uses Delta Sharing, another system has to act as the provider:

| Option | How it works | Caveats |
|--------|--------------|---------|
| **Azure Databricks as the provider** | Share the OneLake-stored Delta tables from a Unity Catalog-enabled workspace through [OpenSharing](https://learn.microsoft.com/en-us/azure/databricks/opensharing/), either as open sharing (bearer token or OIDC) or Databricks-to-Databricks | Pre-signed URL access doesn't support Delta tables stored in OneLake. Share them `WITH HISTORY` and without a partition filter so recipients read them with cloud tokens. Open recipients also need a client that supports directory-based access ([cloud token eligibility](https://learn.microsoft.com/en-us/azure/databricks/opensharing/create-share#cloud-token-eligibility)). Shares, recipients and audit then live in Unity Catalog, not Fabric |
| **Self-hosted open-source server** | Run the [open-source reference server](https://github.com/delta-io/delta-sharing) against the tables' OneLake paths | Not covered by Microsoft documentation, and this repo hasn't tested it against OneLake. You own the hosting, authentication to OneLake, tokens, patching and auditing |

If the partner doesn't specifically need Delta Sharing, a Fabric-native route is usually simpler:

- **OneLake external data sharing**, when the partner has its own Fabric tenant and read-only access is enough. See [Item Sharing and External Data Sharing](#item-sharing-and-external-data-sharing).
- **The OneLake table APIs** at `https://onelake.table.fabric.microsoft.com`, for engines that can authenticate with Microsoft Entra ID. They comprise an [Iceberg REST catalog](https://learn.microsoft.com/en-us/fabric/onelake/table-apis/iceberg-table-apis-overview) and a [Delta metadata API](https://learn.microsoft.com/en-us/fabric/onelake/table-apis/delta-table-apis-overview). The Delta API is Unity Catalog API-compatible and supports metadata reads only.
- **A copy** (Copy job or pipeline) to storage the partner controls, when neither of the above fits.

---

## 🔒 Security & Governance

### Data Sharing Security Model

```mermaid
flowchart TB
    subgraph Governance["Governance Layer"]
        SL["Sensitivity Labels<br/>Confidential | Internal | Public"]
        PV["Purview Policies<br/>Auto-classification"]
        AU["Audit Log<br/>Access tracking"]
    end

    subgraph Sharing["Sharing Controls"]
        RBAC["Workspace RBAC<br/>Admin | Member | Viewer"]
        RLS["Row-Level Security<br/>Tenant filtering"]
        OLS["OneLake Security<br/>Folder-level ACLs"]
        CLS["Column-Level Security<br/>Mask sensitive fields"]
    end

    subgraph Data["Shared Data"]
        PUB["Public Tables<br/>🌐 Open data"]
        INT["Internal Tables<br/>🔒 Cross-workspace"]
        CONF["Confidential Tables<br/>🔐 Restricted access"]
    end

    Governance --> Sharing
    Sharing --> Data

    style Governance fill:#6C3483,stroke:#333,color:#fff
    style Sharing fill:#2471A3,stroke:#333,color:#fff
    style Data fill:#27AE60,stroke:#333,color:#fff
```

!!! warning "These controls stop at your tenant boundary"
    The controls above apply **inside the tenant that defines them**. For OneLake external data sharing, Microsoft states that "governance controls from the provider tenant don't automatically transfer to or execute within the consumer tenant". Label visibility, label inheritance, export encryption and similar Purview Information Protection and DLP behaviours "aren't enforced in the consumer tenant". The consumer "can grant access to the data to anyone, even guest users from outside the consumer's organization" ([security considerations](https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-overview#security-considerations)). Provider-side RLS, CLS, OLS and dynamic data masking are not documented as applying to data read through an external share either, so assume they don't. Share only pre-minimized data, and contract for consumer-side governance. See [regulated-data safeguards](external-data-sharing-identity-acceptance.md#regulated-safeguards).

### Sensitivity Label Enforcement

| Label | Sharing Allowed | External Sharing | Iceberg Endpoint |
|-------|----------------|-----------------|-----------------|
| **Public** | ✅ Any workspace | ✅ Allowed | ✅ Enabled |
| **Internal** | ✅ Same domain only | ❌ Blocked | ⚠️ Requires approval |
| **Confidential** | ⚠️ Named workspaces only | ❌ Blocked | ❌ Disabled |
| **Highly Confidential** | ❌ No sharing | ❌ Blocked | ❌ Disabled |

This table is an **example organizational policy**, not built-in product behaviour. For OneLake external data sharing, the **Allow external data sharing** Fabric policy can enforce the "External Sharing" column, because its rules can match on the item's sensitivity label, the workspace, the sharer's groups and the recipient's email domain ([Fabric policy](https://learn.microsoft.com/en-us/fabric/governance/fabric-policies-external-data-sharing)). The label governs whether a share can be **created**. It does not travel with the data into the consumer tenant.

### Data Masking for Shared Data

```sql
-- Dynamic data masking on shared tables
-- Consumer sees masked PII, publisher sees full data

CREATE TABLE dbo.shared_player_profiles (
    player_id       INT             NOT NULL,
    first_name      VARCHAR(50)     MASKED WITH (FUNCTION = 'partial(1, "XXX", 0)'),
    last_name       VARCHAR(50)     MASKED WITH (FUNCTION = 'partial(1, "XXX", 0)'),
    email           VARCHAR(100)    MASKED WITH (FUNCTION = 'email()'),
    ssn_hash        VARCHAR(64)     MASKED WITH (FUNCTION = 'default()'),
    tier_status     VARCHAR(20),    -- Not masked: safe to share
    lifetime_value  DECIMAL(12,2)   -- Not masked: aggregate metric
);

-- Grant unmask to specific principals
GRANT UNMASK ON dbo.shared_player_profiles TO [sg-casino-compliance-officers];
```

> **Scope:** dynamic data masking is enforced by the SQL engine for queries through the warehouse or SQL analytics endpoint, inside your tenant. Don't rely on it for data that leaves through OneLake external data sharing. Physically exclude or tokenize the sensitive columns in the table you share.

---

## 🎰 Casino Industry Sharing

### Scenario: Multi-Property Revenue Sharing with Gaming Commission

A multi-property casino operator must share regulated compliance data with the state gaming commission while sharing operational KPIs with corporate headquarters.

```mermaid
flowchart TB
    subgraph Properties["Casino Properties"]
        V["ws-casino-vegas<br/>🎰 Full operational data"]
        A["ws-casino-atlantic<br/>🎰 Full operational data"]
    end

    subgraph Corporate["Corporate HQ"]
        C["ws-casino-corporate<br/>📊 Aggregated KPIs only"]
    end

    subgraph Commission["Gaming Commission"]
        GC["ws-gaming-commission<br/>📋 CTR + SAR + W-2G only"]
    end

    V -->|"Gold shortcuts<br/>(revenue, player KPIs)"| C
    A -->|"Gold shortcuts<br/>(revenue, player KPIs)"| C

    V -->|"External data share<br/>(curated compliance tables)"| GC
    A -->|"External data share<br/>(curated compliance tables)"| GC

    style Properties fill:#E67E22,stroke:#333,color:#fff
    style Corporate fill:#6C3483,stroke:#333,color:#fff
    style Commission fill:#2471A3,stroke:#333,color:#fff
```

The commission edges assume the commission operates **its own Fabric tenant**, which is what OneLake external data sharing requires. If the commission's workspace is in your tenant, use shortcuts or item sharing instead.

**Compliance data sharing configuration** (a design record, not an API payload):

!!! note "How this design maps to the product"
    An external data share includes **whole tables or folders**, so `columns_included` and `columns_excluded` describe the curated table you build first, not a share filter. The documented recipient is a `User` or `ServicePrincipal`, not a group, so `allowed_principals` describes the commission's own access control after acceptance. Labels don't carry into the consumer tenant. The only documented expiry is the **90-day acceptance window**, so `expiration_days` is a renewal process you run, not a product setting. See [External Data Sharing: Identity, Acceptance, and Operational Continuity](external-data-sharing-identity-acceptance.md).

```python
commission_share_config = {
    "share_name": "vegas-gaming-commission-compliance",
    "source_workspace": "ws-casino-vegas-prod",
    "source_lakehouse": "lh_gold_vegas",
    "shared_tables": [
        {
            "table": "ctr_filings",
            "description": "Currency Transaction Reports (>$10,000)",
            "columns_included": [
                "filing_id", "filing_date", "transaction_amount",
                "patron_name_masked", "property_code", "status"
            ],
            "columns_excluded": [
                "patron_ssn", "patron_address", "internal_notes"
            ],
            "refresh_frequency": "daily"
        },
        {
            "table": "sar_alerts",
            "description": "Suspicious Activity Report alerts",
            "columns_included": [
                "alert_id", "alert_date", "alert_type",
                "transaction_pattern", "amount_range", "status"
            ],
            "columns_excluded": [
                "patron_id", "investigation_notes", "officer_id"
            ],
            "refresh_frequency": "daily"
        },
        {
            "table": "w2g_records",
            "description": "W-2G jackpot records (≥$1,200 slots)",
            "columns_included": [
                "record_id", "jackpot_date", "jackpot_amount",
                "game_type", "machine_id", "property_code"
            ],
            "columns_excluded": [
                "patron_ssn", "patron_tin", "patron_address"
            ],
            "refresh_frequency": "daily"
        }
    ],
    "access_controls": {
        "allowed_principals": ["sg-gaming-commission-auditors"],
        "sensitivity_label": "Confidential",
        "audit_all_access": True,
        "expiration_days": 365  # Annual renewal required
    }
}
```

---

## 🏛️ Federal Agency Sharing

### Scenario 1: EPA → NOAA Cross-Agency Data Sharing via Shortcuts

EPA shares air quality monitoring data with NOAA for climate correlation analysis using OneLake shortcuts.

```mermaid
flowchart LR
    subgraph EPA["ws-federal-epa"]
        EPA_G["lh_gold_epa<br/>📊 air_quality_daily<br/>📊 monitoring_stations<br/>📊 pollutant_trends"]
    end

    subgraph NOAA["ws-federal-noaa"]
        NOAA_B["lh_bronze_noaa<br/>🔗 epa_air_quality_daily<br/>(shortcut)"]
        NOAA_S["lh_silver_noaa<br/>Joined: Weather + Air Quality"]
        NOAA_G["lh_gold_noaa<br/>Climate-AQ Correlation"]
    end

    EPA_G -.->|OneLake Shortcut| NOAA_B
    NOAA_B --> NOAA_S
    NOAA_S --> NOAA_G

    style EPA fill:#6C3483,stroke:#333,color:#fff
    style NOAA fill:#2471A3,stroke:#333,color:#fff
```

**Implementation:**

```python
# Create shortcut from EPA Gold to NOAA Bronze
create_internal_shortcut(
    target_workspace_id="ws-federal-noaa-id",
    target_lakehouse_id="lh-bronze-noaa-id",
    shortcut_name="epa_air_quality_daily",
    source_workspace_id="ws-federal-epa-id",
    source_lakehouse_id="lh-gold-epa-id",
    source_table_path="air_quality_daily",
    headers=get_auth_headers()
)

# NOAA Silver notebook: join weather + EPA air quality
weather_df = spark.read.format("delta").table("bronze.weather_station_observations")
air_quality_df = spark.read.format("delta").table("bronze.epa_air_quality_daily")  # Via shortcut

# Correlate weather patterns with air quality
correlated_df = (
    weather_df.alias("w")
    .join(
        air_quality_df.alias("aq"),
        on=[
            F.col("w.station_state") == F.col("aq.state_code"),
            F.col("w.observation_date") == F.col("aq.measurement_date")
        ],
        how="inner"
    )
    .select(
        "w.station_id", "w.observation_date", "w.temperature_avg",
        "w.humidity_avg", "w.wind_speed_avg",
        "aq.pm25_concentration", "aq.ozone_level", "aq.aqi_value"
    )
)

correlated_df.write.format("delta").mode("overwrite").saveAsTable(
    "silver.weather_air_quality_correlation"
)
```

### Scenario 2: DOI Inter-Bureau Data Sharing

The Department of Interior shares data between bureaus (BLM, NPS, USFWS, USGS) using per-bureau workspaces with shared shortcuts.

```python
# DOI inter-bureau sharing matrix
doi_sharing_matrix = {
    "blm": {
        "shares_with": ["nps", "usfws"],
        "shared_tables": [
            "land_management_areas",
            "grazing_allotments",
            "mineral_leases"
        ]
    },
    "nps": {
        "shares_with": ["blm", "usfws", "usgs"],
        "shared_tables": [
            "park_boundaries",
            "visitor_statistics",
            "wildlife_observations"
        ]
    },
    "usfws": {
        "shares_with": ["blm", "nps"],
        "shared_tables": [
            "endangered_species_locations",
            "habitat_assessments",
            "wildlife_refuge_boundaries"
        ]
    },
    "usgs": {
        "shares_with": ["blm", "nps", "usfws"],
        "shared_tables": [
            "geological_surveys",
            "water_monitoring_stations",
            "seismic_observations"
        ]
    }
}

# Automate shortcut creation for inter-bureau sharing
def provision_doi_shortcuts(sharing_matrix: dict, headers: dict):
    """Create all inter-bureau shortcuts based on sharing matrix."""
    for source_bureau, config in sharing_matrix.items():
        for target_bureau in config["shares_with"]:
            for table in config["shared_tables"]:
                create_internal_shortcut(
                    target_workspace_id=f"ws-doi-{target_bureau}-id",
                    target_lakehouse_id=f"lh-bronze-{target_bureau}-id",
                    shortcut_name=f"{source_bureau}_{table}",
                    source_workspace_id=f"ws-doi-{source_bureau}-id",
                    source_lakehouse_id=f"lh-gold-{source_bureau}-id",
                    source_table_path=table,
                    headers=headers
                )
                print(f"  ✅ {source_bureau}.{table} → {target_bureau}")
```

### Scenario 3: Federal Open Data Publishing

Agencies publish public datasets via a shared open data workspace that external consumers read through the [OneLake Iceberg REST Catalog](#iceberg-endpoint).

The block below is this repo's own planning structure, not a Fabric setting. The OneLake catalog requires a Microsoft Entra token and has no anonymous read. Truly public access therefore needs either identities you grant read access to (for example a partner's service principal) or a published copy outside OneLake.

```python
# Federal open data publishing plan (illustrative; not a Fabric configuration API)
open_data_config = {
    "workspace": "ws-federal-opendata",
    "lakehouse": "lh_opendata_public",
    "published_datasets": [
        {
            "agency": "USDA",
            "table": "crop_production_annual",
            "description": "Annual crop production statistics by state and commodity",
            "update_frequency": "annual",
            "license": "Public Domain (US Government Work)",
            "iceberg_enabled": True
        },
        {
            "agency": "NOAA",
            "table": "weather_normals_30yr",
            "description": "30-year climate normals by weather station",
            "update_frequency": "decennial",
            "license": "Public Domain",
            "iceberg_enabled": True
        },
        {
            "agency": "EPA",
            "table": "air_quality_index_daily",
            "description": "Daily AQI readings for all monitoring stations",
            "update_frequency": "daily",
            "license": "Public Domain",
            "iceberg_enabled": True
        }
    ],
    "access": {
        "authentication": "entra_id",  # OneLake has no anonymous access
        "catalog": "https://onelake.table.fabric.microsoft.com/iceberg",
        "format": "Iceberg (virtual metadata over Delta + Parquet)"
    }
}
```

---

## 📊 Monitoring & Auditing

### Share Access Audit

> **Illustrative schema:** `FabricSharingLogs` below is a placeholder for whatever table your audit export lands in. It is **not** a built-in Fabric table. To inventory external data shares, use the [List External Data Shares In Item API](https://learn.microsoft.com/en-us/rest/api/fabric/core/external-data-shares-provider/list-external-data-shares-in-item). Also monitor data freshness on the consumer side ([monitoring guidance](external-data-sharing-identity-acceptance.md#monitoring)).

```kql
// KQL query: Monitor data share access patterns
FabricSharingLogs
| where TimeGenerated > ago(7d)
| summarize
    AccessCount = count(),
    UniqueUsers = dcount(UserId),
    DataTransferredMB = sum(BytesTransferred) / 1048576
    by ShareName, SourceWorkspace, TargetWorkspace
| order by AccessCount desc
```

### Shortcut Health Monitoring

```python
def check_shortcut_health(workspace_id: str, lakehouse_id: str, headers: dict) -> list:
    """Check the health of all shortcuts in a Lakehouse."""
    url = (
        f"https://api.fabric.microsoft.com/v1"
        f"/workspaces/{workspace_id}"
        f"/items/{lakehouse_id}"
        f"/shortcuts"
    )

    response = requests.get(url, headers=headers)
    shortcuts = response.json().get("value", [])

    health_report = []
    for sc in shortcuts:
        status = "HEALTHY"
        if sc.get("status") == "Broken":
            status = "BROKEN"
        elif sc.get("status") == "Unauthorized":
            status = "AUTH_FAILED"

        health_report.append({
            "name": sc["name"],
            "type": sc["target"].get("type", "unknown"),
            "status": status,
            "last_accessed": sc.get("lastAccessedTime")
        })

    return health_report
```

---

## ⚠️ Limitations

| Limitation | Impact | Mitigation |
|-----------|--------|------------|
| **Cross-tenant shortcuts** | You can't create an ordinary shortcut that targets another tenant's OneLake. **OneLake external data sharing** creates one for you, read-only, in a consumer **lakehouse**, after the consumer accepts | Use [external data sharing](external-data-sharing-identity-acceptance.md) when the consumer has a Fabric tenant. Otherwise use the Iceberg endpoint, Delta Sharing through an external provider (Fabric has no Delta Sharing server, see [Delta Sharing (Outbound)](#delta-sharing-outbound)) or a copy |
| **External share recipients** | Recipients are a `User` or `ServicePrincipal`. A group can't be the recipient | Administer through groups. See the [decision matrix](external-data-sharing-identity-acceptance.md#decision-matrix) |
| **External share revocation** | Irreversible. Consumer artifacts built on the share must be rebuilt | Change control, and a [cutover pattern](external-data-sharing-identity-acceptance.md#continuity) |
| **Shortcut write access** | Shortcuts are read-only | Write to the source directly or use Copy Activity |
| **S3/GCS egress costs** | Cross-cloud reads incur source cloud egress fees | Cache frequently accessed data or use scheduled copy |
| **Iceberg metadata refresh** | Virtual Iceberg metadata lags Delta writes by 5 seconds to 2 minutes; source tables need fewer than 5,000 commits | Use for analytics workloads, not real-time; write less often than every 2 minutes |
| **Sensitivity label inheritance** | Within your tenant, downstream items can inherit the source label. Labels and DLP are **not** enforced in a consumer tenant that receives an external data share | Within the tenant, choose labels deliberately. Across tenants, minimize the shared data and contract for consumer-side controls |
| **Shortcut depth** | Cannot create shortcuts of shortcuts (one level only) | Design direct shortcut paths from source to consumer |
| **Row-level security** | RLS on source is not automatically enforced on shortcuts, including external data share shortcuts | Implement RLS in the consumer workspace, or share a pre-filtered table |

---

## 📚 References

### Microsoft Documentation

- [OneLake shortcuts overview](https://learn.microsoft.com/fabric/onelake/onelake-shortcuts)
- [Create ADLS Gen2 shortcuts](https://learn.microsoft.com/fabric/onelake/create-adls-shortcut)
- [Create S3 shortcuts](https://learn.microsoft.com/fabric/onelake/create-s3-shortcut)
- [Use Iceberg tables with OneLake](https://learn.microsoft.com/fabric/onelake/onelake-iceberg-tables)
- [OneLake Iceberg metadata API](https://learn.microsoft.com/fabric/onelake/table-apis/iceberg-table-apis-overview)
- [Share items in Microsoft Fabric](https://learn.microsoft.com/en-us/fabric/fundamentals/share-items)
- [External data sharing overview](https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-overview)
- [Enable](https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-enable), [accept](https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-accept) and [manage](https://learn.microsoft.com/en-us/fabric/governance/external-data-sharing-manage) external data shares
- [REST: Create External Data Share](https://learn.microsoft.com/en-us/rest/api/fabric/core/external-data-shares-provider/create-external-data-share) and [Accept External Data Share Invitation](https://learn.microsoft.com/en-us/rest/api/fabric/core/external-data-shares-recipient/accept-external-data-share-invitation)
- [OneLake security](https://learn.microsoft.com/fabric/onelake/security/get-started-security)
- [Sensitivity labels in Fabric](https://learn.microsoft.com/fabric/governance/information-protection)
- [Delta Sharing protocol](https://delta.io/sharing/)

### Architecture Patterns

- [Medallion architecture in Fabric](https://learn.microsoft.com/fabric/onelake/onelake-medallion-lakehouse-architecture)
- [Multi-tenant SaaS guidance](https://learn.microsoft.com/azure/architecture/guide/multitenant/overview)

---

## Related Documents

- [External Data Sharing: Identity, Acceptance, and Operational Continuity](./external-data-sharing-identity-acceptance.md) — which identity creates, accepts and owns a cross-tenant share
- [External Data Sharing (feature)](../features/external-data-sharing.md) — feature summary and availability
- [Multi-Tenant Workspace Architecture](./multi-tenant-workspace-architecture.md) — Workspace topology patterns
- [OneLake Security](../features/onelake-security.md) — Folder-level access controls
- [Data Governance Deep Dive](./data-governance-deep-dive.md) — Classification, RLS, compliance
- [Iceberg Interoperability](../features/onelake-iceberg-interop.md) — Iceberg endpoint details
- [Migration Patterns](./migration-patterns.md) — Source-to-Fabric migration playbook
- [Outbound Access Protection](./outbound-access-protection.md) — Network-level sharing controls

---

[Back to Best Practices Index](./index.md) | [Back to Documentation](../index.md)
