---
hero: assets/heroes/industries.svg
hero_alt: Veteran population and service demand analytics for a federal healthcare and benefits organization
type: feature
---
# Veteran Population and Demand Analytics (VA Mission Showcase Long Tail)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. The population estimates are Census American Community Survey (ACS) shaped, meaning they have the same fields and the same estimate-plus-margin-of-error form, but they are generated, not downloaded. The counties are invented and no real count is reproduced.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy va-veteran-population-demand
    python -m scripts.demo_deploy validate va-veteran-population-demand
    python -m scripts.demo_deploy local-run va-veteran-population-demand
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `VA - Enterprise`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks (NN 89), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_popdemand_veteran_counts`, `gold_va_popdemand_county_demand` and `gold_va_popdemand_service_lines`, a report, and a published Data Agent.

## Executive Summary

Planning where to put clinics, staff and outreach starts with a population question: how many veterans live where, how old are they, and from which service era. The second question is demand: given that population, how much care and how many benefit claims should we expect, and is the capacity there. Population changes slowly but steadily, and the mix changes faster than the total, because older cohorts shrink while newer ones grow.

This showcase builds that picture on Microsoft Fabric with a fully synthetic dataset: about 1,400 invented counties across all states, with an ACS-shaped estimate and margin of error for every plausible combination of age band and service era in three fiscal years, plus annual demand and capacity by service line. A medallion pipeline produces three gold tables, a Direct Lake model carries four DAX measures, and a Data Agent answers plain-English questions about population and gaps.

The story the data tells:

1. **A shrinking, aging population.** The total declines about two and a half percent a year while the share aged 75 and over rises.
2. **A changing era mix.** Vietnam-era counts fall while Post-9/11 counts in the middle age bands grow.
3. **Rural counties are underserved.** Rural counties have fewer veterans but a higher demand per veteran, and capacity is lower than demand there, so they carry the largest gap.
4. **Care dominates demand.** Primary care and specialty care lead demand volume, with mental health a strong third.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Veteran population and service demand (synthetic, ACS-shaped) |
| **Window** | FY24 through FY26, three yearly estimates, pinned |
| **Volume** | About 54,000 population rows (default), about 1,400 invented counties |
| **Dimensions** | State, county setting (urban, suburban, rural), six age bands, five service eras |
| **Service lines** | Primary care, mental health, specialty care, disability claims, education benefits |
| **Fabric workloads** | Lakehouse, Spark notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Gold tables** | 3 |

---

## Business Context

A planning team combines a population estimate with a demand model. The estimate has uncertainty, which is why ACS publishes a margin of error; the demand model turns population into units of service. The team wants to know:

- **Veteran counts** by state, age band, era and year, with the margin of error carried honestly.
- **Aging**, the share of veterans aged 75 and over, because older veterans use more care.
- **Demand per 1,000 veterans** by county and service line.
- **Capacity gap**, demand minus capacity, and which counties and service lines have the largest unmet demand.

Estimates are yearly levels, not flows, so they are never added across fiscal years. Combined margins of error use the ACS convention of the square root of the sum of squared margins.

---

## Architecture

```mermaid
flowchart LR
    GEN["Python generator<br/>va_popdemand (seeded)"] --> PQ["Parquet files<br/>Files/output/va_popdemand"]
    PQ --> B["Bronze notebook 89<br/>population, demand"]
    B --> S["Silver notebook 89<br/>validated estimates,<br/>is_senior flag"]
    S --> G["Gold notebook 89<br/>veteran counts, county demand,<br/>service lines"]
    G --> SM["Direct Lake<br/>semantic model"]
    SM --> PBI["Power BI report"]
    G --> DA["Fabric Data Agent<br/>(lakehouse SQL)"]
