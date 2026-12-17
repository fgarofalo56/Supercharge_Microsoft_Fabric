---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Fabric Data Agent API — Programmatic Agent Management
type: feature
---
# 🔌 Fabric Data Agent API — Programmatic Agent Management

<div align="center" markdown>

**Build, Manage, and Invoke Data Agents from CI/CD, Custom Apps, and Backend Services**

![Category](https://img.shields.io/badge/Category-AI_%26_ML-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-17` | **Version:** 1.0.0

---

## ✅ Availability and Verification (2026-12-17)

> The **Status** badge describes authoring progress only. Stage labels were verified **2026-12-17** on Microsoft Learn, where each linked article was read on that date. Conflict note: the AI and Copilot release-status page lists data agent as Preview while the [data agent concepts](https://learn.microsoft.com/fabric/data-science/concept-data-agent) article says generally available; this page follows the specific article.

| Capability | Stage | Official source | Restrictions |
|---|---|---|---|
| Data agent core | **GA** | [Concepts](https://learn.microsoft.com/fabric/data-science/concept-data-agent) | F2+ or P1+; cross-geo AI settings |
| Data agent as MCP server, including MCP tasks for long-running questions | **GA** (September 2026) | [MCP server](https://learn.microsoft.com/fabric/data-science/data-agent-mcp-server) | Published agent; bearer token for `https://api.fabric.microsoft.com/.default`; no dynamic client registration; responses may leave Fabric's compliance boundary depending on the client |
| Python SDK and evaluation | Public preview | [SDK](https://learn.microsoft.com/fabric/data-science/fabric-data-agent-sdk) | Python 3.10+; management plane |
| Service principal authentication | Public preview | [Service principal](https://learn.microsoft.com/fabric/data-science/data-agent-service-principal) | Tenant setting; not for KQL-backed agents; no managed identities |
| Microsoft Foundry Agent Service tool (earlier Fabric tool) | **Deprecated**; not supported from 2026-11-06 | [Foundry](https://learn.microsoft.com/fabric/data-science/data-agent-foundry) | Replaced by the Fabric IQ (OneLake Catalog) tool; read 2026-12-17; the matrix row `intel-data-agent-foundry-service` agrees |
| Foundry agent with the Fabric IQ tool (MCP endpoint) | Public preview | [Fabric IQ in Foundry](https://learn.microsoft.com/fabric/data-science/data-agent-foundry-fabric-iq) | Read 2026-12-17; several data agents per Foundry agent; same tenant; the matrix row `intel-data-agent-foundry-fabric-iq-tool` agrees |
| Data agent runtimes (standard and preview) | Standard runtime GA; preview runtime holds the preview features | [Runtime](https://learn.microsoft.com/fabric/data-science/data-agent-runtime) | Read 2026-12-17; switch with `update_configuration(enable_preview_features=True)`; the matrix row `intel-data-agent-runtime-standard-and-preview` is one public-preview row for both, see [Data agents](data-agents.md) |
| Code interpreter tool | Public preview | [Code interpreter](https://learn.microsoft.com/fabric/data-science/data-agent-code-interpreter) | Read 2026-12-17; SDK setting `codeInterpreterEnabled`; the matrix row `intel-data-agent-code-interpreter` agrees |
| Agent feedback from Microsoft Copilot | Public preview | [User feedback](https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-copilot-feedback) | Read 2026-12-17; `list_feedback()` in `fabric-data-agent-sdk`; the matrix row `intel-data-agent-copilot-user-feedback` agrees |
| Agent 365 observability | No stage stated on the article | [Agent 365](https://learn.microsoft.com/fabric/data-science/fabric-data-agent-agent-365-observability) | Read 2026-12-17; the article says the tenant setting applies to supported agents that are generally available or in preview; the matrix row `intel-data-agent-agent-365-observability` says ga on the missing label alone |

The other rows of this extension (Azure AI Search source, semantic model configuration and templates, Build agent with AI and the authoring skill) are covered with their stages in [Data agents](data-agents.md#capabilities-read-on-2026-12-17).

Hands-on walkthrough: [Data agents and operations agent](../tutorials/capability-refresh/intelligence/05-data-agents-operations-agent/README.md) (created by the tutorial lanes).

### Querying a published agent through MCP

After you publish, open the agent settings, **Model Context Protocol** tab, and copy the server URL. It has the form `https://api.fabric.microsoft.com/v1/mcp/workspaces/{WorkspaceId}/dataagents/{DataAgentId}/agent` and exposes a single tool; the agent description becomes the tool description. Clients that support the `io.modelcontextprotocol/tasks` extension receive a task identifier for slow questions and poll with `tasks/get` (cancel with `tasks/cancel`); other clients get a normal response. Use a bearer token for the user or service principal. For a runnable client, use the Python sample in [Data agent as an MCP server](https://learn.microsoft.com/fabric/data-science/data-agent-mcp-server).

---

## 🎯 Overview

The **Fabric data agent Python SDK (public preview)** and the published-agent **MCP endpoint** let you manage and query data agents **programmatically** — from local development, CI/CD pipelines, internal portals, containers, Azure Functions, and backend services. The SDK is a management-plane tool (create, configure, publish); the MCP endpoint is the runtime surface for asking questions. Together they turn data agents from portal-only artifacts into automatable platform resources.

Data agents can also be invoked as a tool from an agent built in Microsoft Foundry, where the Fabric data agent handles the query over enterprise data while the Foundry agent handles orchestration and response generation. The current route is the Fabric IQ (OneLake Catalog) tool. The earlier Fabric tool is deprecated and unsupported from 2026-11-06.

### What You Can Automate

| Scenario | How the API Helps |
|----------|-------------------|
| **CI/CD for agents** | Create, update, and publish data agents as part of deployment pipelines |
| **Environment promotion** | Replicate agent configurations across dev/test/prod workspaces |
| **Custom chat surfaces** | Embed governed Q&A in internal portals and line-of-business apps |
| **Backend integration** | Invoke agents from Azure Functions, containers, and backend services |
| **Foundry orchestration** | Use the data agent as a Fabric IQ tool in multi-step Foundry agent workflows |

---

## 🏗️ Foundry agent integration

The earlier integration, which connected one data agent to a Foundry agent through the Microsoft Fabric tool with a workspace ID and artifact ID, is retired. Learn says: "This integration is retiring and replaced by the Fabric IQ (OneLake Catalog) tool. Starting November 6, 2026, it won't be supported." Foundry agents that still use it must move to Fabric IQ ([article read 2026-12-17](https://learn.microsoft.com/fabric/data-science/data-agent-foundry)). The REST example and the connection steps that this page used to show for that method have been removed.

The replacement works like this ([Learn, read 2026-12-17](https://learn.microsoft.com/fabric/data-science/data-agent-foundry-fabric-iq), labelled preview):

1. Build and publish a Fabric data agent in the Fabric portal. Only published agents are listed.
2. In the Foundry agent, add the Fabric IQ (OneLake Catalog) tool and pick the data agent from the catalog, filtered by type Data agent. Add more data agents the same way; one Foundry agent can call several.
3. Name each data agent in the Foundry agent instructions and say which questions it answers, then save the agent.
4. In code, pass the data agent's MCP endpoint as `server_url`, in the form `https://{host}/v1/mcp/workspaces/{workspaceId}/dataagents/{dataAgentId}/agent`, and the resource ID of the Fabric IQ project connection as `project_connection_id`. Python, C#, JavaScript and REST are supported; the Java SDK is not. Code samples are in [Connect agents to Microsoft Fabric with Fabric IQ](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/fabric-iq).

### Identity passthrough and access control

The connection uses delegated user authentication, so the request runs as the signed-in user and Fabric applies that user's permissions:

- Give each end user access to the Fabric data agent and its underlying data sources, or the tool call fails
- User identity is what the Foundry route uses. Service principal authentication for calling a published data agent directly is a separate public preview capability (see above); it is not the Foundry tool path
- Row-level and column-level security continue to apply

### Minimum Permissions by Data Source

| Data source | Minimum permission |
|-------------|-------------------|
| Power BI semantic model | Read (RLS/CLS still apply) |
| Lakehouse | Read on the lakehouse item (and table access, if enforced) |
| Warehouse | Read (`SELECT` on relevant tables) |
| KQL database | Reader role on the database |
| Mirrored database | Read access to the mirrored database and its selected data |
| Ontology | Read access to the ontology and its bound data sources |
| Microsoft Graph | Delegated access to the M365 content requested by the signed-in user |

---

## ⚙️ Prerequisites

1. **Paid F2 or higher** Fabric capacity, or Power BI Premium P1+ with Fabric enabled
2. **Published** Fabric data agent (unpublished agents can't be invoked)
3. Data agent and Foundry project in the **same tenant**, with the same account signed in to Fabric and Foundry
4. Data agent and its data sources on capacities in the **same region** — cross-region queries fail
5. `Foundry User` role to build and test a Foundry agent, and `Foundry Project Manager` to create the Fabric IQ connection (per the Fabric IQ article)
6. [Cross-geo processing tenant settings](https://learn.microsoft.com/fabric/data-science/data-agent-tenant-settings) configured if your deployment requires them

### SDK and API Support

| Surface | Python SDK | C# SDK | JS SDK | Java SDK | REST API |
|---------|-----------|--------|--------|----------|----------|
| Foundry agent with Fabric IQ | ✅ | ✅ | ✅ | ❌ | ✅ |

---

## 🎰 Casino/Gaming POC Applications

| Use Case | Application |
|----------|-------------|
| **Compliance chatbot** | Embed a CTR/SAR data agent in the compliance team's internal portal via the API |
| **CI/CD for agents** | Promote the player-analytics agent from dev to prod with the same pipeline as notebooks |
| **Foundry orchestration** | Multi-step agent that checks SAR thresholds (Fabric tool) then drafts a case summary |
| **Federal helpdesk** | Backend service invokes a grant-data agent to answer constituent questions |

---

## ⚠️ Limitations & Troubleshooting

| Issue | Cause | Resolution |
|-------|-------|------------|
| Foundry agent does not list the data agent | The data agent is a draft or not shared with you | Publish it and confirm you have access |
| `unauthorized` | End user lacks access to the agent or its data sources | Grant access in Fabric; confirm user identity auth |
| `Cannot find the requested item` | Agent isn't published or configuration changed | Publish the agent; confirm data sources are valid |
| Agent doesn't call the data agent | Instructions do not say when to use it, or the Foundry agent was not saved | Name the data agent and its question types in the instructions, then save |
| Cross-region failure | Data source capacity in a different region | Keep agent and data sources in the same region |

---

## 🔗 Related Documents

- [Data Agents](data-agents.md) — Creating and configuring data agents in the portal
- [Fabric IQ Conversational Analytics](fabric-iq-conversational-analytics.md) — The M365 Copilot surface for data answers
- [Fabric MCP](fabric-mcp.md) — Model Context Protocol access to Fabric items
- [Operations agent](operations-agent.md) — the autonomous monitoring agent
- [Fabric REST APIs](fabric-rest-apis.md) — The broader platform API surface
- [AI Copilot Configuration](ai-copilot-configuration.md) — Capacity and tenant prerequisites

---

## 📚 Microsoft Learn References

- [Fabric data agent concepts](https://learn.microsoft.com/fabric/data-science/concept-data-agent)
- [Fabric data agent SDK](https://aka.ms/fabric/data-agent/sdk/docs)
- [Consume Fabric data agent from Microsoft Foundry (deprecated)](https://learn.microsoft.com/fabric/data-science/data-agent-foundry)
- [Add Fabric data agents to a Foundry agent with Fabric IQ (preview)](https://learn.microsoft.com/fabric/data-science/data-agent-foundry-fabric-iq)
- [Connect agents to Microsoft Fabric with Fabric IQ](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/fabric-iq)
- [Data agent runtime](https://learn.microsoft.com/fabric/data-science/data-agent-runtime)
- [Code interpreter tool (preview)](https://learn.microsoft.com/fabric/data-science/data-agent-code-interpreter)
- [User feedback in Microsoft Copilot (preview)](https://learn.microsoft.com/fabric/data-science/data-agent-microsoft-copilot-feedback)
- [Agent 365 observability](https://learn.microsoft.com/fabric/data-science/fabric-data-agent-agent-365-observability)
- [Fabric data agent configurations](https://learn.microsoft.com/fabric/data-science/data-agent-configurations)
- [Data agent sharing and permissions](https://learn.microsoft.com/fabric/data-science/data-agent-sharing)

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: AI/ML Team, Platform Engineering
> - **Classification**: Internal
> - **Next Review**: 2026-12-07
