---
hero: assets/heroes/features.svg
hero_alt: Fabric feature - T-SQL notebooks, Power Query in notebooks and the Synapse Spark migration assistant
type: feature
---
# 📓 Notebook and Spark Features - T-SQL, Power Query, Org Apps and Synapse Migration

<div align="center" markdown>

**Five Data Engineering Capabilities with Stage per Learn Article (Verified 2026-12-17)**

![Category](https://img.shields.io/badge/Category-Data_Engineering-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Documentation_Only-lightgrey?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-17` | **Version:** 1.0.0

---

## 🎯 Overview

This page covers five Data Engineering capabilities that no other page in this repository documents: T-SQL cells in notebooks, the `%%tsql` magic command in Python notebooks, notebooks embedded in Org apps, the NotebookUtils Power Query module, and the guided Spark migration from Azure Synapse. Related notebook and Spark pages are linked at the end.

Nothing here was run in a Fabric tenant. Every statement comes from the Microsoft Learn article named in the table, read on 2026-12-17.

## ✅ Availability and Verification (2026-12-17)

> The Status badge describes authoring progress only. Stages are quoted from the Learn article. Commercial documentation does not establish GCC, GCC High or FedRAMP availability.

| Capability | Stage | Date read | Official source | Restrictions |
|---|---|---|---|---|
| T-SQL notebooks (T-SQL as the cell language, against a warehouse or SQL analytics endpoint) | No stage stated | 2026-12-17 | [T-SQL support in Microsoft Fabric notebooks](https://learn.microsoft.com/fabric/data-engineering/author-tsql-notebook) | No parameter cell, no snapshot, no service principal or workspace identity authentication. Matrix row `analytics-spark-tsql-notebooks` is `ga` on the absence of a label |
| T-SQL magic command in Python notebooks | **Public preview** ("This feature is in preview") | 2026-12-17 | [Run T-SQL code in Fabric Python notebooks](https://learn.microsoft.com/fabric/data-engineering/tsql-magic-command-notebook) | Python notebooks only; read-only queries against a lakehouse SQL analytics endpoint |
| Notebooks in Org apps | **Public preview** ("This feature is in preview") | 2026-12-17 | [How to integrate notebooks with Org app](https://learn.microsoft.com/fabric/data-engineering/notebook-in-app) | The notebook is read-only in the app; viewer changes are not saved |
| NotebookUtils Power Query utilities | **Public preview** (title says preview; "Power Query in notebooks is in preview") | 2026-12-17 | [NotebookUtils Power Query utilities](https://learn.microsoft.com/fabric/data-engineering/notebookutils/notebookutils-power-query) | Reads only; 230 second query timeout (180 for gateway-backed) |
| Fabric Spark Migration Assistant for Azure Synapse (guided) | **Public preview** ("The guided migration workflow is currently in public preview") | 2026-12-17 | [Migrate Spark workloads from Azure Synapse Analytics to Microsoft Fabric](https://learn.microsoft.com/fabric/data-engineering/synapse-to-fabric-spark-migration-assistant) | No VNET-protected Synapse workspaces; configurations and custom libraries not migrated; Delta tables only |

The "no stage stated" row is recorded in the matrix as `ga` because the article has no preview label. Read that as an absence of a label, not as a GA statement from Microsoft. The T-SQL notebook article is a different feature from the preview `%%tsql` magic command, and the matrix keeps them as two rows.

The 2026 monthly feature summaries (headings in `validation/capability-matrix-walk-2026-12-17/monthly-headings.yaml`) agree with Learn where they mention these features: the November 2026 summary lists "Access data with Power Query in Fabric notebooks (Preview)". They have no heading for the other four, so Learn is the only source for those stages.

## 🧠 How it works

### T-SQL notebooks

Create a notebook from the workspace New item panel, or from a warehouse editor with New SQL query, then New T-SQL query notebook. T-SQL becomes the default cell language. Add warehouses or SQL analytics endpoints from the current workspace with Data sources, then Warehouses. One of them is the primary, and it runs the code and serves as the default for three-part names.

- Each code cell, and each run of selected lines, executes in its own session, so variables do not carry from one cell to the next.
- Cross-warehouse queries use three-part naming (warehouse, schema, table).
- Save as table (CTAS) and Save as view work on selected query text. A view is always created in the primary warehouse because Create View does not accept three-part names.
- The Recent Run view has a T-SQL tab that keeps 30 days of history; entries can take up to 15 minutes to appear, and query text is shown up to 8,000 characters.
- Charting, co-authoring, scheduling and pipeline triggers work as in other notebooks. When you run all cells in a mixed-language notebook, a dialog lets you skip the non-T-SQL cells.

### T-SQL magic in Python notebooks

In a Python notebook, start a cell with `%%tsql`. The parameters are `-artifact` (item name), `-type` (`Warehouse`, `SQLDatabase` or `Lakehouse`), `-bind` (a Python variable that receives the result) and an optional `-workspace` for another workspace. With no `-artifact` and `-type`, the notebook's default warehouse is used.

For one-line use, run `%%tsql ... -session` once to set up the connection, then `df = %tsql SELECT ...`. Running `%tsql` without that setup raises `SQLMagicContextInitializationException`. Python variables go into the query as `{count}`. Warehouses and SQL databases accept full DML and DDL; the lakehouse SQL analytics endpoint accepts read-only queries.

### Notebooks in Org apps

Create an Org app item in the workspace, add the notebook through Add workspace content, preview the app, close the preview and save. In the app the notebook is read-only, but widgets such as the DataFrame preview, built-in charts and Plotly output stay interactive. A viewer's changes reset when the page refreshes. Share the app link to give others access.

### NotebookUtils Power Query

`notebookutils.powerquery.executeQuery(query_name, script, connections=None)` runs a Power Query M script and returns a PySpark DataFrame for one query name, or a `QueryResults` container when you pass a list of names. Pass existing Fabric connection names or IDs in `connections`; gateway-backed connections cover on-premises sources that Fabric compute cannot reach. A multi-query script must start with `section` and define each query as `shared`. `notebookutils.powerquery.help()` prints the module help.

### Synapse Spark migration assistant

In the target workspace choose Migrate, then Data engineering items, name the migration, pick the Synapse source workspace by subscription and the target Fabric workspace, and optionally a data gateway connection. The workflow copies Spark pools (to Fabric pools and environments), notebooks, Spark job definitions and lake databases, and produces a migration report that is also reachable from the Monitoring hub. Lake databases become schemas (the default Synapse database maps to `dbo`), and managed Delta tables are migrated as OneLake catalog shortcuts. Data itself is not moved. Without a gateway connection, databases are not migrated.

## ⚠️ Limitations

- T-SQL notebooks: parameter cells are not supported, so pipeline and scheduler parameters cannot reach T-SQL code; the monitor URL inside a pipeline run, the snapshot feature, service principal authentication and workspace identity are not supported.
- Notebooks in Org apps: preview; no saved viewer state.
- NotebookUtils Power Query: no write-back; query names up to 80 characters; the M document up to 512 KiB; up to 100 connections.
- Synapse migration: workspaces under a virtual network cannot be migrated; Spark configurations, custom libraries and custom executor settings are not migrated; non-Delta table formats are not supported.

## 🔗 Related pages

- [Notebook Resources and Environments](notebook-resources-environments.md)
- [Notebook agentic tooling](notebook-agentic-tooling.md)
- [Spark compute and drivers](spark-compute-and-drivers.md)
- [Spark Environments and Job Definitions](spark-environments-job-definitions.md)
- [Spark Job Definitions Deep Dive](spark-job-definitions-deep-dive.md)

## 📚 References

| Topic | Source | Date read |
|---|---|---|
| T-SQL notebooks | [author-tsql-notebook](https://learn.microsoft.com/fabric/data-engineering/author-tsql-notebook) | 2026-12-17 |
| T-SQL magic command | [tsql-magic-command-notebook](https://learn.microsoft.com/fabric/data-engineering/tsql-magic-command-notebook) | 2026-12-17 |
| Notebooks in Org apps | [notebook-in-app](https://learn.microsoft.com/fabric/data-engineering/notebook-in-app) | 2026-12-17 |
| NotebookUtils Power Query | [notebookutils-power-query](https://learn.microsoft.com/fabric/data-engineering/notebookutils/notebookutils-power-query) | 2026-12-17 |
| Synapse Spark migration assistant | [synapse-to-fabric-spark-migration-assistant](https://learn.microsoft.com/fabric/data-engineering/synapse-to-fabric-spark-migration-assistant) | 2026-12-17 |
