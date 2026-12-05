# Fabric Capability Refresh - Results, Evidence and Publication Status

> **PRP `fabric-capability-refresh` - Item 10 close-out**
> Generated: 2026-12-05
>
> **Local authoring only.** Nothing on this page was published, deployed or executed in a Fabric tenant. Skipped cloud execution and skipped publication are recorded as such; neither is a pass.

---

## 1. Summary and cutoff

| Item | Value |
|------|-------|
| Report date | 2026-12-05 |
| Capability-matrix cutoff | `2026-12-05` (`metadata.cutoff` and `metadata.verified_on` in [`fabric-capability-coverage.yaml`](fabric-capability-coverage.yaml)) |
| Planning baseline | 2026-11-19 (dated at PRP creation; execution rechecked sources at the cutoff above) |
| Matrix rows | **457** reconciled rows, every one with `execution_evidence: not-executed-in-fabric` |
| Demo groups | **32** (4 bundles x 8), 437 matrix rows mapped to a demo group |
| Cloud smoke tests executed | **0** (operator decision 2026-12-05) |
| Pushed / PR / deployed | **No** (operator decision 2026-12-05) |
| Local gates | pytest, ruff check, ruff format, mypy at 3.11 and the full generator unit suite all pass (section 4); `mkdocs build` exits 0 |

How to read this: the matrix and its [audit page](fabric-capability-audit.md) are the per-row record. This page is the close-out: counts, what merged, what was run locally, what was not run, and how the local source differs from the live site.

---

## 2. Coverage counts

Computed from the YAML, not typed by hand. Command (from the repository root):

```bash
uv run python temp/fabric-capability-refresh/item10d/counts.py
```

The script (scratch, not tracked) loads `capabilities` from `docs/validation/fabric-capability-coverage.yaml` and counts with `collections.Counter`. Equivalent one-liner for any field:

```bash
uv run python -c "import yaml,collections as C;r=yaml.safe_load(open('docs/validation/fabric-capability-coverage.yaml',encoding='utf-8'))['capabilities'];print(len(r),C.Counter(x['availability'] for x in r))"
```

### Headline

| Measure | Count |
|---------|-------|
| Rows total | **457** |
| Rows with a `demo_group` | **437** (32 distinct groups) |
| Rows blocked or unconfirmed | **10** (all `action: blocked`, `availability: unconfirmed`, `authoring_disposition: blocked-no-demo`) |
| Roadmap rows (isolated, never advertised as runnable) | 2 |

### By availability

| Availability | Rows |
|---|---|
| `ga` | 248 |
| `public-preview` | 191 |
| `unconfirmed` | 10 |
| `deprecated` | 4 |
| `retired` | 2 |
| `roadmap` | 2 |

### By action (baseline meaning from Item 1)

| Action | Rows |
|---|---|
| `add` | 277 |
| `update` | 146 |
| `retain` | 22 |
| `blocked` | 10 |
| `roadmap` | 2 |

### By gap (baseline meaning from Item 1)

| Gap | Rows |
|---|---|
| `missing` | 270 |
| `incomplete` | 117 |
| `none` | 26 |
| `stale-status` | 26 |
| `incorrect` | 18 |

### By authoring disposition (final, after Items 2-8)

| Authoring disposition | Rows |
|---|---|
| `authored-demo-bundle` | 437 |
| `blocked-no-demo` | 10 |
| `authored-feature-page` | 4 |
| `no-demo-by-design` | 4 |
| `roadmap-isolated` | 2 |

### By workload

| Workload | Rows |
|---|---|
| `RTI` | 65 |
| `Data Factory` | 61 |
| `Data Engineering` | 46 |
| `Power BI` | 40 |
| `Admin` | 39 |
| `Data Warehouse` | 33 |
| `OneLake` | 31 |
| `Security` | 27 |
| `Mirroring` | 24 |
| `Platform/DevOps` | 23 |
| `IQ` | 22 |
| `Data Science` | 20 |
| `Databases` | 14 |
| `Industry` | 9 |
| `Apps` | 3 |

> **Counts note.** The script's totals differ by one row between `ga` (248) and `public-preview` (191) from the hand-maintained `metadata.counts` block in the YAML (`ga: 247`, `public-preview: 192`). The row-level data wins; the metadata block is one row out of date. This page does not edit the matrix; the discrepancy is listed under [known gaps](#8-known-gaps-and-not-re-verified).

### Blocked and unconfirmed rows

Each is blocked because official sources conflict or are silent. No demo is runnable for these rows and no GA label is claimed. Full reasons are in each row's `action_reason`.

