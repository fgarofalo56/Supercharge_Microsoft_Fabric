---
hero: assets/heroes/healthcare.svg
hero_alt: Pharmacy fills and opioid safety analytics
type: feature
---
# Health Access: Pharmacy and Opioid Safety (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Facilities and every count are invented. Only facility-month aggregates exist: there are no patient or prescriber rows, and nothing in this demo should be read as a statement about any real facility or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-pharmacy-opioid-safety

    # 3. Deploy to the shared "VA - Health Access" workspace and validate
    python -m scripts.demo_deploy deploy va-pharmacy-opioid-safety
    python -m scripts.demo_deploy validate va-pharmacy-opioid-safety
    ```
    **Creates:** workspace `VA - Health Access` (shared with other VA showcase demos), `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 80), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_pharmacy_osi_kpis`, `gold_va_pharmacy_fill_kpis`, a report, and a published Data Agent.

## Executive Summary

A pharmacy program is judged on two things at once: how many prescriptions it fills and how safely it handles the riskiest ones. For opioids, safety is not about volume. It is about whether the share of patients on high-dose therapy is falling, whether naloxone is co-prescribed to patients who may need it, and whether patients are avoiding concurrent benzodiazepines. Leaders need those rates by facility, over time, next to the fill volume and the mail-order versus window mix.

This showcase builds that view on Microsoft Fabric from fully synthetic data. About 170 fictional facilities over federal fiscal years FY24 through FY26 produce roughly 6,000 facility-month opioid safety rows and about twice as many fill rows by channel (the generator caps at 500,000). A medallion pipeline produces two gold tables behind a Direct Lake model, a Power BI report, and a Fabric Data Agent. Everything is a facility-level aggregate.

The data is shaped to give a walkthrough something to find:

1. **Falling high-dose share.** The percent of opioid patients on high-dose therapy declines over the window.
2. **Rising naloxone co-prescribing.** The rate climbs from roughly 30 to roughly 65 percent.
3. **Fewer concurrent benzodiazepines.** The concurrent rate declines.
4. **Mail order grows.** Mail-order share of fills rises, and nine laggard facilities stand out on safety.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Pharmacy fills and opioid safety rates, facility-level aggregates (synthetic) |
| **Volume** | 6,120 facility-month safety rows and 12,240 fill rows by default; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 80 (bronze, silver, gold) |

---

## Business Context

Opioid safety initiatives are managed on rates, and each rate has a trap. The **high-dose share** is a ratio of high-dose patients to all patients on opioids, so it must be computed from summed counts, never averaged across facilities. **Naloxone co-prescribing** should rise as a program matures, but a rate that rises everywhere can hide a laggard facility. The **concurrent benzodiazepine rate** needs the same denominator as the others so the three can be compared.

Fill volume is a separate story. Mail-order fills carry longer days supply than window fills, so the report shows average days supply beside the channel mix. Because everything here is aggregated at facility level, the demo answers program questions without any individual prescription or patient data.

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_pharmacy] --> F[Files/output/va_pharmacy<br/>parquet]
    F --> B[Bronze<br/>facilities, fills, opioid safety]
    B --> S[Silver<br/>typed, deduplicated,<br/>validated]
    S --> K0[gold_va_pharmacy_osi_kpis]
    S --> K1[gold_va_pharmacy_fill_kpis]
    K0 --> D[Direct Lake semantic model]
    K1 --> D[Direct Lake semantic model]
    D --> R[Power BI report]
    D --> A[Data Agent]
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain |
|-------|-------|-------|
| `bronze_va_pharmacy_facilities` | Bronze | Facility |
| `bronze_va_pharmacy_opioid_safety` | Bronze | Facility x month (counts) |
| `bronze_va_pharmacy_fills` | Bronze | Facility x month x channel (counts) |
| `silver_va_pharmacy_*` | Silver | Same grains, parsed dates, validated counts |
| `gold_va_pharmacy_osi_kpis` | Gold | Facility x month high-dose, naloxone co-prescribing and concurrent benzodiazepine rates |
| `gold_va_pharmacy_fill_kpis` | Gold | Facility x month x channel prescription fills and days supply |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_pharmacy`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_pharmacy --count 6120 --output ./output
```

The story comes from explicit levers: rates that move linearly over time (high-dose from 8.5 to 5.5 percent, naloxone from 30 to 65 percent, concurrent benzodiazepines from 10.5 to 7 percent), a laggard penalty on nine facilities, a mail-order share rising from 55 to 68 percent, and binomial draws for every count so sub-counts never exceed the opioid patient count.

### 2. Bronze, silver and gold

Notebook `80_va_pharmacy_opioid_safety.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta tables so reruns are idempotent. The silver notebook deduplicates on each natural key, parses dates and rejects invalid counts. The gold notebook aggregates additive counters first and derives ratios second, which is what makes the DAX measures correct at every level of the report.

