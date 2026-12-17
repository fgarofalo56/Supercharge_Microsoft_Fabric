# 2026 monthly summary posts matched to the capability matrix

Read on 2026-12-17. 20 posts were read, by heading only, not in full: 9 Fabric posts and 11 Power BI posts, 746 headings in all. Each heading is matched to a row of `docs/validation/fabric-capability-coverage.yaml`, marked `new` (a capability with its own behaviour and no row), or marked `excluded` under the matrix exclusion and dedup rules or as a minor UI or reporting change.

Months with no post (from `monthly-summaries-sources.md`): Fabric May, Fabric October and Fabric December; Power BI January. Every month has at least one post.

Totals: 611 matched to a row (321 directly, 246 covered by a broader row, 44 unsure between rows), 13 new, 122 excluded, 746 headings.

Reading the last column: a bare row id means the row covers that same capability. "covered by this broader row" means the heading is a sub-feature of a broader row and gets no row of its own. "unsure" names the alternative row. Stage is the stage the heading itself states.


## Fabric January 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-january-2026-feature-summary/5172360

| Capability | Stage | Matrix row |
|---|---|---|
| Microsoft acquires Osmos to extend Fabric with agentic data engineering | none stated | `analytics-spark-data-engineering-agent` (covered by this broader row; acquisition announcement for the same agent) |
| AI Auto-Summary for semantic models (Preview) | public-preview | `analytics-pbi-semantic-model-auto-description` |
| Parent-Child hierarchy in OneLake catalog | none stated | `ops-onelake-catalog-explore` (covered by this broader row; catalog hierarchy navigation) |
| Item Reference Variable Type (Preview) | public-preview | `ops-variable-libraries` (covered by this broader row; item reference is a variable type) |
| Git integration – enhanced support for GitHub Enterprise Cloud with data residency | none stated | `ops-git-integration-core` (covered by this broader row) |
| Git integration – Commit to standalone branch | none stated | `ops-git-integration-core` (covered by this broader row) |
| Python SDK for Microsoft Fabric REST API (Preview) | public-preview | new: `ops-python-sdk-fabric-rest-api` (Python SDK has its own install and calls; no SDK row exists) |
| Granular APIs for OneLake security (Preview) | public-preview | `ops-onelake-security-data-access-roles` (covered by this broader row; granular APIs for roles; alt O:onelake-security-rls-cls) |
| OneLake security support for Mirrored item types | none stated | `ops-onelake-security-data-access-roles` (covered by this broader row) |
| OneLake diagnostics immutable logs | none stated | `ops-onelake-diagnostics` (covered by this broader row; immutable logs option) |
| High Concurrency mode for Lakehouse operations | none stated | `analytics-spark-notebook-high-concurrency` (covered by this broader row; lakehouse operations under high concurrency; excluded detail excl-de-notebook-lakehouse-detail mentions it) |
| Fabric connection inside Notebook (Preview) | public-preview | `analytics-spark-connection-in-notebook` |
| Open and edit workspace’s Notebook inside VS Code | none stated | `analytics-spark-vscode-extension` (covered by this broader row) |
| Create or replace semantics support for Materialized Lake View | none stated | `analytics-spark-materialized-lake-views-core` (covered by this broader row) |
| Lineage enhancements in Materialized Lake views | none stated | `analytics-spark-materialized-lake-views-core` (covered by this broader row; alt analytics-spark-mlv-analytics-insights) |
| Proactive statistics refresh | none stated | new: `analytics-warehouse-statistics-proactive-incremental-refresh` (proactive and incremental statistics refresh in Warehouse; no statistics row) |
| Incremental statistics refresh | none stated | new: `analytics-warehouse-statistics-proactive-incremental-refresh` (same candidate as the previous heading) |
| Result set caching (Generally Available) | ga | `analytics-warehouse-result-set-caching` |
| MERGE Transact-SQL (Generally Available) | ga | excluded: `excl-wh-tsql-surface` (MERGE is T-SQL surface) |
| MQTT v3 support for the Eventstream MQTT Connector | none stated | `intel-eventstream-source-mqtt` |
| Real-Time Weather Connector for Eventstream (Generally Available) | ga | `intel-eventstream-source-sample-and-weather` (row names real-time weather sources) |
| Eventhouse accelerated OneLake shortcuts now support acceleration based on date-time columns | none stated | `intel-eventhouse-query-acceleration-onelake-shortcuts` |
| Eventhouse accelerated OneLake shortcuts control data freshness latency | none stated | `intel-eventhouse-query-acceleration-onelake-shortcuts` (covered by this broader row; alt I:eventhouse-update-policies-accelerated-shortcuts) |
| Simplified KQL syntax for querying shortcuts in Eventhouse | none stated | `intel-eventhouse-database-and-onelake-shortcuts` (covered by this broader row; alt query acceleration row) |
| Copilot support for querying shortcuts in Eventhouse | none stated | `intel-rti-copilot-kql-dashboards` (covered by this broader row; Copilot NL to KQL) |
| More connectors supported for incremental copy in Copy job | none stated | `dm-copyjob-full-and-watermark` (covered by this broader row; more connectors for incremental copy) |

## Fabric February 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-february-2026-feature-summary/5172279

| Capability | Stage | Matrix row |
|---|---|---|
| Workspace Apps now in the OneLake Catalog | none stated | `ops-onelake-catalog-explore` (covered by this broader row) |
| Streamlined item details | none stated | excluded: minor UI change (item details layout in the OneLake catalog; covered by O:onelake-catalog-explore) |
| Managing Fabric Identity limits within your tenant | none stated | `ops-workspace-identity` (unsure: identity limits per tenant; could be O:fabric-managed-identity) |
| Horizontal Tab Display Settings | none stated | excluded: minor UI setting (tab display) |
| Enhanced notebook version history with multiple sources | none stated | `analytics-spark-notebook-version-history` |
| Python notebooks add %run support | none stated | `analytics-spark-python-notebooks` (covered by this broader row; %run in Python notebooks) |
| Full size mode in Fabric notebook | none stated | excluded: minor UI change (full size mode) |
| Announcing Private Link Support for Microsoft Fabric API for GraphQL | none stated | `analytics-graphql-api` (covered by this broader row; Private Link for GraphQL; alt O:workspace-private-link) |
| CI/CD for API for GraphQL (Generally Available) | ga | `analytics-graphql-api` (covered by this broader row; CI/CD for GraphQL) |
| Support for default arguments for Fabric user data functions | none stated | `ops-user-data-functions-core` (covered by this broader row) |
| Microsoft ODBC Driver for Microsoft Fabric Data Engineering (Preview) | public-preview | `analytics-spark-driver-odbc` |
| Customer Managed Key Encryption Support for Notebook Code | none stated | `ops-workspace-customer-managed-keys` (covered by this broader row) |
| Semantic Link 0.13.0 is Live | none stated | `intel-ds-semantic-link` (covered by this broader row; release note for SemPy) |
| Monitoring Real-Time Scoring Model Endpoints | none stated | `intel-ds-ml-model-endpoints` (covered by this broader row; monitoring of endpoints) |
| Export migration summary | none stated | `analytics-warehouse-migration-assistant-synapse-sqlserver` (covered by this broader row) |
| SQL Pool Insights | none stated | `analytics-warehouse-sql-pool-classifier` (covered by this broader row) |
| Effortless Real-Time Data Connection | none stated | `intel-rth-hub-streams-and-fabric-events` (unsure: heading too vague to match with confidence) |
| Streaming real-time data from private networks into RTI with Eventstream connectors | none stated | `intel-eventstream-private-network-connectors` |
| Faster insights: real-time dashboard performance improvements | none stated | `intel-realtime-dashboard-core` (covered by this broader row) |
| Recent data: Get back to your data faster (Preview) | public-preview | excluded: minor UI change (recent data list in get data) |
| Improvements to the Fabric variable libraries integration in Dataflow Gen2 | none stated | `dm-dataflow-cicd-portability` |
| Relative references with Fabric connectors in Dataflow Gen2 | none stated | excluded: `excl-df-dataflow-minor` (relative references) |
| Introducing Dataflow Gen2's just-in-time publishing mechanism | none stated | excluded: `excl-df-dataflow-minor` (save draft and publish) |
| Modern Evaluator for Dataflow Gen2 (Generally Available) | ga | `dm-dataflow-modern-evaluator` |
| Incremental copy from Fabric Lakehouse now supports both CDF and watermark-based methods in Copy job | none stated | `dm-copyjob-full-and-watermark` (covered by this broader row) |
| SAP Datasphere outbound for Amazon S3 and Google cloud storage in Copy job | none stated | `dm-copyjob-cdc-sap-datasphere` (covered by this broader row) |
| Column Mapping in CDC for Copy Job | none stated | `dm-copyjob-cdc-azure-sql-sqlserver` (unsure: column mapping in CDC; row covers CDC from SQL sources only) |
| Rowversion now supported as an incremental column in SQL database Copy job | none stated | `dm-copyjob-full-and-watermark` (covered by this broader row) |
| Copy job activity now supports Service Principal and Workspace identity authentication | none stated | excluded: `excl-df-copyjob-airflow-dbt-detail` (Copy job activity) |
| Parallel Read Support for Large CSV Dataset | none stated | excluded: performance tweak to Copy job with no behaviour to configure |
| Adaptive Performance Tuning: Intelligent Optimization for Data Movement (Preview) | public-preview | `dm-pipelines-adaptive-performance` |
| Fabric VS Code extension for browsing, editing item definitions, and MCP support | none stated | new: `ops-fabric-vscode-extension-item-definitions` (Fabric VS Code extension (not the Data Engineering one) with item definitions and MCP) |

## Fabric March 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-march-2026-feature-summary/5172245

