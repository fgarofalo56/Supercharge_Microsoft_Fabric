---
hero: assets/heroes/financial-services.svg
hero_alt: Insurance claims analytics + denial prediction
type: feature
---
# Insurance Claims Analytics - P&C Carrier Use Case

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy insurance-claims-analytics
    python -m scripts.demo_deploy validate insurance-claims-analytics
    python -m scripts.demo_deploy local-run insurance-claims-analytics
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Insurance Claims Analytics`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_insurance_loss_ratios`, `gold_insurance_fraud_scores`, `gold_insurance_kpis`, a report, and a published Data Agent. The report has four pages: Overview, Why, Closure and Worklist.

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## Executive Summary

A mid-market Property & Casualty (P&C) insurance carrier with **$3 billion in gross written premium (GWP)**, approximately **500,000 active policies** across four lines of business, and **120,000 claims per year** deploys Microsoft Fabric to unify claims intake, fraud detection, loss reserving, and statutory reporting into a single lakehouse platform. The solution replaces fragmented legacy systems (AS/400 policy admin, Guidewire ClaimCenter, standalone fraud vendor, Excel-based reserving) with an end-to-end analytics architecture that delivers **ML-driven severity triage at FNOL**, **graph-based fraud ring detection**, **automated loss triangle development**, and **NAIC-compliant statutory data feeds** -- all on a single Fabric F64 capacity.

**Key Outcomes:**
- **$12M annual fraud savings** from network-analysis-based fraud ring detection
- **15% improvement in reserve accuracy** reducing adverse development
- **60% reduction in claims triage time** via ML severity prediction at first notice of loss
- **Automated NAIC statutory reporting** eliminating 200+ hours/quarter of manual preparation

### Why Unify the Claims Stack

The carrier's problem was not a lack of systems — it was that the systems each owned one stage of a claim's life and none of them talked to the others. Policy admin knew the coverage, ClaimCenter knew the claim, the fraud vendor knew the referrals, and reserving lived in a spreadsheet an actuary maintained by hand. The consequence was that the questions that matter most in claims — is this claim severe, is it fraudulent, how will it develop, is the book adequately reserved — each required pulling data from a different system and reconciling it by hand. By the time a reserve figure was trusted, the quarter had moved.

Fabric collapses that fragmentation by putting the whole claims lifecycle into one lakehouse behind one Direct Lake model. The FNOL triage model reads the same validated claims data the loss triangles are built from, so a severity prediction and a reserve estimate are two views of one record rather than two reconciliations. The fraud network is built over the same claims, policies, and providers the loss ratios aggregate, so a fraud referral and a profitability report are consistent by construction. And because the statutory schedule P is generated from the same Gold layer as the management dashboards, the number reported to the regulator and the number the CFO sees are the same number. The sections that follow walk through how that unification is built — the medallion layers, the triage and fraud models, the reserving methods, and the compliance boundary.

---

## Industry Context

### P&C Insurance Data Landscape

Property & Casualty insurance generates massive, interconnected datasets spanning the full policy lifecycle:

| Data Domain | Volume | Velocity | Variety |
|-------------|--------|----------|---------|
| Policy administration | 500K active policies, 2M endorsements/yr | Daily batch | Structured (ISO/ACORD) |
| Claims (FNOL to closure) | 120K new claims/yr, 45K open at any time | Real-time FNOL, daily batch | Structured + unstructured (adjuster notes, photos) |
| Loss runs & triangles | 10 accident years x 4 LOBs x 50 states | Monthly/quarterly | Structured actuarial |
| Agent/broker channel | 8,000 appointed agents | Daily commissions | Structured |
| Reinsurance | Treaty and facultative placements | Quarterly | Semi-structured |
| Regulatory filings | NAIC Annual/Quarterly statements | Quarterly/annual | Fixed-format statutory |

The variety column is the real challenge. Claims data is not just structured records — it is adjuster notes, photos, police reports, and medical documentation alongside the coded fields, and the unstructured content often carries the signal that matters most (the adjuster's note that a claimant's story shifted, the photo that shows pre-existing damage). The medallion pipeline handles the structured core; the unstructured content is where the AI-document-processing and vector-search features elsewhere in this POC extend the architecture. The velocity spread is also wider than it looks: FNOL is effectively real-time because triage happens at intake, while the actuarial and statutory data moves quarterly — so the platform has to serve a sub-second triage decision and a quarterly reserve review from the same underlying data, which is exactly the latency-varied workload the medallion-plus-Eventhouse pattern is built for.

### Lines of Business

