# Item 3 sources (read date 2026-12-15)

All URLs are under https://learn.microsoft.com unless noted. "Yes" = fetched in full with microsoft_docs_fetch this pass. "Linked" = appears in a fetched page's link list and was classified from context, page unopened. "Earlier" = read in a prior pass per the matrix `read:` note, not refetched.

## 1. OneLake (analytics-facing)
| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| /fabric/onelake/onelake-overview | yes | none | landing; children below |
| /fabric/onelake/onelake-shortcuts | earlier | none | analytics-onelake-shortcuts-core |
| /fabric/onelake/onelake-shortcut-security | earlier | none | analytics-lakehouse-delegated-onelake-shortcuts |
| /fabric/onelake/onelake-iceberg-tables | yes | none | analytics-onelake-iceberg-delta-virtualization |
| /fabric/onelake/table-apis/table-apis-overview | yes | "additional table metadata API (preview)", "Table read API (preview)" | analytics-onelake-table-apis-iceberg-rest; analytics-onelake-table-read-api |
| /fabric/onelake/table-apis/additional-table-metadata | yes | "(preview)", public preview banner | NEW analytics-onelake-additional-table-metadata-api |
| /fabric/onelake/onelake-file-explorer | yes | none | analytics-onelake-access-file-explorer-adls-apis |
| /fabric/onelake/onelake-access-api | yes | none | analytics-onelake-access-file-explorer-adls-apis |
| /fabric/onelake/unify-data | yes | none | not a capability (decision guide) |
| /fabric/onelake/onelake-azure-synapse-analytics | yes | none | not a capability (tutorial) |
| /fabric/onelake/onelake-azure-storage-explorer | yes | none | not a capability (tutorial) |
| /fabric/onelake/onelake-azure-databricks | yes | none | not a capability (tutorial); links Databricks catalog federation (analytics-onelake-databricks-catalog-federation) |
| /fabric/onelake/onelake-foundry-knowledge | yes | none | NEW analytics-onelake-foundry-knowledge-source (unconfirmed, conflict) |
| /fabric/onelake/onelake-disaster-recovery | yes | none | ops-onelake-dr-geo-replication; soft delete part -> NEW ops-onelake-file-level-soft-delete |
| /fabric/onelake/configure-soft-delete | yes | none | NEW ops-onelake-file-level-soft-delete |
| /fabric/onelake/soft-delete (recover) | linked | not seen | how-to under ops-onelake-file-level-soft-delete |
| /fabric/onelake/onelake-diagnostics-overview | linked | not seen | ops-onelake-diagnostics |
| /fabric/mirroring/overview | linked | not seen | dm- mirroring rows (dm lane) |
| /fabric/governance/onelake-catalog-overview | linked | not seen | ops-onelake-catalog-explore-govern-secure-overview |

## 2. OneLake security
| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| /fabric/onelake/security/get-started-security (served as fabric-onelake-security, "Data security in OneLake") | yes | "Enforce OneLake security in authorized third-party engines (preview)" | ops-onelake-security-data-access-roles; ops-onelake-security-authorized-third-party-engines |
| /fabric/onelake/security/fabric-onelake-security | yes (same content as above) | same | same |
| /fabric/onelake/security/create-manage-roles | yes | none | ops-onelake-security-data-access-roles |
| /fabric/onelake/security/data-access-control-model | yes | none | ops-onelake-security-data-access-roles |
| /fabric/onelake/security/read-secured-data | yes | engine table: GA for Fabric engines; Public preview for Foundry IQ, authorized engines, Table Read API | ops-onelake-security-rls-cls; ops-onelake-security-authorized-third-party-engines; analytics-onelake-table-read-api; conflict on Foundry |
| /fabric/onelake/security/sql-analytics-endpoint-onelake-security | yes | none | ops-onelake-security-sql-endpoint-modes |
| /fabric/onelake/security/onelake-security-integrations-overview | yes | "(preview)" in title | ops-onelake-security-authorized-third-party-engines |
| /fabric/onelake/security/table-column-row-security | yes (round 2) | none | ops-onelake-security-rls-cls (ga confirmed) |
| /fabric/onelake/security/row-level-security-syntax | yes (round 2) | none | not a capability (syntax reference) |
| /fabric/onelake/security/onelake-security-integrations-external-engines | yes (round 2) | title "(preview)"; legacy API deprecated, disabled 2027-07-01 | ops-onelake-security-authorized-third-party-engines (public-preview confirmed) |
| /fabric/onelake/security/authorized-access-for-principal-reference | yes (round 2) | "(deprecated)"; replacement API preview | not a capability (deprecated API contract) |
| /fabric/onelake/security/troubleshoot-onelake-security-for-sql-analytics-endpoints | yes (round 2) | none | not a capability (troubleshooting) |
| /fabric/onelake/security/best-practices-secure-data-in-onelake | yes (round 2) | none | not a capability (best practices) |
| /fabric/onelake/onelake-shared-access-signature-overview | yes (round 2) | none | NEW ops-onelake-user-delegated-sas |
| /fabric/onelake/how-to-create-a-onelake-shared-access-signature | yes (round 2) | none | ops-onelake-user-delegated-sas (how-to) |
| /fabric/onelake/onelake-manage-inbound-access | yes (round 2) | none | not a capability (OneLake view of ops-workspace-private-link) |
| /fabric/onelake/onelake-manage-inbound-access-trusted-resources | yes (round 2) | none | ops-workspace-ip-firewall (resource-instance half) |
| /fabric/onelake/onelake-manage-outbound-access | yes (round 2) | none | not a capability (OneLake view of ops-outbound-access-protection-core) |
| https://learn.microsoft.com/en-us/fabric/onelake/toc.json | yes, WebFetch (round 2) | n/a | child list for sections 1 and 2 |

