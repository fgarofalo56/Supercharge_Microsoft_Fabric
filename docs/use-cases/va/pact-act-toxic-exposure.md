---
hero: assets/heroes/healthcare.svg
hero_alt: PACT Act toxic exposure screening analytics for a federal health system
type: feature
---
# PACT Act Toxic Exposure Screening (VA Mission Showcase Flagship)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. No real veterans, screenings, claims, facilities, or outcomes are represented, and nothing in this demo should be read as a statement about real screening results, real exposure rates, or real claim decisions.

!!! example "Deploy this demo"
    ```bash
    # Generate the synthetic data locally (no network, deterministic)
    FABRIC_POC_HASH_SALT=local python data_generation/generate.py --dataset va_pact --records 20000

    # Run the bronze -> silver -> gold notebooks in a local Spark + Delta container (Docker)
    FABRIC_POC_HASH_SALT=local python -m scripts.demo_deploy local-run va-pact-act-toxic-exposure --rerun

    # Deploy to Fabric
    az login
    python -m scripts.demo_deploy deploy va-pact-act-toxic-exposure
    python -m scripts.demo_deploy validate va-pact-act-toxic-exposure
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `VA - Health Programs`, `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (67), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_pact_screening_kpis`, `gold_va_pact_exposure_by_era` and `gold_va_pact_claim_linkage`, a report, and a published Data Agent.

## Executive Summary

When a large health system screens every enrolled patient for military toxic exposure, three questions decide whether the program is working. First, is screening actually happening, and where? Second, when a screen is positive, does the patient receive the follow-up that the screen is supposed to trigger? Third, does that follow-up connect to the benefits the patient may be entitled to, or does a positive screen end in a note that nobody acts on?

This showcase answers those questions end to end on Microsoft Fabric using only synthetic data. A seeded generator produces a screening stream across three fiscal years, FY24 through FY26, for a fictional network of 170 facilities in 18 networks. Notebooks refine it through a medallion lakehouse. A Direct Lake semantic model and a Power BI report put screening volume, positive-screen rates, follow-up completion and claim outcomes in front of an operations leader. A Fabric Data Agent answers plain-language questions over the same gold tables.

The data tells a deliberate story so the demo has something to find:

1. **Screening volume ramps up.** Volume rises across FY24 to FY26, as a new program does once clinics have workflows in place.
2. **Exposure follows service era.** Post-9/11 veterans screen positive mostly for burn pits and airborne hazards. Vietnam-era veterans screen positive mostly for herbicide exposure. Gulf War-era veterans show Gulf War illness and contaminated-water exposure. Korea-era and peacetime veterans screen positive far less often, and mostly for radiation.
3. **Follow-up is the lever.** Follow-up completion among positive screens improves from roughly 50% to 80% over the window, and veterans who complete follow-up file related claims at roughly three times the rate of those who do not.
4. **Grant rates differ by exposure.** Claims linked to a completed follow-up are granted more often than claims that were filed without one, which is the "so what" of closing the follow-up gap.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Health programs: toxic exposure screening and presumptive-condition claims |
| **Scale** | 20,000 synthetic screenings by default, about 3,500 linked claims, 170 synthetic facilities in 18 networks |
| **Window** | FY24 to FY26 (2023-10-01 to 2026-09-30), pinned; the generator never reads the system clock |
| **Fabric items** | Lakehouse medallion, Direct Lake model, Power BI report, Data Agent |
| **Gold tables** | `gold_va_pact_screening_kpis`, `gold_va_pact_exposure_by_era`, `gold_va_pact_claim_linkage` |
| **Notebooks** | `67_va_pact_screenings` (bronze), `67_va_pact_cleansed` (silver), `67_va_pact_kpis` (gold) |

## Business Context

A toxic exposure screening is a short structured conversation: where did you serve, and were you near burn pits, herbicides, radiation, contaminated water, or other recognised hazards? A positive screen is a prompt for clinical follow-up, and it can also be the first step in a benefits conversation. The operational challenge is that the value sits at the end of a chain of hand-offs, and every hand-off can leak:

- A clinic that screens fewer patients than its panel size predicts is invisible unless someone measures screening volume by facility and month.
- A positive screen without a documented follow-up is a clinical risk and a missed opportunity, and the leakage tends to be uneven across sites.
- A patient who screens positive but never files a claim may not know what a screen means for benefits, which is a communications problem rather than a clinical one.
- Claim outcomes vary by exposure type and by how complete the supporting follow-up was.

Leadership wants one place to see all four, sliced by facility, network, service era, exposure type and fiscal year, without waiting for a quarterly slide deck.

## Architecture

```mermaid
flowchart LR
    G[Seeded generator<br/>generate.py --dataset va_pact] -->|parquet| U[Files/output/va_pact]
    U --> B[Bronze<br/>67_va_pact_screenings]
    B --> S[Silver<br/>67_va_pact_cleansed]
    S --> Au[Gold<br/>67_va_pact_kpis]
    Au --> M[Direct Lake<br/>semantic model]
    M --> R[Power BI report]
    M --> A[Fabric Data Agent]
    Au --> A