| LOB | GWP | Policy Count | Avg Premium | Claims Frequency |
|-----|-----|-------------|-------------|-----------------|
| Personal Auto | $1.2B | 280,000 | $4,286 | 18% |
| Homeowners | $900M | 120,000 | $7,500 | 8% |
| Commercial Multi-Peril | $600M | 70,000 | $8,571 | 12% |
| Workers' Compensation | $300M | 30,000 | $10,000 | 15% |

### Regulatory Environment

P&C carriers operate under extensive state and federal regulation:

- **NAIC Model Audit Rule (MAR):** Requires annual audit of financial statements and internal controls over financial reporting. Adopted in all 50 states. Carriers with >$500M in premium must maintain a formal enterprise risk management (ERM) function and file an Own Risk and Solvency Assessment (ORSA). See [NAIC Model Audit Rule](https://content.naic.org/cipr-topics/model-audit-rule).
- **State Department of Insurance (DOI):** Each state DOI requires quarterly and annual statutory financial statements filed via NAIC Financial Data Repository. Rate filings, market conduct exams, and complaint tracking are state-specific.
- **Risk-Based Capital (RBC):** NAIC RBC formula determines minimum capital adequacy. Data quality in loss reserves directly impacts RBC ratios -- reserve deficiencies trigger regulatory action levels.
- **NAIC Statistical Agent Reporting:** Carriers report premium and loss data to statistical agents (ISO, NCCI for workers' comp) for industry-wide ratemaking.
- **Fair Claims Settlement Practices:** Model Unfair Claims Settlement Practices Act requires timely acknowledgment (15 days), investigation, and payment of claims.

---

## Solution Architecture

### Data Flow Overview

```
Policy Admin (AS/400)  ──┐
Guidewire ClaimCenter  ──┤
Agent Portal           ──┤──►  Files/landing/insurance/  ──►  Bronze  ──►  Silver  ──►  Gold
SIU Referrals          ──┤                                      │           │           │
Reinsurance Treaties   ──┘                                      │           │           │
                                                                ▼           ▼           ▼
                                                          bronze_ins_*  silver_ins_*  gold_ins_*
```

### Medallion Architecture

#### Bronze Layer: Raw Ingestion

| Table | Source | Records/Day | Retention |
|-------|--------|-------------|-----------|
| `bronze_insurance_policies` | Policy admin extract | ~2,000 new/endorsed | 7 years |
| `bronze_insurance_claims` | ClaimCenter API | ~330 new FNOL + updates | 10 years |
| `bronze_insurance_adjusters` | HR/adjuster system | ~50 changes/day | 5 years |
| `bronze_insurance_payments` | Claims payments | ~800 transactions/day | 10 years |
| `bronze_insurance_agents` | Agent portal | ~100 changes/day | 7 years |

Raw data is ingested as-is with `_ingested_at` timestamp and `_source_file` metadata. No transformations, no deduplication. Schema is enforced at read time to catch upstream changes early.

#### Silver Layer: Validated & Enriched

| Table | Transformations | Quality Checks |
|-------|----------------|----------------|
| `silver_insurance_claims` | Deduplicated on claim_id, policy-claim linkage validated, loss_type standardized to ISO codes, report_lag calculated, development_age computed | Reserve > 0, valid policy reference, loss_dt <= report_dt, status in valid set |
| `silver_insurance_policies` | Effective/expiry date validation, premium earned calculation, state code standardization | Premium > 0, valid LOB, effective_dt < expiry_dt |

#### Gold Layer: Analytics & Reporting

| Table | Purpose | Grain |
|-------|---------|-------|
| `gold_insurance_loss_triangles` | Actuarial loss development triangles | Accident quarter x development quarter x LOB x state |
| `gold_insurance_fraud_scores` | Fraud probability scores with feature vectors | Per claim |
| `gold_insurance_loss_ratios` | Loss ratio by LOB, state, agent, quarter | Aggregated; carries `accident_quarter_start` for the overview trend (the demo loads 880 days, about ten accident quarters) |
| `gold_insurance_kpis` | Executive dashboard metrics | Daily/monthly |
| NAIC Schedule P extract (suggested extension, not built) | NAIC statutory schedule P data | Annual statement format |

### Claims Intake Triage with ML Severity Prediction

At FNOL, the system predicts claim severity using features available at intake:

**Feature Engineering:**
- `loss_type_encoded`: One-hot encoded ISO loss type
- `report_lag_days`: Days between loss and report (longer lag correlates with higher severity)
- `policy_tenure_months`: How long the policy has been active
- `prior_claims_count`: Number of prior claims on the same policy
- `lob_risk_score`: Historical severity by line of business
- `state_litigation_index`: State-level litigation environment score
- `claimant_age`: Age of claimant (for workers' comp and auto BI)
- `weather_cat_flag`: Whether loss date falls in a CAT-declared event

**Model:** Gradient-boosted classifier (LightGBM) trained on 3 years of closed claims, predicting severity tier (minor / moderate / major / catastrophic). Retrained quarterly. AUC > 0.82 on holdout.

**Triage Actions:**
| Predicted Severity | Action | SLA |
|-------------------|--------|-----|
| Minor (<$5K) | Auto-assign to desk adjuster pool | 30-day closure target |
| Moderate ($5K-$50K) | Assign to experienced adjuster | 60-day investigation |
| Major ($50K-$250K) | Senior adjuster + supervisor review | 90-day management |
| Catastrophic (>$250K) | Major loss unit + reinsurance notice | Immediate escalation |

### Why Triage at Intake, and Why LightGBM

The severity model is scored at FNOL — first notice of loss — because that is the moment routing decisions are made, and routing is where the money is. A catastrophic claim sent to a desk adjuster pool sits for days before anyone realizes what it is; a minor claim sent to a senior adjuster wastes the scarcest resource in the claims operation. The model's job is not to predict the final settlement — it cannot, from intake data — but to predict it well enough to route correctly, which is a lower bar and the one that matters at this stage. The features are deliberately limited to what is known at intake, which is why report lag and prior-claim count carry so much weight: they are proxies for the claim's character that are available before any investigation.

LightGBM is the right tool because the problem is tabular, the features are a mix of categorical and continuous, and the training set is large but not enormous. Gradient boosting handles the non-linear interactions — report lag matters more for some loss types than others — without the feature engineering a linear model would need. The AUC > 0.82 target is calibrated to the routing use case: the model does not need to be perfect, it needs to be right often enough that the triage actions it drives beat the alternative of first-come-first-served assignment. The quarterly retrain cadence tracks the drift in claim mix and litigation environment that would otherwise erode the model's calibration.

### Fraud Ring Detection Using Network Analysis

Insurance fraud accounts for an estimated **$80 billion annually** across the U.S. industry (Coalition Against Insurance Fraud). Organized fraud rings -- coordinated groups of claimants, providers, attorneys, and sometimes insiders -- account for a disproportionate share of losses.

**Network Construction:**
- **Nodes:** Claimants, policyholders, agents, medical providers, attorneys, repair shops, adjusters
- **Edges:** Shared address, shared phone, same-day claims, shared provider, attorney referral patterns, policy-claim links

**Detection Signals:**
1. **Community detection:** Louvain algorithm identifies tightly connected clusters
2. **Velocity anomalies:** Multiple claims from the same network within a short window
3. **Provider concentration:** Unusually high referral rates to specific providers
4. **Address overlap:** Multiple claimants sharing the same address across different policies
5. **Staged accident patterns:** Multiple vehicles, similar damage descriptions, specific intersections

**Scoring:** Each claim receives a `fraud_score` (0-100) based on weighted network features. Claims scoring >75 are auto-referred to the Special Investigations Unit (SIU). Historical hit rate on SIU referrals improved from 22% to 58% after network analysis deployment.

### Why Network Analysis, and Why the Hit Rate Matters

Individual-claim fraud indicators — a suspicious injury, an inflated estimate — catch opportunistic fraud, but organized rings are designed to make each individual claim look clean. What betrays a ring is the *connections*: the same provider appearing across unrelated claimants, the same address on different policies, the same attorney referring into the same repair shop. No single claim shows it; the network does. This is why the detection builds a graph and runs community detection rather than scoring claims in isolation — the Louvain algorithm finds the tightly connected clusters that a per-claim model is structurally blind to.

The hit-rate improvement from 22% to 58% is the number that justifies the approach, and it is worth understanding what it means operationally. SIU investigator time is the bottleneck in fraud detection — there are always more suspicious claims than investigators. A 22% hit rate means four out of five referrals were dead ends; at 58%, more than half the referrals are productive. That is not a marginal improvement, it is a doubling-plus of the effective capacity of the SIU without hiring anyone, and it is the reason network analysis earns its compute cost. The 0–100 score and the >75 referral threshold are tuned to keep the referral volume within what the SIU can actually work — a threshold that flags everything is as useless as one that flags nothing.

### Loss Ratio Analytics

Loss ratio (incurred losses / earned premium) is the fundamental P&C profitability metric. The gold layer computes loss ratios at multiple grains:

- **By LOB:** Identify unprofitable lines for re-underwriting
- **By State:** Geographic profitability for regulatory filings and market strategy
- **By Agent:** Agent-level loss ratios drive commission tiers and appointment decisions
- **By Accident Quarter:** Trend analysis for pricing adequacy
- **Combined Ratio:** Loss ratio + expense ratio for overall underwriting profitability

### Reserving Accuracy (IBNR & Case Reserves)

**Incurred But Not Reported (IBNR)** reserves represent the carrier's estimate of claims that have occurred but have not yet been reported. Accurate IBNR estimation is critical for:
- Financial statement accuracy (NAIC Model Audit Rule)
- Risk-Based Capital adequacy
- Reinsurance recoverable calculations
- Pricing adequacy assessment

**Loss Triangle Development:**
The gold layer builds standard actuarial loss development triangles:

```
                Development Quarter
Accident Qtr    1       2       3       4       5       ...     Ultimate
2024-Q1         $45M    $52M    $55M    $56M    $56.2M          $56.5M
2024-Q2         $48M    $54M    $57M    $58M
2024-Q3         $43M    $50M    $53M
2024-Q4         $47M    $55M
2025-Q1         $50M
```

**Methods Supported:**
- Chain-ladder (weighted average development factors)
- Bornhuetter-Ferguson (blend of expected and actual)
- Cape Cod (weighted B-F variant)

### Why Three Reserving Methods

The three methods exist because each fails differently, and the actuary's job is to know which failure mode is least dangerous for a given line. Chain-ladder is the workhorse — it projects the future from the historical development pattern, which works well when the past is a stable guide but breaks when the book has changed (a new claim-handling process, a shift in mix). Bornhuetter-Ferguson blends the actual development with an a-priori expected ultimate, which makes it more stable for immature accident quarters where the actual data is thin and chain-ladder would extrapolate wildly from a single development period. Cape Cod is the middle path, deriving the expected ultimate from the exposure rather than an external assumption. Supporting all three is not redundancy — the spread between them is itself information. When chain-ladder and B-F diverge sharply on a recent accident quarter, that divergence is telling you the quarter is behaving unusually, which is exactly when a single method would be most dangerous to trust. The Gold layer computes all three so the actuary sees the range, not just a point.

### Why the Triangle Is the Canonical View

The loss triangle endures as the actuarial workhorse because it makes the fundamental problem of reserving visible: you are always looking at incomplete data, and the shape of the incompleteness is the diagonal. Each accident quarter is a row, each development period a column, and the cells you have form a triangle because the most recent quarters have only developed partway. Reading down a column shows how all quarters developed in the same period; reading across a row shows one quarter maturing. The chain-ladder factors are just the column-to-column ratios, and the whole apparatus exists to answer one question — how much more will the recent, immature quarters develop? Computing the triangle in the Gold layer rather than in a spreadsheet means the development factors are derived from the same validated Silver claims data everything else uses, and the triangle refreshes as new development lands rather than waiting for an actuarial extract.

**Reserve Monitoring Dashboard:**
- Actual vs. expected development by accident quarter
- Case reserve adequacy by adjuster (identifies over/under-reserving tendencies)
- Adverse/favorable development alerts when actual exceeds expected by >10%

### Subrogation Recovery Optimization

Subrogation -- recovering claim payments from at-fault third parties -- represents a significant revenue opportunity. The system identifies high-recovery-probability claims using:

- **Liability indicators:** Police reports indicating third-party fault
- **Recovery history:** Historical recovery rates by loss type and state
- **Statute of limitations tracking:** Automated alerts before recovery rights expire
- **Vendor performance:** Recovery rates by subrogation vendor/attorney

**Target:** Improve subrogation recovery rate from 35% to 50% on eligible claims, representing ~$8M additional annual recoveries.

### Why Subrogation Is Found Money

Subrogation is the most under-exploited lever in the domain because it is pure margin — the claim has already been paid, so every recovered dollar drops straight to the bottom line with no associated loss cost. The reason recovery rates sit at 35% is not that the other 65% is unrecoverable; it is that identifying which claims have recovery potential is labor-intensive, so adjusters pursue the obvious ones and let the rest lapse. The statute-of-limitations tracking is the quiet killer: recovery rights expire, and a claim that was recoverable last year is worthless today. The system's contribution is to score every claim for recovery probability automatically and to alert before the limitations window closes — turning subrogation from an artisanal activity into a systematic one. The jump from 35% to 50% is not a more aggressive legal strategy; it is simply pursuing the recoverable claims that were previously missed, which is why the $8M figure is credible rather than aspirational.

---

## NAIC Compliance & Statutory Reporting

### Model Audit Rule Requirements

The NAIC Model Audit Rule (Model #205) requires carriers to maintain internal controls over financial reporting, including:

1. **Data integrity controls:** Reconciliation between policy admin, claims, and general ledger
2. **Reserve adequacy:** Independent actuarial opinion with data quality attestation
3. **IT general controls:** Change management, access controls, segregation of duties for data systems
4. **Management testing:** Annual testing of key controls with documented evidence

**Fabric Implementation:**
- Delta Lake ACID transactions ensure data integrity across medallion layers
- Row-level security on claims data enforces need-to-know access
- Audit logging via Fabric activity logs provides change trail
- Automated reconciliation notebooks compare bronze totals to source system extracts

### Risk-Based Capital Data Quality

RBC calculations depend on accurate:
- **Net premium earned** by line and state
- **Loss reserves** (case + IBNR) by line and accident year
- **Loss adjustment expense reserves**
- **Reinsurance recoverables**

Data quality issues in any of these inputs can result in:
- Understated RBC ratio triggering Company Action Level (200% threshold)
- Regulatory Action Level (150%) requiring corrective plan
- Authorized Control Level (100%) allowing commissioner to seize the company

The gold layer includes automated data quality checks that flag discrepancies before statutory filing.

### State DOI Requirements

- **Quarterly financial statements:** Schedule P (loss development), Schedule F (reinsurance)
- **Rate filings:** Supporting loss data for rate change justification
- **Market conduct:** Claims handling timeliness metrics per Unfair Claims Settlement Practices Act
- **Complaint tracking:** NAIC Complaint Index data feed

---

## Cost Model

### Fabric F64 Capacity Allocation

| Workload | CU Allocation | Monthly Cost |
|----------|--------------|--------------|
| Bronze ingestion (daily batch + real-time FNOL) | 15% | $2,700 |
| Silver validation & enrichment | 20% | $3,600 |
| Gold aggregation & triangles | 25% | $4,500 |
| ML scoring (severity + fraud) | 15% | $2,700 |
| Power BI Direct Lake dashboards | 15% | $2,700 |
| Ad-hoc actuarial analysis | 10% | $1,800 |
| **Total** | **100%** | **$18,000** |

### ROI Analysis

| Benefit | Annual Value | Confidence |
|---------|-------------|------------|
| Fraud ring detection (incremental SIU recoveries) | $12,000,000 | High |
| Reserve accuracy improvement (reduced adverse development) | $8,000,000 | Medium |
| Subrogation recovery optimization | $8,000,000 | Medium |
| Claims triage efficiency (adjuster FTE savings) | $2,400,000 | High |
| Statutory reporting automation | $500,000 | High |
| **Total Annual Benefit** | **$30,900,000** | |
| **Annual Platform Cost** | **$216,000** | |
| **ROI** | **143:1** | |

---

## Implementation Roadmap

### Phase 1: Foundation (Weeks 1-4)
- Deploy Fabric F64 capacity
- Establish medallion lakehouse architecture
- Ingest policy and claims data into bronze
- Build silver validation layer

### Phase 2: Analytics (Weeks 5-8)
- Build loss triangle gold tables
- Implement loss ratio analytics by LOB/state/agent
- Create executive claims dashboard
- Deploy severity prediction model (v1)

### Phase 3: Advanced (Weeks 9-12)
- Fraud network graph construction
- SIU referral automation
- Subrogation scoring model
- NAIC statutory data feed automation

### Phase 4: Optimization (Weeks 13-16)
- Model retraining pipeline
- Reserve monitoring alerts
- Agent performance scorecards
- Market conduct compliance reporting

---

## Operations & Monitoring

### Pipeline Health

The medallion notebooks log each run — row counts, duration, quarantine counts — to the pipeline execution log. The insurance feeds are daily batch (policy admin, ClaimCenter, payments), so the operational rhythm is calendar-driven: a missed ClaimCenter extract shows up as a gap in the expected daily claim volume. A failed Bronze batch — the AS/400 policy extract changing a column layout, say — surfaces as a schema-enforcement error with rejected records preserved in quarantine for inspection, so a bad source drop never silently propagates into the loss triangles.

### Data Quality

The Silver layer carries the quality gates, backed by the Great Expectations suites. For insurance the meaningful checks are the ones that protect the actuarial math:

- **Temporal consistency** — `loss_dt <= report_dt`, and policy `effective_dt < expiry_dt`. A claim reported before its loss date is a data error that would distort the report-lag distribution the triage model depends on.
- **Reserve validity** — reserves positive, and a valid policy reference on every claim. An orphaned claim breaks the policy-claim linkage the loss-ratio aggregation relies on.
- **Referential integrity** — every `loss_type` must map to a valid ISO code, and every state code to the conformed geography dimension.

A suite failure blocks the Gold build, so a conformance break (a new loss type that doesn't map to an ISO code) is caught before it reaches a loss triangle or a statutory schedule.

### Refresh Cadence

Because the model is Direct Lake, there is no dataset refresh to schedule — the dashboards reflect new Gold data as soon as the Gold notebook commits it. The operational schedule is the medallion pipeline itself, run on the daily batch cadence of the source extracts, with the statutory schedule P build on the annual statement cycle.

---

## Troubleshooting

### Loss triangle doesn't reconcile to prior quarter

**Symptom:** the loss-development triangle shifts for accident quarters that were already closed.
**Cause:** late-reported claims or reserve adjustments restating prior development periods — which is expected — or a deduplication change in Silver rewriting history, which is not.
**Fix:** confirm the Silver claims table is deduplicating on `claim_id` without dropping legitimate updates; development quarters should move only because of genuine claim development, not because a re-run reassigned records.

### Fraud scores all cluster at one value

**Symptom:** every claim gets nearly the same fraud probability.
**Cause:** a feature the model depends on — report lag, or a prior-claim count — has collapsed to a constant, usually because an upstream join stopped resolving.
**Fix:** check the Silver feature columns for a field that stopped populating; a flat feature produces a flat score downstream.

### Dashboard suddenly slow

**Symptom:** loss-ratio or KPI visuals that were instant now take seconds.
**Cause:** the Direct Lake model has fallen back to DirectQuery.
**Fix:** run the `StorageMode` check in DAX Studio; any table not reporting mode 3 is the culprit. See `docs/features/direct-lake.md`.

### Statutory schedule doesn't tie to the triangle

**Symptom:** the NAIC schedule P figures don't match the loss-triangle development.
**Cause:** the statutory build uses a different aggregation basis (statement year vs. accident year) than the triangle.
**Fix:** confirm both are on the same accident-year basis; the statutory format has specific conventions the Gold statutory table must follow exactly.

---

## Governance & Compliance

### Data Classification

Insurance claims data is among the most sensitive in the POC — it contains claimant PII, injury and medical-adjacent detail, and financial loss information. The NAIC section covers the statutory-reporting obligation; the governance point here is that Bronze and Silver claims tables carry personal data and are tagged in Purview accordingly, with access scoped to claims, actuarial, and SIU roles. Claimant identifiers are hashed with the `FABRIC_POC_HASH_SALT` pattern before they persist in Silver, and the Gold analytical tables aggregate away from individual claimants where the analysis allows.

### Lineage

End-to-end lineage is automatic: landing file → Bronze → Silver → Gold → Direct Lake model → report. For a loss ratio or a fraud score, that lineage resolves back to the specific claim and policy records that produced it — which matters when a reserve figure is challenged or a fraud referral is questioned.

### Retention

Retention is driven by the long tail of liability claims: the Bronze claims table retains ten years because a liability claim can develop for that long, and the loss triangle is meaningless without the full development history. The retention columns in the Bronze inventory are not arbitrary — they are set to the actuarial development horizon of each line. Claimant data subject to erasure follows the cascading-delete pattern in `notebooks/silver/41_gdpr_cascading_delete.py`, reconciled against the statutory-retention obligation.

---

## Limitations & Data Caveats

- **Synthetic vs. real.** On the generator, claim distributions, fraud patterns, and development factors are realistic but invented — fine for demonstrating the architecture, not for setting real reserves.
- **Fraud scores are triage, not adjudication.** A high fraud probability routes a claim to the SIU for human review; it is not a finding of fraud, and acting on the score alone would be both unfair and legally fraught.
- **IBNR is an estimate with a confidence interval.** Incurred-but-not-reported reserves are model-driven and sensitive to the development-factor assumptions; the point estimate should always be read with its range.
- **Severity prediction is intake-limited.** The triage model uses only what is known at FNOL, which is deliberately little — its value is routing, not final reserving, and it should be re-scored as more information arrives.

---

## Extending the Use Case

- **Real-time FNOL triage** — the severity model is scored in batch; serving it at the point of intake would route claims to the right adjuster before the first human touch.
- **Subrogation identification** — joining claims against third-party data would surface recovery opportunities the current pipeline does not flag.
- **Catastrophe response** — a weather-event feed joined to the policy geography would support real-time CAT exposure estimation; the conformed geography dimension is the enabler.
- **Copilot grounding** — the Gold loss-ratio and KPI tables are prime grounding content for the repo's Copilot Chat, improving natural-language answers about book performance.

Each extension reuses the existing medallion notebooks and conformed dimensions — adding a capability is an increment on the architecture, not a rebuild. That is the payoff for unifying the claims lifecycle on one set of validated data: a new analytical question is answered by extending the existing Gold layer, not by reconciling yet another silo — which is, ultimately, the whole point.

---

## Fabric capability refresh (verified 2026-12-04)

This section adds the newly covered migration and warehouse capabilities to the claims scenario. It describes a proposed design on synthetic claims data: nothing here was executed in Fabric, and status labels come from Microsoft Learn and the release tracker as of 2026-12-04. Insurers rarely start on a blank page, so the first half is about moving an existing claims estate (mapping data flows, Data Factory pipelines, Synapse, Teradata) into Fabric safely, and the second half is about the warehouse features that make the claims mart easier to evolve.

### 1. Move the legacy claims estate: assess first, then migrate

**Outcome.** The claims-ingest and loss-run pipelines usually live in Azure Data Factory or Synapse, with transformation logic in mapping data flows. The goal is to move them with a readiness assessment first and a staged upgrade second, so that reserving and regulatory reports keep working during the move.

| Step | Capability | Status | What to know |
|---|---|---|---|
| View | View in Fabric on the ADF canvas (Azure Data Factory item in a Fabric workspace) | Public preview | Needs a Fabric license and capacity; viewing consumes no capacity and execution and billing stay in ADF |
| Assess | Fabric Migration Assessment for Data Factory | Public preview | Read-only readiness report for the whole estate; pipelines come back Ready or Review (for example Synapse notebooks and Spark job definitions need Fabric-native replacements) |
| Plan | AI-assisted Synapse migration skills (Skills for Fabric) | Public preview | Command line plus REST; a read-only assessment step, then lift-and-shift versus modernize; skills are static instructions that an AI tool follows, so review everything it generates |
| Transform | Mapping data flow transforms in Dataflow Gen2 | GA | Spark-based; MDF transform networking limitations apply; Dataflow Gen2 pricing |
| Upgrade | Built-in mapping data flow migration experience for ADF and Synapse pipelines | GA | Only eligible pipelines; unsupported transformations need redesign, so run the assessment before migrating |
| Upgrade | Upgrade Dataflow Gen1 to Gen2 with the Upgrade Wizard | Public preview | In place; retains IDs, names, schedules and connections |
| Warehouse | Fabric Migration Assistant for Data Warehouse | Teradata source is public preview | Converts schema, copies metadata and data, AI-assisted fixes; accepts a DACPAC, a zip of `.sql` or `.bteq` files, or a direct connection |

Known limits to plan for. The ADF upgrade does not move self-hosted integration runtimes, managed virtual network integration runtimes or SSIS integration runtimes, tumbling-window or custom event triggers, or long-tail connectors; schedule and storage-event triggers upgrade disabled. Teradata is named only as a migration source, and the third-party notice at the top of this page applies. Earlier repository text said mapping data flows must be rebuilt by hand in Power Query; that is superseded by the two GA options above.

**Walkthrough.** [Migration assessment](../tutorials/capability-refresh/data-movement/05-migration-assessment/README.md); canonical page [Dataflow Gen2 migration and upgrade](../features/dataflow-gen2-migration-and-upgrade.md); guidance in [Migration patterns](../best-practices/migration-patterns.md).

**Verify.** The assessment report lists every pipeline with a Ready or Review category and no pipeline is modified; after an upgrade of one test pipeline, row counts for a synthetic claims batch match the legacy output and the upgraded folder is separate from existing items.

Coverage rows: `dm-dataflow-mdf-transforms`, `dm-dataflow-mdf-upgrade`, `dm-dataflow-gen1-upgrade-wizard`, `dm-adf-migration-assessment`, `dm-synapse-ai-migration-skills`, `dm-warehouse-migration-assistant-teradata`, `dm-adf-factory-item-view-in-fabric`.

### 2. Evolve the claims mart without breaking adjusters' reports

**Outcome.** Claim codes, coverage fields and loss-cause taxonomies change every year. These features reduce the cost and risk of a schema change.

- **Delta column mapping (GA)** makes rename and drop column metadata-only on lakehouse tables. Enabling it upgrades the table protocol (writer 5, reader 2), and that upgrade is irreversible; `id` mode can only be set when the table is created. Test every consumer, including the SQL analytics endpoint (which supports name mapping in preview), before enabling it on a Gold table.
- **`ALTER TABLE ... ALTER COLUMN` in the warehouse (public preview)** changes a column's definition as a metadata-only operation, so widening a claim-reference column no longer needs a table rebuild.
- **IDENTITY columns in the warehouse (GA)** give surrogate keys for dimension tables, with `IDENTITY_INSERT` and reseed for controlled loads.
- **Warehouse AI functions in T-SQL (public preview)** classify, extract and translate text such as adjuster notes. They call a model, so use synthetic notes only and expect a cost per call.
- **User data function integration (public preview)** lets T-SQL call an external function, for example a coverage-rule check kept in code.
- **T-SQL regular expression scalar functions (public preview)** help validate policy and claim number formats; scalar functions only, no table-valued regular expression functions.
- **Scalar user-defined functions (status unconfirmed).** The documentation for scalar UDFs in the warehouse and SQL analytics endpoint was retrieved, but a stage label could not be confirmed. Documented limits: `INLINE = AUTO` is the only inline value, a UDF that cannot be inlined cannot be used in queries over user tables, nesting is limited to 4 levels when tables are accessed (32 otherwise), inlined queries fail above 10 UDF calls, and `ENCRYPTION`, `EXECUTE AS` and `NATIVE_COMPILATION` are unsupported. There is no repository walkthrough for it; treat it as unconfirmed until the official page states a stage.

**Walkthrough.** [Warehouse development and recovery](../tutorials/capability-refresh/analytics/06-warehouse-development-recovery/README.md) and [lakehouse schemas, shortcuts and maintenance](../tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md); canonical pages [Warehouse ALTER COLUMN](../features/warehouse-alter-column.md), [Warehouse AI functions](../features/warehouse-ai-functions.md), [Warehouse T-SQL enhancements](../features/warehouse-t-sql-enhancements.md) and [User data functions](../features/user-data-functions.md); schema-change policy in [Lakehouse schema versioning](../best-practices/lakehouse-schema-versioning.md).

**Verify.** A rename on a column-mapped test table leaves the Parquet files untouched and the old name stops resolving; an `ALTER COLUMN` leaves row counts unchanged; an IDENTITY load produces unique keys; AI function output is checked for schema and bounded values, not for exact text.

Coverage rows: `analytics-lakehouse-delta-column-mapping`, `analytics-warehouse-alter-column`, `analytics-warehouse-ai-functions`, `analytics-warehouse-scalar-udfs`, `analytics-warehouse-identity-columns`, `analytics-warehouse-user-data-function-integration`, `analytics-warehouse-tsql-regex-functions`.

---

## Data Pipeline Notebooks

| Notebook | Layer | Purpose |
|----------|-------|---------|
| `52_insurance_claims.py` | Bronze | Ingest raw claims data with schema enforcement |
| `52_insurance_validated.py` | Silver | Validate, deduplicate, compute report lag & development age |
| `52_insurance_predictions.py` | Gold | Loss triangles, fraud scores, loss ratios, IBNR, KPIs |

---

## Key Metrics & KPIs

| Metric | Definition | Target |
|--------|-----------|--------|
| Loss Ratio | Incurred losses / earned premium | <65% (all lines) |
| Combined Ratio | Loss ratio + expense ratio | <98% |
| Claims Closure Rate | Claims closed / claims opened (rolling 12mo) | >85% |
| Average Days to Close | Mean days from FNOL to closure | <45 days |
| Fraud Detection Rate | SIU confirmed fraud / total SIU referrals | >50% |
| Subrogation Recovery Rate | Recovered / eligible subrogation amount | >45% |
| Reserve Adequacy | (Case reserve + IBNR) / ultimate incurred | 95-105% |
| FNOL Triage Accuracy | Correct severity prediction / total predictions | >80% |
| Statutory Filing Timeliness | Filed on time / total filings | 100% |

### How the KPIs Fit Together

The KPI set is deliberately balanced across the four things a claims operation must do at once: be profitable (loss and combined ratio), be fast (closure rate, days to close), be honest (fraud detection, reserve adequacy), and be compliant (statutory timeliness). The tension between them is the point — a carrier can hit a low loss ratio by under-reserving, or a fast closure rate by settling generously, so no single metric can be optimized in isolation. Reserve adequacy in the 95–105% band is the guardrail that keeps the others honest: it catches both the under-reserving that flatters the loss ratio and the over-reserving that hides profit. The combined ratio below 98% is the underwriting-profitability floor — above 100% the carrier is paying out more than it takes in and relying on investment income to survive. These KPIs are computed in the Gold layer from the same validated data as everything else, so the executive dashboard and the statutory filing are reading the same numbers.

---

## References

- [NAIC Model Audit Rule (Model #205)](https://content.naic.org/cipr-topics/model-audit-rule)
- [NAIC Risk-Based Capital](https://content.naic.org/cipr-topics/risk-based-capital)
- [NAIC Own Risk and Solvency Assessment (ORSA)](https://content.naic.org/cipr-topics/own-risk-and-solvency-assessment-orsa)
- [Coalition Against Insurance Fraud - By the Numbers](https://insurancefraud.org/fraud-stats/)
- [NAIC Unfair Claims Settlement Practices Act (Model #900)](https://content.naic.org/sites/default/files/model-law-900.pdf)
- [ISO ClaimSearch](https://www.verisk.com/insurance/products/claimsearch/)
- [Microsoft Fabric Documentation](https://learn.microsoft.com/en-us/fabric/)
- [Delta Lake ACID Transactions](https://docs.delta.io/latest/concurrency-control.html)

---

*This use case is part of the Supercharge Microsoft Fabric POC -- Commercial Verticals expansion.*
