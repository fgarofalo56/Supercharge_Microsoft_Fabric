---
hero: assets/heroes/healthcare.svg
hero_alt: EHR go-live operations analytics
type: feature
---
# Health Access: EHR Go-Live Operations (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Sites, waves, dates, tickets, and counts are invented, and nothing in this demo should be read as a statement about any real facility, vendor, or schedule.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-ehr-golive-ops

    # 3. Deploy to the shared "VA - Health Access" workspace and validate
    python -m scripts.demo_deploy deploy va-ehr-golive-ops
    python -m scripts.demo_deploy validate va-ehr-golive-ops
    ```
    **Creates:** workspace `VA - Health Access` (shared with other VA showcase demos), `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 81), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_ehr_ticket_kpis`, `gold_va_ehr_adoption_kpis`, a report, and a published Data Agent.

## Executive Summary

Moving a medical center to a new electronic health record is as much an operations problem as a technology one. In the weeks after go-live, the help desk fills with tickets, clinicians are still completing training, and downtime minutes matter more than at any other time. Leaders running a multi-wave rollout need to see, by site and wave, how many tickets are arriving, how fast they close, how many users are trained and active, and how much downtime the site has seen.

This showcase builds that view on Microsoft Fabric from fully synthetic data. Twenty-four fictional sites go live in four waves between 2024 and 2026, generating about 30,000 tickets (the generator scales to 500,000) and monthly adoption records over federal fiscal years FY24 through FY26. A medallion pipeline produces two gold tables behind a Direct Lake model, a Power BI report, and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **The go-live spike.** Tickets surge in the first weeks after a site goes live and then decay.
2. **Severity matters.** Severity 1 tickets resolve fastest; severity 4 tickets take days.
3. **A problem wave.** Wave 3 has an interface-integration issue: more tickets in that category and slower resolution.
4. **Adoption climbs.** Training completion and active use rise month by month, while downtime is worst at go-live.

| Attribute | Detail |
|-----------|--------|
| **Domain** | EHR go-live help-desk, adoption, and downtime (synthetic) |
| **Volume** | 30,000 tickets in the deploy manifest; 40,000 by default; 24 sites; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 81 (bronze, silver, gold) |

---

## Business Context

A rollout is managed with a small set of numbers. **Ticket volume** is read against days since go-live, because a spike at week one is expected while a spike at week twelve is a problem. **Time to resolve** must be computed over resolved tickets only, and by severity, since a severity 1 outage and a printer request are not comparable. **Training completion** and **active user rate** show whether people are ready, and **downtime minutes** show the cost of instability.

Three questions this demo answers: which wave and category are struggling, how quickly are tickets closing, and is adoption keeping pace?

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_ehr] --> F[Files/output/va_ehr<br/>parquet]
    F --> B[Bronze<br/>sites, tickets, adoption]
    B --> S[Silver<br/>typed, deduplicated,<br/>validated]
    S --> K0[gold_va_ehr_ticket_kpis]
    S --> K1[gold_va_ehr_adoption_kpis]
    K0 --> D[Direct Lake semantic model]
    K1 --> D[Direct Lake semantic model]
    D --> R[Power BI report]
    D --> A[Data Agent]
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain |
|-------|-------|-------|
| `bronze_va_ehr_sites` | Bronze | Go-live site |
| `bronze_va_ehr_tickets` | Bronze | Help-desk ticket |
| `bronze_va_ehr_adoption` | Bronze | Site x month |
| `silver_va_ehr_*` | Silver | Same grains, parsed dates, validated counts |
| `gold_va_ehr_ticket_kpis` | Gold | Site x month x category x severity with site name, state and wave |
| `gold_va_ehr_adoption_kpis` | Gold | Site x month training completion, active use and downtime |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_ehr`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_ehr --count 30000 --output ./output
```

The story comes from explicit levers: four go-live waves with fixed dates, tickets drawn by days since go-live from a decaying distribution, a severity-by-severity resolution time, a wave 3 multiplier on volume, hours, and interface tickets, and adoption rates that climb with months since go-live while downtime decays.

### 2. Bronze, silver and gold

Notebook `81_va_ehr_golive_ops.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta tables so reruns are idempotent. The silver notebook deduplicates on each natural key, parses dates and rejects invalid counts. The gold notebook aggregates additive counters first and derives ratios second, which is what makes the DAX measures correct at every level of the report.

