---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Deployment Pipelines — Stage-Based Promotion in Fabric
type: feature
---
# 🚀 Deployment Pipelines — Stage-Based Promotion in Fabric

<div align="center" markdown>

**Built-In Dev/Test/Prod Lifecycle Management for Microsoft Fabric**

![Category](https://img.shields.io/badge/Category-Lifecycle_Management-green?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

## 🎯 Overview

Deployment Pipelines is Fabric's **native, built-in ALM (Application Lifecycle Management) tool** for promoting workspace items through development stages. It provides a visual comparison between Dev, Test, and Production workspaces, with one-click deployment, deployment rules for environment-specific configuration, and full deployment history.

Deployment Pipelines complement (but differ from) Git-based CI/CD with `fabric-cicd`. While Git integration manages source-controlled item definitions, Deployment Pipelines manage the runtime promotion of compiled/instantiated Fabric items between workspaces.

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Deployment pipelines (stages, rules, compare, API) | **GA** | [Introduction to deployment pipelines](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/intro-to-deployment-pipelines) | Items must be on a Fabric capacity; up to 300 items per deployment; semantic models need enhanced metadata (since Feb 12 2026); PBIR reports unsupported; GCC members need extra checks |
| Deployment pipelines new UI | **Public preview** | [Deploy content](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/deploy-content) (note) and [new UI](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/deployment-pipelines-new-ui) | Opt in per user |
| Deployment plans (ordered groups, pre/post-deploy actions) | **Public preview** | [What is a deployment plan (preview)?](https://learn.microsoft.com/fabric/cicd/deployment-plan/deployment-plan-overview) | Tenant setting *Users can create deployment plan (preview) items*; Contributor or higher; one plan per operation and one workspace per run; no rollback of completed work; actions limited to supported item and job types; `fabric-cicd` does not support plans |
| UDF as a deployment plan action | **Public preview** | [Deployment plan actions](https://learn.microsoft.com/fabric/cicd/deployment-plan/deployment-plan-actions) | Plans are preview; user data function return values over 512 KB are truncated (the action still succeeds) |
| Pre- and post-deployment scripts for Fabric Data Warehouse | **Public preview** | [Deployment scripts](https://learn.microsoft.com/fabric/data-warehouse/deployment-scripts) | Preview; Git needs the latest source-control experience |
| Warehouse source control and CI/CD (DacFx projects, SQL endpoint CI/CD) | **Public preview** | [Source control with Warehouse (preview)](https://learn.microsoft.com/fabric/data-warehouse/development-deployment) | All preview; DacFx; SQL Database Projects extension in VS Code; see [Git Integration](git-integration.md) |

**Verified 2026-12-04.** The deployment plan, new UI and API rows were verified against the fetched articles; the warehouse rows rely on the capability matrix. Commercial documentation does not establish GCC or FedRAMP availability.

**Hands-on walkthrough:** [DevOps lifecycle](../tutorials/capability-refresh/operations/06-devops-lifecycle/README.md) (created by a later lane of this refresh; the link resolves once that tutorial lands).

### Deployment plans (preview)

A deployment plan is a workspace item that adds explicit order and automated actions to a deployment. It has deployment groups (one item each) with up to 20 pre-deploy and 20 post-deploy actions per group. You attach it (optionally) when running a Git operation, a deployment pipeline deployment or a supported REST call; the attachment applies to that operation only. For each group Fabric runs pre-deploy actions, deploys the item, then runs post-deploy actions. Plans do not deploy workspace-level configuration (workspace identities, connections, gateway bindings, Spark settings), and **a failed deployment is not rolled back**: items already deployed stay in the target. **Rollback:** deploy the previous item versions (from Git or the earlier stage) or redeploy from the previous stage after fixing the cause.

Plan limits: plan size 1 MB, names 60 characters, 1,000 groups, 20 parameters per action. Only one Dataflow Gen2 item per action in a plan.

### Deployment Pipelines vs. fabric-cicd

| Aspect | Deployment Pipelines (Native) | fabric-cicd (Python CLI) |
|--------|------------------------------|--------------------------|
| **Interface** | Fabric portal (visual) | CLI / GitHub Actions |
| **Stages** | 2-10 named stages | Branch-based (any number) |
| **Configuration** | Deployment rules (portal) | `.fabric-cicd-config.yaml` |
| **Item Scope** | All Fabric items | Items with Git support |
| **Data Handling** | No data movement | No data movement |
| **Approval** | Manual promotion | PR-based review |
| **Automation** | REST API | Python SDK + CI/CD |
| **Best For** | Visual promotion workflows | DevOps-native teams |

### Key Capabilities

| Capability | Description |
|-----------|-------------|
| **Multi-Stage Pipelines** | 2 to 10 stages (commonly Dev → Test → Prod) |
| **Visual Comparison** | Side-by-side diff showing which items are new, modified, or unchanged |
| **Selective Deployment** | Deploy all items or pick specific items to promote |
| **Deployment Rules** | Per-stage parameter overrides (connections, datasets, Lakehouse bindings) |
| **Auto-Bind** | Automatically rebind semantic models and reports to stage-specific data sources |
| **Backwards Deployment** | Deploy from a later stage to an earlier one; only possible when the target stage is empty (no workspace assigned) |
| **Deployment History** | Full audit trail of who deployed what, when |
| **REST API** | Programmatic deployment via Fabric REST API |
| **Supported Items** | Notebooks, Lakehouses, Warehouses, Pipelines, Dataflows, Reports, Semantic Models, and more |

---

## 🏗️ Architecture

### Stage Architecture

```mermaid
flowchart LR
    subgraph DP["🚀 Deployment Pipeline"]
        DEV["🟢 Development<br/>casino-fabric-dev"]
        TEST["🟡 Test<br/>casino-fabric-test"]
        PROD["🔴 Production<br/>casino-fabric-prod"]
    end

    DEV -->|"Deploy ➡️"| TEST -->|"Deploy ➡️"| PROD
    PROD -->|"⬅️ Backward"| TEST -->|"⬅️ Backward"| DEV

    style DEV fill:#27AE60,stroke:#1E8449,color:#fff
    style TEST fill:#F39C12,stroke:#D68910,color:#fff
    style PROD fill:#E74C3C,stroke:#C0392B,color:#fff
```

### What Gets Deployed

Deployment Pipelines copy **item definitions** (metadata, configuration, queries, expressions) between workspaces. They do **not** copy data.

```mermaid
flowchart LR
    subgraph Dev["🟢 DEV Workspace"]
        direction TB
        D1["✅ Notebook code"]
        D2["✅ Pipeline JSON"]
        D3["✅ Semantic model"]
        D4["✅ Report layout"]
        D5["✅ Lakehouse schema"]
        D6["❌ Lakehouse DATA"]
        D7["❌ Warehouse DATA"]
    end
    subgraph Prod["🔴 PROD Workspace"]
        direction TB
        P1["✅ Notebook code"]
        P2["✅ Pipeline JSON"]
        P3["✅ Semantic model"]
        P4["✅ Report layout"]
        P5["✅ Lakehouse schema"]
        P6["❌ (not copied)"]
        P7["❌ (not copied)"]
    end
    Dev -->|"Deployment Pipeline<br/>copies item definitions only"| Prod
    style Dev fill:#E8F5E9,color:#000
    style Prod fill:#FFEBEE,color:#000
```

---

## ⚙️ Configuration

### Creating a Deployment Pipeline

1. Open the Fabric portal → **Workspaces** → **Deployment Pipelines** (in left nav)
2. Click **+ New Pipeline**
3. Name it (e.g., `casino-analytics-pipeline`)
4. Add stages (default: Development, Test, Production)
5. Assign a workspace to each stage

### Assigning Workspaces to Stages

| Stage | Workspace | Capacity | Purpose |
|-------|-----------|----------|---------|
| Development | `casino-fabric-dev` | F2 (shared) | Active development, experimentation |
| Test | `casino-fabric-test` | F4 (dedicated) | Integration testing, QA validation |
| Production | `casino-fabric-prod` | F64 (dedicated) | Live production workloads |

> ⚠️ **Important**: Each workspace can be assigned to only ONE deployment pipeline stage. A workspace cannot belong to multiple pipelines.

### Stage Permissions

| Role | View Pipeline | Deploy to Stage | Configure Rules |
|------|:------------:|:--------------:|:--------------:|
| **Pipeline Admin** | ✅ | ✅ All stages | ✅ |
| **Workspace Admin** | ✅ | ✅ Assigned stage only | ❌ |
| **Workspace Member** | ✅ | ❌ | ❌ |
| **Viewer** | ✅ | ❌ | ❌ |

---

## 🔄 Deployment Workflow

### Standard Promotion Flow

```mermaid
sequenceDiagram
    participant Dev as 🟢 Dev Workspace
    participant DP as 🚀 Pipeline
    participant Test as 🟡 Test Workspace
    participant Prod as 🔴 Prod Workspace

    Dev->>DP: Developer clicks "Deploy to next stage"
    DP->>DP: Compare items (new, modified, unchanged)
    DP->>Test: Copy item definitions
    DP->>DP: Apply deployment rules (rebind connections)
    Note over Test: QA validates functionality
    Test->>DP: QA clicks "Deploy to next stage"
    DP->>Prod: Copy item definitions
    DP->>DP: Apply production deployment rules
    Note over Prod: Production live
```

### Comparison View

Before deploying, the pipeline shows a comparison:

> **Comparison view:** Development → Test

| Item | Dev | Test | Status |
|---|---|---|---|
| 01_bronze_slot_telemetry | v3.2 | v3.1 | 🔄 Modified |
| 01_silver_slot_cleansed | v2.5 | v2.5 | ✅ Same |
| daily_revenue_report | v1.8 | — | 🆕 New |
| lh_bronze | exists | exists | ✅ Same |
| slot_analytics_model | v4.0 | v3.9 | 🔄 Modified |
| compliance_pipeline | v2.1 | v2.1 | ✅ Same |

*Available actions:* **Deploy selected** · **Deploy all** · **Cancel**

### Selective Deployment

You can deploy specific items instead of all changes:

1. In the comparison view, check/uncheck individual items
2. Click **Deploy selected**
3. Only checked items are promoted

This is useful when:
- Multiple features are in-flight in Dev but only one is ready for Test
- A hotfix needs to go to Prod without promoting unrelated changes

---

## 📐 Deployment Rules

Deployment rules configure stage-specific parameter overrides so items work correctly in each environment without manual reconfiguration.

### Rule Types

| Rule Type | Applies To | Example |
|-----------|-----------|---------|
| **Data Source** | Semantic models, Dataflows | Change SQL Server connection string |
| **Parameter** | Semantic models, Dataflows, Notebooks | Change `environment` param from "dev" to "prod" |
| **Lakehouse** | Notebooks, Pipelines | Rebind from `lh_bronze_dev` to `lh_bronze_prod` |
| **Warehouse** | Notebooks, Pipelines, Reports | Rebind from `wh_gold_dev` to `wh_gold_prod` |
| **Connection** | All items with connections | Swap connection to prod database |

### Configuring Rules

1. In the Deployment Pipeline, click **Deployment Rules** (⚙️) on the target stage
2. Select an item type (e.g., Semantic Model, Notebook)
3. Add a rule:
   - **Source**: the parameter/connection in the source stage
   - **Target**: the value to use in the destination stage

### Casino Example: Lakehouse Rebinding

```
Rule: Lakehouse rebind for Test stage
  Item: 01_bronze_slot_telemetry (Notebook)
  Parameter: default_lakehouse
    Dev:  lh_bronze (workspace: casino-fabric-dev)
    Test: lh_bronze (workspace: casino-fabric-test)
    Prod: lh_bronze (workspace: casino-fabric-prod)
```

### Casino Example: Connection String Override

```
Rule: SQL Server connection for Prod stage
  Item: slot_analytics_model (Semantic Model)
  Data Source Rule:
    Dev:  casino-sql-dev.database.windows.net
    Test: casino-sql-test.database.windows.net
    Prod: casino-sql-prod.database.windows.net
```

---

## 🎰 Casino Implementation

### Casino Deployment Pipeline Structure

```mermaid
flowchart TB
    subgraph Pipeline["🚀 casino-analytics-pipeline"]
        subgraph DEV["🟢 casino-fabric-dev"]
            D_NB["Notebooks (17)"]
            D_LH["Lakehouses (3)"]
            D_PL["Pipelines (4)"]
            D_DF["Dataflows (3)"]
            D_SM["Semantic Models (2)"]
            D_RP["Reports (5)"]
        end
        subgraph TEST["🟡 casino-fabric-test"]
            T_NB["Notebooks (17)"]
            T_LH["Lakehouses (3)"]
            T_PL["Pipelines (4)"]
            T_DF["Dataflows (3)"]
            T_SM["Semantic Models (2)"]
            T_RP["Reports (5)"]
        end
        subgraph PROD["🔴 casino-fabric-prod"]
            P_NB["Notebooks (17)"]
            P_LH["Lakehouses (3)"]
            P_PL["Pipelines (4)"]
            P_DF["Dataflows (3)"]
            P_SM["Semantic Models (2)"]
            P_RP["Reports (5)"]
        end
    end

    DEV -->|Deploy| TEST -->|Deploy| PROD

    style DEV fill:#D5F5E3,stroke:#27AE60
    style TEST fill:#FEF9E7,stroke:#F39C12
    style PROD fill:#FADBD8,stroke:#E74C3C
```

### Deployment Rules for Casino POC

| Item | Rule Type | Dev Value | Test Value | Prod Value |
|------|-----------|-----------|------------|------------|
| All Notebooks | Lakehouse | `lh_bronze` (dev ws) | `lh_bronze` (test ws) | `lh_bronze` (prod ws) |
| Semantic Model | Connection | `casino-sql-dev` | `casino-sql-test` | `casino-sql-prod` |
| Compliance Pipeline | Parameter `env` | `dev` | `test` | `prod` |
| Compliance Pipeline | Parameter `alert_email` | `dev@casino.com` | `qa@casino.com` | `compliance@casino.com` |

### Promotion Checklist

Before promoting from Test → Prod:

- [ ] All notebooks run successfully in Test workspace
- [ ] Data quality checks pass on Test Lakehouse data
- [ ] Compliance rules validated (CTR thresholds, SAR patterns)
- [ ] Reports render correctly with Test semantic model
- [ ] Pipeline schedules verified (no dev-only triggers active)
- [ ] Deployment rules configured for Prod stage
- [ ] Stakeholder approval obtained

---

## 🏛️ Federal Agency Implementation

### Multi-Agency Pipeline Strategy

For federal deployments, create separate deployment pipelines per agency to maintain independent promotion schedules:

| Pipeline | Stages | Owner | Promotion Cadence |
|----------|--------|-------|-------------------|
| `usda-analytics-pipeline` | Dev → Staging → Prod | USDA Data Team | Bi-weekly |
| `noaa-analytics-pipeline` | Dev → Staging → Prod | NOAA Data Team | Weekly (weather season) |
| `epa-analytics-pipeline` | Dev → Staging → Prod | EPA Data Team | Monthly |
| `doi-analytics-pipeline` | Dev → Staging → Prod | DOI Data Team | Bi-weekly |
| `sba-analytics-pipeline` | Dev → Staging → Prod | SBA Data Team | Monthly |

### FedRAMP Compliance Considerations

| Requirement | Implementation |
|-------------|---------------|
| **Change Control** | Deployment history provides full audit trail |
| **Separation of Duties** | Different users deploy to Test vs. Prod (role-based) |
| **Approval Gates** | Manual promotion requires authorized user |
| **Environment Isolation** | Separate workspaces on separate capacities |
| **Configuration Management** | Deployment rules ensure prod settings applied consistently |

---

## 🔗 API and Automation

### REST API for Deployment Pipelines

The deployment pipelines Fabric REST APIs ([reference](https://learn.microsoft.com/rest/api/fabric/core/deployment-pipelines), [automation guide](https://learn.microsoft.com/fabric/cicd/deployment-pipelines/pipeline-automation-fabric)) provide:

| Function | Purpose |
|---|---|
| Get / List Deployment Pipelines | Pipelines the caller can access |
| List Deployment Pipeline Stages | Stage IDs, names, descriptions and whether a stage is public |
| List Deployment Pipeline Stage Items | Supported items in the workspace assigned to a stage |
| Deploy Stage Content | Deploy all items or a selection from one stage to another; optionally attach a deployment plan |
| Long Running Operations (Get Operation State) | Monitor deployment status |

Use *List Deployment Pipeline Stages* to find the stage IDs that *Deploy Stage Content* requires (it takes stage IDs, not stage order numbers, as an earlier version of this page showed). Deployment is a long-running operation: poll the operation until it completes. If no items are selected, all items are deployed. Earlier request bodies and the `curl` workflow on this page used undocumented fields and were removed; build requests from the reference page. Run automation as a service principal that is at least a **Contributor** on both the source and target workspaces, with the tenant setting **Service principals can use Fabric APIs** enabled (see [Tenant Settings Reference](tenant-settings-reference.md)).

---

## ⚠️ Limitations

### Current Limitations

| Limitation | Details | Workaround |
|-----------|---------|-----------|
| **No Data Deployment** | Only item definitions; not data | Run data pipelines post-deployment |
| **Workspace 1:1** | Each workspace can only belong to one pipeline | Use separate pipelines for separate workloads |
| **Max 10 Stages** | Up to 10 stages per pipeline | 3-4 stages is typical |
| **No Merge** | No merge or conflict resolution between stages | Use Git integration for code-level merging |
| **Deployment Rules Scope** | Not all item types support all rule types | Some items may need manual post-deployment config |
| **No Conditional Logic** | Cannot skip items based on conditions | Use selective deployment or API automation |
| **Cross-Tenant** | Cannot deploy across tenants | Export/import or use fabric-cicd for cross-tenant |

### When to Use fabric-cicd Instead

| Scenario | Recommendation |
|----------|---------------|
| Git-native CI/CD workflows | fabric-cicd |
| Cross-tenant promotion | fabric-cicd |
| Complex approval gates | fabric-cicd + GitHub PR reviews |
| Visual one-click promotion | Deployment Pipelines |
| Non-technical stakeholder promotion | Deployment Pipelines |
| Hybrid (both) | Git for source control + Deployment Pipelines for promotion |

---

## 📚 References

| Resource | URL |
|----------|-----|
| Deployment Pipelines Overview | https://learn.microsoft.com/fabric/cicd/deployment-pipelines/intro-to-deployment-pipelines |
| Get Started | https://learn.microsoft.com/fabric/cicd/deployment-pipelines/get-started-with-deployment-pipelines |
| Deployment Rules | https://learn.microsoft.com/fabric/cicd/deployment-pipelines/create-rules |
| REST API | https://learn.microsoft.com/rest/api/fabric/core/deployment-pipelines |
| Best Practices | https://learn.microsoft.com/fabric/cicd/deployment-pipelines/best-practices-for-deployment-pipelines |
| Supported Items | https://learn.microsoft.com/fabric/cicd/deployment-pipelines/understand-the-deployment-process |

---

## 🔗 Related Documents

- [Fabric CI/CD Deployment](../best-practices/fabric-cicd-deployment.md) — Git-based CI/CD with fabric-cicd Python CLI
- [Git Integration](git-integration.md) — Source control and branch workspaces
- [Variable Libraries](variable-libraries.md) — Per-stage values for deployment
- [Fabric REST APIs](fabric-rest-apis.md) — Bulk import and export, long-running operations
- [Workspace Monitoring](workspace-monitoring.md) — Monitor deployed workspaces
- [Identity & RBAC Patterns](../best-practices/identity-rbac-patterns.md) — Role-based access for deployment stages
- [Architecture](../architecture.md) — System architecture overview

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Platform Engineering, DevOps, Compliance
> - **Classification**: Internal
> - **Next Review**: 2026-07-21
