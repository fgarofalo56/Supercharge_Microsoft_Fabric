---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Operations Agent — Autonomous Monitoring and Recommended Actions
type: feature
---
# 🛰️ Operations Agent — Autonomous Monitoring and Recommended Actions

<div align="center" markdown>

**Dedicated Fabric Agents That Watch Live Data, Evaluate Rules and Recommend Actions in Teams**

![Category](https://img.shields.io/badge/Category-Real_Time_Intelligence-orange?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-December_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-04` | **Version:** 1.0.0

---

## 🎯 Overview

An **operations agent** is a dedicated Fabric item in Real-Time Intelligence that monitors data continuously, evaluates rules against it and recommends or takes actions. You describe goals and instructions in natural language, pick a knowledge source (an Eventhouse KQL database or an ontology), generate a **playbook**, and start the agent. By default it messages the creator in Microsoft Teams when a monitored condition is met; you can extend it with Fabric item actions and Power Automate flows.

It complements, and does not replace, the [data agent](data-agents.md) (which answers questions on demand) and [Activator](data-activator.md) (no-code rules and actions).

```mermaid
flowchart LR
    DATA[("Eventhouse KQL database<br/>or ontology")] --> RULES["Rule queries<br/>(every 5 minutes)"]
    RULES --> COND{"State or<br/>transition condition met?"}
    COND -->|yes| TEAMS["Teams message<br/>with recommendation"]
    TEAMS --> APPROVE["Recipient approves"]
    APPROVE --> ACT["Action: Fabric item<br/>or Power Automate"]
    COND -->|anomaly| INV["Investigator insights<br/>(preview)"]
```

---

## ✅ Availability and Verification (2026-12-04)

> The page's **Status** badge describes authoring progress only. Stage labels were verified **2026-12-04** on Microsoft Learn. Commercial documentation does not establish GCC or FedRAMP availability; Fabric IQ items including the operations agent are not supported in GCC High.

| Capability | Stage | Official source | Restrictions |
|---|---|---|---|
| Operations agent core (Eventhouse or ontology knowledge, playbook, Teams recommendations, activity log) | **GA** | [Create and configure operations agents](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent); [Release status](https://learn.microsoft.com/fabric/fundamentals/copilot-ai-feature-state) lists it as GA | Not supported on trial capacities; needs Teams, the operations agent, Copilot and Azure OpenAI tenant settings; cross-geo AI setting outside US/EU; not supported with a semantic-model-bound ontology (known issue) |
| Fabric item actions and Power Automate actions | **GA** (documented in the GA article) | [Operations agent actions](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent-actions) | Action runs with the creator's delegated permissions |
| Investigator insights (root-cause context for anomalies) | Public preview | [Operations agent actions](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent-actions) | Results can be suppressed if irrelevant or too long for Teams |
| Workspace outbound access protection support | Public preview | What's new (preview rows) | Preview terms |
| Operations agent for pipelines (Data Factory) | Public preview | [Operations agent for pipelines](https://learn.microsoft.com/fabric/data-factory/operations-agent-for-pipelines) | Health-monitoring scenarios only |
| Fabric observability investigation (explain failed pipeline runs from Monitor hub) | Public preview | [Observability investigation](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent/fabric-observability-investigation-overview) | Pipeline run failures only; read-only; session not saved; billing not currently enabled |
| Operations agent MCP server (remote) | Public preview | [MCP in RTI](https://learn.microsoft.com/fabric/real-time-intelligence/mcp-overview) | See [Fabric MCP](fabric-mcp.md) |

**Wording conflict (2026-12-04):** the "Release status of AI and Copilot experiences" page lists the operations agent as GA, while some surrounding pages and the tenant setting text still reference preview terms. This page follows the GA release-status entry and the operations agent article (no preview banner).

Hands-on walkthrough: [Data agents and operations agent](../tutorials/capability-refresh/intelligence/05-data-agents-operations-agent/README.md) (created by the tutorial lanes).

---

## 🔐 Prerequisites and Permissions

| Requirement | Detail |
|---|---|
| Workspace and capacity | Workspace on a Fabric-enabled capacity; **trial capacities are not supported** |
| Knowledge source | An [Eventhouse](real-time-intelligence.md) with a KQL database, or an [ontology](fabric-iq.md) |
| Teams | A Microsoft Teams account; install the **Fabric Operations Agent** Teams app so the agent can message you |
| Tenant settings | Fabric admin enables the operations agent, Microsoft Copilot and Azure OpenAI; enable cross-geo processing and storage for AI if the capacity is outside the US and EU |
| Identity | Each agent gets its own Microsoft Entra Agent ID (a specialized service principal) and runs in delegated mode using the creator's authorization (On-Behalf-Of). Actions are attributed to the agent identity but run with the creator's permissions when a recipient approves |
| Recipients | Must belong to your organization and have write permission on the agent item |

---

## ⚙️ How It Works

1. **Playbook.** Your goals, instructions, knowledge source and actions are turned into a playbook that lists the concepts monitored and the rules evaluated.
2. **Rules and queries.** Each rule is backed by a query you can inspect. The agent runs each rule's query **every 5 minutes** and tracks results against a condition.
3. **Conditions.** State conditions are met any time the value satisfies them; transition conditions are met only when the value changes into the condition.
4. **Messages.** When a condition is met the agent messages the recipient in Teams with context and a recommended action.
5. **Activity log.** Review evaluated conditions, recommendations and responses under **Activity log**.

### Available conditions

| Condition | Type | When it is met |
|---|---|---|
| Is above | State | Any time the property is above the value |
| Crosses above | Transition | The property changes from below to above the value (or from null) |
| Is below | State | Any time the property is below the value |
| Crosses below | Transition | The property changes from above to below the value (or from null) |
| Enters range | Transition | The property changes from outside to inside the range |
| Exits range | Transition | The property changes from inside to outside the range |
| Is | State | Any time the property matches the value |
| Becomes | Transition | The property changes to the value from a different value (or null) |

Use a state condition when you care about being in a state ("temperature is above 80") and a transition condition when you care about the change ("temperature becomes greater than 80"); state conditions can signal repeatedly while they hold.

---

## 🛠️ Configuration Steps (Portal)

1. On the Fabric home page choose the ellipsis (**...**) > **Create** > **Real-Time Intelligence** > **Operations agent**.
2. Enter a name and workspace, then **Create**.
3. On **Agent setup**, write instructions, choose the knowledge source, and optionally add actions (**Add action** > **Fabric item** or **Power Automate action**; give each action a name and description so the agent can choose it).
4. Save, then **Generate Playbook** and review the rules and their queries. Use **Copy code** to test a rule in a KQL queryset (replace `startTime` and `endTime` with recent timestamps or `now()`).
5. Optionally use the Copilot chat in the ribbon to draft instructions and rules conversationally.
6. Select **Start**. Select **Stop** to stop it. To test on sample data, use the [Real-Time Intelligence end-to-end sample](https://learn.microsoft.com/fabric/real-time-intelligence/sample-end-to-end).

---

## 🎰 Illustrative Scenarios (synthetic data only)

| Domain | Rule idea | Action |
|---|---|---|
| Casino floor | A synthetic slot-telemetry error rate **crosses above** a threshold | Teams message to the floor operations channel; optional notebook action to collect diagnostics |
| Compliance | Count of synthetic cash transactions at or above the CTR threshold **becomes** high within a window | Message the compliance reviewer; no automatic filing |
| Pipelines | Gold refresh pipeline failure rate rises | Use the operations agent for pipelines (preview) and Monitor hub **Investigate** |

All data in this repository is synthetic. Do not point an operations agent at real patron or customer records in a demo tenant.

---

## ⚠️ Limitations

- Rules are evaluated on a 5-minute cadence, so the agent is near-real-time, not sub-second (use [Activator](data-activator.md) for event-by-event rules).
- Operations agent for pipelines supports health-monitoring scenarios only.
- Observability investigation is read-only, covers pipeline run failures, and does not save the session.
- The agent acts with the creator's delegated permissions; review least-privilege access before enabling actions.
- A semantic-model-bound ontology is not supported as a knowledge source (known issue).

## 💰 Cost Considerations

The agent consumes Fabric capacity through the Real-Time Intelligence workload and Copilot/AI meters; query frequency (every 5 minutes per rule) and the number of rules drive consumption. Observability investigation billing is not currently enabled. Monitor usage in the Capacity Metrics app and review the [Fabric pricing](https://azure.microsoft.com/pricing/details/microsoft-fabric/) page before scaling out.

---

## 🔗 Related Documents

- [Fabric IQ](fabric-iq.md) -- ontology and the IQ item stages
- [Data Agents](data-agents.md) -- on-demand conversational Q&A
- [Data Activator](data-activator.md) -- no-code rules and actions
- [Real-Time Intelligence](real-time-intelligence.md) -- Eventhouse, Eventstream and business events
- [Fabric MCP](fabric-mcp.md) -- operations agent MCP server

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Classification**: Internal
> - **Verified**: 2026-12-04 against Microsoft Learn
