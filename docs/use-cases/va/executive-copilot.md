---
hero: assets/heroes/industries.svg
hero_alt: An executive data agent over several mission analytics lakehouses
type: feature
---
# Executive Copilot: One Data Agent over Flagship Gold (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. The claims, facilities, accounts, awards and forms the copilot answers about are generated and invented; nothing here describes any real veteran, claim, facility or budget.

!!! example "Deploy this demo"
    The copilot is a single Fabric data agent that sits on top of the gold lakehouses of four flagship use cases, so those four must be deployed first:

    ```bash
    python -m scripts.demo_deploy deploy va-disability-claims-backlog
    python -m scripts.demo_deploy deploy va-health-access-wait-times
    python -m scripts.demo_deploy deploy va-budget-execution
    python -m scripts.demo_deploy deploy va-claims-document-intelligence
    ```
    Then run the one-off agent script from the operator's private scripts folder (it is not part of the repository because it resolves workspaces in your tenant by display name):

    ```bash
    PYTHONPATH=. python exec_copilot.py --dry-run   # print the definition, no network
    PYTHONPATH=. python exec_copilot.py             # create or update the agent
    ```
    **Prerequisites:** `az login` (Microsoft Entra only, no keys), Contributor on the four source workspaces, and the `DEMO_*` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md).

    **Creates:** data agent `va_executive_copilot` in workspace `VA - AI Agents`, published, with four lakehouse table sources.

## Executive Summary

A leader asking "how are we doing" does not want to know which dashboard holds the answer. Benefits, health access, budget and AI operations each have a lakehouse, an owner and a report, and each answers its own questions well. An executive copilot puts one conversational layer over all of them: ask a plain-English question, and the agent picks the right source, writes read-only SQL against that source's gold tables and answers with the numbers and the period.

This is a Fabric data agent, not a new data pipeline. It adds no tables and copies no data. Its four sources are the gold lakehouses (`lh_gold`) that the flagship use cases already build, in their own workspaces. Because each source keeps its own tables, its own few-shot examples and its own semantics, the copilot stays grounded: a question about the claims backlog is answered from `gold_va_claims_*` tables only.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Cross-domain executive question answering (synthetic) |
| **Agent** | `va_executive_copilot` in workspace `VA - AI Agents` |
| **Sources** | Four gold lakehouses in four workspaces, three tables each |
| **Few-shots** | Three per source, twelve in total, reused from the source use cases |
| **Authentication** | Microsoft Entra only; no keys or connection-string secrets |
| **New data** | None |

---

## Architecture

```mermaid
flowchart LR
    Q["Executive question"] --> A["Data agent<br/>va_executive_copilot<br/>(VA - AI Agents)"]
    A --> S1["lh_gold<br/>VA - Benefits<br/>claims backlog"]
    A --> S2["lh_gold<br/>VA - Health Access<br/>wait times"]
    A --> S3["lh_gold<br/>VA - Enterprise<br/>budget execution"]
    A --> S4["lh_gold<br/>VA - AI Agents<br/>claims document intelligence"]
    S1 --> R["Answer with numbers,<br/>source and period"]
    S2 --> R
    S3 --> R
    S4 --> R
```

### Sources

| Source | Workspace | Use case | Gold tables |
|--------|-----------|----------|-------------|
| Claims backlog | `VA - Benefits` | `va-disability-claims-backlog` | `gold_va_claims_backlog_kpis`, `gold_va_claims_rating_mix`, `gold_va_claims_center_scorecard` |
| Health access | `VA - Health Access` | `va-health-access-wait-times` | `gold_va_access_wait_kpis`, `gold_va_access_facility_map`, `gold_va_access_network_summary` |
| Budget execution | `VA - Enterprise` | `va-budget-execution` | `gold_va_budget_execution_kpis`, `gold_va_budget_object_class`, `gold_va_budget_top_awards` |
| Claims document intelligence | `VA - AI Agents` | `va-claims-document-intelligence` | `gold_va_claimsdi_extraction_quality`, `gold_va_claimsdi_claims_intake`, `gold_va_claimsdi_review_queue` |

---

## Implementation in Fabric

### How the definition is built

The script reuses the manifest-driven builder in `scripts/demo_deploy/agent.py`. For each source it constructs a minimal use-case object (title, description, gold tables, few-shots) and calls `build_definition` with that source's workspace and lakehouse IDs and the column list read from the lakehouse SQL endpoint. The resulting `datasource.json` and `fewshots.json` folders are merged into one definition with a single `data_agent.json`, a single `stage_config.json` carrying the copilot instructions, and one set of published copies. Each source folder gets a unique label (`lh_gold_claims`, `lh_gold_access`, `lh_gold_budget`, `lh_gold_claimsdi`) so four lakehouses that are all called `lh_gold` do not collide.

| Step | What happens |
|------|--------------|
| 1 | Look up each workspace by display name and its `lh_gold` lakehouse by name; no IDs are stored |
| 2 | Wait for the lakehouse SQL endpoint, read column metadata with an Entra token |
| 3 | Build one datasource and few-shot set per source with the shared builder |
| 4 | Create or update `va_executive_copilot` in place and publish it |
| 5 | Stop with a clear message if fewer than three sources resolve |

