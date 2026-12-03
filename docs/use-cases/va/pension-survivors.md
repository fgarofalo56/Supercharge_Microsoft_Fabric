---
hero: assets/heroes/use-cases.svg
hero_alt: Pension and survivor claims, beneficiaries and monthly payments
type: feature
---
# Benefits: Pension and Survivor Benefits (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Claims, beneficiaries, amounts, and payment totals are invented, and nothing in this demo should be read as a statement about any real person, case, or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-pension-survivors

    # 3. Deploy to the shared "VA - Benefits" workspace and validate
    python -m scripts.demo_deploy deploy va-pension-survivors
    python -m scripts.demo_deploy validate va-pension-survivors
    ```
    **Creates:** workspace `VA - Benefits`, `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 75), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_pension_claim_kpis`, `gold_va_pension_payment_kpis`, a report, and a published Data Agent. This is a long-tail demo: the code, manifest and doc ship in the repository, and it is rehearsed locally rather than kept deployed.

## Executive Summary

Pension and survivor programs pay recurring monthly benefits, so two clocks matter at once. The first is the processing clock: how many days pass between a claim being received and a decision. The second is the payment stream that begins after a grant and then continues month after month, which makes the beneficiary roll and the total paid grow as grants accumulate. Leaders therefore watch decision speed and grant rates by benefit type alongside the size of the monthly payment stream by beneficiary type.

This showcase builds those views on Microsoft Fabric from fully synthetic data. About 20,000 invented claims (the generator scales to 500,000) across fifty states and federal fiscal years FY24 through FY26 produce a monthly payment table that is derived from the same grants. A medallion pipeline turns this into two gold tables behind a Direct Lake model, a Power BI report and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **Survivor compensation is fastest.** Its average days to decision is the lowest of the three benefit types and its monthly amount is the highest.
2. **Processing speeds up.** Days to decision fall by about a quarter across the window.
3. **The payment stream grows.** Beneficiaries and total paid rise every month as new grants join, with no beneficiary leaving in the synthetic window.
4. **Beneficiary types are consistent with the benefit.** Veterans pension claimants are all veterans; survivor benefits go to spouses, children and parents.

| Attribute | Detail |
|-----------|--------|
| **Domain** | VA Benefits (pension and survivor claims) (synthetic) |
| **Records** | 20,000 in the deploy manifest; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 75 (bronze, silver, gold) |

---

## Business Context

Three cautions apply to this pipeline.

**Decided versus received.** Grant rate and average days to decision divide by decided claims, so a month with many pending claims does not distort them.

**Stock versus flow.** Claims are a flow, while beneficiaries are a stock. Summing beneficiaries across months double counts people, so the report shows the latest month's beneficiaries and uses `Total Paid` only over a chosen period.

**Beneficiary mix.** Spouses, children and parents receive different amounts, so average payment must be read by beneficiary type.

Three questions this demo answers: which benefit type is processed fastest, how big is the monthly payment stream, and how does it split by beneficiary type.

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_pension] --> F[Files/output/va_pension<br/>parquet]
    F --> B[Bronze<br/>claims, payments]
    B --> S[Silver<br/>typed, deduplicated]
    S --> C[gold_va_pension_claim_kpis<br/>type x state x month]
    S --> P[gold_va_pension_payment_kpis<br/>month x type x beneficiary]
    C --> D[Direct Lake semantic model]
    P --> D
    D --> R[Power BI report]
    C --> A[Data Agent]
    P --> A
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain | Key columns |
|-------|-------|-------|-------------|
| `bronze_va_pension_claims` | Bronze | Claim | `claim_id`, `benefit_type`, `beneficiary_type`, `state`, `received_date`, `decision_date`, `decision`, `monthly_amount` |
| `bronze_va_pension_payments` | Bronze | Month x type x beneficiary | `payment_month`, `benefit_type`, `beneficiary_type`, `beneficiaries`, `total_paid` |
| `silver_va_pension_*` | Silver | Same grains | parsed dates, `received_month` |
| `gold_va_pension_claim_kpis` | Gold | Type x beneficiary x state x month | claims, decided, granted, denied, totals, ratios |
| `gold_va_pension_payment_kpis` | Gold | Month x type x beneficiary | beneficiaries, `total_paid`, `avg_payment` |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_pension`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_pension --count 20000 --output ./output
```

The story comes from explicit levers: gamma-distributed processing days by benefit type with a 25 percent speed-up across the window, grant probabilities by type, lognormal monthly amounts around a type-specific mean, and a payment table built by accumulating granted claims from the month after their decision, so payments always reconcile with the claims.

### 2. Bronze and silver

Notebook `75_va_pension_claims.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta table so reruns are idempotent. Notebook `75_va_pension_claims_cleansed.py` deduplicates on each natural key, parses dates, and applies the rules below.

Silver drops negative durations and non-positive granted amounts, derives `received_month`, and keeps payment counts and totals non-negative.

### 3. Gold and semantic model

Notebook `75_va_pension_claims_kpis.py` aggregates additive counters first and derives ratios second, which keeps the DAX measures correct at every level of the report.

| Measure | Definition |
|---------|------------|
| Claims | `SUM(claims)` |
| Avg Days to Decision | `DIVIDE(SUM(total_days_to_decision), SUM(decided))` |
| Grant Rate | `DIVIDE(SUM(granted), SUM(decided))` |
| Total Paid | `SUM(total_paid)` on the payment table |

### 4. Verify

```sql
SELECT benefit_type,
       SUM(total_days_to_decision) * 1.0 / SUM(decided) AS avg_days
FROM gold_va_pension_claim_kpis
GROUP BY benefit_type
ORDER BY avg_days;
```

The `dax_smoke` check evaluates the manifest measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Benefit type bars | `Claims` by `benefit_type` | Mix of programs |
| Days to decision by type | `Avg Days to Decision` by `benefit_type` | Survivor compensation is fastest |
| Beneficiaries by type | `beneficiaries` by `beneficiary_type` for the latest month | Who is paid |
| Payment stream | `total_paid` by `payment_month` | Monthly growth |
| KPI cards | `Claims`, `Avg Days to Decision`, `Grant Rate`, `Total Paid` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- How long does each benefit type take to decide?
- What is the grant rate by benefit type?
- How many beneficiaries are paid by type in the latest month?
- How have total monthly payments changed over time?
- Which states receive the most survivor claims?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo. The U.S. Department of Veterans Affairs publicly describes a needs-based pension for wartime Veterans and for surviving spouses and children, and a separate survivor compensation benefit for eligible survivors of Veterans who died from service-connected causes. VA publishes the benefit descriptions, eligibility rules and rate tables. The benefit and beneficiary categories used here mirror those public descriptions, but every claim, count and amount in this demo is invented. For authoritative information, consult VA's public pension and survivor benefit pages rather than inferring anything from this synthetic demo.

---

## Related Documentation

- [VA Mission Showcase index](index.md): the full set of synthetic VA demos
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
