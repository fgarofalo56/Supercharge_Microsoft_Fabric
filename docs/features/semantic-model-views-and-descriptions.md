---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Semantic Model Views, Descriptions and Power BI 2026 Updates
type: feature
---
# 🧩 Semantic Views, Auto-Descriptions and Power BI 2026 Authoring Updates

<div align="center" markdown>

**Semantic Views, AI Auto-Description, Visual Calculations, Agentic Authoring, Copilot Changes and 2026 Deprecations (Verified 2026-12-04)**

![Category](https://img.shields.io/badge/Category-Power_BI-yellow?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## 🎯 Overview

Power BI shipped many modeling, authoring and Copilot changes during 2026. Some are GA, some are preview, and several are retirements. This page records the stage of each so that demos and design guidance do not mix them up. It groups: **semantic views** and **AI auto-description** (modeling), **visual calculations, input slicer and visual defaults** (authoring), **agentic authoring and Copilot** (AI), and **deprecations** (migration notes).

Documentation only: the repository has not exercised these features in a Fabric tenant.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability.

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| **Semantic views** (YAML definitions in a lakehouse; publishing creates a read-only Direct Lake on OneLake model) | **Public preview** | Lakehouses only; published metrics require DAX; generated model is read-only (no XMLA, no Desktop remote modeling, no ontology creation); inherits lakehouse permissions; no separate meter | [Semantic views (preview)](https://learn.microsoft.com/fabric/fundamentals/semantic-views-overview) |
| **AI auto-description / auto-summary for semantic models** | **Public preview** (What's new preview table "Create AI Auto-Description for Semantic Models"; the Learn article is titled "AI Auto-Summary for semantic models (preview)") | Needs Copilot prerequisites; surfaced in OneLake catalog explore. Naming differs between What's new and the article | [OneLake catalog: explore](https://learn.microsoft.com/fabric/governance/onelake-catalog-explore#create-ai-auto-summary-for-semantic-models-preview) |
| **Visual calculations** and **custom totals** | **GA** (custom totals May 2026; visual calculations for small multiples Sept 2026) | Earlier custom totals (March 2026) were preview | [Power BI monthly updates archive](https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive) |
| **Input slicer** | **GA** (February 2026; numeric column support GA May 2026) | | [Power BI monthly updates archive](https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive) |
| **Modern visual defaults, Design ribbon and theme formatting panes** | **GA** (August and September 2026) | Earlier March to July 2026 rows were preview; the later GA rows supersede them | [Power BI monthly updates archive](https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive) |
| **Power BI agentic experiences** (Power BI skills, Authoring MCP server, Desktop Bridge) | **GA** (September 2026; custom-visual skills GA October 2026) | The Skills for Fabric must be installed for report skills; the June 2026 agent-skills item was preview and is superseded | [Power BI agentic experiences](https://learn.microsoft.com/power-bi/developer/agentic/power-bi-agentic-overview) |
| **Remote Power BI Authoring MCP server** and **Microsoft 365 Copilot in Power BI** | **Public preview** (September 2026) | M365 Copilot in Power BI requires a Microsoft 365 Copilot license and an administrator-enabled entry point that is off by default | [Power BI monthly updates archive](https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive) |
| **Copilot within reports** | **GA** (remains supported) | **Standalone Power BI Copilot** (web, Teams, mobile) support is planned to end by the **end of January 2027** and **app-scoped Copilot** is scheduled for removal in **January 2027**; both are marked "Preview" retirement notices in the November 2026 update | [Power BI November 2026 update](https://learn.microsoft.com/power-bi/fundamentals/whats-new) |
| **Power BI Projects (PBIP) and PBIR default** | **GA** (September 2026) | See [TMDL and developer mode](tmdl-power-bi-developer-mode.md) | [PBIR format](https://learn.microsoft.com/power-bi/developer/projects/projects-report#pbir-format) |
| **Subscriptions for Power BI reports in org apps** | **Availability unconfirmed for the stage label.** The May 2026 update lists it as preview; the org apps article describes it without a stage label | Power BI reports only; **not** paginated reports, dashboards or scorecards. The **Export to Excel row limit** change is "coming soon" and not available | [Get started with org apps](https://learn.microsoft.com/power-bi/explore-reports/org-app-items) |
| **Power BI mobile app updates** | Mixed: contact details in Info drawer **GA**; mobile page indicator **rolling out, preview** | See the monthly archive | [Power BI monthly updates archive](https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive) |
| **ODBC to ADBC driver transition** | **GA** (What's new Sept 2026) | ADBC drivers are available to validate before they become the default; connector-level detail not re-fetched | [What's new in Fabric](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| **2026 Power BI deprecations** | **Deprecated / retired** | See the table below | [Power BI monthly updates archive](https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive) |

!!! warning "Sovereign clouds"
    Commercial documentation does not establish that any preview or GA feature above is available in GCC, GCC High or FedRAMP boundaries. See [Fabric for US Government](fabric-us-government.md). The GCC High article lists Copilot features for Power BI (report summaries, ask data questions, narrative visual, measure descriptions, DAX query view) as the only Copilot support.

### 2026 deprecations (migration notes)

| Item | Date | Status | Source |
|---|---|---|---|
| Scorecard **Hierarchies** and Heatmap view | Removed 2026-04-15 | **Retired** | [Hierarchies in scorecards](https://learn.microsoft.com/power-bi/create-reports/service-goals-get-started-hierarchies) |
| Legacy **Import Excel and CSV** experience in the Power BI service | Entry points removed 2026-05-31; existing models stop refreshing 2026-07-31 and stop loading 2026-08-31 | **Retired** | [February 2026 update](https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive) |
| **Simba Vertica ODBC driver** | Deprecation begins February 2026 | **Deprecated** (move to the Vertica ODBC driver) | [February 2026 update](https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive) |
| **Standalone and app-scoped Copilot** | By end of January 2027 | **Deprecated (retirement announced)** | [November 2026 update](https://learn.microsoft.com/power-bi/fundamentals/whats-new) |
| Power BI Q&A, SSRS Report Viewer Web Part, QuickBooks Online connector, built-in Netezza ODBC, old file picker, R/Python visuals in Embed for your customers | Various dates in 2026 | Listed in the capability matrix; **not re-verified in this pass**, check each date in the monthly update tables before quoting | [Power BI monthly updates archive](https://learn.microsoft.com/power-bi/fundamentals/desktop-latest-update-archive) |

## 🔐 Prerequisites and permissions

- **Semantic views:** lakehouse **Write** to author; Contributor or higher in the workspace to publish; lakehouse **Read** gives Read and Build on the generated model; querying also needs a OneLake security role or ReadAll.
- **Agentic authoring:** Skills for Fabric installed for report skills; remote report authoring supports browser validation without Desktop.
- **M365 Copilot in Power BI (preview):** Microsoft 365 Copilot license, admin-enabled entry point.

## 🧠 How it works

```mermaid
flowchart LR
    V[Semantic view YAML in lakehouse] -->|publish| M[Read-only Direct Lake on OneLake model]
    M --> R[Reports and Fabric data agents]
    M --> C[Composite models in Desktop]
    A[Agents + Power BI skills + Authoring MCP] -->|author| P[Semantic models and reports]
```

The view's YAML remains the source of truth; edit the YAML and publish again to change the model. Queries use the existing Direct Lake meters; the view files use OneLake storage.

## ⚙️ Configuration steps

1. **Semantic view:** create it in a lakehouse and publish it as documented in [Publish a semantic view](https://learn.microsoft.com/fabric/fundamentals/semantic-views-publish); find the generated model as a child of the lakehouse in the workspace and add it to a data agent through **Add data source**.
2. **Visual calculations and custom totals:** use the visual's Build pane (see the Learn visual calculations overview); keep governed logic as model measures or [DAX UDFs](dax-user-defined-functions.md).
3. **Agentic authoring:** follow [Power BI agentic experiences](https://learn.microsoft.com/power-bi/developer/agentic/power-bi-agentic-overview). No unofficial commands are given here.

## ⚠️ Limitations

- Semantic views: no public API publish with a third-party token; renaming or deleting a view and its generated model are not coordinated; the `Context` folder does not support OneLake security.
- Standalone Copilot retirement means demos should use Copilot within reports or the Fabric IQ and Microsoft 365 Copilot Chat replacement experiences named in the November 2026 update.

## 💰 Cost considerations

Semantic views add no separate meter. Copilot features consume Fabric capacity per the Copilot billing documentation. Preview features carry no SLA.

## 🧪 Hands-on walkthrough

[Semantic models, Direct Lake and reports walkthrough](../tutorials/capability-refresh/analytics/08-semantic-models-direct-lake-reports/README.md) and [notebook portability and authoring walkthrough](../tutorials/capability-refresh/analytics/03-notebook-portability-authoring/README.md) (created by later lanes; the links resolve once they exist).

## 🔗 Related pages

- [Direct Lake](direct-lake.md)
- [Composite Models](composite-models.md)
- [DAX User-Defined Functions](dax-user-defined-functions.md)
- [TMDL and Power BI Developer Mode](tmdl-power-bi-developer-mode.md)
- [Scorecards and Metrics](scorecards-metrics.md)
- [Roadmap watch list](roadmap-watchlist.md)