### 3. Semantic model and measures

| Measure | Definition |
|---------|------------|
| Opioid Patients | `SUM(gold_va_pharmacy_osi_kpis[opioid_patients])` |
| % High-Dose | `DIVIDE(SUM(gold_va_pharmacy_osi_kpis[high_dose_patients]), SUM(gold_va_pharmacy_osi_kpis[opioid_patients]))` |
| Naloxone Co-Prescribing Rate | `DIVIDE(SUM(gold_va_pharmacy_osi_kpis[naloxone_coprescribed]), SUM(gold_va_pharmacy_osi_kpis[opioid_patients]))` |
| Concurrent Benzodiazepine Rate | `DIVIDE(SUM(gold_va_pharmacy_osi_kpis[benzo_concurrent]), SUM(gold_va_pharmacy_osi_kpis[opioid_patients]))` |
| Prescriptions Filled | `SUM(gold_va_pharmacy_fill_kpis[fills])` |
| Mail-Order Share | `DIVIDE(CALCULATE(SUM(gold_va_pharmacy_fill_kpis[fills]), gold_va_pharmacy_fill_kpis[channel] = "Mail Order"), SUM(gold_va_pharmacy_fill_kpis[fills]))` |

### 4. Verify

```sql
SELECT month,
       SUM(naloxone_coprescribed) * 1.0 / SUM(opioid_patients) AS naloxone_rate
FROM gold_va_pharmacy_osi_kpis
GROUP BY month
ORDER BY month;
```

Naloxone co-prescribing should rise month over month. The `dax_smoke` check evaluates all six measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Safety rate lines | `% High-Dose`, `Naloxone Co-Prescribing Rate`, `Concurrent Benzodiazepine Rate` by `month` | Show the three rates over time |
| Facility scatter | `pct_high_dose` against `naloxone_coprescribing_rate`, size `opioid_patients` | Find laggard facilities |
| Channel columns | `Prescriptions Filled` by `month`, legend `channel` | See the mail-order share grow |
| Network bars | `Concurrent Benzodiazepine Rate` by `network_id` | Compare networks |
| KPI cards | `Opioid Patients`, `% High-Dose`, `Naloxone Co-Prescribing Rate`, `Mail-Order Share` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- Which 10 facilities have the highest share of patients on high-dose opioids?
- How has naloxone co-prescribing changed by month?
- What is the mail-order share of prescriptions by month?
- Which networks have the highest concurrent benzodiazepine rate?
- Which state has the lowest naloxone co-prescribing rate?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Demo Script (10 minutes)

1. **Set the scene (1 min).** Show the diagram; say the data is invented and aggregate only.
2. **Safety rates (2 min).** Show the three rate lines moving in the right direction.
3. **Laggards (2 min).** Use the facility scatter to find the outliers.
4. **Fill mix (2 min).** Show mail-order share growth.
5. **Ask the agent (2 min).** Ask for the ten facilities with the highest high-dose share.
6. **Close (1 min).** Make the privacy point: safety rates need no patient-level data.

---

## Cost and Operations Notes

- The default volume runs comfortably on a small capacity; scale the record count to stress the pipeline.
- The workspace `VA - Health Access` is shared. Table and notebook names are distinct (`gold_va_pharmacy_*` and notebook 80), and the deploy toolkit checks for collisions.
- Every write is a full overwrite of a deduplicated frame, so any notebook is safe to rerun.
- Only facility-month aggregates exist; there is no personal data of any kind in the demo.

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo or about any real facility or program.

The U.S. Department of Veterans Affairs publicly describes an opioid safety initiative that promotes safer opioid prescribing, including attention to high-dose therapy, naloxone distribution, and avoiding concurrent sedatives such as benzodiazepines, and it publicly describes mail-order pharmacy services. The metric names in this demo borrow those public concepts, but every count, rate, facility, and trend is invented. For authoritative background, consult the VA's public pharmacy and opioid safety pages and the public reports of the VA Office of Inspector General and the Government Accountability Office.

---

## Related Documentation

- [Access and Wait Times](health-access-wait-times.md): a companion health demo
- [Community Care](community-care.md): a companion health demo
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