| Capability | Stage | Matrix row |
|---|---|---|
| OneLake Catalog Govern for admins (Generally Available) | ga | `ops-onelake-catalog-govern` |
| OneLake Catalog search API and MCP tool (Preview) | public-preview | `ops-catalog-search-rest-api` (MCP tool is an addition to the API) |
| Workspace tags (Generally Available) | ga | `ops-tags` |
| Data loss prevention policies for Fabric—Extending restrict access to structured data in OneLake (Preview) | public-preview | `ops-dlp-restrict-access` (covered by this broader row; extension to structured OneLake data) |
| Lakehouse Signals in IRM (Generally Available) | ga | excluded: `purview-insider-risk-management` |
| Quick policy for data theft for Fabric (Generally Available) | ga | excluded: `purview-insider-risk-management` |
| Insider Risk Management PAYG Usage Report (Generally Available) | ga | excluded: `purview-insider-risk-management` (PAYG usage report) |
| Purview DSPM for AI for Fabric Copilots and data agents (Preview) | public-preview | `intel-dspm-for-ai-copilots-data-agents` |
| Branched workspace with Git integration (Preview) | public-preview | `ops-branch-workspaces` (covered by this broader row) |
| Selective branching with Git integration (Preview) | public-preview | `ops-branch-workspaces` |
| Compare code changes with Git integration (Preview) | public-preview | `ops-file-level-git-commit` (covered by this broader row) |
| Connection reference item type in Variable Library (Preview) | public-preview | `ops-variable-libraries` (covered by this broader row) |
| Bulk import and export items definition APIs (Preview) | public-preview | `ops-fabric-rest-apis` (covered by this broader row) |
| Fabric CLI v1.5—Power BI Scenarios, CI/CD Deployments, and DX Improvements | none stated | `ops-fabric-cli` |
| CI/CD deployments from the CLI—deploy workspaces in One Command | none stated | `ops-fabric-cli` (covered by this broader row) |
| Fabric CLI as an Execution Layer for AI Agents | none stated | `ops-fabric-cli` (covered by this broader row) |
| Fabric Remote MCP Server: AI agents operate directly in your Fabric environment | none stated | `intel-mcp-fabric-core-remote` |
| Fabric MCP AI code assistants (Generally Available) | ga | `intel-mcp-fabric-local-server` (unsure: AI code assistants with the MCP server; alt I:mcp-fabric-core-remote) |
| Extensibility (Generally Available) | ga | `ops-extensibility-toolkit` |
| CI/CD & remote support (Preview) | public-preview | `ops-extensibility-toolkit` (covered by this broader row; CI/CD and remote support for the toolkit) |
| What's new in workload management | none stated | excluded: roll-up heading, not a capability |
| Admin portal: centralized admin workload overview (Generally Available) | ga | `ops-workload-hub` (unsure: admin workload overview; alt O:govern-admin-experiences) |
| Self-service workload publishing (Generally Available) | ga | `ops-workload-hub` (unsure: self-service publishing; alt O:workload-hub-workspace-assignment) |
| Third-party support for OneLake security | none stated | `ops-onelake-security-authorized-third-party-engines` |
| OneLake file explorer (Generally Available) | ga | `analytics-onelake-access-file-explorer-adls-apis` (covered by this broader row) |
| Fabric Runtime 2.0 (Preview) | public-preview | `analytics-spark-runtime-2-0` |
| Custom Live Pools for Fabric Data Engineering | none stated | `analytics-spark-custom-live-pools` |
| Job concurrency and queue monitoring experience for Fabric Data Engineering | none stated | `analytics-spark-job-monitoring-concurrency` |
| Resource Profiles for Fabric Data Engineering | none stated | `analytics-spark-resource-profiles` |
| Installing libraries with Quick mode in Spark Environment (Preview) | public-preview | `analytics-spark-environment-library-publish-modes` |
| Dynamic session sharing limit up to 50 for high concurrency | none stated | `analytics-spark-notebook-high-concurrency` (covered by this broader row) |
| Data export settings for notebooks | none stated | `analytics-spark-notebook-data-export-controls` |
| Session starts insights into Fabric Data Engineering | none stated | `analytics-spark-monitoring-diagnostics` (covered by this broader row) |
| Z-order and liquid clustering support in the Native Execution Engine | none stated | `analytics-spark-native-execution-engine` (covered by this broader row) |
| Copilot for data engineering and data science | none stated | `analytics-spark-notebook-agentic-tooling` (covered by this broader row) |
| Fabric notebook custom agent inside VS Code | none stated | `analytics-spark-notebook-agentic-tooling` (unsure: alt A:spark-vscode-extension) |
| Tenant switching inside Fabric Data Engineering VS Code extension | none stated | excluded: minor UI change in the Data Engineering VS Code extension (covered by A:spark-vscode-extension) |
| Enable new kernels inside Fabric Data Engineering VS Code extension | none stated | excluded: minor UI change in the Data Engineering VS Code extension (covered by A:spark-vscode-extension) |
| Support for multiple schedules in Fabric materialized lake views | none stated | `analytics-spark-materialized-lake-views-core` (covered by this broader row) |
| PySpark support for Fabric materialized lake views (Preview) | public-preview | `analytics-spark-mlv-pyspark-authoring-notebookutils` |
| Move data from source to Lakehouse in a few moves using Copy job | none stated | excluded: scenario walkthrough, no distinct capability |
| Notebook supports Lakehouses auto-binding in Git | none stated | `analytics-spark-notebook-lakehouse-auto-binding` |
| Notebook Resources Folder Support in Git | none stated | `analytics-spark-notebook-resources-in-git` |
| Fabric notebook public APIs (Generally Available) | ga | `ops-fabric-rest-apis` (covered by this broader row; notebook public APIs) |
| Improved Copilot completion for Fabric notebooks | none stated | `analytics-spark-notebook-agentic-tooling` (covered by this broader row) |
| Create files in the notebook resources folder | none stated | `analytics-spark-notebook-resources-in-git` (covered by this broader row) |
| Fabric data agents (Generally Available) | ga | `intel-data-agent-core` |
| Advanced security and governance in data agents (Preview) | public-preview | `intel-dspm-for-ai-copilots-data-agents` (unsure: security and governance for data agents; alt excl-data-agent-purview-and-foundry-observability) |
| Data source enhancements for data agents (Preview) | public-preview | `intel-data-agent-semantic-model-config-templates` (unsure: data source enhancements; alt I:data-agent-azure-ai-search-source) |
| Insider Risk Management PAYG Usage Report (Generally Available) | ga | excluded: `purview-insider-risk-management` (PAYG usage report) |
| AutoML in Fabric (Generally Available) | ga | `intel-ds-automl-low-code` |
| Fabric Data Warehouse recovery (Preview) | public-preview | `analytics-warehouse-dropped-warehouse-recovery` (unsure: Warehouse recovery; alt A:warehouse-restore-in-place) |
| Alerts and actions | none stated | `intel-activator-warehouse-sql-query-rules` (unsure: alerts and actions in Warehouse) |
| Analyze unstructured text using T-SQL AI functions (Preview) | public-preview | `analytics-warehouse-ai-functions` |
| ANY_VALUE aggregate | none stated | excluded: `excl-wh-tsql-surface` (ANY_VALUE) |
| Fabric warehouse custom SQL pools (Preview) | public-preview | `analytics-warehouse-sql-pool-classifier` |
| SQL Audit Logs (Generally Available) | ga | `ops-sql-audit-logs-warehouse` |
| COPY INTO and OPENROWSET support for OneLake sources (Generally Available) | ga | `analytics-warehouse-openrowset-onelake` (unsure: COPY INTO and OPENROWSET for OneLake; alt A:warehouse-copy-into-workspace-identity) |
| Outbound Access Protection (OAP) support for Warehouse (Generally Available) | ga | `ops-outbound-access-protection-core` (covered by this broader row; OAP for Warehouse is one workload under the core OAP row) |
| Full query text available in Query Insights | none stated | `analytics-warehouse-monitor-query-insights` (covered by this broader row) |
| Live connectivity in Migration Assistant for Fabric Data Warehouse (Preview) | public-preview | `analytics-warehouse-migration-assistant-synapse-sqlserver` (unsure: live connectivity in Migration Assistant; alt D:warehouse-migration-assistant-teradata) |
| Simplify data access with data sources (Generally Available) | ga | `analytics-warehouse-openrowset-onelake` (unsure: data sources for Warehouse; alt excl-wh-ingest-security-ops) |
| Business Events in Microsoft Fabric (Preview) | public-preview | `intel-business-events-core-and-eventhouse-retention` (covered by this broader row; Business Events announcement) |
| Building event-driven, real-time applications on database changes with Fabric Eventstreams Deltaflow (Preview) | public-preview | `intel-eventstream-processing-deltaflow` |
| Real-time stream processing with Fabric Eventstreams and Spark notebooks (Preview) | public-preview | `intel-eventstream-destination-spark-notebook` |
| Anomaly Detector full-item experience | none stated | `intel-anomaly-detection-rti` (covered by this broader row) |
| Operations agent playbook improvements and messages | none stated | `intel-operations-agent-core` (covered by this broader row) |
| Live update for Real-Time Dashboards | none stated | `intel-realtime-dashboard-core` (covered by this broader row; live update, same feature as the June live refresh heading) |
| Eventstream SQL Operator (Generally Available) | ga | `intel-eventstream-processing-sql-operator` |
| Anomaly Detection as a source in Eventstream | none stated | `intel-eventstream-source-anomaly-events` |
| Data series colors for real-time dashboard visuals | none stated | excluded: minor UI change (series colors) |
| Use Copilot to create visuals in real-time dashboards (Preview) | public-preview | `intel-rti-copilot-kql-dashboards` (unsure: Copilot creates RTD visuals; alt I:rti-copilot-dashboard-explore-data) |
| Instantly run and preview functions in Microsoft Fabric Eventhouse: no code required (Preview) | public-preview | `intel-eventhouse-kql-database-core` (covered by this broader row; function preview in the Eventhouse UI) |
| Workspace monitoring dashboard templates in Microsoft Fabric Eventhouse (Preview) | public-preview | `ops-workspace-monitoring` (covered by this broader row; dashboard templates for monitoring data) |
| Database Hub in Fabric | none stated | `dm-database-hub` |
| SQL database in Fabric | none stated | `dm-sqldb-core` |
| Cosmos DB mirroring with Private Link and VNET | none stated | `dm-mirror-cosmos-db` (covered by this broader row; private link and VNet for the mirror; alt D:mirror-network-security-perimeter) |
| Richer Change Data Capture (CDC) with Oracle, Fabric DW, and SCD Type 2 | none stated | `dm-copyjob-scd2` (unsure: CDC from Oracle, Fabric DW and SCD2; alt D:copyjob-cdc-oracle) |
| Every row is traceable with built-in audit columns | none stated | `dm-copyjob-audit-columns` |
| Workspace Monitoring for Faster, Scalable Troubleshooting | none stated | `dm-copyjob-workspace-monitoring` (covered by this broader row; pipelines and Copy job monitoring) |
| Boost performance automatically with AutoPartitioning | none stated | `dm-copyjob-auto-partitioning` |
| More flexible incremental copy with new watermark column types | none stated | `dm-copyjob-full-and-watermark` (covered by this broader row) |
| Preview-only steps (Generally Available) | ga | excluded: `excl-df-dataflow-minor` (preview-only step) |
| Fabric Variable Library integration (Generally Available) | ga | `dm-dataflow-cicd-portability` |
| New data destinations | none stated | `dm-dataflow-new-destinations` |
| Schema support in Fabric data destinations (Generally Available) | ga | `dm-dataflow-destination-expressions-schema` (covered by this broader row; schema support for destinations) |
| AI-Powered Prompt Transform (Generally Available) | ga | `dm-dataflow-ai-prompt-transform` |
| Publish experience UX + performance improvements (parallelized query validations) | none stated | excluded: `excl-df-dataflow-minor` (publish validation performance) |
| Save As Improvements: Scheduled Refresh Policies and Public APIs | none stated | `dm-dataflow-cicd-default-save-as` (covered by this broader row) |
| SharePoint site picker in Modern Get Data and Data destinations (Preview) | public-preview | `dm-connections-recency-sharepoint-picker` |
| Diagnostics download (Preview) | public-preview | `dm-dataflow-diagnostics-download` |
| Advanced Edit for destinations (Preview) | public-preview | `dm-dataflow-authoring-enhancements` |
| Data destination validations during publish (Preview) | public-preview | excluded: `excl-df-dataflow-minor` (destination validation rules) |
| Evaluate query API (Preview) | public-preview | `dm-dataflow-public-api-parameters` (covered by this broader row; evaluate query API; row covers dataflow public APIs) |
| Data Factory MCP (Preview) | public-preview | `dm-pipelines-mcp` |
| IBM Netezza ODBC Driver (Generally Available) | ga | excluded: `excl-df-connectors` (Netezza connector) |
| Google BigQuery connector (Generally Available) | ga | excluded: `excl-df-connectors` (BigQuery connector) |
| QuickBooks Online connector retirement | deprecated | excluded: `excl-df-connectors` (QuickBooks connector retirement) |
| Lakehouse Maintenance activity in Fabric Pipelines (Preview) | public-preview | `analytics-lakehouse-maintenance-activity` (unsure: two rows cover this activity; alt D:pipelines-activity-lakehouse-utility-suite) |
| Refresh SQL endpoint activity in Fabric pipelines (Preview) | public-preview | `analytics-sqlep-refresh-activity` (unsure: two rows cover this activity; alt D:pipelines-activity-lakehouse-utility-suite) |
| Generate Pipeline expressions with Copilot (Generally Available) | ga | `dm-copilot-pipelines` |
| Workspace monitoring for Fabric Data Factory’s pipelines and Copy job (Preview) | public-preview | `dm-copyjob-workspace-monitoring` (covered by this broader row; workspace monitoring for pipelines and Copy job) |
| Interval-based schedules | none stated | `dm-pipelines-interval-schedule` |
| New Airflow APIs | none stated | excluded: `excl-df-copyjob-airflow-dbt-detail` (Airflow API how-to) |
| New Airflow Operators | none stated | `dm-airflow-fabric-item-operators` (covered by this broader row) |
| PowerShell model for gateways (Generally Available) | ga | excluded: `excl-df-gateway-admin` (gateway PowerShell model) |
| Certificate and proxy support for VNet data gateway (Generally Available) | ga | `dm-vnet-gateway` (covered by this broader row; certificate and proxy support) |
| Virtual network data gateway supports up to nine instances | none stated | `dm-vnet-gateway` (covered by this broader row; instance limit) |
| SSIS Pipeline Activity (Preview) | public-preview | `dm-pipelines-invoke-ssis` |
| Seamlessly upgrade Azure Data Factory and Synapse pipelines to Microsoft Fabric (Preview) | public-preview | `dm-synapse-pipelines-upgrade` (unsure: upgrade ADF and Synapse pipelines; alt D:adf-powershell-upgrade) |
| Mirroring for SAP (Generally Available) | ga | `dm-mirror-sap-datasphere` |
| Mirroring for Oracle databases (Generally Available) | ga | `dm-mirror-oracle` |
| Mirroring for Azure Database for MySQL (Preview) | public-preview | `dm-mirror-mysql` |
| Mirroring for SharePoint List (Preview) | public-preview | `dm-mirror-sharepoint-list` |
| Extended Capabilities in Mirroring: Change Delta Feed and Snowflake Mirroring Support for Views (Preview) | public-preview | `dm-mirror-delta-cdf` (covered by this broader row; heading covers two items; the second is D:mirror-views-snowflake) |
| Mirrored database now supports up to 1000 tables | none stated | excluded: table-count limit raised for mirrored databases (limit change) |

## Fabric April 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-april-2026-feature-summary/5176490

