---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Git Integration for Fabric
type: feature
---
# 🔀 Git Integration for Fabric

<div align="center" markdown>

**Source Control and Multi-Developer Collaboration**

![Category](https://img.shields.io/badge/Category-Lifecycle_Management-green?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 2.0.0

---

## 🎯 Overview

Fabric Git Integration connects a workspace to a **Git repository** (Azure DevOps or GitHub), enabling source control for Fabric items. Changes made in the Fabric portal are committed to Git, and changes pushed to Git are synced back to the workspace. This provides version history, branching, pull requests, and code review for notebooks, pipelines, semantic models, and other Fabric items.

### Key Capabilities

| Capability | Description |
|-----------|-------------|
| **Bi-Directional Sync** | Workspace ↔ Git in both directions |
| **Azure DevOps + GitHub + GitHub Enterprise** | Supports Azure DevOps, GitHub, and GitHub Enterprise (all cloud-based only) |
| **Branch-Per-Developer** | Each developer works in their own feature branch |
| **Selective commit and file-level commit** | Choose which items (and, in preview, which files) to commit |
| **Conflict Detection** | Identifies conflicting changes between workspace and Git |
| **Supported Items** | Notebooks, Pipelines, Semantic Models, Reports, Lakehouses, Warehouses, Environments, and more |
| **Item Serialization** | Fabric items are serialized as JSON/YAML/source files in Git |

### Availability (verified 2026-12-04)

| Capability | Availability | Official source | Restrictions |
|---|---|---|---|
| Git integration core (Azure DevOps, GitHub, GitHub Enterprise; workspace-level sync) | **GA** | [What is Fabric Git integration?](https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration) | Cloud-only providers; unsupported items are ignored (not saved, synced or deleted); Git admin tenant settings; outbound access protection blocks Git unless Git access is allowed |
| Git support for preview item types | **Public preview** per item | same article, "Supported items" | Preview in the official list: ML experiments, ML models, Mirrored Snowflake, Airflow, Operations Agent, Digital twin builder, Anomaly detection, Paginated report, Plan, Semantic model (some variants), Deployment plan, Fabric policies, Workspace monitoring, Ontology, Healthcare and HealthCare Cohort industry solutions |
| Branch workspaces and selective branching (branch out, related branches, switch branch) | **GA** (selective branching GA Sep 2026 per [capability audit](../validation/fabric-capability-audit.md)) | [Development process using branch workspace](https://learn.microsoft.com/fabric/cicd/git-integration/branched-workspace) | Git integration enabled, capacity, permissions per the official table; items not in Git can be lost when branching out to an existing workspace; settings are not copied |
| Branch workspace admin profiles | **Public preview** | [Configure branch workspace admin profiles (preview)](https://learn.microsoft.com/fabric/cicd/git-integration/branch-workspace-admin-profile) | Preview |
| Create Workspace Relation API (branch workspace automation) | **Public preview** | [Create Workspace Relation](https://learn.microsoft.com/rest/api/fabric/core/git/create-workspace-relation) | Preview API; call after the flow prepares the branch workspace, creates the Git branch and configures the Git connection |
| File-level Git commit (compare and commit selected files) | **Public preview** per [capability audit](../validation/fabric-capability-audit.md) | [Granular compare](https://learn.microsoft.com/fabric/cicd/git-integration/granular-compare) | Supported items only |
| Lakehouse Git integration and deployment pipelines (metadata, shortcuts, object-type opt-in) | **GA** per [capability audit](../validation/fabric-capability-audit.md) | [Lakehouse Git and deployment pipelines](https://learn.microsoft.com/fabric/data-engineering/lakehouse-git-deployment-pipelines) | Tables, Spark views and Files folders are never tracked; shortcut transformation definitions not tracked; tracking set in Lakehouse settings |
| OneLake security data access role (DAR) tracking for lakehouses | **Public preview** per [capability audit](../validation/fabric-capability-audit.md) | same article | Stored in `data-access-roles.json`; only workspace Admin or Member can sync DAR; Entra member IDs not tracked; preview object types not selected by default |
| Notebook lakehouse auto-binding in Git and deployment pipelines | **Public preview** per [capability audit](../validation/fabric-capability-audit.md) | [Notebook source control and deployment](https://learn.microsoft.com/fabric/data-engineering/notebook-source-control-deployment) | Off by default, enabled per notebook; deployment rules override auto-binding |
| Warehouse source control (DacFx projects, SQL endpoint CI/CD) | **Public preview** per [capability audit](../validation/fabric-capability-audit.md) | [Source control with Warehouse (preview)](https://learn.microsoft.com/fabric/data-warehouse/development-deployment) | See [Deployment Pipelines](deployment-pipelines.md) |

**Verified 2026-12-04.** The core, supported-items and branch-workspace rows were verified against fetched articles; rows marked "per [capability audit](../validation/fabric-capability-audit.md)" were not re-fetched in this lane. Commercial documentation does not establish GCC or FedRAMP availability.

**Hands-on walkthroughs:** [DevOps lifecycle](../tutorials/capability-refresh/operations/06-devops-lifecycle/README.md) and the analytics notebook portability and warehouse development walkthroughs [notebook portability](../tutorials/capability-refresh/analytics/03-notebook-portability-authoring/README.md), [warehouse development](../tutorials/capability-refresh/analytics/06-warehouse-development-recovery/README.md) (all created by later lanes of this refresh; the links resolve once they land).

### Branch workspaces

A **branch workspace** is linked to a source workspace when you **branch out**: Fabric creates a Git branch from the source workspace's connected branch and either creates a new workspace on it or switches an existing workspace to it. Steps: **Source control** > **Branch out** > choose a new or existing workspace and names > optionally **Select items individually** (selective branching; pick related items so dependencies are satisfied) > **Create branch**. Later, add skipped items with **Source control > More options > Add more items** and **Update all**. To work with a deployment plan, use **Branch out with deployment plan** (the plan must be committed to the current branch).

**Switch branch** (More options > **Switch branch**) overrides all workspace items with the branch contents, deletes items missing from the new branch, and by default is restricted to workspace Admins (a per-workspace setting lets Contributors and Members change branches). You cannot switch with uncommitted changes. Disconnecting or deleting a workspace removes its branch relationships.

**Rollback:** commit anything you want to keep before branching out to an existing workspace or switching branches (those operations can delete uncommitted items); to leave a branch workspace, disconnect it from Git or delete it, which turns the relationship into a plain workspace.

### Git Integration vs. Deployment Pipelines vs. fabric-cicd

| Aspect | Git Integration | Deployment Pipelines | fabric-cicd |
|--------|---------------|---------------------|-------------|
| **Purpose** | Source control | Stage promotion | Programmatic deployment |
| **Direction** | Workspace ↔ Git repo | Workspace → Workspace | Git repo → Workspace |
| **Branching** | ✅ Full branching | ❌ | ✅ Branch-based |
| **Code Review** | ✅ PR-based | ❌ | ✅ PR-based |
| **Conflict Resolution** | ✅ Git merge | ❌ (overwrite) | ✅ Git merge |
| **Best For** | Development collaboration | Visual promotion | CI/CD automation |

---

## 🏗️ Architecture

### Sync Architecture

```mermaid
flowchart LR
    subgraph Fabric["☁️ Fabric Portal"]
        WS["Workspace<br/>casino-fabric-dev"]
        NB["Notebooks"]
        PL["Pipelines"]
        SM["Semantic Models"]
    end

    subgraph Git["📦 Git Repository"]
        MAIN["main branch"]
        DEV["dev branch"]
        FEAT["feature/* branches"]
    end

    WS <-->|"Commit / Sync"| DEV
    DEV -->|"Pull Request"| MAIN
    FEAT -->|"Pull Request"| DEV

    style WS fill:#2E86C1,stroke:#1B4F72,color:#fff
    style MAIN fill:#E74C3C,stroke:#C0392B,color:#fff
    style DEV fill:#27AE60,stroke:#1E8449,color:#fff
```

### Repository Structure

When Git Integration is enabled, Fabric items are serialized into the repo:

```
casino-fabric/
├── casino-fabric-dev.Workspace/
│   ├── 01_bronze_slot_telemetry.Notebook/
│   │   ├── notebook-content.py
│   │   └── .platform
│   ├── 01_silver_slot_cleansed.Notebook/
│   │   ├── notebook-content.py
│   │   └── .platform
│   ├── daily_revenue_pipeline.DataPipeline/
│   │   ├── pipeline-content.json
│   │   └── .platform
│   ├── slot_analytics.SemanticModel/
│   │   ├── definition/
│   │   │   ├── model.bim
│   │   │   └── diagramLayout.json
│   │   └── .platform
│   ├── lh_bronze.Lakehouse/
│   │   └── .platform
│   └── env-casino-analytics.Environment/
│       ├── Setting/
│       │   └── Sparkcompute.yml
│       ├── PublicLibraries/
│       │   └── requirements.yml
│       └── .platform
```

### The `.platform` File

Every Fabric item includes a `.platform` metadata file:

```json
{
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
    "metadata": {
        "type": "Notebook",
        "displayName": "01_bronze_slot_telemetry"
    },
    "config": {
        "version": "2.0",
        "logicalId": "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
    }
}
```

---

## ⚙️ Configuration

### Connecting a Workspace to Git

1. Open the workspace → **Workspace settings** → **Git integration**
2. Select provider: **Azure DevOps** or **GitHub**
3. Authenticate and select:
   - **Organization / Account**
   - **Repository**
   - **Branch** (typically `dev` or `main`)
   - **Folder** (root or subfolder)
4. Click **Connect and sync**

### Azure DevOps Setup

```
Workspace Settings → Git Integration
  Provider: Azure DevOps
  Organization: contoso-gaming
  Project: casino-analytics
  Repository: fabric-items
  Branch: dev
  Git folder: /casino-fabric-dev
```

### GitHub Setup

```
Workspace Settings → Git Integration
  Provider: GitHub
  Account: contoso-gaming
  Repository: fabric-items
  Branch: dev
  Git folder: /casino-fabric-dev
```

**GitHub prerequisites and auth differences:**

| Aspect | Azure DevOps | GitHub / GitHub Enterprise |
|--------|-------------|---------------------------|
| **Tenant switch** | "Users can synchronize workspace items with their Git repositories" | That switch **plus** "Users can synchronize workspace items with GitHub repositories" |
| **Credentials** | Microsoft Entra identity — user principal **or service principal** (OAuth2) | **Personal access token (PAT)** via the "GitHub - Source control" connector |
| **Commit size limit** | 125 MB (user principal SSO); 25 MB (service principal) | **50 MB** total per commit — split large commits |
| **Cross-geo** | Tenant admin can enable cross-geo exports | GitHub **can't enforce** cross-geo validations |
| **Hosting** | Cloud only | Cloud only — GitHub Enterprise Server with custom domain, private-network hosting, or IP allowlists is **not** supported |

> ⚠️ Service principal automation (for unattended CI/CD Git sync) is currently available with the **Azure DevOps** provider. GitHub connections authenticate with a PAT.

> 💡 **Tip**: Use a dedicated branch per workspace. Map `dev` branch to the Dev workspace, and use PRs to promote to `main` (which maps to the Prod workspace or deploys via fabric-cicd).

### Branch Policies (Recommended)

Configure in Azure DevOps or GitHub:

| Policy | Setting | Purpose |
|--------|---------|---------|
| **Require PR** | Require pull request for `main` | Prevent direct pushes to production branch |
| **Reviewers** | Minimum 1 reviewer | Code review before merge |
| **Build Validation** | Run Bicep/pytest on PR | Automated quality gates |
| **Comment Resolution** | Require all comments resolved | Ensure feedback is addressed |
| **Branch Naming** | `feature/*`, `bugfix/*` | Consistent naming |

---

## 🔄 Sync Workflows

### Commit from Workspace to Git

When you modify items in the Fabric portal:

1. **Source Control** panel shows uncommitted changes
2. Review changed items (diff view)
3. Enter commit message
4. Click **Commit**

```
Source Control Panel:
  Modified items:
    ✅ 01_bronze_slot_telemetry.Notebook    (2 cells modified)
    ✅ daily_revenue_pipeline.DataPipeline  (new activity added)
    ☐  slot_analytics.SemanticModel         (no changes)

  Commit message: "feat: add compliance filter to bronze ingestion"
  [Commit]
```

### Sync from Git to Workspace

When changes are pushed to the connected branch:

1. **Source Control** panel shows incoming changes
2. Review what will be updated
3. Click **Update All**

### Conflict Resolution

When both workspace and Git have changes to the same item:

```
Conflict detected:
  01_bronze_slot_telemetry.Notebook
    Workspace version: Modified cell 3 (add filter)
    Git version: Modified cell 5 (add column)

  Options:
    [Accept workspace version]
    [Accept Git version]
    [Keep both changes (manual merge)]
```

> ⚠️ Fabric conflict resolution is item-level, not line-level. For complex merges, resolve in your Git client (VS Code, etc.) and then sync.

---

## 👥 Multi-Developer Patterns

### Pattern 1: Branch-Per-Workspace

```mermaid
flowchart TB
    subgraph Workspaces
        DEV1["Dev-Alice<br/>workspace"]
        DEV2["Dev-Bob<br/>workspace"]
        TEST["Test workspace"]
        PROD["Prod workspace"]
    end

    subgraph Git
        FA["feature/alice"]
        FB["feature/bob"]
        DEVB["dev branch"]
        MAINB["main branch"]
    end

    DEV1 <--> FA
    DEV2 <--> FB
    FA -->|PR| DEVB
    FB -->|PR| DEVB
    DEVB <--> TEST
    DEVB -->|PR| MAINB
    MAINB <--> PROD

    style MAINB fill:#E74C3C,stroke:#C0392B,color:#fff
    style DEVB fill:#27AE60,stroke:#1E8449,color:#fff
```

**How it works:**
1. Each developer has their own workspace connected to a feature branch
2. Developer commits changes from workspace to their branch
3. Developer opens a PR from feature branch → `dev`
4. After review and merge, Test workspace syncs from `dev`
5. After QA, PR from `dev` → `main`, Prod workspace syncs

### Pattern 2: Shared Dev Workspace

```
Shared workspace: casino-fabric-dev
  Connected to: dev branch
  
  Developer workflow:
  1. Work in shared workspace
  2. Commit changes to dev branch
  3. Create PR from dev → main for production
```

Simpler but riskier — changes are immediate in the shared workspace. Best for small teams (2-3 developers).

---

## 🎰 Casino Implementation

### Repository Structure

```
casino-fabric/
├── casino-fabric-dev.Workspace/
│   ├── Bronze Notebooks (17)/
│   ├── Silver Notebooks (16)/
│   ├── Gold Notebooks (18)/
│   ├── Pipelines (4)/
│   ├── Semantic Models (2)/
│   ├── Reports (5)/
│   ├── Lakehouses (3)/
│   └── Environments (1)/
├── .github/
│   └── workflows/
│       └── deploy-fabric.yml
├── validation/
│   └── unit_tests/
└── README.md
```

### Branching Strategy

| Branch | Purpose | Workspace |
|--------|---------|-----------|
| `main` | Production-ready items | `casino-fabric-prod` |
| `dev` | Integration branch | `casino-fabric-test` |
| `feature/*` | Individual features | Developer personal workspace |
| `hotfix/*` | Production fixes | Dedicated hotfix workspace |

---

## 🏛️ Federal Implementation

### Compliance Considerations

| Requirement | Implementation |
|-------------|---------------|
| **Audit Trail** | Git commit history provides full change log |
| **Access Control** | Branch policies restrict who can merge to production |
| **Segregation of Duties** | Different approvers for dev → test vs. test → prod PRs |
| **Change Documentation** | PR descriptions document the what and why |

### Multi-Agency Repository Options

| Strategy | Structure | Best For |
|----------|-----------|----------|
| **Monorepo** | All agencies in one repo, folders per workspace | Small team, shared standards |
| **Repo per Agency** | Separate repos | Independent agency teams |
| **Shared + Agency** | Shared repo for common, per-agency repos for specific | Federated teams |

---

## ⚠️ Limitations

| Limitation | Details | Workaround |
|-----------|---------|-----------|
| **Not All Items** | Item support expands regularly — Dataflow Gen2, Copy Job, Mirrored DB, Data Agents, Activator, ML models (preview), dbt Job (preview), and more are now supported; check the [supported items list](https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration#supported-items) | Track unsupported items manually or use fabric-cicd |
| **Item-Level Diff** | No line-level diff in Fabric portal | Use Git client for detailed diffs |
| **One Branch** | Workspace connects to one branch at a time | Use Branch-Per-Workspace pattern |
| **Partial sync** | You can commit and update selected items; file-level commit is in preview | Use selective commit; branch workspaces support selective branching |
| **Serialization Format** | Item format may change between Fabric versions | Pin to API version in `.platform` |
| **Large Semantic Models** | `.bim` files can be large and hard to diff | Use TMDL format when available |

---

## 📚 References

| Resource | URL |
|----------|-----|
| Git Integration Overview | https://learn.microsoft.com/fabric/cicd/git-integration/intro-to-git-integration |
| Connect to Azure DevOps | https://learn.microsoft.com/fabric/cicd/git-integration/git-get-started |
| Connect to GitHub | https://learn.microsoft.com/fabric/cicd/git-integration/git-get-started |
| Service principal automation (Azure DevOps) | https://learn.microsoft.com/fabric/cicd/git-integration/automate-git-integration-with-service-principal |
| Git integration limitations | https://learn.microsoft.com/fabric/cicd/git-integration/git-integration-process#considerations-and-limitations |
| Supported Items | https://learn.microsoft.com/fabric/cicd/git-integration/git-integration-process |
| Conflict Resolution | https://learn.microsoft.com/fabric/cicd/git-integration/conflict-resolution |
| Best Practices | https://learn.microsoft.com/fabric/cicd/git-integration/git-best-practices |

---

## 🔗 Related Documents

- [Deployment Pipelines](deployment-pipelines.md) — Stage-based promotion
- [Variable Libraries](variable-libraries.md) — Environment values in Git
- [Fabric REST APIs](fabric-rest-apis.md) — Create Workspace Relation and bulk definitions
- [Network Isolation, OAP and Keys](network-isolation-oap-and-keys.md) — OAP and Git access
- [Fabric CI/CD Deployment](../best-practices/fabric-cicd-deployment.md) — Programmatic deployment with fabric-cicd
- [Identity & RBAC Patterns](../best-practices/identity-rbac-patterns.md) — Access control
- [Architecture](../architecture.md) — System architecture

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Platform Engineering, DevOps
> - **Classification**: Internal
> - **Next Review**: 2026-12-07
