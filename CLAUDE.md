# Claude Code - Microsoft Fabric POC Project

## Project Overview

**Name:** Supercharge Microsoft Fabric - Casino/Gaming Industry POC + Federal Expansions
**Type:** Infrastructure + Documentation + Data Engineering
**Primary Stack:** Bicep, Python, PySpark, KQL, DAX
**Target Platform:** Microsoft Fabric (F64 SKU)
**Phase Status:** Phase 14 ("One-Stop Shop Completion") Complete (2026-04-27, 119 features across 9 waves — see `validation/phase14_regression_report.md`) and Phase 15 Complete (Layout, Visual Impact & CSA-in-a-Box, 2026-05-05). Since then: doc-site polish, tutorial-57 (Databricks Better Together), positioning/branding/CI fixes, and a repo-grounded Copilot agent (2026-05 to 2026-09) have shipped as unphased maintenance — see `git log --since=2026-05-05`. **Maintenance reconciliation (2026-09-11):** The Phase 14 plan already records COMPLETE. The SOC 2 matrix exists as `docs/compliance-templates/soc2-control-matrix.md` rather than the originally planned filename. The standalone pipeline guide now exists locally at `docs/tutorials/41-synapse-to-fabric/03_pipeline_migration.md` and is linked from Tutorial 41 and site navigation; it still requires commit/review. These documentation deliverables do not establish cloud migration or audit validation. **Local revalidation (2026-11-17):** `uv run pytest -q` reports 777 passed and 6 skipped; documentation/path contracts pass (28), and the isolated Great Expectations 0.18.22 runner passes all six generator-backed suites. It requires `FABRIC_POC_HASH_SALT` for player/compliance generation; sample CSVs remain unchanged. See `validation/great_expectations/README.md` and the dated regression report. The Phase 14 PRP shipped on 2026-12-06 (PR #183); see `PRPs/shipped/phase14-one-stop-shop.md`.

## Key Technologies

- **Infrastructure:** Azure Bicep, ARM Templates, GitHub Actions
- **Data Processing:** PySpark, Python, Delta Lake
- **Real-Time:** Eventstreams, Eventhouse, KQL
- **BI:** Power BI, Direct Lake, DAX
- **Governance:** Microsoft Purview
- **Testing:** pytest, Great Expectations
- **New Features:** Fabric IQ, Real-Time Intelligence, AI Copilot, Data Mesh, Digital Twin Builder, Data Agents, OneLake Security, Iceberg Interop, Mirroring, Direct Lake, SQL Database, GraphQL, Semantic Link, OneLake Catalog, AutoML, Translytical, MCP, Workspace Monitoring, Copy Job CDC

## Directory Structure

```
infra/              - Bicep IaC modules and deployments
docs/               - Architecture, deployment, best practices, feature docs
  best-practices/   - Error handling, alerting, performance, governance, CI/CD, CMK, OAP, capacity, BCDR, testing, RBAC, network, medallion, migration, observability, multi-tenant, sharing, CDC
  features/         - 97 feature pages at 2026-12-14 (94 at 2026-12-05; incl. index, whats-new): Fabric IQ, RTI, Copilot, Data Mesh, DTB, Data Agents, OneLake Security, Mirroring, Direct Lake, SQL DB, GraphQL, Semantic Link, Catalog, AutoML, Translytical, MCP, Monitoring, Copy Job, Iceberg, dbt, MLV, Vector DB
  tutorials/        - 58 numbered tutorials (00-57) plus capability-refresh/ (4 bundles, 37 groups at 2026-12-19; 33 at 2026-12-14; 32 at 2026-12-05)
    _migration_common/ - Shared code for the companion scripts in Tutorials 41 to 45
  poc-agenda/       - 3-day workshop materials
  validation/       - Capability coverage matrix, audit, ownership map, phase reports
data_generation/    - 74 generator modules at 2026-12-14 (73 at 2026-12-05) (casino, federal, streaming, analytics, industry verticals, VA)
  open_data/        - Real federal dataset download scripts (USDA, SBA, NOAA, EPA, DOI, DOJ)
notebooks/          - 214 Fabric-importable notebook sources (.py) at 2026-12-14 (211 at 2026-12-05) (medallion + streaming + federal + AI)
  bronze/           - 61 Bronze ingestion notebooks (60 at 2026-12-05)
  silver/           - 60 Silver transformation notebooks (59 at 2026-12-05)
  gold/             - 66 Gold KPI/analytics notebooks (65 at 2026-12-05) (+ digital twin, AI functions)
  docs/use-cases/   - Applied analytics use cases with published references
scripts/            - Deployment scripts (fabric-cicd)
  demos/fabric-capability-refresh/ - 37 local-validation demo groups at 2026-12-19 (33 at 2026-12-14; 32 at 2026-12-05) (analytics, data-movement, intelligence, operations)
validation/         - 1,437 collected unit tests (`validation/unit_tests`) + 40 Great Expectations suite files at 2026-12-14 (1,390 and 40 re-measured at c99d21f; the 2026-12-05 text said 1,327)
```

Counts above were re-taken on 2026-12-14 (`git ls-tree`/`find`, `pytest --collect-only`); they drift, so recount before quoting them elsewhere.

## Coding Conventions

### Bicep
- Use camelCase for parameter names
- Use PascalCase for resource symbolic names
- Always include description decorators
- Use modules for reusability
- Follow Azure naming conventions with project prefix

### Python (Data Generators)
- Use snake_case for functions and variables
- Use PascalCase for classes
- Include type hints
- Use dataclasses or Pydantic for schemas
- Follow PEP 8

### PySpark (Notebooks)
- Use Delta Lake format for all tables
- Include schema enforcement
- Document transformations with markdown cells
- Use parameterized cells for configuration

### KQL
- Use PascalCase for function names
- Include comments for complex queries
- Optimize for performance (limit early, filter first)

## Common Patterns

### Medallion Architecture
- **Bronze:** Raw ingestion, append-only, minimal transformation
- **Silver:** Cleansed, validated, schema-enforced, deduped
- **Gold:** Business aggregations, KPIs, star schema

### Data Quality
- Schema validation at ingestion
- Null/completeness checks
- Referential integrity verification
- Business rule validation

### Compliance Data
- CTR threshold: $10,000
- SAR patterns: Multiple transactions $8K-$9.9K
- W-2G threshold: $1,200 (slots), $600 (keno), $5,000 (poker)
- PII: Hash SSN, mask card numbers

## Important Files

| File | Purpose |
|------|---------|
| `infra/main.bicep` | Root IaC orchestration (+ Workspace Identity, Tags) |
| `infra/modules/fabric/fabric-capacity.bicep` | Fabric F64 deployment |
| `infra/modules/security/workspace-identity.bicep` | Workspace Identity (GA 2026) |
| `data_generation/generators/base_generator.py` | Generator base class |
| `notebooks/bronze/01_bronze_slot_telemetry.py` | Primary Bronze pattern |
| `scripts/fabric-cicd-deploy.py` | fabric-cicd deployment script |
| `.github/workflows/deploy-fabric.yml` | CI/CD pipeline for Fabric items |

## Testing Commands

```bash
# Validate Bicep
az bicep build --file infra/main.bicep

# Run all unit tests (1,437 collected at 2026-12-14)
pytest validation/unit_tests/ -v

# Run by category (collected counts at 2026-12-14; unchanged since 2026-12-05)
pytest validation/unit_tests/test_generators.py -v      # Casino (30 tests at 2026-12-14)
pytest validation/unit_tests/federal/ -v                 # Federal (125 tests at 2026-12-14)
pytest validation/unit_tests/streaming/ -v               # Streaming (45 tests at 2026-12-14)
pytest validation/unit_tests/analytics/ -v               # Analytics (30 tests at 2026-12-14)

# Capability-refresh contracts (top-level tests/ is not in pytest testpaths; name files explicitly)
uv run pytest tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --noconftest -q
uv run pytest tests/test_documentation_contracts.py tests/test_maintenance_contract.py --noconftest -q

# Run data quality tests
great_expectations checkpoint run bronze_checkpoint
```

## Deployment Commands

```bash
# What-if analysis
az deployment sub what-if --location eastus2 \
  --template-file infra/main.bicep \
  --parameters infra/environments/dev/dev.bicepparam

# Deploy
az deployment sub create --location eastus2 \
  --template-file infra/main.bicep \
  --parameters infra/environments/dev/dev.bicepparam
```

## Phase 7 Completion (2026-03-11)

Phase 7 delivered 71 features across 5 waves with zero regressions:

| Wave | Scope | Features | Tests |
|------|-------|----------|-------|
| Wave 1 | Federal Agencies (USDA, SBA, NOAA, EPA, DOI) | 26 | 54 |
| Wave 2 | Migration & Streaming | 19 | 20 |
| Wave 3 | Video, Movement, Geolocation Analytics | 12 | 30 |
| Wave 4 | Tribal Healthcare + DOT/FAA | 15 | — |
| Wave 5 | Final Regression | 1 | 134 (full) |

## Phase 8 Progress (2026-03-12)

Phase 8 expands all 5 federal agencies (USDA, SBA, NOAA, EPA, DOI) to full POC parity with Casino/Gaming:

| Wave | Scope | Status |
|------|-------|--------|
| Wave 1 | Federal POC Parity (5 agencies x Bronze/Silver/Gold + tutorials) | Complete |
| Wave 2 | Best Practices (error handling, alerting, performance, governance) | Complete |
| Wave 3 | New Features (Fabric IQ, RTI, Copilot, Data Mesh) | Complete |
| Wave 4 | Open data download framework + documentation updates | Complete |

## Phase 9 Completion (2026-04-13)

Phase 9 modernizes the POC for the new Microsoft Fabric experience (July 2025 - April 2026 GA wave):

| Item | Feature | Type | Status |
|------|---------|------|--------|
| 1 | Digital Twin Builder | Doc + Notebook | Complete |
| 2 | Data Agents | Doc | Complete |
| 3 | Fabric IQ Update (Ontology/Plan/Graph) | Doc Update | Complete |
| 4 | RTI Update (Business Events, Maps, SQL Operator) | Doc Update | Complete |
| 5 | OneLake Security | Doc | Complete |
| 6 | Workspace Identity | Bicep Module | Complete |
| 7 | Lakehouse Schemas | Notebook Updates (Bronze/Silver/Gold) | Complete |
| 8 | Shortcut Transformations | Notebook | Complete |
| 9 | fabric-cicd CI/CD | Workflow + Script + Doc | Complete |
| 10 | SQL Audit Logs Compliance | Doc | Complete |
| 11 | Workspace Tags | Bicep Update | Complete |
| 12 | Default Domain Sensitivity Labels | Doc Update | Complete |
| 13 | Outbound Access Protection | Doc | Complete |
| 14 | Customer-Managed Keys | Bicep Update + Doc | Complete |
| 15 | Iceberg Interoperability | Doc | Complete |
| 16 | dbt Integration | Doc | Complete |
| 17 | AI Functions Compliance | Notebook | Complete |
| 18 | Materialized Lake Views | Doc | Complete |
| 19 | Spark Runtime 2.0 Migration | Doc | Complete |
| 20 | Vector Database in Eventhouse | Doc | Complete |

### Phase 9 New Files (18 files, ~12,000+ lines)

**Feature Docs:** digital-twin-builder.md, data-agents.md, onelake-security.md, onelake-iceberg-interop.md, dbt-fabric-integration.md, materialized-lake-views.md, eventhouse-vector-database.md
**Best Practice Docs:** sql-audit-logs-compliance.md, outbound-access-protection.md, customer-managed-keys.md, spark-runtime-migration.md, fabric-cicd-deployment.md
**Notebooks:** 17_gold_digital_twin_demo.py, 17_bronze_shortcut_transformations.py, 17_gold_ai_functions_compliance.py
**Infrastructure:** workspace-identity.bicep, deploy-fabric.yml, fabric-cicd-deploy.py
**Modified Files:** main.bicep, fabric-iq.md, real-time-intelligence.md, data-governance-deep-dive.md, storage-account.bicep, 01_bronze_slot_telemetry.py, 01_silver_slot_cleansed.py, 01_gold_slot_performance.py

## Phase 10 Completion (2026-04-13)

Phase 10 achieves full Fabric landscape coverage — every major feature and enterprise best practice documented:

| Category | Items | Type | Status |
|----------|-------|------|--------|
| Feature Docs (11) | Mirroring, Direct Lake, SQL Database, GraphQL, Semantic Link, OneLake Catalog, AutoML, Translytical, MCP, Workspace Monitoring, Copy Job CDC | Docs | Complete |
| Best Practices (11) | Capacity Planning, BCDR, Testing, Network Security, RBAC, Medallion Deep Dive, Observability, Migration, Multi-Tenant, Data Sharing, Incremental CDC | Docs | Complete |
| Bicep Modules (4) | Warehouse, SQL Database, Pipeline, Alerts & Budgets | IaC | Complete |
| Notebooks (1) | AutoML Weather Forecasting | Notebook | Complete |
| Root Updates (6) | index.md, README.md, CHANGELOG.md, CLAUDE.md, best-practices/README.md, cross-references | Updates | Complete |

### Phase 10 New Files (27 files, ~21,000+ lines)

**Feature Docs:** mirroring.md, direct-lake.md, fabric-sql-database.md, api-for-graphql.md, semantic-link.md, onelake-catalog.md, automl-model-endpoints.md, translytical-task-flows.md, fabric-mcp.md, workspace-monitoring.md, copy-job-cdc.md
**Best Practice Docs:** capacity-planning-cost-optimization.md, disaster-recovery-bcdr.md, testing-strategies.md, network-security.md, identity-rbac-patterns.md, medallion-architecture-deep-dive.md, monitoring-observability.md, migration-patterns.md, multi-tenant-workspace-architecture.md, data-sharing-federation.md, incremental-refresh-cdc.md
**Bicep Modules:** fabric-warehouse.bicep, fabric-sql-database.bicep, fabric-pipeline.bicep, alerts-and-budgets.bicep
**Notebooks:** 03_ml_automl_weather_forecasting.py
**Modified Files:** main.bicep, index.md, README.md, CHANGELOG.md, CLAUDE.md, best-practices/README.md

## Context Notes

- Target SKU is F64 (P1 equivalent) for POC
- Casino domain uses NIGC MICS compliance standards
- Real-time focuses on casino floor monitoring
- Direct Lake is the primary BI connectivity method
- Purview provides governance and lineage
- Phase 7 adds HIPAA (Tribal Healthcare), FedRAMP (DOT/FAA), 42 CFR Part 2 compliance
- Phase 8 adds full medallion notebooks, tutorials, open data scripts, and GE suites for all federal agencies
- Phase 9 adds new Fabric experience features: Digital Twin Builder, Data Agents, OneLake Security, Workspace Identity, Lakehouse Schemas, Shortcut Transformations, Iceberg Interop, fabric-cicd CI/CD, CMK, OAP, SQL Audit Logs, Workspace Tags, dbt Integration, AI Functions, Materialized Views, Vector DB, Spark Runtime 2.0
- Phase 10 adds full landscape coverage: Mirroring, Direct Lake, SQL Database, GraphQL, Semantic Link, OneLake Catalog, AutoML, Translytical, MCP, Workspace Monitoring, Copy Job CDC + 11 enterprise best practices + 4 Bicep modules
- Phase 11 is audit remediation only — no new features; see Phase 11 section below
- All federal datasets use real, publicly available APIs documented in `data_generation/config/federal_datasets.yaml`
- Each agency supports BOTH synthetic data generation AND real open data downloads

## Phase 11 Completion (2026-04-15)

Phase 11 is a pure audit remediation — no new features, only correctness fixes:

| Area | Change |
|------|--------|
| Dead directories | Removed `future-expansions/` references throughout docs |
| CI workflow | Fixed GitHub Actions action versions; fixed deploy-fabric conditional logic |
| Compliance framework | Wired compliance parameter to enforce real controls (CMK, private endpoints, retention) |
| PII generation | Fixed SSN salt to require env var (`FABRIC_POC_HASH_SALT`); replaced Faker SSN with 900-series synthetic |
| Bicep modules | Deleted metadata-only stub modules |
| Notebooks (65) | Bulk-fixed for Fabric compatibility: `dbutils` → `mssparkutils`, `/tmp` → OneLake checkpoints, `lh_bronze.*` namespace |
| Utilities | Added `bronze_utils.py` shared helper |
| Test suite | Restored full suite to 431 passing tests |
| Documentation | Fixed broken tutorial nav links, Tutorial 19/36 false terminals, Tutorial 15 progress tracker, clone URL typos |

## Capability refresh (2026-12-05)

PRP `fabric-capability-refresh` (`PRPs/shipped/fabric-capability-refresh.md`, shipped 2026-12-06 in PR #184) audited this repo against the Fabric release tracker and Power BI monthly updates, with a cutoff of 2026-12-05.

**Delivered (authoring, local):**

- **Coverage matrix:** `docs/validation/fabric-capability-coverage.yaml` has 455 rows at the 2026-12-05 cutoff (255 GA, 186 public preview, 7 unconfirmed, 4 deprecated, 2 roadmap, 1 retired; re-measured at c99d21f it was 457, and on 2026-12-14 it is 459: 250 GA, 191 public preview, 10 unconfirmed, 4 deprecated, 2 roadmap, 2 retired; on 2026-12-17 it is 579: 312 GA, 245 public preview, 12 unconfirmed, 6 deprecated, 1 roadmap, 3 retired; on 2026-12-19 it is 587: 315 GA, 245 public preview, 17 unconfirmed, 6 deprecated, 1 roadmap, 3 retired, 450 with a demo group; on 2026-12-21 it is 587: 317 GA, 246 public preview, 14 unconfirmed, after #253 settled three stages), each with an official URL, status, owner and walkthrough. Companion pages: `fabric-capability-audit.md` and `fabric-capability-ownership.md` in `docs/validation/`.
- **Demo bundles:** 4 bundles (analytics, data-movement, intelligence, operations) with 32 groups at 2026-12-05 (33 at 2026-12-14, after `operations/09-safe-public-sharing`; 37 at 2026-12-19, after four groups for 13 rows). Walkthroughs are in `docs/tutorials/capability-refresh/<bundle>/<NN-group>/`; runnable local validation is in `scripts/demos/fabric-capability-refresh/<bundle>/`. Every group has a local simulation, a portal checklist and a dry-run-by-default cloud smoke script.
- **Contract tests:** `tests/test_fabric_capability_coverage.py` (matrix schema, completeness, destinations) and `tests/test_fabric_capability_demos.py` (bundle structure, not-executed labels, zero-cloud defaults, unsafe-side-effect checks). Both run explicitly in CI.
- **CI:** mypy is now blocking (124 pre-existing errors fixed, no ignores), and ruff covers the new demos and tests.
- **Corrected claims:** Database Hub is GA (database agents preview), Copy job CDC is GA, Business Events publisher and consumer are tracked separately (Activator publisher preview), and workspace-level surge protection is GA. See `docs/features/whats-new.md`.

**Honest limits:**

- **Not executed in Fabric.** Local simulation is not Fabric execution. No cloud smoke test ran, and no tenant setting, permission or resource was changed.
- **Merged.** The work merged to `main` in PR #184.
- Where the release tracker and the matrix disagree (for example Copy job SCD Type 2), `docs/features/whats-new.md` flags the conflict instead of guessing; confirm on Microsoft Learn.

## Task tracking

Work items are **GitHub issues** (`gh issue list`). The execution graph is
`.forge/tasks.json`, written only by `atlas-forge plan` and
`atlas-forge decompose` — never by hand. Run it with `atlas-forge dispatch`, or
`atlas-forge factory run` for an unattended drain.

See [`.github/FORGE_ORCHESTRATION.md`](.github/FORGE_ORCHESTRATION.md) for the
verified command surface. Do not use a command or flag that file has not
verified.

Two things that are NOT true here:

- **`scripts/backlog_to_dag.py` is not shipped in this repository.** It is the
  atlas-forge repo's own parser for its own markdown conventions.
- **`atlas-forge dispatch --dry-run` reporting `0 tasks in 0 waves` is not an
  error.** It reads `.forge/tasks.json`, and a missing file is an empty graph.

The project previously tracked tasks in an Archon MCP server
(id `c0f96f03-5095-4704-a167-9a3f5a3e3ed1`). That server is not running, is not
installed, and is not the intended system. The id is recorded here only so that
older references in `PRPs/plans/` can be recognised as dead. Do not try to
connect to it.

<!-- MANAGED:hygiene BEGIN sha256=c032cdd810ac -- maintained by claude-tools; edit templates/managed/hygiene.md, not this block -->
## Repo hygiene

These rules are fleet-wide and maintained centrally in agent-command-center
(`templates/managed/hygiene.md`). Edit them there, not here.

### Files and folders

- Source lives in the directories this repo already uses. Before creating a new
  top-level directory or a file at the repo root, check whether an existing
  location fits.
- Scratch, probes, logs and one-off scripts go in `temp/` (gitignored) — never
  the repo root, never committed.
- Generated artefacts (build output, coverage, caches, `__pycache__`,
  `node_modules`) are never committed. If one appears in `git status`, fix
  `.gitignore` rather than deleting it by hand each time.
- Delete what you replace. A superseded script, a dead shim or a backup copy
  left beside the real file is a future wrong answer.

### Worktrees and branches

- Remove a worktree once its branch is merged or abandoned
  (`git worktree remove <path>`, then `git worktree prune`). Never remove one
  that has uncommitted changes or unpushed commits without saying so first.
- A worktree untouched for 14 days is a cleanup candidate; report it rather
  than deleting it.
- Delete local branches after their PR merges.

### Documentation stays true

- A change to behaviour updates the docs that describe it **in the same PR**.
- A doc that names a file, command, flag or path that no longer exists is a
  bug, not stale prose.
- Record decisions and their reasons where the next reader will look;
  don't restate what the code, `git log` or `gh` already say.

### Changes and versions

- Commits follow Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:` …).
- User-visible changes are recorded in `CHANGELOG.md`. Where release-please
  manages it, do not hand-edit the changelog or version numbers.
<!-- MANAGED:hygiene END -->

## Project notes

<!-- Per-repo facts: stack, how to run it, deployment gotchas.
     Gate commands live in .claude/hooks/config.ps1, NOT here.
     The orchestration constitution (operating mode, verification, asking vs
     proceeding, WIP limit) is global, in ~/.claude/CLAUDE.md. Do not copy it
     here - duplicating it is how constitutions drift. -->

- Stack:
- Run locally:
- Gates: `powershell -NoProfile -ExecutionPolicy Bypass -File ~/.claude/hooks/verify-gates.ps1 -Mode full`
  (The `~/` spelling is deliberate: agents run this through **bash**, where
  `$env:USERPROFILE\...` expands `$env` to empty and exits 127 before any
  gate runs. Do not "correct" it back.)
