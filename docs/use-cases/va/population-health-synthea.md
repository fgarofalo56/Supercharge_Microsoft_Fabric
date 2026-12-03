---
hero: assets/heroes/healthcare.svg
hero_alt: Population health analytics over Synthea synthetic patients
type: feature
---
# Population Health on Synthea (VA Mission Showcase Flagship)

!!! warning "Synthetic demo"
    Demo built with synthetic data. Not an official U.S. Department of Veterans Affairs system and not endorsed by VA.

    All data is synthetic. Synthea is an open-source synthetic patient generator, so no real patient, encounter, diagnosis, or medication is represented. Nothing in this demo should be read as a statement about the health of any real population or the performance of any real facility.

!!! example "Deploy this demo"
    ```bash
    # Option A: use the small committed fixture (about 40 synthetic patients; works offline)
    FABRIC_POC_HASH_SALT=local python data_generation/generate.py --dataset va_pophealth

    # Option B: generate 2,000 Synthea patients first, then point the converter at the CSV folder
    java -jar synthea-with-dependencies.jar -s 42 -p 2000 --exporter.csv.export=true
    export SYNTHEA_CSV_DIR=./output/csv
    FABRIC_POC_HASH_SALT=local python data_generation/generate.py --dataset va_pophealth --records 2000

    # Run the notebooks in a local Spark + Delta container (Docker), then deploy
    FABRIC_POC_HASH_SALT=local python -m scripts.demo_deploy local-run va-population-health-synthea --rerun
    az login
    python -m scripts.demo_deploy deploy va-population-health-synthea
    python -m scripts.demo_deploy validate va-population-health-synthea
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), Docker for `local-run`, and (option B only) Java and the Synthea release jar.

    **Creates:** workspace `VA - Health Programs`, `lh_bronze`/`lh_silver`/`lh_gold`, three notebooks (69), a bronze-silver-gold pipeline, a Direct Lake model over `gold_va_pophealth_chronic_prevalence`, `gold_va_pophealth_care_gaps` and `gold_va_pophealth_utilization`, a report, and a published Data Agent.

## Executive Summary

Population health asks a different question from operations dashboards: not "how many appointments did we run?" but "of the people we are responsible for, who has a chronic condition, and who has fallen out of regular care?" The answers drive outreach lists, panel management and capacity planning.

The usual obstacle to demonstrating that analysis is data. Real patient records cannot be shared, and hand-built toy tables look nothing like a medical record. This showcase uses Synthea, an open-source generator that simulates whole synthetic lives and exports realistic CSV files of patients, conditions, encounters, medications and observations (lab results). A converter turns those files into bronze tables, maps each synthetic patient to a fictional facility, and notebooks build gold tables for chronic-condition prevalence, care gaps and utilisation. A Direct Lake model, a Power BI report and a Fabric Data Agent sit on top.

What the audience sees:

1. **Prevalence by condition, age and gender.** Diabetes, hypertension, COPD, depression and post-traumatic stress, matched from SNOMED description text, shown by age band.
2. **Care gaps.** Living patients with a chronic condition and no encounter in the 12 months before the end of the data window, plus a diabetes-specific HbA1c testing gap (living diabetic patients with no HbA1c result in the same 12 months). This is the actionable list: who should a care team call?
3. **Utilisation.** Encounters, patients and cost by encounter class (ambulatory, wellness, emergency, inpatient, urgent care, outpatient) per network and fiscal year.
4. **Provenance you can defend.** No real patient data is involved, direct identifiers are dropped at conversion, and the results are reproducible from a seed.

| Attribute | Detail |
|-----------|--------|
| **Domain** | Health programs: population health and care-gap analytics |
| **Source** | Synthea CSV output (`patients`, `conditions`, `encounters`, `medications`); committed fixture when `SYNTHEA_CSV_DIR` is unset |
| **Scale** | 2,000 patients by default (the live run uses a Synthea seed-42 population of that size); the fixture holds about 40 |
| **Window** | Synthea dates are re-anchored so the newest encounter lands on 2026-09-30 (end of FY26) |
| **Fabric items** | Lakehouse medallion, Direct Lake model, Power BI report, Data Agent |
| **Gold tables** | `gold_va_pophealth_chronic_prevalence`, `gold_va_pophealth_care_gaps`, `gold_va_pophealth_utilization` |
| **Notebooks** | `69_va_pophealth_synthea` (bronze), `69_va_pophealth_cleansed` (silver), `69_va_pophealth_kpis` (gold) |

## Business Context

A care team managing a panel of patients needs three lists that a transactional record system does not produce on its own:

- **Who has the condition?** Prevalence by age and gender sizes the program and shows whether the panel is ageing into higher risk.
- **Who has gone quiet?** A patient with diabetes who has had no encounter in a year is at risk of avoidable complications, and is the natural target for outreach.
- **Where does the care happen?** A heavy emergency and inpatient share relative to ambulatory and wellness visits suggests care is being delivered at the wrong level.

The lakehouse makes those lists reproducible. The same SQL that powers a report also powers the agent, so the executive view and the care-team view cannot drift apart.

## Architecture

```mermaid
flowchart LR
    SY[Synthea<br/>synthetic patient generator] -->|output/csv| C[Converter<br/>population_health.py]
    FX[Committed fixture<br/>about 40 patients] -.->|when SYNTHEA_CSV_DIR unset| C
    C -->|parquet| U[Files/output/va_pophealth]
    U --> B[Bronze<br/>69_va_pophealth_synthea]
    B --> S[Silver<br/>69_va_pophealth_cleansed]
    S --> Au[Gold<br/>69_va_pophealth_kpis]
    Au --> M[Direct Lake<br/>semantic model]
    M --> R[Power BI report]
    M --> A[Fabric Data Agent]