| Capability | Stage | Matrix row |
|---|---|---|
| Tabbed multitasking and object explorer update (Generally Available) | ga | excluded: minor UI change (tabbed multitasking and object explorer) |
| Create AI Auto-Description for Semantic Models (Preview) | public-preview | `analytics-pbi-semantic-model-auto-description` |
| Deprecating the Built-In Netezza ODBC Driver | deprecated | `analytics-pbi-2026-deprecations` (covered by this broader row) |
| Retry policy support in notebook | none stated | excluded: `excl-de-notebook-lakehouse-detail` (notebook retry policy setting) |
| Manage Fabric workspace item inside VS Code | none stated | `analytics-spark-vscode-extension` (covered by this broader row) |
| Manage Environment item inside VS Code | none stated | `analytics-spark-vscode-extension` (covered by this broader row) |
| Set default Lakehouse of notebook VS Code | none stated | excluded: minor UI change in the Data Engineering VS Code extension (covered by A:spark-vscode-extension) |
| Maven support in Fabric Environment (Preview) | public-preview | `analytics-spark-environment-maven-libraries` |
| OAP support for ML experiments and models | none stated | `ops-oap-data-science` |
| Manage ML experiments and models across workspaces and platforms | none stated | `intel-ds-mlflow-experiments` (covered by this broader row) |
| Semantic Link (SemPy) 0.14.0: admin APIs and more | none stated | `intel-ds-semantic-link` (covered by this broader row) |
| ALTER TABLE in explicit user transaction (Generally Available) | ga | `analytics-warehouse-alter-column` (covered by this broader row; ALTER TABLE inside a user transaction) |
| COPY INTO support for JSONL files | none stated | excluded: `excl-wh-ingest-security-ops` (COPY INTO JSONL) |
| Stream Mirrored Database change feeds into Eventstreams (Preview) | public-preview | `dm-mirror-change-feed-eventstream` |
| Eventstream Observability with Workspace Monitoring (Preview) | public-preview | `intel-eventstream-workspace-private-link-monitoring` |
| Eventhouse remote MCP (Preview) | public-preview | `intel-rti-mcp-eventhouse-activator-remote` |
| Eventhouse OneLake now supports schema evolution | none stated | `intel-eventhouse-onelake-availability` (covered by this broader row) |
| Configure and manage Activator rules directly in Eventstream (Preview) | public-preview | `intel-eventstream-activator-rules-in-eventstream` |
| Custom CA and mTLS support in Eventstream connectors (Preview) | public-preview | `intel-eventstream-private-network-connectors` (row title names custom CA and mTLS) |

## Fabric June 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-june-2026-feature-summary/5190690

| Capability | Stage | Matrix row |
|---|---|---|
| Fabric Git Integration – GitHub Enterprise Cloud with Data Residency (Generally Available) | ga | `ops-git-integration-core` (covered by this broader row) |
| Optimize your storage costs with OneLake storage tiers and lifecycle management (Preview) | public-preview | `analytics-onelake-storage-tiers-lifecycle` |
| Understand your storage with OneLake item-size reporting (Preview) | public-preview | `analytics-onelake-item-size-reporting` |
| Extended Lineage for Materialized Lake Views | none stated | `analytics-spark-materialized-lake-views-core` (covered by this broader row) |
| Define Authorizer User data functions for API for GraphQL (Preview) | public-preview | `analytics-graphql-custom-authorization-udf` |
| AI functions: New models, no package dependency, better usage stats (Generally Available) | ga | `intel-ds-ai-functions-notebooks` |
| Fabric data agents to support Service Principals (Preview) | public-preview | `intel-data-agent-service-principal` |
| Observability for Fabric Data Agent in Microsoft Foundry (Preview) | public-preview | excluded: `excl-data-agent-purview-and-foundry-observability` (Foundry observability) |
| Data agents in Microsoft 365 Copilot (Generally Available) | ga | `intel-data-agent-copilot-studio-m365` |
| Creator Agent Release for SQL and Eventhouse Sources in Data agent (Preview) | public-preview | `intel-data-agent-build-with-ai-and-authoring-skill` (covered by this broader row) |
| Preview Runtime Opt-In | none stated | `intel-data-agent-runtime-standard-and-preview` (covered by this broader row) |
| Improved NL2SQL Engine (Preview) | public-preview | `intel-data-agent-topics-nl2sql-rows` |
| Improved Data Agent Routing Across Sources | none stated | `intel-data-agent-topics-nl2sql-rows` (covered by this broader row) |
| Code Interpreter Tool (Preview) | public-preview | `intel-data-agent-code-interpreter` |
| GPU-Accelerated Fabric Data Warehouse | none stated | `analytics-warehouse-gpu-query-acceleration` |
| CI/CD Support for SQL analytics endpoint (Preview) | public-preview | `analytics-warehouse-source-control-cicd` (covered by this broader row) |
| Pre & Postscripts for Fabric Warehouse Deployments (Preview) | public-preview | `ops-deployment-pipelines-warehouse-scripts` |
| ALTER COLUMN (Preview) | public-preview | `analytics-warehouse-alter-column` |
| Datawarehouse Monitor (Preview) | public-preview | `analytics-warehouse-monitor-query-insights` |
| New enhanced metadata sync in SQL analytics endpoint (Preview) | public-preview | `analytics-sqlep-metadata-sync-v2` (unsure: enhanced metadata sync; matrix row is GA) |
| Configurable Retention in Fabric Warehouse (Preview) | public-preview | `analytics-warehouse-data-retention-config` |
| Time Travel using SQL analytics endpoint (Preview) | public-preview | `analytics-warehouse-sql-endpoint-time-travel` |
| Stream Mirrored Database change feeds into Eventstreams (Preview) | public-preview | `dm-mirror-change-feed-eventstream` |
| Real-Time Dashboards – Powered by AI, a new way to create visuals (Preview) | public-preview | `intel-rti-copilot-kql-dashboards` (unsure: AI visual creation in RTD; alt I:rti-copilot-dashboard-explore-data) |
| Time Series Visualization (Preview) | public-preview | `intel-realtime-dashboard-visuals-kpi-timeseries` |
| Share Copilot Exploration Insights | none stated | `intel-rti-copilot-dashboard-explore-data` (covered by this broader row) |
| Real-Time Dashboards Live Refresh (Generally Available) | ga | `intel-realtime-dashboard-core` |
| Eventstream Observability through Workspace Monitoring (Preview) | public-preview | `intel-eventstream-workspace-private-link-monitoring` |
| Business Events in Fabric: Key Capabilities Overview | none stated | `intel-business-events-core-and-eventhouse-retention` (covered by this broader row; overview) |
| Eventstream as a Business Events Publisher (Preview) | public-preview | `intel-business-events-publish-eventstream` |
| Activator as a Business Events Publisher (Preview) | public-preview | `intel-business-events-publish-activator` |
| Analyze Business Events in Eventhouse and Real-Time Dashboards (Preview) | public-preview | `intel-business-events-core-and-eventhouse-retention` (covered by this broader row) |
| Business Events Capacity Consumption (Generally Available) | ga | excluded: billing and capacity consumption page, no behaviour of its own |
| Enable Azure Blob Storage Events Without Compromising Your Tenant Private Links Policy | none stated | `intel-rth-hub-streams-and-fabric-events` (unsure: Blob storage events under private links; alt O:tenant-private-link) |
| Secure Azure and Fabric Event Flows Across Workspaces with Outbound Access Protection | none stated | `ops-oap-realtime-intelligence` (covered by this broader row) |
| Secure the data transmission between your MQTT broker and Eventstream connector (Preview) | public-preview | `intel-eventstream-source-mqtt` (covered by this broader row) |
| Extend IoThub source Eventstream connector with new capabilities (Preview) | public-preview | `intel-eventstream-sources-azure-messaging` (covered by this broader row; IoT Hub source) |
| Eventstream streaming connectors for Apache Kafka and Azure Service Bus (Generally Available) | ga | `intel-eventstream-sources-kafka-cloud-streams` (covered by this broader row; heading covers Kafka and Service Bus; Service Bus is in I:eventstream-sources-azure-messaging) |
| Pagination support for Eventstream HTTP connector (Preview) | public-preview | `intel-eventstream-source-http-pagination` |
| Fabric Apps: a new way to build and run application backends with the Rayfin SDK (Preview) | public-preview | `dm-apps-rayfin-backend` |
| CDC with SQL estates in Copy job (Generally Available) | ga | `dm-copyjob-cdc-azure-sql-sqlserver` |
| Extended SCD Type 2 Support in Copy job for Fabric Warehouse (Preview) | public-preview | `dm-copyjob-scd2` |
| Extended Auto partition Support in Copy job for Oracle, Fabric Lakehouse and SAP Hana (Preview) | public-preview | `dm-copyjob-auto-partitioning` |
| Edit Copy Job via JSON Payloads for Maximum Flexibility | none stated | excluded: `excl-df-copyjob-airflow-dbt-detail` (Copy job JSON editing) |
| Integrate SAP data using Copy job with ABAP Add-On (Preview) | public-preview | new: `dm-copyjob-sap-abap-addon` (Copy job source through the SAP ABAP add-on; differs from the Datasphere outbound row) |
| Business workflow management in Fabric Pipelines with a net-new Approval activity (Preview) | public-preview | `dm-pipelines-approval-activity` |
| New Refresh Materialized Lake View activity in Fabric Pipelines (Preview) | public-preview | `dm-pipelines-activity-refresh-mlv` (alt A:spark-mlv-refresh-activity-event-driven covers the same activity) |
| Refresh SQL Endpoint activity in Fabric Pipelines (Generally Available) | ga | `analytics-sqlep-refresh-activity` (unsure: two rows cover this activity; alt D:pipelines-activity-lakehouse-utility-suite) |
| Modern Fabric Pipeline node experience now available (Preview) | public-preview | excluded: `excl-df-pipeline-authoring` (modern pipeline canvas) |
| Conditional activity retries in Data Factory pipelines (Preview) | public-preview | `dm-pipelines-conditional-retries` |
| Connection and Item Reference Support for Variable Libraries in Pipelines | none stated | `ops-variable-libraries` (covered by this broader row) |
| Variable Library support in Apache airflow job | none stated | `dm-airflow-job` (covered by this broader row) |
| Workspace Identity authentication for SharePoint | none stated | `ops-workspace-identity` (covered by this broader row) |
| Snowflake now supports Secret-less Authentication using Microsoft Fabric Workspace Identity | none stated | `ops-workspace-identity` (covered by this broader row) |
| Google BigQuery V2 Connector | none stated | excluded: `excl-df-connectors` (BigQuery V2 connector) |
| Mirroring in Fabric advancing network security controls | none stated | `dm-mirror-network-security-perimeter` (covered by this broader row) |

## Fabric July 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-july-2026-feature-summary/5325823

| Capability | Stage | Matrix row |
|---|---|---|
| Fabric-CICD tool v1.2.0 – new bulk publish mode (Preview) | public-preview | `ops-fabric-cicd` (covered by this broader row; bulk publish mode) |
| Change Git branch with at least the contributor role (Preview) | public-preview | `ops-git-integration-core` (covered by this broader row) |
| Actionable recommended actions for data owners in the OneLake catalog | none stated | `ops-onelake-catalog-govern` (covered by this broader row) |
| Microsoft Fabric Runtime 2.0 (Preview) | public-preview | `analytics-spark-runtime-2-0` |
| Fabric Runtime Release Channels (Preview) | public-preview | `analytics-spark-release-channels` |
| Spark Diagnostic Emitter: Spark 4.1 Runtime Support and New Log Ingestion API | none stated | `analytics-spark-monitoring-diagnostics` (covered by this broader row) |
| The Fabric Spark Operations Skill — AI-Assisted Spark Diagnostics, Open Source (Preview) | public-preview | new: `analytics-spark-operations-skill` (open-source Spark operations skill; the matrix has Skills rows only for Warehouse and Eventhouse) |
| Faster Python UDFs, Scala UDFs, and complex data types in the native execution engine (Generally Available) | ga | `analytics-spark-nee-udfs-complex-types` |
| Efficient Scaledown with the remote shuffle manager (Preview) | public-preview | `analytics-spark-efficient-scaledown` |
| Customer-managed key encryption for Spark shuffle data on disk (Generally Available) | ga | `ops-workspace-customer-managed-keys` (covered by this broader row; Spark shuffle encryption) |
| Query your data instantly with the Lakehouse Query Explorer (Generally Available) | ga | `analytics-lakehouse-explorer-query-explorer` |
| Analytics and Insights for Materialized lake views (Generally Available) | ga | `analytics-spark-mlv-analytics-insights` |
| Introducing Event-Driven Refresh for Materialized Lake Views (Preview) | public-preview | `analytics-spark-mlv-refresh-activity-event-driven` |
| AI functions: new models, no package dependency, better usage stats (Generally Available) | ga | `intel-ds-ai-functions-notebooks` |
| Lakehouse table health check (Generally Available) | ga | new: `analytics-lakehouse-table-health-check` (table health check in the Lakehouse; no row for it) |
| Scalar User‑Defined Functions - Procedural computation for analytical SQL (Preview) | public-preview | `analytics-warehouse-scalar-udfs` |
| Usage-based resource estimations (Generally Available) | ga | `analytics-warehouse-usage-based-estimations` |
| Improved tile error experience in Real-Time Dashboard (Generally Available) | ga | excluded: minor UI change (tile error display) |
| Folders in Eventhouse tree (Generally Available) | ga | `intel-eventhouse-update-policies-accelerated-shortcuts` (row title includes folders) |
| Eventstream connector private network support (Generally Available) | ga | `intel-eventstream-private-network-connectors` |
| Azure Event Hubs source in Eventstream now supports workspace identity authentication (Preview) | public-preview | `intel-eventstream-source-workspace-identity-eventhubs` |
| Custom CA and mTLS support in Eventstream streaming connectors (Generally Available) | ga | `intel-eventstream-private-network-connectors` (row title names custom CA) |
| Introducing the Oracle CDC connector for Eventstream (Preview) | public-preview | `intel-eventstream-source-oracle-cdc` |
| Eventhouse update policies now support referencing accelerated shortcuts in update policies (Generally Available) | ga | `intel-eventhouse-update-policies-accelerated-shortcuts` |
| Shortcut Tables in Eventhouse Now Automatically Synchronize Schema Changes | none stated | `intel-eventhouse-database-and-onelake-shortcuts` (covered by this broader row) |
| Investigator Insights in Operations Agent (Preview) | public-preview | `intel-operations-agent-investigator-performance` |
| Anomaly Detector Configurations Pane | none stated | excluded: minor UI change (configuration pane in Anomaly Detector) |
| Ingestion time stamp in Anomaly Detector (Preview) | public-preview | `intel-anomaly-detection-rti` (covered by this broader row) |
| Configuring Anomaly Detection without a Group by Column (Preview) | public-preview | `intel-anomaly-detection-rti` (covered by this broader row) |
| Introducing Fabric Maps Tilesets: High-Performance Visualization for Large Geospatial Datasets (Generally Available) | ga | `intel-maps-core-eventhouse-lakehouse-layers` (covered by this broader row; tilesets; the row title mentions tilesets) |
| Cross-domain intelligence with Azure Monitor data in Microsoft Fabric (Preview) | public-preview | `dm-mirror-azure-monitor` |

