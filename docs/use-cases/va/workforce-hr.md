---
hero: assets/heroes/industries.svg
hero_alt: Workforce and staffing analytics for a federal healthcare and benefits organization
type: feature
---
# Workforce and HR Analytics (VA Mission Showcase Long Tail)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. The employees, facilities, networks, occupations, separations and vacancies in this demo are generated and invented; nothing here describes any real employee, position or facility.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy va-workforce-hr
    python -m scripts.demo_deploy validate va-workforce-hr
    python -m scripts.demo_deploy local-run va-workforce-hr
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `VA - Enterprise`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks (NN 86), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_workforce_headcount_kpis`, `gold_va_workforce_vacancy_kpis` and `gold_va_workforce_facility_scorecard`, a report, and a published Data Agent.

## Executive Summary

A large health and benefits organization depends on people: nurses, physicians, mental health clinicians, claims examiners, police officers and the support staff around them. The people who plan the workforce need three answers side by side: how many people do we have, how fast are they leaving, and which positions stay empty the longest. Looking at any one of these alone misleads. A stable headcount can hide high turnover that is masked by heavy hiring, and a low overall vacancy rate can hide a critical shortage in one occupation.

This showcase builds that picture on Microsoft Fabric with a fully synthetic dataset: about 40,000 invented employees across eight occupations and 170 invented facilities in 18 networks, plus a quarterly table of authorized, filled and vacant positions for every facility and occupation. A medallion pipeline produces three gold tables, a Direct Lake model carries four DAX measures, and a Data Agent answers plain-English questions about staffing.

The story the data tells:

1. **Clinical roles leave faster.** Nurses and mental health clinicians separate at higher annual rates than administrative or IT staff, and the rate steps up in the last fiscal year.
2. **Vacancies follow attrition.** The same occupations carry the highest vacancy rates and the longest time to fill, and their vacancy rate climbs quarter by quarter.
3. **Strain is local.** Some facilities are persistently harder to staff, so a network average hides a handful of facilities with severe gaps.
4. **Veteran hiring varies by role.** The share of employees who are veterans is highest in police and claims roles.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Workforce and staffing (synthetic) |
| **Window** | FY24 through FY26, 36 monthly snapshots and 12 quarters, pinned dates |
| **Volume** | 40,000 employees (default) and about 16,000 facility, occupation and quarter vacancy rows |
| **Occupations** | Eight invented occupation groups |
| **Fabric workloads** | Lakehouse, Spark notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Gold tables** | 3 |

---

## Business Context

Workforce planning is a stock-and-flow problem. The stock is headcount; the flows are hires and separations; the gap between authorized and filled positions is the vacancy. Over a few years a planning office wants to know:

- **Headcount** by month, occupation and network, to see whether the workforce is growing or shrinking where it matters.
- **Attrition**, the share of staff who leave in a period, and whether it is rising for particular occupations.
- **Vacancy**, the gap between authorized and filled positions, and the average days it takes to fill a role.
- **Facility strain**, which sites combine high attrition with high vacancy and deserve attention first.

The demo deliberately uses opaque employee identifiers and no names, grades tied to real pay tables or real facility lists, so the analytics can be shown to any audience without privacy concerns.

---

## Architecture

```mermaid
flowchart LR
    GEN["Python generator<br/>va_workforce (seeded)"] --> PQ["Parquet files<br/>Files/output/va_workforce"]
    PQ --> B["Bronze notebook 86<br/>employees, vacancies"]
    B --> S["Silver notebook 86<br/>typed dates, months,<br/>vacant positions"]
    S --> G["Gold notebook 86<br/>headcount, vacancy,<br/>facility scorecard"]
    G --> SM["Direct Lake<br/>semantic model"]
    SM --> PBI["Power BI report"]
    G --> DA["Fabric Data Agent<br/>(lakehouse SQL)"]
