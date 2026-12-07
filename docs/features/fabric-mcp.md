---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Fabric MCP Server - AI Agent Data Access
type: feature
---
# 🤖 Fabric MCP Server - AI Agent Data Access

<div align="center" markdown>

**Connect AI Agents to Microsoft Fabric via the Model Context Protocol**

![Category](https://img.shields.io/badge/Category-AI_Platform-purple?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-April_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-04-13` | **Version:** 1.0.0

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## ✅ Availability and Verification (2026-12-04)

> The page's **Status** badge describes authoring progress only. Fabric MCP is a **family of servers with different stages**; see the catalogue in "Official Fabric MCP Servers and Tools". Verified **2026-12-04** on Microsoft Learn: Fabric Core MCP Server, Fabric IQ MCP server and data agent MCP tasks are **GA**; Eventhouse, Activator, operations agent, Warehouse, Ontology and DataFactory servers are **public preview**. Commercial documentation does not establish GCC or FedRAMP availability.

Hands-on walkthrough: [Copilot, MCP and industry](../tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/README.md) (created by the tutorial lanes).

---

## 🎯 Overview

The Fabric MCP Server is Microsoft Fabric's platform-level implementation of the **Model Context Protocol (MCP)** -- an open standard that lets AI agents discover, query, and govern Fabric items through a structured tool interface. Instead of requiring agents to call REST APIs directly or generate ad-hoc queries, the MCP Server exposes a curated set of tools that encapsulate Fabric operations with built-in authentication, authorization, and governance controls.

MCP transforms Microsoft Fabric from a data analytics platform into an **AI-accessible data platform**. Any MCP-compatible client -- Claude Desktop, Copilot Studio agents, custom Python applications, or Azure AI Foundry agents -- can connect to the Fabric MCP Server and interact with Lakehouses, Warehouses, Semantic Models, and Eventhouses using natural language or structured tool calls.

### Key Capabilities (across the server family; each server exposes a subset)

| Capability | Description |
|-----------|-------------|
| **Item Discovery** | Browse workspaces, list items by type, search across the Fabric tenant |
| **Schema Inspection** | Retrieve table schemas, column types, relationships, and descriptions |
| **Data Querying** | Execute read-only SQL against Lakehouses and Warehouses |
| **DAX Evaluation** | Run DAX queries against Power BI Semantic Models |
| **KQL Execution** | Query Eventhouse KQL databases for real-time analytics |
| **Governance Enforcement** | All operations respect RLS, CLS, sensitivity labels, and Purview policies |
| **Audit Logging** | Every MCP tool invocation is logged in the Fabric unified audit log |

### How Fabric MCP Fits in the AI Stack

```mermaid
flowchart TB
    subgraph Agents["🤖 AI Agents"]
        CL["Claude Desktop"]
        CS["Copilot Studio"]
        PY["Custom Python App"]
        AF["Azure AI Foundry"]
    end

    subgraph MCP["🔌 Fabric MCP Server"]
        REG["Tool Registry"]
        AUTH["Auth Layer<br/>Entra ID OAuth"]
        EXEC["Execution Engine"]
        GOV["Governance<br/>Enforcement"]
    end

    subgraph Fabric["🔷 Fabric Items"]
        LH["🏠 Lakehouse<br/>Delta Tables"]
        WH["🏢 Warehouse<br/>SQL Tables"]
        SM["📊 Semantic Model<br/>DAX Measures"]
        EH["⚡ Eventhouse<br/>KQL Databases"]
        OL["📦 OneLake<br/>File Storage"]
    end

    Agents -->|"MCP Protocol"| MCP
    REG --> AUTH --> EXEC --> GOV
    GOV --> Fabric

    style Agents fill:#27AE60,stroke:#1E8449,color:#fff
    style MCP fill:#6C3483,stroke:#4A235A,color:#fff
    style Fabric fill:#2471A3,stroke:#1A5276,color:#fff
```

### MCP vs. Direct API Access

| Aspect | Direct REST API | Fabric MCP Server |
|--------|----------------|-------------------|
| **Discovery** | Developer must know endpoint URLs and API versions | Agent discovers available tools and schemas dynamically |
| **Authentication** | Manual token management, bearer headers | Delegated OAuth via MCP session -- transparent to agent |
| **Query Generation** | Agent must generate syntactically correct SQL/DAX/KQL | Tools accept parameters; server handles query construction |
| **Governance** | Developer must implement RLS/CLS checks manually | Server enforces policies automatically before returning results |
| **Audit** | Custom logging required | Built-in audit trail in Fabric unified audit log |
| **Error Handling** | Raw HTTP errors, agent must parse | Structured MCP error responses with actionable messages |

---

## 🏗️ Architecture

The Fabric MCP Server runs as a managed service within the Fabric tenant. It exposes a standard MCP endpoint that any compatible client can connect to using Streamable HTTP transport.

### Component Architecture

```mermaid
flowchart LR
    subgraph Client["🤖 MCP Client"]
        LLM["Language Model<br/>(reasoning)"]
        MC["MCP Client SDK<br/>(tool calls)"]
    end

    subgraph Server["🔌 Fabric MCP Server"]
        TR["Tool Registry<br/>6 built-in tools"]
        AM["Auth Manager<br/>Entra ID delegation"]
        QE["Query Engine<br/>SQL / DAX / KQL"]
        GE["Governance Engine<br/>RLS, CLS, Labels"]
        AL["Audit Logger<br/>Unified Audit Log"]
    end

    subgraph Endpoints["🔷 Fabric Endpoints"]
        SQL_EP["SQL Analytics<br/>Endpoint"]
        XMLA_EP["XMLA Endpoint<br/>(Semantic Model)"]
        KQL_EP["KQL Endpoint<br/>(Eventhouse)"]
        REST_EP["Fabric REST API<br/>(Discovery)"]
    end

    subgraph Data["💾 Data Layer"]
        LH["Lakehouse<br/>Delta Tables"]
        WH["Warehouse<br/>SQL Tables"]
        SM["Semantic Model<br/>Measures"]
        EH["Eventhouse<br/>KQL Tables"]
    end

    Client -->|"MCP over HTTP"| Server
    TR --> AM --> QE --> GE --> AL
    QE --> SQL_EP --> LH
    QE --> SQL_EP --> WH
    QE --> XMLA_EP --> SM
    QE --> KQL_EP --> EH
    AM --> REST_EP

    style Client fill:#27AE60,stroke:#1E8449,color:#fff
    style Server fill:#6C3483,stroke:#4A235A,color:#fff
    style Endpoints fill:#E67E22,stroke:#CA6F1E,color:#fff
    style Data fill:#2471A3,stroke:#1A5276,color:#fff
```

### Request Flow

```mermaid
sequenceDiagram
    participant Agent as AI Agent
    participant MCP as Fabric MCP Server
    participant Entra as Entra ID
    participant Fabric as Fabric Engine
    participant Audit as Audit Log

    Agent->>MCP: MCP tool call (e.g., query_lakehouse)
    MCP->>Entra: Validate delegated token
    Entra-->>MCP: Token valid, scopes confirmed
    MCP->>MCP: Check governance policies (RLS, CLS, labels)
    MCP->>Fabric: Execute SQL/DAX/KQL query
    Fabric-->>MCP: Result set (rows filtered by RLS)
    MCP->>Audit: Log tool invocation + result metadata
    MCP-->>Agent: MCP response (structured data)

    Note over MCP,Fabric: Read-only operations only
    Note over MCP,Audit: Every call is audited
```

### Connection Topology

The MCP Server supports multiple simultaneous client connections, each authenticated independently. This enables multi-agent architectures where specialized agents query different Fabric items through the same server.

```mermaid
flowchart TB
    subgraph Agents["🤖 Agent Pool"]
        A1["Compliance Agent<br/>queries CTR/SAR tables"]
        A2["Analytics Agent<br/>queries performance KPIs"]
        A3["Operations Agent<br/>queries real-time telemetry"]
    end

    subgraph MCP["🔌 Fabric MCP Server"]
        S["Shared Server<br/>Tenant-level"]
    end

    subgraph Workspaces["🔷 Fabric Workspaces"]
        W1["ws-gaming-compliance"]
        W2["ws-gaming-analytics"]
        W3["ws-gaming-operations"]
    end

    A1 -->|"Session 1"| S --> W1
    A2 -->|"Session 2"| S --> W2
    A3 -->|"Session 3"| S --> W3

    style Agents fill:#27AE60,stroke:#1E8449,color:#fff
    style MCP fill:#6C3483,stroke:#4A235A,color:#fff
    style Workspaces fill:#2471A3,stroke:#1A5276,color:#fff
```

---

## ⚙️ Official Fabric MCP Servers and Tools

Microsoft documents a **family** of Fabric MCP servers rather than one server. Verified **2026-12-04** against [Microsoft Fabric MCP servers](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/fabric-mcp-servers-list).

### Remote servers (Microsoft hosted, Microsoft Entra ID sign-in, Streamable HTTP)

| Server | Use it to | Stage | Official source |
|---|---|---|---|
| Fabric Core MCP Server (`https://api.fabric.microsoft.com/v1/mcp/core`) | Search the OneLake catalog; manage workspaces, roles, folders, items, item definitions, capacities (list), OneLake shortcuts, data access roles and workspace OneLake settings | **GA** (September 2026) | [Core overview](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/core-remote/overview-core-mcp-server), [tools reference](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/core-remote/tools-core-mcp-server) |
| Fabric IQ MCP server | Discover Power BI reports and semantic models, inspect metadata, run DAX queries | **GA** (September 2026) | [Fabric IQ MCP](https://learn.microsoft.com/fabric/iq/connectors/fabric-iq-mcp) |
| Fabric data agent as an MCP server | Ask a published data agent questions (single tool; tasks GA) | **GA** (tasks, September 2026) | [Data agent MCP](https://learn.microsoft.com/fabric/data-science/data-agent-mcp-server) |
| Eventhouse MCP server | Schema discovery and KQL against Eventhouse | Public preview | [MCP in RTI](https://learn.microsoft.com/fabric/real-time-intelligence/mcp-overview) |
| Activator MCP server | Create and manage monitoring rules with email or Teams actions | Public preview | same |
| Operations agent MCP server | Configure instructions, generate playbooks, manage monitoring | Public preview | [Operations agent MCP](https://learn.microsoft.com/fabric/real-time-intelligence/mcp-remote-operations-agent) |
| Fabric Data Warehouse MCP server | T-SQL against a warehouse or SQL analytics endpoint | Public preview (the `sqldw-cli` diagnostics skill is GA) | [Warehouse MCP](https://learn.microsoft.com/fabric/data-warehouse/data-warehouse-mcp-server) |
| Ontology MCP server | Give agents the entities, relationships and definitions of an ontology | Public preview (stage inherited from ontology) | [Ontology MCP](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-mcp-server) |
| Power BI Authoring (remote) | Author semantic models in Fabric workspaces | See Power BI docs | [Power BI authoring MCP](https://learn.microsoft.com/power-bi/developer/mcp/power-bi-authoring-mcp) |

### Local and self-hosted servers

| Server | Use it to | Official source |
|---|---|---|
| Fabric MCP Server (local) | Develop with offline API docs, OneLake files and tables, core operations and Data Factory tools | [Local MCP server](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/pro-dev-local/overview-local-mcp-server) |
| Real-Time Intelligence MCP server (local, open source) | Eventhouse, Eventstreams, Activator, maps and Azure Data Explorer | [RTI local server](https://learn.microsoft.com/fabric/real-time-intelligence/mcp-local-server) |
| DataFactory MCP server (GitHub project, preview) | Manage connections, dataflows, pipelines, copy jobs, Airflow jobs | [microsoft/DataFactory.MCP](https://github.com/microsoft/DataFactory.MCP) |

### How tool calls are governed

An agent can do only what its Entra identity (user or service principal) is allowed to do under Fabric RBAC. The Fabric IQ MCP server uses delegated `Item.Read.All` and `Item.Execute.All` permissions and is not available in sovereign clouds. Tool names and parameters are defined by each server; read the server's tools reference rather than assuming names. Microsoft's guidance applies to all of them: enable Entra authentication, apply least-privilege RBAC, and review any client or model that may process data outside Fabric's compliance boundary.

---

## 🔌 Integration Patterns

### Pattern 1: Desktop or editor MCP client

Connect a client that supports Streamable HTTP and Microsoft Entra sign-in (for example VS Code with GitHub Copilot) to a hosted server:

1. In the client, add an **HTTP** MCP server.
2. Paste the server URL from the catalogue above (for example the Fabric Core server `https://api.fabric.microsoft.com/v1/mcp/core`).
3. Sign in with an Entra account when prompted; the agent then acts with that account's Fabric permissions.
4. Ask a question; the client chooses which tool to call from the list the server advertises.

### Pattern 2: Copilot Studio or Foundry agent

Remote servers are intended for cloud agent platforms. In Copilot Studio or Microsoft Foundry add the remote server URL as an MCP tool, authenticate with Entra, and restrict the allowed tools to the minimum the scenario needs. For ontology and data agents, follow the Foundry integration documentation for the selected item because authentication and capacity requirements differ per server.

### Pattern 3: Custom Python MCP client

The pattern below follows the official data agent sample (MCP Python SDK plus `azure-identity`); the same approach works for any server above. Request a token for `https://api.fabric.microsoft.com/.default`, discover the tools the server advertises, and call the one you need.

```python
import asyncio

from azure.identity import AzureCliCredential
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

mcp_url = "https://api.fabric.microsoft.com/v1/mcp/core"  # or another server URL from the catalogue
credential = AzureCliCredential()

async def list_server_tools():
    token = credential.get_token("https://api.fabric.microsoft.com/.default")
    headers = {"Authorization": f"Bearer {token.token}"}
    async with streamablehttp_client(mcp_url, headers=headers) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            for tool in tools.tools:
                print(tool.name, "-", tool.description)

asyncio.run(list_server_tools())
```

> Note: the token is a credential. Keep it out of source control and logs. Some servers (for example the data agent MCP server) do not support dynamic client registration, so the client must obtain and attach a Fabric token itself.

### Pattern 4: Azure AI Foundry Agent

!!! warning "Illustrative tool names"
    Tool names such as `query_lakehouse`, `evaluate_dax`, `discover_items` and `get_schema` in the scenarios below are **illustrative placeholders** from an earlier design draft. They are not tool names published by Microsoft. Use them only to follow the conversational flow and look up the real tool names in each server's tools reference.


Create an Azure AI Foundry agent that uses the Fabric MCP Server as a grounding tool alongside Azure OpenAI models.

```python
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import FabricTool

client = AIProjectClient(
    credential=DefaultAzureCredential(),
    project="casino-ai-agent"
)

# Create agent with Fabric MCP tool
agent = client.agents.create_agent(
    model="gpt-4o",
    name="Casino Analytics Agent",
    instructions="""
        You are a casino analytics agent with access to Microsoft Fabric data
        through MCP tools. Use query_lakehouse for SQL queries against Delta
        tables, evaluate_dax for semantic model measures, and get_schema to
        understand table structures before querying.
    """,
    tools=[
        FabricTool(
            fabric_connection_id="<fabric-connection-resource-id>"
        )
    ]
)
```

### Pattern 5: Multi-Tool Agent Workflow

Agents can chain multiple MCP tool calls to answer complex questions. The Fabric MCP Server maintains session context so agents can reference schemas discovered in earlier calls.

```mermaid
sequenceDiagram
    participant User
    participant Agent as AI Agent
    participant MCP as Fabric MCP Server

    User->>Agent: "Which compliance filings are overdue?"
    Agent->>MCP: discover_items(item_type="Lakehouse")
    MCP-->>Agent: lh_bronze, lh_silver, lh_gold
    Agent->>MCP: get_schema(item="lh_gold", table="gold_compliance_ctr")
    MCP-->>Agent: Schema with columns: filing_type, due_date, status...
    Agent->>MCP: query_lakehouse(query="SELECT * FROM gold_compliance_ctr WHERE status = 'pending' AND due_date < GETDATE()")
    MCP-->>Agent: 3 overdue filings
    Agent->>User: "There are 3 overdue compliance filings:\n1. CTR for Player P-123 (due April 10)\n2. SAR for Player P-456 (due April 8)\n3. W-2G for Player P-789 (due April 11)"
```

---

## 🔐 Authentication & Governance

### Authentication Flow

The Fabric MCP Server uses **Entra ID OAuth 2.0 delegated authentication**. The agent operates under the identity of the signed-in user, meaning all data access is scoped to what that user is authorized to see.

```mermaid
flowchart LR
    subgraph Client["🤖 MCP Client"]
        AG["AI Agent"]
    end

    subgraph Auth["🔐 Entra ID"]
        TOK["Token Validation"]
        SCOPE["Scope Verification<br/>Fabric.Read, Dataset.Read"]
    end

    subgraph Server["🔌 Fabric MCP Server"]
        DEL["Delegated Identity<br/>(user context)"]
    end

    subgraph Governance["🛡️ Governance"]
        RLS["Row-Level Security"]
        CLS["Column-Level Security"]
        SL["Sensitivity Labels"]
        PUR["Purview Policies"]
    end

    subgraph Data["💾 Data"]
        D["Filtered Results"]
    end

    AG -->|"Bearer token"| Auth --> DEL --> Governance --> D

    style Auth fill:#C0392B,stroke:#922B21,color:#fff
    style Governance fill:#E67E22,stroke:#CA6F1E,color:#fff
    style Server fill:#6C3483,stroke:#4A235A,color:#fff
```

### Required Permissions

| Server | Permission model |
|---|---|
| Fabric Core MCP Server | Fabric RBAC of the signed-in user or service principal; see [Authentication and permissions](https://learn.microsoft.com/rest/api/fabric/articles/mcp-servers/core-remote/permissions-core-mcp-server) |
| Fabric IQ MCP server | Delegated `Item.Read.All` and `Item.Execute.All`; Entra work or school account |
| Data agent MCP server | Access to the workspace and published data agent, plus read access to each data source |
| RTI remote servers | The user's Fabric RBAC on the Eventhouse, Activator or operations agent items |

### Governance Enforcement

Every MCP tool invocation passes through the governance engine before data is returned:

| Governance Layer | Enforcement | Example |
|-----------------|-------------|---------|
| **Row-Level Security (RLS)** | Rows filtered per user's RLS role | Floor Manager sees only their floor's machines |
| **Column-Level Security (CLS)** | Sensitive columns masked or excluded | SSN column returns `****` |
| **Sensitivity Labels** | Label metadata included in response; agent can choose to restrict display | `Highly Confidential` label on compliance tables |
| **Purview Data Policies** | Access denied if user lacks Purview read permission on the data asset | Federal agency data governed by Purview policy |
| **Workspace Permissions** | Agent can only access workspaces where the user has Viewer+ role | Cross-workspace queries respect workspace membership |

### Sensitivity Label Handling

The MCP Server includes sensitivity label metadata in every response. Agents should use this information to determine how to present data:

```json
{
    "governance": {
        "sensitivity_label": "Highly Confidential",
        "label_tooltip": "Contains PII and financial data subject to NIGC MICS compliance",
        "rls_applied": true,
        "cls_columns_masked": ["ssn", "credit_card_number"],
        "purview_policy": "casino-compliance-read"
    }
}
```

> ⚠️ **Warning**: The MCP Server enforces data access but does not control how the agent displays results to the user. Agent developers must implement appropriate handling of sensitivity labels and masked columns in their agent logic. Never configure agents to reveal masked PII.

### Audit Trail

All MCP tool invocations are logged in the Fabric unified audit log:

```kql
// Query MCP audit events for the last 24 hours
FabricAuditLogs
| where Activity startswith "MCP."
| where Timestamp > ago(24h)
| project
    Timestamp,
    Activity,
    UserId,
    WorkspaceName,
    ItemName,
    ToolName = extractjson("$.ToolName", AdditionalData),
    QueryText = extractjson("$.Query", AdditionalData),
    RowsReturned = toint(extractjson("$.RowsReturned", AdditionalData)),
    ExecutionTimeMs = toint(extractjson("$.ExecutionTimeMs", AdditionalData)),
    SensitivityLabel = extractjson("$.SensitivityLabel", AdditionalData)
| order by Timestamp desc
```

### Compliance Alignment

| Framework | MCP Consideration |
|-----------|------------------|
| **NIGC MICS** | MCP queries against compliance tables filtered per gaming floor authorization; all agent access is audited |
| **FedRAMP** | Federal tenants must configure MCP Server with US-region data boundary; cross-region queries blocked |
| **HIPAA** | CLS masks PHI columns in MCP responses; Tribal Healthcare workspace requires explicit consent |
| **PCI DSS** | Credit card columns always masked by CLS; MCP cannot return raw card data |
| **SOX** | Audit log retention for MCP events aligned with financial reporting requirements |

---

## 🎰 Casino Implementation

!!! warning "Illustrative tool names"
    Tool names such as `query_lakehouse`, `evaluate_dax`, `discover_items` and `get_schema` in the scenarios below are **illustrative placeholders** from an earlier design draft. They are not tool names published by Microsoft. Use them only to follow the conversational flow and look up the real tool names in each server's tools reference.


Casino operators can deploy AI agents that use the Fabric MCP Server to answer natural language questions about gaming floor performance, player analytics, and compliance status.

### Compliance Officer Agent

A compliance officer agent monitors CTR filings, SAR patterns, and W-2G events using natural language queries routed through the MCP Server.

```mermaid
flowchart TB
    subgraph Agent["🤖 Compliance Agent"]
        CO["Compliance Officer<br/>asks questions"]
        LLM["Language Model<br/>generates MCP calls"]
    end

    subgraph MCP["🔌 Fabric MCP Server"]
        QE["Query Engine"]
    end

    subgraph Data["💾 Compliance Data"]
        CTR["gold_compliance_ctr<br/>CTR filings ≥ $10K"]
        SAR["gold_compliance_sar<br/>Structuring patterns"]
        W2G["gold_compliance_w2g<br/>Jackpot W-2G filings"]
        PLAYER["gold_player_value<br/>Player profiles"]
    end

    CO --> LLM --> MCP --> Data

    style Agent fill:#27AE60,stroke:#1E8449,color:#fff
    style MCP fill:#6C3483,stroke:#4A235A,color:#fff
    style Data fill:#2471A3,stroke:#1A5276,color:#fff
```

**Example Conversations:**

| User Question | MCP Tool | Generated Query | Response |
|--------------|----------|----------------|----------|
| "How many CTR filings were submitted this month?" | `query_lakehouse` | `SELECT COUNT(*) FROM gold_compliance_ctr WHERE filing_date >= '2026-04-01'` | "There have been 47 CTR filings submitted in April 2026." |
| "Show me players with potential structuring patterns" | `query_lakehouse` | `SELECT player_id, transaction_count, total_amount FROM gold_compliance_sar WHERE detection_date >= DATEADD(DAY, -7, GETDATE())` | Table of 5 players with 3+ transactions between $8K-$9.9K |
| "What was the largest W-2G payout this week?" | `query_lakehouse` | `SELECT TOP 1 * FROM gold_compliance_w2g WHERE payout_date >= DATEADD(DAY, -7, GETDATE()) ORDER BY payout_amount DESC` | "$42,350 jackpot on machine SL-7833 (Lightning Link)" |
| "What's the risk score for Player P-12345?" | `evaluate_dax` | DAX calculating composite risk score from semantic model measures | "Player P-12345 has a risk score of 78/100 (High) based on transaction velocity, amount patterns, and visit frequency." |

### Floor Manager Agent

A floor manager agent provides real-time operational intelligence about slot machine performance, utilization, and maintenance needs.

```python
# Floor Manager Agent - Composite Query Pattern
# Agent chains multiple MCP calls to build a comprehensive floor report

# Step 1: Get current floor utilization
utilization = await session.call_tool("query_lakehouse", {
    "lakehouse_name": "lh_gold",
    "query": """
        SELECT floor_location, COUNT(*) as total_machines,
               SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END) as active,
               SUM(CASE WHEN status = 'error' THEN 1 ELSE 0 END) as errors
        FROM gold_slot_status_current
        GROUP BY floor_location
    """
})

# Step 2: Get revenue performance vs. targets
revenue = await session.call_tool("evaluate_dax", {
    "semantic_model_name": "sm-casino-gaming",
    "dax_expression": """
        EVALUATE
        ADDCOLUMNS(
            VALUES('Location'[FloorLocation]),
            "ActualRevenue", [Total Revenue],
            "TargetRevenue", [Revenue Target],
            "VariancePct", [Revenue Variance %]
        )
    """
})

# Step 3: Get machines needing maintenance
maintenance = await session.call_tool("query_lakehouse", {
    "lakehouse_name": "lh_gold",
    "query": """
        SELECT machine_id, error_code, last_error_time,
               DATEDIFF(MINUTE, last_error_time, GETDATE()) as minutes_since_error
        FROM gold_slot_performance
        WHERE status = 'error'
        ORDER BY last_error_time DESC
    """
})
```

### Slot Performance Analysis

| Scenario | MCP Flow | Expected Output |
|----------|----------|-----------------|
| Hourly revenue trend | `get_schema` → `query_lakehouse` (time-series SQL) | Time-series chart data for last 24 hours |
| Underperforming machines | `query_lakehouse` (hold_pct < 5% filter) | Table of machines below threshold with location |
| Denomination mix analysis | `evaluate_dax` (SUMMARIZE by denomination) | Breakdown of revenue by coin denomination |
| Player session deep-dive | `query_lakehouse` (join player + session tables) | Player activity timeline with wager totals |

---

## 🏛️ Federal Agency Implementation

!!! warning "Illustrative tool names"
    Tool names such as `query_lakehouse`, `evaluate_dax`, `discover_items` and `get_schema` in the scenarios below are **illustrative placeholders** from an earlier design draft. They are not tool names published by Microsoft. Use them only to follow the conversational flow and look up the real tool names in each server's tools reference.


Federal agencies can deploy a cross-agency data assistant that uses the Fabric MCP Server to query multiple agency Lakehouses while respecting sensitivity labels and Purview data policies.

### Cross-Agency Data Assistant

```mermaid
flowchart TB
    subgraph Agent["🤖 Federal Data Assistant"]
        AN["Agency Analyst"]
        LLM["Language Model"]
    end

    subgraph MCP["🔌 Fabric MCP Server"]
        GOV["Governance Engine<br/>Sensitivity Labels<br/>Purview Policies"]
    end

    subgraph Agencies["🏛️ Agency Workspaces"]
        USDA["ws-usda<br/>lh_gold_usda<br/>🏷️ Official Use Only"]
        SBA["ws-sba<br/>lh_gold_sba<br/>🏷️ CUI"]
        NOAA["ws-noaa<br/>lh_gold_noaa<br/>🏷️ Public"]
        EPA["ws-epa<br/>lh_gold_epa<br/>🏷️ Official Use Only"]
        DOI["ws-doi<br/>lh_gold_doi<br/>🏷️ Public"]
    end

    Agent -->|"MCP Protocol"| MCP --> Agencies

    style Agent fill:#27AE60,stroke:#1E8449,color:#fff
    style MCP fill:#6C3483,stroke:#4A235A,color:#fff
    style Agencies fill:#2471A3,stroke:#1A5276,color:#fff
```

### Agency-Specific Query Examples

#### USDA -- Crop Production Analysis

```
User: "Compare corn yield per acre across the top 5 producing states for 2025"

Agent → MCP:
  Tool: discover_items(workspace_id="ws-usda", item_type="Lakehouse")
  Tool: get_schema(item="lh_gold_usda", table="gold_usda_crop_rankings")
  Tool: query_lakehouse(query="
      SELECT state, commodity, yield_per_acre, total_production
      FROM gold_usda_crop_rankings
      WHERE commodity = 'CORN' AND year = 2025
      ORDER BY total_production DESC
      OFFSET 0 ROWS FETCH NEXT 5 ROWS ONLY
  ")
```

#### SBA -- Loan Program Analysis

```
User: "What was the total PPP loan disbursement by state in Q1 2026?"

Agent → MCP:
  Tool: query_lakehouse(
      lakehouse="lh_gold_sba",
      query="
          SELECT state, COUNT(*) as loan_count,
                 SUM(loan_amount) as total_disbursed,
                 AVG(loan_amount) as avg_loan
          FROM gold_sba_ppp_loans
          WHERE disbursement_date BETWEEN '2026-01-01' AND '2026-03-31'
          GROUP BY state
          ORDER BY total_disbursed DESC
      "
  )
```

#### NOAA -- Storm Event Analysis

```
User: "How many severe weather events occurred in Texas in the last 30 days?"

Agent → MCP:
  Tool: query_lakehouse(
      lakehouse="lh_gold_noaa",
      query="
          SELECT event_type, COUNT(*) as event_count,
                 MAX(damage_property) as max_property_damage
          FROM gold_noaa_storm_events
          WHERE state = 'TEXAS'
            AND event_date >= DATEADD(DAY, -30, GETDATE())
            AND severity IN ('Severe', 'Extreme')
          GROUP BY event_type
          ORDER BY event_count DESC
      "
  )
```

#### EPA -- Toxic Release Investigation

```
User: "Which facilities in Ohio had the highest toxic air releases in 2025?"

Agent → MCP:
  Tool: query_lakehouse(
      lakehouse="lh_gold_epa",
      query="
          SELECT facility_name, city, chemical_name,
                 SUM(release_amount_lbs) as total_lbs
          FROM gold_epa_tri_releases
          WHERE state = 'OH' AND year = 2025
            AND release_medium = 'Air'
          GROUP BY facility_name, city, chemical_name
          ORDER BY total_lbs DESC
      "
  )
```

#### DOI -- Earthquake Monitoring

```
User: "Show me all earthquakes above magnitude 4.0 in the Pacific Northwest this month"

Agent → MCP:
  Tool: query_lakehouse(
      lakehouse="lh_gold_doi",
      query="
          SELECT event_id, magnitude, depth_km, latitude, longitude,
                 region, event_date
          FROM gold_doi_earthquake_events
          WHERE magnitude >= 4.0
            AND latitude BETWEEN 42.0 AND 49.0
            AND longitude BETWEEN -125.0 AND -116.0
            AND event_date >= '2026-04-01'
          ORDER BY magnitude DESC
      "
  )
```

### Sensitivity Label Enforcement

The cross-agency assistant respects per-workspace sensitivity labels. When an analyst without CUI clearance queries the SBA workspace (labeled `CUI`), the MCP Server returns an access denied response:

```json
{
    "status": "error",
    "error_code": "GOVERNANCE_DENIED",
    "message": "Access denied. The item 'lh_gold_sba' has sensitivity label 'CUI' and the current user does not have the required Purview policy permission.",
    "sensitivity_label": "CUI",
    "required_permission": "purview:sba-cui-reader"
}
```

### FISMA Audit Trail

Federal agency MCP usage is logged for FISMA compliance:

```kql
// FISMA-aligned MCP audit report for federal workspaces
FabricAuditLogs
| where Activity startswith "MCP."
| where WorkspaceName startswith "ws-"
| where WorkspaceName in ("ws-usda", "ws-sba", "ws-noaa", "ws-epa", "ws-doi")
| project
    Timestamp,
    UserId,
    AgencyWorkspace = WorkspaceName,
    Tool = extractjson("$.ToolName", AdditionalData),
    ItemAccessed = ItemName,
    SensitivityLabel = extractjson("$.SensitivityLabel", AdditionalData),
    AccessResult = case(
        Activity endswith "Denied", "DENIED",
        "GRANTED"),
    RowsReturned = toint(extractjson("$.RowsReturned", AdditionalData))
| order by Timestamp desc
```

---

## 📊 Advanced Scenarios

!!! warning "Illustrative tool names"
    Tool names such as `query_lakehouse`, `evaluate_dax`, `discover_items` and `get_schema` in the scenarios below are **illustrative placeholders** from an earlier design draft. They are not tool names published by Microsoft. Use them only to follow the conversational flow and look up the real tool names in each server's tools reference.


### Real-Time Intelligence via MCP

Agents can query Eventhouse KQL databases through the MCP Server for real-time operational insights. This extends the six core tools with KQL execution capability when an Eventhouse is available.

```python
# Agent querying real-time slot telemetry via Eventhouse MCP
result = await session.call_tool("query_lakehouse", {
    "lakehouse_name": "evh-casino-operations",
    "query": """
        SlotTelemetryRaw
        | where Timestamp > ago(15m)
        | where EventType == 'error'
        | summarize ErrorCount = count() by MachineId, FloorLocation
        | where ErrorCount >= 3
        | order by ErrorCount desc
    """
})
```

### Semantic Model Measure Evaluation

Agents can evaluate complex DAX measures to provide KPI-level insights without requiring the user to understand measure definitions:

```python
# Agent evaluating year-over-year revenue comparison
result = await session.call_tool("evaluate_dax", {
    "semantic_model_name": "sm-casino-gaming",
    "dax_expression": """
        EVALUATE
        ADDCOLUMNS(
            SUMMARIZE('Calendar', 'Calendar'[MonthName]),
            "CurrentYear", CALCULATE([Total Revenue],
                TREATAS(VALUES('Calendar'[Month]), 'Calendar'[Month])),
            "PriorYear", CALCULATE([Total Revenue],
                SAMEPERIODLASTYEAR('Calendar'[Date]))
        )
    """
})
```

### Multi-Workspace Discovery

Agents can discover and query across multiple workspaces to build cross-functional reports:

```python
# Discover all Gold-layer Lakehouses across the tenant
all_items = await session.call_tool("discover_items", {
    "search_query": "gold",
    "item_type": "Lakehouse",
    "include_schema": True
})

# Build a unified view of available gold tables
for item in all_items["items"]:
    print(f"Workspace: {item['workspace']}")
    print(f"  Lakehouse: {item['name']}")
    print(f"  Tables: {', '.join(item['tables'])}")
    print(f"  Label: {item['sensitivity_label']}")
```

---

## ⚠️ Limitations

### Current Limitations

| Limitation | Details | Workaround |
|-----------|---------|-----------|
| **Stage differs by server** | Core, Fabric IQ and data agent MCP are GA; RTI remote servers, the Warehouse server, the Ontology server and the DataFactory server are preview | Check the catalogue before promising production use |
| **Compliance boundary** | The MCP client or model may process data outside Fabric's compliance boundary | Review the client's data handling terms |
| **Autonomous clients** | A misconfigured client can run destructive operations that its identity is allowed to run | Least-privilege RBAC; restrict allowed tools |
| **Sovereign clouds** | The Fabric IQ MCP server is not available in sovereign clouds; Fabric IQ items are not supported in GCC High. Commercial docs do not establish GCC or FedRAMP availability | Verify for your environment |
| **Data agent MCP** | Single tool; published agent required; no dynamic client registration | Attach a Fabric bearer token in the client |

> 📝 **Note**: Earlier revisions of this page described a single "Fabric MCP Server" with six built-in tools, a per-tenant endpoint, rate limits of 60 calls per minute, 10,000-row limits and an "Expected GA" roadmap. None of those details appear in Microsoft Learn and they were removed on 2026-12-04.

---

## 📚 References

| Resource | URL |
|----------|-----|
| Fabric MCP Server Overview | https://learn.microsoft.com/fabric/governance/mcp-server-overview |
| Model Context Protocol Specification | https://modelcontextprotocol.io/specification |
| Entra ID OAuth for Fabric | https://learn.microsoft.com/fabric/security/fabric-api-permissions |
| Fabric REST API Reference | https://learn.microsoft.com/rest/api/fabric/core |
| Purview Data Governance | https://learn.microsoft.com/purview/governance-overview |
| Fabric Unified Audit Log | https://learn.microsoft.com/fabric/admin/track-user-activities |
| MCP Python SDK | https://github.com/modelcontextprotocol/python-sdk |
| Azure AI Foundry Agents | https://learn.microsoft.com/azure/ai-services/agents/overview |

---

## 🔗 Related Documents

- [Data Agents](data-agents.md) -- AI agents that leverage Fabric MCP for data access
- [Fabric IQ](fabric-iq.md) -- Natural language querying powered by the same semantic layer
- [Real-Time Intelligence](real-time-intelligence.md) -- RTI data accessible via MCP Eventhouse tools
- [OneLake Security](onelake-security.md) -- Fine-grained security enforced by MCP governance engine
- [Data Governance Deep Dive](../best-practices/data-governance-deep-dive.md) -- Purview policies and sensitivity labels
- [Architecture](../architecture.md) -- System architecture overview

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Data Engineering, AI Platform, Security, Compliance
> - **Classification**: Internal
> - **Next Review**: 2026-07-13
