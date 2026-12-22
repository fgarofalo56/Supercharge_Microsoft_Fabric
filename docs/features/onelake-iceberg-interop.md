---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — OneLake Iceberg Interoperability
type: feature
---
# 🧊 OneLake Iceberg Interoperability

<div align="center" markdown>

**Seamless Multi-Engine Data Access with Delta-Iceberg Virtualization**

![Category](https://img.shields.io/badge/Category-Data_Integration-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.1.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability. Status is split per capability:

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| **Delta to Iceberg virtualization** and **Iceberg shortcut to Delta** (metadata virtualization) | **GA** (the article carries no stage banner; the earlier "GA Feb 2026" statement is not repeated by the article, so this is "GA by absence of preview marking") | Iceberg V2 output; Parquet only; fewer than **5,000 commits**; 5 s to 2 min latency; `IcebergCompatV2`/`V3` recommended; V3-only features dropped; not with private links; not in Qatar Central or Norway West; OneLake shortcut targets must be same-region; conversion log in `_delta_log/` or `metadata/` | [Use Iceberg tables with OneLake](https://learn.microsoft.com/fabric/onelake/onelake-iceberg-tables) |
| **Delta column mapping** (name mode supported downstream; `IcebergCompat` requires it) | **GA** | Enabling it upgrades the Delta protocol irreversibly (writer 5, reader 2); `id` mode only at table creation; the SQL analytics endpoint supports by-name mapping only (preview there) | [Delta column mapping](https://learn.microsoft.com/fabric/data-engineering/delta-lake-column-mapping) |
| **OneLake Iceberg metadata API** (Iceberg REST Catalog) | **GA by absence of a preview marking** (stage word not stated) | Endpoint `https://onelake.table.fabric.microsoft.com/iceberg`; namespaces are schemas; create, commit and drop only for native Iceberg tables; no rename; reading Delta tables through Iceberg metadata needs the automatic conversion setting for the tenant or workspace | [Iceberg metadata API](https://learn.microsoft.com/fabric/onelake/table-apis/iceberg-table-apis-overview) |
| **OneLake table read API** | **Public preview** | Returns Arrow streams; enforces OneLake security (RLS, CLS); sessions expire after 60 minutes; no cross-region shortcuts; `POST /read` is billed | [Read OneLake table data (preview)](https://learn.microsoft.com/fabric/onelake/table-apis/read-table-data-rest-api) |
| **Additional table metadata API** (descriptions and tags) | **Public preview** | | [OneLake table APIs overview](https://learn.microsoft.com/fabric/onelake/table-apis/table-apis-overview) |

!!! danger "Corrections made on 2026-12-04"
    1. The page labelled **all** OneLake Table APIs "GA". The table read API and the additional table metadata API are **preview**.
    2. The REST endpoint was wrong (`<workspace>.onelake.fabric.microsoft.com`); the documented endpoint is `onelake.table.fabric.microsoft.com`.
    3. The page listed operations that do not exist (rename table, "load table" via POST, namespaces equal to lakehouses) and several invented settings blades, caching modes and configuration JSON. These were replaced with the documented operations and the official PyIceberg sample.
    4. The IcebergCompat requirements, the 5,000-commit limit and the conversion log were missing and are now documented.

Commercial documentation does not establish GCC, GCC High or FedRAMP availability. The GCC High article states OneLake has the same functionality as public Fabric except for shortcut limits, but does not list the Iceberg table APIs.

**Walkthrough:** [Hands-on walkthrough](../tutorials/capability-refresh/analytics/05-onelake-open-formats-interop/README.md) (created by a later lane).

## 🎯 Overview

OneLake supports **Apache Iceberg format** alongside Delta Lake through metadata virtualization (stage per capability: see the availability section; the OneLake table read API is **preview**). Delta tables stored in OneLake can be **virtualized as Iceberg** without any data movement or duplication, enabling external compute engines to read Fabric-managed data through the industry-standard Iceberg protocol. Snowflake **bidirectional interoperability** reached GA simultaneously, allowing Snowflake to write Iceberg tables directly into OneLake and Fabric to read Snowflake-managed Iceberg data via shortcuts.

### Key Capabilities

| Capability | Description |
|-----------|-------------|
| **Delta-as-Iceberg Virtualization** | Any Delta table in OneLake is automatically readable as Iceberg -- no ETL, no data copy |
| **Iceberg REST Catalog** | OneLake exposes a standards-compliant Iceberg REST Catalog for external engine discovery |
| **Snowflake Bidirectional** | Snowflake writes Iceberg to OneLake; Fabric reads Snowflake Iceberg via shortcuts |
| **OneLake table APIs** | Iceberg REST Catalog metadata API at `https://onelake.table.fabric.microsoft.com/iceberg` (create, commit, drop for **native Iceberg** tables); additional table metadata API (preview); table read API (**preview**) that returns rows as Apache Arrow |
| **Multi-Engine Read** | Spark, Trino, Presto, Databricks, DuckDB, and Snowflake all read the same physical data |
| **Zero-Copy Sharing** | Share data with partners and agencies without moving or duplicating files |

### Why Iceberg Interoperability Matters

Organizations rarely operate on a single analytics engine. Gaming operators may use Fabric internally but share data with regulators running Snowflake. Federal agencies need to publish datasets that state departments consume via Spark or Trino. Iceberg interoperability eliminates the data copies and ETL pipelines that traditionally bridge these engine boundaries.

```mermaid
flowchart TB
    subgraph OneLake["🔷 OneLake"]
        DT["📊 Delta Lake Tables<br/>Native Fabric Format"]
        VL["🧊 Iceberg Virtualization<br/>Auto-Generated Metadata"]
        IC["🧊 Iceberg Tables<br/>Written by External Engines"]
    end

    subgraph Fabric["🟣 Microsoft Fabric"]
        LH["🏠 Lakehouse"]
        WH["🏢 Warehouse"]
        NB["📓 Notebooks"]
        PBI["📊 Power BI"]
    end

    subgraph External["🟢 External Engines"]
        SF["❄️ Snowflake"]
        SP["⚡ Apache Spark"]
        TR["🔍 Trino / Presto"]
        DB["🔶 Databricks"]
        DK["🦆 DuckDB"]
    end

    DT --> VL
    VL --> External
    IC --> Fabric
    LH --> DT
    WH --> DT
    NB --> DT
    PBI --> DT
    SF -->|"Writes Iceberg"| IC

    style OneLake fill:#2471A3,stroke:#1A5276,color:#fff
    style Fabric fill:#6C3483,stroke:#4A235A,color:#fff
    style External fill:#27AE60,stroke:#1E8449,color:#fff
```

---

## 🏗️ Architecture

### End-to-End Data Flow

The Iceberg interoperability architecture introduces a **virtualization layer** between OneLake's physical Delta storage and external consumers. This layer generates Iceberg-compatible metadata files on the fly, translating Delta's transaction log into Iceberg manifest lists, manifest files, and snapshots.

```mermaid
flowchart LR
    subgraph Writers["✏️ Data Writers"]
        FW["Fabric Notebooks<br/>Pipelines, Dataflows"]
        SW["Snowflake<br/>External Volume"]
        OW["Other Engines<br/>via Iceberg REST"]
    end

    subgraph OneLake["🔷 OneLake Storage"]
        DP["Delta Protocol<br/>Parquet + _delta_log"]
        IP["Iceberg Protocol<br/>Parquet + metadata/"]
        VZ["Virtualization Engine<br/>Delta → Iceberg Translation"]
    end

    subgraph APIs["🔌 Access Layer"]
        RC["Iceberg REST Catalog<br/>(no preview marking)"]
        DL["Delta metadata API"]
        AB["ABFS / OneLake APIs"]
    end

    subgraph Readers["👁️ Data Readers"]
        FR["Fabric (Native Delta)"]
        SR["Snowflake (Iceberg)"]
        ER["Spark / Trino / Presto<br/>(Iceberg)"]
    end

    FW --> DP
    SW --> IP
    OW --> IP
    DP --> VZ --> RC
    DP --> DL
    IP --> AB
    RC --> SR & ER
    DL --> FR
    AB --> FR

    style OneLake fill:#2471A3,stroke:#1A5276,color:#fff
    style APIs fill:#E67E22,stroke:#CA6F1E,color:#fff
    style Readers fill:#27AE60,stroke:#1E8449,color:#fff
```

### Component Responsibilities

| Component | Role | Protocol |
|-----------|------|----------|
| **OneLake Storage** | Single-copy physical Parquet files for both Delta and Iceberg | ABFS, REST |
| **Virtualization Engine** | Translates Delta transaction log to Iceberg metadata on read | Internal |
| **Iceberg REST Catalog** | Exposes OneLake tables as Iceberg catalog entries per the REST spec | HTTPS / REST |
| **Delta Lake APIs** | Provides Delta-native access for Fabric workloads | HTTPS / REST |
| **OneLake Table APIs** | Unified CRUD operations for table management across formats | HTTPS / REST |
| **Shortcuts** | Zero-copy pointers to Iceberg tables written by external engines | ABFS |

### Metadata Architecture

When a Delta table is accessed via the Iceberg protocol, OneLake dynamically generates the required Iceberg metadata hierarchy:

```
onelake://<workspace>/<lakehouse>/Tables/<table_name>/
├── _delta_log/                    # Delta transaction log (source of truth)
│   ├── 00000000000000000000.json
│   ├── 00000000000000000001.json
│   └── ...
├── _iceberg_metadata/             # Auto-generated Iceberg metadata
│   ├── v1.metadata.json           # Table metadata (schema, partitioning, properties)
│   ├── snap-<id>.avro             # Snapshot manifest list
│   └── <manifest-id>.avro         # Manifest file (file-level stats)
└── part-00000-*.parquet           # Shared physical data files (no duplication)
```

> 📝 **Note:** The `_iceberg_metadata/` directory is generated and maintained automatically by OneLake. You do not need to create or manage these files. They are refreshed each time the underlying Delta table is modified.

---

## 🔄 Delta-as-Iceberg Virtualization

### How It Works

Delta-as-Iceberg virtualization is **metadata virtualization**: OneLake generates virtual Iceberg metadata next to the Delta table, and Iceberg readers read the same Parquet data files (no copy). The reverse direction generates a virtual Delta log for an Iceberg table folder or shortcut.

- **Delta to Iceberg:** the table (or a shortcut to it) must be in the `Tables` section of a data item. Conversion produces Iceberg **V2** metadata in a `metadata` folder, including a conversion log (`latest_conversion_log.txt`).
- **Iceberg to Delta:** a table shortcut placed **directly under `Tables` of a non-schema-enabled lakehouse** pointing at the Iceberg table folder (the folder that contains `metadata` and `data`) produces a virtual `_delta_log/` with `latest_conversion_log.txt`.
- Only the latest metadata version is converted; generation takes **5 seconds to 2 minutes**, so keep source updates less frequent than once per two minutes.

Source: [Use Iceberg tables with OneLake](https://learn.microsoft.com/fabric/onelake/onelake-iceberg-tables) (verified 2026-12-04).

!!! warning "Corrected 2026-12-04"
    Earlier versions of this page described a REST-catalog-driven translation, a "Table Format Interoperability" settings blade, a per-workspace endpoint of the form `https://<workspace>.onelake.fabric.microsoft.com/iceberg`, and 200-500 ms metadata latencies. None of that is documented. The documented endpoint is `https://onelake.table.fabric.microsoft.com/iceberg`.

### Enabling Virtualization

To read Delta tables through Iceberg metadata, enable **automatic Delta Lake to Iceberg metadata conversion** for your tenant or workspace (tenant or workspace setting; see the official article for the current setting location). Then confirm conversion:

1. Open the table folder (lakehouse: right-click the table, **View files**; other items: use Azure Storage Explorer or OneLake file explorer).
2. Check that a `metadata` directory exists and read the conversion log for the timestamp of the latest conversion and any errors (`Status`, `Error Category` of `USER` or `SYSTEM`).
3. Point the Iceberg reader at the table directory or the highest-numbered `*.metadata.json` file.

For the most complete conversion to Iceberg V2 use the `IcebergCompatV2` table property when the source has no deletion vectors; use `IcebergCompatV3` when it does (deletion vectors become Iceberg V2 position deletes). Delta tables without an `IcebergCompat` writer feature can drop nested `array` and `map` columns (no stable field IDs) and expose INT96 timestamps that Iceberg engines cannot read.

### Schema Compatibility

Delta and Iceberg support overlapping but not identical type systems. OneLake handles the mapping automatically:

| Delta Type | Iceberg Type | Notes |
|-----------|-------------|-------|
| `STRING` | `string` | Direct mapping |
| `INT` / `LONG` | `int` / `long` | Direct mapping |
| `FLOAT` / `DOUBLE` | `float` / `double` | Direct mapping |
| `BOOLEAN` | `boolean` | Direct mapping |
| `DATE` | `date` | Direct mapping |
| `TIMESTAMP` | `timestamptz` | Converted to UTC-normalized timestamp |
| `TIMESTAMP_NTZ` | `timestamp` | Direct mapping (no timezone) |
| `DECIMAL(p,s)` | `decimal(p,s)` | Direct mapping |
| `BINARY` | `binary` | Direct mapping |
| `ARRAY<T>` | `list<T>` | Element type recursively mapped |
| `MAP<K,V>` | `map<K,V>` | Key/value types recursively mapped |
| `STRUCT<...>` | `struct<...>` | Field types recursively mapped |

> ⚠️ **Limits (official):** source tables must have **fewer than 5,000 transactions or commits** (compact logs or manifests first); `void` columns are dropped; nested `array`/`map` need `IcebergCompat` field IDs; column renames are preserved only when the Delta table uses column mapping (`id` or `name`), which `IcebergCompat` requires; narrowing type changes fail conversion; shortcuts to OneLake locations must be in the same region; not supported with private links; not available in Qatar Central and Norway West. Test every complex table before exposing it to external consumers.

### Performance Characteristics

| Aspect | Detail (official, verified 2026-12-04) |
|--------|--------|
| **Metadata generation latency** | 5 seconds to 2 minutes after a source commit |
| **Update frequency guidance** | Update the source less often than once every 2 minutes, otherwise readers can see an inconsistent view |
| **Data files** | Same Parquet files for both formats; Parquet is the only supported data file format |
| **Write path** | Virtual Iceberg metadata for Delta tables is read-only: it supports Iceberg readers, not Iceberg catalog commits. To update a Delta table, write with a Delta-compatible writer |

No latency or throughput benchmark is claimed by this page.

---

## ❄️ Snowflake Bidirectional

Snowflake and Microsoft Fabric now support **bidirectional data sharing** through Iceberg tables stored in OneLake. This eliminates the traditional approach of copying data between platforms via staged files or ETL pipelines.

### How Bidirectional Interop Works

```mermaid
flowchart LR
    subgraph Snowflake["❄️ Snowflake"]
        SE["Snowflake Engine"]
        ST["Snowflake Tables"]
        EV["External Volume<br/>(OneLake)"]
    end

    subgraph OneLake["🔷 OneLake"]
        IT["Iceberg Tables<br/>(Written by Snowflake)"]
        DT["Delta Tables<br/>(Written by Fabric)"]
        VZ["Virtualization<br/>Delta → Iceberg"]
    end

    subgraph Fabric["🟣 Fabric"]
        SC["Shortcut to<br/>Iceberg Table"]
        LH["Lakehouse"]
        PBI["Power BI"]
    end

    SE -->|"CREATE ICEBERG TABLE"| EV
    EV -->|"Writes Parquet + Metadata"| IT
    IT -->|"Shortcut"| SC --> LH --> PBI

    DT --> VZ
    VZ -->|"Iceberg REST Catalog"| SE

    style Snowflake fill:#29B5E8,stroke:#1A8FBF,color:#fff
    style OneLake fill:#2471A3,stroke:#1A5276,color:#fff
    style Fabric fill:#6C3483,stroke:#4A235A,color:#fff
```

### Direction 1: Snowflake Writes to OneLake

Snowflake can write Iceberg tables directly to OneLake via external volumes. Fabric then reads these tables through shortcuts.

**Step 1: Create an External Volume in Snowflake**

```sql
-- In Snowflake, create an external volume pointing to OneLake
CREATE OR REPLACE EXTERNAL VOLUME onelake_volume
  STORAGE_LOCATIONS = (
    (
      NAME = 'fabric_onelake'
      STORAGE_BASE_URL = 'azure://onelake.dfs.fabric.microsoft.com/<workspace_id>/<lakehouse_id>/Tables/'
      AZURE_TENANT_ID = '<tenant_id>'
    )
  );

-- Grant Snowflake's service principal access to OneLake
-- (Requires Microsoft Entra ID app registration and RBAC assignment)
```

**Step 2: Create an Iceberg Table in Snowflake**

```sql
-- Create a managed Iceberg table that writes to OneLake
CREATE OR REPLACE ICEBERG TABLE gaming_analytics.public.player_summary
  CATALOG = 'SNOWFLAKE'
  EXTERNAL_VOLUME = 'onelake_volume'
  BASE_LOCATION = 'player_summary/'
AS
SELECT
    player_id,
    SUM(total_wagered) AS lifetime_wagered,
    SUM(total_won) AS lifetime_won,
    COUNT(DISTINCT session_date) AS total_visits,
    MAX(session_date) AS last_visit
FROM gaming_analytics.public.player_sessions
GROUP BY player_id;
```

**Step 3: Create a Shortcut in Fabric**

```
Lakehouse → Tables → New Shortcut → OneLake
  Source: <workspace>/<lakehouse>/Tables/player_summary
  Name: snowflake_player_summary
```

> 💡 **Tip:** The shortcut is a zero-copy pointer. When Snowflake updates the Iceberg table, Fabric sees the changes immediately without any sync process.

### Direction 2: Fabric Tables Readable by Snowflake

Snowflake reads Fabric Delta tables through the Iceberg REST Catalog exposed by OneLake.

```sql
-- In Snowflake, create a catalog integration for OneLake
CREATE CATALOG INTEGRATION IRC_CATINT
    CATALOG_SOURCE = ICEBERG_REST
    TABLE_FORMAT = ICEBERG
    REST_CONFIG = (
        CATALOG_URI = 'https://onelake.table.fabric.microsoft.com/iceberg'
        CATALOG_NAME = '<workspace-id>/<data-item-id>'
        ACCESS_DELEGATION_MODE = VENDED_CREDENTIALS
    )
    REST_AUTHENTICATION = (
        TYPE = OAUTH
        OAUTH_TOKEN_URI = 'https://login.microsoftonline.com/<tenant-id>/oauth2/v2.0/token'
        OAUTH_CLIENT_ID = '<client-id>'
        OAUTH_CLIENT_SECRET = '<store in a secret manager, never in the script>'
        OAUTH_ALLOWED_SCOPES = ('https://storage.azure.com/.default')
    )
    ENABLED = TRUE;
-- Source: official Iceberg table API samples (catalog-linked database and write examples there)

-- Create a catalog-linked database and confirm that synchronization succeeds
CREATE DATABASE IRC_CATALOG_LINKED
    LINKED_CATALOG = (CATALOG = 'IRC_CATINT');
SELECT SYSTEM$CATALOG_LINK_STATUS('IRC_CATALOG_LINKED');

-- Query a Fabric Delta table (virtualized as Iceberg) from Snowflake
SELECT *
FROM IRC_CATALOG_LINKED."dbo"."gold_slot_performance"
WHERE gaming_date >= DATEADD(DAY, -7, CURRENT_DATE())
ORDER BY hold_pct ASC
LIMIT 100;
```

### Snowflake Item in OneLake

The new **Snowflake item** in OneLake provides a managed connection to a Snowflake account, simplifying bidirectional setup:

```
Workspace → + New → Snowflake (Preview)
  ├── Snowflake Account URL: <account>.snowflakecomputing.com
  ├── Authentication: OAuth (Microsoft Entra ID) or Key Pair
  ├── Default Warehouse: COMPUTE_WH
  ├── Default Database: GAMING_ANALYTICS
  └── Sync Mode: Bidirectional Iceberg
```

### Authentication Setup

| Auth Method | Direction | Setup |
|------------|-----------|-------|
| **OAuth (Entra ID)** | Both | Register app in Microsoft Entra ID, configure Snowflake security integration |
| **Service Principal** | Snowflake → OneLake | Create SPN with Storage Blob Data Contributor on OneLake |
| **Key Pair** | Fabric → Snowflake | Generate RSA key pair, assign public key to Snowflake user |
| **Managed Identity** | Fabric → OneLake | Automatic for Fabric workloads (no configuration needed) |

> 📝 **Note:** For federal workloads, ensure the Snowflake account is deployed in a FedRAMP-authorized region and that OAuth tokens are scoped to the minimum required permissions.

---

## 🔌 OneLake Table APIs

!!! info "Availability (verified 2026-12-04)"
    - **Iceberg metadata API** (Iceberg REST Catalog): no stage banner in the overview; documented operations below. Treated as **GA by absence of a preview marking**; the matrix notes the stage word is not stated.
    - **Additional table metadata API** (descriptions and tags): **preview**.
    - **Table read API** (`POST /read`, `GET /readStream/{id}`): **public preview**. It was previously presented on this page as part of "OneLake Table APIs (GA)"; that was incorrect.
    - **Delta metadata API** (Unity Catalog-compatible): documented alongside; stage not separately labelled in the overview.

The catalog endpoint is `https://onelake.table.fabric.microsoft.com`; the Iceberg REST Catalog base URL is `https://onelake.table.fabric.microsoft.com/iceberg`. Authenticate with a Microsoft Entra token for the Azure Storage audience (`https://storage.azure.com/.default`).

### Iceberg metadata API operations (official)

| Operation | Request | Notes |
|-----------|--------|-------|
| **Get configuration** | `GET <BaseUrl>/v1/config?warehouse=<WorkspaceID>/<DataItemID>` | Returns the `prefix` used in later calls |
| **List namespaces** | `GET <BaseUrl>/v1/<Prefix>/namespaces` | Namespaces are **schemas** within a data item (a fixed `dbo` for items without schemas), not lakehouses |
| **List / get / check table** | `GET` or `HEAD <BaseUrl>/v1/<Prefix>/namespaces/<Schema>/tables[/<Table>]` | |
| **Create table** | `POST <BaseUrl>/v1/<Prefix>/namespaces/<Schema>/tables` | Creates a **native Iceberg** table |
| **Commit table updates** | `POST <BaseUrl>/v1/<Prefix>/namespaces/<Schema>/tables/<Table>` | Native Iceberg only; **not** for table shortcuts or virtual Iceberg metadata |
| **Drop table** | `DELETE <BaseUrl>/v1/<Prefix>/namespaces/<Schema>/tables/<Table>` | Deletes the OneLake directory including data |
| **Load table credentials** | `GET .../tables/<Table>/credentials` | Temporary storage credentials (vended credentials) |

Operations not listed (for example **rename table**) are not supported. The earlier "Load Table `POST`" and "Rename Table" rows were incorrect and were removed.

### Python example from the official quickstart (PyIceberg)

```python
from pyiceberg.catalog import load_catalog
from azure.identity import DefaultAzureCredential

table_api_url = "https://onelake.table.fabric.microsoft.com/iceberg"
token = DefaultAzureCredential().get_token("https://storage.azure.com/.default").token

fabric_workspace_id = "<workspace-id>"
fabric_data_item_id = "<data-item-id>"
warehouse = f"{fabric_workspace_id}/{fabric_data_item_id}"

catalog = load_catalog("onelake_catalog", **{
    "uri": table_api_url,
    "token": token,
    "warehouse": warehouse,
    "header.X-Iceberg-Access-Delegation": "vended-credentials",
})

for schema in catalog.list_namespaces():
    print(schema, catalog.list_tables(schema))
```

Install with `python -m pip install "pyiceberg[pyarrow]>=0.12.0" adlfs azure-identity`. Source: [Iceberg table API samples](https://learn.microsoft.com/fabric/onelake/table-apis/iceberg-table-apis-get-started#client-quickstart-examples).

### Table read API (preview)

Start a read session with `POST <TableReadBaseUrl>/v1.0/workspaces/<WorkspaceID>/items/<ItemID>/schemas/<SchemaName>/tables/<TableName>/read`, then download each stream with `GET .../readStream/<StreamID>` and decode the Apache Arrow IPC stream. Sessions expire after 60 minutes; OneLake security (RLS, CLS) is enforced for the caller; cross-region shortcuts are not supported; the `POST /read` operation is billed. Source: [Read OneLake table data (preview)](https://learn.microsoft.com/fabric/onelake/table-apis/read-table-data-rest-api).

---

## 🎰 Casino Use Cases

Iceberg interoperability unlocks several high-value scenarios for casino and gaming operations where data must cross organizational and platform boundaries.

### Use Case 1: Share Analytics with External Partners

Casino operators often work with slot manufacturers, game developers, and consulting firms that run their own analytics platforms -- frequently Snowflake or Databricks.

```mermaid
flowchart LR
    subgraph Casino["🎰 Casino (Fabric)"]
        GS["Gold: Slot<br/>Performance"]
        GP["Gold: Player<br/>Analytics"]
    end

    subgraph OneLake["🔷 OneLake"]
        VZ["Iceberg<br/>Virtualization"]
    end

    subgraph Partners["🤝 Partners"]
        MFG["Slot Manufacturer<br/>(Snowflake)"]
        CON["Consulting Firm<br/>(Databricks)"]
        REG["Gaming Regulator<br/>(Trino)"]
    end

    Casino --> VZ
    VZ -->|"Read-Only"| Partners

    style Casino fill:#6C3483,stroke:#4A235A,color:#fff
    style OneLake fill:#2471A3,stroke:#1A5276,color:#fff
    style Partners fill:#27AE60,stroke:#1E8449,color:#fff
```

**Benefits:**
- Slot manufacturers analyze machine performance data without receiving data extracts
- Consulting firms run analytics on the same data Fabric uses -- no stale copies
- Gaming regulators query compliance data directly rather than waiting for file submissions

### Use Case 2: Regulatory Reporting to Iceberg-Based Systems

State gaming commissions increasingly adopt modern data platforms. Iceberg interoperability allows casinos to expose compliance data (CTR, SAR, W-2G) through a standard protocol:

```python
# Gaming regulator queries casino compliance data from their Trino cluster
# Trino configuration: catalog = onelake_casino

# Regulator runs:
trino> SELECT
         filing_type,
         COUNT(*) AS filing_count,
         SUM(transaction_amount) AS total_amount
       FROM onelake_casino.lh_gold.gold_compliance_filings
       WHERE filing_date >= DATE '2026-01-01'
       GROUP BY filing_type
       ORDER BY filing_count DESC;
```

### Use Case 3: Multi-Engine Analytics

Large gaming enterprises may use multiple analytics engines for different workloads. Iceberg interoperability ensures all engines read from the same data:

| Engine | Workload | Access Method |
|--------|----------|---------------|
| **Fabric (PySpark)** | Medallion ETL, data engineering | Native Delta |
| **Power BI** | Executive dashboards, Direct Lake | Native Delta |
| **Snowflake** | Ad-hoc analyst queries, partner sharing | Iceberg REST Catalog |
| **Databricks** | ML model training, feature engineering | Iceberg REST Catalog |
| **DuckDB** | Local development, data exploration | Iceberg REST Catalog |

> 💡 **Tip:** Multi-engine access works best when one engine (Fabric) is the authoritative writer and all others are readers. Avoid concurrent writes from multiple engines to the same table -- use separate tables or namespaces per writer.

---

## 🏛️ Federal Use Cases

Federal agencies that publish open data or share datasets across departments benefit significantly from Iceberg interoperability, as it eliminates the need to produce and distribute data extracts.

### Use Case 1: Cross-Agency Data Sharing

```mermaid
flowchart TB
    subgraph Federal["🏛️ Federal Agencies (Fabric)"]
        USDA["🌾 USDA<br/>Crop Production"]
        EPA["🌊 EPA<br/>Toxic Releases"]
        NOAA["🌀 NOAA<br/>Weather Data"]
        SBA["💼 SBA<br/>Loan Programs"]
        DOI["🏔️ DOI<br/>Land & Geology"]
    end

    subgraph OneLake["🔷 OneLake Iceberg Catalog"]
        CAT["Federated<br/>Catalog"]
    end

    subgraph Consumers["🟢 External Consumers"]
        STATE["State Departments<br/>(Snowflake)"]
        UNIV["Universities<br/>(Spark Clusters)"]
        NGO["Research NGOs<br/>(Trino)"]
        PUB["Public Data Portals<br/>(DuckDB / Parquet)"]
    end

    Federal --> CAT --> Consumers

    style Federal fill:#6C3483,stroke:#4A235A,color:#fff
    style OneLake fill:#2471A3,stroke:#1A5276,color:#fff
    style Consumers fill:#27AE60,stroke:#1E8449,color:#fff
```

### Use Case 2: USDA Crop Data for State Agriculture Departments

State agriculture departments using Snowflake can query USDA crop production data directly from OneLake:

```sql
-- State Dept of Agriculture (Snowflake) queries USDA data
SELECT
    state,
    commodity,
    year,
    production_value,
    yield_per_acre,
    acres_harvested
FROM onelake_federal.lh_gold.gold_usda_crop_production
WHERE state = 'IOWA'
  AND commodity IN ('CORN', 'SOYBEANS', 'WHEAT')
  AND year >= 2020
ORDER BY year DESC, commodity;
```

### Use Case 3: NOAA Weather Data for Research Systems

University research groups running Spark clusters can connect to NOAA weather data without downloading bulk CSV files:

```python
# University research Spark cluster reads NOAA data via Iceberg
storm_events = spark.sql("""
    SELECT event_type, state, year,
           COUNT(*) AS event_count,
           AVG(damage_property) AS avg_property_damage
    FROM onelake_federal.lh_gold.gold_noaa_storm_summary
    WHERE year >= 2015
      AND event_type IN ('Hurricane', 'Tornado', 'Flood')
    GROUP BY event_type, state, year
    ORDER BY year DESC, event_count DESC
""")

storm_events.write.format("parquet").save("/research/storm_analysis_2026/")
```

### Use Case 4: Interagency Analytics Without Data Movement

Analysts performing cross-agency research can query datasets from multiple agencies through a single Iceberg catalog without any data leaving OneLake:

```sql
-- Cross-agency query: EPA facilities near SBA-funded businesses
-- Executed from any Iceberg-compatible engine
SELECT
    e.facility_name,
    e.chemical_name,
    e.total_releases_lbs,
    s.business_name,
    s.loan_amount,
    s.naics_code
FROM onelake_federal.lh_silver.silver_epa_tri_releases e
JOIN onelake_federal.lh_silver.silver_sba_7a_loans s
  ON e.zip_code = s.zip_code
WHERE e.year = 2025
  AND e.total_releases_lbs > 1000
ORDER BY e.total_releases_lbs DESC
LIMIT 50;
```

> 📝 **Note:** Cross-agency queries through a single Iceberg catalog require all agencies' data to reside within the same OneLake workspace or federated catalog. For data sovereignty requirements, use workspace-level RBAC to control access.

---

## ⚙️ Configuration Guide

1. **Enable conversion.** Turn on automatic Delta Lake to Iceberg metadata conversion for the tenant or workspace (see [Use Iceberg tables with OneLake](https://learn.microsoft.com/fabric/onelake/onelake-iceberg-tables)). The earlier settings paths shown on this page are not documented.
2. **Verify conversion.** Open the table folder and read `latest_conversion_log.txt`.
3. **Connect an Iceberg client.** Use the Iceberg REST Catalog at `https://onelake.table.fabric.microsoft.com/iceberg` with `warehouse=<WorkspaceID>/<DataItemID>` (PyIceberg example above, or the DuckDB and Snowflake examples in the [official samples](https://learn.microsoft.com/fabric/onelake/table-apis/iceberg-table-apis-get-started#client-quickstart-examples)).
4. **Snowflake.** For reading virtualized tables or writing Iceberg tables to OneLake, follow the official [Snowflake guide](https://learn.microsoft.com/fabric/onelake/onelake-iceberg-snowflake); the Snowflake external-volume and Azure role-assignment snippets formerly on this page were not taken from it and were removed. When Snowflake writes an Iceberg table to OneLake, the tenant settings **Service principals can use Fabric APIs** and **Users can access data stored in OneLake with apps external to Fabric** must both be enabled.
5. **Federation across workspaces.** The earlier multi-catalog JSON block was invented and was removed; configure one catalog per `warehouse` value.

---

## 📊 Performance Considerations

### Iceberg vs Delta Query Performance

This page makes no measured performance claim. Both formats read the same physical Parquet files, so scan cost is the same file layout; V-Order, liquid clustering and Delta statistics are Delta features that Iceberg readers do not use. Measure your own workload and record the method.

### When to Use Native Delta vs Iceberg Virtualization

| Scenario | Recommendation | Rationale |
|----------|---------------|-----------|
| Fabric notebooks and pipelines | **Native Delta** | Full V-Order, Z-Order, liquid clustering benefits |
| Power BI Direct Lake | **Native Delta** | Required -- Direct Lake only supports Delta |
| Snowflake analyst queries | **Iceberg Virtualization** | Only way to read from Snowflake without data copy |
| Spark clusters outside Fabric | **Iceberg Virtualization** | Standard Iceberg protocol works universally |
| ML training on Databricks | **Iceberg Virtualization** | Read training data without export |
| Data quality with Great Expectations | **Native Delta** | Runs inside Fabric notebooks |
| Regulatory data submission | **Iceberg Virtualization** | Regulators use their own tools |

> 💡 **Tip:** Use native Delta for all write paths and internal Fabric workloads. Reserve Iceberg virtualization exclusively for cross-engine read scenarios where external tools cannot read Delta natively.

---

## ⚠️ Limitations

### Format Compatibility Gaps

| Area | Limitation | Impact | Workaround |
|------|-----------|--------|-----------|
| **Deletion Vectors** | Delta deletion vectors are written as Iceberg V2 position deletes (`IcebergCompatV3` is recommended for tables that use them); Iceberg V3 deletion vectors convert to Delta deletion vectors; Iceberg equality deletes make the conversion **fail** | Equality-delete tables cannot be virtualized | Use position deletes or compact before exposing |
| **Column Mapping** | Delta to Iceberg preserves renames only when column mapping (`id` or `name`) is on, which `IcebergCompat` requires; Iceberg to Delta does **not** support column renames. Enabling column mapping raises the Delta protocol irreversibly (writer 5, reader 2) | Renames show as drop-and-add without column mapping | Enable `IcebergCompat` before exposing tables; recreate Iceberg tables to rename columns |
| **V-Order** | Iceberg readers do not benefit from V-Order optimization | No performance degradation, but no V-Order speedup either | V-Order still benefits native Fabric/Power BI reads |
| **Liquid Clustering** | Iceberg metadata does not expose Delta liquid clustering info | External engines cannot leverage clustering for query optimization | External engines rely on Iceberg partition pruning instead |
| **Change Data Feed** | Delta CDF is not exposed through Iceberg | External engines cannot read incremental changes | Use timestamp-based filtering or Iceberg snapshots for incremental reads |

### Schema Evolution Differences

| Operation | Delta Behavior | Iceberg Behavior | Compatibility |
|-----------|---------------|------------------|---------------|
| **Add Column** | Supported | Supported | ✅ Compatible |
| **Drop Column** | Supported | Supported | ✅ Compatible |
| **Rename Column** | Supported (with column mapping) | Supported | ⚠️ May require metadata refresh |
| **Widen Type** (e.g., INT → LONG) | Supported | Supported | ✅ Compatible |
| **Narrow Type** (e.g., LONG → INT) | Not supported | Not supported | ✅ Both reject |
| **Reorder Columns** | Supported | Supported | ✅ Compatible |
| **Nested Schema Changes** | Supported | Supported | ⚠️ Complex nesting may require testing |

### Transaction Semantics Differences

| Aspect | Delta Lake | Apache Iceberg | Impact |
|--------|-----------|---------------|--------|
| **ACID Transactions** | Full (serializable) | Full (serializable) | No impact for reads |
| **Concurrent Writers** | Optimistic concurrency via Delta log | Optimistic concurrency via metadata commits | Only one engine should write to a given table |
| **Time Travel** | `VERSION AS OF` / `TIMESTAMP AS OF` | Snapshot-based history | Iceberg readers see snapshots, not Delta versions |
| **MERGE / UPSERT** | Native `MERGE INTO` | Copy-on-write or merge-on-read | Different physical implementations |
| **Compaction** | `OPTIMIZE` command | Rewrite manifests / data files | Must compact in the native format |

> ⚠️ **Warning:** Never configure two engines to write concurrently to the same table. Delta and Iceberg use different transaction logs, and concurrent writes will corrupt data. Designate a single authoritative writer per table and use the other engine(s) for reads only.

### Feature Support Matrix

| Feature | Delta (Fabric) | Iceberg (Virtualized) | Iceberg (Native/Snowflake) |
|---------|---------------|----------------------|---------------------------|
| Read | ✅ | ✅ | ✅ |
| Write | ✅ | ❌ (read-only view) | ✅ (via external volume) |
| Schema Evolution | ✅ Full | ✅ Read-only | ✅ Full |
| Partition Pruning | ✅ | ✅ | ✅ |
| Time Travel | ✅ | ✅ (via snapshots) | ✅ |
| Predicate Pushdown | ✅ | ✅ | ✅ |
| Direct Lake (Power BI) | ✅ | ❌ | ❌ |
| Streaming Ingestion | ✅ | ❌ | ❌ |

---

## 📚 References

| Resource | URL |
|----------|-----|
| OneLake Iceberg Support Announcement | https://learn.microsoft.com/fabric/onelake/onelake-iceberg-tables |
| OneLake Table APIs | https://learn.microsoft.com/fabric/onelake/table-apis/table-apis-overview |
| Iceberg REST Catalog Spec | https://iceberg.apache.org/spec/#iceberg-rest-catalog |
| Apache Iceberg Format Specification | https://iceberg.apache.org/spec/ |
| Snowflake Iceberg Tables | https://docs.snowflake.com/en/user-guide/tables-iceberg |
| Snowflake External Volumes (Azure) | https://docs.snowflake.com/en/sql-reference/sql/create-external-volume |
| Delta Lake to Iceberg Interop Blog | https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/new-in-onelake-access-your-delta-lake-tables-as-iceberg-automatically-preview/5172685 |
| PyIceberg Documentation | https://py.iceberg.apache.org/ |
| OneLake Shortcuts | https://learn.microsoft.com/fabric/onelake/onelake-shortcuts |
| Fabric Lakehouse Architecture | https://learn.microsoft.com/fabric/data-engineering/lakehouse-overview |

---

## 🔗 Related Documents

- [Real-Time Intelligence](real-time-intelligence.md) -- RTI streaming data accessible via Iceberg
- [Fabric IQ](fabric-iq.md) -- Natural language queries across Delta and Iceberg tables
- [Data Mesh Enterprise Patterns](data-mesh-enterprise-patterns.md) -- Cross-domain data sharing strategies
- [Mirroring](mirroring.md) -- Database mirroring as alternative to Iceberg for cross-platform data access
- [Data Sharing & Federation](../best-practices/data-sharing-federation.md) -- Shortcut patterns and external federation
- [Direct Lake](direct-lake.md) -- Direct Lake semantic models over Iceberg/Delta tables
- [AI Copilot Configuration](ai-copilot-configuration.md) -- Copilot for multi-format data exploration
- [Architecture](../architecture.md) -- System architecture overview

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Data Engineering, Platform Team, Security
> - **Classification**: Internal
> - **Next Review**: 2026-06-13
