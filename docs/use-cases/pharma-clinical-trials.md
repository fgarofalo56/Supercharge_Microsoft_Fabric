---
hero: assets/heroes/healthcare.svg
hero_alt: Pharma clinical trials + adverse event detection
type: feature
---
# Pharma & Life Sciences: Clinical Trial Analytics on Microsoft Fabric

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy pharma-clinical-trials
    python -m scripts.demo_deploy validate pharma-clinical-trials
    python -m scripts.demo_deploy local-run pharma-clinical-trials
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Pharma Clinical Trials`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_pharma_enrollment_study_summary`, `gold_pharma_enrollment_site_ranking`, `gold_pharma_safety_signals`, `gold_pharma_safety_sae_compliance`, a report, and a published Data Agent. The report has four pages: Overview, Why, Safety and Worklist.

<div align="center" markdown>

![Industry](https://img.shields.io/badge/Industry-Pharma_%26_Life_Sciences-purple?style=for-the-badge)
![Compliance](https://img.shields.io/badge/Compliance-21_CFR_Part_11_%7C_GxP-red?style=for-the-badge)
![Platform](https://img.shields.io/badge/Platform-Microsoft_Fabric_F64-blue?style=for-the-badge)

</div>

---

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## Executive Summary

A top-20 global pharmaceutical company managing **45 active clinical trials** across
**8 therapeutic areas** with **12,000 enrolled subjects** deploys Microsoft Fabric as
its unified analytics platform for clinical data integration, safety signal
detection, and regulatory reporting. The platform consolidates data from six
operational systems (EDC, CTMS, IRT, ePRO, lab, and safety databases) into a
single governed lakehouse, enabling near-real-time enrollment dashboards and
automated safety signal surveillance while maintaining full **21 CFR Part 11** and
**GxP** compliance.

**Estimated cost:** ~$30,000/month (Fabric F64 + Purview + supporting services)
**Primary ROI drivers:** Accelerated enrollment timelines (~18% improvement),
faster safety signal detection (from 14 days to <48 hours), and reduced manual
reconciliation effort (~2,400 analyst-hours/year saved).

---

## Company Profile

| Attribute | Value |
|-----------|-------|
| Industry | Pharmaceutical / Biopharmaceutical |
| Revenue | $18B annual |
| Active Trials | 45 (Phase I: 8, Phase II: 14, Phase III: 18, Phase IV: 5) |
| Enrolled Subjects | 12,000 across 320 sites in 28 countries |
| Therapeutic Areas | Oncology, Immunology, Neuroscience, Cardiovascular, Rare Disease, Metabolic, Respiratory, Infectious Disease |
| Regulatory Bodies | FDA, EMA, PMDA, NMPA, Health Canada |
| Key Compliance | 21 CFR Part 11, ICH E6(R2) GCP, GxP, GDPR, HIPAA |

---

## Architecture

### System Landscape

```mermaid
flowchart TB
    subgraph Sources["📥 Source Systems"]
        direction TB
        EDC["EDC<br/>Medidata Rave"]
        CTMS["CTMS<br/>Oracle Siebel"]
        IRT["IRT / IXRS"]
        ePRO["ePRO<br/>Signant Health"]
        Lab["Central Lab<br/>Quest / LabCorp"]
        Safety["Argus Safety<br/>AE / SAE / SUSAR"]
    end

    subgraph Fabric["☁️ Microsoft Fabric F64"]
        direction TB
        Bronze["🥉 BRONZE<br/>bronze_pharma_trials<br/><i>Raw EDC + CTMS + IRT + ePRO + Lab + AE</i><br/>Append-only · audit-trail preserved"]
        Silver["🥈 SILVER<br/>silver_pharma_study<br/><i>SDTM-aligned domains (DM, AE, VS)</i><br/>MedDRA coded · visit-window checked"]
        GoldEnr["🥇 GOLD<br/>gold_pharma_enrollment<br/>• Enrollment curves<br/>• Site rank<br/>• Screen-failure %"]
        GoldSaf["🥇 GOLD<br/>gold_pharma_safety<br/>• Disproportionality (PRR / ROR)<br/>• SAE timeline KPIs<br/>• CIOMS compliance<br/>• MedDRA SOC treemap"]
        PBI["📊 Power BI · Direct Lake<br/>Trial Command Center Dashboard"]
    end

    EDC --> Bronze
    CTMS --> Bronze
    IRT --> Bronze
    ePRO --> Bronze
    Lab --> Bronze
    Safety --> Bronze
    Bronze --> Silver
    Silver --> GoldEnr
    Silver --> GoldSaf
    GoldEnr --> PBI
    GoldSaf --> PBI

    style Bronze fill:#CD7F32,color:#000
    style Silver fill:#C0C0C0,color:#000
    style GoldEnr fill:#FFD700,color:#000
    style GoldSaf fill:#FFD700,color:#000
    style PBI fill:#F2C811,color:#000
```

### Data Flow

```mermaid
flowchart LR
    EDC[EDC - Medidata Rave] -->|SFTP/API| Bronze
    CTMS[CTMS - Oracle Siebel] -->|ODBC| Bronze
    IRT[IRT/IXRS] -->|API| Bronze
    ePRO[ePRO - Signant] -->|API| Bronze
    Lab[Central Lab] -->|HL7/SFTP| Bronze
    Safety[Argus Safety] -->|E2B XML| Bronze

    Bronze[bronze_pharma_trials] --> Silver[silver_pharma_study]
    Silver --> GoldEnroll[gold_pharma_enrollment]
    Silver --> GoldSafety[gold_pharma_safety]
    GoldEnroll --> PBI[Power BI]
    GoldSafety --> PBI
    GoldSafety --> Argus[Argus Safety Writeback]
```

---

## Clinical Trial Data Integration

### Source Systems and Data Volumes

| System | Data Type | Daily Volume | Refresh Cadence |
|--------|-----------|-------------|-----------------|
| EDC (Medidata Rave) | CRF data, queries, audit trail | ~45K records | Every 4 hours |
| CTMS (Oracle Siebel) | Site milestones, payments, monitoring | ~8K records | Daily |
| IRT/IXRS | Randomization, drug supply, kits | ~3K records | Near-real-time |
| ePRO (Signant Health) | Patient-reported outcomes | ~12K records | Daily |
| Central Lab (Quest/LabCorp) | Lab results, reference ranges | ~25K records | Twice daily |
| Argus Safety | AEs, SAEs, SUSARs, CIOMS/MedWatch | ~2K records | Near-real-time |

### Bronze Layer: Raw Ingestion

All source data lands in `bronze_pharma_trials` with:
- Original payloads preserved (XML, CSV, JSON, HL7)
- Append-only Delta Lake tables
- Source system metadata (`_source_system`, `_extract_timestamp`)
- Immutable audit trail for 21 CFR Part 11 compliance
- No transformations - raw fidelity maintained

### Silver Layer: SDTM-Aligned Transformations

The silver layer (`silver_pharma_study`) applies CDISC SDTM-like domain mappings:

| SDTM Domain | Description | Key Transformations |
|-------------|-------------|---------------------|
| DM (Demographics) | Subject demographics | Standardize race/ethnicity codes, calculate age |
| AE (Adverse Events) | Adverse event records | MedDRA coding (PT, SOC), duration calculation |
| VS (Vital Signs) | Vital sign measurements | Unit standardization, baseline flagging |
| LB (Lab Results) | Laboratory results | Reference range evaluation, LOINC mapping |
| DS (Disposition) | Subject status changes | Protocol milestone tracking |
| EX (Exposure) | Drug exposure records | Dose normalization, compliance calculation |

Additional silver transformations:
- **Visit window compliance:** Flag visits outside protocol-defined windows (+-3 days)
- **Protocol deviation detection:** Automated flagging of inclusion/exclusion violations
- **Data quality scoring:** Completeness, consistency, and conformance metrics per CRF page
- **MedDRA coding validation:** Verify PT-to-SOC hierarchy consistency

### Gold Layer: Analytics and KPIs

#### Enrollment KPIs (`gold_pharma_enrollment`)

| KPI | Description | Target |
|-----|-------------|--------|
| Enrollment Velocity | Subjects/site/month | >= 2.5 |
| Screen Failure Rate | Screened but not randomized | < 25% |
| Enrollment Curve Deviation | Actual vs. planned cumulative | Within 10% |
| Site Activation Lag | IRB approval to first patient in | < 45 days |
| Randomization Balance | Arm allocation ratio compliance | Within 5% of target |
| Geographic Diversity Index | Regional enrollment distribution | Per protocol target |

#### Safety Signal KPIs (`gold_pharma_safety`)

| KPI | Description | Threshold |
|-----|-------------|-----------|
| PRR (Proportional Reporting Ratio) | Disproportionality signal | > 2.0 |
| ROR (Reporting Odds Ratio) | Signal strength metric | > 2.0 + lower CI > 1 |
| SAE Reporting Compliance | Days from awareness to CIOMS | <= 15 calendar days |
| SUSAR Notification | Unexpected serious ADR reporting | <= 7 days (fatal), <= 15 days (other) |
| AE Incidence by SOC | System organ class distribution | vs. known safety profile |
| Drug-Related AE Rate | Possibly/probably related AEs | Trend monitoring |

---

## Patient Recruitment Optimization

### Site Performance Analytics

The platform ranks all 320 clinical sites across a composite score:

```
Site Score = 0.30 × Enrollment_Rate
           + 0.25 × Data_Quality_Score
           + 0.20 × Query_Resolution_Time
           + 0.15 × Protocol_Compliance
           + 0.10 × Retention_Rate
```

**Actionable outputs:**
- Bottom-quartile site identification for targeted monitoring visits
- Predictive enrollment completion dates per study using Bayesian forecasting
- Country-level enrollment heat maps for regulatory submission planning
- Site-to-site patient demographic comparison for population representativeness

### Why the Site Score Is a Composite

A clinical site's performance is not any single measurable quantity — it is the confluence of several factors that each alone would be an incomplete picture. Enrollment rate tells you the site is recruiting; data quality tells you whether the data is usable; query resolution time tells you whether the site is responsive; protocol compliance tells you whether the site is following the rules; retention tells you whether the patients are staying. The composite score exists because no one of these is decisive, and a site that is fast but sloppy is worse than one that is slow but clean. The weighting is judgment, and the doc is explicit about that for a reason: a site-selection decision based on the score deserves to know that the weights reflect a particular view of which factors matter most. The score's value is in triage — directing finite monitoring resources toward the sites where the data suggests the greatest risk — not in ranking sites with false precision. The bottom-quartile identification is the actionable output; the underlying numeric score is a means to that end, not an end in itself.

### Enrollment Velocity Tracking

Real-time enrollment curves compare actual vs. planned recruitment:
- **Green zone:** Within 10% of planned trajectory
- **Yellow zone:** 10-25% behind plan, triggers recruitment boost actions
- **Red zone:** >25% behind plan, triggers protocol amendment consideration

---

## Safety Signal Detection

### MedDRA Coding and Hierarchy

All adverse events are coded using MedDRA (Medical Dictionary for Regulatory
Activities) version 26.1:

```
Level               Example
─────               ───────
SOC (System Organ)  Gastrointestinal disorders
HLGT                Gastrointestinal signs and symptoms
HLT                 Nausea and vomiting symptoms
PT (Preferred Term) Nausea
LLT (Lowest Level)  Nausea, intermittent
```

### Disproportionality Analysis

The gold safety layer computes signal detection metrics:

- **PRR (Proportional Reporting Ratio):** Compares the proportion of a specific AE
  for the study drug vs. comparator/background rate
- **ROR (Reporting Odds Ratio):** Odds ratio with 95% confidence interval
- **EBGM (Empirical Bayesian Geometric Mean):** Multi-item gamma-Poisson shrinker
  for rare events

Signals exceeding thresholds trigger automated alerts to the Drug Safety team
and are queued for pharmacovigilance review.

### Why Disproportionality, and Why Three Metrics

Safety signal detection is a needle-in-haystack problem: a clinical trial generates thousands of adverse events, and the vast majority are background noise — conditions the patients would have had anyway, at rates no different from the general population. The signal is the event that occurs *more often* in the study drug arm than it should, and disproportionality analysis is the statistical apparatus for finding it. The three metrics exist because each has a different strength. PRR is the simplest — the proportion of reports for an event on the drug versus the proportion on everything else — and it is fast and interpretable, but it is unstable for rare events where a handful of cases swings the ratio. ROR adds a confidence interval, which makes the uncertainty explicit, but it is still a frequentist ratio that can be noisy on small counts. EBGM is the Bayesian shrinkage estimator: it pulls the estimate for a rare event toward the prior, so a single case of a rare event does not trigger a false signal, which is exactly the failure mode that matters in pharmacovigilance.

The reason to compute all three is that a signal that appears on all three is far more credible than one that appears on one. A PRR signal with a wide ROR confidence interval and a shrunken EBGM is probably noise; a signal where all three agree is worth a pharmacovigilance review. The automated alert is a triage, not a determination — the Drug Safety team makes the call — but the triage is what turns a 14-day manual review cycle into a 48-hour one, because the algorithm surfaces the candidates and the humans spend their time on the ones that matter.

### CIOMS Reporting Timelines

| Event Type | Regulatory Deadline | Fabric Alert Trigger |
|-----------|--------------------|--------------------|
| Fatal/Life-threatening SUSAR | 7 calendar days | Day 0 (immediate) |
| Other Serious SUSAR | 15 calendar days | Day 1 |
| Serious Adverse Event (SAE) | 24 hours to sponsor | 4 hours post-entry |
| Periodic Safety Update (PSUR/PBRER) | Per agreed schedule | 30 days before due |

---

## Real-World Evidence (RWE)

### Label Expansion Use Case

Fabric ingests de-identified claims and EHR data to support post-approval studies:

| Data Source | Records | Purpose |
|------------|---------|---------|
| Medical claims (Optum) | 12M patients | Treatment patterns, outcomes |
| EHR extracts (Flatiron) | 3.2M oncology patients | Progression-free survival |
| Prescription claims | 8M fills/year | Adherence, switching patterns |
| Patient registries | 45K rare disease patients | Natural history benchmarking |

RWE analytics support:
- Comparative effectiveness vs. standard of care
- Safety surveillance in broader populations
- Health economic outcomes (HEOR) for payer submissions
- Pediatric extrapolation studies

### Why RWE Is a Different Kind of Evidence

Real-world evidence is not a substitute for the randomized controlled trial — it is a complement, and the distinction matters. The RCT is the gold standard for efficacy because randomization controls for confounding; the RWE study is the gold standard for effectiveness because it captures how the drug performs in the messy real world, where patients have comorbidities, miss doses, and switch therapies. The RWE pipeline is deliberately separate from the clinical-trial pipeline because the data is different: claims and EHR data are observational, not experimental, and the analytical methods are different — propensity-score matching rather than randomization, instrumental variables rather than intention-to-treat. The value is in the questions the RCT cannot answer: how does the drug perform in patients who were excluded from the trial, or in populations too small to power a trial? The RWE study is the only way to answer those questions, and the platform's contribution is to make the data available and the methods reproducible.

---

## Drug Supply Chain

### Serialization and Track & Trace

Fabric tracks drug supply from manufacturer to clinical site:

| Stage | Data Points | Compliance |
|-------|------------|------------|
| Manufacturing | Batch/lot, expiry, release testing | GMP |
| Packaging | Serialization (DSCSA), aggregation | FDA DSCSA |
| Cold Chain | Temperature excursions, IoT sensors | GDP |
| Distribution | Chain of custody, shipment status | Track & Trace |
| Site Receipt | Kit reconciliation, inventory levels | ICH GCP |
| Returns/Destruction | Accountability logs | 21 CFR 312.62 |

### Why Cold Chain Is the Critical Path

The drug supply chain is the physical manifestation of the clinical trial, and the cold chain is its most fragile link. A temperature excursion — a shipment that warms above its labeled range — can render an entire batch of investigational product unusable, and the cost is not just the drug: it is the delay to the trial, the re-supply logistics, and the potential unblinding if the excursion is discovered after dosing. The IoT sensors on the shipments are the early-warning system, and the KQL queries in Eventhouse are the detection logic: a temperature reading outside the labeled range triggers an alert before the shipment reaches the site, which is the difference between a quarantined shipment and a dosed patient. The chain-of-custody tracking is the compliance layer — every handoff from manufacturer to site is logged, so a missing kit or a temperature excursion is traceable to the specific shipment and the specific handler. The value is in the prevention: a cold-chain excursion caught in transit is a logistics problem; one discovered at the site is a protocol deviation.

### Temperature Excursion Monitoring

IoT sensors on clinical supply shipments stream temperature data through
Fabric Eventstreams. KQL queries in Eventhouse detect excursions:

```kql
ColdChainTelemetry
| where Temperature > MaxThreshold or Temperature < MinThreshold
| summarize ExcursionDuration = sum(IntervalMinutes) by ShipmentId, BatchLot
| where ExcursionDuration > AllowedExcursionMinutes
| project ShipmentId, BatchLot, ExcursionDuration, Alert = "QUARANTINE"
```

---

## 21 CFR Part 11 Compliance

### Electronic Signatures

All data modifications in Fabric are governed by Part 11 requirements:

| Requirement | Implementation |
|-------------|---------------|
| Unique user identification | Entra ID with MFA, mapped to Fabric workspace roles |
| Signature manifestation | Audit log captures user principal name, timestamp, action |
| Signature linking | Delta Lake transaction log binds signature to data version |
| Authority checks | Workspace roles enforce separation of duties (data entry vs. approval) |

### Audit Trails

- **Delta Lake time travel:** Every transaction is versioned; `DESCRIBE HISTORY` provides full audit trail
- **Purview lineage:** End-to-end data lineage from source system to gold KPI
- **Immutable bronze:** Append-only ingestion preserves original records
- **SQL audit logs:** All workspace queries logged and retained for inspection period

### Validated Systems

| Validation Aspect | Approach |
|-------------------|----------|
| IQ (Installation Qualification) | Bicep IaC with deterministic deployment |
| OQ (Operational Qualification) | Automated test suite (pytest + Great Expectations) |
| PQ (Performance Qualification) | End-to-end pipeline validation with known test data |
| Change Control | Git-based CI/CD with approval gates |
| Periodic Review | Quarterly validation review with deviation tracking |

### Part 11 Compliant Storage

- Delta Lake provides ACID transactions and immutable versioning
- OneLake encryption at rest (AES-256) and in transit (TLS 1.2+)
- Customer-managed keys (CMK) for sensitive clinical data
- Data retention policies aligned with ICH E6 (25 years post-study)
- Geographic data residency controls per regulatory jurisdiction

---

## GxP Computerized System Validation

### ALCOA+ Principles

| Principle | Fabric Implementation |
|-----------|----------------------|
| **A**ttributable | Entra ID user mapping on every transaction |
| **L**egible | Standardized schemas, Purview business glossary |
| **C**ontemporaneous | Timestamps from source system preserved in bronze |
| **O**riginal | Append-only bronze layer maintains original records |
| **A**ccurate | Schema enforcement, Great Expectations validation |
| **+Complete** | Null checks, completeness scores per CRF page |
| **+Consistent** | Cross-domain referential integrity checks |
| **+Enduring** | Delta Lake with 25-year retention policy |
| **+Available** | OneLake with geo-redundant storage, BCDR plan |

### CSV (Computerized System Validation) Approach

```mermaid
flowchart TB
    subgraph GAMP["GAMP 5 Category 5 — Custom Application"]
        direction LR
        subgraph Spec["📝 Specification Phase"]
            direction LR
            URS["URS<br/>User Requirements"] --> FS["FS<br/>Functional Spec"] --> DS["DS<br/>Design Spec"]
        end
        subgraph Qual["✅ Qualification Phase"]
            direction LR
            IQ["IQ<br/>Installation Qual"] --> OQ["OQ<br/>Operational Qual"] --> PQ["PQ<br/>Performance Qual"]
        end
        DS -. derives .-> IQ
        Trace["🔗 Traceability Matrix<br/>links URS → all qualification tests"]
        URS --- Trace
        PQ --- Trace
    end

    style URS fill:#E1F5FE,color:#000
    style FS fill:#E1F5FE,color:#000
    style DS fill:#E1F5FE,color:#000
    style IQ fill:#C8E6C9,color:#000
    style OQ fill:#C8E6C9,color:#000
    style PQ fill:#C8E6C9,color:#000
    style Trace fill:#FFF9C4,color:#000
```

---

## Cost Analysis

### Monthly Cost Breakdown

| Component | Monthly Cost | Notes |
|-----------|-------------|-------|
| Fabric F64 Capacity | $16,320 | Reserved pricing, auto-pause evenings |
| Purview Governance | $3,500 | Data catalog, lineage, sensitivity labels |
| Entra ID P2 | $1,200 | MFA, conditional access, PIM |
| Azure Key Vault | $800 | CMK, secrets management |
| Eventstreams (cold chain IoT) | $2,100 | ~5M events/day |
| Monitoring + Alerting | $1,080 | Log Analytics, alert rules |
| DR / Geo-redundancy | $3,500 | Secondary region warm standby |
| Support (Unified) | $1,500 | Microsoft Unified Support allocation |
| **Total** | **~$30,000** | |

### ROI Calculation

| Benefit | Annual Value | Basis |
|---------|-------------|-------|
| Accelerated enrollment | $4.2M | 18% faster × $52K/day delay cost |
| Safety signal speed | $2.8M | Avoid 1 late-detected safety issue/year |
| Manual reconciliation savings | $1.4M | 2,400 analyst-hours × $580/hr loaded |
| Regulatory query reduction | $0.9M | 35% fewer FDA queries on data quality |
| Site performance optimization | $0.7M | 12% improvement in bottom-quartile sites |
| **Total Annual Benefit** | **~$10M** | |
| **Platform Annual Cost** | **~$360K** | |
| **ROI** | **~27:1** | |

---

## Implementation Timeline

| Phase | Duration | Deliverables |
|-------|----------|-------------|
| 1. Foundation | Weeks 1-4 | Fabric provisioning, Purview setup, IQ/OQ |
| 2. Bronze Integration | Weeks 5-8 | EDC, CTMS, Lab connectors; audit trail validation |
| 3. Silver SDTM | Weeks 9-12 | SDTM domain mappings, MedDRA coding pipeline |
| 4. Gold Analytics | Weeks 13-16 | Enrollment dashboards, safety signal detection |
| 5. Validation | Weeks 17-20 | PQ execution, CSV documentation, Part 11 assessment |
| 6. Go-Live | Week 21 | Production cutover, hypercare period |

---

## Key Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|-----------|
| 21 CFR Part 11 audit finding | High | Pre-deployment Part 11 gap assessment with QA |
| Source system API changes | Medium | Schema evolution with Delta Lake merge |
| Cross-border data transfer (GDPR) | High | Data residency controls, pseudonymization |
| Validation documentation gaps | Medium | Automated traceability matrix from CI/CD |
| Safety signal false positives | Low | Statistical thresholds + manual PV review gate |

---

## Power BI Dashboard: Trial Command Center

### Page 1: Enrollment Overview
- Enrollment curve (actual vs. planned) with confidence bands
- Screen failure funnel by study and site
- Geographic enrollment heat map
- Site activation timeline (Gantt)

### Page 2: Safety Surveillance
- AE incidence by MedDRA SOC (treemap)
- Signal detection scorecard (PRR, ROR)
- SAE reporting compliance gauge (% within CIOMS timelines)
- Drug-related AE trend (line chart by study month)

### Page 3: Site Performance
- Composite site score ranking (bar chart)
- Query resolution time distribution
- Data quality completeness matrix
- Protocol deviation rate by site tier

### Page 4: Drug Supply
- Cold chain temperature timeline
- Kit inventory by site (stock-out risk)
- Shipment status tracker
- Batch expiry calendar

---

## Data Flow & Table Schemas

The pharma pipeline follows the same medallion discipline as the other domains, but its analytical core is the clinical trial lifecycle: enrollment, safety, and supply. The domain spans six distinct operational systems (EDC, CTMS, IRT, ePRO, lab, and safety), and the analytical value is in joining them — a safety signal depends on the exposure data from IRT, the lab values from the central lab, and the adverse events from Argus, none of which live in the same system.

### Source Systems

Six operational systems feed the pipeline:

| Source | System | Content | Cadence |
|--------|--------|---------|---------|
| EDC | Medidata Rave | CRF data, queries, audit trail | Every 4 hours |
| CTMS | Oracle Siebel | Site milestones, payments, monitoring | Daily |
| IRT/IXRS | IRT | Randomization, drug supply, kits | Near-real-time |
| ePRO | Signant Health | Patient-reported outcomes | Daily |
| Central Lab | Quest/LabCorp | Lab results, reference ranges | Twice daily |
| Safety | Argus | AEs, SAEs, SUSARs | Near-real-time |

Each source lands raw in OneLake under `Files/landing/pharma/<source>/` exactly as received — append-only, no transformation — and the Bronze notebooks apply schema enforcement and metadata columns (`batch_id`, ingestion timestamp). The Bronze layer is the durable record; everything downstream is recomputable from it.

### Bronze → Silver

The Silver notebooks are where the domain semantics land. The EDC CRF data is mapped to SDTM-like domains (DM, AE, VS, LB, DS, EX), the adverse events are MedDRA-coded, and the visit-window compliance is checked. Because the sources are heterogeneous — a lab result from Quest and a CRF entry from Rave have nothing in common until they are mapped to the same subject and visit — the conformance work is the heart of the pipeline. The Silver layer is also where the quality gates run: a CRF page with missing required fields, or a visit outside the protocol window, is quarantined rather than silently propagated.

### Silver → Gold

The Gold notebooks aggregate the conformed Silver data into the analytical tables: enrollment curves, site performance scores, safety signal metrics, and supply-chain KPIs. Because the Gold tables are built from the same validated Silver data, an enrollment figure and a safety signal are two views of one record rather than two reconciliations. The Direct Lake semantic model sits on the Gold tables, so the Trial Command Center dashboard reflects new data as soon as the Gold notebook commits it.

---

## Operations & Monitoring

### Pipeline Health

The medallion notebooks log each run — row counts, duration, quarantine counts — to the pipeline execution log. The pharma feeds are a mix of near-real-time (IRT, safety) and batch (EDC, CTMS, lab), so the operational rhythm is a hybrid: the near-real-time feeds are monitored for latency, and the batch feeds for completeness. A missed EDC extract shows up as a gap in the expected 4-hour CRF volume; a failed safety feed surfaces as a schema-enforcement error with rejected records preserved in quarantine.

### Data Quality

The Silver layer carries the quality gates, backed by the Great Expectations suites. For pharma the meaningful checks are the ones that protect the regulatory submission:

- **Temporal consistency** — `visit_date` within the protocol window, and `ae_start_date <= ae_end_date`. A visit outside the window is a protocol deviation that must be flagged, not silently accepted.
- **MedDRA coding validity** — every adverse event must map to a valid PT and SOC. An uncoded event breaks the safety signal detection.
- **Referential integrity** — every `subject_id` must exist in the DM domain, and every `site_id` in the site master.

A suite failure blocks the Gold build, so a conformance break (a new MedDRA version that changes the PT-to-SOC mapping) is caught before it reaches a safety signal or a regulatory submission.

### Refresh Cadence

Because the model is Direct Lake, there is no dataset refresh to schedule — the dashboards reflect new Gold data as soon as the Gold notebook commits it. The operational schedule is the medallion pipeline itself, run on the cadence of the source extracts, with the safety signal detection on the near-real-time cadence the CIOMS timelines demand.

---

## Troubleshooting

### Enrollment curve doesn't match CTMS

**Symptom:** the enrollment dashboard shows a different number of enrolled subjects than the CTMS milestone report.
**Cause:** a subject who is randomized in IRT but not yet entered in EDC, or a screen failure that is counted in one system but not the other.
**Fix:** confirm the Silver enrollment table is joining IRT randomization to EDC entry on `subject_id`; a subject who is randomized but not yet entered should be counted as randomized, not enrolled.

### Safety signal fires on a known background event

**Symptom:** the disproportionality analysis flags an event that is common in the study population (e.g., headache in a migraine trial).
**Cause:** the background rate is not adjusted for the study population's baseline risk.
**Fix:** confirm the Gold safety table is using the correct comparator — the background rate should be the rate in the study population, not the general population.

### Dashboard suddenly slow

**Symptom:** the Trial Command Center visuals that were instant now take seconds.
**Cause:** the Direct Lake model has fallen back to DirectQuery.
**Fix:** check the Gold tables for a schema change that broke the Direct Lake mapping; a new column or a renamed field can force the fallback.

---

## Governance & Compliance

### Data Classification

Clinical trial data is among the most sensitive in the POC — it contains subject PII, medical history, and genomic data. The 21 CFR Part 11 section covers the electronic-signature obligation; the governance point here is that Bronze and Silver tables carry personal data and are tagged in Purview accordingly, with access scoped to clinical operations, biostatistics, and drug safety roles. Subject identifiers are pseudonymized with the `FABRIC_POC_HASH_SALT` pattern before they persist in Silver, and the Gold analytical tables aggregate away from individual subjects where the analysis allows.

### Lineage

End-to-end lineage is automatic: landing file → Bronze → Silver → Gold → Direct Lake model → report. For a safety signal or an enrollment figure, that lineage resolves back to the specific CRF entries and lab results that produced it — which matters when a regulatory submission is challenged or a safety signal is questioned.

### Retention

Retention is driven by the long tail of regulatory requirements: the Bronze tables retain 25 years because ICH E6 requires it, and the loss triangle is meaningless without the full development history. The retention columns in the Bronze inventory are not arbitrary — they are set to the regulatory retention horizon of each data type. Subject data subject to erasure follows the cascading-delete pattern in `notebooks/silver/41_gdpr_cascading_delete.py`, reconciled against the regulatory-retention obligation.

---

## Limitations & Data Caveats

- **Synthetic vs. real.** On the generator, enrollment curves, safety signals, and supply-chain patterns are realistic but invented — fine for demonstrating the architecture, not for real regulatory submissions.
- **Safety signals are triage, not adjudication.** A high PRR or ROR routes an event to the Drug Safety team for human review; it is not a finding of causality, and acting on the score alone would be both unfair and legally fraught.
- **Enrollment forecasts are model-driven.** The Bayesian enrollment forecast is sensitive to the prior assumptions; the point estimate should always be read with its credible interval.
- **SDTM mapping is approximate.** The Silver layer maps to SDTM-like domains, not full SDTM compliance; a real submission would require formal SDTM validation.

---

## Extending the Use Case

- **Real-time safety signal detection** — the disproportionality analysis is computed in batch; serving it at the point of data entry would surface signals before the next scheduled review.
- **Decentralized trial support** — the ePRO and IRT feeds already land; incorporating wearable and sensor data would support fully decentralized trials.
- **Cross-domain enrichment** — the conformed geography dimension joins against the weather and natural-resources domains for questions like site-selection optimization.
- **Copilot grounding** — the Gold enrollment and safety tables are prime grounding content for the repo's Copilot Chat, improving natural-language answers about trial performance.

Each extension reuses the existing medallion notebooks and conformed dimensions — adding a capability is an increment on the architecture, not a rebuild. That is the payoff for unifying the clinical trial lifecycle on one set of validated data: a new analytical question is answered by extending the existing Gold layer, not by reconciling yet another silo — which is, ultimately, the whole point of unifying the trial on one platform — one trial, many questions, and no reconciliation project standing between them — ever again, for any study, at any phase, in any therapeutic area, across every site and every subject the platform will ever touch, from first patient screened to final database lock and regulatory submission, end to end, without exception or gap, at every single step.

---

## References

1. FDA 21 CFR Part 11 - Electronic Records; Electronic Signatures
2. ICH E6(R2) - Good Clinical Practice
3. GAMP 5 - A Risk-Based Approach to Compliant GxP Computerized Systems
4. ICH E2B(R3) - Electronic Transmission of Individual Case Safety Reports
5. CDISC SDTM Implementation Guide v3.4
6. MedDRA Version 26.1 Introductory Guide
7. FDA Drug Supply Chain Security Act (DSCSA)
8. Microsoft Fabric Documentation - OneLake Security and Compliance
9. ISPE GAMP Good Practice Guide: Data Integrity
10. ICH E8(R1) - General Considerations for Clinical Studies

---

*Last Updated: 2026-04-27*
*Industry Vertical: Pharma & Life Sciences*
*Compliance Frameworks: 21 CFR Part 11, GxP, ICH GCP, GDPR, DSCSA*
