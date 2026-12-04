---
hero: assets/heroes/compliance.svg
hero_alt: Burial allowance, memorial certificate and pre-need request timeliness
type: feature
---
# Memorial: Burial and Memorial Benefits (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Requests, states, amounts, targets, and timelines are invented, and nothing in this demo should be read as a statement about any real person, case, or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-memorial-benefits

    # 3. Deploy to the shared "VA - Memorial" workspace and validate
    python -m scripts.demo_deploy deploy va-memorial-benefits
    python -m scripts.demo_deploy validate va-memorial-benefits
    ```
    **Creates:** workspace `VA - Memorial`, `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 77), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_memorial_request_kpis`, `gold_va_memorial_timeliness`, a report, and a published Data Agent. This is a long-tail demo: the code, manifest and doc ship in the repository, and it is rehearsed locally rather than kept deployed.

## Executive Summary

Memorial benefits serve families at a sensitive moment, so timeliness is the dominant measure of service. Three request types share the same workflow shape but have different expectations: a burial allowance request reimburses certain costs, a memorial certificate request is a quick, high-volume honor, and a pre-need eligibility request lets a Veteran or family settle eligibility in advance. Each has its own target for how many days a decision should take, and leaders want to know where the targets are being missed.

This showcase builds that view on Microsoft Fabric from fully synthetic data. About 20,000 invented requests (the generator scales to 500,000) across fifty states and federal fiscal years FY24 through FY26 are measured against a small targets table. A medallion pipeline turns this into two gold tables behind a Direct Lake model, a Power BI report and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **Certificates are the volume.** Memorial certificate requests are the largest and fastest type.
2. **Burial allowances miss their target most often.** Their average time sits above the 30-day target.
3. **Pre-need is the slowest decision.** It has the longest target and the longest average, but still meets it more often than burial allowances.
4. **Everything speeds up.** Average days fall by about a fifth across the window, and recent requests are still pending.

| Attribute | Detail |
|-----------|--------|
| **Domain** | VA Memorial (burial and memorial benefits) (synthetic) |
| **Records** | 20,000 in the deploy manifest; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 77 (bronze, silver, gold) |

---

## Business Context

Memorial reporting has three traps.

**Targets differ by type.** Raw days to complete cannot be compared between a certificate and a pre-need decision. The percent-within-target measure normalizes each type against its own target, which is why the target table is part of the model.

**Decided versus pending.** Timeliness divides by decided requests, not all requests, so a late-in-window surge does not make the numbers look better than they are.

**Allowances only for approved burial requests.** The amount is null for every other request, and the gold table sums it only where it exists.

Three questions this demo answers: which request types miss their targets, is timeliness improving, and how much in allowances is being approved.

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_memorial] --> F[Files/output/va_memorial<br/>parquet]
    F --> B[Bronze<br/>targets, requests]
    B --> S[Silver<br/>typed, deduplicated,<br/>within_target recomputed]
    S --> K[gold_va_memorial_request_kpis<br/>type x state x month]
    S --> T[gold_va_memorial_timeliness<br/>type x month]
    K --> D[Direct Lake semantic model]
    T --> D
    D --> R[Power BI report]
    K --> A[Data Agent]
    T --> A
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain | Key columns |
|-------|-------|-------|-------------|
| `bronze_va_memorial_targets` | Bronze | Request type | `request_type`, `target_days` |
| `bronze_va_memorial_requests` | Bronze | Request | `request_id`, `request_type`, `state`, `request_date`, `decision_date`, `days_to_complete`, `outcome`, `allowance_amount`, `within_target` |
| `silver_va_memorial_*` | Silver | Same grains | parsed dates, `request_month`, recomputed `within_target` |
| `gold_va_memorial_request_kpis` | Gold | Type x state x month | requests, decided, approved, denied, allowance total |
| `gold_va_memorial_timeliness` | Gold | Type x month | `target_days`, `within_target_count`, days, `pct_within_target` |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_memorial`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_memorial --count 20000 --output ./output
```

The story comes from explicit levers: gamma-distributed completion days by request type (about 38, 12 and 42 days) with a 20 percent speed-up across the window, approval probabilities by type, a lognormal allowance amount that applies only to approved burial requests, and decision dates past the window end for recent requests, which stay pending. A three-row targets table sets 30, 14 and 45 days.

### 2. Bronze and silver

Notebook `77_va_memorial_requests.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta table so reruns are idempotent. Notebook `77_va_memorial_requests_cleansed.py` deduplicates on each natural key, parses dates, and applies the rules below.

Silver joins the target table to recompute `within_target`, drops negative durations and non-positive allowances, and derives `request_month`.

### 3. Gold and semantic model

Notebook `77_va_memorial_requests_kpis.py` aggregates additive counters first and derives ratios second, which keeps the DAX measures correct at every level of the report.

| Measure | Definition |
|---------|------------|
| Requests | `SUM(requests)` |
| Approval Rate | `DIVIDE(SUM(approved), SUM(decided))` |
| Allowances Approved | `SUM(total_allowance_amount)` |
| % Within Target | `DIVIDE(SUM(within_target_count), SUM(decided))` on the timeliness table |
| Avg Days to Complete | `DIVIDE(SUM(total_days_to_complete), SUM(decided))` |

### 4. Verify

```sql
SELECT request_type,
       SUM(within_target_count) * 1.0 / SUM(decided) AS pct_within_target
FROM gold_va_memorial_timeliness
GROUP BY request_type
ORDER BY pct_within_target;
```

The `dax_smoke` check evaluates the manifest measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Request type bars | `Requests` by `request_type` | Volume mix |
| Timeliness bars | `% Within Target` by `request_type` | Which type misses |
| Days trend | `Avg Days to Complete` by `request_month`, legend `request_type` | Show the speed-up |
| Allowance column | `Allowances Approved` by `request_month` | Spending flow |
| KPI cards | `Requests`, `Approval Rate`, `% Within Target`, `Avg Days to Complete` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- What share of each request type is completed within target?
- How many requests were received by type?
- How much in burial allowances was approved each month?
- What is the average days to complete by request type?
- Which states receive the most pre-need requests?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo. The U.S. Department of Veterans Affairs publicly describes several memorial benefits, including burial allowances that help with certain costs, a presidential memorial certificate that honors the memory of a deceased Veteran, and a pre-need eligibility determination that lets a Veteran learn in advance whether they qualify for burial in a national cemetery. VA publishes the eligibility rules and request processes. The request types used here mirror those public categories, but every request, amount, target and timeline in this demo is invented. For authoritative information, consult VA's public burial and memorial benefits pages rather than inferring anything from this synthetic demo.

---

## Related Documentation

- [VA Mission Showcase index](index.md): the full set of synthetic VA demos
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
