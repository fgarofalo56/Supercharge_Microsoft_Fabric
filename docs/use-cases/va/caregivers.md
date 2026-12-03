---
hero: assets/heroes/healthcare.svg
hero_alt: Caregiver support program applications and stipend analytics
type: feature
---
# Health Access: Caregiver Support (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Facilities, applications, tiers, and stipend payments are invented, applications carry no personal identifier, and nothing in this demo should be read as a statement about any real facility or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-caregivers

    # 3. Deploy to the shared "VA - Health Access" workspace and validate
    python -m scripts.demo_deploy deploy va-caregivers
    python -m scripts.demo_deploy validate va-caregivers
    ```
    **Creates:** workspace `VA - Health Access` (shared with other VA showcase demos), `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 82), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_caregiver_application_kpis`, `gold_va_caregiver_stipend_kpis`, a report, and a published Data Agent.

## Executive Summary

A caregiver support program helps families care for a veteran at home, and its operational promise is simple: a prompt, fair decision and a reliable monthly payment. Leaders manage it on how many applications arrive, what share is approved, how many days a decision takes, which tier approved caregivers land in, and how much stipend is paid. Slow decisions and uneven approval rates across facilities are the first things a review looks for.

This showcase builds that view on Microsoft Fabric from fully synthetic data. Roughly 25,000 applications (the generator scales to 500,000) across about 170 fictional facilities over federal fiscal years FY24 through FY26 produce tens of thousands of monthly stipend payments. A medallion pipeline produces two gold tables behind a Direct Lake model, a Power BI report, and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **Growing demand.** Applications grow across the window.
2. **Faster, more approvals.** Decision days fall and the approval rate rises as processing improves.
3. **Tier shape.** Tier 2 is the largest tier, Tier 3 the smallest but with the largest stipend.
4. **Ten slow facilities.** A handful of facilities take much longer to decide.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Caregiver program applications, decisions, tiers, and stipends (synthetic) |
| **Volume** | 25,000 applications in the deploy manifest; 30,000 by default; up to six monthly payments per approved application; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 82 (bronze, silver, gold) |

---

## Business Context

The program is managed on four numbers, and each has a trap. **Applications** vary by facility size, so volume needs context. **Approval rate** is approved over decided applications; pending applications must stay out of the denominator or recent months look artificially low. **Decision days** is averaged over decided applications only, and long-tail facilities hide inside a national average. **Stipend** depends on tier, so a facility with more Tier 3 caregivers pays more without being inefficient.

Three questions this demo answers: which facilities are slow to decide, is the approval rate changing, and what is the stipend burden by tier?

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_caregiver] --> F[Files/output/va_caregiver<br/>parquet]
    F --> B[Bronze<br/>facilities, applications, payments]
    B --> S[Silver<br/>typed, deduplicated,<br/>validated]
    S --> K0[gold_va_caregiver_application_kpis]
    S --> K1[gold_va_caregiver_stipend_kpis]
    K0 --> D[Direct Lake semantic model]
    K1 --> D[Direct Lake semantic model]
    D --> R[Power BI report]
    D --> A[Data Agent]
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain |
|-------|-------|-------|
| `bronze_va_caregiver_facilities` | Bronze | Facility |
| `bronze_va_caregiver_applications` | Bronze | Application (no personal identifier) |
| `bronze_va_caregiver_payments` | Bronze | Application x month stipend payment |
| `silver_va_caregiver_*` | Silver | Same grains, parsed dates, validated counts |
| `gold_va_caregiver_application_kpis` | Gold | Facility x application month x program tier, with name, state and network |
| `gold_va_caregiver_stipend_kpis` | Gold | Facility x payment month x program tier stipend payments |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_caregiver`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_caregiver --count 25000 --output ./output
```

The story comes from explicit levers: a per-facility slowness factor (ten slow outliers), a gamma-distributed decision time that shortens by about a third over the window, an approval probability that rises from 54 to 66 percent, tier weights of 30, 52, and 18 percent, and a tier-based stipend with small noise. Applications decided after the window ends stay pending.

### 2. Bronze, silver and gold

Notebook `82_va_caregiver_applications.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta tables so reruns are idempotent. The silver notebook deduplicates on each natural key, parses dates and rejects invalid counts. The gold notebook aggregates additive counters first and derives ratios second, which is what makes the DAX measures correct at every level of the report.

