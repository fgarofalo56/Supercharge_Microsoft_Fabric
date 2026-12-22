# Fabric Capability Audit: Source, Repository and Site Comparison

**Item 1 deliverable** for PRP `fabric-capability-refresh` | **Cutoff / verified on:** `2026-12-05` (Item 1 froze `2026-12-04`; reconciled by Item 10) | **Repo baseline:** `main@afefc48` | **Matrix:** [fabric-capability-coverage.yaml](fabric-capability-coverage.yaml) | **Ownership:** [fabric-capability-ownership.md](fabric-capability-ownership.md)

> **Nothing in this audit was executed in Fabric.** Every matrix row is `not-executed-in-fabric`. A page's `Status-Complete` badge describes neither product availability nor execution evidence. No commit, push, deployment, tenant change or cloud call was made.

## Method and cutoff

Four research lanes (Data Factory and databases; lakehouse, Spark, warehouse and Power BI; RTI, AI and IQ; governance, operations and lifecycle) read Microsoft Learn through the Learn MCP tools, the release tracker (What's new in Microsoft Fabric) and the repository, then wrote rows to a shared schema. The assembler normalised the four files, merged cross-lane duplicates, applied the availability/action rules and validated the result (unique ids, enums, official domains, every `source_pages` and existing-path `walkthrough`/`use_case` resolves, `execution_evidence` constant). Specific official articles win over the release tracker; unresolved conflicts are `blocked` with availability `unconfirmed`, never guessed. Commercial documentation does not establish GCC or FedRAMP availability; no row claims it.

The matrix held **457 rows** at the 2026-12-05 cutoff (see the [2026-12-17 section](#matrix-follow-ups-2026-12-17) for the current count): 473 lane rows less 17 dropped by 17 merges and 1 excluded gave 455 at Item 1, and Item 10 added 2.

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

Totals: 15 enumerated, 2 enumerated with a stated qualifier, 20 partial, 1 not enumerated. This table and these totals are the 2026-12-05 baseline; the [2026-12-15 walk](#source-universe-walk-2026-12-15) moved 18 of the 20 partial sections to enumerated.

24 rows still record that the feature article was not fetched or that the stage came from a search excerpt; Item 2 authors must read the full article before writing procedures. Rows treated as GA only because no preview label was observed are lower confidence.

## Counts

Final counts at the 2026-12-05 cutoff: **457 rows** (455 at Item 1 freeze plus 2 added by Item 10; see the reconciliation section below for before/after).

**Availability**

| Availability | Rows |
|---|---|
| deprecated | 4 |
| ga | 248 |
| public-preview | 191 |
| retired | 2 |
| roadmap | 2 |
| unconfirmed | 10 |

**Action**

| Action | Rows |
|---|---|
| add | 277 |
| blocked | 10 |
| retain | 22 |
| roadmap | 2 |
| update | 146 |

**Gap (Item 1 baseline meaning; see authoring disposition for the final state)**

| Gap | Rows |
|---|---|
| incomplete | 117 |
| incorrect | 18 |
| missing | 270 |
| none | 26 |
| stale-status | 26 |

> **Maintenance update (2026-12-10, #207):** these counts are the 2026-12-05 baseline. Two rows have since changed gap in the matrix: `ops-external-data-sharing` moved from missing to none, and `ops-fabric-policy-external-data-sharing` moved from missing to incomplete. Each row's `gap_detail` cites the pages that cover it. The matrix's `metadata.counts.by_gap` now reads incomplete 118, missing 268 and none 27. `ops-external-data-sharing` stays `unconfirmed` and `blocked`.

**Authoring disposition (final, after Items 2-8)**

| Disposition | Rows |
|---|---|
| authored-demo-bundle | 437 |
| authored-feature-page | 4 |
| blocked-no-demo | 10 |
| no-demo-by-design | 4 |
| roadmap-isolated | 2 |

**Workload**

| Workload | Rows |
|---|---|
| Admin | 39 |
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
| Power BI | 40 |
| RTI | 65 |
| Security | 27 |

**Demo groups (workflows) per bundle**

| Bundle | Owner | Groups | Rows with a demo group |
|---|---|---|---|
| data-movement | Item 3 | 8 | 102 |
| analytics | Item 4 | 8 | 119 |
| intelligence | Item 5 | 8 | 112 |
| operations | Item 6 | 8 | 104 |

20 rows have no demo (blocked, roadmap, deprecated, retired, existing canonical tutorial, or nothing to demonstrate); each states why in `action_reason`.

## Blocked and conflicting rows

10 rows. All have availability `unconfirmed` (the provisional stage is quoted in `action_reason`) and no demo group; Item 10 added `analytics-lakehouse-maintenance-activity`, `intel-ds-ai-functions-notebooks` and `ops-workspace-ip-firewall` on 2026-12-05.

| Row | Title | Evidence (truncated; full text in `action_reason`) |
|---|---|---|
| `dm-copyjob-custom-capture-names` | Copy job: SQL CDC custom capture instance names | still blocked. cdc-copy-job (re-fetched) still states 'Custom capture instances aren't supported; only the default capture instance is supported', while the tracker (Sept 2026 'SQL CDC custom capture names (Generally Available)') and the Azure SQL CDC tutorial say supported. Unblock only when the cdc-copy-job limitation is corrected. |
| `analytics-lakehouse-maintenance-activity` | Lakehouse maintenance pipeline activity (OPTIMIZE / VACUUM) | blocked. Sources conflict: tracker Sept 2026 'Lakehouse maintenance activity (Generally Available)' and the activity article (updated 2026-04-10, no banner) versus data-engineering/lakehouse-table-maintenance (updated 2026-08-04) which still says 'Lakehouse Maintenance activity (Preview)' in several places. No demo until one source is corrected. |
| `analytics-warehouse-scalar-udfs` | Scalar user-defined functions in Warehouse and SQL analytics endpoint (Expression Block ... | STILL CONFLICTED after full fetches. whats-new (preview table) says: 'Scalar user-defined functions (UDFs) are now supported as a preview feature'. Learn develop-scalar-functions, how-to-inline-udf and T-SQL CREATE FUNCTION (view=fabric) carry NO preview banner or stage word for native scalar UDFs, and CREATE FUNCTION states only 'External UDFs are a preview feature in Fabric Data Warehouse', which implies native ... |
| `intel-ds-ai-functions-notebooks` | AI Functions in notebooks (pandas/PySpark): classify, extract, summarize, translate, ... | Blocked 2026-12-05: the AI Functions overview (updated 2026-09-19) carries no stage banner and no GA statement, and the tracker has no GA row for text AI functions (only multimodal, Preview), while copilot-ai-feature-state lists 'Data agent, AI functions, AI services' as Preview. No stage evidence either way; authored notebook content must not be labelled GA. Previous action_reason: Update per gap (none): ... |
| `ops-workspace-ip-firewall` | Workspace IP firewall rules and inbound trusted resource instances | Blocked 2026-12-05: security-workspace-level-firewall-set-up (updated 2026-02-12), security-workspace-enable-inbound-access-protection and the tenant settings index describe workspace IP firewall rules with no preview or GA label and say the tenant setting is enabled by default, while the earlier matrix reading took '(preview)' from a single tenant-setting label that no longer appears; the tracker has no entry. ... |
| `ops-workspace-cmk-eventhouse-and-byok` | CMK for Eventhouse and CMK in BYOK-capacity workspaces | still blocked: eventhouse-encryption (re-fetched) is titled 'Data Encryption in Fabric Eventhouse (Preview)'; tracker Sept 2026 says 'Eventhouse customer-managed keys (Generally Available)'. BYOK-capacity half not re-fetched. |
| `ops-terraform-provider` | Terraform provider for Microsoft Fabric (fabric_workspace, role assignments) | Still blocked after full fetches. Sources: (1) https://learn.microsoft.com/fabric/release-plan/shared-experiences (search excerpt) lists 'Fabric Terraform Provider ... Shipped (Q3 2024) ... Release Type: Public preview'; (2) https://learn.microsoft.com/fabric/cicd/tutorial-end-to-end-automation presents the provider as a supported way to provision workspaces/capacities/connections/Git links/RBAC with no stage ... |
| `ops-fabric-admin-apis` | Fabric Admin APIs (umbrella; per-API stages vary) | scope check: the tracker preview entry covers the initial admin APIs for discovery of workspaces, items and user access; the GA subsets (cloud connection admin APIs, networking communication policies admin API) are separate rows. rest/api/fabric/admin/items re-fetched (HTTP 200) with no stage label, so no new evidence; remains blocked. |
| `ops-extensibility-toolkit` | Fabric Extensibility Toolkit (custom workloads; evolution of Workload Development Kit) | Still blocked after full fetches. Sources: (1) extensibility-toolkit-overview (full fetch) carries no stage banner and calls the toolkit 'the modern evolution of the Workload Development Kit'; (2) https://learn.microsoft.com/fabric/admin/service-admin-portal-additional-workloads headings show 'Workspace admins can add and remove additional workloads (preview)' while the capacity-level setting has no label; (3) ... |
| `ops-external-data-sharing` | External data sharing (cross-tenant in-place OneLake share) | Official conflict: the overview and enable articles (full fetch) carry no stage banner, but the tenant settings index describes 'Users can accept external data shares' with 'the security limitations of this preview feature'. Needs a dated GA entry or the setting text to be updated. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |

Conflicts that were **resolved** (specific article wins), kept as rows: Delta column mapping in the SQL analytics endpoint (public preview), materialized lake views core (GA; PySpark authoring and optimal refresh for updates/deletes stay preview), data agent core (GA, integrations split; re-confirmed by Item 10), Business Events (Eventstream publisher and consumer GA, Activator publisher preview), Maps core item (GA), domain default sensitivity labels (preview, the repo's GA claim is wrong), workspace-level surge protection (GA, email to contacts preview). The Item 10 resolutions are listed in the next section.


## Item 10 final reconciliation (2026-12-05)

Item 10 lane A re-read the most specific official Learn article for every conflict queued by the Item 2, 7 and 8 lanes and by the release-tracker cross-check (lane 10C), then edited the matrix in place (targeted line edits, no regeneration, no reordering). `metadata.cutoff` moved from 2026-12-04 to 2026-12-05 because every row whose stage was re-read carries `verified_on: 2026-12-05`; all other rows keep their 2026-12-04 date. Rule applied throughout: the specific article's explicit stage statement wins over the tracker or an umbrella table; where no specific article states a stage, the row is blocked, not guessed.

**Before and after.** Item 1 freeze (455 rows) versus final (457 rows):

| Availability | Before | After | Action | Before | After |
|---|---|---|---|---|---|
| ga | 255 | 248 | add | 278 | 277 |
| public-preview | 186 | 191 | update | 148 | 146 |
| unconfirmed | 7 | 10 | blocked | 7 | 10 |
| deprecated | 4 | 4 | retain | 20 | 22 |
| retired | 1 | 2 | roadmap | 2 | 2 |
| roadmap | 2 | 2 | | | |

**Conflict resolutions**

| Row | Sources compared | Resolution |
|---|---|---|
| `intel-data-agent-core` | concept-data-agent (2026-05-11: "generally available feature") and tracker GA entries versus copilot-ai-feature-state (2026-07-12, umbrella row "Data agent, AI functions, AI services" = Preview) | ga; the specific article and tracker agree; subfeatures stay preview where the tracker says so |
| `intel-ds-ai-functions-notebooks` | AI Functions overview (2026-09-19, no banner, no GA statement; no tracker GA row) versus copilot-ai-feature-state (Preview) | blocked / unconfirmed: no source states GA |
| `intel-eventstream-source-mqtt` | add-source-mqtt (no banner) and tracker Aug 2026 GA versus the sources index "MQTT (preview)" | ga; the index label is stale |
| `intel-eventhouse-security-opp-cmk-private-link` | Eventhouse OAP GA and workspace Private Link GA (tracker Sept 2026) versus eventhouse-encryption "(Preview)" | row narrowed to OAP and Private Link (ga); CMK stays in the blocked `ops-workspace-cmk-eventhouse-and-byok` |
| `ops-workspace-cmk-eventhouse-and-byok` | eventhouse-encryption titled "(Preview)" versus tracker "Eventhouse customer-managed keys (Generally Available)" | stays blocked; BYOK-capacity half not re-fetched |
| `intel-anomaly-detection-set-alerts` | tracker "Set alerts from Anomaly Detector (Generally Available)" versus the anomaly-detection article titled "(Preview)" behind a preview tenant switch | public-preview: the alert action cannot run without the preview detector |
| `dm-copyjob-cdc-oracle` | cdc-copy-job-oracle titled "(Preview)" versus tracker "Oracle CDC initial-load improvements (GA)" (a performance item) | public-preview |
| `dm-copyjob-cdc-snowflake` | cdc-copy-job-snowflake titled "(Preview)" versus tracker GA | public-preview (article preferred) |
| `dm-copyjob-cdc-bigquery` | dedicated article cdc-copy-job-bigquery titled "(Preview)"; the earlier GA reading was inferred from a table | public-preview; official_url replaced with the dedicated article |
| `dm-copyjob-scd2` | cdc-copy-job "SCD Type 2 (Preview)" versus tracker Sept 2026 GA | public-preview, both sources cited |
| `dm-copyjob-custom-capture-names` | cdc-copy-job limitation "only the default capture instance is supported" (re-confirmed) versus tracker GA and the Azure SQL tutorial | stays blocked until the limitation text is corrected |
| `dm-mirror-sharepoint-list` | specific article (2026-08-27) has no preview wording; mirroring overview link text still "(preview)" | ga |
| `dm-mirror-views-snowflake` | extended-capabilities-views "now generally available"; the extended-capabilities overview contradicts itself | ga |
| `analytics-lakehouse-maintenance-activity` | tracker GA and activity article (silent) versus lakehouse-table-maintenance (2026-08-04) "(Preview)" | blocked / unconfirmed |
| `analytics-spark-runtime-2-0` | Learn runtime-2-0 (2026-12-05) and tracker both say Spark 4.1 (matrix said 4.1.1); article says default, Sept tracker said opt-in | ga; version corrected to Spark 4.1 |
| `analytics-spark-custom-live-pools` | runtime-2-0 "available in preview for Runtime 2.0 workloads" versus tracker Sept 2026 GA and an unbannered overview | ga overall; preview for Runtime 2.0 workloads (operator decision 2026-12-05, per-scope, one row) |
| `analytics-spark-delegated-live-pool-management` | tracker Preview versus custom-live-pools-configure (no separate delegation setting) | public-preview; do not instruct users to enable a delegation switch |
| `analytics-spark-nee-json-acceleration` | native-execution-engine-overview now lists JSON among supported formats; no stage label | public-preview (tracker) |
| `analytics-warehouse-dropped-warehouse-recovery` | tracker "Workspace Administrators" versus item-recovery (2026-11-18): Contributor and above recover, Admin permanently deletes | ga; role corrected, official_url moved to item-recovery |
| `intel-eventhouse-update-policies-accelerated-shortcuts` | tracker lists both Preview and GA rows | two scopes: referencing accelerated external tables is GA, using one as the trigger source is preview (`analytics-lakehouse-update-policies-accelerated-shortcuts`) |
| `ops-connection-authentication-allowlist`, `ops-connection-tenant-allowlist` | short links resolve to "Data connection policies (preview)" ("This feature is in preview") versus matrix GA | public-preview |
| `ops-cloud-connection-admin-apis` | tracker GA (Sept 2026) | ga; kept separate from the blocked umbrella `ops-fabric-admin-apis` (workspace/item/user discovery APIs, tracker preview) |
| `ops-workspace-ip-firewall` | no stage label in the set-up, inbound-protection or tenant-settings articles; tracker silent; earlier "(preview)" label gone | blocked / unconfirmed |
| `ops-file-level-git-commit` | granular-compare: "File-level commit is currently in preview"; tracker Preview | public-preview confirmed |
| `intel-business-events-publish-notebook-udf` | notebookutils-business-events documents `notebookutils.businessEvents.publish(...)` (no stage banner) | ga; the earlier "no official API" statement was wrong |
| `analytics-pbi-copilot-retirement` | Learn Transition from standalone Power BI Copilot: retired January 15, 2027; monthly update says "end of January 2027" | date set to 2027-01-15 |

**Rows added** (457 total): `ops-capacity-overage` (GA; email notifications preview; 25% default threshold, billed at 3 times the pay-as-you-go rate) and `analytics-pbi-scorecard-hierarchies-heatmap-retired` (retired 2026-04-15).

**Renames and URL repairs.** `dm-synapse-ai-migration-skills` official_url (404) is now `https://learn.microsoft.com/fabric/fundamentals/skills-for-fabric-overview`; `dm-pipelines-mcp` now points at the repository linked from the release tracker, `https://github.com/microsoft/DataFactory.MCP` (the earlier `fabric-data-factory-mcp` URL returned 404); `dm-copyjob-cdc-bigquery` and `analytics-warehouse-dropped-warehouse-recovery` moved to their specific articles; the AI Auto-Description row now notes the Learn name "AI Auto-Summary".

**Authoring disposition.** Every row now carries `authoring_disposition` (see `metadata.authoring_disposition_enum`). `gap` and `action` keep their Item 1 baseline meaning; the final state is the disposition. `execution_evidence` is `not-executed-in-fabric` on every row: no cloud tests were approved or run.

**Official URL liveness (2026-12-05).** 338 of 338 unique official URLs returned HTTP 200 (curl -L, paced). The first sweep produced transient `000` connection failures for part of the list; every one was retried individually and returned 200. The microsoft.com capacity-estimator URL returns 403 to a bare curl (bot filtering, even for the site root) and 200 with a browser User-Agent. The only 404s were the stale Data Factory MCP repository URL, now replaced, and the 404 skills-for-fabric-overview URL, now fixed; both replacements and the three other changed URLs were spot-checked.

**Not re-verified by Item 10** (so their `verified_on` stays 2026-12-04): all rows not named above, whose stage was read by the Item 1 lanes; the Terraform provider, Extensibility Toolkit, scalar UDF and external data sharing conflicts were not re-read; the BYOK-capacity half of Eventhouse CMK; the Snowflake mirroring "1000-table cap" (not found in the 2026-12-05 article text). Roadmap (roadmap.fabric.microsoft.com) is a JavaScript shell and was not used as evidence. The published GitHub Pages URLs were not re-fetched.

## Safe-sharing addition (2026-12-14)

PRP `fabric-governance-safe-sharing` (Item 1) added operations group `09-safe-public-sharing` and two rows, and raised `metadata.cutoff` and `metadata.verified_on` from 2026-12-05 to 2026-12-14. The two new rows carry `verified_on: 2026-12-14`; **every earlier row keeps the `verified_on` it already had** (2026-12-04 or 2026-12-05). The raise only lifts the ceiling that the date check enforces; it is not a re-verification of older rows.

| Row | Availability | Basis |
|---|---|---|
| `ops-publish-to-web-embed-code-governance` | ga | Publish to web is GA: the Microsoft Learn article for Publish to web, read 2026-12-14, carries no preview notice (no operator confirmation was involved). The embed-code management article carries no stage banner and is treated as part of that GA feature; no separate row was made for it. |
| `ops-pre-publish-model-review` | ga | Reviews behaviour of the GA Publish to web feature (the whole model is queryable). The scanner is this repository's tool and has no Fabric stage. |

Counts after the addition, recounted by script from the matrix (not incremented by hand): **459 rows**; ga 250; public-preview 191; unconfirmed 10; deprecated 4; roadmap 2; retired 2; action add 279; gap missing 270; workload Admin 40 and Security 28; authoring disposition authored-demo-bundle 439; operations demo groups 9. The count tables earlier on this page are the 2026-12-05 baseline and are not rewritten. Neither new row is executed in Fabric.

## Source-universe walk (2026-12-15)

PRP `capability-matrix-enumeration` (issue #185) finished walking the Microsoft Learn sections that the earlier passes had left `partial`. Four research lanes walked each section to its leaf articles, and the results were applied to the matrix one lane at a time, with the coverage and demo contracts run after each. **Nothing was executed in Fabric**, and no tenant, capacity or cloud resource was touched: this is reading and bookkeeping only.

### How the child lists were established

The earlier passes could not see a table of contents, so they followed links from landing pages. This pass found that each docset's `toc.json` (for example `https://learn.microsoft.com/en-us/fabric/security/toc.json`) can be fetched with a plain HTTP request, although the Learn documentation tool refuses it. The table of contents is therefore the child list for every section marked enumerated below; where a group of articles has no table of contents of its own, the section's `read` note in the matrix says so.

How the leaf pages were read differs by lane, and the difference matters for confidence:

- **Governance, security and OneLake; administration and DevOps:** each leaf article was fetched in full and read.
- **Data Factory, databases, Data Engineering and Warehouse; Real-Time Intelligence, data agents, MCP and Apps:** the leaf pages (about 1,320 and 292 respectively) were downloaded in full and parsed by script for title, stage banner and retirement wording. They were not read line by line. That is enough to account for every leaf and to catch a stage label, but not to vouch for limitations stated only in body text.
- **Per-source connector pages (249):** not opened one by one; the matrix does not row connectors per source, and `connector-overview` is the single account for them.

### Section status after the walk

| Section | Before | After | What remains open |
|---|---|---|---|
| Official monthly summaries | partial | **partial** | Blog feature summaries not fetchable on 2026-12-15: every request to the three public hosts returned HTTP 403 Forbidden through WebFetch. Attempts: `https://blog.fabric.microsoft.com/en-us/blog/category/monthly-update` and the same with a trailing slash (403, 403); `https://blog.fabric.microsoft.com/en/blog/fabric-january-2026-feature-summary` and /en-us/blog/fabric-january-2026-feature-summary (403, 403); … |
| Published GitHub Pages site (source vs site comparison) | partial | **partial** | Out of scope for enumeration by decision (PRP capability-matrix-enumeration, clarification 2): this is a check of the published site against the repo, not a source of capabilities, so it stays partial. Content was compared for about a dozen pages; for the rest only the HTTP status was checked. |
| Data Factory, connectors, migration | partial | **enumerated** | none |
| Databases and mirroring | partial | **enumerated** | none |
| Fabric Apps | partial | **enumerated** | none |
| Data Engineering (Spark, Lakehouse, notebooks, environments) | partial | **enumerated** | none |
| Data Warehouse and SQL analytics endpoint | partial | **enumerated** | none |
| OneLake (analytics-facing: shortcuts, Iceberg, table APIs, tiers, access) | partial | **enumerated** | none. Storage tiers and item-size reporting are not linked from the overview; their rows (analytics-onelake-storage-tiers-lifecycle, analytics-onelake-item-size-reporting) come from earlier passes. The recover-deleted-files article (onelake/soft-delete) is linked from onelake-disaster-recovery and is a how-to under the new soft-delete row. |
| RTI: Activator | partial | **enumerated** | none |
| RTI: Real-Time Dashboards | partial | **enumerated** | none |
| RTI: Maps | partial | **enumerated** | none |
| RTI: Eventhouse (incl. vector search) | partial | **enumerated** | none |
| Data agents | partial | **enumerated** | none |
| Fabric MCP | partial | **enumerated** | none |
| Domains, endorsement, tags, metadata scanning, protection policies, DLP, Fabric policies | partial | **enumerated** | none. Protection policies stage is now sourced: the create article names the portal page Protection policies (preview) and the Purview article is titled Get started with protection policies (preview); the Fabric overview is silent (see conflicts). |
| External data sharing | partial | **enumerated** | none for enumeration. The stage is still in conflict (the articles carry no label; the tenant settings index calls the accept setting a preview feature), so ops-external-data-sharing stays unconfirmed; see the audit's 2026-12-15 section. |
| OneLake security | partial | **enumerated** | none. Round 2 opened the three leaves round 1 had classified from link text: table-column-row-security (no stage label; concept page, row ops-onelake-security-rls-cls stays ga), row-level-security-syntax (no stage label; syntax reference, not a capability) and onelake-security-integrations-external-engines (title and body say preview; confirms ops-onelake-security-authorized-third-party-engines public-preview; it … |
| Administration (SKUs, regions, trial, roles, permissions, Power BI admin items) | partial | **enumerated** | none. Pricing tables and per-region feature lists stay excluded. Applicability to Fabric F SKUs is not stated in the Premium-era articles for automatic aggregations, backup and restore and BYOK; the rows say so and the owner should confirm before any demo. |
| Networking and security (Private Link, MPE, OAP, TWA, CMK, workspace identity, conditional access) | partial | **enumerated** | none for enumeration. Stage questions that remain are recorded under conflicts (data connection rules portal label, Fabric Maps OAP, Eventhouse BYOK left to lane 4), not unread pages. |
| DevOps (Git, deployment pipelines, variable libraries, fabric-cicd, REST, CLI, Terraform, toolkit, UDF) | partial | **enumerated** | none. Note ops-fabric-admin-apis stays unconfirmed by design: Admin API stages vary per method and method lists are excluded; the Terraform provider, scalar UDF and Extensibility Toolkit stage questions are in conflicts and corrections below. |

Totals now: 33 enumerated, 2 enumerated with a stated qualifier, 2 partial, 1 not enumerated. The full `read` and `open` text for each section is in `metadata.source_universe`; the table above truncates long notes.

The two sections that stay partial, and why:

- **Official monthly summaries:** the Learn pages were read, but the monthly feature-summary blog posts were not. Every request to `blog.fabric.microsoft.com`, `community.fabric.microsoft.com` and `powerbi.microsoft.com/blog` returned HTTP 403 on 2026-12-15. The URLs tried are in the section's `open` note.
- **Published GitHub Pages site:** out of scope by decision. It is a check of the published site against the repo, not a source of capabilities.

The Fabric roadmap stays not enumerated by decision: roadmap entries are not proof of availability.

### Counts after the walk

Recounted by script from the matrix, not incremented by hand: **561 rows** (459 before, 102 added). Availability: deprecated 5; ga 305; public-preview 232; retired 3; roadmap 1; unconfirmed 15. Action: add 354; blocked 15; retain 26; roadmap 1; update 165. Gap: incomplete 136; incorrect 18; missing 350; none 31; stale-status 26. Authoring disposition: authored-demo-bundle 437; authored-feature-page 4; blocked-no-demo 15; no-demo-by-design 104; roadmap-isolated 1. Exclusions recorded: 77. The count tables earlier on this page are the 2026-12-05 baseline and are not rewritten.

New rows by workload:

| Workload | Rows before | Added | Rows now |
|---|---|---|---|
| Admin | 40 | 7 | 47 |
| Apps | 3 | 4 | 7 |
| Data Engineering | 46 | 16 | 62 |
| Data Factory | 61 | 14 | 75 |
| Data Science | 20 | 8 | 28 |
| Data Warehouse | 33 | 5 | 38 |
| Databases | 14 | 5 | 19 |
| IQ | 22 | 1 | 23 |
| Industry | 9 | 0 | 9 |
| Mirroring | 24 | 4 | 28 |
| OneLake | 31 | 4 | 35 |
| Platform/DevOps | 23 | 2 | 25 |
| Power BI | 40 | 9 | 49 |
| RTI | 65 | 14 | 79 |
| Security | 28 | 9 | 37 |

None of the 102 new rows had a demo group or walkthrough. 79 had no repo page at all; their decisions are in [the ownership map](fabric-capability-ownership.md#rows-without-an-owning-page-2026-12-15-walk); the other 23 name a repo page that mentions the capability or already covers it. New rows marked `ga` take that stage from the absence of a preview label on the specific article, which is lower confidence than an explicit statement.

### Stage corrections applied to existing rows

| Row | Change | Evidence (read 2026-12-15) |
|---|---|---|
| `dm-database-hub-telemetry-adx` | ga → public-preview | Row official_url article H1 reads "Query performance monitoring telemetry (preview)"; the prerequisite article database/hub/add-sql is titled "Enable performance monitoring for Microsoft SQL (preview)". See the Database Hub conflict for the overview page wording. |
| `intel-data-agent-foundry-service` | public-preview → deprecated | Article says the integration is retiring and "Starting November 6, 2026, it won't be supported", pointing to Fabric IQ. That date precedes 2026-12-15, so retired is also arguable; title still says (preview). Maintainers choose deprecated or retired. |
| `intel-eventhouse-azure-monitor-ingestion` | public-preview → retired | Article: "The preview feature described in this article retires on September 1, 2026"; Fabric eventhouse DCR destinations unsupported after that date. Replacement is Mirror Azure Monitor (preview). |
| `analytics-pbi-desktop-for-apps` | roadmap → public-preview | Fabric Apps article title: 'Create Fabric apps with Power BI Desktop for Apps (preview)'; it links 'Set up Power BI Desktop for Apps (preview)', 'Create and edit a Fabric app (preview)', 'Publish a Fabric app and manage access (preview)'. A published article with a preview label contradicts roadmap. Row belongs to the … |
| `ops-workspace-cmk-eventhouse-and-byok` | unconfirmed → public-preview | Considerations and limitations: You can turn on CMK for workspaces hosted in BYOK capacities. The same or separate keys can be used to protect both items in a CMK-enabled workspace and semantic models residing on the BYOK capacity. (preview). Narrow the row title to the BYOK-capacity half, set action update, and move the … |

Consequences applied with them: `intel-data-agent-foundry-service` and `intel-eventhouse-azure-monitor-ingestion` left their demo groups, and their walkthroughs now carry a retirement note instead of runnable steps; `dm-database-hub-telemetry-adx` is relabelled preview in its walkthrough; `ops-workspace-cmk-eventhouse-and-byok` now covers only the BYOK-capacity half, with the Eventhouse half in the new GA row `ops-workspace-cmk-eventhouse`; `analytics-pbi-desktop-for-apps` is no longer roadmap-only. Three rows also had their official URL repointed to the more specific article, and three had a dated note appended to `restrictions` (including the Snowflake 1,000-table limit on `dm-mirror-snowflake`).

Proposed corrections that were **not** applied:

| Row | Proposed | Why not |
|---|---|---|
| `ops-workspace-ip-firewall` | unconfirmed → ga | The only basis is that the articles carry no label, which is the evidence the row was blocked on. No official source states a stage, so the row stays unconfirmed and blocked; the re-read is recorded in its `action_reason`. |
| `ops-extensibility-toolkit` | unconfirmed → ga | The only basis is that the articles carry no label, which is the evidence the row was blocked on. No official source states a stage, so the row stays unconfirmed and blocked; the re-read is recorded in its `action_reason`. |
| `intel-data-agent-alm-git-deployment` | ga -> public-preview | Lane 2 proposed ga -> public-preview, quoting 'Source control for Fabric data agents is currently in preview'. The live article (data-science/data-agent-source-control, read 2026-12-15) has no such sentence: its only preview wording is 'Bulk synchronization via batch APIs (preview)'. Row stays ga; the batch-API preview is noted in restrictions. |

### The six re-verification conflicts from issue #185

| Topic | Row | Outcome | Basis (read 2026-12-15) |
|---|---|---|---|
| Terraform provider | `ops-terraform-provider` | Recorded conflict, row stays unconfirmed | The current Learn articles (cicd overview, best practices, REST articles) carry no stage label. The only explicit stage statement is a 2024 release-plan entry saying public preview, and that page now returns a JavaScript shell that could not be re-read. |
| Extensibility Toolkit | `ops-extensibility-toolkit` | Recorded conflict, row stays unconfirmed | The overview has no stage banner and calls the toolkit the modern evolution of the Workload Development Kit. The workspace-level additional-workloads setting is still labelled preview. No Learn page supports the repo's 'GA March 2026' wording. |
| Warehouse scalar UDFs | `analytics-warehouse-scalar-udfs` | Recorded conflict, row stays unconfirmed | The release tracker says scalar UDFs are a preview feature. develop-scalar-functions, how-to-inline-udf and the T-SQL CREATE FUNCTION reference carry no label; only external UDFs are labelled preview there. |
| External data sharing | `ops-external-data-sharing` | Recorded conflict, row stays unconfirmed | The overview and enable articles carry no label, while the tenant settings index still describes the accept setting with 'the security limitations of this preview feature'. |
| Eventhouse customer-managed keys, BYOK half | `ops-workspace-cmk-eventhouse-and-byok` | Corrected and split | The Eventhouse encryption article is no longer titled preview and the tracker says GA, so the Eventhouse half is the new GA row ops-workspace-cmk-eventhouse. The workspace CMK article marks CMK in BYOK-capacity workspaces '(preview)', so this row is now public-preview and covers that half only. |
| Snowflake 1,000-table cap | `dm-mirror-snowflake` | Corrected | The limit is still stated, on mirroring/snowflake-limitations and not on mirroring/snowflake. The row's restrictions now say so. |

### Conflicts recorded by the walk (26)

Where two official sources disagree, or a preview label sits inside an otherwise unlabelled article, the walk recorded the conflict and did not pick a side. The sources and exact wording for each are in `validation/capability-matrix-walk-2026-12-15/conflicts.yaml` (the per-lane source tables are in the same folder); the recommendation column is what the lane proposed, not a decision. The decisions were added on 2026-12-17: see [Matrix follow-ups](#matrix-follow-ups-2026-12-17).

| Topic | Lane recommendation |
|---|---|
| Database Hub stage: overview says GA, monitoring and telemetry articles say preview | Keep dm-database-hub as ga on the overview wording but flag in its gap_detail; apply the dm-database-hub-telemetry-adx correction. Ask the doc owners which label is current before any demo is labelled. |
| Mirroring extended capabilities: are views GA or preview | dm-mirror-views-snowflake stays ga (two of three statements); record the inconsistent note in the row. No change made. |
| Mirrored catalog and Azure Monitor items: tracker says preview, articles carry no label | Keep public-preview (the tracker names the stage; the articles are silent) and treat Dremio as the one with a contrary signal (get-started table implies GA). Do not flip without a dated GA announcement. |
| Mirrored SharePoint List stage | dm-mirror-sharepoint-list already records ga with this lag noted; leave as is and re-check when the get-started table changes. |
| Copy job CDC for Azure SQL Database: sibling articles disagree | dm-copyjob-cdc-azure-sql-sqlserver is ga against cdc-copy-job; split the row by source (Azure SQL DB preview per its own article) or confirm the stage with the doc owner. |
| Apache Airflow workspace identity stage | Split workspace-identity authentication out of dm-airflow-fabric-item-operators as preview, or keep ga and add the limitation text. |
| Rows marked public-preview whose specific article has no preview wording | These rows take their stage from the release tracker. Leave unchanged; per the rule that Learn labels win, flag for a tracker recheck rather than editing now. |
| Job concurrency and queue monitoring: TOC label versus article | Keep ga (the article wins over the TOC) and re-check at the next pass. |
| Lakehouse maintenance activity (carried over) | The unconfirmed row can likely move to ga on the article alone, but the earlier lane found tracker wording that said preview; leave blocked until that is re-read. |
| Fabric Maps tile sets stage | Do not choose. Keep core row GA and add a restrictions note that tile sets and scheduled refresh are labelled preview on their own article. |
| Fabric Apps stage | Do not choose. Keep dm-apps-* public-preview and the four new dm-apps rows unconfirmed/blocked until the tracker is re-checked; the Learn-label rule alone would say GA for the unlabelled articles but sub-features are individually labelled preview. |
| Data agent Purview and semantic model features inside a GA article | Keep core GA; the preview sub-features are covered by intel-data-agent-semantic-model-config-templates. |
| Fabric Maps ontology layers inside a GA core row | Keep the new preview row intel-maps-ontology-layers and remove ontology from the GA row title when the patch is applied. |
| Data agent topics and NL2SQL stage | Do not choose. The grouped row mixes GA (topics, NL2SQL on standard runtime) and preview (templates, datetime awareness, graph source); consider splitting. |
| Data agent Copilot Studio pages | Keep the GA row (newer article); the old page is still in the TOC with a preview title. |
| Fabric Foundry integration pages | Already handled by the foundry-service correction and the Fabric IQ row; the observability article is mapped to intel-data-agent-foundry-service. |
| Foundry knowledge source stage for OneLake files | Keep analytics-onelake-foundry-knowledge-source unconfirmed/blocked until the Azure AI Search OneLake indexer article (search-how-to-index-onelake-files) is read for its own label. |
| Protection policies stage | Existing availability public-preview is supported by two preview-labelled sources; no correction. Residual: no Fabric-article banner, so a GA entry in What's New would supersede it. |
| Workspace IP firewall rules stage (resolved in round 2, see corrections) | Apply the ga correction (see corrections). |
| Outbound access protection data connection rules stage | Keep ops-oap-data-connection-rules ga (title and overview unlabelled) but flag the portal UI label for a Learn or What's New check. |
| Fabric Maps workspace OAP stage | No change; the grouped Maps row stays public-preview. The per-feature split is for the RTI lane. |
| External data sharing stage (recorded only; verdict is lane 4) | No change to ops-external-data-sharing from this lane; lane 4 owns the verdict against the tenant-setting text. |
| Terraform provider for Microsoft Fabric stage | record as an unresolved conflict: the three current Learn articles have no label, the only explicit stage statement is a stale 2024 release-plan entry that could not be re-read, so keep ops-terraform-provider unconfirmed and blocked. If the matrix owner … |
| Warehouse scalar UDF stage | record as an unresolved conflict: the release tracker says preview while all three specific articles are unlabeled and the T-SQL reference labels only external UDFs as preview. Keep analytics-warehouse-scalar-udfs unconfirmed and blocked. Separate finding … |
| External data sharing stage | record as an unresolved conflict: two feature articles say nothing about a stage while the consumer-side tenant setting text says preview. Keep ops-external-data-sharing unconfirmed and blocked. |
| Power BI Premium feature list stage labels versus matrix rows | Do not correct the rows: the feature list is a summary table whose preview marks look stale against the specific articles. Record as a conflict between two official sources; the matrix owner can ask for the Direct Lake and VNet gateway stage to be re-checked … |

### Blocked rows on 2026-12-15 (15)

Three of these were settled on 2026-12-17 (`dm-copyjob-custom-capture-names`, `analytics-lakehouse-maintenance-activity`, `analytics-warehouse-scalar-udfs`), which leaves 12.

All have availability `unconfirmed`, action `blocked` and no demo group: `dm-copyjob-custom-capture-names`, `analytics-lakehouse-maintenance-activity`, `analytics-warehouse-scalar-udfs`, `intel-ds-ai-functions-notebooks`, `ops-workspace-ip-firewall`, `ops-terraform-provider`, `ops-fabric-admin-apis`, `ops-extensibility-toolkit`, `ops-external-data-sharing`, `dm-apps-fabric-iq-connector`, `dm-apps-deploy-git-github-actions-lifecycle`, `dm-apps-ai-agent-authoring-and-templates`, `dm-apps-monitoring-app-metrics`, `analytics-onelake-foundry-knowledge-source`, `analytics-pbi-mobile-fabric-apps`. The earlier "Blocked and conflicting rows" table is the 2026-12-05 baseline; `ops-workspace-cmk-eventhouse-and-byok` has left it.

### What this walk did not do

- **Older rows were not re-verified.** Only new rows and rows named above carry `verified_on: 2026-12-15`. Raising `metadata.cutoff` lifts the ceiling the date check enforces; it is not a re-read of the other rows.
- **Sections that were already enumerated were not re-walked.** 7 of them still have an `open` note saying that some sub-articles were not fetched or were read from an index or excerpt: Real-Time Intelligence: Eventstream sources; RTI: Eventstream destinations and processing; Data Science / AI: ML lifecycle, AutoML, endpoints, Data Wrangler; Industry solutions; OneLake catalog (Explore, Govern, Secure); Capacity operations (surge, on-demand billing, metrics, chargeback); Monitoring (Monitor hub, capacity metrics, workspace monitoring, audit logs, OneLake diagnostics). Those notes were closed on 2026-12-17, see [Matrix follow-ups](#matrix-follow-ups-2026-12-17).
- **A live stage check was run on the 115 rows dated 2026-12-15**, by script against each row's official URL. 112 matched. The three flags are known mixed pages: `dm-copilot-pipelines` (the page labels only the Dataflow Gen2 experience preview), `dm-mirror-automatic-reseed` (only the user-assigned managed identity part is preview) and `intel-data-agent-alm-git-deployment` (preview wording on the concept page belongs to other sub-features).
- **No repo page was written or corrected for the new rows.** Feature pages that contradict the matrix are listed, not edited, apart from the three walkthroughs named above.


## Matrix follow-ups (2026-12-17)

PRP `capability-matrix-followups` (issue #235) closed the loose ends of the 2026-12-15 walk: it read the 2026 monthly feature summaries and the sub-articles that were still unread, decided the recorded conflicts, and gave every gap row a decision. Nothing was run in Fabric.

Two rules decided the stages. Microsoft Learn wins over the blog. Where two Learn pages disagree, an article edited after a GA entry appeared in the release tracker wins over that entry, and an article last edited before it loses to it.

### Counts now

Recounted by script: **579 rows** (561 before, 18 added). Availability: deprecated 6; ga 312; public-preview 245; retired 3; roadmap 1; unconfirmed 12. Action: add 332; blocked 12; retain 86; roadmap 1; update 148. Gap: incomplete 115; incorrect 18; missing 324; none 91; stale-status 31. Authoring disposition: authored-demo-bundle 437; authored-feature-page 62; blocked-no-demo 12; no-demo-by-design 67; roadmap-isolated 1.

### Rows whose stage changed

| Row | Was | Now | Source (read 2026-12-17) |
|---|---|---|---|
| `dm-copyjob-cdc-snowflake` | public preview | GA | Release tracker, September 2026 GA entry. The article title still says (Preview) and was last edited on 2026-09-10 |
| `dm-copyjob-scd2` | public preview | GA | Release tracker, September 2026 GA entry. The article still says preview and was last edited on 2026-09-10 |
| `dm-copyjob-custom-capture-names` | unconfirmed | GA | Release tracker, September 2026 GA entry, and the Azure SQL Database CDC article (2026-10-27) |
| `analytics-lakehouse-maintenance-activity` | unconfirmed | GA | Release tracker, September 2026 GA entry. The (Preview) text in the table maintenance article was last edited on 2026-09-09 |
| `analytics-warehouse-scalar-udfs` | unconfirmed | public preview | Release tracker preview table; Fabric July and September 2026 feature summaries. The T-SQL articles state no stage |
| `intel-data-agent-topics-nl2sql-rows` | public preview | GA | Data agent runtime article (2026-12-11) and the release tracker, December 2026. The preview-runtime features stay in their own preview row |
| `ops-capacity-metrics-on-demand-compute-pages` | GA | public preview | The page's own article, titled (preview) (2026-11-06). The Spark pages are a separate ga row |

The monthly summaries named a different stage for 24 rows. 5 of those rows are in the table above. The other 19 kept their stage, and each has a `Stage recheck 2026-12-17` note in its `restrictions`.

### Rows added

| Row | Stage | Where it came from |
|---|---|---|
| `ops-fabric-vscode-extension-item-definitions` | GA | Found in the Fabric February 2026 feature summary. The Data Engineering extension is a separate row (analytics-spark-vscode-extension). |
| `dm-copyjob-sap-abap-addon` | public preview | Found in the Fabric June 2026 feature summary; the Learn article states no stage, so the stage comes from the post. It differs from the SAP Datasphere outbound source. |
| `analytics-spark-operations-skill` | public preview | Found in the Fabric July 2026 feature summary; the Learn article states no stage, so the stage comes from the post. Warehouse and Eventhouse skills already have their own rows. |
| `analytics-lakehouse-table-health-check` | GA | Found in the Fabric July 2026 feature summary; the Learn article states no stage, so the stage comes from the post. |
| `analytics-spark-mlv-file-data-ingestion` | public preview | Found in the Fabric November 2026 feature summary; the Learn article states no stage, so the stage comes from the post. |
| `intel-eventhouse-smart-query-acceleration` | public preview | Found in the Fabric November 2026 feature summary as Smart Query Acceleration; the Learn article says public preview. The query acceleration policy itself is intel-eventhouse-query-acceleration-onelake-shortcuts. |
| `analytics-pbi-desktop-bridge` | public preview | Found in the Power BI monthly feature summaries as 'New Desktop Bridge (Preview)'. analytics-pbi-agentic-authoring-skills uses the bridge but does not cover it. |
| `intel-eventstream-schema-aware-eventstreams` | public preview | Found when the unread sub-articles were read on 2026-12-17; no row covered it. |
| `intel-eventstream-event-hubs-shortcuts` | public preview | Found when the unread sub-articles were read on 2026-12-17; no row covered it. |
| `ops-block-unblock-fabric-apps` | public preview | Found when the unread sub-articles were read on 2026-12-17; no row covered it. |
| `ops-copilot-credits-workspaces` | public preview | Found when the unread sub-articles were read on 2026-12-17; no row covered it. |
| `intel-ds-data-wrangler-ai-functions` | public preview | Found when the unread sub-articles were read on 2026-12-17; no row covered it. Data Wrangler itself is ga (intel-ds-data-wrangler). |
| `intel-ds-ml-experiments-models-monitoring` | public preview | Found when the unread sub-articles were read on 2026-12-17; no row covered it. |
| `intel-ds-semantic-link-spark-connector` | deprecated | Found when the unread sub-articles were read on 2026-12-17; no row covered it. |
| `intel-data-agent-foundry-observability` | public preview | Found when the unread sub-articles were read on 2026-12-17; no row covered it. It was mapped to the deprecated Foundry integration row, which it does not depend on. |
| `dm-copyjob-cdc-azure-sql-database` | public preview | Split from dm-copyjob-cdc-azure-sql-sqlserver. |
| `dm-airflow-workspace-identity-auth` | public preview | Split from dm-airflow-fabric-item-operators. |
| `ops-capacity-metrics-on-demand-compute-spark-pages` | GA | Split from ops-capacity-metrics-on-demand-compute-pages. |

Five candidates from the monthly summaries did not get a row: the Python SDK for the REST APIs, warehouse statistics refresh, Activator dynamic thresholds, the Viva Insights connector and Power BI Desktop version history. Their lines in `validation/capability-matrix-walk-2026-12-17/monthly-summaries.md` name the covering row or exclusion. "Fabric Spark Workspace Monitoring (Preview)" stays under `ops-workspace-monitoring`.

### Conflicts

`validation/capability-matrix-walk-2026-12-15/conflicts.yaml` now has 40 entries: the 26 from the walk and 14 new ones. Every entry has a `decision`. 30 are settled and 10 stay open:

- Mirrored catalog and Azure Monitor items: tracker says preview, articles carry no label: `dm-mirror-dremio-catalog`, `dm-mirror-aws-glue`, `dm-mirror-google-lakehouse-catalog`
- Fabric Apps stage: `dm-apps-fabric-iq-connector`, `dm-apps-deploy-git-github-actions-lifecycle`, `dm-apps-ai-agent-authoring-and-templates`, `dm-apps-monitoring-app-metrics`, `analytics-pbi-mobile-fabric-apps`
- Foundry knowledge source stage for OneLake files: `analytics-onelake-foundry-knowledge-source`
- Workspace IP firewall rules stage (resolved in round 2, see corrections): `ops-workspace-ip-firewall`
- Outbound access protection data connection rules stage: `ops-oap-data-connection-rules` (stays ga)
- External data sharing stage (recorded only; verdict is lane 4): `ops-external-data-sharing`
- Terraform provider for Microsoft Fabric stage: `ops-terraform-provider`
- External data sharing stage: `ops-external-data-sharing`
- AI functions in notebooks: overview without a stage against the AI release status page: `intel-ds-ai-functions-notebooks`
- Extensibility Toolkit: Fabric March 2026 feature summary against Learn: `ops-extensibility-toolkit`

### Sources read

- Monthly summaries: 20 posts read by heading in a browser (9 Fabric, 11 Power BI, 746 headings). No post was found for Fabric May, October and December or Power BI January 2026. The section moved from partial to enumerated. Post bodies were not read.
- Unread sub-articles: 224 more articles across seven sections were fetched and scanned by script for title, date and stage label. What was left out is in each section's `open` note. The sections are the ones named under [What this walk did not do](#what-this-walk-did-not-do).

### Gap rows

142 rows have no demo group: 80 are covered by a page, 13 are proposed for a demo group and 49 get neither, each with its reason. See [the decision table](fabric-capability-ownership.md#decision-for-every-gap-row-2026-12-17). Pages whose stage text still disagrees with the matrix are listed in `validation/capability-matrix-walk-2026-12-17/follow-up-issues.md`.

## SAP paths recheck (2026-12-18)

PRP `sap-to-fabric-migration` (issue #257, Item 5) checked every SAP extraction path and DirectQuery to SAP HANA on Microsoft Learn on 2026-12-18. Nothing was run in Fabric. The Fabric release plan could not be read by a fetch, so it was not checked. The matrix cutoff moved from 2026-12-17 to 2026-12-18 so the new `verified_on` dates are valid.

Rule used: a Learn page that states a release state sets the stage. Where Learn states none, the row is `unconfirmed` with action `blocked` and the stage is not guessed from a missing preview marker. Existing rows keep their stage unless something contradicts it.

Counts now: **587 rows** (579 before, 8 added). Availability: deprecated 6; ga 315; public-preview 245; retired 3; roadmap 1; unconfirmed 17. Action: add 335; blocked 17; retain 86; roadmap 1; update 148. Gap: incomplete 115; incorrect 18; missing 332; none 91; stale-status 31. Authoring disposition: authored-demo-bundle 437; authored-feature-page 62; blocked-no-demo 17; no-demo-by-design 70; roadmap-isolated 1.

### Rows added

| Row | Stage | Source read 2026-12-18 |
|---|---|---|
| `dm-connector-sap-hana-dataflow` | GA | Power Query SAP HANA connector article (2026-12-02): "Release state: General availability" |
| `dm-connector-sap-bw-dataflow` | GA | Power Query SAP BW Application Server and Message Server articles (2026-12-02): "Release state: General availability" |
| `analytics-pbi-directquery-sap-hana` | GA | Same Power Query SAP HANA article for the stage; the limits (one view per report in multidimensional mode, no calculated columns or relationships there, parent-child hierarchies not visible, variables fixed after publishing, non-additive measures in relational mode, no TLS in relational mode) come from the DirectQuery article (2025-11-11), which states no stage |
| `dm-connector-sap-hana-pipeline-copyjob` | unconfirmed | Fabric SAP HANA connector article (2026-06-25) states no stage |
| `dm-connector-sap-table` | unconfirmed | Fabric SAP Table Application Server article (2026-06-02) states no stage |
| `dm-connector-sap-bw-open-hub` | unconfirmed | Fabric SAP BW Open Hub Application Server article (2026-05-22) states no stage; Copy job is full load only |
| `dm-open-mirroring-sap-partners` | unconfirmed | Open mirroring partners page (2026-12-04) lists eight SAP-capable products with no stage |
| `dm-sap-datasphere-outbound-shortcuts` | unconfirmed | Extract SAP data article (2026-11-29) has no stage labels; it cites SAP Note 3255746 on ODP, and the matrix gives no legal reading of it |

The Fabric connector overview (2026-11-25) shows no preview marker on any SAP row, but it also states no stage, so it is not used to set one.

### Rows rechecked

All six keep their stage and take `verified_on` 2026-12-18 and a note in `gap_detail`. None of the Learn pages below states a stage.

| Row | Stage | Where the stage comes from |
|---|---|---|
| `dm-copyjob-cdc-sap-datasphere` | GA | Kept from the 2026-12-04 pass; no stage-stating source is recorded for it |
| `dm-copyjob-auto-partitioning` | public preview | Copy job overview marks auto-partitioning as preview |
| `dm-mirror-sap-datasphere` | GA | Mirroring overview (2026-12-02): the SAP row has no (preview) marker while other rows do |
| `intel-eventstream-sources-kafka-cloud-streams` | GA | Source list has no preview label |
| `intel-eventstream-source-sap-datasphere` | GA | Source list has no preview label |
| `dm-copyjob-sap-abap-addon` | public preview | June 2026 feature summary post; nothing on Learn contradicts it |

## Demo groups for 13 rows (2026-12-19)

PRP `capability-demo-groups` (issues #249 to #252) built four demo groups for 13 rows that the decision table had marked `demo group`: `data-movement/09-event-triggers-schema-checks`, `analytics/09-warehouse-security-openrowset-search`, `operations/10-recovery-windows` and `analytics/10-table-health-mlv-files-hot-cache`. Each lane re-read its Microsoft Learn articles on 2026-12-19, so the 13 rows take `verified_on` 2026-12-19 and the matrix cutoff moved from 2026-12-18 to 2026-12-19. **No stage changed.** Nothing was run in Fabric: the groups are local simulations and each one carries a "What Microsoft Learn does not say" table.

Where Learn states no stage, the stage still comes from the source the row's `gap_detail` names:

| Row | Stage | Where the stage comes from |
|---|---|---|
| `dm-cosmosdb-search-vector-fulltext-hybrid` | GA | The full-text article says GA; the vector and hybrid articles and the RRF reference state no stage |
| `analytics-lakehouse-table-health-check` | GA | Fabric July 2026 feature summary; the Learn article states no stage |
| `analytics-spark-mlv-file-data-ingestion` | public preview | Fabric November 2026 feature summary; the Learn article states no stage |
| `intel-eventhouse-smart-query-acceleration` | public preview | The Learn article says public preview |
| `intel-eventstream-schema-aware-eventstreams` | public preview | The Learn articles say public preview |

Corrected `restrictions`: SQL database backups are kept 7 days by default and can be set from 1 to 35; Learn gives two conflicting statements on backups of a deleted database. Automatic reseed is always on for Azure SQL Database and SQL Managed Instance and off by default on SQL Server 2025; the articles give 70 percent as an example log use threshold and never call it a default. On a name conflict the recycle bin restores and renames the item, and only the REST API returns 409.

Counts now, recounted by script from the matrix and checked by `test_counts_equal_a_recount`: **587 rows** (no row added; the 2026-12-18 note above gave the same total). Availability: deprecated 6; ga 315; public-preview 245; retired 3; roadmap 1; unconfirmed 17. Action: add 335; blocked 17; retain 86; roadmap 1; update 148. Gap: incomplete 115; incorrect 18; missing 332; none 91; stale-status 31. Authoring disposition: authored-demo-bundle 450; authored-feature-page 62; blocked-no-demo 17; no-demo-by-design 57; roadmap-isolated 1. Rows with a demo group: 450 in 37 groups. The `metadata.counts` block said 579 rows before this change because the SAP rows had updated only this page.

## Open stages re-read (2026-12-21)

Issue #253 took the 10 conflict entries that the 2026-12-17 follow-ups left open (nine topics; external data sharing is recorded twice) and re-read each one on 2026-12-21: the specific Learn articles, the release tracker (ms.date 2026-11-16), the tenant settings index, and the full bodies of the 20 monthly feature summary posts for 2026, loaded in a browser and searched for each topic. Every entry's `decision` in `validation/capability-matrix-walk-2026-12-15/conflicts.yaml` now carries the date and what each source said. Nothing was run in Fabric.

Settled:

| Row | Stage | Where the stage comes from |
|---|---|---|
| `analytics-onelake-foundry-knowledge-source` | unconfirmed → GA | The Azure AI Search migration guide says the indexedOneLake knowledge source type is generally available in API version 2026-04-01, and the knowledge source overview lists OneLake without (preview). Permission-preserving ingestion still needs a preview API version |
| `ops-extensibility-toolkit` | unconfirmed → GA | The body of the Fabric March 2026 feature summary says the toolkit left preview and supports production workloads with full Microsoft support. Learn states no stage, so the stage comes from the post. On 2026-12-17 only the headings had been compared |
| `dm-apps-monitoring-app-metrics` | unconfirmed → public preview | The release tracker entry "Fabric Apps functions and connectors (Preview)" names built-in metrics |
| `ops-oap-data-connection-rules` | GA (no change) | The release tracker lists Eventhouse outbound access protection as GA in September 2026, working through data connection rules; the OAP overview marks only dbt Job and Real-Time Events as preview. The "(preview)" in the allow-list article is the portal section label |

Still open, with what would settle each in its `decision`: the Dremio, AWS Glue and Google catalog mirrors (a preview tenant setting for mirrored catalog items links to the Dremio article, but the mirroring overview lists Dremio without a preview mark), the other Fabric Apps rows and `analytics-pbi-mobile-fabric-apps` (the tracker says preview, the Fabric November 2026 post says GA, the articles say nothing), workspace IP firewall rules, external data sharing, the Terraform provider and AI functions in notebooks.

The post bodies were searched only for these topics. They were not re-matched against every other row, and the `open` note of the monthly summaries section says so.

Counts now, recounted by script and checked by `test_counts_equal_a_recount`: **587 rows**. Availability: deprecated 6; ga 317; public-preview 246; retired 3; roadmap 1; unconfirmed 14. Action: add 337; blocked 14; retain 87; roadmap 1; update 148. Gap: incomplete 115; incorrect 18; missing 332; none 92; stale-status 30. Authoring disposition: authored-demo-bundle 450; authored-feature-page 63; blocked-no-demo 14; no-demo-by-design 59; roadmap-isolated 1. The matrix cutoff moved to 2026-12-21.

## Open stages re-read (2026-12-22)

Issue #253's seven open entries (six topics) were re-read on 2026-12-22. No stage changed and nothing settled. The Learn articles state what they stated on 2026-12-21, and the release tracker, whose `updated_at` is 2026-12-21, has no entry for any of the six topics. The 2026-12-21 notes gave the tracker date as 2026-11-16, which is its `ms.date`; those notes now say so.

The bodies of the 20 monthly summary posts were read again in full, plus the Power BI January 2026 post and "2026 in review" (2026-12-15). No Fabric feature summary exists for May, October or December 2026; the November post says there is no December summary. The review post repeats that Fabric apps became generally available at Ignite 2026. That is the product-level claim the 2026-12-21 Fabric Apps decision already weighed: the tracker still lists the Apps entries as preview, so the four open Apps rows stay open.

## Gap-fill pass

A second pass over all four lanes used full article fetches (not search excerpts) to resolve the 21 `unconfirmed` rows, close open section enumeration and upgrade low-confidence rows. The first assembly held 370 rows; this one held 455 (Item 10 later added 2). Comparison below is against that first assembly (`baseline-matrix.yaml`, a copy of the committed first matrix).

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

### Still blocked after the Item 1 gap-fill (7; superseded by the Blocked section above)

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

- `analytics-spark-runtime-2-0` (incorrect): docs/best-practices/spark-runtime-migration.md:24,28,39 describe Runtime 2.0 as Preview on Spark 4.0 and say test in non-production; matrix page :45 says 'Runtime 2.0 (GA)' (internal contradiction); official: GA, Spark 4.1 (matrix corrected from 4.1.1 by Item 10)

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

- `intel-business-events-publish-notebook-udf` (stale-status, Item 10): docs/features/real-time-intelligence.md:1194-1216 used mssparkutils.notification.publishBusinessEvent (no such API); the documented call is notebookutils.businessEvents.publish(...) (Learn notebookutils-business-events)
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

## Monthly recheck procedure

Run on the first working week of each month, or when a monthly summary names a feature in the matrix. Nothing here deploys, publishes or touches a tenant.

1. **Read the sources, newest first.**
   - Release tracker: <https://learn.microsoft.com/fabric/fundamentals/whats-new> (Preview table, GA table; the tracker names the month of each change).
   - Power BI monthly updates: <https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update> (current month) and <https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive> (earlier months, deprecations table).
   - AI and Copilot release status: <https://learn.microsoft.com/fabric/fundamentals/copilot-ai-feature-state>.
   - Roadmap: <https://roadmap.fabric.microsoft.com/> for future items only; it renders by JavaScript and never proves availability. Reconcile shipped items against the feature article.
2. **Re-read the specific article** for every new tracker item and every blocked row (the stage banner, "Known limitations", last-updated date). Specific article beats tracker; an umbrella table such as copilot-ai-feature-state never beats a specific article. If no source states a stage, set availability `unconfirmed` and action `blocked` with the conflicting or absent sources named.
3. **Edit the matrix with targeted line edits** in `docs/validation/fabric-capability-coverage.yaml` (do not regenerate or reorder). For each re-read row set `verified_on` to the recheck date, update `availability`, `restrictions`, `official_url` and an appended `action_reason`; new capabilities get a full row (all keys, `execution_evidence: not-executed-in-fabric`, a `demo_group` only when a bundle exists). Then set `metadata.cutoff` and `metadata.verified_on` to the recheck date and refresh `metadata.counts` and the counts in this audit.
4. **Check every official URL** (expect HTTP 200; `000` means the request failed, retry before editing):

   ```bash
   python -c "import yaml;[print(u) for u in sorted({r['official_url'] for r in yaml.safe_load(open('docs/validation/fabric-capability-coverage.yaml',encoding='utf-8'))['capabilities']})]" > temp/urls.txt
   while read -r u; do echo "$(curl -s -o /dev/null -w '%{http_code}' -L --max-time 30 "$u") $u"; sleep 1; done < temp/urls.txt | grep -v '^200 '
   ```

5. **Run the coverage and demo contracts** (matrix schema, path and anchor resolution, demo bundles; no network):

   ```bash
   uv run pytest tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --noconftest -q
   python -c "import yaml;yaml.safe_load(open('docs/validation/fabric-capability-coverage.yaml',encoding='utf-8'))"
   ```

6. **Propagate corrections** to pages that contradict the matrix (feature, tutorial and use-case pages are owned by their own items; list them rather than editing from the matrix task), then update `docs/features/whats-new.md` with the month's highlights and the source links used.
7. Record what was and was not rechecked in `metadata` and in the "Item 10 final reconciliation" section's "Not re-verified" paragraph. Cloud tests, deployment and publication each need separate approval; until then `execution_evidence` stays `not-executed-in-fabric`.

### Recheck log

- 2026-12-22, open stages (issue #253). 7 open entries re-read with no change; the tracker date in the 2026-12-21 notes corrected to `ms.date`. Details: [Open stages re-read (2026-12-22)](#open-stages-re-read-2026-12-22).
- 2026-12-21, open stages (issue #253). 10 open conflict entries re-read: 3 settled (one with no stage change), the Fabric Apps entry settled for one of its five rows, and 7 entries (6 topics) still open. 3 row stages changed. Details: [Open stages re-read (2026-12-21)](#open-stages-re-read-2026-12-21).
- 2026-12-19, demo groups (PRP `capability-demo-groups`, issues #249 to #252). 13 rows got a demo group, no stage changed, and `metadata.counts` was recounted. Details: [Demo groups for 13 rows (2026-12-19)](#demo-groups-for-13-rows-2026-12-19).
- 2026-12-18, SAP paths (PRP `sap-to-fabric-migration`, issue #257). 8 rows added, 6 rechecked with no stage change. Details: [SAP paths recheck (2026-12-18)](#sap-paths-recheck-2026-12-18).
- 2026-12-17, matrix follow-ups (PRP `capability-matrix-followups`, issue #235). 7 stages changed, 18 rows added, 30 conflicts decided and 10 left open. Details: [Matrix follow-ups (2026-12-17)](#matrix-follow-ups-2026-12-17). The monthly feature summaries can be read in a real browser; a script still gets HTTP 403. `temp/` scripts changed the YAML row by row, and rows that did not change kept their exact text.
- **2026-12-15: full source-universe walk** (PRP `capability-matrix-enumeration`, issue #185). Scope: the 20 sections that were `partial`. Result: 18 moved to enumerated, 2 stay partial with a stated reason, 102 rows added, 5 stage corrections applied, 26 conflicts recorded. Details: [Source-universe walk (2026-12-15)](#source-universe-walk-2026-12-15).
- **Technique worth reusing:** fetch each docset's `toc.json` (for example `https://learn.microsoft.com/en-us/fabric/data-factory/toc.json`) with a plain HTTP request to get the real child list, then compare its leaves with the matrix's `official_url` values. The Learn documentation tool refuses `toc.json`; `curl` does not.
- **Known blocks:** the monthly feature-summary blogs returned HTTP 403 to automated requests on 2026-12-15, and `learn.microsoft.com/fabric/release-plan/` pages return a JavaScript shell. Read them in a browser if a month's summary matters.
- **Editing note:** this walk applied its changes by loading the YAML, changing rows and dumping it again, after checking that a load-and-dump of the committed file reproduced it exactly apart from the quoting of one `gap_detail` line. Row order is unchanged and new rows are appended at the end.

## Pointers

- Existing release context: [What's New](../features/whats-new.md) (point-in-time snapshot, dated 2026-12-02).
- Phase reconciliation style reference: [Phase 14/15 reconciliation](phase14-15-reconciliation.md).
- Matrix dataset: [fabric-capability-coverage.yaml](fabric-capability-coverage.yaml); ownership: [fabric-capability-ownership.md](fabric-capability-ownership.md).
