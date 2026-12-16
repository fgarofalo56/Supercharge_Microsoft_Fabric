# Lane 2 sources (round 1 fetched 2026-12-15 via microsoft_docs_fetch; round 2 fetched 2026-12-15 over HTTPS)

Method, round 2: the Learn MCP tool refuses toc.json, so the three tables of contents were fetched with WebFetch and curl (https://learn.microsoft.com/en-us/fabric/real-time-intelligence/toc.json, .../apps/toc.json, .../data-science/toc.json; all three returned JSON; saved in item2-toc/). Every article below was then downloaded in full as HTML with a script (item2-toc/fetch_all.py, HTTP 200, saved in item2-toc/pages/) and parsed programmatically for title, stage banners, retirement notes and the sentences quoted in item2.yaml. Pages were not each read line by line by a person; stage labels in the tables come from the title and banner text found by the parser, plus manual checks of the quoted passages. Round 1 pages (fetched with microsoft_docs_fetch) are kept in the section 'Round 1 pages' below.

Base `B` = https://learn.microsoft.com/en-us/fabric/ ; relative paths in the tables are relative to the folder of the owning TOC (real-time-intelligence/, apps/ or data-science/).

## RTI: Activator

| URL (relative) | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| real-time-intelligence/data-activator/activator-introduction | yes (HTTP 200) | none on title; 'Publish business event (preview)' | intel-activator-core-rules-objects (introduction also intel-business-events-publish-activator) |
| real-time-intelligence/data-activator/activator-tutorial | yes (HTTP 200) | none seen | not a capability: tutorial (excl-activator-howtos-and-concepts) |
| real-time-intelligence/data-activator/activator-agentic-tutorial | yes (HTTP 200) | none seen | not a capability: tutorial (excl-activator-howtos-and-concepts) |
| real-time-intelligence/data-activator/activator-trigger-model | yes (HTTP 200) | none seen | intel-activator-core-rules-objects (introduction also intel-business-events-publish-activator) |
| real-time-intelligence/data-activator/activator-rules-overview | yes (HTTP 200) | none seen | intel-activator-stateful-conditions |
| real-time-intelligence/data-activator/activator-detection-conditions | yes (HTTP 200) | none seen | intel-activator-stateful-conditions |
| real-time-intelligence/data-activator/activator-latency | yes (HTTP 200) | none seen | not a capability: concept or how-to (excl-activator-howtos-and-concepts) |
| real-time-intelligence/data-activator/activator-limitations | yes (HTTP 200) | none seen | excl-activator-limitations |
| real-time-intelligence/data-activator/activator-capacity-usage | yes (HTTP 200) | none seen | excl-activator-capacity-usage |
| real-time-intelligence/data-activator/activator-throttling-effects | yes (HTTP 200) | none seen | not a capability: concept or how-to (excl-activator-howtos-and-concepts) |
| real-time-intelligence/data-activator/activator-create-activators | yes (HTTP 200) | none; 'Warehouse SQL query results (preview)' | intel-activator-core-rules-objects (introduction also intel-business-events-publish-activator) |
| real-time-hub/rules-page | yes (HTTP 200) | title (preview) | intel-activator-rule-management-catalog-parameters |
| real-time-intelligence/data-activator/rule-actions | yes (HTTP 200) | none; 'Publish business event (preview)' action | intel-activator-fabric-item-actions (parameter passing: intel-activator-rule-management-catalog-parameters) |
| real-time-intelligence/data-activator/activator-assign-data-objects | yes (HTTP 200) | none seen | intel-activator-core-rules-objects (introduction also intel-business-events-publish-activator) |
| real-time-intelligence/data-activator/activator-alert-queryset | yes (HTTP 200) | none seen | intel-activator-query-visibility-and-sources (ingestion paths, not separate capabilities) |
| real-time-hub/set-alerts-data-streams | yes (HTTP 200) | none seen | not a capability: Real-Time hub event-source how-to (excl-activator-real-time-hub-set-alerts) |
| real-time-hub/set-alerts-fabric-workspace-item-events | yes (HTTP 200) | none seen | not a capability: Real-Time hub event-source how-to (excl-activator-real-time-hub-set-alerts) |
| real-time-hub/set-alerts-fabric-onelake-events | yes (HTTP 200) | none seen | not a capability: Real-Time hub event-source how-to (excl-activator-real-time-hub-set-alerts) |
| real-time-hub/set-alerts-fabric-job-events | yes (HTTP 200) | none seen | not a capability: Real-Time hub event-source how-to (excl-activator-real-time-hub-set-alerts) |
| real-time-hub/set-alerts-azure-blob-storage-events | yes (HTTP 200) | none seen | not a capability: Real-Time hub event-source how-to (excl-activator-real-time-hub-set-alerts) |
| real-time-hub/set-alerts-fabric-capacity-overview-events | yes (HTTP 200) | none seen | not a capability: Real-Time hub event-source how-to (excl-activator-real-time-hub-set-alerts) |
| real-time-hub/set-custom-alerts-fabric-capacity-overview-events | yes (HTTP 200) | none seen | not a capability: Real-Time hub how-to (excl-activator-real-time-hub-set-alerts) |
| real-time-hub/set-alerts-fabric-capacity-operation-events | yes (HTTP 200) | none seen | not a capability: Real-Time hub event-source how-to (excl-activator-real-time-hub-set-alerts) |
| real-time-hub/set-alerts-anomaly-detection | yes (HTTP 200) | title (preview) | intel-anomaly-detection-set-alerts (anomaly detection events preview) |
| real-time-intelligence/data-activator/activator-get-data-power-bi | yes (HTTP 200) | none seen | intel-activator-query-visibility-and-sources (ingestion paths, not separate capabilities) |
| iq/ontology/how-to-use-rules | yes (HTTP 200) | title (preview) | NEW intel-iq-ontology-business-rules (IQ area) |
| real-time-intelligence/data-activator/set-alerts-warehouse-sql-query | yes (HTTP 200) | none on page; intro says SQL rules (preview) | intel-activator-warehouse-sql-query-rules |
| real-time-intelligence/data-activator/create-manage-rules-onelake | yes (HTTP 200) | none seen | NEW intel-activator-onelake-item-rules |
| real-time-intelligence/event-streams/add-destination-activator | yes (HTTP 200) | none seen | intel-eventstream-activator-rules-in-eventstream |
| real-time-intelligence/data-activator/activator-trigger-fabric-items | yes (HTTP 200) | none; 'Pass parameter values to Fabric items (Preview)' | intel-activator-fabric-item-actions (parameter passing: intel-activator-rule-management-catalog-parameters) |
| real-time-intelligence/data-activator/activator-trigger-power-automate-flows | yes (HTTP 200) | none seen | NEW intel-activator-power-automate-custom-actions |
| real-time-intelligence/data-activator/ingestion/ingestion-overview | yes (HTTP 200) | none seen | intel-activator-query-visibility-and-sources (ingestion paths, not separate capabilities) |
| real-time-intelligence/data-activator/ingestion/ingestion-powerbi | yes (HTTP 200) | none seen | intel-activator-query-visibility-and-sources (ingestion paths, not separate capabilities) |
| real-time-intelligence/data-activator/ingestion/ingestion-kql-querysets | yes (HTTP 200) | none seen | intel-activator-query-visibility-and-sources (ingestion paths, not separate capabilities) |
| real-time-intelligence/data-activator/ingestion/ingestion-realtime-dashboards | yes (HTTP 200) | none seen | intel-activator-query-visibility-and-sources (ingestion paths, not separate capabilities) |
| real-time-intelligence/data-activator/ingestion/ingestion-event-streams | yes (HTTP 200) | none seen | intel-activator-query-visibility-and-sources (ingestion paths, not separate capabilities) |
| real-time-intelligence/data-activator/ingestion/ingestion-fabric-events | yes (HTTP 200) | none seen | intel-anomaly-detection-set-alerts (anomaly detection events preview) |
| real-time-intelligence/data-activator/ingestion/ingestion-azure-events | yes (HTTP 200) | none seen | intel-activator-query-visibility-and-sources (ingestion paths, not separate capabilities) |
| real-time-intelligence/data-activator/activator-query-frequency | yes (HTTP 200) | none seen | intel-activator-query-visibility-and-sources (ingestion paths, not separate capabilities) |
| real-time-intelligence/data-activator/activator-trigger-driven-agents | yes (HTTP 200) | title (preview) | NEW intel-activator-trigger-driven-local-agents |
| real-time-intelligence/data-activator/combine-multiple-streams | yes (HTTP 200) | none seen | not a capability: concept or how-to (excl-activator-howtos-and-concepts) |
| real-time-intelligence/data-activator/alert-stop-events | yes (HTTP 200) | none seen | not a capability: concept or how-to (excl-activator-howtos-and-concepts) |
| real-time-intelligence/data-activator/reduce-cost-rules-apply-summarizations | yes (HTTP 200) | none seen | not a capability: concept or how-to (excl-activator-howtos-and-concepts) |
| real-time-intelligence/data-activator/reduce-cost-rules-apply-filters | yes (HTTP 200) | none seen | not a capability: concept or how-to (excl-activator-howtos-and-concepts) |
| real-time-intelligence/data-activator/activator-troubleshooting | yes (HTTP 200) | none seen | not a capability: concept or how-to (excl-activator-howtos-and-concepts) |

## RTI: Real-Time Dashboards

| URL (relative) | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| real-time-intelligence/real-time-dashboards-overview | yes (HTTP 200) | none seen | intel-realtime-dashboard-core |
| real-time-intelligence/dashboard-supported-visuals | yes (HTTP 200) | none seen | intel-realtime-dashboard-visuals-kpi-timeseries |
| real-time-intelligence/dashboard-supported-data-sources | yes (HTTP 200) | none seen | intel-realtime-dashboard-core |
| real-time-intelligence/dashboard-permissions | yes (HTTP 200) | none seen | not a capability: operation of intel-realtime-dashboard-core (excl-dashboard-howtos-and-embedding) |
| real-time-intelligence/dashboard-data-source-access | yes (HTTP 200) | none seen | not a capability: operation of intel-realtime-dashboard-core (excl-dashboard-howtos-and-embedding) |
| real-time-intelligence/dashboard-real-time-create | yes (HTTP 200) | banner 'This feature is in preview' | intel-realtime-dashboard-core |
| real-time-intelligence/copilot-generate-dashboard | yes (HTTP 200) | none seen | intel-rti-copilot-kql-dashboards |
| real-time-intelligence/dashboard-visual-gallery | yes (HTTP 200) | none seen | intel-realtime-dashboard-visuals-kpi-timeseries |
| real-time-intelligence/dashboard-visuals-customize | yes (HTTP 200) | none seen | intel-realtime-dashboard-visuals-kpi-timeseries |
| real-time-intelligence/dashboard-visuals | yes (HTTP 200) | none seen | intel-realtime-dashboard-visuals-kpi-timeseries |
| real-time-intelligence/dashboard-fabric-maps-tile | yes (HTTP 200) | title (preview) | intel-maps-external-feature-services-oap |
| real-time-intelligence/dashboard-cloud-connection-visuals | yes (HTTP 200) | none seen | intel-realtime-dashboard-visuals-kpi-timeseries |
| real-time-intelligence/troubleshoot-dashboard-tile-error | yes (HTTP 200) | none seen | not a capability: operation of intel-realtime-dashboard-core (excl-dashboard-howtos-and-embedding) |
| real-time-intelligence/dashboard-markdown-visual | yes (HTTP 200) | none seen | intel-realtime-dashboard-visuals-kpi-timeseries |
| real-time-intelligence/dashboard-time-series | yes (HTTP 200) | title (preview) | intel-realtime-dashboard-visuals-kpi-timeseries |
| real-time-intelligence/dashboard-ai-custom-visual | yes (HTTP 200) | title (preview) | intel-realtime-dashboard-visuals-kpi-timeseries |
| real-time-intelligence/dashboard-conditional-formatting | yes (HTTP 200) | none seen | intel-realtime-dashboard-visuals-kpi-timeseries |
| real-time-intelligence/dashboard-parameters-manage | yes (HTTP 200) | none seen | intel-realtime-dashboard-core |
| real-time-intelligence/dashboard-parameters | yes (HTTP 200) | none seen | intel-realtime-dashboard-core |
| real-time-intelligence/dashboard-interactions | yes (HTTP 200) | none seen | intel-realtime-dashboard-core |
| real-time-intelligence/dashboard-explore-data | yes (HTTP 200) | title (preview) | NEW intel-rti-copilot-dashboard-explore-data (correction on intel-rti-copilot-kql-dashboards) |
| real-time-intelligence/monitor-real-time-dashboards-with-workspace-monitoring | yes (HTTP 200) | none seen | not a capability: operation of intel-realtime-dashboard-core (excl-dashboard-howtos-and-embedding) |
| real-time-intelligence/data-activator/activator-get-data-real-time-dashboard | yes (HTTP 200) | none seen | intel-activator-query-visibility-and-sources (ingestion paths, not separate capabilities) |
| real-time-intelligence/dashboard-live-refresh | yes (HTTP 200) | none seen | intel-realtime-dashboard-core |
| real-time-intelligence/dashboard-fullscreen-kiosk | yes (HTTP 200) | none seen | not a capability: operation of intel-realtime-dashboard-core (excl-dashboard-howtos-and-embedding) |
| embed/quickstart-embed-fabric-item | yes (HTTP 200) | none seen | not a capability here: Embed and DevOps sections (excl-dashboard-howtos-and-embedding) |
| cicd/git-integration/git-get-started | yes (HTTP 200) | none seen | not a capability here: Embed and DevOps sections (excl-dashboard-howtos-and-embedding) |
| real-time-intelligence/create-powerbi-report | yes (HTTP 200) | none seen | not a capability: operation of intel-realtime-dashboard-core (excl-dashboard-howtos-and-embedding) |
| real-time-intelligence/power-bi-data-connector | yes (HTTP 200) | none seen | not a capability: operation of intel-realtime-dashboard-core (excl-dashboard-howtos-and-embedding) |

## RTI: Maps

| URL (relative) | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| real-time-intelligence/map/about-fabric-maps | yes (HTTP 200) | none | intel-maps-core-eventhouse-lakehouse-layers |
| real-time-intelligence/map/tutorial-real-time-work-order-routing-application | yes (HTTP 200) | none seen | not a capability: tutorial (excl-maps-tutorials-rest-glossary) |
| real-time-intelligence/map/tutorial-create-fabric-map-python | yes (HTTP 200) | none seen | not a capability: tutorial (excl-maps-tutorials-rest-glossary) |
| real-time-intelligence/map/tutorial-create-real-time-map-python | yes (HTTP 200) | none seen | not a capability: tutorial (excl-maps-tutorials-rest-glossary) |
| real-time-intelligence/map/tutorial-simulate-real-time-data-ingestion | yes (HTTP 200) | none seen | not a capability: tutorial (excl-maps-tutorials-rest-glossary) |
| real-time-intelligence/map/about-maps | yes (HTTP 200) | none | intel-maps-core-eventhouse-lakehouse-layers |
| real-time-intelligence/map/about-layers | yes (HTTP 200) | none seen | intel-maps-core-eventhouse-lakehouse-layers |
| real-time-intelligence/map/about-lakehouse-layers | yes (HTTP 200) | none seen | intel-maps-core-eventhouse-lakehouse-layers |
| real-time-intelligence/map/about-kusto-integration | yes (HTTP 200) | none; 'Embedded KQL querysets are deprecated' (existing layers work until June 29, 2026) | intel-maps-core-eventhouse-lakehouse-layers (correction: Kusto querysets deprecated) |
| real-time-intelligence/map/about-external-feature-services | yes (HTTP 200) | banner 'This feature is in preview' | intel-maps-external-feature-services-oap |
| real-time-intelligence/map/about-external-sourced-imagery | yes (HTTP 200) | banner 'This feature is in preview' | NEW intel-maps-wms-wmts-planetary-computer-imagery |
| real-time-intelligence/map/about-ontology-layers | yes (HTTP 200) | banner 'This feature is in preview' | NEW intel-maps-ontology-layers |
| real-time-intelligence/map/about-data-filtering | yes (HTTP 200) | none on page; lists 'Ontology (preview)' as a source | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/about-tile-sets | yes (HTTP 200) | title (preview); 'Data refresh and scheduling (Preview)' | intel-maps-core-eventhouse-lakehouse-layers (conflict: tile sets stage) |
| real-time-intelligence/map/about-activator-alerts | yes (HTTP 200) | banner 'This feature is in preview' | intel-maps-external-feature-services-oap |
| real-time-intelligence/map/sharing-maps | yes (HTTP 200) | banner 'This feature is in preview' next to the pin-to-dashboard paragraph; title none | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/about-map-permissions | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/about-rest-api | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/rest-api-error-handling-best-practices | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/create-map | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/configure-map-settings | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/add-lakehouse-layer | yes (HTTP 200) | none seen | intel-maps-core-eventhouse-lakehouse-layers |
| real-time-intelligence/map/create-layers-using-kusto-data | yes (HTTP 200) | none; KQL queryset source deprecated | intel-maps-core-eventhouse-lakehouse-layers (correction: Kusto querysets deprecated) |
| real-time-intelligence/map/add-external-feature-service-layer | yes (HTTP 200) | banner 'This feature is in preview' | intel-maps-external-feature-services-oap |
| real-time-intelligence/map/add-external-sourced-imagery-layer | yes (HTTP 200) | banner 'This feature is in preview' | NEW intel-maps-wms-wmts-planetary-computer-imagery |
| real-time-intelligence/map/get-mpc-pro-wmts-endpoint | yes (HTTP 200) | none seen | NEW intel-maps-wms-wmts-planetary-computer-imagery |
| real-time-intelligence/map/add-ontology-layer | yes (HTTP 200) | banner 'This feature is in preview' | NEW intel-maps-ontology-layers |
| real-time-intelligence/map/data-layer-management | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/filter-data | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/migrate-kusto-query-layer | yes (HTTP 200) | none; 'Starting in March 2026, Fabric Maps no longer supports KQL querysets' | intel-maps-core-eventhouse-lakehouse-layers (correction: Kusto querysets deprecated) |
| real-time-intelligence/map/customize-map | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/create-tile-sets | yes (HTTP 200) | title none; Step 4 'Tileset schedule (preview)' + banner 'This feature is in preview' | intel-maps-core-eventhouse-lakehouse-layers (conflict: tile sets stage) |
| real-time-intelligence/map/workspace-monitoring | yes (HTTP 200) | none seen | ops-workspace-monitoring (excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/create-activator-alerts | yes (HTTP 200) | banner 'This feature is in preview' | intel-maps-external-feature-services-oap |
| real-time-intelligence/map/share-map-direct | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/share-map-org-apps | yes (HTTP 200) | title (preview) | analytics-pbi-org-apps (org apps; excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/pin-map-to-real-time-dashboard | yes (HTTP 200) | banner 'This feature is in preview' | intel-maps-external-feature-services-oap |
| real-time-intelligence/map/manage-map-permissions | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/create-configure-map-using-rest-api | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |
| real-time-intelligence/map/glossary | yes (HTTP 200) | none seen | not a capability: settings, permissions, API or glossary (excl-maps-tutorials-rest-glossary, excl-maps-sharing-permissions-monitoring) |

## RTI: Eventhouse (incl. vector search)

| URL (relative) | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| real-time-intelligence/eventhouse | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/create-eventhouse | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/eventhouse-deploy-with-fabric-api | yes (HTTP 200) | none seen | not a capability: billing, guidance or API how-to (excl-eventhouse-billing-reliability-deploy) |
| real-time-intelligence/manage-monitor-eventhouse | yes (HTTP 200) | none seen | not a capability: billing, guidance or API how-to (excl-eventhouse-billing-reliability-deploy) |
| real-time-intelligence/eventhouse-reliability | yes (HTTP 200) | none seen | not a capability: billing, guidance or API how-to (excl-eventhouse-billing-reliability-deploy) |
| real-time-intelligence/eventhouse-as-endpoint | yes (HTTP 200) | none seen | intel-eventhouse-endpoint-lakehouse-warehouse |
| real-time-intelligence/real-time-intelligence-consumption | yes (HTTP 200) | none seen | not a capability: billing, guidance or API how-to (excl-eventhouse-billing-reliability-deploy) |
| real-time-intelligence/eventhouse-smart-capacity-control | yes (HTTP 200) | none seen | NEW intel-eventhouse-capacity-planner-scheduler |
| real-time-intelligence/eventhouse-compute-observability | yes (HTTP 200) | none seen | not a capability: billing, guidance or API how-to (excl-eventhouse-billing-reliability-deploy) |
| real-time-intelligence/pricing-cost-drivers | yes (HTTP 200) | none seen | not a capability: billing, guidance or API how-to (excl-eventhouse-billing-reliability-deploy) |
| real-time-intelligence/migrate-azure-data-explorer | yes (HTTP 200) | none seen | excl-eventhouse-migrate-azure-data-explorer |
| real-time-intelligence/migrate-synapse-data-explorer | yes (HTTP 200) | title (preview); 'Important This feature is in preview'; Synapse DE retired Oct 7, 2025 | NEW intel-eventhouse-migrate-synapse-data-explorer |
| real-time-intelligence/migrate-api-validate-synapse-data-explorer | yes (HTTP 200) | title (preview) | NEW intel-eventhouse-migrate-synapse-data-explorer |
| real-time-intelligence/migrate-api-to-eventhouse | yes (HTTP 200) | title (preview) | NEW intel-eventhouse-migrate-synapse-data-explorer |
| real-time-intelligence/monitor-eventhouse | yes (HTTP 200) | none seen | ops-eventhouse-monitoring-tables (excl-eventhouse-monitoring-log-tables) |
| real-time-intelligence/monitor-logs-capacity-throttling | yes (HTTP 200) | none seen | ops-eventhouse-monitoring-tables (excl-eventhouse-monitoring-log-tables) |
| real-time-intelligence/monitor-logs-sub-optimal-size | yes (HTTP 200) | none seen | ops-eventhouse-monitoring-tables (excl-eventhouse-monitoring-log-tables) |
| real-time-intelligence/monitor-logs-scaleout-events | yes (HTTP 200) | none seen | ops-eventhouse-monitoring-tables (excl-eventhouse-monitoring-log-tables) |
| real-time-intelligence/monitor-metrics | yes (HTTP 200) | none seen | ops-eventhouse-monitoring-tables (excl-eventhouse-monitoring-log-tables) |
| real-time-intelligence/monitor-logs-command | yes (HTTP 200) | none seen | ops-eventhouse-monitoring-tables (excl-eventhouse-monitoring-log-tables) |
| real-time-intelligence/monitor-logs-data-operation | yes (HTTP 200) | none seen | ops-eventhouse-monitoring-tables (excl-eventhouse-monitoring-log-tables) |
| real-time-intelligence/monitor-logs-ingestion-results | yes (HTTP 200) | none seen | ops-eventhouse-monitoring-tables (excl-eventhouse-monitoring-log-tables) |
| real-time-intelligence/monitor-logs-query | yes (HTTP 200) | none seen | ops-eventhouse-monitoring-tables (excl-eventhouse-monitoring-log-tables) |
| real-time-intelligence/monitor-eventhouse-activity-by-application | yes (HTTP 200) | none seen | ops-eventhouse-monitoring-tables (excl-eventhouse-monitoring-log-tables) |
| real-time-intelligence/vector-database | yes (HTTP 200) | none seen | intel-eventhouse-vector-search (python-plugin is its prerequisite; ai_embeddings plugin: intel-eventhouse-openai-plugins) |
| real-time-intelligence/vector-database-eventhouse-small-lang-model | yes (HTTP 200) | none seen | intel-eventhouse-vector-search (python-plugin is its prerequisite; ai_embeddings plugin: intel-eventhouse-openai-plugins) |
| real-time-intelligence/vector-database-eventhouse | yes (HTTP 200) | none seen | intel-eventhouse-vector-search (python-plugin is its prerequisite; ai_embeddings plugin: intel-eventhouse-openai-plugins) |
| real-time-intelligence/get-data-overview | yes (HTTP 200) | section 'Large message support (preview)' | NEW intel-eventhouse-large-message-support (rest of page: how-to) |
| real-time-intelligence/ingestion-supported-formats | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/schema-best-practice | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-local-file | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-azure-storage | yes (HTTP 200) | 'Continuous ingestion (preview)' | intel-eventhouse-continuous-ingestion-azure-storage (stage confirmed) |
| real-time-intelligence/get-data-amazon-s3 | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-event-hub | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-onelake | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-eventstream | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-real-time-hub | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-other-sources | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-hub/business-events/business-events-eventhouse | yes (HTTP 200) | none seen | intel-business-events-core-and-eventhouse-retention |
| data-factory/connector-kql-database-copy-activity | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/event-house-connectors | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-flink | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-kafka | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-log4j2 | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-spark | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-cribl-stream | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-fluent | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-fluentd | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-nlog-sink | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-serilog | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/get-data-telegraf | yes (HTTP 200) | none seen | not a capability: per-source ingestion how-to (excl-eventhouse-get-data-per-connector) |
| real-time-intelligence/eventhouse-encryption | yes (HTTP 200) | none seen | recorded only; excl-eventhouse-encryption-byok (intel-eventhouse-security-opp-cmk-private-link) |
| real-time-intelligence/create-database | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/access-database-copy-uri | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/eventhouse-analyze-data-with | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/manage-monitor-database | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/database-shortcut | yes (HTTP 200) | none seen | NEW intel-eventhouse-database-and-onelake-shortcuts |
| real-time-intelligence/create-empty-table | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/edit-table-schema | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/manage-monitor-table | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/notebooks | yes (HTTP 200) | none seen | not a capability: notebook tutorial under intel-eventhouse-kql-database-core |
| real-time-intelligence/spark-connector | yes (HTTP 200) | none seen | not a capability: notebook tutorial under intel-eventhouse-kql-database-core |
| real-time-intelligence/notebook-kql-magic | yes (HTTP 200) | none seen | not a capability: notebook tutorial under intel-eventhouse-kql-database-core |
| real-time-intelligence/data-management | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/database-entity-diagram | yes (HTTP 200) | none seen | intel-eventhouse-entity-diagram |
| real-time-intelligence/data-policies | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/table-update-policy | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/materialized-view | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/create-functions | yes (HTTP 200) | none seen | intel-eventhouse-kql-database-core (how-to) |
| real-time-intelligence/python-plugin | yes (HTTP 200) | none seen | intel-eventhouse-vector-search (python-plugin is its prerequisite; ai_embeddings plugin: intel-eventhouse-openai-plugins) |
| real-time-intelligence/query-cold-data-hot-windows | yes (HTTP 200) | none seen | NEW intel-eventhouse-hot-windows-cold-data |
| real-time-intelligence/event-house-onelake-availability | yes (HTTP 200) | none seen | NEW intel-eventhouse-onelake-availability |
| real-time-intelligence/onelake-shortcuts | yes (HTTP 200) | none seen | NEW intel-eventhouse-database-and-onelake-shortcuts |
| real-time-intelligence/query-acceleration-overview | yes (HTTP 200) | none seen | NEW intel-eventhouse-query-acceleration-onelake-shortcuts |
| real-time-intelligence/query-acceleration | yes (HTTP 200) | none seen | NEW intel-eventhouse-query-acceleration-onelake-shortcuts |
| real-time-intelligence/query-onelake-from-snowflake | yes (HTTP 200) | none seen | excl-eventhouse-snowflake-onelake |

## Data agents

| URL (relative) | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| data-science/concept-data-agent | yes (HTTP 200) | 'generally available feature'; Purview controls and semantic-model example queries preview | intel-data-agent-core (how-to or admin page) |
| data-science/data-agent-tenant-settings | yes (HTTP 200) | none seen | intel-data-agent-core (how-to or admin page) |
| data-science/how-to-create-data-agent | yes (HTTP 200) | none seen | intel-data-agent-core (how-to or admin page) |
| data-science/fabric-data-agent-sdk | yes (HTTP 200) | title (preview) | intel-data-agent-sdk-evaluation |
| data-science/data-agent-add-datasources | yes (HTTP 200) | Graph (preview), Ontology (preview) sources in table | intel-iq-graph-nl2gql-data-agent, intel-iq-ontology-agent, intel-data-agent-topics-nl2sql-rows |
| data-science/data-agent-sql-sources | yes (HTTP 200) | 'generally available on the standard runtime'; 'Templates remain in preview' | intel-data-agent-topics-nl2sql-rows (conflict: topics stage) |
| data-science/data-agent-ai-search-index | yes (HTTP 200) | title (preview) | NEW intel-data-agent-azure-ai-search-source |
| data-science/data-agent-semantic-model-sources | yes (HTTP 200) | 'generally available in the standard runtime' (agentic DAX); 'Configuration previews' and 'Query templates (preview)' | NEW intel-data-agent-semantic-model-config-templates |
| data-science/data-agent-ontology-sources | yes (HTTP 200) | banner 'This feature is in preview' | intel-iq-ontology-agent (banner 'This feature is in preview') |
| data-science/data-agent-context | yes (HTTP 200) | 'Static queries are available on the standard and preview runtimes' | not a capability: configuration guidance (excl-data-agent-config-howtos) |
| data-science/data-agent-example-queries | yes (HTTP 200) | 'On the preview runtime, this feature expands...' | not a capability: configuration guidance (excl-data-agent-config-howtos) |
| data-science/data-agent-validate-example-queries | yes (HTTP 200) | none seen | intel-data-agent-sdk-evaluation |
| data-science/data-agent-schema-object-descriptions | yes (HTTP 200) | none seen | intel-data-agent-topics-nl2sql-rows (conflict: topics stage) |
| data-science/data-agent-topics | yes (HTTP 200) | none seen | intel-data-agent-topics-nl2sql-rows (conflict: topics stage) |
| data-science/data-agent-configuration-best-practices | yes (HTTP 200) | none seen | not a capability: configuration guidance (excl-data-agent-config-howtos) |
| data-science/develop-iterative-process-data-agent | yes (HTTP 200) | none seen | not a capability: configuration guidance (excl-data-agent-config-howtos) |
| data-science/data-agent-routing | yes (HTTP 200) | none seen | intel-data-agent-mcp-and-visuals |
| data-science/data-agent-runtime | yes (HTTP 200) | 'Standard runtime - the generally available (GA) runtime'; 'Preview runtime' | NEW intel-data-agent-runtime-standard-and-preview (conflict: topics stage) |
| data-science/data-agent-creator-agent-overview | yes (HTTP 200) | none seen | NEW intel-data-agent-build-with-ai-and-authoring-skill |
| data-science/data-agent-context-authoring-skill | yes (HTTP 200) | none seen | NEW intel-data-agent-build-with-ai-and-authoring-skill |
| data-science/data-agent-code-interpreter | yes (HTTP 200) | title (preview) | NEW intel-data-agent-code-interpreter |
| data-science/data-agent-visuals | yes (HTTP 200) | none seen | intel-data-agent-mcp-and-visuals |
| data-science/evaluate-data-agent | yes (HTTP 200) | title (preview) | intel-data-agent-sdk-evaluation |
| data-science/data-agent-foundry | yes (HTTP 200) | title (preview); 'This integration is retiring... Starting November 6, 2026, it won't be supported' | intel-data-agent-foundry-service (correction: availability) |
| data-science/data-agent-foundry-fabric-iq | yes (HTTP 200) | title (preview) | NEW intel-data-agent-foundry-fabric-iq-tool |
| data-science/data-agent-microsoft-copilot-studio | yes (HTTP 200) | title (preview) | intel-data-agent-copilot-studio-m365 (legacy Copilot Studio page still titled preview) |
| data-science/data-agent-microsoft-copilot-studio-tool | yes (HTTP 200) | none seen | intel-data-agent-copilot-studio-m365 (legacy Copilot Studio page still titled preview) |
| data-science/data-agent-microsoft-365-copilot | yes (HTTP 200) | none seen | intel-data-agent-copilot-studio-m365 (legacy Copilot Studio page still titled preview) |
| data-science/data-agent-enable-co-publishers | yes (HTTP 200) | none seen | intel-data-agent-copilot-studio-m365 (legacy Copilot Studio page still titled preview) |
| data-science/data-agent-mcp-server | yes (HTTP 200) | none seen | intel-data-agent-mcp-and-visuals |
| data-science/fabric-data-agent-foundry-observability | yes (HTTP 200) | banner 'This feature is in preview' | intel-data-agent-foundry-service (observability; preview banner) |
| data-science/fabric-data-agent-agent-365-observability | yes (HTTP 200) | none; 'applies to supported agents that are generally available or in preview' | NEW intel-data-agent-agent-365-observability |
| data-science/data-agent-microsoft-copilot-feedback | yes (HTTP 200) | title (preview) | NEW intel-data-agent-copilot-user-feedback |
| data-science/data-agent-source-control | yes (HTTP 200) | 'Source control for Fabric data agents is currently in preview'; batch APIs (preview) | intel-data-agent-alm-git-deployment (correction: availability ga to public-preview) |
| data-science/data-agent-service-principal | yes (HTTP 200) | banner 'This feature is in preview' | intel-data-agent-service-principal |
| data-science/data-agent-end-to-end-tutorial | yes (HTTP 200) | title (preview) | intel-data-agent-sdk-evaluation |
| data-science/data-agent-sharing | yes (HTTP 200) | none seen | intel-data-agent-core (how-to or admin page) |
| data-science/data-agent-purview-governance | yes (HTTP 200) | title (preview) | intel-dspm-for-ai-copilots-data-agents (excl-data-agent-purview-and-foundry-observability) |

## Fabric MCP

| URL (relative) | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| real-time-intelligence/mcp-remote-operations-agent | yes (HTTP 200) | title (preview) | intel-mcp-operations-agent-server |
| real-time-intelligence/ai-agents-eventhouse | yes (HTTP 200) | title (preview) | NEW intel-eventhouse-skills-for-fabric-kql; servers: intel-rti-mcp-eventhouse-activator-remote |
| real-time-intelligence/mcp-overview | yes (HTTP 200) | title (preview) | intel-rti-mcp-eventhouse-activator-remote |
| real-time-intelligence/mcp-local-server | yes (HTTP 200) | title (preview) | intel-rti-mcp-eventhouse-activator-remote |
| real-time-intelligence/mcp-remote-eventhouse | yes (HTTP 200) | title (preview) | intel-rti-mcp-eventhouse-activator-remote |
| real-time-intelligence/mcp-remote-activator | yes (HTTP 200) | title (preview) | intel-rti-mcp-eventhouse-activator-remote |

## Fabric Apps

| URL (relative) | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| apps/ | yes (HTTP 200) | none seen | landing page |
| apps/overview | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/rayfin-overview | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/licensing | yes (HTTP 200) | none seen | excl-apps-licensing |
| apps/pricing | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/create-app | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/create-app-with-vs-code | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/data-apps-template | yes (HTTP 200) | none seen | NEW dm-apps-ai-agent-authoring-and-templates (unconfirmed/blocked) |
| apps/create-app-with-cli | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/create-app-power-bi-desktop | yes (HTTP 200) | title (preview) | analytics-pbi-desktop-for-apps (correction: availability roadmap to public-preview) |
| apps/ai-agent-development-for-apps | yes (HTTP 200) | none; 'Validate preview limitations before approving a use case' | NEW dm-apps-ai-agent-authoring-and-templates (unconfirmed/blocked) |
| apps/create-app-with-github-copilot | yes (HTTP 200) | none seen | NEW dm-apps-ai-agent-authoring-and-templates (unconfirmed/blocked) |
| apps/create-app-with-claude-code | yes (HTTP 200) | none seen | NEW dm-apps-ai-agent-authoring-and-templates (unconfirmed/blocked) |
| apps/data-models | yes (HTTP 200) | none; PostgreSQL needs 'Fabric HorizonDB Public Preview' opt-in | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/connectors | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/fabric-iq-connector | yes (HTTP 200) | none; 'from an earlier preview' (config note) | NEW dm-apps-fabric-iq-connector (unconfirmed/blocked) |
| apps/apply-schema-changes | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/data-permissions | yes (HTTP 200) | none seen | dm-apps-rayfin-backend (auth and permissions; excl-apps-concepts-reference) |
| apps/read-write-data-graphql | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/storage | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/visual-components | yes (HTTP 200) | none seen | NEW dm-apps-ai-agent-authoring-and-templates (unconfirmed/blocked) |
| apps/authentication | yes (HTTP 200) | none seen | dm-apps-rayfin-backend (auth and permissions; excl-apps-concepts-reference) |
| apps/dynamic-claims | yes (HTTP 200) | none seen | dm-apps-rayfin-backend (auth and permissions; excl-apps-concepts-reference) |
| apps/fabric-authentication | yes (HTTP 200) | none seen | dm-apps-rayfin-backend (auth and permissions; excl-apps-concepts-reference) |
| apps/configure-authentication-redirect-uris | yes (HTTP 200) | none seen | dm-apps-rayfin-backend (auth and permissions; excl-apps-concepts-reference) |
| apps/anonymous-data-access | yes (HTTP 200) | none seen | dm-apps-anonymous-access |
| apps/functions | yes (HTTP 200) | none seen | dm-apps-functions-connectors-storage |
| apps/functions-connect-external-resources | yes (HTTP 200) | none seen | dm-apps-functions-connectors-storage |
| apps/manage-function-secrets | yes (HTTP 200) | none seen | dm-apps-functions-connectors-storage |
| apps/hosting | yes (HTTP 200) | 'Tenant controls (preview)' and three tenant settings labelled (preview) | excl-apps-hosting-tenant-controls |
| apps/content-security-policy | yes (HTTP 200) | setting named 'Enforce a strict content security policy for static-hosted Fabric Apps (preview)' | excl-apps-hosting-tenant-controls |
| apps/share-app | yes (HTTP 200) | none seen | excl-apps-share-app |
| apps/deploy-app | yes (HTTP 200) | none; mentions 'PostgreSQL database (preview) tenant setting' | NEW dm-apps-deploy-git-github-actions-lifecycle (unconfirmed/blocked) |
| apps/source-control | yes (HTTP 200) | none seen | NEW dm-apps-deploy-git-github-actions-lifecycle (unconfirmed/blocked) |
| apps/deploy-github-actions | yes (HTTP 200) | none seen | NEW dm-apps-deploy-git-github-actions-lifecycle (unconfirmed/blocked) |
| apps/dev-prod-workflow | yes (HTTP 200) | none seen | NEW dm-apps-deploy-git-github-actions-lifecycle (unconfirmed/blocked) |
| apps/author-templates | yes (HTTP 200) | none seen | NEW dm-apps-ai-agent-authoring-and-templates (unconfirmed/blocked) |
| apps/fabric-apps-lifecycle-management | yes (HTTP 200) | none; 'Status: November 2026' | NEW dm-apps-deploy-git-github-actions-lifecycle (unconfirmed/blocked) |
| apps/app-metrics | yes (HTTP 200) | none seen | NEW dm-apps-monitoring-app-metrics (unconfirmed/blocked) |
| apps/project-structure | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/programming-model | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/migrate-sdk-2 | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/cli-reference | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/troubleshooting | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |
| apps/faq | yes (HTTP 200) | none seen | dm-apps-rayfin-backend / dm-apps-functions-connectors-storage (excl-apps-concepts-reference) |

## Incidental (outside the seven sections)

| URL (relative) | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| real-time-intelligence/copilot-real-time-intelligence | yes (HTTP 200) | none seen | Copilot experiences section (enumerated); intel-rti-copilot-kql-dashboards |
| real-time-intelligence/copilot-writing-queries | yes (HTTP 200) | none seen | Copilot experiences section (enumerated); intel-rti-copilot-kql-dashboards |
| real-time-intelligence/operations-agent | yes (HTTP 200) | none seen | Operations agents section (enumerated; excl-mcp-incidental-pages) |
| real-time-intelligence/operations-agent-actions | yes (HTTP 200) | banner 'This feature is in preview' | Operations agents section (enumerated; excl-mcp-incidental-pages) |
| real-time-intelligence/operations-agent-performance-dashboard | yes (HTTP 200) | none seen | Operations agents section (enumerated; excl-mcp-incidental-pages) |
| real-time-intelligence/operations-agent-billing | yes (HTTP 200) | none seen | Operations agents section (enumerated; excl-mcp-incidental-pages) |
| real-time-intelligence/operations-agent-limitations | yes (HTTP 200) | none seen | Operations agents section (enumerated; excl-mcp-incidental-pages) |
| real-time-intelligence/operations-agent-transparency-note | yes (HTTP 200) | none seen | Operations agents section (enumerated; excl-mcp-incidental-pages) |
| security/workspace-outbound-access-protection-operations-agent | yes (HTTP 200) | title (preview) | Operations agents section (enumerated; excl-mcp-incidental-pages) |
| real-time-intelligence/operations-agent/fabric-observability-investigation-overview | yes (HTTP 200) | none seen | Operations agents section (enumerated; excl-mcp-incidental-pages) |
| real-time-intelligence/operations-agent/fabric-observability-investigation-run | yes (HTTP 200) | none seen | Operations agents section (enumerated; excl-mcp-incidental-pages) |
| real-time-intelligence/operations-agent/fabric-observability-investigation-responsible-use | yes (HTTP 200) | none seen | Operations agents section (enumerated; excl-mcp-incidental-pages) |
| real-time-intelligence/operations-agent/fabric-observability-investigation-governance-faq | yes (HTTP 200) | none seen | Operations agents section (enumerated; excl-mcp-incidental-pages) |

## Not fetched by design (counted from toc.json)

| Group | Entries | Reason |
|---|---|---|
| Eventhouse > Management commands (/kusto/management/...) | 307 | Command reference, not capabilities (excl-eventhouse-kusto-management-commands) |
| Eventhouse > API (REST, .NET, Python, R, Java, Node, Go, PowerShell) | 27 | API/SDK reference (same exclusion) |
| Eventhouse > data connectors hosted under /azure/ | 10 | Per-connector detail (excl-eventhouse-external-adx-connector-articles) |
| RTI TOC: KQL reference, Eventstream, Events in Fabric, Event Schema Set, Digital Twin Builder, Anomaly Detector, KQL Queryset, Reference architectures, Git integration, Overview, Get started, User flows | 1,100+ | Other sections (Eventstream, Real-Time Hub, Digital twin builder are marked enumerated) or reference; outside the seven sections |
| Apps > JavaScript SDK reference (/javascript/api/fabric-apps-sdk-javascript) and hosting anchor duplicate | 2 | API reference and duplicate |
| data-science TOC outside the 'Fabric data agent' group and Governance data-agent entry | 180 | Other Data Science sections (enumerated) |

## Round 1 pages (kept from round 1; fetched with microsoft_docs_fetch)

(Round 1 content follows unchanged. Where a page also appears above, it was re-fetched in round 2.)

## RTI: Activator (round 1)

| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| B real-time-intelligence/data-activator/activator-introduction | yes | none | intel-activator-core-rules-objects; publish business event -> intel-business-events-publish-activator |
| B real-time-intelligence/data-activator/activator-rules-overview | yes | none | intel-activator-core-rules-objects, intel-activator-stateful-conditions |
| B real-time-intelligence/data-activator/activator-get-data-power-bi | yes | none | intel-activator-query-visibility-and-sources |
| B real-time-intelligence/data-activator/rule-actions | yes | none | intel-activator-fabric-item-actions |
| B real-time-intelligence/data-activator/set-alerts-warehouse-sql-query | yes | none on page; intro says SQL rules (preview) | intel-activator-warehouse-sql-query-rules |
| B real-time-intelligence/data-activator/activator-create-activators | yes | none | intel-activator-core-rules-objects |
| B real-time-intelligence/data-activator/activator-limitations | yes | none | excl-activator-limitations |
| B real-time-intelligence/data-activator/activator-capacity-usage | yes | none | excl-activator-capacity-usage |
| B real-time-intelligence/data-activator/ingestion/ingestion-overview | yes | none | excl-rti-activator-ingestion-overview |
| B real-time-intelligence/data-activator/ingestion/ingestion-kql-querysets | yes | none | intel-activator-query-visibility-and-sources |
| B real-time-intelligence/data-activator/ingestion/ingestion-realtime-dashboards | yes | none | intel-activator-query-visibility-and-sources |
| B real-time-hub/rules-page | yes | Rules page (preview) | intel-activator-rule-management-catalog-parameters |

## RTI: Real-Time Dashboards (round 1)

| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| B real-time-intelligence/dashboard-real-time-create | yes | Copilot tile and Maps tile preview | intel-realtime-dashboard-core, intel-rti-copilot-kql-dashboards |
| B real-time-intelligence/dashboard-fabric-maps-tile | yes | title (preview) | intel-maps-external-feature-services-oap |
| B real-time-intelligence/dashboard-live-refresh | yes | none | intel-realtime-dashboard-core |
| B real-time-intelligence/dashboard-visuals-customize | yes | none | intel-realtime-dashboard-visuals-kpi-timeseries |
| B real-time-intelligence/dashboard-visuals | yes | none | intel-realtime-dashboard-visuals-kpi-timeseries |
| B real-time-intelligence/dashboard-parameters | yes | none | intel-realtime-dashboard-core |

## RTI: Maps (round 1)

| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| B real-time-intelligence/map/about-fabric-maps | yes | none | intel-maps-core-eventhouse-lakehouse-layers (correction: official_url) |
| B real-time-intelligence/map/about-external-feature-services | yes | preview | intel-maps-external-feature-services-oap |
| B real-time-intelligence/map/about-activator-alerts | yes | preview | intel-maps-external-feature-services-oap |
| B real-time-intelligence/map/about-layers | yes | none | intel-maps-core-eventhouse-lakehouse-layers |
| B real-time-intelligence/map/about-external-sourced-imagery | yes | preview | NEW intel-maps-wms-wmts-planetary-computer-imagery |
| B real-time-intelligence/map/about-lakehouse-layers | yes | none | intel-maps-core-eventhouse-lakehouse-layers |
| B real-time-intelligence/map/about-tile-sets | yes | title (preview); scheduled refresh Preview | core row (conflict: tile sets stage) |
| B real-time-intelligence/map/about-kusto-integration | yes | none; embedded querysets deprecated | core row (correction: restrictions) |

## RTI: Eventhouse (round 1)

| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| B real-time-intelligence/eventhouse | yes | none | intel-eventhouse-kql-database-core |
| B real-time-intelligence/eventhouse-as-endpoint | yes | none | intel-eventhouse-endpoint-lakehouse-warehouse |
| B real-time-intelligence/eventhouse-smart-capacity-control | yes | none | NEW intel-eventhouse-capacity-planner-scheduler |
| B real-time-intelligence/eventhouse-encryption | yes | none; recorded only | lane 4 owns BYOK; maps to intel-eventhouse-security-opp-cmk-private-link |
| B real-time-intelligence/get-data-azure-storage | yes | Continuous ingestion (preview) | intel-eventhouse-continuous-ingestion-azure-storage (stage confirmed) |
| https://learn.microsoft.com/azure/azure-monitor/vm/send-fabric-destination | yes | title (Preview); retires September 1, 2026 | intel-eventhouse-azure-monitor-ingestion (corrections: availability, official_url) |

## Data agents (round 1)

| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| B data-science/concept-data-agent | yes | generally available; Purview controls and semantic-model example queries preview | intel-data-agent-core, intel-data-agent-alm-git-deployment |
| B data-science/data-agent-mcp-server | yes | none | intel-data-agent-mcp-and-visuals |
| B data-science/data-agent-foundry | yes | preview, retiring; unsupported from 2026-11-06 | intel-data-agent-foundry-service (correction: availability) |
| B data-science/data-agent-foundry-fabric-iq | yes | title (preview) | NEW intel-data-agent-foundry-fabric-iq-tool |
| B data-science/data-agent-semantic-model-sources | yes | config and example queries preview | NEW intel-data-agent-semantic-model-config-templates |
| B data-science/data-agent-microsoft-copilot-studio-tool | yes | none | intel-data-agent-copilot-studio-m365 |
| B data-science/data-agent-add-datasources | yes | Graph GQL, Ontology, AI Search preview | intel-iq-graph-nl2gql-data-agent, intel-iq-ontology-agent, intel-data-agent-topics-nl2sql-rows |
| B data-science/data-agent-ai-search-index | yes | title (preview) | NEW intel-data-agent-azure-ai-search-source |
| B data-science/fabric-data-agent-agent-365-observability | yes | none | NEW intel-data-agent-agent-365-observability |

## Fabric MCP (round 1)

| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| R fabric-mcp-servers-list | yes | none | excl-mcp-servers-list-and-rti-overview; intel-mcp-other-servers-preview |
| R core-remote/overview-core-mcp-server | yes | none | intel-mcp-fabric-core-remote |
| R pro-dev-local/overview-local-mcp-server | yes | none | NEW intel-mcp-fabric-local-server |
| B real-time-intelligence/mcp-overview | yes | title (preview) | intel-rti-mcp-eventhouse-activator-remote |
| B real-time-intelligence/mcp-remote-eventhouse | yes | title (preview) | intel-rti-mcp-eventhouse-activator-remote |
| B real-time-intelligence/mcp-remote-activator | yes | title (preview) | intel-rti-mcp-eventhouse-activator-remote |

## Fabric Apps (round 1)

| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| B apps/overview | yes | none | dm-apps-rayfin-backend (conflict: Apps stage) |
| B apps/connectors | yes | none | dm-apps-functions-connectors-storage |
| B apps/anonymous-data-access | yes | none | dm-apps-anonymous-access |
| B apps/functions | yes | none | dm-apps-functions-connectors-storage |
| B apps/storage | yes | none | dm-apps-functions-connectors-storage |
| B apps/share-app | yes | none | excl-apps-share-app |
| B apps/licensing | yes | none | excl-apps-licensing |
| B apps/hosting | yes | none; tenant controls (preview) | excl-apps-hosting-tenant-controls |

## Failed fetch

| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| https://learn.microsoft.com/en-us/fabric/real-time-intelligence/toc.json | failed: tool replied the URL is not a valid Microsoft documentation webpage link (not retried) | n/a | no TOC available; children found from links on fetched pages |

## Seen in search excerpts (not reads)

apps/functions-connect-external-resources, apps/create-app-with-cli, apps/create-app, apps/authentication, apps/rayfin-overview, data-science/how-to-create-data-agent, iq/ontology/how-to-use-rules (preview), database/hub/sql-activator-alerts (preview), real-time-intelligence/migrate-synapse-data-explorer (title preview), mirroring/catalog-mirroring/azure-monitor (preview), azure/azure-monitor/fundamentals/monitor-cross-domain-fabric (public preview). None counted as read and none used for a stage decision.