## 3. Domains, endorsement, tags, metadata scanning, protection policies, DLP, Fabric policies
| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| /fabric/governance/governance-compliance-overview | yes | "live view (preview)" for Purview Data Map only | landing |
| /fabric/governance/domains | yes | tenant setting "Allow tenant and domain admins to override workspace assignments (preview)" | ops-domains-subdomains |
| /fabric/governance/domain-default-sensitivity-label | yes | tenant setting "...default sensitivity labels for their domains (preview)" | ops-domain-default-sensitivity-label (public-preview confirmed) |
| /fabric/governance/endorsement-overview | yes | none | ops-endorsement |
| /fabric/governance/tags-overview | yes | none | ops-tags |
| /fabric/governance/metadata-scanning-overview | yes | none | ops-metadata-scanning |
| /fabric/governance/information-protection | yes | none | ops-sensitivity-labels-default-mandatory; NEW ops-sensitivity-label-inheritance-programmatic |
| /fabric/governance/data-loss-prevention-overview | yes | none | ops-dlp-restrict-access; NEW ops-dlp-policy-tips-and-alerts |
| /fabric/governance/protection-policies-overview | yes | none | ops-protection-policies |
| /fabric/governance/protection-policies-create | yes | portal page "Protection policies (preview)" | ops-protection-policies (public-preview supported) |
| /purview/data-gov-protection-policy | yes | title "(preview)" | ops-protection-policies |
| /fabric/governance/fabric-policies-overview | yes | title "(preview)" | ops-fabric-policies-core |
| /fabric/governance/fabric-policies-external-data-sharing | linked | not seen | ops-fabric-policy-external-data-sharing |
| /fabric/governance/fabric-policies-item-creation | linked | not seen | ops-fabric-policy-item-creation |
| /fabric/governance/fabric-policies-edit-workspace-settings | linked | not seen | ops-fabric-policy-workspace-settings |
| /fabric/governance/fabric-policies-get-started; fabric-policies-rest-api | linked | not seen | not a capability (how-to, REST methods) |
| /fabric/governance/microsoft-purview-fabric | yes | none | intel-dspm-for-ai-copilots-data-agents; IRM excluded; DLP/labels/audit -> rows above |
| /fabric/governance/onelake-catalog-govern; lineage; impact-analysis | linked | not seen | ops-onelake-catalog-govern; ops-lineage-view; ops-impact-analysis |

## 4. External data sharing
| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| /fabric/governance/external-data-sharing-overview | yes | none (stage verdict left to lane 4) | ops-external-data-sharing |
| /fabric/governance/external-data-sharing-enable | yes | none | ops-external-data-sharing |
| /fabric/governance/external-data-sharing-manage | yes | none | ops-external-data-sharing (exclusion: revoke/manage tab) |

