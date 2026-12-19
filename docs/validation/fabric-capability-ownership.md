# Fabric Capability Refresh: Artifact Ownership Map

**Item 1 deliverable** for PRP `fabric-capability-refresh` | **Cutoff:** `2026-12-05` (Item 1 froze `2026-12-04`; counts reconciled by Item 10) | **Matrix:** [fabric-capability-coverage.yaml](fabric-capability-coverage.yaml) | **Audit:** [fabric-capability-audit.md](fabric-capability-audit.md)

Exact paths for Items 2 to 8 and 10 so they can be dispatched without overlapping writes. Row ids refer to the matrix. Paths marked *coordinate with use-case-depth* overlap the unmerged `docs/use-case-depth` baseline (HEAD `251389d` plus uncommitted changes in the main checkout); inspect their current content before editing and never reset or stash that checkout.

> **Safe-sharing addition (2026-12-14).** Operations group `09-safe-public-sharing` and two rows (`ops-publish-to-web-embed-code-governance`, `ops-pre-publish-model-review`) were added by PRP `fabric-governance-safe-sharing`; the matrix cutoff moved to 2026-12-14 (see the audit page). Existing rows keep their own `verified_on`.

> **Item 10 reconciliation (2026-12-05).** Per-bundle row counts below now follow the final matrix (rows whose stage was rechecked moved between preview and GA, and three rows became blocked and left their demo group: `analytics-lakehouse-maintenance-activity`, `intel-ds-ai-functions-notebooks`, `ops-workspace-ip-firewall`; their ids may still appear in the file lists below as historical ownership, but they have no runnable demo until the conflict is resolved, see the audit). Two rows were added without a demo group: `ops-capacity-overage` (guidance in `docs/features/capacity-surge-and-billing.md`) and `analytics-pbi-scorecard-hierarchies-heatmap-retired` (notice in `docs/features/scorecards-metrics.md`). No owned path changed.


## Item 2: canonical feature guidance (`docs/features/*.md`)

Item 2 owns 61 existing pages and 27 new pages (`docs/features/index.md` and `docs/features/whats-new.md` belong to Item 10). Roadmap and unconfirmed rows are labelled in place or isolated in `roadmap-watchlist.md`, never presented as available.

### Existing pages to edit

| Page | Rows | Row ids it fixes |
|---|---|---|
| `docs/features/ai-copilot-configuration.md` | 3 | `analytics-pbi-copilot-retirement`, `intel-copilot-in-fabric-admin-and-regions`, `intel-dspm-for-ai-copilots-data-agents` |
| `docs/features/anomaly-detection-rti.md` | 2 | `intel-anomaly-detection-rti`, `intel-anomaly-detection-set-alerts` |
| `docs/features/apache-airflow-job.md` | 2 | `dm-airflow-job`, `dm-airflow-fabric-item-operators` |
| `docs/features/automl-model-endpoints.md` | 4 | `intel-ds-mlflow-experiments`, `intel-ds-automl-low-code`, `intel-ds-ml-model-endpoints`, `intel-ds-ml-endpoint-dataflow-gen2` |
| `docs/features/composite-models.md` | 3 | `analytics-warehouse-copy-into-workspace-identity`, `analytics-pbi-direct-lake-on-onelake`, `analytics-pbi-composite-models` |
| `docs/features/copy-job-cdc.md` | 17 | `dm-copyjob-full-and-watermark`, `dm-copyjob-cdc-azure-sql-sqlserver`, `dm-copyjob-cdc-oracle`, `dm-copyjob-cdc-snowflake`, `dm-copyjob-cdc-bigquery`, `dm-copyjob-cdc-sap-datasphere`, `dm-copyjob-scd2`, `dm-copyjob-custom-capture-names`, `dm-copyjob-audit-columns`, `dm-copyjob-custom-staging`, `dm-copyjob-destination-cdf`, `dm-copyjob-workspace-monitoring`, `dm-copyjob-auto-partitioning`, `dm-copyjob-eventstream-integration`, `dm-copyjob-lakehouse-upsert`, `dm-copyjob-connectors-multifolder-sharepoint-pg`, `dm-copyjob-operations-schedules-gateway-cicd` |
| `docs/features/cross-database-queries.md` | 1 | `analytics-warehouse-overview-tsql` |
| `docs/features/data-activator.md` | 8 | `intel-eventstream-activator-rules-in-eventstream`, `intel-business-events-publish-activator`, `intel-activator-core-rules-objects`, `intel-activator-stateful-conditions`, `intel-activator-fabric-item-actions`, `intel-activator-query-visibility-and-sources`, `intel-activator-warehouse-sql-query-rules`, `intel-activator-rule-management-catalog-parameters` |
| `docs/features/data-agent-api.md` | 5 | `intel-data-agent-core`, `intel-data-agent-sdk-evaluation`, `intel-data-agent-service-principal`, `intel-data-agent-foundry-service`, `intel-data-agent-mcp-and-visuals` |
| `docs/features/data-agents.md` | 9 | `intel-data-agent-core`, `intel-data-agent-sdk-evaluation`, `intel-data-agent-service-principal`, `intel-data-agent-copilot-studio-m365`, `intel-data-agent-foundry-service`, `intel-data-agent-mcp-and-visuals`, `intel-data-agent-topics-nl2sql-rows`, `intel-data-agent-alm-git-deployment`, `ops-fabric-cli` |
| `docs/features/database-hub.md` | 3 | `dm-database-hub`, `dm-database-hub-agents`, `dm-database-hub-telemetry-adx` |
| `docs/features/dataflow-gen2-ai-prompt-transform.md` | 1 | `dm-dataflow-ai-prompt-transform` |
| `docs/features/dataflow-gen2.md` | 12 | `dm-dataflow-gen2-core`, `dm-dataflow-partitioned-compute`, `dm-dataflow-new-destinations`, `dm-dataflow-optimized-lakehouse-copy`, `dm-dataflow-my-queries`, `dm-dataflow-shared-queries`, `dm-dataflow-diagnostics-download`, `dm-dataflow-monitoring-hub-details`, `dm-dataflow-destination-expressions-schema`, `dm-dataflow-public-api-parameters`, `dm-dataflow-authoring-enhancements`, `dm-dataflow-cicd-default-save-as` |
| `docs/features/dax-user-defined-functions.md` | 1 | `analytics-pbi-dax-user-defined-functions` |
| `docs/features/dbt-fabric-integration.md` | 2 | `dm-dbt-job`, `dm-dbt-fusion-preview` |
| `docs/features/deltaflow-eventstreams.md` | 1 | `intel-eventstream-processing-deltaflow` |
| `docs/features/deployment-pipelines.md` | 5 | `analytics-warehouse-source-control-cicd`, `ops-deployment-pipelines`, `ops-deployment-plans`, `ops-deployment-pipelines-warehouse-scripts`, `ops-udf-deployment-plan-action` |
| `docs/features/digital-twin-builder.md` | 1 | `intel-digital-twin-builder-core` |
| `docs/features/direct-lake.md` | 4 | `analytics-pbi-direct-lake-on-onelake`, `analytics-pbi-direct-lake-on-sql-fallback`, `analytics-pbi-direct-lake-m-parameters-pipelines`, `analytics-pbi-direct-lake-calculated-columns-tables` |
| `docs/features/eventhouse-entity-diagrams.md` | 1 | `intel-eventhouse-entity-diagram` |
| `docs/features/eventhouse-vector-database.md` | 4 | `analytics-spark-python-notebooks`, `intel-eventhouse-vector-search`, `intel-eventhouse-openai-plugins`, `intel-ds-rag-vector-patterns` |
| `docs/features/fabric-extensibility-toolkit.md` | 3 | `ops-extensibility-toolkit`, `ops-workload-hub`, `ops-workload-hub-workspace-assignment` |
| `docs/features/fabric-iq-conversational-analytics.md` | 4 | `intel-iq-m365-copilot-chat`, `intel-iq-copilot-cowork-plugin`, `intel-iq-agent-builder-copilot-studio`, `intel-iq-microsoft-copilot-in-powerbi-fabric` |
| `docs/features/fabric-iq-planning.md` | 3 | `intel-iq-plan`, `intel-iq-plan-native-engine`, `intel-iq-plan-components` |
| `docs/features/fabric-iq.md` | 9 | `intel-operations-agent-core`, `intel-iq-workload-overview`, `intel-iq-ontology`, `intel-iq-ontology-integrations`, `intel-iq-plan`, `intel-iq-ontology-agent`, `intel-iq-ontology-import-export-versions`, `intel-iq-ontology-graph-materialization`, `intel-iq-foundry-fabric-iq-connect` |
| `docs/features/fabric-mcp.md` | 8 | `dm-pipelines-mcp`, `analytics-warehouse-mcp-and-skills`, `intel-rti-mcp-eventhouse-activator-remote`, `intel-iq-mcp-server`, `intel-mcp-fabric-core-remote`, `intel-mcp-other-servers-preview`, `intel-mcp-ontology-server`, `intel-mcp-operations-agent-server` |
| `docs/features/fabric-rest-apis.md` | 2 | `ops-fabric-rest-apis`, `ops-fabric-admin-apis` |
| `docs/features/fabric-sql-database.md` | 8 | `dm-migration-assistant-sql-database`, `dm-mirror-fabric-sql-database`, `dm-sqldb-core`, `dm-sqldb-vector-indexes`, `dm-sqldb-change-event-streaming`, `dm-sqldb-data-virtualization`, `dm-sqldb-max-vcores-skills-privatelinks`, `ops-sql-database-auditing` |
| `docs/features/fabric-unified-admin-monitoring.md` | 5 | `ops-capacity-metrics-app`, `ops-admin-monitoring-workspace`, `ops-observability-insights-operations-agent`, `ops-fabric-audit-log`, `ops-monitor-hub-failure-notifications` |
| `docs/features/fabric-us-government.md` | 6 | `analytics-spark-connector-sql-databases`, `analytics-pbi-org-apps`, `analytics-pbi-azure-maps-sovereign`, `intel-operations-agent-core`, `ops-fabric-gcc-high-restrictions`, `ops-fabric-gcc-commercial` |
| `docs/features/federated-fabric-gcc.md` | 2 | `analytics-warehouse-tsql-enhancements-qualify`, `ops-fabric-gcc-commercial` |
| `docs/features/gateway-powershell-automation.md` | 3 | `dm-opdg`, `dm-opdg-update-softdelete`, `dm-connections-gateways-rest-apis` |
| `docs/features/git-integration.md` | 10 | `analytics-spark-notebook-lakehouse-auto-binding`, `analytics-spark-lakehouse-git-deployment-pipelines`, `analytics-warehouse-source-control-cicd`, `analytics-spark-lakehouse-git-dar-tracking`, `ops-git-integration-core`, `ops-git-supported-items-preview`, `ops-branch-workspaces`, `ops-branch-workspace-admin-profile`, `ops-create-workspace-relation-api`, `ops-file-level-git-commit` |
| `docs/features/graph-in-fabric.md` | 2 | `intel-iq-graph-item`, `intel-iq-graph-nl2gql-data-agent` |
| `docs/features/maps-in-fabric.md` | 2 | `intel-maps-core-eventhouse-lakehouse-layers`, `intel-maps-external-feature-services-oap` |
| `docs/features/materialized-lake-views.md` | 6 | `analytics-spark-materialized-lake-views-core`, `analytics-spark-mlv-optimal-refresh-updates-deletes`, `analytics-spark-mlv-refresh-activity-event-driven`, `analytics-spark-mlv-analytics-insights`, `analytics-spark-mlv-data-quality`, `analytics-spark-mlv-pyspark-authoring-notebookutils` |
| `docs/features/mirroring.md` | 14 | `dm-mirror-azure-sql-db`, `dm-mirror-azure-sql-mi`, `dm-mirror-sql-server-2016-2022`, `dm-mirror-sql-server-2025`, `dm-mirror-cosmos-db`, `dm-mirror-snowflake`, `dm-mirror-postgresql`, `dm-mirror-mysql`, `dm-mirror-oracle`, `dm-mirror-sap-datasphere`, `dm-mirror-bigquery`, `dm-mirror-sharepoint-list`, `dm-mirror-databricks-catalog`, `dm-mirror-open-mirroring` |
| `docs/features/notebook-resources-environments.md` | 2 | `analytics-spark-environments`, `analytics-spark-notebook-resources-in-git` |
| `docs/features/onelake-catalog.md` | 10 | `ops-onelake-catalog-govern`, `ops-onelake-catalog-explore`, `ops-catalog-search-rest-api`, `ops-tags`, `ops-metadata-scanning`, `ops-onelake-catalog-secure-tab`, `ops-onelake-catalog-explore-govern-secure-overview`, `ops-lineage-view`, `ops-impact-analysis`, `ops-govern-admin-experiences` |
| `docs/features/onelake-iceberg-interop.md` | 4 | `analytics-lakehouse-delta-column-mapping`, `analytics-onelake-iceberg-delta-virtualization`, `analytics-onelake-table-apis-iceberg-rest`, `analytics-onelake-table-read-api` |
| `docs/features/onelake-security.md` | 4 | `ops-onelake-security-data-access-roles`, `ops-onelake-security-rls-cls`, `ops-onelake-security-sql-endpoint-modes`, `ops-onelake-security-authorized-third-party-engines` |
| `docs/features/onelake-shortcuts-s3-gcs-dataverse.md` | 3 | `analytics-lakehouse-delegated-onelake-shortcuts`, `analytics-sqlep-metadata-sync-v2`, `analytics-onelake-shortcuts-core` |
| `docs/features/paginated-reports.md` | 1 | `analytics-pbi-paginated-reports` |
| `docs/features/pipeline-approval-activity.md` | 1 | `dm-pipelines-approval-activity` |
| `docs/features/rag-patterns-deep-dive.md` | 1 | `intel-ds-rag-vector-patterns` |
| `docs/features/real-time-hub.md` | 10 | `intel-eventstream-sources-azure-messaging`, `intel-eventstream-sources-kafka-cloud-streams`, `intel-eventstream-source-database-cdc`, `intel-eventstream-source-fabric-capacity-events`, `intel-eventstream-schema-registry`, `intel-eventstream-destinations-core`, `intel-rth-hub-streams-and-fabric-events`, `intel-business-events-consume-eventstream`, `intel-realtime-dashboard-core`, `intel-eventstream-source-capacity-operation-events` |
| `docs/features/real-time-intelligence.md` | 18 | `intel-eventstream-sources-kafka-cloud-streams`, `intel-eventstream-source-database-cdc`, `intel-eventstream-processing-no-code-operators`, `intel-eventstream-processing-sql-operator`, `intel-eventstream-schema-registry`, `intel-eventstream-destinations-core`, `intel-business-events-publish-eventstream`, `intel-business-events-core-and-eventhouse-retention`, `intel-business-events-publish-notebook-udf`, `intel-eventhouse-kql-database-core`, `intel-realtime-dashboard-core`, `intel-realtime-dashboard-visuals-kpi-timeseries`, `intel-realtime-dashboard-ontology-source`, `intel-maps-core-eventhouse-lakehouse-layers`, `intel-rti-copilot-kql-dashboards`, `intel-rti-mcp-eventhouse-activator-remote`, `intel-eventstream-source-cribl`, `intel-eventstream-source-solace` |
| `docs/features/scorecards-metrics.md` | 1 | `analytics-pbi-scorecards-metrics` |
| `docs/features/semantic-link.md` | 1 | `intel-ds-semantic-link` |
| `docs/features/spark-environments-job-definitions.md` | 3 | `analytics-spark-environments`, `analytics-spark-environment-maven-libraries`, `analytics-spark-job-definitions` |
| `docs/features/spark-job-definitions-deep-dive.md` | 1 | `analytics-spark-job-definitions` |
| `docs/features/tmdl-power-bi-developer-mode.md` | 2 | `analytics-pbi-direct-lake-pbip-remote-modeling`, `analytics-pbi-tmdl-view` |
| `docs/features/translytical-task-flows.md` | 1 | `dm-translytical-task-flows` |
| `docs/features/user-data-functions.md` | 4 | `dm-udf-scheduled`, `analytics-warehouse-user-data-function-integration`, `intel-business-events-publish-notebook-udf`, `ops-user-data-functions-core` |
| `docs/features/variable-libraries.md` | 1 | `ops-variable-libraries` |
| `docs/features/vnet-data-gateway.md` | 2 | `dm-vnet-gateway`, `dm-vnet-gateway-autoscale-modern-engine` |
| `docs/features/warehouse-ai-functions.md` | 1 | `analytics-warehouse-ai-functions` |
| `docs/features/warehouse-alter-column.md` | 1 | `analytics-warehouse-alter-column` |
| `docs/features/warehouse-alter-database-set.md` | 3 | `analytics-warehouse-data-retention-config`, `analytics-warehouse-time-travel`, `analytics-warehouse-snapshots` |
| `docs/features/workspace-ip-firewall.md` | 3 | `ops-surge-workspace-level`, `ops-surge-protection-capacity-level`, `ops-workspace-ip-firewall` |
| `docs/features/workspace-monitoring.md` | 4 | `ops-onelake-diagnostics`, `ops-workspace-monitoring`, `ops-item-job-event-logs`, `ops-eventhouse-monitoring-tables` |

