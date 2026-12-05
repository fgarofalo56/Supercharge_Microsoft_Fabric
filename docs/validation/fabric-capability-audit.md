# Fabric Capability Audit: Source, Repository and Site Comparison

**Item 1 deliverable** for PRP `fabric-capability-refresh` | **Cutoff / verified on:** `2026-12-04` | **Repo baseline:** `main@afefc48` | **Matrix:** [fabric-capability-coverage.yaml](fabric-capability-coverage.yaml) | **Ownership:** [fabric-capability-ownership.md](fabric-capability-ownership.md)

> **Nothing in this audit was executed in Fabric.** Every matrix row is `not-executed-in-fabric`. A page's `Status-Complete` badge describes neither product availability nor execution evidence. No commit, push, deployment, tenant change or cloud call was made.

## Method and cutoff

Four research lanes (Data Factory and databases; lakehouse, Spark, warehouse and Power BI; RTI, AI and IQ; governance, operations and lifecycle) read Microsoft Learn through the Learn MCP tools, the release tracker (What's new in Microsoft Fabric) and the repository, then wrote rows to a shared schema. The assembler normalised the four files, merged cross-lane duplicates, applied the availability/action rules and validated the result (unique ids, enums, official domains, every `source_pages` and existing-path `walkthrough`/`use_case` resolves, `execution_evidence` constant). Specific official articles win over the release tracker; unresolved conflicts are `blocked` with availability `unconfirmed`, never guessed. Commercial documentation does not establish GCC or FedRAMP availability; no row claims it.

The matrix holds **455 rows** from 473 lane rows: 17 dropped by 17 merges and 1 excluded.

## Source universe

Status is honest and comes from the lane gap-fill tables (`gapfill/<lane>-sections.md`): **enumerated** appears only where the lane says it walked the landing article's full child list (a qualifier such as `for 2026` or `area level` is kept verbatim); everything else stays **partial** with its open items. Open items are open enumeration, not coverage. Language surfaces (KQL operators, T-SQL functions, API methods) never get a row each: a row exists only for a distinctly announced capability.

| Section | Lane | Status | Actually read | Open enumeration |
|---|---|---|---|---|
| Release tracker: What's new in Microsoft Fabric (Preview + GA tables) | all | **enumerated** | dm, analytics and intel lanes fetched the full page (Preview table and Jul-Nov 2026 GA table; older GA months are not in the table). The ops lane used workload-sized searches instead of a full fetch. | Older GA months; ops lane partial. |
| Official monthly summaries | analytics | **partial** | Power BI Desktop monthly update archive (Jan to Oct 2026 sections) and the Nov 2026 update were read; no other product's monthly summary was consulted. | Other monthly feature summaries not consulted. |
| Published GitHub Pages site (source vs site comparison) | all | **partial** | About a dozen pages content-compared in the first pass; every published URL in the matrix was then fetched over HTTP (see Gap-fill pass, site check). | Only the HTTP status was checked for most pages, not their content. |
| Data Factory, connectors, migration | dm | **partial** | Fully fetched: data-factory-overview; what-is-copy-job (earlier pass); cdc-copy-job; cdc-copy-job-azure-sql-database; dataflows-gen2-overview; dataflow-gen2-ai-functions; dataflow-gen2-mapping-data-flows-transforms; how-to-upgrade-your-azure-data-factory-pipelines-to-fabric-data-factory; activity-overview; lakehouse-maintenance-activity; business-actions-activity; fabric-actions-activity; refresh-sql-endpoint-activity; pipeline-runs; dbt-job-overview; apache-airflow-jobs-concepts; data-integration/vnet/overview; data-integration/gateway/service-gateway-onprem (all under learn.microsoft.com/fabric/data-factory/ unless noted) | MDF upgrade page and ADF upgrade-planning page via search excerpts only; Dataflow Gen2 child articles (fast copy, destinations, incremental refresh, shared queries); copy job tutorials; per-activity articles beyond the four fetched; connector-overview not walked. Landing child list not fully walked, so not marked enumerated Exclusions: MDF transformations (25) are one row; established activities covered by dm-pipelines-core; connectors per source not rowed |
| Databases and mirroring | dm | **partial** | Fully fetched: mirroring/overview; mirroring/snowflake; azure-database-postgresql; azure-databricks; azure-database-mysql; sql-server; oracle; sap; open-mirroring; azure-cosmos-db; sharepoint-list; extended-capabilities-views; database/cosmos-db/overview; database/sql/overview; database/hub/overview | Google BigQuery article (stage taken from overview Important banner); Cosmos DB limitations/FAQ and HorizonDB pages via excerpts; Dataverse/Salesforce/Sentinel mirrored items have no article found; mirroring catalog pages (Dremio, Glue, Google) tracker-only Exclusions: per-source tutorials and limitation pages not rowed; REST definition API not rowed |
| Fabric Apps | dm | **partial** | Fully fetched: none new this pass (apps/overview fetched in earlier pass) | child articles for Rayfin, functions/connectors, anonymous access not fetched Exclusions: none |
| Fabric roadmap | dm | **not-enumerated** | Fully fetched: roadmap.fabric.microsoft.com via WebFetch: JavaScript shell, no items rendered | all roadmap entries (not availability proof anyway) Exclusions: no dm roadmap rows created |
| Data Engineering (Spark, Lakehouse, notebooks, environments) | analytics | **partial** | Fully fetched: learn.microsoft.com/fabric/data-engineering/data-engineering-overview (landing is only 4 sentences, no child list); .../release-channels; .../lakehouse-git-deployment-pipelines; .../efficient-scaledown-remote-shuffle-manager; .../resource-profiles-overview; .../high-concurrency-overview; .../liquid-clustering; .../delta-lake-deletion-vectors; .../tune-file-size; /fabric/data-factory/lakehouse-maintenance-activity | No landing article lists the child capabilities, so "enumerated" cannot be claimed. Search-chunk only (not fetched in full): environment-manage-library (Maven, publish modes), custom-live-pools-overview, native-execution-engine-overview and -udf-complex-types, lakehouse-query-explorer, runtime docs. Not walked: Spark job definition, notebook developer features (NotebookUtils, mssparkutils, variable library in notebooks), Spark monitoring/History Server, Livy API detail, data science notebooks (intel owns). Doc conflicts: maintenance activity Preview vs GA, NEE JSON Exclusions: Per-config-key and per-API-method rows excluded; third-party libraries excluded; Copilot/agentic notebook tooling grouped in one row |
| Data Warehouse and SQL analytics endpoint | analytics | **partial** | Fully fetched: .../data-warehouse/data-warehousing (landing); develop-scalar-functions; how-to-inline-udf; sql CREATE FUNCTION (view=fabric); query-acceleration; result-set-caching; restore-in-place; warehouse-snapshot; clone-table; time-travel | data-clustering, tsql-surface-area, QUALIFY, bulk copy, monitor, query insights, workload management pages seen only as search chunks or whats-new text. Scalar UDF stage still unconfirmed (blocked). Not walked: security/RLS/DDM, sharing, ingestion pipelines (dm), mirroring (dm), semantic model creation, SQL pool details Exclusions: T-SQL function and operator lists are not rows. Rule: a row only for a distinctly announced capability with its own article or whats-new entry (QUALIFY, scalar UDFs, regex functions, IDENTITY, ALTER COLUMN, clustering). GROUP BY ALL, MEDIAN, QUANTILE, APPROX_*, WINDOW clause folded into the QUALIFY row note |
| Power BI (service and Desktop) | analytics | **enumerated for 2026** | Fully fetched: learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive (Jan to Oct 2026 sections read in full from the saved fetch; 8,400-line article, older years skipped), plus the Nov 2026 update page via search chunks and the prior lane's read of desktop-latest-update | Enumerated against the monthly update tables, not against a Power BI landing article (power-bi/fundamentals/service-features-whats-new returned 404 and there is no feature-level landing). Feature articles behind individual rows were not opened (stage taken from the monthly tables' "Currently in preview" column). Not walked: Power BI mobile what's-new page, paginated reports, dataflows/datamarts, deployment pipelines for Power BI, embedded analytics (REST/JS), admin/tenant settings (ops), Premium/capacity (ops) Exclusions: Individual visuals, formatting options, per-connector entries and partner custom visuals excluded; items grouped under parent capabilities. Surge protection (ops), translytical (dm), Fabric IQ and M365 Copilot (intel) not duplicated |
| OneLake (analytics-facing: shortcuts, Iceberg, table APIs, tiers, access) | analytics | **partial** | Fully fetched: .../onelake/onelake-overview (landing, full child list walked); .../onelake/onelake-shortcuts; .../onelake/onelake-shortcut-security | Child pages of the overview still not opened: onelake-iceberg-tables and table-apis (prior lane read via search), onelake-file-explorer (chunk only), mirroring/unify-data (dm), security/catalog/diagnostics/soft delete/BCDR (ops/intel). Cross-tenant shortcut and external-data-sharing stage not confirmed beyond "no banner". Shortcut caching was seen only in onelake-shortcuts (no what's-new entry) Exclusions: OneLake security, catalog, diagnostics, soft delete, BCDR, mirroring owned by other lanes and excluded here |
| Real-Time Intelligence: Eventstream sources | intel | **enumerated** | Fully fetched: learn.microsoft.com/fabric/real-time-intelligence/event-streams/add-manage-eventstream-sources; .../add-source-mqtt; .../add-source-cribl; .../add-source-sap-datasphere; .../add-source-solace-pub-sub | Other per-connector articles read via index labels only Exclusions: No row per CDC database flavour or option field |
| RTI: Eventstream destinations and processing | intel | **enumerated** | Fully fetched: .../event-streams/add-manage-eventstream-destinations; .../process-events-using-sql-code-editor | Destination sub-articles (Eventhouse, Lakehouse, Activator) not fetched Exclusions: Stream Analytics query syntax not a row |
| RTI: Real-Time Hub | intel | **enumerated** | Fully fetched: learn.microsoft.com/fabric/real-time-hub/real-time-hub-overview | Business-events sub-articles Exclusions: none |
| RTI: Activator | intel | **partial** | Fully fetched: .../data-activator/activator-introduction | Rule management, catalog, parameters, SQL rules sub-articles Exclusions: none |
| RTI: Real-Time Dashboards | intel | **partial** | Fully fetched: none (copilot-ai-feature-state only) | visuals/ontology source sub-articles Exclusions: none |
| RTI: Maps | intel | **partial** | Fully fetched: .../map/about-fabric-maps | external feature service and ontology-layer articles Exclusions: imagery layers folded into core row |
| RTI: Eventhouse (incl. vector search) | intel | **partial** | Fully fetched: .../vector-database | eventhouse-endpoint row, continuous ingestion, Azure Monitor ingestion Exclusions: KQL operators/plugins excluded |
| Data Science / AI: ML lifecycle, AutoML, endpoints, Data Wrangler | intel | **enumerated** | Fully fetched: fabric/data-science/data-science-overview; automated-machine-learning-fabric; model-endpoints; data-wrangler | semantic link, MLflow, SynapseML articles not re-fetched Exclusions: API methods excluded |
| Data Science / AI: AI functions, Foundry Tools | intel | **enumerated** | Fully fetched: data-science/ai-functions/overview; ai-services/ai-services-overview | per-function pages Exclusions: functions listed in one row each group |
| Copilot experiences + M365 connector | intel | **enumerated** | Fully fetched: fundamentals/copilot-fabric-overview; fundamentals/copilot-ai-feature-state; fabric/iq/connectors/overview | Copilot Studio availability (external docs) Exclusions: other lanes own Warehouse/Data Factory/SQL DB/Power BI Copilot rows |
| Data agents | intel | **partial** | Fully fetched: data-science/concept-data-agent | integration sub-articles (Foundry, Copilot Studio, SP, MCP) Exclusions: none |
| Operations agents | intel | **enumerated** | Fully fetched: real-time-intelligence/operations-agent; operations-agent/fabric-observability-investigation-overview | actions article, pipelines article Exclusions: none |
| IQ: ontology, graph, planning | intel | **enumerated** | Fully fetched: fabric/iq/overview; iq/ontology/overview; iq/plan/overview; graph/overview | ontology how-to articles, graph how-to, native planning engine Exclusions: GQL statements excluded |
| Digital twin builder | intel | **enumerated** | Fully fetched: real-time-intelligence/digital-twin-builder/overview | tutorials Exclusions: none |
| Industry solutions | intel | **enumerated** | Fully fetched: industry/industry-data-solutions-fabric; healthcare-data-solutions/overview; dax-copilot-integration/overview; nonprofit/nonprofit-data-solutions | sustainability read via search excerpts only Exclusions: partner marketplace workloads excluded |
| Fabric MCP | intel | **partial** | Fully fetched: none in full (catalogue via search excerpts) | server sub-articles Exclusions: tool lists excluded |
| OneLake catalog (Explore, Govern, Secure) | ops | **enumerated** | Fully fetched: learn.microsoft.com/fabric/governance/onelake-catalog-overview; /governance/onelake-catalog-govern (via purview-hub URL); /governance/secure-your-data; /rest/api/fabric/core/catalog/search | Explore tab body (onelake-catalog-explore) not re-fetched Exclusions: Item-level catalog UI affordances not rows |
| Lineage, impact analysis, Purview hub | ops | **enumerated** | Fully fetched: /fabric/governance/lineage; /governance/impact-analysis; /governance/use-microsoft-purview-hub (serves Govern article) | Purview hub has no separate article now Exclusions: Purview Data Map/Unified Catalog out of scope |
| Domains, endorsement, tags, metadata scanning, protection policies, DLP, Fabric policies | ops | **partial** | Fully fetched: /governance/protection-policies-overview; /governance/protection-policies-create | Domains, endorsement, metadata scanning, DLP, Fabric policies, tags not re-fetched; protection policies stage inferred from portal "(preview)" Exclusions: Per-label/per-policy configuration |
| External data sharing | ops | **partial** | Fully fetched: /governance/external-data-sharing-overview; /governance/external-data-sharing-enable | Stage conflict (tenant-setting text says preview) Exclusions: Consumer-side governance detail |
| OneLake security | ops | **partial** | Fully fetched: /onelake/security/get-started-security | create-manage-roles, engine support table, SQL endpoint modes not re-fetched Exclusions: Per-engine permission matrices |
| Tenant settings | ops | **enumerated (area level)** | Fully fetched: /admin/tenant-settings-index (53 headings); /admin/service-admin-portal-additional-workloads (excerpt) | Per-setting stages not enumerated by design Exclusions: Individual switches are not rows; area groups only |
| Administration (SKUs, regions, trial, roles, permissions, Power BI admin items) | ops | **partial** | Fully fetched: /enterprise/licenses; /admin/region-availability; /fundamentals/fabric-trial; /fundamentals/roles-workspaces; /security/permission-model | Power BI-only admin items left to Item 4; capacity-level region pricing not covered Exclusions: Pricing tables; per-region feature lists beyond restrictions |
| Capacity operations (surge, on-demand billing, metrics, chargeback) | ops | **enumerated** | Fully fetched: /enterprise/surge-protection; /enterprise/on-demand-billing; /enterprise/chargeback-app; /enterprise/metrics-app | Chargeback and capacity-level surge ga by absence of preview marker; on-demand billing meters/quotas articles not fetched Exclusions: Billing meter multipliers |
| Monitoring (Monitor hub, capacity metrics, workspace monitoring, audit logs, OneLake diagnostics) | ops | **enumerated** | Fully fetched: /admin/monitoring-hub; /fundamentals/workspace-monitoring-overview; /admin/track-user-activities; /onelake/onelake-diagnostics-overview; /enterprise/metrics-app | Monitor hub child pages (jobs, apps, capacity, agents, alerts) not fetched; Purview audit operation list not enumerated Exclusions: Individual audit operations |
| Networking and security (Private Link, MPE, OAP, TWA, CMK, workspace identity, conditional access) | ops | **partial** | Fully fetched: /security/security-trusted-workspace-access; /security/workspace-identity; /security/security-conditional-access; /security/workspace-outbound-access-protection-eventstream; /real-time-intelligence/eventhouse-encryption | Tenant/workspace Private Link, MPE, workspace CMK, IP firewall, per-workload OAP articles not re-fetched; Eventhouse CMK conflict Exclusions: Per-item private link support matrices |
| DevOps (Git, deployment pipelines, variable libraries, fabric-cicd, REST, CLI, Terraform, toolkit, UDF) | ops | **partial** | Fully fetched: /cicd/git-integration/intro-to-git-integration; /rest/api/fabric/articles/fabric-command-line-interface; /cicd/tutorial-end-to-end-automation; /data-engineering/user-data-functions/user-data-functions-overview; /extensibility-toolkit/extensibility-toolkit-overview; /workload-development-kit/development-kit-overview | Deployment pipelines, variable library, fabric-cicd, REST areas not re-fetched; Terraform, Admin APIs, Extensibility Toolkit stages unresolved Exclusions: REST methods; legacy WDK as a row |

Totals: 15 enumerated, 2 enumerated with a stated qualifier, 20 partial, 1 not enumerated.

24 rows still record that the feature article was not fetched or that the stage came from a search excerpt; Item 2 authors must read the full article before writing procedures. Rows treated as GA only because no preview label was observed are lower confidence.

## Counts

**Availability**

| Availability | Rows |
|---|---|
| deprecated | 4 |
| ga | 255 |
| public-preview | 186 |
| retired | 1 |
| roadmap | 2 |
| unconfirmed | 7 |

**Action**

| Action | Rows |
|---|---|
| add | 278 |
| blocked | 7 |
| retain | 20 |
| roadmap | 2 |
| update | 148 |

**Gap**

| Gap | Rows |
|---|---|
| incomplete | 117 |
| incorrect | 19 |
| missing | 270 |
| none | 24 |
| stale-status | 25 |

**Workload**

| Workload | Rows |
|---|---|
| Admin | 38 |
| Apps | 3 |
| Data Engineering | 46 |
| Data Factory | 61 |
| Data Science | 20 |
| Data Warehouse | 33 |
| Databases | 14 |
| IQ | 22 |
| Industry | 9 |
| Mirroring | 24 |
| OneLake | 31 |
| Platform/DevOps | 23 |
| Power BI | 39 |
| RTI | 65 |
| Security | 27 |

**Demo groups (workflows) per bundle**

| Bundle | Owner | Groups | Rows with a demo group |
|---|---|---|---|
| data-movement | Item 3 | 8 | 102 |
| analytics | Item 4 | 8 | 120 |
| intelligence | Item 5 | 8 | 113 |
| operations | Item 6 | 8 | 105 |

15 rows have no new demo (blocked, roadmap, deprecated, existing canonical tutorial, or nothing to demonstrate); each states why in `action_reason`.

## Blocked and conflicting rows

All have availability `unconfirmed` (the lane's provisional stage is quoted in `action_reason`) and no demo group.

| Row | Title | Evidence |
|---|---|---|
| `dm-copyjob-custom-capture-names` | Copy job: SQL CDC custom capture instance names | Orchestrator override: two official articles contradict each other: the cdc-copy-job limitations say custom capture names are unsupported, while the Azure SQL CDC tutorial and the release tracker say they are supported. No guessing: blocked until one article is corrected. Lane evidence: Resolved in gap-fill: two of three sources agree. whats-new Sept 2026 "SQL CDC custom capture names (Generally Available)" and the c |
| `analytics-warehouse-scalar-udfs` | Scalar user-defined functions in Warehouse and SQL analytics endpoint (Expression Block an | STILL CONFLICTED after full fetches. whats-new (preview table) says: 'Scalar user-defined functions (UDFs) are now supported as a preview feature'. Learn develop-scalar-functions, how-to-inline-udf and T-SQL CREATE FUNCTION (view=fabric) carry NO preview banner or stage word for native scalar UDFs, and CREATE FUNCTION states only 'External UDFs are a preview feature in Fabric Data Warehouse', which implies native UDF |
| `ops-workspace-cmk-eventhouse-and-byok` | CMK for Eventhouse and CMK in BYOK-capacity workspaces | Official conflict. What's New GA table says 'September 2026 \| Eventhouse customer-managed keys (Generally Available)' (links eventhouse-encryption), but the full article https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse-encryption is still titled 'Data Encryption in Fabric Eventhouse (Preview)'. Neither is clearly newer; the BYOK-capacity half was not re-fetched. No new demo: stage unconfirmed (see |
| `ops-terraform-provider` | Terraform provider for Microsoft Fabric (fabric_workspace, role assignments) | Still blocked after full fetches. Sources: (1) https://learn.microsoft.com/fabric/release-plan/shared-experiences (search excerpt) lists 'Fabric Terraform Provider ... Shipped (Q3 2024) ... Release Type: Public preview'; (2) https://learn.microsoft.com/fabric/cicd/tutorial-end-to-end-automation presents the provider as a supported way to provision workspaces/capacities/connections/Git links/RBAC with no stage banner; |
| `ops-fabric-admin-apis` | Fabric Admin APIs (umbrella; per-API stages vary) | Still blocked. What's New 'Features currently in preview' (wn index line 102, December 2023 entry) lists 'Fabric Admin APIs ... The initial set of Fabric Admin APIs is tailored to simplify the discovery of workspaces, Fabric items, and user access details' with no GA graduation entry; yet admin API subsets are GA elsewhere (Cloud connection Admin APIs GA Sep 2026, networking communication policies Admin API GA Sep 20 |
| `ops-extensibility-toolkit` | Fabric Extensibility Toolkit (custom workloads; evolution of Workload Development Kit) | Still blocked after full fetches. Sources: (1) extensibility-toolkit-overview (full fetch) carries no stage banner and calls the toolkit 'the modern evolution of the Workload Development Kit'; (2) https://learn.microsoft.com/fabric/admin/service-admin-portal-additional-workloads headings show 'Workspace admins can add and remove additional workloads (preview)' while the capacity-level setting has no label; (3) publis |
| `ops-external-data-sharing` | External data sharing (cross-tenant in-place OneLake share) | Official conflict: the overview and enable articles (full fetch) carry no stage banner, but the tenant settings index describes 'Users can accept external data shares' with 'the security limitations of this preview feature'. Needs a dated GA entry or the setting text to be updated. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |

Conflicts that were **resolved** (specific article wins), kept as rows: Delta column mapping in the SQL analytics endpoint (public preview), materialized lake views core (GA; PySpark authoring and optimal refresh for updates/deletes stay preview), data agent core (GA, integrations split), Business Events (Eventstream publisher and consumer GA, Activator publisher preview), Maps core item (GA), domain default sensitivity labels (preview, the repo's GA claim is wrong), workspace-level surge protection (GA, email to contacts preview).

## Gap-fill pass

A second pass over all four lanes used full article fetches (not search excerpts) to resolve the 21 `unconfirmed` rows, close open section enumeration and upgrade low-confidence rows. The first assembly held 370 rows; this one holds 455. Comparison below is against that first assembly (`baseline-matrix.yaml`, a copy of the committed first matrix).

| Lane (id prefix) | Rows added | Rows corrected (stage, action, gap, title or URL changed) | Rows no longer present | Which |
|---|---|---|---|---|
| dm | 11 | 5 | 0 | none |
| analytics | 27 | 15 | 0 | none |
| intel | 23 | 6 | 0 | none |
| ops | 24 | 10 | 0 | none |

Rows no longer present are the result of merges or renames recorded in the dedup table.

### Unconfirmed rows resolved (16 of 21)

Evidence rule: the feature article's own stage banner (fetched in full) wins; the release tracker is the tiebreaker when the article is silent; a Learn article that merely repeats the tracker adds nothing. Where the two most specific official sources disagree, or the article is silent and the tracker is silent or ambiguous, the row stays blocked. Nothing was resolved by inference from titles.

| Row | Now | Evidence (action_reason, truncated) |
|---|---|---|
| `dm-copyjob-scd2` | public-preview / update | Resolved in gap-fill by full fetch of cdc-copy-job: table header "SCD Type 2 (Preview)" and note "SCD Type 2 in Copy job is currently in preview"; tracker (whats-new, Sept 2026 "Copy job SCD Type 2 (Generally Available)") disagree |
| `dm-dataflow-ai-prompt-transform` | public-preview / update | Resolved in gap-fill: dataflow-gen2-migrate-from-dataflow-gen1 footnote links "Fabric AI prompt in Dataflow Gen2 (Preview)"; dataflow-gen2-ai-functions (fully fetched) has no GA statement and is absent from the GA tracker table. R |
| `dm-mirror-sharepoint-list` | ga / update | Resolved in gap-fill: whats-new Sept 2026 "SharePoint List mirroring (Generally available)" links this article; the fully fetched article title and body carry no preview label. Only the mirroring overview table link text still rea |
| `dm-mirror-views-snowflake` | ga / add | Resolved in gap-fill by full fetch: article states views are now generally available, consistent with whats-new Sept 2026 "Extended mirroring capabilities (GA)". Earlier "preview only" reading came from a stale excerpt. |
| `analytics-spark-release-channels` | public-preview / add | RESOLVED by full fetch of release-channels: article opens 'Fabric runtime release channels (Preview) ... This feature is in preview'. Earlier GA label came from the runtime-1-3 note, which did not carry a stage. |
| `analytics-spark-lakehouse-git-deployment-pipelines` | ga / add | RESOLVED by full fetch: the article's per-subitem table has a 'Release status' column (lakehouse metadata GA, shortcuts GA, DAR Preview, tables/views/files Not supported). The what's-new preview-table row ('Lakehouse support for g |
| `analytics-spark-excel-onelake-get-data` | public-preview / add | RESOLVED: the earlier note placed this in the GA table in error; the row is in the 'Features currently in preview' table (whats-new line within that section), the body says 'modern Get Data experience (preview)' and the blog URL s |
| `analytics-warehouse-gpu-query-acceleration` | public-preview / add | RESOLVED by full fetch: article title says '(preview)' and the note says 'limited preview', confirming whats-new 'Preview' (the blog's 'Early Access Preview' is the same gated program). Classified public-preview with a gated-acces |
| `intel-eventhouse-update-policies-accelerated-shortcuts` | ga / add | Add per gap (missing): No accelerated shortcut or folders coverage. |
| `intel-eventhouse-vector-search` | ga / update | Resolved: vector-database article, full fetch, has no stage banner and neither tutorial does; whats-new has no Eventhouse vector row to contradict it. Treated as GA by silence of the specific article; Item 2 should add the SLM emb |
| `intel-operations-agent-core` | ga / add | Resolved: copilot-ai-feature-state table lists Operations agent as GA, IQ overview labels ontology/graph/semantic views preview but not operations agent, and the create article has no banner. Older compare page and tenant-setting  |
| `intel-iq-graph-item` | public-preview / update | Resolved conservatively: IQ overview (full fetch) labels the Graph item link "(preview)" and the IQ workload "(preview)"; graph/overview has no banner but marks only NL2GQL as "(preview)" and how-graph-works lists GQL and REST wit |
| `intel-industry-dax-copilot-integration` | ga / add | Resolved: the landing page explicitly marks only Nonprofit data solutions "(preview)", the DAX integration overview has no banner. Documentation-level coverage only; no tenant demo possible. |
| `intel-industry-nonprofit-sustainability` | deprecated / add | Documentation-level note only: offer is preview and scheduled for removal on 2027-02-01, so no demo is proposed; no repo domain for it. Sustainability data solutions is a separate row. No new demo: availability is deprecated; not  |
| `ops-catalog-search-rest-api` | public-preview / retain | Observed evidence docs/features/onelake-catalog.md:48; lane note: Resolved by full fetch of https://learn.microsoft.com/rest/api/fabric/core/catalog/search: 'Catalog search is currently in Preview' |
| `ops-protection-policies` | public-preview / update | Resolved by full fetch of protection-policies-overview and protection-policies-create plus Purview search excerpts: portal page and Purview article are explicitly '(preview)'; Fabric overview is silent. Residual: no Fabric-side ba |

### Still blocked (7)

| Row | State | Why it stays blocked |
|---|---|---|
| `dm-copyjob-custom-capture-names` | unconfirmed | Orchestrator override: two official articles contradict each other: the cdc-copy-job limitations say custom capture names are unsupported, while the Azure SQL CDC tutorial and the release tracker say they are supported. No guessing: blocked until one article is corrected. Lane evidence: Resolved in gap-fill: two of three sources agree. whats-new Sept 2026 "SQL CDC custom capture names (Generally Available)" and the c |
| `analytics-warehouse-scalar-udfs` | unconfirmed | STILL CONFLICTED after full fetches. whats-new (preview table) says: 'Scalar user-defined functions (UDFs) are now supported as a preview feature'. Learn develop-scalar-functions, how-to-inline-udf and T-SQL CREATE FUNCTION (view=fabric) carry NO preview banner or stage word for native scalar UDFs, and CREATE FUNCTION states only 'External UDFs are a preview feature in Fabric Data Warehouse', which implies native UDF |
| `ops-workspace-cmk-eventhouse-and-byok` | unconfirmed | Official conflict. What's New GA table says 'September 2026 \| Eventhouse customer-managed keys (Generally Available)' (links eventhouse-encryption), but the full article https://learn.microsoft.com/fabric/real-time-intelligence/eventhouse-encryption is still titled 'Data Encryption in Fabric Eventhouse (Preview)'. Neither is clearly newer; the BYOK-capacity half was not re-fetched. No new demo: stage unconfirmed (see |
| `ops-terraform-provider` | unconfirmed | Still blocked after full fetches. Sources: (1) https://learn.microsoft.com/fabric/release-plan/shared-experiences (search excerpt) lists 'Fabric Terraform Provider ... Shipped (Q3 2024) ... Release Type: Public preview'; (2) https://learn.microsoft.com/fabric/cicd/tutorial-end-to-end-automation presents the provider as a supported way to provision workspaces/capacities/connections/Git links/RBAC with no stage banner; |
| `ops-fabric-admin-apis` | unconfirmed | Still blocked. What's New 'Features currently in preview' (wn index line 102, December 2023 entry) lists 'Fabric Admin APIs ... The initial set of Fabric Admin APIs is tailored to simplify the discovery of workspaces, Fabric items, and user access details' with no GA graduation entry; yet admin API subsets are GA elsewhere (Cloud connection Admin APIs GA Sep 2026, networking communication policies Admin API GA Sep 20 |
| `ops-extensibility-toolkit` | unconfirmed | Still blocked after full fetches. Sources: (1) extensibility-toolkit-overview (full fetch) carries no stage banner and calls the toolkit 'the modern evolution of the Workload Development Kit'; (2) https://learn.microsoft.com/fabric/admin/service-admin-portal-additional-workloads headings show 'Workspace admins can add and remove additional workloads (preview)' while the capacity-level setting has no label; (3) publis |
| `ops-external-data-sharing` | unconfirmed | Official conflict: the overview and enable articles (full fetch) carry no stage banner, but the tenant settings index describes 'Users can accept external data shares' with 'the security limitations of this preview feature'. Needs a dated GA entry or the setting text to be updated. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |

### Orchestrator overrides

Applied by the assembler's explicit `OVERRIDES` table after the lanes finished; the reason is printed in the row's `action_reason`.

| Row | Before | After | Reason |
|---|---|---|---|
| `dm-copyjob-custom-capture-names` | ga/add | unconfirmed/blocked | two official articles contradict each other: the cdc-copy-job limitations say custom capture names are unsupported, while the Azure SQL CDC tutorial and the release tracker say they are supported. No guessing: blocked until one article is corrected. |

### Other gap-fill decisions

- Accelerated-shortcut update policies are two capabilities, both kept: the query-join form (GA, `intel-eventhouse-update-policies-accelerated-shortcuts`) and the accelerated shortcut as update-policy source (preview, `analytics-lakehouse-update-policies-accelerated-shortcuts`). The analytics row's demo group is filed in the intelligence bundle (Eventhouse operations).
- Language-surface exclusion rule: no rows per KQL operator, T-SQL function or API method. A row exists only for a distinctly announced capability with its own article or tracker entry (for example QUALIFY, scalar UDFs, regex functions).
- Published URLs: MkDocs serves `README.md` and `index.md` at the directory URL, so the assembler maps `.../README.md` and `.../index.md` to `.../<dir>/`. The first site check found one 404 (`tutorials/12-cicd-devops/README/`) from this bug.

### Site check (fetched, not derived)

After the URL fix, `site_check.py` fetched the matrix's published URLs: 96 unique URLs, 96 returned 200, none returned any other status.

Reminder: nothing was executed in Fabric, and a `Status-Complete` badge is not product availability.

## Top corrections per group

Rows with gap `incorrect` or `stale-status` whose `gap_detail` cites repo `path:line` (first five per group).

**analytics/lakehouse-schemas-shortcuts-maintenance**

- `analytics-lakehouse-liquid-clustering` (stale-status): docs/best-practices/medallion-architecture-deep-dive.md:688 labels liquid clustering '(preview)'; no feature page; 10 docs mention it in passing (grep 2026-12-04)

**analytics/materialized-lake-views**

- `analytics-spark-materialized-lake-views-core` (incorrect): docs/features/materialized-lake-views.md:26 and limitations table label it Preview with GA 'expected H2 2026'; :285-305 document SET REFRESH_POLICY = INCREMENTAL with a watermark column which official docs do not describe (official uses CDF + refresh hints); live page matches repo (WebFetch 2026-12-

**analytics/onelake-open-formats-interop**

- `analytics-onelake-table-read-api` (incorrect): docs/features/onelake-iceberg-interop.md:38 presents 'OneLake Table APIs (GA)' with no preview carve-out for row reads [merged ops-onelake-table-read-api-secured: stage public-preview, gap_detail 'Not covered']
- `analytics-onelake-shortcuts-core` (incorrect): docs/features/onelake-shortcuts-s3-gcs-dataverse.md:93 and :306-314 describe a ~1 hour metadata cache and 'no data caching by default'; official shortcut caching is a workspace setting (OneLake tab) with 1-28 day retention; limits table, Iceberg/OneDrive/SharePoint/on-premises shortcut types and the

**analytics/spark-runtime-compute-performance**

- `analytics-spark-runtime-2-0` (incorrect): docs/best-practices/spark-runtime-migration.md:24,28,39 describe Runtime 2.0 as Preview on Spark 4.0 and say test in non-production; matrix page :45 says 'Runtime 2.0 (GA)' (internal contradiction); official: GA, Spark 4.1.1

**dm/copy-job-incremental-cdc**

- `dm-copyjob-cdc-azure-sql-sqlserver` (incorrect): docs/features/copy-job-cdc.md:274,349-396 describes SQL Server Change Tracking as the CDC pattern; official CDC source is log-based CDC tables (cdc-copy-job); :395 says CT SQL-Server-only; :826 lists CDC for other sources as H2 2026 roadmap
- `dm-copyjob-cdc-oracle` (incorrect): docs/features/copy-job-cdc.md:431-435 lists Oracle with Timestamp/Integer only; no log-based Oracle CDC
- `dm-copyjob-full-and-watermark` (stale-status): docs/features/copy-job-cdc.md:29,167,806 label Copy Job Preview; official what-is-copy-job has no preview label (item GA) and tracker lists CDC GA Sept 2026; watermark patterns at :264-347 are accurate in substance

**dm/dataflow-gen2-authoring**

- `dm-dataflow-ai-prompt-transform` (incorrect): docs/features/dataflow-gen2-ai-prompt-transform.md:26 states Generally Available March 2026; official Learn marks the feature Preview (dataflow-gen2-migrate-from-dataflow-gen1 footnote 2) and the feature article carries no GA statement

**dm/migration-assessment**

- `dm-dataflow-mdf-transforms` (incorrect): docs/tutorials/41-synapse-to-fabric/README.md:149 and docs/best-practices/migration-patterns.md:561 say Mapping Data Flows = manual recreation in Power Query; no MDF transforms coverage
- `dm-dataflow-mdf-upgrade` (stale-status): docs/tutorials/41-synapse-to-fabric/README.md:359 describes it as 'the preview migration option'

**dm/mirroring-catalog-and-open**

- `dm-mirror-open-mirroring` (incorrect): docs/features/mirroring.md:193-225 describes an 'Open Mirroring SDK' with conceptual code; official model is landing-zone files + public API, no SDK claim verified

**dm/mirroring-database-sources**

- `dm-mirror-sap-datasphere` (incorrect): docs/features/mirroring.md:184,358-391 describe SAP HANA via SLT/triggers; official source is SAP Datasphere replication to ADLS Gen2
- `dm-mirror-postgresql` (stale-status): docs/features/mirroring.md:188 labels PostgreSQL Preview; official overview lists it without preview
- `dm-mirror-bigquery` (stale-status): docs/features/mirroring.md:186 labels BigQuery Preview; GA Aug 2026

**dm/operational-databases-hub**

- `dm-sqldb-data-virtualization` (incorrect): docs/features/fabric-sql-database.md:374-380 describes three-part-name cross-database queries to Lakehouse/Warehouse, not T-SQL over OneLake files; no preview label
- `dm-database-hub` (stale-status): docs/features/database-hub.md:29,133,339-351 Early Access, opt-in, 500-db cap, read-only, UI-only; official GA with Create resource, saved views, agents, ADX telemetry

**dm/pipelines-orchestration-gateways**

- `dm-dbt-job` (stale-status): docs/features/dbt-fabric-integration.md:29,159 labels dbt Job Preview (announced Ignite 2025); tracker GA Sept 2026

**intel/business-events**

- `intel-business-events-publish-notebook-udf` (incorrect): docs/features/real-time-intelligence.md:1194-1216 uses mssparkutils.notification.publishBusinessEvent -- API not found in official docs; replace with documented publisher procedure.
- `intel-business-events-publish-eventstream` (stale-status): docs/features/real-time-intelligence.md:1153-1155 labels Business Events (Preview, 2026) and shows an unsupported notebook API call mssparkutils.notification.publishBusinessEvent (docs/features/real-time-intelligence.md:1194-1216). Official: Business Events GA (Sept 2026) and Eventstream publish/con
- `intel-business-events-core-and-eventhouse-retention` (stale-status): docs/features/real-time-intelligence.md:1153 says Preview; official GA since Sept 2026 and a default Eventhouse retains every event (business-events-eventhouse).

**intel/data-agents-operations-agent**

- `intel-data-agent-core` (stale-status): No GA/preview badge on data-agents.md body (dated 2026-04-13, 1304 lines); source list (docs/features/data-agents.md:37,81,124) lacks mirrored DB/ontology (ontology only at docs/features/data-agents.md:243).
- `intel-data-agent-copilot-studio-m365` (stale-status): docs/features/data-agents.md:38,50,68 describe Copilot Studio publishing without status stamp; verify GA wording and Fabric IQ Data MCP tool path.

**intel/eventhouse-operations-security**

- `intel-eventhouse-entity-diagram` (stale-status): docs/features/eventhouse-entity-diagrams.md:13,30-31,104 labels Preview; official GA Sept 2026.

**intel/eventstream-sources-processing-destinations**

- `intel-eventstream-source-cribl` (stale-status): docs/features/real-time-intelligence.md:1570 labels "Cribl Stream (Preview)" but the current sources index and article carry no preview label.
- `intel-eventstream-source-solace` (stale-status): docs/features/real-time-intelligence.md:1571 labels "Solace PubSub+ (Preview)" but the current sources index and article carry no preview label.

**intel/iq-ontology-graph-plan-twin**

- `intel-iq-graph-item` (incorrect): docs/features/graph-in-fabric.md:26-29 says GA 'built on Eventhouse and KQL databases' with make-graph/graph-match KQL operators; official Fabric Graph is a distinct item over OneLake queried with GQL (repo grep 'GQL' = 0). fabric-iq.md lists Knowledge Graph Preview -- repo pages contradict each oth
- `intel-iq-workload-overview` (stale-status): docs/features/fabric-iq.md pre-Item-2 baseline status table showed Ontology/Plan/Knowledge Graph v2 Preview 'Expected GA H2 2026' and 'Private Preview F64+'; Plan is GA (July 2026); page header badge 'April 2026' vs body 'Last Updated 2026-12-02' (also on live site). Item 2 removed the unsupported claims; removal recorded at docs/features/fabric-iq.md:869.
- `intel-iq-ontology` (stale-status): docs/features/fabric-iq.md:746-807 documents v2 ontology 'Preview, introduced April 2026' but not the old-experience retirement (Jan 31 2027) nor RDF/OWL import, metrics, ontology agent.
- `intel-iq-plan` (stale-status): docs/features/fabric-iq.md:858 says 'Plan (Preview)' while docs/features/fabric-iq-planning.md:26 correctly says GA July 2026 -- internal contradiction.

**ops/(no new demo)**

- `ops-workspace-cmk-eventhouse-and-byok` (stale-status): docs/best-practices/customer-managed-keys.md:48 Eventhouse 'platform-managed MMK only'
- `ops-extensibility-toolkit` (stale-status): docs/features/fabric-extensibility-toolkit.md:26 asserts 'GA March 2026'; retrieved official text carries no release-stage statement for the toolkit itself

**ops/capacity-surge-cost**

- `ops-surge-protection-capacity-level` (incorrect): docs/features/workspace-ip-firewall.md:250-254 'Surge Protection' section describes request-rate limits per endpoint, not capacity background-rejection thresholds
- `ops-capacity-metrics-app` (incorrect): docs/features/fabric-unified-admin-monitoring.md:32-39 labels Capacity Metrics app 'Legacy' / 'Deprecated path'; official What's New lists 'Capacity Metrics app enhancements (GA)' Sep 2026 (health-state duration, CU/s views, heatmaps, contributor drilldowns, chargeback integration)
- `ops-surge-workspace-level` (stale-status): docs/best-practices/capacity-planning-cost-optimization.md:964 headed '(Preview)' (GA Nov 2026) and invents priority tiers/burst windows (:969-973) not in official doc; docs/features/workspace-ip-firewall.md:28,250 describes surge protection as request-rate throttling (200 req/min) - incorrect, it i

**ops/governance-catalog-policies**

- `ops-domain-default-sensitivity-label` (incorrect): docs/best-practices/data-governance-deep-dive.md:996-998 headed 'Default Domain Sensitivity Labels (GA 2026)' / 'GA, February 2026'; official article marks the tenant setting preview and notes no deployment-pipeline/Git support. CLAUDE.md Phase 9 item 12 repeats the claim

**ops/monitoring-and-audit**

- `ops-sql-audit-logs-warehouse` (incorrect): docs/best-practices/sql-audit-logs-compliance.md:88-90 says every T-SQL statement synchronously generates an event and routes via capacity diagnostic settings to Log Analytics table FabricSQLAuditLogs (730d) - official stores .XEL in OneLake, default off, best-effort; :97-107 uses an az diagnostic-s

**ops/onelake-data-security**

- `ops-onelake-security-rls-cls` (incorrect): docs/features/onelake-security.md:57-58 says RLS Private Preview and column security Roadmap 2027
- `ops-onelake-security-data-access-roles` (stale-status): docs/features/onelake-security.md:55-60 lists data access roles Public Preview, RLS Private Preview, CLS Roadmap 2027, REST API Public Preview and :62 warns all preview; official 'Read data secured with OneLake security' lists Lakehouse, Direct Lake on OneLake, Spark, SQL endpoint (user identity), E

## Source versus site drift

Every `published_urls` entry in the matrix was fetched over HTTP by `site_check.py` (GET, project Pages site only): 96 unique URLs, 96 returned 200, none returned any other status. The check proves the page is published, not that its content matches the source. Where content was compared, the live site faithfully published the stale source, so the correction is a source edit and a later (separately approved) deployment. No deployment was made or claimed.

| Pages | Lane | What was done | Finding |
|---|---|---|---|
| features/copy-job-cdc, database-hub, mirroring | dm | content compared (WebFetch) plus HTTP 200 on 20 cited pages | no source/site divergence; the published pages repeat the stale Preview/Early Access wording |
| features/materialized-lake-views, direct-lake | analytics | content compared (WebFetch) | identical stamps (2026-04-13); no drift |
| features/real-time-intelligence, fabric-iq, graph-in-fabric, fabric-iq-conversational-analytics | intel | content compared (WebFetch) | no source/site divergence; fabric-iq badge says April 2026 while Last Updated says 2026-12-02 |
| features/onelake-security, workspace-ip-firewall, best-practices/capacity-planning-cost-optimization | ops | content compared (WebFetch) | no source/site divergence; the live site faithfully publishes the incorrect surge-protection and OneLake security text |

Internal repo drift found: `docs/features/mirroring.md` and `docs/features/fabric-iq.md` carry an April 2026 badge while their Last Updated stamp says 2026-12-02 (content not refreshed). The checked-out and deployed release highlights still say `2026-09-15` while the tracker has November announcements.

## Deduplication and exclusions

Rules: (1) One row per leaf capability a practitioner would enable, configure or demo; established capabilities included. (2) Rows split where GA/preview differs by subfeature, connector, publisher/consumer, or engine. (3) Minor UI enhancements are grouped in one row under a parent demo_group (not one row per API method). (4) Cross-lane duplicates are detected by normalized title and official_url (plus manual review of keyword overlaps); the owning workload lane keeps the row, source_pages are unioned, the dropped row's evidence is appended to gap_detail, and every merge is listed in dedup_merges. (5) Ids keep lane prefixes (dm-, analytics-, intel-, ops-) and are unique. (6) Lane demo_group values were consolidated into at most eight workflow groups per bundle; walkthrough paths follow docs/tutorials/capability-refresh/<bundle>/<NN>-<group>/README.md. (7) blocked rows carry availability unconfirmed with the provisional stage and the conflicting or absent evidence in action_reason; they get no demo_group. (8) retain requires path:line evidence in action_reason; lane retain rows supported only by header/existence observations were demoted to update/incomplete.

| Kept | Dropped | Reason |
|---|---|---|
| `dm-copyjob-eventstream-integration` | `intel-eventstream-source-copy-job-integration` | Same what's-new preview item (Copy job and Eventstream integration); Copy job lane keeps the row. |
| `intel-operations-agent-pipelines` | `dm-pipelines-operations-agent` | Same preview feature (operations agent for pipelines); IQ/operations-agent lane keeps the row, official URL is the operations-agent-for-pipelines article. |
| `dm-synapse-ai-migration-skills` | `analytics-spark-synapse-migration-skills` | Same preview item (AI-assisted Synapse to Fabric migration skills); migration bundle keeps the row, tutorial 41 pages unioned. |
| `dm-warehouse-migration-assistant-teradata` | `analytics-warehouse-migration-assistant` | Same official URL (data-warehouse/migration-assistant); migration bundle keeps the row. The SQL database assistant stays its own row (dm-migration-assistant-sql-database). |
| `analytics-onelake-databricks-catalog-federation` | `dm-onelake-databricks-catalog-federation` | Same feature (OneLake catalog federation in Azure Databricks); OneLake lane keeps the row, tutorial 57 is the existing walkthrough. |
| `analytics-spark-connector-sql-databases` | `dm-sqldb-spark-connector` | Same feature (Spark connector for SQL databases); Spark lane keeps the row. |
| `analytics-spark-notebook-lakehouse-auto-binding` | `ops-lakehouse-auto-binding-git` | Same feature (notebook lakehouse auto-binding with Git/deployment pipelines); Spark lane keeps the row. |
| `analytics-onelake-table-read-api` | `ops-onelake-table-read-api-secured` | Same official URL (table read API); the ops role-negative OneLake-security assertion is folded into the analytics demo group. |
| `analytics-warehouse-ai-functions` | `intel-ds-ai-functions-warehouse-sql` | Same official URL (data-warehouse/ai-functions); Warehouse lane keeps the row. |
| `analytics-warehouse-user-data-function-integration` | `ops-user-data-functions-warehouse` | Same official URL (warehouse fabric-user-data-functions); Warehouse lane keeps the row. |
| `intel-ds-semantic-link` | `analytics-pbi-semantic-link-labs` | Same official URL (semantic-link-overview) and same repo page; Data Science lane keeps the row (Labs is a SemPy sub-item). |
| `analytics-spark-data-engineering-agent` | `intel-ds-data-engineering-agent` | Identical title (Fabric data engineering agent, Project Osmos); Spark lane keeps the row. |
| `intel-mcp-fabric-core-remote` | `ops-fabric-core-mcp-server` | Same feature (Fabric Core MCP Server, remote, GA Sept 2026); the MCP row in the IQ/AI lane is kept. |
| `dm-mirror-change-feed-eventstream` | `intel-eventstream-source-mirrored-db-change-feed` | Same preview item (mirrored database change feed into Eventstream); mirroring lane keeps the row. |
| `ops-connection-authentication-allowlist` | `dm-connection-allowlists-admin-apis` | dm row bundled three GA entries that ops already carries as three rows (authentication allowlist, tenant allowlist, cloud connection admin APIs); ops rows kept. |
| `analytics-spark-notebook-agentic-tooling` | `intel-copilot-notebook-code-completion` | Overlapping what's-new preview rows (Copilot inline completion, Build Agent with AI, notebook toolkit); Spark lane keeps the row. |
| `intel-eventstream-workspace-private-link-monitoring` | `ops-eventstream-workspace-monitoring` | Eventstream workspace monitoring is one of the three preview rows already grouped in the intel row; intel keeps it. |

Reviewed and **not merged** (distinct capabilities that share vocabulary): `dm-mirror-azure-monitor` (mirroring) versus `intel-eventhouse-azure-monitor-ingestion` (Eventhouse ingestion), `dm-migration-assistant-sql-database` versus the Teradata assistant, `analytics-warehouse-mcp-and-skills` versus `dm-pipelines-mcp` versus `intel-mcp-other-servers-preview`, `dm-copyjob-workspace-monitoring` versus Eventstream monitoring, `analytics-sqlep-refresh-activity` (no dm row existed) and `analytics-pbi-semantic-model-auto-description` (no ops row existed).

Exclusions:

- `intel-industry-partner-workloads-ga`: Third-party Workload Hub partner products (Atlan, Celonis, Telmai, Spectral Core, Financial Fabric DataHub, IntuigenceAI, ArcGIS, Metropolis VoiceLake) are marketplace products, not Fabric platform capabilities.
- Not enumerated (see source universe): notebook high-concurrency detail, T-SQL function lists, Power BI service items beyond the Nov 2026 summary, per-connector Eventstream stages, KQL operators.
- `private-preview` rows: none found; roadmap rows: two (`analytics-pbi-desktop-for-apps`, `ops-extensibility-crud-scheduler`), isolated in a roadmap watch list.

### Row repairs and demotions


16 lane `retain` rows were demoted to `update` (gap `incomplete`) because the lane had observed only a header, file existence or headings, not the page body: `dm-airflow-job`, `dm-opdg`, `dm-vnet-gateway`, `dm-sqldb-core`, `analytics-warehouse-overview-tsql`, `analytics-pbi-dax-user-defined-functions`, `analytics-pbi-paginated-reports`, `analytics-pbi-scorecards-metrics`, `intel-eventstream-processing-no-code-operators`, `intel-ds-mlflow-experiments`, `intel-ds-ml-model-registry-batch-scoring`, `intel-ds-rag-vector-patterns`, `ops-onelake-catalog-explore`, `ops-conditional-access`, `ops-variable-libraries`, `ops-fabric-gcc-commercial`.

## Overlap with the unmerged use-case-depth baseline

The main checkout carries branch `docs/use-case-depth` (HEAD `251389d`, not merged) with 131 modified files and untracked `docs/validation/fabric-capability-*` copies of this item's three files; this worktree is clean `main@afefc48`. Expect a merge conflict on those three paths and on the files below; resolve in favour of the later reviewed matrix.

| Path | Overlap | Matrix rows |
|---|---|---|
| `docs/poc-agenda/day3-bi-governance-mirroring.md` | modified in the unmerged docs/use-case-depth working tree | 1 |
| `docs/use-cases/agricultural-analytics.md` | deepened by unmerged docs/use-case-depth commits | 8 |
| `docs/use-cases/commercial-healthcare-operations.md` | deepened by unmerged docs/use-case-depth commits | 78 |
| `docs/use-cases/energy-grid-analytics.md` | deepened by unmerged docs/use-case-depth commits | 32 |
| `docs/use-cases/federal-justice-analytics.md` | deepened by unmerged docs/use-case-depth commits | 7 |
| `docs/use-cases/financial-fraud-detection.md` | deepened by unmerged docs/use-case-depth commits | 65 |
| `docs/use-cases/insurance-claims-analytics.md` | deepened by unmerged docs/use-case-depth commits | 14 |
| `docs/use-cases/manufacturing-predictive-maintenance.md` | deepened by unmerged docs/use-case-depth commits | 95 |
| `docs/use-cases/media-audience-analytics.md` | modified in the unmerged docs/use-case-depth working tree | 20 |
| `docs/use-cases/retail-demand-forecasting.md` | deepened by unmerged docs/use-case-depth commits | 56 |
| `docs/use-cases/small-business-lending-analytics.md` | deepened by unmerged docs/use-case-depth commits | 16 |
| `docs/use-cases/telecom-churn-network.md` | deepened by unmerged docs/use-case-depth commits | 21 |
| `docs/use-cases/transportation-safety-analytics.md` | modified in the unmerged docs/use-case-depth working tree | 5 |
| `docs/use-cases/tribal-health-analytics.md` | deepened by unmerged docs/use-case-depth commits | 27 |
| `docs/use-cases/weather-climate-analytics.md` | modified in the unmerged docs/use-case-depth working tree | 1 |

Item 7 and Item 8 must inspect these files' current content and preserve existing intent; the ownership map repeats the flag per path.

## Pointers

- Existing release context: [What's New](../features/whats-new.md) (point-in-time snapshot, dated 2026-12-02).
- Phase reconciliation style reference: [Phase 14/15 reconciliation](phase14-15-reconciliation.md).
- Matrix dataset: [fabric-capability-coverage.yaml](fabric-capability-coverage.yaml); ownership: [fabric-capability-ownership.md](fabric-capability-ownership.md).
