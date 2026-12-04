---
hero: assets/heroes/healthcare.svg
hero_alt: Women veterans health coverage and screening analytics
type: feature
---
# Health Programs: Women Veterans Health (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Facilities and every count are invented. Only facility-month aggregates exist: there are no person-level rows, and nothing in this demo should be read as a statement about any real facility or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-women-veterans

    # 3. Deploy to the shared "VA - Health Programs" workspace and validate
    python -m scripts.demo_deploy deploy va-women-veterans
    python -m scripts.demo_deploy validate va-women-veterans
    ```
    **Creates:** workspace `VA - Health Programs` (shared with other VA showcase demos), `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 84), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_women_facility_kpis`, `gold_va_women_network_trend`, a report, and a published Data Agent.

## Executive Summary

As the number of women veterans grows, a health system has to make sure care is built for them: enough women's health primary care providers, maternity care that is coordinated rather than left to chance, and routine screening such as mammography that actually happens. Leaders need those measures by facility and network, over time, next to the enrolled population they apply to.

This showcase builds that view on Microsoft Fabric from fully synthetic data. About 170 fictional facilities over federal fiscal years FY24 through FY26 produce roughly 6,000 facility-month rows (the generator caps at 500,000). A medallion pipeline produces two gold tables behind a Direct Lake model, a Power BI report, and a Fabric Data Agent. Everything is a facility-level aggregate.

The data is shaped to give a walkthrough something to find:

1. **Growing enrolment.** The enrolled women veteran population grows about five percent a year.
2. **Improving coverage.** The share of women assigned to a women's health primary care provider rises.
3. **Better screening and coordination.** Mammography screening and 7-day maternity coordination both improve.
4. **Fourteen thin facilities.** A set of rural-leaning facilities has thin provider coverage and lags on every rate.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Women veterans enrolment, provider coverage, maternity coordination, and screening (synthetic) |
| **Volume** | 6,120 facility-month rows by default (170 facilities x 36 months); capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 84 (bronze, silver, gold) |

---

## Business Context

Four measures matter here and each has a trap. **Enrolment** is a monthly snapshot, so it must be averaged, not summed, across months. **Provider coverage** is the share of enrolled women assigned to a women's health primary care provider, with providers-to-women ratio as context. **Maternity coordination** is judged within seven days of a referral and only means something when referrals are not tiny; small facilities have noisy rates. **Mammography screening** uses eligible women as its denominator.

Three questions this demo answers: which facilities are thinly covered, is screening improving, and is maternity coordination keeping pace?

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_women] --> F[Files/output/va_women<br/>parquet]
    F --> B[Bronze<br/>facilities, facility-month counts]
    B --> S[Silver<br/>typed, deduplicated,<br/>validated]
    S --> K0[gold_va_women_facility_kpis]
    S --> K1[gold_va_women_network_trend]
    K0 --> D[Direct Lake semantic model]
    K1 --> D[Direct Lake semantic model]
    D --> R[Power BI report]
    D --> A[Data Agent]
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain |
|-------|-------|-------|
| `bronze_va_women_facilities` | Bronze | Facility |
| `bronze_va_women_facility_monthly` | Bronze | Facility x month (counts) |
| `silver_va_women_*` | Silver | Same grains, parsed dates, validated counts |
| `gold_va_women_facility_kpis` | Gold | Facility x month counts and coverage, coordination and screening rates |
| `gold_va_women_network_trend` | Gold | Network x month counts and rates |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_women`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_women --count 6120 --output ./output
```

The story comes from explicit levers: a size factor per facility, population growth with a monthly trend, provider counts scaled to enrolment, coverage, coordination, and screening rates that improve over time, and a penalty on fourteen randomly chosen thin facilities. Binomial draws keep every sub-count within its denominator.

### 2. Bronze, silver and gold

Notebook `84_va_women_facility_monthly.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta tables so reruns are idempotent. The silver notebook deduplicates on each natural key, parses dates and rejects invalid counts. The gold notebook aggregates additive counters first and derives ratios second, which is what makes the DAX measures correct at every level of the report.