```

### Medallion tables

| Layer | Table | Description |
|-------|-------|-------------|
| Bronze | `bronze_va_pact_facilities` | Synthetic facility dimension (own prefixed copy of the shared dimension) |
| Bronze | `bronze_va_pact_screenings` | One row per screening: era, exposure type, positive flag, follow-up flag and days |
| Bronze | `bronze_va_pact_claims` | Presumptive-condition claims linked to a screening, with decision and days to decision |
| Silver | `silver_va_pact_facilities` | Trimmed, de-duplicated facilities |
| Silver | `silver_va_pact_screenings` | Typed dates, `screening_month`, federal `fiscal_year`, validated durations |
| Silver | `silver_va_pact_claims` | Typed claim and decision dates |
| Gold | `gold_va_pact_screening_kpis` | Screenings, positives and follow-up per facility and month |
| Gold | `gold_va_pact_exposure_by_era` | Positive-screen rate and follow-up by service era and exposure type |
| Gold | `gold_va_pact_claim_linkage` | Claims filed, granted, denied and pending for screened-positive veterans |

## Synthetic Data Model

The generator in `data_generation/generators/va/pact_act.py` follows the shared VA module contract. It uses the shared synthetic dimensions in `_dims.py` (fictional facility names built from syllable lists, never a real facility list) and emits its own prefixed copy of the facility dimension so each use case stays self-contained.

Each screening picks a service era from the shared veteran cohort. The era sets the chance of a positive screen and the mix of exposure types when positive. Follow-up completion is drawn per positive screen with a probability that rises across the window, and follow-up duration shortens as processes mature. A claim is then drawn per screening with a higher chance after completed follow-up and a small chance after a negative screen, which models claims that arise from other exposures. Decisions use exposure-specific grant probabilities, a lift for claims with completed follow-up, and a pending state for claims whose decision date falls after the end of the window.

The exposure labels are intentionally generic: burn pits and airborne hazards, herbicide (Agent Orange-style), radiation, Gulf War illness, and contaminated water. Presumptive-condition categories are generic too, such as "Chronic sinusitis" or "Ischemic heart disease". The demo makes no claim about which conditions any law recognises.

Determinism is a requirement, not a nicety. A fixed seed always yields the same files, which is what lets the tests assert the story: Post-9/11 screens are dominated by airborne hazards, Vietnam-era screens by herbicide, and follow-up lifts the claim filing rate.

## Implementation in Fabric

### Step 1: Bronze

The bronze notebook reads each parquet file from `Files/output/va_pact/`, casts it to a declared schema, counts null keys, stamps lineage columns (`_bronze_ingested_at`, `_bronze_source_file`, `_bronze_batch_id`, `_bronze_load_date`), and writes a Delta table with `overwrite` and `overwriteSchema`, so a rerun is idempotent. Dates stay as strings in bronze, on purpose: bronze mirrors the source and silver owns typing.

### Step 2: Silver

Silver de-duplicates on natural keys using the latest ingestion, parses dates, derives `screening_month` and the federal `fiscal_year` (October starts the year, so a September 2026 screening is `FY26` and an October 2026 one would be `FY27`), and drops rows with negative durations. The helper `optimize_table` compacts the largest tables and never fails the pipeline.

### Step 3: Gold

Gold builds three tables, each with `data_label = 'SYNTHETIC'`:

```python
# Screening KPIs: one row per facility and month
df_kpis = (
    scr.groupBy("facility_id", "screening_month", "fiscal_year")
    .agg(F.count("*").alias("screenings"),
         F.sum(F.col("screen_positive").cast("int")).alias("positive_screens"),
         F.sum(F.col("followup_completed").cast("int")).alias("followups_completed"))
)
```

`gold_va_pact_exposure_by_era` carries `era_screenings`, the total screenings for the era, on every exposure row so that `positive_screens / era_screenings` gives the share of an era that screened positive for that exposure. When you aggregate across exposure types, take `MAX(era_screenings)`, not the sum, because the denominator repeats. `gold_va_pact_claim_linkage` joins claims back to screenings and splits by whether follow-up was completed, which is the table behind the "follow-up pays off" slide.

### Step 4: Semantic model

The model reads the three gold tables with Direct Lake. Measures use the explicit "(Synthetic)" suffix so a report can never be mistaken for real data:

| Measure | Definition |
|---------|------------|
| Screenings (Synthetic) | Sum of `screenings` |
| Positive Screen Rate (Synthetic) | Positive screens divided by screenings |
| Follow-up Completion Rate (Synthetic) | Follow-ups completed divided by positive screens |
| Claims Filed After Screening (Synthetic) | Sum of `claims_filed` |
| Claim Grant Rate (Synthetic) | Granted divided by granted plus denied (pending excluded) |
| Positive Screens by Exposure (Synthetic) | Sum of positive screens on the era table |

### Step 5: Verify

```bash
FABRIC_POC_HASH_SALT=local PYTHONPATH=. python -m scripts.demo_deploy local-run va-pact-act-toxic-exposure --rerun
PYTHONPATH=. uv run pytest validation/unit_tests/va/test_pact_act.py -q
```

`local-run` executes all three notebooks in a Docker Spark + Delta container, then reruns them and compares gold row counts, so a non-idempotent write fails the check.

## Power BI Visualizations

The report is a hand-designed, multi-page story built from the `report:` block in the use case manifest (VA theme; the render engine adds the page header and footer).

| Page | Visuals | What it shows |
|------|---------|---------------|
| Overview: "Post-9/11 veterans screen positive most often: 46.3%" | KPI row (Screenings, Positive Screen Rate, Follow-up Completion Rate, Claim Grant Rate); bar of positive-screen rate by service era; filled map of positive-screen rate by state; gauge of follow-up completion; line of screenings by month | The program at a glance and the era contrast |
| Exposures: "Burn pits and airborne hazards drive Post-9/11 positive screens" | Decomposition tree of positive screens by era and exposure type; era-by-exposure matrix with a color scale; treemap of positive screens by exposure type; bar of follow-up completion by exposure type | Which exposures produce positives |
| Claims | KPI row (claims filed, granted, denied, pending); stacked column of claim outcomes by exposure type; bar of grant rate by exposure type; column of filing rate by follow-up status; line of claims filed by fiscal year | From screening to claim |
| Worklist | State and fiscal year slicers; facility table with data bars on Screenings and color scale on follow-up completion; matrix of follow-up completion by network and fiscal year | Facility follow-up list |

The era positive-screen rate is a dedicated measure that counts each service era's total screenings once.


## Data Agent Sample Questions

The Data Agent is grounded on the gold tables and carries few-shot examples for the first five questions below. Its instructions repeat the disclaimer and tell it to refuse medical or eligibility advice.

1. What is the positive-screen rate for each service era?
2. Which exposure types drive positive screens for Post-9/11 veterans?
3. Which 10 facilities have the highest positive-screen rate?
4. How has the follow-up completion rate changed by fiscal year?
5. Do screened veterans who completed follow-up file and win more claims?
6. Which networks have the lowest follow-up completion? (try this one live)
7. What is the average number of days to a claim decision for burn pit and airborne hazard claims?

An example of the SQL the agent runs for question 5:

```sql
SELECT followup_completed, SUM(positive_screens) AS positive_screens, SUM(claims_filed) AS claims_filed,
       SUM(claims_filed) * 100.0 / SUM(positive_screens) AS filing_rate_pct
