---
hero: assets/heroes/healthcare.svg
hero_alt: Long-term care census, occupancy, and home-based care analytics
type: feature
---
# Health Programs: Long-Term Care (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Facilities and every count are invented. Only facility-month aggregates exist: there are no resident or person-level rows, and nothing in this demo should be read as a statement about any real facility or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-long-term-care

    # 3. Deploy to the shared "VA - Health Programs" workspace and validate
    python -m scripts.demo_deploy deploy va-long-term-care
    python -m scripts.demo_deploy validate va-long-term-care
    ```
    **Creates:** workspace `VA - Health Programs` (shared with other VA showcase demos), `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 85), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_ltc_clc_kpis`, `gold_va_ltc_hbpc_kpis`, a report, and a published Data Agent.

## Executive Summary

Long-term care is a balance between two kinds of capacity. Institutional beds in a community living center must be well used and well run, while home-based primary care lets many veterans stay in their own homes. Leaders need census and occupancy, quality ratings, and home-based care enrolment in one view, by facility and over time, so they can see whether the shift toward home-based care is happening and whether the beds that remain are healthy.

This showcase builds that view on Microsoft Fabric from fully synthetic data. About 170 fictional facilities, of which roughly 40 operate a community living center, produce about 6,000 home-based care rows and about 1,500 center census rows over federal fiscal years FY24 through FY26 (the generator caps at 500,000). A medallion pipeline produces two gold tables behind a Direct Lake model, a Power BI report, and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **Census recovers.** Occupancy at community living centers rises toward capacity.
2. **Quality drifts up.** The average quality star score improves by about half a star.
3. **Home-based care grows.** Home-based primary care enrolment rises relative to capacity.
4. **Ten low centers.** A handful of centers run chronically at 55 to 66 percent occupancy.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Community living center census and quality, home-based primary care (synthetic) |
| **Volume** | 6,120 home-based care rows and about 1,500 census rows by default; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 85 (bronze, silver, gold) |

---

## Business Context

Long-term care is managed on four measures and each has a trap. **Average daily census** is a monthly snapshot, so across months it is averaged, not summed. **Occupancy** is census over bed capacity, and a center at 60 percent may be small, closing, or simply poorly referred to. **Quality stars** are a coarse five-point scale, so the report shows the average with the count of centers rather than treating a half-star as a trend. **Home-based care utilization** is enrolment over capacity and should be read beside visits per enrolled.

Three questions this demo answers: which centers are underused, is quality moving, and is home-based care growing?

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_ltc] --> F[Files/output/va_ltc<br/>parquet]
    F --> B[Bronze<br/>facilities, community living center census, home-based care]
    B --> S[Silver<br/>typed, deduplicated,<br/>validated]
    S --> K0[gold_va_ltc_clc_kpis]
    S --> K1[gold_va_ltc_hbpc_kpis]
    K0 --> D[Direct Lake semantic model]
    K1 --> D[Direct Lake semantic model]
    D --> R[Power BI report]
    D --> A[Data Agent]
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain |
|-------|-------|-------|
| `bronze_va_ltc_facilities` | Bronze | Facility |
| `bronze_va_ltc_clc_census` | Bronze | Community living center x month |
| `bronze_va_ltc_hbpc` | Bronze | Facility x month (home-based primary care) |
| `silver_va_ltc_*` | Silver | Same grains, parsed dates, validated counts |
| `gold_va_ltc_clc_kpis` | Gold | Community living center x month census, occupancy and quality stars |
| `gold_va_ltc_hbpc_kpis` | Gold | Facility x month home-based primary care capacity, enrolment and visits |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_ltc`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_ltc --count 6120 --output ./output
```

The story comes from explicit levers: a bed count per VAMC-type facility, a base occupancy with ten low outliers and a gentle upward trend, a base star rating per center plus drift and noise, and a home-based capacity per facility with utilization that rises from about 62 to 82 percent. Census never exceeds bed capacity.

### 2. Bronze, silver and gold

Notebook `85_va_ltc_census.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta tables so reruns are idempotent. The silver notebook deduplicates on each natural key, parses dates and rejects invalid counts. The gold notebook aggregates additive counters first and derives ratios second, which is what makes the DAX measures correct at every level of the report.