```

### Medallion Tables

| Layer | Table | Description |
|-------|-------|-------------|
| Bronze | `bronze_va_popdemand_population` | ACS-shaped rows by county, fiscal year, age band and era: estimate, margin of error, reliability |
| Bronze | `bronze_va_popdemand_demand` | Demand and capacity units by county, fiscal year and service line |
| Silver | `silver_va_popdemand_population` | Deduplicated, validated, with `is_senior` for the 75-84 and 85+ bands |
| Silver | `silver_va_popdemand_demand` | Deduplicated, non-negative demand and capacity |
| Gold | `gold_va_popdemand_veteran_counts` | Veterans and combined margin of error by year, state, setting, age band and era |
| Gold | `gold_va_popdemand_county_demand` | One row per county and year with demand, capacity, gap and rank |
| Gold | `gold_va_popdemand_service_lines` | Demand, capacity and gap by state, setting and service line |

---

## Implementation in Fabric

### Synthetic data generator

`data_generation/generators/va/population_demand.py` registers under the key `va_popdemand`. The record count sets the number of counties; each county gets one row for every plausible (era, age band) pair in each of three years, so no Korean-era 18-34 row can exist.

```bash
python data_generation/generate.py --dataset va_popdemand --records 54000 --seed 42
```

| Mechanism | How it is generated |
|-----------|---------------------|
| Counties | Invented syllable names; a setting (urban 30%, suburban 35%, rural 35%) with a size scale of 2.4, 1.2 and 0.45 |
| Estimates | A base count per (era, age band) times the county scale, a per-year weight, a 2.5% annual decline and noise |
| Era shifts | Vietnam 65-74 and Gulf War 35-54 weights fall each year; Post-9/11 35-54 and 55-64 weights rise |
| Margin of error | 1.645 times a standard error that grows with the square root of the estimate |
| Reliability | High, medium or low from the coefficient of variation |
| Demand | Per 1,000 veterans by service line, adjusted for the senior share and a rural multiplier of 1.22 |
| Capacity | Demand times a setting factor (urban 1.06, suburban 1.0, rural 0.82) times noise |

### Bronze notebook (`notebooks/bronze/89_va_popdemand.py`)

Reads both parquet files with their physical types, casts to the declared schema, checks natural keys and writes idempotent Delta tables.

### Silver notebook (`notebooks/silver/89_va_popdemand_cleansed.py`)

- Deduplicates population on county, year, age band and era; demand on county, year and service line.
- Drops negative estimates, margins, demand and capacity.
- Adds `is_senior` for the 75-84 and 85+ bands.

### Gold notebook (`notebooks/gold/89_va_popdemand_kpis.py`)

The veteran-count table sums estimates and combines margins of error the ACS way:

```python
F.round(F.sqrt(F.sum(col("margin_of_error") * col("margin_of_error"))), 0)
```

The county table joins yearly population to yearly demand, computes `senior_share_pct`, `demand_per_1000`, `capacity_gap_units` and `gap_pct`, and ranks counties inside each fiscal year by gap percent. The service-line table joins county attributes from the population table. Every gold row carries `data_label = 'SYNTHETIC'`.

### Gold table reference

| Table | Grain | Important columns |
|-------|-------|-------------------|
| `gold_va_popdemand_veteran_counts` | year by state by setting by age band by era | `counties`, `veterans`, `margin_of_error` |
| `gold_va_popdemand_county_demand` | county by year | `county_name`, `state`, `setting`, `veterans`, `senior_share_pct`, `demand_units`, `capacity_units`, `demand_per_1000`, `capacity_gap_units`, `gap_pct`, `gap_rank` |
| `gold_va_popdemand_service_lines` | year by state by setting by service line | `demand_units`, `capacity_units`, `gap_units`, `gap_pct` |

### DAX measures

| Measure | Definition |
|---------|-----------|
| Veterans FY26 | Sum of veterans for fiscal year FY26 |
| Demand per 1000 Veterans FY26 | Demand units times 1,000 over veterans, FY26 |
| Capacity Gap FY26 | Sum of capacity gap units, FY26 |
| Senior Share FY26 | Senior veterans over veterans, FY26 |

---

## Power BI Visualizations

| Visual | Fields | Insight |
|--------|--------|---------|
| Card row | Veterans FY26, Demand per 1000, Capacity Gap, Senior Share | Headline |
| Stacked column | `fiscal_year` by `age_band`, veterans | Aging |
| Stacked column | `fiscal_year` by `service_era`, veterans | Era shift |
| Filled map | `state` by capacity gap | Where capacity trails demand |
| Bar | `service_line` by gap units for rural counties | What is missing where |

---

## Data Agent Sample Questions

| Question | What the agent should do |
|----------|--------------------------|
| How has the veteran population changed by fiscal year? | Sum veterans by year (each year is a separate estimate) |
| What share of veterans is 75 or older by fiscal year? | Conditional sum over age bands |
| Which 10 counties have the largest capacity gap percent in FY26? | Filter FY26 and order by `gap_rank` |
| Which service lines have the largest unmet demand in rural counties in FY26? | Filter setting and year, group by service line |
| How many veterans are there by service era in FY26? | Group the counts table by era |

Example SQL for the second question:

```sql
SELECT fiscal_year,
       SUM(CASE WHEN age_band IN ('75-84', '85+') THEN veterans ELSE 0 END) * 100.0 / NULLIF(SUM(veterans), 0) AS senior_share_pct
FROM gold_va_popdemand_veteran_counts
GROUP BY fiscal_year
ORDER BY fiscal_year
```

---

## Demo Script (10 minutes)

1. **Frame it (1 min).** Say that the population is ACS-shaped but fully synthetic and the counties are invented.
2. **Show the shape (2 min).** The total by year and the age band stack.
3. **Show the era shift (2 min).** Era by year.
4. **Show the gap (3 min).** The county ranking and the rural service-line gap.
5. **Ask the agent (2 min).** Ask for the ten counties with the largest FY26 gap.

---

## Program Background (Public Sources)

This section gives general public context only. It is never used as data in this demo and makes no statement about any real county.

The U.S. Census Bureau publishes American Community Survey tables on veteran status by geography, age and period of service, each with a margin of error. The U.S. Department of Veterans Affairs publishes veteran population projections and model-based demand estimates for planning. The counties, counts, aging pattern, demand rates and capacity levels in this demo are invented to illustrate the analysis and do not reproduce any real figure. Readers who want facts should use official Census Bureau, VA and Government Accountability Office publications.

---

## Related Documentation

- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): layer contracts used by the three notebooks
- [Star Schema Data Modeling](../../best-practices/data-modeling-star-schema.md): grain and additivity choices
- [Direct Lake](../../features/direct-lake.md): the semantic model connectivity mode
- [Data Agents](../../features/data-agents.md): grounding and few-shot design for the agent
- [Testing Strategies](../../best-practices/testing-strategies.md): how the generator and contracts are tested
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
- [VA Mission Showcase index](index.md)
