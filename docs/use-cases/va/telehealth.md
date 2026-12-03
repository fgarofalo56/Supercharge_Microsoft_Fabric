---
hero: assets/heroes/healthcare.svg
hero_alt: Telehealth visit volume, no-show and satisfaction analytics
type: feature
---
# Health Access: Telehealth (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Facilities and visits are invented, visits carry no patient identifier, and nothing in this demo should be read as a statement about any real facility or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-telehealth

    # 3. Deploy to the shared "VA - Health Access" workspace and validate
    python -m scripts.demo_deploy deploy va-telehealth
    python -m scripts.demo_deploy validate va-telehealth
    ```
    **Creates:** workspace `VA - Health Access` (shared with other VA showcase demos), `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 79), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_telehealth_visit_kpis`, `gold_va_telehealth_modality_trend`, a report, and a published Data Agent.

## Executive Summary

Telehealth lets a health system deliver care without the patient traveling, which matters most for rural patients and for specialties where a conversation is most of the visit. It also creates new questions: which modality works, who does not show up, and whether the patient on a weak connection is as satisfied as the patient in town. Leaders need volume, no-show rate, and satisfaction in one place, split by modality, specialty, and rural versus urban.

This showcase builds that view on Microsoft Fabric from fully synthetic data. Roughly 60,000 visits (the generator scales to 500,000) flow across about 170 fictional facilities over federal fiscal years FY24 through FY26, in three modalities (video to home, video to clinic, phone) and eight specialties. A medallion pipeline produces two gold tables behind a Direct Lake model, a Power BI report, and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **Video grows, phone declines.** The video share of visits rises while the phone share falls.
2. **Mental health leads.** It is the largest telehealth specialty.
3. **Phone visits are missed more.** Phone has the highest no-show rate; video to clinic the lowest.
4. **The rural connectivity gap.** Rural patients rate video visits a little lower than urban patients.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Telehealth visits, no-shows, and satisfaction (synthetic) |
| **Volume** | 60,000 visits in the deploy manifest; 80,000 by default; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 79 (bronze, silver, gold) |

---

## Business Context

Telehealth is managed on three numbers, and each has a trap. **Volume** alone is ambiguous: a rise may be demand shifting from in-person care or new access for rural patients, so split by modality and area. **No-show rate** must use scheduled visits as its denominator, not completed ones, or it flatters the system. **Satisfaction** comes only from patients who answered a survey, so the report shows the response count next to the score and the averages are computed from totals.

Three questions this demo answers: which modality is growing, where do patients miss visits, and do rural patients have a worse video experience?

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_telehealth] --> F[Files/output/va_telehealth<br/>parquet]
    F --> B[Bronze<br/>facilities, visits]
    B --> S[Silver<br/>typed, deduplicated,<br/>validated]
    S --> K0[gold_va_telehealth_visit_kpis]
    S --> K1[gold_va_telehealth_modality_trend]
    K0 --> D[Direct Lake semantic model]
    K1 --> D[Direct Lake semantic model]
    D --> R[Power BI report]
    D --> A[Data Agent]
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain |
|-------|-------|-------|
| `bronze_va_telehealth_facilities` | Bronze | Facility |
| `bronze_va_telehealth_visits` | Bronze | Telehealth visit (no patient identifier) |
| `silver_va_telehealth_*` | Silver | Same grains, parsed dates, validated counts |
| `gold_va_telehealth_visit_kpis` | Gold | Facility x month x modality x specialty x patient area, with name, state and network |
| `gold_va_telehealth_modality_trend` | Gold | Month x modality x patient area |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_telehealth`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_telehealth --count 60000 --output ./output
```

The story comes from explicit levers: a phone share that falls from 42 to 22 percent over the window, a no-show probability by modality that improves slightly over time, a rural share that varies by facility, a satisfaction draw that is lower for rural video visits, and roughly a 35 percent survey response rate among completed visits.

### 2. Bronze, silver and gold

Notebook `79_va_telehealth_visits.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta tables so reruns are idempotent. The silver notebook deduplicates on each natural key, parses dates and rejects invalid counts. The gold notebook aggregates additive counters first and derives ratios second, which is what makes the DAX measures correct at every level of the report.