### New feature pages (exact filenames)

| New page | Rows | Row ids it covers |
|---|---|---|
| `docs/features/administration-licensing-and-permissions.md` | 4 | `ops-fabric-region-availability`, `ops-fabric-trial`, `ops-workspace-roles`, `ops-item-permissions-and-sharing` |
| `docs/features/ai-functions-and-synapseml.md` | 3 | `intel-ds-ai-functions-multimodal`, `intel-ds-synapseml`, `intel-ds-foundry-tools-prebuilt-ai` |
| `docs/features/capacity-surge-and-billing.md` | 12 | `ops-surge-workspace-states-block-unblock`, `ops-surge-notifications`, `ops-surge-metrics-app-workspace-blocked-details`, `ops-chargeback-app`, `ops-sku-estimator`, `ops-autoscale-billing-spark`, `ops-on-demand-billing-f0`, `ops-capacity-management-govern`, `ops-capacity-metrics-preview-report`, `ops-capacity-metrics-on-demand-compute-pages`, `ops-capacity-alert-templates`, `ops-capacity-skus-and-licenses` |
| `docs/features/cosmos-db-in-fabric.md` | 1 | `dm-cosmosdb-in-fabric` |
| `docs/features/data-factory-pipeline-orchestration.md` | 10 | `dm-pipelines-conditional-retries`, `dm-pipelines-retry-backoff`, `dm-pipelines-level-dependencies`, `dm-pipelines-invoke-ssis`, `dm-pipelines-adaptive-performance`, `dm-connections-recency-sharepoint-picker`, `dm-pipelines-interval-schedule`, `dm-pipelines-activity-business-actions`, `dm-pipelines-activity-fabric-actions`, `dm-pipelines-activity-lakehouse-utility-suite` |
| `docs/features/dataflow-gen2-migration-and-upgrade.md` | 2 | `dm-dataflow-mdf-transforms`, `dm-dataflow-gen1-upgrade-wizard` |
| `docs/features/eventhouse-ingestion-and-security.md` | 5 | `intel-eventhouse-update-policies-accelerated-shortcuts`, `intel-eventhouse-continuous-ingestion-azure-storage`, `intel-eventhouse-azure-monitor-ingestion`, `intel-eventhouse-security-opp-cmk-private-link`, `intel-eventhouse-endpoint-lakehouse-warehouse` |
| `docs/features/eventstream-connectors-and-processing.md` | 17 | `intel-eventstream-source-mqtt`, `intel-eventstream-source-custom-endpoint`, `intel-eventstream-source-oracle-cdc`, `intel-eventstream-source-workspace-identity-eventhubs`, `intel-eventstream-source-http-pagination`, `intel-eventstream-custom-connector`, `intel-eventstream-processing-reference-data`, `intel-eventstream-processing-multi-schema-inference`, `intel-eventstream-processing-large-messages`, `intel-eventstream-destination-spark-notebook`, `intel-eventstream-private-network-connectors`, `intel-eventstream-workspace-private-link-monitoring`, `intel-eventstream-source-azure-data-explorer`, `intel-eventstream-source-anomaly-events`, `intel-eventstream-source-sap-datasphere`, `intel-eventstream-source-azure-iot-operations`, `intel-eventstream-source-sample-and-weather` |
| `docs/features/external-data-sharing.md` | 1 | `ops-external-data-sharing` |
| `docs/features/fabric-apps.md` | 3 | `dm-apps-rayfin-backend`, `dm-apps-functions-connectors-storage`, `dm-apps-anonymous-access` |
| `docs/features/fabric-policies-and-connection-governance.md` | 8 | `ops-protection-policies`, `ops-fabric-policies-core`, `ops-fabric-policy-external-data-sharing`, `ops-fabric-policy-item-creation`, `ops-fabric-policy-workspace-settings`, `ops-connection-authentication-allowlist`, `ops-connection-tenant-allowlist`, `ops-cloud-connection-admin-apis` |
| `docs/features/horizondb.md` | 3 | `dm-horizondb-core`, `dm-horizondb-mirroring-federation-copyjob`, `dm-horizondb-ai-extensions` |
| `docs/features/industry-solutions.md` | 7 | `intel-industry-healthcare-data-solutions`, `intel-industry-dax-copilot-integration`, `intel-industry-nonprofit-sustainability`, `intel-industry-dax-copilot-data-transformation`, `intel-industry-orchestrate-multimodal-ai-insights`, `intel-industry-healthcare-discontinued-cohorts-notes`, `intel-industry-sustainability-data-solutions` |
| `docs/features/lakehouse-schemas-transformations-maintenance.md` | 10 | `analytics-lakehouse-schemas`, `analytics-lakehouse-table-shortcut-structured-transformations`, `analytics-lakehouse-shortcut-transformations-excel`, `analytics-lakehouse-shortcut-transformations-ai`, `analytics-lakehouse-update-policies-accelerated-shortcuts`, `analytics-lakehouse-explorer-query-explorer`, `analytics-lakehouse-maintenance-activity`, `analytics-spark-connection-in-notebook`, `analytics-lakehouse-liquid-clustering`, `analytics-lakehouse-deletion-vectors-adaptive-file-size` |
| `docs/features/mirrored-catalogs-and-extended-capabilities.md` | 9 | `dm-mirror-dremio-catalog`, `dm-mirror-aws-glue`, `dm-mirror-google-lakehouse-catalog`, `dm-mirror-azure-monitor`, `dm-mirror-delta-cdf`, `dm-mirror-views-snowflake`, `dm-mirror-snowflake-security-roles`, `dm-mirror-change-feed-eventstream`, `dm-mirror-snowflake-iceberg-storage-integration` |
| `docs/features/network-isolation-oap-and-keys.md` | 14 | `ops-workspace-private-link`, `ops-workspace-inbound-access-protection`, `ops-cross-tenant-workspace-private-link`, `ops-oap-data-connection-rules`, `ops-oap-list-networking-policies-admin-api`, `ops-oap-realtime-intelligence`, `ops-oap-agents`, `ops-oap-mirrored-catalogs-snowflake`, `ops-oap-data-science`, `ops-managed-private-endpoints-eventstream`, `ops-workspace-cmk-apis`, `ops-security-feature-availability-matrix`, `ops-eventhouse-outbound-access-protection`, `ops-eventhouse-workspace-private-link` |
| `docs/features/notebook-agentic-tooling.md` | 2 | `analytics-spark-notebook-agentic-tooling`, `analytics-spark-data-engineering-agent` |
| `docs/features/onelake-storage-tiers-and-reporting.md` | 3 | `analytics-onelake-storage-tiers-lifecycle`, `analytics-onelake-item-size-reporting`, `analytics-onelake-access-file-explorer-adls-apis` |
| `docs/features/operations-agent.md` | 3 | `intel-operations-agent-investigator-performance`, `intel-operations-agent-pipelines`, `intel-operations-agent-observability-investigation` |
| `docs/features/roadmap-watchlist.md` | 2 | `analytics-pbi-desktop-for-apps`, `ops-extensibility-crud-scheduler` |
| `docs/features/semantic-model-views-and-descriptions.md` | 13 | `analytics-pbi-semantic-views`, `analytics-pbi-semantic-model-auto-description`, `analytics-pbi-visual-calculations-custom-totals`, `analytics-pbi-input-slicer`, `analytics-pbi-modern-visual-defaults-themes`, `analytics-pbi-agentic-authoring-skills`, `analytics-pbi-remote-authoring-mcp-m365-copilot`, `analytics-pbi-copilot-in-reports`, `analytics-pbi-subscriptions-export`, `analytics-pbi-mobile-apps`, `analytics-pbi-pbip-pbir-default-ga`, `analytics-pbi-odbc-to-adbc-transition`, `analytics-pbi-2026-deprecations` |
| `docs/features/spark-compute-and-drivers.md` | 17 | `analytics-spark-release-channels`, `analytics-spark-native-execution-engine`, `analytics-spark-nee-udfs-complex-types`, `analytics-spark-nee-json-acceleration`, `analytics-spark-efficient-scaledown`, `analytics-spark-custom-live-pools`, `analytics-spark-delegated-live-pool-management`, `analytics-spark-resource-profiles`, `analytics-spark-livy-api-high-concurrency`, `analytics-spark-drivers-jdbc-odbc-high-concurrency`, `analytics-spark-driver-adonet`, `analytics-spark-driver-odbc`, `analytics-spark-jobinsight-library`, `analytics-spark-job-monitoring-concurrency`, `analytics-spark-excel-onelake-get-data`, `analytics-spark-notebook-high-concurrency`, `analytics-spark-environment-library-publish-modes` |
| `docs/features/sql-analytics-endpoint-sync.md` | 3 | `analytics-sqlep-delta-column-mapping`, `analytics-sqlep-refresh-activity`, `analytics-sqlep-delta-checkpoint-v2` |
| `docs/features/tenant-settings-reference.md` | 6 | `ops-tenant-settings-framework`, `ops-tenant-settings-fabric-feature-gates`, `ops-tenant-settings-information-protection-sharing`, `ops-tenant-settings-networking-encryption`, `ops-tenant-settings-developer-api-identities`, `ops-tenant-settings-onelake-audit-monitoring` |
| `docs/features/warehouse-performance-features.md` | 7 | `analytics-warehouse-data-clustering`, `analytics-warehouse-result-set-caching`, `analytics-warehouse-distributed-bitmap-filters`, `analytics-warehouse-usage-based-estimations`, `analytics-warehouse-gpu-query-acceleration`, `analytics-warehouse-sql-pool-classifier`, `analytics-warehouse-monitor-query-insights` |
| `docs/features/warehouse-recovery-clone-time-travel.md` | 4 | `analytics-warehouse-sql-endpoint-time-travel`, `analytics-warehouse-clone-table`, `analytics-warehouse-restore-in-place`, `analytics-warehouse-dropped-warehouse-recovery` |
| `docs/features/warehouse-t-sql-enhancements.md` | 4 | `analytics-warehouse-scalar-udfs`, `analytics-warehouse-identity-columns`, `analytics-warehouse-bulk-copy-api`, `analytics-warehouse-tsql-regex-functions` |

## Item 3: data-movement bundle

Owns `docs/tutorials/capability-refresh/data-movement/**` and `scripts/demos/fabric-capability-refresh/data-movement/**` exclusively. Bundle-level files: `docs/tutorials/capability-refresh/data-movement/index.md`, `scripts/demos/fabric-capability-refresh/data-movement/README.md`.

### 01 `copy-job-incremental-cdc`: Copy job: full, watermark and log-based CDC, connectors and operations

16 rows (7 public preview). Files:

- `docs/tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/sample_inputs/README.md`: sample-input recipe

Row ids: `dm-copyjob-full-and-watermark`, `dm-copyjob-cdc-azure-sql-sqlserver`, `dm-copyjob-cdc-oracle`, `dm-copyjob-cdc-snowflake`, `dm-copyjob-cdc-bigquery`, `dm-copyjob-cdc-sap-datasphere`, `dm-copyjob-scd2`, `dm-copyjob-audit-columns`, `dm-copyjob-custom-staging`, `dm-copyjob-destination-cdf`, `dm-copyjob-workspace-monitoring`, `dm-copyjob-auto-partitioning`, `dm-copyjob-eventstream-integration`, `dm-copyjob-lakehouse-upsert`, `dm-copyjob-connectors-multifolder-sharepoint-pg`, `dm-copyjob-operations-schedules-gateway-cicd`

### 02 `mirroring-database-sources`: Mirroring: database sources, extended capabilities and change feed

18 rows (3 public preview). Files:

- `docs/tutorials/capability-refresh/data-movement/02-mirroring-database-sources/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/data-movement/02-mirroring-database-sources/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/sample_inputs/README.md`: sample-input recipe

Row ids: `dm-mirror-azure-sql-db`, `dm-mirror-azure-sql-mi`, `dm-mirror-sql-server-2016-2022`, `dm-mirror-sql-server-2025`, `dm-mirror-cosmos-db`, `dm-mirror-snowflake`, `dm-mirror-postgresql`, `dm-mirror-mysql`, `dm-mirror-oracle`, `dm-mirror-sap-datasphere`, `dm-mirror-bigquery`, `dm-mirror-sharepoint-list`, `dm-mirror-fabric-sql-database`, `dm-mirror-delta-cdf`, `dm-mirror-views-snowflake`, `dm-mirror-snowflake-security-roles`, `dm-mirror-change-feed-eventstream`, `dm-mirror-snowflake-iceberg-storage-integration`

### 03 `mirroring-catalog-and-open`: Mirroring: catalogs, open mirroring and platform sources

6 rows (4 public preview). Files:

- `docs/tutorials/capability-refresh/data-movement/03-mirroring-catalog-and-open/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/data-movement/03-mirroring-catalog-and-open/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/sample_inputs/README.md`: sample-input recipe

Row ids: `dm-mirror-databricks-catalog`, `dm-mirror-open-mirroring`, `dm-mirror-dremio-catalog`, `dm-mirror-aws-glue`, `dm-mirror-google-lakehouse-catalog`, `dm-mirror-azure-monitor`

### 04 `dataflow-gen2-authoring`: Dataflow Gen2 authoring, diagnostics and AI-assisted authoring

14 rows (8 public preview). Files:

- `docs/tutorials/capability-refresh/data-movement/04-dataflow-gen2-authoring/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/data-movement/04-dataflow-gen2-authoring/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/sample_inputs/README.md`: sample-input recipe