## Fabric August 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-august-2026-feature-summary/5325824

| Capability | Stage | Matrix row |
|---|---|---|
| KQL-Dashboard Embed in Fabric (Preview) | public-preview | excluded: `excl-dashboard-howtos-and-embedding` (dashboard embed) |
| Git Integration – Workspace Relation API (Preview) | public-preview | `ops-create-workspace-relation-api` |
| Git Integration and Deployment Pipeline – Item level permission restriction | none stated | `ops-git-integration-core` (unsure: item-level permission restriction; alt O:item-permissions-and-sharing) |
| Resource instance rules for OneLake (Generally Available) | ga | `ops-workspace-ip-firewall` (unsure: resource instance rules; alt O:trusted-workspace-access) |
| Native Execution Engine performance improvements | none stated | `analytics-spark-native-execution-engine` (covered by this broader row) |
| Fabric Runtime 2.0 (Generally Available) | ga | `analytics-spark-runtime-2-0` |
| Enhanced Spark Properties Support in Notebook and Spark Job Definition | none stated | `analytics-spark-environments` (unsure: Spark properties in notebooks and SJD; alt A:spark-job-definitions) |
| Enhanced Data Agent Visualizations with Fabric Visuals | none stated | `intel-data-agent-mcp-and-visuals` (covered by this broader row) |
| Advanced DAX Generation for Semantic Models in Data Agents | none stated | `intel-data-agent-semantic-model-config-templates` (covered by this broader row) |
| Data Agent orchestrator upgraded to GPT 5.1 | none stated | excluded: backend model upgrade with nothing to configure |
| Example Query Usability Improvements in Data Agent | none stated | `intel-data-agent-semantic-model-config-templates` (covered by this broader row; example queries) |
| Add Schema Descriptions for SQL Sources in Data Agent | none stated | `intel-data-agent-semantic-model-config-templates` (unsure: schema descriptions for SQL sources; alt I:data-agent-core) |
| Data Agent is migrating from Assistants API to Responses API | none stated | excluded: backend API migration notice |
| Fabric Data Agents in Microsoft Copilot Studio (Generally Available) | ga | `intel-data-agent-copilot-studio-m365` |
| Fabric data agents in Microsoft Foundry: Easier to connect, easier to trust | none stated | `intel-data-agent-foundry-service` (unsure: alt I:data-agent-foundry-fabric-iq-tool) |
| Add co-publishers for data agents in Microsoft 365 Copilot | none stated | `intel-data-agent-copilot-studio-m365` (covered by this broader row) |
| Identity columns with identity insert (Generally Available) | ga | `analytics-warehouse-identity-columns` |
| CI/CD 2.0 with DacFx (Preview) | public-preview | `analytics-warehouse-source-control-cicd` |
| Simplify Fabric Warehouse deployments with Schema Compare in VS Code | none stated | `analytics-warehouse-source-control-cicd` (covered by this broader row; schema compare in VS Code) |
| GPU Query Acceleration (Preview) | public-preview | `analytics-warehouse-gpu-query-acceleration` |
| Metadata Sync supports Delta Checkpoint V2 (Generally Available) | ga | `analytics-sqlep-delta-checkpoint-v2` |
| Secure data ingestion with COPY INTO and Workspace Identity (Generally Available) | ga | `analytics-warehouse-copy-into-workspace-identity` |
| SQL Audit Logs: More Signal, Less Noise with Predicate Filtering (Generally Available) | ga | `ops-sql-audit-logs-warehouse` (covered by this broader row) |
| OneLake security improvements for SQL analytics endpoints (Generally Available) | ga | `ops-onelake-security-sql-endpoint-modes` |
| Set Alerts Directly from Anomaly Detector (Generally Available) | ga | `intel-anomaly-detection-set-alerts` |
| Anomaly detector supports Eventhouse shortcut tables | none stated | `intel-anomaly-detection-rti` (covered by this broader row) |
| Operations Agent Activity Log | none stated | `intel-operations-agent-core` (covered by this broader row) |
| Eventstream MQTT connector (Generally Available) | ga | `intel-eventstream-source-mqtt` |
| Reference data enrichment in Eventstream (Preview) | public-preview | `intel-eventstream-processing-reference-data` |
| Eventstream observability in Workspace Monitoring re-enabled with per-Eventstream control (Preview) | public-preview | `intel-eventstream-workspace-private-link-monitoring` |
| Eventstream UI editor improvements (Preview) | public-preview | excluded: minor UI change (Eventstream editor) |
| Secure Azure Event Hubs Connections in Eventstream with Workspace Identity (Preview) | public-preview | `intel-eventstream-source-workspace-identity-eventhubs` |
| Schema Registry and Event SchemaSet Region Availability | none stated | `intel-eventstream-schema-registry` (covered by this broader row; region availability note) |
| Data-driven styling and UX improvements for Maps (Generally Available) | ga | `intel-maps-core-eventhouse-lakehouse-layers` (covered by this broader row) |
| Workspace Outbound Access Protection (OAP) for Operations Agent (Preview) | public-preview | `ops-oap-agents` |
| Configure and manage Activator rules directly in Eventstream (Generally Available) | ga | `intel-eventstream-activator-rules-in-eventstream` |
| Introducing Hierarchical Navigation in Monitoring Hub for Fabric Pipelines | none stated | `dm-pipelines-new-monitoring-hub` (covered by this broader row) |
| Explore the modern Fabric Pipeline canvas (Preview) | public-preview | excluded: `excl-df-pipeline-authoring` (modern pipeline canvas) |
| Upgrade Dataflow Gen1 to Dataflow Gen2 (CI/CD) using the Upgrade Wizard (Preview) | public-preview | `dm-dataflow-gen1-upgrade-wizard` |
| Extended watermark support in Copy job | none stated | `dm-copyjob-full-and-watermark` (covered by this broader row) |
| Enable Change data feed during Lakehouse table creation in Copy job | none stated | `dm-copyjob-destination-cdf` |
| Amazon Redshift as new source in Copy job | none stated | excluded: `excl-df-connectors` (Amazon Redshift source) |
| Copy job supports timestamps without time zone in Lakehouse | none stated | excluded: data type support detail in Copy job |
| Migration Assistant for SQL database in Fabric (Generally Available) | ga | `dm-migration-assistant-sql-database` |

## Fabric September 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-september-2026-feature-summary/5325825

