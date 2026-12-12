---
hero: assets/heroes/use-cases.svg
hero_alt: Gravesite locator search channels, found rate and top cemeteries
type: feature
---
# Memorial: Gravesite Locator Analytics (VA Mission Showcase)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Cemeteries, names, gravesites, search events, and found rates are invented, and nothing in this demo should be read as a statement about any real person, case, or program.

!!! example "Deploy this demo"
    ```bash
    # 1. Sign in and set the DEMO_* variables described in the toolkit README
    az login
    export FABRIC_POC_HASH_SALT=<any-local-value>

    # 2. Rehearse everything locally in Docker (no Fabric calls)
    python -m scripts.demo_deploy local-run va-gravesite-locator

    # 3. Deploy to the shared "VA - Memorial" workspace and validate
    python -m scripts.demo_deploy deploy va-gravesite-locator
    python -m scripts.demo_deploy validate va-gravesite-locator
    ```
    **Creates:** workspace `VA - Memorial`, `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (number 78), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_gravesite_search_kpis`, `gold_va_gravesite_cemetery_demand`, a report, and a published Data Agent. This is a long-tail demo: the code, manifest and doc ship in the repository, and it is rehearsed locally rather than kept deployed.

## Executive Summary

A gravesite locator answers one question for a family or a researcher: where is this person buried? The service has two sides worth analyzing. The first is the record base, meaning which cemeteries hold how many gravesites. The second is demand, meaning how people reach the locator, whether the search finds a match, and which cemeteries draw the most lookups. A low found rate on one channel points to a usability problem, and heavy demand at a few cemeteries points to where records quality matters most.

This showcase builds those views on Microsoft Fabric from fully synthetic data. About 20,000 invented search events (the generator scales to 500,000) are generated against invented gravesite records at about eighty invented cemeteries across fifty states and federal fiscal years FY24 through FY26. Every cemetery and name comes from syllable lists, and the gold tables hold no individual names. A medallion pipeline turns this into two gold tables behind a Direct Lake model, a Power BI report and a Fabric Data Agent.

The data is shaped to give a walkthrough something to find:

1. **Searches peak around Memorial Day and Veterans Day.** May and November volumes are well above the rest of the year.
2. **A few cemeteries draw most searches.** Demand follows a heavy-tailed distribution.
3. **Channels differ in success.** Phone and kiosk searches are found more often than web and mobile searches.
4. **Found rate improves.** The found rate rises by several points across the window.

| Attribute | Detail |
|-----------|--------|
| **Domain** | VA Memorial (gravesite locator) (synthetic) |
| **Records** | 20,000 in the deploy manifest; capped at 500,000 |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned, never the current date |
| **Fabric workloads** | Lakehouse, notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Notebook number** | 78 (bronze, silver, gold) |

---

## Business Context

Locator analytics has three cautions.

**Found rate is per search.** It divides found searches by all searches, so a channel with many exploratory lookups can look weaker without being worse.

**Demand versus size.** Searches per hundred gravesites normalizes demand by cemetery size, so a large cemetery does not always rank first.

**No individual records in analytics.** The record table is a bronze and silver input used to count gravesites. The gold tables and the agent expose only aggregates, which keeps even the fictional names out of the report layer, mirroring how a real locator analytics model would be built.

Three questions this demo answers: which channel fails the most, when does demand peak, and which cemeteries are most searched.

---

## Architecture

```mermaid
flowchart LR
    G[Synthetic generator<br/>va_gravesite] --> F[Files/output/va_gravesite<br/>parquet]
    F --> B[Bronze<br/>records, searches]
    B --> S[Silver<br/>typed, deduplicated,<br/>found recomputed]
    S --> K[gold_va_gravesite_search_kpis<br/>channel x state x month]
    S --> C[gold_va_gravesite_cemetery_demand<br/>one row per cemetery]
    K --> D[Direct Lake semantic model]
    C --> D
    D --> R[Power BI report]
    K --> A[Data Agent]
    C --> A
```

The pipeline follows the conventions in [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md). There are no external sources and no network calls.

### Synthetic Data Model

