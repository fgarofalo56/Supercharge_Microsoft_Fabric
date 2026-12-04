---
hero: assets/heroes/industries.svg
hero_alt: Improper payment analytics for a federal benefits and healthcare organization
type: feature
---
# Improper Payment Analytics (VA Mission Showcase Long Tail)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. The payments, payee references, programs, reviews and error findings in this demo are generated and invented. This is illustrative analytics on synthetic payments: nothing here is an audit finding, an accusation, or a statement about any real payment, payee, program or office.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy va-oig-improper-payments
    python -m scripts.demo_deploy validate va-oig-improper-payments
    python -m scripts.demo_deploy local-run va-oig-improper-payments
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `VA - Enterprise`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks (NN 88), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_oig_error_rates`, `gold_va_oig_error_types` and `gold_va_oig_risk_bands`, a report, and a published Data Agent.

## Executive Summary

Organizations that pay out benefits and vendor invoices at scale cannot inspect every payment. They review a sample, measure how often a reviewed payment turns out to be improper, and use that rate to estimate the problem and to decide where to look next. The analytics question is therefore two questions: how big is the error rate and what kinds of errors drive it, and does our risk scoring send reviewers to the right places.

This showcase builds that picture on Microsoft Fabric with a fully synthetic dataset: about 120,000 invented payments across five programs over 36 months, a synthetic risk score on each, and a review table covering roughly a third of the payments with an outcome and an error amount. A medallion pipeline produces three gold tables, a Direct Lake model carries four DAX measures, and a Data Agent answers plain-English questions.

The story the data tells:

1. **Risk scoring works.** High-score payments are improper roughly ten times as often as low-score payments, so reviewing the high band first finds more errors per review.
2. **Programs differ.** Community care claim payments have the highest improper rate and the pension program the lowest.
3. **A duplicate-payment cluster.** Duplicate payments concentrate in one three-month window, the kind of pattern a system change leaves behind.
4. **Coverage is risk-weighted.** Review coverage is highest for the high band, so the raw improper rate overstates the population rate unless you read it by band.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Improper-payment review analytics (synthetic) |
| **Window** | FY24 through FY26, 36 months, pinned dates |
| **Volume** | 120,000 payments (default), about a third reviewed |
| **Programs** | Five invented program labels |
| **Error types** | Duplicate payment, overpayment, underpayment, missing documentation, ineligible recipient |
| **Fabric workloads** | Lakehouse, Spark notebooks, pipeline, Direct Lake semantic model, Power BI, Data Agent |
| **Gold tables** | 3 |

---

## Business Context

An integrity or oversight team works with three ingredients: the payment population, a review process and a way to prioritize. Over a year it wants to know:

- **Improper payment rate**, improper reviewed payments over reviewed payments, overall and by program, quarter and state.
- **Improper dollars**, because a small number of large errors can matter more than many small ones.
- **Error types**, to see whether the problem is duplicates, documentation or eligibility, since each has a different fix.
- **Risk-band calibration**, whether the score concentrates errors, and how many reviews a band consumes.

The demo uses opaque payee references and never names a person or organization. A risk band is a prompt for human review, never a conclusion.

---

## Architecture

```mermaid
flowchart LR
    GEN["Python generator<br/>va_oig (seeded)"] --> PQ["Parquet files<br/>Files/output/va_oig"]
    PQ --> B["Bronze notebook 88<br/>payments, reviews"]
    B --> S["Silver notebook 88<br/>typed dates, fiscal quarter,<br/>validated flags"]
    S --> G["Gold notebook 88<br/>error rates, error types,<br/>risk bands"]
    G --> SM["Direct Lake<br/>semantic model"]
    SM --> PBI["Power BI report"]
    G --> DA["Fabric Data Agent<br/>(lakehouse SQL)"]
