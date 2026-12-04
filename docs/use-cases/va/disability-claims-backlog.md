---
hero: assets/heroes/healthcare.svg
hero_alt: Disability claims backlog analytics for a federal benefits organization
type: feature
---
# Disability Claims Backlog Analytics (VA Mission Showcase Flagship)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. The processing centers, claims, veterans, decisions and every number in this demo are generated; nothing here describes the performance of any real VA office.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy va-disability-claims-backlog
    python -m scripts.demo_deploy validate va-disability-claims-backlog
    python -m scripts.demo_deploy local-run va-disability-claims-backlog
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `VA - Benefits`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks (NN 63), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_claims_backlog_kpis`, `gold_va_claims_rating_mix` and `gold_va_claims_center_scorecard`, a report, and a published Data Agent.

## Executive Summary

Disability compensation is one of the largest benefit programs a federal benefits organization runs, and the question leaders ask most is deceptively simple: how many claims are waiting, and how many have waited too long? The answer drives staffing, overtime, triage rules and, ultimately, how long a person waits for a decision that affects their income and health care eligibility.

This showcase answers that question end to end on Microsoft Fabric with a fully synthetic dataset. About 60,000 generated claims flow through a medallion pipeline into three gold tables, a Direct Lake semantic model with five DAX measures, a report, and a Fabric Data Agent that answers plain-English questions such as "which processing center has the highest backlog share right now?"

The data is built to tell a story so a ten-minute walkthrough has something to find:

1. **A surge and a recovery.** Receipts climb through FY24 and into FY25 after a presumptive-condition style change in eligibility, the backlog share of pending claims rises to roughly 40%, then falls to around 20% by FY26 as processing speeds up.
2. **Two slow centers.** Two of twelve invented regional processing centers take about 50% longer than their peers and top the backlog ranking.
3. **Priority lanes work.** Terminally ill and homeless priority groups complete much faster than standard claims; PACT Act style claims sit slightly faster than standard.
4. **A decision mix worth slicing.** Original claims are denied more often than supplemental and increase claims, and combined rating bands shift with claim type.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Disability compensation claims (synthetic) |
| **Window** | FY24 through FY26 (2023-10-01 to 2026-09-30), pinned, never `now()` |
| **Volume** | 60,000 claims (default), 12 invented processing centers |
| **Definition of backlog** | Pending more than 125 days at the month end |
| **Fabric workloads** | Lakehouse, Spark notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Fabric SKU** | F64 recommended, a smaller capacity is sufficient for the demo |
| **Gold tables** | 3 |

---

## Business Context

A benefits organization that decides hundreds of thousands of claims a year manages a flow, not a stock. Claims arrive with seasonality, are routed to regional centers, wait in queues, and leave with a decision. Three measures matter together:

- **Pending claims** is the inventory at a point in time.
- **Backlog** is the part of that inventory older than a threshold (125 days in this demo). It is the number that matters to the people waiting.
- **Days to complete** is the cycle time of claims that have left the queue.

Looking at any one alone misleads. Pending can fall because completions are rushed or because receipts slowed; backlog can fall while cycle time worsens if old claims are cleared first. The gold model therefore keeps received, completed, pending and backlog side by side for every center and month, so a report or an agent can show the flow and not just the stock.

The use case also illustrates a modeling point that is easy to get wrong in Power BI: pending and backlog are **snapshots**. Adding them across months is meaningless. The DAX measures in this demo take the latest month in the filter context for snapshot values and sum only the true flows (received, completed).

---

## Architecture

```mermaid
flowchart LR
    GEN["Python generator<br/>va_claims (seeded)"] --> PQ["Parquet files<br/>Files/output/va_claims"]
    PQ --> B["Bronze notebook 63<br/>centers, claims"]
    B --> S["Silver notebook 63<br/>typed, deduped,<br/>fiscal year"]
    S --> G["Gold notebook 63<br/>monthly snapshots,<br/>rating mix, scorecard"]
    G --> SM["Direct Lake<br/>semantic model"]
    SM --> PBI["Power BI report"]
    G --> DA["Fabric Data Agent<br/>(lakehouse SQL)"]
