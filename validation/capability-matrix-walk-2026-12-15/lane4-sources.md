# Item 4 sources (lane 4), fetched 2026-12-15

Base: https://learn.microsoft.com . "Yes" = fetched in full through microsoft_docs_fetch. Pages over the tool size limit were saved to disk and searched with a script; that applies to understand-best-practices-fabric-cicd, fundamentals/whats-new, admin/tenant-settings-index, power-bi report-server/whats-new, desktop-change-log and the mobile what-is-new page. Search results were used only to find URLs.

## 1. Administration

| URL (path) | Fetched in full | Stage label seen | Disposition |
| --- | --- | --- | --- |
| /fabric/admin/admin-overview | yes (landing) | none | not a capability (landing); children below |
| /fabric/admin/admin-center | yes (serves the same article as admin-overview) | none | not a capability |
| /fabric/admin/roles | yes | none | exclusion fabric-admin-roles-reference |
| /fabric/admin/capacity-settings | yes | none | existing ops-capacity-management-govern, ops-onelake-dr-geo-replication, ops-domains-subdomains (delegated settings) |
| /fabric/admin/portal-workspaces | yes | none | existing ops-govern-admin-experiences; retention part is new ops-workspace-retention-recovery |
| /fabric/admin/workspace-retention | yes | none | new ops-workspace-retention-recovery |
| /fabric/admin/service-admin-premium-capacity-notifications | yes | none | new ops-capacity-throttling-notifications |
| /fabric/admin/service-admin-portal-users | yes | none | not a capability (link to Microsoft 365 admin center) |
| /fabric/admin/service-admin-portal-audit-logs | yes | none | existing ops-fabric-audit-log |
| /fabric/enterprise/licenses | yes | none | existing ops-capacity-skus-and-licenses |
| /fabric/enterprise/buy-capacity | yes | none | existing ops-capacity-skus-and-licenses; ops-capacity-overage (overage step) |
| /fabric/enterprise/scale-capacity | yes | none | existing ops-capacity-management-govern (resize) |
| /fabric/enterprise/fabric-quotas | yes | none | new ops-capacity-quotas; exclusion azure-fabric-capacity-rest-apis |
| /fabric/enterprise/fabric-copilot-capacity | yes | none | new ops-fabric-copilot-capacity |
| /fabric/admin/tenant-settings-index | yes (saved to disk) | "preview feature" on Users can accept external data shares | tenant settings are a separate section, no rows; evidence for external data sharing conflict |

### Round 2 (2026-12-15): child list from TOCs

TOCs: https://learn.microsoft.com/en-us/fabric/admin/toc.json (fetched, 141 items), https://learn.microsoft.com/en-us/fabric/enterprise/toc.json (fetched), https://learn.microsoft.com/en-us/power-bi/admin/toc.json (HTTP 404, one attempt).

| URL (path) | Fetched in full | Stage label seen | Disposition |
| --- | --- | --- | --- |
| /fabric/admin/fabric-switch | yes | none | not a capability (Users can create Fabric items setting; ops-tenant-settings-fabric-feature-gates) |
| /fabric/admin/find-fabric-home-region | yes | none | not a capability (procedure) |
| /fabric/admin/service-admin-custom-branding | yes | none | existing ops-govern-admin-experiences (Branding named in title) |
| /fabric/admin/service-admin-premium-multi-geo | yes | none | new ops-capacity-multi-geo |
| /fabric/admin/service-admin-portal-featured-content | yes | none | exclusion pbi-admin-featured-content |
| /fabric/admin/service-admin-portal-organizational-visuals | yes | none | stub pointing to organizational-visuals; new ops-organizational-visuals-store |
| /fabric/admin/organizational-visuals | yes | none | new ops-organizational-visuals-store |
| /fabric/admin/service-admin-portal-embed-codes | yes | none | existing ops-publish-to-web-embed-code-governance |
| /fabric/admin/service-admin-portal-azure-connections | yes | none | existing ops-govern-admin-experiences (Azure connections) |
| /fabric/admin/fabric-identities-manage | yes | none | existing ops-workspace-identity |
| /fabric/admin/service-admin-portal-premium-per-user | yes | none | exclusion pbi-admin-ppu-settings |
| /fabric/admin/enable-service-principal-admin-apis | yes | none | existing ops-fabric-admin-apis, ops-tenant-settings-developer-api-identities |
| /fabric/admin/service-interruption-notifications | yes | none | exclusion fabric-service-interruption-notifications |
| /fabric/admin/query-text-storage | yes | none | exclusion fabric-diagnostic-query-text-storage |
| /fabric/admin/service-admin-access-usage | yes | none | not a capability (Entra sign-in logs procedure) |
| /fabric/admin/service-admin-portal-refresh-summary | yes | none | exclusion pbi-admin-refresh-summary |
| /fabric/admin/portal-workspace | yes | "(preview)" on PBIR auto-convert setting | not a capability (tenant settings); existing ops-govern-admin-experiences |
| /fabric/admin/portal-workspace-capacity-reassignment | yes | none | existing ops-capacity-management-govern; troubleshooting concept |
| /fabric/admin/retention-recovery | yes | item types marked (preview) | new ops-workspace-retention-recovery (workspace part); new ops-item-recovery-recycle-bin |
| /fabric/admin/item-recovery | yes | none | new ops-item-recovery-recycle-bin; existing analytics-warehouse-dropped-warehouse-recovery |
| /fabric/enterprise/fabric-close-end-cancel | yes | none | existing ops-fabric-trial, ops-capacity-skus-and-licenses; procedure page |
| /fabric/enterprise/sku-considerations | yes | none | not a capability (link list) |
| /fabric/enterprise/fabric-features | yes | none | existing ops-capacity-skus-and-licenses (feature-by-SKU table) |
| /fabric/enterprise/fabric-release-management | yes | none | not a capability (concept page) |
| /fabric/enterprise/powerbi/desktop-admin-sign-in-form | yes | none | not a capability (registry key) |
| /fabric/enterprise/powerbi/service-admin-entra-b2b | yes | "Switch tenant (preview)" | exclusion pbi-b2b-guest-access |