| Row id | Why it is blocked |
|--------|-------------------|
| `dm-copyjob-custom-capture-names` | Two official articles contradict each other: the CDC copy job limitations say custom capture names are unsupported, while the Azure SQL CDC tutorial and the release tracker say they are supported. |
| `analytics-lakehouse-maintenance-activity` | The activity article has no stage banner; the September 2026 tracker says GA while the lakehouse-table-maintenance article still says Preview. |
| `analytics-warehouse-scalar-udfs` | The tracker preview table says scalar UDFs are a preview feature; the Learn articles carry no preview banner. |
| `intel-ds-ai-functions-notebooks` | The AI Functions overview has no stage banner; the tracker has no GA row for text AI functions, while the AI feature-state page lists AI functions as Preview. |
| `ops-workspace-ip-firewall` | The workspace IP firewall articles carry no stage label and the setting is enabled by default, while earlier material called it preview. |
| `ops-workspace-cmk-eventhouse-and-byok` | The tracker lists Eventhouse customer-managed keys as GA (September 2026) but the encryption article's own wording still conflicts; the BYOK half is unconfirmed. |
| `ops-terraform-provider` | The release plan lists the Terraform provider as public preview (shipped 2024) while the end-to-end automation tutorial presents it without a stage; no GA statement found. |
| `ops-fabric-admin-apis` | The December 2023 preview entry has no GA graduation entry, yet admin API articles describe it without a preview banner. |
| `ops-extensibility-toolkit` | The overview has no stage banner; the admin-portal additional-workloads headings and other sources disagree on stage. |
| `ops-external-data-sharing` | The overview and enable articles carry no banner, but the tenant settings index describes the accept-shares setting with the security limitations of a preview feature. |

---

## 3. Deliverables by item

Commits are taken from the PRP Execution state table (`PRPs/active/fabric-capability-refresh.md`) and `git log --oneline 79a8767..HEAD` (91 commits on the feature branch since the `docs/use-case-depth` merge `79a8767`). All of them are local; none is pushed.

| Item | Scope | Merged commits (from the Execution state table) | Files (vs `79a8767`) |
|------|-------|--------------------------------------------------|----------------------|
| 1 | Source universe, matrix, audit, ownership map | `487729a` (pass 1) plus operator-approved gap-fill pass | 3 new files in `docs/validation/` |
| 2 | Canonical feature pages corrected and completed | lanes `74a5368` (ops), `a41f888` (dm), `9e7c350` (intel), `0cbb3ff` (analytics); `522f8cd` jargon fix; follow-up `8932820` domain restore | `docs/features/`: 27 new, 63 modified |
| 3 | Data movement bundle (8 groups) | `38829cd` (01-04), `1741b95` (05-08) | in `scripts/demos` (187 new files across all bundles) and `docs/tutorials/capability-refresh` (68 new files across all bundles) |
| 4 | Analytics bundle (8 groups) | `81caba1` (01-04), `55f3f7d` (05-08), `0669d8b` fix-forward | included above |
| 5 | Intelligence bundle (8 groups) | `8099de1` (01-04), `8269390` (05-08) | included above |
| 6 | Operations bundle (8 groups) | `f0194d8` (01-04), `8509774` (05-08); Snyk remediation `675e75d` | included above |
| 7 | Existing tutorials and notebooks reconciled | `93a0641` (analytics + ops), `f63bc73` (dm), `1060e4d` (intel tutorials), `ecf5e93` (intel notebooks) | 28 existing tutorial files and 11 notebooks modified (38 updated, 3 retained per the PRP table) |
| 8 | Use cases, best practices, runbooks | `16622e3` (db/RTI/AI), `ce97c52` (pipelines/CDC), `3cf8d93` (migration/analytics/BI), `0e447e4` (ops/security) | 14 use cases, 21 best-practice pages, 7 runbooks, 1 POC-agenda page modified; all 18 top-level use cases stay at or above 5,000 words (smallest 5,741 per the PRP) |
| 9 | Contract tests, mypy and CI | `8fc4b2a` (coverage tests, 25), `70ddfdf` (demo-safety tests, 244), `3f386fc` (mypy 124 to 0 errors), `2f530e6` (CI); matrix fix `4f1a6b4`; format `53c98fb` | 2 new test files; 2 workflow files and 17 generator files modified |
| 10 | Navigation, release context, reconciliation, this report | 10C `c62726f` (merge `4d71202`), 10B `0b9ceea` (merge `234018a`), 10A `9db5ea8`, 10E `a3ff55b`, merge `dfc3705`; 10D is the commit that adds this page | `mkdocs.yml`, `README.md`, `CLAUDE.md`, indexes, matrix reconciliation, this page |

Totals against `79a8767`: 456 files changed (`git diff --shortstat 79a8767...HEAD`: 71,107 insertions, 7,687 deletions); 98 added and 134 modified under `docs/`.

---

## 4. Local evidence

Run on 2026-12-05 from the final merged tree (`dfc3705`) in an isolated worktree. Raw result lines are pasted as printed.

