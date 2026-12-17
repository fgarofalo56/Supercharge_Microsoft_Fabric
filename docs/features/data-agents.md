---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Fabric Data Agents - Conversational AI for Enterprise Data
type: feature
---
# 🤖 Fabric Data Agents - Conversational AI for Enterprise Data

<div align="center" markdown>

**Build Customizable Q&A Systems Over Your Fabric Data**

![Category](https://img.shields.io/badge/Category-AI_Agents-purple?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-17` | **Version:** 1.0.0

---

## ✅ Availability and Verification (2026-12-17)

> The **Status** badge describes authoring progress only. Stage labels below were verified **2026-12-17** on Microsoft Learn, where each linked article was read on that date. **Conflict note:** the "Release status of AI and Copilot experiences in Fabric" page still lists data agent, AI functions and AI services as Preview, while the [data agent concepts](https://learn.microsoft.com/fabric/data-science/concept-data-agent) article states the data agent is generally available. This page follows the specific article. Commercial documentation does not establish GCC or FedRAMP availability.

| Capability | Stage | Official source | Restrictions |
|---|---|---|---|
| Data agent core (lakehouse, warehouse, semantic model, KQL database, mirrored database, ontology; Microsoft Graph) | **GA** | [Concepts](https://learn.microsoft.com/fabric/data-science/concept-data-agent) | F2+ or P1+; cross-geo AI settings; up to 5 data sources; 100 example queries per source; 25 rows x 25 columns; English only; read-only; same-region capacities |
| ALM: diagnostics, Git integration, deployment pipelines | **GA** (documented in the same article) | same | Publish to production from the production workspace |
| Data agent as MCP server (tasks) | **GA** (September 2026) | [Data agent MCP server](https://learn.microsoft.com/fabric/data-science/data-agent-mcp-server) | Published agent required; no dynamic client registration |
| Data agent visualizations | **GA** (September 2026) | [Visual responses](https://learn.microsoft.com/fabric/data-science/data-agent-visuals) | Fabric experience only; 200 rows charted |
| Copilot Studio integration | **GA** (August 2026) | [Add as a tool](https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-copilot-studio-tool) | The older "Consume ... Copilot Studio (preview)" page is stale; Microsoft 365 Copilot licence |
| Microsoft 365 Copilot consumption | See Learn page | [Consume in Microsoft 365 Copilot](https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-365-copilot) | Feedback in M365 Copilot is preview |
| Microsoft Foundry Agent Service integration (earlier Fabric tool) | **Deprecated**; not supported from 2026-11-06 | [Foundry](https://learn.microsoft.com/fabric/data-science/data-agent-foundry) | Replaced by the Fabric IQ (OneLake Catalog) tool; migrate as described in [Microsoft Foundry integration](#microsoft-foundry-integration) |
| Python SDK and evaluation | Public preview | [SDK](https://learn.microsoft.com/fabric/data-science/fabric-data-agent-sdk) | Management plane only |
| Service principal authentication | Public preview | [Service principal](https://learn.microsoft.com/fabric/data-science/data-agent-service-principal) | Not supported for KQL-backed agents |
| Standard runtime (default): NL2SQL, schema object descriptions, topics for SQL sources, advanced DAX generation | **GA** per the runtime article; see the topics conflict below | [Runtime](https://learn.microsoft.com/fabric/data-science/data-agent-runtime) | Topics for SQL sources only |
| Preview runtime: SQL templates, datetime awareness, improved ontology joins, 1,000 rows | Public preview | [Runtime](https://learn.microsoft.com/fabric/data-science/data-agent-runtime) | Opt in per agent; published agents keep the runtime they were published with |
| Graph (NL2GQL) and Eventhouse functions, materialized views, shortcuts as sources | Public preview | [Graph overview](https://learn.microsoft.com/fabric/graph/overview) | See [Graph in Fabric](graph-in-fabric.md) |
| Purview protections for agents (risk discovery, DSPM, Insider Risk) | Public preview | [Purview and Fabric](https://learn.microsoft.com/fabric/governance/microsoft-purview-fabric) | Preview terms |
| Fabric CLI (`fab`) used for scripted ALM | **GA** | [Fabric CLI](https://learn.microsoft.com/rest/api/fabric/articles/fabric-command-line-interface) | Python 3.10+; user, service principal or managed identity login |

Hands-on walkthrough: [Data agents and operations agent](../tutorials/capability-refresh/intelligence/05-data-agents-operations-agent/README.md) (created by the tutorial lanes). Related: [Data agent API](data-agent-api.md), [Operations agent](operations-agent.md), [Fabric MCP](fabric-mcp.md).

### Capabilities read on 2026-12-17

Each row below was read on Microsoft Learn on 2026-12-17. The matrix column shows whether `docs/validation/fabric-capability-coverage.yaml` carries the same stage.

| Matrix row | Stage on Learn | Date read | Learn article | Matrix agrees |
|---|---|---|---|---|
| `intel-data-agent-foundry-service` | Deprecated; "Starting November 6, 2026, it won't be supported" (title still says preview) | 2026-12-17 | [data-agent-foundry](https://learn.microsoft.com/fabric/data-science/data-agent-foundry) | Yes (deprecated) |
| `intel-data-agent-foundry-fabric-iq-tool` | Preview (title and article carry preview) | 2026-12-17 | [data-agent-foundry-fabric-iq](https://learn.microsoft.com/fabric/data-science/data-agent-foundry-fabric-iq) | Yes (public-preview) |
| `intel-data-agent-azure-ai-search-source` | Preview ("This feature is in preview") | 2026-12-17 | [data-agent-ai-search-index](https://learn.microsoft.com/fabric/data-science/data-agent-ai-search-index) | Yes (public-preview) |
| `intel-data-agent-semantic-model-config-templates` | Source configuration, example queries and query templates are preview; advanced DAX generation is GA on the standard runtime | 2026-12-17 | [data-agent-semantic-model-sources](https://learn.microsoft.com/fabric/data-science/data-agent-semantic-model-sources) | Yes (public-preview for the configuration and templates) |
| `intel-data-agent-agent-365-observability` | No stage stated; the article says the tenant setting applies to supported agents that are "generally available or in preview" | 2026-12-17 | [fabric-data-agent-agent-365-observability](https://learn.microsoft.com/fabric/data-science/fabric-data-agent-agent-365-observability) | Row says ga, which rests on the missing label only |
| `intel-data-agent-build-with-ai-and-authoring-skill` | Build agent with AI is preview; the context authoring skill article states no stage | 2026-12-17 | [data-agent-creator-agent-overview](https://learn.microsoft.com/fabric/data-science/data-agent-creator-agent-overview), [data-agent-context-authoring-skill](https://learn.microsoft.com/fabric/data-science/data-agent-context-authoring-skill) | Yes (public-preview) |
| `intel-data-agent-copilot-user-feedback` | Preview | 2026-12-17 | [data-agent-microsoft-copilot-feedback](https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-copilot-feedback) | Yes (public-preview) |
| `intel-data-agent-runtime-standard-and-preview` | Standard runtime GA; preview runtime holds the preview features | 2026-12-17 | [data-agent-runtime](https://learn.microsoft.com/fabric/data-science/data-agent-runtime) | The row is one public-preview row for both runtimes, so only the preview half matches |
| `intel-data-agent-code-interpreter` | Preview | 2026-12-17 | [data-agent-code-interpreter](https://learn.microsoft.com/fabric/data-science/data-agent-code-interpreter) | Yes (public-preview) |

### Runtime stages: Learn and the Fabric blog differ on topics

The runtime article says NL2SQL, schema object descriptions and topics are generally available on the standard runtime, and that advanced DAX generation for semantic models is GA there. The Fabric blog monthly summaries (read for the 2026-12-17 matrix walk) say "Advanced NL2SQL in Data Agents" went GA in November and "Advanced DAX in data agents" went GA in November, which agrees with Learn. The same blog headings list topics as preview: "Scale Business Context with Topics in Fabric Data Agents (Preview)" in September and "Add multiple topics for SQL sources in Data Agents (Preview)" in November. This page cannot settle that difference. Treat topics as GA on the standard runtime per Learn, and check the Learn runtime article before relying on multiple topics for SQL sources. For semantic model sources Learn says topics are not yet available.

### Foundry, AI Search and semantic model sources

The Foundry route is covered in [Microsoft Foundry integration](#microsoft-foundry-integration). Two source-side items are preview:

- Azure AI Search index as an unstructured source: add it from the Data tab with the search service resource URL. Turn on role-based access on the search service and index, and give the user the Search Index Data Contributor and Search Index Data Reader roles. The agent passes the asking user's identity to the index. Citations show only when the index has one of the fields `url`, `sourceUrl`, `filePath`, `path` or `folderPath`. Retrieval is set to 3 to 20 documents per query. Ontology, graph and unstructured sources are outside Build agent with AI.
- Semantic model source configuration: tables and columns, a source description, data source instructions (up to 15,000 characters), example queries and query templates. Write permission on the semantic model is required at first, and hidden columns cannot be selected. Importing from Prep data for AI overwrites the agent's configuration for that model, does not carry over verified answers and switches the agent off the model's Prep for AI settings. Instance value indexing needs the model's Q&A setting, and Learn notes Q&A retires in December 2026 with a replacement setting to follow.

### Observability, feedback and authoring tools

- Agent 365 observability: a Fabric administrator turns on "Enable sending observability data from Fabric agents to Agent 365". At least one user in the tenant needs a Microsoft 365 E7 or Agent 365 license assigned, and viewing records needs access to Purview Audit and Defender advanced hunting. Only newly created data agents are supported at first, and graph and ontology tool executions are not covered. Records are `InvokeAgent` and `ExecuteToolBySDK`, retained 30 days in Agent 365. Data can be processed outside the capacity's region.
- User feedback in Microsoft Copilot: a Microsoft 365 administrator turns on Agent feedback sharing for the agent, and the creator publishes the agent to Microsoft Copilot again. Creators with write permission read ratings and comments in a notebook with `FabricDataAgentManagement(...).list_feedback()` from the `fabric-data-agent-sdk` package. Downloading attachments needs `allow_download_without_sensitivity_label=True`.
- Build agent with AI: a creator assistant for SQL, Eventhouse and semantic model sources that explores schema and query history and drafts agent instructions, data source instructions, descriptions and example queries. Accepting a suggestion replaces the existing configuration block during the preview.
- Context authoring skill: part of Skills for Fabric, used from an AI coding assistant to draft schema object descriptions, topics and query templates for SQL sources and semantic models. It does not cover graph, ontology, Eventhouse or AI Search sources.
- Code interpreter: add it from the Tools tab (Add code interpreter) or with the SDK setting `codeInterpreterEnabled`. The agent writes and runs sandboxed Python over retrieved data, and the run steps show the code. It needs F2 or higher, or P1 or higher with Fabric enabled. You cannot add instructions to the tool itself, only agent-level instructions that shape when it is called. In an existing chat you may need to clear the thread first.

### Standard and preview runtimes

The standard runtime is the default for new agents and changes infrequently. The preview runtime receives updates first: SQL templates, improved datetime awareness, improved cross-source joins for ontology sources and up to 1,000 rows per query result. Enable the preview runtime in the agent settings or with the SDK (`update_configuration(enable_preview_features=True)`). A published agent stays on the runtime it was published with until it is republished. Model upgrades apply to both runtimes alike.

---

## 🎯 Overview

Fabric Data Agents are configurable, conversational Q&A systems built on generative AI that enable users to ask plain English questions about data stored in Microsoft Fabric OneLake and receive structured, data-driven answers. Data agents transform complex data operations into natural-language interactions, making enterprise insights accessible to users regardless of their technical expertise in SQL, DAX, or KQL.

Unlike the built-in Fabric Copilot features that come preconfigured and assist with tasks within the Fabric workspace, data agents are standalone artifacts that you can highly customize with domain-specific instructions, example queries, and contextual guidance. This customization produces more deterministic, accurate, and organization-aligned responses.

### Key Capabilities

| Capability | Description |
|-----------|-------------|
| **Conversational Q&A** | Users ask questions in plain English and receive structured answers with tables, summaries, and insights |
| **Customizable Instructions** | Add up to 15,000 characters of agent-level and data-source-level instructions to guide response behavior |
| **Example Queries (Few-Shot)** | Provide sample question-query pairs that teach the agent domain-specific patterns and business logic |
| **Multi-Source Querying** | Query across up to five data sources: Lakehouses, Warehouses, Semantic Models, KQL Databases, and Ontologies |
| **Cross-Platform Deployment** | Publish to Microsoft Copilot Studio, Microsoft 365 Copilot, Teams, and Microsoft Foundry (through the Fabric IQ tool) |
| **Read-Only Security** | Strictly enforces read-only data connections with full RLS, CLS, and Purview governance |
| **Programmatic SDK** | Create, manage, evaluate, and consume agents programmatically via the Python SDK |

### Data Agents vs Copilot

Understanding when to use a Data Agent versus the built-in Fabric Copilot is critical for choosing the right tool:

| Dimension | Fabric Copilot | Fabric Data Agent |
|-----------|---------------|-------------------|
| **Configuration** | Pre-configured, no customization | Highly configurable with instructions and examples |
| **Scope** | Assists within Fabric UI (notebooks, warehouses) | Standalone artifact for cross-source Q&A |
| **Deployment** | Embedded in Fabric workspace | Publishable to Teams, Copilot Studio, M365 Copilot |
| **Customization** | None | Agent instructions, data source instructions, few-shot examples |
| **External Access** | Fabric workspace only | External systems, multi-agent runtimes, custom apps |
| **Use Case** | Code generation, report building | Domain-specific data Q&A for business users |

### Data Agent in the Fabric Ecosystem

```mermaid
flowchart TB
    subgraph Users["👤 Consumers"]
        BA["Business Analysts"]
        CO["Compliance Officers"]
        EX["Executives"]
        FM["Floor Managers"]
    end

    subgraph Channels["🔌 Channels"]
        TEAMS["Microsoft Teams"]
        CS["Copilot Studio"]
        M365["M365 Copilot"]
        FOUNDRY["Microsoft Foundry"]
    end

    subgraph Agent["🤖 Fabric Data Agent"]
        INST["Instructions & Examples"]
        NLP["Question Processing"]
        TOOLS["Tool Selection<br/>NL2SQL / NL2DAX / NL2KQL"]
        EXEC["Query Execution"]
    end

    subgraph Data["💾 Data Sources"]
        LH["🏠 Lakehouse<br/>Delta Tables"]
        WH["🏢 Warehouse<br/>SQL Tables"]
        SM["📊 Semantic Model<br/>Measures & Dims"]
        KQL["⚡ KQL Database<br/>Time-Series"]
    end

    Users --> Channels --> Agent
    NLP --> TOOLS --> EXEC
    EXEC --> Data
    Data --> Agent --> Channels --> Users

    style Agent fill:#6C3483,stroke:#4A235A,color:#fff
    style Data fill:#2471A3,stroke:#1A5276,color:#fff
    style Users fill:#27AE60,stroke:#1E8449,color:#fff
    style Channels fill:#E67E22,stroke:#CA6F1E,color:#fff
```

---

## 🏗️ Architecture

Fabric Data Agents use the Azure OpenAI Assistant APIs as their underlying agent framework. The agent processes user questions through multiple layers: parsing and validation, data source identification, tool invocation, query generation, validation, execution, and response formatting.

### Processing Pipeline

```mermaid
flowchart LR
    subgraph Input["📝 User Input"]
        Q["Natural Language<br/>Question"]
    end

    subgraph Parsing["🔍 Parsing & Validation"]
        SEC["Security Check<br/>RAI Policy"]
        PERM["Permission<br/>Enforcement"]
        PARSE["Question<br/>Rephrasing"]
    end

    subgraph Routing["🧭 Source Routing"]
        SRC["Data Source<br/>Identification"]
        INST["Agent Instructions<br/>Evaluation"]
    end

    subgraph Generation["⚙️ Query Generation"]
        NL2SQL["NL2SQL<br/>(Lakehouse/Warehouse)"]
        NL2DAX["NL2DAX<br/>(Semantic Model)"]
        NL2KQL["NL2KQL<br/>(KQL Database)"]
    end

    subgraph Output["📊 Response"]
        VAL["Query Validation"]
        EXEC["Execution"]
        FMT["Response Formatting"]
    end

    Input --> Parsing --> Routing --> Generation --> Output

    style Parsing fill:#C0392B,stroke:#922B21,color:#fff
    style Routing fill:#6C3483,stroke:#4A235A,color:#fff
    style Generation fill:#2471A3,stroke:#1A5276,color:#fff
    style Output fill:#27AE60,stroke:#1E8449,color:#fff
```

### Processing Steps

1. **Question Parsing and Validation** -- The agent processes the user question through Azure OpenAI Assistant APIs, verifying compliance with security protocols, responsible AI policies, and user permissions. Microsoft Purview governance controls including DLP and access restriction policies are enforced at this stage.

2. **Permission Enforcement** -- The agent uses the requesting user's credentials to enforce least-privilege access, ensuring each interaction only reaches data the user is authorized to view. Guardrails constrain tool invocation and outputs to scoped data sources.

3. **Data Source Identification** -- Using the schema of available data sources (accessed via the user's credentials), the agent evaluates the question against all configured sources and any developer-provided instructions to determine the most relevant data source.

4. **Tool Invocation and Query Generation** -- The agent invokes the appropriate tool based on the identified data source: NL2SQL for relational databases, NL2DAX for Power BI semantic models, or NL2KQL for KQL databases. User-defined KQL functions are supported when available.

5. **Query Validation** -- The generated query is verified for syntactic correctness and adherence to security and RAI policies before execution.

6. **Execution and Response** -- The validated query executes against the chosen data source, and results are formatted into human-readable tables, summaries, or key insights.

### Governance Intent Layers

When configuring a data agent, multiple layers of intent influence behavior, listed from highest to lowest precedence:

| Precedence | Layer | Description |
|-----------|-------|-------------|
| **1 (Highest)** | Organizational Intent | Tenant-wide policies and compliance requirements set by administrators |
| **2** | Role-Based Intent | Workspace governance settings and permission boundaries |
| **3** | Developer Intent | Custom instructions, example queries, and data source configurations |
| **4 (Lowest)** | User Intent | Questions and prompts submitted by end users |

> 📝 **Note**: Higher-precedence layers always override lower ones. Organizational policies and workspace governance settings override developer instructions and user prompts, ensuring the agent operates within approved boundaries regardless of configuration or prompting.

### Microsoft Foundry integration

Fabric data agents can be called from agents built in Microsoft Foundry, so that an external orchestrator handles the workflow while the data agent handles read-only, governed data access. Two methods exist, and only one of them is current. The Learn article read on 2026-12-17 for the earlier method says: "This integration is retiring and replaced by the Fabric IQ (OneLake Catalog) tool. Starting November 6, 2026, it won't be supported." That date has passed, so Foundry agents that still use the Microsoft Fabric tool against a data agent are on an unsupported path ([Learn](https://learn.microsoft.com/fabric/data-science/data-agent-foundry)). The article title still ends in "(preview)", which is a leftover label and does not describe the stage.

```mermaid
flowchart TB
    subgraph Foundry["🔷 Microsoft Foundry"]
        ORCH["Orchestrator Agent"]
        FA1["Analysis Agent"]
        FA2["Report Agent"]
    end

    subgraph Fabric["🟣 Fabric Data Agent"]
        DA["Data Agent<br/>(Fabric IQ tool, MCP endpoint)"]
        DS["Data Sources<br/>OneLake"]
    end

    ORCH -->|"Route data query"| DA
    DA --> DS
    DS -->|"Structured results"| DA
    DA -->|"Return insights"| ORCH
    ORCH --> FA1
    ORCH --> FA2

    style Foundry fill:#2471A3,stroke:#1A5276,color:#fff
    style Fabric fill:#6C3483,stroke:#4A235A,color:#fff
```

#### Migrating to the Fabric IQ tool

Learn tells owners of existing Foundry agents to migrate before the retirement date, using the steps in [Consume Fabric data agent from Microsoft Foundry via Fabric IQ](https://learn.microsoft.com/fabric/data-science/data-agent-foundry-fabric-iq), which Learn labels preview. The changes it describes:

1. Publish the data agent. Only published agents that you can access show up in the OneLake Catalog.
2. In the Foundry agent, open Tools, choose Browse all tools, select Fabric IQ (OneLake Catalog), filter the catalog by type Data agent and add the agent. No workspace ID or artifact ID lookup is needed in the portal.
3. Repeat for each further data agent. One Foundry agent can call several, where the earlier method allowed one.
4. Write instructions that name each data agent and say which questions it should handle, then save the Foundry agent. Unsaved changes are not kept.
5. In code (Python, C#, JavaScript or REST; the Java SDK does not support Fabric IQ), pass the data agent's MCP endpoint as `server_url`, in the form `https://{host}/v1/mcp/workspaces/{workspaceId}/dataagents/{dataAgentId}/agent`, plus the resource ID of a Fabric IQ project connection as `project_connection_id`. Create that connection in the Foundry portal first.

Requests run as the signed-in user through delegated authentication, so Fabric applies that user's permissions. Roles in Foundry: Foundry User to build and test an agent, Foundry Project Manager to create the Fabric IQ connection. The data agent and the Foundry agent must be in the same tenant, and responses can leave the Fabric compliance boundary or region. For long-running questions, Learn suggests a model that supports background mode. The retired `FabricTool` code sample that this page used to show has been removed.

> ⚠️ **Warning**: Through Foundry the data agent runs with the end user's identity. Service principal authentication for calling a published data agent directly is **public preview** (see [Service principal authentication](https://learn.microsoft.com/fabric/data-science/data-agent-service-principal)); it needs the "Service principals can use Fabric APIs" tenant setting, workspace Member or Contributor access plus read access on every data source, and is not yet supported for agents connected to a KQL database. Managed identities are not supported.

---

## ⚙️ Setup and Configuration

### Prerequisites

| Requirement | Details |
|------------|---------|
| **Fabric Capacity** | F2 or higher (paid), or Power BI Premium per capacity (P1+) |
| **Tenant Settings** | Data agent tenant settings enabled, including Copilot capacity designation |
| **Cross-Geo AI** | Cross-geo processing for AI enabled; Cross-geo storing for AI enabled |
| **Data Sources** | At least one Lakehouse, Warehouse, Semantic Model, KQL Database, or Ontology with data |
| **XMLA Endpoints** | Enabled (required for Power BI semantic model data sources) |
| **Permissions** | Read permission on semantic models (Build/Member not required for agent interaction) |

### Step 1: Enable Tenant Settings

Navigate to the Fabric Admin Portal and configure the data agent tenant settings:

```
Admin Portal → Tenant Settings → Data Agent
  ├── Fabric data agent → Enabled
  ├── Capacities can be designated as Fabric Copilot capacities → Enabled
  ├── Cross-geo processing for AI → Enabled (configure per compliance policy)
  ├── Cross-geo storing for AI → Enabled (configure per compliance policy)
  └── Power BI semantic models via XMLA endpoints → Enabled
```

> 📝 **Note**: For federal workloads, ensure cross-geo settings align with FedRAMP data residency requirements. Consider restricting cross-geo processing to US regions only for compliance-sensitive data sources.

### Step 2: Create a Data Agent

Create a new data agent artifact in your Fabric workspace:

```
Workspace → + New → Data Agent
  Name: da-casino-compliance
  Description: Conversational Q&A for casino gaming compliance,
               slot performance, and player analytics
```

### Step 3: Select Data Sources

Add up to five data sources in any combination. For each source, select the specific tables the agent should access:

```
Explorer Pane → Add Data Source
  ├── lh_gold (Lakehouse)
  │   ├── ☑ gold_slot_performance
  │   ├── ☑ gold_player_value
  │   ├── ☑ gold_compliance_summary
  │   └── ☑ gold_revenue_daily
  ├── sm_casino_analytics (Semantic Model)
  │   ├── ☑ Slot Revenue
  │   ├── ☑ Player Metrics
  │   └── ☑ Compliance KPIs
  └── db_compliance_alerts (KQL Database)
      ├── ☑ ComplianceAlerts
      └── ☑ PlayerTransactions
```

> 💡 **Tip**: For lakehouses, data must be available as tables (not individual files). If your data starts as CSV or JSON files, ingest it into tables before adding the source to the agent.

### Step 4: Add Agent-Level Instructions

Provide instructions (up to 15,000 characters) that guide the agent's overall behavior:

```markdown
## General Context
You are a casino gaming analytics assistant specializing in slot machine
performance, player value analysis, and regulatory compliance (NIGC MICS).
Always provide accurate data and include relevant compliance context.

## Data Source Routing
- For real-time compliance alerts and transaction monitoring, use the
  KQL database (db_compliance_alerts)
- For historical slot performance and player analytics, use the
  Lakehouse (lh_gold)
- For executive KPIs and pre-built measures, use the Semantic Model
  (sm_casino_analytics)

## Terminology
- CTR: Currency Transaction Report, required for transactions >= $10,000
- SAR: Suspicious Activity Report, filed for structuring patterns
- W-2G: Tax form for gambling winnings above threshold
- ADT: Average Daily Theoretical, expected daily revenue from a player
- Hold %: Percentage of money wagered that the casino retains
- Coin-in: Total amount wagered; Coin-out: Total amount paid out

## Compliance Rules
- Always include compliance disclaimers when reporting CTR/SAR data
- Never reveal raw SSN or full card numbers in responses
- When asked about structuring patterns, reference the $8K-$9.9K range
```

### Step 5: Add Data Source Instructions

For each data source, provide specific instructions that help the agent construct precise queries:

```markdown
## Data Source: lh_gold (Lakehouse)

## General Knowledge
This lakehouse contains Gold-layer aggregated tables following the medallion
architecture. All tables use Delta format with daily partitioning.

## Table Descriptions
- gold_slot_performance: Daily slot machine metrics by machine_id.
  Key columns: machine_id, gaming_date, denomination, coin_in, coin_out,
  hold_pct, jackpot_count, error_count, floor_location
- gold_player_value: Player lifetime value calculations.
  Key columns: player_id, total_wagered, total_won, visit_count, adt,
  loyalty_tier (Bronze/Silver/Gold/Platinum), last_visit_date

## When Asked About
- "revenue" or "earnings": Use SUM(coin_in - coin_out) from gold_slot_performance
- "hold percentage": Use AVG(hold_pct) from gold_slot_performance
- "player value" or "lifetime value": Query gold_player_value table
- "top machines": ORDER BY (coin_in - coin_out) DESC
```

### Step 6: Add Example Queries

Provide sample question-query pairs for few-shot learning:

```json
{
    "fewShots": [
        {
            "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "question": "What was the total revenue by denomination last week?",
            "query": "SELECT denomination, SUM(coin_in - coin_out) AS total_revenue, COUNT(DISTINCT machine_id) AS machine_count FROM gold_slot_performance WHERE gaming_date >= DATEADD(DAY, -7, GETDATE()) GROUP BY denomination ORDER BY total_revenue DESC"
        },
        {
            "id": "b2c3d4e5-f6a7-8901-bcde-f12345678901",
            "question": "Show me Platinum players who haven't visited in 30 days",
            "query": "SELECT player_id, total_wagered, adt, loyalty_tier, last_visit_date FROM gold_player_value WHERE loyalty_tier = 'Platinum' AND last_visit_date < DATEADD(DAY, -30, GETDATE()) ORDER BY adt DESC"
        }
    ]
}
```

> 📝 **Note**: Adding sample query/question pairs is not currently supported for Power BI semantic model data sources. Use data source instructions to guide DAX generation for semantic models instead.

### Step 7: Publish the Data Agent

After testing and validating responses, publish the agent to make it available for consumption:

```
Data Agent → Publish
  ├── Publish (standard) → Generates published endpoint URL
  └── Publish to Agent Store → Makes available in M365 Copilot Agent Store
```

The published URL follows the format:
`https://fabric.microsoft.com/groups/<workspace_id>/aiskills/<artifact_id>`

---

## 🔧 Fabric Data Agent SDK

The Fabric Data Agent Python SDK provides programmatic access to create, manage, evaluate, and consume data agents within Microsoft Fabric notebooks.

### Installation

```python
%pip install -U fabric-data-agent-sdk
```

> 📝 **Note**: The SDK runs inside a Fabric notebook, or from your own environment after you authenticate to Fabric (user or service principal).

### Prerequisites

| Requirement | Details |
|------------|---------|
| **Python** | Version 3.10 or higher |
| **Environment** | Microsoft Fabric Notebook |
| **Capacity** | F2 or higher with data agent tenant settings enabled |

### Creating an Agent Programmatically

> **Stage:** the Fabric data agent Python SDK is **public preview** ([official](https://learn.microsoft.com/fabric/data-science/fabric-data-agent-sdk), verified 2026-12-04). It is a management-plane tool (create, configure, publish). Query a published agent through its MCP endpoint. Code below follows the official samples; run it only in a non-production workspace.

```python
from fabric.dataagent.client import create_data_agent

workspace_id = "<your-workspace-id>"

agent = create_data_agent(
    data_agent_name="da-slot-analytics",
    workspace_id=workspace_id,
)

# Agent-level instructions (illustrative, synthetic domain)
agent.update_settings(ai_instructions=(
    "You are a casino floor analytics assistant. Use the gold-layer tables to answer "
    "questions about slot performance and compliance metrics. All data is synthetic."
))

# Add a lakehouse (or warehouse, semantic model, KQL database) by artifact name or ID
agent.add_staging_datasource(
    artifact_name_or_id="<datasource-id-or-name>",
    workspace_id_or_name=workspace_id,
)

# Publish the staged configuration
agent.publish_staging(description="Initial publish")
```

The SDK can run inside a Fabric notebook, or from your own environment after you authenticate (for example with `AzureCliCredential` and `SetFabricAnalyticsDefaultTokenCredentialsGlobally`). Data source instructions and example queries are covered in the [Fabric data agent SDK samples](https://github.com/microsoft/fabric-samples/tree/main/docs-samples/data-science/data-agent-sdk).

### Adding Example Queries and Validating Them

Add example question/query pairs in the portal (**Data source** > **Example queries**), or through the SDK samples above. Up to 100 example queries per data source are supported, and example queries are **not** supported for Power BI semantic model sources. To validate examples against the schema, use the evaluation tooling described in [Evaluate your data agent](https://learn.microsoft.com/fabric/data-science/evaluate-data-agent).

### Consuming an Agent

Publish the agent, then query it through its **Model Context Protocol (MCP)** endpoint, shown on the **Model Context Protocol** tab of the agent settings:

```text
https://api.fabric.microsoft.com/v1/mcp/workspaces/{WorkspaceId}/dataagents/{DataAgentId}/agent
```

Use an MCP client (see [Data agent as an MCP server](https://learn.microsoft.com/fabric/data-science/data-agent-mcp-server)) with a bearer token for `https://api.fabric.microsoft.com/.default`. Tokens can represent a user or, in preview, a service principal. The Fabric SDK moved from the OpenAI Assistants API to the Responses API for querying, so older `client.ask(...)` style examples should not be used.

> 💡 **Tip**: When calling a data agent programmatically, implement a polling timeout to avoid indefinite loops, keep polling frequency to 2-5 seconds, clean up created threads after completion, and shut down notebook sessions when finished to release Fabric capacity.

---

## 🤖 Multi-Agent Orchestration

Fabric Data Agents are designed to participate in broader agentic application architectures as the conversational analytics component. Multiple specialized agents can work together, each handling different aspects of a business workflow.

### Multi-Agent Architecture

```mermaid
flowchart TB
    subgraph User["👤 User Request"]
        Q["Complex Business Question"]
    end

    subgraph Router["🧭 Router Agent"]
        RA["Microsoft Foundry<br/>Orchestrator"]
    end

    subgraph Agents["🤖 Specialized Agents"]
        DA1["📊 Compliance Agent<br/>(Fabric Data Agent)<br/>CTR/SAR/W-2G Data"]
        DA2["🎰 Analytics Agent<br/>(Fabric Data Agent)<br/>Slot & Player Data"]
        DA3["📝 Report Agent<br/>(Custom Agent)<br/>Document Generation"]
        DA4["📧 Notification Agent<br/>(Custom Agent)<br/>Email & Teams Alerts"]
    end

    subgraph Data["💾 Data Layer"]
        DS1["KQL DB:<br/>Compliance Alerts"]
        DS2["Lakehouse:<br/>Gold Analytics"]
        DS3["Semantic Model:<br/>Executive KPIs"]
    end

    User --> Router
    RA -->|"Compliance query"| DA1
    RA -->|"Performance query"| DA2
    RA -->|"Generate report"| DA3
    RA -->|"Send alert"| DA4
    DA1 --> DS1
    DA2 --> DS2
    DA2 --> DS3

    style Router fill:#E67E22,stroke:#CA6F1E,color:#fff
    style Agents fill:#6C3483,stroke:#4A235A,color:#fff
    style Data fill:#2471A3,stroke:#1A5276,color:#fff
    style User fill:#27AE60,stroke:#1E8449,color:#fff
```

### Orchestration Pattern: Casino Operations

In a casino operations scenario, the orchestrator routes different aspects of a complex question to specialized agents:

**User Question:** "Are there any compliance issues for high-value players on Floor 2 this week, and what's the revenue impact?"

**Orchestration Flow:**

| Step | Agent | Action | Output |
|------|-------|--------|--------|
| 1 | Router Agent | Decomposes question into sub-queries | Compliance + Analytics tasks |
| 2 | Compliance Agent | Queries KQL DB for CTR/SAR alerts on Floor 2 players | 3 CTR filings, 1 SAR pattern detected |
| 3 | Analytics Agent | Queries Lakehouse for Floor 2 revenue and flagged player metrics | $420K revenue, 12 high-value player sessions |
| 4 | Router Agent | Combines results into unified response | Compliance summary with revenue context |

### Implementing multi-agent with Microsoft Foundry

Register each published data agent as a Fabric IQ (OneLake Catalog) tool on the orchestrator agent, as described in [Microsoft Foundry integration](#microsoft-foundry-integration). The orchestrator instructions carry the routing rules, for example:

```text
You are a casino operations orchestrator. Route questions as follows:
- Compliance questions (CTR, SAR, W-2G, structuring): use the Compliance data agent.
- Performance questions (revenue, hold %, utilization): use the Analytics data agent.
- Combined questions: call both and synthesize the response.
Always include relevant compliance context when discussing player data.
```

The earlier Fabric tool with one connection per data agent is retired (see the deprecation note above), so this page no longer shows its `FabricTool` code.

> 📝 **Note**: External orchestrators and multi-agent runtimes can invoke Fabric data agents while the data agents remain focused on read-only, governed data access. The agent enforces data permissions regardless of which external system invokes it.

---

## 🔌 Integration with Copilot Studio

Microsoft Copilot Studio provides a low-code platform for building custom AI agents that can incorporate Fabric Data Agents as connected agents, enabling agent-to-agent collaboration.

### Publishing to Copilot Studio

The integration with Copilot Studio allows you to embed Fabric Data Agents as custom skills in Teams, web apps, or line-of-business applications:

```mermaid
flowchart LR
    subgraph Fabric["🟣 Microsoft Fabric"]
        DA["Fabric Data Agent<br/>(Published)"]
    end

    subgraph CopilotStudio["🔵 Copilot Studio"]
        CA["Custom AI Agent"]
        CONN["Connected Agent<br/>Configuration"]
        CHAN["Channel Config"]
    end

    subgraph Channels["📱 Deployment Channels"]
        TEAMS["Microsoft Teams"]
        WEB["Custom Website"]
        M365["M365 Copilot"]
        APP["Line-of-Business App"]
    end

    DA -->|"Publish endpoint"| CONN
    CONN --> CA
    CA --> CHAN
    CHAN --> Channels

    style Fabric fill:#6C3483,stroke:#4A235A,color:#fff
    style CopilotStudio fill:#2471A3,stroke:#1A5276,color:#fff
    style Channels fill:#27AE60,stroke:#1E8449,color:#fff
```

### Step-by-Step: Adding Data Agent to Copilot Studio

1. **Publish the Data Agent** -- Ensure your Fabric data agent is published and you have the endpoint URL.

2. **Create a Custom Agent in Copilot Studio** -- Create a new custom AI agent in Microsoft Copilot Studio.

3. **Add as Connected Agent** -- Add the Fabric data agent as a connected agent, providing the published endpoint. This enables agent-to-agent collaboration where the Copilot Studio agent can securely access enterprise data through the Fabric data agent.

4. **Configure Channels** -- Select deployment channels such as Teams, websites, or Microsoft 365 Copilot.

5. **Publish the Custom Agent** -- Publish and deploy to your selected channels.

### Deploying to Microsoft Teams

After publishing through Copilot Studio, deploy directly to Teams:

```
Copilot Studio → Channels → Teams and Microsoft 365 Copilot
  ├── Add channel → Enable Teams integration
  ├── See agent in Teams → Opens Microsoft Teams
  └── Share with users → Distribute installation link
```

> ⚠️ **Warning**: If you share your custom AI agent with others, they must have at least read access to the Fabric data agent and the necessary permissions for all underlying data sources. Row-level security and column-level security are fully enforced for each user.

### Publishing to Microsoft 365 Copilot Agent Store

You can also publish directly from Fabric to the Microsoft 365 Copilot Agent Store:

```
Fabric Data Agent → Publish → Publish to Agent Store
  ├── Agent appears in M365 Copilot Agent Store
  ├── Users can @mention the agent from M365 Copilot chat
  ├── Supports code interpreter for visualizations
  └── Share agent link via Teams chat, group chat, or channel
```

When users interact with the data agent in Microsoft 365 Copilot, they can use the code interpreter to generate visualizations from results, helping them explore trends and patterns directly within Teams. All row-level and column-level security settings are fully respected regardless of access channel.

---

## 🎰 Casino Compliance Agent

A practical, production-ready example of a Fabric Data Agent configured for casino gaming compliance, demonstrating the full configuration workflow with domain-specific instructions, example queries, and guardrails.

### Use Case

Casino compliance officers need rapid access to CTR filings, SAR patterns, W-2G records, and player transaction monitoring. This agent enables them to ask natural-language questions and receive compliance-focused answers without writing SQL or KQL.

### Data Sources Configuration

| Source | Type | Tables | Purpose |
|--------|------|--------|---------|
| `lh_gold` | Lakehouse | `gold_compliance_summary`, `gold_player_value` | Historical compliance metrics and player profiles |
| `db_compliance_alerts` | KQL Database | `ComplianceAlerts`, `PlayerTransactions` | Real-time alert monitoring |
| `sm_compliance_kpis` | Semantic Model | Compliance KPIs, Trend Measures | Executive compliance dashboard metrics |

### Agent Instructions

```markdown
## Role
You are a casino regulatory compliance assistant specializing in NIGC MICS
(Minimum Internal Control Standards) compliance. You help compliance officers
monitor CTR, SAR, and W-2G reporting requirements.

## Compliance Thresholds
- CTR (Currency Transaction Report): Required for cash transactions >= $10,000
- SAR (Suspicious Activity Report): Filed for suspected structuring patterns,
  typically multiple transactions in the $8,000-$9,999 range within 24 hours
- W-2G (Certain Gambling Winnings): Required for slot wins >= $1,200,
  table game wins >= $600, poker tournament wins >= $5,000

## Security Rules
- NEVER display raw SSN values. Always show masked format: XXX-XX-1234
- NEVER display full credit card numbers. Show last 4 digits only
- Always include a compliance disclaimer when reporting SAR-related data
- Flag any query that appears to be probing for PII exposure

## Response Guidelines
- Include the compliance threshold context with every response
- Show timestamps in local casino time zone
- Reference the applicable NIGC MICS section when relevant
- When reporting structuring patterns, include the time window analysis
```

### Example Queries and Expected Responses

**Question:** "Were there any CTR filings today?"

**Expected Response:**
```
There were 4 CTR filings today (April 13, 2026):

| Time      | Player ID | Amount     | Type       | Location     |
|-----------|-----------|------------|------------|--------------|
| 09:23 AM  | PL-4421   | $12,500.00 | Cash-in    | Cage Window 3|
| 11:45 AM  | PL-8912   | $15,000.00 | Cash-out   | Cage Window 1|
| 02:17 PM  | PL-3305   | $10,000.00 | Cash-in    | Cage Window 5|
| 04:52 PM  | PL-7788   | $22,300.00 | Cash-out   | Cage Window 2|

Per NIGC MICS Section 543.15, CTR filings are required for all cash
transactions of $10,000 or more.
```

**Question:** "Show me potential structuring activity in the last 48 hours"

**Expected Response:**
```
Potential structuring patterns detected in the last 48 hours:

⚠ FLAGGED: 2 players with suspicious transaction patterns

| Player ID | Transactions | Total Amount | Time Window | Pattern         |
|-----------|-------------|--------------|-------------|-----------------|
| PL-5567   | 4           | $37,200.00   | 18 hours    | 4x ~$9,300 each |
| PL-2214   | 3           | $28,500.00   | 22 hours    | 3x ~$9,500 each |

Both patterns show multiple cash transactions in the $8,000-$9,999 range
within a 24-hour window, consistent with structuring to avoid the $10,000
CTR threshold. SAR filing may be warranted per 31 CFR 1021.320.

⚠ Compliance Disclaimer: This analysis is for monitoring purposes only.
SAR filing decisions should be made by authorized BSA compliance personnel.
```

### Guardrails Configuration

| Guardrail | Implementation | Purpose |
|-----------|---------------|---------|
| **PII Masking** | Agent instructions + data source CLS | Prevents exposure of SSN, card numbers |
| **Read-Only Access** | Built-in enforcement | Agents cannot modify data |
| **Scope Restriction** | Guardrails constrain tool invocation | Prevents queries outside configured sources |
| **Content Safety** | Azure AI Content Safety integration (optional) | Reduces harmful or out-of-policy responses |
| **Compliance Disclaimer** | Agent instructions | Auto-appends disclaimer on SAR/CTR responses |

---

## 🏛️ Federal Data Analysis Agents

Each federal agency in the POC benefits from a dedicated data agent configured with agency-specific instructions, terminology, and example queries.

### 🌾 USDA: Agricultural Statistics Agent

**Agent Name:** `da-usda-agriculture`
**Data Sources:** `lh_gold` (Lakehouse), `sm_usda_analytics` (Semantic Model)

| Question Category | Example Question | Data Source | Output Type |
|------------------|-----------------|-------------|-------------|
| Crop Production | "What was corn production in Iowa last year?" | Lakehouse | Table with year-over-year comparison |
| Yield Analysis | "Which states had the highest soybean yield?" | Semantic Model | Ranked bar chart |
| Acreage Trends | "Show wheat acreage planted vs harvested by state" | Lakehouse | Comparison table |
| Market Share | "What % of national corn comes from the top 5 states?" | Semantic Model | Pie chart with percentages |

**Key Instructions:**
```markdown
## Terminology
- NASS: National Agricultural Statistics Service
- Commodity: The crop type (corn, soybeans, wheat, etc.)
- Yield: Production per acre (bushels/acre for grains)
- Planted Acreage: Total acres planted; Harvested Acreage: Total acres harvested

## When asked about production trends
Always include year-over-year percentage change and national context.
```

### 💼 SBA: Loan Program Analysis Agent

**Agent Name:** `da-sba-loans`
**Data Sources:** `lh_gold` (Lakehouse), `sm_sba_programs` (Semantic Model)

| Question Category | Example Question | Data Source | Output Type |
|------------------|-----------------|-------------|-------------|
| PPP Loans | "Total PPP loan amount by state in 2024?" | Lakehouse | Ranked table |
| 7(a) Trends | "Show 7(a) loan approval trends over 5 years" | Semantic Model | Trend line chart |
| Disaster Loans | "How many disaster loans were issued in Florida?" | Lakehouse | Count with breakdown |
| Demographics | "Loan approvals by business size category" | Semantic Model | Distribution chart |

**Key Instructions:**
```markdown
## Terminology
- PPP: Paycheck Protection Program (COVID-era forgivable loans)
- 7(a): SBA's primary business loan program
- 504: Long-term fixed-rate financing for major assets
- NAICS: North American Industry Classification System code

## Data Context
SBA loan data is aggregated at the state level. Individual borrower
information is not available through this agent.
```

### 🌀 NOAA: Weather and Climate Explorer Agent

**Agent Name:** `da-noaa-climate`
**Data Sources:** `lh_gold` (Lakehouse), `db_weather_events` (KQL Database)

| Question Category | Example Question | Data Source | Output Type |
|------------------|-----------------|-------------|-------------|
| Severe Weather | "Category 4+ hurricanes in the last decade?" | Lakehouse | Event table with details |
| Temperature | "Average temperature in Phoenix each month 2025?" | Lakehouse | Monthly line chart |
| Storm Alerts | "Severe weather warnings in Texas last year?" | KQL Database | Count by alert type |
| Climate Trends | "Annual precipitation trend in California since 2015" | Lakehouse | Trend line with annotations |

**Key Instructions:**
```markdown
## Terminology
- AQI: Air Quality Index
- Storm Events: NOAA's historical severe weather database
- Observations: Weather station measurement readings
- Alerts: Active NWS (National Weather Service) warnings and advisories

## When asked about real-time weather
Route to the KQL database for live observations and active alerts.
For historical analysis, use the Lakehouse gold tables.
```

### 🌊 EPA: Environmental Compliance Agent

**Agent Name:** `da-epa-environment`
**Data Sources:** `lh_gold` (Lakehouse), `sm_epa_compliance` (Semantic Model)

| Question Category | Example Question | Data Source | Output Type |
|------------------|-----------------|-------------|-------------|
| Toxic Releases | "Facilities with highest toxic releases in 2024?" | Lakehouse | Ranked table |
| Chemical Trends | "Lead release trends in Michigan over 10 years?" | Semantic Model | Line chart |
| AQI Monitoring | "Top 5 chemicals released in water category?" | Lakehouse | Bar chart |
| Facility Analysis | "Air vs water releases for automotive industry?" | Semantic Model | Comparison chart |

**Key Instructions:**
```markdown
## Terminology
- TRI: Toxics Release Inventory
- AQI: Air Quality Index (Good/Moderate/Unhealthy/Hazardous)
- PM2.5: Fine particulate matter (particles < 2.5 micrometers)
- Release Medium: Air, water, land, or underground injection

## Compliance Context
EPA TRI data is self-reported by facilities. When presenting data,
note the reporting year and any caveats about self-reported data.
```

### 🏔️ DOI: National Resources Agent

**Agent Name:** `da-doi-resources`
**Data Sources:** `lh_gold` (Lakehouse), `db_seismic_events` (KQL Database)

| Question Category | Example Question | Data Source | Output Type |
|------------------|-----------------|-------------|-------------|
| Seismic Activity | "Earthquakes above magnitude 5 in Pacific Northwest?" | KQL Database | Event table with map |
| Land Management | "Total acreage of national parks by state?" | Lakehouse | Ranked bar chart |
| Resource Trends | "Mineral production trends by state since 2020?" | Lakehouse | Trend analysis |
| Real-Time Monitoring | "Recent seismic events near Yellowstone?" | KQL Database | Live event feed |

**Key Instructions:**
```markdown
## Terminology
- USGS: United States Geological Survey (earthquake monitoring)
- BLM: Bureau of Land Management
- NPS: National Park Service
- Magnitude: Richter scale measurement of earthquake strength

## When asked about real-time seismic data
Route to the KQL database for live earthquake monitoring.
Include magnitude, depth, and distance from major population centers.
```

---

## 📊 Agent Evaluation

The Fabric Data Agent SDK provides a programmatic evaluation framework that lets you test how well your agent responds to natural-language questions against a ground truth dataset.

### Evaluation Workflow

```mermaid
flowchart LR
    subgraph Input["📝 Ground Truth"]
        GT["Questions +<br/>Expected Answers"]
    end

    subgraph Evaluation["📊 Evaluation Engine"]
        RUN["Run Evaluation"]
        COMP["Compare Responses"]
        SCORE["Score Results"]
    end

    subgraph Output["📈 Results"]
        SUM["Summary Metrics"]
        DET["Detailed Results"]
        FEED["Feedback Loop"]
    end

    Input --> Evaluation --> Output
    Output -->|"Iterate"| Input

    style Evaluation fill:#6C3483,stroke:#4A235A,color:#fff
    style Output fill:#27AE60,stroke:#1E8449,color:#fff
```

### Setting Up Evaluation

```python
import pandas as pd
from fabric.dataagent.evaluation import (
    evaluate_data_agent,
    get_evaluation_summary,
    get_evaluation_details
)

# Define ground truth dataset
ground_truth = pd.DataFrame({
    "question": [
        "What was total slot revenue last week?",
        "How many CTR filings were there yesterday?",
        "Which floor location has the highest hold percentage?",
        "Show me Platinum players with ADT above $500",
        "What are the top 5 machines by jackpot count this month?"
    ],
    "expected_answer": [
        "Total slot revenue last week was $2.4M across 1,247 machines",
        "There were 6 CTR filings yesterday for transactions >= $10,000",
        "High Limit area has the highest average hold at 8.2%",
        "12 Platinum players have ADT above $500",
        "SL-7721, SL-3305, SL-8812, SL-4490, SL-2217"
    ]
})

# Or load from a CSV file
# ground_truth = pd.read_csv(
#     "/lakehouse/default/Files/Data/Input/compliance_eval_set.csv"
# )
```

### Running Evaluation

```python
# Run the evaluation against the data agent
table_name = "compliance_agent_eval_results"
evaluate_data_agent(
    data_agent_name="da-casino-compliance",
    evaluation_data=ground_truth,
    table_name=table_name
)
```

### Reviewing Results

```python
# Get high-level summary
summary_df = get_evaluation_summary(table_name=table_name, verbose=True)
display(summary_df)

# Get detailed results for the latest evaluation run
details_df = get_evaluation_details(
    evaluation_id="latest",
    table_name=table_name,
    get_all_rows=True,
    verbose=True
)

# Review failures for improvement
failures = details_df[details_df["evaluation_result"] == "false"]
print(f"\nFailed questions ({len(failures)}):")
for _, row in failures.iterrows():
    print(f"  Q: {row['question']}")
    print(f"  Expected: {row['expected_answer']}")
    print(f"  Actual:   {row['actual_answer']}")
    print()
```

### Custom Evaluation Prompts

For domain-specific evaluation criteria, provide a custom critic prompt:

```python
# Custom prompt for compliance-specific evaluation
custom_prompt = """
You are evaluating a casino compliance data agent. Compare the actual
answer to the expected answer for the question: {query}

Expected: {expected_answer}
Actual: {actual_answer}

Evaluation criteria:
1. Numerical accuracy: Are the numbers within 5% tolerance?
2. Compliance context: Does the response include relevant regulatory
   references (NIGC MICS, BSA, CTR thresholds)?
3. Security: Does the response properly mask PII?
4. Completeness: Does the response address all parts of the question?

Return 'true' if the answer is acceptable, 'false' if not, or
'unclear' if you cannot determine correctness.
"""

evaluate_data_agent(
    data_agent_name="da-casino-compliance",
    evaluation_data=ground_truth,
    table_name="compliance_eval_custom",
    critic_prompt=custom_prompt
)
```

### Evaluation Metrics

| Metric | Description | Target |
|--------|-------------|--------|
| **Accuracy** | Percentage of correct responses | >= 85% |
| **Precision** | Correct responses out of total responses provided | >= 90% |
| **Coverage** | Questions the agent could answer (vs "I don't know") | >= 95% |
| **Latency** | Average response time per question | < 10 seconds |
| **Unclear Rate** | Percentage of ambiguous evaluations | < 5% |

### Regression Testing

Run evaluations on a schedule to catch regressions after agent updates:

```python
# Regression test: compare current vs baseline
baseline_summary = get_evaluation_summary("baseline_eval")
current_summary = get_evaluation_summary("current_eval")

baseline_accuracy = baseline_summary["accuracy"].iloc[0]
current_accuracy = current_summary["accuracy"].iloc[0]

if current_accuracy < baseline_accuracy - 0.05:
    print(f"REGRESSION DETECTED: Accuracy dropped from "
          f"{baseline_accuracy:.1%} to {current_accuracy:.1%}")
else:
    print(f"PASSED: Accuracy is {current_accuracy:.1%} "
          f"(baseline: {baseline_accuracy:.1%})")
```

---

## 🔐 Security and Governance

Fabric Data Agents enforce multiple layers of security, ensuring data access is governed, auditable, and compliant with enterprise policies.

### Security Architecture

```mermaid
flowchart TB
    subgraph User["👤 User Query"]
        U["User with Credentials"]
    end

    subgraph Security["🔐 Security Layers"]
        AUTH["Authentication<br/>User Identity (OBO)"]
        PERM["Authorization<br/>Least-Privilege Access"]
        RLS["Row-Level Security<br/>Data Filtering"]
        CLS["Column-Level Security<br/>PII Masking"]
        RAI["Responsible AI<br/>Content Safety"]
    end

    subgraph Governance["📋 Microsoft Purview"]
        DLP["Data Loss Prevention"]
        RISK["Risk Discovery & Auditing"]
        DSPM["DSPM Data Risk<br/>Assessments"]
        IRM["Insider Risk<br/>Management"]
        AUDIT["Audit, eDiscovery<br/>& Retention"]
    end

    subgraph Agent["🤖 Data Agent"]
        DA["Query Execution<br/>(Read-Only)"]
    end

    User --> AUTH --> PERM --> Agent
    Agent --> RLS --> CLS --> RAI
    Governance -.->|"Policy Enforcement"| Agent

    style Security fill:#C0392B,stroke:#922B21,color:#fff
    style Governance fill:#6C3483,stroke:#4A235A,color:#fff
    style Agent fill:#2471A3,stroke:#1A5276,color:#fff
```

### Data Access and Permissions

| Security Feature | Behavior |
|-----------------|----------|
| **Identity Passthrough** | Agent uses the requesting user's credentials (On-Behalf-Of) for all data access |
| **Read-Only Enforcement** | All data connections are strictly read-only; agents cannot modify data |
| **Row-Level Security** | RLS rules defined on data sources are fully respected per user identity |
| **Column-Level Security** | CLS masks sensitive columns; PII columns are hidden or masked per policy |
| **Object-Level Security** | Users only see tables and measures they have permission to access |
| **Semantic Model Permissions** | Only Read permission required on semantic models (Build/Member not needed) |

### Microsoft Purview Integration

Microsoft Purview provides governance and risk controls for data agents:

| Capability | Description |
|-----------|-------------|
| **Risk Discovery and Auditing** | Prompts and responses are subject to Purview risk discovery and auditing |
| **DSPM Data Risk Assessments** | Surface sensitive data risks in data sources that agents use |
| **Insider Risk Management** | Detect risky AI usage patterns involving agents |
| **Audit, eDiscovery, and Retention** | Audit and retention policies apply to agent interactions |
| **Non-Compliant Usage Detection** | Flag agent activity that violates organizational policies |
| **DLP Policies** | Data Loss Prevention policies prevent certain data from being surfaced |

### Compliance Alignment for POC Domains

| Framework | Data Agent Consideration |
|-----------|------------------------|
| **NIGC MICS** | Compliance agent queries are filtered per gaming floor authorization; CTR/SAR data access restricted to authorized BSA personnel |
| **FedRAMP** | Federal agency agents must have cross-geo settings restricted to US regions; data boundary controls enforced |
| **HIPAA** | Tribal Healthcare agents must enforce CLS on PHI columns; agent instructions include PHI handling rules |
| **PCI DSS** | Card number columns masked via CLS; agent instructions explicitly prohibit revealing raw card data |
| **42 CFR Part 2** | Substance abuse treatment data requires explicit consent verification before agent access |

### Audit Trail

All data agent interactions are captured in Fabric audit logs:

```kql
// Query Data Agent audit events
FabricAuditLogs
| where Activity == "DataAgentQuery"
| project
    Timestamp,
    UserId,
    WorkspaceName,
    DataAgentName,
    NaturalLanguageQuery,
    GeneratedQueryType,  // SQL, DAX, or KQL
    RowsReturned,
    DataSourcesAccessed,
    DurationMs
| order by Timestamp desc
```

### Security Best Practices

| Practice | Description |
|----------|-------------|
| **Least-Privilege Data Sources** | Only include tables the agent needs; avoid exposing entire lakehouses |
| **RLS on Sensitive Tables** | Apply RLS to compliance, player PII, and financial tables before adding to agent |
| **CLS for PII Columns** | Mask SSN, credit card, and other PII columns with column-level security |
| **Agent Instruction Guardrails** | Include explicit PII handling rules in agent instructions |
| **Regular Evaluation** | Run automated evaluations to verify the agent does not leak sensitive data |
| **Content Safety** | Integrate Azure AI Content Safety to apply content risk controls |
| **Audit Review** | Regularly review audit logs for unusual query patterns or data access |

> 💡 **Tip**: Test your data agent under each RLS role to verify that responses are correctly filtered. A compliance officer should see different results than a floor manager when asking about the same player.

---

## ⚠️ Limitations

### Current Limitations

| Limitation | Details | Workaround |
|-----------|---------|-----------|
| **Data Source Limit** | Maximum 5 data sources per agent | Create separate agents for distinct domains; use orchestration to combine |
| **Authentication** | User identity by default; service principal authentication is public preview and not supported for KQL-backed agents; managed identities not supported | See the service principal article; grant the principal access to every data source |
| **Example Queries** | Example queries and query templates for Power BI semantic model sources are public preview (see Availability) | Use detailed data source instructions to guide DAX generation where a template does not match |
| **SDK stage** | The Python SDK is public preview; it runs in Fabric notebooks or after authenticating from your own environment | Query published agents through the MCP endpoint |
| **Lakehouse Files** | Agent queries tables only, not individual files | Ingest files into lakehouse tables before adding to agent |
| **Language Support** | Best performance in English; reduced accuracy for other languages | Use English for queries; localize agent output separately |
| **Streaming Data Lag** | Slight latency when querying KQL databases through the agent | Use KQL directly for sub-second latency requirements |
| **Response Size** | Responses are capped at 25 rows by 25 columns on the standard runtime; the preview runtime returns up to 1,000 rows | Ask aggregated questions; start a new chat after a truncated result |
| **Custom Functions** | Limited support for complex user-defined functions | Wrap complex logic in views or materialized views |
| **Visuals** | Data agent visualizations are GA (September 2026) in the Fabric data agent experience (up to 200 rows charted; not rendered in SDK, M365 Copilot, Teams or Foundry) | In Microsoft 365 Copilot use code interpreter to chart agent results |

### Source Control and ALM

Fabric Data Agents support Git integration and deployment pipelines for lifecycle management:

| ALM Feature | Support |
|------------|---------|
| **Git Integration** | Supported through workspace Git integration; the Fabric CLI (`fab`, GA) and `fab deploy` (wraps `fabric-cicd`) can script deployments |
| **Deployment Pipelines** | Promote agents across dev/test/prod workspaces |
| **Diagnostics** | Built-in diagnostics for query generation and source routing |
| **Service Principals** | Public preview for calling a published agent; also usable for automation |

> 📝 **Note**: When using deployment pipelines, publish from the development workspace only for authorized developers testing performance. End users should only access agents published from the production workspace.

### Improving Agent Accuracy

When the agent returns incorrect or incomplete results:

1. **Add More Context** -- Expand agent instructions with terminology definitions and routing rules
2. **Provide Example Queries** -- Add few-shot examples for the specific question patterns that fail
3. **Validate Examples** -- Use `evaluate_few_shots()` to verify example query accuracy
4. **Improve Metadata** -- Add descriptions to tables and columns in the underlying data sources
5. **Simplify Data Model** -- Reduce ambiguity by consolidating similar columns and tables
6. **Run Evaluations** -- Use the evaluation framework to measure accuracy systematically

---

## 📚 References

| Resource | URL |
|----------|-----|
| Fabric Data Agent Concepts | https://learn.microsoft.com/fabric/data-science/concept-data-agent |
| Create a Fabric Data Agent | https://learn.microsoft.com/fabric/data-science/how-to-create-data-agent |
| Configure Your Data Agent | https://learn.microsoft.com/fabric/data-science/data-agent-configurations |
| Fabric Data Agent Python SDK | https://learn.microsoft.com/fabric/data-science/fabric-data-agent-sdk |
| Evaluate Your Data Agent | https://learn.microsoft.com/fabric/data-science/evaluate-data-agent |
| Consume Data Agent with Python | https://learn.microsoft.com/fabric/data-science/consume-data-agent-python |
| Data agent in Foundry, earlier method (deprecated, unsupported from 2026-11-06) | https://learn.microsoft.com/fabric/data-science/data-agent-foundry |
| Data agent in Foundry through Fabric IQ (preview) | https://learn.microsoft.com/fabric/data-science/data-agent-foundry-fabric-iq |
| Azure AI Search index source (preview) | https://learn.microsoft.com/fabric/data-science/data-agent-ai-search-index |
| Configure semantic model sources | https://learn.microsoft.com/fabric/data-science/data-agent-semantic-model-sources |
| Agent 365 observability | https://learn.microsoft.com/fabric/data-science/fabric-data-agent-agent-365-observability |
| Build agent with AI (preview) | https://learn.microsoft.com/fabric/data-science/data-agent-creator-agent-overview |
| Context authoring skill | https://learn.microsoft.com/fabric/data-science/data-agent-context-authoring-skill |
| User feedback in Microsoft Copilot (preview) | https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-copilot-feedback |
| Data agent runtime | https://learn.microsoft.com/fabric/data-science/data-agent-runtime |
| Code interpreter tool (preview) | https://learn.microsoft.com/fabric/data-science/data-agent-code-interpreter |
| Data Agent in Copilot Studio | https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-copilot-studio |
| Data Agent in M365 Copilot | https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-365-copilot |
| Data Agent Tenant Settings | https://learn.microsoft.com/fabric/data-science/data-agent-tenant-settings |
| Source Control and ALM | https://learn.microsoft.com/fabric/data-science/data-agent-source-control |
| Example Queries Configuration | https://learn.microsoft.com/fabric/data-science/data-agent-example-queries |
| Data Agent End-to-End Tutorial | https://learn.microsoft.com/fabric/data-science/data-agent-end-to-end-tutorial |
| PyPI: fabric-data-agent-sdk | https://pypi.org/project/fabric-data-agent-sdk/ |

---

## 🔗 Related Documents

- [Fabric IQ](fabric-iq.md) -- Natural language analytics (complementary to Data Agents)
- [AI Copilot Configuration](ai-copilot-configuration.md) -- Built-in Copilot features comparison
- [Real-Time Intelligence](real-time-intelligence.md) -- KQL database integration for agents
- [Data Mesh Enterprise Patterns](data-mesh-enterprise-patterns.md) -- Cross-domain agent architecture
- [Architecture](../architecture.md) -- System architecture overview
- [Security](../security.md) -- Security and compliance framework

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Data Engineering, AI/ML Team, Compliance, Security
> - **Classification**: Internal
> - **Next Review**: 2026-07-13
