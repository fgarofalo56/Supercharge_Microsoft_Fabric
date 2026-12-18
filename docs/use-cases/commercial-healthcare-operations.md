---
hero: assets/heroes/healthcare.svg
hero_alt: Commercial healthcare operations on Fabric
type: feature
---
# Commercial Healthcare Operations Analytics

> **Anchor Use Case for Phase 14 Wave 6 — Commercial Industry Verticals**
> Leveraging Microsoft Fabric to optimize hospital operations, claims processing, readmission reduction, and population health management for commercial healthcare delivery systems while maintaining strict HIPAA + HITRUST compliance.

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy commercial-healthcare-operations
    python -m scripts.demo_deploy validate commercial-healthcare-operations
    python -m scripts.demo_deploy local-run commercial-healthcare-operations
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Commercial Healthcare Operations`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_healthcare_kpis`, `gold_healthcare_readmission_risk`, a report, and a published Data Agent. The report has four pages: Overview, Throughput, Why and Worklist.

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## Executive Summary

Commercial healthcare delivery in the United States operates at the intersection of clinical care, regulatory compliance, financial pressure, and operational complexity. A 350-bed regional health system processes more than 30,000 inpatient admissions annually, generates 1.2 million ambulatory encounters, files 2.4 million claims, and manages a 1,400-clinician workforce — while operating on margins frequently below 3%. Hospital systems that fail to optimize operations face catastrophic financial consequences: readmissions alone generate over $2 billion annually in CMS penalties, and operational inefficiencies in supply chain, staffing, and length-of-stay routinely exceed 8% of total expense.

Microsoft Fabric provides the unified analytics platform commercial healthcare needs to bring together the clinical (EHR), administrative (registration, scheduling), revenue cycle (charges, claims, remittance), supply chain (materials, pharmacy), and population (claims, social determinants) data that historically lives in 30+ disconnected systems. This anchor use case demonstrates how a representative commercial health system implements:

- **Real-time hospital operations command center** consolidating ED throughput, inpatient occupancy, OR utilization, and discharge planning into a single executive view that updates every 30 seconds during operating hours
- **CMS readmission risk model** scoring every admitted patient daily, integrating clinical signals, prior-utilization patterns, and social determinants to flag those at high risk for the 30-day all-cause readmission penalty programs (HRRP, BPCI, Medicare Advantage value-based contracts)
- **Claims denial analytics** that detect payer-specific denial patterns, drive proactive remediation, and reduce write-offs that average 6-9% of charges in unmanaged organizations
- **Population health stratification** classifying enrolled lives across rising-risk, chronic, and complex-care cohorts to deploy care management, post-acute partnerships, and hospital-at-home interventions cost-effectively
- **Supply and labor analytics** quantifying clinical supply variation, OR block utilization, and staffing-to-acuity ratios to surface the 5-15% efficiency gains routinely available to data-driven operators

The architecture is built on a HIPAA-compliant medallion lakehouse, with Workspace Identity for service-to-service authentication, customer-managed keys for encryption, OneLake Security with row-level filters for clinical access controls, immutable audit trails for HIPAA Privacy Rule attestation, and a DSAR cascade pattern (per the Wave 5 GDPR/HIPAA right-to-deletion documentation) that handles patient-rights requests across Bronze, Silver, Gold, and downstream consumer surfaces.

---

## Industry Context & Business Problem

### The Operational Reality of Commercial Healthcare

A modern community-based health system runs the most complex enterprise IT environment outside of a global investment bank — and on a fraction of the technology budget. A 350-bed system typically operates:

