---
hero: assets/heroes/financial-services.svg
hero_alt: Real-time fraud detection + AML
type: feature
---
# Financial Services: Real-Time Fraud Detection & Regulatory Compliance

!!! example "Deploy this demo"
    ```bash
    python -m scripts.demo_deploy deploy financial-fraud-detection
    python -m scripts.demo_deploy validate financial-fraud-detection
    python -m scripts.demo_deploy local-run financial-fraud-detection
    ```
    **Prerequisites:** `az login`, the `DEMO_*` and `FABRIC_POC_HASH_SALT` environment variables from the [toolkit README](https://github.com/fgarofalo56/Supercharge_Microsoft_Fabric/blob/main/scripts/demo_deploy/README.md), and Docker for `local-run`.

    **Creates:** workspace `UC - Financial Fraud Detection`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_fraud_scores`, `gold_aml_alerts`, `gold_daily_fraud_summary`, a report, and a published Data Agent. The report has four pages: Overview, Why, Alerts and Worklist.

!!! info "Third-party references — publicly sourced, good-faith comparison"
    This page references non-Microsoft products and services. That information is drawn from each vendor's **publicly available documentation** and is offered for honest, good-faith comparison only. This is a personal project written from a Microsoft Fabric and Azure perspective; it does **not** claim expertise in, or authority over, any third-party product, and nothing here is an official statement by, or endorsed by, those vendors. Capabilities, pricing, and features change often — always verify against the vendor's current official documentation. Where a third-party offering is the stronger choice, we say so plainly.

## Executive Summary

This use case demonstrates how a mid-tier commercial bank with **$45 billion in assets under management (AUM)** and **2 million retail accounts** leverages Microsoft Fabric to unify real-time fraud detection, anti-money laundering (AML) monitoring, credit risk scoring, and regulatory reporting into a single analytics platform. The architecture replaces a fragmented legacy stack of batch-oriented statistical-modeling tools, siloed data warehouses, and manual reconciliation processes with a modern lakehouse that delivers sub-second fraud decisioning and continuous compliance.

### Key Outcomes

| Metric | Before Fabric | After Fabric | Improvement |
|--------|--------------|--------------|-------------|
| Card fraud detection latency | 45 seconds | < 2 seconds | 95% faster |
| False-positive rate | 12% | 3.8% | 68% reduction |
| Annual fraud losses | $18.2M | $8.1M | $10.1M savings |
| AML alert triage time | 4.2 hours | 38 minutes | 85% faster |
| Regulatory report prep | 3 weeks | 2 days | 90% faster |
| Data platform cost | $1.2M/year | $300K/year | 75% reduction |

### Why Unify Fraud, AML, and Risk

The bank's problem was not a shortage of fraud tools — it was that fraud detection, AML monitoring, credit risk, and regulatory reporting each ran on their own system with their own copy of the transaction data, and none of them agreed. The fraud team scored transactions in one system, the AML team monitored the same transactions in another, and the regulatory reports were assembled from a third. The consequence was that the questions that matter most — is this transaction fraudulent, is it laundering, does it belong on a CTR, what is the bank's exposure — each required reconciling a different extract, and the reconciliation was always a reporting cycle behind the fraud.

Fabric collapses that fragmentation by putting every transaction into one lakehouse behind one Direct Lake model. The Tier-1 fraud rules, the Tier-2 ML scores, and the AML alerts all read the same validated Silver transactions, so a fraud decline and an AML alert on the same transaction are two views of one record rather than two reconciliations. And because the regulatory reports are generated from the same Gold layer as the fraud dashboards, the number reported to the regulator and the number the fraud team sees are the same number. The sections that follow walk through how that unification is built — the two-tier scoring architecture, the compliance mapping, the pipeline, and the operating model that keeps it current.

---

## Industry Context

### The Financial Services Challenge

Financial institutions face a converging set of pressures:

1. **Fraud escalation** - Card-not-present (CNP) fraud grew 30% YoY to $9.49B in US losses (Nilson Report 2025). Real-time authorization decisioning is table stakes.
2. **Regulatory burden** - Banks must comply with BSA/AML (31 CFR 1020), SOX Section 404, PCI DSS v4.0, Basel III capital adequacy, and GLBA privacy requirements simultaneously.
3. **Stress testing mandates** - CCAR and DFAST require banks with >$10B assets to run quarterly macro-economic scenario analyses across the full loan portfolio.
4. **Legacy modernization** - Many mid-tier banks still run 15-20 year old statistical-modeling and data-warehouse stacks built before real-time ML scoring or streaming ingestion were common; those platforms remain capable for their original batch workloads but were not designed for sub-second decisioning.

### Regulatory Framework

| Regulation | Citation | Fabric Capability |
|-----------|----------|-------------------|
| Bank Secrecy Act (BSA) | 31 CFR 1020 | Eventstream + KQL for real-time CTR/SAR monitoring |
| SAR Filing | 12 CFR 21.11 (OCC) | Automated suspicious activity detection in Gold layer |
| Currency Transaction Reports | 31 CFR 1010.311 | Aggregation of cash transactions >$10,000 per customer per day |
| PCI DSS v4.0 | Req 3.4, 3.5 | Column-level encryption, tokenized PAN, audit logging |
| SOX Section 404 | 15 USC 7262 | Data lineage via Purview, immutable audit trail in Bronze |
| Basel III | 12 CFR 217 | Credit risk weighted asset calculation in Gold notebooks |
| GLBA (Privacy) | 15 USC 6801 | OneLake security, workspace RBAC, sensitivity labels |
| DFAST / CCAR | 12 CFR 252 | Stress testing data pipelines with scenario parameters |
| FFIEC Guidance | IT Examination Handbook | Monitoring & observability dashboards |
| UDAAP | 12 CFR 1036 | Fair lending analytics in Gold layer |

---

## Architecture

### System Overview

```
+---------------------+     +--------------------+     +-------------------+
|   Card Networks     |     |   Core Banking     |     |   Wire/ACH        |
|   (Visa, MC, etc.)  |     |   (FIS/Fiserv)     |     |   (FedWire/NACHA) |
+--------+------------+     +--------+-----------+     +--------+----------+
         |                           |                          |
         v                           v                          v
+--------+---------------------------+---------------------------+----------+
|                        Azure Event Hub / Eventstream                       |
|                    (Card auth events, wire transfers, ACH)                 |
+--------+---------------------------+---------------------------+----------+
         |                           |                          |
         v                           v                          v
+--------+---------------------------+---------------------------+----------+
|                              EVENTHOUSE                                    |
|   Hot path: velocity checks, geo-anomaly detection, amount spike          |
|   KQL real-time queries with 30-second materialized views                 |
+--------+-----------------------------------------------------------------+
         |
         v
+--------+-----------------------------------------------------------------+
|                          MICROSOFT FABRIC LAKEHOUSE                       |
|                                                                           |
|  +-------------+    +-----------------+    +---------------------------+  |
|  |   BRONZE    |    |     SILVER      |    |          GOLD             |  |
|  |             |    |                 |    |                           |  |
|  | Raw txns    |--->| Enriched txns   |--->| fraud_scores              |  |
|  | Raw accounts|    | Velocity feats  |    | aml_alerts                |  |
|  | Raw wires   |    | Geo-distance    |    | ctr_filings               |  |
|  | Audit log   |    | MCC enrichment  |    | portfolio_risk            |  |
|  +-------------+    +-----------------+    | stress_test_scenarios     |  |
|                                            +---------------------------+  |
+--------------------------------------------------------------------------+
         |
         v
+--------+-----------------------------------------------------------------+
|                           POWER BI (Direct Lake)                          |
|   Fraud Operations Dashboard | AML Case Management | Risk Reporting      |
+-------------------------------------------------------------------------- +
```

### Medallion Architecture Detail

#### Bronze Layer - Raw Ingestion

| Table | Source | Volume | Retention |
|-------|--------|--------|-----------|
| `bronze_financial_transactions` | Card auth events via Eventstream | ~8M txns/day | 7 years (SOX) |
| `bronze_financial_accounts` | Core banking nightly extract | 2M accounts | Current + 1 year |
| `bronze_financial_wires` | FedWire/SWIFT messages | ~50K/day | 5 years (BSA) |
| `bronze_financial_ach` | NACHA batch files | ~500K/day | 5 years |
| `bronze_audit_log` | Fabric audit events | Continuous | 7 years (SOX) |

**Key design decisions:**
- Append-only writes preserve the immutable audit trail required by SOX Section 404
- `input_file_name()` and `_ingested_at` metadata enable full data lineage
- PAN (Primary Account Number) is tokenized at ingestion per PCI DSS Req 3.4
- Raw files retained in OneLake cold tier for regulatory examination requests

### Why the Retention Periods Differ

The retention column is not arbitrary — each period is set by the regulation that governs that data class, and the differences are a map of the compliance surface. The seven-year retention on transactions and the audit log is the SOX requirement: financial records supporting the audit trail must be retained for seven years, and the append-only Bronze design exists to make that retention tamper-evident rather than just long. The five-year retention on wires and ACH is the BSA requirement, which is shorter because BSA is concerned with the movement of funds rather than the financial-statement audit trail. The accounts table is different again — it is reference data, so it keeps the current state plus one year of history rather than a long immutable tail, because the compliance question about an account is "what is it now and how did it change recently," not "show me every state it has ever occupied." Getting these periods right is not a storage optimization; it is the difference between passing and failing a regulatory examination, and the table makes the mapping from data class to governing regulation explicit so a change to one is a deliberate act rather than an accident.

#### Silver Layer - Enrichment & Feature Engineering

| Table | Transformations | SLA |
|-------|----------------|-----|
| `silver_financial_enriched` | MCC enrichment, velocity features (1h/24h/7d), geo-distance, dedup | < 5 min from Bronze |
| `silver_financial_accounts_current` | SCD Type 2, risk rating history | Nightly |
| `silver_wire_enriched` | OFAC screening flag, correspondent bank join | < 15 min |

**Velocity features computed:**
- `txn_count_1h` - Transaction count in last 1 hour per card
- `txn_count_24h` - Transaction count in last 24 hours per card
- `txn_count_7d` - Transaction count in last 7 days per card
- `avg_amount_30d` - Rolling 30-day average transaction amount
- `geo_distance_km` - Haversine distance from previous transaction location
- `time_since_last_txn_sec` - Seconds since last transaction

#### Gold Layer - Scoring & Alerts

| Table | Purpose | Refresh |
|-------|---------|---------|
| `gold_fraud_scores` | Per-transaction fraud probability (0-1) | Real-time (Eventstream) + hourly batch |
| `gold_aml_alerts` | CTR filings (>$10K), SAR candidates (structuring) | Hourly |
| `gold_daily_fraud_summary` | Fraud rate, loss amount, top merchants | Hourly |

Basel III risk-weighted assets, PD/LGD/EAD by segment and CCAR/DFAST stress scenario outputs are **suggested extensions**: no notebook builds portfolio-risk or stress-scenario tables, so the Executive Risk Dashboard below is a design for those tables rather than something the shipped Gold layer feeds.

### Real-Time Fraud Detection Flow

```
Card Swipe/Online Purchase
        |
        v
  Event Hub (< 50ms)
        |
        v
  Eventstream Ingestion
        |
        +---> Eventhouse (KQL)
        |       |
        |       +---> Velocity check (txns in last 1h)
        |       +---> Geo-anomaly (impossible travel)
        |       +---> Amount spike (> 3x avg)
        |       |
        |       v
        |     Risk Score (rules-based, < 200ms)
        |       |
        |       +---> score >= 0.50 → DECLINE + alert
        |       +---> score 0.30-0.50 → STEP-UP AUTH
        |       +---> score < 0.30 → APPROVE
        |
        +---> Bronze table (append, async)
                |
                v
          Silver enrichment (batch, 5-min micro-batch)
                |
                v
          Gold fraud_scores (ML model re-score, hourly)
```

---

## Fraud Detection Models

### Rule-Based Scoring (Tier 1 - Real-Time)

These rules execute in KQL against the Eventhouse with sub-second latency:

| Rule | Condition | Score Contribution |
|------|-----------|-------------------|
| Velocity | > 5 txns in 1 hour | +0.25 |
| Geo-anomaly | > 500 km from last txn in < 1 hour | +0.30 |
| Amount spike | Amount > 3x rolling 30-day average | +0.20 |
| High-risk MCC | MCC in gambling, crypto, wire transfer | +0.15 |
| New merchant | First transaction at this merchant | +0.05 |
| Card-not-present | e-commerce without 3DS | +0.10 |
| Cross-border | International transaction on domestic card | +0.10 |
| Time anomaly | Transaction between 2-5 AM local time | +0.05 |

### Why These Eight Rules

The Tier-1 rule set is deliberately small and additive, and each rule earns its place by catching a distinct fraud signature that is visible in the authorization window. The velocity and geo-anomaly rules catch the classic stolen-card pattern — a card suddenly used rapidly, or impossibly far from where it was an hour ago. The amount-spike rule catches the card-testing-then-maxing pattern, where a fraudster validates a stolen card with a small charge and then hits it hard. The high-risk-MCC and card-not-present rules encode where CNP fraud concentrates — gambling, crypto, and wire transfers are where stolen card value is laundered into cash. The score contributions are weighted by each rule's historical fraud yield: geo-anomaly carries the most weight (+0.30) because impossible travel is the strongest single signal, while the time anomaly carries the least (+0.05) because plenty of legitimate transactions happen at 3 AM.

The additive structure is the point. No single rule is decisive — a new merchant or a late-night transaction is usually innocent — but a transaction that trips several at once is a different matter, and the summed score is what crosses the decline threshold. This is also what makes the tier explainable: a decline can be decomposed into exactly which rules fired and how much each contributed, which is what a customer-service agent needs to answer "why was my card declined?" and what a regulator needs to see that the decisioning is not a black box.

### ML-Based Scoring (Tier 2 - Batch)

The hourly batch job re-scores all transactions using a gradient-boosted model trained on historical fraud labels:

- **Model:** LightGBM classifier trained on 24 months of labeled fraud data
- **Features:** 47 engineered features from Silver layer
- **Performance:** AUC-ROC 0.967, Precision@95%Recall = 0.82
- **Retraining:** Monthly with champion/challenger framework
- **Hosting:** Fabric ML model endpoint via AutoML or custom training

### AML Transaction Monitoring

| Alert Type | Trigger | Regulation |
|-----------|---------|------------|
| CTR Filing | Single cash transaction >= $10,000 | 31 CFR 1010.311 |
| Structuring | Multiple cash txns $8,000-$9,999 within 48h, same customer | 31 CFR 1010.314 |
| Rapid movement | Large deposit followed by immediate wire-out (>80% of deposit) | BSA/AML guidance |
| Round-trip | Funds sent and returned within 72h via different channels | FinCEN advisory |
| High-risk geo | Wire to/from FATF high-risk jurisdiction | 31 CFR 1010.610 |

### Why the AML Thresholds Are Regulatory Constants

The AML table is the one place in the domain where the numbers are not tunable. The $10,000 CTR threshold and the $8,000–$9,999 structuring band are set by regulation (31 CFR 1010.311 and 1010.314), not by analysis, and the pipeline treats them as constants rather than parameters. This matters because structuring is defined precisely by its relationship to the CTR threshold: a structuring alert is not "several large cash transactions," it is "several cash transactions sized to stay just under $10,000," and the $8,000–$9,999 band exists because that is the range that signals deliberate evasion of the reporting requirement. A transaction of $9,500 is unremarkable on its own; three of them in 48 hours from the same customer is a pattern the law specifically names. The monitoring logic encodes that legal definition directly, which is why the thresholds appear verbatim in the pipeline rather than being learned from data.

The other alert types — rapid movement, round-trip, high-risk geography — are behavioral rather than threshold-based, and they exist because money laundering is a flow, not a balance. A launderer does not hold funds; they move them, quickly and through channels that obscure the trail. The rapid-movement rule (a large deposit immediately wired out) and the round-trip rule (funds out and back within 72 hours via different channels) are looking for that flow signature. Each alert is a screen that feeds a human investigation, not an accusation — a legitimate business can move money quickly — but the patterns are the ones FinCEN advisories specifically call out, which is why they earn a place in the monitoring set.

---

## Compliance Control Mapping

### SOX Section 404 - Internal Controls

| Control Objective | Fabric Implementation |
|------------------|----------------------|
| Data integrity | Bronze append-only Delta tables with time-travel |
| Change management | Fabric CI/CD via fabric-cicd, Git integration |
| Access controls | Workspace RBAC + OneLake security + sensitivity labels |
| Audit trail | Workspace monitoring + Purview lineage |
| Segregation of duties | Separate workspaces for dev/staging/prod |
| Data retention | Delta table retention policies (7-year minimum) |

### PCI DSS v4.0 Compliance

| Requirement | Implementation |
|-------------|---------------|
| Req 3.4 - Render PAN unreadable | Tokenization at ingestion; only card_hash stored |
| Req 3.5 - Protect cryptographic keys | Azure Key Vault with customer-managed keys |
| Req 7.1 - Restrict access | Workspace RBAC, item-level permissions |
| Req 8.3 - MFA | Entra ID Conditional Access |
| Req 10.1 - Audit trails | Fabric audit logs + Purview |
| Req 10.4 - Time synchronization | Azure platform NTP |
| Req 11.3 - Vulnerability scanning | Defender for Cloud integration |
| Req 12.8 - Service provider management | Azure compliance certifications |

### Basel III Capital Adequacy

The Gold layer computes risk-weighted assets (RWA) for the credit portfolio:

```
RWA = Sum(EAD_i * RiskWeight_i)

Where:
  EAD = Exposure at Default (outstanding balance + undrawn commitments * CCF)
  RiskWeight = f(PD, LGD, maturity) per IRB formula or standardized buckets:
    - Sovereign: 0%
    - Bank: 20-150% (rating-dependent)
    - Corporate: 20-150%
    - Retail mortgage: 35%
    - Other retail: 75%
    - Past due: 150%

CET1 Ratio = CET1 Capital / RWA >= 4.5% (minimum)
Total Capital Ratio = Total Capital / RWA >= 8.0% (minimum)
```

---

## Data Pipeline Implementation

### Prerequisites

| Component | Details |
|-----------|---------|
| Fabric capacity | F64 SKU (~$25,000/month) |
| Event Hub | Standard tier, 32 partitions |
| Azure Key Vault | Premium, HSM-backed for PCI |
| Purview | For governance and lineage |
| Entra ID | Conditional Access policies |

### Notebooks

| Notebook | Layer | Purpose |
|----------|-------|---------|
| `51_financial_transactions.py` | Bronze | Ingest raw card/ACH/wire transactions |
| `51_financial_enriched.py` | Silver | Enrich with velocity features, geo-distance, MCC |
| `51_financial_fraud_scoring.py` | Gold | Fraud scoring, AML alerts, portfolio risk |

### Data Generation

For POC demonstration, synthetic data is generated using the `TransactionGenerator`:

```python
from data_generation.generators.financial.transaction_generator import TransactionGenerator

gen = TransactionGenerator(seed=42, num_customers=10000)
txns = gen.generate(num_records=100000)
gen.to_parquet(txns, "landing/financial/transactions.parquet")
```

The generator produces realistic card transactions with:
- Configurable fraud rate (~0.15% baseline, matching industry averages)
- PCI-compliant: PAN tokenized, only card_hash stored
- Realistic MCC codes, amounts, and merchant names
- Embedded fraud patterns: velocity bursts, geo-anomalies, amount spikes

---

## Cost Model

### Monthly Fabric Costs (F64 SKU)

| Component | CU Consumption | Monthly Cost |
|-----------|---------------|--------------|
| Eventstream ingestion (8M events/day) | ~15% of F64 | $3,750 |
| Eventhouse (hot queries) | ~20% of F64 | $5,000 |
| Lakehouse storage (Delta, 50TB) | OneLake storage | $2,500 |
| Spark notebooks (Bronze/Silver/Gold) | ~25% of F64 | $6,250 |
| Power BI (Direct Lake, 50 users) | ~10% of F64 | $2,500 |
| ML model endpoints | ~10% of F64 | $2,500 |
| Headroom / burst | ~20% of F64 | $2,500 |
| **Total** | **100% F64** | **~$25,000** |

### ROI Analysis

| Category | Annual Value |
|----------|-------------|
| Fraud loss reduction | $10,100,000 |
| Legacy platform decommission | $900,000 |
| Analyst productivity (AML triage) | $450,000 |
| Regulatory reporting automation | $350,000 |
| **Total annual benefit** | **$11,800,000** |

### Why the ROI Is Dominated by One Line

The ROI table is worth reading carefully because it is wildly asymmetric: the fraud-loss reduction ($10.1M) dwarfs everything else combined, and that asymmetry is the honest shape of the business case. The platform does not pay for itself through efficiency — the legacy decommission, analyst productivity, and reporting automation together are real but modest. It pays for itself by catching fraud the old system missed, and specifically by the false-positive reduction from 12% to 3.8%: every false positive is a declined legitimate transaction, a frustrated customer, and a churn risk, so cutting the false-positive rate by two-thirds is where the $10.1M actually comes from. This is why the two-tier architecture and the model-accuracy work matter more than any cost line — a cheaper platform that caught less fraud would be a worse investment, and the F64 spend is justified entirely by the detection quality it buys. The 47x return is not a reason the platform is expensive; it is a measure of how much the old fragmentation was leaving on the table.
| **Annual Fabric cost** | **$300,000** |
| **Net ROI** | **3,833%** |

---

## Power BI Dashboards

### Fraud Operations Dashboard

**Purpose:** Real-time fraud monitoring for the fraud operations team.

**Visuals:**
- Fraud rate trend (hourly, daily) - line chart
- Fraud by channel (card-present vs. CNP vs. ACH vs. wire) - stacked bar
- Geographic heat map of fraud incidents
- Top 10 merchants by fraud count
- Alert queue with case assignment
- KPI cards: fraud rate %, total losses today, false positive rate

**Connectivity:** Direct Lake to `gold_fraud_scores` and `gold_daily_fraud_summary`

### AML Case Management

**Purpose:** BSA/AML compliance officers review and disposition alerts.

**Visuals:**
- CTR filing queue (>$10K transactions)
- Structuring pattern alerts with transaction timeline
- Customer risk profile with account history
- SAR narrative auto-generation data
- Alert aging and SLA compliance

**Connectivity:** Direct Lake to `gold_aml_alerts`

### Executive Risk Dashboard

**Purpose:** CRO and board-level risk reporting.

**Visuals:**
- Basel III capital ratios (CET1, Tier 1, Total Capital)
- RWA by portfolio segment
- Credit quality migration matrix
- Stress test scenario comparison (baseline/adverse/severely adverse)
- Trend analysis of key risk indicators

**Connectivity:** Direct Lake to the suggested portfolio-risk and stress-scenario tables (not built by the shipped notebooks)

---

## Security & Access Control

### Workspace Architecture

```
Financial Services Workspaces
├── fin-dev          (developers - full access)
├── fin-staging      (CI/CD validation - automated)
├── fin-prod-ingest  (data engineers - contributor)
├── fin-prod-analytics (analysts - viewer + build)
└── fin-prod-compliance (BSA/AML officers - viewer)
```

### Data Classification

| Data Element | Sensitivity Label | Access |
|-------------|-------------------|--------|
| Card PAN (raw) | **Never stored** | N/A |
| Card hash | Confidential | Data engineers only |
| Transaction amounts | Internal | Analytics team |
| Customer PII | Highly Confidential | Compliance + need-to-know |
| Fraud scores | Confidential | Fraud ops + analytics |
| AML alerts | Highly Confidential | BSA officers only |
| Aggregate KPIs | Internal | All authorized users |

### Encryption

- **At rest:** Microsoft-managed keys (default) or customer-managed keys via Key Vault
- **In transit:** TLS 1.2+ enforced
- **Column-level:** PAN tokenized before entering Fabric; SSN hashed with HMAC-SHA-256
- **Key rotation:** Automatic 90-day rotation via Key Vault policy

---

## Deployment Guide

### Step 1: Infrastructure

```bash
az deployment sub create --location eastus2 \
  --template-file infra/main.bicep \
  --parameters infra/environments/prod/prod.bicepparam \
  --parameters enableCompliance=true enableCMK=true
```

### Step 2: Data Generation (POC Only)

```bash
cd data_generation
python -m generators.financial.transaction_generator \
  --records 1000000 --output landing/financial/
```

### Step 3: Notebook Execution Order

1. `notebooks/bronze/51_financial_transactions.py`
2. `notebooks/silver/51_financial_enriched.py`
3. `notebooks/gold/51_financial_fraud_scoring.py`

### Step 4: Power BI

1. Create semantic model over Gold tables using Direct Lake
2. Import dashboard templates from `poc-agenda/dashboards/`
3. Configure row-level security for compliance roles

---

## Data Flow & Table Schemas

The financial-fraud pipeline is the most latency-critical in the POC: a fraud decision has to be made in the authorization window, which is measured in milliseconds, while the AML and case-management analytics run on a slower cadence. The architecture splits these into a real-time tier and a batch tier that share the same underlying transactions.

### Real-Time Path (Authorization Scoring)

Transactions stream through the Eventstream into the Eventhouse, where the Tier-1 KQL rules score each transaction in the authorization path. A Bronze row carries `transaction_id`, `account_id`, `card_id`, `merchant_id`, `mcc`, `amount`, `currency`, `geo_lat`/`geo_lon`, `channel`, `event_timestamp`, and the standard `batch_id` / `ingestion_timestamp` metadata. The Tier-1 score is a sum of rule contributions; a transaction that crosses the real-time threshold is declined or stepped up before the authorization response returns.

### Batch Path (ML Scoring, AML, Case Management)

The same transactions land in the Bronze lakehouse as the durable record. Silver enriches each transaction with account, merchant, and cardholder reference data and computes the rolling aggregates (30-day average amount, velocity counts, geo-history) that the Tier-2 model consumes. Gold produces `gold_fraud_scores` (the ML propensity per transaction), `gold_aml_alerts` (CTR/structuring/rapid-movement alerts), and `gold_daily_fraud_summary` (daily fraud rate and loss). A prioritized investigation queue is a **suggested extension** built on top of these. The Direct Lake semantic model over the Gold layer serves the fraud-operations and compliance dashboards.

### Why Two Tiers

The two-tier split is the central design decision, and it exists because no single model can be both fast enough and accurate enough. The Tier-1 rules are deliberately simple — a velocity count, a distance check, an amount spike — because they must execute in the authorization window with zero tolerance for latency. They catch the obvious fraud and, just as importantly, they are explainable: a decline can be attributed to a specific rule, which matters for customer service and for regulator scrutiny. The Tier-2 LightGBM model is far more accurate (AUC 0.967) but far too slow for the authorization path, so it runs hourly in batch and re-scores everything the rules let through — catching the subtle fraud that the rules missed and feeding the case queue. The two tiers are complementary: the rules are the fast, coarse screen; the model is the slow, fine one.

---

## Operations & Monitoring

### Refresh Cadence

| Layer | Schedule | Mechanism |
|-------|----------|-----------|
| Bronze (stream) | Continuous | Eventstream → Eventhouse + lakehouse |
| Silver | Hourly | Pipeline-triggered notebook |
| Gold (fraud scores) | Hourly | Tier-2 batch scoring job |
| Gold (AML/case) | Daily | Pipeline-triggered notebook |
| Semantic model | Automatic | Direct Lake |

### Data Quality Gates

The Silver notebook enforces the checks that keep the fraud scores trustworthy:

- **Uniqueness** — `transaction_id` must be unique; duplicates from a retried stream are dropped.
- **Referential integrity** — `account_id`, `merchant_id`, and `card_id` must resolve against the reference dimensions.
- **Amount sanity** — `amount` must be positive and within a plausible range for the MCC.
- **Timestamp sanity** — `event_timestamp` must not be in the future or before the account opened.

### Alerting

- **Real-time decline rate** — a sudden spike in the Tier-1 decline rate signals either a fraud wave or a rule misfire; the NOC-style alert pages the fraud-operations team.
- **Model drift** — the Tier-2 model's precision on a rolling validation window is tracked; a drop below the champion/challenger threshold triggers retraining.
- **AML alert backlog** — the unworked case-queue depth is monitored; a growing backlog means the alert thresholds are too loose or the team is understaffed.

---

## Troubleshooting

| Symptom | Likely Cause | Resolution |
|---------|--------------|------------|
| Tier-1 decline rate spikes | A rule threshold too tight, or a genuine fraud wave | Check which rule is firing; if one rule dominates, review its threshold against recent legitimate traffic |
| Tier-2 scores all identical | The hourly scoring job failed and is serving stale scores | Check the pipeline run; verify the model endpoint is healthy |
| AML structuring alerts flood | The 48-hour window is double-counting | Verify the window logic deduplicates on customer + day |
| CTR filings missing | The >= $10,000 threshold is applied to the wrong amount field | Confirm the rule reads the cash amount, not the total transaction amount |
| Geo-anomaly false positives | A cardholder traveling, or a VPN | Whitelist known travel patterns; require the distance *and* time condition to both hold |

---

## Governance & Responsible Use

### PII & Compliance Boundary

Transaction data is heavily regulated. Card numbers are tokenized at Bronze and never stored in the clear; account and cardholder identifiers are pseudonymized with the salted hash (`FABRIC_POC_HASH_SALT`) before any analyst-facing table. The compliance mapping (CTR, structuring, BSA/AML) is not optional — the thresholds in the AML table are regulatory constants, and the pipeline treats them as such. Row-level security on the semantic model restricts PII-bearing tables to the compliance role.

### Lineage

End-to-end lineage is automatic: landing file → Bronze → Silver → Gold → Direct Lake model → report. For a fraud score or an AML alert, that lineage resolves back to the specific transactions that produced it — which matters when a regulator or an auditor asks why a case was opened.

### Responsible Use

A fraud score is a statistical judgment, not a finding of fact, and a false positive has a real cost — a declined legitimate transaction is a customer-service incident and, repeated, a churn driver. The tiered design is partly a fairness control: the fast Tier-1 rules are conservative (they decline only the clear cases), and the more aggressive Tier-2 model feeds a human investigation queue rather than auto-declining. The champion/challenger framework and the drift monitoring exist to catch the model quietly becoming unfair or inaccurate as fraud patterns evolve.

---

## Limitations & Data Caveats

- **Synthetic vs. real.** On the generator, transaction and fraud patterns are realistic but invented — fine for demonstrating the architecture, not for real fraud decisions.
- **Fraud labels lag.** The Tier-2 model trains on confirmed fraud, which is only known weeks or months after the transaction — so the model is always learning last season's fraud.
- **Adversarial drift.** Fraud is adversarial; the patterns the model learns are the ones fraudsters have already moved on from. The monthly retrain is a mitigation, not a solution.
- **AML alerts are screens.** A structuring or rapid-movement alert is a statistical pattern worth review, not a determination of money laundering.

---

## Extending the Use Case

- **Real-time ML scoring** — the Tier-2 model runs in batch; serving it in the authorization path would catch subtle fraud at the point of sale, at the cost of significant latency engineering.
- **Network fraud analysis** — joining accounts, devices, and merchants into a graph would surface organized fraud rings the per-transaction models miss; the insurance domain's network analysis is the pattern to reuse.
- **Cross-domain enrichment** — the conformed geography and time dimensions join against the other domains for questions like fraud incidence versus regional economic conditions.
- **Copilot grounding** — the Gold fraud and AML tables are prime grounding content for the repo's Copilot Chat, improving natural-language answers about fraud trends.

Each extension reuses the existing streams, medallion notebooks, and conformed dimensions — adding a capability is an increment on the architecture, not a rebuild.

---

## Fabric capability refresh (verified 2026-12-04)

This section maps the newly covered Fabric capabilities onto the fraud and AML scenario above. Everything is described as a proposed design on synthetic data: none of it was executed in Fabric, status labels come from Microsoft Learn and the release tracker as of 2026-12-04, and the security items are controls and caveats, not a compliance claim. Each group lists the business outcome, the prerequisites, the runnable walkthrough and how to verify. The "coverage rows" line names the matrix rows each group satisfies.

### 1. Mirror the systems of record into OneLake (fraud signal freshness)

**Outcome.** Card authorisation, core-banking and case-management systems already hold the authoritative transaction and customer state. Mirroring lands them in OneLake as Delta so the Silver fraud features join against a copy that is minutes old rather than a nightly extract, with no ETL code for the replication step.

**Prerequisites by source family.** The capture mechanism differs, so pick the source first and read its limits table:

| Source | Status | What to plan for |
|---|---|---|
| Azure SQL Database | GA | Uses change tracking, **not CDC**: a database with CDC or Azure Synapse Link enabled cannot be mirrored. 1,000 table cap (earlier repository text said 500). The connecting principal needs `ALTER ANY EXTERNAL MIRROR` |
| Azure SQL Managed Instance | GA | Update policy must be Always up to date or SQL Server 2025; no geo-DR; no CDC or replication on the source; 1,000 tables |
| SQL Server 2016 to 2022 | GA | CDC is required (a sysadmin sets it up); the database must be the primary of its availability group; tables need primary keys; on-premises or virtual network data gateway |
| SQL Server 2025 | GA | Change feed through Azure Arc and the SQL extension; on-premises only (not an Azure VM, not Linux); incompatible with CDC or replication on the source |
| Azure Cosmos DB (NoSQL API) | GA | NoSQL API only; not available in sovereign clouds |
| Azure Database for PostgreSQL | GA | Earlier repository text labelled it preview; Learn lists it without a preview label |
| Azure Database for MySQL | Public preview | Public or Private Link servers only; VNet-injected and HA servers and the Burstable tier are not supported as a source |
| Oracle | GA | LogMiner, archive logging and supplemental logging; gateway 3000.282.5 or later; 1,000 tables; object names under 30 characters |
| SAP via SAP Datasphere | GA | The documented route is a Datasphere replication flow writing Parquet (the earlier page described SAP HANA through SLT, which is not the documented path); SAP Datasphere outbound pricing applies |
| Google BigQuery | GA | Earlier repository text labelled it preview |
| SharePoint list | GA per the release tracker | The mirroring overview still says preview, so the sources conflict; recheck before committing. Document libraries use metadata mirroring through shortcuts |
| SQL database in Fabric | GA | Replicates to OneLake automatically; no mirror to configure |

Third-party sources (Oracle, SAP, BigQuery) are named only as mirroring sources and are covered by the notice at the top of this page.

**Walkthrough.** [Mirroring database sources](../tutorials/capability-refresh/data-movement/02-mirroring-database-sources/README.md); canonical page [Mirroring](../features/mirroring.md).

**Verify.** Insert, update and delete a synthetic row on the source and confirm each appears in the mirrored Delta table; check replication status and lag; confirm the table count is under the cap.

Coverage rows: `dm-mirror-azure-sql-db`, `dm-mirror-azure-sql-mi`, `dm-mirror-sql-server-2016-2022`, `dm-mirror-sql-server-2025`, `dm-mirror-cosmos-db`, `dm-mirror-postgresql`, `dm-mirror-mysql`, `dm-mirror-oracle`, `dm-mirror-sap-datasphere`, `dm-mirror-bigquery`, `dm-mirror-sharepoint-list`, `dm-mirror-fabric-sql-database`.

### 2. Bring in cloud warehouses, catalogs and change feeds (cross-institution enrichment)

**Outcome.** Fraud analysts often need enrichment from a data platform another team owns, such as a cloud warehouse of merchant data or a lakehouse catalog of device reputation. These capabilities avoid a copy job when a catalog can be read in place, and add change-based triggers when freshness matters.

- **Snowflake mirroring (GA)** is a polling replicator, not log-based CDC. Idle tables back off for up to an hour, a table can be reseeded, the cap is 1,000 tables, and identifiers are case sensitive when you configure the connection. Workspace identity and direct Private Link are not supported (use a gateway). Iceberg tables need a storage connection (one per mirror) and a Snowflake storage integration where `PREVENT_UNLOAD_TO_INLINE_URL` applies. Views and materialized views mirror through the **mirroring views** extended capability (GA), which refreshes every 12 hours, is billed as extended capabilities, and needs F2 or a trial capacity; complex views with nested subqueries may fail. **Snowflake security-role mirroring** is public preview.
- **Mirrored catalogs.** Azure Databricks catalog mirroring is **metadata mirroring through shortcuts** (GA): no data is replicated, views and metric views are not shown, and non-Delta external tables are hidden. Dremio, AWS Glue (Iceberg) and Google Lakehouse Runtime catalogs are public preview. Azure Monitor Logs mirroring is public preview and its outbound-access-protection support is preview.
- **Open mirroring (GA)** is a landing zone of files plus a public API, which suits a partner or in-house feed; the earlier "SDK" wording on the feature page described a conceptual API that is not the documented model.
- **Delta change data feed on mirrored tables (GA)** is a paid add-on: it consumes compute and writes an extra `_change_data` folder, so budget for it before enabling.
- **Mirrored-database change feed as an Eventstream source (public preview)** turns row changes in Azure SQL, Cosmos DB, Oracle, PostgreSQL, Snowflake or open mirroring into a stream that can drive Activator alerts on a suspicious account change.

The third-party notice at the top of this page applies to Snowflake, Dremio, Databricks, AWS and Google named above.

**Walkthrough.** [Mirroring catalogs and open mirroring](../tutorials/capability-refresh/data-movement/03-mirroring-catalog-and-open/README.md) and [database sources](../tutorials/capability-refresh/data-movement/02-mirroring-database-sources/README.md); canonical page [Mirrored catalogs and extended capabilities](../features/mirrored-catalogs-and-extended-capabilities.md).

**Verify.** Compare row counts and a checksum on a key column between source and mirror; for views confirm the 12-hour cadence rather than expecting near real time; for the change feed confirm an update on the source produces one event.

Coverage rows: `dm-mirror-snowflake`, `dm-mirror-views-snowflake`, `dm-mirror-snowflake-security-roles`, `dm-mirror-snowflake-iceberg-storage-integration`, `dm-mirror-databricks-catalog`, `dm-mirror-open-mirroring`, `dm-mirror-dremio-catalog`, `dm-mirror-aws-glue`, `dm-mirror-google-lakehouse-catalog`, `dm-mirror-azure-monitor`, `dm-mirror-delta-cdf`, `dm-mirror-change-feed-eventstream`.

### 3. Faster, governed notebook access to operational data

**Outcome.** Investigators and data scientists need to read case tables and bulk-write scored results without hand-managing credentials.

- **Spark connector for SQL databases (GA)** reads from and bulk-writes to SQL databases from Spark; the Spark walkthrough is the place to exercise read and bulk write against a synthetic table.
- **Fabric Connection inside a notebook (public preview)** creates and reuses data source connections from notebook code, so credentials stay in a connection rather than in the notebook.

**Prerequisites.** A Runtime that supports the connector, a connection with the right permission, and, for the preview feature, acceptance that behaviour may change. **Walkthrough.** [Spark runtime, compute and performance](../tutorials/capability-refresh/analytics/02-spark-runtime-compute-performance/README.md) and [lakehouse schemas and shortcuts](../tutorials/capability-refresh/analytics/01-lakehouse-schemas-shortcuts-maintenance/README.md). **Verify.** Row count read equals row count in the source; a write lands the expected number of rows.

Coverage rows: `analytics-spark-connector-sql-databases`, `analytics-spark-connection-in-notebook`.

### 4. Derived fraud features as materialized lake views

**Outcome.** Velocity, geography and merchant-risk features are SQL transformations over Silver tables. Materialized lake views (GA, September 2026) let you declare them once, have Fabric order the dependent refreshes, and keep data quality rules next to the definition.

- **Prerequisites:** a schema-enabled lakehouse; incremental refresh needs Delta change data feed on every source (non-Delta sources always refresh fully). Constraint syntax such as `CHECK ... ON MISMATCH DROP` enforces rules like "amount is positive"; the status of the Deequ suite is not stated in the retrieved text.
- **Preview pieces:** optimal refresh for updates and deletes with `REFRESH_HINT` (needs CDF and `spark.materialized.lake.views.dv.auto.create.enabled=true`; uniqueness is not validated), the refresh pipeline activity and event-driven refresh, and PySpark authoring with `notebookutils.lakehouse.refreshMlv` (full refresh only). The refresh activity refreshes every view in the lakehouse and does not support service principal or workspace identity.
- **Insights (GA)** show refresh trends and recommendations, which helps explain a late fraud score.

**Walkthrough.** [Materialized lake views](../tutorials/capability-refresh/analytics/04-materialized-lake-views/README.md); canonical page [Materialized lake views](../features/materialized-lake-views.md). **Verify.** A deliberately bad row is dropped by the constraint and counted; a refresh produces the expected row count; the lineage view shows the dependency order. Operational triage is in [Failed refresh triage](../runbooks/failed-refresh-triage.md).

Coverage rows: `analytics-spark-materialized-lake-views-core`, `analytics-spark-mlv-optimal-refresh-updates-deletes`, `analytics-spark-mlv-refresh-activity-event-driven`, `analytics-spark-mlv-analytics-insights`, `analytics-spark-mlv-data-quality`, `analytics-spark-mlv-pyspark-authoring-notebookutils`.

### 5. A warehouse that supports evidence, recovery and controlled change

**Outcome.** SAR and CTR filings must be reproducible, and a bad deployment on a case table must be reversible. The Fabric Data Warehouse features below turn that into documented procedures.

- **Core warehouse (GA).** T-SQL with multi-table ACID transactions, `COPY INTO` and cross-database queries; the SQL analytics endpoint over a lakehouse is read-only and shares the engine.
- **Retention (public preview).** Configurable 1 to 120 days (default 30) governs time travel, clones, restore points and snapshots. Longer retention costs more OneLake storage.
- **Time travel (GA)** with `OPTION (FOR TIMESTAMP AS OF ...)` reproduces a report as of a past instant. UTC only, three fractional-second digits at most, one `FOR TIMESTAMP AS OF` per `SELECT`, not in view definitions, not in Power BI Desktop DirectQuery. The endpoint variant is public preview.
- **Table clone (GA)** gives a zero-copy safety copy inside one warehouse (no cross-warehouse or cross-workspace clone), inheriting security, row-level security and dynamic data masking.
- **Snapshots (GA)** are read-only point-in-time child items for month-end evidence; Import and DirectQuery only (no Direct Lake).
- **Restore in place (GA).** System restore points about every 8 hours (an 8-hour RPO) plus user-defined points; only a workspace Admin restores, and it cannot target a new name or workspace. Fabric keeps at least 20 restore points.
- **Dropped-warehouse recovery (GA)** through the workspace Recycle bin; Contributor and above can restore, subject to the Item Recovery tenant setting (3 to 90 days). The coverage matrix lists "Workspace Administrators"; the item recovery article and this repository's feature page say Contributor and above, and this page follows Learn.
- **Source control and CI/CD (public preview)** for warehouse projects (DacFx, SQL Database Projects in VS Code), including pre and post deployment scripts.
- **GPU query acceleration (limited public preview).** Access is by registration form and tenant approval, available in a short list of regions, billed on a separate CU meter, read-only analytical operations, best for up to roughly 1 TB. Do not plan a production design around it.
- **Warehouse MCP server (public preview) and the `sqldw-cli` diagnostics skill (GA, read-only)** let an agent inspect the warehouse; keep the MCP server read-only in the demo.
- **Query editor (GA)** enhancements, with sharing queries with context and Activator alerts on warehouse queries in preview.

**Walkthrough.** [Warehouse development and recovery](../tutorials/capability-refresh/analytics/06-warehouse-development-recovery/README.md) and [performance and SQL endpoint](../tutorials/capability-refresh/analytics/07-warehouse-performance-sql-endpoint/README.md); procedures in [Disaster recovery and BCDR](../best-practices/disaster-recovery-bcdr.md) and the [recovery runbook](../runbooks/disaster-recovery-execution.md). **Verify.** A clone at a past timestamp matches the time-travel result; a restore returns row counts to the baseline; a snapshot rejects writes.

Coverage rows: `analytics-warehouse-overview-tsql`, `analytics-warehouse-data-retention-config`, `analytics-warehouse-time-travel`, `analytics-warehouse-sql-endpoint-time-travel`, `analytics-warehouse-clone-table`, `analytics-warehouse-snapshots`, `analytics-warehouse-restore-in-place`, `analytics-warehouse-dropped-warehouse-recovery`, `analytics-warehouse-gpu-query-acceleration`, `analytics-warehouse-source-control-cicd`, `analytics-warehouse-mcp-and-skills`, `analytics-warehouse-query-editor-sharing-activator`.

### 6. Natural-language access to fraud analytics

**Outcome.** Investigators ask "which merchants had a spike in declined card-not-present authorisations this week" and get an answer grounded in governed Power BI data, not in an unreviewed export.

- **Fabric IQ in Microsoft 365 Copilot Chat (GA)** answers from Power BI data. It needs a Microsoft 365 Copilot Premium license, tenant settings in the Microsoft 365 admin center and two in Fabric, and cross-geo processing outside the US and EU is a decision for the data owner. It is not available where Power BI is the only Fabric workload. The repository's earlier text said "announced July 2026" and "Frontier"; Learn lists it as GA.
- **Fabric IQ plugin in Copilot Cowork (GA)** needs Microsoft 365 Copilot Premium and usage-based Cowork billing. **Fabric IQ in Agent Builder and Copilot Studio (GA)**: availability is governed by the Copilot Studio documentation, which was not resolved here.
- **Microsoft Copilot in Power BI and Fabric (public preview)** embedded entry points; Basic and Premium licenses, no Premium workspace required.
- **Fabric IQ MCP server (GA)** exposes Power BI semantic models and DAX to agents through delegated `Item.Read.All` and `Item.Execute.All`; not available in sovereign clouds. **Fabric Core MCP server (GA, remote)** uses Entra sign-in and acts with the caller's permissions. Other MCP servers (Data Warehouse, OneLake, Data Factory, remote Eventhouse and Activator, Operations agent) are public preview, as are the **RTI MCP servers**.
- **Copilot in Fabric administration (GA)**: cross-geo processing and Fabric Copilot capacities are tenant settings, and individual AI features may still be preview.
- **Data Security Posture Management for AI (public preview)** reports on Copilot and data-agent interactions with Fabric data; cross-lane with the security work.

**Prerequisites.** Treat each MCP server as running with the caller's permissions, grant only read access, and keep personal data out of prompts. **Walkthrough.** [Copilot, MCP and industry](../tutorials/capability-refresh/intelligence/08-copilot-mcp-industry/README.md); canonical pages [Fabric MCP](../features/fabric-mcp.md), [Fabric IQ conversational analytics](../features/fabric-iq-conversational-analytics.md) and [Copilot configuration](../features/ai-copilot-configuration.md). **Verify.** The answer cites the semantic model, a user without model access gets no data, and the tenant settings are in the intended state.

Coverage rows: `intel-rti-mcp-eventhouse-activator-remote`, `intel-iq-m365-copilot-chat`, `intel-iq-copilot-cowork-plugin`, `intel-iq-agent-builder-copilot-studio`, `intel-iq-microsoft-copilot-in-powerbi-fabric`, `intel-iq-mcp-server`, `intel-mcp-fabric-core-remote`, `intel-mcp-other-servers-preview`, `intel-copilot-in-fabric-admin-and-regions`, `intel-dspm-for-ai-copilots-data-agents`.

### 7. Monitoring, audit and operations evidence

**Outcome.** A fraud platform needs to show who ran what and when, find a failing pipeline fast, and keep an audit trail of access to case data.

- **Admin monitoring workspace (public preview)** provides read-only Govern reports for Fabric admins. **Monitor hub (public preview)** lists job runs, applications, capacity and cost, agents and alerts for items you can view; failure notifications from the hub are also preview, and **Fabric Observability Insights (public preview)** uses an operations agent to investigate pipeline failures (licensing and region apply).
- **Workspace monitoring (public preview)** needs the tenant setting "Workspace admins can turn on monitoring", the admin role, one monitoring item per workspace and consumes capacity; it is not available in GCC High and contains customer data. **Item job event logs** and **Eventhouse monitoring tables** (throttling, sub-optimal size, scale-out) are part of it.
- **OneLake diagnostics (GA)** writes data-plane access events as JSON under `Files/DiagnosticLogs/OneLake/Workspaces/<id>/` in a lakehouse; a workspace admin enables it, it can take up to an hour to start, optional immutable retention is available, and a tenant setting controls whether UPN and IP address are recorded.
- **SQL audit logs for Warehouse and the SQL analytics endpoint (GA)** are off by default and need the Audit queries permission. Logs are `.XEL` files in OneLake read with `sys.fn_get_audit_file_v2`. On the endpoint DML is not captured, and events can be dropped under heavy load, so audit evidence is best-effort. Do not rely on a Log Analytics route for these logs. **SQL database auditing (GA)** writes to OneLake `Audit/sqldbauditlogs`.
- **Fabric audit log activities (GA)** flow into the Purview unified audit when it is enabled, for example `ApplyWorkspaceEncryption` and `GitSwitchedBranch`.

**Walkthrough.** [Monitoring and audit](../tutorials/capability-refresh/operations/05-monitoring-and-audit/README.md). **Verify.** A synthetic query appears in the audit log within the expected delay; a deliberately failing pipeline appears in Monitor hub; an unprivileged user cannot read the diagnostics folder.

Coverage rows: `ops-admin-monitoring-workspace`, `ops-onelake-diagnostics`, `ops-workspace-monitoring`, `ops-item-job-event-logs`, `ops-eventhouse-monitoring-tables`, `ops-observability-insights-operations-agent`, `ops-sql-audit-logs-warehouse`, `ops-sql-database-auditing`, `ops-fabric-audit-log`, `ops-monitoring-hub`, `ops-monitor-hub-failure-notifications`.

---

## References

- [31 CFR 1020 - BSA Rules for Banks](https://www.ecfr.gov/current/title-31/subtitle-B/chapter-X/part-1020)
- [12 CFR 21 - OCC Suspicious Activity Reports](https://www.ecfr.gov/current/title-12/chapter-I/part-21)
- [PCI DSS v4.0](https://www.pcisecuritystandards.org/document_library/)
- [12 CFR 217 - Basel III Capital Rules](https://www.ecfr.gov/current/title-12/chapter-II/subchapter-A/part-217)
- [15 USC 7262 - SOX Section 404](https://www.law.cornell.edu/uscode/text/15/7262)
- [15 USC 6801 - GLBA Privacy](https://www.law.cornell.edu/uscode/text/15/6801)
- [12 CFR 252 - DFAST/CCAR](https://www.ecfr.gov/current/title-12/chapter-II/subchapter-A/part-252)
- [FinCEN BSA/AML Manual](https://www.fincen.gov/resources/statutes-and-regulations)
- [Nilson Report - Card Fraud Statistics](https://nilsonreport.com/)
- [Microsoft Fabric Documentation](https://learn.microsoft.com/en-us/fabric/)

---

*Last Updated: 2026-04-27*
*Phase: 14 - Wave 6 (Commercial Verticals)*
*Industry: Financial Services - Commercial Banking*