```

### Medallion Tables

| Layer | Table | Description |
|-------|-------|-------------|
| Bronze | `bronze_va_workforce_employees` | One row per employee: facility, occupation, grade band, veteran flag, hire and separation dates |
| Bronze | `bronze_va_workforce_vacancies` | One row per facility, occupation and quarter: authorized, filled, days to fill |
| Silver | `silver_va_workforce_employees` | Typed dates, hire and separation month, `is_separated` |
| Silver | `silver_va_workforce_vacancies` | Typed quarter, `vacant_positions`, fiscal year |
| Gold | `gold_va_workforce_headcount_kpis` | Headcount, hires, separations and veteran headcount by month, occupation and network |
| Gold | `gold_va_workforce_vacancy_kpis` | Authorized, filled and vacant positions and vacancy rate by quarter, occupation and network |
| Gold | `gold_va_workforce_facility_scorecard` | One row per facility with attrition, vacancy and a vacancy rank |

---

## Implementation in Fabric

### Synthetic data generator

`data_generation/generators/va/workforce_hr.py` registers under the key `va_workforce`. Employees are assigned to the shared synthetic facilities, weighted so medical centers are far larger than clinics.

```bash
python data_generation/generate.py --dataset va_workforce --records 40000 --seed 42
```

| Mechanism | How it is generated |
|-----------|---------------------|
| Hiring | 78% incumbents hired up to 22 years before the window, 22% hired inside it |
| Separation | Exponential time to leave with an occupation-specific annual rate; the rate changes at month 24 (start of FY26) |
| Clinical step-up | Nurse and mental health rates rise from about 12-13% to 19-22% a year in FY26 |
| Reasons | Resignation, retirement, transfer and end of appointment with fixed shares |
| Vacancy | Base vacancy by occupation plus a persistent facility strain term and a quarterly trend that is steeper for clinical roles |
| Days to fill | An occupation baseline scaled by the vacancy rate |

Active employees have a null separation date, which the silver notebook keeps as null rather than inventing a date.

### Bronze notebook (`notebooks/bronze/86_va_workforce.py`)

Reads both parquet files with their physical types, casts to the declared schema, checks natural keys and writes idempotent Delta tables with lineage columns.

### Silver notebook (`notebooks/silver/86_va_workforce_cleansed.py`)

- Deduplicates employees on `employee_id` and vacancies on facility, occupation and quarter.
- Parses hire, separation and quarter dates; drops separations before hire and rows where filled exceeds authorized.
- Adds `hire_month`, `separation_month`, `is_separated`, `vacant_positions` and the fiscal year with the October start.

### Gold notebook (`notebooks/gold/86_va_workforce_kpis.py`)

A month spine is cross-joined to employees and filtered so an employee counts in every month from hire through separation:

```python
active = emp.crossJoin(months).filter(
    (col("hire_month") <= col("month_start"))
    & (col("separation_month").isNull() | (col("separation_month") >= col("month_start")))
)
```

Hires and separations are counted in their own month, so monthly attrition is separations over headcount. The vacancy table rolls facilities up to networks, and the scorecard joins last-day headcount and FY26 separations to the latest-quarter vacancy and ranks facilities by vacancy rate. Every gold row carries `data_label = 'SYNTHETIC'`.

### Gold table reference

| Table | Grain | Important columns |
|-------|-------|-------------------|
| `gold_va_workforce_headcount_kpis` | month by occupation by network | `month_start`, `fiscal_year`, `occupation`, `network_id`, `headcount`, `hires`, `separations`, `veteran_headcount` |
| `gold_va_workforce_vacancy_kpis` | quarter by occupation by network | `quarter_start`, `authorized_positions`, `filled_positions`, `vacant_positions`, `vacancy_rate_pct`, `avg_days_to_fill` |
| `gold_va_workforce_facility_scorecard` | facility | `headcount_end`, `separations_fy26`, `attrition_pct_fy26`, `vacancy_rate_pct`, `vacancy_rank` |

### DAX measures

| Measure | Definition |
|---------|-----------|
| Headcount | Sum of headcount in the latest month (a snapshot, never summed across months) |
| Separations | `SUM(separations)` |
| Monthly Attrition Rate | `DIVIDE(SUM(separations), SUM(headcount))` |
| Vacancy Rate | `DIVIDE(SUM(vacant_positions), SUM(authorized_positions))` |

---

## Power BI Visualizations

| Visual | Fields | Insight |
|--------|--------|---------|
| Card row | Headcount, Separations, Monthly Attrition Rate, Vacancy Rate | Workforce headline |
| Line | `month_start` by `occupation`, Headcount | Which occupations shrink |
| Clustered bar | `occupation` by Vacancy Rate | Clinical gap |
| Column | `quarter_start`, Vacancy Rate for nurses | The rising trend |
| Table | Facility scorecard sorted by `vacancy_rank` | Where to act first |

---

## Data Agent Sample Questions

| Question | What the agent should do |
|----------|--------------------------|
| Which occupations have the highest vacancy rate in the latest quarter? | Filter the vacancy table to the latest quarter and group by occupation |
| How many hires and separations were there each fiscal year? | Sum hires and separations by `fiscal_year` |
| What is the latest headcount by occupation? | Take the latest `month_start` only |
| Which 10 facilities have the highest vacancy rate? | Order the scorecard by `vacancy_rank` |
| How long does it take to fill positions by occupation? | Average `avg_days_to_fill` for the latest quarter |

Example SQL for the first question:

```sql
SELECT occupation,
       SUM(vacant_positions) * 100.0 / NULLIF(SUM(authorized_positions), 0) AS vacancy_rate_pct
FROM gold_va_workforce_vacancy_kpis
WHERE quarter_start = (SELECT MAX(quarter_start) FROM gold_va_workforce_vacancy_kpis)
GROUP BY occupation
ORDER BY vacancy_rate_pct DESC
```

---

## Demo Script (10 minutes)

1. **Frame it (1 min).** Say plainly that every employee, facility and position is synthetic.
2. **Show the stock (2 min).** Headcount by occupation over 36 months.
3. **Show the flow (3 min).** Separations by occupation and the FY26 step-up for clinical roles.
4. **Show the gap (2 min).** Vacancy by quarter and days to fill.
5. **Ask the agent (2 min).** Ask for the ten facilities with the highest vacancy rate.

---

## Program Background (Public Sources)

This section gives general public context only. It is never used as data in this demo and makes no statement about any real facility or employee.

Public reporting by the U.S. Department of Veterans Affairs and by oversight bodies has described staffing shortages in clinical occupations, long time-to-hire for some positions and the importance of retention. Public workforce statistics from federal agencies show turnover and hiring trends by occupation. The occupations, rates and vacancy levels in this demo are invented to illustrate the analysis and do not reproduce any real figure. Readers who want facts should use official VA, Government Accountability Office, Office of Personnel Management and VA Office of Inspector General publications.

---

## Related Documentation

- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): layer contracts used by the three notebooks
- [Star Schema Data Modeling](../../best-practices/data-modeling-star-schema.md): grain and additivity choices
- [Direct Lake](../../features/direct-lake.md): the semantic model connectivity mode
- [Data Agents](../../features/data-agents.md): grounding and few-shot design for the agent
- [Testing Strategies](../../best-practices/testing-strategies.md): how the generator and contracts are tested
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
- [VA Mission Showcase index](index.md)
