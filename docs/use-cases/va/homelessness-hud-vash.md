---
hero: assets/heroes/healthcare.svg
hero_alt: Homelessness and supportive-housing voucher analytics for a federal health system
type: feature
---
# Homelessness and HUD-VASH-style Housing (VA Mission Showcase Flagship)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. No real veterans, vouchers, housing placements, outreach contacts, or facilities are represented, and nothing in this demo should be read as a statement about the performance of any real program or site.

!!! example "Deploy this demo"
    ```bash
    # Generate the synthetic data locally (no network, deterministic)
    FABRIC_POC_HASH_SALT=local python data_generation/generate.py --dataset va_homeless --records 8000

    # Run the bronze -> silver -> gold notebooks in a local Spark + Delta container (Docker)
    FABRIC_POC_HASH_SALT=local python -m scripts.demo_deploy local-run va-homelessness-hud-vash --rerun

    # Deploy to Fabric
    az login
    python -m scripts.demo_deploy deploy va-homelessness-hud-vash
    python -m scripts.demo_deploy validate va-homelessness-hud-vash
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `VA - Health Programs`, `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (68), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_homeless_placement_kpis`, `gold_va_homeless_voucher_utilization` and `gold_va_homeless_retention_cohorts`, a report, and a published Data Agent.

## Executive Summary

Supportive-housing programs pair a rental voucher with ongoing case management. The voucher is only half of the intervention, and a program can fail while holding every voucher it was allocated: the voucher sits unused because no case manager is free, the search for a landlord drags on for months, or the veteran is housed and then returns to homelessness within a year. A leader who only tracks "vouchers allocated" sees none of that.

This showcase shows how to track the full chain on Microsoft Fabric with synthetic data: allocation, utilisation, referral, placement, days from referral to housing, 12-month retention, outreach, and returns to homelessness. A seeded generator creates three fiscal years of voucher and referral activity for a fictional network of facilities. Notebooks refine it through a medallion lakehouse, a Direct Lake semantic model serves a Power BI report, and a Fabric Data Agent answers plain-language questions over the gold tables.

The synthetic data has a built-in story: **three networks are strained**. They hold vouchers but struggle to use them.

1. **Utilisation gap.** Healthy networks utilise about 91% of allocated vouchers. The strained networks sit near 66%.
2. **Slow placement.** The median time from referral to housing is about two months in healthy networks and nearly four months in the strained ones, and fewer referrals ever reach a placement.
3. **Weaker retention.** Roughly 90% of placements in healthy networks are still housed at 12 months. In the strained networks the figure is closer to 73%, and more veterans return to homelessness.
4. **Growth.** Allocations grow each year, so the unused-voucher problem gets larger in absolute terms even when the rate is flat.

The message for an executive audience is that capacity, not voucher supply, is the bottleneck, and that you can see it in four numbers on one page.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Health programs: housing-first homelessness services |
| **Scale** | 8,000 synthetic referrals by default, about 4,800 facility-months of vouchers and outreach, 170 synthetic facilities in 18 networks |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned; the generator never reads the system clock |
| **Fabric items** | Lakehouse medallion, Direct Lake model, Power BI report, Data Agent |
| **Gold tables** | `gold_va_homeless_placement_kpis`, `gold_va_homeless_voucher_utilization`, `gold_va_homeless_retention_cohorts` |
| **Notebooks** | `68_va_homeless_housing` (bronze), `68_va_homeless_cleansed` (silver), `68_va_homeless_kpis` (gold) |

## Business Context

Housing programs generate data in at least three systems: a voucher ledger kept with the housing authority, referral and case-management notes kept by clinical and social-work teams, and outreach logs kept by street-outreach staff. Joining them manually for a monthly review is slow, and the questions leaders ask need all three:

- Which networks are leaving the most vouchers unused, and is that improving or getting worse?
- When a veteran is referred, how many days pass before the veteran is housed, and which sites are slowest?
- Of the veterans housed a year ago, how many are still housed, and how many returned to homelessness?
- Is outreach effort concentrated where the need is?

A medallion lakehouse is a good fit because the three sources land at different grains: facility-month for vouchers and outreach, one row per referral for placements. Gold tables resolve them into the three shapes a dashboard needs.

## Architecture

```mermaid
flowchart LR
    G[Seeded generator<br/>generate.py --dataset va_homeless] -->|parquet| U[Files/output/va_homeless]
    U --> B[Bronze<br/>68_va_homeless_housing]
    B --> S[Silver<br/>68_va_homeless_cleansed]
    S --> Au[Gold<br/>68_va_homeless_kpis]
    Au --> M[Direct Lake<br/>semantic model]
    M --> R[Power BI report]
    M --> A[Fabric Data Agent]
    Au --> A