Row ids: `dm-pipelines-mcp`, `dm-dataflow-gen2-core`, `dm-dataflow-partitioned-compute`, `dm-dataflow-new-destinations`, `dm-dataflow-optimized-lakehouse-copy`, `dm-dataflow-my-queries`, `dm-dataflow-shared-queries`, `dm-dataflow-diagnostics-download`, `dm-dataflow-monitoring-hub-details`, `dm-dataflow-destination-expressions-schema`, `dm-dataflow-public-api-parameters`, `dm-dataflow-authoring-enhancements`, `dm-dataflow-ai-prompt-transform`, `dm-dataflow-cicd-default-save-as`

### 05 `migration-assessment`: Migration assessment: mapping data flows, ADF/Synapse, Teradata

7 rows (5 public preview). Files:

- `docs/tutorials/capability-refresh/data-movement/05-migration-assessment/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/data-movement/05-migration-assessment/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/sample_inputs/README.md`: sample-input recipe

Row ids: `dm-dataflow-mdf-transforms`, `dm-dataflow-mdf-upgrade`, `dm-dataflow-gen1-upgrade-wizard`, `dm-adf-migration-assessment`, `dm-synapse-ai-migration-skills`, `dm-warehouse-migration-assistant-teradata`, `dm-adf-factory-item-view-in-fabric`

### 06 `pipelines-orchestration-gateways`: Pipelines, Airflow, dbt, gateways and connection governance

23 rows (14 public preview). Files:

- `docs/tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/sample_inputs/README.md`: sample-input recipe

Row ids: `dm-pipelines-core`, `dm-pipelines-approval-activity`, `dm-pipelines-conditional-retries`, `dm-pipelines-retry-backoff`, `dm-pipelines-level-dependencies`, `dm-pipelines-invoke-ssis`, `dm-pipelines-adaptive-performance`, `dm-connections-recency-sharepoint-picker`, `dm-airflow-job`, `dm-airflow-fabric-item-operators`, `dm-dbt-job`, `dm-opdg`, `dm-opdg-update-softdelete`, `dm-vnet-gateway`, `dm-vnet-gateway-autoscale-modern-engine`, `dm-connections-gateways-rest-apis`, `dm-pipelines-interval-schedule`, `dm-pipelines-activity-business-actions`, `dm-pipelines-activity-fabric-actions`, `dm-pipelines-activity-lakehouse-utility-suite`, `dm-pipelines-activity-deactivate`, `dm-pipelines-activity-refresh-mlv`, `dm-dbt-fusion-preview`

### 07 `operational-databases-hub`: SQL database, Cosmos DB, HorizonDB and Database Hub

13 rows (7 public preview). Files:

- `docs/tutorials/capability-refresh/data-movement/07-operational-databases-hub/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/data-movement/07-operational-databases-hub/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/sample_inputs/README.md`: sample-input recipe

Row ids: `dm-migration-assistant-sql-database`, `dm-sqldb-core`, `dm-sqldb-vector-indexes`, `dm-sqldb-change-event-streaming`, `dm-sqldb-data-virtualization`, `dm-sqldb-max-vcores-skills-privatelinks`, `dm-cosmosdb-in-fabric`, `dm-horizondb-core`, `dm-horizondb-mirroring-federation-copyjob`, `dm-database-hub`, `dm-database-hub-agents`, `dm-database-hub-telemetry-adx`, `dm-horizondb-ai-extensions`

### 08 `apps-writeback`: Fabric Apps and translytical write-back

5 rows (4 public preview). Files:

- `docs/tutorials/capability-refresh/data-movement/08-apps-writeback/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/data-movement/08-apps-writeback/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/sample_inputs/README.md`: sample-input recipe

Row ids: `dm-apps-rayfin-backend`, `dm-apps-functions-connectors-storage`, `dm-apps-anonymous-access`, `dm-translytical-task-flows`, `dm-udf-scheduled`

### 09 `event-triggers-schema-checks`: Event triggers and schema-aware eventstream checks