### 3. Semantic model and measures

| Measure | Definition |
|---------|------------|
| Scheduled Visits | `SUM(gold_va_telehealth_visit_kpis[scheduled])` |
| Completed Visits | `SUM(gold_va_telehealth_visit_kpis[completed])` |
| No-Show Rate | `DIVIDE(SUM(gold_va_telehealth_visit_kpis[no_shows]), SUM(gold_va_telehealth_visit_kpis[scheduled]))` |
| Avg Satisfaction | `DIVIDE(SUM(gold_va_telehealth_visit_kpis[satisfaction_total]), SUM(gold_va_telehealth_visit_kpis[survey_responses]))` |
| Video Share | `DIVIDE(CALCULATE(SUM(gold_va_telehealth_visit_kpis[scheduled]), gold_va_telehealth_visit_kpis[modality] IN {"Video to Home", "Video to Clinic"}), SUM(gold_va_telehealth_visit_kpis[scheduled]))` |

### 4. Verify

```sql
SELECT modality,
       SUM(no_shows) * 1.0 / SUM(scheduled) AS no_show_rate
FROM gold_va_telehealth_modality_trend
GROUP BY modality
ORDER BY no_show_rate DESC;
```

Phone should be the first row. The `dax_smoke` check evaluates all five measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Modality stacked columns | `Scheduled Visits` by `visit_month`, legend `modality` | See video grow and phone decline |
| No-show bars | `No-Show Rate` by `modality` | Surface phone as the highest |
| Rural versus urban matrix | `Avg Satisfaction` by `patient_area` and `modality` | Show the connectivity gap |
| Specialty bars | `Scheduled Visits` by `specialty` | Where telehealth is concentrated |
| KPI cards | `Scheduled Visits`, `No-Show Rate`, `Avg Satisfaction`, `Video Share` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- What is the no-show rate by modality?
- Do rural and urban patients rate video visits differently?
- Which specialties have the most telehealth visits?
- How has the monthly visit volume by modality changed?
- Which facilities have the highest no-show rate?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Demo Script (10 minutes)

1. **Set the scene (1 min).** Show the diagram and say the data is invented.
2. **Growth (2 min).** Open the modality columns and point at video growing.
3. **No-shows (2 min).** Show the no-show bars; phone stands out.
4. **Rural gap (2 min).** Use the matrix to compare satisfaction.
5. **Ask the agent (2 min).** Ask for no-show by modality, then rural versus urban video satisfaction.
6. **Close (1 min).** Tie telehealth to access: it is how rural patients get care.

---

## Cost and Operations Notes

- The default volume runs comfortably on a small capacity; scale the record count to stress the pipeline.
- The workspace `VA - Health Access` is shared. Table and notebook names are distinct (`gold_va_telehealth_*` and notebook 79), and the deploy toolkit checks for collisions.
- Every write is a full overwrite of a deduplicated frame, so any notebook is safe to rerun.
- Visits carry no patient identifier; there is no personal data of any kind in the demo.

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo or about any real facility or program.

The U.S. Department of Veterans Affairs publicly describes a telehealth program that offers video visits to a patient's home or to a nearby clinic, and phone visits, across many specialties, with particular emphasis on Veterans who live far from a facility. Public VA pages and reports discuss growth in virtual care and its role in access. The modalities used here mirror those public categories, but the volumes, no-show rates, and satisfaction scores are invented. For authoritative background, consult the VA's public telehealth pages and the public reports of the VA Office of Inspector General and the Government Accountability Office.

---

## Related Documentation

- [Access and Wait Times](health-access-wait-times.md): a companion health demo
- [Community Care](community-care.md): a companion health demo
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