```

### Medallion tables

| Layer | Table | Description |
|-------|-------|-------------|
| Bronze | `bronze_va_pophealth_facilities` | Synthetic facility dimension (own prefixed copy) |
| Bronze | `bronze_va_pophealth_patients` | Synthetic id, birth and death dates, gender, race, ethnicity, marital status, state, mapped facility |
| Bronze | `bronze_va_pophealth_conditions` | Condition code and SNOMED description per patient |
| Bronze | `bronze_va_pophealth_encounters` | Encounter class, dates, description, claim cost |
| Bronze | `bronze_va_pophealth_medications` | Medication code, description, dispenses, cost |
| Bronze | `bronze_va_pophealth_hba1c` | HbA1c lab results only (LOINC `4548-4`): patient, date, code, value, units |
| Silver | `silver_va_pophealth_conditions` | Typed dates and `condition_group` derived from the description |
| Silver | `silver_va_pophealth_patients`, `_encounters`, `_medications`, `_hba1c`, `_facilities` | Typed, de-duplicated tables |
| Gold | `gold_va_pophealth_chronic_prevalence` | Prevalence by condition group, age band and gender |
| Gold | `gold_va_pophealth_care_gaps` | One row per living patient and condition group, with the gap flag |
| Gold | `gold_va_pophealth_utilization` | Encounters and cost by network, fiscal year and encounter class |

## The Synthea Converter

The converter in `data_generation/generators/va/population_health.py` follows the shared VA module contract and does five things worth explaining.

**Source selection.** It reads `SYNTHEA_CSV_DIR`, a Synthea `output/csv` folder. When the variable is unset it reads a small committed fixture at `validation/unit_tests/va/fixtures/synthea_min/`, laid out with the exact Synthea column headers and built from obviously fake values. That is why `--dataset all` works on a clean checkout with no Java and no download. A missing file raises an error that names the variable.

**Privacy by construction.** The Synthea patient file carries an SSN, driver's licence, passport, name parts, address, ZIP and coordinates. They are all synthetic in Synthea's own output, but the converter still drops every one of them and keeps only a synthetic id, birth and death dates and coarse demographics. A unit test fails if any identifier column name reaches bronze, and the fixture deliberately includes a fake SSN column so the test proves the drop. This is the pattern a real pipeline should follow: minimise at the boundary.

**Date normalisation.** Synthea dates are relative to the day a run was made, so a population generated today would drift out of any pinned window. The converter computes one constant shift so that the newest encounter lands on the last day of FY26, and applies it to every date. Ages and intervals are preserved, nothing reads the system clock, and the output is reproducible. Gold windows are then computed from the maximum encounter date in the data, never from the current date.

**HbA1c extraction.** The real Synthea `observations.csv` has about 1.7 million rows. The converter reads it in chunks with `usecols` and keeps only rows whose code is `4548-4` (HbA1c), so memory stays modest and no other observation reaches bronze.

**Facility mapping and sampling.** Each patient maps to a synthetic facility in the same state, picked deterministically from the shared dimension (any facility when the state has none). The `records` argument caps the number of patients: when the source has more, a seeded sample is kept and the other tables are filtered to match.

## Implementation in Fabric

### Step 1: Bronze

The bronze notebook reads six parquet files from `Files/output/va_pophealth/`, casts to declared schemas, counts null keys, stamps lineage, and writes Delta with `overwrite` and `overwriteSchema`.

### Step 2: Silver

Silver parses dates and tags a `condition_group` from the SNOMED description text. Matching on text rather than on a code list keeps the demo readable and tolerant of Synthea version changes:

```python
desc = F.lower(col("description"))
group = (
    F.when(desc.rlike("diabet") & ~desc.rlike("prediabet"), "Diabetes")
    .when(desc.rlike("hypertension") & ~desc.rlike("pregnan|pulmonary"), "Hypertension")
    .when(desc.rlike("chronic obstructive|emphysema"), "COPD")
    .when(desc.rlike("depress"), "Depression")
    .when(desc.rlike("post.?traumatic|stress disorder"), "PTSD")
)
```

Prediabetes is excluded from Diabetes on purpose, and pregnancy-related and pulmonary hypertension are excluded from Hypertension. A production definition would use a curated value set instead of text matching.

### Step 3: Gold

`gold_va_pophealth_chronic_prevalence` cross-joins five condition groups with the patient base so that a group with zero patients in a band still returns a row with prevalence 0, rather than disappearing. `gold_va_pophealth_care_gaps` anchors on the latest encounter date:

```python
anchor = enc.agg(F.max("start_date").alias("d")).first()["d"]
df_gaps = (
    patients.filter(col("death_date").isNull())
    .join(has_cond, "patient_id")
    .withColumn("has_care_gap", col("encounters_last_12m") == 0)
)
```

Deceased patients are excluded from care gaps, since nobody should call them.

**Why two gaps?** Synthea patients average about 13 encounters a year, so the encounter gap (`has_care_gap`) flags almost nobody (3 of 541 patient-conditions, none of the diabetics, on the 2,000-patient run). The HbA1c testing gap is the meaningful one for diabetes: HbA1c testing at least annually is a common quality measure for diabetes. `has_hba1c_gap` is true only for `Diabetes` rows with zero HbA1c results (`hba1c_tests_last_12m = 0`) in the 12 months to the same anchor date; it is false (never NULL) for every other condition group. `last_hba1c_date` is the latest result, NULL when the patient has none. On the 2,000-patient run it flags 38 of 198 diabetics (19.2%). In SQL the flags are bit columns: filter with `has_hba1c_gap = 1`.

`gold_va_pophealth_utilization` groups encounters by network, fiscal year and class.

### Step 4: Semantic model

| Measure | Definition |
|---------|------------|
| Prevalence (Synthetic) | Patients with the condition divided by patients, sliced by condition group and age |
| Patients With Condition (Synthetic) | Sum of patients with the condition |
| Care Gap Patients (Synthetic) | Rows on the care-gap table where `has_care_gap` is true |
| Care Gap Rate (Synthetic) | Care-gap rows divided by all care-gap rows |
| HbA1c Gap Patients (Synthetic) | Diabetes rows where `has_hba1c_gap` is true |
| HbA1c Gap Rate (Synthetic) | Diabetes rows with an HbA1c gap divided by all Diabetes rows |
| Encounters (Synthetic) | Sum of encounters |
| Total Claim Cost (Synthetic) | Sum of claim cost |

A patient with two conditions appears twice on the care-gap table, one row per condition group, so counts are patient-conditions, not distinct patients. The agent instructions say so.

### Step 5: Verify

```bash
FABRIC_POC_HASH_SALT=local PYTHONPATH=. python -m scripts.demo_deploy local-run va-population-health-synthea --rerun
PYTHONPATH=. uv run pytest validation/unit_tests/va/test_population_health.py -q
```

## Power BI Visualizations

The report is a hand-designed, multi-page story built from the `report:` block in the use case manifest (VA theme; the render engine adds the page header and footer).

| Page | Visuals | What it shows |
|------|---------|---------------|
| Overview: "38 diabetic veterans have no HbA1c test in the last 12 months" | KPI row (Patients With Condition, HbA1c Gap Patients, HbA1c Gap Rate, Encounters); bar of prevalence by condition group; gauge of the HbA1c gap rate (19.2% on the 2,000-patient run); filled map of HbA1c gap patients by state; treemap of encounters by class; combo of encounters and average claim cost by fiscal year | The panel at a glance; the HbA1c gap is the headline |
| Why | Decomposition tree of HbA1c gap patients by state, age band, gender and facility; key influencers on the HbA1c gap flag; matrix of prevalence by condition and age band; column of prevalence by gender | Who is missing HbA1c tests |
| Utilization | Stacked column of encounters by fiscal year and class; bar of the ten networks with the highest claim cost; small-multiple lines of average claim cost by encounter class | Utilization and cost by network |
| Worklist | Condition group, state and HbA1c gap slicers; patient table (last HbA1c date, tests in 12 months, gap flag); KPI row | The outreach worklist (synthetic ids only) |

The report charts the HbA1c gap, not the encounter-based Care Gap Rate by condition: with Synthea's frequent encounters the encounter gap is near zero except tiny groups (for example 1 of 2 Depression patients), which reads as a misleading 50% bar. The encounter-based gap stays in the model and the data agent.

## Data Agent Sample Questions

The Data Agent is grounded on the gold tables, with few-shot examples for the first five questions. Its instructions repeat the disclaimer and tell it not to give medical advice.

1. What is the prevalence of each chronic condition group?
2. How many diabetic patients have a care gap? (answered with the HbA1c testing gap)
3. Which states have the highest care-gap rate across chronic conditions?
4. How does prevalence of hypertension change with age?
5. What is the utilization by encounter class?
6. Among patients with depression, how many have had no encounter in the last year?
7. How much of the claim cost is emergency care?

## Demo Script (10 minutes)

1. **Frame (1 min).** Show the warning and the Synthea sentence: Synthea generates synthetic patients, so there is nothing real to protect, and the converter still behaves as if there were.
2. **Provenance (2 min).** Show the fixture headers beside the bronze columns, and point out that SSN, name and address do not survive.
3. **Prevalence (2 min).** Show prevalence by condition and age band.
4. **Care gaps (2 min).** Show the care-gap rate and the worklist, and explain the 12-month window and the anchor date. Note that the encounter gap is near zero because Synthea patients are seen often, then switch to the HbA1c gap rate for diabetics, the gap that actually shows a worklist.
5. **Ask the agent (2 min).** Ask questions 1 and 2 in plain language.
6. **Close (1 min).** Show local-run idempotency and the tests.

## Cost and Operations Notes

The fixture runs in seconds on a laptop. A 2,000-patient Synthea run is still small for a trial capacity. The converter caps patients with `records`, the registry caps defaults at 500,000, and gold writes are full overwrites with `overwriteSchema`, so reruns are idempotent. A production population-health pipeline would use governed ingestion, curated value sets for conditions, and a proper attribution model for patients and facilities. See [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md).

## Program Background (Public Sources)

This section gives public context only. It is not data and is not used by the converter.

Synthea is an open-source synthetic patient generator, developed by MITRE and the open-source community, that models the medical history of synthetic patients and exports it in formats including FHIR and CSV. Its documentation, source code and releases are published openly. The U.S. Department of Veterans Affairs has described, in public materials, population health management as an approach that uses clinical and administrative data to identify patients who may benefit from outreach, preventive services and chronic-disease management. Readers who want authoritative program information should consult the official VA website and Synthea's public documentation, not this synthetic demo.

## Related Documentation

- [Data Agents](../../features/data-agents.md): publishing a Fabric Data Agent over gold tables
- [Direct Lake](../../features/direct-lake.md): how the semantic model reads the gold Delta tables
- [Medallion Architecture Deep Dive](../../best-practices/medallion-architecture-deep-dive.md): bronze, silver and gold design rules
- [Identity and RBAC Patterns](../../best-practices/identity-rbac-patterns.md): access control for health data
- [Fabric for US Government](../../features/fabric-us-government.md): commercial Fabric considerations for GCC and GCC High
