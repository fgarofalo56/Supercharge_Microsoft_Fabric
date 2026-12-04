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

    **Creates:** workspace `UC - Financial Fraud Detection`, `lh_bronze`/`lh_silver`/`lh_gold`, 3 notebooks, a bronze-silver-gold pipeline, a Direct Lake model over `gold_fraud_scores`, `gold_aml_alerts`, `gold_daily_fraud_summary`, a report, and a published Data Agent.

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
| `gold_portfolio_risk` | Basel III RWA, PD/LGD/EAD by segment | Daily |
| `gold_stress_scenarios` | CCAR/DFAST scenario outputs | Quarterly |
| `gold_daily_fraud_summary` | Fraud rate, loss amount, top merchants | Hourly |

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
        |       +---> score > 0.85 → DECLINE + alert
        |       +---> score 0.50-0.85 → STEP-UP AUTH
        |       +---> score < 0.50 → APPROVE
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

**Connectivity:** Direct Lake to `gold_portfolio_risk` and `gold_stress_scenarios`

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

The same transactions land in the Bronze lakehouse as the durable record. Silver enriches each transaction with account, merchant, and cardholder reference data and computes the rolling aggregates (30-day average amount, velocity counts, geo-history) that the Tier-2 model consumes. Gold produces `gold_fraud_scores` (the ML propensity per transaction), `gold_aml_alerts` (CTR/structuring/rapid-movement alerts), and `gold_case_queue` (the prioritized investigation queue). The Direct Lake semantic model over the Gold layer serves the fraud-operations and compliance dashboards.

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
