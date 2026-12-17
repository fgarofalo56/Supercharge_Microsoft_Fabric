# Follow-up issues for the capability matrix (2026-12-17)

Drafts for issue #235. Each heading carries the token used in the decision table of `docs/validation/fabric-capability-ownership.md`. Page lines whose stage text still disagrees with the matrix are listed at the end.

## Demo groups

### ISSUE:event-driven-rules

Title: Demo group: event-driven triggers and schema checks

Simulate three rule engines on local event files: which storage and OneLake events match a pipeline trigger or an Activator rule, and which events a schema-aware eventstream accepts, routes or drops.

Rows (3):

- `dm-pipelines-event-triggers`: Pipeline event triggers (storage and Fabric events) (GA)
- `intel-activator-onelake-item-rules`: Activator rules for OneLake items (file events and pipeline, Spark job, notebook run status templates) (GA)
- `intel-eventstream-schema-aware-eventstreams`: Schema-aware eventstreams (public preview)

Acceptance criteria:

- [ ] A fixture of events with at least one match, one near miss and one malformed event per rule type
- [ ] The simulation prints which rule fired and why for each event
- [ ] The preview label is on the schema-aware eventstream part
- [ ] Group directory under `scripts/demos/fabric-capability-refresh/`, walkthrough README and TEST_PLAN, following the existing groups
- [ ] The rows above get `demo_group` and `walkthrough`, `counts` is recomputed and the decision table is updated
- [ ] `tests/test_fabric_capability_demos.py` and `tests/test_fabric_capability_coverage.py` pass; nothing runs in Fabric by default

### ISSUE:warehouse-security-and-search

Title: Demo group: warehouse row and column security, OPENROWSET and Cosmos DB search

Show locally what a reader sees under row-level security, column-level security and dynamic data masking; how an OPENROWSET read infers a schema from files; and how hybrid search ranks documents from a vector list and a full-text list.

Rows (3):

- `analytics-warehouse-granular-security`: Warehouse granular security: row-level security, column-level security, dynamic data masking (GA)
- `analytics-warehouse-openrowset-onelake`: OPENROWSET: browse and query lake files, including OneLake paths (public preview)
- `dm-cosmosdb-search-vector-fulltext-hybrid`: Cosmos DB in Fabric: vector, full-text and hybrid search (GA)

Acceptance criteria:

- [ ] The same query returns different rows and masked values for two users
- [ ] The OPENROWSET part shows a file whose schema drifts
- [ ] The search part prints vector, full-text and fused ranks side by side
- [ ] Group directory under `scripts/demos/fabric-capability-refresh/`, walkthrough README and TEST_PLAN, following the existing groups
- [ ] The rows above get `demo_group` and `walkthrough`, `counts` is recomputed and the decision table is updated
- [ ] `tests/test_fabric_capability_demos.py` and `tests/test_fabric_capability_coverage.py` pass; nothing runs in Fabric by default

### ISSUE:recovery-windows

Title: Demo group: recovery windows for databases, mirrors, workspaces and items

Work out, for a given incident time, what can still be recovered: SQL database point-in-time restore, automatic reseed of a mirror, deleted workspace retention and the item recycle bin.

Rows (4):

- `dm-sqldb-backup-restore`: SQL database in Fabric: automatic backups and point-in-time restore (GA)
- `dm-mirror-automatic-reseed`: Automatic reseed for mirrored Azure SQL Database, SQL Managed Instance and SQL Server (GA)
- `ops-workspace-retention-recovery`: Workspace retention and recovery (deleted workspace restore, 7 to 90 day retention period, My workspace 30 days) (GA)
- `ops-item-recovery-recycle-bin`: Item soft-delete and recovery (workspace recycle bin, Recover Item REST API, 3 to 90 day retention) (GA)

Acceptance criteria:

- [ ] One timeline fixture drives all four calculations
- [ ] Cases just inside and just outside each retention limit are tested
- [ ] Retention limits are cited to the Learn article and the date read
- [ ] Group directory under `scripts/demos/fabric-capability-refresh/`, walkthrough README and TEST_PLAN, following the existing groups
- [ ] The rows above get `demo_group` and `walkthrough`, `counts` is recomputed and the decision table is updated
- [ ] `tests/test_fabric_capability_demos.py` and `tests/test_fabric_capability_coverage.py` pass; nothing runs in Fabric by default

### ISSUE:table-health-and-hot-cache

Title: Demo group: table health checks, file-based materialized lake views and smart hot cache

