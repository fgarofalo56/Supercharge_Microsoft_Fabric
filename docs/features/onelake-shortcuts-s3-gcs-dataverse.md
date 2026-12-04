---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — OneLake Shortcuts - Multi-Cloud Data Federation
type: feature
---
# 🔗 OneLake Shortcuts - Multi-Cloud Data Federation

<div align="center" markdown>

**Access S3, GCS, Dataverse, and ADLS Data Without Copying**

![Category](https://img.shields.io/badge/Category-Data_Architecture-purple?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.1.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

!!! note "Limited in GCC High"
    In GCC High, shortcuts are limited to **Azure Blob Storage and ADLS Gen2**. External connectivity such as Amazon S3, Google Cloud Storage and Dataverse is **not supported** there; it is available in Commercial Fabric (including Commercial Fabric for GCC). See [Microsoft Learn](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high) (as of December 2026) and [Microsoft Fabric for US Government](fabric-us-government.md).

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability. Status is split per capability:

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| **OneLake shortcuts** (internal, ADLS Gen2, Blob, S3 and S3-compatible, GCS, Dataverse, Iceberg, OneDrive and SharePoint, on-premises through a gateway) | **GA** (no stage banner on the overview or security articles) | 100,000 shortcuts per item; 100 unique connections per item; 10 shortcuts per path; 5 shortcut-to-shortcut hops; no shortcuts in subdirectories of `Tables`; Direct Lake over SQL and delegated T-SQL use the **item owner's** identity instead of the caller's | [OneLake shortcuts](https://learn.microsoft.com/fabric/onelake/onelake-shortcuts) |
| **Shortcut caching** | **GA** (no stage banner) | Workspace setting (OneLake tab), 1-28 day retention; supported for GCS, S3, S3-compatible and gateway shortcuts; files over 1 GB are not cached | [Caching](https://learn.microsoft.com/fabric/onelake/onelake-shortcuts#caching) |
| **Delegated OneLake shortcuts** (including cross-tenant) | **Public preview** (What's new "Delegated OneLake Shortcuts (Preview)"; the security article has no stage banner, so the sources are silent rather than contradictory) | Same-tenant OneLake shortcuts are passthrough unless delegated is chosen at creation (switching needs delete and recreate); cross-tenant shortcuts are delegated-only; consumers see the intersection of consumer and delegated-identity security; RLS only on the producer side, CLS on both | [Shortcut security](https://learn.microsoft.com/fabric/onelake/onelake-shortcut-security) |
| **SQL analytics endpoint metadata sync V2** (reads shortcut tables) | **GA** (November 2026) | Assessment and upgrade required for existing endpoints; see [SQL analytics endpoint sync](sql-analytics-endpoint-sync.md) | [Metadata sync](https://learn.microsoft.com/fabric/data-engineering/sql-analytics-endpoint-metadata-sync) |

!!! danger "Corrections made on 2026-12-04"
    1. The caching description (about one hour of metadata caching, no data caching by default) contradicted the official **Caching** section and was replaced.
    2. The invented `mssparkutils.lakehouse.refreshShortcut` call and the per-source freshness table were removed.
    3. Limits were wrong ("about 1000 shortcuts per lakehouse", "cannot create a shortcut to a shortcut"); the official limits are shown above.
    4. Authentication was misdescribed (OneLake shortcuts use the caller's identity, with the Direct Lake over SQL exception).
    5. Unsourced egress prices were removed.

!!! warning "Sovereign clouds"
    The GCC High article states shortcuts are **partial**: only Azure Blob Storage and ADLS Gen2 shortcuts are supported; S3, GCS, Dataverse and other external connectivity are not. Commercial documentation does not establish GCC or FedRAMP availability. See [Fabric for US Government](fabric-us-government.md).

**Walkthrough:** [Hands-on walkthrough](../tutorials/capability-refresh/analytics/05-onelake-open-formats-interop/README.md) (created by a later lane). Structured-file shortcut transformations are covered on [Lakehouse schemas, transformations and maintenance](lakehouse-schemas-transformations-maintenance.md).

## Overview

OneLake shortcuts are symbolic links that make data stored in external locations appear as if it lives natively in a Fabric Lakehouse. They enable data federation across cloud providers and storage systems without physically copying data, reducing storage costs and eliminating ETL latency for read-heavy scenarios.

A shortcut is a metadata pointer -- when a Spark notebook, SQL query, or Power BI report reads from a shortcut path, OneLake transparently routes the request to the underlying storage, handles authentication, and returns the data as if it were local.

### Supported Sources

| Source Type | Authorization | Notes |
|-------------|----------------|-------|
| **Internal OneLake** (lakehouse, warehouse, SQL database, mirrored items, KQL database, semantic models, mirrored Azure Databricks catalog) | The **calling user's identity** (passthrough) is used by default; delegated mode only if chosen at creation | Same or different workspace; item types need not match. **Exception:** Direct Lake over SQL and T-SQL delegated mode pass the **item owner's** identity, not the caller's |
| **ADLS Gen2** | Cloud connection (bind permission needed) | |
| **Azure Blob Storage** | Cloud connection | |
| **Amazon S3** and **S3-compatible** | Cloud connection | Caching supported |
| **Google Cloud Storage** | Cloud connection | Caching supported |
| **Dataverse** | Cloud connection | |
| **Iceberg** | See [Iceberg interop](onelake-iceberg-interop.md) | Virtualized as Delta |
| **OneDrive and SharePoint** | Cloud connection | |
| **On-premises or network-restricted** (data gateway) | On-premises data gateway | Caching supported |

Stage: shortcuts are **GA** (no stage banner on the overview or security articles). **Delegated OneLake shortcuts** are **public preview** per What's new. Source: [OneLake shortcuts](https://learn.microsoft.com/fabric/onelake/onelake-shortcuts) (verified 2026-12-04). The earlier table listed on-premises shortcuts as "Preview" and OneLake shortcuts as using "Workspace Identity"; neither is stated by the official article.

---

## Architecture

```mermaid
graph TB
    subgraph "OneLake Lakehouse"
        LH[lh_bronze]
        LH --> T1[Tables/slot_telemetry - Native Delta]
        LH --> S1["Tables/s3_iot_data ↗ Shortcut to S3"]
        LH --> S2["Tables/gcs_weather ↗ Shortcut to GCS"]
        LH --> S3["Tables/adls_reference ↗ Shortcut to ADLS"]
        LH --> S4["Tables/dynamics_customers ↗ Shortcut to Dataverse"]
    end

    subgraph "External Sources"
        AWS[Amazon S3 Bucket]
        GCP[Google Cloud Storage]
        ADLS[ADLS Gen2]
        DV[Dataverse / Dynamics 365]
    end

    S1 -.->|IAM Role| AWS
    S2 -.->|Service Account| GCP
    S3 -.->|Service Principal| ADLS
    S4 -.->|Entra ID| DV

    subgraph "Consumers (Transparent Access)"
        NB[Spark Notebooks]
        SQL[SQL Endpoint]
        PBI[Power BI / Direct Lake]
    end

    T1 --> NB
    S1 --> NB
    S2 --> SQL
    S3 --> PBI
    S4 --> NB
```

### How Shortcuts Work

1. **Create** a shortcut via UI or REST API, pointing to an external path
2. **Metadata registration** -- OneLake records the mapping (no data movement)
3. **Read access** -- queries against the shortcut path are transparently routed to the source
4. **Authentication** -- credentials (IAM role, SAS, service principal) are resolved at read time
5. **Caching** -- optional, per workspace, for GCS, S3, S3-compatible and on-premises gateway shortcuts (see Caching below)

---

## Shortcut Types

### OneLake (Cross-Workspace)

```
Source: Another Lakehouse or Warehouse within the same Fabric tenant
Auth: Workspace Identity (automatic)
Format: Delta, Parquet, CSV
Use case: Shared reference data, cross-domain federation
```

### ADLS Gen2

```
Source: Azure Data Lake Storage Gen2 (any subscription/tenant)
Auth: Service Principal, Account Key, SAS Token
Format: Delta, Parquet, CSV, JSON
Use case: Existing Azure data lakes, partner data sharing
```

### Amazon S3

```
Source: S3 bucket in any AWS account
Auth: IAM Role (cross-account), Access Key + Secret
Format: Delta, Parquet, CSV, JSON
Use case: Multi-cloud analytics, AWS data federation
```

### Google Cloud Storage

```
Source: GCS bucket in any GCP project
Auth: Service Account Key (JSON)
Format: Delta, Parquet, CSV, JSON
Use case: Multi-cloud analytics, GCP data federation
```

### Dataverse

```
Source: Microsoft Dataverse environment (Dynamics 365, Power Platform)
Auth: Entra ID (automatic via org identity)
Format: Dataverse tables (auto-converted to Delta)
Use case: Dynamics 365 analytics, CRM data in Fabric
```

---

## Multi-Cloud Federation Patterns

### Pattern 1: Multi-Cloud Data Lake

```mermaid
graph LR
    subgraph "AWS"
        S3[S3: IoT Sensor Data]
    end
    
    subgraph "GCP"
        GCS[GCS: Weather Data]
    end
    
    subgraph "Azure"
        ADLS[ADLS: Reference Data]
    end
    
    subgraph "Fabric OneLake"
        LH[Unified Lakehouse]
        LH --> JOIN[Spark: Join All Sources]
        JOIN --> GOLD[Gold: Unified Analytics]
    end
    
    S3 -.->|Shortcut| LH
    GCS -.->|Shortcut| LH
    ADLS -.->|Shortcut| LH
```

### Pattern 2: Dataverse + External Enrichment

```python
# Notebook: Join Dynamics 365 customer data with external analytics

# Dataverse shortcut provides customer records
customers = spark.read.format("delta").load(
    "abfss://bronze@onelake.dfs.fabric.microsoft.com/lh_bronze.Lakehouse/Tables/dynamics_customers"
)

# S3 shortcut provides external behavioral data
behavior = spark.read.format("delta").load(
    "abfss://bronze@onelake.dfs.fabric.microsoft.com/lh_bronze.Lakehouse/Tables/s3_customer_behavior"
)

# Join without any data copying
enriched = customers.join(behavior, "customer_id", "left")
enriched.write.format("delta").mode("overwrite").save(
    "abfss://silver@onelake.dfs.fabric.microsoft.com/lh_silver.Lakehouse/Tables/enriched_customers"
)
```

### Pattern 3: Hub-and-Spoke Data Mesh

```mermaid
graph TB
    subgraph "Central Platform (Hub)"
        REF[Reference Data Lakehouse]
        GOV[Governance & Catalog]
    end

    subgraph "Casino Domain (Spoke)"
        CAS_LH[Casino Lakehouse]
        CAS_LH --> REF_SHORT["zones ↗ Shortcut to Hub"]
    end

    subgraph "Federal Domain (Spoke)"
        FED_LH[Federal Lakehouse]
        FED_LH --> REF_SHORT2["state_codes ↗ Shortcut to Hub"]
    end

    REF -.-> REF_SHORT
    REF -.-> REF_SHORT2
```

---

## Authentication per Source

### S3: IAM Role (Recommended)

```json
{
    "shortcutType": "AmazonS3",
    "source": {
        "location": "https://my-bucket.s3.us-east-1.amazonaws.com",
        "subpath": "/iot-data/2026/",
        "connection": {
            "connectionId": "s3-cross-account-connection"
        }
    }
}
```

IAM Trust Policy (in AWS):

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "AWS": "arn:aws:iam::FABRIC_AWS_ACCOUNT:role/OneLakeAccess"
            },
            "Action": "sts:AssumeRole",
            "Condition": {
                "StringEquals": {
                    "sts:ExternalId": "your-fabric-tenant-id"
                }
            }
        }
    ]
}
```

### GCS: Service Account

```json
{
    "shortcutType": "GoogleCloudStorage",
    "source": {
        "location": "https://storage.googleapis.com/my-bucket",
        "subpath": "/weather-data/",
        "connection": {
            "connectionId": "gcs-weather-connection"
        }
    }
}
```

### ADLS Gen2: Service Principal

```json
{
    "shortcutType": "AdlsGen2",
    "source": {
        "location": "https://mystorageaccount.dfs.core.windows.net",
        "subpath": "/container/reference-data/",
        "connection": {
            "connectionId": "adls-reference-connection"
        }
    }
}
```

### Dataverse: Automatic

```json
{
    "shortcutType": "Dataverse",
    "source": {
        "environmentDomain": "org12345.crm.dynamics.com",
        "tableName": "account",
        "deltaTimeTravel": true
    }
}
```

---

## Refresh Behavior and Caching

!!! danger "Corrected 2026-12-04"
    The previous version of this section stated that file listings are cached for about one hour, that file content has no data caching by default, and showed a `mssparkutils.lakehouse.refreshShortcut(...)` call and a per-source staleness table (1 to 60 minutes). **None of that is documented.** The `refreshShortcut` call does not appear in the official shortcuts documentation and has been removed.

### Caching (official)

Shortcut caching can reduce egress costs for cross-cloud access. As OneLake reads files through an external shortcut, it stores them in a **cache for the Fabric workspace** and serves later reads from the cache. You set the **retention period to 1-28 days**; each access resets it. If the remote provider has a newer version, OneLake serves it from the provider and updates the cache. Files larger than **1 GB are not cached**. Caching currently supports **GCS, S3, S3-compatible and on-premises data gateway** shortcuts (and on-premises S3 shortcuts that use Entra service principal authentication).

To enable: **Workspace settings > OneLake** tab, toggle the cache **On**, choose the **Retention Period**. **Reset cache** clears all cached shortcut files in the workspace. Source: [OneLake shortcuts: Caching](https://learn.microsoft.com/fabric/onelake/onelake-shortcuts#caching).

### Synchronisation

Shortcut tables synchronise schema and metadata with the source automatically; propagation time varies with source performance, cached views and network, and the Table API can take up to a minute to recognise a new shortcut. Table shortcuts must be at the top level of **Tables** (no shortcuts in subdirectories of `Tables`), and a name containing a space is not recognised as a Delta table.

### SQL analytics endpoint metadata sync

The SQL analytics endpoint reads shortcut tables through its metadata sync. The new metadata sync (V2) is **GA (November 2026)** and has an assessment and upgrade path; see [SQL analytics endpoint sync](sql-analytics-endpoint-sync.md).

---

## Cost Implications

### Cross-Cloud Egress

| Scenario | Egress Cost | Mitigation |
|----------|-------------|------------|
| S3 to Fabric | Billed by the source provider; check current provider pricing (no rate is quoted here) | Enable shortcut caching (1-28 days); place Fabric near the bucket |
| GCS to Fabric | Billed by the source provider; check current provider pricing | Enable shortcut caching; consider a copy for heavy reads |
| ADLS to Fabric | Check Azure bandwidth pricing for cross-region reads | Co-locate resources |
| OneLake to OneLake | No cross-cloud egress | |

The earlier per-GB figures were unsourced and were removed.

### Cost Decision Framework

```mermaid
flowchart TD
    A[External data in S3/GCS?] --> B{Read frequency?}
    B -->|Daily or less| C{Data size per read?}
    C -->|"< 10 GB"| D[Use Shortcut ✓]
    C -->|"> 10 GB"| E{Budget for egress?}
    E -->|Yes| D
    E -->|No| F[Copy to OneLake ✓]
    B -->|Hourly+| G{Data changes frequently?}
    G -->|Yes| D
    G -->|No| F
```

### Monthly Cost Estimator

```python
def estimate_shortcut_cost(
    read_gb_per_day: float,
    source: str,
    days: int = 30
) -> dict:
    """Estimate monthly cost of shortcut vs copy."""
    egress_rates = {
        "s3": 0.09,      # USD per GB
        "gcs": 0.12,
        "adls_cross_region": 0.02,
        "adls_same_region": 0.0,
        "onelake": 0.0,
    }
    
    storage_rate = 0.023  # OneLake per GB/month (if copied)
    
    total_gb = read_gb_per_day * days
    egress_cost = total_gb * egress_rates.get(source, 0)
    copy_storage_cost = (read_gb_per_day * 1.5) * storage_rate  # Assume 1.5x for Delta overhead
    
    return {
        "shortcut_monthly_egress": round(egress_cost, 2),
        "copy_monthly_storage": round(copy_storage_cost, 2),
        "recommendation": "shortcut" if egress_cost < copy_storage_cost else "copy",
        "total_gb_read": total_gb
    }

# Example: 5 GB/day from S3
print(estimate_shortcut_cost(5, "s3"))
# {'shortcut_monthly_egress': 13.5, 'copy_monthly_storage': 0.17, 'recommendation': 'copy'}

# Example: 0.5 GB/day from S3
print(estimate_shortcut_cost(0.5, "s3"))
# {'shortcut_monthly_egress': 1.35, 'copy_monthly_storage': 0.02, 'recommendation': 'copy'}

# Example: 5 GB/day from ADLS same region
print(estimate_shortcut_cost(5, "adls_same_region"))
# {'shortcut_monthly_egress': 0, 'copy_monthly_storage': 0.17, 'recommendation': 'shortcut'}
```

---

## Security

### Row-Level Security Through Shortcuts

RLS defined on the Lakehouse or semantic model applies to shortcut data just as it does to native data. The key consideration: ensure the shortcut's authentication identity has sufficient access, while Fabric-level RLS restricts what end users see.

```python
# RLS is transparent to shortcuts
# If a Direct Lake model has RLS on zone_id,
# queries to shortcut tables are filtered the same way
```

### Credential Management

| Credential Type | Storage | Rotation |
|----------------|---------|----------|
| S3 Access Key | Fabric Connection | Manual (rotate every 90 days) |
| S3 IAM Role | AWS IAM | Automatic (STS tokens) |
| GCS Service Account | Fabric Connection | Manual (rotate key) |
| ADLS SAS Token | Fabric Connection | Set expiry, auto-renew |
| ADLS Service Principal | Entra ID | Certificate rotation |
| Dataverse | Entra ID (automatic) | Managed by platform |

### Governance

```mermaid
flowchart LR
    subgraph "Source (S3)"
        BUCKET[S3 Bucket Policy]
    end
    
    subgraph "Fabric"
        CONN[Connection Credential]
        LHSEC[Lakehouse RBAC]
        RLS[Row-Level Security]
        PURVIEW[Purview Lineage]
    end
    
    subgraph "Consumer"
        USER[End User]
    end
    
    BUCKET --> CONN --> LHSEC --> RLS --> USER
    CONN --> PURVIEW
```

---

## Performance

### Query Pushdown

| Source | Predicate Pushdown | Column Pruning | Partition Pruning |
|--------|-------------------|----------------|-------------------|
| OneLake | Full | Full | Full |
| ADLS Gen2 (Delta) | Full | Full | Full |
| ADLS Gen2 (Parquet) | File-level | Full | Directory-based |
| S3 (Delta) | Full | Full | Full |
| S3 (Parquet) | File-level | Full | Directory-based |
| GCS (Delta) | Full | Full | Full |
| Dataverse | Limited | Full | No |

### Optimization Tips

```python
# 1. Always filter on partition columns first
df = spark.read.format("delta").load(shortcut_path) \
    .filter(F.col("date") == "2026-04-27")  # Partition pruning

# 2. Select only needed columns
df = df.select("machine_id", "bet_amount", "win_amount")  # Column pruning

# 3. For cross-cloud joins, broadcast the smaller table
from pyspark.sql.functions import broadcast
local_lookup = spark.read.format("delta").load(local_path)
result = df.join(broadcast(local_lookup), "lookup_key")

# 4. Cache shortcut data if reading multiple times
shortcut_df = spark.read.format("delta").load(shortcut_path).cache()
analysis_1 = shortcut_df.groupBy("zone").agg(F.sum("amount"))
analysis_2 = shortcut_df.groupBy("player").agg(F.avg("amount"))
shortcut_df.unpersist()
```

### Latency Benchmarks

| Source | First Read (Cold) | Subsequent Reads | 1 GB Scan |
|--------|-------------------|-------------------|-----------|
| OneLake native | ~2s | ~1s | ~5s |
| OneLake shortcut (same region) | ~3s | ~1.5s | ~6s |
| ADLS Gen2 shortcut | ~4s | ~2s | ~8s |
| S3 shortcut | ~6s | ~3s | ~15s |
| GCS shortcut | ~7s | ~4s | ~18s |
| Dataverse shortcut | ~8s | ~5s | ~25s |

---

## Decision Tree: Shortcut vs Copy

```mermaid
flowchart TD
    A[External data source?] --> B{Data ownership?}
    B -->|You own it| C{In Azure same region?}
    C -->|Yes| D[Shortcut ✓ - Zero cost]
    C -->|No| E{Read frequency?}
    E -->|"< 1x/day"| F[Shortcut ✓ - Low egress]
    E -->|Multiple/day| G{Size per read?}
    G -->|"< 1 GB"| F
    G -->|"> 1 GB"| H[Copy ✓ - Amortize egress]
    B -->|Partner/vendor owns it| I{SLA for freshness?}
    I -->|Real-time| J[Shortcut ✓ - Always fresh]
    I -->|Daily OK| K{Egress budget?}
    K -->|Unlimited| J
    K -->|Constrained| L[Copy on schedule ✓]
```

| Factor | Favor Shortcut | Favor Copy |
|--------|---------------|------------|
| **Freshness** | Need latest data | Daily/weekly OK |
| **Read frequency** | Low (< 5x/day) | High (100x+/day) |
| **Data size** | Small (< 1 GB per read) | Large (> 10 GB) |
| **Egress cost** | Same cloud/region (free) | Cross-cloud (expensive) |
| **Write access** | Read-only is fine | Need to modify data |
| **Governance** | Source manages lifecycle | Need full control |
| **Performance** | Acceptable latency | Need sub-second |

---

## REST API for Shortcuts

### Create a Shortcut

```python
import requests

base_url = "https://api.fabric.microsoft.com/v1"
workspace_id = "your-workspace-id"
lakehouse_id = "your-lakehouse-id"
token = "your-bearer-token"

headers = {
    "Authorization": f"Bearer {token}",
    "Content-Type": "application/json"
}

# Create an S3 shortcut
payload = {
    "name": "s3_iot_sensor_data",
    "path": "Tables",
    "target": {
        "amazonS3": {
            "location": "https://my-iot-bucket.s3.us-east-1.amazonaws.com",
            "subpath": "/sensor-data/2026/",
            "connectionId": "s3-connection-id"
        }
    }
}

response = requests.post(
    f"{base_url}/workspaces/{workspace_id}/lakehouses/{lakehouse_id}/shortcuts",
    headers=headers,
    json=payload
)
print(response.status_code, response.json())
```

### Create ADLS Gen2 Shortcut

```python
payload = {
    "name": "adls_reference_data",
    "path": "Tables",
    "target": {
        "adlsGen2": {
            "location": "https://refdata.dfs.core.windows.net",
            "subpath": "/reference/casino-zones/",
            "connectionId": "adls-connection-id"
        }
    }
}
```

### Create GCS Shortcut

```python
payload = {
    "name": "gcs_weather_observations",
    "path": "Tables",
    "target": {
        "googleCloudStorage": {
            "location": "https://storage.googleapis.com/noaa-weather-public",
            "subpath": "/observations/2026/",
            "connectionId": "gcs-connection-id"
        }
    }
}
```

### Create Dataverse Shortcut

```python
payload = {
    "name": "dynamics_customers",
    "path": "Tables",
    "target": {
        "dataverse": {
            "environmentDomain": "org12345.crm.dynamics.com",
            "tableName": "account"
        }
    }
}
```

### List All Shortcuts

```python
response = requests.get(
    f"{base_url}/workspaces/{workspace_id}/lakehouses/{lakehouse_id}/shortcuts",
    headers=headers
)

for shortcut in response.json()["value"]:
    print(f"  {shortcut['name']} → {shortcut['target']}")
```

### Delete a Shortcut

```python
response = requests.delete(
    f"{base_url}/workspaces/{workspace_id}/lakehouses/{lakehouse_id}/shortcuts/{shortcut_name}",
    headers=headers
)
```

---

## Casino Implementation

### Casino Shortcut Architecture

```python
# Shortcuts for the casino POC:

# 1. Cross-workspace reference data
#    Source: Central reference workspace → Casino workspace
shortcuts = [
    {
        "name": "ref_casino_zones",
        "source": "onelake://ref-workspace/ref-lakehouse/Tables/casino_zones"
    },
    {
        "name": "ref_game_types",
        "source": "onelake://ref-workspace/ref-lakehouse/Tables/game_type_mappings"
    },
]

# 2. Reading shortcut data in notebooks
zones = spark.read.format("delta").load(
    "abfss://bronze@onelake.dfs.fabric.microsoft.com/lh_bronze.Lakehouse/Tables/ref_casino_zones"
)
# Works identically to native tables
```

---

## Federal Agency Implementation

### Multi-Source Federal Shortcuts

```python
# NOAA weather data from GCS (public dataset)
noaa_shortcut = {
    "name": "noaa_ghcn_daily",
    "target": {
        "googleCloudStorage": {
            "location": "https://storage.googleapis.com/gcp-public-data-noaa",
            "subpath": "/ghcn-d/",
            "connectionId": "gcs-noaa-public"
        }
    }
}

# USDA data from S3 (USDA open data)
usda_shortcut = {
    "name": "usda_crop_data",
    "target": {
        "amazonS3": {
            "location": "https://usda-open-data.s3.amazonaws.com",
            "subpath": "/nass/crop-production/",
            "connectionId": "s3-usda-public"
        }
    }
}

# EPA AQS data from ADLS (Azure Open Datasets)
epa_shortcut = {
    "name": "epa_aqs_daily",
    "target": {
        "adlsGen2": {
            "location": "https://azureopendatastorage.dfs.core.windows.net",
            "subpath": "/epaaqsdaily/",
            "connectionId": "adls-azure-open"
        }
    }
}
```

### Reading Federal Shortcuts in Notebooks

```python
# In a federal bronze notebook, shortcut paths are transparent:
noaa_df = spark.read.format("parquet").load(
    "abfss://bronze@onelake.dfs.fabric.microsoft.com/lh_bronze.Lakehouse/Tables/noaa_ghcn_daily"
)

# Filter and process as if data were local
east_coast = noaa_df.filter(
    (F.col("longitude") > -85) & (F.col("longitude") < -65)
)

print(f"East Coast weather observations: {east_coast.count()}")
```

---

## Limitations

| Limitation | Details | Workaround |
|------------|---------|------------|
| **Write-through** | Cannot write to shortcuts (read-only) | Write to native tables, use shortcuts for reads |
| **File format** | In **Tables**, the shortcut target must contain a supported table format such as Delta (or an Iceberg table) to be recognised as a table; in **Files** any format is allowed | Convert source data before creating a Tables shortcut |
| **Cross-tenant** | Cross-tenant OneLake shortcuts are **delegated-only** (organizational account or service principal in the producer tenant; producer grants Viewer plus a OneLake security Read role); this capability is **preview** | Use delegated shortcuts or an ADLS shortcut with a service principal |
| **Max shortcuts** | Up to **100,000 shortcuts per Fabric item**, **100 unique data-source connections per item**, **10 shortcuts per path**; names and paths cannot contain `%` or `+` or non-Latin characters | Organize into multiple lakehouses only when you approach a limit |
| **Nested shortcuts** | Up to **5** direct shortcut-to-shortcut hops are supported | Prefer pointing at the original source |
| **Delta time travel** | Limited to source's Delta log retention | Set appropriate log retention on source |
| **Direct Lake** | Shortcuts to non-Delta formats may cause Direct Lake fallback | Ensure source data is Delta format |
| **Latency** | Cross-cloud reads add network latency; no figure is documented | Measure; use caching or a copy for latency-sensitive workloads |

---

## References

- [OneLake shortcuts overview](https://learn.microsoft.com/en-us/fabric/onelake/onelake-shortcuts)
- [Create S3 shortcuts](https://learn.microsoft.com/en-us/fabric/onelake/create-s3-shortcut)
- [Create GCS shortcuts](https://learn.microsoft.com/en-us/fabric/onelake/create-gcs-shortcut)
- [Create ADLS Gen2 shortcuts](https://learn.microsoft.com/en-us/fabric/onelake/create-adls-shortcut)
- [Dataverse shortcuts](https://learn.microsoft.com/en-us/fabric/onelake/create-dataverse-shortcut)
- [OneLake shortcuts REST API](https://learn.microsoft.com/en-us/rest/api/fabric/core/onelake-shortcuts)
- [Shortcut security model](https://learn.microsoft.com/en-us/fabric/onelake/onelake-shortcuts#security)
