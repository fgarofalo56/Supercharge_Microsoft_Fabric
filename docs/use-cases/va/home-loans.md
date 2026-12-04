---
hero: assets/heroes/finops.svg
hero_alt: Home loan guaranty volume, funding fees and foreclosure avoidance
type: feature
---
# Benefits: Home Loan Guaranty (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Loans, states, amounts, fee rates, defaults, and outcomes are invented, and nothing in this demo should be read as a statement about any real person, case, or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-home-loans

    # 3. Deploy to the shared "VA - Benefits" workspace and validate
    python -m scripts.demo_deploy deploy va-home-loans
    python -m scripts.demo_deploy validate va-home-loans
    ```
    **Creates:** workspace `VA - Benefits`, `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 73), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_homeloan_volume_kpis`, `gold_va_homeloan_default_kpis`, a report, and a published Data Agent. This is a long-tail demo: the code, manifest and doc ship in the repository, and it is rehearsed locally rather than kept deployed.

## Executive Summary

Home loan guaranty is a volume-and-risk business. Leaders want to know how many loans are being guaranteed and where, what the funding fee brings in, whether appraisals are returned fast enough to keep a purchase on schedule, and, when a loan does go delinquent, whether the servicer and the program steer the household away from foreclosure. Those questions touch two different record types, the loan itself and the default case, and they only line up if both are modeled with a shared state and loan purpose.

This showcase builds that view on Microsoft Fabric from fully synthetic data. About 20,000 invented loans (the generator scales to 500,000) are spread across fifty states and federal fiscal years FY24 through FY26, along with the small share of them that default. A medallion pipeline turns this into two gold tables behind a Direct Lake model, a Power BI report and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **Purchase loans dominate.** Roughly six in ten loans are purchases; interest-rate-reduction refinances are smaller and cheaper in fees.
2. **About one loan in five is fee-exempt,** so average funding fee must be read next to the exempt count.
3. **Appraisals get faster.** Turnaround improves across the window, lifting the share returned within 10 days.
4. **Foreclosure avoidance improves.** The foreclosure share of defaults falls from about a quarter to about an eighth as repayment plans and modifications take over.

| Attribute | Detail |
|-----------|--------|
| **Domain** | VA Benefits (home loan guaranty) (synthetic) |
| **Records** | 20,000 in the deploy manifest; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 73 (bronze, silver, gold) |

---

## Business Context

Loan guaranty is managed with four numbers, and each has a trap.

**Loan volume and amount** should be read by purpose. A refinance has a lower balance and a much lower fee than a purchase, so blended averages move with the mix rather than with pricing.

**Funding fee** depends on the exemption flag. The report shows exempt loans beside total fees so a drop in fee income is not mistaken for a drop in volume.

**Appraisal timeliness** is the share of appraisals returned within 10 days. It is an additive count over loans, so it aggregates correctly by state and month.

**Foreclosure avoidance** is measured on defaults only. Dividing avoided cases by defaults, not by all loans, keeps the rate meaningful.

Three questions this demo answers: where is volume concentrated, are appraisals keeping pace, and are defaults ending in foreclosure less often.

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_homeloan] --> F[Files/output/va_homeloan<br/>parquet]
    F --> B[Bronze<br/>loans, defaults]
    B --> S[Silver<br/>typed, deduplicated,<br/>flags recomputed]
    S --> V[gold_va_homeloan_volume_kpis<br/>state x month x purpose]
    S --> X[gold_va_homeloan_default_kpis<br/>state x month x outcome]
    V --> D[Direct Lake semantic model]
    X --> D
    D --> R[Power BI report]
    V --> A[Data Agent]
    X --> A
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain | Key columns |
|-------|-------|-------|-------------|
| `bronze_va_homeloan_loans` | Bronze | Loan | `loan_id`, `state`, `loan_purpose`, `guaranty_date`, `loan_amount`, `fee_exempt`, `funding_fee`, `appraisal_days` |
| `bronze_va_homeloan_defaults` | Bronze | Default case | `default_id`, `loan_id`, `state`, `default_date`, `outcome`, `foreclosure_avoided`, `days_to_resolution` |
| `silver_va_homeloan_*` | Silver | Same grains | parsed dates, month columns, recomputed flags |
| `gold_va_homeloan_volume_kpis` | Gold | State x month x purpose | loans, amounts, fees, appraisal counters, ratios |
| `gold_va_homeloan_default_kpis` | Gold | State x default month x outcome | defaults, `foreclosures_avoided`, days, `avoidance_rate` |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_homeloan`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_homeloan --count 20000 --output ./output
```

The story comes from explicit levers: lognormal loan amounts around a purpose-specific mean, fee rates by purpose with an 18 percent exempt share, gamma-distributed appraisal days that shrink by about a third across the window, a five percent default draw with a lag of six to thirty months, and a foreclosure probability that falls from 24 to 12 percent over the window. Defaults reference real loan ids from the same run.

### 2. Bronze and silver

Notebook `73_va_homeloan_loans.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta table so reruns are idempotent. Notebook `73_va_homeloan_loans_cleansed.py` deduplicates on each natural key, parses dates, and applies the rules below.

Silver drops non-positive amounts and negative fees, derives `guaranty_month` and `default_month`, and recomputes `appraisal_within_10` and `foreclosure_avoided` rather than trusting the source flags.

### 3. Gold and semantic model

Notebook `73_va_homeloan_loans_kpis.py` aggregates additive counters first and derives ratios second, which keeps the DAX measures correct at every level of the report.

| Measure | Definition |
|---------|------------|
| Loans Guaranteed | `SUM(loans)` |
| Avg Loan Amount | `DIVIDE(SUM(total_loan_amount), SUM(loans))` |
| % Appraisal Within 10 Days | `DIVIDE(SUM(appraisal_within_10_count), SUM(loans))` |
| Foreclosure Avoidance Rate | `DIVIDE(SUM(foreclosures_avoided), SUM(defaults))` |

### 4. Verify

```sql
SELECT outcome, SUM(defaults) AS defaults
FROM gold_va_homeloan_default_kpis
GROUP BY outcome
ORDER BY defaults DESC;
```

The `dax_smoke` check evaluates the manifest measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Volume by state map or bars | `Loans Guaranteed` by `state` | Where volume concentrates |
| Purpose mix | `Loans Guaranteed` by `loan_purpose` over `guaranty_month` | Purchase versus refinance |
| Appraisal timeliness line | `% Appraisal Within 10 Days` by `guaranty_month` | Show the improvement |
| Default outcome bars | `defaults` by `outcome` | Share ending in foreclosure |
| KPI cards | `Loans Guaranteed`, `Avg Loan Amount`, `% Appraisal Within 10 Days`, `Foreclosure Avoidance Rate` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- How many loans were guaranteed by state?
- What is the average loan amount and funding fee by loan purpose?
- What share of defaults end in each outcome?
- How is the foreclosure avoidance rate trending by month?
- Which states have the slowest appraisals?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo. The U.S. Department of Veterans Affairs publicly describes a home loan guaranty program in which VA guarantees a portion of a loan made by a private lender to an eligible Veteran, and it publishes information on the funding fee, the exemptions from it, and the appraisal process. VA also publicly describes options for borrowers who fall behind, including repayment plans and loan modifications, as alternatives to foreclosure. The loan purposes and outcomes used here mirror those public categories, but every volume, fee rate and outcome share in this demo is invented. For authoritative information, consult VA's public home loan pages rather than inferring anything from this synthetic demo.

---

## Related Documentation

- [VA Mission Showcase index](index.md): the full set of synthetic VA demos
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