### 3. Semantic model and measures

| Measure | Definition |
|---------|------------|
| Tickets | `SUM(gold_va_ehr_ticket_kpis[tickets])` |
| Avg Hours to Resolve | `DIVIDE(SUM(gold_va_ehr_ticket_kpis[hours_total]), SUM(gold_va_ehr_ticket_kpis[resolved_tickets]))` |
| % Resolved | `DIVIDE(SUM(gold_va_ehr_ticket_kpis[resolved_tickets]), SUM(gold_va_ehr_ticket_kpis[tickets]))` |
| Training Completion Rate | `DIVIDE(SUM(gold_va_ehr_adoption_kpis[users_trained]), SUM(gold_va_ehr_adoption_kpis[users_total]))` |
| Active User Rate | `DIVIDE(SUM(gold_va_ehr_adoption_kpis[active_users]), SUM(gold_va_ehr_adoption_kpis[users_total]))` |
| Downtime Minutes | `SUM(gold_va_ehr_adoption_kpis[downtime_minutes])` |

### 4. Verify

```sql
SELECT wave,
       SUM(hours_total) / SUM(resolved_tickets) AS avg_hours
FROM gold_va_ehr_ticket_kpis
GROUP BY wave
ORDER BY avg_hours DESC;
```

Wave 3 should be the first row. The `dax_smoke` check evaluates all six measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Tickets by month by wave | `Tickets` by `opened_month`, legend `wave` | See the go-live spikes |
| Category bars | `Avg Hours to Resolve` by `category` | Find slow categories |
| Severity matrix | `Tickets` and `Avg Hours to Resolve` by `severity` | Check that severity 1 closes fastest |
| Adoption lines | `Training Completion Rate` and `Active User Rate` by `month` | Show readiness climbing |
| KPI cards | `Tickets`, `Avg Hours to Resolve`, `Training Completion Rate`, `Downtime Minutes` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- Which ticket categories take the longest to resolve?
- How many tickets did each go-live wave generate?
- Which sites have the lowest training completion rate?
- How many downtime minutes did each wave record?
- Which site had the most downtime minutes in its first month?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Demo Script (10 minutes)

1. **Set the scene (1 min).** Show the diagram; say the sites and waves are invented.
2. **The spike (2 min).** Open tickets by month and point at each wave.
3. **The problem wave (2 min).** Compare resolution time by wave and category.
4. **Adoption (2 min).** Show training and active use climbing.
5. **Ask the agent (2 min).** Ask for the slowest ticket categories.
6. **Close (1 min).** Tie operations to readiness: the data tells you where to send help.

---

## Cost and Operations Notes

- The default volume runs comfortably on a small capacity; scale the record count to stress the pipeline.
- The workspace `VA - Health Access` is shared. Table and notebook names are distinct (`gold_va_ehr_*` and notebook 81), and the deploy toolkit checks for collisions.
- Every write is a full overwrite of a deduplicated frame, so any notebook is safe to rerun.
- Sites are a fictional subset of the shared facility dimension; there is no personal data of any kind in the demo.

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo or about any real facility or program.

The U.S. Department of Veterans Affairs publicly describes a multi-year electronic health record modernization program that deploys a new system to medical centers in phases, and public reports describe go-live support, training, and the operational challenges of each deployment. The structure used here, waves of sites with help-desk tickets and adoption tracking, mirrors that public description in general terms, but every site, date, ticket, and count is invented. For authoritative background, consult the VA's public EHR modernization pages and the public reports of the VA Office of Inspector General and the Government Accountability Office.

---

## Related Documentation

- [Access and Wait Times](health-access-wait-times.md): a companion health demo
- [Community Care](community-care.md): a companion health demo
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
