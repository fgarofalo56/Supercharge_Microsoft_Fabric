---
hero: assets/heroes/best-practices.svg
hero_alt: "Best practice — CI/CD for Microsoft Fabric with `fabric-cicd`"
type: deep-dive
---
# CI/CD for Microsoft Fabric with `fabric-cicd`

![Version](https://img.shields.io/badge/Version-1.0.0-blue)
![Updated](https://img.shields.io/badge/Updated-April_2026-green)
![Status](https://img.shields.io/badge/Status-GA-brightgreen)
![Library](https://img.shields.io/badge/fabric--cicd-GA_Feb_2026-purple)

---

## Overview

Microsoft Fabric's **`fabric-cicd`** Python library is the code-first option that [Manage deployments in Fabric](https://learn.microsoft.com/fabric/cicd/manage-deployment) describes for deploying Fabric items (notebooks, lakehouses, semantic models, pipelines, warehouses) across environments from source control. The capability matrix records it as GA; this page no longer states a GA date because none could be verified (PyPI shows the first release in January 2025 and version 1.5.0 on 2026-12-02, and the library's own site says it deploys the full repository every time and only supports items that have source control plus public create/update APIs). It **complements** rather than replaces Git integration and deployment pipelines, which remain separate supported options (see [Choosing a Fabric promotion mechanism](#choosing-a-fabric-promotion-mechanism-verified-2026-12-04)).

> **Why fabric-cicd over Deployment Pipelines?**
> - Source-controlled item definitions (Git as source of truth)
> - Standard CI/CD patterns (GitHub Actions, Azure DevOps)
> - Programmatic control over item scoping and ordering
> - Works with any Git provider (not just Fabric Git integration)

---

## What is fabric-cicd?

`fabric-cicd` is a Python package published on [PyPI](https://pypi.org/project/fabric-cicd/) that:

1. **Reads** Fabric item definitions from a local repository directory
2. **Authenticates** to the Fabric REST API using Azure Identity
3. **Publishes** items to a target Fabric workspace, handling dependencies and ordering automatically

```mermaid
flowchart LR
    A[Git Repository] -->|fabric-cicd| B[Dev Workspace]
    B -->|Promote| C[Staging Workspace]
    C -->|Approve + Deploy| D[Production Workspace]

    style A fill:#f9f,stroke:#333
    style D fill:#9f9,stroke:#333
```

---

## Prerequisites

| Requirement | Details |
|---|---|
| **Python** | 3.9 to 3.14 (library site, 2026-12-04); `FabricWorkspace` arguments are keyword-only and the credential argument is `token_credential` |
| **Packages** | `fabric-cicd`, `azure-identity` |
| **Microsoft Entra ID App** | App Registration with Fabric API permissions |
| **OIDC** | Federated identity for GitHub Actions (recommended) |
| **Workspace** | One Fabric workspace per environment (dev, staging, prod) |
| **Permissions** | Contributor or Admin on target workspaces |

---

## Installation

```bash
# Install the library
pip install fabric-cicd azure-identity

# Verify installation
python -c "from fabric_cicd import FabricWorkspace, publish_all_items; print('OK')"
```

---

## Authentication

### Local Development (Interactive)

```python
from azure.identity import InteractiveBrowserCredential

credential = InteractiveBrowserCredential()
```

### CI/CD Pipeline (OIDC - Recommended)

```yaml
# GitHub Actions - OIDC federated identity
- name: Azure Login (OIDC)
  uses: azure/login@v2
  with:
    client-id: ${{ secrets.AZURE_CLIENT_ID }}
    tenant-id: ${{ secrets.AZURE_TENANT_ID }}
    subscription-id: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
```

```python
from azure.identity import DefaultAzureCredential

# Picks up OIDC token from azure/login step
credential = DefaultAzureCredential()
```

### Service Principal (Non-OIDC)

```python
from azure.identity import ClientSecretCredential

credential = ClientSecretCredential(
    tenant_id="<tenant-id>",
    client_id="<client-id>",
    client_secret="<client-secret>"
)
```

> **Security:** Prefer OIDC federated identity over client secrets. No secrets to rotate, no credential leakage risk.

---

## Project Structure

Organize your repository so `fabric-cicd` can discover item definitions:

```
repo-root/
+-- notebooks/
|   +-- bronze/
|   |   +-- 01_bronze_slot_telemetry.py
|   +-- silver/
|   +-- gold/
+-- semantic-models/
|   +-- casino-analytics/
|   |   +-- model.bim
+-- pipelines/
|   +-- daily-ingestion/
|   |   +-- pipeline-content.json
+-- lakehouses/
|   +-- lh_bronze/
|   +-- lh_silver/
|   +-- lh_gold/
+-- scripts/
|   +-- fabric-cicd-deploy.py
+-- .github/
    +-- workflows/
        +-- deploy-fabric.yml
```

The `FabricWorkspace` client scans the `repository_directory` for item definitions matching `item_type_in_scope`.

---

## Deployment Script

Our POC uses `scripts/fabric-cicd-deploy.py`:

```python
from fabric_cicd import FabricWorkspace, publish_all_items
from azure.identity import DefaultAzureCredential

credential = DefaultAzureCredential()
repo_root = Path(__file__).parent.parent

workspace = FabricWorkspace(
    workspace_id="<workspace-guid>",
    repository_directory=str(repo_root),
    item_type_in_scope=["Notebook", "Lakehouse", "SemanticModel"],
    token_credential=credential,
)

publish_all_items(workspace)
```

### CLI Usage

```bash
# Deploy to dev (dry run)
python scripts/fabric-cicd-deploy.py \
    --workspace-id "abc123-..." \
    --environment dev \
    --item-type-in-scope Notebook Lakehouse SemanticModel \
    --dry-run

# Deploy to production
python scripts/fabric-cicd-deploy.py \
    --workspace-id "xyz789-..." \
    --environment prod \
    --item-type-in-scope Notebook Lakehouse SemanticModel
```

---

## GitHub Actions Workflow

Our POC uses `.github/workflows/deploy-fabric.yml` with a 4-stage pipeline:

```
Validate --> Deploy Dev --> Deploy Staging --> Deploy Production
                                                  (requires approval)
```

### Key Features

| Feature | Implementation |
|---|---|
| **Trigger** | Push to `main` on notebook/model/pipeline changes |
| **Manual Deploy** | `workflow_dispatch` with environment and dry-run inputs |
| **Authentication** | OIDC federated identity (no secrets) |
| **Validation** | Notebook format lint, fabric-cicd install check |
| **Environments** | GitHub Environments with protection rules |
| **Approval Gate** | Production requires manual approval |

### Secrets Configuration

| Secret | Description |
|---|---|
| `AZURE_CLIENT_ID` | App Registration client ID |
| `AZURE_TENANT_ID` | Microsoft Entra ID tenant ID |
| `AZURE_SUBSCRIPTION_ID` | Azure subscription ID |
| `FABRIC_DEV_WORKSPACE_ID` | Dev workspace GUID |
| `FABRIC_STAGING_WORKSPACE_ID` | Staging workspace GUID |
| `FABRIC_PROD_WORKSPACE_ID` | Production workspace GUID |

---

## Environment Promotion

```mermaid
flowchart TD
    A[Developer pushes to main] --> B{Validate}
    B -->|Pass| C[Deploy to Dev]
    C -->|Auto| D[Deploy to Staging]
    D -->|Manual Approval| E[Deploy to Production]
    B -->|Fail| F[Fix and retry]

    style E fill:#9f9,stroke:#333
    style F fill:#f99,stroke:#333
```

### Environment-Specific Parameters

```python
ENVIRONMENT_PARAMS = {
    "dev": {
        "lakehouse_name_suffix": "_dev",
        "connection_overrides": {},
    },
    "staging": {
        "lakehouse_name_suffix": "_staging",
        "connection_overrides": {},
    },
    "prod": {
        "lakehouse_name_suffix": "",
        "connection_overrides": {},
    },
}
```

Suffix conventions ensure each environment has isolated Lakehouses (e.g., `lh_bronze_dev`, `lh_bronze_staging`, `lh_bronze`).

---

## Item Types

`fabric-cicd` supports the following Fabric item types:

| Item Type | Directory | Notes |
|---|---|---|
| `Notebook` | `notebooks/` | .py (Databricks format) or .ipynb |
| `Lakehouse` | `lakehouses/` | Metadata definitions |
| `SemanticModel` | `semantic-models/` | Power BI dataset definitions (.bim) |
| `DataPipeline` | `pipelines/` | Data Factory pipeline JSON (the library type name is `DataPipeline`; the repo script's `Pipeline` key is a local alias to check) |
| `Warehouse` | `warehouses/` | SQL Warehouse definitions |
| `Report` | `reports/` | Power BI report definitions |
| `Environment` | `environments/` | Spark environment configs |

Specify which types to deploy with `item_type_in_scope`:

```python
workspace = FabricWorkspace(
    workspace_id="...",
    repository_directory=".",
    item_type_in_scope=["Notebook", "Lakehouse", "SemanticModel"],
    token_credential=credential,
)
```

---

## Parameter Overrides

For environment-specific configurations, use parameter files or environment variables:

```python
# Example: Override lakehouse connections per environment
import os

env = os.getenv("DEPLOY_ENVIRONMENT", "dev")

# Swap connection strings in notebook parameters
if env == "prod":
    os.environ["LAKEHOUSE_NAME"] = "lh_bronze"
else:
    os.environ["LAKEHOUSE_NAME"] = f"lh_bronze_{env}"
```

---

## Dependency Management

`fabric-cicd` handles item dependencies automatically:
- Lakehouses are deployed before Notebooks that reference them
- Semantic Models are deployed after their source Lakehouses
- Pipelines are deployed after their referenced activities

If you need explicit ordering, deploy item types in separate `publish_all_items` calls:

```python
# Deploy Lakehouses first
workspace_lh = FabricWorkspace(
    workspace_id=ws_id,
    repository_directory=repo_root,
    item_type_in_scope=["Lakehouse"],
    token_credential=credential,
)
publish_all_items(workspace_lh)

# Then deploy Notebooks
workspace_nb = FabricWorkspace(
    workspace_id=ws_id,
    repository_directory=repo_root,
    item_type_in_scope=["Notebook"],
    token_credential=credential,
)
publish_all_items(workspace_nb)
```

---

## Dry Run Mode

Always preview changes before deploying to production:

```bash
python scripts/fabric-cicd-deploy.py \
    --workspace-id "..." \
    --environment prod \
    --dry-run
```

Dry run mode:
- Lists all items that would be deployed
- Shows file counts per item type
- Does NOT authenticate or modify the workspace

---

## Troubleshooting

| Issue | Solution |
|---|---|
| `ImportError: fabric_cicd` | Run `pip install fabric-cicd` |
| Authentication failure | Check OIDC config, verify app permissions |
| Item not found | Verify directory structure matches item type conventions |
| Permission denied | Ensure service principal has Contributor on workspace |
| Stale items | `publish_all_items` only adds/updates. To remove items in scope that are not in the repository, call `unpublish_all_orphan_items(workspace)` (review with a dry run first; it only considers `item_type_in_scope`) |
| Item type name rejected | Use the library's type names (for example `DataPipeline`, not `Pipeline`); the full list is on the [library site](https://microsoft.github.io/fabric-cicd/latest/) |
| Deployment plan needed | `fabric-cicd` does not support deployment plans; use Fabric deployment plans or call the plan from your own orchestration |

---

## Casino Implementation

For the Casino/Gaming POC:

```bash
# Deploy casino notebooks and models
python scripts/fabric-cicd-deploy.py \
    --workspace-id "$CASINO_WORKSPACE_ID" \
    --environment prod \
    --item-type-in-scope Notebook Lakehouse SemanticModel
```

**Deployed items:**
- 50+ medallion notebooks (bronze/silver/gold)
- 3 Lakehouses (lh_bronze, lh_silver, lh_gold)
- Casino analytics semantic model
- Real-time intelligence pipelines

---

## Federal Agency Implementation

For federal deployments, use separate workspaces per agency with fabric-cicd:

```bash
# Deploy USDA workspace
python scripts/fabric-cicd-deploy.py \
    --workspace-id "$USDA_WORKSPACE_ID" \
    --environment prod \
    --item-type-in-scope Notebook Lakehouse

# Deploy SBA workspace
python scripts/fabric-cicd-deploy.py \
    --workspace-id "$SBA_WORKSPACE_ID" \
    --environment prod \
    --item-type-in-scope Notebook Lakehouse
```

> **Compliance:** Each agency workspace operates in isolation with separate authentication credentials, ensuring FedRAMP and FISMA compliance boundaries.

---

## Choosing a Fabric promotion mechanism (verified 2026-12-04)

Not executed in Fabric. Statuses follow the capability matrix, which cites the article named in each row. Walkthrough: [DevOps lifecycle](../tutorials/capability-refresh/operations/06-devops-lifecycle/README.md); related pages: [Git integration](../features/git-integration.md), [Deployment pipelines](../features/deployment-pipelines.md).

| Mechanism | Status | Use it for | Limits that change the design |
|---|---|---|---|
| Git integration (Azure DevOps, GitHub, GitHub Enterprise) | GA | Workspace-level source control and branch-per-developer work | Cloud-only providers; unsupported items are ignored; needs the Git admin tenant setting; with outbound access protection on, Git is blocked unless **Allow Git integration** is set |
| Git/deployment support for preview item types (ML experiment/model, paginated report, plan, Airflow, mirrored Snowflake, operations agent, digital twin builder, anomaly detection, deployment plan, fabric policies, workspace monitoring, ontology and others) | Public preview | Only where the supported-items list marks the type | Check the list per item type before putting it in a release |
| Deployment pipelines (stages, rules, compare, API) | GA | UI-driven promotion with deployment rules | Fabric capacity; max 300 items per deployment; semantic models need enhanced metadata; PBIR reports unsupported |
| Pre-/post-deployment scripts for Fabric Data Warehouse | Public preview | Schema steps around a pipeline deployment | Git needs the latest source-control experience |
| Deployment plans (ordered groups, pre/post-deploy actions) | Public preview | Ordered multi-item releases with notebook, pipeline, Dataflow Gen2, copy job or UDF actions | Needs the tenant setting **Users can create deployment plan (preview) items**; Contributor or above; no rollback; one plan per operation; not supported by `fabric-cicd` |
| Variable libraries (variables, value sets, active set per workspace) | GA | Per-stage configuration (connection names, lakehouse names, thresholds) kept out of item code | 1,000 variables or value sets per library; the active value set is not stored in Git, so set it per workspace after deployment; `notebookutils` access is read-only, same workspace, no service principal |
| `fabric-cicd` | GA per matrix | Code-first, parameterised full-repository publish from any CI system | Full deployment every time; no deployment-plan support; bulk publish needs the experimental feature flags |

**Recommendation.** Keep one source of truth in Git. Use variable libraries for stage configuration and `parameter.yml` for what must be substituted in item definitions, then pick **one** promotion mechanism per environment pair rather than mixing them on the same items. Prefer deployment pipelines when the audience is workspace admins in the UI, `fabric-cicd` when promotion must run from a pipeline of record, and treat deployment plans and warehouse scripts as previews with a manual fallback. **Verify** each promotion with a compare or dry run and a role-negative check that the deployer identity has only Contributor on the target workspace. **Roll back** by redeploying the previous tagged commit, because deployment plans have no rollback and `fabric-cicd` deploys what is in the repository.

Coverage rows: `ops-fabric-cicd`, `ops-git-integration-core`, `ops-git-supported-items-preview`, `ops-deployment-pipelines`, `ops-deployment-plans`, `ops-deployment-pipelines-warehouse-scripts`, `ops-variable-libraries`.

---

## References

- [fabric-cicd on PyPI](https://pypi.org/project/fabric-cicd/)
- [Microsoft Learn: Manage Fabric Deployments](https://learn.microsoft.com/fabric/cicd/manage-deployment)
- [GitHub Actions OIDC with Azure](https://learn.microsoft.com/azure/developer/github/connect-from-azure)
- [Fabric REST API](https://learn.microsoft.com/rest/api/fabric/)
- [Fabric Git Integration](https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration)

---

> **Next Steps:**
> - [Data Governance Deep Dive](data-governance-deep-dive.md) - Sensitivity labels and compliance
> - [Outbound Access Protection](outbound-access-protection.md) - Data exfiltration prevention
> - [Customer-Managed Keys](customer-managed-keys.md) - Encryption key management
