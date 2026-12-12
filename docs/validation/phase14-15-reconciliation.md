# Phase 14 / 15 Reconciliation — Shipped vs. Open

Inventory date: 2026-09-15. Local validation update: 2026-09-22 on `docs/use-case-depth`.
The historical inventory below uses "SHIPPED" to mean that a file exists in the repository, not that its behavior or deployment was verified. The local validation update does not establish the state of `main` or the deployed Pages site; changes remain uncommitted and unpublished at this checkpoint.

## Headline

The large majority of both phases is **already shipped**. The genuinely-open items are a small, bounded set.

---

## PHASE 14 — One-Stop Shop

### Wave 1 — Operations & SRE Runbooks — SHIPPED
- docs/runbooks/: incident-response-template, capacity-throttling-response, pipeline-failure-triage, auth-failure-playbook, multi-region-failover, tenant-migration-dev-staging-prod, data-quality-incident, disaster-recovery-execution, failed-refresh-triage, cost-spike-investigation, security-incident-response + index. (7 target; 12 present.)
- docs/best-practices/operations/: slo-sli-fabric, oncall-rotation-handbook, change-management, observability-stack. (All 4 present.)
- Bicep monitoring modules (1.12/1.13): NOT VERIFIED this pass — see Open items.

### Wave 2 — MLOps & AI Lifecycle — SHIPPED
- best-practices: mlops-fabric-production, model-monitoring-drift-detection, feature-store-onelake, responsible-ai-framework, llm-cost-tracking. (All 5.)
- features: rag-patterns-deep-dive, prompt-engineering-fabric, eval-harness-llm. (All 3.)
- notebooks/ml/: 04_mlops_model_registry, 05_drift_detection, 06_feature_store_demo, 07_rag_eventhouse_vector, 08_responsible_ai_audit. (All 5.)
- tutorials: 39-mlops-end-to-end, 40-rag-production. (Both present under docs/tutorials/.)

### Wave 3 — Data Management Maturity — SHIPPED
- best-practices/data-management/: master-data-management, data-contracts, data-product-framework, reference-data-versioning, late-arriving-data, scd-patterns, business-glossary-automation. (All 7.)
- notebooks/gold/: 40_mdm_golden_customer, 41_scd_type2_dimension, 42_reference_data_versioned. notebooks/silver/: 40_late_arriving_backfill. (All 4.)
- GE data-contract suite (3.12): NOT VERIFIED this pass — see Open items.

### Wave 4 — Migration Completeness — SHIPPED
- docs/tutorials/: 41-synapse-to-fabric, 42-databricks-to-fabric, 43-redshift-to-fabric, 44-bigquery-to-fabric, 45-onprem-ssas-ssis-ssrs. (All 5; plus extra 55-palantir, 56-informatica, 57-databricks-better-together.)
- data_generation/generators/migration/: synapse_workload_inventory, databricks_workload_inventory. (Both.)
- best-practices/migration-patterns.md present (UPDATE item 4.11 — content depth not re-audited).

### Wave 5 — Security & Compliance Frameworks — SHIPPED
- best-practices/security/: soc2-type2-readiness, iso27001-mapping, gdpr-right-to-deletion, ccpa-privacy-rights, threat-model-stride, zero-trust-blueprint, data-exfiltration-prevention, supply-chain-security, audit-trail-immutability (+ onelake-defense-in-depth). (All 9 + 1.)
- compliance-templates/: soc2-control-matrix, dsar-runbook (+ ctr, sar, w2g, mics). (Both target templates present.)
- notebooks/silver/41_gdpr_cascading_delete present.
- infra/modules/security/private-endpoint.bicep (5.13): NOT VERIFIED this pass — see Open items.

### Wave 6 — Commercial Industry Verticals — SHIPPED (docs/generators/notebooks)
- docs/industries/: healthcare, financial-services, retail-cpg, manufacturing, energy-utilities, telecommunications (+ index). 
- docs/use-cases/: commercial-healthcare-operations, financial-fraud-detection, insurance-claims-analytics, retail-demand-forecasting, manufacturing-predictive-maintenance, energy-grid-analytics, telecom-churn-network, pharma-clinical-trials, media-audience-analytics. (All 9.)
- generators: healthcare, financial, insurance, retail, manufacturing, energy, telecom, pharma, media dirs all present.
- notebooks/gold/: 50_healthcare … 58_media (all 9 gold). tutorials 46–54 all present.

### Wave 7 — Fabric Feature Coverage — SHIPPED
- features: variable-libraries, fabric-unified-admin-monitoring, user-data-functions, apache-airflow-job, spark-job-definitions-deep-dive, notebook-resources-environments, tmdl-power-bi-developer-mode, onelake-shortcuts-s3-gcs-dataverse. (All 8.)
- best-practices: onelake-files-vs-tables, lakehouse-schema-versioning, spark-runtime-breaking-changes-matrix, v-order-tuning-deep-dive, partition-strategy-decision-tree, query-optimization-deep-dive. (All 6.)