| Gate | Command (abridged) | Result |
|------|--------------------|--------|
| Contract tests | `uv run pytest tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py tests/test_documentation_contracts.py tests/test_sample_data_paths.py tests/test_gx_connector_contracts.py --noconftest -q` | `307 passed in 116.17s (0:01:56)` |
| Ruff lint | `uv run ruff check data_generation/ validation/ scripts/demos/fabric-capability-refresh/ tests/test_fabric_capability_coverage.py tests/test_fabric_capability_demos.py --config pyproject.toml` | `All checks passed!` |
| Ruff format | `uv run ruff format --check` on the same targets | `404 files already formatted` |
| mypy (exactly as CI, Python 3.11) | `uv run --isolated --no-project --python 3.11 --with-requirements requirements.txt --with "mypy>=2.1.0" --with "pandas-stubs>=2.3.3.260113" --with "types-python-dateutil>=2.9.0.20260408" python -m mypy --python-version 3.11 data_generation/generators/ --ignore-missing-imports --namespace-packages --explicit-package-bases` | `Success: no issues found in 92 source files` (plus the note `pyproject.toml: note: unused section(s): module = ['validation.unit_tests.*']`) |
| Generator unit suite | `FABRIC_POC_HASH_SALT=test-only-salt uv run pytest validation/unit_tests/ -q` | `1326 passed, 2 skipped in 115.69s (0:01:55)` |
| Documentation build | `uv run mkdocs build` | `exit 0`; `Documentation built in 83.47 seconds` |

### Build warnings: baseline versus new

**Baseline (not caused by this work):** one notice, the MkDocs 2.0 / plugin-support banner printed by a plugin ("MkDocs may break support for all existing plugins and themes soon"). It is advice about the framework, not a build problem, and the build was not migrated. The PRP planning notes recorded this same banner as baseline.

**New warnings introduced by this page or by Items 1-10:** none. The log has no `WARNING` or `ERROR` line about links, anchors, nav or missing files. The earlier "nav reference to `validation/fabric-capability-refresh-results.md` not found" warning is gone now that the page exists. Items 6-8 recorded 3 baseline warnings (plugin banner, not-in-nav pages reserved for Item 10, a pre-existing disaster-recovery anchor); the not-in-nav and anchor warnings no longer appear in this build. `--strict` was not used. The log is not tracked; it was written to `temp/fabric-capability-refresh/item10d/build.log`.

### What these results do and do not establish

- They establish local, deterministic behaviour: matrix schema and path contracts, demo-bundle structure and zero-cloud defaults (sockets blocked, preflight fails without configuration, `cloud_smoke.py` defaults to dry run), lint, format, typing and the unit suite.
- They do **not** establish that any demo works in Fabric, that any preview is available in a given region, or that any link on the published site works. The full suite also runs in CI, which has not run on this branch because nothing was pushed.
- The 2 skipped unit tests are the pre-existing skips already reported in the Item 9 evidence.

---

## 5. Link and anchor triage on changed pages

Method: `git diff --name-only --diff-filter=AM <base>...HEAD -- docs`, keep `.md`, then resolve every relative inline link and every `#anchor` from the page's own directory (anchors computed with the same `toc` slug rule MkDocs uses, plus explicit `{#id}` attributes and HTML `id=` attributes; fenced code skipped; external URLs not checked here). The scratch script is `temp/fabric-capability-refresh/item10d/links.py`.

Two bases were used, because the local `main` ref (`25b3c1c`) is older than the `docs/use-case-depth` merge `79a8767` that this branch already contains.

