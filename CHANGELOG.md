# 📋 Changelog

> **Last Updated:** 2026-09-15 | **Version:** 3.2.0 | **Status:** Active

<div align="center" markdown>

![Changelog](https://img.shields.io/badge/📋_Changelog-Keep_a_Changelog-blue?style=for-the-badge)
![SemVer](https://img.shields.io/badge/🔢_Versioning-SemVer_2.0-green?style=for-the-badge)
![Phase](https://img.shields.io/badge/🎯_Phase-15_Complete-purple?style=for-the-badge)

</div>

---

## 📑 Table of Contents

- [🔮 Unreleased](#-unreleased)
- [🏷️ 3.2.0 — Fabric DR Guidance, Capability Pages & Migration Guides](#️-320---2026-09-15)
- [🏷️ 3.1.0 — Phase 15: Layout, Visual Impact & CSA-in-a-Box Content](#️-310---2026-05-05)
- [🏷️ 3.0.0 — Phase 14: One-Stop Shop Completion](#️-300---2026-04-27)
- [🏷️ 2.2.0 — Phase 12: Documentation Gap Remediation](#️-220---2026-04-21)
- [🏷️ 2.1.0 — Phase 11: Audit Remediation](#️-210---2026-04-15)
- [🏷️ 2.0.0 — Phases 9 & 10: Fabric Modernization](#️-200---2026-04-13)
- [🏷️ 1.2.0 — Tutorials & Docs Site](#️-120---2025-01-28)
- [🏷️ 1.1.0 — Docker & Power BI](#️-110---2025-01-21)
- [🏷️ 1.0.0 — Initial Release](#️-100---2025-01-21)
- [📊 Version History Summary](#-version-history-summary)

---

All notable changes to the Microsoft Fabric Casino/Gaming POC will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## 🔮 [Unreleased]

### Added

- Companion scripts for migration tutorials 41 to 45 (2026-12-22, #280). The 27 scripts that the tutorials told readers to run now exist, with shared code in `docs/tutorials/_migration_common/`, and the steps that called five others were rewritten. Every new script has a `--mock-mode`; the live paths have not been run against a real source. `scripts/check_tutorial_commands.py` and a contract test fail when a tutorial runs a script that does not exist. Missing-script references in Tutorials 12, 39 and 40 were replaced, and Tutorial 21 now says which generator to upload.
- Capability matrix open stages re-read (2026-12-21, #253). The 10 conflict entries left open on 2026-12-17 were checked against Learn, the release tracker and the full text of the 20 monthly feature summary posts for 2026. Three rows changed stage: OneLake files as a Foundry knowledge source and the Extensibility Toolkit are GA, and Fabric Apps built-in metrics are public preview. OAP data connection rules stay GA, and that conflict is now settled. The catalog mirrors, the other Fabric Apps rows, workspace IP firewall rules, external data sharing, the Terraform provider and AI functions in notebooks stay open, each with what would settle it. The Extensibility Toolkit page and `whats-new.md` were updated to match.
- Four capability-refresh demo groups for 13 matrix rows (2026-12-19, #249, #250, #251, #252): `data-movement/09-event-triggers-schema-checks`, `analytics/09-warehouse-security-openrowset-search`, `operations/10-recovery-windows` and `analytics/10-table-health-mlv-files-hot-cache`. Local simulations, not executed in Fabric. The matrix now has 37 groups and 450 rows with a demo. `metadata.counts` is recounted (it said 579 rows, the file had 587), and a contract test fails when it drifts.
- SAP to Fabric migration (2026-12-18, #257). Tutorial 58 covers assessment, extraction paths, HANA object mapping, DirectQuery to SAP HANA as an interim pattern, and validation and cutover; `migration-patterns.md` gains an SAP section. The new use case `sap-sales-finance-migration` generates 12 SAP-shaped tables (`sap_erp` dataset key) and rebuilds two HANA calculation views as gold tables: revenue converted at the `TCURR` rate in force, and a GL P&L over a three-level account hierarchy. It was deployed live with synthetic data: `validate` is green, the P&L reconciles to the BSEG lines at every level, and the Data Agent answered the hub question correctly. The capability matrix has 8 new SAP rows, and the Demo Hub has a card for the use case.
- Demo DLP policy as code and governance state on hub cards (2026-12-17, #233, #232). `python -m scripts.demo_deploy.dlp plan|apply|status` manages the one demo Purview DLP policy, scoped to the isolated workspace, and writes a rollback snapshot before any change. `status --audit` reads rule matches from the audit log. A live recheck on 2026-12-17 found 4 rule matches and 3 alerts for the policy. Demo Hub cards show each demo's governance state.
- Demo data with history, spread and state maps (2026-12-18, #239, #238, #242). A use-case manifest can set `history_days`, so 11 demos now generate 7 months to 3 years of data with a trend on the overview. Casino churn and preferred game, fraud decisions, media sessions and segments, environment sectors and water tiers, energy loss and SBA lender tiers now vary. Six reports have a states-only map with territories in a bar beside it, and the 18 NOAA weather stations are invented. All changed demos were redeployed and re-measured; the causes are listed in `PRPs/shipped/demo-data-depth-and-maps.md`.
- Capability matrix follow-ups (2026-12-17, #235). The Fabric monthly feature summaries for 2026 were compared with the matrix by heading, which grew it from 561 to 579 rows and changed seven stages: Copy job to SCD Type 2, Snowflake CDC and custom capture instance names are GA, as are the lakehouse maintenance activity and the data agent topics; warehouse scalar functions and the on-demand compute page are public preview. All 142 rows without a demo or a repo page now have a decision in the [ownership page](docs/validation/fabric-capability-ownership.md), the recorded source conflicts are decided or open in #253, and four demo groups are planned in #249 to #252. Adds feature pages for eventhouse shortcuts and storage, semantic model Premium features, and notebook and Spark features. Nothing was run in Fabric.
- GCC High targeting (#178): Bicep private-link DNS zones and the Fabric, Power BI and login hosts in the hitchhikers-guide notebooks and `bronze/19` now follow the selected cloud. Adds a `cloudProfile = 'GccHigh'` option, an example `usgovvirginia` parameter file and a `cloud` input on the infra workflow. Not tested in GCC High; commercial defaults are unchanged.
- Multi-page reports for the 22 non-VA use cases (2026-12-16, #181). Each manifest now has a hand-written `report:` block with three or four pages (an overview, a "why" page, a worklist and, for most, a topic page) in place of the generated default. All 22 were deployed to a demo tenant with synthetic data, and every page was exported and reviewed. Finding titles were checked against the deployed model; the queries and results are in `validation/report_titles/`. Charts whose data does not vary were replaced, and titles stay neutral where a finding would rank a real company, program or place.
  - `python -m scripts.demo_deploy deploy <id> --report-only` updates the semantic model and report of a deployed use case without re-running the pipeline.
  - `python -m scripts.demo_deploy.report_export <id>` exports every report page to PNG or PDF (dry run unless `--apply`).
  - The report contract tests cover every manifest and reject a visual whose column cannot filter its measure.
- The five demos that attach figures to real organizations now use invented company, airline, airport, park and tribal unit names in the tutorials, generator reference, semantic model description and sample CSV (2026-12-16, #237).
- Capability matrix source-universe walk (2026-12-15, #185). The coverage matrix was checked against the Microsoft Learn tables of contents for the 20 sections that had been only partly read: 18 are now fully enumerated, and the matrix grew from 459 to 561 rows. Five stage corrections were applied (two capabilities are retired or retiring, and their walkthroughs now say so), and 26 conflicts between official sources are recorded without picking a side. The 102 new rows have no demo, and 79 have no repo page yet. Nothing was run in Fabric. See the [audit](docs/validation/fabric-capability-audit.md#source-universe-walk-2026-12-15).
- Governance and safe public sharing (2026-12-14). Simulated locally, then partly run live on 2026-12-14 and 2026-12-15 in a demo tenant with synthetic data. A Purview DLP policy flagged the lakehouses of the deliberately over-wide demo; no alert was seen. Not executed in Fabric: publishing to web, any Fabric tenant setting change, protection policies, endorsement, the portal walkthrough steps and object-level security in a live model. See [Live evidence](docs/use-cases/governance/public-health-safe-sharing.md#live-evidence-2026-12-14).
  - Docs: feature pages `public-sharing-exposure-controls.md`, `fabric-tags.md` and `sensitivity-labels-information-protection.md`; security best practices `preventing-public-data-exposure.md` and `public-release-approval-and-incident-runbook.md`; cross-links from the tenant settings reference, Tutorial 07 and the capability matrix, audit and ownership pages.
  - Demo group `operations/safe-public-sharing` (walkthrough 09), with an offline model exposure scanner, an embed-code sweep, TMDL fixtures and a dry-run cloud smoke script.
  - Deployer governance: `python -m scripts.demo_deploy governance plan|apply|restore|scan` and `deploy --governance plan|apply`. Plan is the default and makes no network call; apply writes a snapshot first. New manifest keys `governance:` and `hub: false`; central defaults in `governance_defaults.yaml`. See [Demo Hub governance](docs/demo-hub/governance.md).
  - Use cases `public-health-safe-sharing` (governed, aggregate-only model) and `public-health-overwide-antipattern` (a deliberate anti-pattern, isolated, `hub: false`), with synthetic generator `public_health_reporting.py`, three notebooks and tests.
- Demo Hub: in-app **Setup guide** for every demo that is blocked on operator config or setup. Those are the five Fabric Platform Monitoring Jumpstarts, Fabric Cost Analysis, VA Knowledge Graph and Fine-Grained Security. Each card and demo page gets a Setup guide button that opens `#/setup/<slug>`. The page holds:
  - prerequisites, then numbered steps with portal and Learn links;
  - deep links to the workspace's own items, resolved from the catalog at run time;
  - copyable Azure CLI, PowerShell, KQL and T-SQL snippets (placeholders only, with secrets read from a prompt);
  - a verify step, gotchas, sources, and per-step done checkboxes saved in the browser.

  Steps that call the Fabric REST API are flagged "Run from a laptop" for tenants with tenant-level Private Link. Content is taken from fabric-platform-monitoring v0.2.3, fabric-toolbox FCA `Deploy.md` and Microsoft Learn, read on 2026-12-11. The guides have not been executed end to end in a tenant. A spec fails the build if a config or setup demo has no guide, or if a guide holds a GUID or app host.
- `scripts/demo_deploy/extras/fpm_inventory_repair.py` publishes the `fpm-fabric-inventory` items that the Jumpstart install leaves out: the "Platform Monitoring" KQL dashboard and the three refresh pipelines. It rewrites the source repo's logical ids to the deployed items' ids, resolved by name. It is a dry run by default and needs `--apply` to publish. A read-only dry run against the demo tenant resolved all four items; `--apply` has not been run.
- `docs/best-practices/external-data-sharing-identity-acceptance.md`, a new guide, "External Data Sharing: Identity, Acceptance, and Operational Continuity". It covers:
  - a decision matrix for shared mailbox vs. security group vs. named user vs. shared account vs. service principal;
  - provider/consumer direction, permissions and tenant prerequisites;
  - delegated scopes vs. app-only authentication, and portal vs. API support;
  - an illustrative create → invitation details → accept API outline;
  - operational controls, an inventory template, freshness monitoring and a Lab validation runbook (not executed);
  - continuity and cutover, and regulated-data safeguards.

  It is cited to Microsoft Learn pages read on 2026-12-10, and no tenant testing was performed. It is linked from the Security nav group, the Best Practices index, Data Sharing & Federation, Identity & RBAC Patterns, and the External Data Sharing feature page. The corrections to those two best-practice pages are listed under Fixed below.
- CI now runs the `demo_deploy` tests and a blocking mypy check over `scripts/demo_deploy/` (#198); two existing type errors there were fixed.
- Demo Hub: the GitHub Actions deploy was verified end to end under OIDC (#199): preflight passed, 4 use cases deployed with their reports and data agents, the hub published and rendered, and the public run log held no tenant, capacity, workspace or item ids. The docs now cover the service principal's capacity role, which was measured: capacity contributor (through an SP-only group) was not enough and preflight failed, so the role stays capacity admin (#197). They also cover the access and consent that the hub's KPI strips need after a service-principal deploy.
- Demo Hub: push-button `python -m scripts.demo_deploy hub up/down/status` deployment of demo workspaces and a catalog-driven Fabric App hub, a `deploy-demo-hub` GitHub Actions workflow, and a Pages walkthrough under `docs/demo-hub/`. The workflow takes the capacity id from the `FABRIC_CAPACITY_ID` environment secret (not a dispatch input), and `hub up` masks every recorded workspace and item id, the tenant id and the hub host in Actions logs, which are public on public forks. In Actions, `hub up` signs in again with a fresh GitHub OIDC token during long runs (the first one expires within minutes), and the walkthrough covers immutable OIDC subject claims and the service principal's capacity role. Under a service principal the post-refresh DAX smoke is reported as skipped (executeQueries does not support SPs on SSO-enabled Direct Lake models), so the report and data agent still deploy.
- Fabric capability refresh (PRP `fabric-capability-refresh`, PR #184):
  - A dated coverage matrix `docs/validation/fabric-capability-coverage.yaml` (457 rows, cutoff 2026-12-05), with audit, ownership and results pages under `docs/validation/`.
  - 27 new and 61 reconciled feature pages.
  - 4 demo bundles and 32 locally validated demo groups under `scripts/demos/fabric-capability-refresh/`, with walkthroughs under `docs/tutorials/capability-refresh/`. None has been executed in Fabric.
  - New contract tests `tests/test_fabric_capability_coverage.py` and `tests/test_fabric_capability_demos.py`.
  - CI: mypy is now blocking after its 124 pre-existing generator errors were fixed, and ruff covers the demo code.
- VA mission showcase: 31 synthetic VA use cases (12 flagships) with generators, medallion notebooks, demo_deploy manifests, AI flagships (Document Intelligence, Foundry benefits assistant, data agents), real-time IT ops, and governance guidance. Landing page at `docs/use-cases/va/index.md`, new VA Mission nav group and use-case category card.
- US Government cloud coverage: new `docs/features/fabric-us-government.md` hub (Commercial / Commercial-for-GCC / GCC High / DoD comparison, GCC High workload and not-supported matrix, repo feature mapping) and `docs/decisions/fabric-cloud-environment.md` decision record, under a new Architecture → US Government Cloud nav group; `docs/features/whats-new.md` gains a December 2026 entry.
- Demo pack (`scripts/demo_deploy`): three synthetic demos - Program Command Center, Power BI Usage & Adoption, Veteran Access Explorer - each with bronze/silver/gold notebooks (59-61), a manifest and a Data Agent; manifests gain an optional `workspace:` key that overrides the default `UC - <title>` workspace name.
- Every use case is deployable as a working Fabric demo (`scripts/demo_deploy`): generators wired, notebook chains fixed, Direct Lake model + report + Data Agent per use case, local Spark harness, CI contract guards. Each `docs/use-cases/*.md` page gains a "Deploy this demo" block; dead notebook links and renamed gold table references corrected.
- `docs/demo-resources.md`, a new "Demos, Samples & Accelerators" page: Fabric Jumpstart, the Fabric Demo Gallery, public healthcare samples, and how to deploy this repo's own use-case demos (#173).
- `docs/field-questions.md` — §6.7 rewritten as "Where are the public SLA and compliance documents, and how do we raise a request with Microsoft?": links the public SLA for Online Services, how-to-read-an-SLA guidance, per-component SLA note, compliance offerings + Service Trust Portal + Trust Center, and the Azure support-request process. No longer recommends specific non-public items to request.
- `docs/field-questions.md` — new §6 "Fabric Disaster Recovery — Enterprise DR Strategy for a Regional Outage": field Q&A covering all six customer concerns (conflicting guidance, post-failover state, customer recovery responsibilities, DR testing feasibility, failback, cost-vs-risk) plus a "what to confirm with Microsoft in writing" list. Australia East context; cross-links the DR authoritative-answers doc and both runbooks. Version → 1.1.0.
- `docs/features/whats-new.md` — rolling "What's New in Microsoft Fabric" release tracker (Sept/Aug/Jul 2026 highlights), grounded in Microsoft Learn, with per-feature GA/preview status and links to where this repo already covers each capability. Registered in the Feature Catalog nav.
- `docs/best-practices/fabric-dr-authoritative-answers.md` — new §7 "Two details customers routinely miss": OneLake **soft delete** (7-day retention, independent of the DR toggle) and **BCDR billing** (BCDR Storage + higher write CU consumption, with per-tier CU rates), plus supporting sources.

### Changed

- One-off link failures no longer block the docs build (2026-12-22). The first `main` run after #273 failed on four timeouts, and its re-run on a 502, all from sites that load normally, so Pages did not deploy. Timeouts are now listed in the job summary without failing it, and the per-request timeout is 30 seconds. When the lychee pass fails, `docs.yml` waits a minute and re-checks only the failed URLs (successes are cached); the job fails only if a link fails both times.
- Docs link checks now fail the build (2026-12-21, #273). `docs.yml` runs on pull requests too (build and checks only; it deploys only from `main`). The internal check is now `scripts/check_internal_links.py`, which ignores links inside fenced and inline code, so the style guide's syntax examples no longer count. Lychee settings and each exclusion, with its reason, are in `lychee.toml`, and results are cached for a day. 248 dead or moved external URLs were replaced (most were Microsoft Learn pages that moved) and 24 were removed or reworded, including EJScreen, which now points at EPA's archived snapshot. Hosts that refuse automated clients are excluded only after each linked page was opened in a browser.
- Governance demo evidence (2026-12-21, #269): the over-wide Direct Lake model, owned by a person and refreshed from the Fabric portal, got no Purview DLP match in the 2 hours 11 minutes after the refresh, while an import-mode copy refreshed the same way matched within seconds. Learn does not mention Direct Lake. Recorded on the public health safe sharing page and in the DLP conditions table of the public data exposure guide.
- Governance demo evidence (2026-12-21, #255): Purview DLP matched the import-mode copy of the over-wide model when a person refreshed it from the Fabric portal, 11 seconds after the refresh ended. The 2026-12-17 copy, refreshed through the REST API, had no match. The Direct Lake model has still never matched. Recorded on the public health safe sharing page.
- The minimum Python is now 3.11.5 (was 3.10, which reached end of life in October 2026), so that `uv.lock` can drop the vulnerable versions it kept for 3.10: Pillow 13.0.0, filelock 4.5.3, soupsieve 4.1.5, tornado 6.6.2, setuptools 84.2.1 and jupyter-server 2.21.3. This clears the 91 Dependabot alerts on `uv.lock`, 5 of them critical. CI unit tests run on 3.11 and 3.13, the setup and environment scripts check for 3.11.5, and the docs that said 3.10+ say 3.11.5+. `requirements-docs.txt` asks for Pillow 13.
- Demo Hub setup guides for Fabric Platform Monitoring were corrected after the Fabric Inventory and Activity Events Jumpstarts were set up end to end in the demo tenant on 2026-12-11. There, all four refresh pipelines ran from Spark and filled their KQL databases. The changes:
  - **Private vault path.** For vaults that a policy keeps private, the guides add secret writes through Azure Resource Manager and a managed private endpoint step from the workspace to the vault.
  - **Private Link note softened.** Spark admin API calls succeeded under tenant-level Private Link, so the guides no longer say those calls are expected to be blocked.
  - **Kusto URIs.** The guides note that the shipped variable library's Kusto URIs point at the upstream author's cluster.
  - **Schedules.** The guides add schedule guidance for small capacities, including a once-a-day DAILY mode for Activity Events.
  - `fpm_inventory_repair.py --apply` has now run and been verified.
- Phase 14 PRP (`PRPs/shipped/phase14-one-stop-shop.md`) closed as shipped: its acceptance criteria are reconciled with evidence and published via PR #183 (closes issue #165). Azure what-if, live sample-app demos and Mermaid browser rendering remain unverified and are not claimed.
- Great Expectations domain suites now validate deterministic records from their canonical generators; the runner no longer pairs suites with documentation sample CSVs.
- Use-case docs now name only notebooks and gold tables that exist, replacing invented notebook sequences with the real bronze, silver and gold chains. A documentation contract test enforces it (#170).

### Security

- Demo Hub lockfile: koa 3.3.1 (GHSA-hmmp-q352-cg4j), plus newer axios (GHSA-6746-99mh-37fc) and parse5 (GHSA-wp8c-jm64-5g84). `npm audit` still reports the semver and zod copies inside `@microsoft/rayfin-tools-common`; its only fix is a breaking downgrade of the Rayfin packages.
- Demo Hub development dependencies: `demo-hub/package.json` overrides the versions the Rayfin CLI 2.0 pins (tar 8, tedious 20, @azure/msal-node 7, glob 14, minimatch 11), and the lockfile picks up body-parser 2.4.0 and semver 7.8.6. This clears the 25 Dependabot alerts on `demo-hub/package-lock.json`. The newest Rayfin CLI (2.1.0) still pins the old versions, so drop the overrides once a release allows the fixed ones. The CLI code that uses each package (template archive extraction and its path and link checks, connector file search, the sign-in request, the SQL connection) was run on Node 22 and 26; a real sign-in and `rayfin up` were not.

### Fixed

- Tutorial 41's `01_assessment.py` lists pipelines and notebooks from a live Synapse workspace. Before, live mode returned only SQL pools and logged a warning. It now needs `azure-synapse-artifacts`, `six` and a Synapse RBAC role that can read published artifacts, and it exits with an error if it cannot read them. The tutorial's three commands for this script used options it does not have; they now run.
- Tutorial 41's scripts (#283). `01_assessment.py inventory` stops with an error that names the missing option; before, it wrote an invented inventory when the workspace or resource group was missing. Run with no command, it now defaults to `inventory` as documented instead of crashing. `capacity-recommendation` reports a p95 between 500 and 5,000 ms, and says so when the history file has no usable durations. `02_schema_conversion.py` keeps the length of `binary(n)`, maps `rowversion` to `varbinary(8)`, and turns `nvarchar(n)` into `varchar(3n)` (`varchar(max)` over 8,000 bytes), because Fabric counts bytes. CI now lints and format-checks these two scripts and Tutorial 42's `01_delta_compatibility.py`.
- Tutorial 41's `02_schema_conversion.py` maps `tinyint` to `smallint` and keeps the precision of `datetime2(n)`, with a maximum of 6 (#285). Before, it wrote `tinyint` and a bare `datetime2`, which Fabric Warehouse does not support.
- `01_delta_compatibility.py --help` (Tutorial 42) no longer crashes on a Windows console, and Tutorials 34, 35, 36 and 42 no longer mark files that exist as coming soon or planned.
- The Eventhouse private endpoint used `privatelink.kusto.windows.net` in commercial Azure; Microsoft Learn lists a regional zone, `privatelink.{regionName}.kusto.windows.net`, so the zone now takes the cluster's region (#244). The GCC High cells in the hitchhikers-guide notebooks and `bronze/19` now set the Power BI token audience (`https://high.analysis.usgovcloudapi.net/powerbi/api`) and the OneLake host (`onelake.dfs.fabric.microsoft.us`), both from Microsoft Learn. The Fabric token audience and the XMLA host are still not on Learn and still need `ENDPOINT_OVERRIDES`. Not tested in GCC High.
- Agricultural Analytics ranked Mississippi and Oklahoma above Iowa by production value (#254). The USDA generator now puts each crop record in a state that grows the crop, weighted by approximate NASS planted acreage, and sizes acreage and production to that state, with per-commodity yields, prices and units. `gold_usda_state_agriculture` now values only STATE-level production (NATIONAL and COUNTY rows carry a state name and were summed in), and falls back to the commodity's average price for the year when a state has no price row. Before, most production rows had no matching price row and were valued at $0. In a local run of the full notebook chain, Iowa, Illinois and Nebraska lead.
- `demo_deploy.dlp` refuses a live rule whose `AdvancedRule` does not parse or holds a negated condition (#256). Before, such a rule passed as readable when its older condition field still listed the types, and `apply --overwrite-rule` could change it.
- `demo_deploy deploy` syncs the gold SQL endpoint again, up to 3 times, when a gold table has no columns or its sync failed (#259). Before, one missed table failed the first deploy of a new use case at the model step. `--report-only` does the same.
- Demo Hub: the CMS KPI strip no longer stays on `Invalid object name` after a deploy (#209). `hub up` used to start `cms_pipeline` and never check it. Now, after publishing, it waits for the run (at most 60 minutes), syncs the SQL endpoint, refreshes the model, and exits 1 if any of that fails. `hub status` shows the newest run's state, the strip says the data is still loading until then, and the GitHub Actions job timeout is 180 minutes. Checked in Fabric on 2026-12-13.
- `demo_deploy` retries the gold schema query when the SQL endpoint picks it as a deadlock victim, which failed one use case in the 2026-12-13 smoke run.
- Demo Hub prerequisites: the deploy service principal needs only capacity contributor, granted through a security group, not capacity admin (#197).
- `fpm_inventory_repair.py` now also fixes the faults that left "Platform Monitoring" dashboard tiles empty or failing after the data had loaded. Applied to the demo tenant on 2026-12-11, where all 22 tile queries then ran without errors:
  - four tiles read the Activity Events database by a cross-database reference that fails when the two Jumpstarts have separate Eventhouses; the reference now names the cluster, and those tiles are dropped when Activity Events isn't installed;
  - the default time range is 7 days instead of 1 hour;
  - the "Monitoring Extraction Inventory" notebook is patched to select tenant-settings and app columns by name. semantic-link-labs added columns to both, which left `scanTime` null and the `TenantSettings` and `Apps` tables empty (the app columns were added to the patch on 2026-12-12);
  - existing pipelines are left alone, so a rerun can't disturb their schedules.
- Finished the repo rename (#105): the last old-name references now use `Supercharge_Microsoft_Fabric`, and links to the moved Direct Lake setup and report pages no longer return 404.
- Demo Hub status notes: Capacity Events and Workspace Item Events no longer claim to need a service principal and Key Vault. They need a capacity admin and a tenant admin respectively.
- `docs/best-practices/data-sharing-federation.md`:
  - "Cross-tenant: future support planned" is replaced with cited guidance on OneLake external data sharing;
  - the undocumented `POST …/items/{id}/shares` example and the "Write back to shared tables" permission are removed;
  - the decision framework gains the external-sharing branch;
  - the cross-tenant shortcut, label inheritance and RLS limitations are corrected;
  - security and masking notes now state that provider governance doesn't transfer to the consumer tenant;
  - the `FabricSharingLogs` query is labelled illustrative.
- `docs/best-practices/identity-rbac-patterns.md`: new notes that group-managed access does not mean a group can be an external-share recipient, and that workspace identity, Azure managed identity and application service principals aren't interchangeable across tenants.
- `docs/runbooks/capacity-throttling.md` — replace the Azure CLI resize example with Microsoft's Azure portal procedure, required RBAC actions, and the F256/F512 interruption warning.
- `docs/runbooks/*.md` — add operator verification and rollback/failback guidance; align disaster-recovery checks with Microsoft's OneLake recovery guidance.
- Casino `gold/08` no longer shows the house losing on average: `total_house_win` is now the negation of the generator's player-side `actual_win_loss` (#172).
- Bronze notebooks 09, 10, 11 and 19 read parquet first and then cast to the declared schema, and the read-contract test now covers every bronze notebook (#172).
- `generate.py --dataset healthcare` writes only the admissions file; nothing ingested the claims and staffing files (#172).
- ML notebook 03 reads the real gold columns; 04 and 05 are labelled as running on synthetic data (#172).
- The local Great Expectations tests skip, instead of erroring, when the real library isn't installed (#171).

- Government-cloud accuracy across the docs site, per Microsoft Learn (December 2026). `docs/features/federated-fabric-gcc.md` is rewritten as "Commercial Fabric for GCC" around the official amendment/dual-environment model; the FedRAMP, NIST 800-53, tutorial 31, federal use-case, best-practice and feature pages drop the "Fabric isn't available to GCC / Azure Government" premise, invented timelines and DoD IL claims; GCC High not-supported/limited notes are added to the CMK, OAP, workspace identity/monitoring, UDF, graph, Fabric IQ, mirroring, shortcuts and Copilot pages; and the "which repo, when" positioning plus the decision trees, prerequisites, deployment, FAQ, cost and POC-agenda pages gain the government environment option.
- `docs/disaster-recovery.md` — reconciled with the authoritative DR guidance (version → 2.1): removed the fabricated `Microsoft.Fabric/replicationPolicies` Bicep API (OneLake geo-replication is the capacity-level DR toggle, not per-workspace Bicep); rewrote Scenario 1 failover to the Microsoft-declared model (no customer-triggered failover, no Traffic Manager/DNS cutover); reframed RTO/RPO tables as POC targets rather than platform guarantees; clarified the testing schedule drills the customer-owned rebuild, not Microsoft's failover; added a scope banner and cross-links to the authoritative-answers doc and both DR runbooks.

---

## 🏷️ [3.2.0] — 2026-09-15

### Fabric Disaster-Recovery Guidance, Capability Pages & Migration Guides

Adds authoritative disaster-recovery guidance for Microsoft Fabric, nine new Fabric capability feature pages, and a Synapse-to-Fabric pipeline migration guide. Also consolidates published documentation assets, repairs self-referential navigation links, and fixes Great Expectations sample-data paths.

#### Disaster Recovery (PR #143)

**Added:**
- `docs/best-practices/fabric-dr-authoritative-answers.md` — authoritative answers to customer DR questions for Fabric: what Microsoft-managed geo-replication does and does not cover, whether Git-integrated artifacts can simply be redeployed, whether DR can be tested, and a cost-versus-risk comparison of the three recovery options (Microsoft-managed only, scripted recovery automation, active-active two regions)

#### Fabric Capability Pages (PR #143)

**Added:**
- Nine new feature pages under `docs/features/`: AI Copilot configuration, anomaly detection (RTI), AutoML model endpoints, Data Agent API, Deltaflow Eventstreams, LLM eval harness, Eventhouse vector database, Fabric IQ conversational analytics, Fabric IQ planning, Git integration, materialized lake views, OneLake security, pipeline approval activity, prompt engineering for Fabric, and TMDL / Power BI developer mode

#### Migration Guides (PR #143)

**Added:**
- `docs/tutorials/41-synapse-to-fabric/03_pipeline_migration.md` — standalone Synapse-to-Fabric pipeline migration and cutover guide
- Updated cross-references across Teradata, migration-planning, Synapse, and Databricks tutorials

#### Documentation Consolidation & Navigation Repair (PRs #140, #143)

**Fixed:**
- Repaired self-referential "Back to Top / Index" footer links across Best Practices, Compliance Templates, Features, and notebook section READMEs — footers now point to the correct section index rather than the page itself
- Consolidated published README mirrors and updated cross-references
- Corrected sample-data paths to `docs/sample-data/bronze/` and repaired Great Expectations sample-input references
- Expanded `docs/validation/great_expectations/README.md` with GX 0.18.x legacy-API guidance, input contracts, and checkpoint execution limits

#### Infrastructure & CI (PRs #143, #144)

**Added:**
- CI runner infrastructure (`infra/ci-runners/`) with ACR, Key Vault, and Container Apps environment, plus supporting test suites

**Fixed:**
- Added `@maxValue(1000)` to Log Analytics `dailyQuotaGb` for ARM-TTK compliance; skipped two ARM-TTK false positives
- CI: dropped unbuilt staging/prod deployment tiers and pinned `azure-identity` (PR #144)

---

## 🏷️ [3.1.0] — 2026-05-05

### Phase 15: Layout, Visual Impact & CSA-in-a-Box Content Reframing — 55 Files, 10 PRs

Transforms the site from a flat documentation listing into a visually polished, navigable, enterprise-grade knowledge hub with collapsible navigation, hero graphics, decision trees, industry guidance, compliance mappings, research papers, operational runbooks, and reference architectures.

#### Navigation Restructure (PR #81)

**Changed:**
- Removed `navigation.expand` and `navigation.sections` from mkdocs.yml — sidebar is now collapsible
- Added `navigation.indexes` for section landing pages
- Reorganized nav tree with new Guides tab grouping all new sections

**Added:**
- Section index pages with Material grid cards: features/, best-practices/, use-cases/, tutorials/, getting-started/

#### Visual Foundation (PR #77)

**Added:**
- `docs/assets/images/architecture-hero.svg` — Fabric architecture hero diagram with brand colors
- `docs/stylesheets/docs.css` — `.architecture-hero` class, diagram containers, card grid styling

**Changed:**
- `docs/index.md` — Redesigned homepage with Material grid cards and clickable hero SVG (removed custom .hero/.grid/.card divs)
- `docs/stylesheets/extra.css` — Removed replaced .grid/.card CSS, kept branding

#### Copilot Chat Enhancements (PR #79)

**Changed:**
- `docs/javascripts/copilot-chat.js` — XSS-hardened markdown renderer, highlight.js lazy loading, copy buttons on code blocks, citation footer cards, panel resize drag handle, full-page mode toggle
- `docs/stylesheets/copilot-chat.css` — FAB button, resizable panel, message bubbles, table/citation/task-list styling, dark mode, responsive breakpoints
- `docs/chat.md` — Mermaid architecture diagram added

#### Role-Based Quickstarts (PR #78)

**Added:**
- 5 role-based quickstart pages: Data Engineer, BI Developer, Data Scientist, Platform Admin, Security Admin
- Section index with Material grid cards

#### Interactive Decision Trees (PR #80)

**Added:**
- 5 Mermaid decision trees: Lakehouse vs Warehouse vs SQL DB, ETL vs ELT vs Streaming, Direct Lake vs Import vs DirectQuery, Fabric vs Databricks vs Synapse, Workspace Topology
- Each with TL;DR, per-recommendation tradeoffs, and anti-patterns

#### Industry Verticals (PR #82)

**Added:**
- 6 industry pages: Healthcare, Financial Services, Retail/CPG, Manufacturing, Energy/Utilities, Telecommunications
- Each with scenario tables, regulatory landscape, Mermaid data flow diagrams

#### Compliance Framework Mappings (PR #83)

**Added:**
- 6 compliance frameworks: NIST 800-53, FedRAMP, HIPAA, SOC 2, PCI-DSS, GDPR
- Each with control mapping tables (10+ controls), shared responsibility model, gap analysis

#### Research & White Papers (PR #86)

**Added:**
- Enterprise Data Platform Comparison 2026 (3,262 words) — Fabric vs Databricks vs Snowflake vs Synapse
- AI Readiness Assessment (3,060 words) — maturity model with assessment questionnaire
- Data Mesh Maturity Model (3,548 words) — migration path from centralized to mesh on Fabric

#### Operational Runbooks (PR #84)

**Added:**
- 6 runbooks: Capacity Throttling, Failed Refresh Triage, Data Quality Incident, Security Incident Response, Disaster Recovery Execution, Cost Spike Investigation
- Each with Mermaid flowcharts, numbered procedures, escalation paths

#### Reference Architectures (PR #85)

**Added:**
- 4 reference architectures: Small/Medium Enterprise, Large Enterprise Multi-Domain, Hybrid Cloud, Real-Time Analytics
- Each with Mermaid diagrams, component tables, capacity sizing guidance

---

## 🏷️ [3.0.0] — 2026-04-27

### Phase 14: One-Stop Shop Completion — 119 Features, 9 Waves

Major release transforming the POC into a comprehensive Microsoft Fabric enterprise reference.

#### Wave 1 — Operations & SRE (PR #53)

**Added:**
- 7 operational runbooks: incident response, capacity throttling, pipeline failure triage, auth failure playbook, multi-region failover, tenant migration, data quality incident
- 4 operations best-practice docs: SLO/SLI definitions, on-call rotation handbook, change management (RFC/CAB), observability stack
- 2 Bicep modules: Action Groups (7 receiver types), Log Analytics Workspace (table-level retention, CMK, archive)

#### Wave 2 — MLOps & AI Lifecycle (PR #54)

**Added:**
- 8 MLOps/AI docs: MLOps production guide, drift detection (PSI/KS/Wasserstein), feature store, responsible AI framework, LLM cost tracking, RAG patterns, prompt engineering, eval harness
- 5 ML notebooks: model registry (MLflow champion/challenger), drift detection, feature store demo, RAG with Eventhouse vectors, responsible AI audit
- 2 tutorials: end-to-end MLOps (Tutorial 39), production RAG (Tutorial 40)

#### Wave 3 — Data Management (PR #55)

**Added:**
- 7 data management docs: MDM (4 topologies), data contracts (YAML + GE), data product framework, reference data versioning, late-arriving data, SCD patterns (all 6 types), business glossary automation
- 4 notebooks: MDM golden customer, SCD Type 2 dimension, reference data versioned, late-arriving backfill
- 1 Great Expectations suite: data contract enforcement

#### Wave 4 — Migration (PR #56)

**Added:**
- 5 migration tutorials: Synapse → Fabric, Databricks → Fabric, Redshift → Fabric, BigQuery → Fabric, on-prem SSAS/SSIS/SSRS
- 2 assessment/conversion notebooks: Synapse workload assessment (3-mode CLI), schema conversion (28 type mappings)
- 2 migration data generators: Synapse workload inventory, Databricks workload inventory
- Updated `migration-patterns.md` with 5 new source sub-sections

#### Wave 5 — Security & Compliance (PR #57)

**Added:**
- 9 security docs: SOC 2 Type II readiness, ISO 27001 Annex A mapping, GDPR right-to-deletion, CCPA privacy rights, STRIDE threat model, zero-trust blueprint, data exfiltration prevention, supply chain security, audit trail immutability
- 2 compliance templates: SOC 2 control matrix (47 criteria), DSAR runbook (7-phase lifecycle)
- 1 notebook: GDPR cascading delete (4 modes, hash-chain audit)
- 1 Bicep module: private endpoint with DNS + lock

#### Wave 6 — Commercial Industry Verticals (PR #58)

**Added:**
- 9 industry verticals, each with use-case doc + data generator + bronze/silver/gold notebooks + tutorial + unit tests:
  - Healthcare (HIPAA/HITRUST) — readmission risk, claims denial analytics
  - Financial Services (SOX/PCI-DSS/Basel III) — real-time fraud detection, AML
  - Insurance (NAIC) — loss triangles, fraud ring detection
  - Retail/CPG (PCI-DSS) — demand forecasting, Customer 360
  - Manufacturing/IoT (IEC 62443) — predictive maintenance, OEE
  - Energy/Utilities (NERC CIP) — smart meter analytics, grid reliability
  - Telecom (CPNI/GDPR) — churn prediction, network quality
  - Pharma/Life Sciences (21 CFR Part 11/GxP) — clinical trials, safety signals
  - Media/Entertainment (COPPA/GDPR) — audience analytics, recommendations
- 133 new unit tests (431 total), 0 regressions

#### Wave 7 — Feature Coverage Completion (PR #64)

**Added:**
- 8 feature docs: Variable Libraries, FUAM, User Data Functions, Apache Airflow Job, Spark Job Definitions, Notebook Resources & Environments, TMDL/Developer Mode, OneLake Shortcuts (S3/GCS/Dataverse)
- 6 best-practice docs: OneLake Files vs Tables, Lakehouse Schema Versioning, Spark Runtime Breaking Changes Matrix, V-Order Tuning, Partition Strategy Decision Tree, Query Optimization Deep Dive
- 1 notebook: Variable Library parameterized pipeline demo

#### Wave 8 — Developer Experience (PR #65)

**Added:**
- 4 sample applications: Streamlit dashboard (SQL endpoint), React+GraphQL (Apollo/MSAL), Power Apps canvas consumer, Logic App orchestrator
- 5 developer docs: VS Code workflow, notebook unit testing, local Spark debugging, Git workflow for Fabric, devcontainer setup
- Bronze pattern unit test (PySpark)
- Updated `.devcontainer/devcontainer.json`

#### Wave 9 — Structural Refactor

**Added:**
- Decision Trees guide (Mermaid flowcharts for 7 key decisions)
- Troubleshooting Matrix (symptom-indexed, 10+ categories)
- Cheat Sheets (PySpark, KQL, T-SQL, DAX quick reference)
- FAQ expansion (25+ entries, 8 categories)
- Notebooks cross-reference README
- Bicep modules README
- Phase 14 regression report (119 features, 431 tests, 0 regressions)
- CHANGELOG update (this entry)

---

#### DOJ Department of Justice (8th Federal Domain)
- **doj_generator.py** — DOJGenerator with 4 domains: crime_stats (FBI NIBRS), federal_cases (USSC), antitrust (mergers/cartels), drug_enforcement (DEA)
- **test_doj_generator.py** — 29 unit tests covering all 4 domains, HHI logic, sentencing ranges
- **doj_download.py** — Open data download module for FBI CDE API, USSC, antitrust filings, HSR, DEA
- **18_bronze_doj.py** — Bronze ingestion for 4 DOJ tables with schema enforcement
- **18_silver_doj.py** — Silver transformations with NIBRS validation, HHI classification, DQ scoring
- **19_gold_doj_analytics.py** — Gold analytics: crime trends, sentencing analytics, antitrust metrics, drug enforcement
- **4 GE suites** — Great Expectations for crime_stats, federal_cases, antitrust, drug_enforcement
- **Tutorial 38** — DOJ Justice Analytics step-by-step guide
- **doj_justice_report.json** — Power BI report template (4 pages: Crime, Sentencing, Antitrust, DEA)
- **federal_datasets.yaml** — Added DOJ agency block with 8 public datasets (FBI CDE, USSC, Antitrust, HSR, DEA, BOP, BJS, Vera)

#### Use Cases Section
- **docs/use-cases/README.md** — Use cases index page
- **docs/use-cases/antitrust-analytics.md** — HHI concentration analysis, 2023 Merger Guidelines, cartel detection, cross-domain analysis
- **docs/use-cases/federal-justice-analytics.md** — Crime analytics, sentencing disparity, prosecution pipeline, drug enforcement
- **docs/use-cases/references/README.md** — Curated published DOJ/FBI/USSC/DEA resources with URLs

### Changed
- **README.md** — Added DOJ to federal domain listing, bumped tutorial count to 38
- **CLAUDE.md** — Updated domain listing with DOJ
- **__init__.py** — Added DOJGenerator export
- **conftest.py** — Added doj_generator fixture

### Planned
- Additional Power BI report templates
- Enhanced compliance reporting

---

## 🏷️ [2.2.0] - 2026-04-21

### Added — Phase 12: Documentation Gap Remediation

#### Feature Documentation (13 new docs)
- **docs/features/dataflow-gen2.md** — Power Query M transformations, query folding, staging, scheduling
- **docs/features/data-activator.md** — Rule-based alerting, objects, properties, triggers
- **docs/features/deployment-pipelines.md** — Native ALM, stage promotion, deployment rules
- **docs/features/spark-environments-job-definitions.md** — Library management, Spark Job Definitions
- **docs/features/git-integration.md** — Azure DevOps/GitHub sync, branch-per-workspace
- **docs/features/real-time-hub.md** — Event catalog, data streams, derived streams
- **docs/features/paginated-reports.md** — RDL authoring, pixel-perfect reports, subscriptions
- **docs/features/scorecards-metrics.md** — KPI tracking, status rules, automated check-ins
- **docs/features/composite-models.md** — Mixed Import + DirectQuery + Direct Lake
- **docs/features/cross-database-queries.md** — Three-part naming across Lakehouse/Warehouse/SQL DB
- **docs/features/fabric-rest-apis.md** — Core/Admin/Item APIs, authentication, LRO polling
- **docs/features/vnet-data-gateway.md** — Managed gateway in customer VNet, Bicep setup
- **docs/features/workspace-ip-firewall.md** — IP rules, trusted service bypass, surge protection

#### Best Practices (5 new guides)
- **docs/best-practices/etl-elt-comparison-guide.md** — Side-by-side comparison of all 5 ETL methods with code
- **docs/best-practices/power-bi-best-practices.md** — DAX optimization, semantic model design, Direct Lake tuning
- **docs/best-practices/lakehouse-warehouse-sqldb-decision-guide.md** — Feature comparison matrix, hybrid patterns
- **docs/best-practices/finops-cost-governance.md** — FinOps framework, chargeback, pause/resume automation
- **docs/best-practices/data-modeling-star-schema.md** — Dimensional modeling, SCD Type 1/2/3, Direct Lake

### Changed — Phase 12
- **mkdocs.yml** — Added Features nav section (35 docs), expanded Best Practices (37 docs), added tutorials 24-36
- **docs/best-practices/README.md** — Added Phase 12 documentation gap remediation section
- **CHANGELOG.md** — Added [2.2.0] section

---

## 🏷️ [2.1.0] - 2026-04-15

### Added
- `bronze_utils.py` shared helper for common notebook patterns
- `FABRIC_POC_HASH_SALT` env var documented in `.env.sample` (required for PII generation)
- `CHECKPOINT_PATH_BASE` env var documented in `.env.sample` (OneLake checkpoint path)

### Changed
- CLAUDE.md: Phase Status updated to Phase 11 Complete (Audit Remediation, 2026-04-15)
- 65 notebooks: `dbutils` replaced with `mssparkutils`; `/tmp` paths replaced with OneLake checkpoint paths; `lh_bronze.*` namespace applied consistently
- Compliance framework parameter wired to enforce real controls (CMK, private endpoints, retention)
- SSN generation: replaced Faker SSN with deterministic 900-series synthetic; salt now requires `FABRIC_POC_HASH_SALT` env var
- Tutorial 15 progress tracker: corrected links for tutorials 17–19 to actual dir names
- Tutorial 19: removed false "FINAL TUTORIAL" / "Series Complete!" markers; now links to Tutorial 20
- Tutorial 36: removed dead Tutorial 37 links; series terminus now points back to Tutorials Index

### Fixed
- All 74 `../index.md` broken links in `tutorials/**/README.md` replaced with `../README.md`
- 39 occurrences of `Supercharge_Microsoft_Fabric` (single 'p') corrected to `Supercharge_Microsoft_Fabric`
- CI workflow: fixed GitHub Actions action versions and deploy-fabric conditional logic
- README.md and other docs: removed all `future-expansions/` links (directory deleted)
- README.md: removed "Production-Ready" self-certification language and empty Acknowledgments section

### Removed
- `future-expansions/` directory and all references to it
- Dead-weight metadata-only Bicep stub modules

---

## 🏷️ [2.0.0] - 2026-04-13

### Added — Phase 9: New Fabric Experience Modernization

#### Feature Documentation (7 new docs)
- **docs/features/digital-twin-builder.md** — IoT digital twin modeling and simulation
- **docs/features/data-agents.md** — Autonomous AI agents for data workflows
- **docs/features/onelake-security.md** — Workspace identity, managed VNet, trusted access
- **docs/features/onelake-iceberg-interop.md** — Apache Iceberg read/write for cross-platform analytics
- **docs/features/dbt-fabric-integration.md** — dbt Core/Cloud with Fabric SQL & Spark
- **docs/features/materialized-lake-views.md** — Pre-computed views for Direct Lake performance
- **docs/features/eventhouse-vector-database.md** — Vector search in KQL for AI/RAG workloads

#### Best Practices (5 new guides)
- **docs/best-practices/fabric-cicd-deployment.md** — fabric-cicd Python library, GitHub Actions, environment promotion
- **docs/best-practices/sql-audit-logs-compliance.md** — SQL analytics endpoint audit logs
- **docs/best-practices/outbound-access-protection.md** — Data exfiltration prevention
- **docs/best-practices/customer-managed-keys.md** — BYOK encryption key management
- **docs/best-practices/spark-runtime-migration.md** — Runtime 2.0 migration guide

#### Infrastructure
- **infra/modules/security/workspace-identity.bicep** — Workspace Identity (GA 2026) module
- **scripts/fabric-cicd-deploy.py** — fabric-cicd deployment script
- **.github/workflows/deploy-fabric.yml** — 4-stage CI/CD pipeline

#### Notebooks (3 new notebooks)
- **notebooks/gold/17_gold_digital_twin_demo.py** — Digital twin demo notebook
- **notebooks/bronze/17_bronze_shortcut_transformations.py** — Shortcut transformations
- **notebooks/gold/17_gold_ai_functions_compliance.py** — AI Functions compliance notebook

### Changed — Phase 9
- **infra/main.bicep** — Added Workspace Identity module, workspace governance tags, CMK support
- **infra/modules/storage/storage-account.bicep** — Added CMK configuration parameters
- **docs/features/fabric-iq.md** — Added Ontology, Plan, and Graph layers
- **docs/features/real-time-intelligence.md** — Added Business Events, Maps, SQL Operator
- **docs/best-practices/data-governance-deep-dive.md** — Added default domain sensitivity labels
- **notebooks/bronze/01_bronze_slot_telemetry.py** — Added Lakehouse Schema section
- **notebooks/silver/01_silver_slot_cleansed.py** — Added Lakehouse Schema section
- **notebooks/gold/01_gold_slot_performance.py** — Added Lakehouse Schema section

### Added — Phase 10: Full Fabric Landscape Coverage

#### Feature Documentation (11 new docs)
- **docs/features/mirroring.md** — Near-real-time DB replication (Oracle, SAP, BigQuery, MySQL)
- **docs/features/direct-lake.md** — Power BI reads Delta directly from OneLake
- **docs/features/fabric-sql-database.md** — OLTP workload with auto-replication to OneLake
- **docs/features/api-for-graphql.md** — GraphQL API layer over Fabric data items
- **docs/features/semantic-link.md** — SemPy library bridging notebooks and semantic models
- **docs/features/onelake-catalog.md** — Unified data discovery and governance hub
- **docs/features/automl-model-endpoints.md** — Automated ML training and REST model deployment
- **docs/features/translytical-task-flows.md** — Write-back from Power BI reports to Lakehouse
- **docs/features/fabric-mcp.md** — Model Context Protocol for AI agent interaction
- **docs/features/workspace-monitoring.md** — Queryable system tables for activity tracking
- **docs/features/copy-job-cdc.md** — Low-code continuous ingestion with change data capture

#### Best Practices (11 new guides)
- **docs/best-practices/capacity-planning-cost-optimization.md** — SKU selection, CU cost model
- **docs/best-practices/disaster-recovery-bcdr.md** — RTO/RPO targets, failover procedures
- **docs/best-practices/testing-strategies.md** — Testing pyramid, unit/integration/DQ testing
- **docs/best-practices/network-security.md** — Private endpoints, managed VNet, IP firewall
- **docs/best-practices/identity-rbac-patterns.md** — Workspace roles, item permissions, RLS/CLS/OLS
- **docs/best-practices/medallion-architecture-deep-dive.md** — SCD patterns, table maintenance
- **docs/best-practices/monitoring-observability.md** — Capacity monitoring, dashboards, alerting
- **docs/best-practices/migration-patterns.md** — Source-specific migration and validation
- **docs/best-practices/multi-tenant-workspace-architecture.md** — Topology and isolation patterns
- **docs/best-practices/data-sharing-federation.md** — Shortcuts, data sharing, federation
- **docs/best-practices/incremental-refresh-cdc.md** — Delta MERGE, watermark management

#### Infrastructure (4 new Bicep modules)
- **infra/modules/fabric/fabric-warehouse.bicep** — Fabric Warehouse configuration metadata
- **infra/modules/fabric/fabric-sql-database.bicep** — SQL Database with DDM & CMK
- **infra/modules/fabric/fabric-pipeline.bicep** — Data Factory Pipeline with scheduling
- **infra/modules/monitoring/alerts-and-budgets.bicep** — Capacity alerts & budget management

#### Notebooks (1 new notebook)
- **notebooks/ml/03_ml_automl_weather_forecasting.py** — AutoML weather forecasting demo

### Changed — Phase 10
- **infra/main.bicep** — Added Warehouse, SQL Database, Pipeline, and Alerts modules with conditional flags
- **docs/index.md** — Added Feature Documentation section with 22 feature docs
- **docs/best-practices/README.md** — Added Phase 9 and Phase 10 best practices sections
- **README.md** — Updated Phase badge to 10, added Phase 9-10 section, updated test count
- **CLAUDE.md** — Updated phase status to Phase 10 Complete
- **CHANGELOG.md** — Added [2.0.0] section

---

## 🏷️ [1.2.0] - 2025-01-28

### Added

#### New Tutorials
- **Tutorial 12: CI/CD & DevOps** - Git integration, deployment pipelines, automation scripts
- **Tutorial 13: Migration Planning** - 6-month enterprise migration guide, POC to production

#### Notebook Documentation
- **notebooks/bronze/README.md** - Raw ingestion layer documentation
- **notebooks/silver/README.md** - Data cleansing layer documentation
- **notebooks/gold/README.md** - Business aggregation layer documentation
- **notebooks/real-time/README.md** - Streaming analytics documentation
- **notebooks/ml/README.md** - Machine learning documentation

#### Quick Reference Documents
- **docs/quick-start.md** - 5-minute getting started guide
- **tutorials/CHEAT_SHEET.md** - Printable PySpark/KQL/DAX reference card

#### MkDocs Documentation Site
- **mkdocs.yml** - Material theme with dark/light toggle, search, Mermaid support
- **.github/workflows/docs.yml** - GitHub Actions for auto-deploy to GitHub Pages
- **docs/stylesheets/extra.css** - Custom styling for documentation site

#### Infrastructure Documentation
- **infra/README.md** - Comprehensive Bicep deployment guide with Mermaid diagrams

### Changed
- Reorganized repository structure (moved review files to docs/archive/)
- Updated tutorials/README.md to include all 14 tutorials
- Enhanced main README.md with new documentation links

### Fixed
- Fixed 10 broken icons8.com image links (replaced with emoji)
- Fixed GitHub badge URLs (corrected username)
- Fixed markdown rendering issues in docs/style-guide.md
- Fixed broken image reference in tutorials/08-database-mirroring

---

## 🏷️ [1.1.0] - 2025-01-21

### Added

#### Docker Support
- **Dockerfile** - Multi-stage build for data generator container
- **docker-compose.yml** - Multi-service orchestration with four services:
  - `data-generator` - Full dataset generation (30 days)
  - `demo-generator` - Quick demo dataset (7 days, smaller volumes)
  - `streaming-generator` - Real-time streaming to Azure Event Hub
  - `data-validator` - Data quality validation
- Docker environment variables for configuration
- Volume mounts for data persistence

#### Dev Container
- **.devcontainer/** - VS Code Dev Container configuration
  - Pre-installed Python 3.11, Azure CLI, Bicep, Git, PowerShell
  - Recommended VS Code extensions auto-install
  - GitHub Codespaces support
- One-click development environment setup

#### Power BI Templates
- **reports/** - Power BI report templates and semantic model definitions
  - `report-definitions/` - Report .pbip files
  - `semantic-model/tables/` - Table definitions for Direct Lake
  - `semantic-model/measures/` - DAX measure definitions
- Report templates for:
  - Casino Executive Dashboard
  - Slot Performance Analysis
  - Player 360 View
  - Compliance Monitoring
  - Real-Time Floor Monitor

#### Cost Estimation
- **docs/cost-estimation.md** - Comprehensive Azure cost guide
  - Detailed Fabric capacity pricing matrix
  - Environment-specific cost scenarios (POC, Dev, Production)
  - Cost optimization strategies
  - Pause/resume scheduling guidance
  - Reserved capacity recommendations

#### Sample Data
- **sample-data/** - Pre-generated datasets for quick exploration
  - `bronze/` - Bronze layer sample data files
  - `schemas/` - Schema definitions and documentation
- Sample datasets:
  - Slot Telemetry (10,000 records, 7 days)
  - Player Profiles (500 records)
  - Table Games (2,000 records)
  - Financial Transactions (1,000 records)

#### Automation Scripts
- **scripts/** - PowerShell automation scripts
  - `deploy.ps1` - Infrastructure deployment automation
  - `generate-data.ps1` - Data generation wrapper (local/Docker)
  - `validate.ps1` - Validation test runner

#### VS Code Configuration
- **.vscode/** - Workspace settings
  - `settings.json` - Workspace preferences
  - `extensions.json` - Recommended extensions
  - `launch.json` - Debug configurations

### Changed

#### Documentation Updates
- **README.md** - Major updates:
  - Added Docker and Dev Container badges
  - New navigation sections for Docker, Dev Container, Power BI, Cost Estimation, Sample Data
  - Updated Quick Start with three deployment options (Docker, Dev Container, Azure)
  - Expanded Repository Structure with new directories
- **docs/deployment.md** - Added:
  - Docker Deployment section
  - Script-Based Deployment section
  - Cost optimization quick reference
- **docs/prerequisites.md** - Added:
  - Docker Desktop as optional tool
  - Dev Containers extension
  - Dev Container quick start guide
- **data_generation/README.md** - Added:
  - Docker quick start (primary option)
  - Sample data usage guide
  - Docker reference section
- **validation/README.md** - Added:
  - Docker validation option
  - Script-based validation
  - Docker-based CI/CD workflow
  - Dev Container testing guide

### Fixed
- Updated .gitignore for new directories and files

---

## 🏷️ [1.0.0] - 2025-01-21

### Added

#### Core Infrastructure
- **infra/** - Bicep Infrastructure as Code
  - `main.bicep` - Root orchestration template
  - `modules/` - Reusable Bicep modules (Fabric, Purview, Storage, Key Vault)
  - `environments/` - Dev, Staging, Production parameter files
- Microsoft Fabric capacity deployment
- Microsoft Purview data governance integration
- Azure Data Lake Storage Gen2 (ADLS Gen2)
- Azure Key Vault for secrets management
- Log Analytics workspace

#### Documentation
- **docs/** - Comprehensive documentation suite
  - `architecture.md` - System architecture and design patterns
  - `deployment.md` - Step-by-step deployment guide
  - `prerequisites.md` - Setup requirements
  - `security.md` - Security controls and compliance
  - `diagrams/` - Architecture diagrams

#### Tutorials
- **tutorials/** - 10 step-by-step tutorials
  - 00-environment-setup
  - 01-bronze-layer
  - 02-silver-layer
  - 03-gold-layer
  - 04-real-time-analytics
  - 05-direct-lake-powerbi
  - 06-data-pipelines
  - 07-governance-purview
  - 08-database-mirroring
  - 09-advanced-ai-ml

#### Data Generation
- **data_generation/** - Synthetic data generators
  - Slot Machine telemetry generator
  - Table Game transaction generator
  - Player Profile generator
  - Financial Transaction generator
  - Security Event generator
  - Compliance Filing generator (CTR, SAR, W-2G)
- PII protection (hashing, masking)
- Referential integrity across datasets
- Configurable volumes and date ranges

#### Validation Framework
- **validation/** - Testing and data quality
  - `great_expectations/` - Data quality validation suites
  - `unit_tests/` - Generator unit tests
  - `integration_tests/` - End-to-end pipeline tests
  - `deployment_tests/` - Infrastructure validation
- Domain-specific expectation suites:
  - Slot Machine, Player, Compliance, Financial, Security, Table Games

#### Notebooks
- **notebooks/** - Fabric-importable notebooks
  - Bronze layer ingestion
  - Silver layer transformations
  - Gold layer aggregations
  - Real-time analytics examples

#### POC Agenda
- **poc-agenda/** - 3-Day workshop materials
  - Day 1: Foundation (Bronze/Silver)
  - Day 2: Transformation (Gold/Real-Time)
  - Day 3: Intelligence (Power BI/Purview)

#### CI/CD
- **.github/workflows/** - GitHub Actions workflows
  - Infrastructure deployment
  - Validation tests
  - Code quality checks

### Security
- Environment variable management (.env.sample)
- PII handling patterns
- Compliance framework support (NIGC MICS, FinCEN BSA, PCI-DSS)

---

## 📊 Version History Summary

| Version | Date | Highlights |
|---------|------|------------|
| 3.2.0 | 2026-09-15 | Fabric DR guidance, 9 capability pages, Synapse migration guide, nav repair |
| 3.1.0 | 2026-05-05 | Phase 15: Layout, visual impact, CSA-in-a-Box content |
| 3.0.0 | 2026-04-27 | Phase 14: One-Stop Shop completion |
| 1.1.0 | 2025-01-21 | Docker, Dev Container, Power BI templates, Cost estimation, Sample data |
| 1.0.0 | 2025-01-21 | Initial release with full POC capabilities |

---

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on how to contribute to this project.

## 📄 License

This project is licensed under the MIT License - see [LICENSE](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/LICENSE) for details.

---

<div align="center" markdown>

[⬆️ Back to Top](#-changelog) | [📚 Docs](docs/index.md) | [🏠 Main README](README.md)

</div>
