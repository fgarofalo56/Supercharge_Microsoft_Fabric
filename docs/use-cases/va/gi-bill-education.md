---
hero: assets/heroes/industries.svg
hero_alt: Education benefits analytics for a federal benefits organization
type: feature
---
# GI Bill Education Benefits Analytics (VA Mission Showcase Flagship)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. The institutions, students, benefit chapters, payments and outcomes in this demo are generated and invented; nothing here describes any real school or any real beneficiary.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy va-gi-bill-education
    python -m scripts.demo_deploy validate va-gi-bill-education
    python -m scripts.demo_deploy local-run va-gi-bill-education
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `VA - Benefits`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks (NN 64), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_gibill_enrollment_kpis`, `gold_va_gibill_institution_outcomes` and `gold_va_gibill_payments_by_state`, a report, and a published Data Agent.

## Executive Summary

Education benefits help service members and veterans pay for college, trade programs, apprenticeships and training. The people who run such a program need to answer three questions together: who is using the benefit, how much is being paid and to whom, and whether the money is producing completed programs. Those answers differ sharply by institution type, and a program office that only tracks spend will miss the schools where students leave without finishing.

This showcase builds that picture on Microsoft Fabric with a fully synthetic dataset: 150 invented institutions in five types, about 80,000 student-term enrollments across twelve fiscal-quarter terms, four invented benefit "chapters" modeled loosely on the kinds of programs that exist, tuition and housing payments, completion and persistence outcomes, and remaining entitlement. A medallion pipeline produces three gold tables, a Direct Lake model carries four DAX measures, and a Data Agent answers plain-English questions.

The story the data tells:

1. **Online keeps growing.** Online enrollment more than triples between the first and last term while the other types grow modestly.
2. **For-profit completes less.** Term completion for for-profit institutions trails public and nonprofit schools, and three weak outlier schools complete far less than any other.
3. **Payments are not uniform.** Private nonprofit institutions carry the highest tuition per student; apprenticeships have no tuition and a declining housing stipend; online housing is paid at a reduced rate.
4. **Fall peaks.** Enrollment is highest in the fall term and lowest in summer.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Education benefits (synthetic) |
| **Window** | FY24 through FY26, 12 fiscal-quarter terms, pinned dates |
| **Volume** | 80,000 student-term enrollments (default), 150 invented institutions |
| **Institution types** | Public, Private Nonprofit, For-Profit, Online, Apprenticeship |
| **Benefit chapters** | Four invented labels: Post-9/11 style, Montgomery style, VR&E style, DEA style |
| **Fabric workloads** | Lakehouse, Spark notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Gold tables** | 3 |

---

## Business Context

An education benefit program is a payment program with an outcome. Each term a student enrolls at an institution, the program pays tuition to the school and a housing allowance to the student, and the student consumes part of a finite entitlement measured in months. Over a few years, the program wants to know:

- **Enrollment** by term, chapter and institution type, to plan payment volume.
- **Payments** split into tuition and housing, by state and fiscal year, to forecast obligations and to see where money lands.
- **Completion**, the share of finished terms that were completed rather than withdrawn.
- **Persistence**, the share of finished terms followed by another term, a leading indicator of whether students stay in school.
- **Entitlement remaining**, which shows how long students can keep going and who may run out.

The demo keeps each student attached to one chapter and one institution. That makes the distinct-student counts additive across term, chapter and institution type, a property that keeps the DAX simple and the totals honest.

---

## Architecture

```mermaid
flowchart LR
    GEN["Python generator<br/>va_gibill (seeded)"] --> PQ["Parquet files<br/>Files/output/va_gibill"]
    PQ --> B["Bronze notebook 64<br/>institutions, enrollments"]
    B --> S["Silver notebook 64<br/>typed, deduped,<br/>total payment"]
    S --> G["Gold notebook 64<br/>enrollment KPIs,<br/>outcomes, state payments"]
    G --> SM["Direct Lake<br/>semantic model"]
    SM --> PBI["Power BI report"]
    G --> DA["Fabric Data Agent<br/>(lakehouse SQL)"]