| Capability | Stage | Matrix row |
|---|---|---|
| Policies in Fabric (Preview) | public-preview | `ops-fabric-policies-core` |
| Fabric CI/CD - Deployment Plan (Preview) | public-preview | `ops-deployment-plans` |
| Restrict access to sensitive data with data loss prevention policies (Generally Available) | ga | `ops-dlp-restrict-access` |
| Browse and explore objects in OneLake Catalog | none stated | `ops-onelake-catalog-explore` (covered by this broader row) |
| Discover tables and more with the improved OneLake Catalog Search API (Preview) | public-preview | `ops-catalog-search-rest-api` |
| Find the right data faster with the new Global Search experience | none stated | excluded: minor UI change (global search experience) |
| Fabric Core MCP Server (Generally Available) | ga | `intel-mcp-fabric-core-remote` |
| Branch workspace admin profile (Preview) | public-preview | `ops-branch-workspace-admin-profile` |
| Compare and commit changes (Generally Available) | ga | `ops-file-level-git-commit` (unsure: compare and commit changes; row is the file-level variant) |
| File level commit (Preview) | public-preview | `ops-file-level-git-commit` |
| Branch out with selective branching (Generally Available) | ga | `ops-branch-workspaces` |
| Branch workspace (Generally Available) | ga | `ops-branch-workspaces` |
| Bulk export / import API (Generally Available) | ga | `ops-fabric-rest-apis` (covered by this broader row; bulk import and export definitions) |
| OneLake Outbound Access Protection with external shortcuts (Generally Available) | ga | `ops-outbound-access-protection-core` (covered by this broader row; OAP with external shortcuts; alt A:onelake-shortcuts-core) |
| OneLake Table Read API (Preview) | public-preview | `analytics-onelake-table-read-api` |
| New OneLake security UX with Members and Data Tabs (Generally Available) | ga | `ops-onelake-security-data-access-roles` (covered by this broader row; new OneLake security UX) |
| Custom Live Pools for Fabric Data Engineering (Generally Available) | ga | `analytics-spark-custom-live-pools` |
| Native JSON acceleration in the Native Execution Engine (Preview) | public-preview | `analytics-spark-nee-json-acceleration` |
| Delegated management of Custom Live Pools for workspace Members (Preview) | public-preview | `analytics-spark-delegated-live-pool-management` |
| Notebook toolkit for agentic development support (Preview) | public-preview | `analytics-spark-notebook-agentic-tooling` |
| Integration with Codex/Claude Code in Fabric Data Engineering VS Code extension | none stated | `analytics-spark-vscode-extension` (covered by this broader row) |
| Spark connector for SQL databases (Generally Available) | ga | `analytics-spark-connector-sql-databases` |
| High Concurrency Support for the Fabric Livy API (Generally Available) | ga | `analytics-spark-livy-api-high-concurrency` |
| High-concurrency support in the Microsoft ADO.NET driver (Generally Available) | ga | `analytics-spark-driver-adonet` (unsure: high concurrency in the ADO.NET driver; alt A:spark-drivers-jdbc-odbc-high-concurrency) |
| High-concurrency mode for the Microsoft JDBC driver (Generally Available) | ga | `analytics-spark-drivers-jdbc-odbc-high-concurrency` |
| High-concurrency support in the Microsoft ODBC driver (Generally Available) | ga | `analytics-spark-drivers-jdbc-odbc-high-concurrency` |
| Resize columns in your Lakehouse Explorer table preview (Generally Available) | ga | excluded: minor UI change (resize columns in Lakehouse explorer preview) |
| Project Osmos: Data engineering in Microsoft Fabric (Preview) | public-preview | `analytics-spark-data-engineering-agent` |
| Spark 4.1 Support for ML Endpoints (Preview) | public-preview | `intel-ds-ml-model-endpoints` (covered by this broader row; Spark 4.1 support) |
| Tensor-Based Models on Endpoints (Preview) | public-preview | `intel-ds-ml-model-endpoints` (covered by this broader row; tensor-based models) |
| Modernize Teradata Workloads Faster with Migration Assistant (Preview) | public-preview | `dm-warehouse-migration-assistant-teradata` |
| Fabric warehouse Custom SQL pools (Generally Available) | ga | `analytics-warehouse-sql-pool-classifier` |
| SQL pools Statement Type classifier (Generally Available) | ga | `analytics-warehouse-sql-pool-classifier` |
| Distributed Bitmap Filters (Generally Available) | ga | `analytics-warehouse-distributed-bitmap-filters` |
| New analytical functions (Preview) | public-preview | `analytics-warehouse-tsql-enhancements-qualify` (covered by this broader row) |
| T-SQL language enhancements (Preview) | public-preview | `analytics-warehouse-tsql-enhancements-qualify` (covered by this broader row) |
| Integration with Fabric User Data Functions (Preview) | public-preview | `analytics-warehouse-user-data-function-integration` |
| Automate Every Deployment with Confidence: Introducing Pre/Post Deployment Support (Preview) | public-preview | `ops-deployment-pipelines-warehouse-scripts` |
| Automate Fabric Warehouse Lifecycle Management with Item definition support in CRUD APIs | none stated | `ops-fabric-rest-apis` (covered by this broader row; item definition in Warehouse CRUD APIs) |
| Diagnose warehouse workloads with the SQL DW operations skill (Generally Available) | ga | `analytics-warehouse-mcp-and-skills` (covered by this broader row; the row bundles MCP server and several skills; this heading is the SQL DW operations skill) |
| More ways to use scalar UDFs (Preview) | public-preview | `analytics-warehouse-scalar-udfs` |
| Business Events (Generally Available) | ga | `intel-business-events-core-and-eventhouse-retention` |
| Create richer visuals and denser layouts for smarter live monitoring (Generally Available) | ga | `intel-realtime-dashboard-visuals-kpi-timeseries` |
| Manage all your Activator rules from Real-time hub (Preview) | public-preview | `intel-activator-rule-management-catalog-parameters` |
| Learn to monitor streaming data in Real-time hub in minutes (Generally Available) | ga | `intel-rth-hub-streams-and-fabric-events` (covered by this broader row) |
| Create capacity alerts quickly with ready-made templates (Generally Available) | ga | `ops-capacity-alert-templates` |
| Capacity Overview Events in Real-time hub (Generally Available) | ga | `intel-eventstream-source-fabric-capacity-events` |
| Capacity Operation Events in Real-time hub (Preview) | public-preview | `intel-eventstream-source-capacity-operation-events` |
| New Item Soft-Delete and Recovery Events in Real-time hub (Preview) | public-preview | `intel-rth-hub-streams-and-fabric-events` (covered by this broader row; new Fabric event type in Real-Time hub) |
| Fabric Event Schemaset and Schema Registry (Generally Available) | ga | `intel-eventstream-schema-registry` |
| Schema-aware Fabric Eventstreams (Preview) | public-preview | `intel-eventstream-processing-multi-schema-inference` (unsure: schema-aware Eventstreams; alt I:eventstream-schema-registry) |
| Eventstream Custom Stream Connector (Preview) | public-preview | `intel-eventstream-custom-connector` |
| Expanding Connectivity with New Connector Releases in Eventstream | none stated | excluded: roll-up of connector releases, not one capability |
| Workspace Private link for Eventstream (Preview) | public-preview | `intel-eventstream-workspace-private-link-monitoring` |
| Workspace Monitoring Azure Stream Analytics Log Support for Eventstream | none stated | `intel-eventstream-workspace-private-link-monitoring` (covered by this broader row) |
| Copilot creation of Real-Time Dashboard (Preview) | public-preview | `intel-rti-copilot-kql-dashboards` (unsure: Copilot creation of a Real-Time Dashboard; alt I:rti-copilot-dashboard-explore-data) |
| AI-native custom visual builder in Real-Time Dashboard (Preview) | public-preview | `intel-realtime-dashboard-visuals-kpi-timeseries` (covered by this broader row; custom visual builder) |
| Real-Time Dashboards with Ontology as a source (Preview) | public-preview | `intel-realtime-dashboard-ontology-source` |
| KQL/SQL query visibility in Activator UI (Generally Available) | ga | `intel-activator-query-visibility-and-sources` |
| Create and manage rules from OneLake catalog & Workspace (Preview) | public-preview | `intel-activator-rule-management-catalog-parameters` |
| Trigger Copy job as an action (Generally Available) | ga | `intel-activator-fabric-item-actions` (covered by this broader row; Copy job action) |
| Trigger Dataflow as an action (Generally Available) | ga | `intel-activator-fabric-item-actions` |
| Trigger UDF as an action (Generally Available) | ga | `intel-activator-fabric-item-actions` (covered by this broader row; UDF action) |
| Stateful conditions in Activator for Event based triggers (Generally Available) | ga | `intel-activator-stateful-conditions` |
| Dynamic thresholds in Activator (Generally Available) | ga | new: `intel-activator-dynamic-thresholds` (no threshold row exists in the matrix) |
| Large Messages support in Eventstream and Eventhouse (Preview) | public-preview | `intel-eventstream-processing-large-messages` (row title covers Eventstream and Eventhouse messages) |
| Granular Sharing for Shortcut Databases in Eventhouse (Generally Available) | ga | `intel-eventhouse-database-and-onelake-shortcuts` (covered by this broader row) |
| Update Policy on Accelerated Shortcuts in Eventhouse (Preview) | public-preview | `intel-eventhouse-update-policies-accelerated-shortcuts` |
| Entity Diagram in Eventhouse (Generally Available) | ga | `intel-eventhouse-entity-diagram` |
| New Workspace Monitoring logs for Eventhouse: throttling events, sub-optimal size, and scale-out events (Preview) | public-preview | `ops-eventhouse-monitoring-tables` |
| Support for workspace outbound access protection (Generally Available) | ga | `ops-eventhouse-outbound-access-protection` |
| Workspace-level Private Link (Generally Available) | ga | `ops-eventhouse-workspace-private-link` |
| Cluster-level Customer-Managed Key Support (Generally Available) | ga | `ops-workspace-cmk-eventhouse` |
| Connect to External Geospatial Services with Feature Service Support (Preview) | public-preview | `intel-maps-external-feature-services-oap` |
| Bring Fabric Maps into Real-Time Dashboards (Preview) | public-preview | `intel-maps-external-feature-services-oap` (row title includes maps in Real-Time Dashboards) |
| Set alerts directly from table visuals in Fabric Real-Time Dashboards | none stated | `intel-realtime-dashboard-core` (covered by this broader row; alerts from table visuals) |
| Fabric IQ MCP Server (Generally Available) | ga | `intel-iq-mcp-server` |
| Expansion of Fabric IQ to include answers from data agents and ontologies (Preview) | public-preview | `intel-iq-ontology-integrations` |
| Visualizations in the Fabric Data Agent (Generally Available) | ga | `intel-data-agent-mcp-and-visuals` |
| Scale Business Context with Topics in Fabric Data Agents (Preview) | public-preview | `intel-data-agent-topics-nl2sql-rows` |
| Model Upgrades on the Data Agent Runtime (Preview) | public-preview | `intel-data-agent-runtime-standard-and-preview` |
| Ontology as Context Source (Preview) | public-preview | `intel-iq-ontology-integrations` |
| Fabric data agents now return up to 1000 rows (Preview) | public-preview | `intel-data-agent-topics-nl2sql-rows` |
| Monitor and improve data agents with user feedback in Microsoft 365 Copilot (Preview) | public-preview | `intel-data-agent-copilot-user-feedback` |
| Microsoft Fabric data agent now supports Model Context Protocol tasks (Generally Available) | ga | `intel-data-agent-mcp-and-visuals` |
| Bring Power BI DAX measures into the Ontology | none stated | `intel-iq-ontology` (covered by this broader row) |
| Add richer business context with metadata | none stated | `intel-iq-ontology` (covered by this broader row) |
| Reuse common concepts with type hierarchies and inheritance | none stated | `intel-iq-ontology` (covered by this broader row) |
| Capture business logic with natural-language rules | none stated | `intel-iq-ontology-business-rules` |
| Reuse existing standards with RDF/OWL import and export | none stated | `intel-iq-ontology-import-export-versions` |
| Build and query ontologies conversationally | none stated | `intel-iq-ontology-agent` (covered by this broader row) |
| Organize enterprise concepts with namespaces | none stated | `intel-iq-ontology` (covered by this broader row) |
| Bind faster and query at source scale | none stated | `intel-iq-ontology` (covered by this broader row) |
| Configurable Ontology graph experiences | none stated | `intel-iq-graph-item` (unsure: graph experiences; alt I:iq-ontology-graph-materialization) |
| Apply enterprise security and network controls | none stated | `intel-iq-ontology` (unsure: security and network controls for ontology; no specific row) |
| Manage change with built-in versioning | none stated | `intel-iq-ontology-import-export-versions` (covered by this broader row; built-in versioning) |
| Simplified user experience and migration to new experience | none stated | `intel-iq-ontology` (unsure: migration to the new ontology experience) |
| Fabric Graph Updates for Flexible, Relationship-Heavy Analysis | none stated | `intel-iq-graph-item` |
| Database Hub (Preview) | public-preview | `dm-database-hub` |
| Database agent (Preview) | public-preview | `dm-database-hub-agents` |
| Azure Cosmos DB Mirroring in Microsoft Fabric Now Supports Virtual Network Data Gateways | none stated | `dm-mirror-cosmos-db` (covered by this broader row; VNet data gateway support) |
| Change Event Streaming for SQL database in Microsoft Fabric (Preview) | public-preview | `dm-sqldb-change-event-streaming` |
| Pipelines | none stated | excluded: section heading, not a capability |
| Lakehouse maintenance activity (Generally Available) | ga | `analytics-lakehouse-maintenance-activity` (unsure: two rows cover this activity; alt D:pipelines-activity-lakehouse-utility-suite) |
| Support for activity retry back-off logic (Generally Available) | ga | `dm-pipelines-retry-backoff` |
| Support for pipeline-level dependencies with run conditions (Preview) | public-preview | `dm-pipelines-level-dependencies` |
| Richer pipeline monitoring in workspace monitoring (Preview) | public-preview | `ops-workspace-monitoring` (unsure: pipeline monitoring logs; alt D:pipelines-new-monitoring-hub) |
| Fabric Actions activity (Preview) | public-preview | `dm-pipelines-activity-fabric-actions` |
| Business Actions activity (Preview) | public-preview | `dm-pipelines-activity-business-actions` |
| Mirroring for Google Big Query (Generally Available) | ga | `dm-mirror-bigquery` |
| Mirroring for SharePoint List (Generally Available) | ga | `dm-mirror-sharepoint-list` |
| Extended capabilities for Mirroring (Generally Available) | ga | `dm-mirror-delta-cdf` (covered by this broader row; heading covers Delta change feed and Snowflake views) |
| Mirroring Security Roles for Snowflake (Preview) | public-preview | `dm-mirror-snowflake-security-roles` |
| Change data capture in Copy job (Generally Available) | ga | `dm-copyjob-cdc-azure-sql-sqlserver` (covered by this broader row; generic CDC heading) |
| SCD Type 2 in Copy job (Generally Available) | ga | `dm-copyjob-scd2` |
| Audit columns in Copy job (Generally Available) | ga | `dm-copyjob-audit-columns` |
| Copy job integration with Eventstream as a source and destination (Preview) | public-preview | `dm-copyjob-eventstream-integration` |
| Copy job supports SQL CDC custom capture instance names (Generally Available) | ga | `dm-copyjob-custom-capture-names` |
| Copy job integration with workspace monitoring (Generally Available) | ga | `dm-copyjob-workspace-monitoring` |
| Custom staging database and schema for CDC and SCD Type 2 in Copy job (Generally Available) | ga | `dm-copyjob-custom-staging` |
| CDC from read-only Snowflake databases in Copy job (Generally Available) | ga | `dm-copyjob-cdc-snowflake` |
| Oracle CDC initial-load improvements (Generally Available) | ga | `dm-copyjob-cdc-oracle` (covered by this broader row; GA is for the initial-load improvements; the row tracks the connector as preview) |
| Azure Database for PostgreSQL connector for Copy job (Generally Available) | ga | `dm-copyjob-connectors-multifolder-sharepoint-pg` |
| Multi-folder copy into separate destination tables (Generally Available) | ga | `dm-copyjob-connectors-multifolder-sharepoint-pg` |
| Audit columns for Snowflake destinations (Generally Available) | ga | `dm-copyjob-audit-columns` (covered by this broader row) |
| SharePoint folders as source and destination in Copy job (Generally Available) | ga | `dm-copyjob-connectors-multifolder-sharepoint-pg` |
| Dataflow Gen2 | none stated | excluded: section heading, not a capability |
| Optimized copy to Lakehouse (Generally Available) | ga | `dm-dataflow-optimized-lakehouse-copy` |
| Offset transformation: offset a date, datetime or time column backwards or forward in time (Preview) | public-preview | `dm-dataflow-authoring-enhancements` (covered by this broader row; offset transformation) |
| Custom sort dialog (Preview) | public-preview | excluded: minor UI change (sort dialog) |
| Now and today ribbon command | none stated | excluded: minor UI change (ribbon command) |
| Data visuals in Dataflows (Preview) | public-preview | `dm-dataflow-authoring-enhancements` (covered by this broader row) |
| My Queries: your personal library of queries (Generally Available) | ga | `dm-dataflow-my-queries` |
| Shared queries: discover, share and consume queries with colleagues (Preview) | public-preview | `dm-dataflow-shared-queries` |
| New data destinations (Generally Available) | ga | `dm-dataflow-new-destinations` |
| Dynamic expression editor for data destinations (Preview) | public-preview | `dm-dataflow-destination-expressions-schema` |
| Send email from Dataflow Gen2 (Preview) | public-preview | `dm-dataflow-document-builders-html-email` |
| Dataflow diagnostics download (Generally Available) | ga | `dm-dataflow-diagnostics-download` |
| Introducing Preview only step in Navigator | none stated | excluded: `excl-df-dataflow-minor` (preview-only step) |
| Expanded support for the modern evaluator in Dataflow Gen2 | none stated | `dm-dataflow-modern-evaluator` |
| Refresh details in the Fabric Monitoring hub (Preview) | public-preview | `dm-dataflow-monitoring-hub-details` |
| Dynamic schema support for the Fabric Data Warehouse destination (Preview) | public-preview | `dm-dataflow-destination-expressions-schema` |
| Backup query results to a Lakehouse (Preview) | public-preview | `dm-dataflow-authoring-enhancements` (covered by this broader row) |
| Modern Get Data: browse Azure resources (Preview) | public-preview | excluded: minor UI change (Browse Azure in modern Get Data) |
| New enhancements for upgrading Power BI Dataflows Gen1 to Dataflows Gen2 (CI/CD) (Preview) | public-preview | `dm-dataflow-gen1-upgrade-wizard` |
| New enhancements for Mapping Data Flow Transforms in Dataflow Gen2 (Preview) | public-preview | `dm-dataflow-mdf-transforms` |
| Upgrade to Fabric Data Factory with confidence | none stated | `dm-adf-powershell-upgrade` (unsure: roll-up on upgrade tooling; alt D:synapse-pipelines-upgrade) |
| Connection Governance | none stated | excluded: section heading, not a capability |
| Data connection policies: Authentication allowlist (Generally Available) | ga | `ops-connection-authentication-allowlist` |
| Data connection policies: Tenant allowlist (Generally Available) | ga | `ops-connection-tenant-allowlist` |
| Admin APIs for cloud connections (Generally Available) | ga | `ops-cloud-connection-admin-apis` |
| Functions, Connectors and more with Fabric Apps (Preview) | public-preview | `dm-apps-functions-connectors-storage` |
| On-demand billing and Zero-provisioned (F0) Capacity (Preview) | public-preview | `ops-on-demand-billing-f0` |
| On-demand billing for Fabric Data Warehouse | none stated | `ops-on-demand-billing-f0` (covered by this broader row; Warehouse on-demand billing) |
| Estimated graphical query plan | none stated | excluded: `excl-wh-dev-migration-detail` (query editor feature, coming soon) |
| Data Warehouse in Workspace Monitoring | none stated | `analytics-warehouse-workspace-monitoring` |
| AI Insights in DW Monitor | none stated | `analytics-warehouse-monitor-query-insights` (covered by this broader row) |