Take the output of a table health check and decide which tables need OPTIMIZE, load CSV and Parquet files the way a file-based materialized lake view does, and show which data smart hot cache keeps between MinHot and MaxHot.

Rows (3):

- `analytics-lakehouse-table-health-check`: Lakehouse table health check from the SQL analytics endpoint (sp_get_table_health_metrics) (GA)
- `analytics-spark-mlv-file-data-ingestion`: Materialized lake views over CSV and Parquet files (USING OneLake_Files) (public preview)
- `intel-eventhouse-smart-query-acceleration`: Smart hot cache for query acceleration in Eventhouse (public preview)

Acceptance criteria:

- [ ] The health decision is tested on a healthy table, a table with many small files and a table with many deleted rows
- [ ] The file ingestion part handles a new file without reading old ones again
- [ ] The preview labels are on the materialized lake view and hot cache parts
- [ ] Group directory under `scripts/demos/fabric-capability-refresh/`, walkthrough README and TEST_PLAN, following the existing groups
- [ ] The rows above get `demo_group` and `walkthrough`, `counts` is recomputed and the decision table is updated
- [ ] `tests/test_fabric_capability_demos.py` and `tests/test_fabric_capability_coverage.py` pass; nothing runs in Fabric by default

## Open conflicts

### ISSUE:open-conflicts

Title: Capability matrix: stages that official sources do not settle

10 entries in `validation/capability-matrix-walk-2026-12-15/conflicts.yaml` have a decision that starts with `open`. Two of them are the same question (external data sharing, recorded by two lanes). Re-read the sources when Learn or the release tracker changes.