### 3. Semantic model and measures

| Measure | Definition |
|---------|------------|
| Applications | `SUM(gold_va_caregiver_application_kpis[applications])` |
| Approval Rate | `DIVIDE(SUM(gold_va_caregiver_application_kpis[approved]), SUM(gold_va_caregiver_application_kpis[decided]))` |
| Avg Decision Days | `DIVIDE(SUM(gold_va_caregiver_application_kpis[decision_days_total]), SUM(gold_va_caregiver_application_kpis[decided]))` |
| Pending Applications | `SUM(gold_va_caregiver_application_kpis[pending])` |
| Stipend Paid | `SUM(gold_va_caregiver_stipend_kpis[stipend_total])` |
| Avg Monthly Stipend | `DIVIDE(SUM(gold_va_caregiver_stipend_kpis[stipend_total]), SUM(gold_va_caregiver_stipend_kpis[payments]))` |

### 4. Verify

```sql
SELECT program_tier,
       SUM(stipend_total) / SUM(payments) AS avg_stipend
FROM gold_va_caregiver_stipend_kpis
GROUP BY program_tier
ORDER BY avg_stipend DESC;
```

Tier 3 should be the first row. The `dax_smoke` check evaluates all six measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Application columns | `Applications` by `application_month` | Show demand growth |
| Approval and decision lines | `Approval Rate` and `Avg Decision Days` by `application_month` | Show faster decisions |
| Tier donut | `Applications` by `program_tier` | Show the tier mix |
| Slow facility table | `Avg Decision Days` by `facility_name`, filtered to decided >= 100 | Find the slow facilities |
| KPI cards | `Applications`, `Approval Rate`, `Avg Decision Days`, `Stipend Paid` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- What is the approval rate and average decision time by month?
- Which facilities are slowest to decide caregiver applications?
- How much stipend was paid by tier?
- How many applications are still pending by network?
- How many stipend payments were made each month?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Demo Script (10 minutes)

1. **Set the scene (1 min).** Show the diagram; say the data is invented.
2. **Demand (2 min).** Show application growth.
3. **Speed (2 min).** Show decision days falling and the approval rate rising.
4. **Slow facilities (2 min).** Open the slow facility table.
5. **Ask the agent (2 min).** Ask for the stipend paid by tier.
6. **Close (1 min).** Tie speed to families: a faster decision means earlier support.

---

## Cost and Operations Notes

- The default volume runs comfortably on a small capacity; scale the record count to stress the pipeline.
- The workspace `VA - Health Access` is shared. Table and notebook names are distinct (`gold_va_caregiver_*` and notebook 82), and the deploy toolkit checks for collisions.
- Every write is a full overwrite of a deduplicated frame, so any notebook is safe to rerun.
- Applications carry no personal identifier; there is no personal data of any kind in the demo.

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo or about any real facility or program.

The U.S. Department of Veterans Affairs publicly describes a program of caregiver support that offers eligible family caregivers of Veterans services and, in some cases, a monthly stipend, with application, decision, and tier concepts documented on its public pages. The categories used here mirror those public concepts in general terms, but every application, tier assignment, decision time, and payment is invented. For authoritative background, consult the VA's public caregiver support pages and the public reports of the VA Office of Inspector General and the Government Accountability Office.

---

## Related Documentation

- [Access and Wait Times](health-access-wait-times.md): a companion health demo
- [Community Care](community-care.md): a companion health demo
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