FROM gold_va_pact_claim_linkage GROUP BY followup_completed
```

## Demo Script (10 minutes)

1. **Frame (1 min).** Show the warning banner, then the architecture diagram. State that every number is synthetic.
2. **Volume and positives (2 min).** Open the report. Show the screening ramp across FY24 to FY26 and the positive-screen rate by state.
3. **Era and exposure (2 min).** Show the stacked bar. Call out that the pattern follows service era by construction, and that the generator's tests assert it.
4. **Follow-up gap (2 min).** Show follow-up completion over time, then the matrix of follow-up versus claim filing rate.
5. **Ask the agent (2 min).** Ask question 1 and then question 5 in plain language. Open the generated SQL.
6. **Close (1 min).** Show `local-run` output proving the notebooks are idempotent, and point to the tests.

## Cost and Operations Notes

The default dataset is small: 20,000 screenings and a few thousand claims. It runs comfortably on a trial or small F-SKU capacity, and local-run needs only Docker. The generator is capped at 500,000 records per dataset by the registry contract, and the manifest requests 20,000. Because gold writes use full overwrite with `overwriteSchema`, reruns never duplicate rows. The deploy toolkit reports the capacity it needs and can pause it after the demo.

For production-shaped work, replace the generator with a governed ingestion path and add row-level and object-level security. See [Identity and RBAC Patterns](../../best-practices/identity-rbac-patterns.md). Nothing in this showcase demonstrates a production control.

## Program Background (Public Sources)

This section gives public context only. It is not data, and none of it appears in the generated datasets.

The Sergeant First Class Heath Robinson Honoring our Promise to Address Comprehensive Toxics Act, known as the PACT Act, became law in 2022. The U.S. Department of Veterans Affairs describes it publicly as expanding health care and benefits eligibility for veterans exposed to burn pits and other toxins, including adding presumptive conditions related to exposures such as airborne hazards, herbicides, and radiation. The Department has described a toxic exposure screening that is offered to veterans enrolled in VA health care, and has published guidance on how a positive screen can lead to clinical follow-up and how veterans can apply for benefits. Readers who want authoritative eligibility rules, condition lists, dates, and statistics should consult the official VA website and the published statute and regulations, not this synthetic demo.

## Related Documentation

- [Data Agents](../../features/data-agents.md): publishing a Fabric Data Agent over gold tables
- [Direct Lake](../../features/direct-lake.md): how the semantic model reads the gold Delta tables
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver and gold design rules
- [Identity and RBAC Patterns](../../best-practices/identity-rbac-patterns.md): access control for health data
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