### 3. Semantic model and measures

| Measure | Definition |
|---------|------------|
| Average Daily Census | `DIVIDE(SUM(gold_va_ltc_clc_kpis[adc_total]), DISTINCTCOUNT(gold_va_ltc_clc_kpis[month]))` |
| Occupancy Rate | `DIVIDE(SUM(gold_va_ltc_clc_kpis[adc_total]), SUM(gold_va_ltc_clc_kpis[bed_capacity]))` |
| Avg Quality Stars | `DIVIDE(SUM(gold_va_ltc_clc_kpis[star_total]), SUM(gold_va_ltc_clc_kpis[facility_months]))` |
| Avg Monthly HBPC Enrolled | `DIVIDE(SUM(gold_va_ltc_hbpc_kpis[hbpc_enrolled]), DISTINCTCOUNT(gold_va_ltc_hbpc_kpis[month]))` |
| HBPC Utilization | `DIVIDE(SUM(gold_va_ltc_hbpc_kpis[hbpc_enrolled]), SUM(gold_va_ltc_hbpc_kpis[hbpc_capacity]))` |

### 4. Verify

```sql
SELECT month,
       SUM(adc_total) * 1.0 / SUM(bed_capacity) AS occupancy_rate
FROM gold_va_ltc_clc_kpis
GROUP BY month
ORDER BY month;
```

Occupancy should trend up month over month. The `dax_smoke` check evaluates all five measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Occupancy lines | `Occupancy Rate` by `month` | Show the recovery |
| Center table | `gold_va_ltc_clc_kpis` with `occupancy_rate`, `avg_quality_star` | Find the low-occupancy centers |
| Quality bars | `Avg Quality Stars` by `network_id` | Compare networks |
| Home-based care columns | `Avg Monthly HBPC Enrolled` by `month` | Show the shift to home-based care |
| KPI cards | `Average Daily Census`, `Occupancy Rate`, `Avg Quality Stars`, `HBPC Utilization` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- Which community living centers have the lowest occupancy?
- How has the average quality star score changed by month?
- How has home-based primary care utilization changed over time?
- What is the average daily census by network?
- Which network has the highest home-based primary care utilization?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Demo Script (10 minutes)

1. **Set the scene (1 min).** Show the diagram; say the data is invented and aggregate only.
2. **Census (2 min).** Show occupancy recovering.
3. **Low centers (2 min).** Open the center table and filter to the lowest occupancy.
4. **Home-based care (2 min).** Show enrolment and utilization rising.
5. **Ask the agent (2 min).** Ask for the ten centers with the lowest occupancy.
6. **Close (1 min).** Tie the two kinds of capacity together.

---

## Cost and Operations Notes

- The default volume runs comfortably on a small capacity; scale the record count to stress the pipeline.
- The workspace `VA - Health Programs` is shared. Table and notebook names are distinct (`gold_va_ltc_*` and notebook 85), and the deploy toolkit checks for collisions.
- Every write is a full overwrite of a deduplicated frame, so any notebook is safe to rerun.
- Only facility-month aggregates exist; there is no personal data of any kind in the demo.

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo or about any real facility or program.

The U.S. Department of Veterans Affairs publicly describes its community living centers, which provide skilled nursing and long-term care, and publicly describes home-based primary care for Veterans with complex chronic conditions. Public reports also discuss quality ratings for these centers. The measures used here mirror those public concepts in general terms, but every census, rating, facility, and trend is invented. For authoritative background, consult the VA's public geriatrics and extended care pages and the public reports of the VA Office of Inspector General and the Government Accountability Office.

---

## Related Documentation

- [Access and Wait Times](health-access-wait-times.md): a companion health demo
- [Community Care](community-care.md): a companion health demo
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