## Fabric November 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-november-2026-feature-summary/5414311

| Capability | Stage | Matrix row |
|---|---|---|
| Preview versions of Domains REST APIs are no longer available | none stated | `ops-domains-subdomains` (covered by this broader row; removal of preview Domains REST APIs) |
| Access data with Power Query in Fabric notebooks (Preview) | public-preview | `analytics-spark-notebookutils-power-query` |
| Retrieve Fabric environment publishing logs through the public API (Preview) | public-preview | `analytics-spark-environments` (covered by this broader row; publishing logs API) |
| Use JFrog Artifactory with Fabric environment items (Preview) | public-preview | `analytics-spark-environment-library-publish-modes` (covered by this broader row; private feeds) |
| Optimal refresh for deletes and updates in Materialized Lake Views (Preview) | public-preview | `analytics-spark-mlv-optimal-refresh-updates-deletes` |
| Broader SQL clause support for optimal refresh in Materialized Lake Views | none stated | `analytics-spark-mlv-optimal-refresh-updates-deletes` (covered by this broader row) |
| Email alerts for failures on Materialized Lake view runs | none stated | `analytics-spark-materialized-lake-views-core` (covered by this broader row) |
| File Data Ingestion with Materialized Lake Views in Microsoft Fabric (Preview) | public-preview | new: `analytics-spark-mlv-file-data-ingestion` (unsure: file ingestion through materialized lake views; matrix MLV rows do not cover it) |
| New Metadata Sync for SQL Analytics Endpoints with path to upgrade existing endpoints (Generally Available) | ga | `analytics-sqlep-metadata-sync-v2` |
| Improved datetime reasoning for Advanced NL2SQL (Preview) | public-preview | `intel-data-agent-topics-nl2sql-rows` (covered by this broader row) |
| Add multiple topics for SQL sources in Data Agents (Preview) | public-preview | `intel-data-agent-topics-nl2sql-rows` |
| Query Templates for SQL and Semantic Models (Preview) | public-preview | `intel-data-agent-semantic-model-config-templates` (covered by this broader row; query templates) |
| Advanced NL2SQL in Data Agents (Generally Available) | ga | `intel-data-agent-topics-nl2sql-rows` (row title names the improved NL2SQL engine; the row also bundles topics) |
| Advanced DAX in Data Agents (Generally Available) | ga | `intel-data-agent-semantic-model-config-templates` (covered by this broader row; advanced DAX generation; alt I:iq-mcp-server) |
| Configure Semantic Models in Data Agents (Preview) | public-preview | `intel-data-agent-semantic-model-config-templates` |
| Build with AI Supports Topics | none stated | `intel-data-agent-build-with-ai-and-authoring-skill` (covered by this broader row) |
| Build with AI Supports Semantic Model Configurations | none stated | `intel-data-agent-build-with-ai-and-authoring-skill` (covered by this broader row) |
| Get user feedback for a Fabric data agent in Microsoft Copilot (Preview) | public-preview | `intel-data-agent-copilot-user-feedback` |
| Create a Rayfin App from Fabric data agent | none stated | `dm-apps-ai-agent-authoring-and-templates` (covered by this broader row) |
| Improved citation experience for Fabric data agent in Microsoft Copilot | none stated | excluded: minor UI change (citation display) |
| Observe Fabric data agent in Application Insight and Foundry Observability platform | none stated | excluded: `excl-data-agent-purview-and-foundry-observability` (Application Insights and Foundry observability) |
| Access the query as part of the traces for Fabric data agent in Microsoft Foundry | none stated | excluded: `excl-data-agent-purview-and-foundry-observability` (Foundry traces) |
| Semantic Model Topics | none stated | `intel-data-agent-topics-nl2sql-rows` (covered by this broader row) |
| Fabric Capability in Microsoft 365 Copilot Agent Builder (Generally Available) | ga | `intel-iq-agent-builder-copilot-studio` |
| Fabric data agents now return up to 1000 rows under standard runtime (Preview) | public-preview | `intel-data-agent-topics-nl2sql-rows` (covered by this broader row; 1,000 rows under standard runtime) |
| Fabric data agents in Microsoft Copilot Chat (Generally Available) | ga | `intel-iq-m365-copilot-chat` (unsure: data agents in Copilot Chat; alt I:data-agent-copilot-studio-m365) |
| Smart Query Acceleration for Eventhouse (Preview) | public-preview | new: `intel-eventhouse-smart-query-acceleration` (unsure: Smart Query Acceleration is not the OneLake shortcut acceleration row; confirm against the Eventhouse docs) |
| Create Activator alerts from Fabric Maps (Preview) | public-preview | `intel-maps-core-eventhouse-lakehouse-layers` (covered by this broader row; Activator alerts from Maps; no dedicated row) |
| What's new in Fabric Activator: More control and confidence (Generally Available) | ga | `intel-activator-core-rules-objects` (covered by this broader row; Activator roll-up) |
| Activator alerting for Data Warehouse (Generally Available) | ga | `intel-activator-warehouse-sql-query-rules` |
| Fabric Apps and Rayfin (Generally Available) | ga | `dm-apps-rayfin-backend` (heading also covers app lifecycle, row D:apps-deploy-git-github-actions-lifecycle) |
| New centralized app governance in OneLake Governance hub | none stated | `ops-onelake-catalog-govern` (covered by this broader row) |
| Support for new features including storage and PostgreSQL | none stated | `dm-apps-functions-connectors-storage` (covered by this broader row) |
| Build Fabric-backed applications directly in Microsoft Copilot | none stated | `dm-apps-ai-agent-authoring-and-templates` (covered by this broader row) |
| Expanded app-building experiences with Power BI | none stated | `analytics-pbi-desktop-for-apps` (covered by this broader row) |
| Fabric HorizonDB | none stated | `dm-horizondb-core` |
| New Copilot experience in Dataflow Gen2 (Preview) | public-preview | `dm-copilot-dataflow-gen2-new-experience` |
| Browse SharePoint files and folders in Dataflow Gen2 (Preview) | public-preview | `dm-connections-recency-sharepoint-picker` (covered by this broader row; browse SharePoint in Dataflow Gen2) |
| New Browse Azure experience in Dataflow Gen2 (Preview) | public-preview | excluded: minor UI change (browse Azure in Dataflow Gen2) |
| Google BigQuery data destination and Amazon S3 connectivity in Dataflow Gen2 (Preview) | public-preview | `dm-dataflow-new-destinations` (covered by this broader row; BigQuery destination is preview in the heading) |
| HTML document builder and Send Email with HTML bodies in Dataflow Gen2 (Preview) | public-preview | `dm-dataflow-document-builders-html-email` |
| PostgreSQL data destination in Dataflow Gen2 (Generally Available) | ga | `dm-dataflow-new-destinations` (covered by this broader row; PostgreSQL destination) |
| Upgrade Power BI Dataflows Gen1 to Dataflow Gen2 (CI/CD) with the Upgrade Wizard and API (Generally Available) | ga | `dm-dataflow-gen1-upgrade-wizard` |
| Mapping Data Flow Transforms in Dataflow Gen2 (Generally Available) | ga | `dm-dataflow-mdf-transforms` |
| Bring Viva Insights data to your analytics platform (Preview) | public-preview | new: `dm-viva-insights-data-export` (unsure: Viva Insights data into Fabric; no row found) |

## Power BI February 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_pbiupdatesblog/power-bi-february-2026-feature-summary/5173936

| Capability | Stage | Matrix row |
|---|---|---|
| Deprecation of Hierarchies in Power BI scorecards | deprecated | `analytics-pbi-scorecard-hierarchies-heatmap-retired` |
| Deprecation of SSRS, PBIRS and SSAS Management Packs in SCOM | deprecated | `analytics-pbi-2026-deprecations` (covered by this broader row) |
| Deprecation of legacy Import Excel & CSV experience in Power BI Service | deprecated | `analytics-pbi-2026-deprecations` (row names legacy Excel/CSV import) |
| Deprecation of the Simba Vertica ODBC driver | deprecated | `analytics-pbi-2026-deprecations` (covered by this broader row; alt A:pbi-odbc-to-adbc-transition) |
| Expanded prompt input character limit | none stated | excluded: limit change (prompt character limit) |
| Filter or enter data in reports with Input slicer (Generally Available) | ga | `analytics-pbi-input-slicer` |
| Paste selections into any report slicer | none stated | `analytics-pbi-visual-style-presets-slicers-accessibility` (covered by this broader row) |
| Card visual updates | none stated | `analytics-pbi-report-authoring-preview-items` (covered by this broader row) |
| Fonts compatible with non-Windows devices for Power BI reports | none stated | excluded: minor reporting change (fonts) |
| Preview visuals update | none stated | `analytics-pbi-report-authoring-preview-items` (covered by this broader row) |
| Conditional formatting dialog updates | none stated | excluded: minor UI change (conditional formatting dialog) |
| Improved error dialogs in Power BI Desktop | none stated | excluded: minor UI change (error dialogs) |
| Azure Maps visual updates | none stated | `analytics-pbi-azure-maps-visual-updates` |
| Fewer steps to insight in Power BI apps – a more conversational Copilot and app summaries | none stated | `analytics-pbi-copilot-in-reports` (unsure: conversational Copilot and summaries in apps; alt A:pbi-org-apps) |
| Org Apps now feature Persistent Report Filters and Reset Functionality (Preview) | public-preview | `analytics-pbi-org-apps` (covered by this broader row) |
| Reminder: update on column sizing in tables and matrices | none stated | excluded: minor reporting change (column sizing reminder) |
| TABLEOF and NAMEOF DAX functions | none stated | excluded: small DAX function additions (TABLEOF, NAMEOF) |
| Fabric Copilot capacity tenant setting default update | none stated | `intel-copilot-in-fabric-admin-and-regions` (covered by this broader row) |

## Power BI March 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_pbiupdatesblog/power-bi-march-2026-feature-summary/5173928

| Capability | Stage | Matrix row |
|---|---|---|
| Deprecation of Old File Picker Experience in Power BI Desktop | deprecated | `analytics-pbi-2026-deprecations` (row names the old file picker) |
| QuickBooks Online Connector Retirement | deprecated | excluded: `excl-df-connectors` (QuickBooks connector retirement) |
| Copilot pane user experience update | none stated | excluded: minor UI change (Copilot pane) |
| Copilot feedback update | none stated | excluded: minor UI change (Copilot feedback) |
| AI Narrative auto refresh | none stated | `analytics-pbi-copilot-in-reports` (covered by this broader row) |
| Translytical task flows (Generally Available) | ga | `dm-translytical-task-flows` |
| Modern visual defaults and customizing theme improvements (Preview) | public-preview | `analytics-pbi-modern-visual-defaults-themes` (covered by this broader row) |
| Custom totals (Preview) | public-preview | `analytics-pbi-visual-calculations-custom-totals` |
| Series label leader lines for line charts | none stated | excluded: minor reporting change (series label leader lines) |
| Report theme updates | none stated | `analytics-pbi-modern-visual-defaults-themes` (covered by this broader row) |
| Input slicer now supports conditional formatting | none stated | `analytics-pbi-input-slicer` (covered by this broader row) |
| Direct Lake in OneLake (Generally Available) | ga | `analytics-pbi-direct-lake-on-onelake` |
| TMDL View in web modeling (Preview) | public-preview | `analytics-pbi-tmdl-view` |
| DAX user-defined functions (Preview) | public-preview | `analytics-pbi-dax-user-defined-functions` |
| IBM Netezza ODBC Driver (Generally Available) | ga | excluded: `excl-df-connectors` (Netezza ODBC connector) |