- 1 EHR (Epic, Cerner/Oracle Health, MEDITECH, or Allscripts) holding 8-15 TB of structured clinical data
- 1 ERP (Workday, Oracle, Infor, PeopleSoft) for finance and HR
- 1 billing/revenue-cycle system (often the EHR's billing module, or a vendor like SSI, Change Healthcare, R1)
- 1 supply chain management platform (Workday, Oracle Cerner, Lawson)
- 1-3 clinical communication systems (Vocera, Epic Secure Chat, Microsoft Teams)
- 5-10 ancillary systems (PACS, lab, pharmacy, dietary, transport, environmental services)
- 10-30 niche clinical applications (cardiology, oncology, ambulatory specialty, behavioral health)
- Real-time monitoring streams from medical devices (telemetry, vital signs, ventilators, infusion pumps)
- External feeds (state HIE, payer eligibility, e-prescribing networks, public health reporting)

These systems were never designed to be analyzed together. Reporting is fragmented across 4-12 BI tools (a mix of third-party BI and reporting platforms, Power BI, native EHR dashboards, and vendor-supplied analytics). Critical decisions — a CFO trying to understand denial trends, a CMO investigating a quality outlier, a CNO planning unit staffing — require pulling data from 4-7 sources, manually reconciling differences, and building one-off Excel models that age out within hours.

### The Five Operational Domains This Use Case Addresses

| Domain | Business Question | Data Sources Joined | Decision Cadence |
|--------|------------------|---------------------|------------------|
| **Throughput & Capacity** | Where will the bottleneck be in 4 hours? | EHR ADT + OR scheduling + ED tracker + telemetry | Continuous (30s-5min) |
| **Quality & Safety** | Which admitted patient is at greatest risk for an avoidable adverse event? | EHR clinical + prior utilization + meds + labs | Daily |
| **Revenue Cycle Integrity** | Where are we losing money to denials and underpayments? | Claims (837/835) + EHR charge capture + payer contracts | Weekly + per-claim |
| **Population Health** | Of our 80,000 attributed lives, who needs care management this month? | Claims + EHR longitudinal + SDOH + risk scores | Monthly |
| **Resource Optimization** | Where is supply spend or labor staffing out of band with peers? | ERP + EHR scheduling + benchmark feeds | Weekly + budget cycle |

### Why Today's Architectures Fail

The status quo in commercial healthcare analytics is some combination of:

1. **EHR-vendor analytics packages** — strong on clinical data the EHR owns, but weak on cross-vendor data, slow to evolve, and frequently behind on modern formats (still bulk-exporting CSVs in 2026)
2. **Enterprise data warehouse (EDW)** — typically a long-established SQL Server or third-party data-warehouse platform that, while proven for its original batch workloads, often carries stale ETL pipelines and a backlog of 200+ unfulfilled report requests
3. **Department-level BI** — point solutions that solved one problem (e.g., OR utilization) but never integrate with the rest of the organization
4. **Manual reconciliation** — Excel macros, Access databases, and tribal knowledge held by a small number of analytics power users

The result: analytics outputs that are **stale, mistrusted, and uncomposable**. A new analytical question routinely takes 8-16 weeks to answer.

Microsoft Fabric reframes the problem: ingest each system once into Bronze, conform once to canonical entities in Silver, build governed business products in Gold, and let every consumer (Power BI, Copilot, Data Agents, ML models, embedded analytics) query the same trusted source. This use case demonstrates the pattern at production scale.

---

## Regulatory & Compliance Context

Commercial healthcare operates under one of the most demanding regulatory frameworks of any industry. Every architectural decision in this use case is informed by compliance requirements.

### Primary Regulatory Frameworks

| Regulation | Scope | Implementation |
|------------|-------|----------------|
| **HIPAA Privacy Rule** (45 CFR §164.500) | All PHI use and disclosure | Minimum necessary access, auditable disclosures, BAA with all sub-processors |
| **HIPAA Security Rule** (45 CFR §164.302) | ePHI safeguards | CMK encryption, MFA, audit logs, contingency plan, risk assessment annually |
| **HIPAA Breach Notification** (45 CFR §164.400) | Reporting obligations | 60-day notification to affected individuals; 60-day to HHS for ≥500 people; immediate escalation pathway |
| **HITECH** (42 USC §17932) | Enforcement amplification | Tiered penalties up to $1.9M per violation category; willful neglect = mandatory penalty |
| **42 CFR Part 2** | Substance use disorder records | Heightened consent; segregated storage; redisclosure prohibition |
| **CMS Conditions of Participation** | Hospital operations | QAPI program, infection control, medical staff governance, specific reporting |
| **CMS Quality Programs** | Reimbursement | HRRP, HACRP, VBP, BPCI, Promoting Interoperability — all data-driven |
| **The Joint Commission** | Accreditation | Sentinel event reporting, ORYX measures, performance improvement |
| **State medical privacy laws** | Varies by state | Frequently more restrictive than HIPAA (e.g., California, New York, Texas) |
| **OCR HIPAA enforcement** | Audits + investigations | Risk analyses, BAAs, incident response plan all auditable |

### Voluntary Frameworks Increasingly Required by Commercial Payers

| Framework | Use |
|-----------|-----|
| **HITRUST CSF** | Comprehensive security certification preferred by major payers and large employers |
| **NIST Cybersecurity Framework 2.0** | Federal-aligned cybersecurity baseline |
| **SOC 2 Type II** | Increasingly required for cloud-based clinical and revenue cycle vendors |
| **Stark Law / Anti-Kickback Statute** | Operational analytics that compute physician compensation must respect fair-market-value safe harbors |
| **340B Drug Pricing Program** | If applicable, separate analytics segregation to prevent diversion |

### HIPAA Privacy Rule — The Key Architectural Principle

Every PHI access must be:

- **Authorized** — minimum necessary for the role's job function
- **Audited** — who, what, when, why captured immutably
- **Disclosable** — patient can request an accounting of disclosures going back 6 years (some states longer)
- **Revocable** — patient can request restriction or deletion (in defined circumstances)

This drives the architecture toward:

- Workspace separation by function (clinical operations workspace ≠ population health workspace ≠ research workspace)
- OneLake Security with role-driven row-level filters keyed to patient-encounter-clinician relationships
- Immutable audit trails (per Wave 5 audit-trail-immutability doc) retained for 6 years minimum
- A DSAR/right-of-access workflow that cascades across all medallion layers (per Wave 5 GDPR-deletion doc, with HIPAA-specific timing of 30-day initial response, 60-day extension)

### Why Minimum Necessary Drives Workspace Separation

The HIPAA minimum-necessary standard is the reason this architecture separates workspaces by function rather than consolidating everything into one. The rule is simple to state and hard to implement: each role may see only the PHI it needs to do its job, no more. A single monolithic lakehouse with table-level grants cannot express that — a revenue-cycle analyst and a bedside nurse both "need" the encounter table, but the nurse needs the clinical notes and the analyst needs the charges, and neither needs the other's columns. Row-level security on a shared table gets you partway, but it cannot cleanly express the patient-encounter-clinician relationship that determines whether a given caregiver may see a given record.

Workspace separation solves this by making the boundary physical rather than logical. The clinical-operations workspace holds identified PHI behind OneLake Security row filters keyed to care-team membership; the population-health workspace holds de-identified extracts; the research workspace holds a limited dataset under a data-use agreement. Each workspace has its own access policy, its own audit scope, and its own breach blast radius. The cost is operational — three workspaces to govern instead of one — but the alternative is a single workspace whose access model is too coarse to satisfy minimum-necessary, which is not a compliance risk worth taking when the penalty for a willful-neglect violation starts at $50,000 per incident.

### Compliance Mappings to This Architecture

| Compliance Requirement | Architectural Implementation |
|------------------------|------------------------------|
| HIPAA §164.312(a)(1) — Access controls | Workspace Identity + Entra Conditional Access + OneLake Security row filters |
| HIPAA §164.312(b) — Audit controls | Workspace Monitoring + Log Analytics + immutable WORM storage; 6-year retention |
| HIPAA §164.312(c) — Integrity | Delta Lake transactional guarantees + hash-chain on audit log per Wave 5 |
| HIPAA §164.312(d) — Person/Entity authentication | Entra ID + MFA + risk-based Conditional Access |
| HIPAA §164.312(e) — Transmission security | TLS 1.2+ for all data in transit; Private Endpoints for internal traffic |
| HIPAA §164.308(a)(1) — Security management process | Risk analysis annually + STRIDE threat model per Wave 5 |
| HIPAA §164.308(a)(7) — Contingency plan | Multi-region failover runbook per Wave 1 + RTO 4hr/RPO 30min for clinical workloads |
| HIPAA §164.510(b) — Notice of Privacy Practices | DSAR runbook integration per Wave 5 compliance template |
| HRRP measure data submission | Annual readmission rate calculation pipeline → CMS HQR submission |
| 42 CFR Part 2 segregation | SUD-flagged records routed to a separate sub-lakehouse with stricter access controls |

---

## Reference Architecture

```mermaid
flowchart TB
    subgraph Sources["📥 Source Systems"]
        EHR[(EHR — Epic/Cerner)]
        ERP[(ERP — Workday)]
        RCM[(Billing / RCM)]
        SCM[(Supply Chain)]
        Devices[Medical Devices<br/>HL7v2 / FHIR]
        State[State HIE]
        Payers[Payer 270/271/835]
    end

    subgraph Bronze["🥉 Bronze (HIPAA-tagged)"]
        BEHR[(bronze.ehr_*)]
        BERP[(bronze.erp_*)]
        BRCM[(bronze.rcm_*)]
        BSCM[(bronze.scm_*)]
        BDev[(bronze.device_telemetry)]
        BHIE[(bronze.hie_*)]
        BPay[(bronze.claims_*)]
    end

    subgraph Silver["🥈 Silver (Conformed + Cleansed)"]
        Patient[(silver.patient_canonical)]
        Encounter[(silver.encounter_canonical)]
        Claim[(silver.claim_canonical)]
        Provider[(silver.provider_canonical)]
        Dx[(silver.diagnosis_normalized)]
        Px[(silver.procedure_normalized)]
        Med[(silver.medication_normalized)]
    end

    subgraph Gold["🥇 Gold (Business Products)"]
        OpsView[(gold.operations_command_center)]
        ReadRisk[(gold.readmission_risk_daily)]
        DenialAnalytics[(gold.claim_denial_analytics)]
        PopHealth[(gold.population_health_segments)]
        Quality[(gold.quality_measures)]
        Supply[(gold.supply_variation_analytics)]
        Labor[(gold.labor_acuity_analytics)]
    end

    subgraph Real["⚡ Real-Time"]
        ES[Eventstream]
        EH[Eventhouse]
        RTD[Real-Time Dashboard]
    end

    subgraph Consumers["📊 Consumers"]
        PBI[Power BI Direct Lake]
        Copilot[Copilot + Data Agents]
        ML[Readmission Risk Model]
        Subscription[Embedded Analytics<br/>for Department Heads]
    end

    EHR --> BEHR
    ERP --> BERP
    RCM --> BRCM
    SCM --> BSCM
    Devices --> ES
    ES --> EH
    State --> BHIE
    Payers --> BPay

    BEHR --> Patient
    BEHR --> Encounter
    BEHR --> Dx
    BEHR --> Px
    BEHR --> Med
    BHIE --> Patient
    BPay --> Claim

    Patient --> OpsView
    Encounter --> OpsView
    EH --> OpsView
    Encounter --> ReadRisk
    Med --> ReadRisk
    Claim --> ReadRisk
    Claim --> DenialAnalytics
    Patient --> PopHealth
    Claim --> PopHealth
    Encounter --> Quality
    BSCM --> Supply
    BERP --> Labor
    Encounter --> Labor

    OpsView --> RTD
    OpsView --> PBI
    ReadRisk --> ML
    ReadRisk --> PBI
    DenialAnalytics --> PBI
    PopHealth --> Subscription
    PBI --> Copilot
```

---

## Data Sources & Schemas

### Sources at a 350-Bed Regional Health System

| Source | Volume | Cadence | Primary Use | Compliance Tier |
|--------|--------|---------|-------------|-----------------|
| Epic Clarity / Caboodle | 8-12 TB | Daily refresh | All clinical, scheduling, ADT | PHI (highest) |
| Workday Finance + HR | 200 GB | Hourly | Cost center reporting, labor analytics | Confidential |
| SSI / Change Healthcare 837/835 | 800 GB | Per-claim batch | Claims submission and remittance | PHI |
| Workday SCM | 300 GB | Daily | Supply, pharmacy, OR materials | Confidential |
| Telemetry / device feeds | 50 GB/day streaming | Continuous | ED throughput, vital signs, alerting | PHI (live waveform) |
| State HIE (e.g., HEALTHIX, CRISP) | 10 GB/day | Real-time + daily batch | External care episodes | PHI |
| Payer eligibility (270/271) | 20 GB/day | Per-encounter | Coverage verification | PHI |
| Surescripts e-prescribing | 5 GB/day | Continuous | Medication reconciliation | PHI |
| EJSCREEN, ACS, BRFSS | 2 GB | Annual refresh | SDOH context | Public |
| Internal incident reporting | 10 GB | Daily | Patient safety, near-misses | Confidential / Privileged |

### Canonical Silver Schemas

**`silver.patient_canonical`** (Type 2 SCD per Wave 3 SCD-patterns doc)

```
patient_sk            BIGINT      -- surrogate key
patient_id            STRING      -- master MDM ID (deterministic across sources)
mrn                   STRING      -- medical record number (system-of-record)
first_name_hash       STRING      -- one-way hash for privacy in non-clinical contexts
last_name_hash        STRING
dob                   DATE
sex_legal             STRING
sex_at_birth          STRING      -- new HIPAA gender identity standard
gender_identity       STRING      -- self-reported
race_primary          STRING      -- OMB categories
ethnicity             STRING
preferred_language    STRING
zip3                  STRING      -- de-identified location
deceased_flag         BOOLEAN
deceased_date         DATE
effective_from        TIMESTAMP
effective_to          TIMESTAMP
is_current            BOOLEAN
hipaa_disclosure_log  ARRAY<STRING>   -- audit reference back to disclosure log
```

**`silver.encounter_canonical`**

```
encounter_id          STRING      -- globally unique (source-system + native ID)
patient_id            STRING      -- FK to patient_canonical
encounter_class       STRING      -- inpatient/outpatient/emergency/observation/preventive
admission_ts          TIMESTAMP
discharge_ts          TIMESTAMP
los_days              DECIMAL(8,2)
admission_source      STRING      -- ED, transfer, elective
admission_type        STRING      -- emergent, urgent, elective
discharge_disposition STRING
attending_provider_id STRING
admitting_dx          STRING      -- ICD-10
principal_dx          STRING
drg                   STRING
unit                  STRING      -- nursing unit
room_bed              STRING
attending_specialty   STRING
icu_hours             DECIMAL(8,2)
ventilator_hours      DECIMAL(8,2)
financial_class       STRING      -- Medicare, Medicaid, Commercial, Self-Pay
total_charges         DECIMAL(18,2)
expected_payment      DECIMAL(18,2)
actual_payment        DECIMAL(18,2)
```

**`silver.claim_canonical`** (837 + 835 reconciled)

```
claim_id              STRING
patient_id            STRING
encounter_id          STRING      -- nullable for some claim types
claim_type            STRING      -- institutional, professional, dental, vision, pharmacy
billed_dt             DATE
paid_dt               DATE
status                STRING      -- submitted, pending, paid, denied, partially-paid
total_billed          DECIMAL(18,2)
total_allowed         DECIMAL(18,2)
total_paid            DECIMAL(18,2)
total_patient_responsibility DECIMAL(18,2)
payer_id              STRING
plan_id               STRING
subscriber_id_hash    STRING
denial_codes          ARRAY<STRING>   -- 277 / 835 reason codes
appeal_status         STRING
service_date_from     DATE
service_date_to       DATE
billing_provider_id   STRING
service_lines         INT
```

### Synthetic Generator

The companion synthetic data generator (`data_generation/generators/healthcare/hospital_operations_generator.py`) produces:

- 50,000 patients with realistic demographic distributions (race, ethnicity, age)
- 3-year encounter history per patient (1-15 encounters; tail-skewed)
- Realistic comorbidity bundles (diabetes + CKD + CHF cluster; COPD + smoker; etc.)
- Claims tied to encounters with realistic denial rates by payer (Medicare ~5%; commercial ~12%; Medicaid ~18% denial rates)
- Readmission patterns with risk-factor-correlated probabilities
- All PII hashed; only de-identified fields retained for non-clinical workspaces

---

## Medallion Implementation

### Bronze Layer

```
notebooks/bronze/50_healthcare_admissions.py
```

Pattern:
- Ingest Epic Clarity ADT extract (daily file or CDC stream via Mirroring) into Delta append-only
- Schema-on-read at ingestion (capture even mismatched fields for forensic replay)
- Row-level lineage: `_bronze_load_id`, `_source_file`, `_arrival_ts`
- HIPAA tagging: every column carrying PHI flagged via Purview sensitivity label
- Append-only — no deletes ever in Bronze (hard requirement for HIPAA audit reconstruction)

### Silver Layer

```
notebooks/silver/50_healthcare_cleansed.py
```

Pattern:
- Conform to `silver.patient_canonical`, `silver.encounter_canonical`, `silver.claim_canonical`
- Apply MDM rules (per Wave 3 MDM doc) to deduplicate patient records across sources (Epic + state HIE + payer eligibility may have 3 different "John Smith" records that match probabilistically)
- Apply data contract validation (per Wave 3 data-contracts doc) — reject contract violations to DLQ
- Standardize medical vocabularies: ICD-10-CM (diagnoses), CPT/HCPCS (procedures), RxNorm (meds), LOINC (labs)
- 42 CFR Part 2 segregation: encounters with SUD diagnosis or treatment routed to separate sub-lakehouse with stricter access

### Gold Layer

```
notebooks/gold/50_healthcare_kpis.py
```

Pattern:
- Calculate operational KPIs: case mix index, length-of-stay observed/expected, readmission rate, mortality observed/expected, patient experience scores
- Build readmission risk feature store (per Wave 2 feature-store doc) feeding the daily ML model
- Compute claim denial analytics: denial rate by payer × CARC code, root-cause categorization, recovery potential
- Population health segmentation: rising-risk, chronic, complex-care, transition-of-care cohorts
- Supply variation analytics: physician-level cost variation for the same procedure
- Labor acuity analytics: nurse-to-patient ratio vs acuity score, agency labor consumption

### Why Observed-over-Expected Is the Only Honest KPI

The Gold layer's clinical KPIs are built on observed-to-expected ratios (O/E) rather than raw rates, and that choice is the difference between a metric that informs and one that misleads. A raw mortality rate punishes the hospital that takes the sickest patients; a raw readmission rate punishes the one that serves the most socially complex population. O/E ratios divide the observed outcome by the outcome a risk model predicts for that specific case mix, so a value above 1.0 means "we did worse than our patients' acuity predicts" and below 1.0 means better. This is the only form of the metric that survives contact with a medical staff meeting, because it is the only form that does not immediately invite the (correct) objection that the comparison is unfair. Case mix index is the same idea applied to resource intensity — it normalizes the DRG mix so that a tertiary referral center and a community hospital can be compared on efficiency rather than on how hard their patients are. Computing these in the Gold layer, from the same validated Silver encounters that feed everything else, means the risk model and the KPI never disagree about the underlying data — which is exactly the reconciliation argument that consumes analyst time when the numbers come from separate systems.

---

## Real-Time Operations Command Center

The 30-second-refresh executive dashboard combines:

- **ED throughput**: arrivals, triage queue depth, time-to-bed, time-to-doc, time-to-disposition
- **Inpatient occupancy**: census by unit, expected discharges next 4h, expected admissions from ED
- **OR utilization**: turnover, prime-time utilization, day-of-surgery cancellations
- **Discharge planning**: discharges projected next 24h, post-acute placement status, discharge barriers

Implementation pattern:

- Eventstream ingests HL7v2 ADT messages and Epic real-time ADT API
- Eventhouse (per Wave 9 / Wave 7 features) materializes 5-minute rolling windows
- Real-Time Dashboard via KQL queries
- Data Activator alerts trigger on capacity thresholds (e.g., census > 95% → page house supervisor)

### Why 30-Second Refresh, and Why ADT Is the Backbone

The command center exists to answer one question faster than the problem can compound: *where is the next bed coming from, and who needs it?* Hospital flow is a queuing problem, and queues are unforgiving of stale information — an ED that learns the house is full only when it tries to place a patient has already lost the hour it needed to divert, staff up, or open a flex unit. Thirty seconds is not a round number chosen for the demo; it is the interval at which the ADT (admit-discharge-transfer) stream changes state often enough to matter. A discharge entered in Epic is a bed that will be clean in 45 minutes; a pending transfer is a bed that will not. The dashboard that refreshes every 30 seconds turns those events into a forecast the house supervisor can act on, rather than a census report that describes a crisis already in progress.

ADT is the backbone because it is the one feed every hospital already emits in real time. HL7v2 ADT messages fire on every registration, transfer, and discharge — they are the operational heartbeat of the facility, and they are free. The alternative (polling the EHR's reporting database) introduces minutes of latency and load on a system that clinicians are actively using. The Eventstream/Eventhouse pattern here is deliberately boring: ingest the ADT stream, materialize rolling windows, alert on thresholds. The sophistication is not in the technology but in knowing which thresholds page a human — census above 95% is the one that matters, because that is the point at which the ED starts boarding patients and the whole system's throughput degrades.

---

## ML Components

### Readmission Risk Model

**Task**: predict 30-day all-cause readmission risk for any inpatient admission.

**Approach**: Gradient-boosted trees (LightGBM) using:
- Prior 12-month utilization features (ED visits, admissions, observation stays)
- Index admission clinical features (DRG, LOS, comorbidities, labs at discharge)
- Medication features (high-risk drug count, polypharmacy index, recent changes)
- SDOH features (zip-level food access, environmental justice index, housing stability proxies)
- Visit-time features (day of week, season, capacity at discharge)

**Training**: Daily incremental retrain via the MLOps anchor pattern (Wave 2 feature 2.9), with full validation gates including a fairness audit (Wave 2 RAI doc) by race, sex, and primary insurance.

**Deployment**: Daily batch scoring of all currently-admitted patients; high-risk scores flagged for the case management team via Power BI.

### Why Gradient-Boosted Trees, and Why These Feature Families

Readmission risk is a tabular prediction problem with heterogeneous features — counts, categories, continuous labs, and zip-level indicators — and gradient-boosted trees are the right tool for exactly that shape of problem. They handle mixed types without scaling, they tolerate missing values natively, and they capture the interactions that dominate this domain (a high-risk drug count matters differently for a heart-failure DRG than for a surgical DRG). A deep model would need an order of magnitude more data to beat LightGBM on this table, and it would be harder to explain to a clinical audience that rightly distrusts black boxes.

The feature families exist because each captures a different causal pathway to readmission. Prior utilization is the strongest single predictor — past behavior is the best proxy for the frailty and social complexity that drive returns — but it is also the most dangerous, because it encodes historical access patterns that differ by race and insurance. That is why the fairness audit is not optional garnish: a model that learns "patients like this one historically bounce back" can quietly learn "patients from this zip code bounce back," and acting on that score can systematically under-serve the populations with the greatest need. The SDOH features are included precisely to give the model a legitimate, non-proxy way to represent social risk — food access and housing stability are causally upstream of readmission in a way that raw utilization counts are not. The daily retrain matters because case-mix and capacity drift; a model trained on last year's census will miscalibrate as the post-acute network and staffing patterns shift underneath it.

### Denial Prediction Model

**Task**: at the point of charge capture, predict probability that the resulting claim will be denied.

**Approach**: Catboost with payer + service-line + provider + diagnosis combination features, trained on 18 months of denial history per Wave 2 feature store.

### Why Predict Denials at Charge Capture

The economics of denial management are dominated by timing. A denial caught at charge capture — before the claim is ever submitted — costs minutes of a coder's time to fix. The same denial caught after remittance costs weeks: appeal letters, medical-records pulls, payer phone queues, and a recovery rate that rarely exceeds 60%. The model's value is therefore not its raw accuracy but where in the workflow it sits; a mediocre model at charge capture beats a perfect model at remittance, because the cost asymmetry between prevention and recovery is that extreme.

The combination features (payer × service-line × provider × diagnosis) exist because denials are not random — they are policy. Each payer publishes coverage rules, and those rules interact: a procedure that one payer covers for one diagnosis is investigational for another. A model that learned only "this procedure gets denied" would be useless; the signal lives in the specific combination, which is why the categorical-interaction handling of a boosting model matters here. Eighteen months of history is the window because payer policies turn over — a model trained on older data learns rules the payer has since retired, and its flags become noise that the coding team learns to ignore, which is the failure mode that kills these systems in production.

---

## Power BI Semantic Model

The Gold layer publishes through a Direct Lake semantic model with:

- Star schema (fact_encounter, fact_claim, fact_quality_measure, dim_patient_sensitive vs dim_patient_deidentified, dim_provider, dim_payer, dim_date, dim_facility)
- Row-level security (RLS) bound to Entra ID groups: clinical-care-team-X sees only patients on unit X; revenue-cycle sees claims for assigned payer; population-health sees attributed lives only
- 100+ DAX measures pre-built for common operational questions
- Embedded into clinical operations Teams channels for unit-leader self-service

---

## Cost Estimate

For a 350-bed system, ~30,000 admissions/year, ~2.4M claims/year:

| Component | Sizing | Monthly Cost |
|-----------|--------|--------------|
| Fabric F128 (steady-state, 24×7 clinical operations) | 128 CU | $11,500 |
| Fabric F256 burst capacity for monthly close | +128 CU × 5 days | $1,900 |
| OneLake storage | 25 TB | $625 |
| Log Analytics workspace (6yr HIPAA retention) | 50 GB/day, 5yr archive | $4,200 |
| Workspace Monitoring Eventhouse | 10 GB/day | $850 |
| Azure OpenAI (Copilot, ML inference) | 50M tokens/mo | $750 |
| Egress (de minimis with OneLake) | — | $50 |
| **Total Fabric platform** | | **~$19,900/month** |

Compare to typical legacy state: a single EDW + 4 BI tools + clinical analytics package routinely exceeds $40,000/month while delivering 30% of the analytical surface.

### ROI Drivers (typical for a 350-bed system)

| Driver | Conservative Annual Value |
|--------|--------------------------|
| Readmission penalty avoidance (HRRP) | $1.2M |
| Denial recovery (1pp denial rate reduction) | $2.8M |
| Length-of-stay reduction (0.1d average) | $1.5M |
| Supply standardization | $900K |
| Labor optimization (agency reduction) | $700K |
| Population health risk-adjusted shared savings | $1.5M |
| **Total annual value** | **~$8.6M** |

ROI: ~36× the platform cost in year 1, before counting strategic benefits.

---

## Production Checklist

- [ ] BAA with Microsoft executed and on file
- [ ] Workspace Identity for all service-to-service auth
- [ ] CMK enabled with HSM-backed Azure Key Vault
- [ ] Conditional Access requires MFA + compliant device for clinical workspace access
- [ ] OneLake Security row filters tested for clinical/non-clinical separation
- [ ] 42 CFR Part 2 sub-lakehouse provisioned with stricter access
- [ ] Audit log immutability configured (6+ year retention)
- [ ] STRIDE threat model completed and signed off (Wave 5)
- [ ] DSAR runbook adapted for HIPAA right-of-access (30/60-day timing)
- [ ] DR drill executed with RTO 4h/RPO 30min targets
- [ ] HRRP measure submission pipeline tested against CMS HQR
- [ ] Readmission risk model passed fairness audit (Wave 2 RAI)
- [ ] OCR audit-readiness review completed
- [ ] HITRUST CSF gap assessment scheduled
- [ ] Annual HIPAA risk analysis updated to include Fabric architecture
- [ ] Sub-processor list updated (Microsoft Azure carve-out documented)
- [ ] Quality leader has access to drill-down on every Gold KPI
- [ ] Revenue Integrity team trained on denial analytics dashboard
- [ ] Care management team using daily readmission risk export
- [ ] Power BI RLS validated by sample-based attestation per quarter
- [ ] Postmortem template tailored for clinical-impact incidents
- [ ] On-call rotation includes after-hours pager for clinical operations command center

---

## Fabric capability refresh (verified 2026-12-04)

This section maps the newly covered Fabric capabilities onto the commercial healthcare operations scenario above. It adds to the architecture and the command-center design; it does not replace them. Every walkthrough linked here is **authored but not executed in Fabric** (as of 2026-12-04): a local simulation on synthetic data plus portal steps with expected observations. Nothing below is evidence that a feature ran in a tenant, and none of it is a HIPAA, HITRUST or other certification claim. These are controls and caveats to evaluate with your compliance office. All demo data is synthetic, with no patient data.

Availability labels follow the most specific Microsoft Learn article on 2026-12-04. Where Learn and the release notes disagree, the conflict is stated instead of resolved by guesswork. See the [capability coverage matrix](../validation/fabric-capability-coverage.yaml) for the per-capability source.

### 1. Nightly clinical batch that survives throttling and waits for upstream feeds

**Business outcome.** The nightly operations batch (admissions and discharge extracts, validation, Silver transform, notification to the command center) must finish before the 06:00 bed-management huddle even when a source API throttles, a regional feed lands late, or one hospital's extract fails.

| Capability | Status (2026-12-04) | What it does for this scenario |
|---|---|---|
| Data Factory pipelines and Copy activity | GA | The backbone batch: Copy, Notebook, Script and notification activities with explicit dependencies. |
| Retry with Fixed or Increasing Delay | GA | Retry count 1 to 1000 (default 1). Fixed waits a set number of seconds (default 30). Increasing Delay uses exponential back-off with a random wait inside a growing range, capped by a maximum (default 3600 s). Interval fields take static integers, not expressions. This is **not** capacity surge protection, which is a different mechanism. |
| Conditional activity retries | Public preview | Retry only on chosen error code, failure type or message (for example 429), so a 401 is not retried. The retry interval still runs once before the condition is evaluated. |
| Pipeline-level dependencies (run conditions) | Public preview | Hold the downstream pipeline until each upstream hospital-region run for the same date has succeeded. Complements schedules and event triggers; it does not replace them. |
| Interval-based schedule | Public preview | Fixed non-overlapping windows (24 hourly windows per day) with window start and end passed to the pipeline. Time-slice monitoring and backfill are not yet available; a created interval schedule cannot be edited or disabled, and a pipeline holds at most 20 schedules, so try it on a throwaway pipeline. |
| Approval activity | Public preview | A named charge-nurse or quality-lead approver (Outlook or Teams) must approve before measures are published. |
| Deactivate activity | GA | Switch off a step during a maintenance window; the step is skipped and excluded from validation. |
| Adaptive performance tuning (Copy) | Public preview | Record what the activity output reports; do not claim a speed-up without a before and after measurement. |
| Invoke SSIS Package | Public preview | Only for a hospital that already hosts SSIS packages; nothing here creates one. |

**Prerequisites.** An F SKU (F2 is enough for the pipeline steps), a scratch workspace with Member or Contributor, a sandbox approver for the Approval activity, and a throwaway pipeline for the interval schedule.

**Walkthrough.** [Pipelines, Airflow, dbt, gateways and connection governance](../tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md). Feature references: [Data Factory pipeline orchestration](../features/data-factory-pipeline-orchestration.md) and [Approval activity](../features/pipeline-approval-activity.md). Operational response: [pipeline failure triage](../runbooks/pipeline-failure-triage.md).

**How to verify.** Locally, dependents never run before dependencies; each retry wait falls inside the documented doubling range and caps at the maximum; the downstream stays blocked while one region-date upstream run is missing and unblocks only after the failed hourly window is rerun. In the portal, the blocked state is visible in pipeline monitoring and the Approval activity pauses the run until the approver responds.

<details><summary>Coverage rows (traceability)</summary>

`dm-pipelines-core`, `dm-pipelines-approval-activity`, `dm-pipelines-conditional-retries`, `dm-pipelines-retry-backoff`, `dm-pipelines-level-dependencies`, `dm-pipelines-invoke-ssis`, `dm-pipelines-adaptive-performance`, `dm-pipelines-interval-schedule`, `dm-pipelines-activity-deactivate`

</details>

### 2. Pipeline activities that act on Fabric and on the care-coordination tools

**Business outcome.** After the Gold load, the pipeline should run table maintenance, refresh the SQL analytics endpoint the dashboards read, trigger a materialized lake view refresh and tell the coordination team, without custom glue code.

- **Lakehouse Maintenance and Refresh SQL analytics endpoint activities (GA).** Maintenance runs Optimize and Vacuum. It is not supported for schema-enabled lakehouses or in Private Link workspaces, and the refresh activity can fail on lock contention (rerun). Neither article carries a stage banner, so GA is inferred.
- **Fabric actions activity (public preview).** One Fabric REST operation per activity, run as the Fabric connection identity against `https://api.fabric.microsoft.com`. Operations marked preview or beta in the REST reference can change.
- **Business actions activity (public preview).** A prioritized subset of Logic Apps connectors using the Fabric connection framework, polling for completion.
- **Refresh materialized lake view activity (public preview).** The matrix took its stage from the release tracker and did not fetch the article; verify the stage before relying on it.

**Prerequisites.** Same scratch workspace as above; Logic Apps connector availability is limited to the prioritized subset.

**Walkthrough.** The same [pipelines walkthrough](../tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md), per-capability steps.

**How to verify.** The maintenance and refresh activities both succeed (or fail visibly on a schema-enabled lakehouse, which is the documented limit); a Fabric actions run executes one operation under the connection identity and returns the response as activity output; a business action waits for completion and returns the connector output.

<details><summary>Coverage rows (traceability)</summary>

`dm-pipelines-activity-lakehouse-utility-suite`, `dm-pipelines-activity-fabric-actions`, `dm-pipelines-activity-business-actions`, `dm-pipelines-activity-refresh-mlv`

</details>

### 3. Code-first orchestration and transformation for the analytics engineering team

**Business outcome.** The analytics team already writes SQL models for readmission and length-of-stay measures; they want those versioned, scheduled and orchestrated beside the pipelines.

- **Apache Airflow job (GA).** Airflow version is fixed per job; private and virtual networks are not supported; not available on Free or PPU workspaces; limited to the regions in the article.
- **Run Fabric items from Airflow (GA).** Uses a service principal or workspace identity and needs the tenant setting that lets service principals call Fabric public APIs. A 403 usually means that setting is off.
- **dbt job (GA).** Adapters: Fabric Data Warehouse, Fabric Lakehouse, Azure SQL Database, PostgreSQL and Snowflake (runtime V1.0, dbt Core 1.11). There is no build caching, so a rerun rebuilds. Snowflake is a third-party product; verify its behavior in its own current documentation.
- **dbt Fusion 2.0.0 engine (public preview).** Only the Fabric Data Warehouse and Snowflake adapters are offered.

**Walkthrough.** [Pipelines, Airflow, dbt, gateways](../tutorials/capability-refresh/data-movement/06-pipelines-orchestration-gateways/README.md). Feature references: [Apache Airflow job](../features/apache-airflow-job.md) and [dbt integration](../features/dbt-fabric-integration.md).

**How to verify.** The Airflow job starts and the DAG run is visible; the orchestrated Fabric item runs; the dbt run completes and the models appear in the warehouse.

<details><summary>Coverage rows (traceability)</summary>

`dm-airflow-job`, `dm-airflow-fabric-item-operators`, `dm-dbt-job`, `dm-dbt-fusion-preview`

</details>

### 4. Agents that watch the batch and answer operations questions

**Business outcome.** The command center wants a first-line explanation when a nightly run fails and a governed natural-language way to ask about throughput, without exposing tables a role cannot read.

| Capability | Status (2026-12-04) | Caveats |
|---|---|---|
| Operations agent (Eventhouse or ontology knowledge, playbook, Teams actions) | GA | Not on trial capacity. Needs Teams, Copilot and Azure OpenAI tenant settings, plus the cross-geo setting outside US and EU. Delegated identity. Rules run every 5 minutes: a state condition fires on each evaluation while it holds, a transition condition fires once per crossing. |
| Operations agent for pipelines | Public preview | Health-monitoring scenarios only. |
| Observability investigation (explains failed pipeline runs from the Monitor hub) | Public preview | Pipeline run failures only; read-only; the session is not saved; billing is not currently enabled per the matrix. |
| Operations agent investigator insights, performance view, workspace outbound access protection | Public preview | Record exactly what the preview surface shows. |
| Fabric data agent (lakehouse, warehouse, semantic model, KQL, mirrored database, ontology sources) | GA | Needs F2 or P1 and above and the cross-geo AI setting. Some child Learn pages (tutorial, service principal, Copilot Studio consume, Foundry) still carry preview banners. Learn and the tracker disagree on whether the agent family is uniformly GA; the sub-rows below carry their own labels. |
| Data agent in Copilot Studio and Microsoft 365 Copilot | GA | Needs an M365 Copilot license and a published agent. An older Learn page still says preview; the newer "add as a tool" page and the release notes prevail. |
| Data agent as MCP server, visualizations, source routing | GA | A published agent is required for MCP. |
| Data agent ALM (diagnostics, Git, deployment pipelines) | GA | No separate stage statement in the article. |
| Data agent topics, schema object descriptions and NL2SQL on the standard runtime | GA | Topics apply to SQL sources only. |
| Python SDK and evaluation, service principal authentication, Foundry Agent Service, 1,000-row results | Public preview | Service principal calls need the Fabric APIs tenant setting; one data agent per Foundry agent. |

**Walkthrough.** [Data agents and the operations agent](../tutorials/capability-refresh/intelligence/05-data-agents-operations-agent/README.md). Feature references: [Operations agent](../features/operations-agent.md) and [Data agents](../features/data-agents.md).

**How to verify.** Locally, a cited table is always one the asking role can read and a question about an unreadable table is refused; a state condition fires on every 5-minute evaluation while it holds. In the portal, answers cite the same tables, an unpublished agent exposes no MCP endpoint, and the operations agent names the failing activity and error code for a failed run.

<details><summary>Coverage rows (traceability)</summary>

`intel-operations-agent-core`, `intel-operations-agent-investigator-performance`, `intel-operations-agent-pipelines`, `intel-operations-agent-observability-investigation`, `intel-data-agent-core`, `intel-data-agent-sdk-evaluation`, `intel-data-agent-service-principal`, `intel-data-agent-copilot-studio-m365`, `intel-data-agent-mcp-and-visuals`, `intel-data-agent-topics-nl2sql-rows`, `intel-data-agent-alm-git-deployment`

</details>

### 5. A shared business model of patients, providers and facilities

**Business outcome.** Readmission, throughput and capacity questions should resolve against one governed vocabulary (encounter, unit, facility, provider) that the agents, the plan and the dashboards share.

- **Fabric IQ workload (public preview).** The workload is labelled preview and its items differ in stage; the repo's earlier "private preview, F64 opt-in" wording in [Fabric IQ](../features/fabric-iq.md) is not stated by the official documentation.
- **Ontology (public preview)** with entity types, bindings, rules and metrics, an ontology agent whose proposals are reviewed before they apply (public preview), import and export (RDF, Turtle, OWL; import only into an empty ontology) with named versions (public preview), and optional graph materialization (public preview; the schema graph holds no instance data until you opt in). The old ontology experience retires on 2027-01-31, so plan the migration. The operations agent is a known-issue combination with a semantic-model-bound ontology.
- **Ontology as data-agent context (public preview)** and **graph NL2GQL through the data agent (public preview)**. The graph item itself is labelled preview on the IQ overview; see [Graph in Fabric](../features/graph-in-fabric.md).
- **Plan (GA).** Planning sheets, PowerTable sheets, the intelligence sheet and Infobridge for staffing and capacity scenarios, with SQL database write-back. The **Native Planning Engine** is a separate public preview row.
- **Digital twin builder (public preview).** Tenant setting required; incompatible with Autoscale Billing for Spark; Power BI Desktop is needed for the tutorial's final part.

**Walkthrough.** [IQ: ontology, graph, plan and twin](../tutorials/capability-refresh/intelligence/06-iq-ontology-graph-plan-twin/README.md). Feature references: [Fabric IQ](../features/fabric-iq.md), [Fabric IQ planning](../features/fabric-iq-planning.md), [Graph in Fabric](../features/graph-in-fabric.md) and [Digital twin builder](../features/digital-twin-builder.md).

**How to verify.** Locally, every relationship endpoint exists and the total metric matches an independent computation; export then import into an empty ontology restores the same entity and relationship sets while import into a non-empty one is refused; plan allocations sum to the total within one cent. In the portal, a restricted user gets a smaller count than an unrestricted one and nothing changes until you accept an ontology agent proposal.

<details><summary>Coverage rows (traceability)</summary>

`intel-iq-workload-overview`, `intel-iq-ontology`, `intel-iq-ontology-integrations`, `intel-iq-ontology-agent`, `intel-iq-ontology-import-export-versions`, `intel-iq-ontology-graph-materialization`, `intel-iq-graph-item`, `intel-iq-graph-nl2gql-data-agent`, `intel-iq-plan`, `intel-iq-plan-components`, `intel-iq-plan-native-engine`, `intel-digital-twin-builder-core`

</details>

### 6. Industry solutions, Copilot and MCP for clinical data

**Business outcome.** Decide, with current facts, whether to build on Microsoft's healthcare data solutions or on the medallion implementation in this use case, and how agents in Foundry and MCP clients reach governed ontology context.

- **Healthcare data solutions in Fabric (FHIR, OMOP, DICOM, claims, SDOH) (GA).** The delivery model is changing: from 2026-08-03 a downloadable source package, from 2026-10-01 only existing customers can deploy the managed solution, and managed support ends 2027-12-31. A new customer should not plan on the managed deployment.
- **DAX Copilot integration (GA)** needs a Dragon Ambient eXperience Copilot subscription; transcripts and audio land in a lakehouse organised by date. **DAX Copilot data transformation (preview)** and **Orchestrate multimodal AI insights (preview)** are preview, with terms through the DAX Copilot account executive and managed-solution deployment only for existing customers. Never ingest conversation content into this demo.
- **Discover and build cohorts** and **Unstructured clinical notes enrichment** were discontinued in November 2025 (retired). Remove their notebooks, pipelines and cohorts from existing deployments.
- **Fabric IQ in Microsoft Foundry (public preview)** and the **ontology MCP server (public preview)**: Foundry project, model and agent service costs apply; the ontology and data agent connections need different auth and capacity settings. The MCP row's stage is inherited from the ontology and its article was not fetched in full.

**Walkthrough.** [Copilot, MCP and industry solutions](../tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/README.md). Feature reference: [Fabric MCP](../features/fabric-mcp.md).

**How to verify.** Nothing is deployed by this repo: confirm the deployment rule against your own customer status, and for Foundry check that the tool list appears and one question returns a grounded answer.

<details><summary>Coverage rows (traceability)</summary>

`intel-industry-healthcare-data-solutions`, `intel-industry-dax-copilot-integration`, `intel-industry-dax-copilot-data-transformation`, `intel-industry-orchestrate-multimodal-ai-insights`, `intel-industry-healthcare-discontinued-cohorts-notes`, `intel-iq-foundry-fabric-iq-connect`, `intel-mcp-ontology-server`

</details>

### 7. Governing clinical data: catalog, labels, policies and connections

**Business outcome.** Compliance asks who can find, label, share and connect to clinical datasets. These controls support that conversation; they do not by themselves demonstrate compliance.

- **Discovery.** OneLake catalog Explore (GA, shows only items the user can access), the Govern experience (GA, rolling out by region, unavailable when Private Link is active, estate insights up to a day stale) and the Explore, Govern and Secure overview (GA). The Catalog Search REST API is public preview (`Catalog.Read.All`, 50 calls per minute). Lineage view and impact analysis are GA (impact analysis needs write permission; inaccessible downstream items show as limited access). Metadata scanning is GA and needs the tenant setting.
- **Classification and ownership.** Domains and subdomains, tags and endorsement (GA; certification needs authorised reviewers). Sensitivity labels with default and mandatory policy (GA; mandatory labeling is Power BI only). Purview DLP restrict-access (GA). **Domain default sensitivity labels are public preview** (tenant setting; deployment pipelines and Git not supported). **Purview protection policies are public preview** (up to 24 hours to take effect; no guest users).
- **Fabric policies (public preview).** Policy sets for external data sharing (tenant), item creation (capacity) and workspace settings editing (tenant). One active policy per scope, changes take up to 15 minutes, and three capacity regions are unsupported.
- **Connections.** Authentication allowlist and tenant allowlist, and cloud connection admin APIs. Learn labels the allowlist and admin API pages preview while the release notes say GA; treat them as preview until your tenant shows otherwise.
- **Tenant settings** framework and the feature-gate, information-protection, networking and encryption, developer and API, and OneLake audit areas (GA). Settings gate features but are not a security boundary.
- **External data sharing (unconfirmed).** The overview carries no stage banner, but the tenant settings index calls it a preview feature. Provider governance (labels, DLP) is not enforced in the consumer tenant, so do not share clinical data across tenants on the strength of this page.

**Walkthrough.** [Governance, catalog and policies](../tutorials/capability-refresh/operations/02-governance-catalog-policies/README.md). Feature references: [OneLake catalog](../features/onelake-catalog.md) and [Fabric policies and connection governance](../features/fabric-policies-and-connection-governance.md).

**How to verify.** Role-negative checks: a user without access sees no items in Explore; certification is refused for a non-reviewer; the catalog search call is denied without the scope; an item created after an item-creation policy activates is allowed only for matching types. The local simulations report drift between expected and observed synthetic tenant-setting snapshots.

<details><summary>Coverage rows (traceability)</summary>

`ops-onelake-catalog-govern`, `ops-onelake-catalog-explore`, `ops-catalog-search-rest-api`, `ops-onelake-catalog-explore-govern-secure-overview`, `ops-lineage-view`, `ops-impact-analysis`, `ops-metadata-scanning`, `ops-govern-admin-experiences`, `ops-domains-subdomains`, `ops-tags`, `ops-endorsement`, `ops-domain-default-sensitivity-label`, `ops-sensitivity-labels-default-mandatory`, `ops-dlp-restrict-access`, `ops-protection-policies`, `ops-fabric-policies-core`, `ops-fabric-policy-external-data-sharing`, `ops-fabric-policy-item-creation`, `ops-fabric-policy-workspace-settings`, `ops-connection-authentication-allowlist`, `ops-connection-tenant-allowlist`, `ops-cloud-connection-admin-apis`, `ops-tenant-settings-framework`, `ops-tenant-settings-fabric-feature-gates`, `ops-tenant-settings-information-protection-sharing`, `ops-tenant-settings-networking-encryption`, `ops-tenant-settings-developer-api-identities`, `ops-tenant-settings-onelake-audit-monitoring`, `ops-external-data-sharing`

</details>

### 8. Free-text visit notes and AI-assisted shortcuts

**Business outcome.** Care-coordination notes land as text files in a shared location; an AI shortcut transformation can summarize, translate, score sentiment and detect PII and entities on those files into a Delta table.

This is **public preview**, for `.txt` files only. Regions follow Azure Language in Foundry Tools, and the subfolder option cannot be disabled once enabled. Use synthetic notes only; automated PII detection is an aid, not a de-identification guarantee.

**Walkthrough.** [Lakehouse schemas, shortcuts and maintenance](../tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md). Feature reference: [Lakehouse schemas, transformations and maintenance](../features/lakehouse-schemas-transformations-maintenance.md).

**How to verify.** The transformation produces a Delta table from the `.txt` files; compare a handful of rows by hand and record the region and preview label you observed.

<details><summary>Coverage rows (traceability)</summary>

`analytics-lakehouse-shortcut-transformations-ai`

</details>

---

## Published References

### Industry & Regulatory
- HHS HIPAA Privacy & Security Rules (45 CFR Parts 160, 164)
- CMS Hospital Readmissions Reduction Program (HRRP) measure specifications
- CMS Value-Based Purchasing (VBP) Hospital Inpatient Quality Reporting
- HITRUST CSF v11 (current control catalog)
- The Joint Commission Sentinel Event Policy
- ONC Cures Act Final Rule (information blocking, FHIR API requirements)

### Microsoft + Healthcare
- [Microsoft Cloud for Healthcare](https://learn.microsoft.com/industry/healthcare/)
- [Azure Health Data Services (FHIR/DICOM)](https://learn.microsoft.com/azure/healthcare-apis/)
- [Microsoft HIPAA Compliance Documentation](https://learn.microsoft.com/compliance/regulatory/offering-hipaa-hitech)
- [Fabric in Healthcare Reference Architecture](https://learn.microsoft.com/fabric/) (general Fabric docs apply)

### Cross-References Within This Repo

| Topic | Location |
|-------|----------|
| Medallion architecture deep dive | `docs/best-practices/medallion-architecture-deep-dive.md` |
| MDM (golden patient record) | `docs/best-practices/data-management/master-data-management.md` |
| Data contracts | `docs/best-practices/data-management/data-contracts.md` |
| SCD Type 2 (patient changes over time) | `docs/best-practices/data-management/scd-patterns.md` |
| Late-arriving data | `docs/best-practices/data-management/late-arriving-data.md` |
| MLOps for production ML | `docs/best-practices/mlops-fabric-production.md` |
| Drift detection | `docs/best-practices/model-monitoring-drift-detection.md` |
| Feature store on OneLake | `docs/best-practices/feature-store-onelake.md` |
| Responsible AI (fairness audits) | `docs/best-practices/responsible-ai-framework.md` |
| HIPAA-relevant security frameworks | `docs/best-practices/security/soc2-type2-readiness.md`, `docs/best-practices/security/iso27001-mapping.md` |
| Right-of-access cascade (DSAR pattern) | `docs/best-practices/security/gdpr-right-to-deletion.md` |
| Compliance template for DSAR | `docs/compliance-templates/dsar-runbook.md` |
| STRIDE threat model | `docs/best-practices/security/threat-model-stride.md` |
| Zero-trust blueprint | `docs/best-practices/security/zero-trust-blueprint.md` |
| Audit immutability | `docs/best-practices/security/audit-trail-immutability.md` |
| SLO/SLI for clinical operations | `docs/best-practices/operations/slo-sli-fabric.md` |
| Incident response (clinical-impact tier) | `docs/runbooks/incident-response-template.md` |
| Capacity throttling response | `docs/runbooks/capacity-throttling-response.md` |
| Multi-region failover (RTO 4h / RPO 30min) | `docs/runbooks/multi-region-failover.md` |
| Companion tutorial | `tutorials/46-commercial-healthcare/README.md` |
| Synthetic generator | `data_generation/generators/healthcare/hospital_operations_generator.py` |
| Bronze notebook | `notebooks/bronze/50_healthcare_admissions.py` |
| Silver notebook | `notebooks/silver/50_healthcare_cleansed.py` |
| Gold notebook | `notebooks/gold/50_healthcare_kpis.py` |
| Generator unit tests | `validation/unit_tests/healthcare/test_hospital_generator.py` |

---

[⬆️ Back to Top](#commercial-healthcare-operations-analytics) | [📚 Use Cases Index](index.md) | [🏠 Home](../index.md)