| Topic | Rows | What would settle it |
|---|---|---|
| Mirrored catalog and Azure Monitor items: tracker says preview, articles carry no label | `dm-mirror-dremio-catalog`, `dm-mirror-aws-glue`, `dm-mirror-google-lakehouse-catalog` | for the Dremio, AWS Glue and Google catalog rows: the articles state no stage and neither the release tracker nor a 2026 feature summary names one today. The rows stay public-preview. A stage label on the articles or a release tracker entry would settle it. Azure Monitor mirroring is settled as public-preview by the Fabric July 2026 feature summary (https://community.fabric.microsoft.com/blog/fbc_fabricupdatesblogs/fabric-july-2026-feature-summary/5325823). |
| Fabric Apps stage | `dm-apps-fabric-iq-connector`, `dm-apps-deploy-git-github-actions-lifecycle`, `dm-apps-ai-agent-authoring-and-templates`, `dm-apps-monitoring-app-metrics`, `analytics-pbi-mobile-fabric-apps` | for dm-apps-fabric-iq-connector, dm-apps-deploy-git-github-actions-lifecycle, dm-apps-ai-agent-authoring-and-templates and dm-apps-monitoring-app-metrics: their articles state no stage. A stage on those articles, or Learn moving Fabric Apps out of preview, would settle it. The three older dm-apps rows are public-preview from the release tracker (https://learn.microsoft.com/fabric/fundamentals/whats-new). |
| Foundry knowledge source stage for OneLake files | `analytics-onelake-foundry-knowledge-source` | the OneLake security article lists the Azure AI Search OneLake indexer as public preview, while the indexer article states no stage. A stage on the indexer article or on onelake-foundry-knowledge would settle it. The row stays unconfirmed. |
| Workspace IP firewall rules stage (resolved in round 2, see corrections) | `ops-workspace-ip-firewall` | no Learn article or 2026 feature summary states a stage for workspace IP firewall rules. The Fabric July 2026 heading on resource instance rules for OneLake (GA) is a different feature. A release tracker entry or a label on the setup article would settle it. The row stays unconfirmed. |
| Outbound access protection data connection rules stage | `ops-oap-data-connection-rules` (stays ga) | the articles state no stage and the portal label says preview. The row stays ga because there is no preview label on Learn. A release tracker entry or a label on the article would settle it. |
| External data sharing stage (recorded only; verdict is lane 4) | `ops-external-data-sharing` | the feature articles state no stage and the tenant settings index calls the accept setting a preview feature. No 2026 feature summary names a stage. A corrected tenant settings text or a release tracker entry would settle it. The row stays unconfirmed. |
| Terraform provider for Microsoft Fabric stage | `ops-terraform-provider` | no current Learn article and no 2026 feature summary states a stage for the Terraform provider. A stage in the CI/CD articles would settle it. The row stays unconfirmed. |
| External data sharing stage | `ops-external-data-sharing` | same finding as the external data sharing entry from lane 3. The row stays unconfirmed. |
| AI functions in notebooks: overview without a stage against the AI release status page | `intel-ds-ai-functions-notebooks` | a stage on the overview, or a corrected line on the release status page, would settle it. The row stays unconfirmed. |
| Extensibility Toolkit: Fabric March 2026 feature summary against Learn | `ops-extensibility-toolkit` | Learn is the authority and states no stage. A stage on the overview or a release tracker entry would settle it. The row stays unconfirmed. |

`ops-fabric-admin-apis` is also unconfirmed, by design: it is an umbrella row and each admin API has its own stage.

Acceptance criteria:

- [ ] Each topic is re-read on Learn and in the release tracker, with the date
- [ ] Settled topics get a stage in `decision`, in the matrix row and on the feature page
- [ ] Topics still open keep `open` with what would settle them

## Page lines that disagree with the matrix

These pages were outside the files this change could edit. Line numbers are from 2026-12-17.

### `dm-copyjob-cdc-snowflake` (GA)

| Line | Text it should have |
|---|---|
| `docs/features/copy-job-cdc.md:37` | Stage **GA** (release tracker, September 2026). Restriction: "The article title still reads (Preview); it was last edited on 2026-09-10, before the GA entry." |
| `docs/best-practices/incremental-refresh-cdc.md:76` | "GA (release tracker, September 2026); the Learn tutorial title still says (Preview)", without "plan as preview". |
| `docs/tutorials/24-snowflake-to-fabric/README.md:185` | "GA (release tracker, September 2026); the article title still says **(Preview)**". |
| `docs/tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md:26` | Stage `GA`. |
| `docs/tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/TEST_PLAN.md:129` | "(GA)" in place of "(Public preview)". |
| `docs/use-cases/retail-demand-forecasting.md:682` | "GA (release tracker, September 2026)"; drop "Follow the preview label when planning". |

### `dm-copyjob-scd2` (GA)

| Line | Text it should have |
|---|---|
| `docs/features/copy-job-cdc.md:40` | Stage **GA** (release tracker, September 2026). Restriction: "The CDC article still labels it (Preview); that text was last edited on 2026-09-10." |
| `docs/features/copy-job-cdc.md:405` | Remove "(Preview)" (also at lines 451, 812 and 834). |
| `docs/best-practices/incremental-refresh-cdc.md:84` | "(GA per the release tracker, September 2026; the CDC article still says preview)". |
| `docs/tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md:29` | Stage `GA`; at line 195 remove "(preview)"; at line 206 end with "the release tracker lists GA (September 2026)". |
| `docs/tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/TEST_PLAN.md:132` | "(GA)" in place of "(Public preview)", and no "(preview)" in the name. |
| `docs/use-cases/retail-demand-forecasting.md:701` | "**SCD Type 2 write method (GA).**"; end with "The CDC article still says preview; the release tracker lists GA since September 2026." |

### `dm-copyjob-custom-capture-names` (GA)

| Line | Text it should have |
|---|---|
| `docs/features/copy-job-cdc.md:41` | Stage **GA** (release tracker, September 2026). Replace lines 53 to 57 with: "The CDC article's limitation line is stale: the Azure SQL tutorial (updated 2026-10-27) and the release tracker say custom capture instances are supported." |
| `docs/features/copy-job-cdc.md:833` | "Supported for SQL Server, Azure SQL DB and Azure SQL MI; choose the instance under Advanced settings > Read settings." |
| `docs/best-practices/incremental-refresh-cdc.md:74` | Custom capture instance names are GA; drop "Use the default instance until Microsoft corrects one article". |
| `docs/tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md:40` | "Oracle, BigQuery and Azure SQL Database CDC are Public preview per their articles; Snowflake CDC, SCD Type 2 and custom capture instance names are GA (release tracker, September 2026)." |
| `docs/use-cases/retail-demand-forecasting.md:685` | "GA (release tracker, September 2026)" in place of "**Unconfirmed**: sources conflict". |

### `dm-copyjob-cdc-azure-sql-database` (public preview)

| Line | Text it should have |
|---|---|
| `docs/features/copy-job-cdc.md:35` | Split: "CDC: Azure SQL MI, SQL Server" **GA**; "CDC: Azure SQL Database" **Public preview** per [its article](https://learn.microsoft.com/fabric/data-factory/cdc-copy-job-azure-sql-database), updated 2026-10-27. |
| `docs/best-practices/incremental-refresh-cdc.md:74` | Same split of the row's stage. |
| `docs/tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md:24` | Title "Copy job CDC: Azure SQL MI and on-premises SQL Server sources", with a note that Azure SQL Database is Public preview. |

### `analytics-lakehouse-maintenance-activity` (GA)

| Line | Text it should have |
|---|---|
| `docs/features/lakehouse-schemas-transformations-maintenance.md:43` | "**GA** (release tracker, September 2026). The *Run Delta table maintenance* article still says (Preview); that text was last edited on 2026-09-09." |
| `docs/tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md:155` | "GA (release tracker, September 2026)" in place of "Stage unconfirmed (2026-12-05)" and the DOC CONFLICT sentence. |
| `docs/tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/TEST_PLAN.md:71` | "(GA)" in place of "(Unconfirmed)". |

### `analytics-warehouse-scalar-udfs` (public preview)

| Line | Text it should have |
|---|---|
| `docs/features/warehouse-t-sql-enhancements.md:44` | Stage **Public preview** (release tracker and the Fabric July and September 2026 feature summaries); retitle the section at line 49 and drop "labels the capability **unconfirmed**" at line 56. |
| `docs/features/cross-database-queries.md:534` | "scalar UDFs are preview" in place of "preview or unconfirmed" for scalar UDFs. |
| `docs/tutorials/capability-refresh/analytics/06-warehouse-development-recovery/README.md:35` | "Scalar user-defined functions are Public preview and are not run in this demo" (also at line 239). |
| `docs/use-cases/insurance-claims-analytics.md:461` | "**Scalar user-defined functions (public preview).**" and no sentence that a stage could not be confirmed. |

### `intel-data-agent-topics-nl2sql-rows` (GA)

| Line | Text it should have |
|---|---|
| `docs/tutorials/capability-refresh/intelligence/05-data-agents-operations-agent/README.md:35` | Title "Data agent topics, schema object descriptions and NL2SQL on the standard runtime", stage **GA**, link data-agent-runtime; the same at lines 198 and 200, with a note that the 1,000-row limit and the graph source are Public preview. `local_validation.py` of this group compares line 200 with the matrix, so `tests/test_fabric_capability_demos.py` fails until that line says **GA**. |
| `docs/tutorials/capability-refresh/intelligence/05-data-agents-operations-agent/TEST_PLAN.md:84` | "(GA; the 1,000-row limit and graph source are preview)". |
| `docs/use-cases/commercial-healthcare-operations.md:628` | Move topics and NL2SQL out of the Public preview row; they are GA on the standard runtime. |

### `ops-capacity-metrics-on-demand-compute-pages` (public preview)

| Line | Text it should have |
|---|---|
| `docs/features/capacity-surge-and-billing.md:39` | "Capacity Metrics app default report, On-demand Compute for Spark pages" **GA**, and a new row "On-demand Compute page" **Public preview**, [article](https://learn.microsoft.com/fabric/enterprise/metrics-app-on-demand-compute-page). |
| `docs/tutorials/capability-refresh/operations/01-capacity-surge-cost/README.md:34` | Title "Capacity Metrics app On-demand Compute page", stage `Public preview`; the same at lines 315 and 317. |
| `docs/use-cases/telecom-churn-network.md:626` | `Public preview`. |

### `intel-maps-ontology-layers` (public preview)

| Line | Text it should have |
|---|---|
| `docs/features/maps-in-fabric.md:30` | Remove "and ontology layers" from the GA row and add a row "Ontology layers" **Public preview**, [about ontology layers](https://learn.microsoft.com/fabric/real-time-intelligence/map/about-ontology-layers). |
| `docs/features/maps-in-fabric.md:41` | "(lakehouse and eventhouse layers, data-driven styling, tilesets, imagery layers)"; add "Ontology layers are in public preview." |

### `dm-dataflow-cicd-portability` (GA)

| Line | Text it should have |
|---|---|
| `docs/features/variable-libraries.md:36` | "No stage stated (the article has no preview label)" in place of "Preview in earlier documentation"; at line 128 remove "(preview, September 2025)". |

### `dm-airflow-workspace-identity-auth` (public preview)

| Line | Text it should have |
|---|---|
| `docs/features/apache-airflow-job.md:416` | "Service principal, or workspace identity (Public preview)" with a link to apache-airflow-jobs-workspace-identity. |

### `analytics-pbi-desktop-for-apps` (public preview)

| Line | Text it should have |
|---|---|
| `docs/features/roadmap-watchlist.md:35` | Remove the row: the capability has been Public preview in the matrix since 2026-12-15 ([article](https://learn.microsoft.com/fabric/apps/create-app-power-bi-desktop)). |
