---
hero: assets/heroes/features.svg
hero_alt: Fabric feature - Premium semantic model features, XMLA, scale-out, backup and migration
type: feature
---
# 🧱 Semantic Model Premium Features

<div align="center" markdown>

**OneLake Integration, Query Scale-Out, Large Storage Format, XMLA Endpoint, Automatic Aggregations, Backup and Restore, and Azure Analysis Services Migration**

![Category](https://img.shields.io/badge/Category-Power_BI-yellow?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-17` | **Version:** 1.0.0

---

## 🎯 Overview

Seven capabilities of Power BI semantic models depend on a paid capacity or license rather than on a workspace setting alone. This page covers each one: what it does, what it needs, how to turn it on, and where it stops. Direct Lake models, composite models and Semantic Link are covered on their own pages (see [Related documents](#related-documents)).

For the casino POC, the slot telemetry model is the natural candidate. A model that holds years of slot activity can use the large storage format and scale-out for floor-manager reports at shift change, and OneLake integration can hand the same imported tables to the data science team as Delta tables. This page does not give measurements for any of that, because none were taken in a Fabric tenant.

## ✅ Availability and Verification (2026-12-17)

> The page's **Status** badge describes authoring progress only. Stages come from the Microsoft Learn articles below, each read in full on 2026-12-17. "No stage stated" means the article carries no preview or GA label; the capability matrix records these rows as `ga` on that basis alone, which is an absence of a preview label and not a statement of GA. Commercial documentation does not establish GCC, GCC High or FedRAMP availability. Nothing here was run in a Fabric tenant.

| Capability | Stage | Date read | Official source | Matrix row |
|---|---|---|---|---|
| OneLake integration for semantic models | No stage stated | 2026-12-17 | [OneLake integration for semantic models](https://learn.microsoft.com/fabric/enterprise/powerbi/onelake-integration-overview) | `analytics-pbi-semantic-model-onelake-integration` (ga) |
| Semantic model query scale-out | No stage stated | 2026-12-17 | [Power BI semantic model scale-out](https://learn.microsoft.com/fabric/enterprise/powerbi/service-premium-scale-out) | `analytics-pbi-semantic-model-query-scale-out` (ga) |
| Large semantic model storage format | No stage stated | 2026-12-17 | [Large semantic models in Power BI Premium](https://learn.microsoft.com/fabric/enterprise/powerbi/service-premium-large-models) | `analytics-pbi-large-semantic-model-storage-format` (ga) |
| XMLA endpoint | No stage stated | 2026-12-17 | [Semantic model connectivity with the XMLA endpoint](https://learn.microsoft.com/fabric/enterprise/powerbi/service-premium-connect-tools) | `analytics-pbi-xmla-endpoint` (ga) |
| Automatic aggregations | No stage stated | 2026-12-17 | [Automatic aggregations](https://learn.microsoft.com/fabric/enterprise/powerbi/aggregations-auto) | `analytics-pbi-automatic-aggregations` (ga) |
| Semantic model backup and restore | No stage stated | 2026-12-17 | [Back up and restore semantic models with Power BI Premium](https://learn.microsoft.com/fabric/enterprise/powerbi/service-premium-backup-restore-dataset) | `analytics-pbi-semantic-model-backup-restore` (ga) |
| Azure Analysis Services migration | No stage stated | 2026-12-17 | [Migrate Azure Analysis Services to Power BI](https://learn.microsoft.com/fabric/enterprise/powerbi/aas-pbi-migration-overview) | `analytics-pbi-aas-migration` (ga) |

None of the seven articles shows a preview banner or a stage word. The walk's 2026 monthly summary headings (`validation/capability-matrix-walk-2026-12-17/monthly-headings.yaml`) contain no heading for any of these seven capabilities, so there is no blog stage to compare against and no disagreement to report between Learn and the blog.

Two points where the Learn articles do not line up with each other are worth knowing before a demo:

- Fabric F capacities. The large storage format, scale-out, XMLA and OneLake integration articles name Fabric F SKUs. The automatic aggregations article lists "Power BI Premium per capacity, Premium per user, and Power BI Embedded" and does not name F SKUs. The backup and restore article names only Premium and Premium Per User, and the Azure Analysis Services migration article names Premium per capacity, Premium Per User and Embedded. Whether those three work on an F capacity is not stated by those articles; confirm in a test workspace first.
- Premium P SKU retirement is tracked separately in the capacity rows of the matrix. These articles still use "Premium" wording that predates the move to F SKUs.

## ⚙️ How it works

The seven capabilities depend on each other. The large storage format is a prerequisite for scale-out and for the Azure Analysis Services migration, and XMLA read-write is the route for backup and restore, scripted exports and the migration.

```mermaid
flowchart LR
    LSF["Large storage format"] --> SO["Query scale-out"]
    LSF --> MIG["AAS migration"]
    XMLA["XMLA read-write"] --> BR["Backup and restore"]
    XMLA --> MIG
    ADLS["ADLS Gen2 on workspace"] --> BR
    ADLS --> MIG
    IMP["Import tables"] -->|refresh| OLI["OneLake integration: Delta tables"]
    DQ["DirectQuery tables"] -->|training and refresh| AGG["Automatic aggregations cache"]
```

### OneLake integration

Import tables of a semantic model are also written to OneLake as Delta tables, so T-SQL, Python, Spark, R and low-code tools can read the same data that feeds the reports. Learn says it works on Power BI Premium P and Fabric F SKUs only, not on Pro, Premium Per User or Embedded A/EM SKUs, and that the workspace needs an import semantic model on such a capacity.

To turn it on, open the semantic model settings, expand OneLake integration, set the slider to On and select Apply. Two tenant settings matter: Users can create Fabric items (on by default, can be set at organization or capacity level; turning it off stops exports for models already configured) and Semantic models can export data to OneLake (applies to the whole organization). At least one manual or scheduled refresh must run before any Delta table appears. A model with XMLA read-write on can also export through a TMSL `export` command with `"layout": "delta"`. Other Fabric items can then create OneLake shortcuts to the exported tables from a lakehouse, including from other workspaces and, through OneLake data sharing, from other tenants.

Limits from the article:

- Measures, DirectQuery tables, hybrid tables, calculation group tables and system managed aggregation tables are not exported.
- Models in workspaces with bring your own encryption keys are not supported, and Multi-Geo capacities are not yet supported.
- Delta tables are only as fresh as the last successful refresh. Old table versions are deleted after three days, so a reader pinned to an older version has to move forward.
- Currency values with more than 18 decimal places can lose precision.
- Access follows the model: workspace Admins, Members and Contributors, and users with direct Write permission, can read the exported folder. If the model has RLS or OLS roles, only those write-access users can read the OneLake copy; without roles, users with Read plus Build can also read it.

Direct Lake: the article points to the Direct Lake overview only for its comparison of storage modes, and says nothing else about the two together. See [Direct Lake](direct-lake.md).

### Query scale-out

Scale-out hosts one or more read-only replicas of a model in the same capacity, so report queries are spread across them while refreshes and writes go to the read-write model. Replica count follows CU consumption: Learn says an F64 capacity typically does not scale beyond one read-only replica, because one node can supply all the CUs that SKU allows, while F256 and F1024+ capacities are more likely to add a second replica. Throttling also stops new replicas from being created.

Prerequisites: the tenant setting Scale-out queries for large semantic models (on by default), a workspace on PPU, a P SKU, an A SKU or an F SKU, and the large storage format enabled on the model. Scale-out is on for the tenant by default but off for each model; the article says to enable it per model with the Power BI REST API (the `queryScaleOutSettings` property, `maxReadOnlyReplicas`), using the MicrosoftPowerBIMgmt PowerShell module. A separate article covers configuration and sync.

Behavior to plan for:

- By default Power BI Desktop and live-connection reports use a read-only replica; XMLA clients and refreshes use the read-write model. Append `?readonly` or `?readwrite` to the connection to choose.
- Scheduled and on-demand refreshes always sync the replicas. REST API and XMLA refreshes sync only if `autoSyncReadOnlyReplicas` is true; otherwise call the sync REST API.
- With automatic sync off, changes to roles, role membership, data sources, and OLS or dynamic RLS expressions are not supported. Disable scale-out, make the change, wait a few minutes, then enable it again.
- Turning off the large storage format turns off scale-out and loses sync information.
- Client minimums apply, for example SSMS 19.0, Power BI Desktop June 2022 and MSOLAP 16.0.20.201.

### Large semantic model storage format

The default size limit is 1 GB. With the large storage format, Learn says a model can grow to the capacity size or to the maximum the capacity admin sets, and that the setting is required for models to grow beyond 10 GB. It is available on all Fabric F SKUs, Premium P SKUs and Embedded A SKUs, and for PPU and Pro workspaces on reserved capacity (where the limit stays 1 GB). Power BI Desktop upload stays limited to 10 GB; the model grows in the service on refresh.

To turn it on for a model: publish it, then in the service open the semantic model settings, expand Large semantic model storage format, set the slider to On and select Apply. A workspace default is available under workspace settings, Premium, Default storage format, in supported regions, and PowerShell (`Set-PowerBIDataset -TargetStorageMode PremiumFiles`) also works. Enable it for models you will write to through XMLA even when they are small, because the article says it can speed up XMLA writes.

Related behavior: inactive models are evicted from memory so the total of all model sizes can exceed capacity memory, though one model is still bound by the SKU memory limit. On-demand load pages in only the data a query needs, and is on by default for large models. The default segment size is 8 million rows, the same as Azure Analysis Services.

Limits: only in regions with Azure Premium Files Storage (the article lists them), push semantic models are not supported, a workspace with a large model must stay in its region, a model near half the capacity size can run out of memory during refresh (use enhanced refresh or XMLA for fine-grained refresh), the workspace default cannot be set through REST, and the feature is not available for US Government DoD.

### XMLA endpoint

The XMLA endpoint exposes a workspace to Analysis Services client tools: SSMS, Visual Studio Analysis Services projects, Tabular Editor, ALM Toolkit, DAX Studio, Excel, PowerShell and the Deployment Wizard. Read-only is on by default for the semantic models workload of a capacity. Read-write adds metadata scripting, deployment, fine-grained refresh and partition management; Learn notes that XMLA refresh is not subject to the 48-refreshes-per-day or the scheduled refresh timeout limits of the service.

To turn on read-write for a capacity: Admin portal, OneLake catalog, Govern, Capacities, Power BI Premium, pick the capacity, expand Workloads, set XMLA Endpoint to Read Write. For PPU it is under Premium Per User, Semantic model workload settings. The tenant setting Allow XMLA endpoints and Analyze in Excel with on-premises semantic models must also be on (it is by default). The workspace connection string looks like `powerbi://api.powerbi.com/v1.0/<tenant>/<workspace>`, and the Workspace Connection copy button is under workspace settings, Premium.

Limits from the article:

- A write operation on a model authored in Power BI Desktop prevents it from being downloaded as a PBIX again. Keep the original file. Writes also need enhanced metadata.
- Default semantic models cannot be changed through XMLA. Models with a live connection to Analysis Services or another Power BI model, push models and Excel workbook models are not reachable.
- Service principals can automate deployment and refresh but cannot be members of RLS or OLS roles. Data source credentials cannot be set through XMLA; set them in the service.
- Server name aliases are not supported, and operations that need Analysis Services server admin rights are not supported.
- Single-user tools need a PPU license unless the model is on a Premium capacity; a multi-user application on PPU must sign each user in.

### Automatic aggregations

For a DirectQuery model, Power BI trains on a seven-day query log and builds an in-memory aggregation cache so most report queries do not reach the source. Queries that miss the cache go to the source as normal DirectQuery. It builds on user-defined aggregations, and the two can coexist.

Requirements: Premium per capacity, PPU or Embedded (F SKUs are not named, see the note above), enhanced metadata, DirectQuery or composite mode (applied to the DirectQuery connection only), and one of these sources: Azure SQL Database, Azure Synapse dedicated SQL pool, SQL Server 2019 or later, Google BigQuery, Snowflake, Databricks, Amazon Redshift. Only the model owner can configure it (a workspace admin can take over ownership). Turn it on in model settings, enable training and schedule one or more refreshes (up to 48 a day); the first refresh of each day or week period also runs training, and Train and Refresh Now runs both on demand. A slider sets the percentage of queries to serve from the cache.

Limits: training stops at 60 minutes and resumes next time; it is not available in Power BI Desktop; settings do not copy through deployment pipelines and must be set again at the target stage; republishing a PBIX drops the system aggregation tables; a model with the feature on cannot be downloaded as PBIX; do not use it with single sign-on sources that apply per-user security, with hybrid-only models, or with Dynamic M query parameters; calculated columns and Azure Synapse external tables are not considered. Dimension tables in Dual mode and fact tables in DirectQuery are recommended.

Direct Lake: the article does not mention Direct Lake. It targets DirectQuery sources, and the model owner should treat the two as separate designs. See [composite models](composite-models.md) for the DirectQuery and Import mix it supports.

### Backup and restore

Backup and restore writes semantic model backups (`.abf` files) to an Azure Data Lake Storage Gen2 account attached to the tenant or workspace, using XMLA tools. Learn says the Power BI interface has no backup or restore option, and that it needs a Premium or PPU capacity because of the XMLA dependency. It frames the feature as a migration path from Azure Analysis Services and a way to cover corruption, data retention and tenant moves.

Setup: attach an ADLS Gen2 account at the tenant or workspace level (the same connection used for dataflow storage), then back up and restore from SSMS or another XMLA tool. Power BI creates a `power-bi-backup` container with a folder named after the workspace. Workspace Admin, Member or Contributor roles, or direct Write on the model, can back up; restoring to a new model needs workspace Admin. Renaming a workspace renames the folder, unless one with that name already exists.

Limits:

- The storage account cannot be in a VNet and cannot have the firewall on. Disabling Shared Key authorization on the account can cause an error.
- Restore produces a Large Model (Premium) database and only the enhanced format (V3) model is supported.
- Roles without Read permission fail a restore unless `ignoreIncompatibilities` is set in a TMSL command (SSMS has no setting for it). If memory is short, `forceRestore` unloads the existing model.
- Reconnecting a storage account that was used before requires renaming or moving the old backup folder first.
- For a model stuck in metadata-only mode, the article describes restoring from version history, or scripting the model out and republishing it.

Place the storage account in the capacity region to avoid cross-region transfer cost, and check residency rules for Multi-Geo.

### Azure Analysis Services migration

Power BI can pair an Azure Analysis Services server with a workspace and migrate model databases to semantic models. The migration backs up the model to the server's storage account, copies the backup to the workspace ADLS Gen2 account, and restores it. Metadata, data as of the last refresh, roles (including UPNs), Build permission for Read role members and Write permission for Administrator role members come across. Service principals do not, and redirection is a separate step.

Prerequisites: same tenant; Server administrator on the Analysis Services server plus Owner or Contributor on the subscription; backup enabled on the server with a storage container; a Premium per capacity, PPU or Embedded workspace with Workspace admin rights; ADLS Gen2 connected to the workspace; large storage format on; XMLA read-write on the capacity; and a gateway if the server uses one. Start in Power BI settings, Azure Analysis Services migrations, New Migration, pick the server and workspace, then toggle each database and select Migrate. Up to five databases migrate at once.

After the migration: enable server redirection (client tools reach the Power BI model under the old server name; the server must be running and the person enabling it must be server and workspace admin), rebind live-connect reports in the service, test, then pause the server. Redirection needs minimum client versions (for example SSMS 19.0.2, Excel 16.0.15826.10000).

Limits: migrated models cannot be downloaded as PBIX; a table and a Power Query M expression with the same name make the restore fail; deleting a server with redirection on is not supported; the article says the PowerShell cmdlets for redirection are pending release.

## 🛠️ Setup order

For a model that will use several of these, the order that satisfies the prerequisites is:

1. Put the workspace on a Fabric or Premium capacity and enable the large storage format.
2. Enable XMLA read-write for the capacity and attach an ADLS Gen2 account to the workspace.
3. Enable OneLake integration or automatic aggregations, depending on whether the model is import or DirectQuery.
4. Enable scale-out through the REST API once the model is large format and in use.
5. Take a first backup with SSMS before changing the model through XMLA.

## ⚠️ Limitations

- The matrix and this page record these seven as no stage stated. That is a missing label, not a confirmed GA.
- F SKU support is explicit for OneLake integration, scale-out, the large storage format and XMLA. It is not stated for automatic aggregations, backup and restore, or the Azure Analysis Services migration.
- Features that rewrite metadata through XMLA (write operations, automatic aggregations, migration) block PBIX download of the model.
- Nothing on this page was executed in Fabric. No tenant setting was changed.

## Related documents

- [Direct Lake](direct-lake.md): the storage mode that reads Delta tables from OneLake without an import copy.
- [Composite models](composite-models.md): mixing Import, DirectQuery and Dual tables, which the automatic aggregations article supports.
- [Semantic Link](semantic-link.md): reading and refreshing semantic models from notebooks.

## 📚 References

| Topic | Microsoft Learn |
|---|---|
| OneLake integration | [onelake-integration-overview](https://learn.microsoft.com/fabric/enterprise/powerbi/onelake-integration-overview) |
| Query scale-out | [service-premium-scale-out](https://learn.microsoft.com/fabric/enterprise/powerbi/service-premium-scale-out) |
| Large semantic models | [service-premium-large-models](https://learn.microsoft.com/fabric/enterprise/powerbi/service-premium-large-models) |
| XMLA endpoint | [service-premium-connect-tools](https://learn.microsoft.com/fabric/enterprise/powerbi/service-premium-connect-tools) |
| Automatic aggregations | [aggregations-auto](https://learn.microsoft.com/fabric/enterprise/powerbi/aggregations-auto) |
| Backup and restore | [service-premium-backup-restore-dataset](https://learn.microsoft.com/fabric/enterprise/powerbi/service-premium-backup-restore-dataset) |
| Azure Analysis Services migration | [aas-pbi-migration-overview](https://learn.microsoft.com/fabric/enterprise/powerbi/aas-pbi-migration-overview) |
