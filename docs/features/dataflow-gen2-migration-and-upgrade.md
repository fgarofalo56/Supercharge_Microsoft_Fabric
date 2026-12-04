---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Dataflow Gen2 Migration and Upgrade — MDF Transforms and Gen1 Upgrade Wizard
type: feature
---
# 🔁 Dataflow Gen2 Migration and Upgrade — MDF Transforms and the Gen1 Upgrade Wizard

<div align="center" markdown>

**Move Mapping Data Flows and Power BI Dataflow Gen1 Into Dataflow Gen2**

![Category](https://img.shields.io/badge/Category-Data_Factory_Migration-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Availability](https://img.shields.io/badge/Availability-MDF_GA_%7C_Upgrade_Wizard_Preview-yellow?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

Two migration paths bring existing transformation assets into Dataflow Gen2:

1. **Mapping data flow (MDF) transforms in Dataflow Gen2**: Spark-based, low-code transformations from Azure Data Factory and Azure Synapse Analytics Mapping Data Flows, migrated with the ADF/Synapse built-in migration experience or authored new in Fabric. This supersedes older guidance in this repo that Mapping Data Flows must be manually recreated in Power Query.
2. **Dataflows Upgrade Wizard**: an in-place upgrade of Power BI Dataflow Gen1 to Dataflow Gen2 (CI/CD) that keeps ID, name, schedule and connections.

## 🏷️ Availability (as of 2026-12-04)

| Capability | Availability | Official source | Verified | Restrictions |
|------------|--------------|-----------------|----------|--------------|
| MDF transforms in Dataflow Gen2 (author, migrate, execute, monitor) | **GA** | [Mapping data flow transforms in dataflow gen2](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-mapping-data-flows-transforms) | 2026-12-04 | Spark-based; executes only through a pipeline Dataflow activity; no flowlets, Data Flow Library or UDFs; no managed private endpoints; no on-premises or VNet data gateways; not full parity with ADF/Synapse |
| Dataflows Upgrade Wizard (Gen1 to Gen2 CI/CD) | **Public preview** | [Upgrade Dataflow Gen1 using the Upgrade Wizard](https://learn.microsoft.com/fabric/data-factory/migrate-to-dataflow-gen2-using-upgrade-wizard) | 2026-12-04 | Stage from the release tracker (preview table); the article itself carries no stage banner. In place and irreversible; Gen1 owner and Fabric capacity required |

Commercial documentation does not establish GCC, GCC High or FedRAMP availability for either path.

> 🧪 **Hands-on walkthrough:** [Migration assessment](../tutorials/capability-refresh/data-movement/05-migration-assessment/README.md)

---

## ✅ Prerequisites and Permissions

**MDF transforms:** a Fabric capacity; Contributor or higher on the workspace; existing Fabric connections for sources; optionally an existing ADF or Synapse workspace for migration. A debug session needs at least one pipeline in the same workspace as the dataflow.

**Upgrade Wizard:** the Gen1 dataflow must be in a workspace on a Fabric capacity; Fabric item creation allowed (tenant, capacity or group); Admin, Member or Contributor on the workspace; and you must own the Gen1 dataflow (use **Take over**, then confirm a successful refresh).

## ⚙️ How It Works

```mermaid
flowchart LR
    ADF[ADF / Synapse<br/>Mapping Data Flows] -->|built-in migration| MDF[MDF transform<br/>inside Dataflow Gen2]
    MDF -->|executed by| PIPE[Pipeline Dataflow activity<br/>Spark runtime]
    G1[Power BI Dataflow Gen1] -->|Upgrade Wizard, in place| G2[Dataflow Gen2 CI/CD<br/>same ID and name]
    G2 --> REF[Refresh, rebind consumers]
```

## 🛠️ Configuration Steps

### MDF transforms (portal)

1. In the workspace select **New item > Dataflow Gen2** and create it.
2. Choose **Run Mapping data flow transforms** (ribbon **New** group) or the **Run Mapping data flow transforms (ADF Mapping Data Flows)** tile.
3. Optionally turn on **Data flow debug** to preview data (initialization can take minutes).
4. Add a source, add transformations (aggregate, join, lookup, conditional split, derived column, pivot, window and others listed in the article), then add a sink.
5. **Validate**, then choose **Save** (the only action in **Save & run**).
6. Create a pipeline, add a **Dataflow** activity, select the dataflow and MDF query, set Spark compute sizing and sink properties, validate, publish and run or schedule it.

To pass a Variable library value, add it to the pipeline's library variables and set the MDF parameter to the pipeline expression `@pipeline().libraryVariables.<name>` (String, Integer, Boolean, DateTime and Guid only). Variables cannot change the connections or items used by MDF sources and sinks.

Before deleting a dataflow that holds MDF transforms, remove Dataflow activities that reference it (and permanently delete deleted pipelines from the recycle bin).

Supported connectors include Azure Blob, ADLS Gen1/Gen2, Azure SQL Database and Managed Instance, Synapse, Cosmos DB for NoSQL, Data Explorer, MySQL and PostgreSQL, Snowflake, Amazon S3, SFTP, generic REST, Fabric Lakehouse and Warehouse (see the article for authentication types).

### Upgrade Wizard (portal)

1. In the workspace, open the ellipsis on the Gen1 dataflow and select **Upgrade to Dataflow Gen2**.
2. Review the overview, then **Get Started**.
3. Select the Gen1 dataflows; review the **Status** (Ready to migrate, Needs Attention, Upgrade unavailable) and fix blockers such as more than 50 enabled queries.
4. **Review**, then **Upgrade**; watch **Monitor** and optionally **Download upgrade report**.
5. After the upgrade: refresh each upgraded dataflow (it holds no data until refreshed), open and save each downstream dataflow to rebind it, and complete Needs Attention actions.

If you want to keep the original Gen1, use **Save As** to create a Gen2 (CI/CD) copy instead of upgrading in place.

## ⚠️ Limitations

- **Upgrade is irreversible.** Gen1 cannot be recovered; a failed upgrade restores Gen1 but blocks a retry for 24 hours; the replaced Gen1 stays soft-deleted for up to 30 days, during which outbound access protection cannot be enabled on the workspace.
- **Historic data is not carried over**: Gen1 stored data is a cache; configure a data destination and refresh.
- **Incremental refresh settings are not carried over**; DirectQuery on Gen2 is unsupported; linked-entity cascade refresh is unsupported; the legacy **Power BI Dataflows** connector cannot read a Gen2 (CI/CD) item, so move consumers to **Power Platform Dataflows** (adds a `Source{[Id = "Workspaces"]}[Data]` navigation step).
- Workspace Viewers cannot consume tables from the upgraded dataflow; Power BI REST API callers must move to Fabric REST API endpoints.
- MDF: see the restriction list in the availability table. Cap of 50 enabled queries applies to Gen2 (CI/CD).

## 💰 Cost Considerations

MDF transforms run on Spark and bill under Dataflow Gen2 pricing; Gen2 uses a different compute and billing model than Gen1 (staging in lakehouse and warehouse compute), so validate refresh duration and capacity unit use after migrating. See [Dataflow Gen2 pricing](https://learn.microsoft.com/fabric/data-factory/pricing-dataflows-gen2).

## 🔗 Related Documents

- [Dataflow Gen2](dataflow-gen2.md) -- core Dataflow Gen2 authoring and destinations
- [Data Factory Pipeline Orchestration](data-factory-pipeline-orchestration.md) -- the pipeline that executes MDF transforms
- [Migration Patterns](../best-practices/migration-patterns.md) -- repo migration guidance (still describes manual recreation of Mapping Data Flows; superseded by this page)
- [Synapse to Fabric tutorial](../tutorials/41-synapse-to-fabric/README.md) -- same caveat

---

> 📝 **Document Metadata**
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