```

### Medallion tables

| Layer | Table | Description |
|-------|-------|-------------|
| Bronze | `bronze_va_homeless_facilities` | Synthetic facility dimension (own prefixed copy) |
| Bronze | `bronze_va_homeless_vouchers` | Vouchers allocated and utilised per facility and month |
| Bronze | `bronze_va_homeless_outreach` | Outreach contacts and veterans engaged per facility and month |
| Bronze | `bronze_va_homeless_referrals` | One row per referred veteran: placement, days to housing, retention flags |
| Silver | `silver_va_homeless_vouchers` | Typed months; rows with utilised above allocated are rejected |
| Silver | `silver_va_homeless_outreach` | Typed months, validated counts |
| Silver | `silver_va_homeless_referrals` | Typed dates and `fiscal_year` |
| Gold | `gold_va_homeless_placement_kpis` | Referrals, placements, days to housing and outreach per facility and fiscal year |
| Gold | `gold_va_homeless_voucher_utilization` | Allocation and utilisation per facility and month |
| Gold | `gold_va_homeless_retention_cohorts` | Retention and returns by placement cohort and network |

## Synthetic Data Model

The generator in `data_generation/generators/va/homelessness.py` follows the shared VA module contract and uses the shared synthetic dimensions. Facilities of type "Vet Center" are excluded from voucher activity, as they stand in for outreach-only sites.

**Vouchers.** Each eligible facility has a fixed base allocation between 20 and 140 vouchers that grows about 8% per year. Monthly utilisation is drawn around 91% for healthy networks and 66% for the three strained ones (`Network 03`, `Network 09`, `Network 14`), and utilised never exceeds allocated.

**Referrals.** Each referral picks a facility and a referral date. Whether it ends in a placement depends on the network: about 86% healthy and 68% strained. Days to housing are log-normal, with a median near two months for healthy networks and nearly four for strained ones. A placement whose date falls after the end of the window is not counted as housed, which prevents future-dated rows.

**Retention.** A placement is retention-eligible only once at least 365 days have passed before the end of the window. For eligible placements, retention is about 90% in healthy networks and 74% in strained ones. A veteran who is not retained returns to homelessness with 80% probability. Placements newer than a year carry `retention_eligible = false` rather than a null, so the Spark casts stay simple and the semantics are explicit.

**Outreach.** Contacts are Poisson-distributed per facility-month with a higher mean in strained networks and a modest upward trend.

Determinism matters here as well. The tests assert the story directly: strained networks have lower utilisation, slower placement and weaker retention than healthy ones.

## Implementation in Fabric

### Step 1: Bronze

The bronze notebook reads four parquet files from `Files/output/va_homeless/`, casts them to declared schemas, reports null keys per table, stamps lineage columns, and writes Delta tables with `overwrite` and `overwriteSchema`. Dates stay as strings in bronze.

### Step 2: Silver

Silver de-duplicates on `facility_id` plus `month` for the monthly tables and on `referral_id` for referrals, converts dates, derives the federal `fiscal_year`, and applies business rules: counts are non-negative, utilised vouchers never exceed allocation, and durations are non-negative.

### Step 3: Gold

Three gold tables answer three questions.

```python
# Retention cohort = fiscal quarter of placement; only placements 12+ months old are eligible.
quarter = F.floor(((F.month("placement_date") + 2) % 12) / 3) + 1
df_ret = (
    housed.withColumn("cohort", F.concat(col("placement_fiscal_year"), F.lit(" Q"), quarter.cast("string")))
    .groupBy("cohort", "placement_fiscal_year", "network_id")
    .agg(F.count("*").alias("placements"),
         F.sum(F.col("retention_eligible").cast("int")).alias("retention_eligible"),
         F.sum(F.col("retained_12m").cast("int")).alias("retained_12m"))
)
```

`retention_rate_pct` is null where no placement in the cohort is eligible yet, so a recent cohort shows a blank rather than a misleading 0%. Always filter or aggregate with `retention_eligible > 0` when reporting retention.

### Step 4: Semantic model

| Measure | Definition |
|---------|------------|
| Vouchers Allocated (Synthetic) | Vouchers allocated in the latest month (a monthly stock, so it is not summed across months) |
| Voucher Utilization (Synthetic) | Vouchers utilised divided by allocated |
| Placements (Synthetic) | Sum of placements |
| Placement Rate (Synthetic) | Placements divided by referrals |
| Avg Days to Housing (Synthetic) | Placement-weighted average of days to housing |
| 12-Month Retention (Synthetic) | Retained at 12 months divided by retention-eligible placements |

The weighted average matters: averaging the per-facility averages would over-weight small sites.

### Step 5: Verify

```bash
FABRIC_POC_HASH_SALT=local PYTHONPATH=. python -m scripts.demo_deploy local-run va-homelessness-hud-vash --rerun
PYTHONPATH=. uv run pytest validation/unit_tests/va/test_homelessness.py -q
```

## Power BI Visualizations

The report is a hand-designed, multi-page story built from the `report:` block in the use case manifest (VA theme; the render engine adds the page header and footer).

| Page | Visuals | What it shows |
|------|---------|---------------|
| Overview: "Three networks lag on voucher use at about 65% while the rest sit near 90%" | KPI row (Vouchers Allocated, Voucher Utilization, Placements, Avg Days to Housing); line of utilization by month; filled map of utilization by state; gauge of 12-month retention; bar of utilization by network | The program at a glance and the three strained networks |
| Placements | Scatter of days to housing against placement rate by facility (size placements); combo of placements and placement rate by fiscal year; decomposition tree of placements by network, state and facility; bar of days to housing by network | Placement speed and conversion |
| Retention: "Network 14 keeps only 69.1% of placed veterans housed at 12 months" | Bar of 12-month retention by network; column of return-to-homelessness rate by cohort year; matrix of retention by network and placement year with a color scale | Whether placements last |
| Worklist | Network, state and fiscal year slicers; facility table with data bars on Vouchers Allocated and color scale on utilization; matrix of utilization by network and fiscal year | Facility voucher list |

Vouchers Allocated is a monthly stock and shows the latest month, not a sum.

## Data Agent Sample Questions

The Data Agent is grounded on the gold tables, with few-shot examples for the first five questions. Its instructions repeat the disclaimer and tell it never to identify individuals.

1. Which networks have the lowest voucher utilization?
2. How many days from referral to housing, by network?
3. What is the 12-month housing retention rate by network?
4. How do placements trend by fiscal year?
5. Which 10 facilities have the most vouchers sitting unused?
6. Which cohort has the highest return-to-homelessness rate?
7. How many outreach contacts happened per placement in each fiscal year?

For question 3 the agent should return only networks with retention-eligible placements:

```sql
SELECT network_id, SUM(retained_12m) * 100.0 / SUM(retention_eligible) AS retention_rate_pct
FROM gold_va_homeless_retention_cohorts GROUP BY network_id HAVING SUM(retention_eligible) > 0
```

## Demo Script (10 minutes)

1. **Frame (1 min).** Show the warning banner and architecture. State that every number is synthetic.
2. **Utilisation (2 min).** Open the report and show utilisation by network. Point out the three low bars.
3. **Placement speed (2 min).** Show days to housing by network, then the placement rate.
4. **Retention (2 min).** Show the cohort matrix. Explain why recent cohorts are blank.
5. **Ask the agent (2 min).** Ask question 1, then question 3. Open the generated SQL.
6. **Close (1 min).** Show local-run idempotency output and the test file.

## Cost and Operations Notes

The default dataset is small and runs on a trial or small F-SKU capacity. The generator caps at 500,000 records per dataset, and the manifest requests 8,000 referrals. Overwrite writes with `overwriteSchema` make reruns idempotent. Real housing data is sensitive: a production design needs strict access control, minimum-cell-size suppression and audit logging. See [Identity and RBAC Patterns](../../best-practices/identity-rbac-patterns.md). None of those controls is demonstrated here.

## Program Background (Public Sources)

This section gives public context only. It is not data and is not used by the generator.

HUD-VASH is a joint program of the U.S. Department of Housing and Urban Development and the U.S. Department of Veterans Affairs. HUD publicly describes it as combining Housing Choice Voucher rental assistance for homeless veterans with case management and clinical services provided by VA. Vouchers are administered through local public housing authorities, and VA medical centers screen and refer eligible veterans. VA and HUD have published annual point-in-time and program reports on veteran homelessness and on voucher use. Readers who want authoritative eligibility rules, allocation figures and outcome statistics should consult the official HUD and VA websites and published reports, not this synthetic demo.

## Related Documentation

- [Data Agents](../../features/data-agents.md): publishing a Fabric Data Agent over gold tables
- [Direct Lake](../../features/direct-lake.md): how the semantic model reads the gold Delta tables
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver and gold design rules
- [Identity and RBAC Patterns](../../best-practices/identity-rbac-patterns.md): access control for sensitive personal data
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