### Wave 8 — Developer Experience — MOSTLY SHIPPED
- best-practices/dev-experience/: vscode-fabric-workflow, notebook-unit-testing, local-spark-debugging, git-workflow-fabric, devcontainer-setup. (All 5.)
- docs/sample-apps/: streamlit-fabric-consumer, react-graphql-consumer, power-apps-canvas-consumer, logic-app-orchestrator. (All 4 — but under docs/, plan specified repo-root sample-apps/.)
- validation/unit_tests/notebook/test_bronze_pattern.py present.

### Wave 9 — Structural Refactor & Cross-References — PARTIAL
- best-practices/ reorganized into subdirs (operations/, security/, data-management/, dev-experience/): DONE.
- Top-level nav docs: decision-trees.md, troubleshooting-matrix.md, cheat-sheets.md, faq.md: ALL EXIST.
- LOCALLY VERIFIED: (9.8) all 18 substantive use-case pages meet the 5,000-word minimum; the index is excluded. (9.14) every Python notebook has a Related Docs section with existing documentation destinations, enforced by the regression test (at least 117 notebooks).
- PARTIAL: (9.15) the strict MkDocs build passed; a comprehensive external-link audit and deployed-site check remain open.
- PRESENT: (9.16) both regression-report copies are recorded in the inventory below; file existence alone does not verify their conclusions.

---

## PHASE 15 — Layout, Visual & CSA-in-a-Box Content

- WI1 nav-restructure: navigation.expand REMOVED; navigation.tabs + navigation.indexes present. SHIPPED.
- WI2 visual-foundation: docs/assets/heroes/ + diagrams/ + icons/ + images/ present (hero SVGs incl. decisions.svg, compliance-*.svg). SHIPPED.
- WI3 copilot-chat-enhance: docs/javascripts/copilot-chat.js + docs/stylesheets/copilot-chat.css present. SHIPPED (feature depth not re-audited).
- WI4 role-quickstarts: docs/quickstarts/ bi-developer, data-engineer, data-scientist, platform-admin, security-admin. SHIPPED (all 5).
- WI5 decision-trees: docs/decision-trees.md (503 lines, Mermaid). SHIPPED.
- WI6 industry-pages: docs/industries/ 6 verticals. SHIPPED.
- WI7 compliance-frameworks: docs/compliance/ fedramp, gdpr, hipaa, nist-800-53, pci-dss, soc2. SHIPPED (all 6).
- WI8 research-whitepapers: docs/research/ ai-readiness-assessment, data-mesh-maturity-model, enterprise-data-platform-comparison. SHIPPED (3).
- WI9 operational-runbooks: docs/runbooks/ 12 playbooks. SHIPPED.
- WI10 reference-architecture: docs/reference-architecture/ hybrid-cloud, large-enterprise-multi-domain, real-time-analytics, small-medium-enterprise. SHIPPED (4).

---

## CONFIRMED-SHIPPED (verified this pass, previously 'unverified')

- Bicep monitoring modules (1.12/1.13): infra/modules/monitoring/action-groups.bicep + log-analytics-workspace.bicep BOTH EXIST. SHIPPED.
- Bicep security module (5.13): infra/modules/security/private-endpoint.bicep EXISTS. SHIPPED.
- GE data-contract suite (3.12): validation/great_expectations/data_contract_suite.py EXISTS. SHIPPED.
- Phase-14 regression report (9.16): validation/phase14_regression_report.md + docs/validation/phase14_regression_report.md EXIST. SHIPPED.
- sample-apps (Wave 8): all 4 exist under docs/sample-apps/ (streamlit, react-graphql, power-apps, logic-app). SHIPPED — at docs/ path rather than repo-root; cosmetic path difference only.

## Local validation evidence — 2026-09-22

- `uv run pytest tests/test_documentation_contracts.py tests/test_sample_data_paths.py --noconftest -q`: **25 passed**, including use-case depth, notebook documentation destinations, sample paths, and the repository-path CI contract.
- `uv run pytest validation/unit_tests/ tests/test_documentation_contracts.py tests/test_sample_data_paths.py -q`: **460 passed, 1 skipped in 42.58 seconds**. The skipped coverage is not counted as verified.
- `uv run --with-requirements requirements-docs.txt python -m mkdocs build --strict --site-dir temp/docs-validation-site`: completed successfully in **87.72 seconds**. This checks the configured build validation; it is not an HTTP audit of external links.
- Generator mypy checks passed for **52 source files** in isolated Python 3.10 and 3.11 environments using the requirements files. The 3.11 check explicitly targets 3.11 to match its installed dependency stubs. The working-tree CI workflow restores blocking mypy with that target; no hosted CI result is claimed.