| Base | Changed `.md` pages | Relative links checked | Broken |
|------|---------------------|------------------------|--------|
| `79a8767` (true start of this PRP's work) | 230 | 2,934 | **1** |
| local `main` (`25b3c1c`, as requested) | 305 | 4,080 | **3** |

Broken links found (all three exist unchanged on `main`; none was introduced on this branch):

| Page | Line | Target | Problem |
|------|------|--------|---------|
| `docs/tutorials/07-governance-purview/README.md` | 923 | `#-tutorial-07-governance--purview` | anchor not found (emoji-prefixed heading slug) |
| `docs/faq.md` | 928 | `security.md#-compliance-requirements` | anchor not found (emoji-prefixed heading slug) |
| `docs/faq.md` | 1014 | `security.md#-network-security` | anchor not found (emoji-prefixed heading slug) |

The two `faq.md` rows only appear against local `main` because they come from the `docs/use-case-depth` work that `main` does not yet contain; they are not caused by Item 1-10 edits. Zero newly introduced missing internal files or anchors on pages changed by Items 1-10. Nothing outside this page was fixed.

---

## 6. Execution evidence

> **No cloud smoke tests were executed.** The operator decided on 2026-12-05 not to run cloud smoke tests in Item 10. All 32 demo groups, and all 457 matrix rows, are labelled **`not executed in Fabric`**. Skipped execution is not a pass.

What did run locally for every group (Items 3-6 orchestrator verification, repeated as contract tests in Item 9): deterministic input generation, local validation, preflight that exits non-zero without configuration, and `cloud_smoke.py` in dry-run mode with sockets blocked. That proves the scaffolding is safe and self-consistent. It is a simulation, not a Fabric run.

Before anyone runs a group in the cloud, each needs: an approved sandbox workspace, a capacity or SKU that supports the feature, a principal with the stated permissions, a pre-approved budget ceiling and a scope file naming the resources the cleanup may delete. The table summarises each group's README. Open the README for the full prerequisites (region, license, tenant settings, secrets handling, cleanup).

| Group (walkthrough) | `cloud_smoke.py` | Capacity / SKU prerequisite | Principal / permissions | Cost bound |
|---------------------|------------------|-----------------------------|-------------------------|------------|
| [`data-movement/copy-job-incremental-cdc`](../tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/README.md) | `scripts/demos/fabric-capability-refresh/data-movement/copy-job-incremental-cdc/cloud_smoke.py` (exists) | A Fabric capacity (F2 or larger, or a trial) in a sandbox workspace you own. Copy job consumes capacity units while it runs; see Cost bounds. | Workspace Contributor (or higher) on the sandbox workspace; connection permission on the source. CDC setup on the source needs the database-side ... | Keep the sandbox small: 235 total synthetic rows, one Copy job per section, schedule runs no more often than every 15 minutes and disable ... |
| [`data-movement/mirroring-database-sources`](../tutorials/capability-refresh/data-movement/02-mirroring-database-sources/README.md) | `scripts/demos/fabric-capability-refresh/data-movement/mirroring-database-sources/cloud_smoke.py` (exists) | Fabric capacity F2 or larger (or trial) in a sandbox workspace. Mirroring replication compute is free, but extended capabilities (change data feed, ... | Workspace Contributor+; source-side permissions per source article (for example database-owner rights, `sysadmin` for SQL Server CDC setup, ... | Mirroring replication compute and the base mirrored storage are free up to your capacity size; extended capabilities (Delta change data ... |
| [`data-movement/mirroring-catalog-and-open`](../tutorials/capability-refresh/data-movement/03-mirroring-catalog-and-open/README.md) | `scripts/demos/fabric-capability-refresh/data-movement/mirroring-catalog-and-open/cloud_smoke.py` (exists) | Fabric capacity F2 or larger (or trial) in a sandbox workspace. Catalog mirroring stores metadata and shortcuts only; open mirroring stores Delta ... | Workspace Contributor+; read access on the external catalog's service principal/token as the connector article requires. For open mirroring: write ... | Catalog mirroring does not copy data, so Fabric-side cost is capacity time only; the partner platform bills its own compute and egress, so ... |
| [`data-movement/dataflow-gen2-authoring`](../tutorials/capability-refresh/data-movement/04-dataflow-gen2-authoring/README.md) | `scripts/demos/fabric-capability-refresh/data-movement/dataflow-gen2-authoring/cloud_smoke.py` (exists) | Fabric capacity F2 or larger (or trial) in a sandbox workspace. Dataflow refreshes consume capacity units; the AI prompt transform bills as Fabric ... | Workspace Contributor+ on the sandbox. Public REST API: a Microsoft Entra user token (not a service principal; service principals are unsupported ... | 412 rows is tiny; the cost driver is refresh frequency and the AI transform. |
| [`data-movement/migration-assessment`](../tutorials/capability-refresh/data-movement/05-migration-assessment/README.md) | `scripts/demos/fabric-capability-refresh/data-movement/migration-assessment/cloud_smoke.py` (exists) | An F SKU capacity for the scratch workspace. Viewing an ADF factory in Fabric consumes no capacity; running anything does. Teradata Migration ... | Contributor or Member on the scratch workspace; Reader on the throwaway ADF factory and Synapse workspace. No write access to production factories. | No capacity is consumed by the local simulation. |
| [`data-movement/pipelines-orchestration-gateways`](../tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md) | `scripts/demos/fabric-capability-refresh/data-movement/pipelines-orchestration-gateways/cloud_smoke.py` (exists) | F SKU (F2 is enough for the pipeline steps). VNet data gateways need P, F (F8 or larger recommended) or A4 and above; Airflow jobs are not available ... | Member or Contributor on the scratch workspace; gateway admin only on gateways you installed for this demo. | Local simulation costs nothing. |
| [`data-movement/operational-databases-hub`](../tutorials/capability-refresh/data-movement/07-operational-databases-hub/README.md) | `scripts/demos/fabric-capability-refresh/data-movement/operational-databases-hub/cloud_smoke.py` (exists) | An F SKU capacity for SQL database and Cosmos DB. Database Hub itself needs a free license and no capacity. | Workspace Admin or Member to create a SQL database; Reader on subscriptions for Database Hub; only the creating Entra user can connect to HorizonDB. | SQL database consumes capacity while active; keep the smoke test under one hour and let the script delete it. |
| [`data-movement/apps-writeback`](../tutorials/capability-refresh/data-movement/08-apps-writeback/README.md) | `scripts/demos/fabric-capability-refresh/data-movement/apps-writeback/cloud_smoke.py` (exists) | A Fabric capacity or a Pro workspace for Fabric Apps. Translytical task flows need a user data function and a Power BI report on a capacity workspace. | Member or Contributor on the scratch workspace; write access only to the warehouse or SQL database you created for the demo. | Local simulation costs nothing. |
| [`analytics/lakehouse-schemas-shortcuts-maintenance`](../tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md) | `scripts/demos/fabric-capability-refresh/analytics/lakehouse-schemas-shortcuts-maintenance/cloud_smoke.py` (exists) | Fabric F SKU (F2 or larger) or a trial capacity. No Power BI Pro license is needed for the Spark and lakehouse steps. | Workspace Contributor or higher to create a lakehouse, schemas, shortcuts and run notebooks. Admin is only needed for tenant settings. Delegated ... | Starter pool sessions only. |
| [`analytics/spark-runtime-compute-performance`](../tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md) | `scripts/demos/fabric-capability-refresh/analytics/spark-runtime-compute-performance/cloud_smoke.py` (exists) | Fabric F SKU (F2 or larger) or a trial capacity. No Power BI Pro license is needed for the Spark and lakehouse steps. | Workspace Admin to create a custom pool; Member or Contributor for notebooks and environments. | Upper bound for the demo pool: 2 Small nodes = 8 vCores = 4 CU, so at most 4 CU-hours per busy hour (computed by `local_validation.py`; an ... |
| [`analytics/notebook-portability-authoring`](../tutorials/capability-refresh/analytics/03-notebook-portability-authoring/README.md) | `scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/cloud_smoke.py` (exists) | Fabric F SKU (F2 or larger) or a trial capacity. No Power BI Pro license is needed for the Spark and lakehouse steps. | Workspace Admin or Member to connect Git and sync data access roles (DAR) metadata; the Git provider account needs write access to a throwaway repo; ... | Portal-heavy; compute use is a few minutes of starter pool. |
| [`analytics/materialized-lake-views`](../tutorials/capability-refresh/analytics/04-materialized-lake-views/README.md) | `scripts/demos/fabric-capability-refresh/analytics/materialized-lake-views/cloud_smoke.py` (exists) | Fabric F SKU (F2 or larger) or a trial capacity. No Power BI Pro license is needed for the Spark and lakehouse steps. | Workspace Contributor or higher on the lakehouse; Delta Change Data Feed must be enabled on every source table you want refreshed incrementally. | Spark sessions only (starter pool); each refresh on 1,000 rows is seconds of capacity. |
| [`analytics/onelake-open-formats-interop`](../tutorials/capability-refresh/analytics/05-onelake-open-formats-interop/README.md) | `scripts/demos/fabric-capability-refresh/analytics/onelake-open-formats-interop/cloud_smoke.py` (exists) | Fabric capacity F2 or larger (F64 is the POC SKU). Trial capacity is acceptable for the portal steps. Table format virtualization is not available ... | see README Prerequisites | - Fabric capacity is the only billable resource. |
| [`analytics/warehouse-development-recovery`](../tutorials/capability-refresh/analytics/06-warehouse-development-recovery/README.md) | `scripts/demos/fabric-capability-refresh/analytics/warehouse-development-recovery/cloud_smoke.py` (exists) | Fabric capacity F2 or larger (F64 is the POC SKU) in a region supporting Warehouse. Restore points cannot be created while the capacity is paused. | see README Prerequisites | - Compute for clone, restore-point creation and restore consumes capacity; restore itself adds no storage charge. |
| [`analytics/warehouse-performance-sql-endpoint`](../tutorials/capability-refresh/analytics/07-warehouse-performance-sql-endpoint/README.md) | `scripts/demos/fabric-capability-refresh/analytics/warehouse-performance-sql-endpoint/cloud_smoke.py` (exists) | Fabric capacity F2 or larger (F64 is the POC SKU). GPU query acceleration is limited to East US, East US 2, South Central US, South East Asia and ... | see README Prerequisites | - Clustering adds ingestion cost; caching and Query Insights have no separate documented charge. |
| [`analytics/semantic-models-direct-lake-reports`](../tutorials/capability-refresh/analytics/08-semantic-models-direct-lake-reports/README.md) | `scripts/demos/fabric-capability-refresh/analytics/semantic-models-direct-lake-reports/cloud_smoke.py` (exists) | Fabric capacity (F or P SKU) only for Direct Lake; no gateways. F64 guardrails: 5,000 Parquet files, 5,000 row groups, 1,500 million rows per table. ... | see README Prerequisites | - Fabric capacity is the main cost. |
| [`intelligence/eventstream-sources-processing-destinations`](../tutorials/capability-refresh/intelligence/01-eventstream-sources-processing-destinations/README.md) | `scripts/demos/fabric-capability-refresh/intelligence/eventstream-sources-processing-destinations/cloud_smoke.py` (exists) | A Fabric capacity (or trial) with room for Eventstream and Eventhouse. Smallest F SKU your approver allows; several sources are external services ... | Contributor or higher on the scratch workspace; connection permissions on any cloud connection a source uses; Member or higher for Cribl OAUTHBEARER. | Local simulation costs nothing. |
| [`intelligence/business-events`](../tutorials/capability-refresh/intelligence/02-business-events/README.md) | `scripts/demos/fabric-capability-refresh/intelligence/business-events/cloud_smoke.py` (exists) | A Fabric capacity (or trial). Business events core and Eventstream publish are GA; Activator as a publisher is preview. | Contributor or higher on the workspace; the Publish permission on the business event through a data access role for every publishing identity; ... | Local simulation costs nothing. |
| [`intelligence/eventhouse-operations-security`](../tutorials/capability-refresh/intelligence/03-eventhouse-operations-security/README.md) | `scripts/demos/fabric-capability-refresh/intelligence/eventhouse-operations-security/cloud_smoke.py` (exists) | A Fabric capacity (or trial). Eventhouse needs a supported capacity. Vector plugins need an Azure OpenAI deployment you own; security rows need ... | Contributor or higher to create the Eventhouse; workspace admin and tenant admin for outbound access protection, customer-managed keys and Private ... | Local simulation costs nothing. |
| [`intelligence/activator-dashboards-maps`](../tutorials/capability-refresh/intelligence/04-activator-dashboards-maps/README.md) | `scripts/demos/fabric-capability-refresh/intelligence/activator-dashboards-maps/cloud_smoke.py` (exists) | A Fabric capacity (or trial). Maps need their tenant settings (including Azure Maps); anomaly detection is preview and billed; Copilot rows need ... | Contributor or higher on the workspace; permission to the Eventhouse or Warehouse the rule reads; an email address you own for notifications. | Local simulation costs nothing. |
| [`intelligence/data-agents-operations-agent`](../tutorials/capability-refresh/intelligence/05-data-agents-operations-agent/README.md) | `scripts/demos/fabric-capability-refresh/intelligence/data-agents-operations-agent/cloud_smoke.py` (exists) | F2 or larger (or P1 or larger) paid Fabric capacity. Operations agents are not available on trial capacity. | Contributor on a scratch workspace; Read on only the source items an agent should see. Use a second, lower-privileged test user to check permission ... | Local simulation costs nothing. |
| [`intelligence/iq-ontology-graph-plan-twin`](../tutorials/capability-refresh/intelligence/06-iq-ontology-graph-plan-twin/README.md) | `scripts/demos/fabric-capability-refresh/intelligence/iq-ontology-graph-plan-twin/cloud_smoke.py` (exists) | Paid Fabric capacity (F2 or larger for the walkthrough). Digital twin builder is incompatible with Autoscale Billing for Spark, so use a ... | Contributor on a scratch workspace; Read on the source lakehouse tables the ontology binds to. | Local simulation costs nothing. |
| [`intelligence/data-science-ai-functions`](../tutorials/capability-refresh/intelligence/07-data-science-ai-functions/README.md) | `scripts/demos/fabric-capability-refresh/intelligence/data-science-ai-functions/cloud_smoke.py` (exists) | F2 or larger (or P1 or larger) paid Fabric capacity. ML model endpoints bill 5 CU-seconds per node per second while active and sleep automatically ... | Contributor on a scratch workspace; Read on the semantic model used by semantic link. | Local simulation costs nothing and makes no model call. |
| [`intelligence/copilot-mcp-industry`](../tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/README.md) | `scripts/demos/fabric-capability-refresh/intelligence/copilot-mcp-industry/cloud_smoke.py` (exists) | Paid Fabric capacity (F2 or larger, or P1 or larger). Copilot in Fabric also works with a Fabric Copilot capacity. Trial capacity does not cover ... | Item.Read.All and Item.Execute.All delegated for the Fabric IQ MCP server; MCP servers act with the caller's own Fabric permissions (Entra sign-in ... | Local simulation costs nothing and uses a synthetic usage list with a made-up rate for illustration only; read the real Copilot capacity ... |
| [`operations/capacity-surge-cost`](../tutorials/capability-refresh/operations/01-capacity-surge-cost/README.md) | `scripts/demos/fabric-capability-refresh/operations/capacity-surge-cost/cloud_smoke.py` (exists) | A paid Fabric F SKU (F2 or larger) in a sandbox you own for surge protection; F0 only for the on-demand billing preview row. Trial capacities cannot ... | Exact minimal roles are listed in the next table; grant nothing during this demo. Sign in with the lowest role that can perform each step. | Surge and Metrics rows cost nothing extra. |
| [`operations/governance-catalog-policies`](../tutorials/capability-refresh/operations/02-governance-catalog-policies/README.md) | `scripts/demos/fabric-capability-refresh/operations/governance-catalog-policies/cloud_smoke.py` (exists) | A Fabric capacity (F2 or larger or trial) in a sandbox. Fabric policies are not supported in capacity regions West Europe, North Europe and West US. | Exact minimal roles are listed in the next table; grant nothing during this demo. Sign in with the lowest role that can perform each step. | Governance rows consume no extra capacity. |
| [`operations/onelake-data-security`](../tutorials/capability-refresh/operations/03-onelake-data-security/README.md) | `scripts/demos/fabric-capability-refresh/operations/onelake-data-security/cloud_smoke.py` (exists) | A Fabric capacity (F2 or larger or trial) hosting a lakehouse you own. | Exact minimal roles are listed in the next table; grant nothing during this demo. Sign in with the lowest role that can perform each step. | OneLake security rows consume negligible capacity (a few small queries). |
| [`operations/network-isolation-and-keys`](../tutorials/capability-refresh/operations/04-network-isolation-and-keys/README.md) | `scripts/demos/fabric-capability-refresh/operations/network-isolation-and-keys/cloud_smoke.py` (exists) | A paid Fabric F SKU (F2 or larger) in a sandbox. Workspace private links, trusted workspace access and CMK do not work on trial capacities. | Exact minimal roles are listed in the next table; grant nothing during this demo. Sign in with the lowest role that can perform each step. | Network policy rows cost no capacity. |
| [`operations/monitoring-and-audit`](../tutorials/capability-refresh/operations/05-monitoring-and-audit/README.md) | `scripts/demos/fabric-capability-refresh/operations/monitoring-and-audit/cloud_smoke.py` (exists) | A Fabric capacity (F2 or larger, or a trial) in a sandbox workspace you own. Workspace monitoring, OneLake diagnostics and auditing consume capacity ... | Workspace **Admin** on the sandbox workspace for anything that turns a log on; Contributor to query the monitoring database; Fabric administrator ... | Keep the window short: enable each log, run a few small jobs, read the output, then disable it. |
| [`operations/devops-lifecycle`](../tutorials/capability-refresh/operations/06-devops-lifecycle/README.md) | `scripts/demos/fabric-capability-refresh/operations/devops-lifecycle/cloud_smoke.py` (exists) | A Fabric capacity (F2 or larger, or a trial) hosting three throw-away stage workspaces, plus a throw-away private repository in Azure DevOps or ... | Workspace **Contributor** or higher on the sandbox workspaces for Git, branching and deployment; Admin on a workspace to connect Git; access to the ... | Three small workspaces and a handful of items. |
| [`operations/extensibility-and-udf`](../tutorials/capability-refresh/operations/07-extensibility-and-udf/README.md) | `scripts/demos/fabric-capability-refresh/operations/extensibility-and-udf/cloud_smoke.py` (exists) | A Fabric capacity (F2 or larger, or a trial) in a region where user data functions are offered. They are not available in GCC High. | Workspace Contributor or higher to create the function (the creator is its owner and the only editor); workspace **Admin** to add a workload to a ... | A handful of function calls and one workload; costs are negligible but nonzero. |
| [`operations/resilience-and-government-clouds`](../tutorials/capability-refresh/operations/08-resilience-and-government-clouds/README.md) | `scripts/demos/fabric-capability-refresh/operations/resilience-and-government-clouds/cloud_smoke.py` (exists) | A Fabric capacity in a commercial cloud region for the observation steps. A GCC High tenant is needed only for the optional GCC High comparison. | Capacity administrator for the Disaster recovery capacity setting (a separate written approval; this walkthrough reads the setting by default); any ... | Observation and local arithmetic cost nothing extra. |

---

## 7. Publication status and drift

**Status:** not pushed, no pull request, not deployed. Per operator decision (2026-12-05) publication is decided at PRP close, separately from this report. No page here claims the site was updated.

**Deploy-ready artifact:** the local `site/` directory produced by `uv run mkdocs build`. `site/` is ignored by Git (`.gitignore:236: site/`) and must not be committed. The CI Pages workflow builds its own copy from the committed `docs/` tree on publication.

### Live-site comparison

Fetched 2026-12-05 with `curl` (25 s timeout, 2 s pause between requests) from `https://fgarofalo56.github.io/Supercharge_Microsoft_Fabric/`. Live values are what the deployed site currently serves; local values are this branch.

| Page | Live HTTP | Live label (as served) | Local label | Reading |
|------|-----------|------------------------|-------------|---------|
| `features/whats-new/` | 200 | Last Updated `2026-12-02`, Version 1.1.0 | Last Updated `2026-12-05`, cutoff `2026-12-05`, Version 1.2.0 | Live is older (historical content); local advances the snapshot |
| `features/` (index) | 200 | no capability-refresh links | links to the capability-refresh pages | Local change not yet live |
| `features/database-hub/` | 200 | Last Updated `2026-04-22`, Version 1.0.0, still shows "Early Access Status" | Last Updated `2026-12-04`, Version 2.0.0, `Availability-GA_(some_features_Preview)` | Live Early Access claim is the stale content this refresh corrects |
| `features/copy-job-cdc/` | 200 | Last Updated `2026-04-13`, Version 1.0.0, "Current Limitations (Preview)" | Last Updated `2026-12-04`, Version 2.0.0, per-source stage rows | Local correction not yet live |
| `features/real-time-intelligence/` | 200 | Last Updated `2026-04-13`, Version 2.0.0 | Last Updated `2026-04-13` (badge April 2026), Version 2.0.0 | Header date unchanged locally; body edits do not move the badge, so a header comparison cannot show drift here |
| `features/fabric-iq/` | 200 | Last Updated `2026-12-02`, badge April 2026 | Last Updated `2026-12-02`, badge April 2026 | Header labels equal; body drift not measured |
| `tutorials/capability-refresh/data-movement/` | 404 | n/a | new section index | Expected: page does not exist live yet |
| `tutorials/capability-refresh/data-movement/01-copy-job-incremental-cdc/` | 404 | n/a | new walkthrough | Expected |
| `tutorials/capability-refresh/intelligence/02-business-events/` | 404 | n/a | new walkthrough | Expected |
| `tutorials/capability-refresh/operations/01-capacity-surge-cost/` | 404 | n/a | new walkthrough | Expected |
| `tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/` | 404 | n/a | new walkthrough | Expected |
| `validation/fabric-capability-refresh-results/` (this page) | 404 | n/a | this page | Expected |

The 404s on the new pages are expected drift, not errors. The live site already carries a 2026-12-02 snapshot of `whats-new`, so a deployment happened after the 2026-09-15 snapshot noted at planning time; this branch has not been deployed on top of it. Only HTTP status and header labels were compared, not full page bodies. A full source-versus-site content comparison is deferred to the publication step. The pre-existing methodology is in the [audit's "Source versus site drift" section](fabric-capability-audit.md#source-versus-site-drift).

---

## 8. Known gaps and not re-verified

- **Blocked official conflicts (10 rows):** Terraform provider, Extensibility Toolkit, scalar UDFs and external data sharing are among the ten listed in [section 2](#blocked-and-unconfirmed-rows). Each needs Microsoft to correct one of two conflicting articles, or a dated GA entry, before any GA claim or demo.
- **Eventhouse customer-managed keys:** the BYOK half of the row was not re-verified.
- **Snowflake mirroring:** the 1,000-table cap was not re-verified.
- **Published Pages URLs:** the 96 URLs in the matrix were HTTP-status checked only during Item 1; their page content was not compared.
- **Dated snapshot left as history:** `docs/microsoft-fabric-features-april-2026.md` is an April 2026 snapshot kept as history; it still says IP firewall is GA, which the matrix now records as unconfirmed.
- **Local gate configuration is not in a clean clone:** `.claude/hooks/config.ps1` is gitignored, so its Python 3.11 typecheck and extended test wiring exist only on the authoring machine. CI carries the equivalent steps in `.github/workflows/run-tests.yml`, which have not yet run.
- **Matrix metadata drift:** `metadata.counts` says `ga: 247`, `public-preview: 192`; the rows count 248 and 191. Item 10A owns the matrix; reconcile at the next recheck.
- **Pre-existing test collection quirk:** `tests/test_maintenance_contract.py` needs `PYTHONPATH=.` to collect. Not caused by this PRP.
- **Pre-existing nondeterminism:** the NOAA weather and storm generators are nondeterministic on the base commit as well; the Item 9 byte-identical check excluded them.
- **Stale local `main` ref:** local `main` (`25b3c1c`) predates the `docs/use-case-depth` merge; use `79a8767` as the PRP baseline.
- **Snyk:** not run on every lane (the MCP was unauthenticated for Items 3-5); Item 6 and Item 9 rescans reported zero issues in new or changed files.
- **Not exhaustive:** the source universe lists 15 sections enumerated, 20 partial and roadmap not enumerated (Item 1). Partial sections name what was not walked in the audit page.
- **Not checked:** GCC, GCC High and FedRAMP availability of any capability; commercial documentation does not establish it.

---

## 9. Monthly recheck procedure

The procedure (sources to read, how to edit the matrix, the URL check, the contract tests and what to record) lives in one place: [Monthly recheck procedure](fabric-capability-audit.md#monthly-recheck-procedure) on the capability audit page. It is not duplicated here, so it cannot drift from the audit page. The update and test commands it names are the two contract suites in section 4 plus a bounded HTTP check of every `official_url`.

---

## Related

- [Capability coverage matrix](fabric-capability-coverage.yaml) and [audit](fabric-capability-audit.md), [ownership map](fabric-capability-ownership.md)
- [What's New in Microsoft Fabric](../features/whats-new.md)
- [Phase 14 regression report](phase14_regression_report.md) (style reference, historical)