### 3. Semantic model and measures

| Measure | Definition |
|---------|------------|
| Avg Monthly Enrolled Women Veterans | `DIVIDE(SUM(gold_va_women_facility_kpis[enrolled_women_veterans]), DISTINCTCOUNT(gold_va_women_facility_kpis[month]))` |
| WH PCP Coverage Rate | `DIVIDE(SUM(gold_va_women_facility_kpis[women_with_wh_pcp]), SUM(gold_va_women_facility_kpis[enrolled_women_veterans]))` |
| Mammography Screening Rate | `DIVIDE(SUM(gold_va_women_facility_kpis[mammography_screened]), SUM(gold_va_women_facility_kpis[mammography_eligible]))` |
| Maternity Coordination Rate | `DIVIDE(SUM(gold_va_women_facility_kpis[maternity_coordinated_7d]), SUM(gold_va_women_facility_kpis[maternity_referrals]))` |
| Maternity Referrals | `SUM(gold_va_women_facility_kpis[maternity_referrals])` |

### 4. Verify

```sql
SELECT network_id,
       SUM(women_with_wh_pcp) * 1.0 / SUM(enrolled_women_veterans) AS coverage
FROM gold_va_women_network_trend
GROUP BY network_id
ORDER BY coverage ASC;
```

The first rows should be the weakest networks. The `dax_smoke` check evaluates all five measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Coverage lines | `WH PCP Coverage Rate` by `month`, legend `network_id` | Show coverage improving |
| Facility scatter | `wh_pcp_coverage_rate` against `mammography_screening_rate`, size `enrolled_women_veterans` | Find thin facilities |
| Screening columns | `Mammography Screening Rate` by `month` | Trend |
| Network maternity bars | `Maternity Coordination Rate` by `network_id` | Compare networks |
| KPI cards | `Avg Monthly Enrolled Women Veterans`, `WH PCP Coverage Rate`, `Mammography Screening Rate`, `Maternity Coordination Rate` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- Which facilities have the lowest women's health provider coverage?
- How has the mammography screening rate changed by month?
- What share of maternity referrals were coordinated within 7 days, by network?
- How many enrolled women veterans did each network have on average each month?
- Which state has the lowest mammography screening rate?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Demo Script (10 minutes)

1. **Set the scene (1 min).** Show the diagram; say the data is invented and aggregate only.
2. **Population (2 min).** Show enrolment growth.
3. **Coverage (2 min).** Show provider coverage by network.
4. **Thin facilities (2 min).** Use the scatter to find the outliers.
5. **Ask the agent (2 min).** Ask for the facilities with the lowest coverage.
6. **Close (1 min).** Tie coverage to screening and maternity care.

---

## Cost and Operations Notes

- The default volume runs comfortably on a small capacity; scale the record count to stress the pipeline.
- The workspace `VA - Health Programs` is shared. Table and notebook names are distinct (`gold_va_women_*` and notebook 84), and the deploy toolkit checks for collisions.
- Every write is a full overwrite of a deduplicated frame, so any notebook is safe to rerun.
- Only facility-month aggregates exist; there is no personal data of any kind in the demo.

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo or about any real facility or program.

The U.S. Department of Veterans Affairs publicly describes its women veterans health programs, including designated women's health primary care providers, maternity care coordination, and routine screening such as mammography, and public reports describe the growing population of women veterans. The measures used here mirror those public concepts in general terms, but every count, rate, facility, and trend is invented. For authoritative background, consult the VA's public women veterans health pages and the public reports of the VA Office of Inspector General and the Government Accountability Office.

---

## Related Documentation

- [Access and Wait Times](health-access-wait-times.md): a companion health demo
- [Community Care](community-care.md): a companion health demo
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