```

### Medallion Tables

| Layer | Table | Description |
|-------|-------|-------------|
| Bronze | `bronze_va_gibill_institutions` | 150 invented institutions with type and state |
| Bronze | `bronze_va_gibill_enrollments` | One row per student per term: chapter, payments, outcome, persistence, entitlement |
| Silver | `silver_va_gibill_institutions` | Deduplicated, trimmed institutions |
| Silver | `silver_va_gibill_enrollments` | Typed term start, `total_payment`, fiscal year |
| Gold | `gold_va_gibill_enrollment_kpis` | Students, payments, completed and withdrawn terms by term, institution, type and chapter |
| Gold | `gold_va_gibill_institution_outcomes` | One row per institution with completion, persistence and payments |
| Gold | `gold_va_gibill_payments_by_state` | Payments by institution state, fiscal year and institution type |

---

## Implementation in Fabric

### Synthetic data generator

`data_generation/generators/va/gi_bill.py` registers under the key `va_gibill`. Students come from the shared synthetic veteran cohort. The generator builds students first and expands each into consecutive terms, which is what makes persistence and completion internally consistent.

```bash
python data_generation/generate.py --dataset va_gibill --records 80000 --seed 42
```

| Mechanism | How it is generated |
|-----------|---------------------|
| Terms | 12 fiscal-quarter terms starting 2023-10-01, labeled Fall, Winter, Spring and Summer |
| Seasonality | Term weights 1.25 (fall), 0.95, 1.0 and 0.65 (summer) |
| Institution mix | Type shares by student; the online share is boosted from 0.8 to 1.6 across start terms |
| Popularity | A Pareto weight per institution so a few schools are large |
| Completion | Per-type probability of finishing (public 0.82, nonprofit 0.78, for-profit 0.55, online 0.62, apprenticeship 0.88); three weak for-profit schools at 0.30 |
| Payments | Tuition by type with a per-institution cost factor; housing by chapter, halved for online, decaying for apprenticeships |
| Entitlement | A starting balance by chapter minus prior use and three months per term |

A student who withdraws leaves after a shorter stint. The last term of a stayer is marked `In Progress` when it is the final term in the window, and every other final term is `Completed Term` or `Withdrawn`.

### Bronze notebook (`notebooks/bronze/64_va_gibill.py`)

Reads both parquet files with their physical types, casts to the declared schema, checks natural keys for nulls and writes idempotent Delta tables with lineage columns.

### Silver notebook (`notebooks/silver/64_va_gibill_cleansed.py`)

- Deduplicates institutions on `institution_id` and enrollments on `enrollment_id`.
- Parses `term_start` to `DATE`, drops rows with negative payments or entitlement.
- Adds `total_payment = tuition_payment + housing_payment`.
- Adds `fiscal_year` with `year(add_months(term_start, 3))`, the October fiscal start.
- Optimizes with Z-order on `institution_id`.

### Gold notebook (`notebooks/gold/64_va_gibill_kpis.py`)

The enrollment table is joined to institutions once and reused for all three aggregates:

```python
done = col("term_outcome") == "Completed Term"
wd = col("term_outcome") == "Withdrawn"
finished = col("term_outcome") != "In Progress"
```

Completion in the institution table is completed terms over completed plus withdrawn terms, so in-progress terms never count against a school. Persistence uses the same finished-term base. `completion_rank` ranks institutions by completion rate. The state table sums tuition and housing by the institution's state, fiscal year and type. Every gold row carries `data_label = 'SYNTHETIC'`.

### Gold table reference

| Table | Grain | Important columns |
|-------|-------|-------------------|
| `gold_va_gibill_enrollment_kpis` | term by institution by chapter | `term_start`, `term_label`, `fiscal_year`, `institution_id`, `institution_type`, `benefit_chapter`, `enrolled_students`, `total_payments`, `tuition_total`, `housing_total`, `completed_terms`, `withdrawn_terms`, `persisted_students`, `persistence_eligible` |
| `gold_va_gibill_institution_outcomes` | institution | `institution_name`, `institution_type`, `state`, `enrolled_students`, `total_payments`, `completion_rate_pct`, `persistence_rate_pct`, `avg_payment_per_student`, `completion_rank` |
| `gold_va_gibill_payments_by_state` | state by fiscal year by type | `students`, `total_payments`, `tuition_total`, `housing_total`, `avg_payment_per_student` |

### DAX measures

| Measure | Definition |
|---------|-----------|
| Enrolled Students | `SUM(enrolled_students)`, additive because each student has one chapter and institution |
| Total Payments | `SUM(total_payments)` |
| Completion Rate | `DIVIDE(SUM(completed_terms), SUM(completed_terms) + SUM(withdrawn_terms))` |
| Avg Payment per Student | `DIVIDE(SUM(total_payments), SUM(enrolled_students))` |

One relationship connects the enrollment KPIs to the institution outcomes on `institution_id`, so a slicer on institution name filters the term-level trend.

---

## Power BI Visualizations

The report is a hand-designed, multi-page story built from the `report:` block in the use case manifest (VA theme; the render engine adds the page header and footer).

| Page | Visuals | What it shows |
|------|---------|---------------|
| Overview: "Spring FY26 was the peak term: 8,731 enrollments and $109.2M paid" | KPI row (Enrolled Students, Total Payments, Completion Rate, Avg Payment per Student); combo of enrollments (columns) and Completion Rate (line) by term; filled map of payments by state; donut of payments by benefit chapter; column of Completion Rate by institution type; bar of the ten states with the most payments | Program headline and the term-by-term rhythm |
| Why: "The lowest completion rates sit in the for-profit sector" | Scatter of Avg Payment per Student against Completion Rate by institution (size Enrolled Students, color institution type); decomposition tree of Total Payments by benefit chapter, institution type and state; small-multiple enrollment lines by institution type; ribbon of payments by institution type | Weak, expensive outliers and where the dollars go |
| Worklist | Institution type, fiscal year and state slicers; institution table with data bars on Total Payments and color scale on Completion Rate; matrix by institution type and fiscal year | Lowest completers first |

"Enrolled Students" counts student-term enrollments across 12 terms, not unique students; Avg Payment per Student is per student-term.

---

## Data Agent Sample Questions

| Question | What the agent should do |
|----------|--------------------------|
| How many students were enrolled each term and what was paid out? | Sum students and payments by `term_start` |
| What is the completion rate and average payment per student by institution type? | Weighted completion from completed and withdrawn terms |
| Which 10 institutions have the lowest completion rates among those with at least 10 students? | Filter and order the outcomes table |
| Which states received the most tuition and housing payments in the latest fiscal year? | Group the state table for FY26 |
| How does enrolled student count differ by benefit chapter? | Group the KPI table by `benefit_chapter` |

Example SQL for the second question:

```sql
SELECT institution_type,
       SUM(completed_terms) * 100.0 / NULLIF(SUM(completed_terms) + SUM(withdrawn_terms), 0) AS completion_rate_pct,
       SUM(total_payments) / NULLIF(SUM(enrolled_students), 0) AS avg_payment_per_student
