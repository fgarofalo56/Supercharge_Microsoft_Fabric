---
hero: assets/heroes/decisions.svg
hero_alt: Decision review lanes, pending inventory and days to decision
type: feature
---
# Benefits: Decision Reviews and Appeals (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Appeals, review lanes, volumes, outcomes, and timelines are invented, and nothing in this demo should be read as a statement about any real person, case, or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-appeals

    # 3. Deploy to the shared "VA - Benefits" workspace and validate
    python -m scripts.demo_deploy deploy va-appeals
    python -m scripts.demo_deploy validate va-appeals
    ```
    **Creates:** workspace `VA - Benefits`, `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 72), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_appeals_decision_kpis`, `gold_va_appeals_inventory_kpis`, a report, and a published Data Agent. This is a long-tail demo: the code, manifest and doc ship in the repository, and it is rehearsed locally rather than kept deployed.

## Executive Summary

A veteran who disagrees with a benefits decision can choose among several review paths. Each path trades speed for formality: a higher-level review or a supplemental claim is measured in months, while an appeal to a board is measured in years. Leaders therefore watch three things together: how long each lane takes, how the outcomes split between grant, deny and remand, and how large the pending inventory is. A growing inventory with an aging average is the early warning that a lane is falling behind.

This showcase builds that view on Microsoft Fabric from fully synthetic data. About 20,000 invented decision-review records (the generator scales to 500,000) are spread across three lanes, fifty states, and federal fiscal years FY24 through FY26, together with a month-end pending inventory per lane derived from the same rows. A medallion pipeline turns this into two gold tables behind a Direct Lake model, a Power BI report and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **Lanes differ by an order of magnitude.** Board appeals average well over a year; review lanes take roughly three to four months.
2. **Remands concentrate in the Board lane.** Its remand rate is about three times the review lanes.
3. **Review lanes speed up.** Average days to decision fall across the window while the Board lane stays flat.
4. **Recent filings are still pending.** Appeals whose decision would land after the window end stay open, so the inventory grows toward the end.

| Attribute | Detail |
|-----------|--------|
| **Domain** | VA Benefits (decision reviews) (synthetic) |
| **Records** | 20,000 in the deploy manifest; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 72 (bronze, silver, gold) |

---

## Business Context

Decision review is managed with three numbers, and each has a trap.

**Days to decision** is only defined for decided appeals. Averaging over pending cases would hide the long tail, so the measure divides by decided counts and the report shows the pending inventory next to it.

**Outcome rates** need the same denominator. Grant, deny and remand rates here are shares of decided appeals, which keeps a lane with a big pending backlog from looking better than it is.

**Pending inventory** is a stock, not a flow. Month-end counts cannot be summed across months, so the semantic model exposes a latest-month measure and the report uses a month slicer.

Three questions this demo answers: which lane is slowest, where do remands come from, and is the pending inventory aging.

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_appeals] --> F[Files/output/va_appeals<br/>parquet]
    F --> B[Bronze<br/>decisions, inventory]
    B --> S[Silver<br/>typed, deduplicated,<br/>status recomputed]
    S --> K[gold_va_appeals_decision_kpis<br/>lane x state x month]
    S --> I[gold_va_appeals_inventory_kpis<br/>lane x month-end]
    K --> D[Direct Lake semantic model]
    I --> D
    D --> R[Power BI report]
    K --> A[Data Agent]
    I --> A
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain | Key columns |
|-------|-------|-------|-------------|
| `bronze_va_appeals_decisions` | Bronze | Appeal | `appeal_id`, `lane`, `issue_type`, `state`, `received_date`, `decision_date`, `days_to_decision`, `outcome`, `status` |
| `bronze_va_appeals_inventory` | Bronze | Lane x month-end | `snapshot_month`, `lane`, `pending_count`, `avg_age_days` |
| `silver_va_appeals_*` | Silver | Same grains | parsed dates, `received_month`, recomputed `status` |
| `gold_va_appeals_decision_kpis` | Gold | Lane x state x received month | appeals, decided, granted, denied, remanded, totals, rates |
| `gold_va_appeals_inventory_kpis` | Gold | Lane x month-end | `pending_count`, `avg_age_days`, `total_pending_age_days` |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_appeals`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_appeals --count 20000 --output ./output
```

The story comes from explicit levers: a gamma-distributed days-to-decision by lane (about 95, 120 and 640 days), a 20 percent speed-up for review lanes across the window, lane-specific grant, deny and remand probabilities, and a decision date that falls past the window end for recent filings, which leaves those appeals pending. The month-end inventory is computed from the decision rows so the two tables always agree.

### 2. Bronze and silver

Notebook `72_va_appeals_decisions.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta table so reruns are idempotent. Notebook `72_va_appeals_decisions_cleansed.py` deduplicates on each natural key, parses dates, and applies the rules below.

Silver drops negative durations, recomputes `status` from whether a decision date exists, and derives `received_month` for the gold grain.

### 3. Gold and semantic model

Notebook `72_va_appeals_decisions_kpis.py` aggregates additive counters first and derives ratios second, which keeps the DAX measures correct at every level of the report.

| Measure | Definition |
|---------|------------|
| Appeals | `SUM(appeals)` |
| Avg Days to Decision | `DIVIDE(SUM(total_days_to_decision), SUM(decided))` |
| Grant Rate | `DIVIDE(SUM(granted), SUM(decided))` |
| Remand Rate | `DIVIDE(SUM(remanded), SUM(decided))` |

### 4. Verify

```sql
SELECT lane,
       SUM(total_days_to_decision) * 1.0 / SUM(decided) AS avg_days
FROM gold_va_appeals_decision_kpis
GROUP BY lane
ORDER BY avg_days DESC;
```

The `dax_smoke` check evaluates the manifest measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Lane bars | `Appeals` by `lane` | Volume by review path |
| Days to decision by lane | `Avg Days to Decision` by `lane`, `received_month` | Show the Board lane gap and review-lane speed-up |
| Outcome stacked bars | granted, denied, remanded by `lane` | Where remands concentrate |
| Pending inventory trend | `pending_count` by `snapshot_month`, legend `lane` | Watch the backlog age |
| KPI cards | `Appeals`, `Avg Days to Decision`, `Grant Rate`, `Remand Rate` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- How long does each review lane take to reach a decision?
- What are the grant and remand rates by lane?
- How many appeals are pending by lane in the latest month?
- Which states received the most appeals?
- Is the Board lane inventory getting older over time?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo. The U.S. Department of Veterans Affairs publicly describes several ways to ask for a review of a benefits decision, including a higher-level review by a more senior reviewer, a supplemental claim with new evidence, and an appeal to the Board of Veterans' Appeals. VA also publishes aggregate processing statistics. The lane names used here mirror those public categories, but every volume, timeline and outcome rate in this demo is invented. For authoritative figures, consult VA's public decision review pages and the public reports of the Board of Veterans' Appeals rather than inferring anything from this synthetic demo.

---

## Related Documentation

- [VA Mission Showcase index](index.md): the full set of synthetic VA demos
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