```

### Medallion Tables

| Layer | Table | Description |
|-------|-------|-------------|
| Bronze | `bronze_va_oig_payments` | One row per payment: opaque payee reference, program, type, date, amount, risk score and band |
| Bronze | `bronze_va_oig_reviews` | One row per reviewed payment: method, error type, improper flag, error amount |
| Silver | `silver_va_oig_payments` | Typed date, fiscal year and fiscal quarter start |
| Silver | `silver_va_oig_reviews` | Typed date, validated 0/1 improper flag, non-negative error amount |
| Gold | `gold_va_oig_error_rates` | Payments, reviewed and improper counts and dollars by quarter, program and state |
| Gold | `gold_va_oig_error_types` | Improper payments and dollars by fiscal year, program and error type |
| Gold | `gold_va_oig_risk_bands` | Review coverage and improper rate by risk band and program |

---

## Implementation in Fabric

### Synthetic data generator

`data_generation/generators/va/oig_improper_payments.py` registers under the key `va_oig`. The risk score is generated first, and review outcomes depend on it, which makes the risk-band story internally consistent.

```bash
python data_generation/generate.py --dataset va_oig --records 120000 --seed 42
```

| Mechanism | How it is generated |
|-----------|---------------------|
| Payments | A lognormal amount around a program mean; types recurring, one-time and retroactive |
| Risk score | A skewed base plus bumps for large amounts, retroactive payments, community care and the duplicate window |
| Bands | Low below 35, Medium 35 to 60, High 60 and above |
| Review selection | 20% of Low, 38% of Medium and 70% of High payments are reviewed |
| Improper rate | A program base rate (2.5% to 11%) multiplied by 0.45, 1.4 or 3.2 by band |
| Duplicates | In months 15 to 17, 45% of improper payments are relabeled as duplicates |
| Error amount | The whole payment for duplicates, missing documentation and ineligible; a fraction for over- and underpayments |

An error amount never exceeds the payment it describes, which the unit tests assert.

### Bronze notebook (`notebooks/bronze/88_va_oig.py`)

Reads both parquet files with their physical types, casts to the declared schema, checks natural keys and writes idempotent Delta tables.

### Silver notebook (`notebooks/silver/88_va_oig_cleansed.py`)

- Deduplicates payments on `payment_id` and reviews on `review_id`.
- Parses dates, drops negative amounts, and keeps only 0/1 improper flags.
- Adds the fiscal year and the fiscal quarter start (`add_months(trunc(add_months(date, 3), 'quarter'), -3)`).

### Gold notebook (`notebooks/gold/88_va_oig_kpis.py`)

Payments are left-joined to reviews so unreviewed payments still count in totals:

```python
j = pay.join(rev, "payment_id", "left")
reviewed = col("review_id").isNotNull()
improper = col("is_improper") == 1
```

Rates divide improper payments by reviewed payments, never by all payments. The risk-band table reports both `improper_pct` and `review_coverage_pct` so the sampling design is visible. Every gold row carries `data_label = 'SYNTHETIC'`.

### Gold table reference

| Table | Grain | Important columns |
|-------|-------|-------------------|
| `gold_va_oig_error_rates` | quarter by program by state | `quarter_start`, `fiscal_year`, `program`, `state`, `payments`, `payments_reviewed`, `improper_payments`, `dollars_reviewed`, `improper_dollars` |
| `gold_va_oig_error_types` | fiscal year by program by error type | `improper_payments`, `error_dollars`, `avg_error_amount` |
| `gold_va_oig_risk_bands` | risk band by program | `payments`, `payments_reviewed`, `improper_payments`, `improper_pct`, `review_coverage_pct`, `error_dollars` |

### DAX measures

| Measure | Definition |
|---------|-----------|
| Payments Reviewed | `SUM(payments_reviewed)` |
| Improper Payment Rate | `DIVIDE(SUM(improper_payments), SUM(payments_reviewed))` |
| Improper Dollars | `SUM(improper_dollars)` |
| Improper Dollar Rate | `DIVIDE(SUM(improper_dollars), SUM(dollars_reviewed))` |

---

## Power BI Visualizations

| Visual | Fields | Insight |
|--------|--------|---------|
| Card row | Payments Reviewed, Improper Payment Rate, Improper Dollars, Improper Dollar Rate | Headline |
| Clustered bar | `program` by Improper Payment Rate | Program differences |
| Column | `quarter_start`, Improper Dollars | The duplicate-payment window |
| Stacked bar | `error_type` by error dollars | What drives the problem |
| Table | Risk bands with improper rate and coverage | Does the score work |

---

## Data Agent Sample Questions

| Question | What the agent should do |
|----------|--------------------------|
| What is the improper payment rate by program? | Improper over reviewed, by program |
| Which error types account for the most improper dollars? | Group the error-types table |
| Does the risk band concentrate improper payments? | Compare improper rate and coverage by band |
| How did improper payments and dollars trend by quarter? | Group the rates table by quarter |
| Which 10 states have the highest improper rate for community care claims? | Filter the program and require a minimum number of reviews |

Example SQL for the third question:

```sql
SELECT risk_band,
       SUM(improper_payments) * 100.0 / NULLIF(SUM(payments_reviewed), 0) AS improper_rate_pct,
       SUM(payments_reviewed) * 100.0 / NULLIF(SUM(payments), 0) AS review_coverage_pct
FROM gold_va_oig_risk_bands
GROUP BY risk_band
ORDER BY improper_rate_pct DESC
```

---

## Demo Script (10 minutes)

1. **Frame it (1 min).** Say that every payment, payee and finding is synthetic and that this is illustrative analytics, not an audit.
2. **Show the rate (2 min).** Improper payment rate by program.
3. **Show the drivers (2 min).** Error types and the duplicate-payment window.
4. **Show the score (3 min).** Risk bands: improper rate versus review coverage.
5. **Ask the agent (2 min).** Ask for the states with the highest community-care improper rate.

---

## Program Background (Public Sources)

This section gives general public context only. It is never used as data in this demo and makes no statement about any real program or payee.

Federal agencies publicly report estimated improper-payment rates for their programs, and oversight bodies publish guidance on how to sample payments, estimate error rates and prioritize reviews. The VA Office of Inspector General publishes audits and reviews of VA programs. The programs, rates, risk scores and error mix in this demo are invented to illustrate the analysis and do not reproduce any real figure or finding. Readers who want facts should use official VA, Government Accountability Office, Office of Management and Budget and VA Office of Inspector General publications.

---

## Related Documentation

- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): layer contracts used by the three notebooks
- [Star Schema Data Modeling](../../best-practices/data-modeling-star-schema.md): grain and additivity choices
- [Direct Lake](../../features/direct-lake.md): the semantic model connectivity mode
- [Data Agents](../../features/data-agents.md): grounding and few-shot design for the agent
- [Testing Strategies](../../best-practices/testing-strategies.md): how the generator and contracts are tested
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
- [VA Mission Showcase index](index.md)
