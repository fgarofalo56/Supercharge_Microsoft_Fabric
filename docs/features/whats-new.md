---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — What's New — Latest Microsoft Fabric Release Highlights
type: feature
---
# 🆕 What's New in Microsoft Fabric — Release Highlights

<div align="center" markdown>

**Curated, POC-Relevant Snapshot of the Latest Fabric Releases — Grounded in Microsoft Learn**

![Category](https://img.shields.io/badge/Category-Release_Tracking-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Active-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)
![Cutoff](https://img.shields.io/badge/Cutoff-2026--12--05-informational?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-17` | **Release-tracker cutoff:** `2026-12-05` | **Version:** 1.3.0

---

## 🎯 Purpose

This page tracks the **latest Microsoft Fabric releases that matter to this POC**, distilled from the official [What's new in Microsoft Fabric](https://learn.microsoft.com/fabric/fundamentals/whats-new) and the [Fabric Updates Blog](https://community.fabric.microsoft.com/category/fabricupdatesblogs/blog/fbc_fabricupdatesblogs). It is a **point-in-time snapshot with a release-tracker cutoff of 2026-12-05** — Microsoft Learn is the live source of truth. Per-capability availability for this repo is recorded row by row in the [capability coverage matrix](../validation/fabric-capability-coverage.yaml) and explained in the [capability audit](../validation/fabric-capability-audit.md); where this page and the matrix differ, the matrix is the reconciled record. Nothing listed here has been **executed in Fabric** by this repo, except the governance and safe public sharing entry below; the capability-refresh walkthroughs give local simulations and portal checklists. Each entry notes whether this repo already covers the capability or links to where it does.

> **Rule of thumb:** Fabric ships fast. Before relying on any entry here, confirm current GA/preview status on Microsoft Learn.

---

## 🗓️ 2026-12-17: capability matrix follow-ups

This entry records a documentation check of this repo, not a Microsoft release. The 2026 monthly feature summaries were compared with Microsoft Learn and the [capability coverage matrix](../validation/fabric-capability-coverage.yaml), which now holds 579 rows (18 added). Learn decides the stage when the two disagree. Nothing here was run in Fabric. Details are in the [audit](../validation/fabric-capability-audit.md#matrix-follow-ups-2026-12-17).

### Stages that changed in this repo

| Capability | Was | Now | Source (read 2026-12-17) |
|---|---|---|---|
| Copy job read-only CDC from Snowflake (`dm-copyjob-cdc-snowflake`) | Public preview | GA | Release tracker, September 2026 GA entry. The article title still says (Preview) and was last edited on 2026-09-10. [Learn](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| Copy job SCD Type 2 write method (`dm-copyjob-scd2`) | Public preview | GA | Release tracker, September 2026 GA entry. The article still says preview and was last edited on 2026-09-10. [Learn](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| Copy job: SQL CDC custom capture instance names (`dm-copyjob-custom-capture-names`) | Unconfirmed | GA | Release tracker, September 2026 GA entry, and the Azure SQL Database CDC article (2026-10-27). [Learn](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| Lakehouse maintenance pipeline activity (OPTIMIZE / VACUUM) (`analytics-lakehouse-maintenance-activity`) | Unconfirmed | GA | Release tracker, September 2026 GA entry. The (Preview) text in the table maintenance article was last edited on 2026-09-09. [Learn](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| Scalar user-defined functions in Warehouse and SQL analytics endpoint (Expression Block and Scalar UDF inlining) (`analytics-warehouse-scalar-udfs`) | Unconfirmed | Public preview | Release tracker preview table; Fabric July and September 2026 feature summaries. The T-SQL articles state no stage. [Learn](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| Data agent topics, schema object descriptions and NL2SQL on the standard runtime (`intel-data-agent-topics-nl2sql-rows`) | Public preview | GA | Data agent runtime article (2026-12-11) and the release tracker, December 2026. The preview-runtime features stay in their own preview row. [Learn](https://learn.microsoft.com/fabric/data-science/data-agent-runtime) |
| Capacity Metrics app On-demand Compute page (`ops-capacity-metrics-on-demand-compute-pages`) | GA | Public preview | The page's own article, titled (preview) (2026-11-06). The Spark pages are a separate ga row. [Learn](https://learn.microsoft.com/fabric/enterprise/metrics-app-on-demand-compute-page) |

Two capabilities were split from a GA row because their own article says preview: Copy job CDC from [Azure SQL Database](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-azure-sql-database) (SQL Managed Instance and SQL Server stay GA) and [workspace identity sign-in for Airflow jobs](https://learn.microsoft.com/fabric/data-factory/apache-airflow-jobs-workspace-identity).

### Announced as GA in a blog post, still preview on Learn

| Capability | Post | Learn on 2026-12-17 |
|---|---|---|
| Direct Lake calculated columns and tables | Power BI December 2026 | [Preview](https://learn.microsoft.com/fabric/fundamentals/direct-lake-overview) |
| Fabric Apps backend | Fabric November 2026 | [Preview in the release tracker](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| Dataflow Gen1 upgrade wizard | Fabric November 2026 | [Preview in the release tracker](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| Activator rules on warehouse SQL queries | Fabric November 2026 | [Preview](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/activator-create-activators) |
| Dataflow Gen2 AI prompt transform | Fabric March 2026 | [Preview](https://learn.microsoft.com/fabric/data-factory/dataflow-gen2-migrate-from-dataflow-gen1) |
| Alerts from Anomaly Detector | Fabric August 2026 | [The detector is preview](https://learn.microsoft.com/fabric/real-time-intelligence/anomaly-detection) |
| Connection authentication and tenant allowlists | Fabric September 2026 | [Preview](https://aka.ms/fabric-authentication-allowlist) |

This repo keeps the Learn stage for all of them.

### New pages

- [Eventhouse shortcuts and storage](eventhouse-shortcuts-and-storage.md)
- [Semantic model Premium features](semantic-model-premium-features.md)
- [Notebook and Spark features](notebook-and-spark-features.md)

---

## 🗓️ 2026-12-15 — Capability matrix walk: stage corrections and open conflicts

This entry records a documentation audit of this repo, not a Microsoft release. The [capability coverage matrix](../validation/fabric-capability-coverage.yaml) was walked against the Microsoft Learn tables of contents for the sections that had been only partly read. It held 561 rows (102 added), and 33 of its 38 source sections are fully enumerated. Nothing here was run in Fabric. Method, limits and the full conflict list are in the [audit](../validation/fabric-capability-audit.md#source-universe-walk-2026-12-15).

### Stage corrections

| Capability | Was | Now | Source (read 2026-12-15) |
|---|---|---|---|
| Data agent in Foundry Agent Service | Public preview | Deprecated: the article says the integration is retiring, replaced by the Fabric IQ tool, and unsupported from 2026-11-06 | [/fabric/data-science/data-agent-foundry](https://learn.microsoft.com/fabric/data-science/data-agent-foundry) |
| Azure Monitor data collection rules to a Fabric eventhouse | Public preview | Retired on 2026-09-01; the article points to Mirror Azure Monitor (preview) | [/azure/azure-monitor/vm/send-fabric-destination](https://learn.microsoft.com/azure/azure-monitor/vm/send-fabric-destination) |
| Database Hub query performance telemetry | GA | Public preview: the article is titled "(preview)" | [/fabric/database/hub/microsoft-sql-query-performance-monitoring-telemetry](https://learn.microsoft.com/fabric/database/hub/microsoft-sql-query-performance-monitoring-telemetry) |
| Power BI Desktop for Apps | Roadmap | Public preview: a published article carries the label | [/fabric/apps/create-app-power-bi-desktop](https://learn.microsoft.com/fabric/apps/create-app-power-bi-desktop) |
| Customer-managed keys in BYOK-capacity workspaces | Unconfirmed (grouped with Eventhouse CMK) | Public preview; Eventhouse CMK is now a separate GA row | [/fabric/security/workspace-customer-managed-keys](https://learn.microsoft.com/fabric/security/workspace-customer-managed-keys) |

### Conflicts re-checked and still open

Update 2026-12-17: warehouse scalar UDFs are settled as public preview (see the entry above).

Update 2026-12-21 (#253): the Extensibility Toolkit is settled as GA. The body of the Fabric March 2026 feature summary says that after six months in preview, partners and customers can publish custom workloads to production with full Microsoft support, and Learn states no stage. The same re-read also settled three rows that are not in this table: OneLake files as a Foundry knowledge source is GA (the Azure AI Search migration guide lists the indexed OneLake knowledge source as generally available in API version 2026-04-01), OAP data connection rules stay GA (the release tracker's September 2026 GA entry for Eventhouse outbound access protection works through them), and Fabric Apps built-in metrics are public preview (named in the tracker's Fabric Apps functions and connectors preview entry). The Terraform provider and external data sharing are still open.

Each of these was re-read on 2026-12-15. Official sources still disagree or say nothing about stage, so the matrix keeps the row `unconfirmed` and this repo does not call the capability GA or preview. Confirm on Microsoft Learn before relying on any of them.

| Capability | What the sources say |
|---|---|
| Terraform provider (`ops-terraform-provider`) | The current Learn articles (cicd overview, best practices, REST articles) carry no stage label. The only explicit stage statement is a 2024 release-plan entry saying public preview, and that page now returns a JavaScript shell that could not be re-read. |
| Extensibility Toolkit (`ops-extensibility-toolkit`) | Settled as GA on 2026-12-21 (see the update above). On 2026-12-15 the overview had no stage banner and the workspace-level additional-workloads setting was labelled preview; that setting belongs to workload assignment, a separate row. |
| Warehouse scalar UDFs (`analytics-warehouse-scalar-udfs`) | The release tracker says scalar UDFs are a preview feature. develop-scalar-functions, how-to-inline-udf and the T-SQL CREATE FUNCTION reference carry no label; only external UDFs are labelled preview there. |
| External data sharing (`ops-external-data-sharing`) | The overview and enable articles carry no label, while the tenant settings index still describes the accept setting with 'the security limitations of this preview feature'. |

Two more from the same list were resolved: the Snowflake mirroring limit of 1,000 tables is still documented, on the limitations page ([/fabric/mirroring/snowflake-limitations](https://learn.microsoft.com/fabric/mirroring/snowflake-limitations)); and Eventhouse customer-managed keys are GA while CMK in BYOK-capacity workspaces is preview (table above).

The walk recorded 26 conflicts in total, including Fabric Apps (the release tracker says preview, most Apps articles carry no label), Database Hub (the overview says GA, its monitoring articles say preview) and Copy job CDC for Azure SQL Database (sibling articles disagree). The audit lists all of them.

---


## 🗓️ 2026-12-14 — New in this repo: governance and safe public sharing

This entry records what this repo now documents and demonstrates. It is not a Microsoft release, and it adds no new product claims: the citations are on the linked pages. Everything below was simulated locally. Part of it was also run live in a demo tenant on 2026-12-14; see [Live evidence (2026-12-14)](../use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14) for what ran and what did not.

| Addition | What it is |
|----------|------------|
| **Exposure and governance feature pages** | [Public sharing exposure controls](public-sharing-exposure-controls.md), [Fabric tags](fabric-tags.md) and [Sensitivity labels and information protection](sensitivity-labels-information-protection.md). Each control is described as one that blocks, alerts or describes, with availability and licensing per capability. |
| **Security best practices** | [Preventing public data exposure](../best-practices/security/preventing-public-data-exposure.md) and the [public release approval and incident runbook](../best-practices/security/public-release-approval-and-incident-runbook.md). |
| **Demo group with scanner and sweep** | [Safe public sharing walkthrough](../tutorials/capability-refresh/operations/09-safe-public-sharing/README.md): an offline model exposure scanner and an embed-code sweep run against local fixtures. |
| **Use case** | [Public health safe sharing](../use-cases/governance/public-health-safe-sharing.md): a governed aggregate model next to a deliberately over-wide anti-pattern model. |
| **Deployer governance** | `governance plan`, `apply`, `restore` and `scan` in the demo deployer, plan-only by default. See [Demo Hub governance](../demo-hub/governance.md). |

---

## 🗓️ December 2026 — US Government

| Feature | Status | POC relevance |
|---------|--------|---------------|
| **Commercial Microsoft Fabric for US Government GCC customers** | ✅ Available (signed amendment) | Eligible Microsoft 365 GCC organizations get the **full** Fabric platform (all workloads, OneLake, Direct Lake, data agents, Copilot) in the commercial cloud, **FedRAMP High authorized**. Power BI stays in GCC (`app.powerbigov.us`); Fabric runs at `app.fabric.microsoft.com`. It's one Entra identity across two isolated environments. GCC Pro/PPU licences map 1:1 at no charge, and the F SKU is bought in a commercial Azure subscription. It isn't hosted in Azure Government regions and isn't designed for CJIS/DFARS/CMMC. Covered in [Commercial Fabric for GCC](federated-fabric-gcc.md). See [Microsoft Learn](https://learn.microsoft.com/fabric/enterprise/us-government-community-cloud-medium). |
| **Microsoft Fabric for US Government GCC High** | ✅ Available (subset) · FedRAMP High under assessment | US Gov Virginia and US Gov Texas, at `app.high.powerbigov.us`. It covers Data Engineering, Data Factory, Warehouse, SQL database, Power BI with Direct Lake, Real-Time Intelligence and ML. **Not supported:** CMK, outbound access protection, workspace identity, workspace monitoring, Fabric IQ, workspace Private Link, User Data Functions. Shortcuts are limited to ADLS Gen2/Blob, mirroring to Azure SQL DB. Covered in [Fabric for US Government](fabric-us-government.md) and [Choosing a Fabric cloud environment](../decisions/fabric-cloud-environment.md). See [Microsoft Learn](https://learn.microsoft.com/fabric/enterprise/us-government-community-cloud-high). |

DoD (IL5/IL6) and air-gapped environments: not announced as of December 2026.

---

## 🗓️ November 2026

| Feature | Status | POC relevance |
|---------|--------|---------------|
| **Database Hub** | ✅ GA (Database agents: 🔵 Preview) | Unified operational view of database estates across Azure, Fabric, on-premises and supported multicloud sources. Replaces the earlier Early Access description. See [Database Hub](database-hub.md) and the [operational databases and hub walkthrough](../tutorials/capability-refresh/data-movement/07-operational-databases-hub/README.md). |
| **Publish and consume Business Events from Eventstream** | ✅ GA | Eventstream publishes business events and consumes them as a source in Real-Time hub. **Status differs by item:** the Activator publisher stays 🔵 Preview. See [Business Events in Real-Time Intelligence](real-time-intelligence.md) and the [business events walkthrough](../tutorials/capability-refresh/intelligence/02-business-events/README.md). |
| **Workspace-level surge protection** | ✅ GA | Capacity admins cap a workspace's compute, block excessive consumers and exempt mission-critical workspaces. Capacity-level protection is a separate, earlier feature. See [Capacity surge and billing](capacity-surge-and-billing.md) and the [capacity, surge and cost walkthrough](../tutorials/capability-refresh/operations/01-capacity-surge-cost/README.md). |
| **Mapping Data Flow transforms in Dataflow Gen2** | ✅ GA | Author and run Spark-based transforms, and use the built-in migration experience for eligible Azure Data Factory and Synapse pipelines. Check networking limitations first. See [Dataflow Gen2 migration and upgrade](dataflow-gen2-migration-and-upgrade.md) and the [migration assessment walkthrough](../tutorials/capability-refresh/data-movement/05-migration-assessment/README.md). |
| **SQL analytics endpoint metadata sync** | ✅ Released (tracker gives no stage label) | Improved data freshness and performance. See the [warehouse performance and SQL endpoint walkthrough](../tutorials/capability-refresh/analytics/07-warehouse-performance-sql-endpoint/README.md). |
| **Power BI November 2026 update** | Mixed | OneDrive/SharePoint integration for PBIX files and visual style presets are ✅ GA; card trend charts, Gantt chart updates and Power BI Desktop for Apps are 🔵 Preview. Standalone and app-scoped Power BI Copilot retirement is announced for January 2027. See the [Power BI monthly update](https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update) and the [semantic models and reports walkthrough](../tutorials/capability-refresh/analytics/08-semantic-models-direct-lake-reports/README.md). |

The release tracker lists no separate October 2026 entries.

---

## 🗓️ September 2026 — Copy job, Dataflows and platform GA wave

The September GA wave is large; these are the entries this POC covers. Walkthroughs live under [Capability Refresh](../tutorials/capability-refresh/data-movement/index.md).

| Feature | Status | POC relevance |
|---------|--------|---------------|
| **Copy job CDC** (inserts, updates, deletes) | ✅ GA for SQL Server, Azure SQL Managed Instance and Snowflake sources | Distinct from watermark incremental copy. The Azure SQL Database, Oracle and BigQuery CDC connectors are 🔵 Preview per their Learn articles. SQL CDC custom capture names, custom staging, audit columns and workspace monitoring are GA. See [Copy job CDC](copy-job-cdc.md) and the [Copy job CDC walkthrough](../tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md). |
| **Copy job SCD Type 2** | ✅ GA | GA in the release tracker since September 2026. The Copy job CDC article still says preview; that text was last edited on 2026-09-10, before the announcement. |
| **Copy job connectors** (PostgreSQL, multi-folder, SharePoint folders) | ✅ GA | Same [Copy job walkthrough](../tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md). |
| **Materialized lake views** | ✅ GA | Refresh activity in pipelines and event-driven refresh remain 🔵 Preview. See [Materialized lake views](materialized-lake-views.md) and the [walkthrough](../tutorials/capability-refresh/analytics/04-materialized-lake-views/README.md). |
| **Custom Live Pools** and high-concurrency Livy, JDBC, ODBC and ADO.NET drivers | ✅ GA (🔵 preview on Runtime 2.0) | Custom Live Pools are GA per the release tracker; the Runtime 2.0 article lists them as preview for Runtime 2.0 workloads. See the [Spark runtime and compute walkthrough](../tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md). |
| **Fabric IQ in Microsoft 365 Copilot** | ✅ GA | Governed Power BI answers in Copilot Chat. Ontology integrations and the ontology MCP server stay 🔵 Preview. See [Fabric IQ conversational analytics](fabric-iq-conversational-analytics.md) and the [Copilot and MCP walkthrough](../tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/README.md). |
| **Fabric Core MCP Server** and **Fabric IQ MCP Server** | ✅ GA | Other Fabric MCP servers (Data Warehouse, OneLake, Data Factory, Eventhouse and Activator remote) are 🔵 Preview. See [Fabric MCP](fabric-mcp.md). |
| **OneLake catalog Govern experience** and **OneLake outbound access protection** | ✅ GA | See the [governance and catalog walkthrough](../tutorials/capability-refresh/operations/02-governance-catalog-policies/README.md). |

### September 2026 — earlier snapshot (retained)

| Feature | Status | POC relevance |
|---------|--------|---------------|
| **SQL query editor enhancements** | ✅ GA | Faster results grid, scalable object explorer + IntelliSense, autosave, bulk query management, `.sql` import/export, OneLake analytics + semantic model integration. See [SQL query editor](https://learn.microsoft.com/fabric/data-warehouse/sql-query-editor). |
| **Fabric networking communication policies Admin API** | ✅ GA | Tenant-wide, paginated view of workspace inbound/outbound networking policies. Supports the network-security posture in `docs/best-practices/security/`. See [List Networking Communication Policies](https://learn.microsoft.com/rest/api/fabric/admin/workspaces/list-networking-communication-policies). |
| **ODBC → ADBC driver transition** | ✅ GA | ADBC drivers for supported Power BI/Fabric connectors available for validation before ODBC is disabled. **Action:** validate connectors now. See [Transition from ODBC to ADBC](https://learn.microsoft.com/power-query/transition-to-adbc). |
| **Capacity Operation Events in Real-Time Hub** | 🔵 Preview | Operation-level telemetry for capacity consumption, throttling, workspaces, items. Feeds the capacity-monitoring guidance in `docs/best-practices/`. See [Explore capacity operation events](https://learn.microsoft.com/fabric/real-time-hub/explore-fabric-capacity-operation-events). |
| **Monitor for Fabric Data Warehouse** | 🔵 Preview | Unified active + historical query monitoring, Query Insights, one-click cancel. See [Monitor T-SQL queries](https://learn.microsoft.com/fabric/data-warehouse/monitor). |
| **Fabric Activator integration with warehouse SQL queries** | 🔵 Preview | Define conditions on query results and trigger actions. Extends the RTI alerting patterns in `notebooks/real-time/`. See [Set alerts on warehouse queries](https://learn.microsoft.com/fabric/real-time-intelligence/data-activator/set-alerts-warehouse-sql-query). |

---

## 🗓️ August 2026

| Feature | Status | POC relevance |
|---------|--------|---------------|
| **Activator rules in Eventstream** | ✅ GA | Create/edit/delete/open alert rules without leaving Eventstream. Covered in `docs/features/anomaly-detection-rti.md` and `notebooks/real-time/`. |
| **COPY INTO with workspace identity** | ✅ GA | Warehouse loads approved data from OneLake/ADLS Gen2 using workspace identity — aligns with this repo's Workspace Identity IaC (`infra/modules/security/workspace-identity.bicep`). See [COPY statement](https://learn.microsoft.com/fabric/data-warehouse/ingest-data-copy). |
| **Warehouse CI/CD 2.0** | 🔵 Preview | DacFx-based incremental extraction for Git integration + deployment pipelines. Complements `scripts/fabric-cicd-deploy.py`. See [Source control with Warehouse](https://learn.microsoft.com/fabric/data-warehouse/development-deployment). |
| **Modern Fabric Pipeline canvas** | 🔵 Preview | Improved navigation/layout for large pipelines. See [Pipeline canvas experience](https://learn.microsoft.com/fabric/data-factory/pipeline-canvas-experience). |
| **Git Integration Workspace Relation API** | 🔵 Preview | Automate parent/branched workspace relationships. See [Branch out experience](https://learn.microsoft.com/fabric/cicd/git-integration/branched-workspace). |

---

## 🗓️ July 2026

| Feature | Status | POC relevance |
|---------|--------|---------------|
| **Planning in Fabric IQ** | ✅ GA | Unified no-code planning, reporting, analytics. Covered in `docs/features/fabric-iq-planning.md`. |
| **Fabric IQ conversational analytics** | 🔵 Preview | Ask questions over governed semantic models in Microsoft 365 Copilot Chat. Covered in `docs/features/fabric-iq-conversational-analytics.md`. |
| **Fabric data agent public API** | 🔵 Preview | Manage data agents programmatically from CI/CD, portals, Functions. Covered in `docs/features/data-agent-api.md`. |
| **Resource Instance Rules for OneLake network security** | ✅ GA | Allow specific Azure resource instances to reach OneLake over the public endpoint while Fabric evaluates data permissions. See `docs/features/onelake-security.md`. |
| **OneLake item size reporting** | ✅ GA | Workspace storage report breaking down item/system/soft-deleted data and billing. Supports capacity + cost governance. |
| **fabric-cicd v1.2.0 bulk publish mode** | 🔵 Preview | Publish multiple items in one bulk-import API call. Directly relevant to `scripts/fabric-cicd-deploy.py`. |

---

## 🛡️ Disaster Recovery — Recent Clarifications

The DR guidance this repo captures in `docs/best-practices/fabric-dr-authoritative-answers.md` is current. Two supporting details worth surfacing (now folded into that doc):

- **OneLake soft delete** — OneLake retains deleted files for **7 days** before permanent removal, independent of the DR geo-replication toggle. See [Recover deleted files in OneLake](https://learn.microsoft.com/fabric/onelake/soft-delete).
- **BCDR billing** — enabling DR bills geo-replicated storage as **BCDR Storage** and write operations as **BCDR Operations** (higher CU consumption), visible as separate line items in the Capacity Metrics app. See [OneLake consumption](https://learn.microsoft.com/fabric/onelake/onelake-consumption#disaster-recovery).

---

## 🔗 Sources

- [What's new in Microsoft Fabric](https://learn.microsoft.com/fabric/fundamentals/whats-new) — live release tracker
- [Microsoft Fabric Updates Blog](https://community.fabric.microsoft.com/category/fabricupdatesblogs/blog/fbc_fabricupdatesblogs) — monthly feature summaries
- [Power BI monthly updates](https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update) — Power BI release inventory
- [Microsoft Fabric release plan / roadmap](https://learn.microsoft.com/fabric/release-plan/) — upcoming features (roadmap items are not available features)
- [Capability coverage matrix](../validation/fabric-capability-coverage.yaml) and [capability audit](../validation/fabric-capability-audit.md) — per-capability status for this repo

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Platform Engineering
> - **Classification**: Internal
> - **Next Review**: 2027-01-15
> - **Maintenance**: Reconcile against Microsoft Learn monthly; this is a snapshot, not the live tracker. Monthly recheck: fetch the release tracker and the Power BI monthly update, diff against the coverage matrix, then run `uv run pytest tests/test_fabric_capability_coverage.py tests/test_documentation_contracts.py --noconftest -q`.