```

### Medallion Tables

| Layer | Table | Description |
|-------|-------|-------------|
| Bronze | `bronze_va_claims_centers` | 12 invented regional processing centers, the states each serves and a network |
| Bronze | `bronze_va_claims_claims` | One row per claim: type, priority group, received and completed dates, decision, rating band |
| Silver | `silver_va_claims_centers` | Deduplicated centers with trimmed names |
| Silver | `silver_va_claims_claims` | Typed dates, `is_completed`, `received_month`, received and completed fiscal years |
| Gold | `gold_va_claims_backlog_kpis` | Monthly received, completed, pending, backlog and averages by center |
| Gold | `gold_va_claims_rating_mix` | Completed claims by fiscal year, center, claim type, priority group, decision and rating band |
| Gold | `gold_va_claims_center_scorecard` | One row per center with totals, latest backlog and a backlog rank |

---

## Implementation in Fabric

### Synthetic data generator

`data_generation/generators/va/disability_claims.py` registers itself with the VA generator registry under the key `va_claims`. It reuses the shared synthetic dimensions (`facilities`, `veterans`, `date_spine`) so network assignments and veteran identifiers are consistent across the showcase. Generation is deterministic for a seed and does not write files; `generate.py` writes the two frames as parquet.

```bash
python data_generation/generate.py --dataset va_claims --records 60000 --seed 42
```

Key modeling choices:

| Mechanism | How it is generated |
|-----------|---------------------|
| Receipt seasonality | Weekday weighting, a spring peak and a surge window across FY24 to FY25 |
| Cycle time | Log-normal around a claim-type median (original 150, increase 115, supplemental 95 days) |
| Time trend | A multiplier that rises to 1.45 during the surge and falls to 0.80 by FY26 |
| Priority groups | Speed factors: terminally ill 0.30, homeless 0.55, PACT Act 0.92, standard 1.0 |
| Outlier centers | Two centers carry a 1.5 multiplier |
| Open claims | Any claim whose completion would fall after 2026-09-30 stays pending |
| Decisions | Grant, partial grant or deny; denial is higher for original claims; rating bands follow |

### Bronze notebook (`notebooks/bronze/63_va_claims.py`)

Reads each parquet file, enforces the declared schema by casting (a strict read schema fails when parquet stores int64 for an `IntegerType` column), checks the natural key for nulls, adds lineage columns and writes Delta with `overwrite` plus `overwriteSchema`, so reruns are idempotent.

### Silver notebook (`notebooks/silver/63_va_claims_cleansed.py`)

- Deduplicates on `center_id` and `claim_id` using the latest ingestion.
- Parses `received_date` and `completed_date` to `DATE` and turns the generator's `days_to_complete = -1` sentinel into `NULL`.
- Adds `is_completed`, `received_month` and fiscal years using `year(add_months(date, 3))`, which encodes the October fiscal start.
- Drops claims that would close before they were received.
- Runs `OPTIMIZE` with Z-order on `center_id`.

### Gold notebook (`notebooks/gold/63_va_claims_kpis.py`)

The core transformation builds a month spine and joins claims to it on an inequality, which yields a true month-end snapshot:

```python
pending = clm.alias("c").join(
    months.alias("m"),
    (col("c.received_date") <= col("m.month_end"))
    & (col("c.completed_date").isNull() | (col("c.completed_date") > col("m.month_end"))),
)
```

For each month and center the notebook counts pending claims and counts those with `datediff(month_end, received_date) > 125` as backlog. Received and completed claims come from simple group-bys, then everything is left-joined onto a month by center grid so months with no activity appear as zeros rather than gaps. The scorecard joins the final month's snapshot to lifetime totals and ranks centers by `backlog_pct`. Every gold row carries `data_label = 'SYNTHETIC'`.

### Gold table reference

| Table | Grain | Important columns |
|-------|-------|-------------------|
| `gold_va_claims_backlog_kpis` | month by center | `month_start`, `fiscal_year`, `center_id`, `center_name`, `claims_received`, `claims_completed`, `pending_claims`, `backlog_claims`, `backlog_pct`, `avg_days_pending`, `avg_days_to_complete` |
| `gold_va_claims_rating_mix` | fiscal year by center, claim type, priority, decision, band | `decisions`, `avg_days_to_complete`, `avg_conditions_claimed` |
| `gold_va_claims_center_scorecard` | center | `center_name`, `primary_state`, `network_id`, `claims_received`, `claims_completed`, `pending_claims`, `backlog_claims`, `backlog_pct`, `avg_days_to_complete`, `grant_rate_pct`, `pact_act_share_pct`, `backlog_rank` |

### DAX measures

| Measure | Definition |
|---------|-----------|
| Pending Claims | `CALCULATE(SUM(pending_claims), month_start = MAX(month_start))`, a snapshot at the latest month in context |
| Backlog Claims | Same pattern over `backlog_claims` |
| Backlog % | `DIVIDE([backlog at latest month], [pending at latest month])` |
| Claims Completed | `SUM(claims_completed)`, a true flow so it adds across months |
| Avg Days to Complete | `SUMX(avg_days_to_complete * claims_completed) / SUM(claims_completed)`, a completion-weighted average |

The semantic model relates both fact-like tables to `gold_va_claims_center_scorecard` on `center_id`, so the scorecard acts as the center dimension and a single center slicer filters everything.

---

## Power BI Visualizations

The report is a hand-designed, multi-page story built from the `report:` block in the use case manifest (VA theme; the render engine adds the page header and footer).

| Page | Visuals | What it shows |
|------|---------|---------------|
| Overview: "Ravenhaven and Maplevale carry the claims backlog" | KPI row (Pending Claims, Backlog Claims, Backlog %, Avg Days to Complete); line of pending and backlog claims by month; filled map of Backlog % by state; ranked bar of Avg Days to Complete (top 10 centers); decomposition tree of Backlog Claims by network and center | Headline position at the latest month, when the backlog appeared (early 2024) and peaked (November 2024), and which centers are slowest |
| Why: "Ravenhaven is both the slowest center and the one with the highest backlog share" | Scatter of Avg Days to Complete against Backlog % (size Pending Claims); key influencers on the rating decision; small-multiple lines of Backlog % per center | Whether slow centers are the ones with the backlog, and what shapes the decision mix |
| Decisions | Stacked column of Rating Decisions by fiscal year and outcome; donut by priority group; treemap by claim type; matrix of claim type by combined rating band with a color scale | How rating decisions break down |
| Worklist | Network and state slicers; center table with data bars on Backlog Claims and color scale on Backlog %; matrix of Backlog % by network and fiscal year | Where to send reinforcements |

Pending Claims, Backlog Claims and Backlog % are monthly stocks and show the latest month in cards; the trend line puts the month on the axis instead of summing it.

---

## Data Agent Sample Questions

The Data Agent is grounded on the three gold tables with five few-shot queries. Instructions repeat the disclaimer and tell the agent that pending and backlog are month-end snapshots.

| Question | What the agent should do |
|----------|--------------------------|
| How many claims are pending and in the backlog right now, by processing center? | Filter `gold_va_claims_backlog_kpis` to the latest `month_start` |
| How did total pending and backlog claims trend by month? | Sum by month, compute the share from the sums |
| Which processing centers take the longest to complete a claim? | Order the scorecard by `avg_days_to_complete` |
| What is the rating decision mix by claim type? | Sum `decisions` from the rating mix by type and decision |
| How many PACT Act claims were decided each fiscal year and how long did they take? | Filter the rating mix on `priority_group` |

Example SQL for the first question:

```sql
SELECT center_name, pending_claims, backlog_claims, backlog_pct
FROM gold_va_claims_backlog_kpis
WHERE month_start = (SELECT MAX(month_start) FROM gold_va_claims_backlog_kpis)
ORDER BY backlog_pct DESC
```

---

## Demo Script (10 minutes)

1. **Frame it (1 min).** State that all data is synthetic and the centers are invented. Show the architecture diagram.
2. **Show the model (2 min).** Open the semantic model, explain snapshot versus flow measures and why Backlog % divides two snapshots.
3. **Tell the surge story (3 min).** On the line chart, point to the climb through FY24 and the recovery in FY26.
4. **Find the outliers (2 min).** Switch to the center bar chart and name the two slowest centers.
5. **Ask the agent (2 min).** Ask for the current backlog by center, then for the decision mix by claim type.

---

## Program Background (Public Sources)

This section gives general public context only. It is never used as data in this demo and makes no statement about any real office.

The U.S. Department of Veterans Affairs publicly describes its disability compensation program as monthly tax-free payments to veterans whose service-connected conditions have a disability rating, assigned in percentage bands from 0 to 100 percent. Public materials from the Veterans Benefits Administration explain that a claim is generally considered part of the "backlog" when it has been pending more than 125 days, and the agency publishes aggregate claims statistics on its public benefits reports pages. Legislation passed in recent years expanded presumptive eligibility for toxic exposure conditions, which public reporting associates with higher claim volumes; the VA Office of Inspector General and the Government Accountability Office publish independent reviews of claims processing. Readers who want facts about the real program should use those official sources and not this synthetic demo.

---

## Related Documentation

- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): layer contracts used by the three notebooks
- [Star Schema Data Modeling](../../best-practices/data-modeling-star-schema.md): why the scorecard acts as the center dimension
- [Direct Lake](../../features/direct-lake.md): the semantic model connectivity mode
- [Data Agents](../../features/data-agents.md): grounding and few-shot design for the agent
- [Testing Strategies](../../best-practices/testing-strategies.md): how the generator and contracts are tested
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
- [VA Mission Showcase index](index.md)