FROM gold_va_gibill_enrollment_kpis
GROUP BY institution_type
ORDER BY completion_rate_pct DESC
```

---

## Demo Script (10 minutes)

1. **Frame it (1 min).** Say plainly that every school, student and payment is synthetic.
2. **Show growth (2 min).** Stacked column by institution type: online growth and the fall peaks.
3. **Show outcomes (3 min).** Completion by type, then the scatter to find expensive, low-completion schools.
4. **Follow the money (2 min).** The state map and the tuition versus housing split.
5. **Ask the agent (2 min).** Ask for the ten lowest-completion institutions with at least 10 students.

---

## Program Background (Public Sources)

This section gives general public context only. It is never used as data in this demo and makes no statement about any real school.

The U.S. Department of Veterans Affairs publicly describes its education benefit programs as support for tuition, housing and books for eligible service members, veterans and some family members, administered under several statutory programs with different eligibility rules and entitlement periods. Public VA materials describe a comparison tool that lets prospective students look at institutions, and public reporting by oversight bodies has examined school oversight, approval and outcomes. The names "Post-9/11", "Montgomery", "VR&E" and "DEA" in this demo are used only as descriptive style labels for four invented chapters; the amounts, rules and shares in the synthetic data do not reproduce any real program. Readers who want facts about the real programs should use official VA, Government Accountability Office and VA Office of Inspector General publications.

---

## Related Documentation

- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): layer contracts used by the three notebooks
- [Star Schema Data Modeling](../../best-practices/data-modeling-star-schema.md): grain and additivity choices
- [Direct Lake](../../features/direct-lake.md): the semantic model connectivity mode
- [Data Agents](../../features/data-agents.md): grounding and few-shot design for the agent
- [Testing Strategies](../../best-practices/testing-strategies.md): how the generator and contracts are tested
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
- [VA Mission Showcase index](index.md)
