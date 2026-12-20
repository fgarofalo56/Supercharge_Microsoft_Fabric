# 🧳 Analytics 03: Notebook portability, auto-binding and AI-assisted authoring

> **Last Updated**: 2026-12-04 | **Status**: Authoring-phase demo | **Maintainer**: Documentation Team

> **🏠 [Home](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/README.md)** > **📖 [Tutorials](../../../index.md)** > **[Capability Refresh: Analytics](../index.md)** > **🧳 03**

<div align="center" markdown>

![Status](https://img.shields.io/badge/Fabric_execution-Not_executed_as_of_2026--12--04-red?style=for-the-badge)
![Rows](https://img.shields.io/badge/Capabilities-8_(5_preview)-blue?style=for-the-badge)
![Local](https://img.shields.io/badge/Local_simulation-pandas_only-lightgrey?style=for-the-badge)

</div>

!!! warning "Not executed in Fabric (as of 2026-12-04)"
    Every Fabric step in this walkthrough was written from official documentation and has **not** been run in a Fabric tenant. The scripts marked *local simulation* use pandas to model documented rules; they are **not** Fabric execution and prove nothing about the service. Preview capabilities are labelled and are not presented as production-ready. See [TEST_PLAN.md](TEST_PLAN.md) for the evidence plan.

---

## 🎯 Business use case

A synthetic federal grants team keeps notebooks in Git and promotes them Dev to Test to Prod through deployment pipelines. A notebook bound to the wrong lakehouse after deployment is a recurring incident. This demo shows how default-lakehouse auto-binding, deployment rules, the Resources folder limit and lakehouse Git definitions behave, and gates the preview agent features behind an approved scope. Names are synthetic (`lh_bronze`, `lh_gold`).

Use-case pages for the capabilities in this group:

- [`docs/use-cases/media-audience-analytics.md`](../../../../use-cases/media-audience-analytics.md)
- [`docs/use-cases/retail-demand-forecasting.md`](../../../../use-cases/retail-demand-forecasting.md)

Feature pages:

- [`docs/features/git-integration.md`](../../../../features/git-integration.md)
- [`docs/features/notebook-resources-environments.md`](../../../../features/notebook-resources-environments.md)
- [`docs/features/notebook-agentic-tooling.md`](../../../../features/notebook-agentic-tooling.md)
- [`docs/features/semantic-model-views-and-descriptions.md`](../../../../features/semantic-model-views-and-descriptions.md)

## 📋 Prerequisites

| Item | Requirement |
|---|---|
| Region | Any Fabric region where the capability is offered; confirm per row in the linked official article. |
| License / SKU | Fabric F SKU (F2 or larger) or a trial capacity. No Power BI Pro license is needed for the Spark and lakehouse steps. |
| Tenant settings | Git integration enabled for the tenant and workspace; deployment pipelines available; Copilot and agent preview features are tenant-gated and some are not available in all regions. |
| Permissions | Workspace Admin or Member to connect Git and sync data access roles (DAR) metadata; the Git provider account needs write access to a throwaway repo; deployment pipeline Admin for promotion. |
| Capacity | F2 or larger, plus a second workspace as the Test stage. Agent preview features may consume capacity or AI quota; they run only with an approved scope. |
| Local tooling | Python 3.11.5 or later with `pandas` (project dependencies). `azure-identity` only for `cloud_smoke.py --execute`. |
| Secrets | None in this repo. Authentication uses your own Entra sign-in; never paste tokens or keys into files or chat. |

## 🧭 Ordered steps

Run every command from the repository root unless a step says otherwise. Replace each `<placeholder>`.

| # | Where | Step | Command / action (working directory) | Expected |
|---|---|---|---|---|
| 1 | Local | Generate inputs (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/generate_sample_inputs.py --out <out-dir>` | Prints `notebooks: 2, shortcuts: 3`. |
| 2 | Local | Run the local simulation (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/local_validation.py --inputs <out-dir>` | 13 `PASS` lines then `ALL LOCAL CHECKS PASSED`, exit 0. JSON shapes are illustrative, not the Fabric schema. |
| 3 | Local | Preflight (repo root; no network) | `python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/preflight.py --config <config.json>` | `preflight ok` or missing settings (exit 1). |
| 4 | Portal | Connect Git | `Dev workspace `<dev-workspace-name>` > Workspace settings > Git integration > `<throwaway-repo-url>`` | Notebook and lakehouse items appear as committed. |
| 5 | Portal | Import the probe notebook | `Import `scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/notebook_source.py` and attach lakehouse `<lakehouse-name>`` | Run all prints the bound lakehouse name. |
| 6 | Portal | Row sections below | `Follow each row's verification` | Observations as listed. |
| 7 | Cloud (optional) | Dry-run the smoke plan (repo root) | `python scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/cloud_smoke.py` | Prints the optional notebook run and the portal steps; creates nothing. |

## 🧪 Capabilities, availability and verification

Each section lists the availability label (as of 2026-12-04), the restrictions recorded in the coverage matrix, a local check (simulation) where one exists, a portal/Fabric verification, and the expected observation as numbers.

### `analytics-spark-notebook-lakehouse-auto-binding`

**Notebook Lakehouse auto-binding in Git and deployment pipelines**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/notebook-source-control-deployment>
- **Restrictions on record:** Off by default; enable per notebook (notebook-settings.json managed by Fabric); deployment rules override auto-binding; frozen-cell status not preserved on deploy; Environment Resources folder unsupported in deployment pipelines
- **Local simulation (not Fabric):** `auto-binding-by-name`, `deployment-rule-overrides`, `unbound-when-absent`
- **Fabric / portal verification:** PREVIEW. Enable auto-binding on the notebook, commit, deploy Dev to Test; add a deployment rule for `Bronze_Load` and redeploy.
- **Expected observation:** Without a rule the Test notebook binds to the lakehouse of the same name (`lh_gold`); with the rule `Bronze_Load` binds `lh_bronze_test`. Frozen-cell status is not preserved on deploy.

### `analytics-spark-notebook-resources-in-git`

**Notebook Resources folder in Git (50 MB commit limit, .gitignore)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/notebook-source-control-deployment>
- **Restrictions on record:** Optional, off by default; GA label not stated
- **Local simulation (not Fabric):** `resources-under-limit`, `resources-over-limit-detected`, `gitignore-patterns`
- **Fabric / portal verification:** Enable Resources in Git for the notebook; commit `lookup.csv`.
- **Expected observation:** File appears under the notebook's resources folder in the repo (**2 KB** in the sample); a set over 50 MB cannot be committed. GA label not stated in the article.

### `analytics-spark-lakehouse-git-deployment-pipelines`

**Lakehouse Git integration and deployment pipelines (metadata, shortcuts, object-type opt-in)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/lakehouse-git-deployment-pipelines>
- **Restrictions on record:** Core lakehouse metadata, shortcuts metadata (shortcuts.metadata.json), external and internal shortcut definitions are 'GA' in the article's Release status column; OneLake security data access role (DAR) metadata is 'Preview' (see analytics-spark-lakehouse-git-dar-tracking). Tables, Spark views and Files folders are never tracked or overwritten; shortcut transformation definitions are not tracked; deployment creates an empty same-name lakehouse when no mapping; tracking set in Lakehouse settings and stored in alm.settings.json
- **Local simulation (not Fabric):** `lakehouse-shortcut-definitions`
- **Fabric / portal verification:** Sync the lakehouse to Git; open `shortcuts.metadata.json`.
- **Expected observation:** File lists the **3** shortcuts created for the demo. Core lakehouse metadata and shortcut definitions are GA per the article.

### `analytics-spark-notebook-agentic-tooling`

**Notebook toolkit for agentic development; Copilot inline completion; vscode.dev debug**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/fundamentals/whats-new>
- **Restrictions on record:** All Preview; feature articles not retrieved
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** PREVIEW. Use the notebook toolkit, Copilot inline completion or vscode.dev debugging only in the approved scope.
- **Expected observation:** Feature present or absent is recorded. Nothing here is advertised as runnable; feature articles were not retrieved for this pass.

### `analytics-spark-data-engineering-agent`

**Fabric data engineering agent (Project Osmos)**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/data-engineering-agent-overview>
- **Restrictions on record:** Preview; runs against authorized lakehouse resources; cost and sandbox scope must be approved before any live run
- **Local simulation (not Fabric):** `agent-scope-complete`, `agent-scope-missing-detected`
- **Fabric / portal verification:** PREVIEW. Run the data engineering agent only after the scope file validates (workspace, approved lakehouses, budget, sandbox).
- **Expected observation:** Local gate returns 0 problems for the sample scope and 4 for an empty one. The agent acts on authorized lakehouse resources, so cost and sandbox scope must be approved first.

### `analytics-spark-lakehouse-git-dar-tracking`

**Lakehouse Git and deployment pipelines: OneLake security data access role (DAR) tracking and opt-in**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/fabric/data-engineering/lakehouse-git-deployment-pipelines>
- **Restrictions on record:** Preview per the article's Release status column; stored in data-access-roles.json; only workspace Admin/Member can sync DAR; LakehouseImportUserActionNeededForObjectOverwrite when the target has DAR enabled but not opted in; Entra member IDs not tracked (members kept only when role names match); preview object types are not selected by default
- **Local simulation (not Fabric):** `dar-definition`, `dar-sync-permissions`, `dar-opt-in-error`, `dar-sync-ok`
- **Fabric / portal verification:** PREVIEW. Opt the target in, edit a data access role, sync as Admin/Member.
- **Expected observation:** `data-access-roles.json` is tracked (**1** role in the sample). Contributors cannot sync DAR; an un-opted target returns `LakehouseImportUserActionNeededForObjectOverwrite`.

### `analytics-pbi-agentic-authoring-skills`

**Power BI agentic authoring: agentic experiences (GA), Skills for Fabric report skill and custom visuals (GA), AI-powered report authoring agent skills (Preview)**

- **Availability:** GA
- **Official:** <https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive>
- **Restrictions on record:** Report skill needs Skills for Fabric installed; the June agent-skills item was Preview and is superseded by the Sept/Oct GA rows
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** Install Skills for Fabric and use the report skill in Power BI Desktop per the release notes; agent-skills authoring started as preview.
- **Expected observation:** Skill is listed and can create a report page from a prompt. Install steps are not scripted (not verified); the row is GA for agentic experiences and custom visuals, preview for the earlier agent-skills item.

### `analytics-pbi-remote-authoring-mcp-m365-copilot`

**Remote Power BI Authoring MCP server (Preview) and Microsoft 365 Copilot in Power BI (Preview)**

- **Availability:** Public preview (preview: verify in a test workspace, do not present as production-ready)
- **Official:** <https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive>
- **Restrictions on record:** Preview. Dedup: intel lane owns Fabric IQ MCP (consumption/DAX) and Fabric IQ in M365 Copilot; this row is the authoring-side MCP and in-Power-BI M365 Copilot
- **Local simulation (not Fabric):** none (portal-only; no honest local model)
- **Fabric / portal verification:** PREVIEW. Connect an MCP-capable client to the remote Power BI authoring MCP server per the release notes.
- **Expected observation:** Only recorded as available or not. This is the authoring-side MCP; consumption and DAX MCP belongs to the Fabric IQ pages.

## 🛠️ Error recovery

| Symptom | Recovery |
|---|---|
| Notebook shows no default lakehouse after deployment | Auto-binding is off by default and a deployment rule overrides it; enable it on the notebook or add a rule. |
| `LakehouseImportUserActionNeededForObjectOverwrite` | The target has DAR enabled but is not opted in; opt the target in, then sync as Admin or Member. |
| Commit rejected for resources | Resources over 50 MB cannot be committed; reduce the folder or exclude files with `.gitignore`. |
| Preview agent feature missing | It is tenant- or region-gated; do not substitute another tool. Record that it was unavailable. |

## 💰 Cost bounds

Portal-heavy; compute use is a few minutes of starter pool. The agent features are preview and run only inside the approved scope (see `agent_scope.json` shape: workspace, approved lakehouses, budget, sandbox flag); cloud smoke cap 10 USD.

## 🧹 Cleanup

Disconnect Git from `<dev-workspace-name>`, delete the throwaway repo `<throwaway-repo-url>` and the Test workspace items you deployed (by recorded item ids). This group creates no resources through the smoke script, so its ledger stays empty.

## 🔗 Related

- [TEST_PLAN.md](TEST_PLAN.md) | [Bundle index](../index.md) | [`docs/features/git-integration.md`](../../../../features/git-integration.md), [`docs/features/notebook-resources-environments.md`](../../../../features/notebook-resources-environments.md)
- Scripts: `scripts/demos/fabric-capability-refresh/analytics/notebook-portability-authoring/` (preflight, generate_sample_inputs, local_validation, cloud_smoke, notebook_source)
- Matrix: [`docs/validation/fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