## Remaining verification and release work

1. **External links and deployed navigation (P14 9.15)** — Lychee 0.24.2 completed a local audit of `docs/**/*.md`; its pre-correction report is a local artifact at `temp/lychee-docs-audit.json`. It reports **8,576 link occurrences, 2,850 unique destinations, 469 errors, and 5 timeouts**. Error occurrences include 329 HTTP 404 responses, 45 HTTP 403 responses, 21 missing local files, and 54 cached errors; these are not counts of unique broken destinations. The 21 missing-local-file findings come from raw HTML links in `tutorials/templates/PROGRESS_TRACKER_VISUAL_REFERENCE.md` (20) and `tutorials/14-security-networking/README.md` (1). They resolve relative to the generated pages rather than the Markdown source paths. A cache-disabled offline Lychee check of those two pages in `temp/docs-pr153-site`, requiring `index.html` for directory destinations, reported **285 successful local links, 77 excluded links, and no errors**. Those paths were left unchanged; this verifies the existing local build, not deployed navigation or anchors. The TLS hostname mismatch affects `https://cloud.cio.gov/strategy/`; certificate verification was not disabled. The audit retained CI's accepted statuses (including 429) and exclusions, and did not check anchors or deployed navigation. The unsupported CI flag `--retry 2` was corrected to `--max-retries 2` and passed an offline CLI argument check. Ten broken OneLake security references were subsequently corrected using current Microsoft Learn guidance: a fresh, cache-disabled HTTP check extracted **10 links across 2 destinations**, with **10 successes, no exclusions, and no errors**. The documentation contract tests also passed (15 tests). The full audit has not been rerun after those corrections; its baseline counts must not be presented as remaining failures. The external-link step remains advisory pending backlog resolution.
2. **Rename redirects** — HTTP fetches in this pass followed the old GitHub repository URL to the corrected repository name, and the current Pages homepage loaded. The old Pages URL returned 404; repository redirects do not establish Pages redirects. A repository search found no occurrences of the old Pages URL. Git-clone redirects and deployed deep links remain unverified.
3. **Dependency PR #153** — the reviewed diff changes only `requirements-docs.txt`, raising the PyMdown Extensions minimum from 11.0.2 to 12.0.1. The [upstream changelog](https://facelessuser.github.io/pymdown-extensions/about/changelog/) documents breaking parsing changes to BetterEm, Caret, Mark, and Tilde, all enabled here. After the initial approval request expired, the operator approved a retry. The explicitly pinned build (`uv run --with-requirements requirements-docs.txt --with pymdown-extensions==12.0.1 python -m mkdocs build --strict --site-dir temp/docs-pr153-site`) completed in **74.55 seconds**. This establishes local build compatibility, not unchanged rendering. The existing browser workflow targets the published site even on pull requests, and its tests do not assert the changed emphasis and delimiter behavior; rendered-output review remains open. No PR approval or merge was submitted.
4. **Generator API review** — NOAA now exposes a flat default weather `schema` and separate `domain_schemas`. Tests cover the new shape, but not backward compatibility with the previous nested shape. The caller search found no repository uses of `schema["weather"]` or `schema["storm"]`; external callers remain unverified. This is a runtime API change, not solely a typing annotation change.
5. **Review and publication** — both delegated review attempts stopped without usable findings. An inline review covered the generator diffs and restored mypy gate; the NOAA API compatibility concern remains open. The regression run above exercises the changed generators but does not establish output equivalence with their previous implementations. Independent review, commit, publication, and remote issue reconciliation remain outstanding. Local test results do not establish deployment success.

## Historical issue recommendations — 2026-09-15

The following recommendations are retained as historical context, not current issue status. They have not been reconciled against GitHub in this validation pass. In particular, `mkdocs.yml` records the repository rename as completed on 2026-09-03; the deferred-rename recommendation below is stale and must not be used as the current action plan.
- **#142 (campaign meta)** — THIS reconciliation is its first pilot deliverable. Recommend: post this matrix, then close #142 with the 3 open items above either (a) spun into a focused follow-up issue or (b) explicitly accepted as deferred. The campaign's broad 'inventory + reconcile' goal is met by this document.
- **#105 (repo rename)** — owner-executed GitHub setting (rename + redirect verification + CSA-in-a-Box notification). Cannot be closed by code; deferred by owner decision 2026-05. Recommend: keep open, or close as 'won't do for now' with the prepped 5-step sequence retained for when the owner chooses to execute.
