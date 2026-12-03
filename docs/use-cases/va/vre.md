---
hero: assets/heroes/tutorials.svg
hero_alt: Readiness and employment entitlement, rehabilitation and counselor caseload
type: feature
---
# Benefits: Readiness and Employment (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Applicants, counselors, tracks, decisions, and outcomes are invented, and nothing in this demo should be read as a statement about any real person, case, or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-vre

    # 3. Deploy to the shared "VA - Benefits" workspace and validate
    python -m scripts.demo_deploy deploy va-vre
    python -m scripts.demo_deploy validate va-vre
    ```
    **Creates:** workspace `VA - Benefits`, `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 74), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_vre_outcome_kpis`, `gold_va_vre_caseload`, a report, and a published Data Agent. This is a long-tail demo: the code, manifest and doc ship in the repository, and it is rehearsed locally rather than kept deployed.

## Executive Summary

Readiness and employment services help Veterans with service-connected disabilities prepare for, find and keep suitable work, or live more independently. The program is a pipeline: an application, an entitlement determination, a plan developed with a counselor, and an eventual outcome, which may be a rehabilitated Veteran in employment or a discontinued case. Leaders manage it with four views: how quickly entitlement is decided, how many cases reach rehabilitation and employment, which tracks perform best, and whether counselor caseloads are balanced.

This showcase builds those views on Microsoft Fabric from fully synthetic data. About 20,000 invented applicants (the generator scales to 500,000) are assigned to invented counselors across fifty states and federal fiscal years FY24 through FY26. A medallion pipeline turns this into two gold tables behind a Direct Lake model, a Power BI report and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **Most applicants are found entitled.** Roughly three in four decided applicants are entitled, and entitlement decisions get faster across the window.
2. **Outcomes mature with time.** Only older cases reach rehabilitation or discontinuation, so recent cohorts are mostly active plans.
3. **Caseload is skewed.** About one counselor in ten carries well over twice the typical caseload and exceeds the target.
4. **Employment follows rehabilitation.** Employed outcomes are a subset of rehabilitated cases, never an independent count.

| Attribute | Detail |
|-----------|--------|
| **Domain** | VA Benefits (readiness and employment) (synthetic) |
| **Records** | 20,000 in the deploy manifest; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 74 (bronze, silver, gold) |

---

## Business Context

Program managers read this pipeline with three cautions.

**Cohort age.** Comparing rehabilitation rates across application months without accounting for age rewards old cohorts. The report shows outcomes by application month so the maturing effect is visible rather than hidden.

**Decided versus all.** Entitlement rate divides entitled by decided applicants, excluding those still awaiting a determination.

**Open cases.** A counselor's caseload is the count of cases that are pending or have an active plan. Closed outcomes stay in the history but do not weigh on the counselor today.

Three questions this demo answers: how fast are entitlement decisions, which tracks lead to employment, and where is caseload out of balance.

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_vre] --> F[Files/output/va_vre<br/>parquet]
    F --> B[Bronze<br/>counselors, applicants]
    B --> S[Silver<br/>typed, deduplicated,<br/>employed recomputed]
    S --> O[gold_va_vre_outcome_kpis<br/>track x state x month]
    S --> C[gold_va_vre_caseload<br/>one row per counselor]
    O --> D[Direct Lake semantic model]
    C --> D
    D --> R[Power BI report]
    O --> A[Data Agent]
    C --> A
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain | Key columns |
|-------|-------|-------|-------------|
| `bronze_va_vre_counselors` | Bronze | Counselor | `counselor_id`, `state`, `target_caseload` |
| `bronze_va_vre_applicants` | Bronze | Applicant | `applicant_id`, `application_date`, `counselor_id`, `track`, `decision_date`, `days_to_decision`, `case_status`, `employed` |
| `silver_va_vre_*` | Silver | Same grains | parsed dates, `application_month`, recomputed `employed` |
| `gold_va_vre_outcome_kpis` | Gold | Track x state x application month | applicants, decided, entitled, plans, rehabilitated, employed |
| `gold_va_vre_caseload` | Gold | Counselor | `open_cases`, `rehabilitated`, `employed`, `over_target` |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_vre`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_vre --count 20000 --output ./output
```

The story comes from explicit levers: gamma-distributed entitlement decisions that shorten by 30 percent across the window, a 74 percent entitled share, case outcomes that depend on elapsed time since the decision (older cases are far more likely to be rehabilitated), and a counselor assignment weight that is multiplied for one counselor in ten. Decisions that would land after the window end stay pending.

### 2. Bronze and silver

Notebook `74_va_vre_applicants.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta table so reruns are idempotent. Notebook `74_va_vre_applicants_cleansed.py` deduplicates on each natural key, parses dates, and applies the rules below.

Silver drops negative durations, derives `application_month`, and recomputes `employed` so it can only be true for rehabilitated cases.

### 3. Gold and semantic model

Notebook `74_va_vre_applicants_kpis.py` aggregates additive counters first and derives ratios second, which keeps the DAX measures correct at every level of the report.

| Measure | Definition |
|---------|------------|
| Applicants | `SUM(applicants)` |
| Entitlement Rate | `DIVIDE(SUM(entitled), SUM(decided))` |
| Employed Outcomes | `SUM(employed)` |
| Open Cases | `SUM(open_cases)` on the caseload table |

### 4. Verify

```sql
SELECT counselor_id, open_cases, target_caseload
FROM gold_va_vre_caseload
WHERE over_target = 1
ORDER BY open_cases DESC;
```

The `dax_smoke` check evaluates the manifest measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Track bars | `Applicants` by `track` | Mix of services |
| Entitlement funnel | applicants, decided, entitled, rehabilitated, employed | Pipeline conversion |
| Counselor caseload bars | `open_cases` by `counselor_id`, colored by `over_target` | Spot imbalance |
| Decision speed line | `avg_days_to_decision` by `application_month` | Show the speed-up |
| KPI cards | `Applicants`, `Entitlement Rate`, `Employed Outcomes`, `Open Cases` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- What is the entitlement rate by track?
- How many cases were rehabilitated and employed by track?
- Which counselors are over their target caseload?
- How long do entitlement decisions take by month?
- Which state has the most open cases?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo. The U.S. Department of Veterans Affairs publicly describes a readiness and employment program for Veterans with service-connected disabilities and an employment barrier, offering services such as vocational counseling, training, job placement support and independent living support, and it describes a series of employment tracks. Eligibility depends on an entitlement determination made by a counselor. The tracks and statuses used here mirror those public categories, but every applicant, volume and outcome in this demo is invented. For authoritative information, consult VA's public readiness and employment pages rather than inferring anything from this synthetic demo.

---

## Related Documentation

- [VA Mission Showcase index](index.md): the full set of synthetic VA demos
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
