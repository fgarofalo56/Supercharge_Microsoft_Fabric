# Fabric Capability Audit: Source, Repository and Site Comparison

**Item 1 deliverable** for PRP `fabric-capability-refresh` | **Cutoff / verified on:** `2026-12-04` | **Repo baseline:** `main@afefc48` | **Matrix:** [fabric-capability-coverage.yaml](fabric-capability-coverage.yaml) | **Ownership:** [fabric-capability-ownership.md](fabric-capability-ownership.md)

> **Nothing in this audit was executed in Fabric.** Every matrix row is `not-executed-in-fabric`. A page's `Status-Complete` badge describes neither product availability nor execution evidence. No commit, push, deployment, tenant change or cloud call was made.

## Method and cutoff

Four research lanes (Data Factory and databases; lakehouse, Spark, warehouse and Power BI; RTI, AI and IQ; governance, operations and lifecycle) read Microsoft Learn through the Learn MCP tools, the release tracker (What's new in Microsoft Fabric) and the repository, then wrote rows to a shared schema. The assembler normalised the four files, merged cross-lane duplicates, applied the availability/action rules and validated the result (unique ids, enums, official domains, every `source_pages` and existing-path `walkthrough`/`use_case` resolves, `execution_evidence` constant). Specific official articles win over the release tracker; unresolved conflicts are `blocked` with availability `unconfirmed`, never guessed. Commercial documentation does not establish GCC or FedRAMP availability; no row claims it.

The matrix holds **370 rows** from 389 lane rows: 18 dropped by 18 merges and 1 excluded.

## Source universe

Status is honest: only the release-tracker tables were enumerated; every workload section is **partial** because most Learn pages were read as search excerpts, not full fetches. The open items in the last column are open enumeration, not coverage.

| Section | Lane | Status | Actually read | Open enumeration |
|---|---|---|---|---|
| Release tracker: What's new in Microsoft Fabric (Preview + GA tables) | all | **enumerated** | dm, analytics and intel lanes fetched the full page (Preview table and Jul-Nov 2026 GA table; older GA months are not in the table). The ops lane used workload-sized searches instead of a full fetch. | Older GA months; ops lane partial. |
| Data Factory, connectors, migration | dm | **partial** | what-is-copy-job, cdc-copy-job, pipelines/Airflow/dbt, gateways via tracker and search excerpts. | Mapping Data Flow transform and upgrade pages, ADF upgrade page, gateway pages, Dataflow Gen2 articles not fetched in full. |
| Databases and mirroring (each source/engine) | dm | **partial** | mirroring overview and extended-capabilities, database hub, Cosmos DB limitations read; SQL Server/MI/Oracle/SAP/SharePoint/HorizonDB from search excerpts. | Per-source Snowflake/PostgreSQL/Databricks/MySQL mirroring pages; Dataverse/Salesforce/Sentinel mirrored items (no article observed). |
| Data Engineering, lakehouse, Spark | analytics | **partial** | Search excerpts for lakehouse schemas, shortcuts, runtime, live pools, MLV, notebooks, Iceberg. | Notebook high-concurrency sessions; Spark environment/library UX detail; articles behind most what's-new blog links (scaledown, resource profiles, query explorer, maintenance activity, result set caching, storage tiers, item-size reporting). |
| Data Warehouse and SQL analytics endpoint | analytics | **partial** | Warehouse clone/time travel/snapshots/AI functions/migration assistant, SQL endpoint sync from excerpts. | T-SQL surface-area function lists not enumerated; restore-in-place and snapshot status labels not re-read. |
| Power BI, semantic models, reporting | analytics | **partial** | Power BI Desktop November 2026 update read in full; Direct Lake and PBIP/TMDL articles from excerpts. | Power BI service capabilities beyond the Nov 2026 summary; mobile/accessibility beyond Nov items; Copilot in reports. |
| Real-Time Intelligence, Activator, Maps | intel | **partial** | Eventstream, Real-Time hub, business events, Activator, dashboards, Maps via excerpts (one full fetch for graph and IQ get-started). | Remaining Eventstream/Hub connector stages (Cribl, SAP Datasphere, Solace, ADX source), every KQL operator not enumerated. |
| Data Science and AI (AutoML, SynapseML, AI functions, semantic link, Copilot, MCP) | intel | **partial** | Learn pages observed through search excerpts. | AutoML, Eventstream SQL operator and Eventhouse vector search stages are lower-confidence (no explicit official stage observed). |
| IQ, ontology, graph, planning, operations agent, digital twin builder | intel | **partial** | get-started-with-fabric-iq and graph overview read in full; others via excerpts. | Graph and operations agent stage conflicts (blocked rows). |
| OneLake, catalog, governance, security | analytics + ops | **partial** | OneLake security, governance, policies, domains, catalog overview/govern, Iceberg and table APIs via excerpts. | OneLake catalog Secure tab; lineage and impact analysis; Purview hub; per-setting tenant-settings index; external data sharing detail. |
| Administration, capacity, networking, monitoring | ops | **partial** | Surge protection, autoscale billing, private links, OAP, CMK, workspace monitoring, audit via excerpts. | Monitoring hub (row exists but unresearched); capacity SKU/region tables; Fabric trial; workspace roles, item permissions and sharing; Power BI admin. |
| REST APIs, CI/CD, extensibility | ops | **partial** | Git, deployment pipelines/plans, variable libraries, fabric-cicd, extensibility toolkit, UDF, Fabric CLI via excerpts. | Per-API stage for Fabric Admin APIs (blocked); extensibility toolkit GA date (blocked). |
| Fabric Apps and Industry Solutions | dm + intel | **partial** | apps/overview read; healthcare data solutions and industry overview via excerpts. | Sustainability data solutions (only an archived 2023 release plan found); DAX Copilot integration stage. |
| Official monthly summaries | all | **partial** | Only the Power BI Desktop November 2026 update was read in full. | Other monthly feature summaries not consulted. |
| Roadmap site (roadmap.fabric.microsoft.com) | all | **not-enumerated** | Not consulted by any lane. Roadmap rows come only from Learn articles (two rows). | All roadmap entries. |
| Published GitHub Pages site (source vs site comparison) | all | **partial** | About a dozen pages content-compared; dm lane additionally got HTTP 200 on 20 cited pages. | Most published_urls are derived from the mkdocs path pattern and were not fetched. |

At least 24 rows explicitly record that the feature article was not fetched (stage taken from the tracker or from a search excerpt); Item 2 authors must read the full article before writing procedures. Rows treated as GA only because no preview label was observed are lower confidence.

## Counts

**Availability**

| Availability | Rows |
|---|---|
| deprecated | 1 |
| ga | 202 |
| public-preview | 144 |
| roadmap | 2 |
| unconfirmed | 21 |

**Action**

| Action | Rows |
|---|---|
| add | 194 |
| blocked | 21 |
| retain | 17 |
| roadmap | 2 |
| update | 136 |

**Gap**

| Gap | Rows |
|---|---|
| incomplete | 107 |
| incorrect | 18 |
| missing | 202 |
| none | 22 |
| stale-status | 21 |

**Workload**

| Workload | Rows |
|---|---|
| Admin | 23 |
| Apps | 3 |
| Data Engineering | 41 |
| Data Factory | 52 |
| Data Science | 17 |
| Data Warehouse | 32 |
| Databases | 13 |
| IQ | 15 |
| Industry | 5 |
| Mirroring | 23 |
| OneLake | 24 |
| Platform/DevOps | 22 |
| Power BI | 21 |
| RTI | 55 |
| Security | 24 |

**Demo groups (workflows) per bundle**

| Bundle | Owner | Groups | Rows with a demo group |
|---|---|---|---|
| data-movement | Item 3 | 8 | 87 |
| analytics | Item 4 | 8 | 91 |
| intelligence | Item 5 | 8 | 86 |
| operations | Item 6 | 8 | 81 |

25 rows have no new demo (blocked, roadmap, deprecated, existing canonical tutorial, or nothing to demonstrate); each states why in `action_reason`.

## Blocked and conflicting rows

All have availability `unconfirmed` (the lane's provisional stage is quoted in `action_reason`) and no demo group.

| Row | Title | Evidence |
|---|---|---|
| `dm-copyjob-scd2` | Copy job SCD Type 2 write method | Stage unconfirmed (lane provisional stage: public-preview). Official conflict: cdc-copy-job article says SCD Type 2 (Preview) vs whats-new GA (Sept 2026); recheck at assembly. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `dm-copyjob-custom-capture-names` | Copy job: SQL CDC custom capture instance names | Stage unconfirmed (lane provisional stage: public-preview). Official conflict between cdc-copy-job limitation and whats-new GA entry. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `dm-dataflow-ai-prompt-transform` | Dataflow Gen2 AI prompt transform | Stage unconfirmed (lane provisional stage: public-preview). Unresolved: no official source found for the GA claim within this lane's searches. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `dm-mirror-sharepoint-list` | Mirroring: SharePoint List | Stage unconfirmed (lane provisional stage: public-preview). Official conflict between whats-new GA and mirroring overview preview label. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `dm-mirror-views-snowflake` | Mirroring views (Snowflake) | Stage unconfirmed (lane provisional stage: public-preview). Soft conflict between whats-new (views GA wording) and extended-capabilities article (views preview). No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `analytics-spark-release-channels` | Fabric runtime release channels (preview upcoming runtime changes) | Stage unconfirmed (lane provisional stage: ga). release stage not observed in retrieved text; needs fetch of release-channels article. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `analytics-spark-lakehouse-git-deployment-pipelines` | Lakehouse Git integration and deployment pipelines | Stage unconfirmed (lane provisional stage: public-preview). status conflict between what's-new (Preview) and feature article (no label); resolve by fetching article front matter or monthly summary. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `analytics-spark-excel-onelake-get-data` | Load OneLake data in Excel (OneLake catalog and modern Get Data) | Stage unconfirmed (lane provisional stage: public-preview). what's-new title lacks Preview label while text says preview; needs article. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `analytics-warehouse-scalar-udfs` | Scalar user-defined functions (expression-block and scalar UDF inlining) | Stage unconfirmed (lane provisional stage: public-preview). preview vs unlabeled conflict between what's-new and feature articles; resolve against article front matter. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `analytics-warehouse-gpu-query-acceleration` | Warehouse GPU query acceleration (Early Access Preview) | Stage unconfirmed (lane provisional stage: public-preview). preview vs early-access ambiguity; do not claim runnable until article obtained. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `intel-eventhouse-update-policies-accelerated-shortcuts` | Eventhouse update policies with accelerated shortcuts; folders in Eventhouse tree | Stage unconfirmed (lane provisional stage: ga). Official conflict: what's-new preview table (Sept 2026 summary) lists update policies on accelerated shortcuts as Preview while the July 2026 GA table lists 'Eventhouse update policies with accelerated shortcuts (GA)'; feature article (aka.ms/qap-up-shortcuts) not fetched. Stage unconfirmed until the article states one. No new demo: stage unconfirmed (see action_reason) |
| `intel-eventhouse-vector-search` | Eventhouse vector database and vector search (KQL) | Stage unconfirmed (lane provisional stage: ga). Official Eventhouse vector-search status page not fetched; verify in Item 2 before changing badge. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `intel-operations-agent-core` | Operations agent (Eventhouse or ontology knowledge, playbook, Teams actions) | Stage unconfirmed (lane provisional stage: public-preview). Core-item status not explicit on Learn (no GA row, preview-terms tenant setting); confirm stage before badging in Item 2. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `intel-iq-graph-item` | Graph in Microsoft Fabric (labeled property graph over OneLake, GQL/ISO 39075) | Stage unconfirmed (lane provisional stage: public-preview). Official sources conflict: overview page has no preview banner while IQ overview labels graph preview and no GA announcement found; need Item 2 owner to confirm. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `intel-industry-dax-copilot-integration` | DAX Copilot integration with Fabric (conversational data in OneLake) | Stage unconfirmed (lane provisional stage: ga). No explicit stage for the integration in observed excerpts; partner/licensing prerequisite (Dragon Ambient eXperience) cannot be exercised with synthetic data. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `intel-industry-nonprofit-sustainability` | Nonprofit data solutions (preview); Sustainability data solutions in Fabric | Stage unconfirmed (lane provisional stage: public-preview). Sustainability stage unverified (only archived release plan found); nonprofit preview has no matching repo domain. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `ops-catalog-search-rest-api` | Catalog Search REST API | Conflict: repo 'Preview' vs no label observed in official excerpts; fetch the REST page before deciding. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `ops-protection-policies` | Purview protection policies for Fabric (label-based access control) | Missing prerequisite: official release-stage label not retrieved. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `ops-terraform-provider` | Terraform provider for Microsoft Fabric (fabric_workspace, role assignments) | Missing prerequisite: stage label of provider (registry docs) not retrieved. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `ops-fabric-admin-apis` | Fabric Admin APIs | Conflict: stale preview-table entry vs per-API GA articles; needs per-API status. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |
| `ops-extensibility-toolkit` | Fabric Extensibility Toolkit (custom workloads; evolution of Workload Development Kit) | Missing evidence for GA date; official says WDK evolved into toolkit. No new demo: stage unconfirmed (see action_reason); no runnable demo until the conflict is resolved. |

Conflicts that were **resolved** (specific article wins), kept as rows: Delta column mapping in the SQL analytics endpoint (public preview), materialized lake views core (GA; PySpark authoring and optimal refresh for updates/deletes stay preview), data agent core (GA, integrations split), Business Events (Eventstream publisher and consumer GA, Activator publisher preview), Maps core item (GA), domain default sensitivity labels (preview, the repo's GA claim is wrong), workspace-level surge protection (GA, email to contacts preview).

## Top corrections per group

Rows with gap `incorrect` or `stale-status` whose `gap_detail` cites repo `path:line` (first five per group).

**analytics/materialized-lake-views**

- `analytics-spark-materialized-lake-views-core` (incorrect): docs/features/materialized-lake-views.md:26 and limitations table label it Preview with GA 'expected H2 2026'; :285-305 document SET REFRESH_POLICY = INCREMENTAL with a watermark column which official docs do not describe (official uses CDF + refresh hints); live page matches repo (WebFetch 2026-12-

**analytics/onelake-open-formats-interop**

- `analytics-onelake-table-read-api` (incorrect): docs/features/onelake-iceberg-interop.md:38 presents 'OneLake Table APIs (GA)' with no preview carve-out for row reads [merged ops-onelake-table-read-api-secured: stage public-preview, gap_detail 'Not covered']

**analytics/spark-runtime-compute-performance**

- `analytics-spark-runtime-2-0` (incorrect): docs/best-practices/spark-runtime-migration.md:24,28,39 describe Runtime 2.0 as Preview on Spark 4.0 and say test in non-production; matrix page :45 says 'Runtime 2.0 (GA)' (internal contradiction); official: GA, Spark 4.1.1

**dm/(no new demo)**

- `dm-dataflow-ai-prompt-transform` (incorrect): docs/features/dataflow-gen2-ai-prompt-transform.md:26 states Generally Available March 2026; not found in observed tracker tables

**dm/copy-job-incremental-cdc**

- `dm-copyjob-cdc-azure-sql-sqlserver` (incorrect): docs/features/copy-job-cdc.md:274,349-396 describes SQL Server Change Tracking as the CDC pattern; official CDC source is log-based CDC tables (cdc-copy-job); :395 says CT SQL-Server-only; :826 lists CDC for other sources as H2 2026 roadmap
- `dm-copyjob-cdc-oracle` (incorrect): docs/features/copy-job-cdc.md:431-435 lists Oracle with Timestamp/Integer only; no log-based Oracle CDC
- `dm-copyjob-full-and-watermark` (stale-status): docs/features/copy-job-cdc.md:29,167,806 label Copy Job Preview; official what-is-copy-job has no preview label (item GA) and tracker lists CDC GA Sept 2026; watermark patterns at :264-347 are accurate in substance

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

**intel/(no new demo)**

- `intel-iq-graph-item` (incorrect): docs/features/graph-in-fabric.md:26-29 says GA 'built on Eventhouse and KQL databases' with make-graph/graph-match KQL operators; official Fabric Graph is a distinct item over OneLake queried with GQL (repo grep 'GQL' = 0). fabric-iq.md lists Knowledge Graph Preview -- repo pages contradict each oth

**intel/business-events**

- `intel-business-events-publish-notebook-udf` (incorrect): docs/features/real-time-intelligence.md:1194-1216 uses mssparkutils.notification.publishBusinessEvent -- API not found in official docs; replace with documented publisher procedure.
- `intel-business-events-publish-eventstream` (stale-status): docs/features/real-time-intelligence.md:1153-1155 labels Business Events (Preview, 2026) and shows an unsupported notebook API call mssparkutils.notification.publishBusinessEvent (docs/features/real-time-intelligence.md:1194-1216). Official: Business Events GA (Sept 2026) and Eventstream publish/con
- `intel-business-events-core-and-eventhouse-retention` (stale-status): docs/features/real-time-intelligence.md:1153 says Preview; official GA since Sept 2026 and a default Eventhouse retains every event (business-events-eventhouse).

**intel/data-agents-operations-agent**

- `intel-data-agent-core` (stale-status): No GA/preview badge on data-agents.md body (dated 2026-04-13, 1304 lines); source list (docs/features/data-agents.md:37,81,124) lacks mirrored DB/ontology (ontology only at docs/features/data-agents.md:243).
- `intel-data-agent-copilot-studio-m365` (stale-status): docs/features/data-agents.md:38,50,68 describe Copilot Studio publishing without status stamp; verify GA wording and Fabric IQ Data MCP tool path.

**intel/eventhouse-operations-security**

- `intel-eventhouse-entity-diagram` (stale-status): docs/features/eventhouse-entity-diagrams.md:13,30-31,104 labels Preview; official GA Sept 2026.

**intel/iq-ontology-graph-plan-twin**

- `intel-iq-workload-overview` (stale-status): docs/features/fabric-iq.md:1007-1026 matrix shows Ontology/Plan/Knowledge Graph v2 Preview 'Expected GA H2 2026' and 'Private Preview F64+'; Plan is GA (July 2026); page header badge 'April 2026' vs body 'Last Updated 2026-12-02' (also on live site).
- `intel-iq-ontology` (stale-status): docs/features/fabric-iq.md:746-807 documents v2 ontology 'Preview, introduced April 2026' but not the old-experience retirement (Jan 31 2027) nor RDF/OWL import, metrics, ontology agent.
- `intel-iq-plan` (stale-status): docs/features/fabric-iq.md:858 says 'Plan (Preview)' while docs/features/fabric-iq-planning.md:26 correctly says GA July 2026 -- internal contradiction.

**ops/(no new demo)**

- `ops-catalog-search-rest-api` (stale-status): docs/features/onelake-catalog.md:48 says Search API (Preview); official REST page label not confirmed
- `ops-extensibility-toolkit` (stale-status): docs/features/fabric-extensibility-toolkit.md:26 asserts 'GA March 2026'; retrieved official text carries no release-stage statement for the toolkit itself

**ops/capacity-surge-cost**

- `ops-surge-protection-capacity-level` (incorrect): docs/features/workspace-ip-firewall.md:250-254 'Surge Protection' section describes request-rate limits per endpoint, not capacity background-rejection thresholds
- `ops-capacity-metrics-app` (incorrect): docs/features/fabric-unified-admin-monitoring.md:32-39 labels Capacity Metrics app 'Legacy' / 'Deprecated path'; official What's New lists 'Capacity Metrics app enhancements (GA)' Sep 2026 (health-state duration, CU/s views, heatmaps, contributor drilldowns, chargeback integration)
- `ops-surge-workspace-level` (stale-status): docs/best-practices/capacity-planning-cost-optimization.md:964 headed '(Preview)' (GA Nov 2026) and invents priority tiers/burst windows (:969-973) not in official doc; docs/features/workspace-ip-firewall.md:28,250 describes surge protection as request-rate throttling (200 req/min) - incorrect, it i

**ops/governance-catalog-policies**

- `ops-domain-default-sensitivity-label` (incorrect): docs/best-practices/data-governance-deep-dive.md:996-998 headed 'Default Domain Sensitivity Labels (GA 2026)' / 'GA, February 2026'; official article marks the tenant setting preview and notes no deployment-pipeline/Git support. CLAUDE.md Phase 9 item 12 repeats the claim

**ops/monitoring-and-audit**

- `ops-sql-audit-logs-warehouse` (incorrect): docs/best-practices/sql-audit-logs-compliance.md:88-90 says every T-SQL statement synchronously generates an event and routes via capacity diagnostic settings to Log Analytics table FabricSQLAuditLogs (730d) - official stores .XEL in OneLake, default off, best-effort; :97-107 uses an az diagnostic-s

**ops/network-isolation-and-keys**

- `ops-workspace-cmk-eventhouse-and-byok` (stale-status): docs/best-practices/customer-managed-keys.md:48 Eventhouse 'platform-managed MMK only'

**ops/onelake-data-security**

- `ops-onelake-security-rls-cls` (incorrect): docs/features/onelake-security.md:57-58 says RLS Private Preview and column security Roadmap 2027
- `ops-onelake-security-data-access-roles` (stale-status): docs/features/onelake-security.md:55-60 lists data access roles Public Preview, RLS Private Preview, CLS Roadmap 2027, REST API Public Preview and :62 warns all preview; official 'Read data secured with OneLake security' lists Lakehouse, Direct Lake on OneLake, Spark, SQL endpoint (user identity), E

## Source versus site drift

Only a small number of published pages were actually fetched; the `published_urls` in the matrix are mostly derived from the mkdocs path pattern (`docs/<path>.md` becomes `<site>/<path>/`) and were **not** fetched. Where fetched, the live site faithfully published the stale source, so the correction is a source edit and a later (separately approved) deployment. No deployment was made or claimed.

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
| `intel-eventhouse-update-policies-accelerated-shortcuts` | `analytics-lakehouse-update-policies-accelerated-shortcuts` | Same feature; it is an Eventhouse (RTI) capability, so it moves from analytics to intel. |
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

- dm-pipelines-mcp: key `demo_group_reason` folded into action_reason

18 lane `retain` rows were demoted to `update` (gap `incomplete`) because the lane had observed only a header, file existence or headings, not the page body: `dm-airflow-job`, `dm-opdg`, `dm-vnet-gateway`, `dm-sqldb-core`, `analytics-warehouse-overview-tsql`, `analytics-pbi-dax-user-defined-functions`, `analytics-pbi-paginated-reports`, `analytics-pbi-scorecards-metrics`, `intel-eventstream-processing-no-code-operators`, `intel-ds-mlflow-experiments`, `intel-ds-ml-model-registry-batch-scoring`, `intel-ds-rag-vector-patterns`, `ops-onelake-catalog-explore`, `ops-trusted-workspace-access`, `ops-workspace-identity`, `ops-conditional-access`, `ops-variable-libraries`, `ops-fabric-gcc-commercial`.

## Overlap with the unmerged use-case-depth baseline

The main checkout carries branch `docs/use-case-depth` (HEAD `251389d`, not merged) with 131 modified files and untracked `docs/validation/fabric-capability-*` copies of this item's three files; this worktree is clean `main@afefc48`. Expect a merge conflict on those three paths and on the files below; resolve in favour of the later reviewed matrix.

| Path | Overlap | Matrix rows |
|---|---|---|
| `docs/poc-agenda/day3-bi-governance-mirroring.md` | modified in the unmerged docs/use-case-depth working tree | 1 |
| `docs/use-cases/agricultural-analytics.md` | deepened by unmerged docs/use-case-depth commits | 4 |
| `docs/use-cases/commercial-healthcare-operations.md` | deepened by unmerged docs/use-case-depth commits | 49 |
| `docs/use-cases/energy-grid-analytics.md` | deepened by unmerged docs/use-case-depth commits | 29 |
| `docs/use-cases/federal-justice-analytics.md` | deepened by unmerged docs/use-case-depth commits | 7 |
| `docs/use-cases/financial-fraud-detection.md` | deepened by unmerged docs/use-case-depth commits | 62 |
| `docs/use-cases/insurance-claims-analytics.md` | deepened by unmerged docs/use-case-depth commits | 12 |
| `docs/use-cases/manufacturing-predictive-maintenance.md` | deepened by unmerged docs/use-case-depth commits | 82 |
| `docs/use-cases/media-audience-analytics.md` | modified in the unmerged docs/use-case-depth working tree | 6 |
| `docs/use-cases/retail-demand-forecasting.md` | deepened by unmerged docs/use-case-depth commits | 51 |
| `docs/use-cases/small-business-lending-analytics.md` | deepened by unmerged docs/use-case-depth commits | 15 |
| `docs/use-cases/telecom-churn-network.md` | deepened by unmerged docs/use-case-depth commits | 15 |
| `docs/use-cases/transportation-safety-analytics.md` | modified in the unmerged docs/use-case-depth working tree | 5 |
| `docs/use-cases/tribal-health-analytics.md` | deepened by unmerged docs/use-case-depth commits | 22 |
| `docs/use-cases/weather-climate-analytics.md` | modified in the unmerged docs/use-case-depth working tree | 1 |

Item 7 and Item 8 must inspect these files' current content and preserve existing intent; the ownership map repeats the flag per path.

## Pointers

- Existing release context: [What's New](../features/whats-new.md) (point-in-time snapshot, dated 2026-12-02).
- Phase reconciliation style reference: [Phase 14/15 reconciliation](phase14-15-reconciliation.md).
- Matrix dataset: [fabric-capability-coverage.yaml](fabric-capability-coverage.yaml); ownership: [fabric-capability-ownership.md](fabric-capability-ownership.md).