## Power BI April 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_pbiupdatesblog/power-bi-april-2026-feature-summary/5173904

| Capability | Stage | Matrix row |
|---|---|---|
| Deprecation of Old File Picker Experience in Power BI Desktop | deprecated | `analytics-pbi-2026-deprecations` (row names the old file picker) |
| Deprecating the Built-In Netezza ODBC Driver | deprecated | `analytics-pbi-2026-deprecations` (covered by this broader row) |
| Copilot in Power BI mobile now offers expanded features | none stated | `analytics-pbi-mobile-apps` (covered by this broader row) |
| Modern visual defaults and customize theme improvements (Preview) | public-preview | `analytics-pbi-modern-visual-defaults-themes` (covered by this broader row) |
| Fixed size layout for card, button slicer, and list slicer visuals | none stated | `analytics-pbi-report-authoring-preview-items` (covered by this broader row) |
| Card visual: Category interactivity and formatting updates | none stated | `analytics-pbi-report-authoring-preview-items` (covered by this broader row) |
| Azure Maps visual: Map style picker sync | none stated | `analytics-pbi-azure-maps-visual-updates` (covered by this broader row) |
| Easily identify preview visuals in the Visualizations pane | none stated | excluded: minor UI change (preview marker in the Visualizations pane) |
| Narrative Visual Default Type Update | none stated | excluded: minor reporting change (narrative visual default) |
| Direct Lake calculated columns and tables (Preview) | public-preview | `analytics-pbi-direct-lake-calculated-columns-tables` |
| User context aware calculated columns (Preview) | public-preview | `analytics-pbi-direct-lake-calculated-columns-tables` |
| DAX user-defined functions (Preview) | public-preview | `analytics-pbi-dax-user-defined-functions` |

## Power BI May 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_pbiupdatesblog/power-bi-may-2026-feature-summary/5182174

| Capability | Stage | Matrix row |
|---|---|---|
| Explore Improvements | none stated | `analytics-pbi-copilot-in-reports` (covered by this broader row) |
| Copilot summary shortcuts | none stated | `analytics-pbi-copilot-in-reports` (covered by this broader row) |
| Copilot Narrative visual now supports embedding in customer applications (Preview) | public-preview | `analytics-pbi-copilot-in-reports` (covered by this broader row) |
| Visual calculations and custom totals (Generally Available) | ga | `analytics-pbi-visual-calculations-custom-totals` |
| Custom totals: None and Average (Generally Available) | ga | `analytics-pbi-visual-calculations-custom-totals` |
| Set as landing page (Generally Available) | ga | excluded: minor UI change (landing page setting) |
| Default format string locale for dates and numbers (Generally Available) | ga | excluded: minor modeling setting (default locale) |
| Translytical task flows: optional parameters and default values (Generally Available) | ga | `dm-translytical-task-flows` (covered by this broader row) |
| Input slicer numeric column support (Generally available) | ga | `analytics-pbi-input-slicer` |
| Matrix auto-expand for embedded visuals and Explore (Generally Available) | ga | excluded: minor reporting change (matrix auto-expand) |
| Text box in Power BI reports list formatting improvements (Generally Available) | ga | excluded: minor reporting change (text box list formatting) |
| Azure maps formatting pane (Generally Available) | ga | `analytics-pbi-azure-maps-visual-updates` |
| Modern visual defaults improvements (Preview) | public-preview | `analytics-pbi-modern-visual-defaults-themes` (covered by this broader row) |
| Column fixed and default width for table and matrix (Generally Available) | ga | `analytics-pbi-report-authoring-preview-items` (covered by this broader row) |
| Subscriptions support for Power BI reports in org apps (Preview) | public-preview | `analytics-pbi-subscriptions-export` |
| Version History in Power BI Desktop | none stated | new: `analytics-pbi-desktop-version-history` (unsure: Desktop version history; no row found) |
| Faster access to Web Modeling for Semantic Model authors | none stated | excluded: minor UI change (web modeling entry point) |
| New Get Data experience in Power BI Desktop (Preview) | public-preview | `analytics-pbi-connectivity-previews` |

## Power BI June 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_pbiupdatesblog/power-bi-june-2026-feature-summary/5193264

| Capability | Stage | Matrix row |
|---|---|---|
| Fabric Apps for Semantic Models (Preview) | public-preview | `analytics-pbi-desktop-for-apps` (covered by this broader row) |
| Copilot in Web Modeling (Preview) | public-preview | `analytics-pbi-web-modeling-copilot-settings-pane` |
| AI-Powered Power BI reporting: From design to deployment with agent skills (Preview) | public-preview | `analytics-pbi-agentic-authoring-skills` |
| Data answering available in Fabric Skills, Cowork & M365 Chat (Frontier) | none stated | `intel-iq-m365-copilot-chat` (covered by this broader row) |
| Shape map (Generally Available) | ga | excluded: report visual going GA; the matrix has no row per visual |
| Date picker for slicers (Preview) | public-preview | `analytics-pbi-visual-style-presets-slicers-accessibility` |
| Auto-expand options for matrix row and column headers (Generally Available) | ga | excluded: minor reporting change (matrix auto-expand) |
| Scatter charts: Auto-fit markers | none stated | excluded: minor reporting change (scatter markers) |
| Axis improvements for bar and column charts (Generally Available) | ga | excluded: minor reporting change (axis options) |
| Card visual image hover state options (Generally Available) | ga | `analytics-pbi-report-authoring-preview-items` (covered by this broader row; card visual) |
| Slicer visual selection icon color formatting (Generally Available) | ga | excluded: minor reporting change (slicer icon color) |
| Matrix and table fixed width conditional formatting (Generally Available) | ga | excluded: minor reporting change (fixed width conditional formatting) |
| Azure map selections on by default (Generally Available) | ga | `analytics-pbi-azure-maps-visual-updates` (covered by this broader row) |
| Tooltip options for Power BI visuals (Generally Available) | ga | excluded: minor reporting change (tooltip options) |
| DAX user-defined functions (Generally Available) | ga | `analytics-pbi-dax-user-defined-functions` |
| DAX query view results grid with filtering and sorting (Generally Available) | ga | excluded: minor UI change (DAX query view grid) |
| Power BI Enhanced Report Format (PBIR) Default-On update | none stated | `analytics-pbi-pbip-pbir-default-ga` (covered by this broader row) |
| New Desktop Bridge (Preview) | public-preview | new: `analytics-pbi-desktop-bridge` (unsure: heading only; behaviour of the Desktop Bridge is not confirmed) |
| Power BI in Teams: Power BI tabs are now supported in private and shared channels | none stated | `analytics-pbi-teams-sharepoint-outlook` (covered by this broader row) |

## Power BI July 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_pbiupdatesblog/power-bi-july-2026-feature-summary/5303533

