---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Notebook Agentic Tooling and the Data Engineering Agent
type: feature
---
# 🤖 Notebook Agentic Tooling — Notebook Toolkit, Copilot Completion and the Data Engineering Agent

<div align="center" markdown>

**Coding Agents, Inline Completion and Autonomous Data Engineering Tasks in Fabric (All Preview, Verified 2026-12-04)**

![Category](https://img.shields.io/badge/Category-Data_Engineering-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-17` | **Version:** 1.1.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## 🎯 Overview

Three preview capabilities let AI agents work with Fabric notebooks and lakehouses. They differ in who drives and where the work runs:

| Capability | Who drives | Where code runs |
|---|---|---|
| **Fabric notebook toolkit (FNTK)** | A coding agent in your terminal (GitHub Copilot CLI, Claude Code or Codex) or you, through a CLI | Notebook and Spark compute stay in Fabric; the toolkit runs locally |
| **Copilot inline code completion** | You, typing in a notebook cell | Suggestions appear as you type (Python) |
| **Fabric data engineering agent (Project Osmos)** | An autonomous, persistent task started from a CLI | Fabric Spark and OneLake; keeps running after the client disconnects |

Documentation only: the repository has not run any of these against a tenant, and none should be demoed against production data. Costs and sandbox scope must be approved before any live run.

## ✅ Availability (verified 2026-12-04)

The "Status" badge above is the page-authoring status, not product availability.

| Capability | Availability | Restrictions | Official source (verified 2026-12-04) |
|---|---|---|---|
| **Fabric notebook toolkit** | **Public preview** ("currently in preview"; the PyPI package `fabric-notebook-toolkit` is a **public alpha release**) | Needs Python 3.10 to 3.13, Azure CLI and Fabric CLI, signed in with the same account and tenant; a development notebook and capacity | [Fabric notebook toolkit](https://learn.microsoft.com/fabric/data-engineering/fabric-notebook-toolkit) |
| **Copilot inline code completion** | **Public preview** | Python only; context is previous cells and lakehouse schemas; dynamically created Spark tables are not recognised in real time; consumes **more capacity units** | [Develop, execute and manage notebooks](https://learn.microsoft.com/fabric/data-engineering/author-execute-notebook#copilot-inline-code-completion-preview) |
| **Copilot chat pane for Data Engineering and Data Science**, and **Fix with Copilot** | **Public preview** (article title "(preview)"; Fix with Copilot labelled preview) | Notebooks only; the Copilot chat pane does not work when the tenant uses Private Link | [Copilot chat pane (preview)](https://learn.microsoft.com/fabric/data-engineering/copilot-notebooks-chat-pane) |
| **Notebook debug in vscode.dev** | **Public preview** per What's new; **feature article not retrieved**, so no restrictions are stated here | Do not describe behaviour beyond the What's new entry | [What's new](https://learn.microsoft.com/fabric/fundamentals/whats-new) |
| **Fabric data engineering agent (Project Osmos)** | **Public preview** ("not intended for production use, aren't subject to service-level agreements, and might be available only in selected regions") | Runs against lakehouse resources you are authorized to access; operating settings (permissions, write safety, rerun behaviour, schema evolution) are reviewed before execution; anyone with access to the lakehouse can see task progress | [Data engineering agent overview](https://learn.microsoft.com/fabric/data-engineering/data-engineering-agent-overview) |

!!! warning "Sovereign clouds"
    Commercial documentation does not establish availability of any capability above in GCC, GCC High or FedRAMP boundaries. The GCC High article lists only limited Copilot support (Power BI and Dataflow Gen2). See [Fabric for US Government](fabric-us-government.md).

## ✅ Availability and Verification (2026-12-17)

> The row below was read on 2026-12-17. The table above (verified 2026-12-04) was not re-read in this pass and keeps its dates.

| Capability | Stage | Date read | Official source | Restrictions |
|---|---|---|---|---|
| Fabric Data Engineering VS Code extension (local mode, VFS mode) | No stage stated | 2026-12-17 | [Get started with the Fabric Data Engineering VS Code extension](https://learn.microsoft.com/fabric/data-engineering/setup-vs-code-extension) | Needs VS Code and the Jupyter extension. The Docker and VS Code for the web articles were read as Learn search excerpts only, and also state no stage. Matrix row `analytics-spark-vscode-extension` is `ga` on the absence of a label |

The extension is the editor-side companion to the preview tooling on this page. The matrix records it as `ga` only because its articles have no preview label; read that as an absence of a label, not a GA statement. The February 2026 feature summary lists "Fabric VS Code extension for browsing, editing item definitions, and MCP support" and the September 2026 summary lists a notebook toolkit entry marked preview; neither heading states a stage for the extension itself.

### What the extension does

It works on workspaces, notebooks, Spark job definitions, environments and lakehouses. Sign in with the `Fabric Data Engineering: Sign In` command; if the account has several tenants, one is picked and you switch from the status bar.

- Local mode: pick a workspace in the side bar, download an item to a local work folder (set with `Fabric Data Engineering: Set Local Work Folder`), edit it, and sync back. Notebooks run on remote Spark compute.
- VFS mode: open the workspace as a remote file system (Open a Remote Window, then Open Fabric Data Engineering Workspaces) and edit items in place, with several workspaces in one VS Code window.
- Docker: Microsoft publishes a dev container image with the JDK, Conda and the Jupyter extension, so the Java prerequisite is already met.
- VS Code for the web: the notebook page has an Open in VS Code (Web) button; the extension is installed and activated there, and edits apply to the workspace immediately.

## 🔐 Prerequisites and permissions

- A Fabric workspace and capacity; permission to open and run the target notebook and to read any lakehouse data it touches.
- Copilot features need the Copilot tenant settings described in [AI Copilot configuration](ai-copilot-configuration.md).
- The toolkit and the data engineering agent need a supported command-line client; follow your organisation's policy before sharing notebook content, results or logs with an agent provider.

## 🧠 How it works

```mermaid
flowchart LR
    U[You] --> A[Coding agent CLI]
    A -->|fntk commands| T[Fabric notebook toolkit - local]
    T -->|session, run, logs| N[Fabric notebook + Spark in the cloud]
    U2[You] -->|Project outcome| O[Project Osmos task]
    O -->|plans, runs, validates| L[Lakehouse + Fabric Spark]
```

## ⚙️ Configuration steps

**Notebook toolkit** (steps from the official article; start with a development notebook):

```bash
python -m pip install fabric-notebook-toolkit
python -m pip install ms-fabric-cli
az login
fab auth login
fntk discover whoami --json
fntk init
```

Then discover the workspace and notebook (`fntk discover list-workspaces --json`, `fntk discover list-notebooks --workspace-id <workspace-id> --json`) and give the agent a read-only prompt first. `fntk code run --workspace-id <workspace-id> --artifact-id <notebook-id> --code "print('hello from Fabric')" --json` runs code in the remote session. Stopping the local server does not cancel remote Spark jobs; end sessions explicitly. Source: [notebook toolkit](https://learn.microsoft.com/fabric/data-engineering/fabric-notebook-toolkit).

**Copilot inline completion:** use the toggle at the bottom of the notebook; press Tab to accept a suggestion.

**Data engineering agent:** follow [Get started with Project Osmos](https://learn.microsoft.com/fabric/data-engineering/data-engineering-agent-get-started): enter a Project outcome and the lakehouse URL from a supported CLI, review the operating settings, then monitor the task in the CLI or the lakehouse task view. No commands beyond the official article are given here.

## ⚠️ Limitations

- All three are preview with no SLA; commands that edit cells or run code can change Fabric items and data.
- The toolkit and Project Osmos are different: use the toolkit for interactive edit-run-debug, and Osmos for outcome-oriented end-to-end tasks. Osmos is not for quick queries or Power BI report changes.
- Inline completion does not see Spark tables created at runtime.

## 💰 Cost considerations

Inline completion consumes additional capacity units. Osmos tasks run Spark and write Delta tables, so they consume capacity; approve cost and scope before any run. The toolkit itself runs locally but the notebook sessions it starts consume Spark capacity.

## 🧪 Hands-on walkthrough

[Notebook portability and authoring walkthrough](../tutorials/capability-refresh/analytics/03-notebook-portability-authoring/README.md) (created by a later lane; the link resolves once it exists). Any live run must be approved first.

## 🔗 Related pages

- [Spark compute and drivers](spark-compute-and-drivers.md)
- [Notebook Resources and Environments](notebook-resources-environments.md)
- [AI Copilot configuration](ai-copilot-configuration.md)
- [Fabric MCP](fabric-mcp.md)