TOC children owned by other sections (not walked here): governance/*, tenant settings reference pages, monitoring hub, admin monitoring, audit logs, capacity operations pages. Round 3 below read the enterprise/powerbi/* subtree and the SRE page; nothing from the enterprise TOC remains unread.

### Round 3 (2026-12-15): enterprise/powerbi subtree and SRE page

Child list: https://learn.microsoft.com/en-us/fabric/enterprise/toc.json (WebFetch, fetched). All pages under /fabric/enterprise/, all fetched in full with microsoft_docs_fetch on the first attempt; no failures. The two pages already read in round 2 (desktop-admin-sign-in-form, service-admin-entra-b2b) are in the table above. TOC entry privacy-levels points to /power-query/privacy-levels (Power Query docs, not this section).

| URL (path) | Fetched in full | Stage label seen | Disposition |
| --- | --- | --- | --- |
| /fabric/enterprise/powerbi/aggregations-auto | yes | none | new analytics-pbi-automatic-aggregations |
| /fabric/enterprise/powerbi/aggregations-auto-configure | yes | none | grouped under analytics-pbi-automatic-aggregations |
| /fabric/enterprise/powerbi/service-admin-auditing | yes | none | existing ops-fabric-audit-log (Power BI activity log, ActivityEvents API) |
| /fabric/enterprise/powerbi/service-encryption-byok | yes | none | new ops-power-bi-byok |
| /fabric/enterprise/powerbi/service-admin-failover | yes | none | not a capability (FAQ) |
| /fabric/enterprise/powerbi/aas-pbi-migration-overview | yes | none | new analytics-pbi-aas-migration |
| /fabric/enterprise/powerbi/onelake-integration-overview | yes | none | new analytics-pbi-semantic-model-onelake-integration |
| /fabric/enterprise/powerbi/service-admin-power-bi-licensing | yes | none | not a capability (licensing; ops-capacity-skus-and-licenses). Notes P SKU retirement, no date |
| /fabric/enterprise/powerbi/service-government-us-overview | yes | none | exclusion pbi-us-government-and-china-clouds |
| /fabric/enterprise/powerbi/service-government-us-signup | yes | none | exclusion pbi-us-government-and-china-clouds |
| /fabric/enterprise/powerbi/regions-power-bi-china-cloud | yes | none | exclusion pbi-us-government-and-china-clouds |
| /fabric/enterprise/powerbi/service-premium-what-is | yes | none | not a capability (concept, SKU tables) |
| /fabric/enterprise/powerbi/service-premium-features | yes | Direct Lake (preview), Insights (preview), VNet data gateway (preview) | not a capability (feature list); conflict recorded |
| /fabric/enterprise/powerbi/service-premium-per-user-faq | yes | none | not a capability (licensing) |
| /fabric/enterprise/powerbi/service-premium-backup-restore-dataset | yes | none | new analytics-pbi-semantic-model-backup-restore |
| /fabric/enterprise/powerbi/service-premium-auto-scale | yes | none | exclusion pbi-premium-autoscale (P SKU only) |
| /fabric/enterprise/powerbi/service-admin-premium-workloads | yes | AI workload headed (Preview) | new ops-capacity-workload-settings |
| /fabric/enterprise/powerbi/service-premium-large-models | yes | none | new analytics-pbi-large-semantic-model-storage-format |
| /fabric/enterprise/powerbi/service-premium-service-principal | yes | none | grouped under analytics-pbi-xmla-endpoint; existing ops-tenant-settings-developer-api-identities |
| /fabric/enterprise/powerbi/service-premium-connect-tools | yes | none | new analytics-pbi-xmla-endpoint |
| /fabric/enterprise/powerbi/troubleshoot-xml-analysis-endpoint | yes | none | not a capability (troubleshooting) |
| /fabric/enterprise/powerbi/service-premium-faq | yes | none | not a capability (FAQ) |
| /fabric/enterprise/powerbi/service-security-data-protection-overview | yes | none | not a capability (concept) |
| /fabric/enterprise/powerbi/service-security-sensitivity-label-overview | yes | PDF export label in Desktop (preview) | new ops-power-bi-sensitivity-labels |
| /fabric/enterprise/powerbi/service-security-enable-data-sensitivity-labels | yes | none | grouped under ops-power-bi-sensitivity-labels |
| /fabric/enterprise/powerbi/service-security-apply-data-sensitivity-labels | yes | none | grouped under ops-power-bi-sensitivity-labels |
| /fabric/enterprise/powerbi/service-security-sensitivity-label-change-enforcement | yes | admin override tenant setting (preview) | grouped under ops-power-bi-sensitivity-labels |
| /fabric/enterprise/powerbi/service-security-sensitivity-label-custom-help-link | yes | none | grouped under ops-power-bi-sensitivity-labels |
| /fabric/enterprise/powerbi/service-security-sensitivity-label-audit-schema | yes | none | grouped under ops-power-bi-sensitivity-labels |
| /fabric/enterprise/powerbi/service-admin-power-bi-security | yes | none | not a capability (concept) |
| /fabric/enterprise/powerbi/service-premium-service-tags | yes | none | not a capability (SQL MI procedure) |
| /fabric/enterprise/powerbi/service-security-private-links-on-premises | yes | none | exclusion pbi-private-links-on-premises-clients |
| /fabric/enterprise/powerbi/service-admin-mobile-intune | yes | none | exclusion pbi-intune-mobile-app-protection |
| /fabric/enterprise/powerbi/service-premium-scale-out | yes | none | new analytics-pbi-semantic-model-query-scale-out |
| /fabric/enterprise/powerbi/service-premium-scale-out-configure | yes | none | grouped under analytics-pbi-semantic-model-query-scale-out |
| /fabric/enterprise/powerbi/service-premium-scale-out-test | yes | none | not a capability (tutorial) |
| /fabric/enterprise/powerbi/service-premium-scale-out-sync-replica | yes | none | grouped under analytics-pbi-semantic-model-query-scale-out |
| /fabric/enterprise/powerbi/service-premium-scale-out-app | yes | none | not a capability (code samples) |
| /fabric/enterprise/powerbi/semantic-model-operations | yes | none | existing ops-workspace-monitoring (semantic model operation logs) |
| /fabric/enterprise/powerbi/service-admin-reference | yes | none | not a capability (cmdlet and API list; ops-fabric-admin-apis) |
| /fabric/enterprise/us-government-community-cloud-high | yes | none | existing ops-fabric-gcc-high-restrictions (no contradiction) |
| /fabric/enterprise/us-government-community-cloud-medium | yes | none | existing ops-fabric-gcc-commercial (no contradiction) |
| /fabric/enterprise/fabric-site-reliability-engineering-model | yes | banners, Teams/email, Service Health dashboard (preview) | not a capability (concept page; the notification setting is exclusion fabric-service-interruption-notifications) |

Round 3 total: 43 pages read. Cumulative enterprise/powerbi subtree: 42 leaves (40 here plus 2 from round 2).

Earlier-pass reads kept (not re-fetched): enterprise/licenses, admin/region-availability, fundamentals/fabric-trial, fundamentals/roles-workspaces, security/permission-model.

## 2. DevOps

| URL (path) | Fetched in full | Stage label seen | Disposition |
| --- | --- | --- | --- |
| /fabric/cicd/cicd-overview | yes (landing) | "Some of the items for CI/CD are in preview" (item-level) | not a capability (landing); every capability it lists has a row |
| /rest/api/fabric/articles/ | yes (landing) | none | not a capability (landing); Terraform section, MCP servers (existing ops-fabric-core-mcp-server and mcp rows), CLI, fabric-cicd, REST concepts (existing ops-fabric-rest-apis) |
| /fabric/cicd/manage-deployment | yes | none (fabric-cicd bulk import "experimental") | existing ops-fabric-cicd, ops-deployment-pipelines, ops-git-integration-core, ops-variable-libraries; four workflow options are concept content |
| /fabric/cicd/deployment-pipelines/intro-to-deployment-pipelines | yes | new UI "preview"; deployment plan "(preview)"; item-level preview list | existing ops-deployment-pipelines, ops-deployment-plans, ops-git-supported-items-preview |
| /fabric/cicd/deployment-pipelines/deployment-pipelines-new-ui | yes | "The new UI is currently in preview" | new ops-deployment-pipelines-new-ui |
| /fabric/cicd/variable-library/variable-library-overview | yes | none (Ontology item "(preview)") | existing ops-variable-libraries |
| /fabric/cicd/deployment-plan/deployment-plan-overview | yes | "(preview)" in title, Important preview note | existing ops-deployment-plans |
| /rest/api/fabric/articles/fabric-ci-cd | yes | none | existing ops-fabric-cicd |
| /fabric/fundamentals/understand-best-practices-fabric-cicd | yes (saved to disk) | none for Terraform ("released ... in 2025") | existing ops-terraform-provider; conflict |
| /fabric/extensibility-toolkit/extensibility-toolkit-overview | yes | none | existing ops-extensibility-toolkit; correction |
| /fabric/workload-development-kit/development-kit-overview | yes | none | exclusion (legacy WDK as a row, per section Exclusions) |
| /fabric/cicd/terraform/terraform-overview | failed: tool reported page not retrievable (guessed URL, no such article) | n/a | none |
| /fabric/release-plan/shared-experiences | fetched but returned only a JavaScript shell, no feature rows | n/a | not usable as evidence |
| /fabric/data-warehouse/develop-scalar-functions | yes | none | existing analytics-warehouse-scalar-udfs; conflict |
| /fabric/data-warehouse/how-to-inline-udf | yes | none | existing analytics-warehouse-scalar-udfs |
| /sql/t-sql/statements/create-function-sql-data-warehouse?view=fabric | yes | "External UDFs are a preview feature" | existing analytics-warehouse-scalar-udfs; external UDF row not checked |
| /fabric/governance/external-data-sharing-overview | yes | none | existing ops-external-data-sharing; conflict |
| /fabric/governance/external-data-sharing-enable | yes | none | existing ops-external-data-sharing |
| /fabric/real-time-intelligence/eventhouse-encryption | yes | none (title no longer says Preview) | new ops-workspace-cmk-eventhouse |
| /fabric/security/workspace-customer-managed-keys | yes | "(preview)" on BYOK-capacity item and on Deployment plan | existing ops-workspace-customer-managed-keys; correction on ops-workspace-cmk-eventhouse-and-byok |
| /fabric/mirroring/snowflake | yes | none | existing dm-mirror-snowflake, dm-mirror-snowflake-iceberg-storage-integration; no table cap stated |
| /fabric/mirroring/snowflake-limitations | yes | none | existing dm-mirror-snowflake; correction (1,000 tables) |

Earlier-pass reads kept: intro-to-git-integration, fabric-command-line-interface, tutorial-end-to-end-automation, user-data-functions-overview.

## 3. Official monthly summaries

| URL (path) | Fetched in full | Stage label seen | Disposition |
| --- | --- | --- | --- |
| /power-bi/fundamentals/desktop-latest-update | yes (Nov 2026, latest) | per-feature Preview column | existing rows: analytics-pbi-copilot-retirement, analytics-pbi-desktop-for-apps, analytics-pbi-onedrive-sharepoint-integration, analytics-pbi-visual-style-presets-slicers-accessibility, analytics-pbi-report-authoring-preview-items, analytics-pbi-azure-maps-sovereign, analytics-pbi-org-apps-nov-2026, analytics-pbi-semantic-views, analytics-pbi-direct-lake-m-parameters-pipelines, analytics-pbi-power-query-new-experience, analytics-pbi-teams-sharepoint-outlook; minor items exclusion pbi-nov-2026-minor-reporting |
| /power-bi/fundamentals/whats-new | yes (serves the same Nov 2026 page; this is the working landing URL) | same | same as above |
| /power-bi/fundamentals/service-features-whats-new | failed: not retrievable (404 again) | n/a | none |
| /power-bi/fundamentals/desktop-change-log | yes (saved to disk) | none | not a capability (QFE bug fixes) |
| /power-bi/report-server/whats-new | yes (saved to disk; 2026 sections read) | Button slicer GA, Card visual GA | exclusion pbirs-2026-release-features |
| /power-bi/explore-reports/mobile/mobile-whats-new-in-the-mobile-apps | yes (saved to disk; Feb 2026 to Dec 2026 accounted for) | NFC GA (Sep 2025), standalone Copilot preview (Nov 2025) | existing analytics-pbi-mobile-apps, analytics-pbi-copilot-retirement; new analytics-pbi-mobile-fabric-apps; exclusion pbi-mobile-2026-minor |
| /power-bi/explore-reports/mobile/mobile-apps-fabric-apps | yes | none | new analytics-pbi-mobile-fabric-apps (unconfirmed) |
| /fabric/fundamentals/whats-new | yes (saved to disk) | Preview and GA tables | release-tracker section, not walked again; used for scalar UDF (preview) and Eventhouse CMK (GA Sept 2026) evidence; no Terraform or Extensibility Toolkit entry |

### Round 2: monthly Feature Summary blogs (2026-12-15), all HTTP 403 Forbidden via WebFetch

| URL | Fetched in full | Disposition |
| --- | --- | --- |
| https://blog.fabric.microsoft.com/en-us/blog/category/monthly-update | failed: 403 (2 attempts, with and without trailing slash) | none |
| https://blog.fabric.microsoft.com/en/blog/fabric-january-2026-feature-summary | failed: 403 | none |
| https://blog.fabric.microsoft.com/en-us/blog/fabric-january-2026-feature-summary | failed: 403 | none |
| https://community.fabric.microsoft.com/t5/Fabric-Updates-Blog/Fabric-January-2026-Feature-Summary/ba-p/5172360 | failed: 403 | none |
| https://community.fabric.microsoft.com/t5/Power-BI-Updates-Blog/Power-BI-September-2026-Feature-Summary/ba-p/5325831 | failed: 403 | none |
| https://powerbi.microsoft.com/en-us/blog/category/features/ | failed: 403 | none |

The 403 is host-wide, so other months were not individually requested and no per-month table exists. Search excerpts were used only to find URLs. Power BI archive Jan to Oct 2026 was read by the prior pass.

## 4. Part B conflict re-verification

| # | Topic | Row id(s) | URLs read (all full) | Verdict |
| --- | --- | --- | --- | --- |
| 1 | Terraform provider stage | ops-terraform-provider | cicd/cicd-overview; fundamentals/understand-best-practices-fabric-cicd; rest/api/fabric/articles/; release-plan/shared-experiences (shell only) | unresolved conflict (no Learn label vs stale 2024 release-plan entry) |
| 2 | Extensibility Toolkit stage and WDK relation | ops-extensibility-toolkit | extensibility-toolkit/extensibility-toolkit-overview; workload-development-kit/development-kit-overview | correct: availability unconfirmed to ga (absence of label), action blocked to update; toolkit is "the modern evolution of the Workload Development Kit" |
| 3 | Warehouse scalar UDFs | analytics-warehouse-scalar-udfs | develop-scalar-functions; how-to-inline-udf; T-SQL CREATE FUNCTION view=fabric; fundamentals/whats-new | unresolved conflict (tracker says preview, articles unlabeled) |
| 4 | External data sharing | ops-external-data-sharing | governance/external-data-sharing-overview; governance/external-data-sharing-enable; admin/tenant-settings-index | unresolved conflict (tenant-setting text says preview) |
| 5 | Eventhouse CMK and BYOK half | ops-workspace-cmk-eventhouse-and-byok | real-time-intelligence/eventhouse-encryption; security/workspace-customer-managed-keys; fundamentals/whats-new | Eventhouse half GA (split to new row ops-workspace-cmk-eventhouse); BYOK-capacity half "(preview)": correct existing row to public-preview |
| 6 | Snowflake mirroring cap | dm-mirror-snowflake | mirroring/snowflake; mirroring/snowflake-limitations | cap still stated, 1,000 tables, on the limitations page only; main article does not state it; correct restrictions text |