Added 2026-12-19 by PRP `capability-demo-groups` (#249). 3 rows (1 public preview). Files:

- `docs/tutorials/capability-refresh/data-movement/09-event-triggers-schema-checks/README.md`: walkthrough with a part for local simulation, a portal part per row id and a table of what Microsoft Learn does not say (not executed in Fabric)
- `docs/tutorials/capability-refresh/data-movement/09-event-triggers-schema-checks/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/preflight.py`: fails on missing configuration; zero cloud calls
- `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII)
- `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/local_validation.py`: local assertions against the generated inputs and the fixtures
- `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/cloud_smoke.py`: dry-run by default; `--assess` is read-only; no mutating operation exists
- `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/event_rules.py`: rule engines: pipeline trigger, Activator rule, schema-aware eventstream (standard library)
- `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/fixtures/events.jsonl`: CloudEvents-shaped events: matches, near misses and malformed events
- `scripts/demos/fabric-capability-refresh/data-movement/event-triggers-schema-checks/sample_inputs/README.md`: sample-input recipe

Row ids: `dm-pipelines-event-triggers`, `intel-activator-onelake-item-rules`, `intel-eventstream-schema-aware-eventstreams`

## Item 4: analytics bundle

Owns `docs/tutorials/capability-refresh/analytics/**` and `scripts/demos/fabric-capability-refresh/analytics/**` exclusively. Bundle-level files: `docs/tutorials/capability-refresh/analytics/index.md`, `scripts/demos/fabric-capability-refresh/analytics/README.md`.

### 01 `lakehouse-schemas-shortcuts-maintenance`: Lakehouse schemas, shortcut transformations, delegation and maintenance

13 rows (4 public preview). Files:

- `docs/tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/sample_inputs/README.md`: sample-input recipe
- `scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/notebook_source.py`: Fabric notebook source with valid Related Docs and current runtime constraints

Row ids: `analytics-lakehouse-schemas`, `analytics-lakehouse-table-shortcut-structured-transformations`, `analytics-lakehouse-shortcut-transformations-excel`, `analytics-lakehouse-shortcut-transformations-ai`, `analytics-lakehouse-delegated-onelake-shortcuts`, `analytics-lakehouse-load-to-tables`, `analytics-lakehouse-explorer-query-explorer`, `analytics-lakehouse-maintenance-activity`, `analytics-lakehouse-delta-table-optimization-vorder`, `analytics-lakehouse-delta-column-mapping`, `analytics-spark-python-notebooks`, `analytics-spark-connection-in-notebook`, `analytics-lakehouse-liquid-clustering`, `analytics-lakehouse-deletion-vectors-adaptive-file-size`

### 02 `spark-runtime-compute-performance`: Spark Runtime 2.0, custom pools, drivers and performance measurement

21 rows (10 public preview). Files:

- `docs/tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/sample_inputs/README.md`: sample-input recipe
- `scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/notebook_source.py`: Fabric notebook source with valid Related Docs and current runtime constraints

Row ids: `analytics-spark-runtime-2-0`, `analytics-spark-release-channels`, `analytics-spark-native-execution-engine`, `analytics-spark-nee-udfs-complex-types`, `analytics-spark-nee-json-acceleration`, `analytics-spark-efficient-scaledown`, `analytics-spark-custom-live-pools`, `analytics-spark-delegated-live-pool-management`, `analytics-spark-resource-profiles`, `analytics-spark-environments`, `analytics-spark-environment-maven-libraries`, `analytics-spark-livy-api-high-concurrency`, `analytics-spark-drivers-jdbc-odbc-high-concurrency`, `analytics-spark-driver-adonet`, `analytics-spark-driver-odbc`, `analytics-spark-connector-sql-databases`, `analytics-spark-jobinsight-library`, `analytics-spark-job-monitoring-concurrency`, `analytics-spark-job-definitions`, `analytics-spark-notebook-high-concurrency`, `analytics-spark-environment-library-publish-modes`

### 03 `notebook-portability-authoring`: Notebook portability, auto-binding and AI-assisted authoring

8 rows (5 public preview). Files:

- `docs/tutorials/capability-refresh/analytics/03-notebook-portability-authoring/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/analytics/03-notebook-portability-authoring/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/sample_inputs/README.md`: sample-input recipe
- `scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/notebook_source.py`: Fabric notebook source with valid Related Docs and current runtime constraints

Row ids: `analytics-spark-notebook-lakehouse-auto-binding`, `analytics-spark-notebook-resources-in-git`, `analytics-spark-lakehouse-git-deployment-pipelines`, `analytics-spark-notebook-agentic-tooling`, `analytics-spark-data-engineering-agent`, `analytics-spark-lakehouse-git-dar-tracking`, `analytics-pbi-agentic-authoring-skills`, `analytics-pbi-remote-authoring-mcp-m365-copilot`

### 04 `materialized-lake-views`: Materialized lake views: SQL/PySpark authoring and optimal refresh

6 rows (3 public preview). Files:

- `docs/tutorials/capability-refresh/analytics/04-materialized-lake-views/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/analytics/04-materialized-lake-views/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/sample_inputs/README.md`: sample-input recipe
- `scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/notebook_source.py`: Fabric notebook source with valid Related Docs and current runtime constraints

Row ids: `analytics-spark-materialized-lake-views-core`, `analytics-spark-mlv-optimal-refresh-updates-deletes`, `analytics-spark-mlv-refresh-activity-event-driven`, `analytics-spark-mlv-analytics-insights`, `analytics-spark-mlv-data-quality`, `analytics-spark-mlv-pyspark-authoring-notebookutils`

### 05 `onelake-open-formats-interop`: OneLake open formats: Iceberg/Delta virtualization, table APIs, Databricks interop

7 rows (1 public preview). Files:

- `docs/tutorials/capability-refresh/analytics/05-onelake-open-formats-interop/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/analytics/05-onelake-open-formats-interop/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/sample_inputs/README.md`: sample-input recipe
- `scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/notebook_source.py`: Fabric notebook source with valid Related Docs and current runtime constraints

Row ids: `analytics-onelake-iceberg-delta-virtualization`, `analytics-onelake-table-apis-iceberg-rest`, `analytics-onelake-table-read-api`, `analytics-onelake-storage-tiers-lifecycle`, `analytics-onelake-item-size-reporting`, `analytics-onelake-shortcuts-core`, `analytics-onelake-access-file-explorer-adls-apis`

### 06 `warehouse-development-recovery`: Warehouse T-SQL, clone, time travel, snapshots, ingestion and CI/CD

18 rows (10 public preview). Files:

- `docs/tutorials/capability-refresh/analytics/06-warehouse-development-recovery/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/analytics/06-warehouse-development-recovery/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/sample_inputs/README.md`: sample-input recipe

Row ids: `analytics-warehouse-overview-tsql`, `analytics-warehouse-data-retention-config`, `analytics-warehouse-time-travel`, `analytics-warehouse-sql-endpoint-time-travel`, `analytics-warehouse-clone-table`, `analytics-warehouse-snapshots`, `analytics-warehouse-restore-in-place`, `analytics-warehouse-dropped-warehouse-recovery`, `analytics-warehouse-alter-column`, `analytics-warehouse-ai-functions`, `analytics-warehouse-tsql-enhancements-qualify`, `analytics-warehouse-identity-columns`, `analytics-warehouse-copy-into-workspace-identity`, `analytics-warehouse-bulk-copy-api`, `analytics-warehouse-source-control-cicd`, `analytics-warehouse-user-data-function-integration`, `analytics-warehouse-mcp-and-skills`, `analytics-warehouse-tsql-regex-functions`

### 07 `warehouse-performance-sql-endpoint`: Warehouse performance features and SQL analytics endpoint behavior

12 rows (5 public preview). Files:

- `docs/tutorials/capability-refresh/analytics/07-warehouse-performance-sql-endpoint/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/analytics/07-warehouse-performance-sql-endpoint/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/sample_inputs/README.md`: sample-input recipe

Row ids: `analytics-warehouse-data-clustering`, `analytics-warehouse-result-set-caching`, `analytics-warehouse-distributed-bitmap-filters`, `analytics-warehouse-usage-based-estimations`, `analytics-warehouse-gpu-query-acceleration`, `analytics-warehouse-sql-pool-classifier`, `analytics-warehouse-monitor-query-insights`, `analytics-warehouse-query-editor-sharing-activator`, `analytics-sqlep-metadata-sync-v2`, `analytics-sqlep-delta-column-mapping`, `analytics-sqlep-refresh-activity`, `analytics-sqlep-delta-checkpoint-v2`

### 08 `semantic-models-direct-lake-reports`: Direct Lake modes, PBIP/TMDL dev loop, distribution and report authoring

34 rows (13 public preview). Files:

- `docs/tutorials/capability-refresh/analytics/08-semantic-models-direct-lake-reports/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/analytics/08-semantic-models-direct-lake-reports/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/sample_inputs/README.md`: sample-input recipe

Row ids: `analytics-spark-excel-onelake-get-data`, `analytics-pbi-direct-lake-on-onelake`, `analytics-pbi-direct-lake-on-sql-fallback`, `analytics-pbi-direct-lake-m-parameters-pipelines`, `analytics-pbi-direct-lake-pbip-remote-modeling`, `analytics-pbi-tmdl-view`, `analytics-pbi-semantic-views`, `analytics-pbi-semantic-model-auto-description`, `analytics-pbi-composite-models`, `analytics-pbi-dax-user-defined-functions`, `analytics-pbi-org-apps`, `analytics-pbi-org-apps-nov-2026`, `analytics-pbi-visual-style-presets-slicers-accessibility`, `analytics-pbi-report-authoring-preview-items`, `analytics-pbi-paginated-reports`, `analytics-pbi-scorecards-metrics`, `analytics-pbi-onedrive-sharepoint-integration`, `analytics-pbi-azure-maps-sovereign`, `analytics-pbi-power-query-new-experience`, `analytics-pbi-visual-calculations-custom-totals`, `analytics-pbi-input-slicer`, `analytics-pbi-modern-visual-defaults-themes`, `analytics-pbi-connectivity-previews`, `analytics-pbi-direct-lake-calculated-columns-tables`, `analytics-pbi-approx-distinct-string-index-fulltext`, `analytics-pbi-web-modeling-copilot-settings-pane`, `analytics-pbi-copilot-in-reports`, `analytics-pbi-report-ribbon-on-object-web`, `analytics-pbi-subscriptions-export`, `analytics-pbi-teams-sharepoint-outlook`, `analytics-pbi-mobile-apps`, `analytics-pbi-azure-maps-visual-updates`, `analytics-pbi-pbip-pbir-default-ga`, `analytics-pbi-odbc-to-adbc-transition`

### 09 `warehouse-security-openrowset-search`: Warehouse security, OPENROWSET over drifting files and hybrid search

Added 2026-12-19 by PRP `capability-demo-groups` (#250). 3 rows (1 public preview). Files:

- `docs/tutorials/capability-refresh/analytics/09-warehouse-security-openrowset-search/README.md`: walkthrough with a part for local simulation, a portal part per row id and a table of what Microsoft Learn does not say (not executed in Fabric)
- `docs/tutorials/capability-refresh/analytics/09-warehouse-security-openrowset-search/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/preflight.py`: fails on missing configuration; zero cloud calls
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII)
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/local_validation.py`: local assertions against the generated inputs and the fixtures
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/cloud_smoke.py`: dry-run by default; `--assess` is read-only; no mutating operation exists
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/fixtures/search_expected.json`: expected ranks
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/fixtures/security_cases.json`: security cases and expected outputs
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/openrowset_rules.py`: OPENROWSET type inference over drifting files, and the explicit `WITH` schema
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/search_rules.py`: vector, full-text and reciprocal rank fusion ranking
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/security_rules.py`: row-level security, column-level security and dynamic data masking rules
- `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/sample_inputs/README.md`: sample-input recipe

Row ids: `analytics-warehouse-granular-security`, `analytics-warehouse-openrowset-onelake`, `dm-cosmosdb-search-vector-fulltext-hybrid`

### 10 `table-health-mlv-files-hot-cache`: Table health check, file-based materialized lake views and smart hot cache

Added 2026-12-19 by PRP `capability-demo-groups` (#252). 3 rows (2 public preview). Files:

- `docs/tutorials/capability-refresh/analytics/10-table-health-mlv-files-hot-cache/README.md`: walkthrough with a part for local simulation, a portal part per row id and a table of what Microsoft Learn does not say (not executed in Fabric)
- `docs/tutorials/capability-refresh/analytics/10-table-health-mlv-files-hot-cache/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/preflight.py`: fails on missing configuration; zero cloud calls
- `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII)
- `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/local_validation.py`: local assertions against the generated inputs and the fixtures
- `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/cloud_smoke.py`: dry-run by default; `--assess` is read-only; no mutating operation exists
- `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/fixtures/health_rows.json`: sample health rows
- `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/fixtures/hot_cache_cases.json`: seven-day lookback cases
- `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/health_rules.py`: table health decision from `PotentialAnomalyType`
- `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/hot_cache_rules.py`: smart hot cache Hot period: P95 lookback clamped between MinHot and MaxHot
- `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/mlv_file_rules.py`: file-based materialized lake view refresh modes and schema modes
- `scripts/demos/fabric-capability-refresh/analytics/table-health-mlv-files-hot-cache/sample_inputs/README.md`: sample-input recipe

Row ids: `analytics-lakehouse-table-health-check`, `analytics-spark-mlv-file-data-ingestion`, `intel-eventhouse-smart-query-acceleration`

## Item 5: intelligence bundle

Owns `docs/tutorials/capability-refresh/intelligence/**` and `scripts/demos/fabric-capability-refresh/intelligence/**` exclusively. Bundle-level files: `docs/tutorials/capability-refresh/intelligence/index.md`, `scripts/demos/fabric-capability-refresh/intelligence/README.md`.

### 01 `eventstream-sources-processing-destinations`: Eventstream sources, processing, destinations and Real-Time hub events

29 rows (12 public preview). Files:

- `docs/tutorials/capability-refresh/intelligence/01-eventstream-sources-processing-destinations/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/intelligence/01-eventstream-sources-processing-destinations/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/sample_inputs/README.md`: sample-input recipe

Row ids: `intel-eventstream-sources-azure-messaging`, `intel-eventstream-sources-kafka-cloud-streams`, `intel-eventstream-source-mqtt`, `intel-eventstream-source-custom-endpoint`, `intel-eventstream-source-database-cdc`, `intel-eventstream-source-oracle-cdc`, `intel-eventstream-source-fabric-capacity-events`, `intel-eventstream-source-workspace-identity-eventhubs`, `intel-eventstream-source-http-pagination`, `intel-eventstream-custom-connector`, `intel-eventstream-processing-no-code-operators`, `intel-eventstream-processing-sql-operator`, `intel-eventstream-processing-reference-data`, `intel-eventstream-processing-multi-schema-inference`, `intel-eventstream-processing-deltaflow`, `intel-eventstream-processing-large-messages`, `intel-eventstream-destinations-core`, `intel-eventstream-destination-spark-notebook`, `intel-eventstream-activator-rules-in-eventstream`, `intel-eventstream-private-network-connectors`, `intel-eventstream-workspace-private-link-monitoring`, `intel-rth-hub-streams-and-fabric-events`, `intel-eventstream-source-azure-data-explorer`, `intel-eventstream-source-cribl`, `intel-eventstream-source-solace`, `intel-eventstream-source-sap-datasphere`, `intel-eventstream-source-azure-iot-operations`, `intel-eventstream-source-sample-and-weather`, `intel-eventstream-source-capacity-operation-events`

### 02 `business-events`: Business Events: publish and consume independently

6 rows (1 public preview). Files:

- `docs/tutorials/capability-refresh/intelligence/02-business-events/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/intelligence/02-business-events/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/intelligence/business-events/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/intelligence/business-events/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/intelligence/business-events/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/intelligence/business-events/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/intelligence/business-events/sample_inputs/README.md`: sample-input recipe

Row ids: `intel-eventstream-schema-registry`, `intel-business-events-publish-eventstream`, `intel-business-events-consume-eventstream`, `intel-business-events-core-and-eventhouse-retention`, `intel-business-events-publish-notebook-udf`, `intel-business-events-publish-activator`

### 03 `eventhouse-operations-security`: Eventhouse operations, vector search and security

9 rows (3 public preview) since 2026-12-15; one retired row left the group. Files:

- `docs/tutorials/capability-refresh/intelligence/03-eventhouse-operations-security/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/intelligence/03-eventhouse-operations-security/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/sample_inputs/README.md`: sample-input recipe

Row ids: `analytics-lakehouse-update-policies-accelerated-shortcuts`, `intel-eventhouse-kql-database-core`, `intel-eventhouse-update-policies-accelerated-shortcuts`, `intel-eventhouse-continuous-ingestion-azure-storage`, `intel-eventhouse-entity-diagram`, `intel-eventhouse-security-opp-cmk-private-link`, `intel-eventhouse-endpoint-lakehouse-warehouse`, `intel-eventhouse-vector-search`, `intel-eventhouse-openai-plugins`

### 04 `activator-dashboards-maps`: Activator, Real-Time dashboards, Maps and anomaly detection

15 rows (7 public preview). Files:

- `docs/tutorials/capability-refresh/intelligence/04-activator-dashboards-maps/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/intelligence/04-activator-dashboards-maps/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/sample_inputs/README.md`: sample-input recipe

Row ids: `intel-activator-core-rules-objects`, `intel-activator-stateful-conditions`, `intel-activator-fabric-item-actions`, `intel-activator-query-visibility-and-sources`, `intel-activator-warehouse-sql-query-rules`, `intel-activator-rule-management-catalog-parameters`, `intel-realtime-dashboard-core`, `intel-realtime-dashboard-visuals-kpi-timeseries`, `intel-realtime-dashboard-ontology-source`, `intel-maps-core-eventhouse-lakehouse-layers`, `intel-maps-external-feature-services-oap`, `intel-anomaly-detection-rti`, `intel-anomaly-detection-set-alerts`, `intel-rti-copilot-kql-dashboards`, `intel-eventstream-source-anomaly-events`

### 05 `data-agents-operations-agent`: Data agents and operations agents

11 rows (6 public preview) since 2026-12-15; one deprecated row left the group. Files:

- `docs/tutorials/capability-refresh/intelligence/05-data-agents-operations-agent/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/intelligence/05-data-agents-operations-agent/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/sample_inputs/README.md`: sample-input recipe

Row ids: `intel-operations-agent-core`, `intel-operations-agent-investigator-performance`, `intel-operations-agent-pipelines`, `intel-data-agent-core`, `intel-data-agent-sdk-evaluation`, `intel-data-agent-service-principal`, `intel-data-agent-copilot-studio-m365`, `intel-data-agent-mcp-and-visuals`, `intel-data-agent-topics-nl2sql-rows`, `intel-data-agent-alm-git-deployment`, `intel-operations-agent-observability-investigation`

### 06 `iq-ontology-graph-plan-twin`: Fabric IQ: ontology, graph, planning and digital twin builder

12 rows (10 public preview). Files:

- `docs/tutorials/capability-refresh/intelligence/06-iq-ontology-graph-plan-twin/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/intelligence/06-iq-ontology-graph-plan-twin/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/sample_inputs/README.md`: sample-input recipe

Row ids: `intel-iq-workload-overview`, `intel-iq-ontology`, `intel-iq-ontology-integrations`, `intel-iq-graph-item`, `intel-iq-graph-nl2gql-data-agent`, `intel-iq-plan`, `intel-iq-plan-native-engine`, `intel-digital-twin-builder-core`, `intel-iq-ontology-agent`, `intel-iq-ontology-import-export-versions`, `intel-iq-ontology-graph-materialization`, `intel-iq-plan-components`

### 07 `data-science-ai-functions`: Data science lifecycle, AI functions and semantic link

11 rows (4 public preview). Files:

- `docs/tutorials/capability-refresh/intelligence/07-data-science-ai-functions/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/intelligence/07-data-science-ai-functions/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/sample_inputs/README.md`: sample-input recipe
- `scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/notebook_source.py`: Fabric notebook source with valid Related Docs and current runtime constraints

Row ids: `intel-ds-mlflow-experiments`, `intel-ds-ml-model-registry-batch-scoring`, `intel-ds-automl-low-code`, `intel-ds-ml-model-endpoints`, `intel-ds-ml-endpoint-dataflow-gen2`, `intel-ds-ai-functions-notebooks`, `intel-ds-ai-functions-multimodal`, `intel-ds-semantic-link`, `intel-ds-synapseml`, `intel-ds-rag-vector-patterns`, `intel-ds-data-wrangler`, `intel-ds-foundry-tools-prebuilt-ai`

### 08 `copilot-mcp-industry`: Copilot, MCP servers and industry solutions

17 rows (9 public preview). Files:

- `docs/tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/sample_inputs/README.md`: sample-input recipe

Row ids: `intel-rti-mcp-eventhouse-activator-remote`, `intel-iq-m365-copilot-chat`, `intel-iq-copilot-cowork-plugin`, `intel-iq-agent-builder-copilot-studio`, `intel-iq-microsoft-copilot-in-powerbi-fabric`, `intel-iq-mcp-server`, `intel-mcp-fabric-core-remote`, `intel-mcp-other-servers-preview`, `intel-copilot-in-fabric-admin-and-regions`, `intel-dspm-for-ai-copilots-data-agents`, `intel-industry-healthcare-data-solutions`, `intel-industry-dax-copilot-integration`, `intel-iq-foundry-fabric-iq-connect`, `intel-mcp-ontology-server`, `intel-mcp-operations-agent-server`, `intel-industry-dax-copilot-data-transformation`, `intel-industry-orchestrate-multimodal-ai-insights`

## Item 6: operations bundle

Owns `docs/tutorials/capability-refresh/operations/**` and `scripts/demos/fabric-capability-refresh/operations/**` exclusively. Bundle-level files: `docs/tutorials/capability-refresh/operations/index.md`, `scripts/demos/fabric-capability-refresh/operations/README.md`.

### 01 `capacity-surge-cost`: Capacity, surge protection, autoscale billing and cost

17 rows (4 public preview). Files:

- `docs/tutorials/capability-refresh/operations/01-capacity-surge-cost/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/operations/01-capacity-surge-cost/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/sample_inputs/README.md`: sample-input recipe

Row ids: `ops-surge-workspace-level`, `ops-surge-workspace-states-block-unblock`, `ops-surge-protection-capacity-level`, `ops-surge-notifications`, `ops-surge-metrics-app-workspace-blocked-details`, `ops-capacity-metrics-app`, `ops-chargeback-app`, `ops-sku-estimator`, `ops-autoscale-billing-spark`, `ops-on-demand-billing-f0`, `ops-capacity-management-govern`, `ops-capacity-metrics-preview-report`, `ops-capacity-metrics-on-demand-compute-pages`, `ops-capacity-alert-templates`, `ops-capacity-skus-and-licenses`, `ops-fabric-region-availability`, `ops-fabric-trial`

### 02 `governance-catalog-policies`: Governance, catalog, policies, labels and connections

28 rows (9 public preview). Files:

- `docs/tutorials/capability-refresh/operations/02-governance-catalog-policies/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/operations/02-governance-catalog-policies/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/sample_inputs/README.md`: sample-input recipe

Row ids: `ops-onelake-catalog-govern`, `ops-onelake-catalog-explore`, `ops-catalog-search-rest-api`, `ops-domains-subdomains`, `ops-tags`, `ops-endorsement`, `ops-metadata-scanning`, `ops-domain-default-sensitivity-label`, `ops-sensitivity-labels-default-mandatory`, `ops-dlp-restrict-access`, `ops-protection-policies`, `ops-fabric-policies-core`, `ops-fabric-policy-external-data-sharing`, `ops-fabric-policy-item-creation`, `ops-fabric-policy-workspace-settings`, `ops-connection-authentication-allowlist`, `ops-connection-tenant-allowlist`, `ops-cloud-connection-admin-apis`, `ops-onelake-catalog-explore-govern-secure-overview`, `ops-lineage-view`, `ops-impact-analysis`, `ops-govern-admin-experiences`, `ops-tenant-settings-framework`, `ops-tenant-settings-fabric-feature-gates`, `ops-tenant-settings-information-protection-sharing`, `ops-tenant-settings-networking-encryption`, `ops-tenant-settings-developer-api-identities`, `ops-tenant-settings-onelake-audit-monitoring`

### 03 `onelake-data-security`: OneLake data security and access control

7 rows (1 public preview). Files:

- `docs/tutorials/capability-refresh/operations/03-onelake-data-security/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/operations/03-onelake-data-security/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/operations/onelake-data-security/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/operations/onelake-data-security/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/operations/onelake-data-security/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/operations/onelake-data-security/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/operations/onelake-data-security/sample_inputs/README.md`: sample-input recipe

Row ids: `ops-onelake-security-data-access-roles`, `ops-onelake-security-rls-cls`, `ops-onelake-security-sql-endpoint-modes`, `ops-onelake-security-authorized-third-party-engines`, `ops-workspace-roles`, `ops-item-permissions-and-sharing`, `ops-onelake-catalog-secure-tab`

### 04 `network-isolation-and-keys`: Private links, outbound access protection, managed endpoints and keys

21 rows (5 public preview). Files:

- `docs/tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/operations/04-network-isolation-and-keys/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/sample_inputs/README.md`: sample-input recipe

Row ids: `ops-tenant-private-link`, `ops-workspace-private-link`, `ops-workspace-inbound-access-protection`, `ops-cross-tenant-workspace-private-link`, `ops-workspace-ip-firewall`, `ops-outbound-access-protection-core`, `ops-oap-data-connection-rules`, `ops-oap-list-networking-policies-admin-api`, `ops-oap-realtime-intelligence`, `ops-oap-agents`, `ops-oap-mirrored-catalogs-snowflake`, `ops-oap-data-science`, `ops-managed-private-endpoints`, `ops-managed-private-endpoints-eventstream`, `ops-trusted-workspace-access`, `ops-workspace-identity`, `ops-workspace-customer-managed-keys`, `ops-workspace-cmk-apis`, `ops-conditional-access`, `ops-security-feature-availability-matrix`, `ops-eventhouse-outbound-access-protection`, `ops-eventhouse-workspace-private-link`

### 05 `monitoring-and-audit`: Workspace monitoring, audit logs and diagnostics

11 rows (7 public preview). Files:

- `docs/tutorials/capability-refresh/operations/05-monitoring-and-audit/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/operations/05-monitoring-and-audit/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/sample_inputs/README.md`: sample-input recipe

Row ids: `ops-admin-monitoring-workspace`, `ops-onelake-diagnostics`, `ops-workspace-monitoring`, `ops-item-job-event-logs`, `ops-eventhouse-monitoring-tables`, `ops-observability-insights-operations-agent`, `ops-sql-audit-logs-warehouse`, `ops-sql-database-auditing`, `ops-fabric-audit-log`, `ops-monitoring-hub`, `ops-monitor-hub-failure-notifications`

### 06 `devops-lifecycle`: Git, deployment pipelines, plans, variable libraries, fabric-cicd and APIs

14 rows (7 public preview). Files:

- `docs/tutorials/capability-refresh/operations/06-devops-lifecycle/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/operations/06-devops-lifecycle/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/sample_inputs/README.md`: sample-input recipe

Row ids: `ops-git-integration-core`, `ops-git-supported-items-preview`, `ops-branch-workspaces`, `ops-branch-workspace-admin-profile`, `ops-create-workspace-relation-api`, `ops-file-level-git-commit`, `ops-deployment-pipelines`, `ops-deployment-plans`, `ops-deployment-pipelines-warehouse-scripts`, `ops-variable-libraries`, `ops-fabric-cicd`, `ops-fabric-cli`, `ops-fabric-rest-apis`, `ops-udf-deployment-plan-action`

### 07 `extensibility-and-udf`: Extensibility toolkit and user data functions

3 rows (1 public preview). Files:

- `docs/tutorials/capability-refresh/operations/07-extensibility-and-udf/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/operations/07-extensibility-and-udf/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/sample_inputs/README.md`: sample-input recipe

Row ids: `ops-workload-hub`, `ops-user-data-functions-core`, `ops-workload-hub-workspace-assignment`

### 08 `resilience-and-government-clouds`: Resilience and government-cloud boundaries

3 rows (0 public preview). Files:

- `docs/tutorials/capability-refresh/operations/08-resilience-and-government-clouds/README.md`: walkthrough: prerequisites, region/SKU/license/tenant settings, permissions, ordered steps, expected observations, cleanup of created resource ids only
- `docs/tutorials/capability-refresh/operations/08-resilience-and-government-clouds/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/preflight.py`: fails on missing authorization/config; zero cloud calls on import
- `scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/local_validation.py`: local assertions against the generated inputs
- `scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/cloud_smoke.py`: dry-run by default; executes only with explicit approved scope arguments
- `scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/sample_inputs/README.md`: sample-input recipe

Row ids: `ops-onelake-dr-geo-replication`, `ops-fabric-gcc-high-restrictions`, `ops-fabric-gcc-commercial`

### 09 `safe-public-sharing`: Safe public sharing (Publish to web and model exposure)

Added 2026-12-14 by PRP `fabric-governance-safe-sharing` (Item 1). 2 rows (0 public preview). Files:

- `docs/tutorials/capability-refresh/operations/09-safe-public-sharing/README.md`: walkthrough: prerequisites, permissions, ordered steps, expected observations, controls classified as blocks, alerts or describes (not executed in Fabric)
- `docs/tutorials/capability-refresh/operations/09-safe-public-sharing/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/preflight.py`: fails on missing configuration; zero cloud calls
- `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII; hashed identifiers use `FABRIC_POC_HASH_SALT`)
- `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/local_validation.py`: local assertions against the generated inputs and the fixtures
- `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/cloud_smoke.py`: dry-run by default; `--assess` is read-only; no mutating operation exists
- `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_scanner.py`: TMDL exposure scanner (standard library, no network)
- `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/exposure_sweep.py`: estate sweep joining embed codes to metadata-scan schemas; offline by default, read-only live mode behind `--assess --admin`
- `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/fixtures/`: `over_wide/` and `governed/` TMDL models and `sweep/` JSON
- `scripts/demos/fabric-capability-refresh/operations/safe-public-sharing/sample_inputs/README.md`: sample-input recipe
- `tests/test_demo_deploy_exposure_scanner.py`: scanner, sweep and repo-wide model scan tests

Row ids: `ops-publish-to-web-embed-code-governance`, `ops-pre-publish-model-review`

### 10 `recovery-windows`: Recovery windows: backups, reseed, workspace and item retention

Added 2026-12-19 by PRP `capability-demo-groups` (#251). 4 rows (0 public preview). Files:

- `docs/tutorials/capability-refresh/operations/10-recovery-windows/README.md`: walkthrough with a part for local simulation, a portal part per row id and a table of what Microsoft Learn does not say (not executed in Fabric)
- `docs/tutorials/capability-refresh/operations/10-recovery-windows/TEST_PLAN.md`: separates local deterministic validation, portal manual validation and cloud smoke evidence (not executed in Fabric)
- `scripts/demos/fabric-capability-refresh/operations/recovery-windows/preflight.py`: fails on missing configuration; zero cloud calls
- `scripts/demos/fabric-capability-refresh/operations/recovery-windows/generate_sample_inputs.py`: deterministic synthetic inputs (seeded; no PII)
- `scripts/demos/fabric-capability-refresh/operations/recovery-windows/local_validation.py`: local assertions against the generated inputs and the fixtures
- `scripts/demos/fabric-capability-refresh/operations/recovery-windows/cloud_smoke.py`: dry-run by default; `--assess` is read-only; no mutating operation exists
- `scripts/demos/fabric-capability-refresh/operations/recovery-windows/fixtures/incident_timeline.json`: incident time, now, settings and events for every asset
- `scripts/demos/fabric-capability-refresh/operations/recovery-windows/recovery_windows.py`: four recovery calculators driven by one timeline
- `scripts/demos/fabric-capability-refresh/operations/recovery-windows/sample_inputs/README.md`: sample-input recipe

Row ids: `dm-sqldb-backup-restore`, `dm-mirror-automatic-reseed`, `ops-workspace-retention-recovery`, `ops-item-recovery-recycle-bin`

## Item 7: existing tutorials, notebooks and tutorial-local scripts

Edit these existing artifacts; never copy them into the new bundles. Tutorials 24 and 25 are modified in the unmerged use-case-depth baseline (*coordinate with use-case-depth*). `docs/tutorials/41-synapse-to-fabric/03_pipeline_migration.md` is untracked local maintenance per `CLAUDE.md`.

| Path | Basis | Row ids | Edit needed | Flag |
|---|---|---|---|---|
| `docs/tutorials/04-real-time-analytics/README.md` | lane candidate (read body; update or retain) | none cited | intel lane note: Eventstream/KQL currency |  |
| `docs/tutorials/05-direct-lake-powerbi/README.md` | matrix rows | `analytics-pbi-direct-lake-on-sql-fallback` | analytics lane note: Direct Lake on OneLake vs SQL (not audited for modes) |  |
| `docs/tutorials/06-data-pipelines/README.md` | matrix rows | `dm-pipelines-core` | dm lane note: pipelines retry/dependency/MCP coverage |  |
| `docs/tutorials/07-governance-purview/README.md` | lane candidate (read body; update or retain) | none cited | ops lane note: catalog/policies |  |
| `docs/tutorials/08-database-mirroring/README.md` | matrix rows | `dm-mirror-azure-sql-db`, `dm-mirror-sql-server-2016-2022` | dm lane note: mirroring source list and status labels |  |
| `docs/tutorials/09-advanced-ai-ml/README.md` | lane candidate (read body; update or retain) | none cited | intel lane note: ML lifecycle |  |
| `docs/tutorials/10-teradata-migration/README.md` | matrix rows | `dm-warehouse-migration-assistant-teradata` | analytics lane note: Migration Assistant for Teradata, :75 and :815 |  |
| `docs/tutorials/12-cicd-devops/README.md` | matrix rows | `ops-terraform-provider` | ops lane note: Git, deployment plans, variable libraries |  |
| `docs/tutorials/14-security-networking/README.md` | lane candidate (read body; update or retain) | none cited | ops lane note: private links, OAP |  |
| `docs/tutorials/15-cost-optimization/README.md` | lane candidate (read body; update or retain) | none cited | ops lane note: surge, autoscale billing |  |
| `docs/tutorials/16-performance-tuning/README.md` | matrix rows | `analytics-lakehouse-delta-table-optimization-vorder` | analytics lane note: not audited |  |
| `docs/tutorials/17-monitoring-alerting/README.md` | lane candidate (read body; update or retain) | none cited | ops lane note: workspace monitoring |  |
| `docs/tutorials/19-copilot-ai/README.md` | matrix rows | `intel-ds-ai-functions-notebooks` | intel lane note: AI Functions Runtime 2.0 workaround |  |
| `docs/tutorials/22-networking-connectivity/README.md` | lane candidate (read body; update or retain) | none cited | ops lane note: private links |  |
| `docs/tutorials/23-shir-data-gateways/README.md` | matrix rows | `dm-opdg` | dm lane note: gateway and connection allowlist notes |  |
| `docs/tutorials/24-snowflake-to-fabric/README.md` | lane candidate (read body; update or retain) | none cited | dm lane note: Snowflake mirroring views/security roles | coordinate with use-case-depth |
| `docs/tutorials/25-ibm-db2-source/README.md` | lane candidate (read body; update or retain) | none cited | dm lane note: source-engine mirroring/CDC wording | coordinate with use-case-depth |
| `docs/tutorials/26-multi-source-streaming/README.md` | lane candidate (read body; update or retain) | none cited | intel lane note: CDC/Kafka/IoT connectors |  |
| `docs/tutorials/37-graph-analytics/README.md` | matrix rows | `intel-iq-graph-item` | intel lane note: no GQL; verify against the graph item |  |
| `docs/tutorials/39-mlops-end-to-end/README.md` | lane candidate (read body; update or retain) | none cited | intel lane note: MLflow/model registry currency |  |
| `docs/tutorials/40-rag-production/README.md` | matrix rows | `intel-ds-rag-vector-patterns` | intel lane note: vector index/RAG currency |  |
| `docs/tutorials/41-synapse-to-fabric/03_pipeline_migration.md` | matrix rows | `dm-adf-migration-assessment`, `dm-synapse-ai-migration-skills` | dm lane note: pipeline migration guide (untracked per CLAUDE.md) | untracked locally |
| `docs/tutorials/41-synapse-to-fabric/README.md` | matrix rows | `dm-dataflow-mdf-transforms`, `dm-dataflow-mdf-upgrade`, `dm-synapse-ai-migration-skills` | dm/analytics lane note: MDF built-in upgrade (GA Nov 2026) and AI migration skills |  |
| `docs/tutorials/43-redshift-to-fabric/README.md` | matrix rows | `dm-mirror-aws-glue` | dm lane note: Copy job/mirroring alternatives |  |
| `docs/tutorials/50-manufacturing-iot/README.md` | lane candidate (read body; update or retain) | none cited | intel lane note: digital twin builder |  |
| `docs/tutorials/57-databricks-better-together/README.md` | matrix rows | `dm-mirror-databricks-catalog`, `analytics-onelake-databricks-catalog-federation` | analytics lane note: OneLake catalog federation (read-only deployment reference; never re-run by default) |  |
| `notebooks/bronze/17_bronze_shortcut_transformations.py` | matrix rows | `analytics-lakehouse-table-shortcut-structured-transformations` | analytics lane note: header :5-8; add Excel/AI mention |  |
| `notebooks/gold/17_gold_ai_functions_compliance.py` | matrix rows | `intel-ds-ai-functions-notebooks` | intel lane note: AI functions |  |
| `notebooks/gold/18_gold_digital_twin_demo.py` | matrix rows | `intel-digital-twin-builder-core` | intel lane note: digital twin builder |  |
| `notebooks/ml/01_ml_player_churn_prediction.py` | matrix rows | `intel-ds-mlflow-experiments` | intel lane note: MLflow usage |  |
| `notebooks/ml/03_ml_automl_weather_forecasting.py` | matrix rows | `intel-ds-automl-low-code` | intel lane note: AutoML |  |
| `notebooks/ml/04_mlops_model_registry.py` | matrix rows | `intel-ds-ml-model-registry-batch-scoring` | intel lane note: registry/batch scoring |  |
| `notebooks/real-time/01_realtime_slot_streaming.py` | lane candidate (read body; update or retain) | none cited | intel lane note |  |
| `notebooks/real-time/02_kql_casino_floor.kql` | lane candidate (read body; update or retain) | none cited | intel lane note |  |
| `notebooks/streaming/01_sql_server_cdc.py` | lane candidate (read body; update or retain) | none cited | intel lane note: CDC currency |  |
| `notebooks/streaming/02_azure_sql_change_feed.py` | lane candidate (read body; update or retain) | none cited | intel lane note: change feed |  |
| `notebooks/streaming/03_cosmos_db_change_feed.py` | lane candidate (read body; update or retain) | none cited | intel lane note: change feed |  |

Tutorial-local scripts (edit only when a row requires it, after inspecting current content):

- `docs/tutorials/41-synapse-to-fabric/01_assessment.py`: edit only if the AI migration skills row requires an assessment-script change
- `docs/tutorials/41-synapse-to-fabric/02_schema_conversion.py`: edit only if the MDF/migration rows require it
- `docs/tutorials/10-teradata-migration/scripts/teradata_migration_utils.py`: edit only if Migration Assistant guidance requires it
- `docs/tutorials/12-cicd-devops/scripts/deploy-fabric.ps1`: edit only if deployment-plan/Git rows require it
- `docs/tutorials/12-cicd-devops/scripts/validate-deployment.ps1`: edit only if deployment-plan rows require it

## Item 8: use cases, best practices, runbooks, POC agenda

Excludes index pages (Item 10). Use-case rows come from each row's `use_case` field; all existing top-level use cases must keep at least 5,000 words.

### Use cases

| Use case | Rows | Row ids (first 12) | Flag |
|---|---|---|---|
| `docs/use-cases/agricultural-analytics.md` | 8 | `analytics-lakehouse-table-shortcut-structured-transformations`, `analytics-lakehouse-load-to-tables`, `analytics-onelake-storage-tiers-lifecycle`, `analytics-onelake-item-size-reporting`, `analytics-lakehouse-liquid-clustering`, `analytics-lakehouse-deletion-vectors-adaptive-file-size`, `analytics-onelake-shortcuts-core`, `analytics-onelake-access-file-explorer-adls-apis` | coordinate with use-case-depth: deepened by unmerged docs/use-case-depth commits |
| `docs/use-cases/commercial-healthcare-operations.md` | 76 | `dm-pipelines-core`, `dm-pipelines-approval-activity`, `dm-pipelines-conditional-retries`, `dm-pipelines-retry-backoff`, `dm-pipelines-level-dependencies`, `dm-pipelines-invoke-ssis`, `dm-pipelines-adaptive-performance`, `dm-airflow-job`, `dm-airflow-fabric-item-operators`, `dm-dbt-job`, `dm-pipelines-interval-schedule`, `dm-pipelines-activity-business-actions` ... | coordinate with use-case-depth: deepened by unmerged docs/use-case-depth commits |
| `docs/use-cases/energy-grid-analytics.md` | 32 | `dm-connections-recency-sharepoint-picker`, `dm-opdg`, `dm-opdg-update-softdelete`, `dm-vnet-gateway`, `dm-vnet-gateway-autoscale-modern-engine`, `dm-connections-gateways-rest-apis`, `analytics-lakehouse-delegated-onelake-shortcuts`, `analytics-spark-release-channels`, `analytics-spark-native-execution-engine`, `analytics-spark-nee-udfs-complex-types`, `analytics-spark-efficient-scaledown`, `analytics-spark-jobinsight-library` ... | coordinate with use-case-depth: deepened by unmerged docs/use-case-depth commits |
| `docs/use-cases/federal-justice-analytics.md` | 7 | `ops-onelake-security-data-access-roles`, `ops-onelake-security-rls-cls`, `ops-onelake-security-sql-endpoint-modes`, `ops-onelake-security-authorized-third-party-engines`, `ops-onelake-dr-geo-replication`, `ops-fabric-gcc-high-restrictions`, `ops-fabric-gcc-commercial` | coordinate with use-case-depth: deepened by unmerged docs/use-case-depth commits |
| `docs/use-cases/financial-fraud-detection.md` | 65 | `dm-mirror-azure-sql-db`, `dm-mirror-azure-sql-mi`, `dm-mirror-sql-server-2016-2022`, `dm-mirror-sql-server-2025`, `dm-mirror-cosmos-db`, `dm-mirror-snowflake`, `dm-mirror-postgresql`, `dm-mirror-mysql`, `dm-mirror-oracle`, `dm-mirror-sap-datasphere`, `dm-mirror-bigquery`, `dm-mirror-sharepoint-list` ... | coordinate with use-case-depth: deepened by unmerged docs/use-case-depth commits |
| `docs/use-cases/insurance-claims-analytics.md` | 13 | `dm-dataflow-mdf-transforms`, `dm-dataflow-mdf-upgrade`, `dm-dataflow-gen1-upgrade-wizard`, `dm-adf-migration-assessment`, `dm-synapse-ai-migration-skills`, `dm-warehouse-migration-assistant-teradata`, `dm-adf-factory-item-view-in-fabric`, `analytics-lakehouse-delta-column-mapping`, `analytics-warehouse-alter-column`, `analytics-warehouse-ai-functions`, `analytics-warehouse-identity-columns`, `analytics-warehouse-user-data-function-integration` ... | coordinate with use-case-depth: deepened by unmerged docs/use-case-depth commits |
| `docs/use-cases/manufacturing-predictive-maintenance.md` | 91 | `dm-migration-assistant-sql-database`, `dm-sqldb-core`, `dm-sqldb-vector-indexes`, `dm-sqldb-change-event-streaming`, `dm-sqldb-data-virtualization`, `dm-sqldb-max-vcores-skills-privatelinks`, `dm-cosmosdb-in-fabric`, `dm-horizondb-core`, `dm-horizondb-mirroring-federation-copyjob`, `dm-database-hub`, `dm-database-hub-agents`, `dm-database-hub-telemetry-adx` ... | coordinate with use-case-depth: deepened by unmerged docs/use-case-depth commits |
| `docs/use-cases/media-audience-analytics.md` | 20 | `analytics-spark-excel-onelake-get-data`, `analytics-pbi-org-apps`, `analytics-pbi-org-apps-nov-2026`, `analytics-pbi-visual-style-presets-slicers-accessibility`, `analytics-pbi-report-authoring-preview-items`, `analytics-pbi-onedrive-sharepoint-integration`, `analytics-pbi-power-query-new-experience`, `analytics-pbi-visual-calculations-custom-totals`, `analytics-pbi-input-slicer`, `analytics-pbi-modern-visual-defaults-themes`, `analytics-pbi-connectivity-previews`, `analytics-pbi-agentic-authoring-skills` ... | coordinate with use-case-depth: modified in the unmerged docs/use-case-depth working tree |
| `docs/use-cases/retail-demand-forecasting.md` | 54 | `dm-copyjob-full-and-watermark`, `dm-copyjob-cdc-azure-sql-sqlserver`, `dm-copyjob-cdc-oracle`, `dm-copyjob-cdc-snowflake`, `dm-copyjob-cdc-bigquery`, `dm-copyjob-cdc-sap-datasphere`, `dm-copyjob-scd2`, `dm-copyjob-audit-columns`, `dm-copyjob-custom-staging`, `dm-copyjob-destination-cdf`, `dm-copyjob-workspace-monitoring`, `dm-copyjob-auto-partitioning` ... | coordinate with use-case-depth: deepened by unmerged docs/use-case-depth commits |
| `docs/use-cases/small-business-lending-analytics.md` | 16 | `dm-dataflow-gen2-core`, `dm-dataflow-partitioned-compute`, `dm-dataflow-new-destinations`, `dm-dataflow-optimized-lakehouse-copy`, `dm-dataflow-my-queries`, `dm-dataflow-shared-queries`, `dm-dataflow-diagnostics-download`, `dm-dataflow-monitoring-hub-details`, `dm-dataflow-destination-expressions-schema`, `dm-dataflow-public-api-parameters`, `dm-dataflow-authoring-enhancements`, `dm-dataflow-ai-prompt-transform` ... | coordinate with use-case-depth: deepened by unmerged docs/use-case-depth commits |
| `docs/use-cases/telecom-churn-network.md` | 21 | `analytics-spark-livy-api-high-concurrency`, `analytics-spark-drivers-jdbc-odbc-high-concurrency`, `analytics-spark-driver-adonet`, `analytics-spark-driver-odbc`, `ops-surge-workspace-level`, `ops-surge-workspace-states-block-unblock`, `ops-surge-protection-capacity-level`, `ops-surge-notifications`, `ops-surge-metrics-app-workspace-blocked-details`, `ops-capacity-metrics-app`, `ops-chargeback-app`, `ops-sku-estimator` ... | coordinate with use-case-depth: deepened by unmerged docs/use-case-depth commits |
| `docs/use-cases/transportation-safety-analytics.md` | 5 | `dm-apps-rayfin-backend`, `dm-apps-functions-connectors-storage`, `dm-apps-anonymous-access`, `dm-translytical-task-flows`, `dm-udf-scheduled` | coordinate with use-case-depth: modified in the unmerged docs/use-case-depth working tree |
| `docs/use-cases/tribal-health-analytics.md` | 25 | `ops-tenant-private-link`, `ops-workspace-private-link`, `ops-workspace-inbound-access-protection`, `ops-cross-tenant-workspace-private-link`, `ops-workspace-ip-firewall`, `ops-outbound-access-protection-core`, `ops-oap-data-connection-rules`, `ops-oap-list-networking-policies-admin-api`, `ops-oap-realtime-intelligence`, `ops-oap-agents`, `ops-oap-mirrored-catalogs-snowflake`, `ops-oap-data-science` ... | coordinate with use-case-depth: deepened by unmerged docs/use-case-depth commits |
| `docs/use-cases/weather-climate-analytics.md` | 1 | `analytics-spark-nee-json-acceleration` | coordinate with use-case-depth: modified in the unmerged docs/use-case-depth working tree |

Rows whose lane asked for a new use-case section (Item 8 adds a workflow subpage only if no existing page can serve it):

- `dm-pipelines-mcp`: new: tooling item, no business use case
- `dm-horizondb-ai-extensions`: new: operational PostgreSQL + AI retrieval scenario
- `analytics-pbi-dax-user-defined-functions`: new: no tutorial planned
- `analytics-pbi-paginated-reports`: new: no demo
- `analytics-pbi-scorecards-metrics`: new: no demo
- `analytics-pbi-azure-maps-sovereign`: new: note only

### Best practices, runbooks, POC agenda

| Path | Row ids (first 10) | Basis | Flag |
|---|---|---|---|
| `docs/best-practices/03-pipelines-data-movement.md` | `dm-pipelines-core`, `dm-pipelines-approval-activity`, `dm-pipelines-conditional-retries`, `dm-pipelines-retry-backoff`, `dm-pipelines-level-dependencies`, `dm-pipelines-invoke-ssis`, `dm-pipelines-adaptive-performance`, `dm-pipelines-mcp`, `dm-pipelines-interval-schedule`, `dm-pipelines-activity-business-actions` ... | dm lane note |  |
| `docs/best-practices/05-spark-notebooks.md` | `analytics-spark-notebook-high-concurrency` | cited by matrix rows |  |
| `docs/best-practices/06-dataflows.md` | `dm-dataflow-partitioned-compute`, `dm-dataflow-gen2-core`, `dm-dataflow-mdf-transforms`, `dm-dataflow-mdf-upgrade`, `dm-dataflow-gen1-upgrade-wizard`, `dm-dataflow-new-destinations`, `dm-dataflow-optimized-lakehouse-copy`, `dm-dataflow-my-queries`, `dm-dataflow-shared-queries`, `dm-dataflow-diagnostics-download` ... | dm lane note |  |
| `docs/best-practices/alerting-data-activator.md` | `intel-activator-core-rules-objects`, `intel-activator-stateful-conditions`, `intel-activator-fabric-item-actions`, `intel-activator-query-visibility-and-sources`, `intel-activator-warehouse-sql-query-rules`, `intel-activator-rule-management-catalog-parameters` | proposed: Activator rule management |  |
| `docs/best-practices/capacity-planning-cost-optimization.md` | `ops-surge-workspace-level`, `ops-surge-workspace-states-block-unblock`, `ops-surge-protection-capacity-level`, `ops-surge-notifications`, `ops-surge-metrics-app-workspace-blocked-details`, `ops-capacity-metrics-app`, `ops-chargeback-app`, `ops-sku-estimator`, `ops-autoscale-billing-spark`, `ops-on-demand-billing-f0` ... | ops lane note: surge protection :964-973 |  |
| `docs/best-practices/customer-managed-keys.md` | `ops-workspace-customer-managed-keys`, `ops-workspace-cmk-eventhouse-and-byok`, `intel-eventhouse-security-opp-cmk-private-link`, `ops-workspace-cmk-apis` | ops lane note: Eventhouse CMK :48 |  |
| `docs/best-practices/data-governance-deep-dive.md` | `ops-domain-default-sensitivity-label`, `ops-domains-subdomains`, `ops-tags`, `ops-sensitivity-labels-default-mandatory`, `ops-protection-policies`, `ops-fabric-policies-core`, `ops-fabric-policy-external-data-sharing`, `ops-fabric-policy-item-creation`, `ops-fabric-policy-workspace-settings` | ops lane note: default-domain-label GA claim :996-998 |  |
| `docs/best-practices/disaster-recovery-bcdr.md` | `ops-onelake-dr-geo-replication`, `analytics-warehouse-clone-table`, `analytics-warehouse-restore-in-place`, `analytics-warehouse-dropped-warehouse-recovery` | ops lane note |  |
| `docs/best-practices/fabric-cicd-deployment.md` | `ops-fabric-cicd`, `ops-git-integration-core`, `ops-git-supported-items-preview`, `ops-deployment-pipelines`, `ops-deployment-plans`, `ops-deployment-pipelines-warehouse-scripts`, `ops-variable-libraries` | ops lane note: fabric-cicd GA date claim |  |
| `docs/best-practices/identity-rbac-patterns.md` | `ops-workspace-identity`, `ops-trusted-workspace-access` | ops lane note: workspace identity :425 |  |
| `docs/best-practices/incremental-refresh-cdc.md` | `dm-copyjob-full-and-watermark`, `dm-copyjob-cdc-azure-sql-sqlserver`, `dm-copyjob-cdc-oracle`, `dm-copyjob-cdc-snowflake`, `dm-copyjob-cdc-bigquery`, `dm-copyjob-cdc-sap-datasphere`, `dm-copyjob-scd2`, `dm-copyjob-custom-capture-names`, `dm-copyjob-audit-columns`, `dm-copyjob-custom-staging` ... | dm lane note: CDC semantics |  |
| `docs/best-practices/lakehouse-schema-versioning.md` | `analytics-lakehouse-schemas` | proposed: lakehouse schemas |  |
| `docs/best-practices/medallion-architecture-deep-dive.md` | `analytics-lakehouse-liquid-clustering` | cited by matrix rows |  |
| `docs/best-practices/migration-patterns.md` | `dm-dataflow-mdf-transforms`, `analytics-warehouse-result-set-caching`, `dm-dataflow-mdf-upgrade`, `dm-dataflow-gen1-upgrade-wizard`, `dm-adf-migration-assessment`, `dm-synapse-ai-migration-skills`, `dm-warehouse-migration-assistant-teradata`, `dm-adf-factory-item-view-in-fabric` | dm/analytics lane note: MDF and Spark migration wording |  |
| `docs/best-practices/network-security.md` | `ops-tenant-private-link`, `ops-workspace-ip-firewall`, `ops-managed-private-endpoints`, `ops-conditional-access`, `ops-workspace-private-link`, `ops-cross-tenant-workspace-private-link`, `ops-managed-private-endpoints-eventstream` | ops lane note: private links |  |
| `docs/best-practices/outbound-access-protection.md` | `ops-outbound-access-protection-core`, `ops-oap-data-connection-rules`, `ops-oap-list-networking-policies-admin-api`, `ops-oap-realtime-intelligence`, `ops-oap-agents`, `ops-oap-mirrored-catalogs-snowflake`, `ops-oap-data-science` | ops lane note |  |
| `docs/best-practices/security/onelake-defense-in-depth.md` | `ops-trusted-workspace-access` | cited by matrix rows |  |
| `docs/best-practices/spark-runtime-breaking-changes-matrix.md` | `analytics-spark-runtime-2-0` | analytics lane note: contradicts sibling at :45 |  |
| `docs/best-practices/spark-runtime-migration.md` | `analytics-spark-runtime-2-0`, `analytics-spark-resource-profiles`, `analytics-spark-environment-maven-libraries`, `analytics-spark-jobinsight-library`, `analytics-lakehouse-deletion-vectors-adaptive-file-size`, `analytics-spark-native-execution-engine`, `analytics-spark-efficient-scaledown`, `analytics-spark-custom-live-pools` | analytics lane note: Runtime 2.0 is GA on Spark 4.1.1, :24,28,39 |  |
| `docs/best-practices/sql-audit-logs-compliance.md` | `ops-sql-audit-logs-warehouse`, `ops-sql-database-auditing` | ops lane note: :88-107 audit flow is wrong |  |
| `docs/poc-agenda/day3-bi-governance-mirroring.md` | `ops-deployment-plans`, `dm-mirror-azure-sql-db`, `dm-mirror-azure-sql-mi`, `dm-mirror-sql-server-2016-2022`, `dm-mirror-sql-server-2025`, `dm-mirror-cosmos-db`, `dm-mirror-snowflake`, `dm-mirror-postgresql`, `dm-mirror-mysql`, `dm-mirror-oracle` ... | dm/ops lane note (dirty baseline) | coordinate with use-case-depth: modified in the unmerged docs/use-case-depth working tree |
| `docs/runbooks/capacity-throttling-response.md` | `ops-surge-workspace-level`, `ops-surge-workspace-states-block-unblock`, `ops-surge-protection-capacity-level`, `ops-surge-notifications`, `ops-surge-metrics-app-workspace-blocked-details` | proposed: surge-protection states |  |
| `docs/runbooks/capacity-throttling.md` | `ops-surge-workspace-level`, `ops-surge-workspace-states-block-unblock`, `ops-surge-protection-capacity-level`, `ops-surge-notifications`, `ops-surge-metrics-app-workspace-blocked-details` | proposed: surge-protection states (dirty baseline) | coordinate with use-case-depth: modified in the unmerged docs/use-case-depth working tree |
| `docs/runbooks/cost-spike-investigation.md` | `ops-chargeback-app`, `ops-autoscale-billing-spark`, `ops-on-demand-billing-f0` | proposed: autoscale billing/chargeback (dirty baseline) | coordinate with use-case-depth: modified in the unmerged docs/use-case-depth working tree |
| `docs/runbooks/disaster-recovery-execution.md` | `analytics-warehouse-clone-table`, `analytics-warehouse-restore-in-place`, `analytics-warehouse-dropped-warehouse-recovery` | proposed: restore/dropped warehouse (dirty baseline) | coordinate with use-case-depth: modified in the unmerged docs/use-case-depth working tree |
| `docs/runbooks/failed-refresh-triage.md` | `analytics-spark-mlv-refresh-activity-event-driven`, `analytics-sqlep-refresh-activity` | proposed: refresh activities (dirty baseline) | coordinate with use-case-depth: modified in the unmerged docs/use-case-depth working tree |
| `docs/runbooks/pipeline-failure-triage.md` | `dm-pipelines-core`, `dm-pipelines-approval-activity`, `dm-pipelines-conditional-retries`, `dm-pipelines-retry-backoff`, `dm-pipelines-level-dependencies`, `dm-pipelines-invoke-ssis`, `dm-pipelines-adaptive-performance`, `dm-pipelines-mcp`, `dm-pipelines-interval-schedule`, `dm-pipelines-activity-business-actions` ... | proposed: retry/backoff/operations agent |  |
| `docs/runbooks/security-incident-response.md` | `ops-onelake-security-data-access-roles`, `ops-onelake-security-rls-cls`, `ops-onelake-security-sql-endpoint-modes`, `ops-onelake-security-authorized-third-party-engines`, `ops-oap-data-connection-rules`, `ops-oap-list-networking-policies-admin-api`, `ops-oap-realtime-intelligence`, `ops-oap-agents`, `ops-oap-mirrored-catalogs-snowflake`, `ops-oap-data-science` | proposed: OneLake security/OAP (dirty baseline) | coordinate with use-case-depth: modified in the unmerged docs/use-case-depth working tree |

## Item 10: navigation, indexes, release context, evidence

Serialized owner of shared navigation and the three Item 1 files after Item 1 completes.

- `mkdocs.yml`
- `docs/features/index.md`
- `docs/features/whats-new.md`
- `docs/index.md`
- `docs/tutorials/index.md`
- `docs/use-cases/index.md`
- `docs/best-practices/index.md`
- `docs/runbooks/index.md`
- `docs/poc-agenda/README.md`
- `docs/validation/README.md`
- `docs/tutorials/capability-refresh/index.md`
- `CLAUDE.md`
- `.github/copilot-instructions.md`
- `README.md`
- `docs/validation/fabric-capability-refresh-results.md`
- `docs/validation/fabric-capability-coverage.yaml`
- `docs/validation/fabric-capability-audit.md`
- `docs/validation/fabric-capability-ownership.md`

New bundle indexes (`docs/tutorials/capability-refresh/<bundle>/index.md`) belong to Items 3 to 6; Item 10 links them from `mkdocs.yml`.

## Item 9 (for the overlap check only)

Owns the new coverage/demo tests, gate configuration and CI files listed in the PRP: `tests/test_fabric_capability_coverage.py`, `tests/test_fabric_capability_demos.py`, `.claude/hooks/config.ps1`, `.claude/hooks/run-tests.ps1`, `.github/workflows/run-tests.yml`, `.github/workflows/docs.yml`, `tests/test_documentation_contracts.py`, `pyproject.toml`, `requirements-dev.txt`, `requirements-docs.txt`, `uv.lock`.

## Overlap check

Generated by the assembler: every exact path above was collected per item; a path owned by two items, an Item 3-6 path outside its own bundle glob, an Item 2/7/8/10 path inside a bundle glob, or an Item 7 path under `capability-refresh/` would have aborted generation. Result: **no overlaps**.

| Owner | Exact paths | Glob boundary |
|---|---|---|
| Item 2 | 88 | exact files only |
| Item 3 | 58 | `docs/tutorials/capability-refresh/data-movement/**`, `scripts/demos/fabric-capability-refresh/data-movement/**` |
| Item 4 | 63 | `docs/tutorials/capability-refresh/analytics/**`, `scripts/demos/fabric-capability-refresh/analytics/**` |
| Item 5 | 59 | `docs/tutorials/capability-refresh/intelligence/**`, `scripts/demos/fabric-capability-refresh/intelligence/**` |
| Item 6 | 58 | `docs/tutorials/capability-refresh/operations/**`, `scripts/demos/fabric-capability-refresh/operations/**` |
| Item 7 | 42 | exact files only |
| Item 8 | 42 | exact files only |
| Item 9 | 11 | exact files only |
| Item 10 | 18 | exact files only |

Total distinct owned paths: 439. Each path appears under exactly one item.

Dispatch notes: Item 2 pages and Items 3-6 bundles are disjoint, so they can run in parallel after Item 1. Items 7, 8, 9, 10 serialize in that order. Cross-lane merged rows keep the keeper's bundle; a merged row's demo is built once.

## Rows without an owning page (2026-12-15 walk)

The 2026-12-15 source-universe walk (PRP `capability-matrix-enumeration`, issue #185) added 102 rows without a demo group. At that point 79 of them had no repo page and 23 named a page that nobody had checked. The PRP `capability-matrix-followups` (issue #235) gave every one a decision on 2026-12-17; the table below replaces the two lists that were here.

Two rows left their demo groups on the same date because the capability is retired or retiring: `intel-data-agent-foundry-service` (group `data-agents-operations-agent`, now 11 rows) and `intel-eventhouse-azure-monitor-ingestion` (group `eventhouse-operations-security`, now 9 rows). The row-id lists for those two groups earlier on this page were updated to match.

## Decision for every gap row (2026-12-17)

A gap row is any matrix row with no demo group. Recounted by script on 2026-12-17: **142 gap rows**, of which 63 have no repo page. The numbers issue #235 started from were 102 rows without a demo and 79 without a page. This count is larger because it also takes the 22 older rows that have no demo group and the 18 rows added on 2026-12-17. The page count is smaller because Items 1 to 6 wrote or extended pages, and because some pages that already covered a row had not been linked to it.

| Decision | Rows | Meaning |
|---|---|---|
| page | 80 | The page named covers the row and is enough |
| demo group | 13 | A local simulation would teach something the page cannot; the follow-up issue is named |
| none | 49 | No page or demo planned; the reason is in the row |

Update 2026-12-19: PRP `capability-demo-groups` built the four groups for the 13 `demo group` rows below, and the last column now holds the walkthrough path. Recounted by script from the matrix: 587 rows, 450 with a demo group, 137 without.

A number such as `#235` is a GitHub issue; the follow-up issues were drafted in `validation/capability-matrix-walk-2026-12-17/follow-up-issues.md`. A row whose stage is unconfirmed cannot get a demo under the matrix rules, whatever its decision.

| Row | Workload | Stage | Decision | Page, issue or reason |
|---|---|---|---|---|
| `ops-block-unblock-fabric-apps` | Admin | public preview | none | One admin button on a deployed Fabric app |
| `ops-capacity-metrics-on-demand-compute-spark-pages` | Admin | GA | page | `docs/features/capacity-surge-and-billing.md` |
| `ops-capacity-overage` | Admin | GA | page | `docs/features/capacity-surge-and-billing.md` |
| `ops-capacity-quotas` | Admin | GA | none | A quota request in the Azure portal for one subscription and region |
| `ops-capacity-throttling-notifications` | Admin | GA | none | An email setting on the capacity; the capacity-surge-cost group shows the throttling it reports |
| `ops-capacity-workload-settings` | Admin | GA | none | Admin portal limits per capacity; their effect only shows under live load |
| `ops-copilot-credits-workspaces` | Admin | public preview | none | Preview for Frontier users; Microsoft experiences create these workspaces and the portal cannot |
| `ops-fabric-copilot-capacity` | Admin | GA | page | `docs/features/ai-copilot-configuration.md` |
| `ops-item-recovery-recycle-bin` | Admin | GA | demo group | `docs/tutorials/capability-refresh/operations/10-recovery-windows/README.md` |
| `ops-multi-geo` | Admin | GA | none | A region choice made when a capacity is created; needs capacities in two regions |
| `ops-workspace-retention-recovery` | Admin | GA | demo group | `docs/tutorials/capability-refresh/operations/10-recovery-windows/README.md` |
| `dm-apps-ai-agent-authoring-and-templates` | Apps | unconfirmed | none | Stage unconfirmed, so no demo (#253); the templates run against a live workspace |
| `dm-apps-deploy-git-github-actions-lifecycle` | Apps | unconfirmed | page | `docs/features/fabric-apps.md` |
| `dm-apps-fabric-iq-connector` | Apps | unconfirmed | none | Stage unconfirmed, so no demo (#253); depends on a deployed Fabric app |
| `dm-apps-monitoring-app-metrics` | Apps | unconfirmed | none | Stage unconfirmed, so no demo (#253); metrics exist only for a deployed app |
| `analytics-graphql-api` | Data Engineering | GA | page | `docs/features/api-for-graphql.md` |
| `analytics-graphql-custom-authorization-udf` | Data Engineering | public preview | page | `docs/features/api-for-graphql.md` |
| `analytics-graphql-monitoring-logging` | Data Engineering | public preview | page | `docs/features/api-for-graphql.md` |
| `analytics-lakehouse-maintenance-activity` | Data Engineering | GA | page | `docs/features/lakehouse-schemas-transformations-maintenance.md` |
| `analytics-lakehouse-table-health-check` | Data Engineering | GA | demo group | `docs/tutorials/capability-refresh/analytics/10-table-health-mlv-files-hot-cache/README.md` |
| `analytics-spark-automated-table-statistics` | Data Engineering | GA | page | `docs/features/spark-compute-and-drivers.md` |
| `analytics-spark-autotune` | Data Engineering | public preview | page | `docs/features/spark-compute-and-drivers.md` |
| `analytics-spark-mlv-file-data-ingestion` | Data Engineering | public preview | demo group | `docs/tutorials/capability-refresh/analytics/10-table-health-mlv-files-hot-cache/README.md` |
| `analytics-spark-monitoring-diagnostics` | Data Engineering | GA | page | `docs/features/spark-compute-and-drivers.md` |
| `analytics-spark-notebook-data-export-controls` | Data Engineering | public preview | page | `docs/features/notebook-resources-environments.md` |
| `analytics-spark-notebook-in-org-app` | Data Engineering | public preview | page | `docs/features/notebook-and-spark-features.md` |
| `analytics-spark-notebook-version-history` | Data Engineering | public preview | page | `docs/features/notebook-resources-environments.md` |
| `analytics-spark-notebookutils-power-query` | Data Engineering | public preview | page | `docs/features/notebook-and-spark-features.md` |
| `analytics-spark-operations-skill` | Data Engineering | public preview | none | A skill for an AI coding assistant that reads live Spark runs |
| `analytics-spark-sjd-git-integration` | Data Engineering | public preview | page | `docs/features/spark-job-definitions-deep-dive.md` |
| `analytics-spark-structured-streaming-real-time-mode` | Data Engineering | GA | page | `docs/features/spark-compute-and-drivers.md` |
| `analytics-spark-synapse-migration-assistant` | Data Engineering | public preview | page | `docs/features/notebook-and-spark-features.md` |
| `analytics-spark-tsql-magic-python-notebooks` | Data Engineering | public preview | page | `docs/features/notebook-and-spark-features.md` |
| `analytics-spark-tsql-notebooks` | Data Engineering | GA | page | `docs/features/notebook-and-spark-features.md` |
| `analytics-spark-vscode-extension` | Data Engineering | GA | page | `docs/features/notebook-agentic-tooling.md` |
| `dm-adf-powershell-upgrade` | Data Factory | GA | none | Needs an existing Azure Data Factory and the PowerShell module; the migration-assessment group covers the planning half |
| `dm-airflow-cicd` | Data Factory | public preview | none | Same Git and deployment-pipeline flow as other items, shown by the devops-lifecycle group; preview for Airflow |
| `dm-airflow-workspace-identity-auth` | Data Factory | public preview | none | Preview sign-in method; needs a live workspace identity and an Airflow connection |
| `dm-connections-azure-key-vault-references` | Data Factory | GA | none | A connection setting that needs a real Key Vault and tenant switch; the network and keys pages cover vault access |
| `dm-copilot-dataflow-gen2-new-experience` | Data Factory | public preview | none | Conversational preview; its output cannot be reproduced locally |
| `dm-copilot-pipelines` | Data Factory | GA | none | Copilot chat in the pipeline canvas; its output cannot be reproduced locally |
| `dm-copyjob-cdc-azure-sql-database` | Data Factory | public preview | page | `docs/features/copy-job-cdc.md` |
| `dm-copyjob-custom-capture-names` | Data Factory | GA | page | `docs/features/copy-job-cdc.md` |
| `dm-copyjob-sap-abap-addon` | Data Factory | public preview | none | Needs an SAP system with the ABAP add-on and an on-premises data gateway |
| `dm-dataflow-cicd-portability` | Data Factory | GA | page | `docs/features/variable-libraries.md` |
| `dm-dataflow-document-builders-html-email` | Data Factory | public preview | none | Preview builders that write Excel and HTML from the Power Query editor; nothing runs outside the service |
| `dm-dataflow-fast-copy` | Data Factory | GA | page | `docs/features/dataflow-gen2.md` |
| `dm-dataflow-modern-evaluator` | Data Factory | GA | none | An engine switch on Dataflow Gen2 items; the only thing to see is refresh duration in a live capacity |
| `dm-dataflow-workspace-monitoring` | Data Factory | GA | none | One more log table (DataflowGen2Logs) in workspace monitoring, which the monitoring-and-audit demo group already shows |
| `dm-dbt-starter-project` | Data Factory | public preview | none | Preview generator that writes a dbt project from live tables; the dbt page covers the project layout it produces |
| `dm-pipelines-event-triggers` | Data Factory | GA | demo group | `docs/tutorials/capability-refresh/data-movement/09-event-triggers-schema-checks/README.md` |
| `dm-pipelines-new-monitoring-hub` | Data Factory | public preview | none | Preview portal page that shows run history; there is nothing to configure |
| `dm-synapse-pipelines-upgrade` | Data Factory | public preview | none | Needs an existing Azure Synapse workspace with pipelines, which this repo does not have |
| `intel-data-agent-agent-365-observability` | Data Science | GA | page | `docs/features/data-agents.md` |
| `intel-data-agent-azure-ai-search-source` | Data Science | public preview | page | `docs/features/data-agents.md` |
| `intel-data-agent-build-with-ai-and-authoring-skill` | Data Science | public preview | page | `docs/features/data-agents.md` |
| `intel-data-agent-code-interpreter` | Data Science | public preview | page | `docs/features/data-agents.md` |
| `intel-data-agent-copilot-user-feedback` | Data Science | public preview | page | `docs/features/data-agents.md` |
| `intel-data-agent-foundry-fabric-iq-tool` | Data Science | public preview | page | `docs/features/data-agents.md` |
| `intel-data-agent-foundry-observability` | Data Science | public preview | none | Preview telemetry in Application Insights that needs a Foundry project |
| `intel-data-agent-foundry-service` | Data Science | deprecated | page | `docs/features/data-agents.md` |
| `intel-data-agent-runtime-standard-and-preview` | Data Science | public preview | page | `docs/features/data-agents.md` |
| `intel-data-agent-semantic-model-config-templates` | Data Science | public preview | page | `docs/features/data-agents.md` |
| `intel-ds-ai-functions-notebooks` | Data Science | unconfirmed | page | `docs/features/ai-functions-and-synapseml.md` |
| `intel-ds-data-wrangler-ai-functions` | Data Science | public preview | none | Preview AI operations in a notebook panel; their output cannot be reproduced locally |
| `intel-ds-ml-experiments-models-monitoring` | Data Science | public preview | none | Preview charts of endpoint traffic; they stay empty without a live ML model endpoint |
| `intel-ds-semantic-link-spark-connector` | Data Science | deprecated | none | Deprecated; new work uses the SemPy library, which the data-science-ai-functions group covers |
| `analytics-warehouse-copilot` | Data Warehouse | public preview | none | Copilot chat and completion in the warehouse editor; its output cannot be reproduced locally |
| `analytics-warehouse-granular-security` | Data Warehouse | GA | demo group | `docs/tutorials/capability-refresh/analytics/09-warehouse-security-openrowset-search/README.md` |
| `analytics-warehouse-migration-assistant-synapse-sqlserver` | Data Warehouse | GA | page | `docs/best-practices/migration-patterns.md` |
| `analytics-warehouse-openrowset-onelake` | Data Warehouse | public preview | demo group | `docs/tutorials/capability-refresh/analytics/09-warehouse-security-openrowset-search/README.md` |
| `analytics-warehouse-scalar-udfs` | Data Warehouse | public preview | page | `docs/features/warehouse-t-sql-enhancements.md` |
| `analytics-warehouse-workspace-monitoring` | Data Warehouse | public preview | page | `docs/features/warehouse-performance-features.md` |
| `dm-cosmosdb-search-vector-fulltext-hybrid` | Databases | GA | demo group | `docs/tutorials/capability-refresh/analytics/09-warehouse-security-openrowset-search/README.md` |
| `dm-database-hub-sql-activator-alerts` | Databases | public preview | none | Preview alerts over live Microsoft SQL telemetry; the Activator rule logic is in the activator-dashboards-maps group |
| `dm-sqldb-backup-restore` | Databases | GA | demo group | `docs/tutorials/capability-refresh/operations/10-recovery-windows/README.md` |
| `dm-sqldb-copilot` | Databases | GA | none | Copilot chat and completion in the SQL editor; its output cannot be reproduced locally |
| `dm-sqldb-performance-dashboard` | Databases | GA | none | Portal dashboard over a live database; empty without real load |
| `intel-iq-ontology-business-rules` | IQ | public preview | page | `docs/features/fabric-iq.md` |
| `intel-industry-healthcare-discontinued-cohorts-notes` | Industry | retired | page | `docs/features/industry-solutions.md` |
| `intel-industry-nonprofit-sustainability` | Industry | deprecated | page | `docs/features/industry-solutions.md` |
| `intel-industry-sustainability-data-solutions` | Industry | deprecated | page | `docs/features/industry-solutions.md` |
| `dm-mirror-automatic-reseed` | Mirroring | GA | demo group | `docs/tutorials/capability-refresh/operations/10-recovery-windows/README.md` |
| `dm-mirror-databricks-private-endpoint` | Mirroring | GA | none | Needs a private Azure Databricks workspace and a virtual network data gateway |
| `dm-mirror-network-security-perimeter` | Mirroring | public preview | none | Azure-side network configuration around a live source database |
| `dm-mirror-operation-logs` | Mirroring | public preview | none | Preview log table for mirrored databases; it only fills while a live mirror runs |
| `analytics-onelake-additional-table-metadata-api` | OneLake | public preview | page | `docs/features/onelake-iceberg-interop.md` |
| `analytics-onelake-databricks-catalog-federation` | OneLake | public preview | page | `docs/tutorials/57-databricks-better-together/README.md` |
| `analytics-onelake-foundry-knowledge-source` | OneLake | unconfirmed | none | Stage unconfirmed, so no demo (#253); needs a live Azure AI Search service |
| `ops-external-data-sharing` | OneLake | unconfirmed | page | `docs/features/external-data-sharing.md` |
| `ops-onelake-file-level-soft-delete` | OneLake | GA | page | `docs/best-practices/fabric-dr-authoritative-answers.md` |
| `ops-onelake-user-delegated-sas` | OneLake | GA | none | The token is signed with a key that OneLake issues, so a local simulation would only copy the string format |
| `intel-mcp-fabric-local-server` | Platform/DevOps | GA | page | `docs/features/fabric-mcp.md` |
| `ops-deployment-pipelines-new-ui` | Platform/DevOps | public preview | page | `docs/features/deployment-pipelines.md` |
| `ops-extensibility-crud-scheduler` | Platform/DevOps | roadmap | page | `docs/features/roadmap-watchlist.md` |
| `ops-extensibility-toolkit` | Platform/DevOps | unconfirmed | page | `docs/features/fabric-extensibility-toolkit.md` |
| `ops-fabric-admin-apis` | Platform/DevOps | unconfirmed | page | `docs/features/fabric-rest-apis.md` |
| `ops-fabric-vscode-extension-item-definitions` | Platform/DevOps | GA | none | An editor extension against a live workspace; item definitions are already shown by the devops-lifecycle group |
| `ops-terraform-provider` | Platform/DevOps | unconfirmed | page | `docs/features/fabric-rest-apis.md` |
| `analytics-pbi-2026-deprecations` | Power BI | deprecated | page | `docs/features/semantic-model-views-and-descriptions.md` |
| `analytics-pbi-aas-migration` | Power BI | GA | page | `docs/features/semantic-model-premium-features.md` |
| `analytics-pbi-automatic-aggregations` | Power BI | GA | page | `docs/features/semantic-model-premium-features.md` |
| `analytics-pbi-copilot-retirement` | Power BI | deprecated | page | `docs/features/ai-copilot-configuration.md` |
| `analytics-pbi-desktop-bridge` | Power BI | public preview | none | Preview bridge between an editor and an open Power BI Desktop process |
| `analytics-pbi-desktop-for-apps` | Power BI | public preview | none | Needs an installed Power BI Desktop and a published Fabric app; the app item itself is on the Fabric Apps page |
| `analytics-pbi-large-semantic-model-storage-format` | Power BI | GA | page | `docs/features/semantic-model-premium-features.md` |
| `analytics-pbi-mobile-fabric-apps` | Power BI | unconfirmed | none | Stage unconfirmed, so no demo (#253); a phone app view with nothing to configure |
| `analytics-pbi-scorecard-hierarchies-heatmap-retired` | Power BI | retired | page | `docs/features/scorecards-metrics.md` |
| `analytics-pbi-semantic-model-backup-restore` | Power BI | GA | page | `docs/features/semantic-model-premium-features.md` |
| `analytics-pbi-semantic-model-onelake-integration` | Power BI | GA | page | `docs/features/semantic-model-premium-features.md` |
| `analytics-pbi-semantic-model-query-scale-out` | Power BI | GA | page | `docs/features/semantic-model-premium-features.md` |
| `analytics-pbi-xmla-endpoint` | Power BI | GA | page | `docs/features/semantic-model-premium-features.md` |
| `ops-organizational-visuals-store` | Power BI | GA | none | An admin portal list of approved visuals; nothing to simulate |
| `intel-activator-onelake-item-rules` | RTI | GA | demo group | `docs/tutorials/capability-refresh/data-movement/09-event-triggers-schema-checks/README.md` |
| `intel-activator-power-automate-custom-actions` | RTI | GA | page | `docs/features/data-activator.md` |
| `intel-activator-trigger-driven-local-agents` | RTI | public preview | none | Preview that needs a live Activator item and a local AI agent listening to it |
| `intel-eventhouse-azure-monitor-ingestion` | RTI | retired | page | `docs/features/eventhouse-ingestion-and-security.md` |
| `intel-eventhouse-capacity-planner-scheduler` | RTI | GA | page | `docs/features/eventhouse-ingestion-and-security.md` |
| `intel-eventhouse-database-and-onelake-shortcuts` | RTI | GA | page | `docs/features/eventhouse-shortcuts-and-storage.md` |
| `intel-eventhouse-hot-windows-cold-data` | RTI | GA | page | `docs/features/eventhouse-shortcuts-and-storage.md` |
| `intel-eventhouse-large-message-support` | RTI | public preview | page | `docs/features/eventhouse-ingestion-and-security.md` |
| `intel-eventhouse-migrate-synapse-data-explorer` | RTI | public preview | page | `docs/features/eventhouse-ingestion-and-security.md` |
| `intel-eventhouse-onelake-availability` | RTI | GA | page | `docs/features/eventhouse-shortcuts-and-storage.md` |
| `intel-eventhouse-query-acceleration-onelake-shortcuts` | RTI | GA | page | `docs/features/eventhouse-shortcuts-and-storage.md` |
| `intel-eventhouse-skills-for-fabric-kql` | RTI | public preview | page | `docs/features/eventhouse-ingestion-and-security.md` |
| `intel-eventhouse-smart-query-acceleration` | RTI | public preview | demo group | `docs/tutorials/capability-refresh/analytics/10-table-health-mlv-files-hot-cache/README.md` |
| `intel-eventstream-event-hubs-shortcuts` | RTI | public preview | none | Preview that needs an Event Hubs namespace and an approval by its administrator |
| `intel-eventstream-schema-aware-eventstreams` | RTI | public preview | demo group | `docs/tutorials/capability-refresh/data-movement/09-event-triggers-schema-checks/README.md` |
| `intel-maps-ontology-layers` | RTI | public preview | page | `docs/features/maps-in-fabric.md` |
| `intel-maps-wms-wmts-planetary-computer-imagery` | RTI | public preview | none | Needs an external WMS or WMTS imagery server; the map item itself is in the activator-dashboards-maps group |
| `intel-rti-copilot-dashboard-explore-data` | RTI | public preview | none | Preview Copilot on a live Real-Time Dashboard; its output cannot be reproduced locally |
| `ops-azure-service-tags` | Security | GA | none | A list of tag names used in Azure firewall rules; the rules live outside Fabric |
| `ops-customer-lockbox` | Security | GA | none | An approval request that only appears when Microsoft support needs data access |
| `ops-dlp-policy-tips-and-alerts` | Security | GA | page | `docs/features/sensitivity-labels-information-protection.md` |
| `ops-fabric-managed-identity` | Security | public preview | none | Preview identity item; binding and permissions need a live tenant, and workspace identity already has a demo |
| `ops-managed-virtual-networks` | Security | GA | page | `docs/best-practices/network-security.md` |
| `ops-power-bi-byok` | Security | GA | none | Set by PowerShell on a Premium capacity with a Key Vault key, and the article does not name F SKUs |
| `ops-power-bi-sensitivity-labels` | Security | GA | page | `docs/features/sensitivity-labels-information-protection.md` |
| `ops-sensitivity-label-inheritance-programmatic` | Security | GA | page | `docs/features/sensitivity-labels-information-protection.md` |
| `ops-workspace-cmk-eventhouse` | Security | GA | page | `docs/features/eventhouse-ingestion-and-security.md` |
| `ops-workspace-cmk-eventhouse-and-byok` | Security | public preview | page | `docs/best-practices/customer-managed-keys.md` |
| `ops-workspace-ip-firewall` | Security | unconfirmed | page | `docs/features/workspace-ip-firewall.md` |

### The 18 rows matched by keyword only

On 2026-12-15 these rows were tied to a page because a keyword search found the term there. Each page was read on 2026-12-17.

| Row | Result | Finding |
|---|---|---|
| `dm-dataflow-fast-copy` | confirmed | One table row on the page; short, but on the capability |
| `dm-mirror-automatic-reseed` | corrected | `docs/features/mirroring.md` only mentions a Snowflake reseed |
| `dm-mirror-databricks-private-endpoint` | corrected | `docs/features/mirroring.md` has nothing on Azure Databricks behind a private endpoint |
| `dm-sqldb-backup-restore` | corrected | `docs/features/fabric-sql-database.md` has no backup or restore text |
| `dm-cosmosdb-search-vector-fulltext-hybrid` | corrected | `docs/features/cosmos-db-in-fabric.md` names the search types in one clause |
| `analytics-graphql-api` | confirmed | The page is about this item; Item 4 re-read it |
| `analytics-graphql-monitoring-logging` | confirmed after Item 4 | The page had one audit logging row; Item 4 added a monitoring and logging section |
| `analytics-graphql-custom-authorization-udf` | confirmed after Item 4 | The page did not mention it; Item 4 added a section |
| `analytics-warehouse-granular-security` | corrected | `docs/best-practices/identity-rbac-patterns.md` covers RLS and CLS in general, without a Warehouse section or dynamic data masking |
| `intel-mcp-fabric-local-server` | confirmed | The page has a section on local and self-hosted servers |
| `intel-activator-power-automate-custom-actions` | confirmed | The page lists Power Automate among the action types |
| `intel-maps-ontology-layers` | confirmed, wrong stage | The page lists ontology layers as GA; Learn says public preview |
| `intel-data-agent-runtime-standard-and-preview` | confirmed after Item 1 | Item 1 added a section on both runtimes |
| `intel-data-agent-code-interpreter` | confirmed after Item 1 | The page mentioned it only for Microsoft 365 Copilot charts; Item 1 added the agent tool |
| `ops-onelake-file-level-soft-delete` | confirmed | Explained next to disaster recovery; the 1 to 365 day retention setting is missing |
| `ops-deployment-pipelines-new-ui` | confirmed | The page has a row for it with the right stage |
| `ops-workspace-cmk-eventhouse` | confirmed | Covered on the customer-managed keys page and the Eventhouse page |
| `ops-power-bi-sensitivity-labels` | confirmed | The page covers labels, export and inheritance |

## SAP rows (2026-12-18)

PRP `sap-to-fabric-migration` (issue #257) added 8 SAP rows with no demo group. The demo tenant has no SAP system, so none can have a demo. The gap-row counts above are from 2026-12-17 and were not recounted. The tutorial and use case that cover these rows are added by the same PRP.

| Row | Workload | Stage | Decision | Reason |
|---|---|---|---|---|
| `dm-connector-sap-hana-dataflow` | Data Factory | GA | none | Needs a SAP HANA system; covered in tutorial 58 |
| `dm-connector-sap-hana-pipeline-copyjob` | Data Factory | unconfirmed | none | Stage unconfirmed, so no demo; needs a SAP HANA system and a gateway |
| `dm-connector-sap-bw-dataflow` | Data Factory | GA | none | Needs a SAP BW system; covered in tutorial 58 |
| `dm-connector-sap-table` | Data Factory | unconfirmed | none | Stage unconfirmed, so no demo; needs an SAP system and a gateway |
| `dm-connector-sap-bw-open-hub` | Data Factory | unconfirmed | none | Stage unconfirmed, so no demo; needs a SAP BW system and a gateway |
| `dm-open-mirroring-sap-partners` | Mirroring | unconfirmed | none | Stage unconfirmed, so no demo; third-party products |
| `dm-sap-datasphere-outbound-shortcuts` | Data Factory | unconfirmed | none | Stage unconfirmed, so no demo; needs SAP Datasphere with Premium Outbound Integration |
| `analytics-pbi-directquery-sap-hana` | Power BI | GA | none | Needs a SAP HANA system; the tutorial gives a portal checklist |