`--dry-run` prints the full definition with placeholder IDs and makes no network call, which is how the shape is reviewed before any live run.

### Agent instructions

The instructions tell the agent to choose the source whose tables match the question, answer from that source only, name the source for every number, never add month-end snapshots across months, say that the data is synthetic and state the period. They carry the standard demo disclaimer verbatim.

---

## Example Questions and the Gold SQL They Map To

| # | Question | Source |
|---|----------|--------|
| 1 | How did total pending and backlog claims trend by month? | Claims backlog |
| 2 | Which 10 facilities have the lowest share of appointments within the access standard right now? | Health access |
| 3 | What percent of the enacted budget has been obligated by account for FY25? | Budget execution |
| 4 | What is the overall field extraction accuracy, and which field is weakest? | Claims document intelligence |
| 5 | Give me a one-line status for claims, access, budget and extraction quality | All four, answered one source at a time |

**1. Claims backlog trend** (`gold_va_claims_backlog_kpis`)

```sql
SELECT month_start,
       SUM(pending_claims) AS pending_claims,
       SUM(backlog_claims) AS backlog_claims,
       SUM(backlog_claims) * 100.0 / NULLIF(SUM(pending_claims), 0) AS backlog_pct
FROM gold_va_claims_backlog_kpis
GROUP BY month_start
ORDER BY month_start
```

**2. Facilities with the weakest access** (`gold_va_access_facility_map`)

```sql
SELECT TOP 10 facility_name, state, network_id, appointments,
       avg_wait_days_new, pct_within_standard
FROM gold_va_access_facility_map
WHERE appointments >= 10
ORDER BY pct_within_standard ASC
```

**3. Budget obligated by account** (`gold_va_budget_execution_kpis`)

```sql
SELECT account_title,
       SUM(obligated) * 100.0 / SUM(enacted_budget) AS pct_obligated,
       SUM(enacted_budget) - SUM(obligated) AS unobligated_balance
FROM gold_va_budget_execution_kpis
WHERE fiscal_year = 'FY25'
GROUP BY account_title
ORDER BY pct_obligated ASC
```

**4. Extraction quality** (`gold_va_claimsdi_extraction_quality`)

```sql
SELECT SUM(correct) * 100.0 / SUM(forms) AS overall_accuracy_pct,
       SUM(forms) AS field_values_scored
FROM gold_va_claimsdi_extraction_quality;

SELECT TOP 1 field_name, field_accuracy, avg_confidence, low_confidence_count
FROM gold_va_claimsdi_extraction_quality
ORDER BY field_accuracy ASC
```

**5. Cross-source status.** The agent runs one statement per source and then composes the answer, naming each source. For example the latest backlog share comes from `gold_va_claims_backlog_kpis` at its latest `month_start`, the access standard share from `gold_va_access_network_summary`, the obligation percent from `gold_va_budget_execution_kpis` and the accuracy from `gold_va_claimsdi_extraction_quality`.

---

## Demo Script (8 minutes)

1. **Frame it (1 min).** Say that every number comes from synthetic gold tables and that the agent adds no data.
2. **One source, one question (2 min).** Ask question 1 and show the SQL the agent wrote.
3. **Switch source (2 min).** Ask question 2, then question 3, and point out that the agent changed lakehouse by itself.
4. **A weak spot (1 min).** Ask question 4 and name the weakest field.
5. **The briefing (2 min).** Ask question 5 and read how the agent labels each number with its source and period.

---

## Guardrails

- **Read-only.** A lakehouse-table data agent writes SELECT statements only.
- **Grounded.** Few-shot examples come from the source use cases and use real column names; the agent is told never to fabricate data.
- **Least privilege.** Users need read access to each source lakehouse; the copilot respects workspace permissions per source.
- **Entra only.** No API keys, connection strings or secrets are stored in the agent definition or in the script.

---

## Program Background (Public Sources)

This section gives general public context only. It is never used as data in this demo and makes no statement about any real program.

Microsoft documents Fabric data agents as a way to ask natural-language questions over lakehouse, warehouse and semantic-model sources, with instructions and example queries that steer how the agent chooses a source and writes SQL. Public VA and oversight reporting describes the kinds of questions leaders ask about benefits timeliness, access to care and budget execution. The numbers in this demo are generated and do not reproduce any real figure.

---

## Related Documentation

- [Disability Claims Backlog](disability-claims-backlog.md): the claims source
- [Health Access and Wait Times](health-access-wait-times.md): the access source
- [Budget Execution](budget-execution.md): the budget source
- [Claims Document Intelligence](claims-document-intelligence.md): the extraction source
- [Data Agents](../../features/data-agents.md): grounding and few-shot design for agents
- [Direct Lake](../../features/direct-lake.md): the semantic model connectivity mode
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
- [VA Mission Showcase index](index.md)
