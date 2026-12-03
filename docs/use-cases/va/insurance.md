---
hero: assets/heroes/financial-services.svg
hero_alt: Life insurance policies in force, coverage and claims paid
type: feature
---
# Benefits: Life Insurance (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Products, policies, premiums, coverage amounts, and claims are invented, and nothing in this demo should be read as a statement about any real person, case, or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-insurance

    # 3. Deploy to the shared "VA - Benefits" workspace and validate
    python -m scripts.demo_deploy deploy va-insurance
    python -m scripts.demo_deploy validate va-insurance
    ```
    **Creates:** workspace `VA - Benefits`, `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 76), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_insurance_policy_kpis`, `gold_va_insurance_claim_kpis`, a report, and a published Data Agent. This is a long-tail demo: the code, manifest and doc ship in the repository, and it is rehearsed locally rather than kept deployed.

## Executive Summary

Life insurance programs are long-lived books of business. A policy may be issued in one decade and produce a claim in another, so leaders manage two quite different things at once: the size and health of the book, meaning how many policies are in force and how much coverage they carry, and the service level on the rare but important event of a claim, meaning how long it takes to pay the beneficiary. A lapse erodes the first, and a slow payment damages the second.

This showcase builds those views on Microsoft Fabric from fully synthetic data. About 20,000 invented policies (the generator scales to 500,000), issued from 2000 through FY26 in four invented products, produce a small set of claims during FY24 through FY26 that reference real policies from the same run. A medallion pipeline turns this into two gold tables behind a Direct Lake model, a Power BI report and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **Group products hold most policies.** Term and veterans group products together account for roughly two thirds of policies.
2. **Lapse differs by product.** Service-disabled coverage rarely lapses, while veterans group coverage lapses most.
3. **Claims pay faster over time.** Average days to pay fall by about a fifth across the window, except for the service-disabled product, which stays the slowest.
4. **Recent claims are pending.** Claims whose payment would fall after the window end stay open.

| Attribute | Detail |
|-----------|--------|
| **Domain** | VA Benefits (life insurance) (synthetic) |
| **Records** | 20,000 in the deploy manifest; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 76 (bronze, silver, gold) |

---

## Business Context

Three cautions apply to this pipeline.

**Book versus issuance.** Policies are grouped by the year they were issued, but in-force status is as of the end of the window. A recent issue year is not the same as recent growth in the in-force book.

**Coverage in force.** Total coverage counts every policy ever issued, while coverage in force counts only those still active. Reporting the two together makes lapse and claims visible.

**Paid claims only.** Average days to pay divides by paid claims, so pending and denied claims do not distort it. Paid claim amounts equal the coverage of the policy, and the policy moves to a claim-paid status.

Three questions this demo answers: how big is the in-force book, which products lapse, and how quickly claims are paid.

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_insurance] --> F[Files/output/va_insurance<br/>parquet]
    F --> B[Bronze<br/>policies, claims]
    B --> S[Silver<br/>typed, deduplicated,<br/>issue year, in force]
    S --> P[gold_va_insurance_policy_kpis<br/>product x state x year]
    S --> C[gold_va_insurance_claim_kpis<br/>product x month]
    P --> D[Direct Lake semantic model]
    C --> D
    D --> R[Power BI report]
    P --> A[Data Agent]
    C --> A
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain | Key columns |
|-------|-------|-------|-------------|
| `bronze_va_insurance_policies` | Bronze | Policy | `policy_id`, `product`, `state`, `issue_date`, `coverage_amount`, `monthly_premium`, `policy_status` |
| `bronze_va_insurance_claims` | Bronze | Claim | `claim_id`, `policy_id`, `product`, `claim_date`, `paid_date`, `amount_paid`, `days_to_pay`, `claim_status` |
| `silver_va_insurance_*` | Silver | Same grains | parsed dates, `issue_year`, `is_in_force`, `claim_month` |
| `gold_va_insurance_policy_kpis` | Gold | Product x state x issue year | policies, in-force counts, coverage, premium |
| `gold_va_insurance_claim_kpis` | Gold | Product x claim month | claims, paid, pending, amount paid, days to pay |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_insurance`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_insurance --count 20000 --output ./output
```

The story comes from explicit levers: a square-root skew that places more issue dates in recent years, coverage choices per product, premium rates per thousand dollars of coverage, product-specific lapse shares, a small claim rate that filters out claims filed before a policy was issued, and gamma-distributed payment days with a slower mean for the service-disabled product. Paid claims set the policy status to claim paid.

### 2. Bronze and silver

Notebook `76_va_insurance_policies.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta table so reruns are idempotent. Notebook `76_va_insurance_policies_cleansed.py` deduplicates on each natural key, parses dates, and applies the rules below.

Silver drops non-positive coverage and negative payment days, derives `issue_year` and `claim_month`, and sets `is_in_force` from the policy status.

### 3. Gold and semantic model

Notebook `76_va_insurance_policies_kpis.py` aggregates additive counters first and derives ratios second, which keeps the DAX measures correct at every level of the report.

| Measure | Definition |
|---------|------------|
| Policies | `SUM(policies)` |
| Policies In Force | `SUM(policies_in_force)` |
| Coverage In Force | `SUM(coverage_in_force)` |
| Claims Paid Amount | `SUM(total_amount_paid)` |
| Avg Days to Pay | `DIVIDE(SUM(total_days_to_pay), SUM(claims_paid))` |

### 4. Verify

```sql
SELECT product,
       SUM(total_days_to_pay) * 1.0 / SUM(claims_paid) AS avg_days
FROM gold_va_insurance_claim_kpis
GROUP BY product
ORDER BY avg_days DESC;
```

The `dax_smoke` check evaluates the manifest measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Product bars | `Policies In Force` by `product` | Book composition |
| Coverage by issue year | `Coverage In Force` by `issue_year` | Age of the book |
| Claims paid per month | `Claims Paid Amount` by `claim_month` | Payment flow |
| Days to pay by product | `Avg Days to Pay` by `product` | Slowest product |
| KPI cards | `Policies`, `Policies In Force`, `Coverage In Force`, `Avg Days to Pay` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- How much coverage is in force by product?
- How long do claims take to pay by product?
- How much was paid in claims each month?
- Which states have the most policies in force?
- What share of policies issued in 2015 are still in force?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo. The U.S. Department of Veterans Affairs publicly describes several life insurance programs for service members, Veterans and, in some cases, their families, including group term products and life insurance for service-disabled Veterans, and it publishes coverage limits and eligibility rules. The product categories used here mirror those public descriptions in spirit, but the products, premiums, coverage amounts, lapse rates and claim timelines in this demo are invented and are not those of any real program. For authoritative information, consult VA's public life insurance pages rather than inferring anything from this synthetic demo.

---

## Related Documentation

- [VA Mission Showcase index](index.md): the full set of synthetic VA demos
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
