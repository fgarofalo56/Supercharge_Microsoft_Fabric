---
hero: assets/heroes/getting-started.svg
hero_alt: Demo Hub - push-button deployment of the demo workspaces and a hub app
type: quick-start
---
# 🚀 Demo Hub (push-button)

> One command (or one GitHub Actions run) deploys a set of Fabric demo workspaces, builds a catalog of what was deployed, and publishes a Fabric App that links to all of it.

!!! info "Source of truth"
    The CLI flags on these pages match `python -m scripts.demo_deploy hub up --help`. For the GitHub Actions inputs, the workflow file `.github/workflows/deploy-demo-hub.yml` is the source of truth.

## 🎁 What you get

- Workspaces named with your prefix (for example `Demo - UC - Agricultural Analytics`), each with its lakehouse, notebooks, semantic model and reports.
- A CMS Medicare Part D demo workspace. openFDA is opt-in only (see [Cost and teardown](cost-and-teardown.md)).
- English Jumpstart workspaces.
- A hub workspace (default name `<prefix>Hub`) containing the **Demo Hub** Fabric App: a catalog of the deployed demos with deep links.
- A local state file recording every workspace created, so teardown only touches what the deploy made.

| Profile | Use cases | Extras | Jumpstarts |
|---|---|---|---|
| `smoke` | 4 (lending, agricultural, antitrust, VA claims backlog) | CMS | 1 (Data Agents) |
| `default` | all | CMS | all |

Profiles live in `scripts/demo_deploy/hub_profiles.yaml`.

## 🏗️ Architecture

```mermaid
flowchart LR
    A[hub up<br/>CLI or workflow] --> B[Fabric REST API]
    B --> C[Demo workspaces<br/>use cases, CMS, Jumpstarts]
    C --> D[State file<br/>temp/demo_deploy/state]
    D --> E[Catalog JSON<br/>demo-hub/src/data/demo-catalog.json]
    E --> F[npm run build:fabric]
    F --> G[Rayfin up<br/>Demo Hub app in hub workspace]
```

## ⏭️ What is skipped or optional

!!! warning "Not everything deploys under a service principal"
    Item types that need a user identity are skipped when the deploy runs as a service principal (for example from GitHub Actions): MirroredDatabase, MirroredAzureDatabricksCatalog, Reflex/Activator, MLModel, MLExperiment, Digital Twin Builder, Dashboard and Datamart. Run `hub up` locally as a user to get them.

- **Azure-dependent cards** (Foundry agent, Azure AI Search, Document Intelligence, Azure Databricks) render as "Optional - needs Azure resources". They are never provisioned by `hub up`.
- **openFDA** needs `--with openfda`; it is multi-hour and roughly 400 GB.
- `hub up` **never scales or pauses** the capacity.

## 🗺️ Where next

1. [Prerequisites](prerequisites.md)
2. [Deploy locally](deploy-local.md) or [deploy with GitHub Actions](deploy-github-actions.md)
3. [Verify](verify.md)
4. [Cost and teardown](cost-and-teardown.md)
5. [Governance](governance.md): tags, descriptions, OneLake security roles and labels, plan-only by default
