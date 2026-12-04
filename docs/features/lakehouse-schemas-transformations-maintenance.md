---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Lakehouse Schemas, Shortcut Transformations and Table Maintenance
type: feature
---
# 🏠 Lakehouse Schemas, Shortcut Transformations and Table Maintenance

<div align="center" markdown>

**Schemas, File-to-Delta Transformations, Maintenance Activity, Clustering and Deletion Vectors (Verified 2026-12-04)**

![Category](https://img.shields.io/badge/Category-Data_Engineering-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## 🎯 Overview

This page covers the lakehouse capabilities that organise tables (schemas), convert files into Delta tables (shortcut transformations), keep Delta tables healthy (maintenance, liquid clustering, deletion vectors) and explore them (Query Explorer, Fabric connection in notebooks). The stage of each is recorded separately because several are GA while their neighbours are preview.

Documentation only. The repository has not executed these against a Fabric tenant.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability.

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| **Lakehouse schemas** (incl. schema shortcuts, four-part names) | **GA** (no stage banner) | On by default in the portal, **off by default through the REST API** (`enableSchemas`); **no in-place migration** of existing lakehouses; a schema-enabled lakehouse cannot be shared directly by workspace sharing; external ADLS table metadata needs shortcuts | [Lakehouse schemas](https://learn.microsoft.com/fabric/data-engineering/lakehouse-schemas) |
| **Shortcut transformations: CSV, Parquet, JSON** to Delta | **GA** ("CSV, Parquet, and JSON transformations are generally available") | Lakehouse items only; polls every 2 minutes; identical schemas required; no `MERGE` or `DELETE` on the target; JSON flattened up to 5 levels; table shortcut for these formats | [Transform structured files into Delta tables](https://learn.microsoft.com/fabric/onelake/shortcuts/transformations) |
| **Shortcut transformations: Excel** | **Public preview** ("Excel file transformations are currently in preview") | Reads from cell A1; no skip-rows; leading zeros lost; sensitivity-labelled workbooks unsupported; files with more than 25 sheets skipped; schema shortcut needs a schema-enabled lakehouse | [Transformations: Excel limitations](https://learn.microsoft.com/fabric/onelake/shortcuts/transformations) |
| **Shortcut transformations: AI-powered** (unstructured text) | **Public preview** | `.txt` only; region list follows Azure Language in Foundry Tools; subfolder option cannot be disabled once enabled (per the [capability audit](../validation/fabric-capability-audit.md); article not re-fetched) | [AI transformations](https://learn.microsoft.com/fabric/onelake/shortcuts/transformations-ai) |
| **Lakehouse Maintenance pipeline activity** | **Availability conflict.** What's new (Sept 2026) says GA; the *Run Delta table maintenance* article still calls it "Lakehouse Maintenance activity (Preview)"; the activity article carries no stage banner. Treat as GA only after re-verifying | Known issues: **not supported on lakehouses with schemas enabled yet** and **not in workspaces with Private Link**; runs synchronously | [Lakehouse maintenance activity](https://learn.microsoft.com/fabric/data-factory/lakehouse-maintenance-activity) |
| **Liquid clustering** | **GA** (no stage banner; the earlier "(preview)" label in the repository is unsupported) | Incompatible with partitioning and Z-Order; 1 to 4 columns; incremental clustering, `clusteringQuality()` and complex-type keys need Runtime 2.0; on Runtime 1.3 a full Z-Cube rewrite causes write amplification (avoid auto compaction there) | [Liquid clustering](https://learn.microsoft.com/fabric/data-engineering/liquid-clustering) |
| **Deletion vectors and adaptive target file size** | **GA** (no stage banner) | On by default from Runtime 2.0; deletion vectors need Delta reader v3 / writer v7 so older readers fail; `OPTIMIZE` purges files with more than 5% of rows in deletion vectors | [Cross-workload table maintenance](https://learn.microsoft.com/fabric/fundamentals/table-maintenance-optimization) |
| **Lakehouse Query Explorer** | **GA** (What's new July 2026; article has no stage banner) | Spark SQL only; queries and tabs are not persisted; no history, no MLV creation, no scheduling | [Query Explorer](https://learn.microsoft.com/fabric/data-engineering/lakehouse-query-explorer) |
| **Fabric connection in notebooks** | **Public preview** | See the official article | [Fabric connection with notebook](https://learn.microsoft.com/fabric/data-engineering/fabric-connection-with-notebook) |
| **Update policy over an accelerated external delta table (source)** | **Public preview** | Source must be an external delta table with query acceleration; update policy cannot reference other external tables; deletes ignored; **doc conflict**: the RTI acceleration overview still says accelerated shortcuts do not support update policies | [Update policy (Kusto)](https://learn.microsoft.com/kusto/management/update-policy?view=microsoft-fabric) |
| **Delegated OneLake shortcuts** | **Public preview** (What's new; the shortcut security article has no stage banner) | See [OneLake shortcuts](onelake-shortcuts-s3-gcs-dataverse.md) | [Shortcut security](https://learn.microsoft.com/fabric/onelake/onelake-shortcut-security) |

!!! warning "Sovereign clouds"
    Commercial documentation does not establish availability in GCC, GCC High or FedRAMP boundaries. The GCC High article lists "lakehouse with schema" and partial shortcut support (Azure Blob Storage and ADLS Gen2 only). See [Fabric for US Government](fabric-us-government.md).

## 🔐 Prerequisites and permissions

- Lakehouse Contributor or higher workspace role for shortcut transformations.
- A schema-enabled lakehouse for schema shortcuts, Excel schema shortcuts and cross-workspace four-part names.
- Capacity: shortcut transformations run on Fabric Spark compute.

## 🧠 How it works

```mermaid
flowchart LR
    SRC[Files via OneLake shortcut: CSV / Parquet / JSON / Excel] -->|Spark compute, poll every 2 min| TBL[Managed Delta table]
    TBL --> M[Maintenance: OPTIMIZE, VACUUM, REORG]
    M --> C[Liquid clustering and deletion vectors]
    TBL --> Q[SQL analytics endpoint, Power BI, Query Explorer]
```

## ⚙️ Configuration steps

**Schemas (portal):** create a lakehouse and keep **Lakehouse schemas** checked; hover **Tables**, **...**, **New schema**. Through the REST API include `enableSchemas`:

```json
POST https://api.fabric.microsoft.com/v1/workspaces/{workspaceId}/lakehouses
{
  "displayName": "Lakehouse_created_with_schema",
  "creationPayload": { "enableSchemas": true }
}
```

Cross-workspace Spark SQL uses `workspace.lakehouse.schema.table`.

**Table shortcut with transformation (portal):** right-click a schema under **Tables**, **New table shortcut**, choose the source, pick the folder, configure delimiter and header on the **Transform** step, review **Include subfolders**, **Create**; monitor in **Manage shortcut**. **Schema shortcut for Excel:** right-click **Tables**, **New schema shortcut**.

**Maintenance:** right-click a table, **Maintenance**, then choose compact (optional V-Order), `VACUUM` and deletion-vector merge, **Run now**. Run `VACUUM` after `OPTIMIZE`, keep retention at least seven days unless you understand the effect on time travel, Direct Lake framing and readers, and use `DRY RUN` first.

## ⚠️ Limitations

- Subfolder processing for shortcut transformations cannot be enabled on existing transformations and cannot be disabled once enabled.
- Schema-enabled lakehouses are not covered by the maintenance pipeline activity yet.
- `VACUUM` does not delete `_delta_log` files.
- Deletion vectors raise reader and writer protocol versions.

## 💰 Cost considerations

Shortcut transformations, maintenance and clustering consume Spark capacity. Liquid clustering can reduce rewrite work on later runs but adds clustering cost; measure the effect on your tables rather than assuming a saving.

## 🧪 Hands-on walkthrough

[Lakehouse schemas, shortcuts and maintenance walkthrough](../tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md) (created by a later lane; the link resolves once it exists). The update-policy row's walkthrough belongs to the intelligence bundle: [Eventhouse operations and security](../tutorials/capability-refresh/intelligence/03-eventhouse-operations-security/README.md).

## 🔗 Related pages

- [OneLake shortcuts](onelake-shortcuts-s3-gcs-dataverse.md)
- [Materialized Lake Views](materialized-lake-views.md)
- [SQL analytics endpoint sync](sql-analytics-endpoint-sync.md)
- [Spark compute and drivers](spark-compute-and-drivers.md)
- [Direct Lake](direct-lake.md)
