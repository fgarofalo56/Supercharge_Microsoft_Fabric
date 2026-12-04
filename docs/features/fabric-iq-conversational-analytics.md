---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Fabric IQ Conversational Analytics — Data Answers in Microsoft 365 Copilot
type: feature
---
# 💬 Fabric IQ Conversational Analytics — Data Answers in Microsoft 365 Copilot

<div align="center" markdown>

**Ask Questions Over Governed Power BI Semantic Models — Right Where You Already Work**

![Category](https://img.shields.io/badge/Category-AI_%26_ML-blue?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-September_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-09-07` | **Version:** 1.0.0

---

## ✅ Availability and Verification (2026-12-04)

> The **Status: Complete** badge describes authoring progress only. Stage labels below were verified **2026-12-04** against the [Fabric IQ integrations overview](https://learn.microsoft.com/fabric/iq/connectors/overview). Commercial documentation does not establish GCC or FedRAMP availability.

| Integration | Stage | Official source | Restrictions |
|---|---|---|---|
| Fabric IQ in Microsoft 365 Copilot Chat | **GA** | [Copilot Chat](https://learn.microsoft.com/fabric/iq/connectors/microsoft-365-copilot-overview) | Microsoft 365 Copilot Premium; three tenant settings; cross-geo processing outside US/EU |
| Fabric IQ plugin in Copilot Cowork | **GA** | [Cowork](https://learn.microsoft.com/fabric/iq/connectors/cowork-overview) | Microsoft 365 Copilot Premium plus usage-based Cowork billing |
| Fabric capability in Microsoft 365 Agent Builder | **GA** | [Agent Builder](https://learn.microsoft.com/fabric/iq/connectors/agent-builder-overview) | Microsoft 365 Copilot Premium; permission to create agents |
| Copilot Studio with Fabric IQ | See Copilot Studio docs | [Connect Fabric IQ](https://learn.microsoft.com/microsoft-copilot-studio/agents-experience/fabric-iq-connect) | Copilot Credits may apply |
| Microsoft Copilot in Power BI and Fabric (embedded) | Public preview | [Copilot in Power BI and Fabric](https://learn.microsoft.com/fabric/iq/connectors/copilot-power-bi-fabric) | Basic and Premium licenses supported |
| Fabric IQ in Microsoft Foundry | Public preview | [Foundry tool](https://learn.microsoft.com/azure/foundry/agents/how-to/tools/fabric-iq) | Foundry project and model costs |
| Fabric IQ MCP server | **GA** | [Fabric IQ MCP](https://learn.microsoft.com/fabric/iq/connectors/fabric-iq-mcp) | Not available in sovereign clouds |

Hands-on walkthrough: [Copilot, MCP and industry](../tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/README.md) (created by the tutorial lanes).

---

## 🎯 Overview

Fabric IQ conversational analytics brings **Power BI data answers directly into Microsoft 365 Copilot Chat and Copilot Cowork**. Data answering from Power BI content in Copilot Chat is **generally available**. Business teams can incorporate governed data into their decision-making without switching to Power BI to look up numbers or trends — users ask natural-language questions about their organization's data right where they already work: in Copilot Chat alongside their files, emails, and conversations.

For specialized analysis, conversational analytics works alongside **Fabric data agents**, which provide curated, domain-specific Q&A over Lakehouses, Warehouses, KQL databases, semantic models, and ontologies.

### How It Works

1. A user asks Microsoft 365 Copilot a data question (e.g., "What was slot revenue by property last quarter?")
2. Copilot uses that user's **existing permissions** to access the relevant Power BI report and underlying semantic model
3. Copilot grounds the answer in your Power BI data, then **interprets and reconciles it with broader Microsoft 365 context** — files, chats, and emails — for a more complete decision picture

This capability works **independently of the "Share Fabric data with your Microsoft 365 services" tenant setting** because no background metadata sharing is required. That setting only affects discoverability: Power BI content appears in the item-attachment menu (the **+** button) only when the setting is enabled. Users can still reference content by pasting a link or naming a report in their prompt regardless.

### Conversational Analytics vs. Data Agents

| | Conversational Analytics (M365 Copilot) | Fabric Data Agents |
|---|---|---|
| **Audience** | Business users in M365 apps | Analysts and app developers |
| **Data source** | Power BI reports and semantic models | Lakehouses, Warehouses, KQL DBs, semantic models, ontologies |
| **Curation** | Automatic source selection | Curated instructions, examples, domain guidance |
| **Surface** | Copilot Chat, Copilot Cowork | Fabric portal, Teams, Copilot Studio, custom apps, public API |
| **Best for** | Ad-hoc questions in the flow of work | Specialized, governed Q&A embedded in apps |

---

## 🏗️ Architecture

```mermaid
flowchart LR
    USER[Business User<br/>M365 Copilot Chat] --> COPILOT[Microsoft 365 Copilot]
    COPILOT --> PBI[Power BI Report<br/>+ Semantic Model]
    COPILOT --> M365[Files, Chats,<br/>Emails]
    PBI --> ONELAKE[(OneLake<br/>Governed Data)]
    COPILOT --> ANSWER[Grounded Answer<br/>with M365 Context]
    AGENT[Fabric Data Agent] --> ONELAKE
    APPS[Teams / Copilot Studio /<br/>Custom Apps / Public API] --> AGENT
```

---

## ⚙️ Prerequisites

| Requirement | Detail |
|-------------|--------|
| **Microsoft 365 Copilot Premium license** | Required for all users |
| **Tenant settings** | Microsoft 365 admin center: **Fabric data available in M365 Copilot** (on by default). Fabric admin portal: **Share Fabric data with your Microsoft 365 services** (discoverability) and the cross-geography Azure OpenAI processing setting for tenants outside the US and EU |
| **Cowork** | Copilot Cowork additionally needs usage-based Cowork billing enabled for the account |
| **Power BI access** | User must have both permission and licensed access to view the reports and semantic models they ask about |
| **Copilot in Fabric** | **Not** required — the user doesn't need access to Copilot in Fabric |

### Improving Answer Quality

- [Prepare data for AI](https://learn.microsoft.com/power-bi/create-reports/copilot-prepare-data-ai) and approve semantic models — this improves accuracy and ensures high-quality responses
- Use the [standalone Copilot experience](https://learn.microsoft.com/power-bi/create-reports/copilot-chat-with-data-standalone) for cross-item conversational analysis with automatic source selection

---

## 🎰 Casino/Gaming POC Applications

| Use Case | Application |
|----------|-------------|
| **Executive Q&A** | Property GMs ask "How did weekend slot hold compare to forecast?" in Teams without opening Power BI |
| **Compliance briefings** | Compliance officers ask CTR filing questions grounded in the governed compliance semantic model |
| **Federal program reviews** | Program managers query grant spending models during M365 budget meetings |
| **Operations huddles** | Floor managers ask about real-time occupancy metrics in Copilot Cowork during shift briefings |

---

## ⚠️ Limitations & Considerations

| Consideration | Detail |
|---------------|--------|
| **Release stage** | Copilot Chat, the Copilot Cowork plugin, the Agent Builder capability and the Fabric IQ MCP server are GA. Microsoft Copilot embedded in Power BI and Fabric and the Foundry integration are public preview. The earlier "Frontier only" statement was incorrect and was removed on 2026-12-04 |
| **Region** | Supported in regions with broad Fabric support; not in regions where Power BI is the only Fabric workload. The MCP server is not available in sovereign clouds |
| **Supported content** | Reports and semantic models (by URL). Dashboards and paginated reports are not supported. Data agents and ontologies need an explicitly published Microsoft 365 agent |
| **Freshness** | Answers reflect the last successful semantic-model refresh |
| **Premium license** | M365 Copilot Premium required per user — this is a separate cost from Fabric capacity |
| **Permissions honored** | Answers respect each user's Power BI permissions, RLS, and CLS — no elevation |
| **Discoverability setting** | Item-attachment menu requires the "Share Fabric data with your Microsoft 365 services" tenant setting |

---

## 🔗 Related Documents

- [Fabric IQ](fabric-iq.md) — The semantic foundation (ontology, graph) that grounds answers
- [Data Agents](data-agents.md) — Curated conversational Q&A for specialized domains
- [Fabric Data Agent API](data-agent-api.md) — Programmatic data agent management
- [AI Copilot Configuration](ai-copilot-configuration.md) — Tenant settings and capacity requirements for Copilot
- [Fabric IQ Planning](fabric-iq-planning.md) — Plan-vs-actual questions over planning data

---

## 📚 Microsoft Learn References

- [Fabric IQ in Microsoft 365 Copilot Chat](https://learn.microsoft.com/fabric/iq/connectors/microsoft-365-copilot-overview)
- [What is Fabric IQ?](https://learn.microsoft.com/fabric/iq/overview)
- [Analyze and train data in Microsoft Fabric](https://learn.microsoft.com/fabric/fundamentals/analyze-train-data)
- [Prepare data for AI](https://learn.microsoft.com/power-bi/create-reports/copilot-prepare-data-ai)
- [Standalone Copilot experience](https://learn.microsoft.com/power-bi/create-reports/copilot-chat-with-data-standalone)

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: BI Engineering, AI/ML Team
> - **Classification**: Internal
> - **Next Review**: 2026-12-07
