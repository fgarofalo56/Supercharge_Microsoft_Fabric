---
hero: assets/heroes/reference.svg
hero_alt: "Reference — Demos, Samples & Accelerators: deployable Fabric demos for customer conversations"
type: reference
---
# 🎬 Demos, Samples & Accelerators

<div align="center" markdown>

**Ready-to-deploy Microsoft Fabric demos you can stand up in your own tenant for customer conversations, workshops, and POCs**

![Category](https://img.shields.io/badge/Category-Demos_%26_Samples-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Living-orange?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-Dec_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-13` | **Version:** 1.1.0

This repo teaches Fabric end to end with its own casino, federal, and industry
scenarios. Sometimes you need something different: a **pre-built demo you can
deploy in minutes** to show a customer a specific capability, or a **real public
dataset** in place of synthetic data. This page collects the external galleries
and samples worth knowing about, what each one deploys, and what to check before
you run it in a tenant.

!!! info "External resources — community and Microsoft-published, verify before use"
    Apart from [Repo use-case demos](#repo-use-case-demos), the resources on this page are maintained **outside this repository**, some by Microsoft and some by community authors. Descriptions are drawn from each project's **publicly available pages and source** as of the date above. This is a personal project, not affiliated with, sponsored by, or endorsed by Microsoft, and it doesn't vouch for third-party code. One-click installers create items, run code, and sometimes provision **billable Azure resources** in the tenant you point them at. Read the installer, use a dedicated non-production workspace, and check the project's current README before you deploy.

---

## 🧭 Which one should I use?

| I want to… | Start with | Time to a working demo |
|---|---|---|
| Browse an **official catalog** of demos, tutorials, and accelerators and install with a single Python call | [Fabric Jumpstart](#fabric-jumpstart) | ~2–15 min deploy, 5–180 min to complete (varies by jumpstart) |
| Show a customer an **industry-specific** end-to-end scenario (manufacturing, retail, energy, healthcare, …) | [Fabric Demo Gallery](#fabric-demo-gallery) | ~10–15 min per scenario |
| Demo **Direct Lake at scale** (300M+ real rows) with Power BI Copilot and **Fabric Data Agents** | [CMS Medicare Part D sample](#cms-medicare-part-d-direct-lake-star-schema) | ~5 min setup + 20–45 min pipeline |
| Show **complex nested JSON** ingestion and flattening at scale (400+ GB) | [openFDA Drug Adverse Events sample](#openfda-drug-adverse-events-large-complex-json) | ~15–20 min setup + a long pipeline run |
| Show **tenant activity auditing** with Real-Time Intelligence | [Jumpstart: Fabric Platform Monitoring – Activity Events](#featured-jumpstart-fabric-platform-monitoring-activity-events) | ~2 min deploy, ~5 min to complete |
| Show **agentic AI development** of a Power BI semantic model | [Agentic semantic model development](#agentic-ai-development-for-power-bi-semantic-models) | Video + blog walkthrough |
| Deploy one of **this repo's own use cases** on synthetic data | [Repo use-case demos](#repo-use-case-demos) | One command, then the deploy and pipeline run |

---

## 🏠 Repo use-case demos

Every use case in [Use Cases](use-cases/index.md) can be deployed from your own
machine as a working Fabric demo on synthetic data:

```bash
python -m scripts.demo_deploy list                  # every deployable id
python -m scripts.demo_deploy deploy <id> --dry-run # plan only, no Azure calls
python -m scripts.demo_deploy deploy <id>
```

Each demo gets its own workspace, with bronze, silver and gold lakehouses,
notebooks, a pipeline, a Direct Lake semantic model, a report and a published
Data Agent.

- **Setup and commands:** [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md)
- **Results from a real tenant:** [validation report](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/validation/use_case_deploy_report.md) (19 use cases, 2026-12-01)
- **Several demos behind one app:** [Demo Hub](demo-hub/index.md)

---

## 🚀 Fabric Jumpstart

**Site:** [jumpstart.fabric.microsoft.com](https://jumpstart.fabric.microsoft.com/) · **Catalog:** [jumpstart.fabric.microsoft.com/catalog](https://jumpstart.fabric.microsoft.com/catalog/) · **Source:** [github.com/microsoft/fabric-jumpstart](https://github.com/microsoft/fabric-jumpstart)

Fabric Jumpstart is a Microsoft-hosted catalog of **accelerators, demos, and
tutorials**. It describes itself as *"Extensive. Automated. Open-Source.
Community Driven."* and lists Microsoft-built ("Core") and community-built
("Community") entries side by side. You can filter the catalog by:

- **Type:** Accelerator, Demo, Tutorial
- **Workload:** Data Engineering, Data Factory, Data Science, Ontology, Power BI, Real-Time Intelligence
- **Scenario:** Batch Processing, Data Integration, Modeling, Monitoring, Streaming
- **Difficulty:** Beginner, Intermediate, Advanced

### How to install a jumpstart

Every jumpstart installs from a Fabric notebook with the `fabric-jumpstart`
PyPI package. Each catalog entry gives a copy-ready install command.

```python
# Cell 1 — install the library
%pip install -q fabric-jumpstart

# Cell 2 — browse and install
import fabric_jumpstart as jumpstart

jumpstart.list()                                  # show the catalog
jumpstart.install("fpm-activity-events")          # install by logical ID
# jumpstart.install("<id>", item_prefix="demo_")  # avoid name conflicts
```

**Prerequisites:** Admin, Member, or Contributor on the target workspace (or the
right to create one), and a workspace on a Fabric capacity (F or P SKU) or a
Fabric trial. If you don't pass `workspace_id`, items deploy into the
notebook's current workspace.

### Featured jumpstart: Fabric Platform Monitoring – Activity Events

**Catalog page:** [fpm-activity-events](https://jumpstart.fabric.microsoft.com/catalog/fpm-activity-events/)

This is a good starting point for platform-admin and governance conversations.
It builds an audit pipeline that pulls **tenant-wide activity events** from the
Fabric Admin Activity Events API into an **Eventhouse / KQL database**, with a
**Real-Time Dashboard** ("Platform Activities") on top.

| Item | Details |
|---|---|
| Deploys | Setup notebook, extractor notebook, schedulable Data Pipeline, Variable Library, Eventhouse + KQL Database, Real-Time Dashboard |
| Workloads | Real-Time Intelligence, Data Factory |
| Effort | ~2 min deploy, ~5 min to complete (this includes registering a service principal and storing its credentials in Key Vault) |
| Class / difficulty | Core · Accelerator · Beginner |
| Install | `jumpstart.install("fpm-activity-events")` |

!!! tip "Pair it with this repo"
    The activity-events jumpstart covers the *tenant audit* side of observability. This repo's [Workspace Monitoring](features/workspace-monitoring.md) and [Monitoring & Observability](best-practices/monitoring-observability.md) guides cover the *workload telemetry* side. Together they make a complete "how do we operate Fabric?" story.

---

## 🏭 Fabric Demo Gallery

**Site:** [fabricdemogallery.com](https://www.fabricdemogallery.com/) · **Source:** [github.com/Fabric-Demo-Gallery/fabric-demo-gallery](https://github.com/Fabric-Demo-Gallery/fabric-demo-gallery) (MIT)

An open-source gallery of **production-style Fabric demos organized by
industry**. You sign in with Microsoft Entra, pick a scenario, and it provisions
a complete environment in your own tenant: workspace, lakehouse, notebooks,
semantic models, Power BI reports, and more, depending on the scenario. Each
demo comes preloaded with realistic sample data.

**Industries (12):** Manufacturing · Retail · Energy & Utilities · Financial
Services · Professional Services · Healthcare & Life Sciences · Technology &
Software · Transportation & Logistics · Construction & Real Estate · Media,
Telecommunications & Entertainment · Education · Hospitality & Travel

Beyond the standard lakehouse + report scenarios, the project README describes
advanced scenarios such as:

- **External Database Integration (Mirroring)** provisions an Azure SQL Database (Entra-only auth), seeds it, and mirrors it into OneLake.
- **Fabric & Foundry AI Agent** publishes a Fabric data agent and then a Microsoft Foundry agent grounded on it.
- **AI agent packs** are Foundry agents grounded on an industry's demo data.

**How deployment works:** The site is a static web app using MSAL in the
browser. When you click **Deploy**, it acquires *delegated* Entra tokens
(Fabric, OneLake, and ARM for Azure scenarios) for your signed-in identity, and
its backend orchestrates Fabric REST API calls with them for the duration of
the job. The README says tokens are held in memory for the running job only.

!!! warning "Before you deploy from the gallery"
    - **Admin consent:** Some organizations need a one-time Global Administrator consent for the gallery's app registration. The README documents a `?clientId=` option to bring your own app registration instead.
    - **Capacity:** You need a capacity you can assign workspaces to (any paid F SKU, or a trial).
    - **Billable Azure resources:** The Mirroring and Foundry scenarios create Azure SQL, Foundry, and AI Search resources **in your Azure subscription**. Clean them up after the demo.
    - **Delegated tokens:** You're handing short-lived tokens for your identity to a third-party backend. Use a demo tenant or a least-privileged demo account, not a production admin.

---

## 🏥 Healthcare samples on real public data

**Source:** [github.com/isinghrana/fabric-samples-healthcare](https://github.com/isinghrana/fabric-samples-healthcare) (MIT, community)

A community repo of end-to-end Fabric tutorials built on **real public
healthcare datasets**. They work as workshop material, and they're also handy
when a healthcare customer wants to see Fabric on data they recognize rather
than synthetic records. It complements this repo's [Healthcare industry
guide](industries/healthcare.md), which uses synthetic data.

### CMS Medicare Part D: Direct Lake star schema

**Sample:** [analytics-bi-directlake-starschema](https://github.com/isinghrana/fabric-samples-healthcare/tree/main/analytics-bi-directlake-starschema) · **Demo video:** [youtu.be/2tLIGVZ4c8E](https://youtu.be/2tLIGVZ4c8E)

This sample shows the **Power BI Direct Lake** connector over **300M+ rows** of
the public CMS [Medicare Part D Prescribers – by Provider and Drug](https://data.cms.gov/provider-summary-by-type-of-service/medicare-part-d-prescribers/medicare-part-d-prescribers-by-provider-and-drug)
dataset. The data lives in a medallion lakehouse (Bronze CSV → Silver flat
Delta → Gold star schema), and **Fabric Data Agents** add natural-language Q&A
over both the lakehouse and the semantic model.

| Option | What you get | Effort |
|---|---|---|
| **Quick Setup (automated)** | One notebook (`install_cms_demo.ipynb`) creates the lakehouse, three notebooks, Data Factory pipeline, Direct Lake semantic model (`cms_semantic_model`), Power BI report, a **lakehouse Data Agent** and a **semantic-model Data Agent**. Gold layer is in the lakehouse. | ~5 min to import and run, then a 20–45 min async pipeline load |
| **Manual Setup (step by step)** | Same medallion build, but you can put the **Gold layer in a Fabric Warehouse** (T-SQL stored procedures + pipeline) and build the semantic model, report, and Data Agents yourself. | ~30–60 min plus pipeline time |

**Prerequisites and gotchas**

- **Data Agents** need the tenant/capacity setting *"Users can use Copilot and other features powered by Azure OpenAI"*. If your capacity is outside the US/EU data boundary, they also need the cross-geo processing/storage settings. Data Agents **don't run on a Fabric trial capacity**. The installer skips the agent step gracefully if it fails, or you can set `invoke_data_agent_create_step = False`.
- **Prep data for AI** on the semantic model (AI instructions for Copilot) is still a manual post-install step. The repo provides the instruction text.
- **Capacity size matters for Direct Lake.** The fact table is over 300M rows. On F2–F32, Direct Lake allows 300M rows per table, so queries fall back to DirectQuery (slower). F64 allows 1.5B rows per table and keeps the report in true Direct Lake mode. Scale up before a customer demo if you're on a smaller SKU. See [Direct Lake](features/direct-lake.md) and the [Microsoft Learn guardrails table](https://learn.microsoft.com/fabric/fundamentals/direct-lake-overview#fabric-capacity-requirements).
- Use a **new, empty workspace**. The installer creates items by fixed names and reuses any that already exist.

**Good demo prompts** (from the sample's quick-setup guide):

- *Data Agent:* "Show the top 10 quinolone drugs prescribed by internists in Florida in 2023"
- *Data Agent:* "Please share drug cost trends for Minnesota from the year 2015 to 2020"
- *Power BI Copilot:* "Create a report page to understand drug cost trends by state, year, and provider type, with total drug cost and cost per claim as tiles and filters for state and year"

### Agentic AI development for Power BI semantic models

**Blog:** [Agentic AI development for Power BI Semantic Models using GitHub Copilot and Power BI Modeling MCP Server](https://medium.com/@isinghrana/agentic-development-for-power-bi-semantic-models-using-github-copilot-and-power-bi-modeling-mcp-0d1ec2efc6c4) · **Video:** [youtu.be/EKOG86ynOn0](https://youtu.be/EKOG86ynOn0)

The same author rebuilt the CMS semantic model with an **agentic workflow**:
VS Code + GitHub Copilot driving the **Power BI Modeling MCP Server**. The
prompt and implementation guidance are in the sample's
[`scripts/pbi-agenticdev`](https://github.com/isinghrana/fabric-samples-healthcare/tree/main/analytics-bi-directlake-starschema/scripts/pbi-agenticdev)
folder. It's a strong companion to this repo's [Fabric MCP](features/fabric-mcp.md)
and [Semantic Link](features/semantic-link.md) docs when a customer asks how
AI-assisted BI development works in practice.

### openFDA Drug Adverse Events: large complex JSON

**Sample:** [analytics-bi-largecomplex-jsondataset](https://github.com/isinghrana/fabric-samples-healthcare/tree/main/analytics-bi-largecomplex-jsondataset)

This sample ingests the openFDA **Human Drug Adverse Event** dataset: 1,400+
nested JSON files, 400+ GB uncompressed, covering 20+ years. Spark notebooks
flatten it into relational Silver tables, a Fabric Warehouse serves as the Gold
data mart, and a Direct Lake semantic model drives the reports. Use it to show
**large-batch semi-structured ingestion** and pipeline orchestration on real
data.

!!! note "Plan for the data volume"
    The pipeline downloads the full dataset into OneLake. Expect a long Spark run and real storage consumption. Run it on a capacity you can dedicate for a while, not one shared with live demos.

---

## 🧰 Tips for running external demos in front of customers

1. **Isolate.** Give each demo its own workspace and name it after the source, so it's easy to explain and easy to delete.
2. **Read before you run.** Installers call the Fabric REST API as *you*. Skim the notebook or README for anything that touches tenant settings, creates service principals, or provisions Azure resources.
3. **Pre-stage the long parts.** Deploy the day before. Pipelines that download public data (CMS, openFDA) take 20 minutes to hours.
4. **Right-size the capacity.** Large-model demos (Direct Lake over 300M+ rows) look best on F64 or larger. Scale up for the session and back down afterwards. See [Capacity Planning](best-practices/capacity-planning-cost-optimization.md).
5. **Check AI prerequisites early.** Copilot and Data Agents depend on tenant settings and paid capacity. Confirm they're on before you promise a natural-language demo. See [Data Agents](features/data-agents.md).
6. **Clean up Azure-side resources.** Gallery scenarios that mirror Azure SQL or provision Foundry/AI Search keep billing until you delete them.

---

## 📚 Related pages in this repo

| Topic | Page |
|---|---|
| Direct Lake connectivity and guardrails | [Direct Lake](features/direct-lake.md) |
| Natural-language Q&A over lakehouses and models | [Data Agents](features/data-agents.md) |
| Real-Time Intelligence (Eventhouse, dashboards) | [Real-Time Intelligence](features/real-time-intelligence.md) |
| Workload telemetry | [Workspace Monitoring](features/workspace-monitoring.md) |
| Healthcare scenario (synthetic data) | [Healthcare industry guide](industries/healthcare.md) |
| Deploying Fabric items as code | [fabric-cicd Deployment](best-practices/fabric-cicd-deployment.md) |