## 5. Networking and security
| URL | Fetched in full | Stage label seen | Disposition |
|---|---|---|---|
| /fabric/security/security-overview | yes | none | landing |
| /fabric/security/protect-inbound-traffic | yes | none | ops-tenant-private-link; ops-workspace-private-link; ops-conditional-access (decision guide) |
| /fabric/security/security-managed-vnets-fabric-overview | yes | none | NEW ops-managed-virtual-networks |
| /fabric/security/security-service-tags | yes | none | NEW ops-azure-service-tags |
| /fabric/security/security-lockbox | yes | none | NEW ops-customer-lockbox |
| /fabric/security/security-workspace-level-firewall-set-up | yes | none | ops-workspace-ip-firewall (conflict recorded) |
| /fabric/security/security-managed-private-endpoints-overview | yes | Eventstream link says "(Preview)" | ops-managed-private-endpoints; ops-managed-private-endpoints-eventstream |
| /fabric/security/security-trusted-workspace-access | earlier | "generally available" | ops-trusted-workspace-access |
| /fabric/security/workspace-identity | earlier | none | ops-workspace-identity |
| /fabric/security/security-conditional-access | earlier | none | ops-conditional-access |
| /fabric/security/workspace-outbound-access-protection-eventstream | earlier | preview | ops-oap-realtime-intelligence |
| /real-time-intelligence/eventhouse-encryption | earlier | n/a | lane 4 (CMK/BYOK) |
| /fabric/security/toc.json | yes, WebFetch (round 2) | n/a | child list: 79 entries |
| /fabric/security/security-private-links-overview | yes (round 2) | none (Healthcare data solutions (preview) is an item inside) | ops-tenant-private-link (ga ok) |
| /fabric/security/security-workspace-level-private-links-overview | yes (round 2) | none | ops-workspace-private-link (ga ok) |
| /fabric/security/security-managed-private-endpoints-overview (re-read via WebFetch) | yes (round 2) | Eventstream link "(Preview)" only | ops-managed-private-endpoints (ga ok) |
| /fabric/security/workspace-outbound-access-protection-overview | yes (round 2) | "dbt Job (preview)", "Real-Time Events (preview)" in table | ops-outbound-access-protection-core (ga ok); ops-oap-list-networking-policies-admin-api |
| /fabric/security/workspace-customer-managed-keys | yes (round 2) | none; "Deployment plan (preview)", BYOK capacities "(preview)" inside | ops-workspace-customer-managed-keys (ga ok); Eventhouse BYOK verdict left to lane 4 |
| /fabric/security/security-workspace-level-firewall-overview | yes (round 2) | none | ops-workspace-ip-firewall (CORRECTION unconfirmed -> ga) |
| /fabric/admin/tenant-settings-index | yes (round 2) | no preview mark on the IP firewall row | ops-workspace-ip-firewall; ops-tenant-settings-networking-encryption |
| /fabric/admin/service-admin-premium-multi-geo | yes (round 2) | none | NEW ops-multi-geo |
| /fabric/security/security-fundamentals | yes (round 2) | none | not a capability (concept) |
| /fabric/security/security-feature-availability | yes (round 2) | per-item "Preview" markers in matrix | ops-security-feature-availability-matrix |
| /fabric/security/power-bi-security | yes (round 2) | none | not a capability (concept) |
| /fabric/security/permission-model | yes (round 2) | none | ops-item-permissions-and-sharing |
| /fabric/security/security-privileged-identity-management | yes (round 2) | none | not a capability (Entra PIM how-to) |
| /fabric/security/workspace-identity-authenticate | yes (round 2) | none | ops-workspace-identity (how-to) |
| /fabric/security/fabric-managed-identity-overview; -permissions; -create; -use; -support | yes, all five (round 2) | all five titled "(preview)", banner "This feature is in preview" | NEW ops-fabric-managed-identity |
| /fabric/security/white-paper-landing-page | yes (round 2) | none | not a capability |
| /fabric/security/fabric-allow-list-urls; power-bi-allow-list-urls | yes, both (round 2) | none (one scope "(preview)" in a table) | not a capability (reference) |
| /fabric/security/security-inbound-overview | yes (round 2) | none | not a capability (overview of ops-tenant-private-link, ops-workspace-private-link) |
| /fabric/security/security-private-links-use | yes (round 2) | none | ops-tenant-private-link (how-to) |
| /fabric/security/security-workspace-enable-inbound-access-protection | yes (round 2) | none | ops-workspace-inbound-access-protection (ga ok) |
| /fabric/security/security-workspace-level-private-links-support | yes (round 2) | per-item "(preview)" (SQL database, materialized lake views) | ops-workspace-private-link (support matrix, excluded) |
| /fabric/security/security-workspace-level-private-links-set-up | yes (round 2) | none | ops-workspace-private-link (how-to) |
| /fabric/security/security-tenant-workspace-private-links-same-tenant | yes (round 2) | none | ops-workspace-private-link |
| /fabric/security/security-cross-tenant-communication | yes (round 2) | none | ops-cross-tenant-workspace-private-link (ga ok) |
| /fabric/security/security-cross-workspace-communication | yes (round 2) | none | not a capability (concept) |
| /fabric/security/security-workspace-private-links-example-notebook; -example-pipeline; -example-on-premises-data-gateway; -example-power-bi-virtual-network | yes, all four (round 2) | none | not a capability (examples) |
| /fabric/security/security-fabric-multi-workspace-api-overview | yes (round 2) | none | not a capability (API overview) |
| /fabric/security/security-managed-private-endpoints-create | yes (round 2) | none | ops-managed-private-endpoints (how-to) |
| /fabric/security/connect-to-on-premise-sources-using-managed-private-endpoints | yes (round 2) | "Private Link Service Direct Connect (Preview)" section | ops-managed-private-endpoints; direct-connect section excluded (note) |
| /fabric/security/workspace-outbound-access-protection-tenant-setting; -set-up; -allow-list-endpoint | yes, all three (round 2) | none | ops-outbound-access-protection-core (how-to) |
| /fabric/security/workspace-outbound-access-protection-allow-list-connector | yes (round 2) | UI step "Data connection rules (preview) section" | ops-oap-data-connection-rules (ga kept; conflict recorded) |
| /fabric/security/workspace-outbound-access-protection-data-engineering; -data-factory; -data-warehouse; -graph; -mirrored-databases; -onelake; -semantic-models; -power-bi-reports; -paginated-reports; -activator; -fabric-maps | yes, all eleven (round 2) | none (data-factory lists dbt Job "(preview)") | ops-outbound-access-protection-core (per-workload detail); Maps: conflict recorded |
| /fabric/security/workspace-outbound-access-protection-eventhouse | yes (round 2) | GA statement | ops-eventhouse-outbound-access-protection (ga ok) |
| /fabric/security/workspace-outbound-access-protection-data-science | yes (round 2) | "With this preview" | ops-oap-data-science (public-preview ok) |
| /fabric/security/workspace-outbound-access-protection-operations-agent; -data-agent | yes, both (round 2) | titles "(preview)" | ops-oap-agents (public-preview ok) |
| /fabric/security/workspace-outbound-access-protection-mirrored-catalogs-snowflake-database | yes (round 2) | "in preview" | ops-oap-mirrored-catalogs-snowflake (public-preview ok) |
| /fabric/security/workspace-outbound-access-protection-eventstream (round 1 "earlier", re-read) | yes (round 2) | title "(preview)" | ops-oap-realtime-intelligence (public-preview ok) |
| /fabric/security/workspace-outbound-access-protection-queryset; -dashboard; -real-time-events | yes, all three (round 2) | "is in preview" in each | folded under ops-oap-realtime-intelligence (exclusion) |
| /fabric/security/security-b2b | yes (round 2) | none | not a capability (note on guest sharing) |
| /fabric/security/service-admin-row-level-security; service-admin-object-level-security | yes, both (round 2) | none | not a capability (Power BI security, exclusion) |
| /fabric/security/reliability-fabric; experience-specific-guidance | yes, both (round 2) | none; "User-managed redundancy with Git integration (in public preview)" inside guidance | ops-onelake-dr-geo-replication; guidance excluded |
| /fabric/security/security-scenario | yes (round 2) | none | not a capability (scenario) |
| /fabric/security/security-trusted-workspace-access; workspace-identity; security-conditional-access (round 1 "earlier", re-read) | yes (round 2) | "generally available" (TWA, workspace identity) | ops-trusted-workspace-access; ops-workspace-identity; ops-conditional-access (ga ok) |
| /fabric/security/security-workspace-level-firewall-set-up (re-read) | yes (round 2) | none | ops-workspace-ip-firewall (unconfirmed -> ga) |
| /purview/dlp-powerbi-get-started; /purview/live-view | linked | not seen | Purview-side, excluded |

Round 2 method note: pages were fetched in full either with WebFetch (tool returned the full page markdown) or with temp/capability-matrix-enumeration/fetchpage.py (HTTP GET of the public Learn page, text saved under temp/capability-matrix-enumeration/pages/, stage keywords printed). Fetched 2026-12-15. No fetch failed. security/toc.json and onelake/toc.json were fetched with WebFetch, whose result is a processed rendering of the JSON, not raw bytes.