| Table | Layer | Grain | Key columns |
|-------|-------|-------|-------------|
| `bronze_va_gravesite_records` | Bronze | Gravesite | `gravesite_id`, `cemetery_id`, `cemetery_name`, `state`, `section`, `interment_year`, `branch`, `full_name` (invented) |
| `bronze_va_gravesite_searches` | Bronze | Search | `search_id`, `search_date`, `channel`, `cemetery_id`, `found`, `results_count`, `matched_gravesite_id` |
| `silver_va_gravesite_*` | Silver | Same grains | parsed dates, `search_month`, recomputed `found` |
| `gold_va_gravesite_search_kpis` | Gold | Channel x state x month | searches, found searches, results, `found_rate` |
| `gold_va_gravesite_cemetery_demand` | Gold | Cemetery | gravesites, searches, `found_rate`, `searches_per_100_gravesites` |

Every gold row carries `data_label = 'SYNTHETIC'`.

---

## Implementation in Fabric

### 1. Generate and upload

The generator is registered as dataset key `va_gravesite`. It is deterministic for a seed and pins dates to FY24 through FY26.

```bash
python data_generation/generate.py --dataset va_gravesite --count 20000 --output ./output
```

The story comes from explicit levers: a month weight that doubles May and November, a heavy-tailed cemetery popularity draw, a found probability by channel that rises with time, and matched gravesites drawn from the searched cemetery so every found search points to a real record of the same run. Names and cemeteries are built from syllable lists.

### 2. Bronze and silver

Notebook `78_va_gravesite_records.py` casts each parquet file to a declared schema, stamps lineage columns, and overwrites the Delta table so reruns are idempotent. Notebook `78_va_gravesite_records_cleansed.py` deduplicates on each natural key, parses dates, and applies the rules below.

Silver drops impossible interment years and negative result counts, derives `search_month`, and recomputes `found` from `results_count`.

### 3. Gold and semantic model

Notebook `78_va_gravesite_records_kpis.py` aggregates additive counters first and derives ratios second, which keeps the DAX measures correct at every level of the report.

| Measure | Definition |
|---------|------------|
| Searches | `SUM(searches)` |
| Found Rate | `DIVIDE(SUM(found_searches), SUM(searches))` |
| Gravesites | `SUM(gravesites)` on the cemetery table |
| Cemetery Searches | `SUM(searches)` on the cemetery table |

### 4. Verify

```sql
SELECT TOP 5 cemetery_name, searches, found_rate
FROM gold_va_gravesite_cemetery_demand
ORDER BY searches DESC;
```

The `dax_smoke` check evaluates the manifest measures after refresh.

---

## Power BI Visualizations

| Visual | Source | Purpose |
|--------|--------|---------|
| Channel bars | `Searches` and `Found Rate` by `channel` | Channel success |
| Monthly searches | `Searches` by `search_month` | Memorial Day and Veterans Day peaks |
| State map or bars | `Searches` by `state` | Geography of demand |
| Top cemeteries table | `searches`, `found_rate`, `searches_per_100_gravesites` by `cemetery_name` | Where demand is |
| KPI cards | `Searches`, `Found Rate`, `Gravesites`, `Cemetery Searches` | Headline |

---

## Data Agent Sample Questions

The published Data Agent is grounded on the gold tables and carries tested example queries. Good questions to try:

- What is the found rate by search channel?
- Which cemeteries are searched the most?
- How do searches vary by month?
- Which states have the most searches?
- Which cemetery has the lowest found rate?

The agent instructions state that all data is synthetic, require it to name the period it used, and forbid invented figures. For deeper agent configuration, see [Data Agents](../../features/data-agents.md).

---

## Program Background (Public Sources)

This section gives general context only and makes no claims about the data in this demo. The U.S. Department of Veterans Affairs publicly offers a gravesite locator that helps people find the burial location of Veterans and eligible family members in national cemeteries and some other cemeteries, and the public service is available through several channels. The channels and measures used here are modeled on that kind of service, but every cemetery, name, gravesite, search event and found rate in this demo is invented and none corresponds to a real person or place. For authoritative information, consult VA's public gravesite locator pages rather than inferring anything from this synthetic demo.

---

## Related Documentation

- [VA Mission Showcase index](index.md): the full set of synthetic VA demos
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver, and gold conventions
- [Data Modeling: Star Schema](../../best-practices/data-modeling-star-schema.md): additive facts and shared dimensions
- [Direct Lake](../../features/direct-lake.md): semantic model connectivity
- [Data Agents](../../features/data-agents.md): grounding and example queries
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