| Capability | Stage | Matrix row |
|---|---|---|
| Deprecation of Old File Picker experience in Power BI Desktop | deprecated | `analytics-pbi-2026-deprecations` (row names the old file picker) |
| Update your report defaults and use color palettes with the modern visual defaults (Preview) | public-preview | `analytics-pbi-modern-visual-defaults-themes` (covered by this broader row) |
| Conditional formatting for line charts and legends (Generally Available) | ga | excluded: minor reporting change (conditional formatting for line charts) |
| Report page tab navigation improvements (Generally Available) | ga | excluded: minor UI change (page tab navigation) |
| Simplified title spacing for visuals | none stated | excluded: minor reporting change (title spacing) |
| Visuals calculations LOOKUP function now supports INFERRED mode for associated columns | none stated | `analytics-pbi-visual-calculations-custom-totals` (covered by this broader row) |
| Org apps with audiences (Generally Available) | ga | `analytics-pbi-org-apps` |
| Bookmarks support for reports in org apps | none stated | `analytics-pbi-org-apps` (covered by this broader row) |
| Storytelling (PowerPoint embed) support for reports and visuals in org apps | none stated | `analytics-pbi-org-apps` (covered by this broader row) |
| CRUD APIs (REST) for org apps and audiences | none stated | `analytics-pbi-org-apps` (covered by this broader row) |
| CRUD APIs (REST) for paginated reports | none stated | `analytics-pbi-paginated-reports` (covered by this broader row) |
| Measure descriptions in line with triple-slash (///) comments | none stated | excluded: minor modeling change (description comments) |
| Model Options now available in Power BI Service | none stated | `analytics-pbi-web-modeling-copilot-settings-pane` (covered by this broader row) |
| New: The semantic model settings pane becomes the default (Preview) | public-preview | `analytics-pbi-web-modeling-copilot-settings-pane` |
| TMDL View on the Web | none stated | `analytics-pbi-tmdl-view` |
| Org app audiences are now in mobile apps | none stated | `analytics-pbi-mobile-apps` |

## Power BI August 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_pbiupdatesblog/power-bi-august-2026-feature-summary/5348434

| Capability | Stage | Matrix row |
|---|---|---|
| Deprecation of Old File Picker experience in Power BI Desktop | deprecated | `analytics-pbi-2026-deprecations` |
| Updates to required semantic model permissions for Fabric Apps | none stated | `analytics-pbi-desktop-for-apps` (unsure: semantic model permissions for Fabric Apps; alt D:apps-ai-agent-authoring-and-templates) |
| Copilot Summary and Copilot Narrative can now read visuals hidden behind bookmarks | none stated | `analytics-pbi-copilot-in-reports` (covered by this broader row) |
| Modern visual defaults and customize themes formatting panes (Generally Available) | ga | `analytics-pbi-modern-visual-defaults-themes` |
| Date picker for Slicer visual (Generally Available) | ga | `analytics-pbi-visual-style-presets-slicers-accessibility` |
| Center value for donut chart (Generally Available) | ga | excluded: minor reporting change (donut center value) |
| Comments support for reports in org apps | none stated | `analytics-pbi-org-apps` (covered by this broader row) |
| Matrix: Expand and collapse for column headers (Generally Available) | ga | excluded: minor reporting change (matrix expand and collapse) |
| Matrix: Set the default freeze state for row headers in the format pane | none stated | excluded: minor reporting change (matrix freeze state) |
| OneLake file URLS for report visuals and maps (Generally Available) | ga | excluded: minor reporting change (OneLake file URLs in visuals) |
| Outer padding for bar, column, line, ribbon, and waterfall charts in formatting pane (Generally Available) | ga | excluded: minor reporting change (chart padding) |
| Azure map reference layer shape-matching improvements (Generally Available) | ga | `analytics-pbi-azure-maps-visual-updates` (covered by this broader row) |
| Azure map loads filtered selection and autozoom (Generally Available) | ga | `analytics-pbi-azure-maps-visual-updates` (covered by this broader row) |
| Slicer visual dropdown border color, open icon, and hierarchy expand and collapse icon colors in formatting pane (Generally Available) | ga | excluded: minor reporting change (slicer colors) |
| More control over Semantic Model refresh in Power BI Service | none stated | `analytics-pbi-web-modeling-copilot-settings-pane` (covered by this broader row; refresh controls) |
| Convert Direct Lake Tables to Import Storage Mode in Web Modeling (Preview) | public-preview | excluded: minor modeling action in web modeling (covered by A:pbi-web-modeling-copilot-settings-pane) |
| Direct Lake Calculated Columns (Preview) | public-preview | `analytics-pbi-direct-lake-calculated-columns-tables` |
| Accessibility, Dark Mode, and Usability Upgrades | none stated | excluded: minor UI change (accessibility and dark mode) |
| Rotate view in the mobile report footer | none stated | `analytics-pbi-mobile-apps` |
| Export data to Excel in the Power BI mobile app | none stated | `analytics-pbi-mobile-apps` |
| Enhancements to Power BI Embedding in SharePoint Online | none stated | `analytics-pbi-teams-sharepoint-outlook` (covered by this broader row) |
| Faster PBIP development with instant reloads and VS Code integration | none stated | `analytics-pbi-pbip-pbir-default-ga` (covered by this broader row) |

## Power BI September 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_pbiupdatesblog/power-bi-september-2026-feature-summary/5325831

| Capability | Stage | Matrix row |
|---|---|---|
| Deprecation of Old File Picker experience in Power BI Desktop | deprecated | `analytics-pbi-2026-deprecations` |
| Power BI Agentic Experiences (Generally Available) | ga | `analytics-pbi-agentic-authoring-skills` |
| Microsoft 365 Copilot is coming to Power BI (Preview) | public-preview | `analytics-pbi-remote-authoring-mcp-m365-copilot` |
| Power BI data answers in Microsoft Copilot Chat (Generally Available) | ga | `intel-iq-m365-copilot-chat` |
| Fabric IQ Plugin in Microsoft 365 Copilot Cowork (Generally Available) | ga | `intel-iq-copilot-cowork-plugin` |
| Build Fabric Apps more easily in GitHub Copilot App (Preview) | public-preview | `dm-apps-ai-agent-authoring-and-templates` (covered by this broader row) |
| Enhanced Report Consumption Copilot with Fabric IQ | none stated | `intel-iq-microsoft-copilot-in-powerbi-fabric` (covered by this broader row) |
| New control for Copilot access to semantic models | none stated | `analytics-pbi-copilot-in-reports` |
| Remote Power BI Authoring MCP Server (Preview) | public-preview | `analytics-pbi-remote-authoring-mcp-m365-copilot` |
| New Report Ribbon on the web (Preview) | public-preview | `analytics-pbi-report-ribbon-on-object-web` |
| Live Visual Sharing in Outlook on the web (Preview) | public-preview | `analytics-pbi-teams-sharepoint-outlook` (covered by this broader row; live visual sharing is one part of the row) |
| More control and context in Power BI Home (Generally Available) | ga | excluded: minor UI change (Power BI Home) |
| Set and reset column widths in table and matrix (Generally Available) | ga | excluded: minor reporting change (column widths) |
| Visual calculations for small multiples (Generally Available) | ga | `analytics-pbi-visual-calculations-custom-totals` |
| Design ribbon for Power BI reports (Generally Available) | ga | `analytics-pbi-report-ribbon-on-object-web` |
| Slider color options for Slicer visual (Generally Available) | ga | excluded: minor reporting change (slider colors) |
| Translytical task flows show user date function (UDF) information in button action (Generally Available) | ga | `dm-translytical-task-flows` (covered by this broader row) |
| Format pane headers stay visible as you scroll (Generally Available) | ga | excluded: minor UI change (format pane headers) |
| Pick the axis initial scroll position (Generally Available) | ga | excluded: minor reporting change (axis scroll position) |
| Azure Maps geocoding improvements (Generally Available) | ga | `analytics-pbi-azure-maps-visual-updates` (covered by this broader row) |
| On-object interaction improvements (Preview) | public-preview | `analytics-pbi-report-ribbon-on-object-web` |
| Support for Fabric Apps in Org apps (Coming Soon) | coming-soon | `analytics-pbi-org-apps` (covered by this broader row; coming soon item) |
| Changes to Power BI subscription email delivery | none stated | `analytics-pbi-subscriptions-export` |
| Increased Export to Excel row limits (Coming early 2027) | coming-soon | `analytics-pbi-subscriptions-export` |
| Value selection in Narrative visual | none stated | `analytics-pbi-copilot-in-reports` (covered by this broader row) |
| Create and edit DirectQuery semantic models in the Power BI service | none stated | `analytics-pbi-web-modeling-copilot-settings-pane` |
| Approximate Distinct Count comes to Import and Direct Lake (Preview) | public-preview | `analytics-pbi-approx-distinct-string-index-fulltext` |
| Accelerate text searches in your semantic models with String Indexing (Preview) | public-preview | `analytics-pbi-approx-distinct-string-index-fulltext` |
| Introducing Full-Text Search in Power BI Semantic Models (Preview) | public-preview | `analytics-pbi-approx-distinct-string-index-fulltext` |
| New Power Query editor (Preview) | public-preview | `analytics-pbi-power-query-new-experience` (covered by this broader row; alt A:pbi-connectivity-previews) |
| Microsoft Outlook Mail connector (Preview) | public-preview | `analytics-pbi-connectivity-previews` |
| More flexible Data Privacy Firewall query patterns in Power BI Desktop (Preview) | public-preview | `analytics-pbi-connectivity-previews` |
| Mobile page indicator (Generally Available) | ga | `analytics-pbi-mobile-apps` |
| Contact details in Info drawer (Generally Available) | ga | excluded: `pbi-mobile-2026-minor` |
| Power BI Projects (PBIP) (Generally Available) | ga | `analytics-pbi-pbip-pbir-default-ga` |
| New Purge Data option for Fabric APIs | none stated | `ops-fabric-rest-apis` (unsure: purge data option for Fabric APIs; scope not confirmed) |
| Data updated and sensitivity fields of Power BI report in Microsoft Teams preview card (Coming Soon) | coming-soon | `analytics-pbi-teams-sharepoint-outlook` (covered by this broader row; coming soon item) |
| Artifact info header for Power BI tabs in Microsoft Teams (Generally Available) | ga | `analytics-pbi-teams-sharepoint-outlook` (covered by this broader row) |

## Power BI October 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_pbiupdatesblog/power-bi-october-2026-feature-summary/5374650

| Capability | Stage | Matrix row |
|---|---|---|
| Create Power BI reports with custom visuals using skills for Fabric (Generally Available) | ga | `analytics-pbi-agentic-authoring-skills` |
| Gantt chart (Preview) | public-preview | `analytics-pbi-report-authoring-preview-items` |
| List slicer with dropdown option (Preview) | public-preview | `analytics-pbi-visual-style-presets-slicers-accessibility` (covered by this broader row) |
| Chart plot area background color (Generally Available) | ga | excluded: `pbi-nov-2026-minor-reporting` (plot area background) |
| Auto-expand hierarchy axis with field parameter support (Generally Available) | ga | excluded: minor reporting change (hierarchy axis auto-expand) |
| Personal bookmarks keep column widths (Generally Available) | ga | excluded: minor reporting change (personal bookmarks) |
| More accurate surge protection with semantic models | none stated | `ops-surge-protection-capacity-level` (covered by this broader row) |

## Power BI November 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_pbiupdatesblog/power-bi-november-2026-feature-summary/5414287

| Capability | Stage | Matrix row |
|---|---|---|
| Retiring standalone Power BI Copilot experiences in favor of Microsoft Copilot (Preview) | public-preview | `analytics-pbi-copilot-retirement` (covered by this broader row; the heading stage describes the replacement experience) |
| Retiring app-scoped Copilot (Preview) in Power BI workspace apps | public-preview | `analytics-pbi-copilot-retirement` (covered by this broader row) |
| Power BI Desktop for Apps (Preview) | public-preview | `analytics-pbi-desktop-for-apps` |
| Power BI Integration with OneDrive and SharePoint (Generally Available) | ga | `analytics-pbi-onedrive-sharepoint-integration` |
| Card visual trend charts | none stated | `analytics-pbi-report-authoring-preview-items` |
| Add to style presets (Generally Available) | ga | `analytics-pbi-visual-style-presets-slicers-accessibility` (covered by this broader row) |
| List slicer with multi-line selection box and dropdown (Generally Available) | ga | `analytics-pbi-visual-style-presets-slicers-accessibility` (covered by this broader row) |
| Gantt chart updates (Preview) | public-preview | `analytics-pbi-report-authoring-preview-items` |
| Table and matrix filtering from action buttons within visual title (Preview) | public-preview | `analytics-pbi-report-authoring-preview-items` |
| Slicer mode (date picker, dropdown, list) can be set using custom theme (Generally Available) | ga | excluded: `pbi-nov-2026-minor-reporting` (slicer mode in custom themes) |
| Default slicer mode for dates is now “date picker” (Generally Available) | ga | `analytics-pbi-visual-style-presets-slicers-accessibility` |
| Icons visibility improvements for high contrast mode (Generally Available) | ga | `analytics-pbi-visual-style-presets-slicers-accessibility` (covered by this broader row) |
| Blank reports in the web communicate better next steps (Generally Available) | ga | excluded: `pbi-nov-2026-minor-reporting` (blank-report guidance) |
| Azure Maps support for sovereign clouds (Generally Available) | ga | `analytics-pbi-azure-maps-sovereign` |
| Plot area background color and transparency (Generally Available) | ga | excluded: `pbi-nov-2026-minor-reporting` (plot area background) |
| Drag and drop navigation ordering in Org Apps | none stated | `analytics-pbi-org-apps-nov-2026` |
| Multi-tasking support for Org Apps | none stated | `analytics-pbi-org-apps-nov-2026` |
| Convert existing Org Apps to use audiences | none stated | `analytics-pbi-org-apps-nov-2026` |
| Apps page updates coming soon; now available in Fabric | coming-soon | `analytics-pbi-org-apps-nov-2026` (covered by this broader row) |
| Semantic views (Preview) | public-preview | `analytics-pbi-semantic-views` |
| M parameter support for Direct Lake on OneLake models (Preview) | public-preview | `analytics-pbi-direct-lake-m-parameters-pipelines` |
| Switch Power Query experiences from Get Data (Preview) | public-preview | `analytics-pbi-power-query-new-experience` |
| Open Fabric Apps directly in Power BI Mobile (Coming soon) | coming-soon | `analytics-pbi-mobile-fabric-apps` |
| Embed workspace apps in SharePoint Online (Coming soon) | coming-soon | `analytics-pbi-teams-sharepoint-outlook` (covered by this broader row; coming soon item) |

## Power BI December 2026 Feature Summary

https://community.fabric.microsoft.com/blog/fbc_pbiupdatesblog/power-bi-december-2026-feature-summary/5452242

| Capability | Stage | Matrix row |
|---|---|---|
| Q&A virtual analyst retiring in January 2027 | deprecated | `analytics-pbi-2026-deprecations` (row names Q&A) |
| Plan for the retirement of R and Python visuals in May 2027 | deprecated | `analytics-pbi-2026-deprecations` (covered by this broader row; R and Python visuals; row names R/Python embed visuals) |
| Public REST API support for Copilot access to semantic models | none stated | `analytics-pbi-copilot-in-reports` (covered by this broader row) |
| Improvements in Report Consumption Copilot with Fabric IQ | none stated | `intel-iq-microsoft-copilot-in-powerbi-fabric` (covered by this broader row) |
| Fabric Spark Workspace Monitoring (Preview) | public-preview | `ops-workspace-monitoring` (unsure: Spark workspace monitoring; alt A:spark-monitoring-diagnostics) |
| Serve PyTorch and TensorFlow models with Fabric ML endpoints (Preview) | public-preview | `intel-ds-ml-model-endpoints` (covered by this broader row; PyTorch and TensorFlow models) |
| Paginated report web authoring (Generally Available) | ga | `analytics-pbi-paginated-reports` (covered by this broader row) |
| Workspace outbound access protection for paginated reports | none stated | `ops-outbound-access-protection-core` (covered by this broader row) |
| Drag and drop to publish reports in Workspaces (Generally Available) | ga | excluded: minor UI change (drag and drop publish) |
| Reorder report pages without dragging (Generally Available) | ga | excluded: minor UI change (reorder pages) |
| Select multiple items at once with shift-click (Generally Available) | ga | excluded: minor UI change (shift-click selection) |
| Gantt to include reference lines, more categories, data label updates, and built-in style presets (Preview) | public-preview | `analytics-pbi-report-authoring-preview-items` |
| Background option for reference line labels (Generally Available) | ga | excluded: minor reporting change (reference line label background) |
| Filter action buttons for other core visuals (Generally Available) | ga | `analytics-pbi-report-authoring-preview-items` (covered by this broader row; filter action buttons) |
| Matrix +/- icon options to align with text (Generally Available) | ga | excluded: minor reporting change (matrix icons) |
| Rounded and snipped corners for bars and columns (Generally Available) | ga | excluded: minor reporting change (rounded corners) |
| Sort action button for table visual (Generally Available) | ga | excluded: minor reporting change (sort action button) |
| Total and subtotal position options for matrix visual (Generally Available) | ga | excluded: minor reporting change (matrix total position) |
| Style visual titles with a “large title” theme text style (Generally Available) | ga | excluded: minor reporting change (large title style) |
| Update visual style presets more easily (Generally Available) | ga | `analytics-pbi-visual-style-presets-slicers-accessibility` (covered by this broader row) |
| On-object Interaction Improvements (Preview) | public-preview | `analytics-pbi-report-ribbon-on-object-web` |
| Turn sticky headers on or off in the formatting pane (Generally Available) | ga | excluded: minor reporting change (sticky headers) |
| Choose how category labels appear in card visual (Generally Available) | ga | `analytics-pbi-report-authoring-preview-items` (covered by this broader row; card visual) |
| Dynamic calculated columns and Direct Lake calculated columns (Generally Available) | ga | `analytics-pbi-direct-lake-calculated-columns-tables` |
| Improved performance in the new query editor (Preview) | public-preview | `analytics-pbi-power-query-new-experience` (covered by this broader row) |
| New Power Query UI – Closing feature gaps | none stated | `analytics-pbi-power-query-new-experience` (covered by this broader row) |
| Power BI mobile app gets a new look on iOS and iPadOS (Generally Available) | ga | excluded: `pbi-mobile-2026-minor` (iOS look) |
| Embed org apps in SharePoint Online (Coming Soon) | coming-soon | `analytics-pbi-org-apps-nov-2026` (covered by this broader row; coming soon item) |
| TMDL view on the web (Generally Available) | ga | `analytics-pbi-tmdl-view` |
| CI/CD for Reports (Generally Available) | ga | `analytics-pbi-pbip-pbir-default-ga` (unsure: CI/CD for reports; alt O:deployment-pipelines) |
| Agentic Analytics Launcher from Power BI Desktop with VS Coder | none stated | `analytics-pbi-agentic-authoring-skills` (covered by this broader row) |
