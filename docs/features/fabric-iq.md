---
hero: assets/heroes/features.svg
hero_alt: Fabric feature — Fabric IQ - Natural Language Analytics
type: feature
---
# 🧠 Fabric IQ - Natural Language Analytics


<div align="center" markdown>

**Unlock Data Insights with Natural Language**

![Category](https://img.shields.io/badge/Category-AI_Analytics-purple?style=for-the-badge)
![Status](https://img.shields.io/badge/Status-Complete-success?style=for-the-badge)
![Last Updated](https://img.shields.io/badge/Updated-April_2026-blue?style=for-the-badge)

</div>

---

**Last Updated:** `2026-12-02` | **Version:** 2.0.0

---

!!! warning "Not available in GCC High"
    Fabric IQ items (graph model, graph queryset, operations agent, ontology) is **not supported** in Microsoft Fabric for US Government GCC High (as of December 2026; see [Microsoft Learn](https://learn.microsoft.com/en-us/fabric/enterprise/us-government-community-cloud-high)). It **is** available in Commercial Microsoft Fabric, including Commercial Fabric for eligible GCC customers (Azure public regions). This does not imply any FedRAMP authorization for Fabric IQ in a government cloud. See [Microsoft Fabric for US Government](fabric-us-government.md) for the environment comparison.

## ✅ Availability and Verification (2026-12-04)

> The **Status: Complete** badge above describes authoring progress only. Fabric IQ is a set of items with **different release stages**; no single badge applies. Verified **2026-12-04** against [Get started with Fabric IQ](https://learn.microsoft.com/fabric/iq/get-started-with-fabric-iq).

| Capability | Stage | Official source | Restrictions |
|---|---|---|---|
| Ontology item (entity types, bindings, rules, metrics, ontology agent) | Public preview | [Ontology overview](https://learn.microsoft.com/fabric/iq/ontology/overview) | Tenant settings; old experience retires **2027-01-31**; not in GCC High |
| Graph in Microsoft Fabric | Public preview | [Graph overview](https://learn.microsoft.com/fabric/graph/overview) | See [Graph in Fabric](graph-in-fabric.md) |
| Plan (planning sheets, PowerTable, Infobridge) | **GA** (since July 2026) | [Planning overview](https://learn.microsoft.com/fabric/iq/plan/overview) | SQL database write-back |
| Data agent | **GA** | [Data agent concepts](https://learn.microsoft.com/fabric/data-science/concept-data-agent) | F2+ or P1+, cross-geo AI setting |
| Operations agent | **GA** | [Operations agent](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent) | Not on trial capacity; not in GCC High |
| Fabric IQ MCP server | **GA** | [Fabric IQ MCP](https://learn.microsoft.com/fabric/iq/connectors/fabric-iq-mcp) | Not available in sovereign clouds |
| Fabric IQ in Microsoft 365 Copilot Chat, Copilot Cowork, Agent Builder | **GA** | [Connectors overview](https://learn.microsoft.com/fabric/iq/connectors/overview) | Microsoft 365 Copilot licensing; see [conversational analytics](fabric-iq-conversational-analytics.md) |
| Fabric IQ in Microsoft Foundry | Public preview | same | Foundry costs apply |

Hands-on walkthrough: [Ontology, graph, plan and twin](../tutorials/capability-refresh/intelligence/06-iq-ontology-graph-plan-twin/README.md) (created by the tutorial lanes).

!!! note "Scope of the earlier sections"
    The sections from "What is Fabric IQ" through "References" describe a natural-language-to-SQL/DAX analytics framing that predates the current Fabric IQ product structure. Microsoft Learn describes natural-language Q&A through the **data agent** and Copilot, and does not document a separate "Fabric IQ v1 NL query engine", its confidence scores or the workspace settings pages sketched in those sections. Treat those sections as design guidance for preparing semantic models, not as a description of product UI; follow [Data agents](data-agents.md) for the supported experience.

---

## 🎯 What is Fabric IQ

Fabric IQ is Microsoft Fabric's natural language querying engine that enables users to ask questions about their data in plain English and receive structured answers powered by SQL and DAX translation. Rather than requiring analysts and domain experts to learn query languages, Fabric IQ bridges the gap between business questions and technical data access.

### Key Capabilities

| Capability | Description |
|-----------|-------------|
| **Natural Language Queries** | Ask questions in plain English about any dataset in your Fabric workspace |
| **SQL/DAX Translation** | Automatically converts natural language into optimized SQL or DAX |
| **Multi-Source** | Queries across Lakehouse, Warehouse, and Semantic Models |
| **Context-Aware** | Uses semantic model metadata, descriptions, and relationships for accuracy |
| **Conversational** | Supports follow-up questions that refine or extend previous queries |
| **Visual Output** | Returns results as tables, charts, or narrative summaries |

### How Fabric IQ Fits in the Analytics Stack

```mermaid
flowchart TB
    subgraph Users["👤 End Users"]
        BA["Business Analysts"]
        EX["Executives"]
        DS["Data Scientists"]
        DO["Domain Officers"]
    end

    subgraph FabricIQ["🧠 Fabric IQ Layer"]
        NLP["NL Processing Engine"]
        TRANS["SQL/DAX Translator"]
        OPT["Query Optimizer"]
        RESP["Response Formatter"]
    end

    subgraph Data["💾 Data Layer"]
        LH["🏠 Lakehouse<br/>Delta Tables"]
        WH["🏢 Warehouse<br/>SQL Tables"]
        SM["📊 Semantic Model<br/>Measures & Dims"]
        EH["⚡ Eventhouse<br/>KQL Tables"]
    end

    Users --> FabricIQ
    NLP --> TRANS --> OPT --> RESP
    OPT --> Data
    RESP --> Users

    style FabricIQ fill:#6C3483,stroke:#4A235A,color:#fff
    style Data fill:#2471A3,stroke:#1A5276,color:#fff
    style Users fill:#27AE60,stroke:#1E8449,color:#fff
```

---

## 🏗️ Architecture Overview

Fabric IQ operates as an AI-powered middleware layer that sits between the user's natural language input and the underlying data engines. The architecture leverages Azure OpenAI models tuned specifically for data querying scenarios.

### Component Architecture

```mermaid
flowchart LR
    subgraph Input["📝 Input Processing"]
        Q["User Question"]
        CTX["Conversation Context"]
        HIST["Query History"]
    end

    subgraph Understanding["🧠 Understanding"]
        INT["Intent Classification"]
        ENT["Entity Extraction"]
        DIS["Disambiguation"]
    end

    subgraph Generation["⚙️ Query Generation"]
        SCH["Schema Mapping"]
        QG["Query Builder"]
        VAL["Validation"]
    end

    subgraph Execution["🚀 Execution"]
        SQL["SQL Engine"]
        DAX["DAX Engine"]
        KQL["KQL Engine"]
    end

    subgraph Output["📊 Output"]
        TAB["Table Results"]
        VIZ["Visualizations"]
        NAR["Narrative"]
    end

    Input --> Understanding --> Generation --> Execution --> Output

    style Understanding fill:#6C3483,stroke:#4A235A,color:#fff
    style Generation fill:#2E86C1,stroke:#1A5276,color:#fff
    style Execution fill:#E67E22,stroke:#CA6F1E,color:#fff
```

### Processing Pipeline

1. **Intent Classification** -- Determines whether the user wants aggregation, filtering, comparison, trend analysis, or anomaly detection
2. **Entity Extraction** -- Identifies tables, columns, measures, time ranges, and filter values from the natural language input
3. **Schema Mapping** -- Maps extracted entities to actual database objects using semantic model metadata and descriptions
4. **Query Builder** -- Constructs the SQL or DAX query with appropriate joins, aggregations, and filters
5. **Validation** -- Verifies the generated query is syntactically correct and semantically reasonable
6. **Execution** -- Runs the query against the target engine (SQL for Lakehouse/Warehouse, DAX for Semantic Models)
7. **Response Formatting** -- Structures results as tables, charts, or narrative text based on the question type

---

## ⚙️ Setup and Configuration

### Prerequisites

| Requirement | Details |
|------------|---------|
| **Fabric Capacity** | F2 or higher (Copilot features require F2+) |
| **License** | Fabric capacity license or Power BI Premium per User |
| **Tenant Setting** | Copilot and AI features enabled in Admin Portal |
| **Semantic Model** | Well-documented semantic model with descriptions |
| **Region** | Available in supported Azure regions |

### Step 1: Enable at the Tenant Level

Navigate to the Fabric Admin Portal and enable the Copilot and AI features:

```
Admin Portal → Tenant Settings → Copilot and Azure OpenAI Service
  ├── Users can use Copilot and other features powered by Azure OpenAI → Enabled
  ├── Data sent to Azure OpenAI can be processed outside your capacity's geographic region → Configure per policy
  └── Users can use Fabric IQ → Enabled
```

> 📝 **Note**: Tenant-level settings must be configured by a Fabric Admin. For federal workloads, ensure the data residency setting aligns with your compliance requirements (FedRAMP, FISMA).

### Step 2: Configure Workspace Settings

In each workspace where Fabric IQ will be used:

```
Workspace Settings → General → Copilot
  ├── Allow Copilot in this workspace → On
  └── IQ data access → Configure which semantic models are accessible
```

### Step 3: Prepare Your Semantic Model

The quality of Fabric IQ responses depends heavily on your semantic model metadata. Configure the following in your semantic model:

```python
# Example: Adding descriptions programmatically via XMLA endpoint
import xmla

# Table descriptions
table_descriptions = {
    "gold_slot_performance": "Aggregated slot machine performance metrics including hold percentage, coin-in, coin-out, and jackpot frequency by machine, denomination, and time period",
    "gold_player_value": "Player lifetime value calculations including total wagered, total won, visit frequency, average daily theoretical, and loyalty tier",
    "bronze_usda_crop_production": "Raw USDA crop production statistics by state, commodity, and year from the NASS QuickStats API",
    "silver_epa_tri_releases": "Cleansed EPA Toxics Release Inventory data with validated chemical names, facility locations, and release quantities"
}

# Column descriptions
column_descriptions = {
    "gold_slot_performance.hold_pct": "The percentage of money wagered that the casino retains. Calculated as (coin_in - coin_out) / coin_in. Industry standard range: 2-15%",
    "gold_slot_performance.coin_in": "Total amount wagered on the slot machine in dollars",
    "gold_player_value.adt": "Average Daily Theoretical - the expected daily revenue from a player based on their play patterns"
}
```

### Step 4: Validate IQ Readiness

Run the IQ readiness assessment to identify metadata gaps:

```sql
-- Check for tables missing descriptions
SELECT
    t.name AS table_name,
    CASE WHEN t.description IS NULL OR t.description = '' THEN 'Missing' ELSE 'OK' END AS description_status,
    COUNT(c.name) AS total_columns,
    SUM(CASE WHEN c.description IS NULL OR c.description = '' THEN 1 ELSE 0 END) AS columns_missing_descriptions
FROM sys.tables t
LEFT JOIN sys.columns c ON t.object_id = c.object_id
GROUP BY t.name, t.description
ORDER BY columns_missing_descriptions DESC;
```

---

## 🔄 How It Works: NL to SQL/DAX Translation

### Translation Examples

Fabric IQ translates natural language into the appropriate query language based on the target data source:

#### SQL Translation (Lakehouse / Warehouse)

**User Question:** "What was the total coin-in by denomination for the last 30 days?"

**Generated SQL:**
```sql
SELECT
    denomination,
    SUM(coin_in) AS total_coin_in,
    COUNT(DISTINCT machine_id) AS machine_count
FROM gold_slot_performance
WHERE gaming_date >= DATEADD(DAY, -30, GETDATE())
GROUP BY denomination
ORDER BY total_coin_in DESC;
```

#### DAX Translation (Semantic Model)

**User Question:** "Show me the top 10 players by lifetime value who visited this month"

**Generated DAX:**
```dax
EVALUATE
TOPN(
    10,
    FILTER(
        SUMMARIZECOLUMNS(
            'Player'[PlayerID],
            'Player'[PlayerName],
            'Player'[LoyaltyTier],
            "LifetimeValue", [Total Lifetime Value],
            "VisitsThisMonth", [Visits Current Month]
        ),
        [VisitsThisMonth] > 0
    ),
    [LifetimeValue], DESC
)
```

#### KQL Translation (Eventhouse)

**User Question:** "Show me slot machines with error rates above 5% in the last hour"

**Generated KQL:**
```kql
SlotTelemetry
| where Timestamp > ago(1h)
| summarize
    TotalEvents = count(),
    ErrorEvents = countif(EventType == "Error")
    by MachineId, Location
| extend ErrorRate = round(todouble(ErrorEvents) / TotalEvents * 100, 2)
| where ErrorRate > 5.0
| order by ErrorRate desc
```

### Translation Confidence

Fabric IQ provides a confidence score with each translation:

| Confidence Level | Score Range | Behavior |
|-----------------|-------------|----------|
| **High** | 90-100% | Executes automatically, returns results |
| **Medium** | 70-89% | Executes but shows the generated query for validation |
| **Low** | 50-69% | Asks clarifying questions before executing |
| **Insufficient** | <50% | Returns suggestions for how to rephrase the question |

> 💡 **Tip**: The more descriptive your semantic model metadata (table descriptions, column descriptions, measure descriptions), the higher the translation confidence will be.

---

## 🔌 Integration Points

### Power BI Integration

Fabric IQ integrates directly into Power BI reports and dashboards:

| Feature | Description |
|---------|-------------|
| **Q&A Visual** | Embed a Fabric IQ-powered Q&A visual in any Power BI report |
| **Copilot Pane** | Use the Copilot side panel to ask questions about the current report |
| **Narrative Smart Visual** | Auto-generated text summaries powered by IQ |
| **Natural Language Filters** | Type filter expressions in natural language |

```mermaid
flowchart LR
    subgraph PowerBI["📊 Power BI"]
        QA["Q&A Visual"]
        CP["Copilot Pane"]
        NV["Narrative Visual"]
        NLF["NL Filters"]
    end

    subgraph IQ["🧠 Fabric IQ"]
        ENGINE["IQ Engine"]
    end

    subgraph Models["📊 Semantic Models"]
        SM1["Casino Gaming"]
        SM2["Federal Agencies"]
        SM3["Streaming Analytics"]
    end

    QA --> ENGINE
    CP --> ENGINE
    NV --> ENGINE
    NLF --> ENGINE
    ENGINE --> Models

    style IQ fill:#6C3483,stroke:#4A235A,color:#fff
    style PowerBI fill:#F4D03F,stroke:#D4AC0D,color:#000
```

### Notebook Integration

Use Fabric IQ programmatically within notebooks:

```python
# Using Fabric IQ in a PySpark notebook
from fabric.iq import FabricIQ

iq = FabricIQ(workspace="ws-gaming-domain")

# Ask a question and get a DataFrame
result = iq.ask("What were the top 5 slot machines by revenue last week?")
display(result.to_dataframe())

# Get the generated query for review
print(result.generated_query)

# Provide feedback to improve future translations
result.feedback(rating=5, correct=True)
```

### Lakehouse Integration

Fabric IQ can query Lakehouse tables directly when connected via a semantic model or through SQL analytics endpoints:

```python
# Query Lakehouse tables through IQ
result = iq.ask(
    question="Show me USDA corn production trends for Iowa since 2020",
    data_source="lh_silver",
    output_format="chart"
)
```

---

## 🏛️ Agency Use Cases

### 🎰 Casino/Gaming

Casino operators need rapid access to gaming floor performance, player analytics, and compliance data. Fabric IQ makes these insights accessible to floor managers and compliance officers without SQL knowledge.

| Question | IQ Translates To | Output |
|----------|-----------------|--------|
| "Show me slot machines with hold percentage below 5% this week" | SQL query against `gold_slot_performance` filtering `hold_pct < 5` for current week | Table of underperforming machines with location, denomination, and hold % |
| "Which players triggered CTR thresholds today?" | SQL query against `silver_compliance_ctr` for transactions >= $10,000 today | Alert table with player ID, transaction amount, and timestamp |
| "What's the average daily theoretical for platinum players this month?" | DAX measure calculation on `gold_player_value` filtered to Platinum tier | Single metric with trend sparkline |
| "Compare weekend vs weekday slot revenue for Q1" | SQL with CASE on day-of-week grouping against `gold_slot_performance` | Comparison bar chart |

**Example Conversation:**

```
User: "Show me slot machines with hold percentage below 5% this week"

IQ: Here are 23 slot machines with hold percentage below 5% for this week
    (March 6-12, 2026):

    | Machine ID | Location    | Denom | Hold % | Coin-In     |
    |-----------|-------------|-------|--------|-------------|
    | SL-4421   | Floor 2, A3 | $0.25 | 2.1%   | $45,230.00  |
    | SL-7833   | Floor 1, B7 | $1.00 | 3.4%   | $128,550.00 |
    | SL-2109   | High Limit  | $5.00 | 4.2%   | $312,000.00 |
    | ...       | ...         | ...   | ...    | ...         |

    💡 The average hold percentage across all machines this week is 7.8%.
       These 23 machines are performing below the 5% threshold.

User: "Which of those are in the high limit area?"

IQ: Filtering to High Limit area, there are 5 machines below 5% hold:
    ...
```

### 🌾 USDA (Agriculture)

Agricultural analysts can query crop production, acreage, and yield data without needing to navigate NASS data structures.

| Question | IQ Translates To | Output |
|----------|-----------------|--------|
| "What was corn production in Iowa for the last 3 years?" | SQL against `silver_usda_crop_production` filtered by commodity='CORN', state='IOWA', year IN (2023,2024,2025) | Trend table with year-over-year comparison |
| "Which states had the highest soybean yield in 2025?" | SQL with ORDER BY yield DESC LIMIT 10 on `gold_usda_crop_rankings` | Ranked bar chart by state |
| "Compare wheat acreage planted vs harvested by state" | SQL joining planted and harvested acreage from `silver_usda_crop_production` | Side-by-side comparison table |
| "What percentage of national corn production comes from the top 5 states?" | SQL with window functions for percentage calculation | Pie chart with percentages |

### 🌊 EPA (Environment)

Environmental analysts can investigate toxic releases, facility compliance, and pollution trends across the EPA Toxics Release Inventory.

| Question | IQ Translates To | Output |
|----------|-----------------|--------|
| "Which facilities had the highest toxic releases in 2024?" | SQL against `silver_epa_tri_releases` ordered by total_release_amount for year 2024 | Ranked table with facility name, location, chemical, and pounds released |
| "Show me the trend of lead releases in Michigan over 10 years" | SQL time-series query filtered by chemical='Lead' and state='MI' | Line chart showing annual trend |
| "What are the top 5 chemicals released in the water category?" | SQL aggregation on `silver_epa_tri_releases` filtered by release_medium='Water' | Bar chart of chemicals by total pounds |
| "Compare air vs water releases for the automotive industry" | SQL with CASE pivot on release_medium filtered by industry_sector | Comparison chart |

### 🌀 NOAA (Weather & Climate)

Weather and climate researchers can query historical storm data, observations, and climate records using natural language.

| Question | IQ Translates To | Output |
|----------|-----------------|--------|
| "Show me all Category 4+ hurricanes in the last decade" | SQL against `silver_noaa_storm_events` filtered by event_type='Hurricane' AND category >= 4 AND year >= 2016 | Table with storm name, category, date, affected states |
| "What was the average temperature in Phoenix for each month in 2025?" | SQL aggregation on `silver_noaa_observations` grouped by month | Line chart showing monthly averages |
| "How many severe weather warnings were issued in Texas last year?" | SQL count on `silver_noaa_alerts` filtered by state and year | Count with breakdown by alert type |
| "Show me the trend of annual precipitation in California since 2015" | SQL time-series on `gold_noaa_climate_summary` | Trend line with drought annotations |

### 🏔️ DOI (Interior)

Natural resource managers can query geological, land management, and earthquake data.

| Question | IQ Translates To | Output |
|----------|-----------------|--------|
| "Show me all earthquakes above magnitude 5 in the Pacific Northwest this year" | SQL against `silver_doi_earthquake_events` with geo-filter and mag >= 5 | Map visualization with event table |
| "What is the total acreage of national parks by state?" | SQL aggregation on `silver_doi_land_management` grouped by state | Ranked bar chart |

### 💼 SBA (Small Business)

SBA analysts can investigate loan programs, disaster assistance, and small business demographics.

| Question | IQ Translates To | Output |
|----------|-----------------|--------|
| "What was the total PPP loan amount by state in 2024?" | SQL aggregation on `silver_sba_ppp_loans` grouped by state | Choropleth map or ranked table |
| "Show me the trend of 7(a) loan approvals over the last 5 years" | SQL time-series on `silver_sba_7a_loans` | Trend line chart |

---

## 📐 Data Preparation Best Practices

Fabric IQ accuracy is directly proportional to the quality of your data model metadata. Follow these practices to maximize IQ effectiveness.

### 1. Table and Column Naming

Use clear, descriptive names that a non-technical user would understand:

| Practice | Bad Example | Good Example |
|----------|-------------|-------------|
| Avoid abbreviations | `sl_perf_mth` | `slot_performance_monthly` |
| Use business terms | `tbl_ctr_comp` | `compliance_currency_transactions` |
| Include context | `data` | `usda_crop_production_by_state` |
| Avoid prefixes in display | `dbo.fact_rev` | `Revenue` (display name) |

### 2. Add Comprehensive Descriptions

Every table and column should have a business-friendly description:

```json
{
    "table": "gold_slot_performance",
    "description": "Daily aggregated slot machine performance metrics. Each row represents one machine for one gaming day. Includes financial metrics (coin-in, coin-out, hold), utilization metrics (hours played, sessions), and maintenance flags.",
    "columns": {
        "machine_id": "Unique identifier for the slot machine (format: SL-XXXX)",
        "hold_pct": "Casino hold percentage - the portion of money wagered that the casino retains. Formula: (coin_in - coin_out) / coin_in * 100. Industry standard: 2-15%. Values below 2% or above 15% may indicate machine issues.",
        "coin_in": "Total dollars wagered on this machine for the gaming day. Includes all denominations converted to dollar amount.",
        "adt": "Average Daily Theoretical - the expected casino revenue from this machine based on game math and denomination. Used for capacity planning."
    }
}
```

### 3. Define Synonyms and Aliases

Configure synonyms so IQ understands domain-specific terminology:

```json
{
    "synonyms": {
        "revenue": ["coin_in", "total_wagered", "handle"],
        "profit": ["hold", "win", "net_revenue"],
        "player": ["patron", "guest", "customer", "gambler"],
        "slot machine": ["slot", "game", "device", "unit"],
        "hold percentage": ["hold_pct", "hold rate", "house edge", "win percentage"]
    }
}
```

### 4. Create Measure Descriptions

For DAX measures in semantic models, include detailed descriptions:

```dax
-- Good: Descriptive measure with explanation
Total Revenue =
    -- Total gaming revenue across all slot machines
    -- Calculated as the sum of coin-in minus coin-out (net casino win)
    -- Use for: Financial reporting, floor performance analysis
    -- Time intelligence: Supports year-over-year, month-over-month comparisons
    SUMX(
        'SlotPerformance',
        'SlotPerformance'[CoinIn] - 'SlotPerformance'[CoinOut]
    )
```

### 5. Establish Clear Relationships

Well-defined relationships help IQ understand how to join tables:

```mermaid
erDiagram
    SLOT_MACHINE ||--o{ SLOT_PERFORMANCE : "generates"
    PLAYER ||--o{ PLAYER_SESSION : "plays"
    PLAYER_SESSION }o--|| SLOT_MACHINE : "on"
    PLAYER ||--o{ COMPLIANCE_EVENT : "triggers"
    SLOT_MACHINE }o--|| FLOOR_LOCATION : "located at"

    SLOT_MACHINE {
        string machine_id PK "Unique slot ID (SL-XXXX)"
        string manufacturer "Machine manufacturer"
        string game_title "Name of the game"
        decimal denomination "Bet denomination in dollars"
    }

    SLOT_PERFORMANCE {
        string machine_id FK "Links to SLOT_MACHINE"
        date gaming_date "The business day"
        decimal coin_in "Total wagered"
        decimal coin_out "Total paid out"
        decimal hold_pct "Casino hold percentage"
    }
```

---

## 📊 Semantic Model Optimization

### Optimization Checklist

| Area | Action | Impact on IQ |
|------|--------|-------------|
| **Naming** | Use business-friendly display names for all tables and columns | High - IQ maps NL terms to display names |
| **Descriptions** | Add descriptions to every table, column, and measure | Critical - Primary source for NL understanding |
| **Relationships** | Define all foreign key relationships explicitly | High - Enables correct joins |
| **Hierarchies** | Create date, geography, and product hierarchies | Medium - Enables drill-down questions |
| **Synonyms** | Configure synonyms for domain-specific terms | High - Handles industry jargon |
| **Formatting** | Set appropriate data types and format strings | Medium - Ensures correct output formatting |
| **Folders** | Organize measures into display folders | Low - Helps IQ categorize measures |

### Semantic Model Design Patterns

#### Pattern 1: Star Schema for IQ

```mermaid
flowchart TB
    subgraph Facts["📊 Fact Tables"]
        F1["fact_slot_performance"]
        F2["fact_player_sessions"]
        F3["fact_compliance_events"]
    end

    subgraph Dims["📐 Dimension Tables"]
        D1["dim_date"]
        D2["dim_machine"]
        D3["dim_player"]
        D4["dim_location"]
        D5["dim_game"]
    end

    F1 --> D1
    F1 --> D2
    F1 --> D4
    F1 --> D5
    F2 --> D1
    F2 --> D2
    F2 --> D3
    F3 --> D1
    F3 --> D3

    style Facts fill:#E67E22,stroke:#CA6F1E,color:#fff
    style Dims fill:#2E86C1,stroke:#1A5276,color:#fff
```

> 💡 **Tip**: Star schemas are strongly preferred over snowflake schemas for Fabric IQ because the simpler join paths produce more accurate query translations.

#### Pattern 2: Cross-Domain Semantic Model

For executive dashboards that span multiple agencies, create a unified semantic model with clear domain prefixes:

```
Executive Semantic Model
├── Gaming/
│   ├── Slot Revenue
│   ├── Table Game Revenue
│   └── Player Metrics
├── Agriculture (USDA)/
│   ├── Crop Production
│   ├── Acreage Planted
│   └── Yield by State
├── Environment (EPA)/
│   ├── Toxic Releases
│   ├── Facility Compliance
│   └── Chemical Trends
└── Weather (NOAA)/
    ├── Storm Events
    ├── Climate Observations
    └── Alert History
```

---

## ⚠️ Limitations and Workarounds

### Known Limitations

| Limitation | Details | Workaround |
|-----------|---------|-----------|
| **Complex Joins** | IQ may struggle with queries requiring 4+ table joins | Create pre-joined Gold views or denormalized tables |
| **Custom Functions** | Cannot call user-defined functions in generated queries | Wrap complex logic in views or materialized measures |
| **Ambiguous Terms** | Generic terms like "revenue" may map incorrectly across domains | Use domain-specific synonyms and clear naming |
| **Time Intelligence** | Complex fiscal calendar logic may not translate correctly | Pre-build fiscal calendar DAX measures |
| **Subqueries** | Nested subqueries are not always generated correctly | Simplify data model to reduce subquery need |
| **Language Support** | Best performance in English; other languages have reduced accuracy | Use English for queries; localize output separately |
| **Row Limits** | Results limited to 10,000 rows by default | Add explicit pagination or export to notebook |
| **Real-Time Data** | Slight latency when querying Eventhouse through IQ | Use KQL directly for sub-second latency needs |

### Improving Accuracy

When IQ returns incorrect results, use these strategies:

1. **Rephrase the Question** -- Be more specific about tables, time ranges, and metrics
2. **Add Context** -- Reference specific table or measure names in your question
3. **Provide Feedback** -- Use the thumbs up/down feedback to train IQ on your data model
4. **Check Metadata** -- Ensure descriptions accurately reflect column content
5. **Simplify the Model** -- Reduce ambiguity by consolidating similar columns

> 📝 **Note**: Fabric IQ improves over time as it learns from user feedback and query patterns within your organization.

---

## 🔐 Security Considerations

### Row-Level Security (RLS) Enforcement

Fabric IQ fully respects Row-Level Security defined in your semantic models. When a user asks a question, the response only includes data they are authorized to see.

```mermaid
flowchart LR
    subgraph User["👤 User Query"]
        U1["Floor Manager<br/>asks about revenue"]
    end

    subgraph IQ["🧠 Fabric IQ"]
        Q["Generated SQL/DAX"]
    end

    subgraph Security["🔐 Security Layer"]
        RLS["Row-Level Security"]
        CLS["Column-Level Security"]
        OLS["Object-Level Security"]
    end

    subgraph Result["📊 Filtered Result"]
        R["Only sees their<br/>floor's data"]
    end

    User --> IQ --> Security --> Result

    style Security fill:#C0392B,stroke:#922B21,color:#fff
```

### Security Best Practices

| Practice | Description |
|----------|-------------|
| **RLS on Sensitive Data** | Apply RLS to compliance, player PII, and financial tables |
| **CLS for PII** | Use Column-Level Security to mask SSN, credit card numbers |
| **Audit Logging** | Enable audit logging to track all IQ queries and who asked them |
| **Data Boundaries** | Configure data boundary settings to keep queries within region |
| **Role Testing** | Test IQ responses under each RLS role to verify correct filtering |

### Compliance Alignment

| Framework | IQ Consideration |
|-----------|-----------------|
| **NIGC MICS** | IQ queries against compliance tables are filtered per gaming floor authorization |
| **FedRAMP** | Federal workloads must have data boundary set to US regions only |
| **HIPAA** | Tribal Healthcare workspace IQ must enforce CLS on PHI columns |
| **PCI DSS** | Card number columns should be masked; IQ cannot reveal raw card data |
| **42 CFR Part 2** | Substance abuse treatment data requires explicit consent before IQ access |

### Audit Trail

All Fabric IQ interactions are logged in the Fabric audit log:

```kql
// Query Fabric IQ audit events
FabricAuditLogs
| where Activity == "FabricIQQuery"
| project
    Timestamp,
    UserId,
    WorkspaceName,
    NaturalLanguageQuery,
    GeneratedQuery,
    RowsReturned,
    ConfidenceScore
| order by Timestamp desc
```

---

## 📚 References

| Resource | URL |
|----------|-----|
| Microsoft Fabric Copilot Overview | https://learn.microsoft.com/fabric/get-started/copilot-fabric-overview |
| Q&A in Power BI | https://learn.microsoft.com/power-bi/natural-language/q-and-a-intro |
| Semantic Model Best Practices | https://learn.microsoft.com/fabric/fundamentals/semantic-models-best-practices |
| Row-Level Security in Fabric | https://learn.microsoft.com/fabric/security/service-admin-row-level-security |
| Fabric Admin Settings for Copilot | https://learn.microsoft.com/fabric/admin/service-admin-portal-copilot |

---

## 🧬 Ontology Items

> **Stage:** Public preview | **Verified:** 2026-12-04 | **Official:** [What is ontology (preview)?](https://learn.microsoft.com/fabric/iq/ontology/overview)

The ontology item in Fabric IQ defines **entity types, properties, relationships, rules and metrics** for your business and **binds** them to enterprise data so people, applications and AI agents share one vocabulary. An ontology is a virtual semantic and context layer: source data stays in the system that owns it, and consuming experiences query the live bound source. It is not a general-purpose query engine.

!!! warning "Old ontology experience retires on 2027-01-31"
    The old ontology experience retires on **January 31, 2027**. New instances can no longer be created through the Fabric interface (only through the ontology APIs and CI/CD). Use the in-product banner action to create a copy in the new experience. The copy keeps entity types, properties, bindings and relationship types; reconnect downstream consumers (agents, dashboards, other integrations) to the new item and recreate rules and Activator alerts manually. The old item remains until retirement.

### What you can model

| Capability | Stage | Official source |
|---|---|---|
| Entity types, properties, relationships, bindings, namespaces, inheritance, shared properties | Public preview | [Ontology overview](https://learn.microsoft.com/fabric/iq/ontology/overview) |
| Generate an ontology from Power BI semantic models (measures become metrics) | Public preview | [Generate from semantic models](https://learn.microsoft.com/fabric/iq/ontology/how-to-generate-from-semantic-models) |
| Rules (natural-language business logic linked to entities) | Public preview | [Business rules](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-rules) |
| Ontology agent (natural-language authoring, proposal-first changes) | Public preview | [Ontology agent](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-agent) |
| Import (RDF, Turtle, OWL, into an empty ontology) and export (RDF, Turtle); named version history | Public preview | [Import and export](https://learn.microsoft.com/fabric/iq/ontology/how-to-import-export) |
| Optional graph materialization | Public preview | [Materialize a graph](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-graph) |
| Ontology as data-agent context; ontology MCP server | Public preview | [Ontology MCP server](https://learn.microsoft.com/fabric/iq/ontology/how-to-use-ontology-mcp-server) |
| Ontology as a Real-Time Dashboard source | Public preview | [Create a Real-Time Dashboard](https://learn.microsoft.com/fabric/real-time-intelligence/dashboard-real-time-create) |

Data-binding sources during preview include semantic models, lakehouses, eventhouses, warehouses, SQL databases, mirrored databases and supported OneLake constructs (shortcuts, views, materialized views). Authoring and querying respect OneLake security and source-enforced RLS, OLS and CLS.

**Restrictions:** ontology tenant settings must be enabled by a Fabric administrator ([ontology tenant settings](https://learn.microsoft.com/fabric/iq/ontology/overview-tenant-settings)); the operations agent is not supported with a semantic-model-bound ontology (known issue); not available in GCC High. Commercial documentation does not establish government-cloud availability.

### Casino/Gaming ontology example (illustrative, synthetic)

An ontology might define a **Player** entity (tier, preferred denomination) bound to a Gold lakehouse table, a **SlotMachine** entity bound to an Eventhouse table of telemetry, and a relationship *Player plays SlotMachine*. A rule such as "a cash transaction at or above 10,000 USD requires a CTR" captures the compliance threshold in natural language for agents to read. All sample data in this repository is synthetic.

### Federal agency ontology example (illustrative)

Entity types such as **Facility**, **Inspection** and **Violation** (EPA) or **Station** and **Observation** (NOAA), related by foreign keys already present in the Gold layer.

### Configuring an ontology (portal)

1. A Fabric admin enables the ontology tenant settings.
2. In a workspace on a Fabric capacity, create a new **Ontology (preview)** item.
3. Create entity types and properties, or generate the ontology from a semantic model.
4. Create data bindings to your lakehouse, eventhouse or other supported source.
5. Add relationships and rules, then use the ontology from a data agent, the ontology agent or a Real-Time Dashboard.

Hands-on walkthrough: [Ontology, graph, plan and twin walkthrough](../tutorials/capability-refresh/intelligence/06-iq-ontology-graph-plan-twin/README.md) (created by the tutorial lanes).

---

## 📋 Plan Items

> **Stage:** GA (since July 2026; PowerTable billing personas GA August 2026) | **Verified:** 2026-12-04 | **Official:** [What is planning in Fabric?](https://learn.microsoft.com/fabric/iq/plan/overview)

Planning in Fabric IQ is a collaborative, no-code experience for planning, forecasting and reporting. It is available worldwide as part of the Microsoft Fabric SKU. Core components are **planning sheets**, **PowerTable sheets**, **intelligence sheets** and **Infobridge**, with write-back to a SQL database in Fabric. See [Fabric IQ planning](fabric-iq-planning.md) for the detailed page.

| Capability | Stage |
|---|---|
| Planning sheets, PowerTable sheets, intelligence sheets, Infobridge | GA |
| Native Planning Engine | Public preview |

> This page previously showed "Plan (Preview)" and an April 2026 "private preview" opt-in for F64+. Microsoft Learn states neither; Plan is GA.

---

## 🕸️ Knowledge Graph

> **Stage:** Graph item: public preview; ontology graph materialization: public preview | **Verified:** 2026-12-04

Graph in Microsoft Fabric is a **separate item over OneLake** queried with **Graph Query Language (GQL, ISO/IEC 39075)**; it is not a feature of ontology and not built on Eventhouse. An ontology-derived schema graph holds no instance data until you opt in to materialize the relevant data. See [Graph in Fabric](graph-in-fabric.md).

---

## 🤖 Data Agents Integration

| Capability | Stage | Official source |
|---|---|---|
| Data agent (lakehouse, warehouse, semantic model, KQL, mirrored database and ontology sources) | **GA** | [Data agent concepts](https://learn.microsoft.com/fabric/data-science/concept-data-agent) |
| Graph (NL2GQL) as a data agent source | Public preview | [Graph overview](https://learn.microsoft.com/fabric/graph/overview) |
| Operations agent | **GA** | [Operations agent](https://learn.microsoft.com/fabric/real-time-intelligence/operations-agent) |
| Fabric IQ in Microsoft 365 Copilot Chat, Copilot Cowork, Agent Builder, Fabric IQ MCP server | **GA** | [Integrations overview](https://learn.microsoft.com/fabric/iq/connectors/overview) |
| Fabric IQ in Microsoft Foundry; Copilot in Power BI and Fabric (embedded entry points) | Public preview | same |

Data agents use ontology as a data source; there is no separate "Fabric IQ data agent access" workspace settings page. Configure agent behaviour in the data agent item itself. See [Data agents](data-agents.md) and [Operations agent](operations-agent.md).

> **Conflict note (2026-12-04):** Microsoft's "Release status of AI and Copilot experiences" page still lists data agent, AI functions and AI services as Preview, while the data agent concepts article states the data agent is generally available. This page follows the specific article.

---

## 🔄 Fabric IQ Evolution

Fabric IQ is the Microsoft IQ layer that gives people and agents business context in three layers: unified data in OneLake, business intelligence from Power BI semantic models, and operational intelligence from ontologies. The IQ workload is itself labelled preview in Learn, while **individual items differ in stage**, so this page never uses one umbrella badge.

### Per-capability stage (verified 2026-12-04)

| Capability | Stage |
|---|---|
| IQ workload (container) | Preview label |
| Ontology item and ontology agent | Public preview |
| Graph item | Public preview |
| Plan | GA |
| Data agent | GA |
| Operations agent | GA |
| Fabric IQ MCP server | GA |

### Roadmap statements removed

Earlier revisions claimed "Expected GA H2 2026", a "private preview limited to F64+ with admin opt-in", and an automatic "v1 to v2 migration" of synonyms and feedback history. None of these appear in Microsoft Learn and they were removed. The only documented migration is from the **old ontology experience** to the new one (see the retirement notice above).

---

## 🔗 Related Documents

- [AI Copilot Configuration](ai-copilot-configuration.md) -- Full Copilot enablement guide
- [Real-Time Intelligence](real-time-intelligence.md) -- RTI integration with IQ
- [Fabric IQ planning](fabric-iq-planning.md), [Graph in Fabric](graph-in-fabric.md), [Operations agent](operations-agent.md), [Data agents](data-agents.md), [Fabric MCP](fabric-mcp.md)
- [Data Mesh Enterprise Patterns](data-mesh-enterprise-patterns.md) -- Cross-domain IQ strategies
- [Architecture](../architecture.md) -- System architecture overview
- [Security](../security.md) -- Security and compliance framework

---

> 📝 **Document Metadata**
> - **Author**: Documentation Team
> - **Reviewers**: Data Engineering, BI Team, Security
> - **Classification**: Internal
> - **Next Review**: 2026-06-12
